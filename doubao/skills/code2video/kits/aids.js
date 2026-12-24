// 积木：教具（普通脚本，挂在 window.KIT.aids）。小学数学和科学课上的实物教具：直尺、量角器、圆规、三角板、算盘、计数棒和小棒捆、
// 十进制方块、分数条和分数圆、数轴跳跃、七巧板、钉子板。只由时间决定，画法跟风格卡走。
//   ruler(ctx, x, y, len, o)            直尺（(x, y) 左端刻度 0 的位置）：o { cm（多少厘米）, px（每厘米多少像素，默认 len/cm）, rot, mark [起, 止]（量出一段，标长度）, color }
//   protractor(ctx, x, y, r, o)         量角器（(x, y) 中心）：o { deg（量的角度，画两条边和角弧）, grow 0–1（角从 0 张开到 deg）, label }
//   compass(ctx, x, y, r, k, o)         圆规画圆：k 0–1 画了多少；o { color, tilt（圆规腿张开的样子） }
//   setsquare(ctx, x, y, s, o)          三角板（30°/60° 或 45°）：o { kind 30 / 45, rot }
//   abacus(ctx, x, y, w, h, value, o)   算盘：value 拨出的数（个位在最右）；o { rods 档数, from（拨珠动画的起始值）, k 0–1 }
//   sticks(ctx, x, y, n, o)             小棒：n 根，满十根捆成一捆；o { size, k（第几根正在放下 0–n）, color }
//   blocks(ctx, x, y, n, o)             十进制方块：百板、十条、一块；o { size, k 0–1 }
//   fraction(ctx, x, y, w, num, den, o) 分数条：den 份里涂 num 份；o { h, color, label, kind 'bar' / 'circle' }
//   numberline(ctx, x0, x1, y, o)       数轴跳跃：o { from, to, step, hops [[起, 止], …], u, t0, gap（每跳隔几秒）, color }；返回 at(v)
//   tangram(ctx, x, y, s, o)            七巧板：o { k 0–1（从散开到拼成正方形）, shape 'square' }
//   geoboard(ctx, x, y, n, gap, o)      钉子板：o { band [[i, j], …]（皮筋围的钉子）, color }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back, rng } = F;
  const C = () => F.col();
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2.5, stroke: o.stroke, alpha: o.alpha, style: o.style });
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 700} ${o.size || 24}px ${o.font || c.nf || F.FONT}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  const WOOD = '#E8C88E', PLASTIC = 'rgba(200,230,255,0.55)';
  function ruler(ctx, x, y, len = 800, o = {}) {
    const c = C(), cm = o.cm || 15, px = o.px || len / cm, h = 90;
    ctx.save(); ctx.translate(x, y); if (o.rot) ctx.rotate(o.rot);
    P(ctx, g => K.shots.rr(g, -24, -8, cm * px + 48, h, 8), o.color || WOOD, { lw: 2 });
    ctx.strokeStyle = '#3A2E22'; ctx.lineWidth = 2;
    for (let i = 0; i <= cm * 10; i++) { const xx = i * px / 10, L = i % 10 === 0 ? 34 : i % 5 === 0 ? 24 : 14; ctx.beginPath(); ctx.moveTo(xx, -8); ctx.lineTo(xx, -8 + L); ctx.stroke(); if (i % 10 === 0) txt(ctx, String(i / 10), xx, 46, { size: 22, color: '#3A2E22' }); }
    txt(ctx, 'cm', cm * px + 12, 66, { size: 18, color: '#3A2E22' });
    if (o.mark) { const [a, b] = o.mark, xa = a * px, xb = b * px; ctx.strokeStyle = c.gold; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(xa, -26); ctx.lineTo(xb, -26); ctx.stroke(); for (const xx of [xa, xb]) { ctx.beginPath(); ctx.moveTo(xx, -40); ctx.lineTo(xx, -12); ctx.stroke(); } txt(ctx, `${+(b - a).toFixed(1)} cm`, (xa + xb) / 2, -62, { size: 32, color: c.gold }); }
    ctx.restore();
  }
  function protractor(ctx, x, y, r = 300, o = {}) {
    const c = C(), deg = o.deg ?? 60, gk = clamp(o.grow ?? 1), d = deg * gk;
    ctx.save(); P(ctx, g => { g.moveTo(x + r, y); g.arc(x, y, r, 0, Math.PI, true); g.closePath(); }, PLASTIC, { lw: 2, stroke: rgba(c.ink, 0.6), style: 'flat' });
    ctx.strokeStyle = rgba(c.ink, 0.75); ctx.lineWidth = 1.6;
    for (let a = 0; a <= 180; a += 1) { const L = a % 10 === 0 ? 26 : a % 5 === 0 ? 18 : 10, rad = -a * Math.PI / 180; ctx.beginPath(); ctx.moveTo(x + Math.cos(rad) * r, y + Math.sin(rad) * r); ctx.lineTo(x + Math.cos(rad) * (r - L), y + Math.sin(rad) * (r - L)); ctx.stroke(); if (a % 30 === 0) txt(ctx, String(a), x + Math.cos(rad) * (r - 48), y + Math.sin(rad) * (r - 48), { size: 20, color: rgba(c.ink, 0.8) }); }
    ctx.restore();
    // 角：一边贴 0°，另一边转到 d°
    const rad = -d * Math.PI / 180, L = r * 1.25;
    ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + L, y); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(rad) * L, y + Math.sin(rad) * L); ctx.stroke();
    ctx.strokeStyle = c.gold; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(x, y, r * 0.3, 0, rad, true); ctx.stroke(); ctx.fillStyle = c.ink; ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    if (o.label !== false && gk > 0.05) txt(ctx, `${Math.round(d)}°`, x + Math.cos(rad / 2) * r * 0.45, y + Math.sin(rad / 2) * r * 0.45, { size: 40, color: c.gold });
  }
  function compass(ctx, x, y, r = 220, k = 1, o = {}) {
    const c = C(), a = -Math.PI / 2 + clamp(k) * Math.PI * 2, colr = o.color || c.c1 || c.gold;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(x, y, r, -Math.PI / 2, a); ctx.stroke(); ctx.restore();
    const px = x + Math.cos(a) * r, py = y + Math.sin(a) * r, hx = (x + px) / 2 + Math.cos(a - Math.PI / 2) * 10, hy = Math.min(y, py) - r * 0.95;
    ctx.save(); ctx.strokeStyle = '#7A7F8A'; ctx.lineWidth = 9; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(hx, hy); ctx.lineTo(px, py); ctx.stroke();
    ctx.fillStyle = '#3A3F4B'; ctx.beginPath(); ctx.arc(hx, hy, 14, 0, Math.PI * 2); ctx.fill(); ctx.fillRect(hx - 5, hy - 50, 10, 38); ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(px, py, 7, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    ctx.save(); ctx.fillStyle = c.ink; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  }
  function setsquare(ctx, x, y, s = 300, o = {}) {
    const c = C(), k30 = (o.kind || 30) === 30, w = s, h = k30 ? s * Math.tan(Math.PI / 6) * 1.7 : s;
    ctx.save(); ctx.translate(x, y); if (o.rot) ctx.rotate(o.rot);
    P(ctx, g => { g.moveTo(0, 0); g.lineTo(w, 0); g.lineTo(0, -h); g.closePath(); g.moveTo(w * 0.22, -h * 0.2); g.lineTo(w * 0.22, -h * 0.55); g.lineTo(w * 0.52, -h * 0.2); g.closePath(); }, PLASTIC, { lw: 2.5, stroke: rgba(c.ink, 0.65), style: 'flat' });
    ctx.restore();
  }
  function abacus(ctx, x, y, w = 600, h = 360, value = 0, o = {}) {
    const c = C(), rods = o.rods || 5, beam = y + h * 0.32, k = clamp(o.k ?? 1), from = o.from ?? value;
    P(ctx, g => K.shots.rr(g, x, y, w, h, 14), '#8B5A2B', { lw: 2, stroke: '#5C3A1A', style: 'flat' });
    ctx.save(); ctx.fillStyle = '#F4E6C8'; ctx.fillRect(x + 20, y + 20, w - 40, h - 40); ctx.fillStyle = '#8B5A2B'; ctx.fillRect(x + 20, beam - 6, w - 40, 12); ctx.restore();
    for (let i = 0; i < rods; i++) {
      const rx = x + 20 + (w - 40) * (i + 0.5) / rods, place = rods - 1 - i, dv = d => Math.floor(Math.abs(d) / Math.pow(10, place)) % 10, d0 = dv(from), d1 = dv(value), dd = d0 + (d1 - d0) * sm(k);
      ctx.save(); ctx.strokeStyle = '#6B4A2B'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(rx, y + 20); ctx.lineTo(rx, y + h - 20); ctx.stroke(); ctx.restore();
      const top = dd >= 5 ? 1 : dd > 4 ? dd - 4 : 0, bw = (w - 40) / rods * 0.62, bh = (h - 40) * 0.11;
      const yUp = beam - 6 - bh / 2 - (1 - top) * bh * 1.2; P(ctx, g => g.ellipse(rx, yUp, bw / 2, bh / 2, 0, 0, Math.PI * 2), c.c2 || '#D9534F', { lw: 2 });
      const low = dd % 5, beadsUp = Math.min(4, low + (dd >= 5 ? 0 : 0));
      for (let j = 0; j < 4; j++) { const up = j < Math.floor(beadsUp) ? 1 : j < beadsUp ? beadsUp - Math.floor(beadsUp) : 0, yy = beam + 6 + bh / 2 + j * bh * 1.08 + (1 - up) * bh * 1.6; P(ctx, g => g.ellipse(rx, yy, bw / 2, bh / 2, 0, 0, Math.PI * 2), c.c1 || '#F0AD4E', { lw: 2 }); }
      if (o.labels !== false) txt(ctx, ['个', '十', '百', '千', '万'][place] || '', rx, y + h + 30, { size: 26, color: c.dim });
    }
  }
  function sticks(ctx, x, y, n = 12, o = {}) {
    const c = C(), s = o.size || 160, colr = o.color || '#E8A33D', k = o.k ?? n, bundles = Math.floor(n / 10), ones = n % 10;
    for (let b = 0; b < bundles; b++) { const bx = x + b * s * 0.62; for (let i = 0; i < 10; i++) P(ctx, g => K.shots.rr(g, bx + i * 5 - 20, y - s, 8, s, 4), colr, { lw: 1.5 }); ctx.save(); ctx.fillStyle = c.c2 || '#D9534F'; ctx.fillRect(bx - 26, y - s * 0.55, 70, 12); ctx.restore(); }
    for (let i = 0; i < ones; i++) { const idx = bundles * 10 + i, kk = clamp(k - idx), xx = x + bundles * s * 0.62 + 40 + i * 30, yy = y - (1 - sm(kk)) * 120; if (kk <= 0) continue; ctx.save(); ctx.globalAlpha *= clamp(kk * 2); P(ctx, g => K.shots.rr(g, xx, yy - s, 9, s, 4), colr, { lw: 1.5 }); ctx.restore(); }
  }
  function blocks(ctx, x, y, n = 123, o = {}) {
    const c = C(), u = o.size || 18, k = clamp(o.k ?? 1), h100 = Math.floor(n / 100), t10 = Math.floor(n / 10) % 10, o1 = n % 10; let xx = x;
    const cube = (cx, cy, w, h, colr) => P(ctx, g => g.rect(cx, cy, w, h), colr, { lw: 1.2, stroke: shade(colr, 0.7) });
    for (let i = 0; i < h100; i++) { ctx.save(); ctx.globalAlpha *= clamp(k * 3 - i * 0.3); for (let r = 0; r < 10; r++) for (let q = 0; q < 10; q++) cube(xx + q * u, y - (r + 1) * u, u, u, c.c4 || '#8DB5E2'); ctx.restore(); xx += 10 * u + 24; }
    for (let i = 0; i < t10; i++) { ctx.save(); ctx.globalAlpha *= clamp(k * 3 - 1 - i * 0.1); for (let r = 0; r < 10; r++) cube(xx, y - (r + 1) * u, u, u, c.c3 || '#9CCB78'); ctx.restore(); xx += u + 10; }
    xx += 14; for (let i = 0; i < o1; i++) { ctx.save(); ctx.globalAlpha *= clamp(k * 3 - 2 - i * 0.1); cube(xx + (i % 3) * (u + 4), y - (Math.floor(i / 3) + 1) * (u + 4), u, u, c.c1 || '#F4B942'); ctx.restore(); }
  }
  function fraction(ctx, x, y, w = 600, num = 1, den = 4, o = {}) {
    const c = C(), h = o.h || 90, colr = o.color || c.gold;
    if (o.kind === 'circle') { const r = w / 2; for (let i = 0; i < den; i++) { const a0 = -Math.PI / 2 + i / den * Math.PI * 2, a1 = a0 + Math.PI * 2 / den; P(ctx, g => { g.moveTo(x + r, y + r); g.arc(x + r, y + r, r, a0, a1); g.closePath(); }, i < num ? colr : (c.chip || '#FFFFFF'), { lw: 3, stroke: c.ink }); } }
    else for (let i = 0; i < den; i++) P(ctx, g => g.rect(x + i * w / den, y, w / den, h), i < num ? colr : (c.chip || '#FFFFFF'), { lw: 3, stroke: c.ink });
    if (o.label !== false) { const lx = o.kind === 'circle' ? x + w / 2 : x + w + 70, ly = o.kind === 'circle' ? y + w + 60 : y + h / 2; txt(ctx, String(num), lx, ly - 30, { size: 44, color: c.ink }); ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(lx - 26, ly); ctx.lineTo(lx + 26, ly); ctx.stroke(); ctx.restore(); txt(ctx, String(den), lx, ly + 32, { size: 44, color: c.ink }); }
  }
  function numberline(ctx, x0, x1, y, o = {}) {
    const c = C(), from = o.from ?? 0, to = o.to ?? 10, step = o.step || 1, at = v => lerp(x0, x1, (v - from) / ((to - from) || 1)), u = o.u ?? 99, t0 = o.t0 ?? 0.3, gap = o.gap ?? 0.9;
    ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x0 - 20, y); ctx.lineTo(x1 + 30, y); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x1 + 46, y); ctx.lineTo(x1 + 28, y - 10); ctx.lineTo(x1 + 28, y + 10); ctx.closePath(); ctx.fillStyle = c.ink; ctx.fill(); ctx.restore();
    for (let v = from; v <= to + 1e-9; v += step) { const x = at(v); ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, y - 12); ctx.lineTo(x, y + 12); ctx.stroke(); ctx.restore(); txt(ctx, String(+v.toFixed(3)), x, y + 40, { size: 28, color: c.ink }); }
    (o.hops || []).forEach(([a, b], i) => { const k = sm(ramp(u, t0 + i * gap, t0 + i * gap + gap * 0.8)); if (k <= 0) return; const xa = at(a), xb = at(b), hgt = Math.min(140, Math.abs(xb - xa) * 0.6); ctx.save(); ctx.strokeStyle = o.color || c.gold; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); for (let j = 0; j <= 30 * k; j++) { const s = j / 30, px = lerp(xa, xb, s), py = y - Math.sin(s * Math.PI) * hgt; j ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); if (k >= 1) { const a2 = Math.atan2(y - (y - Math.sin(0.97 * Math.PI) * hgt), xb - lerp(xa, xb, 0.97)); ctx.fillStyle = o.color || c.gold; ctx.beginPath(); ctx.moveTo(xb, y - 4); ctx.lineTo(xb - Math.cos(a2 - 0.5) * 18, y - 4 - Math.sin(a2 - 0.5) * 18); ctx.lineTo(xb - Math.cos(a2 + 0.5) * 18, y - 4 - Math.sin(a2 + 0.5) * 18); ctx.closePath(); ctx.fill(); txt(ctx, (b - a > 0 ? '+' : '') + +(b - a).toFixed(3), (xa + xb) / 2, y - hgt - 26, { size: 30, color: o.color || c.gold }); } ctx.restore(); });
    return at;
  }
  // 七巧板：七块从散开的位置转到拼成正方形（边长 s）
  const TAN = [
    { p: [[0, 0], [1, 0], [0.5, 0.5]], col: 0 }, { p: [[0, 0], [0.5, 0.5], [0, 1]], col: 1 }, { p: [[1, 0], [1, 0.5], [0.75, 0.25]], col: 2 },
    { p: [[0.75, 0.25], [1, 0.5], [0.75, 0.75], [0.5, 0.5]], col: 3 }, { p: [[0.5, 0.5], [0.75, 0.75], [0.25, 0.75]], col: 4 },
    { p: [[0, 1], [0.25, 0.75], [0.75, 0.75], [0.5, 1]], col: 5 }, { p: [[1, 0.5], [1, 1], [0.5, 1]], col: 6 },
  ];
  function tangram(ctx, x, y, s = 400, o = {}) {
    const c = C(), k = sm(clamp(o.k ?? 1)), cols = [c.c1, c.c2, c.c3, c.c4, c.gold, '#8E6CC8', '#F29BB0'].map(v => v || '#8DB5E2'), R = rng(77);
    TAN.forEach((t, i) => { const dx = (R() - 0.5) * s * 1.6, dy = (R() - 0.5) * s * 0.9, rot = (R() - 0.5) * 2.4, cx = t.p.reduce((a, p) => a + p[0], 0) / t.p.length * s, cy = t.p.reduce((a, p) => a + p[1], 0) / t.p.length * s;
      ctx.save(); ctx.translate(x + cx + dx * (1 - k), y + cy + dy * (1 - k)); ctx.rotate(rot * (1 - k)); P(ctx, g => { t.p.forEach(([px, py], j) => (j ? g.lineTo(px * s - cx, py * s - cy) : g.moveTo(px * s - cx, py * s - cy))); g.closePath(); }, cols[t.col], { lw: 3, stroke: '#FFFFFF' }); ctx.restore(); });
  }
  function geoboard(ctx, x, y, n = 5, gap = 90, o = {}) {
    const c = C(); P(ctx, g => K.shots.rr(g, x - gap * 0.6, y - gap * 0.6, (n - 1) * gap + gap * 1.2, (n - 1) * gap + gap * 1.2, 16), '#D9B98A', { lw: 2, style: 'flat' });
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) P(ctx, g => g.arc(x + i * gap, y + j * gap, 8, 0, Math.PI * 2), '#6B6F78', { lw: 1, style: 'flat' });
    const b = o.band || []; if (b.length > 1) { ctx.save(); ctx.strokeStyle = o.color || c.c2 || '#D9534F'; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.beginPath(); b.forEach(([i, j], q) => (q ? ctx.lineTo(x + i * gap, y + j * gap) : ctx.moveTo(x + i * gap, y + j * gap))); ctx.closePath(); ctx.stroke(); ctx.restore(); }
  }
  K.aids = { ruler, protractor, compass, setsquare, abacus, sticks, blocks, fraction, numberline, tangram, geoboard };
})();
