// 积木：程序化自然（普通脚本，挂在 window.KIT.nature）。天空、日月、云、雨雪、落叶、远山、水面、草地、树、花、植物生长。
// 只由时间 t 决定；颜色默认跟风格卡（剪纸风格自动带投影和纸纹，发光风格自动带光晕）。
//   sky(ctx, o)                   整屏天空：o { time 'day'/'dawn'/'dusk'/'night'/'storm', top, bottom }，返回用到的两种颜色
//   sun(ctx, x, y, r, o)、moon(ctx, x, y, r, o)   o { color, glow, t（太阳光芒转）, crescent }
//   clouds(ctx, t, o)             o { seed, n, y0, y1, speed, scale, color, alpha }
//   stars(ctx, t, o)              o { seed, n, y1（占屏高比例）, color, twinkle }
//   rain(ctx, t, o)、snow(ctx, t, o)、leaves(ctx, t, o)   o { seed, n, x, y, w, h（区域）, speed, angle, color/colors, size }
//   ridges(ctx, t, o)             层叠远山（越远越淡，剪影层叠）：o { layers, y, amp, colors[], seed, drift }
//   hills(ctx, t, o)              圆润卡通山坡：o { layers, y, amp, colors[], seed }
//   water(ctx, t, o)              水面：o { y, h, color, color2, waves, reflect: { x, w, color } }
//   grass(ctx, t, o)              草地（随风摆）：o { y, n, h, color, color2, wind, seed }
//   tree(ctx, x, y, s, o)         树：o { kind 'round'/'pine'/'bare'/'fractal', color, trunk, t, sway, seed }
//   flower(ctx, x, y, s, o)       花：o { color, center, petals, t }
//   plant(ctx, x, y, s, k, o)     种子发芽长大：k 0–1（0 种子、0.3 出芽、0.6 长叶、1 开花）；o { flower, color, leaf, t }
//   fog(ctx, t, o)                雾带：o { y, h, color, alpha }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rng, rgba, mix, shade, clamp, sm } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const solid = (ctx, path, fill, o = {}) => (ST() === 'paper' && K.paper ? K.paper.layer(ctx, path, fill, { shadow: o.shadow ?? 0.9, alpha: o.alpha }) : F.shape(ctx, path, fill, { stroke: null, alpha: o.alpha, style: ST() === 'line' ? 'line' : (o.style || (ST() === 'glow' ? 'flat' : ST())) }));
  const W = () => F.W, H = () => F.H;
  const SKY = { day: ['#9FD3EE', '#E8F5F7'], dawn: ['#F7B9A1', '#FCE5C4'], dusk: ['#3B3A6E', '#F2A65E'], night: ['#0F1630', '#2A3560'], storm: ['#1B2230', '#3A4658'] };
  function sky(ctx, o = {}) {
    const c = C(); let [top, bot] = SKY[o.time || 'day'];
    if (ST() === 'paper' && (o.time || 'day') === 'day') { top = c.sky || top; bot = mix(c.sky || top, c.bg, 0.7); }
    top = o.top || top; bot = o.bottom || bot;
    const g = ctx.createLinearGradient(0, 0, 0, o.h || H()); g.addColorStop(0, top); g.addColorStop(1, bot); ctx.fillStyle = g; ctx.fillRect(0, 0, W(), o.h || H());
    if (ST() === 'paper' && K.paper) K.paper.grainOver(ctx, g2 => g2.rect(0, 0, W(), o.h || H()), 0.35);
    return [top, bot];
  }
  function sun(ctx, x, y, r, o = {}) {
    const c = C(), colr = o.color || c.c1 || '#F6C453', t = o.t || 0;
    if (o.glow !== false) { const g = ctx.createRadialGradient(x, y, r * 0.5, x, y, r * 3.2); g.addColorStop(0, rgba(colr, 0.45)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.fillRect(x - r * 3.2, y - r * 3.2, r * 6.4, r * 6.4); }
    if (o.rays !== false) solid(ctx, g => { const n = 12; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2 + t * 0.15; g.moveTo(x + Math.cos(a - 0.12) * r * 1.22, y + Math.sin(a - 0.12) * r * 1.22); g.lineTo(x + Math.cos(a) * r * 1.6, y + Math.sin(a) * r * 1.6); g.lineTo(x + Math.cos(a + 0.12) * r * 1.22, y + Math.sin(a + 0.12) * r * 1.22); g.closePath(); } }, shade(colr, 1.06));
    solid(ctx, g => g.arc(x, y, r, 0, Math.PI * 2), colr);
  }
  function moon(ctx, x, y, r, o = {}) {
    const c = C(), colr = o.color || '#F4E7B8';
    if (o.glow !== false) { const g = ctx.createRadialGradient(x, y, r * 0.6, x, y, r * 3); g.addColorStop(0, rgba(colr, 0.35)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.fillRect(x - r * 3, y - r * 3, r * 6, r * 6); }
    solid(ctx, g => { g.arc(x, y, r, 0, Math.PI * 2); if (o.crescent) { g.moveTo(x + r * 0.4 + r * 0.92, y - r * 0.25); g.arc(x + r * 0.4, y - r * 0.25, r * 0.92, 0, Math.PI * 2, true); } }, colr);
    void c;
  }
  function puff(ctx, x, y, s, colr, a) { solid(ctx, g => { for (const [dx, dy, rr] of [[0, 0, 38], [42, -16, 50], [92, 0, 38], [46, 10, 36], [-30, 8, 26], [120, 10, 26]]) { g.moveTo(x + (dx + rr) * s, y + dy * s); g.arc(x + dx * s, y + dy * s, rr * s, 0, Math.PI * 2); } }, colr, { alpha: a, shadow: 0.6 }); }
  function clouds(ctx, t, o = {}) {
    const r = rng(o.seed || 3), n = o.n || 5, y0 = o.y0 ?? 80, y1 = o.y1 ?? 300, sp = o.speed ?? 12, span = W() + 600;
    for (let i = 0; i < n; i++) { const x = ((r() * span + t * sp * (0.6 + r() * 0.8)) % span) - 300, y = y0 + r() * (y1 - y0), s = (o.scale || 1) * (0.7 + r() * 0.7); puff(ctx, x, y, s, o.color || '#FFFFFF', (o.alpha ?? 0.95) * (0.8 + r() * 0.2)); }
  }
  function stars(ctx, t, o = {}) {
    const r = rng(o.seed || 9), n = o.n || 120, y1 = o.y1 ?? 0.7, colr = o.color || '#FFF6DE';
    ctx.save();
    for (let i = 0; i < n; i++) { const x = r() * W(), y = r() * H() * y1, s = 0.7 + r() * 2.2, ph = r() * 6.28, sp = 0.5 + r() * 1.8, a = (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * sp * (o.twinkle ?? 1) + ph))); ctx.globalAlpha = a; ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(x, y, s, 0, Math.PI * 2); ctx.fill(); if (s > 2.4) { ctx.globalAlpha = a * 0.4; ctx.fillRect(x - s * 3, y - 0.6, s * 6, 1.2); ctx.fillRect(x - 0.6, y - s * 3, 1.2, s * 6); } }
    ctx.restore();
  }
  function fall(ctx, t, o, drawOne) {
    const r = rng(o.seed || 13), n = o.n || 120, x0 = o.x ?? 0, y0 = o.y ?? 0, w = o.w ?? W(), h = o.h ?? H(), sp = o.speed, ang = o.angle ?? 0;
    for (let i = 0; i < n; i++) { const px = r(), py = r(), v = sp * (0.7 + r() * 0.6), ph = r() * 6.28; const yy = ((py * (h + 80) + t * v) % (h + 80)) - 40, xx = ((px * w + yy * Math.tan(ang)) % w + w) % w; drawOne(x0 + xx, y0 + yy, i, ph, r); }
  }
  function rain(ctx, t, o = {}) {
    const colr = o.color || 'rgba(200,220,255,0.55)', len = o.len || 38, ang = o.angle ?? 0.18;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.width || 2; ctx.lineCap = 'round';
    fall(ctx, t, { ...o, speed: o.speed || 1300, angle: ang }, (x, y) => { ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - Math.sin(ang) * len, y - Math.cos(ang) * len); ctx.stroke(); });
    ctx.restore();
  }
  function snow(ctx, t, o = {}) {
    ctx.save(); ctx.fillStyle = o.color || '#FFFFFF';
    fall(ctx, t, { ...o, speed: o.speed || 70 }, (x, y, i, ph, r) => { const s = (o.size || 4) * (0.6 + r() * 0.8); ctx.globalAlpha = 0.7 + 0.3 * Math.sin(ph); ctx.beginPath(); ctx.arc(x + Math.sin(t * 1.2 + ph) * 18, y, s, 0, Math.PI * 2); ctx.fill(); });
    ctx.restore();
  }
  function leaves(ctx, t, o = {}) {
    const c = C(), cols = o.colors || [c.c1 || '#E8A33D', c.gold || '#D9622B', '#C9842B', '#E5B85C'];
    fall(ctx, t, { ...o, n: o.n || 24, speed: o.speed || 110 }, (x, y, i, ph, r) => {
      const s = (o.size || 22) * (0.7 + r() * 0.6), rot = t * (1 + r()) + ph, sx = x + Math.sin(t * 0.9 + ph) * 60;
      ctx.save(); ctx.translate(sx, y); ctx.rotate(rot); ctx.scale(1, 0.55 + 0.45 * Math.cos(t * 2 + ph));
      solid(ctx, g => { g.moveTo(0, -s); g.quadraticCurveTo(s * 0.9, -s * 0.2, 0, s); g.quadraticCurveTo(-s * 0.9, -s * 0.2, 0, -s); }, cols[i % cols.length], { shadow: 0.4 });
      ctx.restore();
    });
  }
  function ridges(ctx, t, o = {}) {
    const c = C(), n = o.layers || 3, y = o.y ?? H() * 0.72, amp = o.amp ?? 120, r = rng(o.seed || 21);
    const cols = o.colors || Array.from({ length: n }, (_, i) => mix(c.bg2 || c.bg, c.ink, 0.15 + i * 0.22));
    for (let i = 0; i < n; i++) {
      const yy = y + i * (o.step ?? 70), a = amp * (1 - i * 0.12), ph = [r() * 6, r() * 6, r() * 6], off = t * (o.drift ?? 4) * (i + 1);
      const path = g => { g.moveTo(-20, H() + 20); for (let x = -20; x <= W() + 20; x += 16) { const X = x + off; g.lineTo(x, yy - a * (0.5 * Math.abs(Math.sin(X / 420 + ph[0])) + 0.32 * Math.sin(X / 170 + ph[1]) + 0.18 * Math.sin(X / 63 + ph[2]))); } g.lineTo(W() + 20, H() + 20); g.closePath(); };
      if (ST() === 'paper') solid(ctx, path, cols[i]); else { ctx.save(); ctx.beginPath(); path(ctx); ctx.fillStyle = cols[i]; ctx.fill(); ctx.restore(); }
    }
  }
  function hills(ctx, t, o = {}) {
    const c = C(), n = o.layers || 2, y = o.y ?? H() - 160, amp = o.amp ?? 60, r = rng(o.seed || 7);
    const cols = o.colors || [mix(c.grass || '#9CCB78', c.bg, 0.35), c.grass || '#9CCB78', shade(c.grass || '#9CCB78', 0.88)].slice(0, n);
    for (let i = 0; i < n; i++) { const yy = y + i * (o.step ?? 70), ph = [r() * 6, r() * 6], off = t * (o.drift ?? 0) * (i + 1); solid(ctx, g => { g.moveTo(-20, H() + 20); for (let x = -20; x <= W() + 20; x += 20) g.lineTo(x, yy - amp * (0.65 * Math.sin((x + off) / 300 + ph[0]) + 0.35 * Math.sin((x + off) / 130 + ph[1]))); g.lineTo(W() + 20, H() + 20); g.closePath(); }, cols[i]); }
  }
  function water(ctx, t, o = {}) {
    const c = C(), y = o.y ?? H() * 0.7, h = o.h ?? H() - y, c1 = o.color || '#5DA9C9', c2 = o.color2 || shade(c1, 0.7);
    ctx.save(); const g = ctx.createLinearGradient(0, y, 0, y + h); g.addColorStop(0, c1); g.addColorStop(1, c2); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(0, y); for (let x = 0; x <= W(); x += 12) ctx.lineTo(x, y + Math.sin(x / 90 + t * 1.6) * 5); ctx.lineTo(W(), y + h); ctx.lineTo(0, y + h); ctx.closePath(); ctx.fill();
    if (o.reflect) { const rf = o.reflect, rg = ctx.createLinearGradient(0, y, 0, y + h * 0.8); rg.addColorStop(0, rgba(rf.color || '#FFE9A8', 0.55)); rg.addColorStop(1, rgba(rf.color || '#FFE9A8', 0)); ctx.fillStyle = rg; for (let i = 0; i < 14; i++) { const yy = y + 10 + i * h / 16, ww = rf.w * (1 - i / 18) * (0.7 + 0.3 * Math.sin(t * 2 + i)); ctx.fillRect(rf.x - ww / 2, yy, ww, 4); } }
    if (o.waves !== false) { ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.lineWidth = 2.5; ctx.lineCap = 'round'; const r = rng(31); for (let i = 0; i < 26; i++) { const x = ((r() * W() + t * 20 * (0.5 + r())) % W()), yy = y + 20 + r() * (h - 30), l = 20 + r() * 50; ctx.globalAlpha = 0.4 + 0.4 * Math.sin(t * 2 + i); ctx.beginPath(); ctx.moveTo(x, yy); ctx.quadraticCurveTo(x + l / 2, yy - 5, x + l, yy); ctx.stroke(); } }
    ctx.restore(); void c;
  }
  function grass(ctx, t, o = {}) {
    const c = C(), y = o.y ?? H() - 120, n = o.n || 90, h = o.h || 46, r = rng(o.seed || 17), c1 = o.color || c.grass || '#7FB65A', c2 = o.color2 || shade(c1, 0.8), wind = o.wind ?? 1;
    solid(ctx, g => { g.moveTo(-10, H() + 10); g.lineTo(-10, y); for (let x = 0; x <= W() + 10; x += 30) g.lineTo(x, y + Math.sin(x / 140) * 6); g.lineTo(W() + 10, H() + 10); g.closePath(); }, c1);
    ctx.save(); ctx.lineCap = 'round';
    for (let i = 0; i < n; i++) { const x = r() * W(), hh = h * (0.5 + r() * 0.8), bend = Math.sin(t * 1.6 * wind + x / 160) * 14 * wind; ctx.strokeStyle = r() < 0.5 ? c1 : c2; ctx.lineWidth = 5 + r() * 4; ctx.beginPath(); ctx.moveTo(x, y + 8); ctx.quadraticCurveTo(x + bend * 0.4, y - hh * 0.5, x + bend, y - hh); ctx.stroke(); }
    ctx.restore();
  }
  function tree(ctx, x, y, s = 1, o = {}) {
    const c = C(), kind = o.kind || 'round', t = o.t || 0, sway = Math.sin(t * 1.3 + x / 200) * (o.sway ?? 0.03), leaf = o.color || mix(c.grass || '#6CB35A', '#3F8A4A', 0.3), trunk = o.trunk || '#8D6E4C';
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(sway);
    if (kind === 'pine') { solid(ctx, g => g.rect(-12, -50, 24, 50), trunk); for (let i = 0; i < 3; i++) solid(ctx, g => { const w = 110 - i * 26, yy = -60 - i * 70; g.moveTo(0, yy - 110); g.lineTo(w, yy); g.lineTo(-w, yy); g.closePath(); }, i % 2 ? shade(leaf, 0.9) : leaf); }
    else if (kind === 'bare' || kind === 'fractal') {
      const r = rng(o.seed || 4); ctx.strokeStyle = trunk; ctx.lineCap = 'round';
      const br = (len, w, d) => { ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -len); ctx.stroke(); if (d === 0) { if (kind === 'fractal') { ctx.save(); ctx.translate(0, -len); solid(ctx, g => g.arc(0, 0, 14, 0, Math.PI * 2), leaf, { shadow: 0.3 }); ctx.restore(); } return; } ctx.save(); ctx.translate(0, -len); for (const a of [-0.45 - r() * 0.2, 0.4 + r() * 0.2]) { ctx.save(); ctx.rotate(a + Math.sin(t + d) * 0.02); br(len * (0.68 + r() * 0.1), w * 0.68, d - 1); ctx.restore(); } ctx.restore(); };
      br(140, 22, 5);
    } else { solid(ctx, g => { g.moveTo(-14, 0); g.lineTo(-10, -130); g.lineTo(10, -130); g.lineTo(14, 0); g.closePath(); }, trunk); solid(ctx, g => { for (const [dx, dy, rr] of [[0, -200, 80], [-62, -150, 62], [62, -150, 62], [0, -128, 58]]) { g.moveTo(dx + rr, dy); g.arc(dx, dy, rr, 0, Math.PI * 2); } }, leaf); }
    ctx.restore();
  }
  function flower(ctx, x, y, s = 1, o = {}) {
    const c = C(), colr = o.color || c.c3 || '#F2A7A0', n = o.petals || 5, t = o.t || 0;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(Math.sin(t * 1.5 + x) * 0.05);
    ctx.strokeStyle = shade(c.grass || '#6CB35A', 0.8); ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(6, -40, 0, -80); ctx.stroke();
    solid(ctx, g => { for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; g.moveTo(Math.cos(a) * 30, -80 + Math.sin(a) * 30); g.ellipse(Math.cos(a) * 18, -80 + Math.sin(a) * 18, 18, 11, a, 0, Math.PI * 2); } }, colr, { shadow: 0.5 });
    solid(ctx, g => g.arc(0, -80, 11, 0, Math.PI * 2), o.center || c.c1 || '#F4B942', { shadow: 0.3 });
    ctx.restore();
  }
  function plant(ctx, x, y, s, k, o = {}) {
    const c = C(), leaf = o.leaf || mix(c.grass || '#7FB65A', '#3F8A4A', 0.2), t = o.t || 0; k = clamp(k);
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
    const seedK = 1 - sm(clamp((k - 0.1) / 0.25));
    if (seedK > 0) solid(ctx, g => g.ellipse(0, -12, 26, 17, -0.3, 0, Math.PI * 2), o.seedColor || '#B98652', { alpha: Math.max(0.25, seedK), shadow: 0.4 });
    const g1 = sm(clamp((k - 0.15) / 0.55)), h = 260 * g1, sway = Math.sin(t * 1.2) * 6 * g1;
    if (h > 2) { ctx.save(); ctx.strokeStyle = shade(leaf, 0.85); ctx.lineWidth = 10 * (0.5 + 0.5 * g1); ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(0, -10); ctx.quadraticCurveTo(sway * 0.5 + 8, -h * 0.5, sway, -h); ctx.stroke(); ctx.restore(); }
    const pairs = [[0.3, 0.32], [0.55, 0.5], [0.78, 0.72]];
    for (const [at, py] of pairs) { const lk = sm(clamp((k - at) / 0.2)); if (lk <= 0) continue; const yy = -h * py * (0.8 + 0.2 * g1); for (const sd of [-1, 1]) solid(ctx, g => { g.save(); g.translate(sway * py, yy); g.rotate(sd * (0.9 - 0.2 * lk) + Math.sin(t * 1.5 + at * 9) * 0.04); g.scale(lk, lk); g.moveTo(0, 0); g.quadraticCurveTo(sd * 40, -26, sd * 86, -6); g.quadraticCurveTo(sd * 40, 22, 0, 0); g.restore(); }, leaf, { shadow: 0.5 }); }
    const fk = sm(clamp((k - 0.88) / 0.12)); if (fk > 0 && o.flower !== false) { ctx.save(); ctx.translate(sway, -h); ctx.scale(fk, fk); flower(ctx, 0, 80, 1, { color: o.color, t }); ctx.restore(); }
    ctx.restore();
  }
  function fog(ctx, t, o = {}) {
    const y = o.y ?? H() * 0.6, h = o.h ?? 200, colr = o.color || '#FFFFFF', a = o.alpha ?? 0.25;
    ctx.save(); for (let i = 0; i < 6; i++) { const x = ((i * 420 + t * 18 * (1 + i * 0.2)) % (W() + 800)) - 400, g = ctx.createRadialGradient(x, y, 0, x, y, 420); g.addColorStop(0, rgba(colr, a)); g.addColorStop(1, rgba(colr, 0)); ctx.save(); ctx.translate(x, y); ctx.scale(1, h / 420); ctx.translate(-x, -y); ctx.fillStyle = g; ctx.fillRect(x - 420, y - 420, 840, 840); ctx.restore(); } ctx.restore();
  }
  K.nature = { sky, sun, moon, clouds, stars, rain, snow, leaves, ridges, hills, water, grass, tree, flower, plant, fog, SKY };
})();
