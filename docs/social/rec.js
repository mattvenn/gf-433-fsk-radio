// Records the X-thread clips from the explainer: 5 s loops, 30 frames/s, 1080 x 1350 (4:5, made for phones).
// node rec.js <clip|all> [test]   (needs the explainer served at http://localhost:8123/explainer.html)
// The page runs on Playwright's fake clock, so every frame is exact; ffmpeg turns the frames into H.264.
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');
const OUT = path.join(__dirname, 'x-thread'), TMP = process.env.TMPDIR || '/tmp', FPS = 30, N = 150;

const CSS = `
header, footer, .side, #ctl, .fbpins, #capbar, #nl {display:none !important}
html, body {background:#0c0818 !important; overflow:hidden}
main {padding:0 14px !important; margin:0 !important}
.stage {border:0 !important; background:transparent !important; padding:0 !important}
.fplots {gap:.6rem !important}
#clipT {padding:22px 16px 10px; font-family:var(--sans)}
#clipT h1 {margin:0; font-size:27px; line-height:1.15; letter-spacing:-.01em; color:#f1edf8}
#clipT p {margin:.35rem 0 0; font-size:16px; line-height:1.3; color:#b4a9cf}
#clipT b {color:var(--z2a-cyan); font-weight:600}
#clipT::after {content:""; display:block; height:3px; margin-top:12px; border-radius:2px; background:linear-gradient(90deg, var(--z2a-cyan), var(--z2a-purple) 50%, var(--z2a-magenta))}
#clipF {position:fixed; left:0; right:0; bottom:0; padding:10px 16px 14px; display:flex; justify-content:space-between; align-items:center; font-size:13px; color:#b4a9cf; background:#0c0818; font-family:var(--sans)}
#clipF span.pill {background:#4B5563; color:#fff; border-radius:999px; padding:2px 9px; font-size:12px}
`;
const lvl = `lvlName(rxr())`;
const CLIPS = {
  // the opening clip: the 3D spin (docs/explainer/gf433_spin.mp4, a 10 s turn) at double speed over a still frame
  intro: {step: 0, title: 'An FSK radio on a tiny open-source chip', sub: '433.92 MHz on four Tiny Tapeout tiles, GlobalFoundries 180 nm', still: `document.querySelector('main').innerHTML =
    '<div><div id="vid" style="height:270px; margin:8px -14px 0; background:#000"></div><div style="display:flex; flex-wrap:wrap; gap:8px; margin-top:14px; font:15px var(--sans); color:#f1edf8">' +
    ['no inductor', '5 inverters make the carrier', 'transmit and receive'].map(t => '<span style="border:1px solid #382c5a; background:#1e1636; border-radius:999px; padding:5px 12px">' + t + '</span>').join('') + '</div></div>'`},
  fsk: {step: 1, title: 'Sending bits as two frequencies', sub: 'A <b>1</b> is 433.92 MHz + 100 kHz, a <b>0</b> is 433.92 MHz − 100 kHz',
    // flip four bits one by one, then flip them back, so the loop ends where it started
    fix: `document.querySelectorAll('.fig .ft *').forEach(e => { if (!e.children.length) { e.textContent = e.textContent.replace('. Click the bits to flip them', ''); if (e.textContent.trim() === 'illustration') e.style.display = 'none'; } })`,
    at: Object.fromEntries([1, 3, 4, 6, 1, 3, 4, 6].map((b, k) => [8 + k * 18, `document.querySelector('[data-fbit="${b}"]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`]))},
  mixer: {step: 2, title: 'How a mixer works', sub: () => S.mxBelow ? 'Signal <b>below</b> the local oscillator (a 0): <b>I leads</b>' : 'Signal <b>above</b> the local oscillator (a 1): <b>Q leads</b>',
    hide: ['.fplots > .segrow > span', '.fplots p'], at: {0: `S.mxTab='time'; S.mxBelow=0; render()`, 75: `S.mxBelow=1; render()`}},
  mixing: {step: 3, vw: 520, pre: `plot = (o => a => o({...a, h: a.h * .5}))(plot); render()`, title: 'Mixing down to ±100 kHz', sub: () => `The two tones at <b>${eval(lvl)}</b>, before and after the mixers`,
    at: Object.fromEntries([0, 1, 2, 3, 4, 5, 6, 5, 4, 3, 2, 1].map((l, k) => [Math.round(k * 12.5), `setLevel(${l})`]))},
  iq: {step: 4, vw: 520, title: 'Which way is it turning?', sub: () => `I against Q at <b>${eval(lvl)}</b>: anticlockwise is a 1, clockwise a 0`,
    at: {0: `setLevel(1); anim.reset()`}, speed: 3.3},
  floorplan: {step: 6, title: 'What it does, and where it is', sub: 'The same blocks in the functional diagram and on the real layout',
    setup: true, each: f => { const e = v => v * v * (3 - 2 * v), u = f < 30 ? 0 : f < 65 ? e((f - 30) / 35) : f < 110 ? 1 : f < 145 ? 1 - e((f - 110) / 35) : 0; return `morph(${u})`; }},
  mdac: {step: 10, title: 'Finer than one DAC step', sub: 'A sigma-delta modulator adds an extra step on some clocks: the ring averages it',
    each: f => `{const s=document.getElementById('sdfrac'); s.value=${Math.round(128 - 120 * Math.cos(2 * Math.PI * f / N))}; s.dispatchEvent(new Event('input',{bubbles:true}))}`},
  carry: {step: 11, fix: f => { const a = f >= 30 ? Math.max(0, 1 - (f % 30) / 9) : 0;   // the New Mismatch button flashes as it is pressed
      return `{const b=document.querySelector('[data-dacnew]'); b.style.background='rgba(92,200,218,${a.toFixed(3)})'; b.style.color='${a > .5 ? '#0c0818' : ''}'; b.style.boxShadow='0 0 ${Math.round(18 * a)}px rgba(92,200,218,${(.8 * a).toFixed(3)})'}`; }, title: 'Why not plain binary?', sub: 'Random mismatch at the major carry, 511 → 512: some chips step <b>backwards</b>',
    at: {0: `S.dacArch='bin'; S.dacSeed=0; S.carryZoom=false; render()`, 30: `document.querySelector('[data-dacnew]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`, 60: `document.querySelector('[data-dacnew]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`, 90: `document.querySelector('[data-dacnew]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`, 120: `document.querySelector('[data-dacnew]').dispatchEvent(new MouseEvent('click',{bubbles:true}))`}},
  decoder: {step: 22, title: 'Decoding the bits', sub: 'The RP2350 counts quadrant steps: the sign of each 20 µs count is the bit',
    hide: ['.fplots > .fig:nth-of-type(4)'], css: '#decro{grid-template-columns:repeat(4,1fr) !important} #decro .ro{padding:.5rem .55rem}', at: {0: `anim.reset()`}, speed: 3.3},
};

async function record(name, test) {
  const c = CLIPS[name];
  const vw = c.vw || 480, b = await chromium.launch(), p = await b.newPage({viewport: {width: vw, height: vw * 1.25}, deviceScaleFactor: 1080 / vw});
  p.on('pageerror', e => console.log(name, 'PAGEERR', e.message));
  await p.clock.install();
  await p.goto(`http://localhost:8123/explainer.html#step=${c.step}`); await p.reload();
  await p.waitForLoadState('networkidle'); await p.waitForTimeout(1500);
  await p.addStyleTag({content: CSS + (c.css || '') + (c.hide || []).map(s => `${s}{display:none !important}`).join('\n')});
  await p.evaluate('render()');   // lay the plots out again at the clip's width (they were sized with the text column showing)
  if (c.pre) await p.evaluate(c.pre);
  if (c.setup) { await p.addScriptTag({path: path.join(__dirname, 'morph.js')}); await p.evaluate('morphSetup()'); }
  await p.evaluate(pill => { const t = document.createElement('div'); t.id = 'clipT'; document.body.prepend(t);
    const f = document.createElement('div'); f.id = 'clipF'; f.innerHTML = '<span>Zero to ASIC Course · 433 MHz FSK radio</span>' + (pill ? '<span class="pill">Made with Gen AI</span>' : ''); document.body.append(f); }, name === 'intro');   // the Made with Gen AI pill on the first clip only
  await p.clock.pauseAt(Date.now() + 10000);
  if (c.still) {   // one background frame, then ffmpeg lays the spin over the #vid box
    await p.evaluate(c.still); await p.evaluate(([t, s]) => { document.getElementById('clipT').innerHTML = `<h1>${t}</h1><p>${s}</p>`; }, [c.title, c.sub]);
    const bg = path.join(TMP, 'intro_bg.png'); await p.screenshot({path: bg});
    const vr = await p.evaluate(`JSON.stringify(document.getElementById('vid').getBoundingClientRect())`); console.log('vid box', vr); const y = Math.round(JSON.parse(vr).top * 2.25); await b.close();
    if (test) return console.log(name, 'background', bg, 'video at y', y);
    const out = path.join(OUT, '1_intro.mp4');
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-loop', '1', '-framerate', String(FPS), '-i', bg, '-i', path.join(__dirname, '../explainer/gf433_spin.mp4'), '-filter_complex',
      `[1:v]setpts=0.5*PTS,fps=${FPS},scale=1080:608:flags=lanczos[v];[0:v][v]overlay=0:${y}:shortest=1,format=yuv420p`, '-t', '5', '-c:v', 'libx264', '-profile:v', 'high',
      '-crf', '20', '-preset', 'slow', '-movflags', '+faststart', out]);
    return console.log(name, '->', out, (fs.statSync(out).size / 1e6).toFixed(2), 'MB');
  }
  const dir = path.join(TMP, 'clip_' + name); fs.rmSync(dir, {recursive: true, force: true}); fs.mkdirSync(dir);
  const frames = test ? [0, 75] : [...Array(N).keys()];
  for (let f = 0; f < N; f++) {
    if (c.at && c.at[f]) await p.evaluate(c.at[f]);
    if (c.each) await p.evaluate(c.each(f));
    if (c.fix) await p.evaluate(typeof c.fix === 'function' ? c.fix(f) : c.fix);
    const sub = typeof c.sub === 'function' ? await p.evaluate(`(${c.sub.toString().replace('eval(lvl)', lvl)})()`) : c.sub;
    await p.evaluate(([t, s]) => { document.getElementById('clipT').innerHTML = `<h1>${t}</h1><p>${s}</p>`; }, [c.title, sub]);
    await p.clock.runFor(1000 / FPS * (c.speed || 1));
    if (frames.includes(f)) await p.screenshot({path: path.join(dir, `f${String(f).padStart(3, '0')}.png`)});
  }
  await b.close();
  if (test) return console.log(name, 'test frames in', dir);
  const out = path.join(OUT, `${Object.keys(CLIPS).indexOf(name) + 1}_${name}.mp4`);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(dir, 'f%03d.png'), '-c:v', 'libx264', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
    '-crf', '20', '-preset', 'slow', '-tune', 'animation', '-movflags', '+faststart', out]);
  console.log(name, '->', out, (fs.statSync(out).size / 1e6).toFixed(2), 'MB');
}
(async () => {
  const [which, test] = process.argv.slice(2);
  for (const n of which === 'all' ? Object.keys(CLIPS) : which.split(',')) await record(n, !!test);
})();
