"""
Build docs/explainer.html: collect the simulated traces and results, embed them (quantized to 1 byte, gzipped,
base64) into template.html at /*__PAYLOAD__*/.

Sources (see README.md):
  build/rx/explainer/<job>/out.raw   the explainer's own runs (docs/explainer/sims.py)
  build/rx/explainer/{bb,lna}_ac/ac.txt  baseband and LNA frequency responses (sims.py)
  sim/rx/results/sweeps.json         receiver model: bit error rate against received power
  layout/*.gds, gds/*.gds            block and tile sizes (KLayout's Python module)
  docs/img/tile_layout.png, docs/render.png   the opening page's pictures
A missing raw is reported and its view is left out of the payload; the page shows a "no data" note for it.

    python3 docs/explainer/gendata.py
"""
import base64
import gzip
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
B = os.path.join(ROOT, 'build', 'rx', 'explainer')
sys.path[:0] = [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'sim', 'rx')]
from rawread import read_raw  # noqa: E402

report = []
VDD = 3.3


def q8(y):
    """Quantize to 1 byte over [lo, hi]; returns a dict the page decodes."""
    y = np.asarray(y, float)
    lo, hi = float(np.min(y)), float(np.max(y))
    if hi == lo:
        hi = lo + 1e-12
    b = np.round((y - lo) / (hi - lo) * 255).astype(np.uint8)
    return {'lo': lo, 'hi': hi, 'b': base64.b64encode(b.tobytes()).decode()}


def trace(t, y, t0, t1, n):
    return dict(q8(np.interp(np.linspace(t0, t1, n), t, y)), t0=t0, t1=t1)


def envelope(t, y, t0, t1, n):
    """max / min of y in n bins: a fast carrier drawn over a long window."""
    e = np.searchsorted(t, np.linspace(t0, t1, n + 1))
    e = np.clip(e[:-1], 0, len(t) - 1)
    return trace(np.linspace(t0, t1, n), np.maximum.reduceat(y, e), t0, t1, n), \
        trace(np.linspace(t0, t1, n), np.minimum.reduceat(y, e), t0, t1, n)


def raw(job):
    p = os.path.join(B, job, 'out.raw')
    if not os.path.exists(p):
        report.append(f'MISSING {job} (run docs/explainer/sims.py)')
        return None
    v = read_raw(p)[0]['vars']
    report.append(f'sim     build/rx/explainer/{job}')
    return {k.lower(): np.real(a) for k, a in v.items()}


def xings(t, y, th, rising=True):
    a, b = y[:-1] - th, y[1:] - th
    i = np.where((a < 0) & (b >= 0))[0] if rising else np.where((a > 0) & (b <= 0))[0]
    return t[i] + (th - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])


def freq(t, y, t0=None):
    """Frequency from rising mid-swing crossings (the ring swings vg ... VDD: never use VDD / 2)."""
    m = t >= (t0 if t0 is not None else t[0])
    th = (y[m].min() + y[m].max()) / 2
    r = xings(t[m], y[m], th)
    return (len(r) - 1) / (r[-1] - r[0]), r


# ------------------------------------------------------------------ oscillator
def ring():
    v = raw('ring')
    if v is None:
        return None
    t = v['time'] * 1e9
    f, r = freq(t * 1e-9, v['v(a0)'])
    per = 1 / f * 1e9
    t0 = r[-4] * 1e9 - 0.2 * per            # three whole periods at the end of the run
    t1 = t0 + 3 * per
    out = {'f_mhz': round(f / 1e6, 2), 'per_ns': per}
    for k in ('a0', 'a1', 'a2', 'a3', 'a4', 'vg', 'lsout', 'ck'):
        out[k] = trace(t, v[f'v({k})'], t0, t1, 360)
    out['ck_long'] = trace(t, v['v(ck)'], t1 - 12 * per, t1, 600)
    out['a0_long'] = trace(t, v['v(a0)'], t1 - 12 * per, t1, 1200)
    out['ls_long'] = trace(t, v['v(lsout)'], t1 - 12 * per, t1, 1200)
    # tap phases against a0, at mid-swing
    ph = []
    for k in ('a1', 'a2', 'a3', 'a4'):
        _, rk = freq(t * 1e-9, v[f'v({k})'])
        d = [((rk[rk > x][0] - x) * f * 360) % 360 for x in r[:-2] if (rk > x).any()]
        ph.append(round(float(np.median(d)), 1))
    out['phase'] = ph
    out['swing'] = [round(float(v['v(a0)'][t > t0].min()), 2), round(float(v['v(a0)'][t > t0].max()), 2)]
    out['vg_v'] = round(float(np.mean(v['v(vg)'][t > t0])), 3)
    return out


def codes():
    cs, fs = [], []
    for c in range(32):
        p = os.path.join(B, f'code_{c}', 'out.raw')
        if not os.path.exists(p):
            continue
        v = read_raw(p)[0]['vars']
        f, _ = freq(v['time'], np.real(v['v(a0)']))
        cs.append(c)
        fs.append(round(f / 1e6, 2))
    if not cs:
        report.append('MISSING code_<n> (run docs/explainer/sims.py)')
        return None
    report.append(f'sim     build/rx/explainer/code_0..31 ({len(cs)} codes)')
    return {'code': cs, 'f_mhz': fs}


# ------------------------------------------------------------------ transmitter
def tx():
    v = raw('tx')
    if v is None:
        return None
    t = v['time']
    f, r = freq(t, v['v(a0)'], 0.6e-6)
    dip = v['v(pin_p)'] - v['v(pin_n)']
    # power into the dipole model (Rdip in series with Cdip): the fundamental of the current through Rdip
    w = (t > r[1]) & (t < r[-1])
    i = (v['v(pin_p)'] - v['v(dmid)']) / 73.0
    tt = np.linspace(r[1], r[-1], 200000)
    ii = np.interp(tt, t, i)
    c1 = 2 * np.mean(ii * np.exp(-2j * np.pi * f * tt))
    p1 = abs(c1) ** 2 / 2 * 73
    ptot = float(np.mean(np.interp(tt, t, i) ** 2) * 73)
    per = 1 / f
    t0 = r[-5] - 0.15 * per
    t1 = t0 + 3 * per
    tn = t * 1e9
    out = {'f_mhz': round(f / 1e6, 2), 'p1_dbm': round(10 * np.log10(p1 / 1e-3), 2), 'ptot_dbm': round(10 * np.log10(ptot / 1e-3), 2),
           'dip_vpp': round(float(np.ptp(dip[w])), 2), 'i_tx_ma': round(float(-np.mean(v['i(vtx_s)'][w]) * 1e3), 1),
           'pin_vpp': round(float(np.ptp(v['v(pin_p)'][w])), 2), 'out_vpp': round(float(np.ptp(v['v(out_p)'][w])), 2)}
    for k, y in (('a0', v['v(a0)']), ('ls', v['v(ls)']), ('a', v['v(xdrv.a)']), ('b', v['v(xdrv.b)']),
                 ('out_p', v['v(out_p)']), ('out_n', v['v(out_n)']), ('pin_p', v['v(pin_p)']), ('pin_n', v['v(pin_n)']), ('dip', dip)):
        out[k] = trace(tn, y, t0 * 1e9, t1 * 1e9, 360)
    # the start-up: the ring from rest, then the drivers
    hi, lo = envelope(tn, dip, 0.0, float(tn[-1]), 600)
    out['dip_hi'], out['dip_lo'] = hi, lo
    return out


# ------------------------------------------------------------------ receiver
def rf():
    v = raw('rxrf_-70')
    if v is None:
        return None
    t = v['time'] * 1e9
    emf = v['v(dp)'] - v['v(dn)']
    pin = v['v(inp)'] - v['v(inn)']
    lna = v['v(ri_p)'] - v['v(ri_n)']
    bb = v['v(bi_p)'] - v['v(bi_n)']
    w = t > 1000
    t0, t1 = 1400.0, 1420.0
    out = {'emf_mv': float(np.ptp(emf[w]) / 2e-3), 'pin_mv': float(np.ptp(pin[w]) / 2e-3), 'lna_mv': float(np.ptp(lna[w]) / 2e-3)}
    out['gain_db'] = round(20 * np.log10(out['lna_mv'] / out['emf_mv']), 1)
    for k, y in (('emf', emf * 1e3), ('pin', pin * 1e3), ('lna', (lna - np.mean(lna[w])) * 1e3), ('lo_i', v['v(lo_i)']),
                 ('lo_q', v['v(lo_q)']), ('bb', (bb - np.mean(bb[w])) * 1e3)):
        out[k] = trace(t, y, t0, t1, 500)
    return out


def lockin(t, y, f0=433.92e6, t0=1000e-9):
    """Amplitude of the f0 component of y after t0 (t in s): the signal alone, whatever noise rides on it. The FSK
    tone sits 100 kHz off f0, which over the 0.5 us window costs under 2 % of the amplitude."""
    w = t >= t0
    tt, yy = t[w], y[w] - np.mean(y[w])
    tu = np.linspace(tt[0], tt[-1], 20000)
    yu = np.interp(tu, tt, yy)
    return float(2 * abs(np.mean(yu * np.exp(-2j * np.pi * f0 * tu))))


def rfl():
    """The LNA page's slider: 1.5 us of RF nodes at each slider level, with receiver noise (sims.py rxrfn_<dBm>).
    At the weak levels the noise swamps any measurement of the signal over 0.5 us, so the signal amplitudes are the
    source's own (rx_mix.dbm_emf) times the pin and LNA gains measured by lock-in on the noiseless rxrf_-70 run (the
    LNA is linear here). The noise is measured: the rms of the LNA output once the signal's share is taken out."""
    import rx_mix
    v0 = raw('rxrf_-70')
    if v0 is None:
        return []
    t0s = v0['time']
    e0 = lockin(t0s, v0['v(dp)'] - v0['v(dn)'])
    kpin = lockin(t0s, v0['v(inp)'] - v0['v(inn)']) / e0
    klna = lockin(t0s, v0['v(ri_p)'] - v0['v(ri_n)']) / e0
    out = []
    for lv in SLEVELS:
        v = raw(f'rxrfn_{lv}')
        if v is None:
            continue
        t = v['time'] * 1e9
        emf = v['v(dp)'] - v['v(dn)']
        pin = v['v(inp)'] - v['v(inn)']
        lna = v['v(ri_p)'] - v['v(ri_n)']
        w = t > 1000
        e = rx_mix.dbm_emf(lv)
        r = {'lvl': lv, 'emf_mv': e * 1e3, 'pin_mv': e * kpin * 1e3, 'lna_mv': e * klna * 1e3}
        r['noise_mv'] = float(np.sqrt(max(0.0, np.var(lna[w]) - (e * klna) ** 2 / 2)) * 1e3)
        t0, t1 = 1400.0, 1420.0
        bb = v['v(bi_p)'] - v['v(bi_n)']
        for k, y in (('emf', emf * 1e3), ('pin', pin * 1e3), ('lna', (lna - np.mean(lna[w])) * 1e3),
                     ('bb', (bb - np.mean(bb[w])) * 1e3), ('lo_i', v['v(lo_i)'])):   # bb, lo_i: the mixer page's 20 ns view
            r[k] = trace(t, y, t0, t1, 500)
        out.append(r)
    # the receiver's noise doesn't depend on the signal: every level gets the mean of the levels where the signal's
    # own harmonics are negligible (-95 dBm and weaker; at -70 dBm they add about 0.7 mV rms). A noiseless run at
    # -115 dBm (rxrfq_-115) left only 4 uV rms besides the signal, so this is noise, not the mixers' kick-back.
    weak = [r['noise_mv'] for r in out if r['lvl'] <= -95]
    if weak:
        for r in out:
            r['noise_mv'] = float(np.mean(weak))
    if out:
        report.append(f'sim     build/rx/explainer/rxrfn_* ({len(out)} levels; signal = source x rxrf_-70 gains)')
    return out


BITS = [1, 1, 0, 1, 1, 0, 0]          # the first runs (rxf_-70, rxf_-95, rxn_-105)
SBITS = [1, 0, 1, 0, 0, 1, 1, 0]      # the slider's runs (rxs_<dBm>, sims.py SBITS)
SLEVELS = [-70, -85, -95, -100, -105, -110, -115]
RATE, DEV = 50e3, 100e3
NF_DB = 7.3


def binned(t, y, fs, t0, t1):
    """Average y over 1 / fs bins (exact integral of the piecewise-linear trace): a boxcar anti-alias filter, so the
    carrier ripple left on the mixer outputs can't fold into the spectrum the way point sampling would."""
    c = np.concatenate([[0.0], np.cumsum((y[1:] + y[:-1]) / 2 * np.diff(t))])
    e = np.arange(t0, t1, 1 / fs)
    return np.diff(np.interp(e, t, c)) * fs


def welch(z, fs, nseg):
    """Two-sided power spectral density of a complex signal (units^2 / Hz), Hann windows, 50 % overlap."""
    w = np.hanning(nseg)
    segs = [z[i:i + nseg] for i in range(0, len(z) - nseg + 1, nseg // 2)]
    p = np.mean([np.abs(np.fft.fft((x - x.mean()) * w)) ** 2 for x in segs], axis=0) / (fs * np.sum(w ** 2))
    f = np.fft.fftfreq(nseg, 1 / fs)
    o = np.argsort(f)
    return f[o], p[o]


def spectra(t, v, level, t0, t1):
    """(a) the source at the antenna, as complex baseband around 433.92 MHz: the 2-FSK the simulation drives, scaled to
    its power, plus the receiver's noise floor (kT, 290 K, + NF 7.3 dB); (b) the I and Q mixer outputs as I + jQ."""
    fs, nseg = 4e6, 128                      # 31.25 kHz bins, +-2 MHz
    ph = binned(t, v['v(ph)'], fs, t0, t1)
    s = np.exp(1j * ph) * np.sqrt(10 ** (level / 10))           # mW
    f, pa = welch(s, fs, nseg)
    pa = 10 * np.log10(pa + 10 ** ((-174 + NF_DB) / 10))         # dBm/Hz with the noise floor
    z = binned(t, v['v(bi_p)'] - v['v(bi_n)'], fs, t0, t1) + 1j * binned(t, v['v(bq_p)'] - v['v(bq_n)'], fs, t0, t1)
    f, pm = welch(z, fs, nseg)
    pm = 10 * np.log10(pm + 1e-30)
    keep = np.abs(f) <= 1.0e6
    return {'f_k': (f[keep] / 1e3).round(2).tolist(), 'ant': pa[keep].round(1).tolist(), 'mix': pm[keep].round(1).tolist()}


def rxrun(job, level, nbits, noise, allbits=None):
    import rx_chain as RC
    from pathlib import Path
    v = raw(job)
    if v is None:
        return None
    t = v['time']
    if t[-1] < nbits / RATE:      # the run stopped early (sims.py status says why): leave it out
        report.append(f'SHORT   {job} ends at {t[-1] * 1e6:.1f} us: left out')
        return None
    tu = t * 1e6
    T = float(tu[-1])
    n = 1500
    bits = (allbits or BITS)[:nbits]
    out = {'lvl': level, 'noise': noise, 'bits': bits, 'rate_k': RATE / 1e3, 'dev_k': DEV / 1e3, 't1': T}
    # the transmitted frequency offset: the derivative of the source's phase (a PWL, exact)
    tt = np.linspace(0, T, n)
    ph = np.interp(tt, tu, v['v(ph)'])
    out['df'] = dict(q8(np.gradient(ph, tt * 1e-6) / (2 * np.pi) / 1e3), t0=0.0, t1=T)
    out['bi'] = trace(tu, (v['v(bi_p)'] - v['v(bi_n)']) * 1e3, 0, T, n)
    out['bq'] = trace(tu, (v['v(bq_p)'] - v['v(bq_n)']) * 1e3, 0, T, n)
    oi = v['v(oi_p)'] - v['v(oi_n)']
    oq = v['v(oq_p)'] - v['v(oq_n)']
    out['oi'] = trace(tu, oi * 1e3, 0, T, 3000)
    out['oq'] = trace(tu, oq * 1e3, 0, T, 3000)
    out['q_i'] = trace(tu, v['v(q_i)'], 0, T, 3000)
    out['q_q'] = trace(tu, v['v(q_q)'], 0, T, 3000)
    # the RP2350's quadrature counter, as rx_chain.fsk_analyse counts it (8 MHz samples)
    import rx_model
    fs = 8e6
    ts = np.arange(0, t[-1], 1 / fs)
    qi = np.interp(ts, t, v['v(q_i)']) > VDD / 2
    qq = np.interp(ts, t, v['v(q_q)']) > VDD / 2
    st = rx_model.steps_b(qi, qq)
    out['cnt'] = trace(ts * 1e6, np.cumsum(st), 0, T, n)
    r = RC.fsk_analyse(Path(B) / job, np.array(bits))
    out.update(counts=r['counts'], sign=r['sign'], errors=r['bit_errors'], delay_us=r['delay_us'], glitches=r['glitches'],
               idd_ma=round(r['idd_ma'], 2))
    out['spec'] = spectra(t, v, level, 10e-6, float(t[-1]))
    out['bb_mv'] = round(float(np.percentile(np.abs(oi[t > 25e-6]), 99) * 1e3), 0)
    out['mix_uv'] = round(float(np.percentile(np.abs((v['v(bi_p)'] - v['v(bi_n)'])[t > 25e-6]), 99) * 1e6), 0)
    return out


def rxruns():
    """The slider's runs (all with receiver noise, bits SBITS); until they exist, the first three runs."""
    have = [lv for lv in SLEVELS if os.path.exists(os.path.join(B, f'rxs_{lv}', 'out.raw'))]
    runs = [r for r in (rxrun(f'rxs_{lv}', lv, len(SBITS), True, SBITS) for lv in have) if r]
    if runs:
        return runs
    return [r for r in (rxrun('rxf_-70', -70, 7, False), rxrun('rxf_-95', -95, 7, False), rxrun('rxn_-105', -105, 3, True)) if r]


def acdata(job, cols):
    p = os.path.join(B, job, 'ac.txt')
    if not os.path.exists(p):
        report.append(f'MISSING {job} (run docs/explainer/sims.py)')
        return None
    a = np.loadtxt(p)
    report.append(f'sim     build/rx/explainer/{job}')
    f = a[:, 0]
    keep = np.linspace(0, len(f) - 1, min(len(f), 240)).astype(int)
    return dict({'f': f[keep].tolist()}, **{k: (20 * np.log10(a[keep, c])).tolist() for k, c in cols.items()})


def ber():
    d = json.load(open(os.path.join(ROOT, 'sim', 'rx', 'results', 'sweeps.json')))['ber']
    report.append('model   sim/rx/results/sweeps.json (ber, option B, 10 kbit/s)')
    return {'pin': d['pins'], 'b10k': d['B 10k'], 'b1k': d['B 1k']}


# ------------------------------------------------------------------ sizes, pictures, words
GDS_CELLS = ['vco_core', 'ring_core_v3', 'lsdiv', 'cgm_ref', 'mdac', 'tx_drv', 'dbg_tg', 'rx_lna', 'rx_bias', 'rx_lsq',
             'rx_lsq_ls', 'rx_lsq_hdr', 'rx_lobuf', 'rx_mix', 'rx_bb', 'rx_lim', 'decap_ls']


def sizes():
    try:
        import klayout.db as kdb
    except ImportError:
        report.append('sizes   klayout.db not available: no block sizes')
        return None
    out = {}
    for c in GDS_CELLS:
        p = os.path.join(ROOT, 'layout', c + '.gds')
        if not os.path.exists(p):
            continue
        ly = kdb.Layout()
        ly.read(p)
        top = ly.top_cells()[0]
        b = top.dbbox()
        out[c] = [round(b.width(), 2), round(b.height(), 2)]
    report.append(f'sizes   layout/*.gds bounding boxes ({len(out)} cells)')
    return out


def jpg(path, width, q=82):
    from PIL import Image
    p = os.path.join(ROOT, path)
    if not os.path.exists(p):
        report.append(f'MISSING {path}')
        return None
    im = Image.open(p)
    im = im.convert('L' if im.mode == 'L' else 'RGB')   # grey pictures (floorplan.png) stay one channel
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    b = io.BytesIO()
    im.save(b, 'JPEG', quality=q, optimize=True)
    report.append(f'image   {path} -> {width} px JPEG, {len(b.getvalue()) / 1e3:.0f} kB')
    return {'b': base64.b64encode(b.getvalue()).decode(), 'w': im.width, 'h': im.height}


def words():
    import textfile
    pages = textfile.load()[1]
    report.append(f'text    docs/explainer/text.md ({len(pages)} pages)')
    return pages


def main():
    sys.path.insert(0, HERE)
    payload = {'ring': ring(), 'codes': codes(), 'tx': tx(), 'rf': rf(), 'rfl': rfl(),
               'rx': rxruns(),
               'bbac': acdata('bb_ac', {'g': 1, 'gbb': 3}), 'lnaac': acdata('lna_ac', {'g': 1}), 'ber': ber(),
               'sizes': sizes(), 'render': jpg('docs/render.png', 1280, 78), 'fp': jpg('docs/img/floorplan.png', 1400, 55),
               'text': words()}
    blob = base64.b64encode(gzip.compress(json.dumps(payload, separators=(',', ':')).encode(), 9)).decode()
    brand = base64.b64encode(open(os.path.join(HERE, 'brand_header.jpg'), 'rb').read()).decode()   # Zero to ASIC Course header art
    html = open(os.path.join(HERE, 'template.html')).read().replace('/*__PAYLOAD__*/', blob).replace('/*__BRAND__*/', brand)
    out = os.path.join(ROOT, 'docs', 'explainer.html')
    open(out, 'w').write(html)
    for line in report:
        print(line)
    print(f'payload {len(blob) / 1e3:.0f} kB -> {os.path.relpath(out, ROOT)} ({len(html) / 1e3:.0f} kB)')


if __name__ == '__main__':
    main()
