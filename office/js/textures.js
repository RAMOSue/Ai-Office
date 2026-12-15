// Procedural canvas textures, so the office needs no image files.
import * as THREE from 'three';

function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return [c, c.getContext('2d')];
}

function rand(seed) { // small deterministic PRNG so the office looks the same every load
  let s = seed >>> 0;
  return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
}

export function concreteFloor(renderer) {
  const [c, g] = canvas(1024, 1024);
  const r = rand(7);
  g.fillStyle = '#56555a'; g.fillRect(0, 0, 1024, 1024);
  for (let i = 0; i < 260; i++) { // soft cloudy stains
    const x = r() * 1024, y = r() * 1024, rad = 40 + r() * 150, grd = g.createRadialGradient(x, y, 0, x, y, rad);
    const v = r() < 0.5 ? '0,0,0' : '255,255,255';
    grd.addColorStop(0, `rgba(${v},0.035)`); grd.addColorStop(1, `rgba(${v},0)`);
    g.fillStyle = grd; g.fillRect(x - rad, y - rad, rad * 2, rad * 2);
  }
  g.fillStyle = 'rgba(0,0,0,0.3)'; g.fillRect(0, 0, 1024, 3); g.fillRect(0, 0, 3, 1024); // slab joints
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(4, 3.14);
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return t;
}

export function textTexture(draw, w = 512, h = 256) {
  const [c, g] = canvas(w, h);
  draw(g, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.userData.ctx = g; t.userData.canvas = c;
  return t;
}

export function roundRect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}

export function heartSprite() {
  const [c, g] = canvas(64, 64);
  g.fillStyle = '#EC3927';
  g.beginPath(); g.moveTo(32, 54);
  g.bezierCurveTo(4, 36, 6, 10, 22, 10); g.bezierCurveTo(28, 10, 32, 15, 32, 19);
  g.bezierCurveTo(32, 15, 36, 10, 42, 10); g.bezierCurveTo(58, 10, 60, 36, 32, 54); g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function starSprite() {
  const [c, g] = canvas(64, 64);
  g.fillStyle = '#FFF3DC'; g.beginPath();
  for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 - Math.PI / 2, r = i % 2 ? 11 : 28; g.lineTo(32 + Math.cos(a) * r, 32 + Math.sin(a) * r); }
  g.fill();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
