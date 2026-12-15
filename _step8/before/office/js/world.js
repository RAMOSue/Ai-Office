// The EditR office: one shared studio where the crew works, and a private room for every character.
// Back row and left column are the private rooms (half-height walls so you can see in), the studio is the open floor.
// Everything is modeled in code.
import * as THREE from 'three';
import { RoundedBoxGeometry } from '../vendor/addons/RoundedBoxGeometry.js';
import { concreteFloor, textTexture, roundRect } from './textures.js';
import { BRAND, DISPLAY, BODY, drawLogo } from './brand.js';

// outer footprint. The back-left corner is closed off (the rooms wrap around it)
export const ROOM = { x0: -13, x1: 9.2, z0: -10.6, z1: 5, h: 3.3 };
const STUDIO = { x0: -9.4, x1: 9.2, z0: -7, z1: 5 };
const BACK_X = [-9.4, -6.3, -3.2, -0.1, 3.0, 6.1, 9.2];   // back row of rooms, z0..STUDIO.z0
const LEFT_Z = [-7, -4, -1, 2, 5];                         // left column of rooms, x0..STUDIO.x0
const LOW = 1.05;                                           // half-height partition walls
// who lives where, and where their door is (offset from the room's middle, in the room's own left/right)
export const ROOMS = [
  { id: 'researcher', row: 'back', i: 0, door: 0, name: 'RESEARCH LAB', color: '#7FE0B0' },
  { id: 'strategist', row: 'back', i: 1, door: 0, name: 'WAR ROOM', color: '#9B6BFF' },
  { id: 'hookwriter', row: 'back', i: 2, door: 0, name: 'IDEA LAB', color: '#FFB020' },
  { id: 'scriptwriter', row: 'back', i: 3, door: -0.85, name: "WRITER'S STUDY", color: '#8C7CFF' },
  { id: 'visual', row: 'back', i: 4, door: 0.85, name: "DIRECTOR'S DEN", color: '#FF4B3A' },
  { id: 'lover', row: 'back', i: 5, door: -0.75, name: 'LOVE LOUNGE', color: '#FF4D7E' },
  { id: 'webdev', row: 'left', i: 0, door: 0.0, name: 'CODE CAVE', color: '#35E0FF' },
  { id: 'audio', row: 'left', i: 1, door: 0.0, name: 'SOUND BOOTH', color: '#2FD4C3' },
  { id: 'editor', row: 'left', i: 2, door: 0.0, name: 'EDIT BAY', color: '#FF3B4E' },
  { id: 'reviewer', row: 'left', i: 3, door: -0.85, name: 'REVIEW BOARD', color: '#9BFF3A' },
];

const matCache = new Map();
export function mat(color, rough = 0.7, metal = 0, extra = {}) {
  const key = [color, rough, metal, JSON.stringify(extra)].join('|');
  if (!matCache.has(key)) matCache.set(key, new THREE.MeshStandardMaterial({ color, roughness: rough, metalness: metal, ...extra }));
  return matCache.get(key);
}
const glow = (color, opacity = 1) => new THREE.MeshBasicMaterial({ color, toneMapped: false, transparent: opacity < 1, opacity, depthWrite: opacity >= 1 });

function shade(m, cast = true, receive = true) { m.castShadow = cast; m.receiveShadow = receive; return m; }
export function rbox(w, h, d, material, r = 0.02) {
  const rr = Math.min(r, w / 2 - 0.001, h / 2 - 0.001, d / 2 - 0.001);
  const geo = rr > 0.004 ? new RoundedBoxGeometry(w, h, d, 2, rr) : new THREE.BoxGeometry(w, h, d);
  const m = shade(new THREE.Mesh(geo, material));
  if (Math.max(w, h, d) < 0.25) m.castShadow = false; // tiny props: skip shadow pass
  return m;
}
function cyl(rt, rb, h, material, seg = 24) { return shade(new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, seg), material)); }
function sphere(r, material, seg = 20) { return shade(new THREE.Mesh(new THREE.SphereGeometry(r, seg, Math.round(seg * 0.75)), material)); }
function at(obj, x, y, z, ry = 0) { obj.position.set(x, y, z); obj.rotation.y = ry; return obj; }
const rnd = seed => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

// the private room of one character: a group in the room's own frame. x across, z toward the door (studio side)
class Room {
  constructor(world, def, cx, cz, W, D, ry) {
    Object.assign(this, def); this.world = world; this.cx = cx; this.cz = cz; this.W = W; this.D = D; this.ry = ry;
    this.g = new THREE.Group(); at(this.g, cx, 0, cz, ry); world.add(this.g);
    this.spots = []; this.back = -D / 2; this.front = D / 2;
  }
  toWorld(lx, lz) { return new THREE.Vector3(lx, 0, lz).applyAxisAngle(new THREE.Vector3(0, 1, 0), this.ry).add(new THREE.Vector3(this.cx, 0, this.cz)); }
  put(obj, lx, ly, lz, lry = 0) { at(obj, lx, ly, lz, lry); this.g.add(obj); return obj; }
  solid(lx, lz, w, d, lry = 0) { const p = this.toWorld(lx, lz); this.world.solidRot(p.x, p.z, w, d, this.ry + lry); }
  spot(id, lx, lz, lface, act, label, extra = {}) {
    const p = this.toWorld(lx, lz), s = { id: this.id + ':' + id, room: this.id, x: p.x, z: p.z, face: lface + this.ry, act, label, ...extra };
    this.spots.push(s); return s;
  }
  // where the owner sits at their own desk
  home(lx, lz, lface, seatY, act = 'type', label = 'at my own desk') { this.seat = this.spot('desk', lx, lz, lface, act, label, { seatY, home: true }); }
}

export class World {
  constructor(scene, renderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.dayEnvironmentIntensity = scene.environmentIntensity;
    this.group = new THREE.Group();
    scene.add(this.group);
    this.obstacles = [];   // [x0,z0,x1,z1] in world space, used by navigation
    this.stations = {};    // agent id -> studio workstation
    this.rooms = {};       // agent id -> private room
    this.spots = [];       // shared places in the studio to hang out
    this.animated = [];    // callbacks(dt, t)
    this.softMats = [];    // glowing softbox fronts
    this.night = false;
    this.renderBusy = 0;
    this.onAir = false;
    this.flashT = 0;
    this.buildShell();
    this.buildRooms();
    this.buildStudio();
    this.buildLights();
  }

  solid(x0, z0, x1, z1) { this.obstacles.push([Math.min(x0, x1), Math.min(z0, z1), Math.max(x0, x1), Math.max(z0, z1)]); }
  solidRot(x, z, w, d, ry) {
    const swap = Math.abs(Math.sin(ry)) > 0.5;
    const hw = (swap ? d : w) / 2, hd = (swap ? w : d) / 2;
    this.solid(x - hw, z - hd, x + hw, z + hd);
  }
  add(obj) { this.group.add(obj); return obj; }
  print(w, h, tex, lit = false) {
    const M = lit ? THREE.MeshBasicMaterial : THREE.MeshStandardMaterial;
    return new THREE.Mesh(new THREE.PlaneGeometry(w, h), new M({ map: tex, transparent: true, depthWrite: false, ...(lit ? { toneMapped: false } : { roughness: 0.8 }) }));
  }
  logoTex() { return (this._logo ||= textTexture((g, w, h) => drawLogo(g, w / 2, h / 2, w * 0.9), 512, 232)); }
  sign(text, color, { w = 768, h = 160, size = 0.62, bg = '#0b0b0c', fg = '#fff', font = DISPLAY } = {}) {
    return textTexture((g, W, H) => {
      g.fillStyle = bg; roundRect(g, 4, 4, W - 8, H - 8, 18); g.fill();
      g.fillStyle = color; g.fillRect(18, H - 22, W - 36, 8);
      g.fillStyle = fg; g.font = `${Math.round(H * size)}px ${font}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, W / 2, H / 2 - 4, W - 40);
    }, w, h);
  }
  // neon text that glows at night
  neon(text, color, w, h, size = 0.62, font = DISPLAY) {
    const tex = textTexture((g, W, H) => {
      g.font = `${Math.round(H * size)}px ${font}`; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.shadowColor = color; g.shadowBlur = 26; g.fillStyle = color; g.fillText(text, W / 2, H / 2); g.shadowBlur = 8; g.fillStyle = '#ffffff'; g.globalAlpha = 0.85; g.fillText(text, W / 2, H / 2);
    }, 512, Math.round(512 * h / w));
    return this.print(w, h, tex, true);
  }

  // ---------------------------------------------------------------- shell
  buildShell() {
    const { x0, x1, z0, z1, h } = ROOM, T = 0.22, S = STUDIO;
    const wallMat = mat(0x3a3a3d, 0.95), wallMat2 = mat(0x323235, 0.95), trim = mat(0x111113, 0.5);
    // plinth under the L-shaped footprint, with the red edge light
    const plinth = (ax, az, bx, bz) => {
      this.add(at(rbox(bx - ax + 0.3, 0.45, bz - az + 0.3, mat(0x141416, 0.7), 0.06), (ax + bx) / 2, -0.226, (az + bz) / 2));
      this.add(at(rbox(bx - ax + 0.34, 0.05, bz - az + 0.34, glow(0xec3927), 0.02), (ax + bx) / 2, -0.2, (az + bz) / 2));
    };
    plinth(S.x0 - T, z0 - T, x1, z1); plinth(x0 - T, LEFT_Z[0] - T, S.x0, z1);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(S.x1 - S.x0, S.z1 - S.z0), new THREE.MeshStandardMaterial({ map: concreteFloor(this.renderer), roughness: 0.5 }));
    floor.rotation.x = -Math.PI / 2; floor.position.set((S.x0 + S.x1) / 2, 0.002, (S.z0 + S.z1) / 2); floor.receiveShadow = true;
    floor.material.map.repeat.set(5.3, 3.4); this.floor = floor; this.add(floor);
    // full-height outer walls: back (behind the back row) and left (behind the left column), each split so the cutaway can hide them
    this.walls = [];
    const wall = (ax, az, bx, bz, m, hideWhen) => {
      const g = new THREE.Group(); this.add(g);
      const alongX = Math.abs(bx - ax) > Math.abs(bz - az), len = alongX ? bx - ax : bz - az;
      g.add(at(rbox(alongX ? len + T : T, h, alongX ? T : len + T, m, 0.004), (ax + bx) / 2, h / 2, (az + bz) / 2));
      g.add(at(rbox(alongX ? len + T + 0.04 : T + 0.06, 0.07, alongX ? T + 0.06 : len + T + 0.04, trim, 0.015), (ax + bx) / 2, h + 0.035, (az + bz) / 2));
      this.walls.push({ g, hideWhen }); return g;
    };
    this.backWall = wall(S.x0 - T / 2, z0 - T / 2, x1, z0 - T / 2, wallMat, c => c.z < z0);
    this.notchWall = wall(x0 - T / 2, LEFT_Z[0] - T / 2, S.x0 - T / 2, LEFT_Z[0] - T / 2, wallMat, c => c.z < LEFT_Z[0]);
    this.leftWall = wall(x0 - T / 2, LEFT_Z[0] - T / 2, x0 - T / 2, z1, wallMat2, c => c.x < x0);
    this.notchSide = wall(S.x0 - T / 2, z0 - T / 2, S.x0 - T / 2, LEFT_Z[0] - T / 2, wallMat2, c => c.x < S.x0);
    this.wallLogo(-0.1, h, z0);
    this.solid(x0 - 1, z0 - 1, x1 + 1, z0 + 0.02);
    this.solid(x0 - 1, z0 - 1, x0 + 0.02, z1 + 1);
    this.solid(x0 - 1, z0 - 1, S.x0 + 0.02, LEFT_Z[0] + 0.02); // the closed corner
  }

  // the lit EditR logo, on a raised part of the back wall so the rooms don't cover it
  wallLogo(x, y, z) {
    const W = 6.6, H = 2.7, g = new THREE.Group(); at(g, x, y + H / 2, z - 0.11); this.backWall.add(g);
    g.add(rbox(W, H, 0.22, mat(0x0f0f11, 0.8), 0.02));
    for (const s of [-1, 1]) g.add(at(rbox(W, 0.05, 0.05, glow(0xec3927), 0.01), 0, s * (H / 2 - 0.05), 0.12));
    const tex = blur => textTexture((c, w, h) => drawLogo(c, w / 2, h / 2, w * 0.8, { glow: blur }), 1024, 420);
    const halo = this.print(W, H, tex(70), true); halo.material.blending = THREE.AdditiveBlending; g.add(at(halo, 0, 0, 0.115));
    g.add(at(this.print(W, H, tex(14), true), 0, 0, 0.12));
    this.animated.push((dt, t) => (halo.material.opacity = (this.night ? 0.85 : 0.6) + Math.sin(t * 1.6) * 0.15));
  }

  // half-height wall from a to b (axis aligned), with an optional door gap centered at `door` along it
  lowWall(ax, az, bx, bz, color, door = null, dw = 1.15) {
    const alongX = Math.abs(bx - ax) > Math.abs(bz - az), T = 0.12, wm = mat(0xdedad3, 0.85), cap = mat(color, 0.5);
    const segs = door == null ? [[alongX ? ax : az, alongX ? bx : bz]] : [[alongX ? ax : az, door - dw / 2], [door + dw / 2, alongX ? bx : bz]];
    for (const [a, b] of segs) {
      if (b - a < 0.05) continue;
      const len = b - a, mid = (a + b) / 2;
      const w = alongX ? rbox(len, LOW, T, wm, 0.02) : rbox(T, LOW, len, wm, 0.02);
      this.add(at(w, alongX ? mid : ax, LOW / 2, alongX ? az : mid));
      const c = alongX ? rbox(len + 0.02, 0.05, T + 0.04, cap, 0.015) : rbox(T + 0.04, 0.05, len + 0.02, cap, 0.015);
      this.add(at(c, alongX ? mid : ax, LOW + 0.025, alongX ? az : mid));
      if (alongX) this.solid(a, az - T / 2, b, az + T / 2); else this.solid(ax - T / 2, a, ax + T / 2, b);
    }
  }

  // ---------------------------------------------------------------- private rooms
  buildRooms() {
    const { x0, z0 } = ROOM, S = STUDIO;
    for (const def of ROOMS) {
      let r;
      if (def.row === 'back') {
        const a = BACK_X[def.i], b = BACK_X[def.i + 1];
        r = new Room(this, def, (a + b) / 2, (z0 + S.z0) / 2, b - a, S.z0 - z0, 0);
        this.lowWall(a, S.z0, b, S.z0, def.color, (a + b) / 2 + def.door);
        if (def.i > 0) this.lowWall(a, z0, a, S.z0, ROOMS.find(q => q.row === 'back' && q.i === def.i - 1).color);
        r.doorAt = r.toWorld(def.door, r.D / 2 + 0.5);
      } else {
        const a = LEFT_Z[def.i], b = LEFT_Z[def.i + 1];
        r = new Room(this, def, (x0 + S.x0) / 2, (a + b) / 2, b - a, S.x0 - x0, Math.PI / 2);
        this.lowWall(S.x0, a, S.x0, b, def.color, (a + b) / 2 - def.door);
        if (def.i > 0) this.lowWall(x0, a, S.x0, a, ROOMS.find(q => q.row === 'left' && q.i === def.i - 1).color);
        r.doorAt = r.toWorld(def.door, r.D / 2 + 0.5);
      }
      this.rooms[def.id] = r;
      this.roomBase(r);
      this['room_' + def.id](r);
      this.spots.push(...r.spots);
    }
  }

  // floor, painted back wall and the name plate by the door
  roomBase(r) {
    const { W, D } = r, col = new THREE.Color(r.color);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.12, D - 0.12), new THREE.MeshStandardMaterial({ map: r.floorTex || this.floorTex(r.id), roughness: 0.8 }));
    fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; r.put(fl, 0, 0.004, 0);
    const paint = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.06, ROOM.h - 0.05), new THREE.MeshStandardMaterial({ color: this.wallColor(r.id), roughness: 0.92 }));
    paint.receiveShadow = true; r.put(paint, 0, ROOM.h / 2, -D / 2 + 0.004);
    const strip = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.06, 0.05), glow(col.getHex())); r.put(strip, 0, ROOM.h - 0.12, -D / 2 + 0.006);
    // name plate on the studio side of the front wall, next to the door
    const plate = this.print(1.35, 0.27, this.sign(r.name, r.color, { size: 0.5 }), true);
    const side = r.door > 0 ? -1 : 1, px = r.door + side * (0.58 + 0.72);
    r.put(plate, Math.abs(px) > W / 2 - 0.7 ? r.door - side * 1.3 : px, 0.66, D / 2 + 0.065);
    // ceiling lamp
    const lamp = new THREE.Group(); r.put(lamp, 0, ROOM.h, 0);
    lamp.add(at(cyl(0.006, 0.006, 0.55, mat(0x222222, 0.5), 6), 0, -0.27, 0));
    lamp.add(at(cyl(0.05, 0.22, 0.16, mat(0x1d1d1f, 0.5), 20), 0, -0.6, 0));
    lamp.add(at(sphere(0.07, glow(0xfff1d6), 12), 0, -0.67, 0));
  }
  wallColor(id) { return { researcher: 0x40594a, strategist: 0x3a2a55, hookwriter: 0x6b4a1c, scriptwriter: 0x2e2b55, visual: 0x3a1517, lover: 0x4d1424, webdev: 0x101a2c, audio: 0x15403f, editor: 0x1a1a1d, reviewer: 0x262b20 }[id]; }
  floorTex(id) {
    const P = {
      researcher: ['wood', '#6b4a2e', '#7a5636'], strategist: ['check', '#2a2036', '#3a2d4c'], hookwriter: ['carpet', '#e8a43a', '#f0b850'], scriptwriter: ['wood', '#4a3020', '#58392a'],
      visual: ['check', '#1c1c1e', '#2b1213'], lover: ['carpet', '#7a1530', '#8a1d3a'], webdev: ['grid', '#0d1526', '#1d3a5a'], audio: ['carpet', '#1b4e4b', '#225e5a'],
      editor: ['grid', '#151517', '#2a1214'], reviewer: ['check', '#1f241b', '#2a3123'],
    }[id];
    return textTexture((g, w, h) => {
      const [kind, a, b] = P; g.fillStyle = a; g.fillRect(0, 0, w, h); const r = rnd(id.length * 31);
      if (kind === 'wood') for (let y = 0; y < h; y += 32) { g.fillStyle = r() < 0.5 ? a : b; g.fillRect(0, y, w, 30); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(0, y + 30, w, 2); const o = r() * w; g.fillRect(o, y, 2, 30); }
      if (kind === 'check') for (let y = 0; y < h; y += 64) for (let x = 0; x < w; x += 64) { if ((x + y) / 64 % 2) { g.fillStyle = b; g.fillRect(x, y, 64, 64); } }
      if (kind === 'carpet') for (let i = 0; i < 3000; i++) { g.fillStyle = r() < 0.5 ? b : 'rgba(0,0,0,.08)'; g.fillRect(r() * w, r() * h, 3, 3); }
      if (kind === 'grid') { g.strokeStyle = b; g.lineWidth = 2; for (let x = 0; x <= w; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); g.beginPath(); g.moveTo(0, x); g.lineTo(w, x); g.stroke(); } }
    }, 512, 512);
  }

  // ---------------------------------------------------------------- room furniture kit
  desk(r, lx, lz, { w = 1.4, d = 0.66, top = 0x8a5a3c, legs = 0x1a1a1c, trim = null, lry = 0, H = 0.62, panel = null } = {}) {
    const g = new THREE.Group(); r.put(g, lx, 0, lz, lry);
    g.add(at(rbox(w, 0.05, d, mat(top, 0.45), 0.015), 0, H, 0));
    if (panel) g.add(at(rbox(w - 0.06, H - 0.08, 0.04, mat(panel, 0.6), 0.01), 0, (H - 0.04) / 2, -d / 2 + 0.06)); // modesty panel toward the chair side
    for (const sx of [-1, 1]) g.add(at(rbox(0.05, H, d - 0.06, mat(legs, 0.5, 0.2), 0.01), sx * (w / 2 - 0.05), H / 2, 0));
    if (trim) g.add(at(rbox(w + 0.01, 0.018, d + 0.01, typeof trim === 'number' ? mat(trim, 0.3, 0.8) : trim, 0.006), 0, H + 0.03, 0));
    r.solid(lx, lz, w, d, lry);
    return g;
  }
  chair(color = 0x2b2b2e, back = null) {
    const g = new THREE.Group();
    const fabric = mat(color, 0.85), metal = mat(0x9aa0aa, 0.35, 0.7);
    g.add(at(rbox(0.44, 0.07, 0.42, fabric, 0.03), 0, 0.37, 0));
    const b = rbox(0.42, 0.42, 0.06, back ? mat(back, 0.85) : fabric, 0.03); b.position.set(0, 0.64, -0.21); b.rotation.x = -0.08; g.add(b);
    g.add(at(cyl(0.02, 0.02, 0.26, metal), 0, 0.22, 0));
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2, arm = rbox(0.3, 0.025, 0.04, metal, 0.008);
      arm.position.set(Math.cos(a) * 0.14, 0.07, Math.sin(a) * 0.14); arm.rotation.y = -a; g.add(arm);
      g.add(at(sphere(0.03, mat(0x1b1c20, 0.6), 8), Math.cos(a) * 0.27, 0.03, Math.sin(a) * 0.27));
    }
    return g;
  }
  // a chair that faces +z in the room frame (toward the desk in front of it)
  seatAt(r, lx, lz, color, back, lry = 0) { const c = this.chair(color, back); r.put(c, lx, 0, lz, lry); return c; }
  screen(w, h, draw, lit = true) { const tex = textTexture(draw, 256, Math.round(256 * h / w)); return this.print(w, h, tex, lit); }
  monitorOn(parent, x, y, z, ry, w, h, draw) {
    const m = new THREE.Group(); at(m, x, y, z, ry); parent.add(m); const dark = mat(0x151517, 0.45, 0.2);
    m.add(at(rbox(0.18, 0.016, 0.12, dark, 0.006), 0, 0.008, 0)); m.add(at(rbox(0.035, 0.12, 0.03, dark, 0.008), 0, 0.07, -0.02));
    m.add(at(rbox(w, h, 0.03, dark, 0.012), 0, 0.12 + h / 2, 0));
    const s = this.screen(w - 0.03, h - 0.03, draw); s.position.set(0, 0.12 + h / 2, 0.017); m.add(s);
    return m;
  }
  bookshelf(r, lx, lz, w, h, lry = 0, palette = [0x8a2c2c, 0x2c4a8a, 0x2c7a4a, 0xc9a24a, 0xe8e2d4, 0x5a3a7a, 0x1d1d1f], wood = 0x5a3a22, seed = 5, depth = 0.32) {
    const g = new THREE.Group(); r.put(g, lx, 0, lz, lry); const woodM = mat(wood, 0.7);
    const rows = Math.max(2, Math.round(h / 0.4)), rowH = (h - 0.04) / rows;
    g.add(at(rbox(w, h, 0.03, mat(0x2a1c12, 0.8), 0.005), 0, h / 2, -depth / 2 + 0.015));
    for (const sx of [-1, 1]) g.add(at(rbox(0.035, h, depth, woodM, 0.008), sx * (w / 2 - 0.0175), h / 2, 0));
    for (let i = 0; i <= rows; i++) g.add(at(rbox(w, 0.03, depth, woodM, 0.006), 0, 0.015 + i * rowH, 0));
    const r2 = rnd(seed), n = Math.ceil(rows * w / 0.05), inst = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat(0xffffff, 0.75), n);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), col = new THREE.Color(); let k = 0;
    for (let row = 0; row < rows; row++) {
      let x = -w / 2 + 0.05;
      while (x < w / 2 - 0.07 && k < n) {
        const bw = 0.03 + r2() * 0.03, bh = rowH * (0.6 + r2() * 0.3);
        if (r2() < 0.07) { x += 0.06; continue; }
        const tilt = r2() < 0.06 ? 0.25 : 0;
        m4.compose(new THREE.Vector3(x + bw / 2, 0.03 + row * rowH + bh / 2, 0.01), q.setFromAxisAngle(new THREE.Vector3(0, 0, 1), tilt), new THREE.Vector3(bw, bh, depth * 0.72));
        inst.setMatrixAt(k, m4); inst.setColorAt(k, col.setHex(palette[Math.floor(r2() * palette.length)])); k++; x += bw + 0.004 + (tilt ? 0.03 : 0);
      }
    }
    inst.count = k; inst.castShadow = true; inst.receiveShadow = true; g.add(inst);
    r.solid(lx, lz, w, depth, lry);
    return g;
  }
  rug(parent, x, z, w, d, color, round = false, edge = null) {
    const m = round ? cyl(w / 2, w / 2, 0.02, mat(color, 1), 40) : rbox(w, 0.02, d, mat(color, 1), 0.009); m.castShadow = false; parent.add(at(m, x, 0.012, z));
    if (edge) { const e = round ? cyl(w / 2 + 0.04, w / 2 + 0.04, 0.012, mat(edge, 1), 40) : rbox(w + 0.08, 0.012, d + 0.08, mat(edge, 1), 0.005); e.castShadow = false; parent.add(at(e, x, 0.008, z)); }
  }
  plant(x, z, size, kind, parent = null, local = null) {
    const g = new THREE.Group();
    if (parent) { g.position.set(...local); parent.add(g); } else { at(g, x, 0, z); this.add(g); }
    const potColor = kind === 'mini' ? 0xffffff : [0xf1f3f5, 0x1c1c1e, 0xb3141c][Math.floor(Math.abs(x * 7 + z * 3)) % 3];
    const ph = kind === 'mini' ? 0.09 : 0.32 * size, pr = kind === 'mini' ? 0.05 : 0.2 * size;
    g.add(at(cyl(pr, pr * 0.78, ph, mat(potColor, 0.5), 20), 0, ph / 2, 0));
    const leafMats = [mat(0x2b8a3e, 0.6), mat(0x37b24d, 0.6), mat(0x2f9e44, 0.6)];
    if (kind === 'tall') {
      for (let i = 0; i < 11; i++) {
        const a = i * 2.39, h = ph + 0.35 * size + (i % 4) * 0.18 * size;
        const leaf = sphere(0.16 * size, leafMats[i % 3], 10); leaf.scale.set(0.45, 1.5, 0.18);
        leaf.position.set(Math.cos(a) * 0.17 * size, h, Math.sin(a) * 0.17 * size); leaf.rotation.set(Math.sin(a) * 0.6, -a, Math.cos(a) * 0.6); g.add(leaf);
      }
    } else {
      const n = kind === 'mini' ? 5 : 9, s = kind === 'mini' ? 0.05 : 0.2 * size;
      for (let i = 0; i < n; i++) { const a = i * 2.39, rr = i === 0 ? 0 : s * 0.9; const b = new THREE.Mesh(new THREE.IcosahedronGeometry(s, 1), leafMats[i % 3]); b.castShadow = true; b.position.set(Math.cos(a) * rr, ph + s * 0.9 + (i % 3) * s * 0.5, Math.sin(a) * rr); g.add(b); }
    }
    if (!parent) this.solid(x - pr - 0.05, z - pr - 0.05, x + pr + 0.05, z + pr + 0.05);
    return g;
  }
  beanbag(parent, x, z, color, face) {
    const b = sphere(0.46, mat(color, 0.95), 24); b.scale.set(1, 0.62, 1); parent.add(at(b, x, 0.25, z));
    const k = sphere(0.3, mat(color, 0.95), 18); k.scale.set(1, 1.1, 0.7); parent.add(at(k, x - Math.sin(face) * 0.27, 0.48, z - Math.cos(face) * 0.27, face));
  }
  stand(g, h, spread = 0.3) {
    const metal = mat(0x1b1b1d, 0.35, 0.6);
    g.add(at(cyl(0.014, 0.018, h, metal, 8), 0, h / 2, 0));
    for (let i = 0; i < 3; i++) {
      const a = i * 2.094 + 0.5, leg = cyl(0.011, 0.011, Math.hypot(spread, 0.36), metal, 6), p = new THREE.Vector3(Math.cos(a) * spread, -0.36, Math.sin(a) * spread);
      leg.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), p.clone().normalize()); leg.position.set(p.x / 2, 0.19, p.z / 2); g.add(leg);
    }
  }
  softbox(parent, x, z, h, target, w = 0.8, hh = 0.8, color = 0xfff6ea, local = true) {
    const g = new THREE.Group(); at(g, x, 0, z); parent.add(g); this.stand(g, h);
    const head = new THREE.Group(); head.position.y = h; g.add(head);
    const geo = new THREE.CylinderGeometry(0.707, 0.14, 0.34, 4); geo.rotateY(Math.PI / 4); geo.rotateX(Math.PI / 2);
    const shell = shade(new THREE.Mesh(geo, mat(0x151517, 0.8))); shell.scale.set(w, hh, 1); shell.position.z = 0.12; head.add(shell);
    const m = new THREE.MeshBasicMaterial({ color, toneMapped: false }); this.softMats.push({ m, c: new THREE.Color(color) });
    const f = new THREE.Mesh(new THREE.PlaneGeometry(w * 0.94, hh * 0.94), m); f.position.z = 0.293; head.add(f);
    head.lookAt(parent.localToWorld(new THREE.Vector3(...target))); // parent must already be placed
    return g;
  }
  spotlight(parent, x, z, h, target, color = 0xfff1d0) {
    const g = new THREE.Group(); at(g, x, 0, z); parent.add(g); this.stand(g, h, 0.22);
    const can = new THREE.Group(); can.position.y = h; g.add(can);
    const c = cyl(0.11, 0.08, 0.26, mat(0x151517, 0.45, 0.3), 16); c.rotation.x = Math.PI / 2; can.add(c);
    const lens = new THREE.Mesh(new THREE.CircleGeometry(0.095, 18), new THREE.MeshBasicMaterial({ color, toneMapped: false })); lens.position.z = 0.131; can.add(lens);
    for (const s of [-1, 1]) { const d = rbox(0.02, 0.18, 0.12, mat(0x151517, 0.5), 0.005); d.position.set(s * 0.13, 0, 0.17); d.rotation.y = s * -0.5; can.add(d); }
    can.lookAt(parent.localToWorld(new THREE.Vector3(...target)));
    return g;
  }
  clapper(parent, x, y, z, ry, s = 1) {
    const g = new THREE.Group(); at(g, x, y, z, ry); g.scale.setScalar(s); parent.add(g);
    const black = mat(0x101012, 0.6);
    const tex = textTexture((c, w, h) => { c.fillStyle = '#101012'; c.fillRect(0, 0, w, h); c.fillStyle = '#fff'; c.font = `44px ${DISPLAY}`; c.fillText('SCENE 1   TAKE 1', 14, 62); c.fillRect(0, 84, w, 3); drawLogo(c, w / 2, 148, 190); }, 320, 220);
    g.add(at(rbox(0.32, 0.22, 0.02, black, 0.008), 0, 0.11, 0)); g.add(at(this.print(0.31, 0.213, tex), 0, 0.11, 0.0115));
    const stripes = textTexture((c, w, h) => { for (let i = -1; i < 9; i++) { c.fillStyle = i % 2 ? '#fff' : '#101012'; c.beginPath(); c.moveTo(i * 40, h); c.lineTo(i * 40 + 20, 0); c.lineTo(i * 40 + 60, 0); c.lineTo(i * 40 + 40, h); c.fill(); } }, 320, 40);
    const stick = new THREE.Group(); stick.position.set(-0.155, 0.235, 0); g.add(stick); stick.userData.dynamic = true;
    stick.add(at(rbox(0.32, 0.04, 0.02, black, 0.004), 0.16, 0.01, 0)); stick.add(at(this.print(0.32, 0.04, stripes), 0.16, 0.01, 0.0115));
    this.animated.push((dt, t) => { const k = (t + x) % 7; stick.rotation.z = k < 0.12 ? 0.3 - k * 2.5 : k < 0.4 ? (k - 0.12) * 1.07 : 0.3; });
  }
  wallFrame(r, lx, ly, w, h, tex, lit = false, lz = null) {
    r.put(rbox(w + 0.06, h + 0.06, 0.035, mat(0x111113, 0.5), 0.01), lx, ly, (lz ?? -r.D / 2) + 0.02);
    r.put(this.print(w, h, tex, lit), lx, ly, (lz ?? -r.D / 2) + 0.04);
  }

  // ---------------------------------------------------------------- the ten rooms
  // Researcher: a library. Floor-to-ceiling books, a globe, a pinboard of clues, an explorer's desk in mint and khaki
  room_researcher(r) {
    const { W, D } = r, back = -D / 2;
    this.bookshelf(r, -0.8, back + 0.18, 1.4, 2.6, 0, undefined, 0x5a3a22, 3);
    this.bookshelf(r, 0.78, back + 0.18, 1.35, 2.6, 0, undefined, 0x5a3a22, 9);
    this.bookshelf(r, -W / 2 + 0.2, 0.25, 1.6, 1.0, Math.PI / 2, undefined, 0x5a3a22, 17, 0.3);
    const desk = this.desk(r, 0.25, -0.55, { w: 1.3, top: 0x7a5232, legs: 0x5a3a22, trim: mat(0x8fdcb4, 0.5) });
    const H = 0.645;
    // globe, books, magnifier, papers, green lamp
    const globe = new THREE.Group(); desk.add(at(globe, -0.45, H, -0.05));
    globe.add(at(cyl(0.05, 0.07, 0.03, mat(0x5a3a22, 0.6)), 0, 0.015, 0));
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.13, 24, 18), new THREE.MeshStandardMaterial({ map: textTexture((g, w, h) => { g.fillStyle = '#3a7bbf'; g.fillRect(0, 0, w, h); g.fillStyle = '#7bbf6a'; const q = rnd(4); for (let i = 0; i < 14; i++) { g.beginPath(); g.ellipse(q() * w, h * 0.2 + q() * h * 0.6, 10 + q() * 26, 8 + q() * 18, q() * 3, 0, 7); g.fill(); } }, 256, 128), roughness: 0.5 }));
    ball.position.y = 0.19; ball.castShadow = true; globe.add(ball); globe.add(at(new THREE.Mesh(new THREE.TorusGeometry(0.15, 0.008, 6, 30, Math.PI * 1.3), mat(0xc9a24a, 0.3, 0.8)), 0, 0.19, 0));
    this.animated.push(dt => (ball.rotation.y += dt * 0.3)); ball.userData.dynamic = true;
    for (let i = 0; i < 4; i++) desk.add(at(rbox(0.22 - i * 0.02, 0.045, 0.16, mat([0x8a2c2c, 0x2c4a8a, 0xc9a24a, 0x2c7a4a][i], 0.7), 0.006), 0.42, H + 0.022 + i * 0.045, 0.05, i * 0.2));
    desk.add(at(this.print(0.24, 0.3, textTexture((g, w, h) => { g.fillStyle = '#fbfaf3'; g.fillRect(0, 0, w, h); g.fillStyle = '#777'; for (let y = 16; y < h; y += 14) g.fillRect(10, y, w - 20 - (y % 30), 4); }, 96, 128)), 0.05, H + 0.004, 0.1));
    desk.children[desk.children.length - 1].rotation.set(-Math.PI / 2, 0, 0.3);
    const lamp = new THREE.Group(); desk.add(at(lamp, 0.15, H, -0.2));
    lamp.add(at(cyl(0.012, 0.012, 0.3, mat(0xc9a24a, 0.3, 0.8), 8), 0, 0.15, 0)); const shade1 = cyl(0.03, 0.12, 0.08, mat(0x1f7a4a, 0.4), 18); lamp.add(at(shade1, 0, 0.32, 0.04)); lamp.add(at(sphere(0.03, glow(0xfff1c0), 10), 0, 0.29, 0.04));
    this.seatAt(r, 0.25, -1.25, 0x1f7a4a, 0x8fdcb4);
    r.home(0.25, -1.13, 0, 0.42, 'type', 'reading at my desk');
    // pinboard with red string between the clues
    const board = textTexture((g, w, h) => {
      g.fillStyle = '#b8895a'; g.fillRect(0, 0, w, h); const q = rnd(8), pts = [];
      for (let i = 0; i < 9; i++) { const x = 30 + q() * (w - 90), y = 20 + q() * (h - 80); pts.push([x + 30, y + 10]); g.fillStyle = ['#fff6b0', '#fff', '#b8e6ff', '#ffc9d6'][i % 4]; g.fillRect(x, y, 60, 50); g.fillStyle = '#555'; for (let k = 0; k < 4; k++) g.fillRect(x + 6, y + 14 + k * 9, 46, 3); }
      g.strokeStyle = '#d02a2a'; g.lineWidth = 3; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke();
      pts.forEach(([x, y]) => { g.fillStyle = '#d02a2a'; g.beginPath(); g.arc(x, y, 5, 0, 7); g.fill(); });
    }, 400, 260);
    const pin = this.print(0.8, 0.52, board); r.put(pin, W / 2 - 0.075, 0.66, 0.3, -Math.PI / 2);
    r.put(this.neon('?', '#7dffb2', 0.5, 0.5, 0.9), 0, 2.85, back + 0.05);
    // reading armchair
    const arm = new THREE.Group(); r.put(arm, -0.85, 0, 0.95, Math.PI * 0.75);
    const leather = mat(0x6b3a22, 0.45);
    arm.add(at(rbox(0.7, 0.3, 0.62, leather, 0.08), 0, 0.22, 0)); arm.add(at(rbox(0.7, 0.62, 0.16, leather, 0.08), 0, 0.5, -0.25));
    for (const s of [-1, 1]) arm.add(at(rbox(0.14, 0.44, 0.62, leather, 0.07), s * 0.33, 0.33, 0));
    r.solid(-0.85, 0.95, 0.75, 0.75);
    r.spot('chair', -0.78, 0.88, Math.PI * 0.75 + Math.PI * 0, 'sit', 'reading in the armchair', { seatY: 0.44 });
    r.spot('shelf', -0.4, back + 0.75, Math.PI, 'browse', 'looking for a book');
    r.spot('globe', 0.95, 0.55, -Math.PI / 2, 'look', 'studying the clue board');
  }

  // Strategist: the war room. PLAN whiteboard, glowing arrows, a chess table and a purple lacquer desk
  room_strategist(r) {
    const { W, D } = r, back = -D / 2, purple = mat(0x6a2ea8, 0.4), black = mat(0x141417, 0.4, 0.2);
    const wb = textTexture((g, w, h) => {
      g.fillStyle = '#f4f2ff'; g.fillRect(0, 0, w, h); g.fillStyle = '#2a2a5a'; g.font = `64px ${DISPLAY}`; g.fillText('PLAN', w / 2 - 70, 80);
      g.strokeStyle = '#3a3a8a'; g.lineWidth = 5; const q = rnd(3);
      for (let i = 0; i < 6; i++) { const x = 60 + q() * (w - 160), y = 130 + q() * (h - 200); g.beginPath(); g.arc(x, y, 16, 0, 7); g.stroke(); g.beginPath(); g.moveTo(x + 20, y); g.quadraticCurveTo(x + 80, y - 60, x + 120, y - 10); g.stroke(); g.beginPath(); g.moveTo(x + 120, y - 10); g.lineTo(x + 104, y - 24); g.moveTo(x + 120, y - 10); g.lineTo(x + 102, y); g.stroke(); }
      g.strokeStyle = '#d02a5a'; for (let i = 0; i < 4; i++) { const x = 80 + q() * (w - 160), y = 140 + q() * (h - 200); g.beginPath(); g.moveTo(x - 12, y - 12); g.lineTo(x + 12, y + 12); g.moveTo(x + 12, y - 12); g.lineTo(x - 12, y + 12); g.stroke(); }
    }, 640, 400);
    this.wallFrame(r, -0.25, 1.65, 1.9, 1.2, wb);
    const arrows = [['➚', '#ff6b8a', 0.95, 2.4], ['➘', '#8fa8ff', 1.15, 1.55], ['➚', '#c9a2ff', -1.35, 2.55]];
    arrows.forEach(([t, c, x, y]) => r.put(this.neon(t, c, 0.45, 0.45, 0.9, BODY), x, y, back + 0.05));
    const desk = this.desk(r, 0.15, -0.45, { w: 1.45, top: 0x2b1a3d, legs: 0x141417, trim: mat(0xd9a63c, 0.3, 0.8), panel: 0x6a2ea8 });
    const H = 0.645;
    // a big knight statue and stacked strategy books
    const kn = new THREE.Group(); desk.add(at(kn, -0.5, H, 0.05, 0.6)); kn.scale.setScalar(1.4);
    kn.add(at(cyl(0.06, 0.07, 0.03, mat(0xd9a63c, 0.3, 0.8)), 0, 0.015, 0)); kn.add(at(cyl(0.035, 0.05, 0.1, mat(0xd9a63c, 0.3, 0.8)), 0, 0.08, 0));
    const head = rbox(0.05, 0.11, 0.09, mat(0xd9a63c, 0.3, 0.8), 0.02); head.rotation.x = 0.4; kn.add(at(head, 0, 0.17, 0.02));
    this.monitorOn(desk, 0.35, H, -0.15, -0.3, 0.5, 0.3, (g, w, h) => { g.fillStyle = '#1a1030'; g.fillRect(0, 0, w, h); g.fillStyle = '#c9a2ff'; for (let i = 0; i < 6; i++) g.fillRect(14 + i * 38, h - 20 - (i * 13 % 70) - 20, 26, (i * 13 % 70) + 20); });
    this.seatAt(r, 0.15, -1.15, 0x6a2ea8, 0x141417);
    r.home(0.15, -1.03, 0, 0.42, 'type', 'plotting at my desk');
    // chess table with two stools
    const ct = new THREE.Group(); r.put(ct, -0.55, 0, 0.75);
    ct.add(at(cyl(0.05, 0.12, 0.6, black, 14), 0, 0.3, 0)); ct.add(at(rbox(0.6, 0.04, 0.6, black, 0.01), 0, 0.62, 0));
    ct.add(at(this.print(0.5, 0.5, textTexture((g, w, h) => { for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) { g.fillStyle = (x + y) % 2 ? '#2a1a3d' : '#efe8ff'; g.fillRect(x * w / 8, y * h / 8, w / 8, h / 8); } }, 256, 256)), 0, 0.642, 0));
    ct.children[ct.children.length - 1].rotation.x = -Math.PI / 2;
    const pc = rnd(12);
    for (let i = 0; i < 10; i++) { const white = i < 5, p = new THREE.Group(); ct.add(at(p, -0.2 + (i % 5) * 0.1, 0.64, white ? -0.18 + pc() * 0.08 : 0.12 + pc() * 0.08)); const mm = mat(white ? 0xf2ead6 : 0x3a1f5a, 0.4); p.add(at(cyl(0.022, 0.026, 0.012, mm, 10), 0, 0.006, 0)); p.add(at(cyl(0.01, 0.018, 0.04, mm, 8), 0, 0.03, 0)); p.add(at(sphere(0.014, mm, 8), 0, 0.058, 0)); }
    r.solid(-0.55, 0.75, 0.62, 0.62);
    for (const s of [-1, 1]) { const st = cyl(0.16, 0.14, 0.42, purple, 18); r.put(st, -0.55 + s * 0.6, 0.21, 0.75); }
    r.spot('chess', -0.55 + 0.6, 0.75, -Math.PI / 2, 'sit', 'playing chess against myself', { seatY: 0.44 });
    r.spot('board', -0.25, back + 0.9, Math.PI, 'think', 'planning on the whiteboard');
    this.plant(0, 0, 0.7, 'bush', r.g, [W / 2 - 0.35, 0, D / 2 - 0.45]); r.solid(W / 2 - 0.35, D / 2 - 0.45, 0.4, 0.4);
  }

  // Hook Writer: the idea lab. Giant glowing bulb, a wall of sticky notes, crumpled drafts everywhere, orange beanbag
  room_hookwriter(r) {
    const { W, D } = r, back = -D / 2;
    const notes = textTexture((g, w, h) => {
      g.fillStyle = '#2a2016'; g.fillRect(0, 0, w, h); const q = rnd(21), cols = ['#ffe066', '#ff9f43', '#ff6b81', '#7bed9f', '#70a1ff', '#ffffff'];
      for (let i = 0; i < 44; i++) { const x = q() * (w - 70), y = q() * (h - 70); g.save(); g.translate(x + 35, y + 35); g.rotate((q() - 0.5) * 0.4); g.fillStyle = cols[i % cols.length]; g.fillRect(-32, -32, 64, 64); g.fillStyle = 'rgba(0,0,0,.45)'; for (let k = 0; k < 3; k++) g.fillRect(-24, -16 + k * 12, 40 - k * 8, 4); g.restore(); }
      g.fillStyle = '#fff'; g.font = `56px ${DISPLAY}`; g.textAlign = 'center'; g.shadowColor = '#000'; g.shadowBlur = 8; g.fillText('STOP THE SCROLL!', w / 2, h / 2 + 18);
    }, 640, 400);
    this.wallFrame(r, -0.15, 1.6, 2.2, 1.35, notes);
    r.put(this.neon('HOOK', '#ff5a3a', 1.0, 0.36, 0.7), 0.85, 2.75, back + 0.05);
    // giant idea bulb on a stand
    const bulb = new THREE.Group(); r.put(bulb, -W / 2 + 0.45, 0, -0.95);
    bulb.add(at(cyl(0.2, 0.24, 0.05, mat(0x222222, 0.5), 20), 0, 0.025, 0)); bulb.add(at(cyl(0.02, 0.02, 1.2, mat(0x222222, 0.5), 8), 0, 0.6, 0));
    bulb.add(at(cyl(0.09, 0.09, 0.14, mat(0x9aa0a8, 0.3, 0.8), 16), 0, 1.25, 0));
    const glass = new THREE.Mesh(new THREE.SphereGeometry(0.22, 24, 18), glow(0xfff1a8)); glass.position.y = 1.5; bulb.add(glass);
    const halo = new THREE.Mesh(new THREE.SphereGeometry(0.34, 20, 14), glow(0xffd36b, 0.18)); halo.position.y = 1.5; bulb.add(halo);
    this.animated.push((dt, t) => { const k = 0.85 + Math.sin(t * 2.3) * 0.1 + (Math.sin(t * 17) > 0.97 ? 0.3 : 0); glass.material.color.setRGB(1 * k, 0.94 * k, 0.66 * k); halo.scale.setScalar(1 + Math.sin(t * 2.3) * 0.06); });
    r.solid(-W / 2 + 0.45, -0.95, 0.5, 0.5);
    const desk = this.desk(r, 0.35, -0.5, { w: 1.3, top: 0xffb733, legs: 0x222222, trim: mat(0xc41f24, 0.5) });
    const H = 0.645;
    const q = rnd(7); for (let i = 0; i < 9; i++) desk.add(at(new THREE.Mesh(new THREE.IcosahedronGeometry(0.035, 0), mat(0xf6f3ea, 0.9)), -0.5 + q() * 1.0, H + 0.03, -0.25 + q() * 0.45));
    desk.add(at(rbox(0.2, 0.03, 0.26, mat(0xf6f3ea, 0.8), 0.005), 0.25, H + 0.015, 0.05, 0.3));
    this.monitorOn(desk, -0.25, H, -0.15, 0.25, 0.5, 0.3, (g, w, h) => { g.fillStyle = '#2a1a05'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffd36b'; g.font = `30px ${DISPLAY}`; g.fillText('HOOK #47', 14, 40); g.fillStyle = '#fff'; g.font = `16px ${BODY}`; g.fillText('Wacht... je doet het fout?!', 14, 76); g.fillText('Stop met scrollen.', 14, 100); });
    this.seatAt(r, 0.35, -1.2, 0xc41f24, 0xffa21a);
    r.home(0.35, -1.08, 0, 0.42, 'type', 'brainstorming hooks');
    // trash can overflowing with crumpled drafts
    const bin = new THREE.Group(); r.put(bin, 1.15, 0, -1.25); bin.add(at(cyl(0.14, 0.11, 0.32, mat(0x222222, 0.5), 16), 0, 0.16, 0));
    for (let i = 0; i < 12; i++) { const a = i * 2.4, rr = i < 6 ? 0.07 : 0.18 + q() * 0.25; bin.add(at(new THREE.Mesh(new THREE.IcosahedronGeometry(0.045, 0), mat(0xf6f3ea, 0.9)), Math.cos(a) * rr, i < 6 ? 0.33 + q() * 0.05 : 0.03, Math.sin(a) * rr)); }
    r.solid(1.15, -1.25, 0.3, 0.3);
    this.beanbag(r.g, 0.65, 0.95, 0xff8a1a, Math.PI * 0.85); r.solid(0.65, 0.95, 0.7, 0.7);
    r.spot('bag', 0.62, 0.9, Math.PI * 0.85 + Math.PI, 'sit', 'daydreaming on the beanbag', { seatY: 0.5 });
    r.spot('wall', -0.15, back + 0.8, Math.PI, 'think', 'sticking up new hook ideas');
  }

  // Scriptwriter: the writer's study. Typewriter on an antique desk, quill and ink, paper drifts, velvet armchair, reading lamp
  room_scriptwriter(r) {
    const { W, D } = r, back = -D / 2;
    this.bookshelf(r, 0.85, back + 0.18, 1.2, 2.2, 0, [0x2d2a78, 0x6b3a22, 0x8a2c2c, 0xe8e2d4, 0x1d1d1f], 0x3a2416, 33);
    this.wallFrame(r, -0.7, 1.75, 0.9, 0.62, textTexture((g, w, h) => { g.fillStyle = '#1b1838'; g.fillRect(0, 0, w, h); g.fillStyle = '#efe4cc'; g.font = `italic 46px "Instrument Serif", serif`; g.textAlign = 'center'; g.fillText('Every word', w / 2, h / 2 - 12); g.fillText('earns its place.', w / 2, h / 2 + 42); }, 400, 260));
    const desk = this.desk(r, -0.3, -0.55, { w: 1.25, top: 0x4a2a18, legs: 0x3a2416, trim: mat(0xb08a4a, 0.3, 0.8), panel: 0x3a2416 });
    const H = 0.645;
    // typewriter
    const tw = new THREE.Group(); desk.add(at(tw, 0.05, H, 0.0)); const tb = mat(0x1d1d22, 0.35, 0.3);
    tw.add(at(rbox(0.34, 0.1, 0.26, tb, 0.03), 0, 0.05, 0)); tw.add(at(cyl(0.03, 0.03, 0.42, tb, 14), 0, 0.14, -0.08)); tw.children[1].rotation.z = Math.PI / 2;
    tw.add(at(rbox(0.26, 0.2, 0.004, mat(0xfbf8f1, 0.8), 0.002), 0, 0.24, -0.07)); tw.children[2].rotation.x = -0.25;
    for (let k = 0; k < 3; k++) for (let i = 0; i < 8; i++) tw.add(at(cyl(0.011, 0.011, 0.012, mat(0xe8e2d4, 0.4), 8), -0.12 + i * 0.034, 0.105 - k * 0.012, 0.03 + k * 0.035));
    desk.add(at(cyl(0.035, 0.04, 0.05, mat(0x0d0d1a, 0.1)), -0.45, H + 0.025, 0.1)); desk.add(at(cyl(0.004, 0.004, 0.2, mat(0xe9e6e1, 0.8), 6), -0.43, H + 0.12, 0.1)); desk.children[desk.children.length - 1].rotation.z = 0.3;
    const q = rnd(5); for (let i = 0; i < 7; i++) { const p = this.print(0.2, 0.26, textTexture((g, w, h) => { g.fillStyle = '#fbf8f1'; g.fillRect(0, 0, w, h); g.fillStyle = '#9a96a3'; for (let y = 14; y < h; y += 12) g.fillRect(8, y, w - 16 - (y * 13 % 30), 4); }, 64, 84)); p.rotation.set(-Math.PI / 2, 0, q() * 6); r.put(p, -1.2 + q() * 2.2, 0.012 + i * 0.001, -0.3 + q() * 1.3); }
    // warm reading lamp
    const lamp = new THREE.Group(); r.put(lamp, -1.15, 0, -1.2); lamp.add(at(cyl(0.12, 0.14, 0.03, mat(0xb08a4a, 0.3, 0.8), 16), 0, 0.015, 0)); lamp.add(at(cyl(0.012, 0.012, 1.4, mat(0xb08a4a, 0.3, 0.8), 8), 0, 0.7, 0)); lamp.add(at(cyl(0.12, 0.2, 0.22, mat(0xefe4cc, 0.9), 20), 0, 1.45, 0)); lamp.add(at(sphere(0.05, glow(0xffd9a0), 10), 0, 1.38, 0));
    r.solid(-1.15, -1.2, 0.3, 0.3);
    this.seatAt(r, -0.3, -1.25, 0x2d2a78, 0x2d2a78);
    r.home(-0.3, -1.13, 0, 0.42, 'type', 'typing the next scene');
    // velvet armchair + cream rug
    this.rug(r.g, 0.5, 0.75, 1.4, 1.1, 0xefe4cc, false, 0x2d2a78);
    const arm = new THREE.Group(); r.put(arm, 0.75, 0, 0.8, -Math.PI * 0.75); const vel = mat(0x3a2f8a, 0.95);
    arm.add(at(rbox(0.7, 0.3, 0.62, vel, 0.08), 0, 0.22, 0)); arm.add(at(rbox(0.7, 0.62, 0.16, vel, 0.08), 0, 0.5, -0.25));
    for (const s of [-1, 1]) arm.add(at(rbox(0.14, 0.44, 0.62, vel, 0.07), s * 0.33, 0.33, 0));
    r.solid(0.75, 0.8, 0.75, 0.75);
    r.spot('chair', 0.69, 0.74, -Math.PI * 0.75, 'sit', 'rereading my draft (dramatically)', { seatY: 0.44 });
    r.spot('shelf', 0.85, back + 0.75, Math.PI, 'browse', 'looking for the perfect word');
  }

  // Visual Director: the director's den. A mini red-paper photo set, spotlights, cinema camera, director's chair, ACTION! posters
  room_visual(r) {
    const { W, D } = r, back = -D / 2;
    // seamless red paper on the back wall
    const pw = 1.5, top = 2.4, R = 0.45, front = back + 1.35, zb = back + 0.12;
    const len = [top - R, R * Math.PI / 2, front - zb - R], total = len[0] + len[1] + len[2];
    const geo = new THREE.PlaneGeometry(pw, total, 1, 40), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const s = total / 2 - p.getY(i); let y, z;
      if (s < len[0]) { y = top - s; z = zb; } else if (s < len[0] + len[1]) { const a = (s - len[0]) / R; y = R - Math.sin(a) * R; z = zb + R - Math.cos(a) * R; } else { y = 0; z = zb + R + s - len[0] - len[1]; }
      p.setXYZ(i, p.getX(i) - 0.55, y + 0.016, z);
    }
    geo.computeVertexNormals();
    const paper = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xb80f0c, roughness: 0.9, side: THREE.DoubleSide })); paper.receiveShadow = true; r.g.add(paper);
    r.put(cyl(0.06, 0.06, pw + 0.1, mat(0xb3141c, 0.8)), -0.55, top + 0.05, zb - 0.04).rotation.z = Math.PI / 2;
    this.spotlight(r.g, 0.6, -0.65, 1.55, [-0.55, 0.6, back + 0.7], 0xfff1d0);
    this.softbox(r.g, -1.2, 0.35, 1.5, [-0.55, 0.6, back + 0.7], 0.5, 0.6);
    r.solid(0.6, -0.65, 0.4, 0.4); r.solid(-1.2, 0.35, 0.4, 0.4);
    // cinema camera on a tripod, pointing at the set
    const tp = new THREE.Group(); r.put(tp, -0.35, 0, 0.55, Math.PI); this.stand(tp, 0.95, 0.25);
    const cam = new THREE.Group(); cam.position.y = 1.02; tp.add(cam); const dark = mat(0x19191b, 0.45, 0.2);
    cam.add(rbox(0.18, 0.2, 0.36, dark, 0.03));
    for (const [z, y] of [[-0.12, 0.2], [0.1, 0.22]]) { const reel = cyl(0.11, 0.11, 0.05, mat(0xb3141c, 0.5)); reel.rotation.z = Math.PI / 2; reel.position.set(0, y, z); cam.add(reel); }
    const lens = cyl(0.06, 0.05, 0.18, mat(0x0e0e10, 0.3, 0.4)); lens.rotation.x = Math.PI / 2; lens.position.z = 0.26; cam.add(lens);
    r.solid(-0.35, 0.55, 0.5, 0.5);
    // posters
    const poster = (t1, t2, c) => textTexture((g, w, h) => { g.fillStyle = '#0b0b0c'; g.fillRect(0, 0, w, h); g.fillStyle = c; g.beginPath(); g.arc(w / 2, h * 0.42, w * 0.32, 0, 7); g.fill(); g.fillStyle = '#fff'; g.textAlign = 'center'; g.font = `${Math.round(w * 0.2)}px ${DISPLAY}`; g.fillText(t1, w / 2, h * 0.44); g.font = `${Math.round(w * 0.11)}px ${DISPLAY}`; g.fillText(t2, w / 2, h * 0.86); }, 300, 420);
    this.wallFrame(r, 0.85, 1.75, 0.6, 0.84, poster('ACTION!', 'A JAYBEE FILM', '#e8402a'));
    const side = this.print(0.5, 0.7, poster('CUT!', 'DIRECTOR\'S CUT', '#ffb020')); side.rotation.y = -Math.PI / 2; r.put(side, W / 2 - 0.075, 0.6, 0.9); side.rotation.y = -Math.PI / 2;
    // director's desk with monitors, against the side
    const desk = this.desk(r, 0.95, -0.2, { w: 1.1, d: 0.6, top: 0x141416, legs: 0xb3141c, trim: mat(0xb3141c, 0.4), lry: -Math.PI / 2 });
    this.monitorOn(desk, 0.0, 0.645, -0.12, 0, 0.55, 0.32, (g, w, h) => { g.fillStyle = '#100'; g.fillRect(0, 0, w, h); g.fillStyle = '#b80f0c'; g.fillRect(10, 10, w - 20, h - 40); g.fillStyle = '#fff'; g.beginPath(); g.arc(w / 2, h / 2 - 10, 16, 0, 7); g.fill(); g.fillStyle = '#ff3b3b'; g.fillRect(12, h - 22, 10, 10); g.fillStyle = '#fff'; g.font = `14px ${BODY}`; g.fillText('REC  00:42:17', 28, h - 12); });
    // director's chair at the desk
    const dc = new THREE.Group(); r.put(dc, 0.35, 0, -0.2, Math.PI / 2); this.directorChairMesh(dc, 'DIRECTOR', true);
    r.home(0.35, -0.2, Math.PI / 2, 0.46, 'type', 'reviewing shots at my desk');
    r.spot('pose', -0.55, back + 0.9, 0, 'pose', 'testing poses on my own set');
    r.spot('shoot', -0.35, 0.05, Math.PI, 'shoot', 'framing a shot');
  }

  // The Lover: the love lounge. A little bar with bottles and martini glasses, heart neon, roses, a velvet loveseat, a vanity mirror
  room_lover(r) {
    const { W, D } = r, back = -D / 2, wine = mat(0x6a0f22, 0.9), gold = mat(0xdcae4c, 0.25, 0.85);
    r.put(this.neon('♥', '#ff4d6d', 0.9, 0.9, 0.9, BODY), -0.5, 2.45, back + 0.05);
    r.put(this.neon('drinks on me', '#ffb0c8', 1.2, 0.3, 0.6, '"Instrument Serif", serif'), 0.65, 2.3, back + 0.05);
    // back bar shelf with bottles
    const shelf = new THREE.Group(); r.put(shelf, 0.55, 0, back + 0.13);
    for (const y of [1.15, 1.5]) { shelf.add(at(rbox(1.3, 0.03, 0.2, gold, 0.008), 0, y, 0)); for (let i = 0; i < 7; i++) { const c = [0x2f7a32, 0x8a1d3a, 0xc9a24a, 0x3a6fd8, 0xf2efe8][(i + y * 10) % 5 | 0]; const b = new THREE.Group(); shelf.add(at(b, -0.55 + i * 0.18, y + 0.015, 0)); b.add(at(cyl(0.035, 0.035, 0.16, mat(c, 0.1, 0, { transparent: true, opacity: 0.85 }), 12), 0, 0.08, 0)); b.add(at(cyl(0.012, 0.02, 0.07, mat(c, 0.1), 8), 0, 0.195, 0)); } }
    // the bar counter he stands behind, mixing drinks: his "desk"
    const bar = new THREE.Group(); r.put(bar, 0.55, 0, -0.75);
    bar.add(at(rbox(1.5, 0.95, 0.5, wine, 0.04), 0, 0.475, 0)); bar.add(at(rbox(1.6, 0.05, 0.6, mat(0x1a1214, 0.2, 0.3), 0.02), 0, 0.97, 0));
    bar.add(at(rbox(1.52, 0.03, 0.02, gold, 0.006), 0, 0.3, 0.25)); bar.add(at(rbox(1.52, 0.03, 0.02, gold, 0.006), 0, 0.85, 0.25));
    const glass = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.02, transparent: true, opacity: 0.45, depthWrite: false });
    for (let i = 0; i < 3; i++) { const g = new THREE.Group(); bar.add(at(g, -0.5 + i * 0.25, 0.995, 0.1)); g.add(at(cyl(0.03, 0.03, 0.004, glass, 14), 0, 0.002, 0)); g.add(at(cyl(0.004, 0.004, 0.08, glass, 6), 0, 0.04, 0)); const c = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.05, 16, 1, true), glass); c.rotation.x = Math.PI; c.position.y = 0.1; g.add(c); g.add(at(new THREE.Mesh(new THREE.ConeGeometry(0.04, 0.038, 16), mat([0xf6d77a, 0xff6b8a, 0x7ad6ff][i], 0.1, 0, { transparent: true, opacity: 0.85 })), 0, 0.098, 0)); g.children[g.children.length - 1].rotation.x = Math.PI; }
    const shaker = new THREE.Group(); bar.add(at(shaker, 0.45, 0.995, 0.05)); shaker.add(at(cyl(0.04, 0.035, 0.16, mat(0xd4d7de, 0.15, 0.95), 14), 0, 0.08, 0)); shaker.add(at(cyl(0.025, 0.04, 0.05, mat(0xd4d7de, 0.15, 0.95), 14), 0, 0.185, 0));
    const vase = new THREE.Group(); bar.add(at(vase, 0.68, 0.995, 0.0)); vase.add(at(cyl(0.05, 0.035, 0.14, mat(0xffffff, 0.05, 0, { transparent: true, opacity: 0.5 }), 14), 0, 0.07, 0));
    for (let i = 0; i < 5; i++) { const a = i * 1.25; vase.add(at(cyl(0.004, 0.004, 0.2, mat(0x2f7a32, 0.6), 5), Math.cos(a) * 0.02, 0.2, Math.sin(a) * 0.02)); this.roseMesh(vase, Math.cos(a) * 0.04, 0.3 + (i % 2) * 0.03, Math.sin(a) * 0.04); }
    r.solid(0.55, -0.75, 1.6, 0.6);
    r.home(0.55, -1.25, 0, 0, 'serve', 'mixing drinks for the team');
    r.seat.seatY = 0; r.seat.stand = true;
    // velvet loveseat with heart pillows
    const ls = new THREE.Group(); r.put(ls, 1.1, 0, 0.85, -Math.PI / 2); const vel = mat(0x8a1d3a, 0.95);
    ls.add(at(rbox(1.2, 0.3, 0.62, vel, 0.08), 0, 0.22, 0)); ls.add(at(rbox(1.2, 0.55, 0.16, vel, 0.08), 0, 0.5, -0.25));
    for (const s of [-1, 1]) ls.add(at(rbox(0.14, 0.42, 0.62, vel, 0.07), s * 0.58, 0.31, 0));
    r.solid(1.1, 0.85, 0.65, 1.25, 0);
    r.spot('sofa', 1.04, 0.6, -Math.PI / 2, 'sit', 'lounging on the loveseat', { seatY: 0.44 });
    // vanity mirror with bulbs
    const vm = new THREE.Group(); r.put(vm, -W / 2 + 0.12, 0, 0.75, Math.PI / 2);
    vm.add(at(rbox(0.9, 0.05, 0.35, mat(0xf1eee8, 0.5), 0.015), 0, 0.62, 0)); for (const s of [-0.4, 0.4]) vm.add(at(rbox(0.04, 0.6, 0.3, mat(0xf1eee8, 0.5), 0.01), s, 0.3, 0));
    vm.add(at(rbox(0.8, 0.7, 0.03, gold, 0.02), 0, 1.15, -0.14)); vm.add(at(new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.6), new THREE.MeshStandardMaterial({ color: 0xcfd6dc, roughness: 0.05, metalness: 1, envMapIntensity: 2 })), 0, 1.15, -0.12));
    for (let i = 0; i < 4; i++) for (const s of [-1, 1]) vm.add(at(sphere(0.028, glow(0xfff0cf), 8), s * 0.42, 0.86 + i * 0.18, -0.11));
    r.solid(-W / 2 + 0.25, 0.75, 0.35, 0.95);
    r.spot('mirror', -W / 2 + 0.7, 0.75, -Math.PI / 2, 'look', 'checking his hair in the mirror');
    // rose petals on the floor
    const q = rnd(9); for (let i = 0; i < 22; i++) { const pt = new THREE.Mesh(new THREE.CircleGeometry(0.03, 8), mat(0xc0142a, 0.6)); pt.rotation.set(-Math.PI / 2, 0, q() * 6); pt.scale.set(1, 0.6, 1); r.put(pt, -1.2 + q() * 2.4, 0.013, -0.2 + q() * 1.6); }
  }
  roseMesh(parent, x, y, z, s = 0.025) {
    const red = mat(0xc0142a, 0.5), g = new THREE.Group(); at(g, x, y, z); parent.add(g);
    g.add(sphere(s, red, 10)); for (let i = 0; i < 5; i++) { const a = i * 1.2566, p = sphere(s * 0.7, red, 8); p.position.set(Math.cos(a) * s * 0.7, -s * 0.2, Math.sin(a) * s * 0.7); p.scale.set(1, 0.7, 0.5); g.add(p); }
  }

  // Web Developer: the code cave. Dark navy, cyan neon, triple monitors with code, server rack, teal beanbag, a pile of coffee cups
  room_webdev(r) {
    const { W, D } = r, back = -D / 2, cyan = '#35E0FF';
    r.put(this.neon('</>', cyan, 0.9, 0.45, 0.8, 'Consolas, monospace'), -0.55, 2.55, back + 0.05);
    r.put(this.neon('it works on my machine', '#c7f9ff', 1.3, 0.2, 0.5, 'Consolas, monospace'), 0.55, 2.2, back + 0.05);
    const code = (seed, c) => (g, w, h) => { g.fillStyle = '#0a0f1c'; g.fillRect(0, 0, w, h); const q = rnd(seed); for (let y = 10; y < h; y += 11) { let x = 8 + (q() * 4 | 0) * 10; while (x < w - 20 && q() < 0.85) { const l = 10 + q() * 40; g.fillStyle = ['#7ef7ff', '#ff79c6', '#f1fa8c', '#bd93f9', '#8be9fd', '#ffffff'][q() * 6 | 0]; g.fillRect(x, y, l, 5); x += l + 6; } } g.fillStyle = c; g.fillRect(0, 0, w, 10); };
    // gamer desk with RGB edge and triple monitors
    const desk = this.desk(r, 0.0, -0.6, { w: 1.6, d: 0.7, top: 0x111827, legs: 0x0b0b0c });
    const rgb = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.012, 0.012), glow(0x35e0ff)); rgb.position.set(0, 0.62, 0.36); desk.add(rgb);
    this.animated.push((dt, t) => rgb.material.color.setHSL((t * 0.08) % 1, 0.9, 0.6)); rgb.userData.dynamic = true;
    [[-0.55, 0.45], [0, 0], [0.55, -0.45]].forEach(([x, ry], i) => this.monitorOn(desk, x, 0.645, -0.18, ry, 0.5, 0.32, code(i + 3, '#35E0FF')));
    desk.add(at(rbox(0.5, 0.02, 0.16, mat(0x1b1b1f, 0.5), 0.006), 0, 0.655, 0.12));
    const kb = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.004, 0.12), glow(0x7a3aff, 0.6)); kb.position.set(0, 0.667, 0.12); desk.add(kb);
    const q = rnd(4); for (let i = 0; i < 7; i++) desk.add(at(cyl(0.035, 0.03, 0.09, mat(i % 2 ? 0xd8c2a8 : 0xf6f3ea, 0.5), 12), 0.6 + q() * 0.15, 0.69, -0.05 + q() * 0.3));
    this.seatAt(r, 0.0, -1.3, 0x0e1a2e, 0x35e0ff);
    r.home(0.0, -1.18, 0, 0.42, 'type', 'coding the website');
    // server rack, blinking
    const rack = new THREE.Group(); r.put(rack, -W / 2 + 0.38, 0, -1.3); rack.add(at(rbox(0.55, 1.6, 0.6, mat(0x141416, 0.4, 0.3), 0.03), 0, 0.8, 0)); const leds = [];
    for (let i = 0; i < 8; i++) { rack.add(at(rbox(0.48, 0.13, 0.02, mat(0x2a2a2d, 0.4, 0.4), 0.01), 0, 0.22 + i * 0.16, 0.305)); for (let k = 0; k < 3; k++) { const led = new THREE.Mesh(new THREE.SphereGeometry(0.012, 6, 6), glow(k === 0 ? 0x6ee08a : 0x35e0ff)); led.position.set(-0.18 + k * 0.04, 0.22 + i * 0.16, 0.32); rack.add(led); leds.push(led); } }
    leds.forEach(l => (l.userData.dynamic = true));
    this.animated.push((dt, t) => leds.forEach((l, i) => (l.visible = Math.sin(t * (this.renderBusy ? 14 : 3) + i * 1.7) > 0.1)));
    r.solid(-W / 2 + 0.38, -1.3, 0.6, 0.65);
    // teal beanbag with a laptop: where he actually codes
    this.beanbag(r.g, 0.65, 0.85, 0x2bb6c9, -Math.PI * 0.8); r.solid(0.65, 0.85, 0.7, 0.7);
    r.spot('bag', 0.6, 0.8, -Math.PI * 0.8 + Math.PI, 'sleep', 'napping on the beanbag (deploying)', { seatY: 0.5 });
    // floor cable spaghetti + energy cans
    for (let i = 0; i < 5; i++) r.put(cyl(0.03, 0.03, 0.1, mat([0x35e0ff, 0x7a3aff, 0xf1fa8c][i % 3], 0.3, 0.6), 10), -0.6 + q() * 0.5, 0.05, 0.4 + q() * 0.6);
    r.spot('rack', -W / 2 + 0.95, -1.0, -Math.PI / 2, 'look', 'rebooting the server');
  }

  // Audio Producer: the sound booth. Acoustic foam, a mixing console with glowing faders, big speakers, a mic with a pop filter, vinyl on the wall
  room_audio(r) {
    const { W, D } = r, back = -D / 2;
    // foam wedges on the back wall (instanced)
    const n = 6 * 9, foam = new THREE.InstancedMesh(new THREE.ConeGeometry(0.1, 0.12, 4), mat(0x1b2a2a, 0.98), n), m4 = new THREE.Matrix4(), qq = new THREE.Quaternion();
    let k = 0; for (let y = 0; y < 6; y++) for (let x = 0; x < 9; x++) { m4.compose(new THREE.Vector3(-1.2 + x * 0.3, 0.9 + y * 0.3, back + 0.06), qq.setFromEuler(new THREE.Euler(Math.PI / 2, (x + y) % 2 ? 0 : Math.PI / 4, 0)), new THREE.Vector3(1.4, 1, 1.4)); foam.setMatrixAt(k++, m4); }
    foam.castShadow = true; r.g.add(foam);
    r.put(this.neon('ON AIR', '#ff4a5a', 0.9, 0.3, 0.7), 0.0, 2.85, back + 0.1);
    // vinyl records on the side wall
    for (let i = 0; i < 3; i++) { const v = new THREE.Group(); r.put(v, -W / 2 + 0.08, 1.7, -0.6 + i * 0.5, Math.PI / 2); v.add(at(rbox(0.4, 0.4, 0.02, mat(0x111111, 0.5), 0.005), 0, 0, 0)); const disc = cyl(0.17, 0.17, 0.01, mat(0x0a0a0a, 0.2), 30); disc.rotation.x = Math.PI / 2; disc.position.z = 0.016; v.add(disc); const lab = cyl(0.05, 0.05, 0.012, mat([0xc41f24, 0x2bb6c9, 0xffb020][i], 0.5), 18); lab.rotation.x = Math.PI / 2; lab.position.z = 0.018; v.add(lab); }
    // mixing console desk
    const desk = this.desk(r, 0.1, -0.6, { w: 1.5, d: 0.7, top: 0x1c1c1e, legs: 0x1c7d7a, trim: mat(0x2fd4c3, 0.4) });
    const con = new THREE.Group(); desk.add(at(con, 0, 0.645, 0.05)); con.rotation.x = -0.18;
    con.add(at(rbox(0.9, 0.05, 0.4, mat(0x2a2b30, 0.4, 0.3), 0.01), 0, 0.025, 0));
    const meters = [];
    for (let i = 0; i < 12; i++) { con.add(at(rbox(0.012, 0.01, 0.22, mat(0x111111, 0.5), 0.002), -0.4 + i * 0.072, 0.052, 0.02)); con.add(at(rbox(0.035, 0.02, 0.025, mat(0xe8e8e8, 0.4), 0.004), -0.4 + i * 0.072, 0.065, -0.05 + (i * 37 % 15) / 100)); const lvl = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.006, 0.1), glow([0x6bff8e, 0xffd36b, 0xff4a5a][i % 3])); lvl.position.set(-0.4 + i * 0.072, 0.055, -0.15); con.add(lvl); meters.push(lvl); lvl.userData.dynamic = true; }
    this.animated.push((dt, t) => meters.forEach((l, i) => (l.scale.z = 0.3 + Math.abs(Math.sin(t * (3 + i * 0.7) + i)) * 0.9)));
    for (const s of [-1, 1]) { const sp = new THREE.Group(); desk.add(at(sp, s * 0.62, 0.645, -0.15, -s * 0.3)); sp.add(at(rbox(0.22, 0.4, 0.22, mat(0x141416, 0.5), 0.02), 0, 0.2, 0)); for (const [rr, y] of [[0.07, 0.13], [0.04, 0.3]]) { const c = cyl(rr, rr, 0.012, mat(0x2fd4c3, 0.4), 18); c.rotation.x = Math.PI / 2; c.position.set(0, y, 0.112); sp.add(c); } }
    this.seatAt(r, 0.1, -1.3, 0x1c7d7a, 0x141416);
    r.home(0.1, -1.18, 0, 0.42, 'type', 'mixing a beat');
    // mic stand with pop filter
    const ms = new THREE.Group(); r.put(ms, -0.6, 0, 0.75, Math.PI * 0.85); this.stand(ms, 1.35, 0.25);
    ms.add(at(new THREE.Mesh(new THREE.CapsuleGeometry(0.05, 0.1, 6, 14), mat(0x7c8088, 0.35, 0.7)), 0, 1.45, 0.05));
    const pop = new THREE.Mesh(new THREE.CircleGeometry(0.09, 20), new THREE.MeshStandardMaterial({ color: 0x111111, transparent: true, opacity: 0.6, side: THREE.DoubleSide })); pop.position.set(0, 1.45, 0.17); ms.add(pop); ms.add(at(new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.006, 6, 24), mat(0x222222, 0.5)), 0, 1.45, 0.17));
    r.solid(-0.6, 0.75, 0.35, 0.35);
    this.rug(r.g, -0.35, 0.55, 1.2, 1.2, 0x1c7d7a, true, 0x2fd4c3);
    r.spot('mic', -0.45, 0.35, Math.PI * 0.85 + Math.PI, 'stand', 'recording a voice take');
    r.spot('dance', 0.6, 0.6, Math.PI * 0.2, 'dance', 'vibing to the new track');
  }

  // Editor: the edit bay. A whole wall of TVs playing timelines, a three-screen desk with a jog wheel, film reels and red light
  room_editor(r) {
    const { W, D } = r, back = -D / 2;
    // the TV wall
    const tvs = [];
    for (let y = 0; y < 3; y++) for (let x = 0; x < 4; x++) {
      const w = 0.62, h = 0.38, px = -1.0 + x * 0.66, py = 1.15 + y * 0.42;
      r.put(rbox(w + 0.04, h + 0.04, 0.05, mat(0x0b0b0c, 0.3, 0.3), 0.01), px, py, back + 0.04);
      const tex = textTexture(() => {}, 192, 116); const s = this.print(w, h, tex, true); r.put(s, px, py, back + 0.07);
      tvs.push({ tex, i: y * 4 + x }); s.userData.dynamic = true;
    }
    const pal = ['#ff4b5e', '#37ff7a', '#3aa0ff', '#ffd36b', '#b46bff'];
    let tvT = 0;
    this.animated.push((dt, t) => {
      if ((tvT -= dt) > 0) return; tvT = 0.12;
      for (const { tex, i } of tvs) {
        const g = tex.userData.ctx, w = 192, h = 116, k = (t * 0.6 + i * 0.37) % 1;
        if (i % 3 === 0) { g.fillStyle = '#0d0d10'; g.fillRect(0, 0, w, h); for (let r2 = 0; r2 < 4; r2++) for (let c = 0; c < 6; c++) { g.fillStyle = pal[(r2 + c + i) % 5]; g.fillRect(4 + c * 31 - (k * 31) % 31, 10 + r2 * 24, 28, 18); } g.fillStyle = '#fff'; g.fillRect(w * k, 0, 2, h); }
        else { const gr = g.createLinearGradient(0, 0, w, h); gr.addColorStop(0, pal[i % 5]); gr.addColorStop(1, '#111'); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(255,255,255,.85)'; g.beginPath(); g.arc(w * (0.3 + 0.4 * Math.sin(t + i)), h * 0.55, 18, 0, 7); g.fill(); g.fillStyle = '#ff3b3b'; g.fillRect(6, 6, 8, 8); }
        tex.needsUpdate = true;
      }
    });
    const desk = this.desk(r, 0.0, -0.45, { w: 1.6, d: 0.7, top: 0x141416, legs: 0xd11f2c, trim: mat(0xd11f2c, 0.4) });
    [[-0.55, 0.4], [0, 0], [0.55, -0.4]].forEach(([x, ry], i) => this.monitorOn(desk, x, 0.645, -0.18, ry, 0.5, 0.3, (g, w, h) => { g.fillStyle = '#0d0d10'; g.fillRect(0, 0, w, h); g.fillStyle = '#1c1c1e'; g.fillRect(6, 6, w * 0.55, h * 0.5); g.fillStyle = pal[i]; g.fillRect(10, 10, w * 0.5, h * 0.42); for (let r2 = 0; r2 < 3; r2++) for (let c = 0; c < 7; c++) { g.fillStyle = pal[(r2 + c + i) % 5]; g.fillRect(6 + c * 35, h * 0.6 + r2 * 14, 30, 10); } }));
    const jog = cyl(0.07, 0.07, 0.03, mat(0x2a2b30, 0.3, 0.6), 24); desk.add(at(jog, 0.45, 0.67, 0.12)); desk.add(at(rbox(0.46, 0.02, 0.14, mat(0x1b1b1f, 0.5), 0.006), -0.1, 0.655, 0.12));
    this.seatAt(r, 0.0, -1.15, 0xd11f2c, 0x141416);
    r.home(0.0, -1.03, 0, 0.42, 'type', 'recutting the timeline');
    // stacked film reels and a reel tower
    for (let i = 0; i < 4; i++) { const reel = cyl(0.2, 0.2, 0.04, mat([0xb9b9bd, 0x8d8d92][i % 2], 0.3, 0.8), 28); r.put(reel, W / 2 - 0.4, 0.02 + i * 0.045, 0.9); }
    r.solid(W / 2 - 0.4, 0.9, 0.45, 0.45);
    r.put(this.neon('✂', '#37ff7a', 0.5, 0.5, 0.9, BODY), 1.3, 2.75, back + 0.05);
    this.rug(r.g, -0.3, 0.75, 1.3, 0.9, 0x2a1214, false, 0xd11f2c);
    r.spot('wall', -0.35, back + 1.4, Math.PI, 'look', 'watching every frame on the TV wall');
    r.spot('reels', W / 2 - 0.95, 0.9, Math.PI / 2, 'browse', 'digging through old footage');
  }

  // Performance Reviewer: the review board. A judge's desk with a gavel and APPROVED/REJECTED stamps, charts, filing cabinets, a scoreboard
  room_reviewer(r) {
    const { W, D } = r, back = -D / 2, lime = '#9BFF3A';
    const chart = textTexture((g, w, h) => {
      g.fillStyle = '#10140c'; g.fillRect(0, 0, w, h); g.strokeStyle = '#2a3a1a'; for (let y = 30; y < h; y += 40) { g.beginPath(); g.moveTo(30, y); g.lineTo(w - 10, y); g.stroke(); }
      const v = [40, 70, 55, 95, 130, 110, 160, 190]; v.forEach((x, i) => { g.fillStyle = i === v.length - 1 ? lime : '#4a7a2a'; g.fillRect(40 + i * 56, h - 30 - x, 40, x); });
      g.strokeStyle = '#ff5a5a'; g.lineWidth = 4; g.beginPath(); v.forEach((x, i) => (i ? g.lineTo(60 + i * 56, h - 40 - x) : g.moveTo(60, h - 40 - x))); g.stroke();
      g.fillStyle = '#fff'; g.font = `30px ${DISPLAY}`; g.fillText('ROAS  ▲ 2.1', 40, 34);
    }, 520, 300);
    this.wallFrame(r, -0.6, 1.75, 1.3, 0.75, chart, true);
    const score = textTexture((g, w, h) => { g.fillStyle = '#0b0b0c'; g.fillRect(0, 0, w, h); g.fillStyle = lime; g.font = `120px ${DISPLAY}`; g.textAlign = 'center'; g.shadowColor = lime; g.shadowBlur = 20; g.fillText('8/10', w / 2, h / 2 + 42); }, 300, 200);
    this.wallFrame(r, 0.85, 1.85, 0.75, 0.5, score, true);
    // judge's desk: high front panel
    const desk = this.desk(r, 0.1, -0.5, { w: 1.4, d: 0.66, top: 0x2a1c12, legs: 0x1c1d1a, trim: mat(0x8cf02a, 0.5), panel: 0x1c1d1a });
    desk.add(at(rbox(1.4, 0.75, 0.05, mat(0x3a2416, 0.6), 0.01), 0, 0.375, 0.33));
    desk.add(at(this.print(0.9, 0.18, this.sign('REVIEW BOARD', lime, { size: 0.5 }), true), 0, 0.52, 0.36));
    const H = 0.645;
    const gv = new THREE.Group(); desk.add(at(gv, -0.45, H, 0.05, 0.5)); gv.add(at(cyl(0.06, 0.07, 0.025, mat(0x6b3a22, 0.5), 18), 0, 0.012, 0)); const hd = cyl(0.035, 0.035, 0.12, mat(0x6b3a22, 0.5), 14); hd.rotation.z = Math.PI / 2; gv.add(at(hd, 0, 0.06, 0)); gv.add(at(cyl(0.008, 0.008, 0.2, mat(0x6b3a22, 0.5), 8), 0.0, 0.06, 0.1)); gv.children[2].rotation.x = Math.PI / 2;
    for (const [x, c, t] of [[0.25, '#3ad17a', 'APPROVED'], [0.45, '#d02a2a', 'REJECTED']]) { const st = new THREE.Group(); desk.add(at(st, x, H, 0.1)); st.add(at(rbox(0.08, 0.03, 0.06, mat(c, 0.5), 0.006), 0, 0.015, 0)); st.add(at(cyl(0.01, 0.014, 0.06, mat(0x6b3a22, 0.5), 8), 0, 0.06, 0)); st.add(at(sphere(0.025, mat(0x6b3a22, 0.5), 10), 0, 0.1, 0)); }
    for (let i = 0; i < 5; i++) desk.add(at(rbox(0.22, 0.012, 0.3, mat(0xfbfaf6, 0.8), 0.003), -0.05, H + 0.008 + i * 0.012, -0.05, i * 0.08));
    this.seatAt(r, 0.1, -1.2, 0x1c1d1a, 0x8cf02a);
    r.home(0.1, -1.08, 0, 0.42, 'type', 'grading last week\'s ads');
    // filing cabinets
    for (let i = 0; i < 2; i++) { const fc = new THREE.Group(); r.put(fc, W / 2 - 0.3, 0, 0.3 + i * 0.5, -Math.PI / 2); fc.add(at(rbox(0.45, 1.2, 0.5, mat(0x4a5040, 0.45, 0.4), 0.02), 0, 0.6, 0)); for (let k = 0; k < 4; k++) { fc.add(at(rbox(0.4, 0.26, 0.01, mat(0x5a6150, 0.45, 0.4), 0.01), 0, 0.17 + k * 0.29, 0.255)); fc.add(at(rbox(0.12, 0.02, 0.03, mat(0xc0c4cc, 0.2, 0.9), 0.005), 0, 0.25 + k * 0.29, 0.27)); } }
    r.solid(W / 2 - 0.3, 0.55, 0.55, 1.05);
    // trophy shelf
    const ts = new THREE.Group(); r.put(ts, -W / 2 + 0.12, 0, 0.6, Math.PI / 2); ts.add(at(rbox(0.9, 0.03, 0.22, mat(0x3a2416, 0.6), 0.006), 0, 1.4, 0));
    for (let i = 0; i < 3; i++) { const tr = new THREE.Group(); ts.add(at(tr, -0.3 + i * 0.3, 1.415, 0)); tr.add(at(cyl(0.04, 0.05, 0.03, mat(0x222222, 0.5), 12), 0, 0.015, 0)); tr.add(at(cyl(0.012, 0.012, 0.08, mat(0xf2c14e, 0.25, 0.9), 8), 0, 0.07, 0)); tr.add(at(cyl(0.06, 0.03, 0.08, mat(0xf2c14e, 0.25, 0.9), 14), 0, 0.15, 0)); }
    r.spot('cabinet', W / 2 - 0.85, 0.55, Math.PI / 2, 'browse', 'filing complaints');
    r.spot('chart', -0.6, back + 0.85, Math.PI, 'think', 'judging the numbers');
  }

  // ---------------------------------------------------------------- the shared studio
  buildStudio() {
    this.bullpen();
    this.commandDesk(3.0, -4.6);
    this.bossSuite();
    this.filmSet();
    this.craftCorner();
    this.floorGraphics();
    this.plant(-0.6, -6.6, 0.75, 'bush'); this.plant(5.0, -6.6, 0.8, 'tall'); this.plant(-9.0, -0.9, 0.7, 'bush'); this.plant(4.9, 4.6, 1.0, 'tall');
  }

  monitor(g, x, y, z, ry, w, hh, lift = 0.13) {
    const dark = mat(0x151517, 0.45, 0.2), m = new THREE.Group(); at(m, x, y, z, ry); g.add(m);
    m.add(at(rbox(0.22, 0.018, 0.15, dark, 0.008), 0, 0.01, 0)); m.add(at(rbox(0.04, lift + 0.07, 0.03, dark, 0.01), 0, (lift + 0.07) / 2, -0.03));
    const frame = rbox(w, hh, 0.035, dark, 0.015); frame.position.set(0, lift + hh / 2, 0); m.add(frame);
    const tex = textTexture(() => {}, 384, 224);
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(w - 0.04, hh - 0.04), new THREE.MeshBasicMaterial({ map: tex, toneMapped: false })); scr.position.z = 0.0185; frame.add(scr);
    const badge = this.print(0.2, 0.09, this.logoTex()); badge.rotation.y = Math.PI; badge.position.z = -0.019; frame.add(badge);
    m.userData.screen = scr; m.userData.frame = frame;
    return tex;
  }

  // eight studio desks in two rows. Each PC lights up (screen, tower RGB, desk glow, a soft light on the agent) while its agent works
  bullpen() {
    const rows = [['strategist', 'researcher', 'hookwriter', 'scriptwriter'], ['visual', 'audio', 'editor', 'reviewer']];
    const xs = [-7.7, -5.4, -3.1, -0.8], zs = [-5.0, -2.3];
    rows.forEach((row, ri) => row.forEach((id, i) => (this.stations[id] = this.workstation(xs[i], zs[ri], Math.PI, ri * 4 + i + 1, id))));
    this.rug(this.group, -4.25, -3.65, 9.0, 4.3, 0x232326, false, 0xb3141c);
  }

  workstation(x, z, ry, index, id) {
    const g = new THREE.Group(); at(g, x, 0, z, ry); this.add(g);
    const color = new THREE.Color({ strategist: '#9B6BFF', researcher: '#7FE0B0', hookwriter: '#FFB020', scriptwriter: '#8C7CFF', visual: '#FF4B3A', audio: '#2FD4C3', editor: '#FF3B4E', reviewer: '#9BFF3A' }[id]);
    const dark = mat(0x19191b, 0.5, 0.2), H = 0.62;
    g.add(at(rbox(1.3, 0.045, 0.68, mat(0xe9e6e0, 0.5), 0.015), 0, H, 0));
    for (const sx of [-0.62, 0.62]) g.add(at(rbox(0.04, H, 0.6, dark, 0.01), sx, H / 2, 0));
    // PC tower with an RGB strip
    g.add(at(rbox(0.22, 0.46, 0.5, dark, 0.02), 0.42, 0.25, -0.02));
    const rgbM = new THREE.MeshBasicMaterial({ color: color.clone().multiplyScalar(0.08), toneMapped: false });
    const strip = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.4, 0.012), rgbM); strip.position.set(0.42, 0.25, -0.275); strip.scale.set(4, 1, 1); g.add(strip);
    const fan = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.008, 6, 20), rgbM); fan.position.set(0.42, 0.36, -0.275); g.add(fan);
    // under-desk glow strip in the agent's color
    const under = new THREE.Mesh(new THREE.BoxGeometry(1.24, 0.01, 0.01), rgbM); under.position.set(0, H - 0.03, -0.345); g.add(under);
    const under2 = under.clone(); under2.position.z = 0.345; g.add(under2);
    const side = 1, screenTex = this.monitor(g, side * 0.36, H + 0.022, -0.14, side * -0.35, 0.56, 0.35, 0.06);
    const scr = g.children[g.children.length - 1].userData.screen;
    // a halo behind the screen that only shows when it is on
    const halo = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 0.62), new THREE.MeshBasicMaterial({ map: haloTex(), color, transparent: true, opacity: 0, depthWrite: false, toneMapped: false, blending: THREE.AdditiveBlending }));
    halo.position.set(side * 0.36, H + 0.3, -0.2); halo.rotation.y = side * -0.35; g.add(halo);
    halo.material.side = THREE.DoubleSide;
    // glowing ring on the back of the monitor, the side the camera sees
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.125, 0.008, 6, 32), rgbM); const fr = g.children[g.children.length - 2].userData.frame; ring.position.set(0, 0, -0.02); fr.add(ring);
    const kbM = new THREE.MeshStandardMaterial({ color: 0x19191b, roughness: 0.5, emissive: color, emissiveIntensity: 0 });
    g.add(at(new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.018, 0.13), kbM), -0.02, H + 0.032, 0.1));
    g.add(at(rbox(0.055, 0.02, 0.09, dark, 0.01), 0.3, H + 0.032, 0.11));
    // little nameplate in the agent's color
    const tag = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.05, 0.02), mat(color.getHex(), 0.4)); tag.position.set(-0.4, H + 0.05, 0.3); tag.rotation.x = -0.3; g.add(tag);
    const light = new THREE.PointLight(color, 0, 2.6, 1.6); light.position.set(0.1, H + 0.55, 0.2); g.add(light);
    const chair = this.chair(); chair.position.set(0, 0, 0.78); chair.rotation.y = Math.PI; g.add(chair);
    const seat = new THREE.Vector3(0, 0, 0.78).applyAxisAngle(new THREE.Vector3(0, 1, 0), ry).add(new THREE.Vector3(x, 0, z));
    // where the Manager stands to look over the agent's shoulder (behind the chair, a little to the side of the screen)
    const inspect = new THREE.Vector3(-1.0, 0, 0.55).applyAxisAngle(new THREE.Vector3(0, 1, 0), ry).add(new THREE.Vector3(x, 0, z));
    this.solidRot(x, z, 1.3, 0.68, ry);
    const st = { group: g, seat, faceY: ry + Math.PI, screenTex, chair, index, desk: new THREE.Vector3(x, H, z), inspect, inspectFace: Math.atan2(seat.x - inspect.x, seat.z + 0.25 * Math.cos(ry + Math.PI) - inspect.z), power: 0, target: 0 };
    // power: 0 = asleep (screen dark), 0.35 = standing by, 1 = working
    st.setPower = k => (st.target = k);
    st.update = dt => {
      st.power += (st.target - st.power) * Math.min(1, dt * 4);
      const k = st.power, pulse = st.target > 0.9 ? 0.85 + Math.sin(performance.now() / 260 + index) * 0.15 : 1;
      rgbM.color.copy(color).multiplyScalar(0.06 + k * k * 1.15 * pulse);
      halo.material.opacity = Math.max(0, k - 0.35) * 0.9 * pulse;
      kbM.emissiveIntensity = k * 0.9;
      light.intensity = Math.max(0, k - 0.3) * 3.2 * pulse;
      scr.material.color.setScalar(0.18 + k * 0.82);
    };
    this.animated.push(st.update);
    return st;
  }

  // the Manager's command desk in the studio, with the big pipeline screen behind it
  commandDesk(x, z) {
    const ry = Math.PI, H = 0.62, dark = mat(0x1a1a1c, 0.45, 0.15), gold = mat(0xe0b04a, 0.25, 0.85);
    this.rug(this.group, x, z - 0.4, 3.4, 2.1, 0x2b2b2e, false, 0xe0b04a);
    const g = new THREE.Group(); at(g, x, 0, z, ry); this.add(g);
    g.add(at(rbox(2.5, 0.06, 0.8, mat(0xf4f1ea, 0.35), 0.02), 0, H, 0));
    g.add(at(rbox(2.52, 0.02, 0.82, gold, 0.006), 0, H - 0.035, 0));
    for (const sx of [-1.2, 1.2]) g.add(at(rbox(0.06, H, 0.74, dark, 0.01), sx, H / 2, 0));
    g.add(at(rbox(2.36, 0.5, 0.04, mat(0x6e1426, 0.5), 0.01), 0, 0.34, -0.3));
    const logo = this.print(1.0, 0.45, this.logoTex(), true); logo.rotation.y = Math.PI; logo.position.set(0, 0.34, -0.325); g.add(logo);
    const screenTex = this.monitor(g, -0.72, H + 0.03, -0.14, 0.42, 0.62, 0.35, 0.04), timelineTex = this.monitor(g, 0.72, H + 0.03, -0.14, -0.42, 0.62, 0.35, 0.04);
    g.add(at(rbox(0.46, 0.018, 0.14, dark, 0.006), 0, H + 0.04, 0.16));
    g.add(at(cyl(0.045, 0.04, 0.1, mat(0xf5f7f4, 0.4)), -0.5, H + 0.08, 0.2));
    this.roseMesh(g, 0.5, H + 0.2, 0.2); g.add(at(cyl(0.035, 0.03, 0.15, mat(0xffffff, 0.05, 0, { transparent: true, opacity: 0.5 }), 12), 0.5, H + 0.075, 0.2));
    const chair = this.chair(0x6e1426, 0xf4f1ea); chair.scale.set(1.15, 1.1, 1.15); chair.position.set(0, 0, 0.82); chair.rotation.y = Math.PI; g.add(chair);
    this.solid(x - 1.25, z - 0.4, x + 1.25, z + 0.4);
    const seat = new THREE.Vector3(x, 0, z - 0.82);
    this.stations.manager = { group: g, seat, faceY: 0, screenTex, timelineTex, chair, index: 0, desk: new THREE.Vector3(x, H, z), setPower() {}, inspect: seat };
    // the big pipeline screen, low on its stand so it never hides the rooms behind it
    const tvG = new THREE.Group(); at(tvG, x, 0, -6.5); this.add(tvG);
    for (const s of [-1, 1]) { tvG.add(at(rbox(0.08, 1.7, 0.08, mat(0x111113, 0.4, 0.3), 0.01), s * 1.35, 0.85, -0.02)); tvG.add(at(rbox(0.4, 0.04, 0.4, mat(0x111113, 0.4, 0.3), 0.01), s * 1.35, 0.02, 0)); this.solid(x + s * 1.35 - 0.22, -6.72, x + s * 1.35 + 0.22, -6.28); }
    tvG.add(at(rbox(2.66, 1.5, 0.06, mat(0x0b0b0c, 0.3, 0.4), 0.025), 0, 0.92 + 0.15, 0));
    this.tvTex = textTexture(() => {}, 1024, 576);
    tvG.add(at(new THREE.Mesh(new THREE.PlaneGeometry(2.56, 1.44), new THREE.MeshBasicMaterial({ map: this.tvTex, toneMapped: false })), 0, 1.07, 0.035));
    this.solid(x - 1.4, -6.6, x + 1.4, -6.4);
    // ON AIR sign on top of the screen
    const draw = on => textTexture((c, w, h) => { c.fillStyle = on ? BRAND.red : '#2a1210'; roundRect(c, 4, 4, w - 8, h - 8, 26); c.fill(); c.fillStyle = on ? '#fff' : '#85483f'; c.font = `104px ${DISPLAY}`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('ON AIR', w / 2, h / 2 + 8); }, 400, 160);
    const on = draw(true), off = draw(false); tvG.add(at(rbox(0.75, 0.3, 0.08, mat(0x0b0b0c, 0.4), 0.03), 0, 2.0, 0));
    const sign = this.print(0.68, 0.25, off, true); tvG.add(at(sign, 0, 2.0, 0.045));
    this.animated.push(() => { const t = this.onAir ? on : off; if (sign.material.map !== t) sign.material.map = t; });
    this.spots.push({ id: 'tv', x: x - 1.9, z: -5.9, face: Math.PI * 0.85, act: 'look', label: 'watching the pipeline screen' });
  }

  // the Manager's private office: a glass corner suite in white, gold and burgundy
  bossSuite() {
    const x0 = 5.3, z0 = 0.9, x1 = STUDIO.x1, z1 = STUDIO.z1, gold = mat(0xe0b04a, 0.25, 0.85), wine = mat(0x6e1426, 0.5);
    const fl = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0 - 0.1, z1 - z0 - 0.1), new THREE.MeshStandardMaterial({ map: textTexture((g, w, h) => { g.fillStyle = '#efe9df'; g.fillRect(0, 0, w, h); g.strokeStyle = '#d8cfc0'; g.lineWidth = 3; for (let x = 0; x <= w; x += 64) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); g.beginPath(); g.moveTo(0, x); g.lineTo(w, x); g.stroke(); } g.strokeStyle = '#e0b04a'; g.lineWidth = 2; for (let x = 32; x <= w; x += 64) { g.beginPath(); g.moveTo(x - 6, 32); g.lineTo(x + 6, 32); g.stroke(); } }, 512, 512), roughness: 0.3, metalness: 0.05 }));
    fl.rotation.x = -Math.PI / 2; fl.position.set((x0 + x1) / 2, 0.004, (z0 + z1) / 2); fl.receiveShadow = true; this.add(fl);
    // glass walls with gold frames, door on the studio side
    const glass = new THREE.MeshStandardMaterial({ color: 0xcfe8ff, roughness: 0.05, metalness: 0.2, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide });
    const pane = (ax, az, bx, bz) => { const alongX = Math.abs(bx - ax) > 0.01, len = alongX ? bx - ax : bz - az; const p = new THREE.Mesh(new THREE.PlaneGeometry(len, 1.0), glass); p.position.set((ax + bx) / 2, 0.55, (az + bz) / 2); if (!alongX) p.rotation.y = Math.PI / 2; this.add(p); this.add(at(rbox(alongX ? len : 0.05, 0.05, alongX ? 0.05 : len, gold, 0.01), (ax + bx) / 2, 1.07, (az + bz) / 2)); this.add(at(rbox(alongX ? len : 0.05, 0.05, alongX ? 0.05 : len, gold, 0.01), (ax + bx) / 2, 0.03, (az + bz) / 2)); if (alongX) this.solid(ax, az - 0.06, bx, az + 0.06); else this.solid(ax - 0.06, az, ax + 0.06, bz); };
    pane(x0, z0, x0, z1); pane(x0, z0, 6.2, z0); pane(7.4, z0, x1, z0);
    this.add(at(this.print(1.2, 0.26, this.sign('BOSS OFFICE', '#E8C873', { size: 0.5, bg: '#6e1426' }), true), 8.3, 0.7, z0 + 0.07));
    this.add(at(this.print(1.2, 0.26, this.sign('BOSS OFFICE', '#E8C873', { size: 0.5, bg: '#6e1426' }), true), x0 - 0.07, 0.7, 3.6, -Math.PI / 2));
    this.rug(this.group, 7.4, 3.0, 2.6, 1.9, 0x6e1426, false, 0xe0b04a);
    // white & gold executive desk, facing the studio
    const g = new THREE.Group(); at(g, 7.5, 0, 3.4, Math.PI); this.add(g); const H = 0.64;
    g.add(at(rbox(1.7, 0.07, 0.75, mat(0xfbf8f2, 0.3), 0.025), 0, H, 0)); g.add(at(rbox(1.72, 0.025, 0.77, gold, 0.008), 0, H - 0.045, 0));
    g.add(at(rbox(1.6, 0.55, 0.06, mat(0xfbf8f2, 0.35), 0.02), 0, 0.3, -0.32)); g.add(at(this.print(0.7, 0.3, this.logoTex()), 0, 0.33, -0.36)); g.children[g.children.length - 1].rotation.y = Math.PI;
    for (const s of [-1, 1]) g.add(at(rbox(0.08, H, 0.7, gold, 0.02), s * 0.8, H / 2, 0));
    this.roseMesh(g, -0.6, H + 0.22, -0.1); g.add(at(cyl(0.04, 0.03, 0.17, mat(0xffffff, 0.05, 0, { transparent: true, opacity: 0.5 }), 12), -0.6, H + 0.085, -0.1));
    g.add(at(rbox(0.32, 0.02, 0.22, mat(0x2a2b2f, 0.3, 0.4), 0.006), 0.2, H + 0.045, 0.0)); g.add(at(rbox(0.3, 0.2, 0.012, mat(0x2a2b2f, 0.3, 0.4), 0.006), 0.2, H + 0.15, -0.1));
    g.add(at(this.print(0.28, 0.17, textTexture((c, w, h) => { c.fillStyle = '#0b0b0c'; c.fillRect(0, 0, w, h); drawLogo(c, w / 2, h / 2, w * 0.7); }, 256, 160), true), 0.2, H + 0.15, -0.093));
    g.add(at(cyl(0.035, 0.03, 0.1, mat(0xf8f6f1, 0.5)), 0.55, H + 0.08, 0.1));
    this.solid(7.5 - 0.88, 3.4 - 0.4, 7.5 + 0.88, 3.4 + 0.4);
    // the throne: burgundy wingback chair behind the desk (between desk and window), facing the studio
    const th = new THREE.Group(); at(th, 7.5, 0, 2.55, 0); this.add(th);
    th.add(at(rbox(0.6, 0.12, 0.55, wine, 0.05), 0, 0.42, 0)); th.add(at(rbox(0.62, 0.95, 0.12, wine, 0.06), 0, 0.85, -0.24)); for (const s of [-1, 1]) th.add(at(rbox(0.1, 0.32, 0.5, wine, 0.04), s * 0.3, 0.56, 0));
    th.add(at(rbox(0.66, 0.06, 0.14, gold, 0.02), 0, 1.32, -0.24)); for (const s of [-1, 1]) for (const z of [-0.2, 0.2]) th.add(at(cyl(0.025, 0.02, 0.36, gold, 8), s * 0.25, 0.18, z));
    this.bossSeat = { id: 'manager:desk', room: 'manager', x: 7.5, z: 2.72, face: 0, act: 'type', label: 'in the boss office', seatY: 0.48, home: true };
    // couch for visitors (the Lover's favourite spot)
    const cs = new THREE.Group(); at(cs, 5.95, 0, 3.2, Math.PI / 2); this.add(cs); const cream = mat(0xf4efe6, 0.9);
    cs.add(at(rbox(1.3, 0.3, 0.62, cream, 0.08), 0, 0.22, 0)); cs.add(at(rbox(1.3, 0.5, 0.16, cream, 0.08), 0, 0.5, -0.25)); for (const s of [-1, 1]) cs.add(at(rbox(0.14, 0.42, 0.62, cream, 0.07), s * 0.63, 0.31, 0));
    cs.add(at(rbox(0.3, 0.28, 0.1, wine, 0.05), 0.4, 0.55, -0.12));
    this.solid(5.6, 2.5, 6.3, 3.9);
    const visit = [{ id: 'manager:couch', room: 'manager', x: 6.02, z: 2.95, face: Math.PI / 2, act: 'sit', seatY: 0.44, label: 'visiting the boss office' }];
    // trophies + coffee bar on the back side
    const shelf = new THREE.Group(); at(shelf, 8.95, 0, 4.15, -Math.PI / 2); this.add(shelf); shelf.add(at(rbox(1.1, 1.3, 0.35, mat(0xfbf8f2, 0.35), 0.02), 0, 0.65, 0));
    for (let i = 0; i < 3; i++) { const tr = new THREE.Group(); shelf.add(at(tr, -0.35 + i * 0.35, 1.3, 0)); tr.add(at(cyl(0.05, 0.06, 0.04, mat(0x222222, 0.5), 12), 0, 0.02, 0)); tr.add(at(cyl(0.014, 0.014, 0.1, gold, 8), 0, 0.09, 0)); tr.add(at(cyl(0.08, 0.04, 0.12, gold, 16), 0, 0.2, 0)); }
    this.solid(8.75, 3.6, 9.2, 4.7);
    this.spots.push(...visit);
    // lighting: three gold pendants over the desk and warm light strips along the glass
    const warm = glow(0xffdf9e);
    for (const px of [6.9, 7.5, 8.1]) {
      this.add(at(cyl(0.006, 0.006, 1.1, gold, 6), px, ROOM.h - 0.55, 3.4));
      this.add(at(cyl(0.04, 0.15, 0.2, gold, 20), px, ROOM.h - 1.2, 3.4));
      this.add(at(sphere(0.075, warm, 12), px, ROOM.h - 1.31, 3.4));
    }
    for (const [ax, az, w, d] of [[x0, (z0 + z1) / 2, 0.03, z1 - z0], [(x0 + 6.2) / 2, z0, 6.2 - x0, 0.03], [(7.4 + x1) / 2, z0, x1 - 7.4, 0.03]]) this.add(at(rbox(w, 0.03, d, warm, 0.005), ax, 1.11, az));
  }

  // a talk-show style set in the studio for the off-hours: sofa, dolly camera on a track, softbox, boom mic, director chairs
  filmSet() {
    const cx = -8.3, cz = 2.9, dark = mat(0x19191b, 0.45, 0.2), red = mat(0xc9140f, 0.5), metal = mat(0xa5a5aa, 0.3, 0.8);
    this.rug(this.group, cx + 0.6, cz, 2.4, 2.4, 0xcfc6b8, true);
    const fab = mat(0xf1ebe1, 0.95), fab2 = mat(0xfffaf2, 0.95), s = new THREE.Group(); at(s, cx - 0.2, 0, cz, Math.PI / 2); this.add(s);
    s.add(at(rbox(1.9, 0.32, 0.85, fab, 0.07), 0, 0.22, 0)); s.add(at(rbox(1.9, 0.5, 0.24, fab, 0.09), 0, 0.55, -0.32));
    for (const k of [-1, 1]) { s.add(at(rbox(0.2, 0.48, 0.85, fab, 0.08), k * 0.9, 0.33, 0)); s.add(at(rbox(0.78, 0.13, 0.62, fab2, 0.06), k * 0.4, 0.43, 0.07)); }
    const pillow = rbox(0.3, 0.28, 0.1, mat(0xc9140f, 0.9), 0.05); at(pillow, 0.66, 0.62, -0.14, -0.2); s.add(pillow);
    this.solid(cx - 0.7, cz - 1.05, cx + 0.25, cz + 1.05);
    this.spots.push({ id: 'setA', studio: true, x: cx - 0.13, z: cz - 0.4, face: Math.PI / 2, act: 'sit', seatY: 0.48, label: 'acting on the film set' });
    this.spots.push({ id: 'setB', studio: true, x: cx - 0.13, z: cz + 0.4, face: Math.PI / 2, act: 'sit', seatY: 0.48, label: 'acting on the film set' });
    this.softbox(this.group, cx + 1.4, cz - 1.7, 1.7, [cx - 0.1, 0.7, cz], 0.7, 0.7, 0xffe3b8);
    this.solid(cx + 1.2, cz - 1.9, cx + 1.6, cz - 1.5);
    // dolly camera gliding along its track
    const tx = cx + 2.35;
    for (const d of [-0.24, 0.24]) { const r = cyl(0.02, 0.02, 2.6, metal, 8); r.rotation.x = Math.PI / 2; r.position.set(tx + d, 0.045, cz); this.add(r); }
    for (let i = 0; i < 6; i++) this.add(at(rbox(0.62, 0.02, 0.07, dark), tx, 0.02, cz - 1.2 + i * 0.48));
    const d = new THREE.Group(); d.position.set(tx, 0, cz); this.add(d); d.userData.dynamic = true;
    d.add(at(rbox(0.66, 0.05, 0.6, dark, 0.015), 0, 0.13, 0));
    for (const a of [-1, 1]) for (const e of [-1, 1]) { const w = cyl(0.05, 0.05, 0.04, red, 14); w.rotation.z = Math.PI / 2; w.position.set(a * 0.24, 0.085, e * 0.22); d.add(w); }
    d.add(at(cyl(0.035, 0.06, 0.75, metal, 14), 0, 0.52, 0));
    const c = new THREE.Group(); c.position.y = 1.02; d.add(c);
    c.add(rbox(0.2, 0.24, 0.42, dark, 0.03));
    for (const [z, y] of [[-0.14, 0.24], [0.12, 0.26]]) for (const [r, w, mt] of [[0.13, 0.06, mat(0xe9e4da, 0.5)], [0.045, 0.07, red]]) { const m = cyl(r, r, w, mt); m.rotation.z = Math.PI / 2; m.position.set(0, y, z); c.add(m); }
    const lens = cyl(0.07, 0.06, 0.2, mat(0x0e0e10, 0.3, 0.4)); lens.rotation.x = Math.PI / 2; lens.position.z = 0.3; c.add(lens);
    const tally = sphere(0.022, new THREE.MeshBasicMaterial({ color: 0xff2a1a, toneMapped: false }), 10); tally.position.set(0.08, 0.14, -0.2); c.add(tally);
    this.animated.push((dt, t) => { d.position.z = cz + Math.sin(t * 0.25) * 0.85; c.lookAt(cx - 0.2, 0.8, cz); tally.visible = t % 1.2 < 0.8; });
    this.solid(tx - 0.36, cz - 1.3, tx + 0.36, cz + 1.3);
    // boom mic
    const b = new THREE.Group(); at(b, cx + 1.1, 0, cz + 1.75); this.add(b); this.stand(b, 1.9);
    const from = new THREE.Vector3(0.0, 1.85, 0.0), to = new THREE.Vector3(-1.0, 2.0, -1.4);
    const pole = cyl(0.012, 0.012, from.distanceTo(to), mat(0x8b8b90, 0.4, 0.6), 8); pole.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), to.clone().sub(from).normalize()); pole.position.copy(from).lerp(to, 0.5); b.add(pole);
    const mic = shade(new THREE.Mesh(new THREE.CapsuleGeometry(0.07, 0.22, 6, 14), mat(0x8d8d92, 1))); mic.rotation.x = Math.PI / 2; mic.position.copy(to); mic.position.y -= 0.1; b.add(mic);
    this.solid(cx + 0.9, cz + 1.55, cx + 1.3, cz + 1.95);
    this.directorChair(cx + 3.5, cz - 0.6, 'BOSS', 'manager'); this.directorChair(cx + 3.5, cz + 0.6, 'CREW');
  }

  directorChairMesh(g, name, red = false) {
    const wood = mat(0xc79a68, 0.6), cloth = mat(red ? 0xc9140f : 0x151517, 0.9);
    for (const dz of [-0.17, 0.17]) for (const s of [-1, 1]) { const l = rbox(0.03, 0.62, 0.03, wood, 0.008); l.position.set(0, 0.22, dz); l.rotation.z = s * 0.85; g.add(l); }
    g.add(at(rbox(0.46, 0.03, 0.38, cloth, 0.01), 0, 0.43, 0));
    for (const s of [-1, 1]) { g.add(at(rbox(0.05, 0.03, 0.42, wood, 0.01), s * 0.25, 0.62, 0)); g.add(at(rbox(0.03, 0.52, 0.03, wood, 0.008), s * 0.25, 0.68, -0.18)); g.add(at(rbox(0.03, 0.2, 0.03, wood, 0.008), s * 0.25, 0.52, 0.17)); }
    g.add(at(rbox(0.5, 0.24, 0.025, cloth, 0.01), 0, 0.82, -0.19));
    const write = text => (c, w, h) => { c.clearRect(0, 0, w, h); c.fillStyle = '#fff'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.font = `96px ${DISPLAY}`; c.fillText(text, w / 2, h / 2 + 6, w - 10); };
    const label = textTexture(write(name), 320, 140);
    g.add(at(this.print(0.46, 0.2, label), 0, 0.82, -0.204, Math.PI));
    return { label, write };
  }
  directorChair(x, z, name, only) {
    const g = new THREE.Group(); at(g, x, 0, z, -Math.PI / 2); this.add(g);
    const { label, write } = this.directorChairMesh(g, name, !!only);
    if (only) this.nameChair = text => { write(text.toUpperCase())(label.userData.ctx, 320, 140); label.needsUpdate = true; };
    this.solid(x - 0.22, z - 0.25, x + 0.22, z + 0.25);
    this.spots.push({ id: 'dir' + name, only, studio: true, x: x - 0.03, z, face: -Math.PI / 2, act: 'sit', seatY: 0.46, label: only ? 'directing the shoot' : 'watching the take' });
  }

  // craft services: espresso, popcorn, beanbags around a film-reel table
  craftCorner() {
    const x = 8.2, z = -5.9, dark = mat(0x19191b, 0.5, 0.15), red = mat(0xc9140f, 0.4);
    this.add(at(rbox(1.6, 0.72, 0.56, dark, 0.03), x, 0.38, z)); this.add(at(rbox(1.68, 0.05, 0.62, mat(0xf1eee8, 0.4), 0.015), x, 0.76, z));
    const sign = textTexture((g, w, h) => { g.fillStyle = '#fff'; g.font = `100px ${DISPLAY}`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('CRAFT SERVICES', w / 2, h / 2 + 6); }, 720, 166);
    this.add(at(this.print(1.2, 0.28, sign), x, 0.4, z + 0.285));
    this.add(at(rbox(0.36, 0.34, 0.32, red, 0.04), x - 0.45, 0.96, z)); this.add(at(rbox(0.28, 0.12, 0.04, dark, 0.01), x - 0.45, 0.96, z + 0.16)); this.add(at(cyl(0.035, 0.03, 0.07, mat(0xffffff, 0.3)), x - 0.45, 0.82, z + 0.22));
    const p = new THREE.Group(); at(p, x + 0.4, 0.785, z); this.add(p);
    p.add(at(rbox(0.46, 0.12, 0.4, red, 0.015), 0, 0.06, 0)); p.add(at(rbox(0.5, 0.1, 0.44, red, 0.02), 0, 0.62, 0));
    for (const a of [-1, 1]) for (const b of [-1, 1]) p.add(at(rbox(0.025, 0.46, 0.025, mat(0xf5f7f4, 0.4)), a * 0.21, 0.34, b * 0.18));
    const n = 90, corn = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.032, 1), mat(0xffedb8, 0.9, 0, { emissive: 0x6b4a10, emissiveIntensity: 0.35 }), n), m4 = new THREE.Matrix4();
    const pos = Array.from({ length: n }, (_, i) => { const a = i * 2.4, r = Math.sqrt((i % 30) / 30) * 0.17; return [Math.cos(a) * r, 0.14 + ((i / 30) | 0) * 0.045 + (0.17 - r) * 0.4, Math.sin(a) * r * 0.85]; });
    pos.forEach((q, i) => corn.setMatrixAt(i, m4.makeTranslation(...q))); p.add(corn); corn.userData.dynamic = true;
    this.animated.push((dt, t) => { for (let i = 79; i < n; i++) { const [a, b, c] = pos[i]; corn.setMatrixAt(i, m4.makeTranslation(a, b + Math.max(0, Math.sin(t * 3 + i * 1.9)) * 0.2, c)); } corn.instanceMatrix.needsUpdate = true; });
    this.solid(x - 0.85, z - 0.32, x + 0.85, z + 0.32);
    this.spots.push({ id: 'coffee', x: x - 0.45, z: z + 0.72, face: Math.PI, act: 'drink', label: 'making coffee', coffee: true });
    this.spots.push({ id: 'popcorn', x: x + 0.4, z: z + 0.72, face: Math.PI, act: 'drink', label: 'sneaking popcorn' });
    this.rug(this.group, 7.3, -2.6, 3.2, 2.2, 0x2b2b2e, false, 0xb3141c);
    const bag = (bx, bz, color, face, id) => { this.beanbag(this.group, bx, bz, color, face); this.solid(bx - 0.36, bz - 0.36, bx + 0.36, bz + 0.36); this.spots.push({ id, x: bx + Math.sin(face) * 0.1, z: bz + Math.cos(face) * 0.1, face, act: 'sit', seatY: 0.5, label: 'taking a break on the beanbag' }); };
    bag(6.2, -2.6, 0xc9140f, Math.PI / 2, 'bagA'); bag(8.4, -2.4, 0xf1ebe1, -Math.PI / 2 + 0.3, 'bagB'); bag(7.3, -1.35, 0x2b2b2e, Math.PI, 'bagC');
    const reel = new THREE.Group(); at(reel, 7.3, 0, -2.5); this.add(reel);
    reel.add(at(cyl(0.12, 0.16, 0.3, dark), 0, 0.15, 0)); reel.add(at(cyl(0.4, 0.4, 0.05, mat(0xb9b9bd, 0.35, 0.6), 40), 0, 0.32, 0));
    for (let i = 0; i < 5; i++) { const a = i * 1.2566; reel.add(at(cyl(0.09, 0.09, 0.006, dark, 20), Math.cos(a) * 0.24, 0.348, Math.sin(a) * 0.24)); }
    this.solid(6.9, -2.9, 7.7, -2.1);
    // a little dance floor in the middle of the studio: the Lover's stage
    const df = new THREE.Group(); at(df, 1.6, 0, 2.2); this.add(df); const tiles = [];
    for (let i = 0; i < 4; i++) for (let k = 0; k < 4; k++) { const m = new THREE.MeshBasicMaterial({ color: 0x222222, toneMapped: false }); const t = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.02, 0.46), m); t.position.set(-0.72 + i * 0.48, 0.011, -0.72 + k * 0.48); t.receiveShadow = true; df.add(t); tiles.push(m); t.userData.dynamic = true; }
    const pal = [0xff4d7e, 0x35e0ff, 0xffb020, 0x9b6bff, 0x9bff3a];
    let dT = 0; this.danceParty = 0;
    this.animated.push((dt, t) => { if ((dT -= dt) > 0) return; dT = 0.45; tiles.forEach((m, i) => { const on = this.danceParty > 0 ? Math.random() < 0.6 : (i + Math.floor(t * 1.2)) % 5 === 0; m.color.setHex(on ? pal[(i + Math.floor(t * 2)) % 5] : 0x1c1c1e).multiplyScalar(on ? (this.danceParty > 0 ? 0.9 : 0.35) : 1); }); this.danceParty = Math.max(0, this.danceParty - 0.45); });
    // a mirror ball above it
    const ball = new THREE.Mesh(new THREE.IcosahedronGeometry(0.22, 2), new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.05, metalness: 1, flatShading: true, envMapIntensity: 2.5 })); ball.position.set(1.6, 2.7, 2.2); this.add(ball); ball.userData.dynamic = true;
    this.add(at(cyl(0.005, 0.005, 0.6, mat(0x222222, 0.5), 6), 1.6, 3.1, 2.2));
    this.animated.push(dt => (ball.rotation.y += dt * 0.6));
    this.danceFloor = { x: 1.6, z: 2.2 };
    this.spots.push({ id: 'dance', studio: true, x: 1.6, z: 2.2, face: 0.6, act: 'dance', label: 'dancing on the studio floor' });
  }

  floorGraphics() {
    const logo = this.print(2.7, 1.22, this.logoTex());
    logo.rotation.set(-Math.PI / 2, 0, Math.PI / 4); logo.position.set(-3.0, 0.006, 2.4); logo.receiveShadow = true; logo.material.opacity = 0.85; this.add(logo);
    const cable = pts => { const c = new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0.014, z))); const m = new THREE.Mesh(new THREE.TubeGeometry(c, 50, 0.013, 6), mat(0x111113, 0.7)); m.receiveShadow = true; this.add(m); };
    cable([[-6.9, 1.2], [-6.3, 1.0], [-6.0, 1.8], [-5.95, 2.6]]); cable([[4.3, -6.45], [4.7, -5.8], [4.3, -5.2], [4.25, -4.6]]);
  }

  // ---------------------------------------------------------------- lights
  buildLights() {
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x4a4040, 1); this.scene.add(this.hemi);
    this.sun = new THREE.DirectionalLight(0xfff3e4, 2);
    this.sun.position.set(3, 16, 6); this.sun.target.position.set(-1.9, 0, -2.8); this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    const c = this.sun.shadow.camera; c.left = -14; c.right = 14; c.top = 12; c.bottom = -12; c.near = 1; c.far = 45;
    this.sun.shadow.bias = -0.0004; this.sun.shadow.normalBias = 0.03; this.sun.shadow.radius = 3;
    this.scene.add(this.sun, this.sun.target);
    const spot = (color, p, t) => { const s = new THREE.SpotLight(color, 1, 9, 0.75, 0.7, 1.2); s.position.set(...p); s.target.position.set(...t); this.scene.add(s, s.target); return s; };
    this.setLights = [spot(0xffd9a0, [-5.5, 3.4, 4.5], [-8.3, 0.5, 2.9]), spot(0xff5a44, [3.0, 3.6, -2.0], [3.0, 0.4, -5.0]), spot(0xff8fb0, [1.6, 3.4, 2.2], [1.6, 0, 2.2]), spot(0xffcf87, [7.3, 3.6, 3.0], [7.3, 0, 3.0])];
    this.setNight(false);
  }

  setNight(night) {
    this.night = night;
    this.scene.environmentIntensity = this.dayEnvironmentIntensity * (night ? 0.2 : 1);
    this.hemi.intensity = night ? 0.16 : 1.25;
    this.sun.intensity = night ? 0.14 : 2.0; this.sun.color.set(night ? 0x8290c5 : 0xfff3e4);
    this.setLights.forEach((s, i) => (s.intensity = (night ? [30, 26, 22, 34] : [10, 6, 4, 9])[i]));
  }

  // hide whichever full-height wall is between the camera and the room
  cutaway(camera) { for (const w of this.walls) w.g.visible = !w.hideWhen(camera.position); }

  flash() { if (!matchMedia('(prefers-reduced-motion: reduce)').matches) this.flashT = 1; }

  update(dt, t) {
    this.flashT = Math.max(0, this.flashT - dt * 3.5);
    this.softMats.forEach(s => s.m.color.copy(s.c).multiplyScalar(1 + this.flashT));
    this.animated.forEach(f => f(dt, t));
  }
}

let _halo = null;
function haloTex() {
  if (_halo) return _halo;
  _halo = textTexture((g, w, h) => { const gr = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2); gr.addColorStop(0, 'rgba(255,255,255,0.9)'); gr.addColorStop(0.5, 'rgba(255,255,255,0.3)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, w, h); }, 128, 128);
  return _halo;
}
