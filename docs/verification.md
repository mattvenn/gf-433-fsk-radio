# Verification: every test on the 433 MHz radio tile

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/gf-433-fsk-radio#how-it-was-made)

This page lists every verification test of the 433 MHz radio tile `tt_um_mattvenn_gf433_vco`, a Tiny Tapeout (TT)
2x2 analog tile on GF180MCU (ttgf26c, branch `floorplan`). For each test it gives what is checked, the command, the
result, and whether the test was itself mutation-tested: a bug is planted in a copy of the design, and the test must
fail on it. The tests, their mutants and this page were written by Claude agents (Claude Code), working from Matt's
briefs. The results are from the full verification run of 2026-11-29 (973 jobs on the sim server, run, triaged and
written up by Claude; verdict in [`verify_results/verdict_2026-11-29.md`](verify_results/verdict_2026-11-29.md):
175 PASS, 5 FAIL, mutations 33 caught, 3 missed, 1 pending. After the follow-up runs of 2026-11-29 / 30 (power-grid mutations retargeted, the timed-out noise seeds rerun, the gap-5 tile test redone with a signal) it is 179 PASS, 3 FAIL, mutations 38 caught, 1 missed). Rows the run does not cover say so and keep their
earlier result.

The digital checks are described in detail in [`verification_digital.md`](verification_digital.md), the layout checks
in [`tile_layout.md`](tile_layout.md), the mixed-signal co-simulation in
[`sim/mixed/results.md`](../sim/mixed/results.md) and the extracted-tile simulations in
[`sim/top/tile_results.md`](../sim/top/tile_results.md).

Abbreviations used below: register-transfer level (RTL), gate-level netlist (GL), serial peripheral interface (SPI),
digital-to-analog converter (DAC), design rule check (DRC), layout versus schematic (LVS), continuous integration
(CI, the GitHub Actions in `.github/workflows/`), property-directed reachability (PDR, an unbounded proof engine),
bounded model checking (BMC), voltage-controlled oscillator (VCO), transmit / receive (TX / RX), local oscillator
(LO), noise figure (NF), bit-error rate (BER), sigma-delta (ΣΔ), GDSII layout file (GDS), library exchange format (LEF), frequency-shift keying (FSK), process, voltage and temperature (PVT), Monte Carlo (MC). The process corners are tt, ss, ff
and the skewed sf / fs (slow NMOS / fast PMOS and the reverse).

## Summary

**Table I.** Every verification test, at 27 °C and 3.3 V unless stated. "Mutants" counts planted bugs caught / planted.

| Level | Test | Command | Result | Mutants / planted bugs | Where | CI? |
|---|---|---|---|---|---|---|
| **Digital** | Pinout: `info.yaml`, LVS source TT-pin nets, macro ↔ analog nets, `uio_oe` ties, macro pins in RTL / LEF / GL / LVS source | `python3 tools/check_pinout.py` | OK, 0 errors | 8 / 8 (`test/mutations.sh`) | [digital](verification_digital.md#pinout-check) | test |
| | Macro cocotb: `tx_fine` alone (SPI, reset, FSK, saturation, ΣΔ against `sd_model.py`, dividers, clock gating, RX_EN / DBG_SEL) | `cd test && make TB=macro` (`GL=1`) | 7 / 7 pass, RTL and GL | 6 / 6 broken RTL copies for the RX_EN / DBG_SEL test | [digital](verification_digital.md), [layout step 1](tile_layout.md#step-1-the-digital-macro) | test |
| | TT-level cocotb: the whole tile through its TT pins, wiring generated from the LVS source, analog blocks as logic stubs | `cd test && make TB=tt` (`GL=1`) | 6 / 6 pass, RTL and GL | 7 / 7 | [digital](verification_digital.md#tt-level-cocotb) | test |
| | Formal `prove`: six safety properties of the RTL for all time | `cd formal && sby -f tx_fine.sby prove` | PASS | 6 / 6 (`formal/mutate.sh`) | [digital](verification_digital.md#formal) | no |
| | Formal `gates`: clock-gated RTL equals the RTL with the gates replaced by wires | `sby -f tx_fine.sby gates` / `gates_bmc` | BMC PASS to 60 steps (30 clk cycles); PDR not rerun, so **not proven for all time** | 2 / 2 (found by PDR at steps 24 and 70) | [digital](verification_digital.md#formal) | no |
| | Formal `dbg`, `long`: DBG_SEL one-hot, frames of 48 bits or more | `sby -f tx_fine.sby dbg` / `long` | not in the full run (FAIL as expected, kept as records: firmware rules) | - | [digital](verification_digital.md#formal) | no |
| | Equivalence (eqy): RTL against the shipped netlist, every input, plus a clock / reset source check | `bash formal/eqy/run.sh` | equivalent; clock check PASS | 5 / 5 (3 by eqy, 2 by the clock check) | [digital](verification_digital.md#equivalence-eqy) | eqy |
| **Mixed-signal** | Co-simulation: Verilator `tx_fine` RTL inside ngspice, driving the extracted medium DAC and the schematic ring, against an ideal-source reference (tt / ss / ff) | see [Reproduce](#reproduce) (`sim/mixed/`) | 35 / 36 checks pass after the `analyse.py` fix (below); ss rx_en FAIL (open `d_cosim` artefact, below) | 2 / 2 (DAC bits crossed: f_word, lsb; ΣΔ line inverted: sd_base, sd_mean) | [sim/mixed](../sim/mixed/results.md) | no |
| **Layout / physical** | Macro harden (LibreLane): DRC, LVS, antenna, setup timing | `HARDEN=1 bash layout/gen/tile_driver.sh` (step 1) | not rerun in the full run (committed macro; 2026-11-17: DRC 0 / 0, LVS 0, antenna 0, setup +1.70 ns at 50 MHz) | - (LibreLane's own checks) | [layout step 1](tile_layout.md#step-1-the-digital-macro) | no |
| | Block checks: 13 cells (14 since iq-symmetry: `rx_lsq` split into `rx_lsq_ls` and `rx_lsq_hdr`), each DRC, LVS against its schematic, antenna | `bash layout/gen/tile_driver.sh` (step 2; `check_*.sh` per block) | 14 / 14 CHECK OK | per block, e.g. `check_core.sh` 6, `check_rx_block.sh` 2 per cell | [layout step 2](tile_layout.md#step-2-the-block-re-layouts) | no |
| | Floorplan rules on the real blocks | `node layout/floorplan/page/check.js layout/floorplan/floorplan.json` | no rule fails; 3 warnings (a2, ls length, supply crossings) | 14 / 14 | [layout step 3](tile_layout.md#step-3-the-floorplan-on-the-real-blocks) | no |
| | Tile DRC: magic `drc(full)` and KLayout (`feol=true beol=true`, rule count must be > 0) | `tile_driver.sh` (step 4) | magic 0, KLayout 0 (768 rules run) | planted Metal2 spacing and Metal3 width errors caught | [layout step 5](tile_layout.md#step-5-the-checks) | no |
| | Tile LVS (netgen) and resistor totals | `bash layout/gen/check_tt.sh` | CHECK OK: LVS match, resistor totals match; regenerated GDS equals the committed one except for date stamps | 14 / 14 | [layout step 5](tile_layout.md#step-5-the-checks) | lvs |
| | Supply landing: every block supply on a strap with Via3 cuts for its current (LVS can't see resistance) | `python3 layout/gen/supply_check.py` (`tile_driver.sh` step 3) | OK | 1 / 1: the TX driver's VSS unlanded | [sim/power/results.md](../sim/power/results.md) | no |
| | Power grid IR drop / EM (conductance mesh from the GDS, block currents) | `sim/sched.py sim/power/jobs.py` | worst IR drop 52.0 mV at the TX driver's VDPWR (case B, 20.0 mV of it TT's switch), 32.7 mV at the LNA's VAPWR (21.6 mV of it the switch), ground rise 12.3 mV at the TX driver, the same as after the 2026-11-17 fix, the same at ss / ff and on the 0.25 µm mesh; worst EM 2.70× the LEF figure (0.87× the 85 °C limit): PASS | 3 / 3: sheet R ×2 caught; landing cut and narrowed stripe at the TX driver's VDPWR caught after retargeting (first missed on stale targets, [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29)) | [sim/power/results.md](../sim/power/results.md) | no |
| | Tile antenna (KLayout deck, rule count must be > 0) | `tile_driver.sh` (step 6) | 0 violations (24 rules) | 1 / 1: a planted 300 × 300 µm Metal1 plate on a 0.3 µm² gate gives 2 ANT.16 violations | [layout step 5](tile_layout.md#step-5-the-checks) | no |
| | Local precheck: TT structural rules, including the analog pin check | `python3 layout/gen/tile_precheck.py` | pass | Metal5 square caught; fails on the GDS CI rejected (ua[1] open) | [layout step 5](tile_layout.md#step-5-the-checks) | no |
| | The real TT precheck (tt-support-tools) and GDS viewer | CI only (`gds.yaml`) | first run failed the analog pin check (ua[1]); fixed in 27ca4ab, passing since (run 44089936326 on 93b3ddf) | - | [layout step 5](tile_layout.md#step-5-the-checks) | gds |
| | TT documentation build | CI only (`docs.yaml`) | pass (run 44089936433 on 93b3ddf) | - | - | docs |
| | Schematics: xschem netlists against the simulated circuits and the layout's LVS source (netgen plus a device-size diff) | `python3 xschem/gen/check.py` | match uniquely, no size differences | broken copies caught (cfed_dac leg m, lsdiv R1 +10 %, 2 in tx_drv, 4 in the receiver) | [schematics](schematics.md#checks-python3-xschemgencheckpy-results-in-buildxschchecktxt) | no |
| **Extracted tile analog** (C-only extraction, `tb_tile_verdict.py`) | VCO frequency against the block-level extraction, 5 corners | see [Reproduce](#reproduce) (`sim/top/`) | shift -3.55 ... -3.90 % against the block, the same at every code and word of a corner (spread < 1 %): PASS (limit -5 ... +2 %) | code bits swapped: caught | [tile §1](../sim/top/tile_results.md#1-vco-on-the-tile) | no |
| | Tuning range and medium DAC range | as above | tt 209.1-753.8 MHz; DAC 1.59 coarse steps; sf code 31 602.3 MHz: 433.92 MHz in reach: PASS | (as above) | [tile §1](../sim/top/tile_results.md#1-vco-on-the-tile) | no |
| | TX into the 73 Ω dipole through the pad models | as above | P1 +4.57 (ss) to +7.47 (ff) dBm, +6.28 dBm at tt code 9, +5.99 dBm at code 13; R+C extraction +5.80 dBm; off -90.0 dBm: PASS | 2 / 2 (enables low, 10 Ω supply switches) | [tile §2](../sim/top/tile_results.md#2-tx-into-the-dipole) | no |
| | RX, -70 dBm tone 200 kHz from the LO | as above | q_i / q_q toggle at tt, ss, ff; I/Q +64.6 to +74.5°, sign follows the offset (-81.5° for -df): PASS | 3 / 3 (RX off, q_i / q_q swapped twice) | [tile §3](../sim/top/tile_results.md#3-rx-a-tone-through-the-pads-to-q_i--q_q) | no |
| | RX, -70 / -90 / -95 / -100 dBm, high-pass preset settled | as above | settled -70 / -90 / -95 / -100 dBm: q_i / q_q 198 / 200 kHz, I/Q +76.4 to +78.0°: PASS; unsettled 14 µs at -95 dBm: 0 edges, FAIL as expected (kept as a reminder, [tile_results](../sim/top/tile_results.md) line 22) | f_qi +30 %: caught | [tile §3](../sim/top/tile_results.md#3-rx-a-tone-through-the-pads-to-q_i--q_q) | no |
| | Power-up, ramped supplies | as above | ring runs from 15 µs, TX output 0.03 mV p-p on the dipole: PASS | 1 / 1 (TX on during power-up) | [tile §4](../sim/top/tile_results.md#4-power-up) | no |
| | Debug mux on ua[0] | as above | each select within 0.39 mV, 1.12-1.63 kΩ: PASS | 2 / 2 | [tile §5](../sim/top/tile_results.md#5-debug-mux-on-ua0) | no |
| | Supplies: ±4.5 %, impedance, ripple during TX | as above | f +0.308 / -0.290 %; VAPWR ripple 0.9 mV p-p with TX on (0.9 off): PASS | 1 / 1 | [tile §6](../sim/top/tile_results.md#6-supplies) | no |
| | **I/Q LO phase** (2026-11-19, iq-symmetry: the Q level shifter in `vco_core`; 2026-11-20: nb kept away from the LO wires), receiver on, tt / ss / ff | `TILE_SIMS_OUT=build/tile_sims_nb python3 sim/top/tb_tile_verdict.py` (check 7) | Q lags I 72.9° (tt), 74.1° (ss), 72.8° (ff) against 72 ± 3°: PASS | 1 / 1 (+16.6 fF on a2: 80.5°) | [tile update 2026-11-20](../sim/top/tile_results.md#update-2026-11-20-nb-kept-away-from-the-lo-wires-branch-iq-symmetry) | no |
| | VCO, RX, TX, debug after iq-symmetry and the nb fix (re-extracted 2026-11-20) | as above | re-extraction checks: shift new / old +0.000 % at tt / ss / ff (1g, 1h): PASS | 12 / 12 | [tile update 2026-11-20](../sim/top/tile_results.md#update-2026-11-20-nb-kept-away-from-the-lo-wires-branch-iq-symmetry) | no |
| | RC extraction (one run, tt code 9) | as above | TX +5.80 dBm at code 13 (-0.19 dB against C-only); the VCO frequency run is not in the full run (-12.47 % at 2026-11-17, before iq-symmetry) | - | [tile limits](../sim/top/tile_results.md#limits-at-the-time-of-writing) | no |
| **Receiver / system gaps** (branch `verify-gaps`, [plan](plan_verify_gaps.md); full run 2026-11-29) | Gap 1: receiver mismatch MC on the extracted blocks (comparator offset + hysteresis against half the -105 dBm signal, stage-1 offset, I/Q gain and phase into the model's sensitivity) | `python3 sim/verify/chain_x.py mc`, `mc_report.py` | N = 200 / 100 / 100 at tt / ss / ff: PASS: offset sigma 6.23-6.30 mV; \|offset\| + hysteresis at most 61.9 mV vs 124 mV (yield 100 %); stage-1 offset at most 130 mV vs 0.5 V; model sensitivity within +0.28 dB of -110.5 dBm | 2 / 2 (mismatch off; stage-1 fingers merged into one m = 16 instance) | [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29) | no |
| | Gap 2: bit errors with the receiver's noise (`trnoise` at the antenna, NF 7.3 dB), extracted chain and tile, against the model's BER (two-sided binomial, 1 %) | `chain_x.py fsk --nf`, `tile_verify.py run fskn_*` | tile -105 dBm, 2 seeds: 0 / 6 errors each, no glitches: PASS; extracted chain -114 / -108 / -105 dBm: 16 / 64, 1 / 64, 1 / 64 errors, in line with the model: PASS; -112 / -110 dBm (8 seeds each, 4 of them rerun with a 30 h timeout): 12 / 64 and 7 / 64 errors, in line with the model: PASS | noise × 10: caught (8 / 16 errors); NF 0 dB at -110 dBm: caught (1 / 128 errors in 16 seeds against 7 / 64, P 0.00024) | [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29) | no |
| | Gap 3: tile at corner × 0 / 27 / 70 °C × 3.15 / 3.3 / 3.45 V: 433.92 MHz in reach, TX power, RX settled -95 dBm, I/Q LO phase, power-up | `tile_verify.py run pvt_*` | 44 / 45 points PASS: TX +3.24 (ss / 70 °C / 3.15 V) to +8.36 dBm, RX -95 dBm toggles, I/Q LO 72.3-74.4°, ring starts by 18 µs, code 31 at 685 MHz or more; ss / 0 °C / 3.45 V FAIL on a singular matrix during source stepping (a well-defined bias divider; numbers in line with its neighbours; not a design fault) | 2 / 2 (3.0 V for 3.45 V; 70 °C not in the deck) | [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29) | no |
| | Gap 4: overload (1 ms burst at -10 / 0 / +6 dBm, then -95 dBm FSK), +6 dBm device rating, TX -> RX turnaround | `chain_x.py ovl1 / rate / bbrec`, `tile_verify.py run txrx_c_tt` | +6 dBm worst device 3.35 V vs 3.63 V; 1 ms burst at -10 / 0 / +6 dBm: decodes 1.90 ms after it (limit 2 ms); TX -> RX: decodes 1.47 ms after rx_en (firmware wait 2 ms): PASS | 3 / 3 (LNA at 4.5 V, burst left on, firmware wait 0 ms) | [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29) | no |
| | Gap 5: q_i / q_q coupling budget into the baseband (every extracted coupling against its budget), tile with no RF input and with a -105 dBm signal | `python3 sim/verify/coupling.py`, `tile_verify.py run rx0_c_tt` | all 50 couplings into baseband nets within budget, tightest bi_p 315 aF vs 2744 aF (8.7x); tile no-input run (settled, 16 µs): 0 edges on q_i / q_q, baseband 2 / 8 mV p-p; tile at -105 dBm, noiseless, 4 bits: 0 errors: PASS | 1 / 2: budget check with a 10 × budget cap caught; the tile at -105 dBm with that cap **missed**: the 484 aF cap (10 × the budget) from q_i to the most sensitive node (`rx_bb` g2n, Q path) with a noiseless -105 dBm signal decodes all 4 bits, like the clean run: the Q baseband output picks up 4.75 mV rms against its 31 mV signal and the Q comparator edges move about 0.2 µs, but q_i is in quadrature with the Q signal, so it shifts the edges rather than flipping them (the budget is conservative by more than 10×) | [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29) | no |
| | Gap 6: CPFSK through the whole extracted tile (real ring LO, settled high-pass), decoded as the firmware would | `tile_verify.py run fsk_c_*` | tile -95 dBm 16 bits and -70 dBm 4 bits: 0 errors, no glitches (weakest bit 7 of 8 counts); extracted chain -70 / -95 dBm 16 bits: 0 errors: PASS | 4 / 4 (reference data inverted; preamble inverted; at -95 and -70 dBm) | [results](plan_verify_gaps.md#results-of-the-full-run-2026-11-29) | no |
| **Block-level analog** (links only) | Ring topology, sizing, full-PVT range, monotonicity, FM noise, supply sensitivity | - | see doc | - | [cfed_results](cfed_results.md), [cfed_sizing_results](cfed_sizing_results.md) | no |
| | Coarse DAC mismatch MC (N = 900), start-up (36 runs) | - | see doc | - | [cfed_v3_check](cfed_v3_check.md), [cfed_startup_results](cfed_startup_results.md) | no |
| | 433.92 MHz code map on the extracted core | - | see doc | - | [remap_results](remap_results.md), [rc_extraction_fix](rc_extraction_fix.md) | no |
| | Medium DAC, ΣΔ, MC (N = 200), supply coupling, extracted DAC | - | see doc | - | [tx_fine_tune](tx_fine_tune.md) | no |
| | TX driver, receiver (schematic and extracted), pad model | - | see doc | - | [tx_driver](tx_driver.md), [rx_design](rx_design.md), [rx_layout](rx_layout.md), [pad_model](pad_model.md) | no |
| | Block layouts, phase noise, GF silicon factor | - | see doc | - | [ring_layout_v3](ring_layout_v3.md), [ref_layout](ref_layout.md), [lsdiv_layout](lsdiv_layout.md), [top_layout](top_layout.md), [pn_results](pn_results.md), [gf_silicon_factor](gf_silicon_factor.md) | no |

Every simulation run was judged by its output files and log tails ("singular", "timestep too small", "Transient op
started"), not by exit codes. The `test` workflow runs the pinout check and both cocotb benches on RTL and GL; `eqy`
runs the equivalence check with its planted-bug self-test; `lvs` runs `check_tt.sh` with its mutations; `gds` builds
the GDS and runs the real TT precheck; `docs` builds the TT documentation.

## Open items at the time of writing

- **Full run 2026-11-29, after the follow-up runs: 3 FAIL and 1 missed mutation**, triaged in
  [`plan_verify_gaps.md`](plan_verify_gaps.md#results-of-the-full-run-2026-11-29): the known ss rx_en co-simulation
  artefact; the expected unsettled -95 dBm RX fail; one PVT point flagged for a singular matrix during source
  stepping (explained, not a design fault). The missed mutation is the gap-5 tile coupling test: 10 × the coupling
  budget still decodes cleanly, so the budget is conservative. The two gap-2 noise levels short of seeds now pass,
  and the stale power-grid mutations were retargeted and are caught. Some items below predate the run (the a2 shift, no PVT on the tile, no power
  grid analysis) and are kept for the history.
- **The a2 shift: mostly fixed on branch `iq-symmetry` (2026-11-19).** The Q level shifter now sits on the ring; a2 7.91 fF, the shift -3.6 ... -3.9 %. With nb also kept away from the LO wires (2026-11-20, lsq - nb 10.55 -> 0.13 fF) the I/Q LO phase is 72.8-74.1°, inside 72 ± 3° at tt / ss / ff. The text below is the state before.
- **The a2 shift.** The ring on the extracted tile runs 12.2-12.8 % below the block-level extraction (fca76de; 11.6-12.3 % before the supply straps added 0.9 fF of coupling to a2) at every corner,
  code and word. The a2 net carries 19.0 fF against about 3.3 fF on the other ring nodes; `vco_top` with 15.7 fF added
  on one ring node reproduces the tile within 0.3 %. 433.92 MHz is still reached (tt code 12-13, sf about 20), but
  the frequency map no longer holds and a2 couples into the baseband. Matt is deciding whether to accept it or to
  re-lay out the a2 route; until then this result is open.
- **Formal `gates` is not proven for all time.** PDR had not converged after 25 minutes; the bounded check passes to
  60 steps only, which is shorter than one 16-bit SPI frame. The cocotb clock-gating test and eqy cover the same
  ground by other means.
- **io_ss: the first SPI write (CTRL = RX_EN) did not reach `rx_en`** in the mixed-signal run, on every rerun. The
  same deck with a build that exports more internal signals takes the write normally, so it is believed to be a
  `d_cosim` artefact, but it is not root-caused.
- **RX at -95 dBm: settled run passes (2026-11-18).** The LO start-up offset (-3 mV) needs 0.5-0.9 ms to clear the
  8.5 kHz high-pass, so the runs preset stage 1's coupling nodes with `.ic` from a 3 µs pre-run; q_i / q_q then toggle
  down to -100 dBm. Transient has no noise, so the noise-limited sensitivity is still not simulated.
- **No TX / RX interlock.** The TX enables come from ui_in[5] / ui_in[6] and RX_EN from CTRL[4]; nothing on chip
  stops both being on. Decided 2026-11-17: no hardware interlock; the firmware rules are in `bringup.md`. Firmware must also keep DBG_SEL one-hot and raise CS_n after each 16-bit frame (formal `dbg`
  and `long`).
- **sf / fs block-level spread.** With vctrl pulled down, the extracted block-level reference runs at 321.6 MHz (sf
  code 9) and 542.0 MHz (fs code 10), far from the schematic map; this is a block-level open item, and the tile adds
  the same -12 % on top.
- **No 0 / 70 °C or MC on the extracted tile.** The tile runs are at 27 °C, 3.3 V (plus ±4.5 % at tt), with power-up,
  debug mux and supply impedance at tt only. Sign-off (full PVT plus MC on the extracted layout) waits for the a2
  decision.
- **No power-grid IR-drop or electromigration (EM) analysis** of the tile's Metal4 stripes has been done (since done, 2026-11-17; rerun in the full run).
- **Tightest margin: EM on the TX driver's VDPWR stripe.** The Metal4 stripe at x 267.0-275.5 µm carries 15.2 mA in case B, 1.79 mA/µm: 2.70× the LEF figure (0.67 mA/µm) and 0.87× the 85 °C limit (case A 2.15×, 0.69×). It passes, and it was known: the 8.5 µm width was chosen on 2026-11-17 to pass ([`results.md`](../sim/power/results.md)). It can't be widened cheaply. The VGND stripe at x 264 µm sits on its left, and on its right it would run over the Q limiter (`rx.lim_q`, x ≥ 276.3 µm) and the VCO core (x ≥ 272.0 µm), putting the digital supply over the two most sensitive blocks. It is left as it is.
- **Smaller gaps:** the macro is not in the extracted tile netlist (ideal sources drive its outputs). The tile has
  no antenna violation even with its three antenna-diode rows removed: they are spare protection, since the nets
  they guard stay off Metal4.

## Reproduce

Run from the repository root (in the IIC-OSIC-TOOLS image). The simulation lines take hours (each mixed-signal
step / ΣΔ run 32-51 minutes, the tile set about 7 hours on 14 CPUs) and belong on the sim server.

```bash
# everything below plus the gap 1-6 tests, one driver (about 2.5 days; docs/handoff_full_verification.md)
bash sim/verify/full_run.sh                    # -> build/verify/verdict.md

# digital
python3 tools/check_pinout.py
cd test && make && make GL=1 && cd ..          # macro and TT-level cocotb, RTL then GL
bash test/mutations.sh                         # pinout and TT-level mutants
cd formal && sby -f tx_fine.sby prove && sby -f tx_fine.sby gates_bmc && cd ..
bash formal/mutate.sh                          # formal mutants
bash formal/eqy/run.sh                         # equivalence, clock check and planted bugs

# layout / physical
node layout/floorplan/page/check.js layout/floorplan/floorplan.json
python3 xschem/gen/check.py
python3 lvs/make_source.py
bash layout/gen/tile_driver.sh                 # blocks, DRC, LVS (check_tt.sh), antenna, local precheck
                                               # (HARDEN=1 also re-hardens the macro); results in build/tile/run/

# mixed-signal co-simulation
bash sim/mixed/build_so.sh
nohup setsid python3 sim/sched.py sim/mixed/jobs.py --budget 8 --out build/mixed > build/mixed/sched.log 2>&1 &
python3 sim/mixed/verdict.py --mutants

# extracted tile
bash layout/gen/pex_tile.sh c && bash layout/gen/pex_tile.sh rc
mkdir -p build/tile_sims && nohup setsid python3 sim/sched.py sim/top/jobs_tile.py --budget 14 \
    --out build/tile_sims > build/tile_sims/sched.log 2>&1 &
python3 sim/top/tb_tile_verdict.py --mutants
```
