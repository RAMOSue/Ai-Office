// Grid A* so the team walks around furniture instead of through it.
export class Nav {
  constructor(bounds, obstacles, cell = 0.2, pad = 0.2) {
    this.b = bounds; this.cell = cell;
    this.w = Math.ceil((bounds.x1 - bounds.x0) / cell);
    this.h = Math.ceil((bounds.z1 - bounds.z0) / cell);
    this.blocked = new Uint8Array(this.w * this.h);
    for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) {
      const x = bounds.x0 + (i + 0.5) * cell, z = bounds.z0 + (j + 0.5) * cell;
      for (const [a, b, c, d] of obstacles) {
        if (x > a - pad && x < c + pad && z > b - pad && z < d + pad) { this.blocked[j * this.w + i] = 1; break; }
      }
    }
  }
  toCell(x, z) {
    return [Math.min(this.w - 1, Math.max(0, Math.floor((x - this.b.x0) / this.cell))),
            Math.min(this.h - 1, Math.max(0, Math.floor((z - this.b.z0) / this.cell)))];
  }
  center(i, j) { return { x: this.b.x0 + (i + 0.5) * this.cell, z: this.b.z0 + (j + 0.5) * this.cell }; }
  free(i, j) { return i >= 0 && j >= 0 && i < this.w && j < this.h && !this.blocked[j * this.w + i]; }
  nearestFree(i, j) {
    if (this.free(i, j)) return [i, j];
    for (let r = 1; r < 30; r++) for (let dj = -r; dj <= r; dj++) for (let di = -r; di <= r; di++) {
      if (Math.max(Math.abs(di), Math.abs(dj)) === r && this.free(i + di, j + dj)) return [i + di, j + dj];
    }
    return [i, j];
  }
  isFreePoint(x, z) { const [i, j] = this.toCell(x, z); return this.free(i, j); }
  los(a, b) { // line of sight between two points on the grid
    const d = Math.hypot(b.x - a.x, b.z - a.z), n = Math.ceil(d / (this.cell * 0.5));
    for (let k = 1; k < n; k++) {
      const [i, j] = this.toCell(a.x + (b.x - a.x) * k / n, a.z + (b.z - a.z) * k / n);
      if (!this.free(i, j)) return false;
    }
    return true;
  }
  // returns a list of {x,z} waypoints ending exactly at the target
  path(from, to) {
    const [si, sj] = this.nearestFree(...this.toCell(from.x, from.z));
    const [ti, tj] = this.nearestFree(...this.toCell(to.x, to.z));
    const W = this.w, start = sj * W + si, goal = tj * W + ti;
    const g = new Float32Array(this.w * this.h).fill(Infinity), came = new Int32Array(this.w * this.h).fill(-1);
    const open = [start]; g[start] = 0;
    const f = new Map([[start, 0]]);
    const hfn = (i, j) => { const dx = Math.abs(i - ti), dy = Math.abs(j - tj); return dx + dy + (Math.SQRT2 - 2) * Math.min(dx, dy); };
    const closed = new Uint8Array(this.w * this.h);
    let found = false, guard = 0;
    while (open.length && guard++ < 20000) {
      let bi = 0; for (let k = 1; k < open.length; k++) if (f.get(open[k]) < f.get(open[bi])) bi = k;
      const cur = open.splice(bi, 1)[0];
      if (cur === goal) { found = true; break; }
      closed[cur] = 1;
      const ci = cur % W, cj = (cur / W) | 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        if (!di && !dj) continue;
        const ni = ci + di, nj = cj + dj;
        if (!this.free(ni, nj)) continue;
        if (di && dj && (!this.free(ci + di, cj) || !this.free(ci, cj + dj))) continue; // no corner cutting
        const n = nj * W + ni; if (closed[n]) continue;
        const ng = g[cur] + (di && dj ? Math.SQRT2 : 1);
        if (ng < g[n]) { g[n] = ng; came[n] = cur; f.set(n, ng + hfn(ni, nj)); if (!open.includes(n)) open.push(n); }
      }
    }
    if (!found) return [{ x: to.x, z: to.z }];
    const cells = []; for (let c = goal; c !== -1; c = came[c]) cells.push(this.center(c % W, (c / W) | 0));
    cells.reverse();
    // string pulling
    const pts = [{ x: from.x, z: from.z }, ...cells.slice(1)];
    const out = [];
    let anchor = pts[0], k = 1;
    while (k < pts.length) {
      let far = k;
      while (far + 1 < pts.length && this.los(anchor, pts[far + 1])) far++;
      out.push(pts[far]); anchor = pts[far]; k = far + 1;
    }
    out.push({ x: to.x, z: to.z });
    return out;
  }
}
