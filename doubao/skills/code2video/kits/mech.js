// 积木：机械（普通脚本，挂在 window.KIT.mech）。齿轮和齿轮组（咬合转动）、杠杆（支点、力臂、重物）、滑轮组、
// 四冲程内燃机（活塞、曲轴、进排气门、火花塞，按冲程动）、传送带。讲简单机械、热机、传动比。只由时间决定，画法跟风格卡走。
//   gear(ctx, x, y, r, teeth, angle, o)  齿轮：o { color, hole（中心孔）, label }
//   gears(ctx, list, u, o)               齿轮组：list [{ x, y, r, teeth }]，第一个转速 o.speed（圈/秒），后面的按齿数自动反向咬合；返回各自角度
//   lever(ctx, x, y, len, pivot, ang, o) 杠杆：(x, y) 支点位置，len 杆长，pivot 0–1 支点在杆上的位置，ang 倾角；o { left / right（两端挂的东西：{ label, w 重 }）, arms（标力臂） }
//   pulley(ctx, x, y, r, o)              定滑轮或动滑轮：o { kind 'fixed'/'moving', rope 绳子往下拉的长度, load（挂的物体文字）, k 0–1（拉起来） }
//   engine(ctx, x, y, s, u, o)           四冲程内燃机剖面：o { rpm（每分钟几圈，默认 20，慢放）, labels（写冲程名） }；返回当前冲程名
//   conveyor(ctx, x, y, w, t, o)         传送带：o { speed, items（带上放几个箱子） }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp } = F;
  const C = () => F.col();
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2.5, stroke: o.stroke, alpha: o.alpha, style: o.style });
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); ctx.font = `${o.weight || 800} ${o.size || 28}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  function gear(ctx, x, y, r = 120, teeth = 16, angle = 0, o = {}) {
    const c = C(), colr = o.color || c.c4 || '#8DB5E2', depth = Math.min(r * 0.18, 26), n = teeth * 4;
    P(ctx, g => { for (let i = 0; i <= n; i++) { const a = angle + i / n * Math.PI * 2, k = i % 4, rr = k === 1 || k === 2 ? r : r - depth; i ? g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr) : g.moveTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } g.closePath(); if (o.hole !== false) { g.moveTo(x + r * 0.18, y); g.arc(x, y, r * 0.18, 0, Math.PI * 2, true); } }, colr, { lw: 2.5 });
    ctx.save(); ctx.strokeStyle = rgba(shade(colr, 0.6), 0.6); ctx.lineWidth = 3; for (let i = 0; i < 4; i++) { const a = angle + i * Math.PI / 2; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r * 0.25, y + Math.sin(a) * r * 0.25); ctx.lineTo(x + Math.cos(a) * (r - depth - 8), y + Math.sin(a) * (r - depth - 8)); ctx.stroke(); } ctx.restore();
    if (o.label) txt(ctx, o.label, x, y + r + 34, { size: 26 });
  }
  function gears(ctx, list, u, o = {}) {
    const sp = o.speed ?? 0.15, angles = []; let a0 = u * sp * Math.PI * 2;
    list.forEach((g, i) => { let a; if (i === 0) a = a0; else { const p = list[i - 1], pa = angles[i - 1], ratio = p.teeth / g.teeth, dir = Math.atan2(g.y - p.y, g.x - p.x); a = -(pa - dir) * ratio + dir + Math.PI + Math.PI / g.teeth; } angles.push(a); gear(ctx, g.x, g.y, g.r, g.teeth, a, { color: g.color || [C().c4, C().c1, C().c3, C().c2][i % 4], label: g.label }); });
    return angles;
  }
  function lever(ctx, x, y, len = 800, pivot = 0.5, ang = 0, o = {}) {
    const c = C(), lx = -len * pivot, rx = len * (1 - pivot);
    P(ctx, g => { g.moveTo(x, y); g.lineTo(x - 40, y + 70); g.lineTo(x + 40, y + 70); g.closePath(); }, c.c3 || '#9CCB78', { lw: 2.5 });
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); P(ctx, g => K.shots.rr(g, lx, -12, len, 24, 10), '#B98A5B', { lw: 2.5 });
    const hang = (px, item) => { if (!item) return; const w = 60 + (item.w || 1) * 20; ctx.save(); ctx.translate(px, 12); ctx.rotate(-ang); ctx.strokeStyle = c.ink; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, 50); ctx.stroke(); P(ctx, g => K.shots.rr(g, -w / 2, 50, w, w * 0.8, 8), c.c4 || '#8DB5E2', { lw: 2 }); if (item.label) txt(ctx, item.label, 0, 50 + w * 0.4, { size: 26 }); ctx.restore(); };
    hang(lx + 30, o.left); hang(rx - 30, o.right);
    if (o.arms) { ctx.strokeStyle = c.gold; ctx.lineWidth = 3; ctx.setLineDash([8, 6]); ctx.beginPath(); ctx.moveTo(lx + 30, -40); ctx.lineTo(0, -40); ctx.moveTo(0, -60); ctx.lineTo(rx - 30, -60); ctx.stroke(); ctx.setLineDash([]); txt(ctx, o.arms[0] || 'L₁', (lx + 30) / 2, -64, { size: 26, color: c.gold }); txt(ctx, o.arms[1] || 'L₂', (rx - 30) / 2, -84, { size: 26, color: c.gold }); }
    ctx.restore();
  }
  function pulley(ctx, x, y, r = 60, o = {}) {
    const c = C(), k = clamp(o.k ?? 0), rope = o.rope ?? 260, moving = o.kind === 'moving', lift = k * rope * (moving ? 0.5 : 1);
    ctx.save(); ctx.strokeStyle = '#7A6A55'; ctx.lineWidth = 5;
    if (moving) { ctx.beginPath(); ctx.moveTo(x - r, y - 220); ctx.lineTo(x - r, y - lift); ctx.arc(x, y - lift, r, Math.PI, 0, true); ctx.lineTo(x + r, y - 260 + rope * k); ctx.stroke(); }
    else { ctx.beginPath(); ctx.moveTo(x - r, y + 200 - lift); ctx.lineTo(x - r, y); ctx.arc(x, y, r, Math.PI, 0); ctx.lineTo(x + r, y + rope * 0.4 + lift); ctx.stroke(); ctx.strokeStyle = c.ink; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - 140); ctx.stroke(); ctx.fillStyle = c.ink; ctx.fillRect(x - 120, y - 150, 240, 14); }
    ctx.restore();
    const py = moving ? y - lift : y; P(ctx, g => g.arc(x, py, r, 0, Math.PI * 2), c.c4 || '#8DB5E2', { lw: 3 }); P(ctx, g => g.arc(x, py, r * 0.2, 0, Math.PI * 2), c.ink, { lw: 2 });
    const ly = moving ? py + r + 80 : y + 200 - lift + 40; P(ctx, g => K.shots.rr(g, (moving ? x : x - r) - 55, ly - 40, 110, 90, 10), c.c3 || '#9CCB78', { lw: 2.5 }); if (o.load) txt(ctx, o.load, moving ? x : x - r, ly + 5, { size: 26 });
    if (moving) { ctx.save(); ctx.strokeStyle = '#7A6A55'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x, py + r * 0.2); ctx.lineTo(x, ly - 40); ctx.stroke(); ctx.restore(); }
  }
  const STROKES = ['吸气冲程', '压缩冲程', '做功冲程', '排气冲程'];
  function engine(ctx, x, y, s = 1, u = 0, o = {}) {
    const c = C(), rpm = o.rpm ?? 20, ang = u * rpm / 60 * Math.PI * 2, cyc = (ang / (Math.PI * 4)) % 1, stroke = Math.floor(cyc * 4), R = 70 * s, L = 220 * s, cx = x, crankY = y + 160 * s;
    const pinX = cx + Math.sin(ang) * R, pinY = crankY - Math.cos(ang) * R, pistonY = pinY - Math.sqrt(L * L - (pinX - cx) ** 2);
    const cw = 200 * s, top = y - 300 * s;
    P(ctx, g => { g.rect(cx - cw / 2 - 20 * s, top, 20 * s, 380 * s); g.rect(cx + cw / 2, top, 20 * s, 380 * s); g.rect(cx - cw / 2 - 20 * s, top - 20 * s, cw + 40 * s, 20 * s); }, '#8A8F98', { lw: 2 });
    const gas = stroke === 2 && cyc * 4 - 2 < 0.25 ? '#FFB347' : stroke === 0 ? 'rgba(120,190,255,0.35)' : stroke === 1 ? 'rgba(120,190,255,0.6)' : stroke === 3 ? 'rgba(140,140,140,0.45)' : 'rgba(255,160,80,0.4)';
    ctx.save(); ctx.fillStyle = gas; ctx.fillRect(cx - cw / 2, top, cw, pistonY - 20 * s - top); ctx.restore();
    P(ctx, g => K.shots.rr(g, cx - cw / 2 + 4, pistonY - 40 * s, cw - 8, 70 * s, 8), '#B9BEC7', { lw: 2.5 });
    ctx.save(); ctx.strokeStyle = '#5A5F68'; ctx.lineWidth = 16 * s; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(cx, pistonY); ctx.lineTo(pinX, pinY); ctx.stroke(); ctx.lineWidth = 22 * s; ctx.beginPath(); ctx.moveTo(cx, crankY); ctx.lineTo(pinX, pinY); ctx.stroke(); ctx.restore();
    P(ctx, g => g.arc(cx, crankY, 34 * s, 0, Math.PI * 2), '#5A5F68', { lw: 2 });
    const vIn = stroke === 0 ? 1 : 0, vEx = stroke === 3 ? 1 : 0;
    for (const [side, open, lab] of [[-1, vIn, '进气门'], [1, vEx, '排气门']]) { const vx = cx + side * cw * 0.28, vy = top + open * 26 * s; ctx.save(); ctx.strokeStyle = '#4A4F58'; ctx.lineWidth = 8 * s; ctx.beginPath(); ctx.moveTo(vx, vy - 70 * s); ctx.lineTo(vx, vy); ctx.stroke(); ctx.fillStyle = '#4A4F58'; ctx.fillRect(vx - 28 * s, vy - 6 * s, 56 * s, 12 * s); ctx.restore(); if (o.labels !== false) txt(ctx, lab, vx + side * 70 * s, top - 60 * s, { size: 22 * s, color: open ? c.gold : c.dim }); }
    if (stroke === 2 && cyc * 4 - 2 < 0.12) { ctx.save(); ctx.fillStyle = '#FFE066'; for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; ctx.beginPath(); ctx.moveTo(cx, top + 14 * s); ctx.lineTo(cx + Math.cos(a) * 40 * s, top + 14 * s + Math.sin(a) * 30 * s); ctx.lineTo(cx + Math.cos(a + 0.3) * 14 * s, top + 14 * s + Math.sin(a + 0.3) * 10 * s); ctx.fill(); } ctx.restore(); }
    if (o.labels !== false) txt(ctx, STROKES[stroke], cx, crankY + 120 * s, { size: 40 * s, color: c.gold });
    return STROKES[stroke];
  }
  function conveyor(ctx, x, y, w = 900, t = 0, o = {}) {
    const c = C(), sp = o.speed ?? 80, r = 34;
    P(ctx, g => K.shots.rr(g, x, y - r, w, r * 2, r), '#3A3F4B', { lw: 2 });
    for (const xx of [x + r, x + w - r]) P(ctx, g => g.arc(xx, y, r * 0.7, 0, Math.PI * 2), '#8A8F98', { lw: 2 });
    ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,0.25)'; ctx.lineWidth = 3; for (let k = 0; k < w; k += 60) { const xx = x + ((k + t * sp) % w); ctx.beginPath(); ctx.moveTo(xx, y - r + 4); ctx.lineTo(xx, y - r + 14); ctx.stroke(); } ctx.restore();
    for (let i = 0; i < (o.items ?? 3); i++) { const xx = x + ((i * w / (o.items ?? 3) + t * sp) % (w - 100)) + 20; P(ctx, g => K.shots.rr(g, xx, y - r - 80, 90, 80, 6), c.c3 || '#D9922E', { lw: 2 }); }
  }
  K.mech = { gear, gears, lever, pulley, engine, conveyor };
})();
