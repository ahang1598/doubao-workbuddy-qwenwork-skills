// 积木：物理（普通脚本，挂在 window.KIT.phys）。力和运动、电路、磁场、波、分子运动、抛体、圆周运动、水槽、光路。只由时间决定。
//   arrow(ctx, x0, y0, x1, y1, o)        矢量箭头：o { color, width, head, label, labelAt 0–1, glow, dash, alpha, grow 0–1（从起点长出来） }
//   block(ctx, x, y, w, h, o)            方块（(x, y) 底边中心）：o { color, label, rot }
//   slope(ctx, x, y, w, h, o)            斜面（直角在右下，(x, y) 左下角）：o { color, angleLabel }
//   cart(ctx, x, y, s, o)                小车（(x, y) 轮子着地中点）：o { color, wheel 轮子转角, rot, load }
//   spring(ctx, x0, y0, x1, y1, o)       弹簧：o { coils, width, color }
//   wire(ctx, pts, u, o)                 导线（折线），电荷沿线流动：o { flow 速度（0 不流）, color, charge 颜色, gap }
//   battery(ctx, x, y, s, o)、bulb(ctx, x, y, s, o)、switchK(ctx, x, y, s, o)、resistor(ctx, x, y, s, o)、meter(ctx, x, y, s, o)
//       o.rot；bulb 的 o.on 0–1；switchK 的 o.closed 0–1；meter 的 o.kind 'A'/'V'、o.value
//   magnet(ctx, x, y, w, h, o)           条形磁铁：o { rot }；field(ctx, x, y, w, h, u, o) 它周围的磁感线：o { n, color, flow, reach }
//   wave(ctx, x0, y0, len, u, o)         波：o { kind 'transverse'/'longitudinal'/'standing', amp, lambda, speed, color, dots, width, mark（标一个质点） }
//   gas(ctx, x, y, w, h, u, o)           箱子里的分子热运动：o { n, speed, size, color, seed, box }
//   projectile(ctx, x0, y0, vx, vy, g, u, o)  平抛、斜抛：o { scale 像素/米, color, trail, vectors, dots 频闪点间隔 }
//   rotor(ctx, x, y, r, u, o)            圆周运动：o { omega, color, v 速度箭头, radius 半径线, trail }
//   tank(ctx, x, y, w, h, o)             水槽（(x, y) 底边中心）：o { level 0–1, color, mark（画水位线）, label }
//   ray(ctx, x0, y0, x1, y1, o)、lens(ctx, x, y, h, o)、mirror(ctx, x, y, h, o)   光线、凸透镜（o.kind 'convex'/'concave'）、平面镜
//   ruler(ctx, x0, y0, x1, y1, o)        尺寸线：o { label, color }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, rng, lerp } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 3.5, stroke: o.stroke, alpha: o.alpha });
  const label = (ctx, s, x, y, colr, size = 40) => { ctx.save(); ctx.font = `800 ${size}px ${C().nf || F.FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round'; ctx.lineWidth = Math.max(2, size / 9); ctx.strokeStyle = ST() === 'line' ? 'rgba(10,8,30,0.85)' : C().bg; ctx.strokeText(s, x, y); ctx.fillStyle = colr; ctx.fillText(s, x, y); ctx.restore(); };
  function arrow(ctx, x0, y0, x1, y1, o = {}) {
    const c = C(), colr = o.color || c.gold, w = o.width || 8, hd = o.head || w * 3.2, g = clamp(o.grow ?? 1); if (g <= 0) return;
    const ex = lerp(x0, x1, g), ey = lerp(y0, y1, g), a = Math.atan2(ey - y0, ex - x0), L = Math.hypot(ex - x0, ey - y0); if (L < 2) return;
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.strokeStyle = colr; ctx.fillStyle = colr; ctx.lineWidth = w; ctx.lineCap = 'round'; if (o.dash) ctx.setLineDash(o.dash);
    if (o.glow || ST() === 'line' || ST() === 'glow') { ctx.shadowColor = colr; ctx.shadowBlur = 14; }
    ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(ex - Math.cos(a) * hd * 0.7, ey - Math.sin(a) * hd * 0.7); ctx.stroke(); ctx.setLineDash([]);
    ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex - Math.cos(a - 0.42) * hd, ey - Math.sin(a - 0.42) * hd); ctx.lineTo(ex - Math.cos(a + 0.42) * hd, ey - Math.sin(a + 0.42) * hd); ctx.closePath(); ctx.fill();
    ctx.restore();
    if (o.label) { const k = o.labelAt ?? 1, lx = lerp(x0, ex, k) + Math.cos(a + Math.PI / 2) * 38, ly = lerp(y0, ey, k) + Math.sin(a + Math.PI / 2) * 38; label(ctx, o.label, lx, ly, colr, o.size || 40); }
  }
  function block(ctx, x, y, w = 160, h = 110, o = {}) { ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); P(ctx, g => K.shots.rr(g, -w / 2, -h, w, h, 8), o.color || C().c4 || '#8DB5E2'); if (o.label) label(ctx, o.label, 0, -h / 2, C().ink, 44); ctx.restore(); }
  function slope(ctx, x, y, w = 700, h = 320, o = {}) {
    P(ctx, g => { g.moveTo(x, y); g.lineTo(x + w, y); g.lineTo(x + w, y - h); g.closePath(); }, o.color || mix(C().c3 || '#D9922E', C().bg, 0.4));
    const a = Math.atan2(h, w); ctx.save(); ctx.strokeStyle = C().ink; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 90, -a, 0); ctx.stroke(); ctx.restore();
    if (o.angleLabel) label(ctx, o.angleLabel, x + 130, y - 30, C().ink, 36);
    return a;
  }
  function cart(ctx, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    P(ctx, g => K.shots.rr(g, -110, -96, 220, 66, 10), o.color || C().gold || '#E2574C');
    if (o.load && K.icons) K.icons.icon(ctx, o.load, 0, -140, 80);
    for (const wx of [-62, 62]) { P(ctx, g => g.arc(wx, -24, 24, 0, Math.PI * 2), '#3A3F4B'); ctx.save(); ctx.translate(wx, -24); ctx.rotate(o.wheel || 0); ctx.strokeStyle = '#B8BEC8'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-14, 0); ctx.lineTo(14, 0); ctx.moveTo(0, -14); ctx.lineTo(0, 14); ctx.stroke(); ctx.restore(); }
    ctx.restore();
  }
  function spring(ctx, x0, y0, x1, y1, o = {}) {
    const n = o.coils || 12, w = o.width || 28, a = Math.atan2(y1 - y0, x1 - x0), L = Math.hypot(x1 - x0, y1 - y0);
    ctx.save(); ctx.translate(x0, y0); ctx.rotate(a); ctx.strokeStyle = o.color || (ST() === 'line' ? C().line : '#5B6B7A'); ctx.lineWidth = 4; ctx.lineJoin = 'round'; if (ST() === 'line') { ctx.shadowColor = ctx.strokeStyle; ctx.shadowBlur = 10; }
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(L * 0.08, 0); for (let i = 0; i <= n * 2; i++) ctx.lineTo(L * 0.08 + (L * 0.84) * i / (n * 2), i % 2 ? -w / 2 : w / 2); ctx.lineTo(L, 0); ctx.stroke(); ctx.restore();
  }
  function wire(ctx, pts, u, o = {}) {
    const c = C(), colr = o.color || (ST() === 'line' ? c.line : '#3A3F4B');
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.width || 7; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; if (ST() === 'line') { ctx.shadowColor = colr; ctx.shadowBlur = 10; }
    ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); ctx.restore();
    if ((o.flow ?? 0) !== 0 && K.fx) K.fx.flow(ctx, pts, u, { speed: o.flow, color: o.charge || c.gold, size: 6, gap: o.gap || 46, glow: 3 });
  }
  function battery(ctx, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s); const ink = ST() === 'line' ? C().line : '#2F3440';
    ctx.strokeStyle = ink; ctx.lineCap = 'round'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(-10, -44); ctx.lineTo(-10, 44); ctx.stroke(); ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(14, -24); ctx.lineTo(14, 24); ctx.stroke();
    label(ctx, '+', -32, -50, C().gold || '#E2574C', 34); label(ctx, '−', 38, -50, C().c4 || '#5B9BD5', 34);
    ctx.restore();
  }
  function bulb(ctx, x, y, s = 1, o = {}) {
    const on = clamp(o.on ?? 1);
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    if (on > 0) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createRadialGradient(0, -20, 0, 0, -20, 170); g.addColorStop(0, `rgba(255,214,110,${0.6 * on})`); g.addColorStop(1, 'rgba(255,214,110,0)'); ctx.fillStyle = g; ctx.fillRect(-170, -190, 340, 340); ctx.restore(); }
    P(ctx, g => g.arc(0, -24, 44, 0, Math.PI * 2), on > 0.05 ? mix('#FFF3C4', '#FFD66E', on) : (ST() === 'line' ? 'none' : '#EEF1F5'));
    ctx.save(); ctx.strokeStyle = on > 0.05 ? '#E8892F' : '#8A8F98'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-14, 6); ctx.lineTo(-10, -30); for (let i = 0; i < 5; i++) ctx.lineTo(-8 + i * 4, i % 2 ? -36 : -26); ctx.lineTo(10, -30); ctx.lineTo(14, 6); ctx.stroke(); ctx.restore();
    P(ctx, g => K.shots.rr(g, -22, 14, 44, 30, 6), '#A7ADB8');
    ctx.restore();
  }
  function switchK(ctx, x, y, s = 1, o = {}) {
    const k = clamp(o.closed ?? 1), ink = ST() === 'line' ? C().line : '#2F3440';
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s); ctx.strokeStyle = ink; ctx.fillStyle = ink; ctx.lineWidth = 7; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.arc(-40, 0, 7, 0, Math.PI * 2); ctx.fill(); ctx.beginPath(); ctx.arc(40, 0, 7, 0, Math.PI * 2); ctx.fill();
    const a = -0.55 * (1 - k); ctx.beginPath(); ctx.moveTo(-40, 0); ctx.lineTo(-40 + Math.cos(a) * 82, Math.sin(a) * 82); ctx.stroke();
    ctx.restore();
  }
  function resistor(ctx, x, y, s = 1, o = {}) { ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s); P(ctx, g => g.rect(-50, -18, 100, 36), ST() === 'line' ? 'none' : '#FFFFFF', { stroke: ST() === 'line' ? C().line : '#2F3440' }); if (o.label) label(ctx, o.label, 0, -46, C().ink, 34); ctx.restore(); }
  function meter(ctx, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    P(ctx, g => g.arc(0, 0, 44, 0, Math.PI * 2), ST() === 'line' ? 'none' : '#FFFFFF', { stroke: ST() === 'line' ? C().line : '#2F3440' });
    label(ctx, o.kind || 'A', 0, 2, C().ink, 42); if (o.value != null) label(ctx, String(o.value), 0, 76, C().gold, 30);
    ctx.restore();
  }
  function magnet(ctx, x, y, w = 260, h = 70, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0);
    P(ctx, g => g.rect(-w / 2, -h / 2, w / 2, h), '#E2574C'); P(ctx, g => g.rect(0, -h / 2, w / 2, h), '#4A7BD0');
    label(ctx, 'N', -w / 4, 2, '#FFFFFF', h * 0.55); label(ctx, 'S', w / 4, 2, '#FFFFFF', h * 0.55);
    ctx.restore();
  }
  // 磁感线：从 N 极出发沿偶极子场追踪到 S 极
  const FIELD = {};
  function field(ctx, x, y, w, h, u, o = {}) {
    const n = o.n || 8, reach = o.reach || 1.3, key = [w, h, n, reach].join('|');
    if (!FIELD[key]) {
      const lines = [], pN = [-w / 2 + 6, 0], pS = [w / 2 - 6, 0];
      const B = (px, py) => { let bx = 0, by = 0; for (const [qx, qy, s] of [[pN[0], pN[1], 1], [pS[0], pS[1], -1]]) { const dx = px - qx, dy = py - qy, r3 = Math.pow(dx * dx + dy * dy, 1.5) + 1e-6; bx += s * dx / r3; by += s * dy / r3; } return [bx, by]; };
      for (let i = 0; i < n; i++) for (const side of [-1, 1]) {
        const a = Math.PI - side * (0.25 + 1.35 * (i + 0.5) / n); let px = pN[0] + Math.cos(a) * 20, py = pN[1] + Math.sin(a) * 20; const pts = [[px, py]];
        let out = false;
        for (let k = 0; k < 900; k++) { const [bx, by] = B(px, py), L = Math.hypot(bx, by) || 1; px += bx / L * 6; py += by / L * 6; pts.push([px, py]); if (Math.hypot(px - pS[0], py - pS[1]) < 18) break; if (Math.abs(px) > w * reach || Math.abs(py) > w * reach * 0.62) { out = true; break; } }
        if (!out) lines.push(pts);
      }
      FIELD[key] = lines;
    }
    const c = C(), colr = o.color || (ST() === 'line' ? c.line : rgba(c.ink, 0.55));
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.strokeStyle = colr; ctx.lineWidth = 3; if (ST() !== 'flat') { ctx.shadowColor = colr; ctx.shadowBlur = 8; }
    for (const pts of FIELD[key]) { ctx.beginPath(); pts.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py))); ctx.stroke(); }
    ctx.shadowBlur = 0;
    if (o.flow !== 0 && K.fx) for (const pts of FIELD[key]) K.fx.flow(ctx, pts.filter((_, i) => i % 3 === 0), u, { speed: o.flow || 80, color: c.gold, size: 4, gap: 120, glow: 2 });
    ctx.restore();
  }
  function wave(ctx, x0, y0, len, u, o = {}) {
    const c = C(), kind = o.kind || 'transverse', A = o.amp || 60, lam = o.lambda || 260, v = o.speed ?? 160, colr = o.color || c.gold, k = 2 * Math.PI / lam, w = k * v;
    ctx.save();
    if (kind === 'longitudinal') {
      const n = o.dots || 60;
      for (let i = 0; i < n; i++) { const x = x0 + len * i / (n - 1), dx = A * 0.5 * Math.sin(k * (x - x0) - w * u); ctx.fillStyle = i === o.mark ? c.gold : (ST() === 'line' ? c.line : colr); for (let j = -3; j <= 3; j++) { ctx.beginPath(); ctx.arc(x + dx, y0 + j * 22, i === o.mark ? 8 : 5, 0, Math.PI * 2); ctx.fill(); } }
      ctx.restore(); return;
    }
    const y = x => kind === 'standing' ? 2 * A * Math.sin(k * (x - x0)) * Math.cos(w * u) : A * Math.sin(k * (x - x0) - w * u);
    ctx.strokeStyle = colr; ctx.lineWidth = o.width || 6; ctx.lineCap = 'round'; if (ST() !== 'flat') { ctx.shadowColor = colr; ctx.shadowBlur = 12; }
    ctx.beginPath(); for (let x = x0; x <= x0 + len; x += 4) { x === x0 ? ctx.moveTo(x, y0 + y(x)) : ctx.lineTo(x, y0 + y(x)); } ctx.stroke(); ctx.shadowBlur = 0;
    if (o.dots) for (let i = 0; i < o.dots; i++) { const x = x0 + len * i / (o.dots - 1); ctx.fillStyle = i === o.mark ? c.gold : c.ink; ctx.beginPath(); ctx.arc(x, y0 + y(x), i === o.mark ? 11 : 6, 0, Math.PI * 2); ctx.fill(); }
    ctx.strokeStyle = rgba(c.ink, 0.25); ctx.lineWidth = 2; ctx.setLineDash([10, 8]); ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + len, y0); ctx.stroke();
    ctx.restore();
  }
  function gas(ctx, x, y, w, h, u, o = {}) {
    const c = C(), R = rng(o.seed || 12), n = o.n || 40, sp = o.speed || 220, s = o.size || 10, colr = o.color || c.c1 || '#5B9BD5';
    if (o.box !== false) P(ctx, g => g.rect(x, y, w, h), ST() === 'line' ? 'none' : rgba('#FFFFFF', 0.4));
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    const tri = v => { v = ((v % 2) + 2) % 2; return v < 1 ? v : 2 - v; };
    for (let i = 0; i < n; i++) { const a = R() * Math.PI * 2, v = sp * (0.5 + R()), px = x + s + tri(R() * 2 + Math.cos(a) * v * u / (w - 2 * s)) * (w - 2 * s), py = y + s + tri(R() * 2 + Math.sin(a) * v * u / (h - 2 * s)) * (h - 2 * s); P(ctx, g => g.arc(px, py, s, 0, Math.PI * 2), colr, { lw: 2 }); }
    ctx.restore();
  }
  function projectile(ctx, x0, y0, vx, vy, g, u, o = {}) {
    const c = C(), sc = o.scale || 60, colr = o.color || c.gold, pos = t => [x0 + vx * t * sc, y0 - (vy * t - 0.5 * g * t * t) * sc];
    if (o.trail !== false) { ctx.save(); ctx.strokeStyle = rgba(colr, 0.5); ctx.lineWidth = 4; ctx.setLineDash([12, 10]); ctx.beginPath(); for (let t = 0; t <= u; t += 0.02) { const [px, py] = pos(t); t ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); ctx.restore(); }
    if (o.dots) for (let t = 0; t <= u; t += o.dots) { const [px, py] = pos(t); P(ctx, gg => gg.arc(px, py, 9, 0, Math.PI * 2), rgba(colr, 0.45), { stroke: null }); }
    const [px, py] = pos(u); P(ctx, gg => gg.arc(px, py, 18, 0, Math.PI * 2), colr);
    if (o.vectors) { const vyt = vy - g * u; arrow(ctx, px, py, px + vx * sc * 0.4, py, { color: c.c1 || '#5B9BD5', width: 6, label: 'vx' }); arrow(ctx, px, py, px, py - vyt * sc * 0.4, { color: c.c2 || '#3E8E5E', width: 6, label: 'vy' }); }
    return [px, py];
  }
  function rotor(ctx, x, y, r, u, o = {}) {
    const c = C(), w = o.omega ?? 1.2, a = w * u + (o.phase || 0), px = x + Math.cos(a) * r, py = y + Math.sin(a) * r;
    ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.35); ctx.lineWidth = 3; ctx.setLineDash([12, 10]); ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    if (o.trail) { ctx.save(); ctx.strokeStyle = o.color || c.gold; ctx.lineWidth = 8; ctx.lineCap = 'round'; ctx.globalAlpha = 0.5; ctx.beginPath(); ctx.arc(x, y, r, a - 1.2 * Math.sign(w), a, w < 0); ctx.stroke(); ctx.restore(); }
    if (o.radius !== false) { ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(px, py); ctx.stroke(); ctx.restore(); P(ctx, g => g.arc(x, y, 8, 0, Math.PI * 2), c.ink); }
    if (o.v) arrow(ctx, px, py, px - Math.sin(a) * r * 0.6 * Math.sign(w), py + Math.cos(a) * r * 0.6 * Math.sign(w), { color: c.c1 || '#5B9BD5', width: 7, label: 'v' });
    P(ctx, g => g.arc(px, py, 22, 0, Math.PI * 2), o.color || c.gold);
    return [px, py];
  }
  function tank(ctx, x, y, w = 600, h = 300, o = {}) {
    const c = C(), lv = clamp(o.level ?? 0.5), ly = y - h * lv, colr = o.color || '#6EC6E8';
    ctx.save(); ctx.fillStyle = ST() === 'line' ? rgba(c.c1 || colr, 0.25) : rgba(colr, 0.55); ctx.fillRect(x - w / 2, ly, w, y - ly); ctx.restore();
    ctx.save(); ctx.strokeStyle = ST() === 'line' ? c.line : '#5B6B7A'; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.beginPath(); ctx.moveTo(x - w / 2, y - h - 10); ctx.lineTo(x - w / 2, y); ctx.lineTo(x + w / 2, y); ctx.lineTo(x + w / 2, y - h - 10); ctx.stroke(); ctx.restore();
    if (o.mark) { ctx.save(); ctx.strokeStyle = c.gold; ctx.lineWidth = 4; ctx.setLineDash([14, 10]); ctx.beginPath(); ctx.moveTo(x - w / 2 - 30, ly); ctx.lineTo(x + w / 2 + 30, ly); ctx.stroke(); ctx.restore(); if (o.label) label(ctx, o.label, x + w / 2 + 110, ly, c.gold, 36); }
    return ly;
  }
  function ray(ctx, x0, y0, x1, y1, o = {}) { arrow(ctx, x0, y0, x1, y1, { color: o.color || '#F6C453', width: o.width || 5, head: 18, glow: true, grow: o.grow, alpha: o.alpha }); }
  function lens(ctx, x, y, h = 360, o = {}) { const cv = o.kind !== 'concave', b = 34; P(ctx, g => { g.moveTo(x, y - h / 2); if (cv) { g.quadraticCurveTo(x + b * 2, y, x, y + h / 2); g.quadraticCurveTo(x - b * 2, y, x, y - h / 2); } else { g.lineTo(x + b, y - h / 2); g.quadraticCurveTo(x + 6, y, x + b, y + h / 2); g.lineTo(x - b, y + h / 2); g.quadraticCurveTo(x - 6, y, x - b, y - h / 2); g.closePath(); } }, rgba('#9FD3EE', 0.45), { stroke: ST() === 'line' ? C().line : '#4A7BA8' }); ctx.save(); ctx.strokeStyle = rgba(C().ink, 0.3); ctx.setLineDash([12, 10]); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x - 600, y); ctx.lineTo(x + 600, y); ctx.stroke(); ctx.restore(); }
  function mirror(ctx, x, y, h = 300, o = {}) { ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); P(ctx, g => g.rect(-6, -h / 2, 12, h), '#CFE6F5', { stroke: ST() === 'line' ? C().line : '#4A7BA8' }); ctx.strokeStyle = rgba(C().ink, 0.5); ctx.lineWidth = 2; for (let i = -h / 2; i < h / 2; i += 20) { ctx.beginPath(); ctx.moveTo(6, i); ctx.lineTo(20, i + 14); ctx.stroke(); } ctx.restore(); }
  function ruler(ctx, x0, y0, x1, y1, o = {}) { const c = C(), colr = o.color || c.dim; ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); const a = Math.atan2(y1 - y0, x1 - x0) + Math.PI / 2; for (const [px, py] of [[x0, y0], [x1, y1]]) { ctx.beginPath(); ctx.moveTo(px + Math.cos(a) * 14, py + Math.sin(a) * 14); ctx.lineTo(px - Math.cos(a) * 14, py - Math.sin(a) * 14); ctx.stroke(); } ctx.restore(); if (o.label) label(ctx, o.label, (x0 + x1) / 2 + Math.cos(a) * 34, (y0 + y1) / 2 + Math.sin(a) * 34, colr, o.size || 34); }
  K.phys = { arrow, block, slope, cart, spring, wire, battery, bulb, switchK, resistor, meter, magnet, field, wave, gas, projectile, rotor, tank, ray, lens, mirror, ruler, label };
})();
