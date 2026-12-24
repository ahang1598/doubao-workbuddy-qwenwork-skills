// 积木：标注（普通脚本，挂在 window.KIT.annot）。尺寸线、角标（含直角）、等长记号、平行记号、手绘圈、弯箭头、大括号、虚线框。
// 在任何画面上“指给观众看”：几何题、实物照片、示意图都能叠。颜色默认风格卡强调色。只由时间决定。
//   dim(ctx, x0, y0, x1, y1, label, o)    尺寸线（两头箭头加界线，字写在中间、跟线平行）：o { off（往外偏多少像素，正数在线左侧）, color, size, k 0–1（从中间往两头伸） }
//   angle(ctx, x, y, a0, a1, r, label, o) 角标（弧度，从 a0 转到 a1）：o { right（直角画小方块）, color, fill（扇形淡填色）, k 0–1 }
//   ticks(ctx, x0, y0, x1, y1, n, o)      等长记号：线段中点画 n 道短杠；o { color, len }
//   par(ctx, x0, y0, x1, y1, n, o)        平行记号：线段中点画 n 个小箭头
//   ring(ctx, x, y, rx, ry, u, o)         手绘圈（像老师用红笔圈出来）：u 秒数；o { at（开始画）, dur, color, lw, seed }
//   arrow(ctx, x0, y0, x1, y1, o)         弯箭头指过去：o { bend（-1–1）, color, lw, label（写在起点那头）, size, k 0–1 }
//   brace(ctx, x0, y0, x1, y1, label, o)  大括号（沿 (x0, y0) → (x1, y1)，尖朝这条线的左侧；反过来写两端就朝另一侧），尖上写字：o { depth, color, size, k }
//   box(ctx, x, y, w, h, u, o)            虚线框（一笔画出来）：o { at, dur, color, dash, label（框上方小字）, r（圆角） }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, clamp, lerp, sm, rng } = F;
  const C = () => F.col();
  const AC = o => o.color || C().c2 || C().gold;
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); ctx.translate(x, y); if (o.rot) ctx.rotate(o.rot); ctx.font = `${o.weight || 700} ${o.size || 28}px ${o.font || c.nf || c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.strokeStyle = rgba(c.bg, 0.9); ctx.strokeText(s, 0, 0); ctx.fillStyle = o.color || c.ink; ctx.fillText(s, 0, 0); ctx.restore(); };
  const head = (ctx, x, y, a, s, colr) => { ctx.fillStyle = colr; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - Math.cos(a - 0.42) * s, y - Math.sin(a - 0.42) * s); ctx.lineTo(x - Math.cos(a + 0.42) * s, y - Math.sin(a + 0.42) * s); ctx.closePath(); ctx.fill(); };
  function dim(ctx, x0, y0, x1, y1, label, o = {}) {
    const colr = AC(o), L = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / L, uy = (y1 - y0) / L, nx = uy, ny = -ux, off = o.off ?? 40, k = sm(clamp(o.k ?? 1)), a = [x0 + nx * off, y0 + ny * off], b = [x1 + nx * off, y1 + ny * off], m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    if (k <= 0) return; ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 2.5; ctx.setLineDash([]);
    ctx.globalAlpha *= 0.6; ctx.beginPath(); ctx.moveTo(x0 + nx * 6, y0 + ny * 6); ctx.lineTo(a[0] + nx * 12, a[1] + ny * 12); ctx.moveTo(x1 + nx * 6, y1 + ny * 6); ctx.lineTo(b[0] + nx * 12, b[1] + ny * 12); ctx.stroke(); ctx.globalAlpha /= 0.6;
    const pa = [lerp(m[0], a[0], k), lerp(m[1], a[1], k)], pb = [lerp(m[0], b[0], k), lerp(m[1], b[1], k)]; ctx.beginPath(); ctx.moveTo(...pa); ctx.lineTo(...pb); ctx.stroke(); head(ctx, pa[0], pa[1], Math.atan2(-uy, -ux), 16, colr); head(ctx, pb[0], pb[1], Math.atan2(uy, ux), 16, colr); ctx.restore();
    if (label && k > 0.6) { let rot = Math.atan2(uy, ux); if (rot > Math.PI / 2) rot -= Math.PI; if (rot < -Math.PI / 2) rot += Math.PI; ctx.save(); ctx.globalAlpha *= clamp((k - 0.6) / 0.4); txt(ctx, label, m[0] + nx * 26, m[1] + ny * 26, { rot, size: o.size || 30, color: colr }); ctx.restore(); }
  }
  function angle(ctx, x, y, a0, a1, r = 50, label = '', o = {}) {
    const colr = AC(o), k = sm(clamp(o.k ?? 1)); if (k <= 0) return; const ae = lerp(a0, a1, k);
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3;
    if (o.right) { const s = r * 0.5, u0 = [Math.cos(a0), Math.sin(a0)], u1 = [Math.cos(a1), Math.sin(a1)]; ctx.beginPath(); ctx.moveTo(x + u0[0] * s, y + u0[1] * s); ctx.lineTo(x + (u0[0] + u1[0]) * s, y + (u0[1] + u1[1]) * s); ctx.lineTo(x + u1[0] * s, y + u1[1] * s); ctx.stroke(); }
    else { if (o.fill !== false) { ctx.fillStyle = rgba(colr, 0.18); ctx.beginPath(); ctx.moveTo(x, y); ctx.arc(x, y, r, a0, ae, a1 < a0); ctx.closePath(); ctx.fill(); } ctx.beginPath(); ctx.arc(x, y, r, a0, ae, a1 < a0); ctx.stroke(); }
    ctx.restore(); if (label && k > 0.7) { const am = (a0 + a1) / 2; txt(ctx, label, x + Math.cos(am) * (r + 30), y + Math.sin(am) * (r + 30), { size: o.size || 28, color: colr }); }
  }
  function ticks(ctx, x0, y0, x1, y1, n = 1, o = {}) {
    const colr = AC(o), L = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / L, uy = (y1 - y0) / L, mx = (x0 + x1) / 2, my = (y0 + y1) / 2, len = o.len || 14;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); for (let i = 0; i < n; i++) { const d = (i - (n - 1) / 2) * 8, cx = mx + ux * d, cy = my + uy * d; ctx.moveTo(cx - uy * len, cy + ux * len); ctx.lineTo(cx + uy * len, cy - ux * len); } ctx.stroke(); ctx.restore();
  }
  function par(ctx, x0, y0, x1, y1, n = 1, o = {}) {
    const colr = AC(o), L = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / L, uy = (y1 - y0) / L, mx = (x0 + x1) / 2, my = (y0 + y1) / 2, s = o.len || 12;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.lineCap = 'round'; ctx.beginPath(); for (let i = 0; i < n; i++) { const d = (i - (n - 1) / 2) * 10, cx = mx + ux * d, cy = my + uy * d; ctx.moveTo(cx - ux * s - uy * s, cy - uy * s + ux * s); ctx.lineTo(cx, cy); ctx.lineTo(cx - ux * s + uy * s, cy - uy * s - ux * s); } ctx.stroke(); ctx.restore();
  }
  function ring(ctx, x, y, rx, ry, u = 99, o = {}) {
    const colr = o.color || '#E0412F', at = o.at ?? 0, dur = o.dur ?? 0.6, k = sm(clamp((u - at) / dur)), R = rng(o.seed || 3), wob = [R(), R(), R()].map(v => v * 0.08); if (k <= 0) return;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.lw || 6; ctx.lineCap = 'round'; ctx.globalAlpha *= 0.9; ctx.beginPath();
    const a0 = -Math.PI * 0.6, tot = Math.PI * 2.15; for (let i = 0; i <= 80 * k; i++) { const a = a0 + tot * i / 80, f = 1 + wob[0] * Math.sin(a * 2) + wob[1] * Math.cos(a * 3) + (a - a0) / tot * 0.08, px = x + Math.cos(a) * rx * f, py = y + Math.sin(a) * ry * f; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
    ctx.stroke(); ctx.restore();
  }
  function arrow(ctx, x0, y0, x1, y1, o = {}) {
    const colr = AC(o), k = clamp(o.k ?? 1), bend = o.bend ?? 0.3, mx = (x0 + x1) / 2 - (y1 - y0) * bend, my = (y0 + y1) / 2 + (x1 - x0) * bend; if (k <= 0) return;
    const q = (t2, a, b, cc) => (1 - t2) * (1 - t2) * a + 2 * (1 - t2) * t2 * b + t2 * t2 * cc, n = 40, end = Math.max(1, Math.round(n * sm(k)));
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.lw || 5; ctx.lineCap = 'round'; ctx.beginPath(); for (let i = 0; i <= end; i++) { const t2 = i / n; i ? ctx.lineTo(q(t2, x0, mx, x1), q(t2, y0, my, y1)) : ctx.moveTo(x0, y0); } ctx.stroke();
    const t2 = end / n, ex = q(t2, x0, mx, x1), ey = q(t2, y0, my, y1), px = q(t2 - 0.03, x0, mx, x1), py = q(t2 - 0.03, y0, my, y1); head(ctx, ex, ey, Math.atan2(ey - py, ex - px), 22, colr); ctx.restore();
    if (o.label) { const c = C(); ctx.save(); ctx.font = `700 ${o.size || 32}px ${c.bf}`; ctx.textAlign = x1 >= x0 ? 'right' : 'left'; ctx.textBaseline = 'middle'; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.strokeStyle = rgba(c.bg, 0.9); const lx = x0 + (x1 >= x0 ? -12 : 12); ctx.strokeText(o.label, lx, y0); ctx.fillStyle = colr; ctx.fillText(o.label, lx, y0); ctx.restore(); }
  }
  function brace(ctx, x0, y0, x1, y1, label = '', o = {}) {
    const colr = AC(o), k = sm(clamp(o.k ?? 1)), L = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / L, uy = (y1 - y0) / L, nx = uy, ny = -ux, d = o.depth ?? 26; if (k <= 0) return;
    const P2 = (s, h) => [x0 + ux * s + nx * h, y0 + uy * s + ny * h];
    ctx.save(); ctx.globalAlpha *= k; ctx.strokeStyle = colr; ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.beginPath();
    ctx.moveTo(...P2(0, 0)); ctx.quadraticCurveTo(...P2(0, d * 0.5), ...P2(d * 0.5, d * 0.5)); ctx.lineTo(...P2(L / 2 - d * 0.5, d * 0.5)); ctx.quadraticCurveTo(...P2(L / 2, d * 0.5), ...P2(L / 2, d)); ctx.quadraticCurveTo(...P2(L / 2, d * 0.5), ...P2(L / 2 + d * 0.5, d * 0.5)); ctx.lineTo(...P2(L - d * 0.5, d * 0.5)); ctx.quadraticCurveTo(...P2(L, d * 0.5), ...P2(L, 0)); ctx.stroke(); ctx.restore();
    if (label) { const [lx, ly] = P2(L / 2, d + 30); ctx.save(); ctx.globalAlpha *= k; txt(ctx, label, lx, ly, { size: o.size || 30, color: colr }); ctx.restore(); }
  }
  function box(ctx, x, y, w, h, u = 99, o = {}) {
    const colr = AC(o), at = o.at ?? 0, dur = o.dur ?? 0.6, k = sm(clamp((u - at) / dur)), r = o.r ?? 12, per = 2 * (w + h); if (k <= 0) return;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.lw || 4; ctx.setLineDash(o.dash || [14, 10]); ctx.beginPath(); ctx.roundRect ? ctx.roundRect(x, y, w, h, r) : ctx.rect(x, y, w, h);
    ctx.lineDashOffset = 0; if (k < 1) { ctx.setLineDash([per * k, per]); } ctx.stroke(); ctx.restore();
    if (o.label && k > 0.5) { const c = C(); ctx.save(); ctx.globalAlpha *= clamp((k - 0.5) * 2); ctx.font = `700 ${o.size || 28}px ${c.bf}`; ctx.textBaseline = 'bottom'; ctx.fillStyle = colr; ctx.fillText(o.label, x + 6, y - 8); ctx.restore(); }
  }
  K.annot = { dim, angle, ticks, par, ring, arrow, brace, box };
})();
