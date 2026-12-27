// A small 3D example with three.js: one line, one living place. Replace all of it with the film of this video.
// Build objects once in setup(); in each scene only move things and the camera, always from s.t. See film-2d.js for what `s` holds.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { film, lerp, seg, easeOut, easeInOut, pop, rand } from './stage.js';
const { sin, cos, PI } = Math, O = {}, mat = (color, o = {}) => new THREE.MeshStandardMaterial({ color, roughness: .8, ...o });
const mesh = (geo, m, x = 0, y = 0, z = 0) => { const q = new THREE.Mesh(geo, m); q.position.set(x, y, z); q.castShadow = q.receiveShadow = true; return q; };
// sharp text on a 3D object: a sign, a label, a screen
const sign = (s, w, h, bg = '#fff8e8', fg = '#20303a') => { const c = document.createElement('canvas'); c.width = 1024; c.height = Math.round(1024 * h / w); const g = c.getContext('2d'); g.fillStyle = bg; g.fillRect(0, 0, c.width, c.height); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle'; let z = c.height * .6; do { g.font = `900 ${z}px Arial, sans-serif`; z -= 4; } while (g.measureText(s).width > 940); g.fillText(s, 512, c.height / 2); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: .7 })); };
function setup(S) {
  const scene = S.scene = new THREE.Scene(), cam = S.camera = new THREE.PerspectiveCamera(45, S.W / S.H, .05, 200); O.cam = cam; scene.background = new THREE.Color('#9fd3ee'); scene.fog = new THREE.Fog('#cfe8f2', 18, 60);
  const sun = new THREE.DirectionalLight('#fff0d2', 2.8); sun.position.set(5, 9, 6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, far: 40 }); sun.shadow.normalBias = .03; scene.add(sun, new THREE.HemisphereLight('#eaf6ff', '#8f7a5a', 1.3));
  const ground = mesh(new THREE.PlaneGeometry(120, 120), mat('#86b867')); ground.rotation.x = -PI / 2; scene.add(ground); const r = rand(4);
  for (let i = 0; i < 26; i++) { const t = new THREE.Group(), x = (r() - .5) * 30, z = -4 - r() * 16, h = .8 + r(); t.add(mesh(new THREE.CylinderGeometry(.12, .18, h, 10), mat('#7a5638'), 0, h / 2)); for (let k = 0; k < 4; k++) t.add(mesh(new THREE.IcosahedronGeometry(.6 + r() * .4, 1), mat(['#4f9148', '#66a854'][k % 2]), (r() - .5) * .8, h + .4 + r() * .7, (r() - .5) * .8)); t.position.set(x, 0, z); scene.add(t); }
  const w = O.windmill = new THREE.Group(); w.add(mesh(new THREE.CylinderGeometry(.55, .9, 3, 24), mat('#f6eedd'), 0, 1.5)); w.add(mesh(new THREE.ConeGeometry(.75, .8, 24), mat('#c8492f'), 0, 3.4)); w.add(mesh(new RoundedBoxGeometry(.5, .95, .1, 3, .04), mat('#7a4a2a'), 0, .5, .86)); O.sails = new THREE.Group(); O.sails.position.set(0, 2.9, .8); for (let i = 0; i < 4; i++) { const b = mesh(new RoundedBoxGeometry(.34, 1.7, .05, 2, .02), mat('#fffaf0'), 0, .95), a = new THREE.Group(); a.add(b); a.rotation.z = i * PI / 2; O.sails.add(a); } w.add(O.sails); scene.add(w);
}
const look = (p, l, fov = 45) => { O.cam.fov = fov; O.cam.position.set(...p); O.cam.lookAt(...l); O.cam.updateProjectionMatrix(); };
film({
  three: true, setup,
  scenes: { l01: s => { O.sails.rotation.z = s.t * 1.6; const k = easeInOut(s.k); look([lerp(3.4, 1.6, k), 1.7, lerp(8, 6.4, k)], [0, 1.9, 0]); } },
  sounds: ({ L }) => [{ t: L[0].start, sound: 'whoosh', gain: .6 }],
});
