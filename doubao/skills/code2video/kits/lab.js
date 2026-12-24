// 积木：实验器材（普通脚本，挂在 window.KIT.lab）。二维玻璃器皿和常用仪器，液面、气泡、火焰会动；画法跟风格卡走（发光线框里是亮线描边）。
// (x, y) 都是器材的底部中心（显微镜、铁架台是底座中心）。
//   beaker(ctx, x, y, w, h, o)       烧杯：o { fill 0–1, liquid 颜色, marks 刻度, t（液面晃）, bubbles 个数, label }
//   flask(ctx, x, y, s, o)           锥形瓶 / 圆底烧瓶：o { kind 'cone'/'round', fill, liquid, balloon 0–1（瓶口套气球鼓起来）, stopper, t, bubbles }
//   tube(ctx, x, y, s, o)            试管：o { fill, liquid, rot, t, bubbles }
//   cylinder(ctx, x, y, h, o)        量筒：o { fill, liquid, marks }
//   lamp(ctx, x, y, s, o)            酒精灯：o { lit, t }
//   dropper(ctx, x, y, s, o)         滴管：o { squeeze 0–1, drop 0–1（一滴落下的进度）, liquid }
//   stand(ctx, x, y, s, o)           铁架台：o { clampY（夹子高度，相对底座，负数往上） }
//   microscope(ctx, x, y, s, o)      显微镜侧面：o { coarse 粗准焦螺旋转角, fine 细准焦螺旋转角, hi 'coarse'/'fine'/'stage'/'eyepiece'/'objective'（高亮那一处）, tube 镜筒升降（像素）, labels }
//   balance(ctx, x, y, s, o)         托盘天平：o { tilt（右边重为正）, left, right（盘里放的图标名） }
//   springScale(ctx, x, y, s, o)     弹簧测力计（挂在 (x, y) 上方吊点）：o { stretch 0–1, max 读数, value }
//   bubbles(ctx, x, y, w, h, t, o)   一片往上冒的气泡：o { n, seed, size, color }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, rng } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 3.5, stroke: o.stroke, alpha: o.alpha });
  const GLASS = () => (ST() === 'line' ? C().line : '#5B6B7A');
  const glassFill = () => (ST() === 'line' ? 'none' : 'rgba(215,236,248,0.35)');
  function glass(ctx, pathFn) {
    ctx.save(); ctx.beginPath(); pathFn(ctx);
    if (ST() !== 'line') { ctx.fillStyle = glassFill(); ctx.fill(); }
    ctx.lineJoin = 'round'; ctx.lineWidth = 4; ctx.strokeStyle = GLASS(); if (ST() === 'line') { ctx.shadowColor = C().line; ctx.shadowBlur = 14; } ctx.stroke(); ctx.restore();
  }
  function shine(ctx, x, y0, y1) { ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,0.65)'; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x, y0); ctx.lineTo(x, y1); ctx.stroke(); ctx.restore(); }
  function liquidIn(ctx, clipFn, top, bottom, x0, x1, o) {
    const fill = clamp(o.fill ?? 0.5); if (fill <= 0) return;
    const ly = bottom - (bottom - top) * fill, t = o.t || 0, colr = o.liquid || rgba('#6EC6E8', 0.75);
    ctx.save(); ctx.beginPath(); clipFn(ctx); ctx.clip();
    ctx.fillStyle = ST() === 'line' ? rgba(o.liquid || C().c1 || '#5CE1E6', 0.3) : colr; ctx.beginPath(); ctx.moveTo(x0 - 10, bottom + 10); ctx.lineTo(x0 - 10, ly); for (let x = x0; x <= x1; x += 8) ctx.lineTo(x, ly + Math.sin(x / 18 + t * 4) * 2); ctx.lineTo(x1 + 10, ly); ctx.lineTo(x1 + 10, bottom + 10); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = ST() === 'line' ? (o.liquid || C().c1 || '#5CE1E6') : rgba('#FFFFFF', 0.6); ctx.lineWidth = 3; ctx.beginPath(); for (let x = x0; x <= x1; x += 8) { const yy = ly + Math.sin(x / 18 + t * 4) * 2; x === x0 ? ctx.moveTo(x, yy) : ctx.lineTo(x, yy); } ctx.stroke();
    if (o.bubbles) bubbles(ctx, x0 + 10, ly, x1 - x0 - 20, bottom - ly, t, { n: o.bubbles, seed: o.seed || 3 });
    ctx.restore();
    return ly;
  }
  function bubbles(ctx, x, y, w, h, t, o = {}) {
    const R = rng(o.seed || 3), n = o.n || 12;
    ctx.save(); ctx.strokeStyle = ST() === 'line' ? rgba(C().ink, 0.8) : 'rgba(255,255,255,0.9)'; ctx.lineWidth = 2;
    for (let i = 0; i < n; i++) { const px = x + R() * w, sp = 60 + R() * 90, ph = R() * h, s = (o.size || 5) * (0.6 + R() * 0.8), yy = y + h - ((t * sp + ph) % h); ctx.beginPath(); ctx.arc(px + Math.sin(t * 3 + i) * 3, yy, s, 0, Math.PI * 2); ctx.stroke(); }
    ctx.restore();
  }
  function beaker(ctx, x, y, w = 200, h = 240, o = {}) {
    const x0 = x - w / 2, x1 = x + w / 2, top = y - h, path = g => { g.moveTo(x0 - 12, top); g.lineTo(x0, top + 16); g.lineTo(x0, y - 14); g.quadraticCurveTo(x0, y, x0 + 14, y); g.lineTo(x1 - 14, y); g.quadraticCurveTo(x1, y, x1, y - 14); g.lineTo(x1, top); };
    liquidIn(ctx, g => g.rect(x0 + 2, top + 10, w - 4, h - 12), top + 20, y - 3, x0, x1, o);
    glass(ctx, path);
    if (o.marks !== false) { ctx.save(); ctx.strokeStyle = rgba(GLASS(), 0.7); ctx.lineWidth = 2; for (let i = 1; i <= 5; i++) { const yy = y - h * i / 6; ctx.beginPath(); ctx.moveTo(x0 + 12, yy); ctx.lineTo(x0 + (i % 2 ? 40 : 26), yy); ctx.stroke(); } ctx.restore(); }
    shine(ctx, x1 - 22, top + 30, y - 30);
    if (o.label) K.shots.block(ctx, o.label, x, y + 40, { size: 32, weight: 700, color: C().ink, hl: C().gold, font: C().bf || F.FONT });
  }
  function flask(ctx, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    const round = o.kind === 'round', path = round ? g => { g.moveTo(-22, -260); g.lineTo(-22, -170); g.arc(0, -90, 92, -Math.PI / 2 - 0.24, Math.PI * 1.5 + 0.24, false); g.lineTo(22, -260); } : g => { g.moveTo(-24, -250); g.lineTo(-24, -170); g.lineTo(-104, -16); g.quadraticCurveTo(-112, 0, -92, 0); g.lineTo(92, 0); g.quadraticCurveTo(112, 0, 104, -16); g.lineTo(24, -170); g.lineTo(24, -250); };
    liquidIn(ctx, g => { g.save(); path(g); g.restore(); }, -170, -4, -110, 110, o);
    glass(ctx, path);
    if (o.stopper) P(ctx, g => K.shots.rr(g, -30, -282, 60, 36, 6), '#B07A4F');
    if (o.balloon != null) { const k = clamp(o.balloon), r = 30 + 70 * k; P(ctx, g => { g.moveTo(-26, -248); g.bezierCurveTo(-26 - r * 0.9, -250 - r * 0.6, -r, -250 - r * 1.9, 0, -250 - r * 2); g.bezierCurveTo(r, -250 - r * 1.9, 26 + r * 0.9, -250 - r * 0.6, 26, -248); g.closePath(); }, o.balloonColor || C().gold || '#E2574C'); P(ctx, g => K.shots.rr(g, -30, -258, 60, 16, 6), shade(o.balloonColor || C().gold || '#E2574C', 0.8)); }
    shine(ctx, round ? 50 : 60, round ? -140 : -80, round ? -60 : -24);
    ctx.restore();
  }
  function tube(ctx, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    const path = g => { g.moveTo(-26, -260); g.lineTo(-22, -250); g.lineTo(-22, -26); g.arc(0, -26, 22, Math.PI, 0, true); g.lineTo(22, -250); g.lineTo(26, -260); };
    liquidIn(ctx, g => { g.moveTo(-21, -250); g.lineTo(-21, -26); g.arc(0, -26, 21, Math.PI, 0, true); g.lineTo(21, -250); g.closePath(); }, -240, -4, -22, 22, o);
    glass(ctx, path); shine(ctx, 10, -230, -40);
    ctx.restore();
  }
  function cylinder(ctx, x, y, h = 320, o = {}) {
    const w = 70, x0 = x - w / 2, x1 = x + w / 2, top = y - h;
    P(ctx, g => g.ellipse(x, y - 6, 70, 12, 0, 0, Math.PI * 2), ST() === 'line' ? 'none' : rgba('#5B6B7A', 0.25));
    liquidIn(ctx, g => g.rect(x0 + 2, top + 10, w - 4, h - 22), top + 20, y - 14, x0, x1, o);
    glass(ctx, g => { g.moveTo(x0 - 10, top); g.lineTo(x0, top + 10); g.lineTo(x0, y - 12); g.lineTo(x1, y - 12); g.lineTo(x1, top); });
    if (o.marks !== false) { ctx.save(); ctx.strokeStyle = rgba(GLASS(), 0.75); ctx.lineWidth = 2; for (let i = 1; i <= 10; i++) { const yy = y - 12 - (h - 30) * i / 11; ctx.beginPath(); ctx.moveTo(x0 + 6, yy); ctx.lineTo(x0 + (i % 5 ? 20 : 34), yy); ctx.stroke(); } ctx.restore(); }
    shine(ctx, x1 - 14, top + 30, y - 30);
  }
  function lamp(ctx, x, y, s = 1, o = {}) {
    const t = o.t || 0;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    if (o.lit !== false) { const f = 1 + 0.08 * Math.sin(t * 17) + 0.05 * Math.sin(t * 29); ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createRadialGradient(0, -190, 0, 0, -190, 120); g.addColorStop(0, 'rgba(255,170,60,0.4)'); g.addColorStop(1, 'rgba(255,170,60,0)'); ctx.fillStyle = g; ctx.fillRect(-120, -310, 240, 240); ctx.restore(); P(ctx, g => { g.moveTo(0, -150); g.bezierCurveTo(-26 * f, -170, -14, -220 * f, 0 + Math.sin(t * 9) * 4, -250 * f); g.bezierCurveTo(14, -220 * f, 26 * f, -170, 0, -150); }, '#F6A23B', { stroke: null }); P(ctx, g => { g.moveTo(0, -152); g.bezierCurveTo(-12, -165, -6, -190 * f, 0, -205 * f); g.bezierCurveTo(6, -190 * f, 12, -165, 0, -152); }, '#7FB8F0', { stroke: null }); }
    P(ctx, g => g.rect(-5, -152, 10, 26), '#E8DCC0');
    P(ctx, g => K.shots.rr(g, -22, -132, 44, 22, 6), '#9AA0AA');
    glass(ctx, g => { g.moveTo(-20, -112); g.quadraticCurveTo(-96, -96, -96, -40); g.quadraticCurveTo(-96, 0, -60, 0); g.lineTo(60, 0); g.quadraticCurveTo(96, 0, 96, -40); g.quadraticCurveTo(96, -96, 20, -112); g.closePath(); });
    liquidIn(ctx, g => { g.moveTo(-90, -60); g.lineTo(90, -60); g.lineTo(90, -4); g.lineTo(-90, -4); g.closePath(); }, -90, -4, -90, 90, { fill: 0.6, liquid: rgba('#BFE3F2', 0.6) });
    ctx.restore();
  }
  function dropper(ctx, x, y, s = 1, o = {}) {
    const q = clamp(o.squeeze || 0);
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    glass(ctx, g => { g.moveTo(-10, -150); g.lineTo(-10, -30); g.lineTo(-3, 0); g.lineTo(3, 0); g.lineTo(10, -30); g.lineTo(10, -150); });
    P(ctx, g => g.ellipse(0, -186, 26 * (1 - 0.3 * q), 42, 0, 0, Math.PI * 2), C().gold || '#E2574C');
    if (o.drop != null && o.drop > 0 && o.drop < 1) { const dy = 10 + o.drop * o.drop * 220; P(ctx, g => { g.moveTo(0, dy - 12); g.quadraticCurveTo(9, dy, 0, dy + 8); g.quadraticCurveTo(-9, dy, 0, dy - 12); }, o.liquid || '#6EC6E8', { stroke: null }); }
    ctx.restore();
  }
  function stand(ctx, x, y, s = 1, o = {}) {
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); const metal = ST() === 'line' ? 'none' : '#7C838F';
    P(ctx, g => K.shots.rr(g, -150, -26, 300, 26, 6), metal); P(ctx, g => g.rect(-110, -560, 16, 540), metal);
    const cy = o.clampY ?? -380; P(ctx, g => K.shots.rr(g, -110, cy - 12, 150, 22, 6), metal); P(ctx, g => g.arc(-102, cy, 14, 0, Math.PI * 2), metal);
    ctx.restore();
  }
  function microscope(ctx, x, y, s = 1, o = {}) {
    const c = C(), hi = o.hi, body = ST() === 'line' ? 'none' : '#3E4656', metal = ST() === 'line' ? 'none' : '#9AA3B2', acc = c.gold || '#F59E42', dy = o.tube || 0;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    const glow = (key, fn) => { if (hi === key) { ctx.save(); ctx.shadowColor = acc; ctx.shadowBlur = 28; fn(acc); ctx.restore(); } else fn(null); };
    P(ctx, g => K.shots.rr(g, -170, -40, 300, 40, 12), body);                      // 底座
    P(ctx, g => { g.moveTo(40, -40); g.quadraticCurveTo(120, -200, 60, -380); g.lineTo(0, -380); g.quadraticCurveTo(60, -200, -10, -40); g.closePath(); }, body);   // 镜臂
    glow('stage', f => P(ctx, g => K.shots.rr(g, -180, -200, 220, 18, 4), f || metal));   // 载物台
    P(ctx, g => K.shots.rr(g, -110, -216, 90, 14, 3), 'rgba(200,230,250,0.8)');        // 玻片
    P(ctx, g => g.arc(-70, -100, 26, 0, Math.PI * 2), metal);                           // 反光镜
    ctx.save(); ctx.translate(0, dy);
    glow('eyepiece', f => P(ctx, g => K.shots.rr(g, -66, -560, 52, 70, 6), f || body));  // 目镜
    P(ctx, g => { g.save(); g.translate(-40, -490); g.rotate(-0.42); g.rect(-30, 0, 60, 230); g.restore(); }, body);   // 镜筒
    P(ctx, g => K.shots.rr(g, -110, -290, 120, 40, 10), body);                          // 转换器
    glow('objective', f => { P(ctx, g => g.rect(-90, -252, 26, 40), f || metal); P(ctx, g => g.rect(-50, -252, 22, 30), metal); });
    ctx.restore();
    // 粗准焦螺旋（大）、细准焦螺旋（小），转角给 o.coarse / o.fine
    const knob = (kx, ky, r, ang, key) => glow(key, f => { P(ctx, g => g.arc(kx, ky, r, 0, Math.PI * 2), f || metal); ctx.save(); ctx.strokeStyle = ST() === 'line' ? c.line : '#5A6270'; ctx.lineWidth = 3; for (let i = 0; i < 8; i++) { const a = ang + i / 8 * Math.PI * 2; ctx.beginPath(); ctx.moveTo(kx + Math.cos(a) * r * 0.45, ky + Math.sin(a) * r * 0.45); ctx.lineTo(kx + Math.cos(a) * r * 0.9, ky + Math.sin(a) * r * 0.9); ctx.stroke(); } ctx.restore(); });
    knob(70, -250, 44, o.coarse || 0, 'coarse'); knob(70, -150, 28, o.fine || 0, 'fine');
    if (o.labels) { const L = [['目镜', -40, -540, -260, -560], ['粗准焦螺旋', 70, -250, 260, -300], ['细准焦螺旋', 70, -150, 260, -150], ['载物台', -150, -200, -330, -230], ['物镜', -77, -232, -300, -330]]; for (const [txt, tx, ty, lx, ly] of L) if (K.type) K.type.callout(ctx, txt, lx, ly, tx, ty, { size: 34 }); }
    ctx.restore();
  }
  function balance(ctx, x, y, s = 1, o = {}) {
    const tilt = clamp(o.tilt || 0, -1, 1) * 0.16, metal = ST() === 'line' ? 'none' : '#8C939E';
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    P(ctx, g => K.shots.rr(g, -200, -30, 400, 30, 10), metal); P(ctx, g => g.rect(-10, -230, 20, 200), metal);
    ctx.save(); ctx.translate(0, -230); ctx.rotate(tilt); P(ctx, g => K.shots.rr(g, -220, -8, 440, 16, 6), metal);
    for (const sd of [-1, 1]) { const px = sd * 200; ctx.save(); ctx.translate(px, 0); ctx.rotate(-tilt); P(ctx, g => { g.moveTo(-90, 80); g.quadraticCurveTo(0, 110, 90, 80); g.closePath(); }, metal); ctx.strokeStyle = ST() === 'line' ? C().line : '#6B7280'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-80, 80); ctx.moveTo(0, 0); ctx.lineTo(80, 80); ctx.stroke(); const it = sd < 0 ? o.left : o.right; if (it && K.icons) K.icons.icon(ctx, it, 0, 46, 70); ctx.restore(); }
    ctx.restore();
    P(ctx, g => { g.moveTo(-8, -236); g.lineTo(8, -236); g.lineTo(0, -280); g.closePath(); }, C().gold || '#E2574C');
    ctx.restore();
  }
  function springScale(ctx, x, y, s = 1, o = {}) {
    const k = clamp(o.stretch ?? 0.4), c = C();
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    P(ctx, g => K.shots.rr(g, -36, 0, 72, 300, 12), ST() === 'line' ? 'none' : '#F3F1EA');
    ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.7); ctx.lineWidth = 2; ctx.font = `600 16px ${F.FONT}`; ctx.fillStyle = c.ink; ctx.textBaseline = 'middle';
    for (let i = 0; i <= 10; i++) { const yy = 40 + i * 22; ctx.beginPath(); ctx.moveTo(-30, yy); ctx.lineTo(i % 5 ? -18 : -10, yy); ctx.stroke(); if (i % 5 === 0) ctx.fillText(String((o.max || 5) * i / 10), 6, yy); }
    ctx.restore();
    const py = 40 + k * 220; ctx.save(); ctx.strokeStyle = ST() === 'line' ? c.line : '#5B6B7A'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(0, 20); for (let i = 1; i <= 16; i++) ctx.lineTo(i % 2 ? 14 : -14, 20 + (py - 20) * i / 16); ctx.lineTo(0, py); ctx.stroke(); ctx.restore();
    P(ctx, g => { g.moveTo(-30, py); g.lineTo(30, py); g.lineTo(0, py + 14); g.closePath(); }, c.gold || '#E2574C');
    ctx.save(); ctx.strokeStyle = ST() === 'line' ? c.line : '#5B6B7A'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(0, py + 10); ctx.lineTo(0, 340); ctx.arc(0, 354, 14, -Math.PI / 2, Math.PI); ctx.stroke(); ctx.restore();
    ctx.restore();
  }
  K.lab = { beaker, flask, tube, cylinder, lamp, dropper, stand, microscope, balance, springScale, bubbles };
})();
