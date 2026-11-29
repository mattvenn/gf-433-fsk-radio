# Interactive explainer: source

[![Made with Gen AI](https://img.shields.io/badge/Made%20with-Gen%20AI-4B5563)](https://github.com/mattvenn/gf-433-fsk-radio#how-it-was-made)

This folder builds the self-contained [`../explainer.html`](../explainer.html): one file of about 0.7 MB, with no network use except Google Analytics and the newsletter sign-up (below). It is the FSK radio's version of the [ook-asic-radio explainer](https://github.com/mattvenn/ook-asic-radio/tree/main/docs/explainer). The page shell, plots, editing and newsletter code come from there; the pages, figures, diagram and data are this chip's.

- `template.html` holds the page.
- `gendata.py` replaces its `/*__PAYLOAD__*/` token with the data: traces resampled, quantized to 1 byte, gzipped and base64-encoded. The browser inflates it with `DecompressionStream('gzip')`.

The explainer, its simulations and its words were made by generative AI agents from Matt's brief. Every number on it is from simulation: the chip has not been made yet.

## Run
```
python3 docs/explainer/sims.py            # on sim-0: about 75 min (the three receiver runs), 30 jobs in parallel; raws in build/rx/explainer/
python3 docs/explainer/gendata.py         # about 15 s: writes docs/explainer.html
```
`sims.py --only NAME,...` reruns some jobs. `gendata.py` prints each source and marks any missing raw. That view then shows a "no data" note and the page still builds.

## Pages
The tour has 20 steps:
- three ideas: FSK, I/Q decoding and tuning;
- the whole chip;
- the three halves (oscillator, transmitter, receiver) and their blocks.

`cgm_ref`, `rx_bias` and `dbg_tg` aren't in the tour; open them from the diagram.

The functional diagram (`DG` in `template.html`) is drawn by hand from the netlists (`sim/rx/rx_top.py`, `docs/tile_layout.md`), not from a floorplan tool as in the OOK explainer.

## Sources
| View | Source |
|---|---|
| Top bar: Zero to ASIC Course brand | `brand_header.jpg`, the same header art as the OOK explainer. The logo is inline SVG; the colours and the Avenir Next font come from the same brand kit |
| Opening page: 3D animation | `gf433_spin.mp4` (Matt's render, 1920 × 1080, 10 s, AV1, 4.6 MB), a file beside the page: `docs/explainer.html` loads it as `explainer/gf433_spin.mp4`, and the claude.ai copy publishes it at the same path. `docs/render.png` (a 1280 px JPEG, embedded) is its poster, shown while it loads and where the browser can't play AV1 (older Safari); with reduced motion it doesn't autoplay. The same render is the picture on the last page |
| Opening page: headline numbers | TX power from the `tx` run; noise figure 7.3 dB and model sensitivity −110.4 dBm from `docs/rx_design.md` |
| FSK, I/Q, mixer, baseband, limiter and decoder pages (follow the received-power buttons) | `rxf_-70`, `rxf_-95`: the whole receiver at schematic level (`sim/rx/rx_chain.py` `fsk_deck`), behind the pad model, fed from a dipole source. Ideal LO squares 72° apart, 2-FSK ±100 kHz at 50 kbit/s, bits 1101100 (the first bit is a preamble). `rxn_-105`: the same at −105 dBm, with the antenna-referred noise of NF 7.3 dB, for 3 bits. Bit errors and per-bit counts come from `rx_chain.fsk_analyse`; the quadrant counter from `rx_model.steps_b` at 8 MHz |
| I/Q arrow | The baseband I and Q of the same runs, each normalised to its own 95th percentile, drawn against each other. The quadrant shading is the limiters' outputs, q_i and q_q |
| LNA and mixer, 20 ns views | `rxrf_-70`: the first 1.5 µs of the −70 dBm run, with the RF nodes saved |
| LNA gain curve | `lna_ac`: `sim/rx/rx_lna.py` `bench_deck`, the dipole, the pads and the LNA, `.ac` |
| Baseband gain curve | `bb_ac`: `sim/rx/rx_bb.py` `bench_deck`, rx_bb and the limiter's preamp, `.ac` |
| Bit error rate curve | `sim/rx/results/sweeps.json`, the receiver model (option B) |
| Ring nodes, LO taps, level shifter and ÷4 | `ring`: the extracted ring core and lsdiv (`sim/lsdiv/lsdiv.py` `ring_deck`), code 9, tt, vctrl 1.65 V |
| Coarse tuning curve | `code_0` to `code_31`: the same deck at every code, frequency at mid-swing. This is block level: the whole tile runs about 3.6 % slower (`sim/top/tile_results.md`) |
| Medium DAC zoom, sigma-delta and FSK figures | Models of `src/tx_fine.v` (first-order ΣΔ, FSK_DEV in 4.8 fixed point) at 31.1 kHz per step (`docs/tx_fine_tune.md`), drawn in the page |
| Transmitter | `tx`: `sim/tx/tb_tx_top.py`'s deck: the extracted vco_top (C only) and the schematic driver behind TT's power switch, into the pads and a 73 Ω dipole model, tt, code 9. It is saved from t = 0; the fundamental power comes from the current in the dipole's resistor. It gives +6.31 dBm, the same as `sim/tx/results/top.md` |
| Harmonic bars | `docs/tx_harmonics.md` (−14 / −23 dBc without the filter, −55.7 / below −77 dBc with it) |
| Block areas | `layout/*.gds` bounding boxes, read with KLayout's Python module |

## Editing
- **Words** (headings, page text, tour captions) are in [`text.md`](text.md), one section per page in tour order. The format and the `{placeholders}` for simulated numbers are described in `textfile.py`. There are two ways to change them:
  - edit `text.md` and rebuild with `gendata.py`;
  - or run `python3 docs/explainer/edit.py`, open <http://localhost:8000/> and press `e`. Each edit saves to `text.md` and rebuilds `explainer.html` in the background.
- **Everything else** is in `template.html`:
  - `B`: each page's figures and links;
  - `TOUR`: the order;
  - `DG`: the diagram;
  - the `fig*` functions.

## Analytics and newsletter
These are as in the OOK explainer: the same Google Analytics 4 stream (`G-2HQ02ESFZB`, only on a real web host) and the same newsletter box. Its events are `explainer_step`, `explainer_power` (the level buttons), `explainer_frac` (the ΣΔ slider) and `newsletter_*`. Links carry `utm_source=fsk_explainer`.

## Publishing
The page is meant to be served at <https://zerotoasiccourse.com/fsk-radio/>, the address its social-preview tags (`og:*`, `twitter:card`, canonical) point to. `docs/explainer/publish.sh` copies three files into the website repo's `static/fsk-radio/`:
- `explainer.html`, as `index.html`;
- `og-image.png`: 1280×640, the 3D render with an "FSK Radio" title, made with PIL from `docs/render.png`;
- `gf433_spin.mp4`, into `explainer/`, where the page loads it from.

Commit there and deploy with its `build.sh`. After a deploy, check the preview with each platform's card validator (LinkedIn Post Inspector, the Facebook Sharing Debugger): they cache the first version they see.

Google Analytics only runs on the real web host, so the website copy reports to the course's stream. The newsletter box works there too. The claude.ai preview has both turned off.
