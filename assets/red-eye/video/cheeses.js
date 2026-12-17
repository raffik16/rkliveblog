/* Queso: every cheese in the song, drawn in code, and what to know about each one.

   Every illustration is a small 3D model (a wheel with a wedge cut out, a wedge, a block, a ball, a disc)
   seen through one camera and lit by one light, outlined in ink and finished as a sticker, so all 35 match.
   art(key) returns an SVG string, 400 x 400. The facts were checked against the sources in README.md.

   Works in the browser (window.CHEESE) and in Node (module.exports). */
(function (root) {
  'use strict';
  const INK = '#1b0d2a', D = Math.PI / 180, TAU = 2 * Math.PI;

  // ------------------------------------------------------------------ colour
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const hx = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
  const toHex = a => '#' + a.map(v => clamp(Math.round(v), 0, 255).toString(16).padStart(2, '0')).join('');
  const mix = (a, b, t) => { const A = hx(a), B = hx(b); return toHex(A.map((v, i) => v + (B[i] - v) * t)); };
  // lighter toward a warm white, darker toward the ink (a purple shadow, as in the identity)
  const tone = (c, k) => k >= 1 ? mix(c, '#fffaf0', clamp((k - 1) * 1.8, 0, 1)) : mix(c, INK, clamp((1 - k) * 1.05, 0, 1));

  function rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
  const mul3 = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
  const len3 = a => Math.hypot(a[0], a[1], a[2]);
  const unit3 = a => mul3(a, 1 / (len3(a) || 1));
  const angIn = (a, lo, hi) => { const t = ((a - lo) % TAU + TAU) % TAU; return t > 1e-9 && t < hi - lo - 1e-9; };

  // ------------------------------------------------------------------ the camera, the light, the sticker
  class Scene {
    constructor(key, o = {}) {
      this.key = key.replace(/[^a-z0-9]/g, ''); this.n = 0;
      this.yaw = (o.yaw ?? -30) * D; this.tilt = (o.tilt ?? 26) * D; this.k = o.scale ?? 1;
      this.cx = o.cx ?? 200; this.cy = o.cy ?? 262;
      this.defs = []; this.body = []; this.under = [];
    }
    uid(p) { return `${this.key}${p}${this.n++}`; }
    rot([x, y, z]) { const c = Math.cos(this.yaw), s = Math.sin(this.yaw); return [x * c - y * s, x * s + y * c, z]; }
    P(p) { const [x1, y1, z] = this.rot(p); return [this.cx + this.k * x1, this.cy - this.k * (z * Math.cos(this.tilt) + y1 * Math.sin(this.tilt))]; }
    faces(n) { const [, y1, z] = this.rot(n); return -y1 * Math.cos(this.tilt) + z * Math.sin(this.tilt); }
    bright(n) {                                       // one light: up, left and toward us
      const [x1, y1, z] = this.rot(unit3(n)), L = unit3([-0.55, -0.45, 0.7]);
      return 0.8 + 0.3 * (x1 * L[0] + y1 * L[1] + z * L[2]);
    }
    path(pts, close = true) { return 'M' + pts.map(p => p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('L') + (close ? 'Z' : ''); }
    face(pts3, color, attrs = '') { const d = this.path(pts3.map(p => this.P(p))); this.body.push(`<path d="${d}" fill="${color}" ${attrs}/>`); return d; }
    clipped(d, inner) {
      if (!inner.length) return;
      const id = this.uid('c');
      this.defs.push(`<clipPath id="${id}"><path d="${d}"/></clipPath>`);
      this.body.push(`<g clip-path="url(#${id})" stroke="none">${inner.join('')}</g>`);
    }
    shadow(r, at = [0, 0, 0], sx = 1.12, sy = 1.0) {
      const pts = [];
      for (let i = 0; i < 48; i++) { const a = i / 48 * TAU; pts.push(this.P([at[0] + r * sx * Math.cos(a), at[1] + r * sy * Math.sin(a) + r * 0.1, 0])); }
      this.under.push(`<path d="${this.path(pts)}" fill="${INK}" opacity="0.28" filter="url(#${this.key}blur)"/>`);
    }
    raw(s) { this.body.push(s); }
    svg() {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="400" height="400"><defs>` +
        `<filter id="${this.key}blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8"/></filter>` +
        `<filter id="${this.key}stk" x="-25%" y="-25%" width="150%" height="150%"><feMorphology in="SourceAlpha" operator="dilate" radius="10" result="o"/>` +
        `<feFlood flood-color="#fffdf5"/><feComposite in2="o" operator="in" result="w"/><feMerge><feMergeNode in="w"/><feMergeNode in="SourceGraphic"/></feMerge></filter>` +
        this.defs.join('') + `</defs>${this.under.join('')}<g filter="url(#${this.key}stk)"><g stroke="${INK}" stroke-width="5.5" stroke-linejoin="round" stroke-linecap="round">` +
        this.body.join('') + `</g></g></svg>`;
    }

    // a plane in 3D: origin O, edge vectors U (across) and V (up); f(u, v) for u, v in 0..1
    plane(O, U, V) {
      const f = (u, v) => add3(add3(O, mul3(U, u)), mul3(V, v));
      f.U = U; f.V = V; f.u = unit3(U); f.v = unit3(V); f.w = len3(U); f.h = len3(V);
      return f;
    }
    // a circle lying in a plane, centre (u, v), radius in world units
    disc(pl, u, v, r, n = 18) {
      const c = pl(u, v), pts = [];
      for (let i = 0; i < n; i++) { const a = i / n * TAU; pts.push(this.P(add3(c, add3(mul3(pl.u, r * Math.cos(a)), mul3(pl.v, r * Math.sin(a)))))); }
      return this.path(pts);
    }

    // ------------------------------------------------------------------ the shapes
    /* A wheel (a cylinder), optionally with a wedge cut out (notch: [from, to] degrees). rind: side colour;
       top: top colour; paste: inside colour; bulge: how far the sides swell; t: rind thickness;
       inside(face): features on the cut faces; sideTex(side): marks on the rind; topTex(top): marks on top */
    wheel(o) {
      const r = o.r, h = o.h, at = o.at || [0, 0, 0], bulge = o.bulge || 0, t = o.t ?? 6;
      const notch = o.notch ? [o.notch[0] * D, o.notch[1] * D] : null;
      const pt = (a, z, rr = r) => [at[0] + rr * Math.cos(a), at[1] + rr * Math.sin(a), at[2] + z];
      const inN = a => notch && angIn(a, notch[0], notch[1]);
      const N = 144, list = [];
      for (let i = 0; i < N; i++) list.push(i / N * TAU);
      if (notch) list.push(notch[0], notch[1]);
      list.sort((a, b) => a - b);
      const vis = a => this.faces([Math.cos(a), Math.sin(a), 0]) > -1e-9 && !inN(a);
      // runs of visible side, wrapping round
      let runs = [], cur = null;
      for (const a of list) { if (vis(a)) { if (!cur) runs.push(cur = []); cur.push(a); } else cur = null; }
      if (runs.length > 1 && vis(list[0]) && vis(list[list.length - 1])) { const last = runs.pop(); runs[0] = last.map(a => a - TAU).concat(runs[0]); }
      this.shadow(r + bulge, at);
      for (const run of runs) {
        if (run.length < 2) continue;
        const prof = a => [...Array(11)].map((_, j) => { const z = h * j / 10; return this.P(pt(a, z, r + bulge * Math.sin(Math.PI * z / h))); });
        const top = run.map(a => this.P(pt(a, h))), bot = run.slice().reverse().map(a => this.P(pt(a, 0)));
        const pts = [...top, ...prof(run[run.length - 1]).reverse().slice(1, -1), ...bot, ...prof(run[0]).slice(1, -1)];
        const xs = pts.map(p => p[0]), x0 = Math.min(...xs), x1 = Math.max(...xs), gid = this.uid('g');
        const stops = run.filter((_, j) => j % 4 === 0 || j === run.length - 1).map(a => {
          const x = this.P(pt(a, h * 0.5, r + bulge))[0];
          return `<stop offset="${clamp((x - x0) / (x1 - x0 || 1), 0, 1).toFixed(3)}" stop-color="${tone(o.rind, this.bright([Math.cos(a), Math.sin(a), 0.15]))}"/>`;
        }).sort((p, q) => parseFloat(p.split('"')[1]) - parseFloat(q.split('"')[1]));
        this.defs.push(`<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x0.toFixed(1)}" y1="0" x2="${x1.toFixed(1)}" y2="0">${stops.join('')}</linearGradient>`);
        const d = this.path(pts);
        this.body.push(`<path d="${d}" fill="url(#${gid})"/>`);
        if (o.sideTex) this.clipped(d, o.sideTex.call(this, { run, pt, r, h, bulge }));
      }
      if (notch && o.floor !== false) {
        const floor = [pt(0, 0, 0)];
        for (let i = 0; i <= 24; i++) floor.push(pt(notch[0] + (notch[1] - notch[0]) * i / 24, 0));
        this.face(floor, mix('#fffdf5', INK, 0.3), 'stroke-width="3"');
      }
      if (notch) {
        for (const [a, n] of [[notch[0], [-Math.sin(notch[0]), Math.cos(notch[0]), 0]], [notch[1], [Math.sin(notch[1]), -Math.cos(notch[1]), 0]]]) {
          if (this.faces(n) <= 0.02) continue;
          const b = this.bright(n);
          const d = this.face([pt(a, 0, 0), pt(a, 0), pt(a, h), pt(a, h, 0)], tone(o.paste, b));
          const pl = this.plane(pt(a, 0, 0), [r * Math.cos(a), r * Math.sin(a), 0], [0, 0, h]);
          const inner = o.inside ? o.inside.call(this, pl, b) : [];
          // the rind, seen in section: along the outside and over the top
          inner.push(`<path d="${this.path([pt(a, 0, r - t), pt(a, 0), pt(a, h), pt(a, h, 0), pt(a, h - t * 0.8, 0), pt(a, h - t * 0.8, r - t)].map(p => this.P(p)))}" fill="${tone(o.cut || o.rind, b * 0.98)}"/>`);
          this.clipped(d, inner);
          this.body.push(`<path d="${d}" fill="none"/>`);
        }
      }
      const tops = [];
      if (notch) { tops.push(pt(0, h, 0)); for (let i = 0; i <= 96; i++) tops.push(pt(notch[1] + (notch[0] + TAU - notch[1]) * i / 96, h)); }
      else for (let i = 0; i < 96; i++) tops.push(pt(i / 96 * TAU, h));
      const td = this.face(tops, tone(o.top || o.rind, this.bright([0, 0, 1])));
      if (o.topTex) { this.clipped(td, o.topTex.call(this, { pt, r, h, notch })); this.body.push(`<path d="${td}" fill="none"/>`); }
      return { pt, r, h };
    }

    /* A wedge: the slice of a wheel between two angles (degrees), the point at `at` */
    wedge(o) {
      const r = o.r, h = o.h, at = o.at || [0, 0, 0], a0 = o.a0 * D, a1 = o.a1 * D, t = o.t ?? 6;
      const pt = (a, z, rr = r) => [at[0] + rr * Math.cos(a), at[1] + rr * Math.sin(a), at[2] + z];
      const ma = (a0 + a1) / 2;
      this.shadow(r * 0.62, [at[0] + r * 0.5 * Math.cos(ma), at[1] + r * 0.5 * Math.sin(ma), 0], 1.1, 0.8);
      const fs = [];
      // the rind (the arc)
      const run = [];
      for (let i = 0; i <= 40; i++) { const a = a0 + (a1 - a0) * i / 40; if (this.faces([Math.cos(a), Math.sin(a), 0]) > 0) run.push(a); }
      if (run.length > 1) {
        const pts = [...run.map(a => this.P(pt(a, h))), ...run.slice().reverse().map(a => this.P(pt(a, 0)))];
        const xs = pts.map(p => p[0]), x0 = Math.min(...xs), x1 = Math.max(...xs), gid = this.uid('g');
        const stops = run.filter((_, j) => j % 4 === 0 || j === run.length - 1).map(a => {
          const x = this.P(pt(a, h * 0.5))[0];
          return [clamp((x - x0) / (x1 - x0 || 1), 0, 1), tone(o.rind, this.bright([Math.cos(a), Math.sin(a), 0.15]))];
        }).sort((p, q) => p[0] - q[0]).map(([f, c]) => `<stop offset="${f.toFixed(3)}" stop-color="${c}"/>`);
        this.defs.push(`<linearGradient id="${gid}" gradientUnits="userSpaceOnUse" x1="${x0.toFixed(1)}" y1="0" x2="${x1.toFixed(1)}" y2="0">${stops.join('')}</linearGradient>`);
        const d = this.path(pts);
        fs.push(() => { this.body.push(`<path d="${d}" fill="url(#${gid})"/>`); if (o.sideTex) this.clipped(d, o.sideTex.call(this, { run, pt, r, h })); });
      }
      for (const [a, n] of [[a0, [Math.sin(a0), -Math.cos(a0), 0]], [a1, [-Math.sin(a1), Math.cos(a1), 0]]]) {
        if (this.faces(n) <= 0.02) continue;
        fs.push(() => {
          const b = this.bright(n);
          const d = this.face([pt(a, 0, 0), pt(a, 0), pt(a, h), pt(a, h, 0)], tone(o.paste, b));
          const pl = this.plane(pt(a, 0, 0), [r * Math.cos(a), r * Math.sin(a), 0], [0, 0, h]);
          const inner = o.inside ? o.inside.call(this, pl, b) : [];
          if (t) inner.push(`<path d="${this.path([pt(a, 0, r - t), pt(a, 0), pt(a, h), pt(a, h, r - t)].map(p => this.P(p)))}" fill="${tone(o.cut || o.rind, b * 0.98)}"/>`);
          if (o.topRind) inner.push(`<path d="${this.path([pt(a, h - o.topRind, 0), pt(a, h - o.topRind), pt(a, h), pt(a, h, 0)].map(p => this.P(p)))}" fill="${tone(o.top || o.rind, b * 0.98)}"/>`);
          this.clipped(d, inner);
          this.body.push(`<path d="${d}" fill="none"/>`);
        });
      }
      fs.forEach(f => f());
      const tops = [pt(0, h, 0)];
      for (let i = 0; i <= 40; i++) tops.push(pt(a0 + (a1 - a0) * i / 40, h));
      const td = this.face(tops, tone(o.top || o.paste, this.bright([0, 0, 1])));
      if (o.topTex) { this.clipped(td, o.topTex.call(this, { pt, r, h })); this.body.push(`<path d="${td}" fill="none"/>`); }
      return { pt };
    }

    /* A block: w across, d deep, h tall, centred on `at` at the floor, turned `turn` degrees */
    block(o) {
      const { w, d, h } = o, at = o.at || [0, 0, 0], tr = (o.turn || 0) * D;
      const R = ([x, y, z]) => [at[0] + x * Math.cos(tr) - y * Math.sin(tr), at[1] + x * Math.sin(tr) + y * Math.cos(tr), at[2] + z];
      const Rn = ([x, y, z]) => [x * Math.cos(tr) - y * Math.sin(tr), x * Math.sin(tr) + y * Math.cos(tr), z];
      const c = (sx, sy, sz) => R([sx * w / 2, sy * d / 2, sz * h]);
      if (!o.noShadow) this.shadow(Math.max(w, d) * 0.55, at, 1.0, 0.85);
      const faces = [
        { n: [0, -1, 0], q: [c(-1, -1, 0), c(1, -1, 0), c(1, -1, 1), c(-1, -1, 1)], key: 'front' },
        { n: [1, 0, 0], q: [c(1, -1, 0), c(1, 1, 0), c(1, 1, 1), c(1, -1, 1)], key: 'right' },
        { n: [-1, 0, 0], q: [c(-1, 1, 0), c(-1, -1, 0), c(-1, -1, 1), c(-1, 1, 1)], key: 'left' },
        { n: [0, 1, 0], q: [c(1, 1, 0), c(-1, 1, 0), c(-1, 1, 1), c(1, 1, 1)], key: 'back' },
        { n: [0, 0, 1], q: [c(-1, -1, 1), c(1, -1, 1), c(1, 1, 1), c(-1, 1, 1)], key: 'top' },
      ];
      for (const f of faces) {
        const n = Rn(f.n);
        if (this.faces(n) <= 0.02) continue;
        const b = this.bright(n), col = (o.colors && o.colors[f.key]) || (f.key === 'top' ? (o.top || o.color) : o.color);
        const dd = this.face(f.q, tone(col, b));
        const pl = this.plane(f.q[0], add3(f.q[1], mul3(f.q[0], -1)), add3(f.q[3], mul3(f.q[0], -1)));
        if (o.tex) this.clipped(dd, o.tex.call(this, f.key, pl, b) || []);
        this.body.push(`<path d="${dd}" fill="none"/>`);
      }
    }

    /* A ball: radius r, centre `at` (z is the centre's height), squash flattens it */
    ball(o) {
      const at = o.at || [0, 0, o.r], [x, y] = this.P(at), R = o.r * this.k, ry = R * (o.squash || 1);
      if (!o.noShadow) this.shadow(o.r * 0.95, [at[0], at[1], 0], 1.0, 0.8);
      const gid = this.uid('r');
      this.defs.push(`<radialGradient id="${gid}" cx="0.36" cy="0.3" r="0.8"><stop offset="0" stop-color="${tone(o.color, 1.22)}"/>` +
        `<stop offset="0.55" stop-color="${o.color}"/><stop offset="1" stop-color="${tone(o.color, 0.72)}"/></radialGradient>`);
      const d = `M${(x - R).toFixed(1)} ${y.toFixed(1)}a${R.toFixed(1)} ${ry.toFixed(1)} 0 1 0 ${(2 * R).toFixed(1)} 0a${R.toFixed(1)} ${ry.toFixed(1)} 0 1 0 ${(-2 * R).toFixed(1)} 0Z`;
      this.body.push(`<path d="${d}" fill="url(#${gid})"/>`);
      if (o.tex) this.clipped(d, o.tex.call(this, x, y, R, ry));
      if (o.gloss !== false) this.body.push(`<ellipse cx="${(x - R * 0.36).toFixed(1)}" cy="${(y - ry * 0.42).toFixed(1)}" rx="${(R * 0.2).toFixed(1)}" ry="${(ry * 0.11).toFixed(1)}" transform="rotate(-28 ${(x - R * 0.36).toFixed(1)} ${(y - ry * 0.42).toFixed(1)})" fill="#ffffff" opacity="0.75" stroke="none"/>`);
      return { x, y, R, ry };
    }

    // ------------------------------------------------------------------ what's inside
    holes(pl, b, paste, n, rmin, rmax, seed, margin = 0.1) {
      const r = rng(seed), out = [], placed = [];
      for (let k = 0; k < n * 6 && placed.length < n; k++) {
        const rr = rmin + (rmax - rmin) * r() ** 1.6, u = margin + (1 - 2 * margin) * r(), v = margin + (1 - 2 * margin) * r();
        const cu = u * pl.w, cv = v * pl.h;
        if (placed.some(([pu, pv, pr]) => Math.hypot(pu - cu, pv - cv) < pr + rr + 4)) continue;
        placed.push([cu, cv, rr]);
        out.push(`<path d="${this.disc(pl, u, v, rr)}" fill="${tone(paste, b * 0.8)}"/>`);
        out.push(`<path d="${this.disc(pl, u, v - rr * 0.18 / pl.h, rr * 0.8)}" fill="${tone(paste, b * 0.66)}"/>`);
      }
      this.placed = placed.map(([cu, cv, rr]) => [cu / pl.w, cv / pl.h, rr]);
      return out;
    }
    veins(pl, color, n, seed, width = 5) {
      const r = rng(seed), out = [];
      for (let k = 0; k < n; k++) {
        let u = 0.08 + 0.84 * r(), v = 0.1 + 0.8 * r(), a = r() * TAU;
        const pts = [];
        for (let j = 0; j < 7; j++) { pts.push(this.P(pl(u, v))); a += (r() - 0.5) * 1.6; u += Math.cos(a) * 0.06; v += Math.sin(a) * 0.08; }
        out.push(`<path d="${this.path(pts, false)}" fill="none" stroke="${color}" stroke-width="${(width * (0.6 + r() * 0.8)).toFixed(1)}" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>`);
        for (let j = 0; j < 3; j++) { const [x, y] = this.P(pl(clamp(u + (r() - 0.5) * 0.2, 0, 1), clamp(v + (r() - 0.5) * 0.2, 0, 1))); out.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(2 + r() * 3).toFixed(1)}" fill="${color}"/>`); }
      }
      return out;
    }
    specks(pl, color, n, seed, size = 2.4, opacity = 0.8) {
      const r = rng(seed), out = [];
      for (let k = 0; k < n; k++) { const [x, y] = this.P(pl(r(), r())); out.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(size * (0.5 + r())).toFixed(1)}" fill="${color}" opacity="${opacity}"/>`); }
      return out;
    }
    sparkles(pl, n, seed, size = 5) {        // crystals
      const r = rng(seed), out = [];
      for (let k = 0; k < n; k++) {
        const [x, y] = this.P(pl(0.12 + 0.76 * r(), 0.12 + 0.76 * r())), s = size * (0.6 + r() * 0.8);
        out.push(`<path d="M${x} ${y - s}Q${x} ${y} ${x + s} ${y}Q${x} ${y} ${x} ${y + s}Q${x} ${y} ${x - s} ${y}Q${x} ${y} ${x} ${y - s}Z" fill="#fffdf2"/>`);
      }
      return out;
    }
    stripes(pl, color, n, width, slant = 0.3) {   // grill marks
      const out = [];
      for (let k = 0; k < n; k++) {
        const u = (k + 0.5) / n;
        out.push(`<path d="${this.path([pl(u - slant - width, -0.1), pl(u - slant + width, -0.1), pl(u + slant + width, 1.1), pl(u + slant - width, 1.1)].map(p => this.P(p)))}" fill="${color}" opacity="0.92"/>`);
      }
      return out;
    }
    // marks round a wheel's rind: fn(a, j) gives a path (as 3D points) per mark
    around(side, every, fn) {
      const out = [], a0 = side.run[0], a1 = side.run[side.run.length - 1];
      for (let a = Math.ceil(a0 / every) * every, j = 0; a <= a1; a += every, j++) { const p = fn(a, j); if (p) out.push(p); }
      return out;
    }
  }

  // ------------------------------------------------------------------ the cheeses
  const S = (key, o) => new Scene(key, o);
  const ART = {
    parmigiano() {     // a great wheel, a wedge out: grainy straw paste, crystals, the dotted name on the rind
      const s = S('parm', { scale: 1.02 });
      s.wheel({ r: 140, h: 92, bulge: 10, notch: [-66, -18], rind: '#d9a441', top: '#e3b450', paste: '#f2d483', cut: '#d39b3c', t: 7,
        inside(pl, b) { return [...this.specks(pl, tone('#f2d483', b * 0.86), 26, 3, 2.4), ...this.sparkles(pl, 7, 5, 4.5)]; },
        sideTex(side) {
          return this.around(side, 4.2 * D, (a, j) => j % 9 === 8 ? null : [`<circle cx="${this.P(side.pt(a, 64, 140 + 10 * Math.sin(Math.PI * 64 / 92)))[0].toFixed(1)}" cy="${this.P(side.pt(a, 64, 150))[1].toFixed(1)}" r="2.6" fill="#9a6a22"/>`,
            `<circle cx="${this.P(side.pt(a + 2.1 * D, 40, 150))[0].toFixed(1)}" cy="${this.P(side.pt(a + 2.1 * D, 40, 150))[1].toFixed(1)}" r="2.6" fill="#9a6a22"/>`].join(''));
        } });
      return s;
    },
    roquefort() {      // an ivory wedge marbled blue-green, the foil it ages in folded back
      const s = S('roq', { scale: 1.05, cx: 196 });
      s.wedge({ r: 230, h: 112, at: [-118, 8, 0], a0: -10, a1: 34, rind: '#e6dcc3', paste: '#f4eedb', t: 4,
        inside(pl) { return [...this.veins(pl, '#3d6f6c', 16, 11, 6), ...this.veins(pl, '#2e5a63', 9, 12, 4)]; },
        topTex({ pt }) { return [...this.veins(this.plane(pt(0, 112, 0), [230 * Math.cos(5 * D), 230 * Math.sin(5 * D), 0], [0, 230 * 0.5, 0]), '#3d6f6c', 12, 13, 5)]; },
        sideTex() { return []; } });
      return s;
    },
    manchego() {       // the zigzag of the old esparto-grass belts round the rind
      const s = S('man');
      s.wheel({ r: 132, h: 96, bulge: 4, notch: [-66, -18], rind: '#c4924f', top: '#d2a25e', paste: '#f6e6b5', cut: '#b5823f', t: 6,
        inside(pl, b) { return this.holes(pl, b, '#f6e6b5', 9, 2.5, 5, 21, 0.14); },
        sideTex(side) {
          const out = [];
          for (const z0 of [18, 48, 78]) {
            const pts = [];
            for (let a = side.run[0], j = 0; a <= side.run[side.run.length - 1] + 1e-9; a += 3.2 * D, j++) pts.push(this.P(side.pt(a, z0 + (j % 2 ? 9 : -9), 132 + 4 * Math.sin(Math.PI * z0 / 96) + 1)));
            out.push(`<path d="${this.path(pts, false)}" fill="none" stroke="#8a5f2a" stroke-width="3.2" stroke-linejoin="miter"/>`);
          }
          return out;
        },
        topTex({ pt }) { const out = []; for (const rr of [30, 60, 90, 118]) { const p = []; for (let i = 0; i <= 60; i++) p.push(this.P(pt(-34 * D + (360 - 48) * D * i / 60, 96, rr))); out.push(`<path d="${this.path(p, false)}" fill="none" stroke="#b3843f" stroke-width="2.2" opacity="0.7"/>`); } return out; } });
      return s;
    },
    oaxaca() {         // stretched ribbons wound into a ball, like yarn; a loose end
      const s = S('oax');
      s.raw(`<path d="M282 318 C 330 330, 350 300, 336 276 C 324 256, 300 270, 306 288" fill="none" stroke="${INK}" stroke-width="19"/>`);
      s.raw(`<path d="M282 318 C 330 330, 350 300, 336 276 C 324 256, 300 270, 306 288" fill="none" stroke="#f3ead2" stroke-width="10"/>`);
      s.ball({ r: 120, at: [0, 0, 120], color: '#f6eedb', squash: 0.96,
        tex(x, y, R, ry) {
          const out = [];
          for (let k = 0; k < 9; k++) {
            const a = -70 + k * 17, rx = R * (0.25 + 0.75 * Math.abs(Math.cos((k / 9) * Math.PI)));
            out.push(`<ellipse cx="${x}" cy="${y}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" transform="rotate(${a} ${x} ${y})" fill="none" stroke="#d6c398" stroke-width="9"/>`);
            out.push(`<ellipse cx="${x}" cy="${y}" rx="${rx.toFixed(1)}" ry="${ry.toFixed(1)}" transform="rotate(${a} ${x} ${y})" fill="none" stroke="#fbf3e0" stroke-width="4"/>`);
          }
          return out;
        } });
      return s;
    },
    epoisses() {       // a washed orange rind in its wooden box
      const s = S('epo');
      s.wheel({ r: 128, h: 44, rind: '#d8b47a', top: '#e8c995', paste: '#e8c995', t: 0, sideTex(side) {
        return this.around(side, 9 * D, a => `<path d="${this.path([side.pt(a, 4, 129), side.pt(a, 40, 129)].map(p => this.P(p)), false)}" stroke="#b98d4f" stroke-width="2" fill="none"/>`);
      } });
      s.wheel({ r: 116, h: 70, notch: [-66, -18], rind: '#e0712a', top: '#ec8a3a', paste: '#f7e2ad', cut: '#cf6420', t: 5, at: [0, 0, 6],
        inside(pl, b) { return this.specks(pl, tone('#f7e2ad', b * 0.9), 12, 31, 3); },
        topTex({ pt }) { const out = [], r = rng(33); for (let k = 0; k < 14; k++) { const a = r() * TAU, rr = 20 + r() * 80; const p = [pt(a, 76, rr), pt(a + 0.25, 76, rr + 12 * (r() - 0.5)), pt(a + 0.5, 76, rr)]; out.push(`<path d="${this.path(p.map(q => this.P(q)), false)}" fill="none" stroke="#c45a1c" stroke-width="3"/>`); } return out; } });
      return s;
    },
    minas() {          // Minas cheese and guava paste: Romeu e Julieta
      const s = S('min', { scale: 0.95, cx: 200 });
      s.block({ w: 150, d: 120, h: 70, at: [88, 46, 0], turn: 8, color: '#a3192c', top: '#b8263a', tex(f, pl, b) { return f === 'top' ? [`<path d="${this.path([pl(0.15, 0.25), pl(0.55, 0.2), pl(0.5, 0.32), pl(0.12, 0.36)].map(p => this.P(p)))}" fill="#ffffff" opacity="0.35"/>`] : []; } });
      s.wheel({ r: 104, h: 96, at: [-62, -24, 0], notch: [-66, -18], rind: '#f2ead6', top: '#fbf6ea', paste: '#fdfaf1', cut: '#efe5cf', t: 3,
        inside(pl, b) { return this.specks(pl, tone('#fdfaf1', b * 0.92), 14, 41, 2.6); } });
      s.raw(`<path d="M300 92 c -14 -22 -44 -6 -30 18 l 30 30 l 30 -30 c 14 -24 -16 -40 -30 -18z" fill="#ff5fa2"/>`);
      return s;
    },
    emmental(opts = {}) {     // the holes are eyes: opts.eyes draws pupils in them, opts.blind takes them away
      const s = S('emm' + (opts.eyes ? 'e' : '') + (opts.blind ? 'b' : ''), { scale: 1.05, cx: 196 });
      s.wedge({ r: 236, h: 124, at: [-120, 8, 0], a0: -8, a1: 32, rind: '#e9b23c', top: '#ffd34f', paste: '#ffd451', t: 5, topRind: 0,
        inside(pl, b) {
          if (opts.blind) return [];
          const out = this.holes(pl, b, '#ffd451', 7, 9, 21, 51, 0.12);
          if (opts.eyes) for (const [u, v, rr] of this.placed) {      // every hole an eye, looking up and to the left
            out.push(`<path d="${this.disc(pl, u, v, rr * 0.9)}" fill="#fffdf5" stroke="${INK}" stroke-width="2.5"/>`);
            out.push(`<path d="${this.disc(pl, u - rr * 0.2 / pl.w, v + rr * 0.14 / pl.h, rr * 0.5)}" fill="${INK}"/>`);
            out.push(`<path d="${this.disc(pl, u - rr * 0.34 / pl.w, v + rr * 0.32 / pl.h, rr * 0.16)}" fill="#ffffff"/>`);
          }
          return out;
        },
        topTex({ pt }) { if (opts.blind) return []; return this.holes(this.plane(pt(0, 124, 0), [236 * Math.cos(-4 * D), 236 * Math.sin(-4 * D), 0], [236 * Math.cos(86 * D) * 0.3, 236 * Math.sin(86 * D) * 0.3, 0]), 1.05, '#ffd34f', 6, 8, 16, 53, 0.15); } });
      return s;
    },
    'queso-fresco'() { // fresh, white, crumbly: a round with a wedge out and crumbs
      const s = S('qf');
      s.wheel({ r: 128, h: 70, notch: [-66, -18], rind: '#f3efe4', top: '#fffdf6', paste: '#fffcf3', cut: '#f3efe4', t: 2,
        inside(pl, b) { return this.specks(pl, tone('#fffcf3', b * 0.88), 30, 61, 3.2); } });
      const r = rng(62);
      for (let k = 0; k < 6; k++) { const x = 236 + r() * 90, y = 322 + r() * 30, z = 11 + r() * 9; s.raw(`<path d="M${x} ${y} l${z} ${-z * 0.6} l${z * 0.9} ${z * 0.4} l${-z * 0.3} ${z * 0.8} z" fill="#fffcf3" stroke-width="3.5"/>`); }
      return s;
    },
    'queso-del-pais'() { // Puerto Rico's fresh white cheese, with a slab of guava paste
      const s = S('qdp', { scale: 0.96 });
      s.block({ w: 140, d: 70, h: 46, at: [96, 70, 0], turn: -6, color: '#a3192c', top: '#b8263a' });
      s.wheel({ r: 108, h: 84, at: [-56, -20, 0], notch: [-66, -18], rind: '#f1ece0', top: '#fffdf6', paste: '#fffcf3', cut: '#f1ece0', t: 2,
        inside(pl, b) { return this.specks(pl, tone('#fffcf3', b * 0.9), 12, 71, 2.4); } });
      return s;
    },
    coalho() {          // grilled on a stick at the beach
      const s = S('coa', { yaw: -24 });
      s.raw(`<path d="M120 352 L 262 118" stroke="${INK}" stroke-width="17" fill="none"/><path d="M120 352 L 262 118" stroke="#cf9356" stroke-width="8" fill="none"/>`);
      s.block({ w: 96, d: 62, h: 150, at: [10, 0, 70], turn: 30, noShadow: true, color: '#f6e7c4', top: '#f9edd0',
        tex(f, pl) { return f === 'top' ? [] : this.stripes(pl, '#8d5628', 4, 0.05, 0.12); } });
      s.shadow(70, [10, 0, 0], 1, 0.7);
      return s;
    },
    wara() {            // soft fresh rounds, curdled with Sodom apple leaves; a leaf beside them
      const s = S('war');
      s.raw(`<path d="M70 330 C 90 250, 200 240, 250 300 C 200 340, 120 350, 70 330Z" fill="#5f9a3e"/><path d="M76 328 C 130 300, 190 292, 246 300" fill="none" stroke="#3d7128" stroke-width="3"/>`);
      s.wheel({ r: 92, h: 52, at: [40, 30, 0], rind: '#fbf4e2', top: '#fffbf1', paste: '#fffaf0', t: 0 });
      s.wheel({ r: 86, h: 50, at: [-60, -40, 0], rind: '#fbf4e2', top: '#fffbf1', paste: '#fffaf0', t: 0,
        topTex({ pt }) { return [`<path d="${this.path([...Array(30)].map((_, i) => this.P(pt(i / 30 * TAU, 50, 40))))}" fill="#f1e5c9" opacity="0.8"/>`]; } });
      return s;
    },
    domiati() {         // a white brined block, salted before it's even curdled
      const s = S('dom');
      s.raw(`<ellipse cx="200" cy="318" rx="170" ry="52" fill="#e9eef2"/><ellipse cx="200" cy="312" rx="150" ry="40" fill="#bfe1ee" stroke-width="3"/>`);
      s.block({ w: 190, d: 120, h: 100, at: [0, 0, 0], turn: 14, color: '#f7f5ec', top: '#fffef8',
        tex(f, pl, b) { return f === 'top' ? this.specks(pl, '#d9eef5', 7, 81, 5, 0.9) : this.specks(pl, tone('#f7f5ec', b * 0.92), 10, 82, 2.5); } });
      return s;
    },
    halloumi() {        // grilled slabs, squeaky, a mint leaf on top
      const s = S('hal', { scale: 1.05 });
      s.block({ w: 220, d: 120, h: 44, at: [-10, 26, 0], turn: 12, color: '#f1e6d2', top: '#f6ecda', tex(f, pl) { return f === 'top' ? this.stripes(pl, '#7a4a22', 5, 0.035, 0.18) : []; } });
      s.block({ w: 210, d: 110, h: 44, at: [14, -16, 44], turn: -4, noShadow: true, color: '#f1e6d2', top: '#f6ecda', tex(f, pl) { return f === 'top' ? this.stripes(pl, '#7a4a22', 5, 0.035, 0.18) : []; } });
      const [x, y] = s.P([40, -10, 88]);
      s.raw(`<g transform="translate(${x.toFixed(1)} ${(y - 6).toFixed(1)}) rotate(-14)"><path d="M-46 0 C -20 -34, 30 -30, 48 0 C 20 22, -24 22, -46 0Z" fill="#3f9c57"/>` +
        `<path d="M-42 0 C -10 -4, 20 -2, 44 0" stroke="#2b7a40" stroke-width="3" fill="none"/></g>`);
      return s;
    },
    feta() {            // a white block from the brine, a few crumbles
      const s = S('fet');
      s.block({ w: 200, d: 130, h: 104, at: [-10, 0, 0], turn: -16, color: '#fbfaf3', top: '#ffffff',
        tex(f, pl, b) { return this.specks(pl, tone('#fbfaf3', b * 0.9), 16, 91 + f.length, 3.4); } });
      const r = rng(92);
      for (let k = 0; k < 5; k++) { const x = 250 + r() * 70, y = 318 + r() * 30, z = 11 + r() * 8; s.raw(`<path d="M${x} ${y} l${z} ${-z * 0.5} l${z * 0.8} ${z * 0.5} l${-z * 0.4} ${z * 0.9} z" fill="#fbfaf3" stroke-width="3.5"/>`); }
      s.raw(`<ellipse cx="96" cy="316" rx="17" ry="13" fill="#4d5a24"/><ellipse cx="90" cy="311" rx="5" ry="3" fill="#ffffff" opacity="0.5" stroke="none"/>`);
      return s;
    },
    raclette() {        // half a wheel, its cut face melting under the heat and running off onto the plate
      const s = S('rac', { yaw: -22 });
      const MOLT = '#ffe38a';
      s.raw(`<ellipse cx="150" cy="346" rx="120" ry="24" fill="${MOLT}"/>`);
      const w = s.wheel({ r: 140, h: 84, notch: [-120, 60], floor: false, rind: '#c0722c', top: '#cf8337', paste: MOLT, cut: '#b5672a', t: 6,
        inside(pl) { return [`<path d="${this.path([pl(0.05, 0.25), pl(0.95, 0.3), pl(0.95, 0.38), pl(0.05, 0.33)].map(p => this.P(p)))}" fill="#fff6cf" opacity="0.8"/>`]; } });
      for (const [rho, len] of [[18, 26], [52, 44], [86, 22], [118, 38]]) {
        for (const a of [-120 * D, 60 * D]) {
          if (a > 0 && rho > 100) continue;
          const [x, y] = s.P(w.pt(a, 0, rho));
          s.raw(`<path d="M${(x - 10).toFixed(1)} ${(y - 6).toFixed(1)} L ${(x - 8).toFixed(1)} ${(y + len).toFixed(1)} a 8 8 0 0 0 16 0 L ${(x + 10).toFixed(1)} ${(y - 6).toFixed(1)} Z" fill="${MOLT}" stroke-width="4"/>`);
        }
      }
      return s;
    },
    oscypek() {         // smoked, spindle-shaped, pressed in a carved mould
      const s = S('osc');
      s.shadow(130, [0, 0, 0], 1.0, 0.5);
      const gid = 'oscg';
      s.defs.push(`<linearGradient id="${gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f0b25a"/><stop offset="0.5" stop-color="#d4842c"/><stop offset="1" stop-color="#9c561c"/></linearGradient>`);
      const body = 'M58 236 C 70 164, 330 164, 342 236 C 330 308, 70 308, 58 236 Z';
      s.raw(`<path d="${body}" fill="url(#${gid})"/>`);
      const out = [];
      for (let k = 0; k < 8; k++) { const x = 92 + k * 31; out.push(`<path d="M${x} 186 Q ${x + 10} 236 ${x} 286" fill="none" stroke="#8a4a14" stroke-width="3"/>`); }
      for (let k = 0; k < 7; k++) { const x = 107 + k * 31; out.push(`<path d="M${x - 8} 226 l8 -10 l8 10 l-8 10z" fill="#f3c06d"/><circle cx="${x}" cy="256" r="4" fill="#8a4a14"/>`); }
      s.defs.push(`<clipPath id="oscc"><path d="${body}"/></clipPath>`);
      s.raw(`<g clip-path="url(#oscc)" stroke="none">${out.join('')}</g><path d="${body}" fill="none"/>`);
      s.raw(`<path d="M342 236 l 22 -6 l 0 12 z" fill="#9c561c"/><path d="M58 236 l -22 -6 l 0 12 z" fill="#9c561c"/>`);
      return s;
    },
    brunost() {         // brown cheese: whey boiled to caramel; a thin curl cut off the top
      const s = S('bru');
      s.block({ w: 190, d: 140, h: 120, at: [-6, 0, 0], turn: -20, color: '#a8562a', top: '#b9683a' });
      s.raw(`<path d="M150 118 C 190 64, 290 64, 300 112 C 270 96, 210 98, 176 132 Z" fill="#cf8a52"/><path d="M162 120 C 200 88, 262 84, 292 106" stroke="#a8562a" stroke-width="3" fill="none"/>`);
      return s;
    },
    sulguni() {         // stretched, layered, baked into khachapuri
      const s = S('sul');
      s.wheel({ r: 130, h: 64, notch: [-66, -18], rind: '#f4ecd6', top: '#fffaf0', paste: '#fbf4e2', cut: '#ede3c9', t: 2,
        inside(pl, b) { const out = []; for (let k = 1; k < 6; k++) out.push(`<path d="${this.path([pl(0.02, k / 6), pl(0.98, k / 6 + 0.04)].map(p => this.P(p)), false)}" fill="none" stroke="${tone('#fbf4e2', b * 0.84)}" stroke-width="3"/>`); return out; },
        topTex({ pt }) { const out = []; for (const rr of [36, 72, 108]) out.push(`<path d="${this.path([...Array(50)].map((_, i) => this.P(pt(-36 * D + 312 * D * i / 49, 64, rr))), false)}" fill="none" stroke="#efe4c8" stroke-width="3"/>`); return out; } });
      return s;
    },
    paneer() {          // fresh cubes set with lemon or vinegar; it browns but never melts
      const s = S('pan');
      s.block({ w: 96, d: 96, h: 90, at: [-78, 40, 0], turn: 12, color: '#fffcf2', top: '#ffffff', tex(f, pl, b) { return this.specks(pl, tone('#fffcf2', b * 0.9), 8, 101 + f.length, 2.6); } });
      s.block({ w: 96, d: 96, h: 90, at: [78, 52, 0], turn: -10, color: '#fffcf2', top: '#ffffff', colors: { front: '#efc06a' }, tex(f, pl, b) { return this.specks(pl, tone('#fffcf2', b * 0.9), 8, 103 + f.length, 2.6); } });
      s.block({ w: 96, d: 96, h: 90, at: [0, -56, 0], turn: 30, color: '#fffcf2', top: '#f2c574', tex(f, pl, b) { return this.specks(pl, tone('#fffcf2', b * 0.9), 8, 105 + f.length, 2.6); } });
      return s;
    },
    chhurpi() {         // yak-milk cheese, dried rock hard, sold as cubes threaded on a string
      const s = S('chh');
      s.raw(`<path d="M34 118 C 90 250, 310 250, 366 118" fill="none" stroke="${INK}" stroke-width="12"/><path d="M34 118 C 90 250, 310 250, 366 118" fill="none" stroke="#b07a3e" stroke-width="5"/>`);
      const at = t => { const u = 1 - t; return [u ** 3 * 34 + 3 * u * u * t * 90 + 3 * u * t * t * 310 + t ** 3 * 366, u ** 3 * 118 + 3 * u * u * t * 250 + 3 * u * t * t * 250 + t ** 3 * 118]; };
      [0.1, 0.3, 0.5, 0.7, 0.9].forEach((t, k) => {
        const [x, y] = at(t), q = 30 + (k % 2) * 4, h = q * 0.55;
        s.raw(`<g transform="rotate(${(t - 0.5) * 50} ${x} ${y})">` +
          `<path d="M${x - q} ${y - q * 0.5} L${x} ${y - q * 0.5 - h} L${x + q} ${y - q * 0.5} L${x} ${y - q * 0.5 + h}Z" fill="#fbf4e1"/>` +
          `<path d="M${x - q} ${y - q * 0.5} L${x} ${y - q * 0.5 + h} L${x} ${y + q * 1.1} L${x - q} ${y + q * 0.6}Z" fill="#e3d6b4"/>` +
          `<path d="M${x + q} ${y - q * 0.5} L${x} ${y - q * 0.5 + h} L${x} ${y + q * 1.1} L${x + q} ${y + q * 0.6}Z" fill="#c9b78e"/></g>`);
      });
      return s;
    },
    rubing() {          // Yunnan goat cheese, sliced and pan-fried golden, with chilli
      const s = S('rub', { scale: 1.05 });
      s.block({ w: 200, d: 120, h: 40, at: [-24, 34, 0], turn: 14, color: '#fbf6ea', top: '#fffdf6', tex(f, pl) { return f === 'top' ? this.specks(pl, '#efe3c6', 10, 113, 3) : []; } });
      s.block({ w: 190, d: 112, h: 38, at: [22, -24, 40], turn: -8, noShadow: true, color: '#f0c88a', top: '#e7a64c',
        tex(f, pl) { if (f !== 'top') return []; const r = rng(114), out = this.specks(pl, '#c98a35', 16, 111, 4, 0.7); for (let k = 0; k < 9; k++) { const [x, y] = this.P(pl(0.1 + 0.8 * r(), 0.15 + 0.7 * r())); out.push(`<path d="M${x.toFixed(1)} ${y.toFixed(1)} l ${(6 + r() * 6).toFixed(1)} ${(-3 - r() * 4).toFixed(1)}" stroke="#d63a24" stroke-width="4" stroke-linecap="round"/>`); } return out; } });
      return s;
    },
    'kesong-puti'() {   // carabao-milk cheese, wrapped in banana leaf
      const s = S('kes');
      s.raw(`<path d="M30 300 C 60 200, 330 190, 372 270 C 330 350, 90 372, 30 300Z" fill="#3e9a4d"/><path d="M34 300 C 150 262, 260 252, 370 270" stroke="#2b7a38" stroke-width="4" fill="none"/>` +
        [...Array(9)].map((_, k) => `<path d="M${70 + k * 34} ${284 - k * 2} l -18 -34" stroke="#2b7a38" stroke-width="2.5" fill="none"/>`).join(''));
      s.wheel({ r: 70, h: 48, at: [-70, 10, 26], rind: '#faf6ec', top: '#ffffff', paste: '#fffdf7', t: 0 });
      s.wheel({ r: 70, h: 48, at: [70, 0, 22], rind: '#faf6ec', top: '#ffffff', paste: '#fffdf7', t: 0, notch: [-100, -50], cut: '#faf6ec',
        inside(pl, b) { return this.specks(pl, tone('#fffdf7', b * 0.92), 8, 121, 2.2); } });
      return s;
    },
    'monterey-jack'() { // a pale California block, a slice leaning on it
      const s = S('mj');
      s.block({ w: 210, d: 130, h: 110, at: [-14, 10, 0], turn: -22, color: '#fbefc6', top: '#fff6d8', tex(f, pl, b) { return this.specks(pl, tone('#fbefc6', b * 0.86), 10, 131 + f.length, 3); } });
      s.raw(`<path d="M250 330 L 300 170 L 334 178 L 286 336 Z" fill="#fbefc6"/><path d="M300 170 L 334 178" stroke-width="5"/>`);
      return s;
    },
    brie() {            // a soft wedge, white bloomy rind, the middle running
      const s = S('bri', { scale: 1.06, cx: 194 });
      s.wedge({ r: 240, h: 58, at: [-124, 4, 0], a0: -7, a1: 27, rind: '#f6f3ea', top: '#fbf8f0', paste: '#f8e1a0', t: 6, topRind: 6,
        sideTex(side) { return this.specks(this.plane(side.pt(side.run[0], 0), [0, 30, 0], [0, 0, 58]), '#ddd6c6', 22, 141, 2.4); } });
      const [tx, ty] = s.P([-124 + 40, 4 - 4, 0]);
      s.raw(`<path d="M${tx - 30} ${ty - 22} C ${tx - 40} ${ty + 6}, ${tx - 6} ${ty + 22}, ${tx + 20} ${ty + 14} C ${tx + 44} ${ty + 26}, ${tx + 70} ${ty + 10}, ${tx + 60} ${ty - 14} Z" fill="#f8e1a0"/>`);
      return s;
    },
    gouda() {           // a yellow wax wheel, swollen sides, golden paste with a few small eyes
      const s = S('gou');
      s.wheel({ r: 134, h: 90, bulge: 18, notch: [-66, -18], rind: '#f4b414', top: '#ffc72c', paste: '#f6cd5c', cut: '#e9a40d', t: 4,
        inside(pl, b) { return [...this.holes(pl, b, '#f6cd5c', 5, 3, 6, 151, 0.18), ...this.sparkles(pl, 3, 152, 4)]; } });
      return s;
    },
    gruyere() {         // alpine wheel, brown rind, the odd crack
      const s = S('gru');
      s.wheel({ r: 140, h: 86, bulge: 3, notch: [-66, -18], rind: '#a46c35', top: '#b27a3f', paste: '#f0d18a', cut: '#94602d', t: 7,
        inside(pl, b) { return [...this.holes(pl, b, '#f0d18a', 3, 2.5, 5, 161, 0.2), `<path d="${this.path([pl(0.3, 0.5), pl(0.42, 0.53), pl(0.5, 0.48)].map(p => this.P(p)), false)}" fill="none" stroke="${tone('#f0d18a', b * 0.7)}" stroke-width="3"/>`]; } });
      return s;
    },
    comte() {           // about 400 litres of milk in one wheel
      const s = S('com');
      s.wheel({ r: 144, h: 80, bulge: 2, notch: [-66, -18], rind: '#b98540', top: '#c79352', paste: '#f4d57a', cut: '#a8763a', t: 7,
        inside(pl, b) { return this.specks(pl, tone('#f4d57a', b * 0.88), 10, 171, 2.2); },
        sideTex(side) { return this.around(side, 7 * D, a => `<path d="${this.path([side.pt(a, 10, 147), side.pt(a + 3 * D, 70, 147)].map(p => this.P(p)), false)}" stroke="#a37134" stroke-width="2" fill="none"/>`); } });
      return s;
    },
    camembert() {       // Normandy's soft round in its poplar box, a slice out
      const s = S('cam');
      s.wheel({ r: 124, h: 40, rind: '#d7b07a', top: '#e6c690', paste: '#e6c690', t: 0, sideTex(side) {
        return this.around(side, 10 * D, a => `<path d="${this.path([side.pt(a, 4, 125), side.pt(a, 36, 125)].map(p => this.P(p)), false)}" stroke="#b98d4f" stroke-width="2" fill="none"/>`);
      } });
      s.wheel({ r: 112, h: 58, at: [0, 0, 8], notch: [-66, -18], rind: '#f4f0e6', top: '#fbf9f2', paste: '#f6dc96', cut: '#f4f0e6', t: 5,
        topTex() { return this.specks(this.plane([-112, -112, 66], [224, 0, 0], [0, 224, 0]), '#e2dccd', 40, 181, 2.2); } });
      return s;
    },
    cheddar() {         // a clothbound truckle from Somerset
      const s = S('che');
      s.wheel({ r: 112, h: 150, bulge: 3, notch: [-66, -18], rind: '#d9c9a0', top: '#e3d5ae', paste: '#f3d98a', cut: '#c7b588', t: 6,
        inside(pl, b) { return this.specks(pl, tone('#f3d98a', b * 0.88), 10, 191, 2.4); },
        sideTex(side) { const out = []; for (let z = 12; z < 150; z += 14) out.push(`<path d="${this.path(side.run.map(a => this.P(side.pt(a, z, 113))), false)}" stroke="#c4b285" stroke-width="2" fill="none"/>`); return out; } });
      return s;
    },
    burrata() {         // mozzarella outside, cream inside, a knot on top
      const s = S('bur');
      const b = s.ball({ r: 118, at: [0, 0, 112], color: '#fbf8ef', squash: 0.9 });
      s.raw(`<path d="M${b.x - 22} ${b.y - b.ry + 8} C ${b.x - 30} ${b.y - b.ry - 40}, ${b.x + 30} ${b.y - b.ry - 40}, ${b.x + 22} ${b.y - b.ry + 8} Z" fill="#f4efe0"/>` +
        `<path d="M${b.x - 14} ${b.y - b.ry - 6} q 14 -14 28 0" fill="none" stroke-width="4"/>`);
      s.raw(`<path d="M300 300 c 10 -40, 50 -40, 60 -6 c -14 26, -46 30, -60 6z" fill="#4aa35a"/>`);
      return s;
    },
    gorgonzola() {      // Lombardy's blue: ivory paste, green-blue veins
      const s = S('gor', { scale: 1.04, cx: 196 });
      s.wedge({ r: 234, h: 116, at: [-120, 8, 0], a0: -9, a1: 30, rind: '#d7b08b', top: '#f1e5c4', paste: '#f4e8c6', t: 6, topRind: 0,
        inside(pl) { return [...this.veins(pl, '#4f7d5c', 14, 201, 7), ...this.veins(pl, '#3f6a70', 8, 202, 4)]; },
        topTex({ pt }) { return this.veins(this.plane(pt(0, 116, 0), [234 * Math.cos(4 * D), 234 * Math.sin(4 * D), 0], [0, 110, 0]), '#4f7d5c', 10, 203, 5); } });
      return s;
    },
    stilton() {         // a tall drum, crusty rind, blue veins out from the middle
      const s = S('sti');
      s.wheel({ r: 104, h: 172, bulge: 4, notch: [-66, -18], rind: '#b49a72', top: '#c3aa82', paste: '#f0e2b9', cut: '#a68b63', t: 7,
        inside(pl) { return [...this.veins(pl, '#466b80', 14, 211, 6), ...this.veins(pl, '#3b5a66', 6, 212, 4)]; },
        sideTex(side) { const r = rng(213), out = []; for (let k = 0; k < 70; k++) { const a = side.run[0] + (side.run[side.run.length - 1] - side.run[0]) * r(), [x, y] = this.P(side.pt(a, 172 * r(), 108)); out.push(`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(1.5 + r() * 3).toFixed(1)}" fill="#8d7553" opacity="0.8"/>`); } return out; } });
      return s;
    },
    cotija() {          // Mexico's salty aged cheese, crumbled
      const s = S('cot');
      s.block({ w: 150, d: 110, h: 96, at: [-50, 20, 0], turn: 18, color: '#f8f4e8', top: '#fffdf7', tex(f, pl, b) { return this.specks(pl, tone('#f8f4e8', b * 0.88), 18, 221 + f.length, 3.4); } });
      const r = rng(222);
      for (let k = 0; k < 10; k++) { const x = 200 + r() * 130, y = 280 + r() * 60, z = 12 + r() * 12; s.raw(`<path d="M${x} ${y} l${z} ${-z * 0.6} l${z * 0.9} ${z * 0.5} l${-z * 0.2} ${z * 0.8} l${-z} ${z * 0.1} z" fill="#fbf8ee" stroke-width="3.5"/>`); }
      return s;
    },
    pecorino() {        // sheep's-milk wheel, the basket weave of its mould on the rind
      const s = S('pec');
      s.wheel({ r: 134, h: 92, bulge: 4, notch: [-66, -18], rind: '#d4b072', top: '#ddbb7f', paste: '#f5e8c2', cut: '#c09a5c', t: 6,
        inside(pl, b) { return this.holes(pl, b, '#f5e8c2', 5, 2.5, 4.5, 231, 0.2); },
        sideTex(side) { return this.around(side, 4 * D, (a, j) => [18, 40, 62, 84].map((z, k) => `<path d="${this.path([side.pt(a + ((j + k) % 2) * 2 * D, z - 6, 137), side.pt(a + ((j + k) % 2) * 2 * D, z + 6, 137)].map(p => this.P(p)), false)}" stroke="#a88147" stroke-width="2.6" fill="none"/>`).join('')); } });
      return s;
    },
    mozzarella() {      // three fresh balls and a basil leaf
      const s = S('moz');
      s.ball({ r: 78, at: [-74, 40, 78], color: '#fefcf6' });
      s.ball({ r: 82, at: [76, 52, 82], color: '#fefcf6' });
      s.ball({ r: 86, at: [0, -60, 86], color: '#fffdf8' });
      s.raw(`<path d="M270 330 c 10 -40, 56 -44, 70 -8 c -16 28, -54 32, -70 8z" fill="#3f9c57"/><path d="M272 330 c 20 -10, 44 -14, 66 -8" stroke="#2b7a40" stroke-width="3" fill="none"/>`);
      return s;
    },
  };

  // ------------------------------------------------------------------ the facts
  /* slot: where the song names it. fact: the card's sentence; short: the world tour's quick line; tag: the roll
     call's two words. milk: the animal(s). lat/lon: the pin on the map. */
  const DATA = {
    parmigiano: { name: 'Parmigiano Reggiano', flag: '🇮🇹', place: 'Italy', region: 'Emilia-Romagna', milk: '🐄 cow', lat: 44.7, lon: 10.6,
      fact: 'Aged at least 12 months, often 24 or more. The crunch? Tyrosine crystals.' },
    roquefort: { name: 'Roquefort', flag: '🇫🇷', place: 'France', region: 'Roquefort-sur-Soulzon', milk: '🐑 sheep', lat: 44.0, lon: 3.0,
      fact: 'Must age in the Combalou caves, which breathe through cracks called fleurines.' },
    manchego: { name: 'Manchego', flag: '🇪🇸', place: 'Spain', region: 'La Mancha', milk: '🐑 Manchega sheep', lat: 39.2, lon: -3.0,
      fact: 'The zigzag rind copies the esparto-grass belts once used to mould it.' },
    oaxaca: { name: 'Oaxaca (quesillo)', flag: '🇲🇽', place: 'Mexico', region: 'Oaxaca', milk: '🐄 cow', lat: 17.1, lon: -96.7,
      fact: 'Stretched into long ribbons, then wound into a ball like yarn.' },
    epoisses: { name: 'Époisses', flag: '🇫🇷', place: 'France', region: 'Burgundy', milk: '🐄 cow', lat: 47.5, lon: 4.2,
      fact: 'Its rind is washed in Marc de Bourgogne, a grape brandy. Famously pungent.' },
    minas: { name: 'Queijo Minas', flag: '🇧🇷', place: 'Brazil', region: 'Minas Gerais', milk: '🐄 cow', lat: -19.9, lon: -43.9, bonus: true,
      fact: 'With guava paste, Brazil calls the pair "Romeu e Julieta": Romeo and Juliet.' },
    emmental: { name: 'Emmental (Swiss)', flag: '🇨🇭', place: 'Switzerland', region: 'Emme valley', milk: '🐄 cow', lat: 47.0, lon: 7.7,
      fact: 'Bacteria breathe out CO₂: the bubbles become holes, called eyes. No holes? It\'s "blind".' },
    'queso-fresco': { name: 'Queso fresco', flag: '🇲🇽', place: 'Mexico', milk: '🐄 cow', lat: 19.4, lon: -99.1, short: 'fresh and crumbly, never aged' },
    'queso-del-pais': { name: 'Queso del país', flag: '🇵🇷', place: 'Puerto Rico', milk: '🐄 cow', lat: 18.2, lon: -66.5, short: 'fresh white cheese, eaten with guava' },
    coalho: { name: 'Queijo coalho', flag: '🇧🇷', place: 'Brazil', milk: '🐄 cow', lat: -8.0, lon: -34.9, short: 'grilled on a stick at the beach' },
    wara: { name: 'Wara', flag: '🇳🇬', place: 'Nigeria', milk: '🐄 cow', lat: 9.6, lon: 7.4, short: 'curdled with Sodom apple leaves' },
    domiati: { name: 'Domiati', flag: '🇪🇬', place: 'Egypt', milk: '🐄🐃 cow or buffalo', lat: 31.4, lon: 31.8, short: 'salted before it\'s even curdled' },
    halloumi: { name: 'Halloumi', flag: '🇨🇾', place: 'Cyprus', milk: '🐑🐐 sheep and goat', lat: 35.1, lon: 33.4, short: 'squeaks, and grills without melting' },
    feta: { name: 'Feta', flag: '🇬🇷', place: 'Greece', milk: '🐑🐐 sheep and goat', lat: 39.1, lon: 21.8, short: 'aged in brine, protected since 2002' },
    raclette: { name: 'Raclette', flag: '🇨🇭', place: 'Switzerland', milk: '🐄 cow', lat: 46.2, lon: 7.4, short: 'melted, then scraped: racler' },
    oscypek: { name: 'Oscypek', flag: '🇵🇱', place: 'Poland', milk: '🐑 sheep', lat: 49.3, lon: 19.9, short: 'smoked, pressed in carved moulds' },
    brunost: { name: 'Brunost', flag: '🇳🇴', place: 'Norway', milk: '🐐🐄 goat and cow whey', lat: 61.6, lon: 9.7, short: 'whey boiled to caramel: brown, sweet' },
    sulguni: { name: 'Sulguni', flag: '🇬🇪', place: 'Georgia', milk: '🐄 cow', lat: 42.5, lon: 41.9, short: 'stretched, baked into khachapuri' },
    paneer: { name: 'Paneer', flag: '🇮🇳', place: 'India', milk: '🐄🐃 cow or buffalo', lat: 28.6, lon: 77.2, short: 'set with lemon; never melts' },
    chhurpi: { name: 'Chhurpi', flag: '🇳🇵', place: 'Nepal', milk: 'yak', lat: 27.9, lon: 86.7, short: 'yak milk, so hard a piece lasts an hour' },
    rubing: { name: 'Rubing', flag: '🇨🇳', place: 'China', milk: '🐐 goat', lat: 25.0, lon: 102.7, short: 'Yunnan goat cheese, pan-fried' },
    'kesong-puti': { name: 'Kesong puti', flag: '🇵🇭', place: 'Philippines', milk: '🐃 carabao', lat: 14.2, lon: 121.3, short: 'wrapped in banana leaf' },
    'monterey-jack': { name: 'Monterey Jack', flag: '🇺🇸', place: 'California', milk: '🐄 cow', lat: 36.6, lon: -121.9, short: 'first made by Monterey\'s mission friars' },
    brie: { name: 'Brie', flag: '🇫🇷', place: 'France', milk: '🐄 cow', lat: 48.8, lon: 2.9, tag: 'soft, bloomy rind' },
    gouda: { name: 'Gouda', flag: '🇳🇱', place: 'Netherlands', milk: '🐄 cow', lat: 52.0, lon: 4.7, tag: 'named for its market town' },
    gruyere: { name: 'Gruyère', flag: '🇨🇭', place: 'Switzerland', milk: '🐄 cow', lat: 46.6, lon: 7.1, tag: 'alpine, aged 5+ months' },
    comte: { name: 'Comté', flag: '🇫🇷', place: 'France', milk: '🐄 cow', lat: 46.9, lon: 6.4, tag: '~400 L of milk a wheel' },
    camembert: { name: 'Camembert', flag: '🇫🇷', place: 'France', milk: '🐄 cow', lat: 48.9, lon: 0.2, tag: 'Normandy, in a wooden box' },
    cheddar: { name: 'Cheddar', flag: '🇬🇧', place: 'England', milk: '🐄 cow', lat: 51.3, lon: -2.8, tag: 'named for a Somerset village' },
    burrata: { name: 'Burrata', flag: '🇮🇹', place: 'Italy', milk: '🐄 cow', lat: 41.0, lon: 16.9, tag: 'mozzarella filled with cream' },
    gorgonzola: { name: 'Gorgonzola', flag: '🇮🇹', place: 'Italy', milk: '🐄 cow', lat: 45.5, lon: 9.4, tag: 'Lombardy\'s blue' },
    stilton: { name: 'Stilton', flag: '🇬🇧', place: 'England', milk: '🐄 cow', lat: 52.8, lon: -0.9, tag: 'can\'t legally be made in Stilton' },
    cotija: { name: 'Cotija', flag: '🇲🇽', place: 'Mexico', milk: '🐄 cow', lat: 19.8, lon: -102.7, tag: 'salty, crumbly, aged' },
    pecorino: { name: 'Pecorino', flag: '🇮🇹', place: 'Italy', milk: '🐑 sheep', lat: 41.9, lon: 12.5, tag: 'pecora means sheep' },
    mozzarella: { name: 'Mozzarella', flag: '🇮🇹', place: 'Italy', milk: '🐃 buffalo or 🐄 cow', lat: 41.1, lon: 14.3, tag: 'mozzare: to cut off' },
  };

  const art = (key, opts) => ART[key](opts || {}).svg();
  const api = { DATA, ART, art, Scene, INK, tone, mix };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  root.CHEESE = api;
})(typeof window !== 'undefined' ? window : globalThis);
