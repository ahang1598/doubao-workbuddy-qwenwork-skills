// 积木：剪影（普通脚本，挂在 window.KIT.silhouette）。逆光天空、落日、层叠山脊、城市天际线、飞鸟、树林、骑马的人、走路的人。
// 讲古代行旅、战争、诗词意境、城市变迁；配“夕照剪影”“夜蓝剪影”风格卡最搭。剪影色默认取风格卡的 pal.line。只由时间决定。
//   sky(ctx, o)                        整屏渐变天空：o { top, bottom, sun [x, y, r]（画落日和光晕）, sunColor }
//   ridges(ctx, t, o)                  层叠山脊（远淡近浓）：o { layers 4, y（最远一层的基线）, gap（层间距）, amp, haze（最远一层的颜色）, color（最近一层）, seed, drift（每秒平移像素，近快远慢） }
//   skyline(ctx, x0, x1, y, o)         城市天际线：o { h（最高楼高）, seed, color, lit 0–1（亮灯的窗占比）, glow（窗户灯色） }
//   birds(ctx, t, o)                   一群飞鸟（人字形队列或散飞）：o { n, x, y, speed, size, seed, v（排成人字）, color }
//   trees(ctx, x0, x1, y, o)           一排树：o { kind 'pine'/'round'/'mix', h, seed, color }
//   rider(ctx, x, y, s, t, o)          骑马的人（(x, y) 马蹄着地中点，s 马高像素）：o { dir 1 朝右 /-1 朝左, gallop（跑得多快，默认 1；0 站住）, flag（背一面旗）, spear, color }
//   walker(ctx, x, y, s, t, o)         走路的人（s 身高像素）：o { dir, pace（步频，0 站住）, staff（拄杖）, hat（斗笠）, pack（背篓）, color }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, clamp, sm, rng } = F;
  const C = () => F.col();
  const ink = o => o.color || (F.look && F.look.pal ? (F.look.style === 'silhouette' ? F.look.pal.line : F.look.pal.ink) : C().ink) || '#1A1420';   // 剪影卡用它的剪影色；别的卡用正文色，和底色总有反差
  function sky(ctx, o = {}) {
    const c = C(), W = F.W, H = F.H, top = o.top || c.sky || '#2B2A5A', bot = o.bottom || c.horizon || '#F2A65E';
    const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, top); g.addColorStop(0.62, mix(top, bot, 0.75)); g.addColorStop(1, bot); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    if (o.sun) { const [x, y, r] = o.sun, sc = o.sunColor || '#FFD9A0'; const gl = ctx.createRadialGradient(x, y, r * 0.6, x, y, r * 5); gl.addColorStop(0, rgba(sc, 0.55)); gl.addColorStop(1, rgba(sc, 0)); ctx.fillStyle = gl; ctx.fillRect(0, 0, W, H); ctx.fillStyle = sc; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); }
  }
  // 平滑起伏：几条不同频率的正弦叠起来（种子定相位）
  const ridgeFn = (seed, amp) => { const R = rng(seed), fs = [[0.0021, 1], [0.0053, 0.45], [0.013, 0.18], [0.031, 0.06]].map(([f, a]) => [f * (0.8 + R() * 0.4), a, R() * 100]); return x => fs.reduce((s, [f, a, p]) => s + Math.sin(x * f + p) * a, 0) * amp; };
  function ridges(ctx, t = 0, o = {}) {
    const W = F.W, H = F.H, n = o.layers || 4, y0 = o.y ?? H * 0.5, gap = o.gap ?? H * 0.09, amp = o.amp ?? 70, haze = o.haze || mix(C().horizon || C().dim || '#8A8A8A', ink(o), 0.35), near = ink(o), drift = o.drift ?? 6;
    for (let i = 0; i < n; i++) { const f = ridgeFn((o.seed || 3) + i * 17, amp * (0.6 + i * 0.35)), by = y0 + i * gap, dx = t * drift * (i + 1) * 0.5;
      ctx.fillStyle = mix(haze, near, n === 1 ? 1 : i / (n - 1)); ctx.beginPath(); ctx.moveTo(0, H); for (let x = 0; x <= W + 10; x += 10) ctx.lineTo(x, by - f(x + dx)); ctx.lineTo(W, H); ctx.closePath(); ctx.fill(); }
  }
  function skyline(ctx, x0, x1, y, o = {}) {
    const R = rng(o.seed || 21), colr = ink(o), hmax = o.h || 320, lit = o.lit ?? 0.25, glow = o.glow || '#FFD27A'; let x = x0;
    while (x < x1) { const w = 50 + R() * 90, h = hmax * (0.3 + R() * 0.7), roof = R(); ctx.fillStyle = colr; ctx.fillRect(x, y - h, w - 4, h);
      if (roof > 0.8) { ctx.fillRect(x + w / 2 - 3, y - h - 40, 4, 40); } else if (roof > 0.6) { ctx.beginPath(); ctx.moveTo(x, y - h); ctx.lineTo(x + (w - 4) / 2, y - h - 30); ctx.lineTo(x + w - 4, y - h); ctx.fill(); }
      if (lit > 0) { ctx.fillStyle = glow; for (let wy = y - h + 16; wy < y - 14; wy += 26) for (let wx = x + 10; wx < x + w - 18; wx += 18) if (R() < lit) ctx.fillRect(wx, wy, 8, 12); }
      x += w; }
  }
  function birds(ctx, t = 0, o = {}) {
    const R = rng(o.seed || 8), n = o.n || 7, size = o.size || 26, sp = o.speed ?? 60, colr = ink(o);
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = Math.max(2, size * 0.12); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (let i = 0; i < n; i++) { const vx = o.v ? -Math.ceil(i / 2) * size * 1.6 : (R() - 0.5) * size * 12, vy = o.v ? Math.ceil(i / 2) * size * 0.9 * (i % 2 ? 1 : -1) : (R() - 0.5) * size * 5, s = size * (o.v ? 1 : 0.6 + R() * 0.6);
      const x = (o.x ?? 200) + t * sp + vx, y = (o.y ?? 260) + vy + Math.sin(t * 1.3 + i) * 6, fl = Math.sin(t * 7 + i * 1.7) * 0.5;
      ctx.beginPath(); ctx.moveTo(x - s, y - s * (0.2 + fl * 0.6)); ctx.quadraticCurveTo(x - s * 0.45, y - s * 0.35, x, y); ctx.quadraticCurveTo(x + s * 0.45, y - s * 0.35, x + s, y - s * (0.2 + fl * 0.6)); ctx.stroke(); }
    ctx.restore();
  }
  function trees(ctx, x0, x1, y, o = {}) {
    const R = rng(o.seed || 12), colr = ink(o), hm = o.h || 160; let x = x0; ctx.fillStyle = colr;
    while (x < x1) { const h = hm * (0.55 + R() * 0.45), kind = o.kind === 'mix' || !o.kind ? (R() > 0.5 ? 'pine' : 'round') : o.kind;
      ctx.fillRect(x - h * 0.03, y - h * 0.3, h * 0.06, h * 0.3);
      if (kind === 'pine') { ctx.beginPath(); for (let k = 0; k < 3; k++) { const ty = y - h * (0.25 + k * 0.25), w = h * (0.32 - k * 0.07); ctx.moveTo(x - w, ty); ctx.lineTo(x, ty - h * 0.38); ctx.lineTo(x + w, ty); } ctx.fill(); }
      else { ctx.beginPath(); ctx.arc(x, y - h * 0.6, h * 0.3, 0, Math.PI * 2); ctx.arc(x - h * 0.2, y - h * 0.45, h * 0.2, 0, Math.PI * 2); ctx.arc(x + h * 0.2, y - h * 0.47, h * 0.21, 0, Math.PI * 2); ctx.fill(); }
      x += h * (0.35 + R() * 0.4); }
  }
  // 腿：髋关节 (hx, hy)，大腿角 a1、小腿相对弯 a2（弧度，0 = 竖直向下）
  const leg = (ctx, hx, hy, l1, l2, a1, a2) => { const kx = hx + Math.sin(a1) * l1, ky = hy + Math.cos(a1) * l1; ctx.beginPath(); ctx.moveTo(hx, hy); ctx.lineTo(kx, ky); ctx.lineTo(kx + Math.sin(a1 + a2) * l2, ky + Math.cos(a1 + a2) * l2); ctx.stroke(); };
  function rider(ctx, x, y, s = 220, t = 0, o = {}) {
    const k = s / 100, colr = ink(o), g = o.gallop ?? 1, ph = t * 9 * g, bob = g ? -Math.abs(Math.sin(ph)) * 4 * k : 0;
    ctx.save(); ctx.translate(x, y + bob); ctx.scale((o.dir ?? 1) * k, k); ctx.fillStyle = colr; ctx.strokeStyle = colr; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.beginPath(); ctx.ellipse(0, -62, 42, 17, 0, 0, Math.PI * 2); ctx.fill();   // 马身
    ctx.beginPath(); ctx.moveTo(26, -72); ctx.lineTo(44, -100); ctx.lineTo(50, -104); ctx.lineTo(72, -86); ctx.quadraticCurveTo(72, -78, 62, -80); ctx.lineTo(48, -88); ctx.lineTo(40, -56); ctx.closePath(); ctx.fill();   // 脖子和头
    ctx.beginPath(); ctx.moveTo(46, -102); ctx.lineTo(45, -112); ctx.lineTo(51, -104); ctx.fill();   // 耳朵
    ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(-40, -70); ctx.quadraticCurveTo(-58, -66 + Math.sin(ph) * 4, -64, -40 + Math.sin(ph * 0.5) * 6); ctx.stroke();   // 尾巴
    ctx.lineWidth = 6.5; const sw = a => g ? Math.sin(ph + a) * 0.65 : 0, bend = a => g ? 0.2 + Math.max(0, Math.sin(ph + a + 1)) * 0.9 : 0.05;
    [[30, 0], [26, 0.5], [-32, Math.PI], [-28, Math.PI + 0.5]].forEach(([hx, a]) => leg(ctx, hx, -54, 24, 25, sw(a), hx > 0 ? -bend(a) : bend(a)));
    // 骑手
    ctx.lineWidth = 12; ctx.beginPath(); ctx.moveTo(-2, -76); ctx.lineTo(6, -110); ctx.stroke(); ctx.beginPath(); ctx.arc(9, -122, 8.5, 0, Math.PI * 2); ctx.fill();
    ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(6, -104); ctx.lineTo(24, -96); ctx.lineTo(40, -92); ctx.stroke(); ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(0, -78); ctx.lineTo(14, -66); ctx.lineTo(10, -50); ctx.stroke();
    if (o.spear) { ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-26, -78); ctx.lineTo(70, -150); ctx.stroke(); ctx.beginPath(); ctx.moveTo(70, -150); ctx.lineTo(62, -138); ctx.lineTo(78, -146); ctx.closePath(); ctx.fill(); }
    if (o.flag) { ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-4, -96); ctx.lineTo(-14, -176); ctx.stroke(); ctx.beginPath(); ctx.moveTo(-14, -176); const wv = Math.sin(t * 6) * 4; ctx.quadraticCurveTo(-34, -172 + wv, -52, -170); ctx.lineTo(-48, -152 + wv); ctx.quadraticCurveTo(-32, -150 - wv, -12, -150); ctx.closePath(); ctx.fill(); }
    ctx.restore();
  }
  function walker(ctx, x, y, s = 200, t = 0, o = {}) {
    const k = s / 100, colr = ink(o), p = o.pace ?? 1, ph = t * 5 * p, sw = p ? Math.sin(ph) * 0.42 : 0, bob = p ? -Math.abs(Math.cos(ph)) * 1.5 : 0;
    ctx.save(); ctx.translate(x, y); ctx.scale((o.dir ?? 1) * k, k); ctx.translate(0, bob); ctx.fillStyle = colr; ctx.strokeStyle = colr; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.lineWidth = 8; leg(ctx, 0, -48, 24, 24, sw, p ? -Math.max(0, -Math.sin(ph)) * 0.6 : 0); leg(ctx, 0, -48, 24, 24, -sw, p ? -Math.max(0, Math.sin(ph)) * 0.6 : 0);
    ctx.lineWidth = 11; ctx.beginPath(); ctx.moveTo(0, -48); ctx.lineTo(2, -80); ctx.stroke();
    ctx.beginPath(); ctx.arc(3, -90, 8, 0, Math.PI * 2); ctx.fill();
    ctx.lineWidth = 6; const arm = a => { ctx.beginPath(); ctx.moveTo(2, -76); ctx.lineTo(2 + Math.sin(a) * 14, -76 + Math.cos(a) * 14); ctx.lineTo(2 + Math.sin(a) * 14 + Math.sin(a * 0.4 + 0.5) * 13, -76 + Math.cos(a) * 14 + 12); ctx.stroke(); };
    if (o.staff) { ctx.beginPath(); ctx.moveTo(2, -76); ctx.lineTo(16, -66); ctx.lineTo(22, -64); ctx.stroke(); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(22 + sw * 6, -92); ctx.lineTo(26 + sw * 10, 0); ctx.stroke(); ctx.lineWidth = 6; arm(sw); } else { arm(-sw); arm(sw); }
    if (o.hat) { ctx.beginPath(); ctx.moveTo(-16, -92); ctx.lineTo(3, -108); ctx.lineTo(22, -92); ctx.closePath(); ctx.fill(); }
    if (o.pack) { ctx.beginPath(); ctx.rect(-20, -86, 16, 34); ctx.fill(); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(-12, -86); ctx.lineTo(-12, -100); ctx.moveTo(-22, -100); ctx.quadraticCurveTo(-12, -108, -2, -100); ctx.stroke(); }
    ctx.restore();
  }
  K.silhouette = { sky, ridges, skyline, birds, trees, rider, walker };
})();
