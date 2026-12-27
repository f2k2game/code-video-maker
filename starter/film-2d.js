// A small 2D example: one line, one living place. Replace all of it with the film of this video.
// Every script line needs a scene with its id. s.g = canvas 2D, s.t = seconds, s.u = seconds since the line began, s.k = 0..1 through the line,
// s.at('word') = the second that word is said, s.since('word', 0.4) = 0..1 after it. A long line can hold several pictures: if (s.t < s.at('but')) … else …
import { film, lerp, seg, easeOut, easeInOut, pop, rand } from './stage.js';
const { sin, cos, PI } = Math;
function sea(s, rough = 1) {   // a place that moves by itself: sky, sun, three layers of waves
  const { g, W, H, t } = s, sky = g.createLinearGradient(0, 0, 0, H); sky.addColorStop(0, '#ffcf8b'); sky.addColorStop(.6, '#ff8f7a'); g.fillStyle = sky; g.fillRect(0, 0, W, H); g.fillStyle = '#fff1c9'; g.beginPath(); g.arc(W * .7, H * .3, W * .11, 0, 7); g.fill();
  ['#e0697a', '#8a4f8f', '#3d3f7d'].forEach((c, i) => { if (i === 2) boat(s, rough); g.fillStyle = c; g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 20) g.lineTo(x, H * (.5 + i * .07) + 22 * rough * sin(x * .008 + t * (1.4 + i * .5) + i * 2)); g.lineTo(W, H); g.fill(); });
}
function boat(s, rough) { const { g, W, H, t } = s, x = lerp(W * .3, W * .6, easeInOut(s.k)), y = H * .6 + 22 * rough * sin(x * .008 + t * 2.1); g.save(); g.translate(x, y); g.rotate(.1 * rough * sin(t * 2.1)); g.scale(W / 1080 * 1.6, W / 1080 * 1.6); g.fillStyle = '#7a3b2e'; g.beginPath(); g.moveTo(-90, -20); g.lineTo(90, -20); g.lineTo(60, 30); g.lineTo(-60, 30); g.fill(); g.fillStyle = '#fff6e0'; g.beginPath(); g.moveTo(-4, -190); g.quadraticCurveTo(90 + 14 * sin(t * 5), -110, 80, -34); g.lineTo(-4, -34); g.fill(); g.fillRect(-10, -195, 6, 176); g.restore(); }
film({
  scenes: { l01: s => sea(s, 1) },
  sounds: ({ L }) => [{ t: L[0].start, sound: 'whoosh', gain: .6 }],
});
