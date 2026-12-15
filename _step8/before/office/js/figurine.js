// The crew as Runard drew them: each character is a cut-out of their own artwork standing in the 3D office,
// always turned toward the camera, with a hop when walking, squash when poked and little props when given a drink.
// If a 3D model is added later (chibis/<id>.glb, listed in chibis/models.json), that model is used instead.
import * as THREE from 'three';
import { GLTFLoader } from '../vendor/addons/GLTFLoader.js';
import { Chibi, LOOKS } from './chibi.js';
import { textTexture } from './textures.js';

// height of each figure in metres (desks are 0.62 high), webdev sits cross-legged so he is shorter
const HEIGHT = { manager: 1.5, strategist: 1.5, researcher: 1.52, hookwriter: 1.5, scriptwriter: 1.48, visual: 1.5, audio: 1.48, editor: 1.48, reviewer: 1.45, lover: 1.52, webdev: 1.3 };
const MODELS = fetch('chibis/models.json', { cache: 'no-store' }).then(r => (r.ok ? r.json() : {})).catch(() => ({}));
const loader = new THREE.TextureLoader();
const any = list => list[Math.floor(Math.random() * list.length)];
const SPAM_LINES = ['Okay okay! 😵', 'Stoppp 🙈', "I'm dizzy!"];

let blobTex = null;
function blob() {
  return (blobTex ||= textTexture((g, w, h) => { const r = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2); r.addColorStop(0, 'rgba(0,0,0,0.55)'); r.addColorStop(0.6, 'rgba(0,0,0,0.25)'); r.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = r; g.fillRect(0, 0, w, h); }, 128, 128));
}
const iconCache = {};
function icon(ch) {
  return (iconCache[ch] ||= textTexture((g, w, h) => { g.font = `${Math.round(h * 0.78)}px "Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(ch, w / 2, h / 2 + 4); }, 128, 128));
}

export class Figurine extends Chibi {
  build() {
    const H = HEIGHT[this.id] || 1.5;
    this.H = H;
    this.look = { ...LOOKS[this.id], size: 1, top: H + 0.1 };
    this.portrait = `chibis/faces/${this.id}.jpg`;
    this.blushM = { opacity: 0 }; // the old rig blushed; kept so poke() works
    this.body = new THREE.Group(); this.root.add(this.body);
    this.turn = new THREE.Group(); this.body.add(this.turn);   // turns toward the camera
    // soft contact shadow on the floor
    const sh = new THREE.Mesh(new THREE.PlaneGeometry(0.85, 0.5), new THREE.MeshBasicMaterial({ map: blob(), transparent: true, depthWrite: false }));
    sh.rotation.x = -Math.PI / 2; sh.position.y = 0.012; sh.renderOrder = 1; this.root.add(sh); this.shadow = sh;
    // the cut-out
    const tex = loader.load(`chibis/${this.id}.png`, t => { const k = t.image.width / t.image.height; this.card.scale.set(H * k, H, 1); });
    tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    this.mat = new THREE.MeshStandardMaterial({ map: tex, transparent: true, alphaTest: 0.3, roughness: 1, metalness: 0, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.5, side: THREE.DoubleSide });
    const geo = new THREE.PlaneGeometry(1, 1); geo.translate(0, 0.5, 0);
    this.card = new THREE.Mesh(geo, this.mat); this.card.scale.set(H * 0.6, H, 1);
    this.card.castShadow = true;
    this.card.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.3 });
    this.turn.add(this.card);
    // a held drink / roses / zzz, shown next to the figure
    this.prop = new THREE.Sprite(new THREE.SpriteMaterial({ map: icon('🥤'), transparent: true, depthWrite: false }));
    this.prop.scale.setScalar(0.32); this.prop.position.set(0.32, H * 0.5, 0.05); this.prop.visible = false; this.turn.add(this.prop);
    this.zzz = new THREE.Sprite(new THREE.SpriteMaterial({ map: icon('💤'), transparent: true, depthWrite: false }));
    this.zzz.scale.setScalar(0.34); this.zzz.visible = false; this.turn.add(this.zzz);
    MODELS.then(list => list && list[this.id] && this.loadModel(list[this.id]));
  }

  // swap the cut-out for a real 3D model, scaled to the same height, feet on the floor
  loadModel(file) {
    new GLTFLoader().load(`chibis/${file}`, gltf => {
      const m = gltf.scene, box = new THREE.Box3().setFromObject(m), size = box.getSize(new THREE.Vector3());
      const k = this.H / size.y; m.scale.setScalar(k); m.position.set(-(box.min.x + size.x / 2) * k, -box.min.y * k, -(box.min.z + size.z / 2) * k);
      m.traverse(o => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
      this.model = new THREE.Group(); this.model.add(m); this.body.add(this.model);
      this.card.visible = false; this.turn.remove(this.card);
      if (gltf.animations.length) {
        this.mixer = new THREE.AnimationMixer(m);
        const clip = name => gltf.animations.find(a => a.name.toLowerCase().includes(name));
        this.clips = { walk: clip('walk') || clip('run'), idle: clip('idle') || gltf.animations[0] };
      }
    }, undefined, e => console.warn(`Could not load the 3D model for ${this.id}`, e));
  }

  giveDrink(secs = 7) { this.drinkT = secs; this.prop.material.map = icon(this.id === 'manager' ? '🌹' : any(['🥤', '☕', '🍹', '🧋'])); }
  setExpr(e, secs) { this.expr = e; this.exprT = secs; }

  poke() {
    const now = performance.now();
    this.pokes = this.pokes.filter(t => now - t < 2500); this.pokes.push(now);
    this.sqV -= 7;
    if (this.state !== 'sit') this.jumpV = 2.4;
    if (this.pokes.length >= 4) { this.spin = 1; this.say(any(SPAM_LINES)); this.pokes = []; }
    else this.say(any(this.lines.poke));
  }

  update(dt, t, camera) {
    this.phase += dt;
    const p = this.root.position;
    // movement (same rules as before)
    if (this.state === 'walk' && this.path.length) {
      const target = this.path[0], dx = target.x - p.x, dz = target.z - p.z, d = Math.hypot(dx, dz), step = (this.id === 'webdev' ? 1.1 : this.speed) * dt;
      if (d <= step) { p.x = target.x; p.z = target.z; this.path.shift(); if (!this.path.length) { this.state = 'idle'; const cb = this.onArrive; this.onArrive = null; cb && cb(); } }
      else { p.x += (dx / d) * step; p.z += (dz / d) * step; this.targetFacing = Math.atan2(dx, dz); }
    }
    if (this.state === 'fall') {
      this.vy -= 14 * dt; p.y += this.vy * dt;
      if (p.y <= 0) { p.y = 0; this.sqV -= Math.min(10, -this.vy * 2.2); this.state = 'idle'; this.activity = 'stand'; this.say(any(this.lines.drop)); this.onLanded && this.onLanded(); }
    } else if (this.state !== 'held') p.y += (0 - p.y) * Math.min(1, dt * 10);
    let da = Math.atan2(Math.sin(this.targetFacing - this.facing), Math.cos(this.targetFacing - this.facing));
    this.facing += da * Math.min(1, dt * 9);
    this.root.rotation.y = this.facing;

    // squash spring + jump
    this.sqV += (1 - this.sq) * 220 * dt; this.sqV *= Math.exp(-11 * dt); this.sq += this.sqV * dt; this.sq = THREE.MathUtils.clamp(this.sq, 0.7, 1.3);
    this.jumpV -= 12 * dt; this.jumpY = Math.max(0, this.jumpY + this.jumpV * dt); if (this.jumpY === 0) this.jumpV = 0;
    this.drinkT = Math.max(0, this.drinkT - dt);

    const act = this.activity, walk = this.state === 'walk', sit = this.state === 'sit', held = this.state === 'held' || this.state === 'fall', ph = this.phase;
    let y = 0, rz = 0, breathe = Math.sin(ph * 2.2) * 0.012, lean = 0;
    if (walk) { const w = ph * (this.id === 'webdev' ? 7 : 9.5); y = Math.abs(Math.sin(w)) * (this.look.walk === 'bounce' ? 0.13 : 0.07); rz = Math.sin(w) * 0.07; }
    else if (held) { rz = Math.sin(ph * 12) * 0.22; y = 0; }
    else {
      if (sit) y = act === 'sleep' ? -0.2 : -0.3; // sunk into the chair, the desk hides the legs
      if (act === 'type') { y += Math.abs(Math.sin(ph * 14)) * 0.01; lean = 0.04; }
      else if (act === 'dance') { y += Math.abs(Math.sin(ph * 6)) * 0.12; rz = Math.sin(ph * 6) * 0.18; }
      else if (act === 'cheer' || act === 'celebrate') { y += Math.max(0, Math.sin(ph * 7)) * 0.16; rz = Math.sin(ph * 3.5) * 0.06; }
      else if (act === 'sleep') { rz = 0.1 + Math.sin(ph * 1.2) * 0.02; breathe = Math.sin(ph * 1.4) * 0.02; }
      else if (act === 'sad') { breathe = -0.05; rz = Math.sin(ph * 0.8) * 0.02; }
      else if (act === 'inspect' || act === 'think') { rz = Math.sin(ph * 0.9) * 0.05; lean = 0.06; }
      else if (act === 'serve' || act === 'gift' || act === 'pose' || act === 'shoot') { y += Math.abs(Math.sin(ph * 4)) * 0.04; rz = Math.sin(ph * 2) * 0.04; }
      else rz = Math.sin(ph * 0.9) * 0.025;
    }
    if (this.spin > 0) { this.spin = Math.max(0, this.spin - dt * 1.6); rz += Math.sin(this.spin * Math.PI * 4) * 0.3 * this.spin; }
    this.body.position.y = y + this.jumpY;
    this.body.rotation.z += (rz - this.body.rotation.z) * Math.min(1, dt * 10);
    const sy = this.sq * (1 + breathe) * (this.hover ? 1.04 : 1), sx = 1 / Math.sqrt(this.sq) * (this.hover ? 1.04 : 1);
    this.body.scale.set(sx, sy, sx);
    this.shadow.scale.setScalar(Math.max(0.4, 1 - (this.jumpY + Math.max(0, y)) * 1.5));
    this.mat.color.setScalar(act === 'sad' ? 0.75 : 1);

    if (this.model) { // real 3D model: turn with the walking direction
      this.turn.rotation.y = 0; this.body.rotation.x = lean;
      if (this.mixer) {
        const want = walk ? this.clips.walk : this.clips.idle;
        if (want && this.playing !== want) { this.mixer.stopAllAction(); this.mixer.clipAction(want).play(); this.playing = want; }
        this.mixer.update(dt);
      }
    } else if (camera) { // the cut-out always faces the camera, a little tilted toward it
      const a = Math.atan2(camera.position.x - p.x, camera.position.z - p.z);
      this.turn.rotation.y = a - this.facing;
    }
    this.prop.visible = this.drinkT > 0;
    if (this.prop.visible) this.prop.position.y = this.H * 0.5 + Math.sin(ph * 2) * 0.03;
    this.zzz.visible = act === 'sleep';
    if (this.zzz.visible) { const k = (ph * 0.4) % 1; this.zzz.position.set(0.3 + k * 0.15, this.H * 0.85 + k * 0.35, 0); this.zzz.material.opacity = 1 - k; }
    if (this.exprT > 0) this.exprT -= dt;
    if (this.bubbleT > 0) { this.bubbleT -= dt; if (this.bubbleT <= 0) this.bubbleEl.classList.remove('show'); }
  }
}
