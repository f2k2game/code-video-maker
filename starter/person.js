// A cartoon person for 2D films: stands, walks, runs, sits, talks with the voice, blinks, shows feelings, holds things.
// How to use it: guides/people.md. Everything comes from s.t, like the rest of the film. All sizes are parts of the person's height.
// The walk keeps the foot on the ground planted (an idea also used in krishnagoswami52/stickman-skill, MIT; own code here).
import { clamp, lerp, seg, easeInOut, rand } from './stage.js';
const { sin, cos, PI, abs, hypot, sqrt, atan2, round, min, max, floor, sign } = Math;

// where the hands are: [forward, down, bend of the elbow] counted from the shoulder in arm lengths. near = the arm on the viewer's side when turned.
const IDLE = .97, NEAR = [-.13, IDLE, 1], FAR = [.13, IDLE, -1];
const POSES = {
  stand: { near: NEAR, far: FAR },
  hips: { near: [-.14, .6, 1.5], far: [.14, .6, -1.5] },
  wave: { near: NEAR, far: t => [.72 + .16 * sin(t * 11), -.62, 1], hand: 'open' },
  point: { near: NEAR, far: [.97, -.08, .6], hand: 'point' },
  pointUp: { near: NEAR, far: [.62, -.74, 1], hand: 'point' },
  give: { near: NEAR, far: [.82, .3, 1], hand: 'open' },
  shrug: { near: [-.72, .12, -1], far: [.72, .12, 1], hand: 'open', shoulders: .025 },
  cheer: { near: t => [-.56, -.8 - .06 * sin(t * 12), -1], far: t => [.56, -.8 - .06 * sin(t * 12 + 1), 1], hand: 'open' },
  think: { near: [.3, .52, 1], far: [-.06, -.02, 1] },
  hold: { near: [.42, .5, 1], far: [.34, .5, .8] },
  phone: { near: NEAR, far: [.42, .02, 1] },
  explain: { near: t => [-.52 - .05 * sin(t * 2.3), .34 + .08 * sin(t * 3.1), -1], far: t => [.6 + .07 * sin(t * 2.7), .2 + .1 * sin(t * 3.7), 1], hand: 'open' },
  headInHands: { near: [-.12, -.42, -1], far: [.12, -.42, 1] },
};
// brow: up · tilt: + worried, - angry · smile · open mouth · eyes: wide, shut
const MOODS = {
  calm: { smile: .25 }, happy: { brow: .35, smile: 1 }, laugh: { brow: .5, smile: 1, open: .75, shut: 1 }, proud: { brow: .4, smile: .8, shut: .75 }, sad: { tilt: 1, smile: -.8, shut: .25 }, angry: { brow: -.5, tilt: -1.2, smile: -.7 },
  shocked: { brow: 1.2, open: .9, wide: .5 }, scared: { brow: .8, tilt: 1, open: .35, smile: -.6, wide: .4 }, worried: { brow: .3, tilt: .9, smile: -.35 }, sleepy: { brow: -.1, smile: -.05, shut: .65 }, thinking: { brow: .5, tilt: -.3, smile: -.15 }, serious: { brow: -.2, tilt: -.35, smile: -.1 },
};

// 'wave' or [['stand', 0], ['wave', 3.2]]: what it was, what it is now, and how far the change is
const change = (list, t, first, d = .35) => { if (!Array.isArray(list)) return [list ?? first, list ?? first, 1]; let i = 0; while (i + 1 < list.length && t >= list[i + 1][1]) i++; return i ? [list[i - 1][0], list[i][0], easeInOut(seg(t, list[i][1], list[i][1] + d))] : [list[0][0], list[0][0], 1]; };
const named = (kind, all, n) => typeof n === 'object' ? n : all[n] || (() => { throw new Error(`person: there is no ${kind} "${n}". There are: ${Object.keys(all).join(', ')}`); })();
const blinking = (t, seed) => { const i = floor(t / 3.1), b = i * 3.1 + .4 + 2.3 * rand(seed * 977 + i)(); return t > b && t < b + .17 ? sin((t - b) / .17 * PI) : 0; };

// the mouth while a word is said: opens once for every vowel in it, round for o and u
const VOWEL = /[aeiouyáàâãäåéèêëíìîïóòôõöúùûüıæøœаеёиоуыэюяअ-औा-ौ]+/gi;
function speaking(t, words) {
  const w = words.find(q => t >= q.s && t < q.e); if (!w) return null; const v = w.w.normalize('NFC').match(VOWEL) || ['a'], q = seg(t, w.s, w.e) * v.length, x = v[min(v.length - 1, floor(q))].toLowerCase();
  return { open: (/[aàáâãäåаяआा]/.test(x) ? .75 : /[iíìîïeéèêëие]/.test(x) ? .38 : .55) * sin((q % 1) * PI) ** .7, round: /[ouóòôõöúùûüоую]/.test(x) && !/[aeiàáâãäåéèêë]/.test(x) ? 1 : 0 };
}

// steps of a walk: the body is always in the middle of the two feet, so no foot ever slides
function stride({ from, to, start, end, run }, h, t) {
  const dist = abs(to - from), fast = run ?? dist / h / max(.1, end - start) > 1.15, n = max(1, round(dist / h / (fast ? .58 : .33))), m = n + 1, u = seg(t, start, end), q = min(m - 1e-6, m * lerp(u, easeInOut(u), .12)), i = floor(q), f = q - i, P = j => clamp(j, 0, n), X = p => lerp(from, to, p / n);
  const still = u <= 0 || u >= 1, sw = lerp(P(i - 1), P(i + 1), lerp(f, easeInOut(f), .5)), body = (P(i) + lerp(P(i - 1), P(i + 1), f)) / 2, up = still ? 0 : sin(f * PI), hit = P(i + 1) === P(i - 1) ? .5 : 1;
  return { x: X(body), still, fast, dir: sign(to - from) || 1, m, near: X(i % 2 ? sw : P(i)), far: X(i % 2 ? P(i) : sw), upNear: i % 2 ? up * hit : 0, upFar: i % 2 ? 0 : up * hit, u };
}
/** The seconds at which a foot comes down, for the sounds: stepTimes({ from, to, start, end }, h) */
export const stepTimes = (walk, h) => { const { m } = stride(walk, h, walk.start), out = []; for (let k = 1, t = walk.start; k <= m; k++) { while (t < walk.end && m * lerp(seg(t, walk.start, walk.end), easeInOut(seg(t, walk.start, walk.end)), .12) < k - .02) t += .01; out.push(+t.toFixed(2)); } return out; };

// two bones from a to b: the point in the middle (knee, elbow). bend 1 or -1 = the side, smaller = seen from the front
function joint(a, b, l1, l2, bend) { let dx = b[0] - a[0], dy = b[1] - a[1], d = hypot(dx, dy) || 1e-6; const full = (l1 + l2) * .999; if (d > full) { dx *= full / d; dy *= full / d; d = full; b = [a[0] + dx, a[1] + dy]; } const k = (l1 * l1 - l2 * l2 + d * d) / (2 * d), o = sqrt(max(0, l1 * l1 - k * k)) * clamp(bend, -1, 1); return { mid: [a[0] + dx / d * k - dy / d * o, a[1] + dy / d * k + dx / d * o], end: b }; }

/**
 * Draws the person and returns where things are: { x, hand: { near, far }, head, headR, seat, walking }.
 * look: who it is (colours, hair, clothes). act: what it does now: { x, y, h, face, walk, pose, mood, talk, look, lookAt, sit, lift, lean, turn, back, hold, shadow }
 */
export function person(s, look, act) {
  const { g, t } = s, { y, h } = act, A = { skin: '#f2c9a5', hair: '#4a2f27', hairStyle: 'short', top: '#3f7cc4', legs: '#34405e', shoes: '#22242e', line: null, lineWidth: .008, head: .27, wide: .2, thick: 1, sleeves: 'long', eyes: 'dot', shade: .12, seed: 1, ...look };
  if (![y, h, act.walk ? 0 : act.x].every(Number.isFinite)) throw new Error('person: needs numbers for x (or walk), y (the floor) and h (the height)');
  const W = act.walk ? stride(act.walk, h, t) : null, x = W ? W.x : act.x, going = W && !W.still;
  // face: -1 left · 0 to us · 1 right. The body is always drawn turned to the right and mirrored when it faces left.
  const own = act.face ?? (W ? W.dir * .85 : 0), F = W ? lerp(own, W.dir * .85, min(seg(t, act.walk.start - .2, act.walk.start), 1 - seg(t, act.walk.end, act.walk.end + .25))) : own, dir = F < 0 ? -1 : 1, turn = min(1, abs(F));
  const stick = A.kind === 'stick', ink = A.line || (stick ? '#1d1d28' : null), lw = A.lineWidth * (stick ? 1.4 : 1), D = A.head, R = D / 2, legs = (1 - D - .015) * .53, torso = legs * .47 / .53, ankle = stick ? .012 : .034, bone = (legs - ankle) * .5008, arm = torso * .5 + .085, wide = (stick ? .02 : A.wide) * (1 - .25 * turn), sit = clamp(+(act.sit ?? 0)), lift = (act.lift || 0) / h, breath = sin(t * 1.9 + A.seed) * .0035;
  const [p0, p1, pk] = change(act.pose, t, 'stand'), [m0, m1, mk] = change(act.mood, t, 'calm', .25), turnA = act.turn || 0;
  const out = ([a, b]) => { const X = a * dir, c = cos(turnA), q = sin(turnA); return [x + (X * c - b * q) * h, y + (X * q + b * c) * h - lift * h]; }, inn = ([X, Y]) => { const a = (X - x) / h, b = (Y - y) / h + lift, c = cos(-turnA), q = sin(-turnA); return [(a * c - b * q) * dir, a * q + b * c]; };

  // legs
  const apart = (stick ? .05 : A.wide * .27) * (1 - .55 * turn), bob = going ? (W.fast ? .03 : .012) * -(1 - max(W.upNear, W.upFar)) * (W.fast ? -1 : 1) : 0, hipY = lerp(-legs, -(bone + ankle) * .98, sit) - bob + (going ? .014 : 0), hip = [going ? 0 : .004 * sin(t * .8 + A.seed), hipY], reach = bone * 1.998, L = {};
  for (const k of ['near', 'far']) {
    const side = k === 'near' ? -1 : 1, a = [hip[0] + (stick ? 0 : side * apart), hipY]; let fx = W ? (W[k] - x) / h * dir + side * apart : side * apart * 1.15, up = W ? W[k === 'near' ? 'upNear' : 'upFar'] * (W.fast ? .15 : .05) : 0; if (sit) fx = lerp(fx, side * apart * 1.2 + turn * bone * .95, sit);
    if (lift && !W) { fx += side * .02; up += min(.05, lift * .2); }
    const dx = fx - a[0], most = sqrt(max(.0004, reach * reach - dx * dx)), fy = min(-ankle - up, hipY + most), heel = -ankle - fy;   // too far away: the heel comes off the ground
    const j = joint(a, [fx, fy], bone, bone, lerp(-side * .25 * (1 - .7 * sit), -1, turn)); L[k] = { a, ...j, tip: going || lift ? clamp(heel / .11, 0, .9) * (dx < 0 ? 1 : -.35) : 0 };
  }
  // upper body
  const lean = (act.lean || 0) + (going ? (W.fast ? .16 : .035) : 0), up = (px, py) => [hip[0] + px * cos(lean) - py * sin(lean), hipY + px * sin(lean) + py * cos(lean)], P0 = named('pose', POSES, p0), P1 = named('pose', POSES, p1), lifted = lerp(P0.shoulders || 0, P1.shoulders || 0, pk), sh = -torso + .035 - breath - lifted, H = {};
  for (const k of ['near', 'far']) {
    const side = k === 'near' ? -1 : 1, S = up(stick ? 0 : side * wide * .4, sh + .022), foot = W ? (W[k] - x) / h * dir : 0;
    const spot = (P, n) => {
      let q = P[k]; if (typeof q === 'function') q = q(t);
      if (q && typeof n === 'object') return [...inn(q), q[2] ?? -side];   // a place in the picture to reach for
      q = q || POSES.stand[k]; if (going && q[1] === IDLE) return W.fast ? [S[0] + arm * (.18 - foot * 1.5), S[1] + arm * (.52 - max(0, -foot) * .9), 1] : [S[0] - foot * .95 + .01, S[1] + arm * .93, 1];
      return [S[0] + (q[0] + (stick && q[1] < -.3 ? side * .32 : 0)) * arm * (q[1] > .8 ? 1 - .5 * turn : 1), S[1] + q[1] * arm, q[1] > .8 ? lerp(q[2], 1, turn) : q[2]];
    };
    const a = spot(P0, p0), b = spot(P1, p1), e = [0, 1, 2].map(i => lerp(a[i], b[i], pk)), far = hypot(e[0] - S[0], e[1] - S[1]); H[k] = { S, ...joint(S, [e[0], e[1]], arm * .51, arm * .51, e[2]), shape: k === 'far' || ['shrug', 'cheer', 'explain'].includes(p1) ? (pk > .5 ? P1 : P0).hand : null, far };
  }
  const M = {}; for (const k of ['brow', 'tilt', 'smile', 'open', 'wide', 'shut']) M[k] = lerp(named('mood', MOODS, m0)[k] || 0, named('mood', MOODS, m1)[k] || 0, mk);
  const talk = act.talk ? speaking(t, act.talk === true ? s.line.words : act.talk) : null, nod = talk ? .025 * sin(t * 5.3 + A.seed) : 0, neck = up(0, -torso - .012 - breath - lifted * .4), headC = [neck[0] + sin(lean) * R + .012 * turn, neck[1] - R * .93];
  let lk = act.look || [0, 0]; if (act.lookAt) { const q = inn(act.lookAt), a = q[0] - headC[0], b = q[1] - headC[1], d = hypot(a, b) || 1; lk = [a / d * min(1, d * 3), b / d * min(1, d * 3)]; } else lk = [lk[0] * dir, lk[1]];

  // ---- drawing
  const line = (pts, w, c, round_ = 'round') => { g.lineCap = round_; g.lineJoin = 'round'; g.lineWidth = w; g.strokeStyle = c; g.beginPath(); g.moveTo(...pts[0]); for (let i = 1; i < pts.length - 1; i++) { const [p, q, n] = [pts[i - 1], pts[i], pts[i + 1]], a = [p[0] - q[0], p[1] - q[1]], b = [n[0] - q[0], n[1] - q[1]], la = hypot(...a), lb = hypot(...b), open = Math.acos(clamp((a[0] * b[0] + a[1] * b[1]) / (la * lb || 1), -1, 1)); g.arcTo(...q, ...n, min(w * .9, .45 * min(la, lb) * Math.tan(open / 2))); } g.lineTo(...pts.at(-1)); g.stroke(); };
  const limb = (pts, w, c) => { if (ink && !stick) line(pts, w + lw * 2, ink); line(pts, w, c); }, shape = (c, f, thin = 1) => { g.beginPath(); f(); if (c) { g.fillStyle = c; g.fill(); } if (ink) { g.lineWidth = lw * thin; g.strokeStyle = ink; g.lineJoin = g.lineCap = 'round'; g.stroke(); } }, oval = (a, b, rx, ry = rx, r = 0) => g.ellipse(a, b, rx, ry, r, 0, 7), dim = f => { if (!A.shade || stick) return; g.save(); g.beginPath(); f(); g.clip(); g.fillStyle = `rgba(20,10,50,${A.shade})`; return () => g.restore(); };
  const tl = .062 * A.thick, ta = .046 * A.thick, side3 = k => k === 'far' && turn > .3;
  const inHand = k => { const f = act.hold?.[k]; if (!f) return; g.save(); g.translate(...H[k].end); g.scale(dir, 1); g.rotate(-turnA); f(g, dir); g.restore(); };
  function leg(k) {
    const q = L[k], pts = [q.a, q.mid, q.end]; if (stick) { line([...pts, [q.end[0] + (turn > .25 ? .045 : k === 'near' ? -.035 : .035), q.end[1] + (q.tip > 0 ? .02 : 0)]], .02 * A.thick, ink); return; }
    limb(pts, tl, A.shorts ? A.skin : A.legs); if (A.shorts) limb([q.a, [lerp(q.a[0], q.mid[0], .75), lerp(q.a[1], q.mid[1], .75)]], tl * 1.2, A.legs); if (side3(k)) line(pts, tl, `rgba(20,10,50,${A.shade * 1.3})`);
    g.save(); g.translate(...q.end); g.rotate(q.tip); const l = lerp(.036, .062, turn), o = lerp(k === 'near' ? -.012 : .012, .024, turn); shape(A.shoes, () => g.roundRect(o - l, -.014, l * 2, ankle + .014, [.022, .022, .01, .01])); g.restore();
  }
  function hand(k) {
    if (stick) return; const q = H[k], a = atan2(q.end[1] - q.mid[1], q.end[0] - q.mid[0]), r = .03 * (.7 + .3 * A.thick); g.save(); g.translate(...q.end); g.rotate(a); const finger = (b, len) => limb([[r * .3 * cos(b), r * .3 * sin(b)], [cos(b) * len, sin(b) * len]], r * .62, A.skin);
    if (q.shape === 'point') finger(0, r * 2.5); else if (q.shape === 'open') for (const b of [-.75, -.25, .25, .75]) finger(b, r * 1.75); if (q.shape === 'open') finger(k === 'far' ? -1.75 : 1.75, r * 1.45); shape(A.skin, () => oval(r * .2, 0, r)); if (q.shape && ink) { g.fillStyle = A.skin; g.beginPath(); oval(r * .35, 0, r * .85); g.fill(); } g.restore();
  }
  function sleeve(k) {
    const q = H[k]; if (stick) { line([q.S, q.mid, q.end], .02 * A.thick, ink); inHand(k); return; }
    const c = A.coat || A.top; if (A.sleeves === 'long') limb([q.S, q.mid, q.end], ta, c); else { limb([q.S, q.mid, q.end], ta * .88, A.skin); if (A.sleeves !== 'none') limb([q.S, [lerp(q.S[0], q.mid[0], .62), lerp(q.S[1], q.mid[1], .62)]], ta * 1.15, c); }
    if (side3(k)) line([q.S, q.mid, q.end], ta, `rgba(20,10,50,${A.shade * 1.3})`); inHand(k); hand(k);
  }
  function body() {
    if (stick) { line([up(0, 0), up(0, sh + .02), neck], .02 * A.thick, ink); return; }
    const w = wide / 2, b = (A.wide * .5 - .012 + (A.belly || 0) * .5) * (1 - .22 * turn), top = sh - .022, belly = (A.belly || 0) * .5 * (1 + turn), T = () => { g.moveTo(...up(-w * .3, top)); g.bezierCurveTo(...up(-w * .8, top + .004), ...up(-w * 1.02, top + .02), ...up(-w * 1.02, top + .085)); g.lineTo(...up(-b, .02)); g.quadraticCurveTo(...up(0, .045), ...up(b, .02)); g.quadraticCurveTo(...up(b + belly, -torso * .4), ...up(w * 1.02, top + .085)); g.bezierCurveTo(...up(w * 1.02, top + .02), ...up(w * .8, top + .004), ...up(w * .3, top)); g.closePath(); };
    limb([up(0, -torso - .01), up(0, -torso + .05)], .052, A.skin); const parts = [[A.coat || A.top, T]];
    if (A.skirt || A.coat) { const lo = hipY + (legs - ankle) * (A.skirt || .55), kx = [L.near.mid[0], L.far.mid[0], L.near.end[0] * .6, L.far.end[0] * .6], x0 = min(-b - .02, ...kx.map(q => q - .045)), x1 = max(b + .02, ...kx.map(q => q + .045)), sway = .006 * sin(t * 2.2 + A.seed), low = lerp(lo, hipY + .07, sit); parts.unshift([A.coat || A.skirtColor || A.top, () => { g.moveTo(...up(-b, -torso * .28)); g.quadraticCurveTo(-b - .01, hipY, x0 + sway, low); g.quadraticCurveTo((x0 + x1) / 2, low + .022, x1 + sway, low); g.quadraticCurveTo(b + .01, hipY, ...up(b, -torso * .28)); g.closePath(); }]); }
    if (sit > .2 && turn > .3 && (A.skirt || A.coat)) for (const k of ['far', 'near']) { const q = L[k], c = A.coat || A.skirtColor || A.top; limb([q.a, q.mid], tl * 1.3, c); if (side3(k)) line([q.a, q.mid], tl * 1.3, `rgba(20,10,50,${A.shade})`); }   // sitting: the cloth lies over the lap
    if (ink) for (const [, f] of parts) { g.beginPath(); f(); g.lineWidth = lw * 2; g.lineJoin = 'round'; g.strokeStyle = ink; g.stroke(); } for (const [c, f] of parts) { g.fillStyle = c; g.beginPath(); f(); g.fill(); }
    const done = dim(T); if (done) { g.beginPath(); g.moveTo(...up(-w * 1.3, top - .1)); g.lineTo(...up(-w * .45, top - .1)); g.quadraticCurveTo(...up(-w * .75, -torso * .4), ...up(-b * .35, .06)); g.lineTo(...up(-b * 1.4, .06)); g.fill(); done(); }
    if (A.coat) { const m = turn * w * .5; shape(A.top, () => { g.moveTo(...up(m - w * .34, top + .004)); g.lineTo(...up(m, -torso * .42)); g.lineTo(...up(m + w * .34, top + .004)); g.closePath(); }, .7); line([up(m, -torso * .42), up(m, legs * .4)], .005, ink || 'rgba(20,10,50,.3)'); }
    else { g.fillStyle = A.skin; g.beginPath(); oval(...up(turn * .012, top + .001), .034, .017, lean); g.fill(); }
    if (A.stripes) { g.save(); g.beginPath(); T(); g.clip(); for (let q = top + .06; q < .02; q += .062) line([up(-w * 1.3 - belly, q), up(w * 1.3 + belly, q)], .02, A.stripes, 'butt'); g.restore(); if (ink) shape(null, T); }
    if (A.draw?.body) { g.save(); g.translate(...up(turn * w * .3, -torso * .5)); g.rotate(lean); A.draw.body(g, torso, wide); g.restore(); }
  }
  function head() {
    g.save(); g.translate(...headC); g.rotate((act.tilt || 0) + nod + lean * .4); const rx = R * .95, S = A.hairStyle, hc = A.hair, f = turn * .36 * R, back = !!act.back, bald = S === 'bald' || stick && !look.hairStyle;
    if (!bald) {   // hair behind the head
      if (S === 'long') shape(hc, () => { const e = R * 1.55; g.moveTo(-rx * 1.14, -R * .1); g.quadraticCurveTo(-rx * 1.3, e * .7, -rx * (1.05 - .1 * turn), e); g.quadraticCurveTo(0, e * 1.06, rx * (1.05 - .65 * turn), e); g.quadraticCurveTo(rx * (1.3 - .5 * turn), e * .6, rx * (1.12 - .2 * turn), -R * .1); g.closePath(); });
      if (S === 'bob') shape(hc, () => { g.moveTo(-rx * 1.12, -R * .1); g.quadraticCurveTo(-rx * 1.32, R * .6, -rx * 1.05, R * .92); g.quadraticCurveTo(0, R * .8, rx * (1.05 - .5 * turn), R * .92); g.quadraticCurveTo(rx * (1.32 - .5 * turn), R * .6, rx * (1.12 - .1 * turn), -R * .1); g.closePath(); });
      if (S === 'bun' && !['helmet', 'beanie', 'top'].includes(A.hat)) shape(hc, () => oval(-R * .55 * turn, -R * 1.18, R * .4)); if (S === 'ponytail') { const w = .09 * sin(t * (going ? 9 : 2)); shape(hc, () => { g.moveTo(-rx * .7, -R * .62); g.quadraticCurveTo(-R * 1.75, -R * .6, -R * (1.5 + w), R * .55); g.quadraticCurveTo(-R * 1.25, R * .3, -rx * .85, -R * .05); g.closePath(); }); }
      if (S === 'curly') for (let i = 0; i < 9; i++) { const a = PI * (.93 + i * .143); shape(hc, () => oval(cos(a) * R * 1.02, sin(a) * R * 1.0, R * .33)); }
    }
    const ears = !stick && (bald || ['short', 'spiky', 'curly', 'bun', 'ponytail'].includes(S)); if (ears && turn < .45) shape(A.skin, () => oval(rx * (1 - .1 * turn), R * .12, R * .15, R * .19));
    shape(stick ? A.fill ?? '#fff' : A.skin, () => oval(0, 0, rx, R)); const done = dim(() => oval(0, 0, rx, R)); if (done) { g.globalAlpha *= .8; g.beginPath(); g.rect(-R * 2, -R * 2, R * 4, R * 4); oval(R * .22, -R * .12, rx * 1.02, R * 1.04); g.fill('evenodd'); done(); }
    if (ears) shape(A.skin, () => oval(-rx * (1 - .62 * turn), R * .12, R * .15, R * .19));
    if (!back) face(f, rx);
    if (!bald) {   // hair in front
      const crown = () => { if (S === 'spiky') { for (let i = 0; i <= 12; i++) { const a = PI * (1.0 + i / 12), q = R * (i % 2 ? 1.36 : 1.02); i ? g.lineTo(cos(a) * q * .97, sin(a) * q + R * .02) : g.moveTo(-rx * 1.06, R * .05); } g.lineTo(rx * 1.05, -R * .05); } else { g.moveTo(-rx * 1.08, R * .12); g.bezierCurveTo(-rx * 1.2, -R * 1.42, rx * 1.2, -R * 1.42, rx * 1.03, -R * .1); } };
      if (back) shape(hc, () => { crown(); g.bezierCurveTo(rx * 1.05, R * .8, -rx * 1.05, R * .8, -rx * 1.08, R * .12); });
      else shape(hc, () => { crown(); const side = lerp(-rx * .86, -rx * .38, turn), len = S === 'long' ? 1.0 : S === 'bob' ? .72 : .06; if (len > .5) { g.quadraticCurveTo(rx * .93, -R * .42, f + R * .5, -R * .55); g.quadraticCurveTo(f - R * .1, -R * .36, side + R * .2, -R * .5); g.quadraticCurveTo(side + R * .02, R * .1, side - R * .06, R * len); g.lineTo(-rx * 1.12, R * len); g.closePath(); return; } if (S === 'bun' || S === 'ponytail') g.bezierCurveTo(rx * .7, -R * .75, side + R * .5, -R * .8, side, -R * .02); else { g.quadraticCurveTo(rx * .93, -R * .42, f + R * .5, -R * .55); g.quadraticCurveTo(f - R * .1, -R * .36, side + R * .12, -R * .52); g.quadraticCurveTo(side + R * .06, -R * .2, side, R * .06); } g.closePath(); });
    }
    if (!back) brows(f);
    if (A.hat) hat(rx); if (A.draw?.head) A.draw.head(g, R); g.restore();
  }
  function face(f, rx) {
    const c = A.faceColor || (stick ? ink : '#2a1c28'), eye = [f - R * .35 * (1 - .12 * turn), f + R * .35 * (1 - .34 * turn)], ey = R * .02 + lk[1] * R * .07, big = A.eyes === 'big', shut = max(blinking(t, A.seed), M.shut), mx = f * 1.06 + lk[0] * R * .03, my = R * .47;
    if (A.beard) { g.save(); g.beginPath(); oval(0, 0, rx * 1.015, R * 1.015); g.clip(); g.fillStyle = A.beard === true ? A.hair : A.beard; g.beginPath(); g.moveTo(-rx * 1.1, -R * .02); g.quadraticCurveTo(f - R * .62, R * .36, f - R * .36, R * .26); g.quadraticCurveTo(f, R * .16, f + R * .36, R * .26); g.quadraticCurveTo(f + R * .6, R * .36, rx * 1.1, R * .02); g.lineTo(rx * 1.1, R * 1.2); g.lineTo(-rx * 1.1, R * 1.2); g.fill(); g.restore(); if (ink) shape(null, () => oval(0, 0, rx, R)); }
    if (!stick && A.cheeks !== false && M.smile > .3) { g.fillStyle = `rgba(235,90,90,${.2 * M.smile})`; for (const i of [0, 1]) { g.beginPath(); oval(eye[i] + (i ? 1 : -1) * R * .13, R * .3, R * .15, R * .1); g.fill(); } }
    eye.forEach((e, i) => { const k = i ? 1 - .22 * turn : 1, px = lk[0] * R * (big ? .09 : .07);
      if (shut > .7) line(M.smile > .5 ? [[e - R * .13 * k, ey + R * .05], [e, ey - R * .05], [e + R * .13 * k, ey + R * .05]] : [[e - R * .13 * k, ey + R * .02], [e + R * .13 * k, ey + R * .02]], R * .065, c);
      else if (big) { const ry = R * .235 * (1 + M.wide * .35) * (1 - shut * .75); g.fillStyle = '#fff'; g.beginPath(); oval(e, ey, R * .185 * k, ry); g.fill(); g.lineWidth = R * .04; g.strokeStyle = c; g.stroke(); g.save(); g.beginPath(); oval(e, ey, R * .185 * k, ry); g.clip(); g.fillStyle = c; g.beginPath(); oval(e + px, ey + lk[1] * R * .06, R * .1 * (1 - M.wide * .3)); g.fill(); g.fillStyle = '#fff'; g.beginPath(); oval(e + px + R * .03, ey + lk[1] * R * .06 - R * .04, R * .03); g.fill(); g.restore(); }
      else { g.fillStyle = c; g.beginPath(); oval(e + px, ey, R * .075 * (1 + M.wide * .3), R * .12 * (1 + M.wide * .5) * (1 - shut * .8)); g.fill(); } });

    if (!stick && A.nose !== false) line(turn > .25 ? [[f + R * .1, R * .08], [f + R * (.12 + .16 * turn), R * .25], [f + R * .06, R * .25]] : [[f - R * .04, R * .23], [f + R * .05, R * .23]], R * .05, 'rgba(90,40,30,.55)');
    const open = max(talk ? talk.open : 0, talk ? M.open * .3 : M.open), w = R * lerp(.27, .15, talk?.round || (M.wide > .3 && !talk ? .8 : 0)) * (1 - .15 * turn), cv = M.smile * R * .14;
    if (open > .08) { const o = open * R * .3, T = () => { g.moveTo(mx - w, my - cv * .7); g.quadraticCurveTo(mx, my + cv * .2 - o * (M.smile > .4 ? .1 : .75), mx + w, my - cv * .7); g.bezierCurveTo(mx + w, my + o * 1.25, mx - w, my + o * 1.25, mx - w, my - cv * .7); g.closePath(); }; g.beginPath(); T(); g.fillStyle = '#5b1a2a'; g.fill(); g.save(); g.clip(); g.fillStyle = '#e2737c'; g.beginPath(); oval(mx, my + o * 1.05, w * .75, o * .5); g.fill(); g.restore(); g.lineWidth = R * .05; g.lineJoin = 'round'; g.strokeStyle = c; g.beginPath(); T(); g.stroke(); }
    else { g.lineCap = 'round'; g.lineWidth = R * .065; g.strokeStyle = c; g.beginPath(); g.moveTo(mx - w, my - cv * .6); g.quadraticCurveTo(mx, my + cv * 1.3, mx + w, my - cv * .6); g.stroke(); }
    if (A.glasses) { const gc = A.glasses === true ? '#2b2b38' : A.glasses; g.fillStyle = 'rgba(255,255,255,.16)'; g.strokeStyle = gc; g.lineWidth = R * .055; eye.forEach((e, i) => { g.beginPath(); oval(e, ey, R * .27 * (i ? 1 - .2 * turn : 1), R * .27); g.fill(); g.stroke(); }); line([[eye[0] + R * .27, ey], [eye[1] - R * .27 * (1 - .2 * turn), ey]], R * .05, gc); line([[eye[0] - R * .27, ey], [-rx * (1 - .55 * turn), ey + R * .02]], R * .05, gc); }
  }
  function brows(f) { const by = -R * (A.eyes === 'big' ? .36 : .25) - M.brow * R * .1, c = A.brows || (stick ? ink : bright(A.hair) ? '#6b5a4a' : A.hair);
    for (const i of [0, 1]) { const o = i ? 1 : -1, e = f + o * R * .35 * (1 - (i ? .34 : .12) * turn), bw = R * .15 * (i ? 1 - .22 * turn : 1); line([[e - bw, by - o * M.tilt * R * .07], [e + bw, by + o * M.tilt * R * .07]], R * .07, c); } }
  function hat(rx) {
    const c = A.hatColor || '#c9443a', y0 = -R * .42, dome = q => { g.moveTo(-rx * 1.12, y0); g.bezierCurveTo(-rx * 1.16, -R * q, rx * 1.16, -R * q, rx * 1.12, y0); g.closePath(); };
    if (A.hat === 'cap') { shape(c, () => dome(1.62)); shape(c, () => g.roundRect(lerp(-rx * .8, rx * .35, turn), y0 - R * .1, rx * lerp(1.6, 1.35, turn), R * .19, R * .09)); g.fillStyle = 'rgba(20,10,40,.25)'; g.fill(); }
    else if (A.hat === 'beanie') { shape(c, () => dome(1.75)); shape(c, () => oval(0, -R * 1.42, R * .2)); shape(c, () => g.roundRect(-rx * 1.18, y0 - R * .14, rx * 2.36, R * .3, R * .13)); }
    else if (A.hat === 'top') { shape(c, () => g.roundRect(-rx * .82, -R * 1.95, rx * 1.64, R * 1.5, R * .08)); g.fillStyle = A.hatBand || 'rgba(255,255,255,.25)'; g.fillRect(-rx * .8, -R * .82, rx * 1.6, R * .2); shape(c, () => g.roundRect(-rx * 1.5, y0 - R * .1, rx * 3, R * .17, R * .08)); }
    else if (A.hat === 'crown') shape(A.hatColor || '#f2c14e', () => { g.moveTo(-rx * .85, y0 - R * .1); [[-.95, 1.35], [-.45, .95], [0, 1.5], [.45, .95], [.95, 1.35], [.85, .52]].forEach(q => g.lineTo(rx * q[0], -R * q[1])); g.closePath(); });
    else if (A.hat === 'helmet') { shape(c, () => dome(1.8)); shape(c, () => g.roundRect(-rx * 1.3, y0 - R * .08, rx * 2.6, R * .17, R * .08)); }
    else throw new Error(`person: there is no hat "${A.hat}". There are: cap, beanie, top, crown, helmet (or draw one with draw.head)`);
  }

  g.save(); if (act.shadow !== false && abs(turnA) < .5) { g.fillStyle = typeof act.shadow === 'string' ? act.shadow : 'rgba(20,10,40,.2)'; g.beginPath(); g.ellipse(x, y, h * (.13 + (W?.fast ? .03 : 0)) * max(.4, 1 - lift), h * .018 * max(.4, 1 - lift), 0, 0, 7); g.fill(); }
  g.translate(x, y - lift * h); g.rotate(turnA); g.scale(h * dir, h);
  if (A.draw?.back) { g.save(); g.translate(...up(0, -torso * .6)); A.draw.back(g, torso, wide); g.restore(); }
  if (act.back) { sleeve('near'); sleeve('far'); leg('far'); leg('near'); body(); head(); }
  else { const front = turn < .3; if (!front) sleeve('far'); leg('far'); leg('near'); body(); const high = k => H[k].end[1] < neck[1] + .02; for (const k of front ? ['near', 'far'] : ['near']) if (!high(k)) sleeve(k); head(); for (const k of front ? ['near', 'far'] : ['near']) if (high(k)) sleeve(k); }
  g.restore();
  const c = out(headC); s.face?.(c[0], c[1], R * h * .8);
  return { x, hand: { near: out(H.near.end), far: out(H.far.end) }, head: c, headR: R * h, seat: y - h * (bone + ankle - .03), walking: !!going };
}
const bright = c => { const m = /^#([0-9a-f]{6})$/i.exec(c); if (!m) return false; const n = parseInt(m[1], 16); return (n >> 16) * .3 + (n >> 8 & 255) * .59 + (n & 255) * .11 > 190; };
