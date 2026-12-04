// The page-7 clip, simplified for phones: each block slides from its place in the functional diagram to where it
// really sits on the 693 x 325 µm layout and back, with big short labels and a colour key. Runs inside the explainer page.
window.morphSetup = () => {
  const NAME = {xlna: 'LNA', xbias: 'bias', xmi: 'mix I', xmq: 'mix Q', xlo: 'LO', xbbi: 'filter I', xbbq: 'filter Q', xlimi: 'limit I', xlimq: 'limit Q',
    mcu: 'RP2350', xref: 'ref', xcdac: 'DAC', xmdac: 'fine DAC', xring: 'ring', xls: 'shift', xlsq: 'Q shift', xdbg: '', macro: 'digital',
    xsplit: 'TX', xarmp: 'TX', xarmn: 'TX', board: 'board'};
  const FPNAME = {xlna: 'LNA', xbbi: 'filter I', xbbq: 'filter Q', xlimi: 'limit I', xlimq: 'limit Q', xref: 'reference', xmdac: 'fine DAC', macro: 'digital', xsplit: 'TX', xbias: '', xcdac: 'DAC'};
  const s = 1120 / FPW, oy = (626 - FPH * s) / 2, fpr = ([, , x0, y0, x1, y1]) => ({x: x0 * s, y: oy + (FPH - y1) * s, w: (x1 - x0) * s, h: (y1 - y0) * s});
  const items = [];
  for (const [id, , , x, y, w, h, g] of DG.blocks) {
    if (id.startsWith('pad:')) continue;
    const fid = id === 'xarmp' || id === 'xarmn' ? 'xsplit' : id, tg = FP.blocks.filter(b => b[0] === fid);
    const a = {x, y, w, h}, col = DGC[g];
    if (!tg.length) items.push({a, b: a, col, la: NAME[id], lb: '', fade: true});
    else tg.forEach((t, k) => items.push({a, b: fpr(t), col, la: k ? '' : NAME[id], lb: id === 'xarmp' || id === 'xarmn' || k ? '' : (FPNAME[fid] ?? '')}));
  }
  window._mi = items;
  document.querySelector('main').innerHTML = `<div id="mwrap" style="padding:6px 0 0"><div id="mstate" style="font:600 20px var(--sans); color:#f1edf8; margin:4px 2px 8px"></div>
    <svg id="msvg" viewBox="-6 -6 1132 638" width="100%"><image id="mimg" href="data:image/jpeg;base64,${D.fp.b}" x="0" y="${oy}" width="1120" height="${FPH * s}" preserveAspectRatio="none" opacity="0"/>
    <rect id="mframe" x="0" y="${oy}" width="1120" height="${FPH * s}" fill="none" stroke="#382c5a" stroke-width="3" opacity="0"/><g id="mg"></g></svg>
    <div style="display:flex; flex-wrap:wrap; gap:8px 14px; margin-top:16px; font:15px var(--sans); color:#b4a9cf">${[['rx', 'receiver'], ['lo', 'local oscillator'], ['vco', 'ring oscillator'], ['dac', 'fine DAC'], ['tx', 'transmitter'], ['bias', 'bias'], ['dig', 'digital'], ['mcu', 'off chip']].map(([g, n]) => `<span style="display:inline-flex; align-items:center; gap:6px"><i style="width:14px; height:14px; border-radius:3px; background:${DGC[g]}55; border:2px solid ${DGC[g]}"></i>${n}</span>`).join('')}</div></div>`;
};
window.morph = u => {   // u: 0 functional, 1 floorplan
  const L = (p, q) => p + (q - p) * u, o = [];
  for (const it of window._mi) {
    const x = L(it.a.x, it.b.x), y = L(it.a.y, it.b.y), w = L(it.a.w, it.b.w), h = L(it.a.h, it.b.h), op = it.fade ? 1 - u : 1;
    o.push(`<g opacity="${op}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${L(6, 1)}" fill="${it.col}" fill-opacity="${L(.18, .28)}" stroke="${it.col}" stroke-width="${L(3, 2.5)}"/>`);
    const lab = (t, r, a) => { if (!t || a <= 0.01) return; const fs = Math.min(34, r.w * .9 / (t.length * .56), r.h * .62); if (fs < 20) return;
      o.push(`<text x="${x + w / 2}" y="${y + h / 2 + fs * .35}" font-size="${fs}" font-weight="600" text-anchor="middle" fill="#f1edf8" opacity="${a}" paint-order="stroke" stroke="#090612" stroke-width="${fs / 5}">${t}</text>`); };
    lab(it.la, {w, h}, 1 - u * 2); lab(it.lb, {w, h}, u * 2 - 1);
    o.push('</g>');
  }
  document.getElementById('mg').innerHTML = o.join('');
  document.getElementById('mimg').setAttribute('opacity', (.6 * u).toFixed(3)); document.getElementById('mframe').setAttribute('opacity', u.toFixed(3));
  document.getElementById('mstate').textContent = u < .5 ? 'Functional: what connects to what' : 'Floorplan: where it is, 693 × 325 µm';
};
