// 积木：体育（普通脚本，挂在 window.KIT.sports）。场地俯视图（篮球、足球、羽毛球、排球、乒乓球、400 米跑道）、队员标记和跑位箭头、
// 球的飞行弧线、计时器和比分牌、队形。讲战术、规则、跑位、动作要领的示意。只由时间决定。
//   court(ctx, x, y, w, kind, o)        场地俯视（(x, y) 左上角，w 宽，高按比例）：kind 'basketball'/'football'/'badminton'/'volleyball'/'pingpong'/'track'；返回 { w, h, at(fx, fy) → [x, y]（0–1 的场内坐标换成屏幕坐标） }
//   player(ctx, x, y, o)                队员：o { num, team 'a'/'b', color, label, active（高亮光圈）, r }
//   run(ctx, pts, u, o)                 跑位路线：pts 屏幕点数组；o { t0, t1, color, dash, who（沿线走的队员 { num, team }）, ball（带球） }；返回当前点
//   pass(ctx, a, b, u, o)               传球：a、b 两点；o { t0, t1, arc（抛物线高度）, color }；返回球的位置
//   ball(ctx, x, y, r, kind, o)         球：kind 'basketball'/'football'/'volleyball'/'shuttle'/'pingpong'；o { rot }
//   timer(ctx, x, y, sec, o)            计时器：o { size, color, label }
//   score(ctx, x, y, a, b, o)           比分牌：o { names ['红队', '蓝队'], colors }
//   formation(ctx, cv, spots, o)        队形：cv 是 court 返回的对象，spots [[fx, fy, num], …]；o { team, k 0–1（入场） }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col();
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2.5, stroke: o.stroke, alpha: o.alpha, style: o.style });
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); ctx.font = `${o.weight || 800} ${o.size || 24}px ${o.font || c.nf || F.FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  const RATIO = { basketball: 15 / 28, football: 68 / 105, badminton: 6.1 / 13.4, volleyball: 9 / 18, pingpong: 1.525 / 2.74, track: 0.5 };
  const FLOOR = { basketball: '#D9A066', football: '#4E9A4A', badminton: '#3E8E6A', volleyball: '#E08A3C', pingpong: '#2F5FA8', track: '#C4553A' };
  function court(ctx, x, y, w = 1200, kind = 'basketball', o = {}) {
    const h = w * (RATIO[kind] || 0.55), at = (fx, fy) => [x + fx * w, y + fy * h], line = o.line || '#FFFFFF';
    P(ctx, g => g.rect(x, y, w, h), o.color || FLOOR[kind] || '#4E9A4A', { lw: 3, stroke: line, style: 'flat' });
    ctx.save(); ctx.strokeStyle = line; ctx.lineWidth = 4;
    const L = (a, b, c2, d) => { ctx.beginPath(); ctx.moveTo(x + a * w, y + b * h); ctx.lineTo(x + c2 * w, y + d * h); ctx.stroke(); };
    const arc = (cx, cy, r, a0, a1) => { ctx.beginPath(); ctx.arc(x + cx * w, y + cy * h, r * w, a0, a1); ctx.stroke(); };
    if (kind === 'basketball') { L(0.5, 0, 0.5, 1); arc(0.5, 0.5, 0.064, 0, Math.PI * 2); for (const s of [0, 1]) { const sx = s ? 1 : 0, dir = s ? -1 : 1; ctx.strokeRect(x + (s ? w * (1 - 0.207) : 0), y + h * 0.33, w * 0.207, h * 0.34); arc(sx + dir * 0.207, 0.5, 0.064, s ? Math.PI / 2 : -Math.PI / 2, s ? Math.PI * 1.5 : Math.PI / 2); ctx.beginPath(); ctx.arc(x + (s ? w - w * 0.056 : w * 0.056), y + h / 2, w * 0.24, s ? Math.PI * 0.58 : -Math.PI * 0.42, s ? Math.PI * 1.42 : Math.PI * 0.42); ctx.stroke(); } }
    else if (kind === 'football') { L(0.5, 0, 0.5, 1); arc(0.5, 0.5, 0.087, 0, Math.PI * 2); for (const s of [0, 1]) { ctx.strokeRect(x + (s ? w * (1 - 0.157) : 0), y + h * 0.2, w * 0.157, h * 0.6); ctx.strokeRect(x + (s ? w * (1 - 0.052) : 0), y + h * 0.37, w * 0.052, h * 0.26); } }
    else if (kind === 'badminton' || kind === 'volleyball' || kind === 'pingpong') { L(0.5, 0, 0.5, 1); if (kind === 'badminton') { L(0.35, 0, 0.35, 1); L(0.65, 0, 0.65, 1); L(0, 0.08, 1, 0.08); L(0, 0.92, 1, 0.92); L(0, 0.5, 0.35, 0.5); L(0.65, 0.5, 1, 0.5); } if (kind === 'volleyball') { L(0.333, 0, 0.333, 1); L(0.667, 0, 0.667, 1); } if (kind === 'pingpong') L(0, 0.5, 1, 0.5); ctx.lineWidth = 8; ctx.strokeStyle = rgba('#FFFFFF', 0.9); L(0.5, -0.04, 0.5, 1.04); }
    else if (kind === 'track') { ctx.restore(); ctx.save(); ctx.strokeStyle = line; ctx.lineWidth = 3; for (let i = 0; i <= 8; i++) { const r = h * 0.18 + i * h * 0.04; ctx.beginPath(); ctx.arc(x + w * 0.25, y + h / 2, r, Math.PI / 2, Math.PI * 1.5); ctx.lineTo(x + w * 0.75, y + h / 2 - r); ctx.arc(x + w * 0.75, y + h / 2, r, -Math.PI / 2, Math.PI / 2); ctx.closePath(); ctx.stroke(); } P(ctx, g => { const r = h * 0.17; g.arc(x + w * 0.25, y + h / 2, r, Math.PI / 2, Math.PI * 1.5); g.lineTo(x + w * 0.75, y + h / 2 - r); g.arc(x + w * 0.75, y + h / 2, r, -Math.PI / 2, Math.PI / 2); g.closePath(); }, '#4E9A4A', { stroke: null, style: 'flat' }); }
    ctx.restore();
    return { x, y, w, h, at };
  }
  function player(ctx, x, y, o = {}) {
    const c = C(), r = o.r || 30, colr = o.color || (o.team === 'b' ? (c.c1 || '#2F5FA8') : (c.c2 || c.gold || '#D9534F'));
    if (o.active) { ctx.save(); ctx.strokeStyle = rgba(c.gold || '#FFD400', 0.9); ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(x, y, r + 12, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
    P(ctx, g => g.arc(x, y, r, 0, Math.PI * 2), colr, { lw: 3, stroke: '#FFFFFF' });
    if (o.num != null) txt(ctx, String(o.num), x, y + 1, { size: r * 0.95, color: '#FFFFFF' });
    if (o.label) { ctx.save(); ctx.font = `700 22px ${c.bf || F.FONT}`; const w = ctx.measureText(o.label).width + 18; ctx.fillStyle = 'rgba(0,0,0,0.6)'; K.shots.rr(ctx, x - w / 2, y + r + 8, w, 32, 8); ctx.fill(); ctx.restore(); txt(ctx, o.label, x, y + r + 24, { size: 20, weight: 700, color: '#FFFFFF', font: c.bf }); }
  }
  function run(ctx, pts, u, o = {}) {
    const c = C(), k = sm(ramp(u, o.t0 ?? 0.3, o.t1 ?? 2.3)), colr = o.color || '#FFFFFF', n = pts.length - 1; if (n < 1) return pts[0];
    const seg = Math.min(n - 1e-6, k * n), i = Math.floor(seg), f = seg - i, cur = [lerp(pts[i][0], pts[i + 1][0], f), lerp(pts[i][1], pts[i + 1][1], f)];
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.setLineDash(o.dash || [16, 12]); ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); for (let j = 1; j <= i; j++) ctx.lineTo(pts[j][0], pts[j][1]); ctx.lineTo(cur[0], cur[1]); ctx.stroke(); ctx.setLineDash([]);
    if (k >= 0.999) { const [ax, ay] = pts[n - 1], [bx, by] = pts[n], a = Math.atan2(by - ay, bx - ax); ctx.fillStyle = colr; ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(bx - Math.cos(a - 0.45) * 22, by - Math.sin(a - 0.45) * 22); ctx.lineTo(bx - Math.cos(a + 0.45) * 22, by - Math.sin(a + 0.45) * 22); ctx.closePath(); ctx.fill(); }
    ctx.restore();
    if (o.who) player(ctx, cur[0], cur[1], { ...o.who, active: true });
    if (o.ball) ball(ctx, cur[0] + 26, cur[1] + 18, 14, o.ball);
    return cur;
  }
  function pass(ctx, a, b, u, o = {}) {
    const k = sm(ramp(u, o.t0 ?? 0.3, o.t1 ?? 1.2)), x = lerp(a[0], b[0], k), y = lerp(a[1], b[1], k) - Math.sin(k * Math.PI) * (o.arc ?? 80);
    ctx.save(); ctx.strokeStyle = rgba(o.color || '#FFFFFF', 0.6); ctx.lineWidth = 3; ctx.setLineDash([6, 8]); ctx.beginPath(); for (let j = 0; j <= 20; j++) { const s = j / 20 * k, px = lerp(a[0], b[0], s), py = lerp(a[1], b[1], s) - Math.sin(s * Math.PI) * (o.arc ?? 80); j ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); ctx.restore();
    ball(ctx, x, y, o.r || 16, o.kind || 'basketball', { rot: k * 8 });
    return [x, y];
  }
  function ball(ctx, x, y, r = 20, kind = 'basketball', o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0);
    if (kind === 'shuttle') { ctx.fillStyle = '#FFFFFF'; ctx.strokeStyle = '#999999'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(-r * 0.4, 0); ctx.lineTo(-r * 1.6, -r * 0.9); ctx.lineTo(-r * 1.6, r * 0.9); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#F2F2F2'; ctx.beginPath(); ctx.arc(0, 0, r * 0.45, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore(); return; }
    const col = { basketball: '#E07B28', football: '#FFFFFF', volleyball: '#F4E3B5', pingpong: '#FFFFFF' }[kind] || '#E07B28';
    ctx.fillStyle = col; ctx.strokeStyle = '#2A2A2A'; ctx.lineWidth = Math.max(1.5, r * 0.09); ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath(); if (kind === 'basketball') { ctx.moveTo(-r, 0); ctx.lineTo(r, 0); ctx.moveTo(0, -r); ctx.lineTo(0, r); ctx.moveTo(-r * 0.7, -r * 0.7); ctx.quadraticCurveTo(0, 0, -r * 0.7, r * 0.7); ctx.moveTo(r * 0.7, -r * 0.7); ctx.quadraticCurveTo(0, 0, r * 0.7, r * 0.7); }
    else if (kind === 'football') { ctx.fillStyle = '#2A2A2A'; for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2; ctx.moveTo(Math.cos(a) * r * 0.62 + r * 0.18, Math.sin(a) * r * 0.62); ctx.arc(Math.cos(a) * r * 0.62, Math.sin(a) * r * 0.62, r * 0.18, 0, Math.PI * 2); } ctx.moveTo(r * 0.24, 0); ctx.arc(0, 0, r * 0.24, 0, Math.PI * 2); ctx.fill(); }
    else if (kind === 'volleyball') { ctx.moveTo(0, -r); ctx.quadraticCurveTo(r * 0.3, 0, 0, r); ctx.moveTo(-r, 0); ctx.quadraticCurveTo(0, -r * 0.3, r, 0); }
    ctx.stroke(); ctx.restore();
  }
  function timer(ctx, x, y, sec, o = {}) {
    const c = C(), s = Math.max(0, sec), m = Math.floor(s / 60), ss = Math.floor(s % 60), size = o.size || 72;
    P(ctx, g => K.shots.rr(g, x - size * 1.7, y - size * 0.7, size * 3.4, size * 1.4, 14), '#111418', { lw: 2, stroke: '#333333', style: 'flat' });
    txt(ctx, `${String(m).padStart(2, '0')}:${String(ss).padStart(2, '0')}`, x, y + 2, { size, color: o.color || '#FF5D5D', font: '"DIN Alternate","SF Mono","Menlo",monospace' });
    if (o.label) txt(ctx, o.label, x, y + size * 1.05, { size: size * 0.32, weight: 700, color: c.dim, font: c.bf });
  }
  function score(ctx, x, y, a, b, o = {}) {
    const c = C(), names = o.names || ['红队', '蓝队'], cols = o.colors || [c.c2 || '#D9534F', c.c1 || '#2F5FA8'];
    P(ctx, g => K.shots.rr(g, x - 300, y - 60, 600, 120, 16), '#111418', { lw: 2, stroke: '#333333', style: 'flat' });
    [[names[0], a, -1, cols[0]], [names[1], b, 1, cols[1]]].forEach(([n, v, d, colr]) => { ctx.save(); ctx.fillStyle = colr; ctx.fillRect(x + d * 290 - (d > 0 ? 12 : 0), y - 50, 12, 100); ctx.restore(); txt(ctx, n, x + d * 190, y, { size: 30, weight: 700, color: '#FFFFFF', font: c.bf }); txt(ctx, String(v), x + d * 60, y + 2, { size: 64, color: '#FFFFFF' }); });
    txt(ctx, ':', x, y, { size: 56, color: '#888888' });
  }
  function formation(ctx, cv, spots, o = {}) {
    const k = clamp(o.k ?? 1);
    spots.forEach(([fx, fy, num], i) => { const kk = back(clamp(k * spots.length - i * 0.6)); if (kk <= 0) return; const [x, y] = cv.at(fx, fy); ctx.save(); ctx.translate(x, y); ctx.scale(kk, kk); ctx.translate(-x, -y); player(ctx, x, y, { num, team: o.team }); ctx.restore(); });
  }
  K.sports = { court, player, run, pass, ball, timer, score, formation };
})();
