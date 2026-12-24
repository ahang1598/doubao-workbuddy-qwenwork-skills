// 积木：水墨山水（普通脚本，挂在 window.KIT.shanshui）。远山近山（淡墨到浓墨，山脚化进雾里）、主峰（带皴笔）、松树、扁舟、亭子、
// 云雾、水纹。讲古诗词意境、山水画、古代文人；配“水墨”风格卡（留白配色）。墨色默认取风格卡的 pal.ink。只由时间决定。
//   mountains(ctx, t, o)             层叠远山：o { layers 3, y（最远一层山脚）, h（山高）, gap, seed, ink, drift（每秒平移像素）, x0, x1 }
//   peak(ctx, x, y, w, h, o)         一座主峰（(x, y) 山脚中点）：o { seed, ink, cun（皴笔多少，默认 1）, alpha }
//   pine(ctx, x, y, s, o)            松树（(x, y) 树根）：o { seed, ink, lean（向右歪，弧度）, t（枝叶轻摆） }
//   boat(ctx, x, y, s, t, o)         一叶扁舟和蓑笠翁（(x, y) 船底中点）：o { ink, rod（钓竿）, ripple }
//   pavilion(ctx, x, y, s, o)        亭子（(x, y) 台基底边中点）：o { ink }
//   mist(ctx, t, o)                  飘动的云雾带：o { n, y0, y1, color（默认纸色）, alpha, speed, seed }
//   water(ctx, x0, x1, y, t, o)      水纹（几道淡墨横线）：o { ink, n, h（铺多高） }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, clamp, lerp, rng } = F;
  const C = () => F.col();
  const INK = o => o.ink || (F.look && F.look.pal && F.look.pal.ink) || '#2B2420';
  const ridge = (seed, amp) => { const R = rng(seed), fs = [[0.0024, 1], [0.0061, 0.42], [0.015, 0.16], [0.04, 0.05]].map(([f, a]) => [f * (0.8 + R() * 0.4), a, R() * 100]); return x => fs.reduce((s, [f, a, p]) => s + Math.sin(x * f + p) * a, 0) * amp; };
  function mountains(ctx, t = 0, o = {}) {
    const ink = INK(o), n = o.layers || 3, y0 = o.y ?? F.H * 0.55, hh = o.h ?? 220, gap = o.gap ?? 70, x0 = o.x0 ?? 0, x1 = o.x1 ?? F.W, drift = o.drift ?? 4;
    for (let i = 0; i < n; i++) { const f = ridge((o.seed || 5) + i * 13, hh * (0.45 + i * 0.25)), base = y0 + i * gap, dx = t * drift * (i + 1) * 0.5, a = 0.18 + 0.55 * (i / Math.max(1, n - 1)), top = base - hh * (1.2 + i * 0.3);
      const g = ctx.createLinearGradient(0, top, 0, base + 30); g.addColorStop(0, rgba(ink, a)); g.addColorStop(0.55, rgba(ink, a * 0.55)); g.addColorStop(1, rgba(ink, 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x0, base + 40); for (let x = x0; x <= x1 + 8; x += 8) ctx.lineTo(x, base - hh * 0.6 - Math.abs(f(x + dx))); ctx.lineTo(x1, base + 40); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = rgba(ink, Math.min(0.9, a * 1.3)); ctx.lineWidth = 1.5 + i; ctx.lineJoin = 'round'; ctx.beginPath(); for (let x = x0; x <= x1 + 8; x += 8) { const y = base - hh * 0.6 - Math.abs(f(x + dx)); x === x0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y); } ctx.stroke(); }
  }
  function peak(ctx, x, y, w, h, o = {}) {
    const ink = INK(o), R = rng(o.seed || 17), L = [], Rt = [], n = 14;
    for (let i = 0; i <= n; i++) { const k = i / n, half = w / 2 * Math.pow(1 - k, 0.85) * (0.85 + R() * 0.3), yy = y - h * k; L.push([x - half - (R() - 0.5) * w * 0.05 + Math.sin(k * 9) * w * 0.03, yy]); Rt.push([x + half + (R() - 0.5) * w * 0.05 + Math.sin(k * 7 + 1) * w * 0.03, yy]); }
    const path = g => { g.moveTo(L[0][0], L[0][1]); L.forEach(p => g.lineTo(p[0], p[1])); for (let i = Rt.length - 1; i >= 0; i--) g.lineTo(Rt[i][0], Rt[i][1]); g.closePath(); };
    ctx.save(); ctx.globalAlpha *= o.alpha ?? 1;
    const g = ctx.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, rgba(ink, 0.75)); g.addColorStop(0.6, rgba(ink, 0.35)); g.addColorStop(1, rgba(ink, 0)); ctx.fillStyle = g; ctx.beginPath(); path(ctx); ctx.fill();
    ctx.save(); ctx.beginPath(); path(ctx); ctx.clip(); ctx.strokeStyle = rgba(ink, 0.5); ctx.lineCap = 'round';
    for (let i = 0; i < 26 * (o.cun ?? 1); i++) { const k = R() * 0.8, side = R() > 0.5 ? 1 : -1, cx = x + side * w * 0.28 * (1 - k) * R(), cy = y - h * k, len = 18 + R() * 40; ctx.lineWidth = 1.5 + R() * 2.5; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.quadraticCurveTo(cx + side * len * 0.3, cy + len * 0.4, cx + side * len * 0.15, cy + len); ctx.stroke(); }
    ctx.restore();
    ctx.strokeStyle = rgba(ink, 0.85); ctx.lineJoin = 'round'; ctx.lineCap = 'round'; [L, Rt].forEach(side => { for (let i = 1; i < side.length; i++) { ctx.lineWidth = 1.2 + (i / side.length) * 3.5; ctx.beginPath(); ctx.moveTo(side[i - 1][0], side[i - 1][1]); ctx.lineTo(side[i][0], side[i][1]); ctx.stroke(); } });
    for (let i = 0; i < 9; i++) { const k = 0.3 + R() * 0.65, px = lerp(L[Math.round(k * n)][0], Rt[Math.round(k * n)][0], 0.2 + R() * 0.6), py = y - h * k; ctx.fillStyle = rgba(ink, 0.85); ctx.beginPath(); ctx.ellipse(px, py, 3 + R() * 3, 2 + R() * 2, R(), 0, Math.PI * 2); ctx.fill(); }   // 苔点
    ctx.restore();
  }
  function pine(ctx, x, y, s = 200, o = {}) {
    const ink = INK(o), R = rng(o.seed || 23), lean = o.lean ?? 0.15, sway = Math.sin((o.t || 0) * 0.8) * 0.02, top = [x + Math.sin(lean) * s, y - Math.cos(lean) * s];
    ctx.save(); ctx.strokeStyle = rgba(ink, 0.9); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    const mid = [lerp(x, top[0], 0.5) - s * 0.08, lerp(y, top[1], 0.5)];
    for (const [w, a] of [[s * 0.07, 0.9], [s * 0.035, 0.35]]) { ctx.lineWidth = w; ctx.strokeStyle = rgba(ink, a); ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(mid[0], mid[1], top[0], top[1]); ctx.stroke(); }
    for (let i = 0; i < 6; i++) { const k = 0.35 + i * 0.12, bx = lerp(lerp(x, mid[0], k), lerp(mid[0], top[0], k), k), by = lerp(lerp(y, mid[1], k), lerp(mid[1], top[1], k), k), dir = i % 2 ? 1 : -1, len = s * (0.42 - i * 0.05) * (0.8 + R() * 0.4), ex = bx + dir * len, ey = by - len * 0.12 + s * sway * dir;
      ctx.lineWidth = s * 0.025; ctx.strokeStyle = rgba(ink, 0.85); ctx.beginPath(); ctx.moveTo(bx, by); ctx.quadraticCurveTo((bx + ex) / 2, by + s * 0.03, ex, ey); ctx.stroke();
      // 针叶团：扇形一簇短线，下面一抹淡墨
      ctx.fillStyle = rgba(ink, 0.22); ctx.beginPath(); ctx.ellipse(ex - dir * len * 0.3, ey - s * 0.02, len * 0.45, s * 0.05, 0, 0, Math.PI * 2); ctx.fill();
      ctx.lineWidth = 1.6; ctx.strokeStyle = rgba(ink, 0.8); for (let j = 0; j < 14; j++) { const px = ex - dir * len * (0.1 + R() * 0.6), py = ey - s * 0.02; const a = -Math.PI / 2 + (R() - 0.5) * 2.2; ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px + Math.cos(a) * s * 0.06, py + Math.sin(a) * s * 0.06); ctx.stroke(); } }
    ctx.restore();
  }
  function boat(ctx, x, y, s = 160, t = 0, o = {}) {
    const ink = INK(o), bob = Math.sin(t * 1.4) * s * 0.015;
    ctx.save(); ctx.translate(x, y + bob); ctx.fillStyle = rgba(ink, 0.9); ctx.strokeStyle = rgba(ink, 0.9); ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(-s * 0.5, -s * 0.1); ctx.quadraticCurveTo(0, s * 0.08, s * 0.5, -s * 0.14); ctx.quadraticCurveTo(0, -s * 0.02, -s * 0.5, -s * 0.1); ctx.fill();
    ctx.beginPath(); ctx.ellipse(s * 0.05, -s * 0.16, s * 0.07, s * 0.09, 0, 0, Math.PI * 2); ctx.fill();   // 蓑衣
    ctx.beginPath(); ctx.moveTo(-s * 0.06, -s * 0.24); ctx.lineTo(s * 0.05, -s * 0.33); ctx.lineTo(s * 0.17, -s * 0.24); ctx.closePath(); ctx.fill();   // 斗笠
    if (o.rod !== false) { ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(s * 0.1, -s * 0.16); ctx.lineTo(s * 0.62, -s * 0.42); ctx.stroke(); ctx.lineWidth = 1; ctx.strokeStyle = rgba(ink, 0.5); ctx.beginPath(); ctx.moveTo(s * 0.62, -s * 0.42); ctx.lineTo(s * 0.66, s * 0.05); ctx.stroke(); }
    ctx.restore();
    if (o.ripple !== false) { ctx.save(); ctx.strokeStyle = rgba(ink, 0.35); ctx.lineWidth = 1.5; for (let i = 0; i < 3; i++) { const w = s * (0.5 + i * 0.25 + (t * 0.1 % 0.25)); ctx.beginPath(); ctx.moveTo(x - w, y + 6 + i * 7); ctx.lineTo(x - w * 0.6, y + 6 + i * 7); ctx.moveTo(x + w * 0.6, y + 6 + i * 7); ctx.lineTo(x + w, y + 6 + i * 7); ctx.stroke(); } ctx.restore(); }
  }
  function pavilion(ctx, x, y, s = 160, o = {}) {
    const ink = INK(o);
    ctx.save(); ctx.translate(x, y); ctx.fillStyle = rgba(ink, 0.88); ctx.strokeStyle = rgba(ink, 0.88); ctx.lineCap = 'round';
    ctx.fillRect(-s * 0.42, -s * 0.08, s * 0.84, s * 0.08);   // 台基
    ctx.lineWidth = s * 0.04; for (const px of [-0.3, 0.3]) { ctx.beginPath(); ctx.moveTo(px * s, -s * 0.08); ctx.lineTo(px * s, -s * 0.5); ctx.stroke(); }
    ctx.lineWidth = s * 0.02; ctx.beginPath(); ctx.moveTo(-s * 0.3, -s * 0.2); ctx.lineTo(s * 0.3, -s * 0.2); ctx.stroke();   // 栏杆
    ctx.beginPath(); ctx.moveTo(-s * 0.56, -s * 0.56); ctx.quadraticCurveTo(-s * 0.4, -s * 0.5, -s * 0.34, -s * 0.52); ctx.lineTo(s * 0.34, -s * 0.52); ctx.quadraticCurveTo(s * 0.4, -s * 0.5, s * 0.56, -s * 0.56); ctx.quadraticCurveTo(s * 0.3, -s * 0.62, s * 0.05, -s * 0.86); ctx.lineTo(-s * 0.05, -s * 0.86); ctx.quadraticCurveTo(-s * 0.3, -s * 0.62, -s * 0.56, -s * 0.56); ctx.fill();   // 攒尖顶，檐角起翘
    ctx.lineWidth = s * 0.02; ctx.beginPath(); ctx.moveTo(0, -s * 0.86); ctx.lineTo(0, -s * 0.97); ctx.stroke(); ctx.beginPath(); ctx.arc(0, -s * 0.98, s * 0.025, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  function mist(ctx, t = 0, o = {}) {
    const c = C(), R = rng(o.seed || 31), n = o.n || 5, y0 = o.y0 ?? F.H * 0.45, y1 = o.y1 ?? F.H * 0.8, colr = o.color || c.bg, sp = o.speed ?? 12;
    for (let i = 0; i < n; i++) { const y = lerp(y0, y1, (i + R() * 0.6) / n), w = F.W * (0.35 + R() * 0.4), h = 40 + R() * 70, x = ((R() * F.W + t * sp * (0.6 + R() * 0.8)) % (F.W + w)) - w / 2;
      const g = ctx.createRadialGradient(x, y, 0, x, y, w / 2); g.addColorStop(0, rgba(colr, (o.alpha ?? 0.75))); g.addColorStop(1, rgba(colr, 0)); ctx.save(); ctx.fillStyle = g; ctx.translate(x, y); ctx.scale(1, h / w * 2); ctx.translate(-x, -y); ctx.beginPath(); ctx.arc(x, y, w / 2, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
  }
  function water(ctx, x0, x1, y, t = 0, o = {}) {
    const ink = INK(o), R = rng(o.seed || 41), n = o.n || 9, h = o.h || 140;
    ctx.save(); ctx.strokeStyle = rgba(ink, 0.3); ctx.lineCap = 'round';
    for (let i = 0; i < n; i++) { const yy = y + (i / n) * h, w = (x1 - x0) * (0.08 + R() * 0.14), xx = x0 + ((R() * (x1 - x0) + t * 8 * (1 + i * 0.1)) % (x1 - x0)); ctx.lineWidth = 1 + i * 0.25; ctx.beginPath(); ctx.moveTo(xx, yy); ctx.quadraticCurveTo(xx + w / 2, yy - 4, xx + w, yy); ctx.stroke(); }
    ctx.restore();
  }
  K.shanshui = { mountains, peak, pine, boat, pavilion, mist, water };
})();
