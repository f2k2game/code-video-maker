// node check.mjs <lemo folder> <page folder> <width> <height>: samples the page and prints one JSON line.
// Opens the page with lemo-opuscar's own page tool. Reading time follows the idea in HyperFrames' craft audit (Apache-2.0): 0.5 s + 0.3 s a word.
import path from 'path'; import { pathToFileURL } from 'url';
const [lemo, page, W, H] = [process.argv[2], process.argv[3], +process.argv[4], +process.argv[5]];
const { openDemo, closeServer } = await import(pathToFileURL(path.join(lemo, 'core/render/page.mjs')).href);
const { browser, page: p } = await openDemo(page, { w: W, h: H, gl: false });
const r = await p.evaluate(({ W, H }) => {
  const seen = new Map(), bad = new Set(), D = window.DUR, side = 40, tall = H > W, top = H * (tall ? .06 : .03), bottom = H * (tall ? .82 : .97), short = Math.min(W, H);
  let covered = -9; const faces = (b, t) => { const c = window.TEXTS(t).find(q => q.caption); if (c && t > covered + 2 && b.x0 < c.x1 && b.x1 > c.x0 && b.y0 < c.y1 && b.y1 > c.y0) { covered = t; bad.add(`a face is behind the caption at ${t.toFixed(1)} s`); } };
  for (let t = 0; t < D; t += .1) { window.render(t); for (const b of window.TEXTS(t)) { if (b.face) { faces(b, t); continue; } const k = b.id + '|' + b.text, s = seen.get(k) || { ...b, t0: t, n: 0 }; s.n++; seen.set(k, s);
    if (b.caption || b.scenery) continue; const at = ` ("${b.text}" at ${t.toFixed(1)} s)`;
    if (!s.out && (b.x0 < side || b.x1 > W - side || b.y0 < top || b.y1 > bottom)) { s.out = 1; bad.add('text outside the safe area' + at); }
    if (!s.tiny && b.size < short * .026) { s.tiny = 1; bad.add('text too small to read on a phone' + at); }
    const c = window.TEXTS(t).find(q => q.caption); if (!s.hit && c && b.x0 < c.x1 && b.x1 > c.x0 && b.y0 < c.y1 && b.y1 > c.y0) { s.hit = 1; bad.add('text under the caption' + at); } } }
  for (const s of seen.values()) { if (s.caption || s.scenery) continue; const need = .5 + .3 * s.text.trim().split(/\s+/).length, had = s.n * .1; if (had + .1 < need) bad.add(`text gone too fast ("${s.text}": ${had.toFixed(1)} s, needs ${need.toFixed(1)} s)`); }
  for (const id of window.MISSING || []) bad.add(`line ${id} has no scene of its own (the '*' scene is only for trying a style)`);
  const ev = window.EV || [], ok = new Set(['whoosh', 'pop', 'click', 'keystroke', 'marker', 'riser', 'impact', 'chime', 'radar_ping', 'paper', 'data_tick', 'glitch', 'shutter', 'stamp', 'silence']);
  for (const e of ev) if (!ok.has(e.sound) || !(e.t >= 0 && e.t <= D)) bad.add(`sound "${e.sound}" at ${e.t} s: unknown name or outside the video`);
  return { problems: [...bad], texts: [...seen.values()].filter(s => !s.caption).length, events: ev };
}, { W, H });
await browser.close(); closeServer(); console.log(JSON.stringify(r));
