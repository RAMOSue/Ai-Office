// The EditR crew: Runard's own chibis, rebuilt from his character art (Downloads/EditR Team).
// Everything is modeled from primitives and animated procedurally. One build function per character, at the bottom.
import * as THREE from 'three';
import { CSS2DObject } from '../vendor/addons/CSS2DRenderer.js';
import { RoundedBoxGeometry } from '../vendor/addons/RoundedBoxGeometry.js';
import { textTexture } from './textures.js';
import { DISPLAY, BODY } from './brand.js';

// ---------------------------------------------------------------- materials & helpers
const cache = new Map();
const m = (color, rough = 0.6, extra = {}) => {
  const key = color + '|' + rough + '|' + JSON.stringify(extra);
  if (!cache.has(key)) cache.set(key, new THREE.MeshStandardMaterial({ color, roughness: rough, ...extra }));
  return cache.get(key);
};
const glowM = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, toneMapped: false, transparent: opacity < 1, opacity });
function mesh(geo, material, parent, pos = [0, 0, 0], scale = null, rot = null) {
  const o = new THREE.Mesh(geo, material);
  o.castShadow = true;
  o.position.set(...pos);
  if (scale) o.scale.set(...scale);
  if (rot) o.rotation.set(...rot);
  parent.add(o); return o;
}
const S = (r, w = 24, h = 18) => new THREE.SphereGeometry(r, w, h);
const CAP = (r, len, seg = 14) => new THREE.CapsuleGeometry(r, len, 6, seg);
const CYL = (rt, rb, h, seg = 24, open = false) => new THREE.CylinderGeometry(rt, rb, h, seg, 1, open);
const BOX = (w, h, d, r = 0.01) => new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4, d / 2 - 1e-4));
const TOR = (r, t, arc = Math.PI * 2, rs = 10, ts = 28) => new THREE.TorusGeometry(r, t, rs, ts, arc);
const UP = new THREE.Vector3(0, 1, 0);

// printed text for badges, caps and headbands
const texCache = new Map();
function words(text, { fg = '#fff', bg = null, w = 512, h = 128, font = DISPLAY, size = 0.74, glow = 0, border = null } = {}) {
  const key = [text, fg, bg, w, h, font, size, glow, border].join('|');
  if (texCache.has(key)) return texCache.get(key);
  const t = textTexture((g, W, H) => {
    if (bg) { g.fillStyle = bg; g.fillRect(0, 0, W, H); }
    if (border) { g.strokeStyle = border; g.lineWidth = H * 0.08; g.strokeRect(H * 0.05, H * 0.05, W - H * 0.1, H - H * 0.1); }
    g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = `${Math.round(H * size)}px ${font}`;
    if (glow) { g.shadowColor = fg; g.shadowBlur = glow; }
    g.fillText(text, W / 2, H / 2 + H * 0.05, W * 0.92);
  }, w, h);
  texCache.set(key, t); return t;
}
const decalMat = (tex, lit = false) => lit
  ? new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, toneMapped: false, polygonOffset: true, polygonOffsetFactor: -4 })
  : new THREE.MeshStandardMaterial({ map: tex, transparent: true, depthWrite: false, roughness: 0.55, polygonOffset: true, polygonOffsetFactor: -4 });
function decal(parent, tex, w, h, pos, rot = [0, 0, 0], lit = false) {
  const o = new THREE.Mesh(new THREE.PlaneGeometry(w, h), decalMat(tex, lit));
  o.position.set(...pos); o.rotation.set(...rot); parent.add(o); return o;
}
// a strip of print that hugs a sphere (cap fronts) or a cylinder (headbands, beanie cuffs)
function domePrint(parent, r, tex, phiW, theta0, thetaW, pos = [0, 0, 0], scale = null, rot = null) {
  return mesh(new THREE.SphereGeometry(r, 32, 6, Math.PI / 2 - phiW / 2, phiW, theta0, thetaW), decalMat(tex), parent, pos, scale, rot);
}
function bandPrint(parent, r, h, tex, w, pos = [0, 0, 0], rot = null, scale = null) {
  return mesh(new THREE.CylinderGeometry(r, r, h, 32, 1, true, -w / 2, w), decalMat(tex), parent, pos, scale, rot);
}
function star(r = 0.05, inner = 0.45, depth = 0.01) {
  const s = new THREE.Shape();
  for (let i = 0; i < 10; i++) { const a = Math.PI / 2 + i * Math.PI / 5, k = i % 2 ? r * inner : r; i ? s.lineTo(Math.cos(a) * k, Math.sin(a) * k) : s.moveTo(Math.cos(a) * k, Math.sin(a) * k); }
  return new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false });
}
function heartGeo(r = 0.05, depth = 0.02) {
  const s = new THREE.Shape(), k = r / 10;
  s.moveTo(0, -9 * k); s.bezierCurveTo(-12 * k, -2 * k, -10 * k, 8 * k, -5 * k, 8 * k); s.bezierCurveTo(-2 * k, 8 * k, 0, 6 * k, 0, 4 * k);
  s.bezierCurveTo(0, 6 * k, 2 * k, 8 * k, 5 * k, 8 * k); s.bezierCurveTo(10 * k, 8 * k, 12 * k, -2 * k, 0, -9 * k);
  return new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: k, bevelThickness: k, bevelSegments: 2 });
}
// soft-edged mask for stubble: fades in under the cheeks, thickest along the jaw, gone at the ears
let _stubble = null;
function stubbleMap() {
  if (_stubble) return _stubble;
  _stubble = textTexture((g, w, h) => {
    const img = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const u = x / (w - 1), v = 1 - y / (h - 1); // v: 0 top of patch, 1 bottom
      const side = Math.min(1, Math.min(u, 1 - u) / 0.28), top = Math.min(1, Math.max(0, (v - 0.12) / 0.5));
      const mid = 1 - 0.55 * Math.exp(-(((u - 0.5) / 0.16) ** 2) - (((v - 0.3) / 0.2) ** 2)); // keep the mouth area lighter
      const n = 1;
      const a = Math.max(0, side * side * (3 - 2 * side) * top * mid * n) * 255;
      const i = (y * w + x) * 4; img.data[i] = img.data[i + 1] = img.data[i + 2] = a; img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  }, 128, 64);
  _stubble.colorSpace = THREE.NoColorSpace;
  return _stubble;
}
// a cone/capsule pointing along dir, base at the origin
function along(geo, len) { geo.translate(0, len / 2, 0); return geo; }
function point(o, dir) { o.quaternion.setFromUnitVectors(UP, dir.clone().normalize()); return o; }

// ---------------------------------------------------------------- body plan
const HIP = 0.3, HEAD_Y = 0.9, HEAD_R = 0.29, SHOULDER_Y = 0.555, SHOULDER_X = 0.19, ARM = 0.2;
const HEAD_S = [1.05, 0.95, 0.98];
const TORSO = [[0, 0], [0.16, 0.004], [0.186, 0.05], [0.19, 0.15], [0.18, 0.25], [0.155, 0.32], [0.1, 0.365], [0, 0.375]];
const TORSO_Y = 0.24;
const torsoR = y => { // radius of the torso at height y (body space)
  const v = y - TORSO_Y;
  for (let i = 1; i < TORSO.length; i++) if (v <= TORSO[i][1]) { const [r0, y0] = TORSO[i - 1], [r1, y1] = TORSO[i]; return r0 + (r1 - r0) * (v - y0) / (y1 - y0 || 1); }
  return 0;
};
const lathe = (pts, seg = 44, phi0 = 0, phiL = Math.PI * 2) => new THREE.LatheGeometry(new THREE.SplineCurve(pts.map(([x, y]) => new THREE.Vector2(x, y))).getPoints(30), seg, phi0, phiL);

// One look per agent: who they are in Runard's art. color is the name-tag color, top is where the tag floats.
export const LOOKS = {
  manager:      { what: 'The Boss, in a white and gold tux', color: '#E8C873', skin: 0xf0b48c, size: 1.04, top: 1.36, fx: ['✦', '❦'], fxColor: ['#ffd36b', '#ff4d5e'] },
  strategist:   { what: 'Purple blazer, STRATEGIST cap, always has a plan', color: '#9B6BFF', skin: 0xeeb08a, size: 0.97, top: 1.4, fx: ['♞', '➚', '♟'], fxColor: ['#c9a2ff', '#ff6b8a', '#8fa8ff'] },
  researcher:   { what: 'Explorer with a magnifying glass and a mint lab coat', color: '#7FE0B0', skin: 0xf2b993, size: 0.95, top: 1.46, fx: ['?', '🔍', '!'], fxColor: ['#7dffb2', '#ff8fa0', '#fff3a8'] },
  hookwriter:   { what: 'HOOK beanie, puffer jacket, star eyes', color: '#FFB020', skin: 0xf0b088, size: 0.97, top: 1.44, fx: ['💡', '!', '✦'], fxColor: ['#fff1a8', '#ffb020', '#ffd36b'], walk: 'bounce' },
  scriptwriter: { what: 'Poet in a velvet coat, scarf and round glasses', color: '#8C7CFF', skin: 0xf2b993, size: 0.96, top: 1.38, fx: ['❝', '✎', '❞'], fxColor: ['#ffffff', '#d8d0ff', '#ffffff'] },
  visual:       { what: 'Fiery director with two megaphones', color: '#FF4B3A', skin: 0xf0a684, size: 0.98, top: 1.44, fx: ['🔥', '🎬', '✸'], fxColor: ['#ff7a3a', '#ffffff', '#ffd36b'] },
  audio:        { what: 'Headphones on, vibing to every beat', color: '#2FD4C3', skin: 0xf0b48c, size: 0.97, top: 1.4, fx: ['♪', '♫', '♬'], fxColor: ['#7ef7ff', '#ffd27a', '#ffffff'], walk: 'groove' },
  editor:       { what: 'EDITOR headband, black tracksuit, laptop always open', color: '#FF3B4E', skin: 0xeda983, size: 0.98, top: 1.42, fx: ['✂', '▶', '◼'], fxColor: ['#6dff8e', '#ffffff', '#ff4b5e'] },
  reviewer:     { what: 'Pinstripe suit, arms crossed, judges every frame', color: '#9BFF3A', skin: 0xeeb08a, size: 0.96, top: 1.38, fx: ['✓', '✗', '✓'], fxColor: ['#ffe0b8', '#ffb8a8', '#b6ff6a'] },
  lover:        { what: 'The Lover: romantic gentleman and hype man', color: '#FF4D7E', skin: 0xf0ad86, size: 1.0, top: 1.42, fx: ['♥', '❤', '✦'], fxColor: ['#ff4d6d', '#ff8fb0', '#ffd36b'], walk: 'strut' },
  webdev:       { what: 'Web Developer: sleepy, caffeinated coder', color: '#35E0FF', skin: 0xeeb08a, size: 0.95, top: 1.44, fx: ['</>', '{ }', '☕'], fxColor: ['#7ef7ff', '#c7f9ff', '#ffe0b8'] },
};

const LINES = {
  manager: { start: 'Quiet on set! 🎬', wrap: "That's a wrap, team! 🥂", poke: ['Got a brief for me?', 'Hook in 3 seconds!', 'Back to work, team 😄', 'Careful, this tux is white!', 'Boss business only 😎'], drop: ['Hey! I run this place!', 'My coffee! ☕', 'Not the suit!'] },
  strategist: { start: 'I already have a plan. ♟', wrap: 'Checkmate. 😏', poke: ['Three moves ahead.', 'Trust the plan.', 'Hmm, a bold move.', 'Who touched my whiteboard?'], drop: ['Calculated. Mostly.', 'Plan B!', 'Knight to E4!'] },
  researcher: { start: 'Ooh, a new mystery! 🔍', wrap: 'Fascinating results!', poke: ['Hmm? A clue?', '*squints through glass*', 'Interesting...', 'I need a sample of that.'], drop: ['Field notes: I fell.', 'Whoa!', 'For science!'] },
  hookwriter: { start: 'IDEA INCOMING! 💡', wrap: 'That hook SLAPS! 🔥', poke: ['Wait wait, new hook!', 'Stop the scroll!', 'Hehe! 🤩', "That's the hook!!"], drop: ['WHEEE!', 'Do it again!', 'Plot twist!'] },
  scriptwriter: { start: 'And so, it begins... ✒️', wrap: 'A masterpiece. *sniff*', poke: ['*sigh* My muse...', 'Mid-sentence, please!', 'So poetic.', 'Words are hard 🥲'], drop: ['How dramatic!', 'Alas!', 'My manuscript!'] },
  visual: { start: 'ACTION!! 📣', wrap: "CUT! That's perfect!", poke: ['NOT NOW, ROLLING!', 'Who touched my lens?!', 'MORE LIGHT!', 'Again! From the top!'], drop: ['That was a crane shot!', 'CUT! CUT!', 'Nice angle...'] },
  audio: { start: 'Mic check, one two 🎧', wrap: 'Drop the beat! 🎶', poke: ['*nods to the beat*', 'Hear that? Fire.', 'Turn it up! 🔊', 'Shh, mixing.'], drop: ['Bass drop!', 'Record scratch!', 'Wub wub!'] },
  editor: { start: 'Timeline open. ✂️', wrap: 'Exported! 🎞', poke: ['One more cut...', 'Who moved my playhead?', 'Ctrl+Z! Ctrl+Z!', 'Rendering, do not touch!'], drop: ['Hard cut!', 'Jump cut!', 'Glitch effect!'] },
  reviewer: { start: 'Show me the numbers.', wrap: 'Fine. 8 out of 10.', poke: ['Rejected.', 'Hmph.', 'I am watching.', 'That will cost you a point.'], drop: ['Unacceptable!', 'Noted. Negatively.', '-2 points!'] },
  lover: { start: 'Let’s go team! 💕', wrap: 'Drinks on me! 🥂', poke: ['Hey there, gorgeous 😉', 'Rose for you? 🌹', 'Love you guys!', '*winks*'], drop: ['Ta-daa! 💃', 'Smooth landing 😎', 'Again, darling!'] },
  webdev: { start: 'Deploying... after coffee ☕', wrap: 'Shipped to prod 🚀', poke: ['Five more minutes... 😴', 'It works on my machine.', 'Need. Coffee.', 'Is it Friday yet?'], drop: ['404: floor not found', '*yawns* whoa', 'Segfault!'] },
};
const SPAM_LINES = ['Okay okay! 😵', 'Stoppp 🙈', "I'm dizzy!"];
const any = list => list[Math.floor(Math.random() * list.length)];

export class Chibi {
  constructor(id, name, scene) {
    this.id = id; this.name = name;
    this.look = LOOKS[id]; this.lines = LINES[id];
    this.root = new THREE.Group();
    this.root.userData.chibi = this;
    scene.add(this.root);
    this.props = [];
    this.build();
    this.makeLabels();
    // behaviour state
    this.state = 'idle';        // idle | walk | sit | held | fall
    this.activity = 'stand';    // stand | type | drink | browse | look | think | sit | celebrate | sad | wait | inspect | serve | gift | dance | cheer | sleep | pose | shoot
    this.path = []; this.onArrive = null;
    this.speed = 1.45;
    this.facing = 0; this.targetFacing = 0;
    this.seatY = 0;
    this.phase = Math.random() * 10;
    this.blinkT = 2 + Math.random() * 3;
    this.sq = 1; this.sqV = 0;           // squash spring
    this.jumpY = 0; this.jumpV = 0;
    this.expr = 'base'; this.exprT = 0;
    this.pokes = []; this.spin = 0;
    this.vy = 0;
    this.drinkT = 0;
  }

  // ---------------------------------------------------------------- the rig shared by everyone
  build() {
    const L = this.look;
    this.skin = m(L.skin, 0.55);
    this.root.scale.setScalar(L.size);
    this.body = new THREE.Group(); this.root.add(this.body);
    this.hip = new THREE.Group(); this.hip.position.y = HIP; this.body.add(this.hip);
    this.legs = [-1, 1].map(side => { const g = new THREE.Group(); g.position.x = side * 0.085; this.hip.add(g); return g; });
    this.arms = [-1, 1].map(side => {
      const g = new THREE.Group(); g.position.set(side * SHOULDER_X, SHOULDER_Y, 0); g.userData.side = side; this.body.add(g);
      const hand = new THREE.Group(); hand.position.y = -ARM; g.add(hand); g.userData.hand = hand;
      return g;
    });
    this.head = new THREE.Group(); this.head.position.y = HEAD_Y; this.body.add(this.head);
    this.skull = mesh(S(HEAD_R, 40, 30), this.skin, this.head, [0, 0, 0], HEAD_S);
    for (const sx of [-1, 1]) mesh(S(0.058, 14, 10), this.skin, this.head, [sx * 0.296, -0.03, -0.01], [0.5, 0.85, 0.75]); // ears
    this.noseAt = [0, -0.055];
    this.ears = []; this.fxT = 0;
    this[this.id]();
    this.nose = this.onFace(S(0.034, 16, 12), this.skin, 0, -0.055, -0.012, [1.15, 0.85, 0.9]); this.nose.castShadow = true;
    this.face();
  }

  // a point on the face, with the rotation that lies flat on it. x, y in head space, lift pushes it out
  on(x, y, lift = 0.004) {
    const [sx, sy, sz] = HEAD_S, R = HEAD_R, k = 1 - (x / (R * sx)) ** 2 - (y / (R * sy)) ** 2;
    const z = Math.sqrt(Math.max(0.01, k)) * R * sz;
    const n = new THREE.Vector3(x / (sx * sx), y / (sy * sy), z / (sz * sz)).normalize();
    const p = new THREE.Vector3(x, y, z).addScaledVector(n, lift);
    const e = new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), n));
    return [p.toArray(), null, [e.x, e.y, e.z]];
  }
  onFace(geo, mat, x, y, lift, scale, extraRotZ = 0) {
    const [p, , r] = this.on(x, y, lift);
    const o = mesh(geo, mat, this.head, p, scale, r); o.rotation.z += extraRotZ; o.castShadow = false; return o;
  }

  // the face: eyes, brows, mouth and facial hair, all from the look's face settings
  face() {
    const F = { eyes: 'normal', brows: 'calm', mouth: 'smile', ...this.F };
    const dark = m(0x1d1412, 0.35), brown = m(0x6b3a1e, 0.3), white = m(0xffffff, 0.25), ink = m(0x16110f, 0.6);
    const ex = 0.103, ey = F.eyeY ?? -0.005, es = F.eyeS ?? 1;
    this.eyeGroups = []; this.closedEyes = []; this.lids = [];
    for (const side of [-1, 1]) {
      const [p, , r] = this.on(side * ex, ey, 0.0);
      const g = new THREE.Group(); g.position.set(...p); g.rotation.set(...r); g.scale.setScalar(es); this.head.add(g);
      const eye = new THREE.Group(); g.add(eye);
      mesh(S(0.05, 20, 16), white, eye, [0, 0, -0.012], [0.92, 1.1, 0.42]);
      if (F.eyes === 'star') { mesh(S(0.041, 18, 14), m(0x2b1a10, 0.3), eye, [0, -0.002, 0.002], [0.95, 1.08, 0.4]); const st = mesh(star(0.036, 0.42, 0.006), glowM(0xffd84a), eye, [0, -0.003, 0.016]); st.castShadow = false; }
      else {
        mesh(S(0.041, 18, 14), brown, eye, [0, -0.004, 0.002], [0.95, 1.1, 0.4]);
        mesh(S(0.024, 14, 10), dark, eye, [0, -0.004, 0.012], [1, 1.1, 0.3]);
        mesh(S(0.012, 8, 6), white, eye, [0.014, 0.018, 0.02]); mesh(S(0.006, 6, 4), white, eye, [-0.013, -0.02, 0.019]);
      }
      // upper lid: sleepy, cool or angry eyes
      if (F.lid) {
        const lid = new THREE.Group(); lid.position.set(0, 0.058 - F.lid * 0.105, 0.012); lid.rotation.z = side * (F.lidTilt || 0); g.add(lid);
        mesh(new THREE.CircleGeometry(0.066, 24, 0, Math.PI), this.skin, lid, [0, 0, 0], [1, 1.05, 1]).castShadow = false;
        mesh(CAP(0.0065, 0.088, 6), ink, lid, [0, 0.002, 0.002], [1, 1, 0.5], [0, 0, Math.PI / 2]).castShadow = false;
        this.lids.push(lid);
      }
      if (F.bags) mesh(S(0.04, 14, 8), new THREE.MeshStandardMaterial({ color: 0x6b3f5a, transparent: true, opacity: 0.38, roughness: 0.9, depthWrite: false }), g, [0, -0.05, -0.006], [1.1, 0.45, 0.3]).castShadow = false;
      this.eyeGroups.push(eye);
      const c = new THREE.Mesh(TOR(0.034, 0.008, Math.PI, 6, 14), ink); c.position.set(...p); c.rotation.set(...r); c.position.y -= 0.004; this.head.add(c); c.visible = false;
      this.closedEyes.push(c);
    }
    // brows
    const browAng = { calm: 0.06, angry: -0.38, raised: 0.22, worried: 0.32, sly: -0.12, cocky: -0.2 }[F.brows];
    this.brows = [-1, 1].map(side => {
      const thick = F.browThick || 0.016;
      const [p, , r] = this.on(side * 0.11, 0.085 + (F.browY || 0), 0.006);
      const b = mesh(CAP(thick, 0.075, 8), m(F.browColor || 0x17110e, 0.7), this.head, p, [1, 1, 0.7], r);
      b.rotation.z += Math.PI / 2 + side * browAng * -1; b.userData.base = b.rotation.z; b.userData.side = side;
      return b;
    });
    // blush
    this.blushM = new THREE.MeshBasicMaterial({ color: 0xff6f86, transparent: true, opacity: F.blush ?? 0.4, depthWrite: false });
    this.blushBase = F.blush ?? 0.4;
    for (const sx of [-1, 1]) this.onFace(new THREE.CircleGeometry(0.048, 20), this.blushM, sx * 0.178, -0.075, 0.003);

    // mouths: the character's own mouth plus generic reaction mouths
    const mouthY = F.mouthY ?? -0.125, lip = m(0x8a3430, 0.5), teeth = m(0xfdfbf6, 0.3), tongue = m(0xd9636b, 0.5), cav = m(0x4a1416, 0.6);
    this.mouth = new THREE.Group(); const [mp, , mr] = this.on(0, mouthY, 0.003); this.mouth.position.set(...mp); this.mouth.rotation.set(...mr); this.head.add(this.mouth);
    const flat = (geo, mat, pos = [0, 0, 0], sc = null, rot = null) => { const o = mesh(geo, mat, this.mouth, pos, sc, rot); o.castShadow = false; return o; };
    const dShape = (w, h) => { const s = new THREE.Shape(); s.moveTo(-w, 0); s.lineTo(w, 0); s.absellipse(0, 0, w, h, 0, Math.PI, true); return new THREE.ShapeGeometry(s, 16); };
    const mouthKind = F.mouth;
    if (mouthKind === 'smile' || mouthKind === 'smirk') flat(TOR(0.04, 0.009, Math.PI * 0.9, 6, 16), lip, [0, 0.012, 0], null, [0, 0, Math.PI + 0.16 + (mouthKind === 'smirk' ? 0.25 : 0)]);
    else if (mouthKind === 'grin' || mouthKind === 'braces' || mouthKind === 'beam') {
      const w = mouthKind === 'beam' ? 0.07 : 0.064, h = mouthKind === 'beam' ? 0.05 : 0.04;
      flat(dShape(w + 0.007, h + 0.007), lip, [0, 0.012, -0.001]); flat(dShape(w, h), cav, [0, 0.012, 0]);
      const t = flat(dShape(w - 0.004, h * 0.55), teeth, [0, 0.012, 0.001]); t.scale.y = 1;
      if (mouthKind === 'beam') flat(new THREE.CircleGeometry(0.03, 14), tongue, [0, -0.022, 0.0012], [1.1, 0.55, 1]);
      if (mouthKind === 'braces') { flat(new THREE.PlaneGeometry(w * 1.7, 0.006), m(0xc9ccd4, 0.2, { metalness: 0.9 }), [0, 0.0, 0.002]); for (let i = -3; i <= 3; i++) flat(new THREE.PlaneGeometry(0.009, 0.01), m(0xe8eaf0, 0.2, { metalness: 0.9 }), [i * 0.016, 0.0, 0.0025]); }
    } else if (mouthKind === 'laugh' || mouthKind === 'shout') {
      const s = mouthKind === 'shout' ? [1.0, 1.25] : [1.15, 1.2];
      flat(new THREE.CircleGeometry(0.048, 24), lip, [0, -0.008, -0.001], [s[0] * 1.08, s[1] * 0.92, 1]);
      flat(new THREE.CircleGeometry(0.044, 24), cav, [0, -0.008, 0], [s[0], s[1] * 0.85, 1]);
      flat(new THREE.PlaneGeometry(0.075, 0.016), teeth, [0, 0.02, 0.001], [s[0], 1, 1]);
      flat(new THREE.CircleGeometry(0.026, 16), tongue, [0, -0.03, 0.001], [1.3, 0.6, 1]);
      if (mouthKind === 'shout') flat(new THREE.PlaneGeometry(0.06, 0.012), teeth, [0, -0.046, 0.001]);
    } else if (mouthKind === 'teeth') {
      flat(new THREE.PlaneGeometry(0.11, 0.046), lip, [0, -0.004, -0.001]);
      flat(new THREE.PlaneGeometry(0.1, 0.036), teeth, [0, -0.004, 0]);
      flat(new THREE.PlaneGeometry(0.1, 0.004), m(0x9a9a9a, 0.5), [0, -0.004, 0.001]);
      for (let i = -2; i <= 2; i++) flat(new THREE.PlaneGeometry(0.003, 0.036), m(0xb5b5b5, 0.5), [i * 0.02, -0.004, 0.001]);
    } else if (mouthKind === 'o') { flat(new THREE.CircleGeometry(0.024, 18), cav, [0, -0.006, 0], [0.85, 1.1, 1]); flat(new THREE.RingGeometry(0.022, 0.029, 18), lip, [0, -0.006, 0.0005], [0.85, 1.1, 1]); }
    else if (mouthKind === 'frown') flat(TOR(0.036, 0.009, Math.PI * 0.8, 6, 16), lip, [0, -0.03, 0], null, [0, 0, 0.31]);
    else if (mouthKind === 'tired') flat(TOR(0.03, 0.008, Math.PI * 0.75, 6, 14), lip, [0.01, 0.006, 0], null, [0, 0, Math.PI + 0.55]);
    // reactions
    this.oMouth = this.onFace(S(0.03, 12, 10), cav, 0, mouthY - 0.008, 0.0, [0.85, 1.1, 0.35]); this.oMouth.visible = false;
    this.smile = this.onFace(TOR(0.042, 0.009, Math.PI, 6, 14), lip, 0, mouthY + 0.01, 0.003, null, Math.PI); this.smile.visible = false;
    this.flatMouth = this.onFace(CAP(0.008, 0.045, 6), lip, 0, mouthY - 0.005, 0.004, null, Math.PI / 2); this.flatMouth.visible = false;

    // facial hair
    const hair = m(F.beardColor || 0x1b1310, 0.8);
    if (F.stubble) {
      const st = mesh(new THREE.SphereGeometry(HEAD_R * 1.006, 40, 16, Math.PI / 2 - 1.1, 2.2, 1.85, 0.9), new THREE.MeshStandardMaterial({ color: 0x3a2a22, transparent: true, opacity: Math.min(0.7, F.stubble * 2.2), alphaMap: stubbleMap(), roughness: 1, depthWrite: false }), this.head, [0, 0, 0], HEAD_S);
      st.castShadow = false;
    }
    if (F.mustache) {
      for (const sx of [-1, 1]) {
        const curl = F.mustache === 'curl', thick = F.mustache === 'thick';
        const [p, , r] = this.on(sx * 0.034, mouthY + 0.04, 0.01);
        const o = mesh(CAP(thick ? 0.013 : 0.0095, curl ? 0.05 : 0.046, 8), hair, this.head, p, null, r);
        o.rotation.z += Math.PI / 2 + sx * (curl ? -0.42 : -0.28); o.castShadow = false;
      }
    }
    if (F.goatee) { const o = this.onFace(new THREE.ConeGeometry(0.02, 0.05, 12), hair, 0, mouthY - (F.mouth === 'laugh' || F.mouth === 'shout' || F.mouth === 'beam' ? 0.085 : 0.06), 0.002, [F.goatee === 'wide' ? 1.5 : 1.0, 1, 0.35], Math.PI); }
    if (F.soulPatch) this.onFace(S(0.012, 8, 6), hair, 0, mouthY - 0.042, 0.003, [1, 1.3, 0.5]);
    if (F.sweat) {
      const [p] = this.on(0.2, 0.06, 0.02);
      const d = mesh(S(0.022, 12, 10), new THREE.MeshStandardMaterial({ color: 0x9fe6ff, roughness: 0.05, transparent: true, opacity: 0.85 }), this.head, p, [0.8, 1.15, 0.6]);
      mesh(new THREE.ConeGeometry(0.0175, 0.03, 10), d.material, d, [0, 0.022, 0]); d.castShadow = false; this.sweat = d;
    }
    if (F.tear) { const [p] = this.on(0.112, -0.06, 0.02); this.tear = mesh(S(0.014, 10, 8), new THREE.MeshStandardMaterial({ color: 0xaeeaff, roughness: 0.05, transparent: true, opacity: 0.85 }), this.head, p, [0.85, 1.2, 0.6]); }
    if (F.vein) { const [p, , r] = this.on(0.18, 0.15, 0.006); const v = new THREE.Group(); v.position.set(...p); v.rotation.set(...r); this.head.add(v); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + 0.785; mesh(CAP(0.005, 0.02, 6), m(0x9e1b1b, 0.5), v, [Math.cos(a) * 0.014, Math.sin(a) * 0.014, 0], null, [0, 0, a]); } }
  }

  // ---------------------------------------------------------------- clothing kit
  legsWith(pants, { stripe = null, shorts = false, pattern = null, wide = 1 } = {}) {
    this.legs.forEach((g, i) => {
      if (shorts) {
        mesh(CAP(0.078, 0.06), pants, g, [0, -0.06, 0]);
        mesh(CAP(0.05, 0.1), this.skin, g, [0, -0.16, 0]);
      } else {
        mesh(CAP(0.068 * wide, 0.15), pants, g, [0, -0.11, 0]);
        if (stripe) mesh(BOX(0.012, 0.22, 0.03, 0.005), stripe, g, [(i ? 1 : -1) * 0.066 * wide, -0.11, 0]);
        if (pattern) mesh(CAP(0.0695 * wide, 0.15), pattern, g, [0, -0.11, 0]);
      }
    });
    mesh(lathe([[0.17, 0], [0.196, 0.02], [0.2, 0.09], [0.192, 0.13]]), pants, this.body, [0, 0.235, 0]);
  }
  shoes(kind, a, b = null, c = null) {
    this.legs.forEach(g => {
      const f = new THREE.Group(); f.position.set(0, -0.255, 0.03); g.add(f);
      if (kind === 'sneaker') {
        mesh(S(0.085, 22, 16), a, f, [0, 0.01, 0], [0.95, 0.62, 1.38]);
        mesh(CYL(0.088, 0.09, 0.03, 22), b, f, [0, -0.032, 0.0], [0.97, 1, 1.4]);
        mesh(S(0.05, 12, 10), c || b, f, [0, 0.035, 0.06], [0.9, 0.4, 0.9]);
      } else if (kind === 'dress') {
        mesh(S(0.08, 22, 16), a, f, [0, 0.0, 0.0], [0.9, 0.58, 1.45]);
        if (b) mesh(new THREE.SphereGeometry(0.081, 22, 12, 0, Math.PI * 2, 0, Math.PI * 0.55), b, f, [0, 0.0, 0.065], [0.92, 0.6, 0.75], [Math.PI / 2, 0, 0]); // toe cap
        mesh(CYL(0.073, 0.075, 0.02, 20), c || a, f, [0, -0.04, 0.0], [1, 1, 1.5]);
      } else if (kind === 'boot') {
        mesh(CYL(0.068, 0.07, 0.1, 18), a, f, [0, 0.06, -0.01]);
        mesh(S(0.085, 20, 14), a, f, [0, 0.0, 0.0], [0.95, 0.66, 1.4]);
        mesh(CYL(0.088, 0.09, 0.03, 20), b, f, [0, -0.035, 0.0], [0.98, 1, 1.42]);
        for (let i = 0; i < 3; i++) mesh(BOX(0.06, 0.008, 0.01, 0.003), c, f, [0, 0.03 + i * 0.03, 0.06 - i * 0.012]);
      } else if (kind === 'slipper') {
        mesh(S(0.1, 18, 14), a, f, [0, 0.0, 0.0], [0.95, 0.65, 1.3]);
        for (let i = 0; i < 10; i++) { const ang = i * 0.63; mesh(S(0.03, 8, 6), a, f, [Math.cos(ang) * 0.075, 0.02 + (i % 3) * 0.012, Math.sin(ang) * 0.1]); }
      }
    });
  }
  // the shirt/sweater under everything
  torso(mat) { mesh(lathe(TORSO), mat, this.body, [0, TORSO_Y, 0]); }
  // a jacket: open at the front by `open` radians each side. len > 0 makes a long coat that flares down to that height
  jacket(mat, { open = 0.45, bottom = 0.27, flare = 0.205, back = false, thick = 1.07, top = 0.6 } = {}) {
    const pts = [];
    pts.push([flare, bottom - TORSO_Y]);
    for (const [r, y] of TORSO) if (y + TORSO_Y > bottom + 0.03 && y + TORSO_Y < top) pts.push([r * thick, y]);
    pts.push([0.12 * thick, top - TORSO_Y + 0.005]);
    const geo = lathe(pts, 44, back ? Math.PI - back : open, back ? back * 2 : Math.PI * 2 - open * 2);
    const material = mat.clone(); material.side = THREE.DoubleSide;
    return mesh(geo, material, this.body, [0, TORSO_Y, 0]);
  }
  // lapels: two flat strips running from the collar to the first button
  lapels(mat, { open = 0.45, w = 0.05, low = 0.36, trim = null } = {}) {
    for (const sx of [-1, 1]) {
      const g = new THREE.Group(); this.body.add(g);
      const a = new THREE.Vector3(sx * 0.09, 0.6, 0.15), b = new THREE.Vector3(sx * 0.03, low, torsoR(low) * 1.09);
      const mid = a.clone().lerp(b, 0.5), len = a.distanceTo(b);
      const o = mesh(BOX(w, len, 0.014, 0.006), mat, g, mid.toArray()); point(o, b.clone().sub(a)); o.rotateY(sx * -0.5);
      if (trim) { const t = mesh(BOX(0.006, len, 0.016, 0.002), trim, g, mid.clone().add(new THREE.Vector3(sx * w * 0.5, 0, 0.002)).toArray()); point(t, b.clone().sub(a)); t.rotateY(sx * -0.5); }
    }
  }
  sleeves(mat, { cuff = null, hand = null, puff = 1, wrist = null } = {}) {
    this.arms.forEach((g, i) => {
      mesh(S(0.072 * puff, 16, 12), mat, g, [0, -0.005, 0]); // shoulder
      mesh(CAP(0.058 * puff, 0.11), mat, g, [0, -0.085, 0]);
      if (cuff) mesh(CYL(0.056, 0.054, 0.03, 16), cuff, g, [0, -0.158, 0]);
      if (wrist && i === 1) mesh(TOR(0.045, 0.012, Math.PI * 2, 8, 20), wrist, g, [0, -0.162, 0], null, [Math.PI / 2, 0, 0]);
      mesh(S(0.05, 16, 12), hand || this.skin, g.userData.hand, [0, 0.01, 0]);
    });
  }
  chestPrint(tex, w, h, x, y, lit = false, lift = 0.012, r = null) {
    const rad = (r || torsoR(y)) + lift, ang = Math.asin(THREE.MathUtils.clamp(x / rad, -0.9, 0.9));
    return decal(this.body, tex, w, h, [Math.sin(ang) * rad, y, Math.cos(ang) * rad], [0, ang, 0], lit);
  }
  // hair building blocks
  hairCap(mat, { back = 0.6, theta = 0.5, r = 1.03, fade = null } = {}) {
    if (fade) mesh(new THREE.SphereGeometry(HEAD_R * 1.008, 40, 24, 0, Math.PI * 2, 0, Math.PI * 0.62), fade, this.head, [0, 0.0, -0.01], HEAD_S, [-back * 0.8, 0, 0]);
    return mesh(new THREE.SphereGeometry(HEAD_R * r, 40, 24, 0, Math.PI * 2, 0, Math.PI * theta), mat, this.head, [0, 0.008, -0.012], HEAD_S, [-back, 0, 0]);
  }
  spikes(mat, n, { len = 0.15, rad = 0.06, y0 = 0.12, spread = 1, tilt = 0.55, z = 0.02, seed = 1 } = {}) {
    let s = seed; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 * spread - Math.PI * spread + (r() - 0.5) * 0.3;
      const up = 0.55 + r() * 0.45;
      const dir = new THREE.Vector3(Math.sin(a) * (1 - up * 0.6), up + 0.3, Math.cos(a) * (1 - up * 0.6) - tilt * 0.3);
      const base = dir.clone().normalize().multiplyScalar(HEAD_R * 0.82); base.y += y0 * 0.2; base.z += z;
      const o = mesh(along(new THREE.ConeGeometry(rad * (0.8 + r() * 0.4), len * (0.75 + r() * 0.5), 7), len), mat, this.head, base.toArray());
      point(o, dir);
    }
  }
  curls(mat, list, r0 = 0.062) { list.forEach(([x, y, z, k = 1]) => mesh(S(r0 * k, 12, 10), mat, this.head, [x, y, z])); }
  locks(mat, list) { // elongated swept pieces: [x, y, z, rx, ry, rz, sx, sy, sz]
    list.forEach(([x, y, z, rx, ry, rz, sx = 0.55, sy = 1, sz = 0.5]) => mesh(S(0.11, 16, 12), mat, this.head, [x, y, z], [sx, sy, sz], [rx, ry, rz]));
  }
  fringe(mat, n, { y = 0.17, z = 0.2, w = 0.3, len = 0.12, tilt = 0.2, rad = 0.04 } = {}) {
    for (let i = 0; i < n; i++) {
      const k = n > 1 ? i / (n - 1) : 0.5, x = (k - 0.5) * w, ang = (k - 0.5) * 1.2;
      const o = mesh(CAP(rad, len, 8), mat, this.head, [x, y, z + Math.cos(ang) * 0.05 - 0.05]);
      o.rotation.set(0.5 + tilt, ang * 0.6, (k - 0.5) * -0.6 + tilt * 0.3); o.scale.set(1, 1, 0.7);
    }
  }
  roundGlasses(frame, { r = 0.062, y = -0.005, rect = false } = {}) {
    for (const sx of [-1, 1]) {
      const [p, , rot] = this.on(sx * 0.103, y, 0.03);
      const g = new THREE.Group(); g.position.set(...p); g.rotation.set(...rot); this.head.add(g);
      if (rect) {
        const s = new THREE.Shape(), w = r * 1.18, h = r * 0.78, rr = 0.02; s.moveTo(-w + rr, -h); s.lineTo(w - rr, -h); s.quadraticCurveTo(w, -h, w, -h + rr); s.lineTo(w, h - rr); s.quadraticCurveTo(w, h, w - rr, h); s.lineTo(-w + rr, h); s.quadraticCurveTo(-w, h, -w, h - rr); s.lineTo(-w, -h + rr); s.quadraticCurveTo(-w, -h, -w + rr, -h);
        const hole = new THREE.Path(); const w2 = w - 0.008, h2 = h - 0.008; hole.moveTo(-w2, -h2); hole.lineTo(w2, -h2); hole.lineTo(w2, h2); hole.lineTo(-w2, h2); hole.lineTo(-w2, -h2); s.holes.push(hole);
        mesh(new THREE.ExtrudeGeometry(s, { depth: 0.006, bevelEnabled: false }), frame, g, [0, 0, 0]);
      } else mesh(TOR(r, 0.0065, Math.PI * 2, 8, 32), frame, g);
      mesh(new THREE.CircleGeometry(r, 24), new THREE.MeshStandardMaterial({ color: 0xdff3ff, transparent: true, opacity: 0.16, roughness: 0.05, metalness: 0.3, depthWrite: false }), g, [0, 0, 0.002], rect ? [1.15, 0.78, 1] : null).castShadow = false;
      mesh(CAP(0.004, 0.2, 6), frame, this.head, [sx * 0.275, y + 0.01, 0.06], null, [Math.PI / 2, 0, 0]); // temples
    }
    const [p] = this.on(0, y + 0.012, 0.035); mesh(CAP(0.004, 0.035, 6), frame, this.head, p, null, [0, 0, Math.PI / 2]);
  }
  // props held in a hand. upright props stay level whatever the arm does
  hold(i, obj, { upright = false, show = null } = {}) {
    const holder = new THREE.Group(); this.arms[i].userData.hand.add(holder); holder.add(obj);
    const p = { holder, arm: this.arms[i], upright, show }; this.props.push(p); return obj;
  }
  wear(obj, show) { this.props.push({ holder: obj, show }); return obj; }

  // ---------------------------------------------------------------- the crew, from Runard's art
  // The Boss: white tux, burgundy lapels with gold piping, bow tie, rose, BOSS pin, coffee and tablet. Spiky hair, little goatee.
  manager() {
    this.F = { eyes: 'normal', lid: 0.35, brows: 'sly', browThick: 0.018, mouth: 'smirk', mustache: 'thin', goatee: true, stubble: 0.12, blush: 0.42 };
    const white = m(0xf6f3ec, 0.45), cream = m(0xfffdf8, 0.5), wine = m(0x6e1426, 0.45), gold = m(0xe0b04a, 0.25, { metalness: 0.85 }), hair = m(0x121014, 0.55);
    this.legsWith(white, { stripe: gold });
    this.shoes('dress', m(0xfbf8f2, 0.3), gold, wine);
    this.torso(cream);
    this.jacket(white, { open: 0.48 });
    this.lapels(wine, { open: 0.48, w: 0.055, trim: gold });
    for (const y of [0.32, 0.4]) mesh(S(0.012, 10, 8), gold, this.body, [0.02, y, torsoR(y) * 1.08]);
    const bow = new THREE.Group(); bow.position.set(0, 0.585, 0.13); this.body.add(bow);
    for (const sx of [-1, 1]) mesh(new THREE.ConeGeometry(0.04, 0.07, 14), wine, bow, [sx * 0.032, 0, 0], [1, 1, 0.55], [0, 0, sx * Math.PI / 2]);
    mesh(S(0.017, 10, 8), wine, bow);
    const rose = new THREE.Group(); rose.position.set(0.11, 0.5, torsoR(0.5) * 1.1); this.body.add(rose); this.rose(rose, 0.03);
    this.chestPrint(words('BOSS', { fg: '#f4cf6a' }), 0.09, 0.03, 0.095, 0.455, false, 0.018);
    mesh(BOX(0.05, 0.018, 0.012, 0.004), wine, this.body, [-0.105, 0.43, torsoR(0.43) * 1.08 + 0.004], null, [0, -0.5, 0]); // pocket square
    this.sleeves(white, { cuff: cream, wrist: gold });
    // hair: faded sides, spiky black top
    this.hairCap(hair, { back: 0.62, theta: 0.47, fade: m(0x3a2c26, 0.95) });
    this.spikes(hair, 18, { len: 0.12, rad: 0.07, tilt: 0.7, seed: 7 });
    this.fringe(hair, 5, { y: 0.19, z: 0.2, w: 0.34, len: 0.08, tilt: 0.25, rad: 0.042 });
    // props: tablet tucked on the left, coffee on the right
    this.hold(0, this.tablet(), { show: a => !['type', 'wait', 'sit', 'sleep'].includes(a) }).position.set(0.0, 0.0, 0.05);
    this.hold(1, this.coffee(m(0xc8a27a, 0.6)), { upright: true, show: a => ['stand', 'inspect', 'walk', 'drink', 'look', 'think'].includes(a) });
  }

  // Strategist: STRATEGIST cap, purple blazer with chess pins, black turtleneck, purple sneakers, curly mustache, big grin
  strategist() {
    this.F = { eyes: 'normal', lid: 0.15, lidTilt: -0.12, brows: 'cocky', browThick: 0.021, mouth: 'grin', mustache: 'curl', goatee: 'wide', stubble: 0.22 };
    const purple = m(0x6a2ea8, 0.55), black = m(0x141417, 0.75), gold = m(0xd9a63c, 0.3, { metalness: 0.8 }), hair = m(0x1a1310, 0.6);
    this.legsWith(black, { wide: 1.12 });
    this.shoes('sneaker', m(0x6d2bb0, 0.25), m(0xf4f4f4, 0.5));
    this.torso(black);
    mesh(CYL(0.1, 0.12, 0.07, 24), black, this.body, [0, 0.6, 0]); // turtleneck
    this.jacket(purple, { open: 0.42, bottom: 0.2, flare: 0.21 });
    this.lapels(purple, { w: 0.055, low: 0.38 });
    [[0.12, 0.47], [0.09, 0.38], [0.13, 0.33]].forEach(([x, y]) => this.pawn(this.body, x, y, gold));
    this.sleeves(purple, { cuff: black });
    // cap
    const cap = new THREE.Group(); cap.position.set(0, 0.06, 0); cap.rotation.x = -0.12; this.head.add(cap);
    this.hairCap(hair, { back: 0.9, theta: 0.5 });
    this.locks(hair, [[-0.27, -0.03, 0.06, 0, 0, 0.3, 0.3, 0.55, 0.5], [0.27, -0.03, 0.06, 0, 0, -0.3, 0.3, 0.55, 0.5]]);
    mesh(new THREE.SphereGeometry(HEAD_R * 1.07, 40, 20, 0, Math.PI * 2, 0, Math.PI * 0.45), black, cap, [0, 0.02, -0.01], [1.06, 1.0, 1.04]);
    mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.016, 32, 1, false, -1.3, 2.6), black, cap, [0, 0.075, 0.12], [1.15, 1, 1.25], [0.2, 0, 0]);
    domePrint(cap, HEAD_R * 1.075, words('STRATEGIST', { size: 0.62 }), 1.9, 0.82, 0.32, [0, 0.02, -0.01], [1.06, 1.0, 1.04]);
    mesh(S(0.018, 8, 6), black, cap, [0, 0.33, -0.01]);
    this.hold(1, this.marker(), { show: a => !['type', 'sit', 'wait', 'sleep'].includes(a) });
  }

  // Researcher: pith helmet with goggles, mint lab coat, khaki shorts, striped socks, hiking boots, magnifying glass and papers
  researcher() {
    this.F = { eyes: 'normal', eyeS: 1.18, brows: 'raised', browThick: 0.02, mouth: 'o', mustache: 'thin', stubble: 0.2, blush: 0.5 };
    const mint = m(0x8fdcb4, 0.75), polo = m(0x1d1f22, 0.8), khaki = m(0xc9b48a, 0.8), helmet = m(0xc9b48f, 0.7), band = m(0x8c7a55, 0.7), hair = m(0x1a1310, 0.6);
    this.legsWith(khaki, { shorts: true });
    this.shoes('boot', m(0x56714a, 0.7), m(0x2a2a2a, 0.8), m(0x222222, 0.7));
    this.legs.forEach((g, i) => { mesh(CYL(0.052, 0.052, 0.05, 16), i ? m(0x3d6fc4, 0.8) : m(0xd94a3a, 0.8), g, [0, -0.2, 0]); mesh(CYL(0.053, 0.053, 0.015, 16), m(0xf0c34a, 0.8), g, [0, -0.19, 0]); });
    this.torso(polo);
    this.jacket(mint, { open: 0.5, bottom: 0.1, flare: 0.24 });
    this.lapels(mint, { w: 0.06, low: 0.4 });
    this.chestPrint(words('RESEARCH', { bg: '#151515', size: 0.6 }), 0.1, 0.026, 0.1, 0.46, false, 0.02);
    mesh(BOX(0.08, 0.07, 0.015, 0.006), mint, this.body, [-0.11, 0.33, torsoR(0.33) * 1.1], null, [0, -0.55, 0]);
    for (const [x, c] of [[-0.12, 0xffffff], [-0.105, 0x3a6fd8]]) mesh(BOX(0.012, 0.07, 0.01, 0.003), m(c, 0.6), this.body, [x, 0.38, torsoR(0.33) * 1.07], null, [0, -0.55, 0]);
    this.sleeves(mint);
    this.hairCap(hair, { back: 0.9, theta: 0.5 });
    // pith helmet + goggles
    const hat = new THREE.Group(); hat.position.set(0, 0.07, -0.01); hat.rotation.x = -0.1; this.head.add(hat);
    mesh(new THREE.SphereGeometry(0.3, 36, 20, 0, Math.PI * 2, 0, Math.PI * 0.5), helmet, hat, [0, 0.02, 0], [1.08, 0.92, 1.05]);
    mesh(CYL(0.43, 0.43, 0.02, 40), helmet, hat, [0, 0.02, 0.0], [1, 1, 1.02]);
    mesh(CYL(0.325, 0.325, 0.05, 40, true), band, hat, [0, 0.05, 0], [1.0, 1, 0.97]);
    const gog = new THREE.Group(); gog.position.set(0, 0.17, 0.25); gog.rotation.x = -0.45; hat.add(gog);
    for (const sx of [-1, 1]) {
      const c = mesh(CYL(0.058, 0.058, 0.05, 20), m(0x5c5f66, 0.3, { metalness: 0.8 }), gog, [sx * 0.072, 0, 0], null, [Math.PI / 2, 0, 0]);
      mesh(new THREE.CircleGeometry(0.048, 20), new THREE.MeshStandardMaterial({ color: 0xcfe6ff, roughness: 0.05, metalness: 0.4, transparent: true, opacity: 0.8 }), gog, [sx * 0.072, 0, 0.027]);
    }
    mesh(TOR(0.32, 0.012, Math.PI * 1.2, 6, 30), m(0x4a3c2c, 0.7), hat, [0, 0.12, 0], [1.05, 1, 1], [Math.PI / 2 - 0.25, 0, Math.PI * -0.1]);
    this.hold(1, this.magnifier(), { show: a => !['type', 'sit', 'wait', 'sleep'].includes(a) });
    this.hold(0, this.papers(), { show: a => !['type', 'sit', 'wait', 'sleep', 'drink'].includes(a) });
  }

  // Hook Writer: red HOOK beanie with a fishing hook, yellow-orange puffer with a lightning badge, star eyes, big laugh
  hookwriter() {
    this.F = { eyes: 'star', brows: 'raised', browThick: 0.019, mouth: 'laugh', mustache: 'thin', stubble: 0.18, blush: 0.5 };
    const puff = m(0xffa21a, 0.45), puff2 = m(0xffb733, 0.45), black = m(0x141416, 0.8), red = m(0xc41f24, 0.85), hair = m(0x16110e, 0.6);
    this.legsWith(black);
    this.legs.forEach(g => mesh(CYL(0.06, 0.055, 0.03, 16), black, g, [0, -0.2, 0]));
    this.shoes('sneaker', m(0xf06a1c, 0.4), m(0xd4561a, 0.5), m(0xff8a3a, 0.4));
    this.torso(black);
    this.jacket(puff, { open: 0.5, thick: 1.16, bottom: 0.22, flare: 0.235 });
    for (const [y, r] of [[0.3, 0.22], [0.4, 0.222], [0.5, 0.2]]) {
      const g = TOR(r, 0.03, Math.PI * 2 - 1.0, 10, 36); const o = mesh(g, puff2, this.body, [0, y, 0], [1, 1, 1], [Math.PI / 2, 0, Math.PI / 2 + 0.5]); o.rotation.order = 'XYZ';
    }
    mesh(TOR(0.13, 0.04, Math.PI * 2, 12, 28), puff, this.body, [0, 0.6, -0.01], [1, 1, 1], [Math.PI / 2, 0, 0]); // collar
    const bolt = new THREE.Shape(); [[0, 0.03], [-0.012, 0.0], [0.002, 0.0], [-0.008, -0.03], [0.016, 0.006], [0.002, 0.006], [0.012, 0.03]].forEach(([x, y], i) => i ? bolt.lineTo(x, y) : bolt.moveTo(x, y));
    const b = mesh(new THREE.ExtrudeGeometry(bolt, { depth: 0.006, bevelEnabled: false }), m(0x2a2a2a, 0.5), this.body, [0.12, 0.45, torsoR(0.45) * 1.2], [1.4, 1.4, 1], [0, 0.55, 0]);
    this.arms.forEach(g => { mesh(S(0.09, 16, 12), puff, g, [0, -0.005, 0]); for (let k = 0; k < 3; k++) mesh(TOR(0.068, 0.022, Math.PI * 2, 8, 20), puff2, g, [0, -0.04 - k * 0.045, 0], null, [Math.PI / 2, 0, 0]); mesh(CAP(0.072, 0.1), puff, g, [0, -0.08, 0]); mesh(S(0.05, 16, 12), this.skin, g.userData.hand, [0, 0.01, 0]); });
    this.hairCap(hair, { back: 0.9, theta: 0.5 });
    this.locks(hair, [[-0.25, 0.02, 0.14, 0.3, -0.5, 0.7, 0.35, 0.55, 0.4], [0.25, 0.02, 0.14, 0.3, 0.5, -0.7, 0.35, 0.55, 0.4], [0.12, 0.06, 0.24, 0.4, 0.2, -0.9, 0.3, 0.5, 0.3]]);
    // beanie
    const hat = new THREE.Group(); hat.position.set(0, 0.07, -0.02); hat.rotation.x = -0.08; this.head.add(hat);
    mesh(new THREE.SphereGeometry(0.31, 36, 24, 0, Math.PI * 2, 0, Math.PI * 0.55), red, hat, [0, 0.02, 0], [1.06, 1.12, 1.04]);
    mesh(CYL(0.322, 0.33, 0.1, 40, true), m(0xb31a20, 0.9), hat, [0, -0.005, 0], [1.06, 1, 1.04]);
    bandPrint(hat, 0.334, 0.08, words('HOOK', { size: 0.8 }), 1.3, [0, -0.005, 0], null, [1.06, 1, 1.04]);
    const hook = new THREE.Group(); hook.position.set(0.04, 0.36, 0); hook.rotation.z = -0.3; hat.add(hook); const steel = m(0x9aa0a8, 0.25, { metalness: 0.9 });
    mesh(CYL(0.008, 0.008, 0.1, 8), steel, hook, [0, 0.05, 0]); mesh(TOR(0.03, 0.007, Math.PI * 1.1, 6, 14), steel, hook, [0.03, 0.0, 0], null, [0, 0, Math.PI]); mesh(TOR(0.014, 0.005, Math.PI * 2, 6, 12), steel, hook, [0, 0.11, 0]);
    mesh(S(0.012, 8, 6), steel, this.head, [-0.3, -0.07, 0.01]); // earring
    this.hold(0, this.notebook(), { show: a => !['type', 'sit', 'wait', 'sleep'].includes(a) });
  }

  // Scriptwriter: wavy hair, round glasses, cream scarf, indigo velvet long coat with SCRIPT badge, ribbon tie, loafers, a long script
  scriptwriter() {
    this.F = { eyes: 'normal', lid: 0.3, lidTilt: 0.12, brows: 'worried', browThick: 0.018, mouth: 'smile', mustache: 'thick', goatee: true, stubble: 0.16, tear: true };
    const coat = m(0x2d2a78, 0.9), shirt = m(0xf4f1ea, 0.7), pants = m(0x1c1c28, 0.8), scarf = m(0xefe4cc, 0.95), hair = m(0x1b1411, 0.55);
    this.legsWith(pants);
    this.shoes('dress', m(0x6b3a22, 0.45), null, m(0x3a2212, 0.6));
    this.torso(shirt);
    this.jacket(coat, { open: 0.55, bottom: 0.04, flare: 0.27 });
    this.lapels(coat, { w: 0.06, low: 0.36 });
    for (const sx of [-1, 1]) mesh(new THREE.ConeGeometry(0.02, 0.07, 8), m(0x111111, 0.6), this.body, [sx * 0.022, 0.53, 0.165], [1, 1, 0.5], [0, 0, sx * 0.4 + Math.PI]); // ribbon
    mesh(TOR(0.135, 0.05, Math.PI * 2, 12, 30), scarf, this.body, [0, 0.59, 0.0], [1, 1, 0.9], [Math.PI / 2 + 0.1, 0, 0]);
    mesh(CAP(0.04, 0.2), scarf, this.body, [-0.09, 0.46, 0.16], [1, 1, 0.5], [0.1, 0, 0.35]);
    mesh(CAP(0.04, 0.16), scarf, this.body, [0.06, 0.48, -0.17], [1, 1, 0.5], [-0.2, 0, -0.5]);
    this.chestPrint(words('SCRIPT', { bg: '#111', size: 0.62 }), 0.085, 0.03, 0.105, 0.47, false, 0.03);
    this.sleeves(coat, { cuff: m(0x252262, 0.9), puff: 1.05 });
    this.hairCap(hair, { back: 0.5, theta: 0.52, r: 1.04 });
    this.locks(hair, [[-0.1, 0.24, 0.12, 0.6, 0, 0.5, 0.75, 0.5, 0.5], [0.08, 0.27, 0.1, 0.5, 0, -0.4, 0.7, 0.5, 0.5], [0.2, 0.18, 0.1, 0.2, 0.3, -1.0, 0.5, 0.6, 0.45],
      [-0.23, 0.14, 0.06, 0.2, -0.3, 1.1, 0.5, 0.65, 0.45], [0.0, 0.3, -0.06, -0.2, 0, 0, 0.9, 0.45, 0.8], [-0.26, 0.0, -0.05, 0, 0, 0.2, 0.35, 0.7, 0.6], [0.26, 0.0, -0.05, 0, 0, -0.2, 0.35, 0.7, 0.6]]);
    this.roundGlasses(m(0xb08a4a, 0.3, { metalness: 0.8 }), { r: 0.066 });
    // quill behind the ear
    const q = new THREE.Group(); q.position.set(0.29, 0.06, 0.02); q.rotation.set(0.3, 0, -0.9); this.head.add(q);
    mesh(S(0.05, 12, 8), m(0xe9e6e1, 0.8), q, [0, 0.07, 0], [0.35, 1.6, 0.12]); mesh(CYL(0.004, 0.004, 0.18, 6), m(0x8a8378, 0.6), q, [0, 0.04, 0]);
    this.hold(1, this.scroll(), { show: a => !['type', 'sit', 'wait', 'sleep'].includes(a) });
  }

  // Visual Director: black beret with sunglasses, red leather jacket, scarf, two megaphones, clapperboard on the belt. Furious.
  visual() {
    this.F = { eyes: 'normal', lid: 0.2, lidTilt: -0.3, brows: 'angry', browThick: 0.024, mouth: 'shout', mustache: 'thick', goatee: true, stubble: 0.25, vein: true, blush: 0.75 };
    const leather = m(0xb3141c, 0.28), black = m(0x141416, 0.8), red2 = m(0x8f0f16, 0.35), hair = m(0x16110e, 0.6);
    this.legsWith(black);
    this.shoes('dress', m(0xb3141c, 0.3), null, m(0x2a0a0a, 0.6));
    this.torso(black);
    mesh(CYL(0.19, 0.19, 0.035, 24), m(0x0d0d0f, 0.4), this.body, [0, 0.315, 0]); mesh(BOX(0.05, 0.035, 0.02, 0.005), m(0x9aa0a8, 0.25, { metalness: 0.9 }), this.body, [0, 0.315, 0.19]);
    this.jacket(leather, { open: 0.42, bottom: 0.3, flare: 0.205 });
    this.lapels(leather, { w: 0.06, low: 0.42 });
    mesh(CYL(0.15, 0.17, 0.07, 28, true), leather, this.body, [0, 0.605, -0.01]); // collar
    const sc = m(0xb9a58a, 0.7); mesh(new THREE.ConeGeometry(0.05, 0.16, 4), sc, this.body, [0, 0.5, 0.155], [1, 1, 0.4], [0, 0, Math.PI]); mesh(TOR(0.1, 0.022, Math.PI * 2, 8, 24), sc, this.body, [0, 0.585, 0.02], null, [Math.PI / 2, 0, 0]);
    this.chestPrint(words('DIRECTOR', { size: 0.6 }), 0.09, 0.024, 0.115, 0.48, false, 0.02);
    this.sleeves(leather, { cuff: red2 });
    // clapperboard on the belt
    const cl = new THREE.Group(); cl.position.set(0.17, 0.27, 0.12); cl.rotation.set(0, 0.7, 0.1); this.body.add(cl); this.clapper(cl, 0.13);
    this.hairCap(hair, { back: 0.9, theta: 0.5 });
    this.locks(hair, [[-0.27, -0.0, 0.06, 0, 0, 0.3, 0.3, 0.6, 0.5], [0.27, -0.0, 0.06, 0, 0, -0.3, 0.3, 0.6, 0.5]]);
    // beret + shades
    const hat = new THREE.Group(); hat.position.set(0, 0.16, -0.02); hat.rotation.set(-0.15, 0, 0.12); this.head.add(hat);
    mesh(S(0.34, 36, 20), black, hat, [0, 0.03, 0], [1.08, 0.36, 1.05]); mesh(CYL(0.012, 0.012, 0.05, 8), black, hat, [0, 0.15, 0]);
    const sh = new THREE.Group(); sh.position.set(0, 0.03, 0.285); sh.rotation.x = -0.35; hat.add(sh);
    for (const sx of [-1, 1]) { mesh(BOX(0.11, 0.05, 0.014, 0.02), m(0x30343c, 0.1, { metalness: 0.6 }), sh, [sx * 0.065, 0, 0]); mesh(BOX(0.12, 0.012, 0.016, 0.004), m(0xc8ccd4, 0.2, { metalness: 0.9 }), sh, [sx * 0.065, 0.026, 0]); }
    this.hold(0, this.megaphone(), { show: a => !['type', 'sit', 'wait', 'sleep'].includes(a) });
    this.hold(1, this.megaphone(), { show: a => !['type', 'sit', 'wait', 'sleep', 'drink'].includes(a) });
  }

  // Audio Producer: big headphones (AUDIO), teal hoodie with a glowing heartbeat line, vinyl chain, black cargos with EQ patches, mic
  audio() {
    this.F = { eyes: 'happy', brows: 'raised', browThick: 0.02, mouth: 'beam', mustache: 'curl', goatee: true, stubble: 0.18, blush: 0.5 };
    const teal = m(0x1c7d7a, 0.75), black = m(0x141416, 0.8), hair = m(0x16110e, 0.55);
    this.legsWith(black, { wide: 1.08 });
    this.legs.forEach((g, i) => { const t = textTexture((c, w, h) => { c.fillStyle = '#111'; c.fillRect(0, 0, w, h); ['#ff4a5a', '#ffb020', '#3ad17a', '#3aa0ff', '#b46bff'].forEach((col, k) => { const bh = 10 + ((k * 37 + i * 13) % 5) * 9; c.fillStyle = col; c.fillRect(8 + k * 12, h - 6 - bh, 9, bh); }); }, 72, 64); decal(g, t, 0.07, 0.06, [0, -0.12, 0.077], [0, 0, 0], true); });
    this.shoes('sneaker', m(0x27c2a8, 0.25), m(0xf4f4f4, 0.5), m(0x9cff5a, 0.4));
    this.torso(teal);
    mesh(TOR(0.13, 0.05, Math.PI * 1.3, 12, 26), teal, this.body, [0, 0.59, -0.04], [1, 1, 1.2], [Math.PI / 2 + 0.3, 0, Math.PI * 0.85]); // hood
    mesh(BOX(0.2, 0.08, 0.03, 0.02), m(0x186b68, 0.8), this.body, [0, 0.33, torsoR(0.33) + 0.002]); // pocket
    mesh(CYL(0.19, 0.188, 0.04, 30), m(0x186b68, 0.8), this.body, [0, 0.27, 0]);
    // the heartbeat line glows on the chest
    const beat = textTexture((c, w, h) => { c.strokeStyle = '#fff'; c.lineWidth = 5; c.shadowColor = '#7ef7ff'; c.shadowBlur = 14; c.beginPath(); c.moveTo(0, h / 2); [[60, h / 2], [80, 10], [100, h - 8], [118, h / 2], [w, h / 2]].forEach(([x, y]) => c.lineTo(x, y)); c.stroke(); const gr = c.createLinearGradient(0, 0, w, 0); gr.addColorStop(0, '#ff6b9a'); gr.addColorStop(0.5, '#ffd36b'); gr.addColorStop(1, '#6bffb0'); c.globalCompositeOperation = 'source-in'; c.fillStyle = gr; c.fillRect(0, 0, w, h); }, 256, 64);
    this.beat = this.chestPrint(beat, 0.24, 0.06, 0, 0.43, true, 0.008);
    for (const sx of [-1, 1]) mesh(CYL(0.005, 0.005, 0.12, 6), m(0xe8e8e8, 0.7), this.body, [sx * 0.03, 0.51, torsoR(0.51) + 0.012]);
    mesh(TOR(0.085, 0.006, Math.PI * 2, 6, 30), m(0xc8ccd4, 0.2, { metalness: 0.9 }), this.body, [0, 0.55, 0.06], [1, 1, 1], [1.2, 0, 0]);
    mesh(CYL(0.028, 0.028, 0.008, 20), m(0x111111, 0.2), this.body, [0, 0.47, torsoR(0.47) + 0.02], null, [Math.PI / 2, 0, 0]); mesh(CYL(0.01, 0.01, 0.01, 12), m(0xc41f24, 0.4), this.body, [0, 0.47, torsoR(0.47) + 0.022], null, [Math.PI / 2, 0, 0]);
    this.sleeves(teal, { cuff: m(0x186b68, 0.8) });
    this.hairCap(hair, { back: 0.55, theta: 0.52, r: 1.04 });
    this.locks(hair, [[-0.12, 0.25, 0.12, 0.6, 0, 0.6, 0.8, 0.5, 0.5], [0.08, 0.28, 0.12, 0.6, 0, -0.5, 0.75, 0.5, 0.5], [0.0, 0.31, -0.04, -0.2, 0, 0, 1.0, 0.45, 0.8], [0.22, 0.18, 0.1, 0.3, 0.3, -1.0, 0.5, 0.55, 0.45], [-0.23, 0.16, 0.08, 0.2, -0.3, 1.0, 0.5, 0.6, 0.45]]);
    // headphones
    const hp = new THREE.Group(); hp.position.y = 0.02; this.head.add(hp); this.headphones = hp;
    mesh(TOR(0.33, 0.026, Math.PI, 10, 36), m(0x1a1a1c, 0.4), hp, [0, 0.0, 0.0]);
    for (const sx of [-1, 1]) {
      const cup = new THREE.Group(); cup.position.set(sx * 0.32, -0.04, 0); cup.rotation.z = Math.PI / 2; hp.add(cup);
      mesh(CYL(0.12, 0.12, 0.09, 30), m(0x1a1a1c, 0.35), cup); mesh(CYL(0.13, 0.13, 0.035, 30), m(0x2a2a2e, 0.5), cup, [0, sx * -0.04, 0]);
      mesh(CYL(0.09, 0.09, 0.094, 30), m(0xb3141c, 0.35), cup, [0, 0.0, 0]);
      const cap = mesh(new THREE.CircleGeometry(0.088, 30), decalMat(words('AUDIO', { bg: '#b3141c', size: 0.38 })), cup, [0, sx * 0.048, 0], null, [sx * -Math.PI / 2, 0, sx > 0 ? Math.PI / 2 : -Math.PI / 2]); cap.castShadow = false;
    }
    this.hold(1, this.mic(), { show: a => !['type', 'sit', 'wait', 'sleep', 'drink'].includes(a) });
  }

  // Editor: EDITOR headband, wild hair, black tracksuit with a red cross and film-strip sleeves, utility belt with scissors, laptop
  editor() {
    this.F = { eyes: 'normal', lid: 0.25, lidTilt: -0.32, brows: 'angry', browThick: 0.024, mouth: 'teeth', mustache: 'thick', goatee: 'wide', stubble: 0.28, vein: true, sweat: true };
    const black = m(0x141416, 0.4), matte = m(0x18181b, 0.8), red = m(0xd11f2c, 0.5), white = m(0xeeeeee, 0.6), hair = m(0x141012, 0.55);
    this.legsWith(black);
    this.legs.forEach((g, i) => { if (i) decal(g, words('00:12:34:00', { size: 0.5 }), 0.17, 0.035, [0.068, -0.11, 0.02], [0, Math.PI / 2 - 0.3, Math.PI / 2]); });
    this.shoes('sneaker', m(0xb3141c, 0.3), m(0xf4f4f4, 0.5), m(0x141416, 0.4));
    this.torso(black);
    mesh(CYL(0.12, 0.135, 0.06, 26), black, this.body, [0, 0.6, 0]); // stand collar
    mesh(BOX(0.006, 0.3, 0.006, 0.002), m(0x8b8b90, 0.3, { metalness: 0.8 }), this.body, [0, 0.43, torsoR(0.43) + 0.002]);
    mesh(BOX(0.05, 0.012, 0.01, 0.003), red, this.body, [0.07, 0.48, torsoR(0.48) + 0.004]); mesh(BOX(0.012, 0.05, 0.01, 0.003), red, this.body, [0.07, 0.48, torsoR(0.48) + 0.004]);
    // belt, pouches, scissors
    mesh(CYL(0.197, 0.197, 0.04, 30), matte, this.body, [0, 0.31, 0]); mesh(BOX(0.05, 0.035, 0.02, 0.006), m(0x9aa0a8, 0.25, { metalness: 0.9 }), this.body, [0, 0.31, 0.2]);
    for (const sx of [-1, 1]) mesh(BOX(0.06, 0.07, 0.04, 0.012), matte, this.body, [sx * 0.15, 0.29, 0.12], null, [0, sx * 0.7, 0]);
    const sc = new THREE.Group(); sc.position.set(-0.17, 0.25, 0.13); sc.rotation.set(0, -0.6, 0.2); this.body.add(sc); this.scissors(sc, 0.8);
    this.arms.forEach((g, i) => { // film strip along the sleeve
      mesh(S(0.072, 16, 12), black, g, [0, -0.005, 0]); mesh(CAP(0.058, 0.11), black, g, [0, -0.085, 0]);
      const film = textTexture((c, w, h) => { c.fillStyle = '#222'; c.fillRect(0, 0, w, h); c.fillStyle = '#ddd'; for (let k = 0; k < 8; k++) { c.fillRect(4, 6 + k * 16, 8, 8); c.fillRect(w - 12, 6 + k * 16, 8, 8); } }, 40, 128);
      bandPrint(g, 0.0595, 0.12, film, 0.6, [0, -0.085, 0], [0, (i ? 1 : -1) * Math.PI / 2, 0]);
      mesh(CYL(0.056, 0.054, 0.03, 16), red, g, [0, -0.158, 0]);
      const hand = g.userData.hand; mesh(S(0.05, 16, 12), this.skin, hand, [0, 0.01, 0]); mesh(new THREE.SphereGeometry(0.052, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.6), matte, hand, [0, 0.012, 0], null, [Math.PI, 0, 0]); // fingerless gloves
    });
    this.hairCap(hair, { back: 0.5, theta: 0.52, r: 1.04 });
    this.spikes(hair, 11, { len: 0.17, rad: 0.075, tilt: 0.9, seed: 3, y0: 0.2 });
    this.locks(hair, [[-0.12, 0.27, 0.1, 0.7, 0, 0.7, 0.8, 0.55, 0.5], [0.1, 0.29, 0.08, 0.6, 0, -0.6, 0.75, 0.55, 0.5]]);
    const band = new THREE.Group(); band.position.set(0, 0.13, -0.01); band.rotation.x = -0.18; this.head.add(band);
    mesh(CYL(0.305, 0.305, 0.075, 40, true), matte, band, [0, 0, 0], [1.05, 1, 1.0]);
    bandPrint(band, 0.308, 0.065, words('EDITOR', { size: 0.78 }), 1.15, [0, 0, 0], null, [1.05, 1, 1.0]);
    this.hold(0, this.laptop(0x37ff7a), { show: a => !['type', 'sit', 'wait', 'sleep', 'drink'].includes(a) });
  }

  // Performance Reviewer: neat black hair, rectangular glasses, black suit with lime pinstripes, lime tie, REVIEWER badge,
  // pocket watch, gavel, clipboard marked FAIL. Arms crossed, deeply unimpressed.
  reviewer() {
    this.F = { eyes: 'normal', lid: 0.42, lidTilt: -0.25, brows: 'angry', browThick: 0.024, mouth: 'frown', stubble: 0.1, blush: 0.55 };
    const stripe = textTexture((c, w, h) => { c.fillStyle = '#1c1d1a'; c.fillRect(0, 0, w, h); c.fillStyle = '#9bff3a'; for (let x = 0; x < w; x += 22) c.fillRect(x, 0, 2.5, h); }, 256, 64);
    stripe.wrapS = stripe.wrapT = THREE.RepeatWrapping; stripe.repeat.set(2.4, 1);
    const suit = new THREE.MeshStandardMaterial({ map: stripe, roughness: 0.6 });
    const legT = stripe.clone(); legT.needsUpdate = true; legT.repeat.set(0.9, 1); legT.rotation = Math.PI / 2; legT.center.set(0.5, 0.5);
    const legM = new THREE.MeshStandardMaterial({ map: legT, roughness: 0.6 });
    const shirt = m(0x2a2340, 0.7), lime = m(0x8cf02a, 0.5), hair = m(0x121014, 0.5);
    this.legsWith(legM);
    this.shoes('dress', m(0x121214, 0.2), null, lime);
    this.torso(suit);
    mesh(new THREE.ConeGeometry(0.08, 0.16, 3), shirt, this.body, [0, 0.54, 0.135], [1, 1, 0.3], [0, 0, Math.PI]);
    mesh(new THREE.ConeGeometry(0.026, 0.16, 4), lime, this.body, [0, 0.49, 0.18], [1, 1, 0.4], [0.18, 0, Math.PI]);
    this.lapels(suit, { w: 0.06, low: 0.4, open: 0 });
    this.chestPrint(words('REVIEWER', { fg: '#111', bg: '#f4f4f4', size: 0.55, border: '#4aa3ff' }), 0.085, 0.035, 0.1, 0.46, false, 0.02);
    // pocket watch on a chain
    mesh(CYL(0.03, 0.03, 0.012, 22), m(0xc0c4cc, 0.2, { metalness: 0.9 }), this.body, [0.08, 0.32, torsoR(0.32) + 0.012], null, [Math.PI / 2, 0, 0]);
    mesh(new THREE.CircleGeometry(0.024, 20), m(0xffffff, 0.4), this.body, [0.08, 0.32, torsoR(0.32) + 0.0185]);
    const chain = new THREE.CatmullRomCurve3([[0.08, 0.35, 0.2], [0.03, 0.33, 0.21], [-0.04, 0.36, 0.205], [-0.1, 0.38, 0.19]].map(p => new THREE.Vector3(...p)));
    mesh(new THREE.TubeGeometry(chain, 16, 0.004, 5), m(0xc0c4cc, 0.2, { metalness: 0.9 }), this.body);
    const gv = new THREE.Group(); gv.position.set(0.19, 0.3, 0.02); gv.rotation.set(0, 0, -0.4); this.body.add(gv);
    mesh(CYL(0.008, 0.008, 0.16, 8), m(0x6b3a22, 0.5), gv, [0, 0, 0]); mesh(CYL(0.025, 0.025, 0.07, 14), m(0x6b3a22, 0.5), gv, [0, 0.08, 0], null, [0, 0, Math.PI / 2]);
    this.sleeves(suit, { cuff: shirt });
    this.hairCap(hair, { back: 0.45, theta: 0.52, r: 1.045, fade: m(0x3a2c26, 0.95) });
    this.locks(hair, [[0, 0.27, 0.06, 0.2, 0, 0, 1.1, 0.45, 0.85], [-0.2, 0.22, 0.1, 0.3, -0.4, 0.5, 0.5, 0.45, 0.45], [0.2, 0.22, 0.1, 0.3, 0.4, -0.5, 0.5, 0.45, 0.45]]);
    this.fringe(hair, 6, { y: 0.17, z: 0.22, w: 0.32, len: 0.07, tilt: 0.45, rad: 0.04 });
    this.roundGlasses(m(0x9aa0a8, 0.25, { metalness: 0.9 }), { r: 0.062, rect: true });
    this.hold(0, this.clipboard(), { show: a => !['type', 'sit', 'wait', 'sleep', 'drink'].includes(a) });
  }

  // The Lover: curly hair, wink, braces, burgundy velvet tailcoat, black bow tie, LOVER pin, rose, silver tray with a martini, bouquet
  lover() {
    this.F = { eyes: 'normal', wink: true, brows: 'raised', browThick: 0.023, mouth: 'braces', mustache: 'thin', goatee: 'wide', stubble: 0.3, blush: 0.75 };
    const velvet = m(0x6a0f22, 0.95), black = m(0x111113, 0.6), white = m(0xf7f4ee, 0.6), gold = m(0xdcae4c, 0.25, { metalness: 0.85 }), hair = m(0x151012, 0.55);
    this.legsWith(black, { stripe: gold });
    this.shoes('dress', m(0x121214, 0.2), gold, black);
    this.torso(white);
    mesh(new THREE.ConeGeometry(0.03, 0.2, 4), m(0x8e1c34, 0.5), this.body, [0.01, 0.47, torsoR(0.47) + 0.005], [1, 1, 0.3], [0, 0, Math.PI + 0.2]); // sash
    this.jacket(velvet, { open: 0.5, bottom: 0.3 });
    this.jacket(velvet, { back: 1.0, bottom: 0.08, flare: 0.25 }); // tails
    this.lapels(black, { w: 0.055, low: 0.36 });
    const bow = new THREE.Group(); bow.position.set(0, 0.585, 0.13); this.body.add(bow);
    for (const sx of [-1, 1]) mesh(new THREE.ConeGeometry(0.04, 0.075, 14), black, bow, [sx * 0.034, 0, 0], [1, 1, 0.55], [0, 0, sx * Math.PI / 2]);
    mesh(S(0.017, 10, 8), black, bow);
    const rose = new THREE.Group(); rose.position.set(0.115, 0.5, torsoR(0.5) * 1.1); this.body.add(rose); this.rose(rose, 0.03);
    this.chestPrint(words('LOVER', { fg: '#f4cf6a' }), 0.1, 0.034, -0.1, 0.45, false, 0.025);
    for (const y of [0.33, 0.39]) for (const sx of [-1, 1]) mesh(S(0.01, 8, 6), gold, this.body, [sx * 0.05, y, torsoR(y) * 1.07]);
    this.sleeves(velvet, { cuff: white, wrist: gold });
    // curls
    this.hairCap(hair, { back: 0.55, theta: 0.52, r: 1.03 });
    const curls = [];
    for (let i = 0; i < 46; i++) {
      const a = i * 2.399, k = (i + 0.5) / 46, el = 0.15 + k * 1.15; // spiral over the crown and down the back/sides
      const dir = new THREE.Vector3(Math.sin(a) * Math.sin(el), Math.cos(el), Math.cos(a) * Math.sin(el));
      if (dir.z > 0.55 && dir.y < 0.62) continue; // keep the face clear
      const p = dir.multiplyScalar(HEAD_R * 1.04); curls.push([p.x * HEAD_S[0], p.y * HEAD_S[1] + 0.02, p.z * HEAD_S[2] - 0.01, 0.9 + (i % 3) * 0.12]);
    }
    this.curls(hair, curls, 0.06);
    this.curls(hair, [[-0.13, 0.24, 0.17, 0.85], [-0.02, 0.27, 0.18, 0.9], [0.1, 0.25, 0.18, 0.85], [0.19, 0.2, 0.16, 0.75], [-0.21, 0.19, 0.15, 0.75], [-0.27, -0.05, 0.02, 0.7], [0.27, -0.05, 0.02, 0.7], [-0.2, -0.12, -0.15, 0.8], [0.2, -0.12, -0.15, 0.8], [0, -0.1, -0.26, 0.9]], 0.06);
    for (const sx of [-1, 1]) mesh(CAP(0.02, 0.06, 6), hair, this.head, [sx * 0.265, -0.06, 0.08], [1, 1, 0.6]); // sideburns
    this.tray = this.hold(1, this.trayWithGlass(), { upright: true, show: a => ['stand', 'walk', 'serve', 'dance', 'cheer', 'inspect'].includes(a) });
    this.bouquet = this.hold(0, this.flowers(), { show: a => ['gift', 'walk', 'stand', 'dance', 'cheer'].includes(a) });
  }

  // Web Developer: messy hair, glowing teal cat-ear headset, sleepy eyes with bags, sweat drop, teal WEB DEV hoodie with
  // circuit lines, code-print pajama pants, fuzzy orange slippers, WEB DEV coffee mug
  webdev() {
    this.F = { eyes: 'normal', lid: 0.55, bags: true, brows: 'worried', browThick: 0.022, mouth: 'tired', mustache: 'thin', soulPatch: true, stubble: 0.22, sweat: true, blush: 0.45 };
    const hoodie = m(0x2bb6c9, 0.75), dark = m(0x168a9a, 0.75), hair = m(0x141012, 0.55);
    const code = textTexture((c, w, h) => { c.fillStyle = '#1b2440'; c.fillRect(0, 0, w, h); c.fillStyle = '#9fb3e0'; c.font = '9px Consolas, monospace'; for (let y = 8; y < h; y += 10) c.fillText(['<div> const {', '</> npm run', 'fn() => css', '0101 git push'][(y / 10 | 0) % 4], (y * 7) % 12 - 6, y); }, 128, 128);
    this.legsWith(new THREE.MeshStandardMaterial({ map: code, roughness: 0.8 }), { wide: 1.1 });
    this.legs.forEach(g => mesh(CYL(0.064, 0.06, 0.03, 16), m(0x1b2440, 0.8), g, [0, -0.2, 0]));
    this.shoes('slipper', m(0xe8742c, 1.0));
    this.torso(hoodie);
    mesh(TOR(0.13, 0.05, Math.PI * 1.3, 12, 26), hoodie, this.body, [0, 0.59, -0.04], [1, 1, 1.2], [Math.PI / 2 + 0.3, 0, Math.PI * 0.85]);
    mesh(BOX(0.2, 0.08, 0.03, 0.02), dark, this.body, [0, 0.33, torsoR(0.33) + 0.002]);
    mesh(CYL(0.19, 0.188, 0.04, 30), dark, this.body, [0, 0.27, 0]);
    for (const sx of [-1, 1]) mesh(CYL(0.005, 0.005, 0.12, 6), m(0xe8e8e8, 0.7), this.body, [sx * 0.03, 0.51, torsoR(0.51) + 0.012]);
    mesh(S(0.014, 8, 6), m(0x8a5a3c, 0.5), this.body, [0.03, 0.44, torsoR(0.44) + 0.016]); // tiny mug charm
    const circuit = textTexture((c, w, h) => { c.strokeStyle = '#c9fbff'; c.lineWidth = 3; c.shadowColor = '#5ff4ff'; c.shadowBlur = 10; [[10, 120, 40, 90, 40, 20], [60, 128, 60, 70, 100, 40], [118, 110, 90, 80, 90, 10]].forEach(([a, b, x, y, z, q]) => { c.beginPath(); c.moveTo(a, b); c.lineTo(x, y); c.lineTo(z, q); c.stroke(); c.beginPath(); c.arc(z, q, 4, 0, 7); c.stroke(); }); }, 128, 128);
    this.circuit = [-1, 1].map(sx => this.chestPrint(circuit, 0.12, 0.14, sx * 0.13, 0.42, true, 0.006));
    this.chestPrint(words('WEB DEV', { size: 0.62 }), 0.11, 0.035, 0.0, 0.47, true, 0.01);
    this.sleeves(hoodie, { cuff: dark });
    this.arms.forEach(g => this.circuit.push(bandPrint(g, 0.06, 0.12, circuit, 0.9, [0, -0.085, 0], [0, Math.PI, 0])));
    this.hairCap(hair, { back: 0.55, theta: 0.52, r: 1.04 });
    this.locks(hair, [[0.0, 0.3, -0.02, -0.1, 0, 0, 1.05, 0.45, 0.9], [-0.22, 0.15, 0.1, 0.3, -0.3, 1.0, 0.5, 0.6, 0.45], [0.22, 0.15, 0.1, 0.3, 0.3, -1.0, 0.5, 0.6, 0.45]]);
    this.fringe(hair, 7, { y: 0.18, z: 0.22, w: 0.38, len: 0.09, tilt: 0.35, rad: 0.043 });
    // cat-ear headset
    const hp = new THREE.Group(); hp.position.y = 0.03; this.head.add(hp); const shell = m(0x2b2f36, 0.35), cyan = glowM(0x63f3ff);
    mesh(TOR(0.32, 0.022, Math.PI, 10, 36), shell, hp, [0, 0.0, -0.02]);
    for (const sx of [-1, 1]) {
      const e = new THREE.Group(); e.position.set(sx * 0.17, 0.25, -0.02); e.rotation.z = sx * -0.45; hp.add(e); this.ears.push(e); e.userData.z = e.rotation.z;
      mesh(new THREE.ConeGeometry(0.09, 0.15, 18), shell, e, [0, 0.06, 0], [1, 1, 0.42]);
      const inner = mesh(new THREE.ConeGeometry(0.058, 0.1, 16), cyan, e, [0, 0.05, 0.026], [1, 1, 0.2]); inner.castShadow = false;
      const cup = mesh(CYL(0.075, 0.075, 0.05, 24), shell, hp, [sx * 0.305, -0.06, 0.0], null, [0, 0, Math.PI / 2]);
      mesh(TOR(0.06, 0.008, Math.PI * 2, 6, 24), cyan, hp, [sx * 0.335, -0.06, 0.0], null, [0, Math.PI / 2, 0]);
    }
    mesh(CYL(0.006, 0.006, 0.12, 6), shell, hp, [0.27, -0.12, 0.08], null, [0.2, 0.3, 1.2]); // mic boom
    this.hold(0, this.mug(), { upright: true, show: a => ['stand', 'walk', 'drink', 'sleep', 'look', 'think'].includes(a) });
  }

  // ---------------------------------------------------------------- props
  rose(g, s = 0.03) {
    const red = m(0xc0142a, 0.5);
    mesh(S(s, 12, 10), red, g); for (let i = 0; i < 5; i++) { const a = i * 1.2566; mesh(S(s * 0.7, 10, 8), red, g, [Math.cos(a) * s * 0.7, -s * 0.2, Math.sin(a) * s * 0.7], [1, 0.7, 0.5], [0, -a, 0.5]); }
    mesh(S(s * 0.6, 8, 6), m(0x2f7a32, 0.6), g, [s * 0.9, -s * 0.8, 0], [1, 0.4, 0.6]);
  }
  pawn(parent, x, y, mat) {
    const g = new THREE.Group(); const r = torsoR(y) * 1.1; g.position.set(x, y, Math.sqrt(Math.max(0, r * r - x * x))); g.rotation.y = Math.asin(x / r); parent.add(g);
    mesh(CYL(0.009, 0.014, 0.012, 10), mat, g, [0, -0.012, 0.01]); mesh(CYL(0.005, 0.008, 0.016, 8), mat, g, [0, 0.0, 0.01]); mesh(S(0.008, 8, 6), mat, g, [0, 0.013, 0.01]);
  }
  coffee(sleeve) {
    const g = new THREE.Group(); g.position.set(0, -0.02, 0.04);
    mesh(CYL(0.038, 0.03, 0.1, 18), m(0xf8f6f1, 0.5), g, [0, 0.0, 0]); mesh(CYL(0.039, 0.036, 0.04, 18), sleeve, g, [0, 0.0, 0]); mesh(CYL(0.041, 0.04, 0.014, 18), m(0xf8f6f1, 0.4), g, [0, 0.055, 0]);
    return g;
  }
  mug() {
    const g = new THREE.Group(); g.position.set(0, -0.0, 0.05);
    mesh(CYL(0.042, 0.038, 0.09, 20), m(0xd8c2a8, 0.4), g); mesh(TOR(0.026, 0.008, Math.PI * 1.4, 6, 14), m(0xd8c2a8, 0.4), g, [0.045, 0, 0], null, [0, 0, -0.7]);
    mesh(CYL(0.037, 0.037, 0.004, 20), m(0x4a2a14, 0.3), g, [0, 0.04, 0]);
    decal(g, words('WEB DEV', { fg: '#fff', bg: '#5a3a24', size: 0.55 }), 0.05, 0.03, [0, 0, 0.0425]);
    this.steam = []; for (let i = 0; i < 3; i++) { const s = mesh(S(0.012, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.4, depthWrite: false }), g, [(i - 1) * 0.015, 0.07 + i * 0.02, 0]); s.castShadow = false; this.steam.push(s); }
    return g;
  }
  tablet() { const g = new THREE.Group(); mesh(BOX(0.13, 0.18, 0.012, 0.008), m(0x2a2b2f, 0.35, { metalness: 0.4 }), g, [0, -0.02, 0], null, [0.2, 0, 0.1]); return g; }
  marker() { const g = new THREE.Group(); g.rotation.x = -1.2; mesh(CYL(0.012, 0.012, 0.14, 10), m(0xf6f6f6, 0.5), g, [0, 0.03, 0.03]); mesh(CYL(0.013, 0.013, 0.04, 10), m(0x111111, 0.5), g, [0, 0.11, 0.03]); return g; }
  notebook() {
    const g = new THREE.Group(); g.position.set(0, -0.02, 0.05); g.rotation.set(-0.3, 0.3, 0);
    mesh(BOX(0.11, 0.14, 0.02, 0.004), m(0xf6f3ea, 0.8), g); decal(g, textTexture((c, w, h) => { c.fillStyle = '#fbfaf5'; c.fillRect(0, 0, w, h); c.strokeStyle = '#222'; c.lineWidth = 2; for (let i = 0; i < 14; i++) { c.beginPath(); c.arc(64 + Math.cos(i) * 20, 70 + Math.sin(i * 1.3) * 18, 10 + i, i, i + 3); c.stroke(); } }, 128, 160), 0.1, 0.13, [0, 0, 0.011]);
    for (let i = 0; i < 6; i++) mesh(TOR(0.008, 0.002, Math.PI * 2, 4, 10), m(0x888888, 0.3, { metalness: 0.8 }), g, [-0.045 + i * 0.018, 0.072, 0], null, [0, Math.PI / 2, 0]);
    mesh(CYL(0.005, 0.005, 0.12, 6), m(0x222222, 0.5), g, [0.06, 0.02, 0.02], null, [0, 0, 0.4]);
    return g;
  }
  scroll() {
    const g = new THREE.Group(); g.position.set(0, 0, 0.04);
    const geo = new THREE.PlaneGeometry(0.09, 0.62, 1, 40), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = (0.31 - y) / 0.62; p.setXYZ(i, p.getX(i) + Math.sin(k * 7) * 0.04, -k * 0.5, Math.sin(k * 5 + 1) * 0.08 + k * 0.12); }
    geo.computeVertexNormals();
    const lines = textTexture((c, w, h) => { c.fillStyle = '#fbf8f1'; c.fillRect(0, 0, w, h); c.fillStyle = '#9a96a3'; for (let y = 20; y < h; y += 26) c.fillRect(12, y, w - 24 - (y * 13 % 30), 5); }, 64, 512);
    mesh(geo, new THREE.MeshStandardMaterial({ map: lines, side: THREE.DoubleSide, roughness: 0.9 }), g);
    mesh(CYL(0.018, 0.018, 0.1, 12), m(0xf3efe6, 0.8), g, [0, 0.0, 0], null, [0, 0, Math.PI / 2]);
    return g;
  }
  megaphone() {
    const g = new THREE.Group(); g.position.set(0, -0.03, 0.03); g.rotation.x = Math.PI * 0.85;
    mesh(CYL(0.035, 0.1, 0.18, 22, true), new THREE.MeshStandardMaterial({ color: 0xd7262b, roughness: 0.4, side: THREE.DoubleSide }), g, [0, 0.1, 0]);
    mesh(CYL(0.09, 0.09, 0.005, 22), m(0xf6f4ef, 0.6), g, [0, 0.175, 0]); mesh(CYL(0.04, 0.04, 0.03, 16), m(0x2a2a2a, 0.5), g, [0, 0.19, 0]);
    mesh(TOR(0.101, 0.008, Math.PI * 2, 6, 24), m(0xf6f4ef, 0.5), g, [0, 0.19, 0], null, [Math.PI / 2, 0, 0]);
    mesh(CYL(0.032, 0.032, 0.05, 14), m(0xd7262b, 0.4), g, [0, -0.005, 0]); mesh(BOX(0.025, 0.07, 0.03, 0.01), m(0x222222, 0.5), g, [0, 0.03, -0.04]);
    return g;
  }
  mic() { const g = new THREE.Group(); g.position.set(0, -0.02, 0.03); g.rotation.x = -0.9; mesh(CYL(0.016, 0.012, 0.13, 12), m(0x1a1a1c, 0.35), g, [0, 0.03, 0]); mesh(S(0.034, 16, 12), m(0x7c8088, 0.35, { metalness: 0.7 }), g, [0, 0.11, 0]); return g; }
  laptop(color) {
    const g = new THREE.Group(); g.position.set(0.05, -0.02, 0.08); g.rotation.set(0, 0.4, 0);
    mesh(BOX(0.24, 0.012, 0.16, 0.005), m(0x2a2b30, 0.35, { metalness: 0.5 }), g); decal(g, textTexture((c, w, h) => { c.fillStyle = '#1a1a1a'; c.fillRect(0, 0, w, h); c.fillStyle = '#2fff7a'; for (let i = 0; i < 40; i++) c.fillRect(6 + (i % 10) * 12, 6 + ((i / 10) | 0) * 12, 9, 8); }, 128, 64), 0.2, 0.1, [0, 0.007, 0.01], [-Math.PI / 2, 0, 0], true);
    const lid = new THREE.Group(); lid.position.set(0, 0.006, -0.08); lid.rotation.x = -0.25; g.add(lid);
    mesh(BOX(0.24, 0.16, 0.01, 0.005), m(0x2a2b30, 0.35, { metalness: 0.5 }), lid, [0, 0.08, 0]);
    this.laptopScreen = decal(lid, textTexture((c, w, h) => { c.fillStyle = '#0d1410'; c.fillRect(0, 0, w, h); c.fillStyle = '#3a8f5c'; c.fillRect(6, 6, 70, 40); c.fillStyle = '#7a4fd0'; c.fillRect(82, 6, 40, 40); ['#37ff7a', '#ff4a5a', '#3aa0ff', '#ffd36b'].forEach((col, i) => { c.fillStyle = col; c.fillRect(6 + i * 25, 56 + i * 6, 40, 5); }); }, 128, 96), 0.22, 0.14, [0, 0.08, 0.006], [0, 0, 0], true);
    return g;
  }
  magnifier() {
    const g = new THREE.Group(); g.position.set(0, -0.01, 0.02); g.rotation.set(-1.0, 0, 0);
    mesh(CYL(0.012, 0.014, 0.1, 10), m(0x2a2a2a, 0.5), g, [0, 0.04, 0]);
    mesh(TOR(0.07, 0.011, Math.PI * 2, 8, 30), m(0x5a5f66, 0.25, { metalness: 0.8 }), g, [0, 0.165, 0], null, [Math.PI / 2, 0, 0]);
    mesh(CYL(0.068, 0.068, 0.006, 28), new THREE.MeshStandardMaterial({ color: 0xd6f0ff, roughness: 0.02, metalness: 0.2, transparent: true, opacity: 0.3, depthWrite: false }), g, [0, 0.165, 0]);
    return g;
  }
  papers() { const g = new THREE.Group(); g.position.set(0, -0.03, 0.05); g.rotation.set(-0.4, -0.3, 0.2); for (let i = 0; i < 3; i++) { const t = textTexture((c, w, h) => { c.fillStyle = '#fbfbf8'; c.fillRect(0, 0, w, h); c.fillStyle = '#9a9aa3'; for (let y = 14; y < h - 8; y += 12) c.fillRect(8, y, w - 16 - (y * 7 % 25), 4); }, 96, 128); decal(g, t, 0.12, 0.16, [i * 0.012, i * 0.008, i * 0.004], [0, 0, (i - 1) * 0.12]).material.side = THREE.DoubleSide; } return g; }
  clipboard() {
    const g = new THREE.Group(); g.position.set(0.02, -0.02, 0.06); g.rotation.set(-0.15, 0.5, 0.1);
    mesh(BOX(0.13, 0.17, 0.008, 0.006), m(0xa8784a, 0.6), g); mesh(BOX(0.05, 0.02, 0.014, 0.004), m(0x9aa0a8, 0.3, { metalness: 0.8 }), g, [0, 0.08, 0.004]);
    decal(g, textTexture((c, w, h) => { c.fillStyle = '#fbfaf6'; c.fillRect(0, 0, w, h); c.strokeStyle = '#d02a2a'; c.lineWidth = 6; c.strokeRect(14, 40, w - 28, 44); c.fillStyle = '#d02a2a'; c.font = `40px ${DISPLAY}`; c.textAlign = 'center'; c.fillText('FAIL', w / 2, 78); c.fillStyle = '#aaa'; for (let y = 100; y < h - 6; y += 12) c.fillRect(12, y, w - 30, 4); }, 112, 150), 0.11, 0.14, [0, -0.008, 0.006]);
    return g;
  }
  trayWithGlass() {
    const g = new THREE.Group(); g.position.set(0, 0.03, 0.02);
    const silver = m(0xd4d7de, 0.18, { metalness: 0.95 });
    mesh(CYL(0.13, 0.12, 0.012, 32), silver, g); mesh(TOR(0.128, 0.006, Math.PI * 2, 6, 32), silver, g, [0, 0.006, 0], null, [Math.PI / 2, 0, 0]);
    const glass = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.02, metalness: 0.1, transparent: true, opacity: 0.45, depthWrite: false });
    mesh(CYL(0.03, 0.03, 0.004, 16), glass, g, [0.02, 0.008, 0]); mesh(CYL(0.004, 0.004, 0.07, 8), glass, g, [0.02, 0.045, 0]);
    mesh(new THREE.ConeGeometry(0.05, 0.05, 20, 1, true), glass, g, [0.02, 0.1, 0], null, [Math.PI, 0, 0]);
    mesh(new THREE.ConeGeometry(0.042, 0.04, 20), m(0xf6d77a, 0.1, { transparent: true, opacity: 0.85 }), g, [0.02, 0.098, 0], null, [Math.PI, 0, 0]);
    mesh(S(0.009, 8, 6), m(0x6d9a3a, 0.5), g, [0.03, 0.09, 0.01]);
    return g;
  }
  flowers() {
    const g = new THREE.Group(); g.position.set(0, 0.0, 0.05); g.rotation.set(-0.6, 0, 0.3);
    mesh(new THREE.ConeGeometry(0.06, 0.16, 16, 1, true), new THREE.MeshStandardMaterial({ color: 0xf2efe8, roughness: 0.9, side: THREE.DoubleSide }), g, [0, 0.03, 0], null, [Math.PI, 0, 0]);
    for (let i = 0; i < 7; i++) { const a = i * 0.9, r = i ? 0.045 : 0; const rg = new THREE.Group(); rg.position.set(Math.cos(a) * r, 0.13 + (i % 2) * 0.012, Math.sin(a) * r); g.add(rg); this.rose(rg, 0.026); }
    for (let i = 0; i < 5; i++) { const a = i * 1.3; mesh(S(0.03, 8, 6), m(0x2f7a32, 0.6), g, [Math.cos(a) * 0.07, 0.11, Math.sin(a) * 0.07], [1, 0.3, 0.6], [0, -a, 0.6]); }
    return g;
  }
  scissors(g, s = 1) {
    const steel = m(0xc8ccd4, 0.2, { metalness: 0.9 }), grip = m(0xd11f2c, 0.4);
    for (const sx of [-1, 1]) { mesh(BOX(0.012 * s, 0.08 * s, 0.004, 0.002), steel, g, [sx * 0.006 * s, 0.05 * s, 0], null, [0, 0, sx * 0.15]); mesh(TOR(0.016 * s, 0.006 * s, Math.PI * 2, 6, 14), grip, g, [sx * 0.018 * s, -0.012 * s, 0]); }
  }
  clapper(g, s = 0.13) {
    const k = s / 0.13;
    mesh(BOX(0.13 * k, 0.09 * k, 0.012, 0.004), m(0x2a1f1a, 0.6), g);
    decal(g, words('DIRECTOR', { bg: '#3a2a22', size: 0.5 }), 0.11 * k, 0.04 * k, [0, -0.005, 0.007]);
    const st = textTexture((c, w, h) => { for (let i = -1; i < 9; i++) { c.fillStyle = i % 2 ? '#fff' : '#111'; c.beginPath(); c.moveTo(i * 20, h); c.lineTo(i * 20 + 10, 0); c.lineTo(i * 20 + 30, 0); c.lineTo(i * 20 + 20, h); c.fill(); } }, 160, 24);
    const top = mesh(BOX(0.13 * k, 0.022 * k, 0.012, 0.003), m(0x111111, 0.6), g, [0, 0.058 * k, 0], null, [0, 0, 0.18]); decal(top, st, 0.13 * k, 0.022 * k, [0, 0, 0.007]);
  }

  // ---------------------------------------------------------------- labels
  makeLabels() {
    const tag = document.createElement('div');
    tag.className = 'tag';
    tag.innerHTML = `<span class="dot"></span><b></b><span class="role"></span>`;
    tag.style.setProperty('--c', this.look.color);
    this.tagEl = tag; this.setName(this.name);
    this.tag = new CSS2DObject(tag); this.tag.position.set(0, this.look.top, 0); this.root.add(this.tag);
    const bub = document.createElement('div'); bub.className = 'bubble';
    this.bubbleEl = bub;
    this.bubble = new CSS2DObject(bub); this.bubble.position.set(0, this.look.top + 0.26, 0); this.root.add(this.bubble);
    this.bubbleT = 0;
  }

  setName(name) { this.name = name; this.tagEl.querySelector('b').textContent = name; }
  setRole(role) { this.role = role; this.tagEl.querySelector('.role').textContent = role.title; }
  setStatus(s) { this.tagEl.dataset.status = s; }

  say(text, secs = 2.5) {
    this.bubbleEl.textContent = text;
    this.bubbleEl.classList.add('show');
    this.bubbleT = secs;
  }

  // ---------- movement ----------
  walkPath(points, onArrive) {
    if (this.state === 'sit') this.standUp();
    this.path = points.slice(); this.onArrive = onArrive || null;
    this.state = this.path.length ? 'walk' : 'idle';
    this.activity = 'stand';
    if (!this.path.length && onArrive) onArrive();
  }

  sitAt(x, z, face, seatY, activity = 'sit') {
    this.root.position.x = x; this.root.position.z = z;
    this.targetFacing = face; this.seatY = seatY; this.state = 'sit'; this.activity = activity;
  }

  standUp() { this.state = 'idle'; this.seatY = 0; this.activity = 'stand'; }

  // a drink from the Lover: shows a cup in hand for a while
  giveDrink(secs = 7) {
    if (!this.gift) {
      const g = this.coffee(m(0xff7aa0, 0.6)); this.gift = this.hold(this.id === 'webdev' ? 1 : 0, g, { upright: true, show: () => this.drinkT > 0 });
      if (this.id === 'manager') this.gift.visible = false;
    }
    this.drinkT = secs;
  }

  // ---------- interaction ----------
  poke() {
    const now = performance.now();
    this.pokes = this.pokes.filter(t => now - t < 2500); this.pokes.push(now);
    this.sqV -= 7; this.wiggle = 1;
    if (this.state !== 'sit') this.jumpV = 2.2;
    this.setExpr('pinched', 0.9);
    this.blushM.opacity = 0.95;
    if (this.pokes.length >= 4) { this.spin = Math.PI * 2; this.say(any(SPAM_LINES)); this.pokes = []; }
    else this.say(any(this.lines.poke));
  }

  pickUp() {
    this.prevState = this.state;
    this.state = 'held'; this.path = []; this.seatY = 0;
    this.setExpr('surprised', 99);
    this.say('Eek! 😳', 1.5);
  }

  drop() { this.state = 'fall'; this.vy = 0; }

  setExpr(e, secs) { this.expr = e; this.exprT = secs; }

  // each character's own way of standing around
  signature(t) {
    const s = Math.sin, P = { armX: [0, 0], armZ: [0.12, 0.12], headX: 0, headY: 0, headZ: 0, roll: 0, bob: 0, lean: 0 };
    switch (this.id) {
      case 'manager': { const k = (s(t * 0.45) + 1) / 2; P.armX = [-1.25 - k * 0.5, -0.9]; P.armZ = [-0.55, -0.25]; P.headZ = 0.06; P.headY = s(t * 0.3) * 0.15; break; } // hand at the bow tie, coffee out
      case 'strategist': P.armX = [-0.15, -1.6 - s(t * 1.2) * 0.25]; P.armZ = [0.75, 0.1]; P.headZ = -0.08; P.headY = s(t * 0.4) * 0.2; break; // hand on hip, pointing the marker
      case 'researcher': { const look = s(t * 0.5) > -0.2; P.armX = [-0.95, look ? -2.15 : -1.1]; P.armZ = [-0.15, look ? -0.32 : 0]; P.headY = look ? 0.05 : s(t * 0.8) * 0.35; P.headX = -0.06; break; }
      case 'hookwriter': { const pump = s(t * 2.4) > 0.55; P.armX = [-0.9, pump ? -0.2 : -0.6]; P.armZ = [0.1, pump ? 2.5 : 1.6]; P.bob = Math.abs(s(t * 4)) * 0.025; P.headZ = s(t * 2) * 0.08; break; }
      case 'scriptwriter': { const drama = s(t * 0.35) > 0; P.armX = [drama ? -2.6 : -0.3, -0.9]; P.armZ = [drama ? -0.25 : 0.15, 0.35]; P.headX = drama ? -0.18 : 0.05; P.headZ = drama ? 0.1 : 0; break; }
      case 'visual': { const yell = s(t * 1.6) > 0; P.armX = [-1.25, -1.25]; P.armZ = [0.75 + (yell ? 0.15 : 0), 0.75]; P.headX = yell ? -0.1 : 0.04; P.lean = yell ? 0.08 : 0.02; break; }
      case 'audio': P.armX = [-2.6, -1.0]; P.armZ = [0.0, 0.25]; P.headZ = s(t * 3.6) * 0.12; P.bob = Math.abs(s(t * 3.6)) * 0.02; P.roll = s(t * 3.6) * 0.05; break; // hand on the headphones, bobbing
      case 'editor': { const k = s(t * 22) * 0.06; P.armX = [-1.05, -1.25 + k]; P.armZ = [-0.2, -0.35]; P.headX = 0.18; P.lean = 0.05; break; } // typing on the laptop in his hand
      case 'reviewer': P.armX = [-1.25, -1.25]; P.armZ = [-0.82, -0.82]; P.headY = s(t * 0.25) * 0.25; P.headX = -0.04; break; // arms crossed
      case 'lover': P.armX = [-0.95, -0.3]; P.armZ = [0.4, 2.2]; P.headZ = 0.14 + s(t * 1.2) * 0.05; P.roll = s(t * 1.2) * 0.04; break; // tray held high, flowers out
      case 'webdev': P.armX = [-1.55 - s(t * 0.6) * 0.15, -0.2]; P.armZ = [-0.35, 0.15]; P.headX = 0.12 + s(t * 0.5) * 0.06; P.headZ = s(t * 0.4) * 0.12; P.roll = s(t * 0.4) * 0.03; break; // sleepy sway with the mug
    }
    return P;
  }

  // ---------- per-frame ----------
  update(dt, t, camera) {
    this.phase += dt;
    const p = this.root.position;

    // movement
    if (this.state === 'walk' && this.path.length) {
      const target = this.path[0];
      const dx = target.x - p.x, dz = target.z - p.z, d = Math.hypot(dx, dz);
      const step = this.speed * dt;
      if (d <= step) {
        p.x = target.x; p.z = target.z; this.path.shift();
        if (!this.path.length) { this.state = 'idle'; const cb = this.onArrive; this.onArrive = null; cb && cb(); }
      } else {
        p.x += (dx / d) * step; p.z += (dz / d) * step;
        this.targetFacing = Math.atan2(dx, dz);
      }
    }
    if (this.state === 'held') {
      // position is driven by the pointer
    } else if (this.state === 'fall') {
      this.vy -= 14 * dt; p.y += this.vy * dt;
      if (p.y <= 0) {
        p.y = 0; this.sqV -= Math.min(10, -this.vy * 2.2); this.state = 'idle'; this.activity = 'stand';
        this.setExpr('pinched', 0.7);
        this.say(any(this.lines.drop));
        this.onLanded && this.onLanded();
      }
    } else {
      const ty = this.state === 'sit' ? this.seatY - (HIP - 0.06) * this.look.size : 0;
      p.y += (ty - p.y) * Math.min(1, dt * 10);
    }

    // facing (shortest angle)
    let da = this.targetFacing - this.facing;
    da = Math.atan2(Math.sin(da), Math.cos(da));
    this.facing += da * Math.min(1, dt * 9);
    if (this.spin > 0) { const s = Math.min(this.spin, dt * 14); this.spin -= s; this.facing += s; }
    this.root.rotation.y = this.facing;

    // squash spring + jump
    this.sqV += (1 - this.sq) * 220 * dt; this.sqV *= Math.exp(-11 * dt); this.sq += this.sqV * dt;
    this.sq = THREE.MathUtils.clamp(this.sq, 0.6, 1.4);
    this.jumpV -= 12 * dt; this.jumpY = Math.max(0, this.jumpY + this.jumpV * dt); if (this.jumpY === 0) this.jumpV = 0;

    // pose
    const walk = this.state === 'walk', sitting = this.state === 'sit', held = this.state === 'held' || this.state === 'fall';
    const w = this.phase * 9, act = this.activity;
    let bob = 0, legA = 0, armX = [0, 0], armZ = [0.12, 0.12], headX = 0, headY = 0, headZ = 0, bodyLean = 0, roll = 0;
    this.drinkT = Math.max(0, this.drinkT - dt);

    if (walk) {
      legA = Math.sin(w) * 0.6; bob = Math.abs(Math.sin(w)) * 0.035;
      armX = [-Math.sin(w) * 0.55, Math.sin(w) * 0.55]; bodyLean = 0.06;
      const style = this.look.walk;
      if (style === 'bounce') { bob = Math.abs(Math.sin(w * 0.7)) * 0.12; legA = Math.sin(w * 1.4) * 0.45; }
      if (style === 'groove') { roll = Math.sin(w * 0.5) * 0.1; headZ = Math.sin(w * 0.5) * 0.12; }
      if (style === 'strut') { roll = Math.sin(w) * 0.07; bodyLean = -0.04; }
      if (this.id === 'lover') { armX[1] = -0.3; armZ[1] = 2.2; } // tray stays up
      if (this.id === 'reviewer') { armX = [-1.25, -1.25]; armZ = [-0.82, -0.82]; }
      if (this.id === 'webdev') { armX[0] = -1.5; armZ[0] = -0.35; bob *= 0.5; this.speed = 1.1; }
      if (this.id === 'visual') { armX = [-1.1, -1.1]; armZ = [0.7, 0.7]; }
    } else if (held) {
      legA = Math.sin(this.phase * 18) * 0.7; armZ = [2.5 + Math.sin(this.phase * 12) * 0.25, 2.5 + Math.cos(this.phase * 12) * 0.25];
      bodyLean = Math.sin(this.phase * 4) * 0.12;
    } else {
      bob = Math.sin(this.phase * 2.2) * 0.008;
      headZ = Math.sin(this.phase * 0.9) * 0.04;
    }
    if (sitting) {
      this.legs.forEach(l => (l.rotation.x = -1.45));
      if (act === 'type') {
        const k = Math.sin(this.phase * 22);
        armX = [-1.2 + k * 0.12, -1.2 - k * 0.12]; armZ = [-0.12, -0.12]; headX = 0.14;
      } else if (act === 'wait') { armX = [-1.0, -1.0]; armZ = [0.0, 0.0]; headX = Math.sin(this.phase * 0.6) * 0.06; headY = Math.sin(this.phase * 0.35) * 0.4; }
      else if (act === 'sleep') { armX = [-1.35, -1.35]; armZ = [-0.45, -0.45]; headX = 0.55; headZ = 0.25; bob = Math.sin(this.phase * 1.4) * 0.01; }
      else if (act === 'celebrate') { armZ = [2.7 + Math.sin(this.phase * 14) * 0.2, 2.7 - Math.sin(this.phase * 14) * 0.2]; bob = Math.abs(Math.sin(this.phase * 10)) * 0.06; }
      else if (act === 'sad') { armX = [-0.9, -0.9]; armZ = [0.2, 0.2]; headX = 0.4; }
      else if (act === 'drink') { const s = (Math.sin(this.phase * 1.3) + 1) / 2; armX = [-0.6, -1.9 - s * 0.6]; armZ = [0.1, -0.3]; headX = -s * 0.2; }
      else { armX = [-0.45, -0.45]; armZ = [0.1, 0.1]; headY = Math.sin(this.phase * 0.5) * 0.25; }
    } else if (!walk && !held) {
      this.legs.forEach(l => (l.rotation.x *= 0.8));
      if (act === 'stand' && !(camera && this.hover)) {
        const P = this.signature(this.phase);
        ({ armX, armZ, headX, headY, headZ, roll } = P); bob += P.bob; bodyLean = P.lean;
      } else if (act === 'drink') { const s = (Math.sin(this.phase * 1.3) + 1) / 2; armX = [0, -1.6 - s * 0.9]; armZ = [0.12, -0.3]; headX = -s * 0.25; if (this.id === 'webdev') { armX = [-1.6 - s * 0.9, 0]; armZ = [-0.3, 0.12]; } }
      else if (act === 'browse') { armX = [0, -1.3 + Math.sin(this.phase * 1.5) * 0.15]; armZ = [0.12, 0.2]; headY = Math.sin(this.phase * 0.7) * 0.35; headX = -0.1; }
      else if (act === 'look') { armX = [0.2, 0.2]; armZ = [0.4, 0.4]; headX = -0.12; headY = Math.sin(this.phase * 0.4) * 0.3; }
      else if (act === 'think') { armX = [0, -2.2]; armZ = [0.12, -0.55]; headZ = 0.15; headX = -0.08; }
      else if (act === 'inspect') { // the Manager checking someone's work over their shoulder
        const k = Math.floor(this.phase / 2.6) % 3;
        bodyLean = 0.22; headX = 0.28 + Math.sin(this.phase * 2.2) * 0.05;
        if (k === 0) { armX = [-2.2, -0.85]; armZ = [-0.5, -0.2]; headY = Math.sin(this.phase * 0.8) * 0.2; } // hand on chin
        else if (k === 1) { armX = [-0.6, -1.6]; armZ = [0.1, -0.05]; headX = 0.2 + Math.abs(Math.sin(this.phase * 5)) * 0.12; } // pointing at the screen, nodding
        else { armX = [-1.3, -1.0]; armZ = [-0.55, -0.3]; headY = Math.sin(this.phase * 1.4) * 0.35; } // scanning
      }
      else if (act === 'serve') { armX = [-0.6, -1.25]; armZ = [0.2, -0.15]; bodyLean = 0.12; headZ = 0.15; } // offering the tray
      else if (act === 'gift') { armX = [-1.55, -0.3]; armZ = [-0.2, 2.0]; bodyLean = 0.14; headZ = 0.2; } // roses for the boss
      else if (act === 'dance') { const k = Math.sin(this.phase * 6); armX = [-0.4 + k * 0.3, -0.4 - k * 0.3]; armZ = [1.6 + k * 0.6, 1.6 - k * 0.6]; roll = k * 0.14; headZ = -k * 0.15; if (this.jumpY === 0 && Math.random() < dt * 1.5) this.jumpV = 2.4; this.targetFacing += dt * 1.2; }
      else if (act === 'cheer') { const k = Math.abs(Math.sin(this.phase * 7)); armX = [-0.2, -0.2]; armZ = [2.4 + k * 0.4, 2.4 + k * 0.4]; bob = k * 0.05; }
      else if (act === 'pose') {
        const k = Math.floor(this.phase / 1.9) % 4;
        if (k !== this.poseK) { this.poseK = k; this.sqV -= 2.5; this.setExpr(k % 2 ? 'happy' : 'base', 1.9); }
        [armX, armZ, headZ, headY] = [[[0, 0], [0.9, 2.6], 0.2, 0], [[-2.0, -2.0], [-0.35, -0.35], -0.15, 0], [[0, 0], [2.5, 2.5], 0, 0], [[0, -0.4], [2.6, 0.9], -0.2, -0.3]][k];
        roll = [0.08, 0, 0, -0.08][k];
      }
      else if (act === 'shoot') { armX = [-1.75, -1.75]; armZ = [-0.15, -0.15]; headZ = Math.sin(this.phase * 1.1) * 0.12; headX = 0.05; }
      else if (act === 'celebrate') { armZ = [2.7, 2.7]; if (this.jumpY === 0) this.jumpV = 3.2; }
      else if (act === 'sad') { headX = 0.45; armZ = [0.05, 0.05]; }
      if (camera && this.hover && act === 'stand') { // look at the camera when hovered
        const v = camera.position.clone().sub(p); const a = Math.atan2(v.x, v.z) - this.facing;
        headY = THREE.MathUtils.clamp(Math.atan2(Math.sin(a), Math.cos(a)), -0.8, 0.8); headX = -0.15;
        armX = [0, 0]; armZ = [0.4, 0.4];
      }
    }
    if (this.drinkT > 0 && act !== 'type' && act !== 'sleep') { const s = (Math.sin(this.phase * 1.6) + 1) / 2, i = this.id === 'webdev' ? 1 : 0; armX[i] = -1.7 - s * 0.7; armZ[i] = -0.35; if (!walk) headX = -s * 0.15; }
    if (!sitting) this.legs.forEach((l, i) => { if (walk || held) l.rotation.x = i ? legA : -legA; });

    this.arms.forEach((a, i) => {
      a.rotation.x += (armX[i] - a.rotation.x) * Math.min(1, dt * 12);
      const zt = armZ[i] * a.userData.side;
      a.rotation.z += (zt - a.rotation.z) * Math.min(1, dt * 12);
    });
    this.head.rotation.x += (headX - this.head.rotation.x) * Math.min(1, dt * 6);
    this.head.rotation.y += (headY - this.head.rotation.y) * Math.min(1, dt * 6);
    this.head.rotation.z += (headZ - this.head.rotation.z) * Math.min(1, dt * 6);
    this.body.rotation.x += (bodyLean - this.body.rotation.x) * Math.min(1, dt * 8);
    this.body.rotation.z += (roll - this.body.rotation.z) * Math.min(1, dt * 12);
    // props follow the activity; upright ones stay level
    const a = held ? 'held' : walk ? 'walk' : act;
    for (const pr of this.props) {
      pr.holder.visible = pr.show ? pr.show(a, this.state) : true;
      if (pr.upright) { pr.holder.rotation.x = -pr.arm.rotation.x; pr.holder.rotation.z = -pr.arm.rotation.z; }
    }
    // little life: cat ears twitch, steam rises, the heartbeat pulses
    this.wiggle = Math.max(0, (this.wiggle || 0) - dt * 0.8);
    this.ears.forEach((ear, i) => { ear.rotation.z = ear.userData.z + Math.sin(this.phase * 1.7 + i) * 0.04 + Math.sin(this.phase * 22 + i) * 0.15 * this.wiggle; });
    if (this.steam) this.steam.forEach((s, i) => { const k = (this.phase * 0.5 + i / 3) % 1; s.position.y = 0.06 + k * 0.08; s.material.opacity = 0.45 * (1 - k); });
    if (this.beat) this.beat.material.opacity = 0.65 + Math.sin(this.phase * 6) * 0.35;
    if (this.sweat) this.sweat.position.y = 0.06 - ((this.phase * 0.15) % 0.05);
    if (this.tear) this.tear.visible = Math.sin(this.phase * 0.5) > -0.3;
    this.body.position.y = bob + this.jumpY;
    const sx = 1 / Math.sqrt(this.sq);
    this.body.scale.set(sx, this.sq, sx);

    // face
    this.blinkT -= dt;
    let eyeScale = 1;
    if (this.blinkT < 0.12) eyeScale = 0.1;
    if (this.blinkT < 0) this.blinkT = 2 + Math.random() * 4;
    if (this.exprT > 0) { this.exprT -= dt; if (this.exprT <= 0 && this.state !== 'held') this.expr = this.baseExpr(); }
    else this.expr = this.baseExpr();
    const e = this.expr, F = this.F;
    const baseClosed = F.eyes === 'happy';
    this.eyeGroups.forEach((g, i) => {
      const wink = F.wink && i === 0 && e === 'base';
      const closed = e === 'pinched' || e === 'happy' || e === 'sleep' || ((baseClosed || wink) && (e === 'base' || e === 'focus'));
      g.parent.visible = !closed;
      g.scale.y = e === 'surprised' ? 1.25 : eyeScale;
      const c = this.closedEyes[i];
      c.visible = closed;
      c.rotation.z = (e === 'pinched' ? (i ? 1.25 : -1.25) : e === 'sleep' ? Math.PI : 0) + 0;
      if (c.userData.rz === undefined) c.userData.rz = c.rotation.z;
    });
    this.lids.forEach(l => (l.visible = e !== 'surprised'));
    const own = e === 'base' || e === 'focus';
    this.mouth.visible = own;
    this.smile.visible = e === 'happy';
    this.oMouth.visible = e === 'pinched' || e === 'surprised';
    this.flatMouth.visible = e === 'sad' || e === 'sleep';
    this.brows.forEach(b => { b.rotation.z = b.userData.base + (e === 'sad' ? b.userData.side * 0.3 : e === 'surprised' ? b.userData.side * -0.15 : 0); });
    this.blushM.opacity += (this.blushBase - this.blushM.opacity) * dt * 1.5;

    if (this.bubbleT > 0) { this.bubbleT -= dt; if (this.bubbleT <= 0) this.bubbleEl.classList.remove('show'); }
  }

  baseExpr() {
    if (this.activity === 'sad') return 'sad';
    if (this.activity === 'celebrate' || this.activity === 'dance' || this.activity === 'cheer') return 'happy';
    if (this.activity === 'sleep') return 'sleep';
    return 'base';
  }
}
