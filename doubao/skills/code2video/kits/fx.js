// 积木：粒子和光效（普通脚本，挂在 window.KIT.fx）。都只由时间决定（种子固定），多进程逐帧渲染一致。
//   particles(ctx, u, o)        持续冒的粒子：o { seed, n, x, y, w, h（出生区域）, vx, vy, spread, life, size, color, glow, shape 'dot'/'spark'/'star'/'bokeh', gravity, fade }
//   burst(ctx, x, y, u, o)      从一点炸开（u 是炸开后的秒数）：o { seed, n, speed, life, size, color, gravity, glow, shape }
//   sampleText(str, o) → 点      字形上的点（给 assemble 用）：o { x, y, size, font, weight, step, align }
//   sampleImage(img, o) → 点     图片不透明处的点：o { x, y, w, h, step, threshold }
//   assemble(ctx, pts, u, o)    光点从四周飞来聚成字形或图形（粒子成像）：o { seed, at, dur, color, size, glow, from 'scatter'/'center'/'left'/'bottom', hold, out [t0, t1] 再散开 }
//   flow(ctx, pts, u, o)        光点沿一条折线流动（电流、血流、物质运输）：o { n, speed 像素/秒, size, color, glow, gap }
//   trail(ctx, pts, o)          发光拖尾线：o { color, width, glow, head }
//   rays(ctx, x, y, u, o)       放射光线：o { n, len, width, color, alpha, spin }
//   ring(ctx, x, y, u, o)       冲击波圆环：o { r0, r1, life, color, width }
//   lightning(ctx, x0, y0, x1, y1, o)  分形闪电：o { seed, gen, spread, color, width, glow, branch }
//   spark(ctx, x, y, r, color, a)、glowDot(ctx, x, y, r, color, a)  小星、光点
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { clamp, rng, rgba, eio, lerp } = F;
  const C = () => F.col();
  // 浅色底上叠加发光会冲成一片白：底色亮时改用正常叠放
  const lum = h => { const n = parseInt(String(h || '#000000').slice(1, 7), 16); return (0.2126 * ((n >> 16) & 255) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255; };
  const ADD = () => (lum(C().bg) < 0.45 ? 'lighter' : 'source-over');
  // 两个整数 → 0–1 的随机数：先混合再做一遍 murmur3 的 fmix32，相邻编号之间不相关（不然粒子会排成斜线）
  const hash = (a, b) => { let h = Math.imul(a | 0, 0x27d4eb2d) ^ Math.imul((b | 0) + 0x165667b1, 0x9e3779b1); h = Math.imul(h ^ (h >>> 15), 0x85ebca6b); h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35); h ^= h >>> 16; return (h >>> 0) / 4294967296; };

  function glowDot(ctx, x, y, r, color, a = 1) {
    if (a <= 0 || r <= 0) return;
    const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, rgba(color, a)); g.addColorStop(0.35, rgba(color, a * 0.45)); g.addColorStop(1, rgba(color, 0));
    ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2);
  }
  function spark(ctx, x, y, r, color, a = 1) {
    if (a <= 0) return;
    ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = color; ctx.beginPath();
    for (let i = 0; i < 8; i++) { const t = i / 8 * Math.PI * 2, rr = i % 2 ? r * 0.28 : r; ctx.lineTo(x + Math.cos(t) * rr, y + Math.sin(t) * rr); }
    ctx.closePath(); ctx.fill(); ctx.restore();
  }
  function dot(ctx, shape, x, y, s, color, a, glow) {
    if (glow && ADD() !== 'lighter') glow *= 0.5;
    if (shape === 'spark' || shape === 'star') { if (glow) glowDot(ctx, x, y, s * glow * 0.5, color, a * 0.5); spark(ctx, x, y, s * (shape === 'star' ? 2.2 : 1.6), color, a); return; }
    if (shape === 'bokeh') { glowDot(ctx, x, y, s * 4, color, a * 0.5); return; }
    if (glow) glowDot(ctx, x, y, s * glow, color, a * 0.6);
    ctx.globalAlpha = a; ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, s, 0, Math.PI * 2); ctx.fill(); ctx.globalAlpha = 1;
  }

  function particles(ctx, u, o = {}) {
    const c = C(), n = o.n || 60, life = o.life || 3, seed = o.seed || 1, x0 = o.x ?? 0, y0 = o.y ?? 0, w = o.w ?? F.W, h = o.h ?? 0;
    const vx = o.vx ?? 0, vy = o.vy ?? -60, sp = o.spread ?? 30, g = o.gravity || 0, size = o.size || 3, colr = o.color || c.gold, glow = o.glow ?? 0;
    ctx.save(); if (o.add !== false) ctx.globalCompositeOperation = ADD();
    for (let i = 0; i < n; i++) {
      const off = hash(seed, i) * life, tt = u + off, cyc = Math.floor(tt / life), age = tt - cyc * life, k = age / life;
      const r1 = hash(seed * 31 + cyc, i), r2 = hash(seed * 17 + cyc, i + 999), r3 = hash(seed * 7 + cyc, i + 4242);
      const px = x0 + r1 * w + (vx + (r2 - 0.5) * sp * 2) * age + Math.sin(age * 2 + i) * sp * 0.15, py = y0 + r3 * h + (vy + (r1 - 0.5) * sp) * age + 0.5 * g * age * age;
      const a = (o.fade === false ? 1 : Math.sin(Math.PI * k)) * (0.5 + 0.5 * r2);
      dot(ctx, o.shape || 'dot', px, py, size * (0.6 + 0.8 * r3), colr, a, glow);
    }
    ctx.restore();
  }

  function burst(ctx, x, y, u, o = {}) {
    const life = o.life || 1; if (u < 0 || u > life) return;
    const c = C(), n = o.n || 60, seed = o.seed || 3, sp = o.speed || 500, g = o.gravity ?? 600, size = o.size || 5, colr = o.color || c.gold, k = u / life;
    ctx.save(); ctx.globalCompositeOperation = ADD();
    for (let i = 0; i < n; i++) {
      const ang = hash(seed, i) * Math.PI * 2, v = sp * Math.sqrt(0.04 + 0.96 * hash(seed + 1, i)), d = v * u * (1 - 0.35 * k);   // 开方：速度均匀铺开成一片，不是一个圈
      const px = x + Math.cos(ang) * d, py = y + Math.sin(ang) * d + 0.5 * g * u * u;
      dot(ctx, o.shape || (i % 3 ? 'dot' : 'spark'), px, py, size * (1 - 0.5 * k) * (0.6 + 0.8 * hash(seed + 2, i)), Array.isArray(colr) ? colr[i % colr.length] : colr, (1 - k) * (1 - k), o.glow ?? 3);
    }
    ctx.restore();
  }

  const SAMPLES = {};
  function sampleText(str, o = {}) {
    const size = o.size || 140, step = o.step || 6, f = o.font || F.FONT, wt = o.weight || 800, x = o.x ?? F.W / 2, y = o.y ?? F.H / 2;
    const key = [str, size, step, f, wt, x, y, o.align].join('|'); if (SAMPLES[key]) return SAMPLES[key];
    const cv = document.createElement('canvas'), g = cv.getContext('2d', { willReadFrequently: true });
    g.font = `${wt} ${size}px ${f}`; const w = Math.ceil(g.measureText(str).width) + 20, h = Math.ceil(size * 1.4);
    cv.width = w; cv.height = h; g.font = `${wt} ${size}px ${f}`; g.textBaseline = 'middle'; g.fillStyle = '#fff'; g.fillText(str, 10, h / 2);
    const d = g.getImageData(0, 0, w, h).data, pts = [], ox = o.align === 'left' ? x - 10 : o.align === 'right' ? x - w + 10 : x - w / 2;
    for (let yy = 0; yy < h; yy += step) for (let xx = 0; xx < w; xx += step) if (d[(yy * w + xx) * 4 + 3] > 128) pts.push([ox + xx, y - h / 2 + yy]);
    return (SAMPLES[key] = pts);
  }
  function sampleImage(img, o = {}) {
    const step = o.step || 6, w = Math.round(o.w || img.naturalWidth), h = Math.round(o.h || img.naturalHeight), key = img.src + w + 'x' + h + step; if (SAMPLES[key]) return SAMPLES[key];
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const g = cv.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, w, h);
    const d = g.getImageData(0, 0, w, h).data, pts = [], th = o.threshold ?? 128, ox = (o.x ?? F.W / 2) - w / 2, oy = (o.y ?? F.H / 2) - h / 2;
    for (let yy = 0; yy < h; yy += step) for (let xx = 0; xx < w; xx += step) { const i = (yy * w + xx) * 4; if (d[i + 3] > th) pts.push([ox + xx, oy + yy, `rgb(${d[i]},${d[i + 1]},${d[i + 2]})`]); }
    return (SAMPLES[key] = pts);
  }
  function assemble(ctx, pts, u, o = {}) {
    const c = C(), at = o.at || 0, dur = o.dur || 1.6, seed = o.seed || 5, W = o.W || F.W, H = o.H || F.H, size = o.size || 2.5, colr = o.color || c.gold, glow = o.glow ?? 0;
    const hold = o.hold ?? 0.6, end = at + dur + hold; if (u < at) return;
    const fade = u > end ? clamp(1 - (u - end) / 0.6) : 1; if (fade <= 0 && !o.out) return;
    ctx.save(); ctx.globalCompositeOperation = ADD();
    const every = Math.max(1, Math.ceil(pts.length / (o.max || 2600)));
    for (let i = 0; i < pts.length; i += every) {
      const [tx, ty, pc] = pts[i], d = hash(seed, i) * dur * 0.3, k = eio(clamp((u - at - d) / (dur * 0.7)));
      let sx, sy; const r1 = hash(seed + 1, i), r2 = hash(seed + 2, i);
      if (o.from === 'center') { const a = r1 * Math.PI * 2; sx = W / 2 + Math.cos(a) * 30; sy = H / 2 + Math.sin(a) * 30; }
      else if (o.from === 'left') { sx = -40 - r1 * 300; sy = r2 * H; }
      else if (o.from === 'bottom') { sx = r1 * W; sy = H + 40 + r2 * 200; }
      else { sx = (-0.08 + 1.16 * r1) * W; sy = (-0.08 + 1.16 * r2) * H; }   // 起点均匀撒满画面
      const sw = Math.sin(k * Math.PI) * 90 * (r1 - 0.5);
      let px = lerp(sx, tx, k) + sw, py = lerp(sy, ty, k) - sw * 0.5;
      if (o.out && u > o.out[0]) { const q = eio(clamp((u - o.out[0]) / (o.out[1] - o.out[0]))), a = r2 * Math.PI * 2; px += Math.cos(a) * q * 600 * (0.5 + r1); py += Math.sin(a) * q * 600 * (0.5 + r1) - q * 200; }
      const tw = 0.75 + 0.25 * Math.sin(u * 6 + i), a = (0.35 + 0.65 * k) * tw * (o.out && u > o.out[0] ? 1 - clamp((u - o.out[0]) / (o.out[1] - o.out[0])) : fade);
      dot(ctx, 'dot', px, py, size * (k > 0.98 ? 1 : 1.2), pc || colr, a, glow ? glow * (1.2 - k * 0.6) : 0);
    }
    ctx.restore();
  }

  function flow(ctx, pts, u, o = {}) {
    if (pts.length < 2) return;
    const c = C(), seg = [], gap = o.gap || 60; let L = 0;
    for (let i = 1; i < pts.length; i++) { const l = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(l); L += l; }
    const at = d => { d = ((d % L) + L) % L; for (let i = 0; i < seg.length; i++) { if (d <= seg[i]) { const k = d / seg[i]; return [lerp(pts[i][0], pts[i + 1][0], k), lerp(pts[i][1], pts[i + 1][1], k)]; } d -= seg[i]; } return pts[pts.length - 1]; };
    const n = o.n || Math.floor(L / gap), sp = o.speed ?? 160, colr = o.color || c.gold;
    ctx.save(); if (o.add !== false) ctx.globalCompositeOperation = ADD();
    for (let i = 0; i < n; i++) { const [x, y] = at(i * L / n + u * sp); dot(ctx, o.shape || 'dot', x, y, o.size || 6, colr, o.alpha ?? 1, o.glow ?? 3); }
    ctx.restore();
  }
  function trail(ctx, pts, o = {}) {
    if (pts.length < 2) return;
    const c = C(), colr = o.color || c.gold, w = o.width || 6;
    ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (let i = 1; i < pts.length; i++) { const k = i / (pts.length - 1); ctx.strokeStyle = rgba(colr, 0.15 + 0.85 * k); ctx.lineWidth = w * (0.3 + 0.7 * k); if (o.glow !== 0) { ctx.shadowColor = colr; ctx.shadowBlur = (o.glow ?? 14) * k; } ctx.beginPath(); ctx.moveTo(pts[i - 1][0], pts[i - 1][1]); ctx.lineTo(pts[i][0], pts[i][1]); ctx.stroke(); }
    ctx.restore();
    if (o.head !== false) { const [x, y] = pts[pts.length - 1]; ctx.save(); ctx.globalCompositeOperation = 'lighter'; glowDot(ctx, x, y, w * 4, colr, 0.9); ctx.restore(); }
  }
  function rays(ctx, x, y, u, o = {}) {
    const c = C(), n = o.n || 12, len = o.len || 700, wd = o.width || 0.09, colr = o.color || c.gold, a = o.alpha ?? 0.18;
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(x, y); ctx.rotate(u * (o.spin ?? 0.05));
    for (let i = 0; i < n; i++) { ctx.rotate(Math.PI * 2 / n); const g = ctx.createLinearGradient(0, 0, len, 0); g.addColorStop(0, rgba(colr, a)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(len, -len * wd * (0.7 + 0.3 * Math.sin(u + i))); ctx.lineTo(len, len * wd * (0.7 + 0.3 * Math.sin(u + i))); ctx.closePath(); ctx.fill(); }
    ctx.restore();
  }
  function ring(ctx, x, y, u, o = {}) {
    const life = o.life || 0.8; if (u < 0 || u > life) return;
    const c = C(), k = u / life, r = lerp(o.r0 || 10, o.r1 || 260, 1 - Math.pow(1 - k, 3));
    ctx.save(); ctx.strokeStyle = rgba(o.color || c.gold, (1 - k) * 0.9); ctx.lineWidth = (o.width || 10) * (1 - k * 0.7); ctx.shadowColor = o.color || c.gold; ctx.shadowBlur = 16; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
  }
  // 分形闪电：中点位移，代数越多越碎；branch 是分叉的概率
  function bolt(r, x0, y0, x1, y1, gen, spread, out, branch, depth = 0) {
    if (gen === 0) { out.push([x0, y0, x1, y1, depth]); return; }
    const mx = (x0 + x1) / 2 + (r() - 0.5) * spread * Math.hypot(x1 - x0, y1 - y0), my = (y0 + y1) / 2 + (r() - 0.5) * spread * Math.hypot(x1 - x0, y1 - y0) * 0.5;
    bolt(r, x0, y0, mx, my, gen - 1, spread, out, branch, depth); bolt(r, mx, my, x1, y1, gen - 1, spread, out, branch, depth);
    if (r() < branch && depth < 2) { const a = Math.atan2(y1 - y0, x1 - x0) + (r() - 0.5) * 1.4, l = Math.hypot(x1 - x0, y1 - y0) * 0.6; bolt(r, mx, my, mx + Math.cos(a) * l, my + Math.sin(a) * l, gen - 2 > 0 ? gen - 2 : 1, spread, out, branch * 0.5, depth + 1); }
  }
  function lightning(ctx, x0, y0, x1, y1, o = {}) {
    const c = C(), r = rng(o.seed || 11), segs = []; bolt(r, x0, y0, x1, y1, o.gen || 7, o.spread ?? 0.22, segs, o.branch ?? 0.35);
    const colr = o.color || c.c1 || '#E8F0FF', a = o.alpha ?? 1; if (a <= 0) return;
    ctx.save(); ctx.globalAlpha *= a; ctx.lineCap = 'round'; ctx.globalCompositeOperation = 'lighter';
    for (const pass of [[o.glow ?? 26, (o.width || 4) * 3, 0.25], [8, o.width || 4, 1]]) { ctx.shadowColor = colr; ctx.shadowBlur = pass[0]; for (const [a0, b0, a1, b1, d] of segs) { ctx.strokeStyle = rgba(colr, pass[2] / (1 + d)); ctx.lineWidth = pass[1] / (1 + d * 0.8); ctx.beginPath(); ctx.moveTo(a0, b0); ctx.lineTo(a1, b1); ctx.stroke(); } }
    ctx.restore();
  }

  K.fx = { particles, burst, sampleText, sampleImage, assemble, flow, trail, rays, ring, lightning, spark, glowDot, hash };
})();
