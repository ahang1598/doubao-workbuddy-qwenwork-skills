// 积木：天文（普通脚本，挂在 window.KIT.astro）。太阳、行星、轨道、太阳系、月相、地轴和四季、日月食、星座、彗星、银河。只由时间决定，画法跟风格卡走。
//   sun(ctx, x, y, r, o)                 太阳（带日冕光晕）：o { t, color, glow 0–1, rays（线框风格画光芒） }
//   planet(ctx, x, y, r, name, o)        行星：name 'mercury'/'venus'/'earth'/'mars'/'jupiter'/'saturn'/'uranus'/'neptune'/'moon'；
//                                        o { t（自转）, label（写名字，true 用中文名）, shade（背光暗面 0–1，默认 0.55）, light [x, y]（光从哪来） }
//   orbit(ctx, cx, cy, rx, ry, o)        轨道：o { color, dash, width, tilt（旋转角）, alpha }；返回 at(角度) → [x, y]
//   solar(ctx, cx, cy, u, o)             太阳系俯视：o { scale, speed, planets（名字数组，默认八大行星）, labels, tilt 0–1（压扁成斜视） }
//   moonPhase(ctx, x, y, r, phase, o)    月相：phase 0 新月 → 0.5 满月 → 1 新月；o { color, dark, label }
//   phases(ctx, cx, cy, R, u, o)         月相一圈：地球在中间、月亮绕行，外圈画八个月相
//   earthTilt(ctx, x, y, r, o)           地球侧视：地轴倾斜 23.5°、赤道、晨昏线；o { tilt, t（自转）, day（光从左还是右 1/-1）, labels }
//   seasons(ctx, cx, cy, R, u, o)        四季：地球绕太阳公转一圈，地轴方向不变，四个位置标春分、夏至、秋分、冬至
//   eclipse(ctx, x0, y, len, kind, u, o) 日食/月食示意：kind 'solar'/'lunar'；太阳、月亮、地球排成一线，本影半影锥
//   stars(ctx, t, o)                     星空：o { n, seed, area [x, y, w, h], twinkle, color }
//   constellation(ctx, name, x, y, s, o) 星座连线：name 'bigdipper'（北斗）/'orion'（猎户）/'cassiopeia'（仙后）；o { u（连线画到哪 0–1）, label }
//   comet(ctx, x, y, ang, len, o)        彗星：o { color, t }
//   galaxy(ctx, x, y, r, t, o)           旋涡星系：o { arms, color, n }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, rng, lerp } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 3, stroke: o.stroke, alpha: o.alpha });
  const circ = (x, y, r) => g => g.arc(x, y, r, 0, Math.PI * 2);
  const label = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); ctx.font = `700 ${o.size || 30}px ${c.bf || F.FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.shadowColor = rgba(c.bg || '#000000', 0.8); ctx.shadowBlur = 8; ctx.fillText(s, x, y); ctx.restore(); };
  const NAMES = { mercury: '水星', venus: '金星', earth: '地球', mars: '火星', jupiter: '木星', saturn: '土星', uranus: '天王星', neptune: '海王星', moon: '月球', sun: '太阳' };
  const COLS = { mercury: ['#A8A29A', '#7D776F'], venus: ['#E8C98A', '#C9A15E'], earth: ['#3E7FC1', '#5FA35A'], mars: ['#D2643A', '#9E4224'], jupiter: ['#D9B48A', '#B07A4F'], saturn: ['#E6CF97', '#BFA06A'], uranus: ['#9FD8DF', '#76B9C4'], neptune: ['#4F74D9', '#3452A8'], moon: ['#D8D5CE', '#A9A59C'] };

  function sun(ctx, x, y, r = 80, o = {}) {
    const c = C(), colr = o.color || '#FFC93C', t = o.t || 0, gl = o.glow ?? 1;
    ctx.save();
    if (gl > 0) { const g = ctx.createRadialGradient(x, y, r * 0.6, x, y, r * (2.6 + 0.08 * Math.sin(t * 1.3))); g.addColorStop(0, rgba(colr, 0.55 * gl)); g.addColorStop(0.4, rgba(colr, 0.18 * gl)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.fillRect(x - r * 3, y - r * 3, r * 6, r * 6); }
    ctx.restore();
    if (ST() === 'line' || o.rays) { ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.shadowColor = colr; ctx.shadowBlur = 12; for (let i = 0; i < 16; i++) { const a = i / 16 * Math.PI * 2 + t * 0.1; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r * 1.2, y + Math.sin(a) * r * 1.2); ctx.lineTo(x + Math.cos(a) * r * (1.45 + 0.08 * Math.sin(t * 2 + i)), y + Math.sin(a) * r * (1.45 + 0.08 * Math.sin(t * 2 + i))); ctx.stroke(); } ctx.restore(); }
    ctx.save(); const g2 = ctx.createRadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r); g2.addColorStop(0, '#FFF6C9'); g2.addColorStop(0.6, colr); g2.addColorStop(1, shade(colr, 0.85)); ctx.fillStyle = ST() === 'line' ? rgba(colr, 0.25) : g2; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); if (ST() === 'line') { ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.shadowColor = colr; ctx.shadowBlur = 14; ctx.stroke(); } ctx.restore();
    if (o.label) label(ctx, o.label === true ? '太阳' : o.label, x, y + r + 34, { size: o.size || 32, color: c.ink });
  }
  // 行星：底色、条纹或大陆、背光暗面、光环
  function planet(ctx, x, y, r, name = 'earth', o = {}) {
    const c = C(), [c1, c2] = COLS[name] || [c.c1 || '#7FA6D9', c.c2 || '#4E74A8'], t = o.t || 0, st = ST();
    const L = o.light || null, la = L ? Math.atan2(L[1] - y, L[0] - x) : Math.PI;
    if (name === 'saturn') ringHalf(ctx, x, y, r, c1, false);
    ctx.save(); ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
    if (st === 'line') { ctx.fillStyle = rgba(c1, 0.18); ctx.fill(); ctx.strokeStyle = c1; ctx.lineWidth = 2.5; ctx.shadowColor = c1; ctx.shadowBlur = 12; ctx.stroke(); ctx.shadowBlur = 0; }
    else { ctx.fillStyle = c1; ctx.fill(); }
    ctx.clip();
    if (name === 'earth') { // 简化的大陆：几块绿斑跟着自转平移
      ctx.fillStyle = st === 'line' ? rgba(c2, 0.5) : c2; const R = rng(7);
      for (let i = 0; i < 7; i++) { const px = x - r + ((R() * 2 * r + t * r * 0.25) % (2.6 * r)) - 0.3 * r, py = y + (R() - 0.5) * 1.4 * r, rx = r * (0.18 + R() * 0.25), ry = r * (0.1 + R() * 0.2); ctx.beginPath(); ctx.ellipse(px, py, rx, ry, R() * 3, 0, Math.PI * 2); ctx.fill(); }
      ctx.fillStyle = 'rgba(255,255,255,0.55)'; ctx.beginPath(); ctx.ellipse(x, y - r * 0.92, r * 0.5, r * 0.14, 0, 0, Math.PI * 2); ctx.fill();
    } else if (name === 'jupiter' || name === 'saturn') {
      for (let i = -4; i <= 4; i++) { ctx.fillStyle = i % 2 ? rgba(c2, 0.55) : rgba('#FFFFFF', 0.12); ctx.fillRect(x - r, y + i * r * 0.21 - r * 0.07, r * 2, r * 0.14); }
      if (name === 'jupiter') { ctx.fillStyle = rgba('#B4523A', 0.85); ctx.beginPath(); ctx.ellipse(x + r * 0.3 + Math.sin(t * 0.3) * r * 0.1, y + r * 0.3, r * 0.2, r * 0.11, 0, 0, Math.PI * 2); ctx.fill(); }
    } else if (name === 'mars' || name === 'mercury' || name === 'moon') {
      const R = rng(name.length * 13); for (let i = 0; i < 9; i++) { ctx.fillStyle = rgba(c2, 0.6); ctx.beginPath(); ctx.arc(x + (R() - 0.5) * 1.6 * r, y + (R() - 0.5) * 1.6 * r, r * (0.06 + R() * 0.12), 0, Math.PI * 2); ctx.fill(); }
      if (name === 'mars') { ctx.fillStyle = 'rgba(255,255,255,0.7)'; ctx.beginPath(); ctx.ellipse(x, y - r * 0.95, r * 0.35, r * 0.1, 0, 0, Math.PI * 2); ctx.fill(); }
    } else { const g = ctx.createLinearGradient(x, y - r, x, y + r); g.addColorStop(0, rgba('#FFFFFF', 0.2)); g.addColorStop(1, rgba(c2, 0.5)); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2); }
    // 背光暗面：光从 la 方向来
    const sh = o.shade ?? 0.55; if (sh > 0) { const gx = x - Math.cos(la) * r * 0.9, gy = y - Math.sin(la) * r * 0.9, g = ctx.createRadialGradient(x + Math.cos(la) * r * 0.6, y + Math.sin(la) * r * 0.6, r * 0.2, gx, gy, r * 1.6); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,10,${sh})`); ctx.fillStyle = g; ctx.fillRect(x - r, y - r, r * 2, r * 2); }
    ctx.restore();
    if (st === 'paper' || st === 'flat') { ctx.save(); ctx.strokeStyle = st === 'paper' ? 'rgba(40,25,20,0.25)' : shade(c1, 0.7); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
    if (name === 'saturn') ringHalf(ctx, x, y, r, c1, true);
    if (o.label) label(ctx, o.label === true ? (NAMES[name] || name) : o.label, x, y + r + 30, { size: o.size || 28 });
  }
  function ringHalf(ctx, x, y, r, colr, front) { ctx.save(); ctx.strokeStyle = rgba(colr, 0.85); ctx.lineWidth = r * 0.16; ctx.beginPath(); ctx.ellipse(x, y, r * 1.9, r * 0.5, -0.25, front ? 0 : Math.PI, front ? Math.PI : Math.PI * 2); ctx.stroke(); ctx.strokeStyle = rgba('#FFFFFF', 0.35); ctx.lineWidth = r * 0.04; ctx.beginPath(); ctx.ellipse(x, y, r * 1.6, r * 0.42, -0.25, front ? 0 : Math.PI, front ? Math.PI : Math.PI * 2); ctx.stroke(); ctx.restore(); }
  function orbit(ctx, cx, cy, rx, ry = rx, o = {}) {
    const c = C(), tilt = o.tilt || 0; ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.strokeStyle = o.color || rgba(c.ink, 0.35); ctx.lineWidth = o.width || 2; ctx.setLineDash(o.dash === false ? [] : (o.dash || [8, 10])); ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, tilt, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    return a => { const px = Math.cos(a) * rx, py = Math.sin(a) * ry; return [cx + px * Math.cos(tilt) - py * Math.sin(tilt), cy + px * Math.sin(tilt) + py * Math.cos(tilt)]; };
  }
  // 太阳系：轨道半径按名次排开（不按真实比例，片尾注明示意），周期按真实比例放慢
  const PER = { mercury: 0.24, venus: 0.62, earth: 1, mars: 1.88, jupiter: 11.9, saturn: 29.5, uranus: 84, neptune: 165 };
  const SIZE = { mercury: 0.38, venus: 0.95, earth: 1, mars: 0.53, jupiter: 2.2, saturn: 1.9, uranus: 1.4, neptune: 1.35 };
  function solar(ctx, cx, cy, u, o = {}) {
    const names = o.planets || ['mercury', 'venus', 'earth', 'mars', 'jupiter', 'saturn', 'uranus', 'neptune'], s = o.scale || 1, sq = 1 - 0.65 * (o.tilt ?? 0.55), sp = o.speed ?? 0.6;
    const R0 = 150 * s, dR = 82 * s;
    names.forEach((n, i) => orbit(ctx, cx, cy, R0 + i * dR, (R0 + i * dR) * sq, { alpha: 0.8 }));
    const items = names.map((n, i) => { const a = -Math.PI / 2 + (i * 0.9) + u * sp * Math.PI * 2 / Math.sqrt(PER[n] || 1) / 4; return { n, a, x: cx + Math.cos(a) * (R0 + i * dR), y: cy + Math.sin(a) * (R0 + i * dR) * sq, r: 14 * s * (SIZE[n] || 1) }; });
    for (const p of items.filter(p => p.y < cy)) planet(ctx, p.x, p.y, p.r, p.n, { light: [cx, cy], label: o.labels ? true : false, size: 22 * s, t: u });
    sun(ctx, cx, cy, 70 * s, { t: u });
    for (const p of items.filter(p => p.y >= cy)) planet(ctx, p.x, p.y, p.r, p.n, { light: [cx, cy], label: o.labels ? true : false, size: 22 * s, t: u });
    return items;
  }
  function moonPhase(ctx, x, y, r, phase, o = {}) {
    const c = C(), lit = o.color || '#F4EBD0', dark = o.dark || mix(c.bg || '#101020', '#000000', 0.3), p = ((phase % 1) + 1) % 1;
    ctx.save(); ctx.fillStyle = dark; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = rgba(lit, 0.35); ctx.lineWidth = 2; ctx.stroke();
    // 亮面：半个圆加一个椭圆（凸月加、眉月减）
    const right = p < 0.5, k = Math.cos(p * Math.PI * 2);   // 1 新月 → -1 满月
    ctx.fillStyle = lit; ctx.beginPath();
    ctx.arc(x, y, r, -Math.PI / 2, Math.PI / 2, !right);
    ctx.ellipse(x, y, Math.abs(k) * r, r, 0, Math.PI / 2, -Math.PI / 2, (k > 0) === right);
    ctx.fill(); ctx.restore();
    if (o.label) label(ctx, o.label, x, y + r + 28, { size: o.size || 26 });
  }
  const PHASE_NAMES = ['新月', '蛾眉月', '上弦月', '盈凸月', '满月', '亏凸月', '下弦月', '残月'];
  function phases(ctx, cx, cy, R, u, o = {}) {
    const c = C(), sp = o.speed ?? 0.12, a = -u * sp * Math.PI * 2;
    planet(ctx, cx, cy, R * 0.22, 'earth', { light: [cx - R * 3, cy], t: u });
    orbit(ctx, cx, cy, R * 0.6, R * 0.6, { alpha: 0.7 });
    const mx = cx + Math.cos(a) * R * 0.6, my = cy + Math.sin(a) * R * 0.6; planet(ctx, mx, my, R * 0.07, 'moon', { light: [cx - R * 3, cy] });
    for (let i = 0; i < 8; i++) { const b = Math.PI - i / 8 * Math.PI * 2, x = cx + Math.cos(b) * R, y = cy + Math.sin(b) * R; moonPhase(ctx, x, y, R * 0.085, i / 8, { label: o.labels === false ? null : PHASE_NAMES[i], size: 22 }); }
    ctx.save(); ctx.fillStyle = rgba('#FFF3C4', 0.85); ctx.font = `700 26px ${c.bf || F.FONT}`; ctx.textAlign = 'center'; ctx.fillText('← 阳光', cx - R * 1.25, cy - R * 0.05); ctx.restore();
  }
  function earthTilt(ctx, x, y, r, o = {}) {
    const c = C(), tilt = (o.tilt ?? 23.5) * Math.PI / 180, day = o.day ?? 1;
    planet(ctx, x, y, r, 'earth', { light: [x - day * r * 5, y], t: o.t || 0, shade: 0.7 });
    ctx.save(); ctx.translate(x, y); ctx.rotate(tilt);
    ctx.strokeStyle = c.gold; ctx.lineWidth = 4; ctx.setLineDash([12, 8]); ctx.beginPath(); ctx.moveTo(0, -r * 1.45); ctx.lineTo(0, r * 1.45); ctx.stroke(); ctx.setLineDash([]);
    ctx.strokeStyle = rgba('#FFFFFF', 0.8); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.ellipse(0, 0, r, r * 0.16, 0, 0, Math.PI); ctx.stroke(); ctx.strokeStyle = rgba('#FFFFFF', 0.3); ctx.beginPath(); ctx.ellipse(0, 0, r, r * 0.16, 0, Math.PI, Math.PI * 2); ctx.stroke();
    ctx.restore();
    if (o.labels !== false) { label(ctx, `地轴倾斜 ${o.tilt ?? 23.5}°`, x + Math.sin(tilt) * r * 1.6 + 110, y - Math.cos(tilt) * r * 1.6, { size: 26, color: c.gold }); label(ctx, '赤道', x + r + 50, y + 4, { size: 24 }); }
  }
  function seasons(ctx, cx, cy, R, u, o = {}) {
    const c = C(), sq = 0.38, names = o.names || ['春分', '夏至', '秋分', '冬至'];
    orbit(ctx, cx, cy, R, R * sq, { alpha: 0.8 }); sun(ctx, cx, cy, R * 0.16, { t: u });
    const cur = (o.at ?? (u * (o.speed ?? 0.08))) % 1;
    for (let i = 0; i < 4; i++) { const a = Math.PI / 2 - i * Math.PI / 2, x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * R * sq; ctx.save(); ctx.globalAlpha = 0.45; earthTilt(ctx, x, y, R * 0.08, { labels: false, day: x > cx ? 1 : -1 }); ctx.restore(); label(ctx, names[i], x, y + R * 0.08 + 34, { size: 26, color: c.dim }); }
    const a = Math.PI / 2 - cur * Math.PI * 2, x = cx + Math.cos(a) * R, y = cy + Math.sin(a) * R * sq; earthTilt(ctx, x, y, R * 0.1, { labels: false, day: x > cx ? 1 : -1, t: u });
  }
  function eclipse(ctx, x0, y, len, kind = 'solar', u = 1, o = {}) {
    const c = C(), sx = x0, sr = len * 0.09, k = clamp(u);
    sun(ctx, sx, y, sr, { glow: 0.6 });
    const ex = x0 + len, er = len * 0.05, mx = kind === 'solar' ? x0 + len * 0.72 : x0 + len * 1.18, mr = er * 0.3;
    // 本影、半影锥
    const tip = kind === 'solar' ? [ex - er * 0.2, y] : [ex + len * 0.35, y], from = kind === 'solar' ? [mx, mr] : [ex, er];
    ctx.save(); ctx.globalAlpha *= k; ctx.fillStyle = rgba(c.dim || '#888888', 0.22); ctx.beginPath(); ctx.moveTo(from[0], y - from[1]); ctx.lineTo(tip[0] + (tip[0] - from[0]) * 0.4, y - from[1] * 2.2); ctx.lineTo(tip[0] + (tip[0] - from[0]) * 0.4, y + from[1] * 2.2); ctx.lineTo(from[0], y + from[1]); ctx.closePath(); ctx.fill();
    ctx.fillStyle = rgba('#000000', 0.45); ctx.beginPath(); ctx.moveTo(from[0], y - from[1]); ctx.lineTo(tip[0], y); ctx.lineTo(from[0], y + from[1]); ctx.closePath(); ctx.fill(); ctx.restore();
    planet(ctx, ex, y, er, 'earth', { light: [sx, y], label: o.labels === false ? null : true, size: 24 });
    planet(ctx, mx, y, mr, 'moon', { light: [sx, y], label: o.labels === false ? null : true, size: 22 });
    if (o.labels !== false) label(ctx, kind === 'solar' ? '日食：月球挡住太阳' : '月食：地球挡住阳光', x0 + len * 0.55, y - len * 0.2, { size: 30, color: c.gold });
  }
  const R1 = rng(4242), STAR = Array.from({ length: 400 }, () => ({ x: R1(), y: R1(), s: 0.6 + R1() * 2.2, ph: R1() * 6.28, sp: 0.5 + R1() * 2 }));
  function stars(ctx, t, o = {}) {
    const [ax, ay, aw, ah] = o.area || [0, 0, F.W, F.H], n = Math.min(400, o.n || 220), colr = o.color || '#FFFFFF';
    ctx.save(); for (let i = 0; i < n; i++) { const s = STAR[i], a = o.twinkle === false ? 0.8 : 0.45 + 0.55 * (0.5 + 0.5 * Math.sin(t * s.sp + s.ph)); ctx.globalAlpha = a; ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(ax + s.x * aw, ay + s.y * ah, s.s, 0, Math.PI * 2); ctx.fill(); } ctx.restore();
  }
  const CONST = {
    bigdipper: { name: '北斗七星', pts: [[0, 0.35], [0.18, 0.3], [0.33, 0.33], [0.47, 0.4], [0.52, 0.62], [0.78, 0.66], [0.82, 0.42]], lines: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 3]] },
    orion: { name: '猎户座', pts: [[0.3, 0.05], [0.7, 0.1], [0.42, 0.48], [0.5, 0.5], [0.58, 0.52], [0.25, 0.92], [0.78, 0.88]], lines: [[0, 2], [1, 4], [2, 3], [3, 4], [2, 5], [4, 6]] },
    cassiopeia: { name: '仙后座', pts: [[0, 0.4], [0.25, 0.7], [0.5, 0.45], [0.75, 0.72], [1, 0.38]], lines: [[0, 1], [1, 2], [2, 3], [3, 4]] },
  };
  function constellation(ctx, name, x, y, s = 400, o = {}) {
    const c = C(), d = CONST[name] || CONST.bigdipper, u = clamp(o.u ?? 1), col = o.color || c.gold || '#F6C453';
    ctx.save(); ctx.strokeStyle = rgba(col, 0.7); ctx.lineWidth = 2.5; ctx.shadowColor = col; ctx.shadowBlur = 8;
    d.lines.forEach(([a, b], i) => { const k = clamp(u * d.lines.length - i); if (k <= 0) return; const [ax, ay] = d.pts[a], [bx, by] = d.pts[b]; ctx.beginPath(); ctx.moveTo(x + ax * s, y + ay * s); ctx.lineTo(x + lerp(ax, bx, k) * s, y + lerp(ay, by, k) * s); ctx.stroke(); });
    ctx.restore();
    for (const [px, py] of d.pts) { ctx.save(); const g = ctx.createRadialGradient(x + px * s, y + py * s, 0, x + px * s, y + py * s, 16); g.addColorStop(0, '#FFFFFF'); g.addColorStop(0.3, rgba(col, 0.9)); g.addColorStop(1, rgba(col, 0)); ctx.fillStyle = g; ctx.fillRect(x + px * s - 16, y + py * s - 16, 32, 32); ctx.restore(); }
    if (o.label !== false) label(ctx, o.label || d.name, x + s * 0.5, y + s * 1.05, { size: 30, color: col });
  }
  function comet(ctx, x, y, ang = Math.PI * 0.85, len = 260, o = {}) {
    const colr = o.color || '#BFE8FF', dx = Math.cos(ang), dy = Math.sin(ang);
    ctx.save(); const g = ctx.createLinearGradient(x, y, x + dx * len, y + dy * len); g.addColorStop(0, rgba(colr, 0.85)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x - dy * 10, y + dx * 10); ctx.lineTo(x + dx * len - dy * 36, y + dy * len + dx * 36); ctx.lineTo(x + dx * len + dy * 36, y + dy * len - dx * 36); ctx.lineTo(x + dy * 10, y - dx * 10); ctx.closePath(); ctx.fill();
    const h = ctx.createRadialGradient(x, y, 0, x, y, 22); h.addColorStop(0, '#FFFFFF'); h.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = h; ctx.fillRect(x - 22, y - 22, 44, 44); ctx.restore();
  }
  function galaxy(ctx, x, y, r = 300, t = 0, o = {}) {
    const colr = o.color || '#C9B8FF', n = o.n || 1400, arms = o.arms || 3, R = rng(99);
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (let i = 0; i < n; i++) { const d = Math.pow(R(), 0.6), arm = Math.floor(R() * arms), a = arm / arms * Math.PI * 2 + d * 5 + t * 0.05 + (R() - 0.5) * 0.5 * (1 - d * 0.5), px = x + Math.cos(a) * d * r, py = y + Math.sin(a) * d * r * 0.45; ctx.globalAlpha = 0.25 + R() * 0.5; ctx.fillStyle = d < 0.15 ? '#FFF4D6' : colr; ctx.fillRect(px, py, 1.4 + R() * 1.6, 1.4 + R() * 1.6); }
    const g = ctx.createRadialGradient(x, y, 0, x, y, r * 0.3); g.addColorStop(0, rgba('#FFF4D6', 0.6)); g.addColorStop(1, rgba(colr, 0)); ctx.globalAlpha = 1; ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(x, y, r * 0.3, r * 0.15, 0, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }
  K.astro = { sun, planet, orbit, solar, moonPhase, phases, earthTilt, seasons, eclipse, stars, constellation, comet, galaxy, NAMES };
})();
