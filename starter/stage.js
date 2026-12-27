// The stage: timing, captions, text boxes and the page contract of lemo-opuscar (window.render(t), DUR, READY, EV, TEXTS).
// Write the film in film.js. Change this file only for the caption look.
// RULE: the picture depends only on t. No Math.random(), no Date, no setInterval, no CSS animation. Use s.rand(seed).
export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), lerp = (a, b, k) => a + (b - a) * k, seg = (t, a, b) => clamp((t - a) / ((b - a) || 1e-6));
export const easeOut = k => 1 - (1 - k) ** 3, easeInOut = k => k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2, pop = k => k <= 0 ? 0 : k >= 1 ? 1 : 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2;
export const rand = seed => { let s = seed >>> 0; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
const FONT = '"Segoe UI","SF Pro Display","Helvetica Neue",Arial,"Noto Sans","Nirmala UI","Kohinoor Devanagari",sans-serif', plain = w => w.toLowerCase().normalize('NFKC').replace(/[^\p{L}\p{M}\p{N}]/gu, '');

// a caption page ends at a pause (the idea of Remotion's TikTok-style captions), at the end of a sentence, or when it is full
function pages(lines, wide) {
  const P = [], max = wide ? 42 : 22, count = wide ? 8 : 4;
  for (const l of lines) { let c = []; const push = () => { if (c.length) P.push({ words: c, s: c[0].s, e: c.at(-1).e }); c = []; };
    l.words.forEach((w, i) => { const len = c.reduce((n, x) => n + x.w.length + 1, 0) + w.w.length; if (c.length && (w.s - c.at(-1).e >= .5 || len > max || c.length >= count || (/[.!?…।]["”']?$/.test(c.at(-1).w) && !/^(dr|mr|mrs|ms|st|sr|jr|prof)\.$/i.test(c.at(-1).w)))) push(); c.push(w); }); push(); }
  P.forEach((p, i) => { p.end = Math.min(p.e + .4, P[i + 1] ? P[i + 1].s - .02 : 1e9); }); return P;
}
export async function film({ scenes, sounds = () => [], setup, before, after, background = '#101418', caption = {}, three = false }) {
  const D = await (await fetch('timing.json')).json(), W = D.width, H = D.height, mk = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; document.body.appendChild(c); return c; };
  let gl = null, T3 = null; if (three) { T3 = await import('three'); const c = mk(); gl = new T3.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true }); gl.setPixelRatio(1); gl.setSize(W, H, false); c.style.width = W + 'px'; c.style.height = H + 'px'; window.SCALE = k => gl.setSize(W * k, H * k, false);   // only the player uses SCALE, on slow computers
    gl.shadowMap.enabled = true; gl.shadowMap.type = T3.PCFSoftShadowMap; gl.toneMapping = T3.ACESFilmicToneMapping; }
  const g = mk().getContext('2d'), CAP = { y: H * (H > W ? .7 : .86), size: Math.round(Math.min(W, H) * .062), color: '#fff', edge: 'rgba(0,0,0,.85)', on: true, ...caption }, PG = pages(D.lines, W > H), L = D.lines; let boxes = [], now = 0;
  // the second a word is said: said('l03', 'dollar') or said('l03', 'dollar', 2) for the second time
  const said = (id, word, n = 1) => { const l = L.find(x => x.id === id), h = l?.words.filter(w => plain(w.w) === plain(word)); if (!h?.length || !h[n - 1]) throw new Error(`the word "${word}" (${n}) is not in line ${id}`); return h[n - 1].s; };
  function box(id, s, x, y, size, o = {}) { const m = g.measureText(s), w = m.width, a = o.align || 'center', x0 = a === 'center' ? x - w / 2 : a === 'right' ? x - w : x, M = g.getTransform(), P = [[x0, y - m.actualBoundingBoxAscent], [x0 + w, y + m.actualBoundingBoxDescent]].map(([p, q]) => [M.a * p + M.c * q + M.e, M.b * p + M.d * q + M.f]); boxes.push({ id, text: s, x0: Math.min(P[0][0], P[1][0]), y0: Math.min(P[0][1], P[1][1]), x1: Math.max(P[0][0], P[1][0]), y1: Math.max(P[0][1], P[1][1]), size: size * Math.hypot(M.a, M.b), ...o }); }
  // text that must be read. o: size, color, weight, align, alpha, edge (outline colour), maxWidth, scenery (true = a shop sign nobody has to read)
  function text(id, s, x, y, o = {}) { let size = o.size || CAP.size; g.save(); g.globalAlpha *= o.alpha ?? 1; g.textAlign = o.align || 'center'; g.textBaseline = 'alphabetic'; const set = () => { g.font = `${o.weight || 800} ${size}px ${o.font || FONT}`; }; set(); while (o.maxWidth && g.measureText(s).width > o.maxWidth && size > 12) { size--; set(); } if (o.edge) { g.lineJoin = 'round'; g.lineWidth = size * .2; g.strokeStyle = o.edge; g.strokeText(s, x, y); } g.fillStyle = o.color || '#fff'; g.fillText(s, x, y); if (g.globalAlpha > .5) box(id, s, x, y, size, { align: o.align, scenery: !!o.scenery }); g.restore(); }
  // the box of a text drawn on a 3D object, so the checks know about it: label('sign', 'OPEN', x0, y0, x1, y1, size)
  const label = (id, s, x0, y0, x1, y1, size, scenery = false) => boxes.push({ id, text: s, x0, y0, x1, y1, size, scenery });
  // where a face is (person.js calls it), so the checks see when the caption covers it
  const face = (x, y, r) => { const M = g.getTransform(), k = Math.hypot(M.a, M.b) * r, X = M.a * x + M.c * y + M.e, Y = M.b * x + M.d * y + M.f; boxes.push({ id: 'face', text: '', face: true, x0: X - k, y0: Y - k, x1: X + k, y1: Y + k, size: k }); };
  const S = { g, W, H, D, L, said, text, label, face, rand, gl, THREE: T3, scene: null, camera: null }; if (setup) await setup(S);
  function captions(t) { if (!CAP.on) return; const p = PG.find(q => t >= q.s - .05 && t < q.end); if (!p) return; const s = p.words.map(w => w.w).join(' '), k = easeOut(seg(t, p.s - .05, p.s + .08)); let z = CAP.size; g.save(); g.textAlign = 'center'; g.font = `800 ${z}px ${FONT}`; while (g.measureText(s).width > W * .84 && z > 20) { z -= 2; g.font = `800 ${z}px ${FONT}`; } g.translate(W / 2, CAP.y); g.scale(.94 + .06 * k, .94 + .06 * k); g.lineJoin = 'round'; g.lineWidth = z * .22; g.strokeStyle = CAP.edge; g.strokeText(s, 0, 0); g.fillStyle = CAP.color; g.fillText(s, 0, 0); box('caption', s, 0, 0, z, { caption: true }); g.restore(); }
  function render(t) {
    now = t = clamp(t, 0, D.duration); boxes = []; let i = 0; while (i + 1 < L.length && t >= L[i + 1].start - .05) i++; const l = L[i], a = i ? l.start - .05 : 0, b = L[i + 1] ? L[i + 1].start - .05 : D.duration;
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, W, H); if (!three) { g.fillStyle = background; g.fillRect(0, 0, W, H); }
    const s = { ...S, t, id: l.id, line: l, start: a, end: b, u: t - a, k: seg(t, a, b), at: (w, n) => said(l.id, w, n), since: (w, d = .4, n = 1) => seg(t, said(l.id, w, n), said(l.id, w, n) + d) };
    if (before) before(s); const draw = scenes[l.id] || scenes['*']; if (!draw) throw new Error(`film.js has no scene for line ${l.id}`); g.save(); draw(s); g.restore(); if (after) after(s); if (three) gl.render(S.scene, S.camera); captions(t);
  }
  window.DUR = D.duration; window.MISSING = L.filter(l => !scenes[l.id]).map(l => l.id); window.EV = sounds({ said, L, D }).map(e => ({ ...e, t: +(+e.t).toFixed(3) })).sort((p, q) => p.t - q.t); window.render = render; window.TEXTS = t => { if (t !== now) render(t); return boxes; }; await document.fonts.ready; render(0); window.READY = true;
}
