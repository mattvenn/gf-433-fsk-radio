#!/usr/bin/env python3
"""Run the simulations whose traces the explainer embeds. Raws land in build/rx/explainer/<name>/ (gitignored).

    python3 docs/explainer/sims.py [--only NAME,...] [--jobs 30]      (from the repo root, on sim-0)

Jobs (each one ngspice, one thread; the RX FSK runs take about 70 minutes each, everything runs in parallel):
  rxf_-70, rxf_-95   whole receiver (schematic, sim/rx/rx_chain.py fsk_deck: ideal 72 deg LO squares, pads, dipole
                     source) on 2-FSK +-100 kHz at 50 kbit/s, bits 1101100; saves the mixer outputs too
  rxn_-105           the same at -105 dBm with the antenna-referred noise of NF 7.3 dB (rx_chain.py noise), 3 bits
  rxs_<dBm>           the whole receiver with the antenna-referred noise of NF 7.3 dB at -70 ... -115 dBm, bits SBITS
                     (the explainer's received-power slider; about 2 h each, all in parallel)
  rxrf_-70           the first 1.5 us of rxf_-70 with the RF nodes saved: dipole EMF, pins, LNA outputs, mixers, LO
  rxrfn_<dBm>        the same 1.5 us at each slider level (SLEVELS), with the antenna-referred noise of NF 7.3 dB as the
                     rxs runs: the LNA page's received-power slider
  rxrfq_-115         rxrfn_-115 without the noise: checks the LNA is linear (gendata.py scales the -70 dBm gains) and
                     that what the noisy runs add is noise, not the mixers' kick-back
  tx                 the TX on its real source (sim/tx/tb_tx_top.py deck): extracted vco_top (C only, as the +6.3 dBm
                     in sim/tx/results/top.md), code 9, driver behind TT's power switch, 1.2 us saved from t = 0
  ring               extracted ring core + lsdiv (sim/lsdiv/lsdiv.py ring_deck), code 9, all five taps saved
  code_<n>           the same ring at codes 0..31 (frequency only): the coarse tuning curve
Status: build/rx/explainer/status.txt, then DONE or FAILED.
"""
import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for p in ('sim/rx', 'sim/tx', 'sim/lsdiv', 'sim/top', 'tools'):
    sys.path.insert(0, str(ROOT / p))
import rxc  # noqa: E402
import rx_chain as RC  # noqa: E402
import numpy as np  # noqa: E402

OUT = rxc.BUILD / 'explainer'
RXF_SAVE = 'save v(q_i) v(q_q) v(oi_p) v(oi_n) v(oq_p) v(oq_n) v(bi_p) v(bi_n) v(bq_p) v(bq_n) v(ph) i(VDD)'
RF_SAVE = ('save v(dp) v(dn) v(inp) v(inn) v(ri_p) v(ri_n) v(rq_p) v(rq_n) v(bi_p) v(bi_n) v(bq_p) v(bq_n) '
           'v(lo_i) v(lo_q) v(oi_p) v(oi_n) v(q_i) v(q_q)')


def resave(deck, new):
    """Replace a deck's .control save line."""
    lines = deck.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith('save '))
    lines[i] = new
    return '\n'.join(lines) + '\n'


def rxf(level):
    return resave(RC.fsk_deck('typical', level, len(RC.BITS) / RC.RATE + 5e-6), RXF_SAVE)


def rxn():
    bits = RC.BITS[:3]
    return resave(RC.fsk_deck('typical', -105, 65e-6, 7.3, bits=bits), RXF_SAVE)


SBITS = [1, 0, 1, 0, 0, 1, 1, 0]      # 1 preamble bit + 7 data bits: alternations and runs
SLEVELS = [-70, -85, -95, -100, -105, -110, -115]


def rxs(level):
    import numpy as np
    bits = np.array(SBITS)
    d = RC.fsk_deck('typical', level, len(bits) / RC.RATE + 5e-6, 7.3, bits=bits)
    # bit edges 0.137 ns late: at -100 dBm an edge at exactly 20 us met a steep edge of the ideal Q LO source and the
    # solver stopped ("timestep too small" on blobq); a fraction of an LO period off the grid avoids that
    old = 'vph ph 0 pwl(' + RC.phase_pwl(bits) + ')'
    assert old in d
    d = d.replace(old, 'vph ph 0 pwl(' + RC.phase_pwl(bits, t0=0.137e-9) + ')')
    return resave(d, RXF_SAVE)


def rxrf():
    return resave(RC.fsk_deck('typical', -70, 1.5e-6, maxstep=5e-12), RF_SAVE)


def rxrfn(level):
    return resave(RC.fsk_deck('typical', level, 1.5e-6, 7.3, maxstep=5e-12), RF_SAVE)


def tx():
    import tb_tx_top as TX
    d = TX.deck('c', 'typical', 'pg', tstop=1.2e-6)
    d = d.replace(f'tran 5p {1.2e-6} {0.6 * 1.2e-6} 5p', 'tran 5p 1.2e-06 0 5p')
    assert 'tran 5p 1.2e-06 0 5p' in d, 'tran line not found'
    return d


def ring(code, taps=True, tstop=0.5e-6):
    import lsdiv as LD
    p = dict(LD.vb.P, **LD.WINNER, **LD.CFED)
    d = LD.ring_deck(p, LD.S, 'typical', 27, code, 3.3, 'c', tstop)
    if taps:
        sv = 'v(a0) v(a1) v(a2) v(a3) v(a4) v(vg) v(lsout) v(ck)'
        d = d.replace('save v(a0) v(vg) v(lsout) v(q1) v(ck) i(vls) i(vdv)', 'save ' + sv)
        d = d.replace('write out.raw v(a0) v(vg) v(lsout) v(q1) v(ck) i(vls) i(vdv)', 'write out.raw ' + sv)
    return d


def bb_ac():
    """rx_bb + the limiter's preamp, .ac and .noise (sim/rx/rx_bb.py bench_deck): writes ac.txt (g, gbb)."""
    import rx_bb
    return rx_bb.bench_deck('typical')


def lna_ac():
    """Dipole -> pads -> rx_lna (sim/rx/rx_lna.py bench_deck), gain from the dipole EMF to one LNA output pair."""
    import rx_lna
    d = rx_lna.bench_deck(dict(rx_lna.S), 'typical')
    return d.replace('meas ac gpk max g\n', 'meas ac gpk max g\nwrdata ac.txt g\n', 1)


def jobs():
    j = {'rxf_-70': lambda: rxf(-70), 'rxf_-95': lambda: rxf(-95), 'rxn_-105': rxn, 'rxrf_-70': rxrf,
         'tx': tx, 'ring': lambda: ring(9), 'bb_ac': bb_ac, 'lna_ac': lna_ac}
    for lv in SLEVELS:
        j[f'rxs_{lv}'] = (lambda lv=lv: rxs(lv))
        j[f'rxrfn_{lv}'] = (lambda lv=lv: rxrfn(lv))
    j['rxrfq_-115'] = lambda: resave(RC.fsk_deck('typical', -115, 1.5e-6, maxstep=5e-12), RF_SAVE)
    for c in range(32):
        j[f'code_{c}'] = (lambda c=c: ring(c, taps=False, tstop=0.4e-6))
    return j


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='')
    ap.add_argument('--jobs', type=int, default=30)
    a = ap.parse_args()
    J = jobs()
    names = [n for n in J if not a.only or n in a.only.split(',')]
    OUT.mkdir(parents=True, exist_ok=True)
    st = OUT / 'status.txt'
    if not a.only:
        for f in ('DONE', 'FAILED'):
            (OUT / f).unlink(missing_ok=True)
    with st.open('a') as f:   # appends: an --only run beside a full one keeps both logs
        f.write(f'start {time.strftime("%H:%M")} {len(names)} jobs\n')
    # the long RX runs first, so they start straight away
    names.sort(key=lambda n: (not n.startswith('rx'), n))

    def one(n):
        d, log, bad = rxc.run(n, J[n](), sub='explainer', timeout=8 * 3600)
        ok = ((d / 'out.raw').exists() or (d / 'ac.txt').exists()) and not bad
        with st.open('a') as f:
            f.write(f'{n} {"ok" if ok else "BAD " + ",".join(bad)} {time.strftime("%H:%M")}\n')
        return n, ok

    res = rxc.pmap(one, names, a.jobs)
    bad = [n for n, ok in res if not ok]
    (OUT / ('FAILED' if bad else 'DONE')).write_text(' '.join(bad) + '\n')


if __name__ == '__main__':
    main()
