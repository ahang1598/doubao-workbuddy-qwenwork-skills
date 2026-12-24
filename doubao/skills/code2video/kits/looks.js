// 积木：风格卡的画法（普通脚本，挂在 window.KIT.looks）。film.json 写了 look 时自动带上，不用在 scene.js 里调。
// 配色、字体、画法这些数据在 kits/looks.json；这里只放要画的东西：
//   paint(g, id, W, H)        底：一次画好缓存（纸纹、渐变、网格、颗粒）
//   atmo(ctx, id, t, W, H)    每帧的氛围层（星星闪、光点飘、云走），字卡和自由画面都有
//   deco(ctx, id, s, u, len, W, H, layer)  只给字卡：layer 'back' 在字后面（剪纸山丘、HUD 角框、光线），'front' 在字前面（遮幅）
//   font(role)                字体栈：title / body / num / sub
//   pal(id)                   配色（并上 film.json 里 palette 的覆盖）
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, LOOK = F.look;
  const { rng, rgba, mix, shade, clamp, sm, ramp, back } = F;
  // 字体栈：本机（macOS）有圆体、娃娃体、翩翩体、行楷；云电脑一般只有思源黑体、思源宋体，自动退回
  const SANS = '"PingFang SC","Noto Sans CJK SC","Source Han Sans SC","Microsoft YaHei",sans-serif';
  const FONTS = {
    sans: SANS,
    light: SANS,
    serif: '"Songti SC","STSong","Noto Serif CJK SC","Source Han Serif SC",serif',
    round: '"Yuanti SC","PingFang SC","Noto Sans CJK SC","Source Han Sans SC",sans-serif',
    kid: '"Wawati SC","Yuanti SC","PingFang SC","Noto Sans CJK SC",sans-serif',
    hand: '"HanziPen SC","Hannotate SC","Yuanti SC","PingFang SC","Noto Sans CJK SC",sans-serif',
    brush: '"Xingkai SC","Kaiti SC","STKaiti","Noto Serif CJK SC",serif',
    kai: '"Kaiti SC","STKaiti","Noto Serif CJK SC",serif',
    num: '"DIN Alternate","Avenir Next","PingFang SC","Noto Sans CJK SC",sans-serif',
    mono: '"SF Mono","Menlo","JetBrains Mono","Noto Sans Mono CJK SC","Source Han Mono SC","PingFang SC",monospace',
    didot: '"Didot","Bodoni 72","Songti SC","Noto Serif CJK SC",serif',
  };
  const WEIGHT = { light: 300, serif: 700, kid: 400, hand: 600, brush: 400, kai: 600, didot: 400 };
  const font = role => FONTS[(LOOK && LOOK.font && LOOK.font[role]) || 'sans'] || SANS;
  const weight = role => WEIGHT[(LOOK && LOOK.font && LOOK.font[role]) || 'sans'] || (role === 'title' ? 800 : 600);
  const USER = F.TL.palette || null;
  const pal = () => {
    if (!LOOK) return null;
    const p = { ...LOOK.pal };
    if (USER) { if (USER.bg) p.bg = USER.bg; if (USER.ink) p.ink = USER.ink; if (USER.dim) p.dim = USER.dim; if (USER.accent) p.gold = USER.accent; }
    return p;
  };

  // ───────── 底 ─────────
  function grain(g, W, H, seed, n, light, dark) { const r = rng(seed); for (let i = 0; i < n; i++) { g.fillStyle = r() < 0.5 ? light(r) : dark(r); g.fillRect(r() * W, r() * H, 1 + r() * 1.4, 1 + r() * 1.4); } }
  function fibers(g, W, H, seed, n, colr) { const r = rng(seed); g.lineCap = 'round'; for (let i = 0; i < n; i++) { const x = r() * W, y = r() * H, len = 8 + r() * 30, a = r() * Math.PI; g.strokeStyle = colr(r); g.lineWidth = 0.6 + r() * 0.9; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a) * len * 0.5 + (r() - 0.5) * 6, y + Math.sin(a) * len * 0.5 + (r() - 0.5) * 6, x + Math.cos(a) * len, y + Math.sin(a) * len); g.stroke(); } }
  function vignette(g, W, H, a, colr = '0,0,0', inner = 0.45) { const v = g.createRadialGradient(W / 2, H / 2, H * inner, W / 2, H / 2, H * 1.15); v.addColorStop(0, `rgba(${colr},0)`); v.addColorStop(1, `rgba(${colr},${a})`); g.fillStyle = v; g.fillRect(0, 0, W, H); }
  const PAINT = {
    papercut(g, W, H, p) {
      const gr = g.createRadialGradient(W * 0.5, H * 0.38, 0, W * 0.5, H * 0.45, H * 1.1); gr.addColorStop(0, shade(p.bg, 1.03)); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      fibers(g, W, H, 41, 2200, r => `rgba(150,110,70,${0.03 + r() * 0.05})`);
      grain(g, W, H, 42, 14000, r => `rgba(255,255,255,${0.08 + r() * 0.1})`, r => `rgba(120,90,60,${0.03 + r() * 0.05})`);
      vignette(g, W, H, 0.16, '120,90,60', 0.55);
    },
    'papercut-night'(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, p.bg2); gr.addColorStop(1, p.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      fibers(g, W, H, 43, 1600, r => `rgba(255,240,220,${0.015 + r() * 0.03})`);
      grain(g, W, H, 44, 12000, r => `rgba(255,240,220,${0.03 + r() * 0.04})`, r => `rgba(0,0,10,${0.05 + r() * 0.06})`);
      vignette(g, W, H, 0.4, '5,6,20');
    },
    boxfolk(g, W, H, p) {
      const gr = g.createRadialGradient(W * 0.5, H * 0.3, 0, W * 0.5, H * 0.5, H * 1.2); gr.addColorStop(0, shade(p.bg, 1.12)); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      grain(g, W, H, 45, 12000, r => `rgba(255,245,230,${0.02 + r() * 0.035})`, r => `rgba(0,0,10,${0.05 + r() * 0.05})`);
      vignette(g, W, H, 0.35, '4,6,16');
    },
    glowline(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, W * 0.3, H); gr.addColorStop(0, p.bg); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const hl = g.createRadialGradient(W * 0.62, H * 0.35, 0, W * 0.62, H * 0.35, H * 0.9); hl.addColorStop(0, rgba(p.line, 0.16)); hl.addColorStop(1, rgba(p.line, 0)); g.fillStyle = hl; g.fillRect(0, 0, W, H);
      g.strokeStyle = rgba(p.line, 0.07); g.lineWidth = 1;
      for (let x = 0; x <= W; x += 64) { g.beginPath(); g.moveTo(x + 0.5, 0); g.lineTo(x + 0.5, H); g.stroke(); }
      for (let y = 0; y <= H; y += 64) { g.beginPath(); g.moveTo(0, y + 0.5); g.lineTo(W, y + 0.5); g.stroke(); }
      g.fillStyle = rgba(p.line, 0.16); for (let x = 0; x <= W; x += 64) for (let y = 0; y <= H; y += 64) g.fillRect(x - 1, y - 1, 2, 2);
      grain(g, W, H, 46, 9000, r => `rgba(200,210,255,${0.02 + r() * 0.03})`, r => `rgba(0,0,20,${0.04 + r() * 0.05})`);
      vignette(g, W, H, 0.5, '6,4,24');
    },
    trailer(g, W, H, p) {
      const gr = g.createRadialGradient(W * 0.5, H * 0.45, 0, W * 0.5, H * 0.5, H * 1.05); gr.addColorStop(0, p.bg2); gr.addColorStop(0.55, mix(p.bg2, p.bg, 0.6)); gr.addColorStop(1, shade(p.bg, 0.6)); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      grain(g, W, H, 47, 16000, r => `rgba(220,230,255,${0.025 + r() * 0.04})`, r => `rgba(0,0,20,${0.05 + r() * 0.06})`);
      vignette(g, W, H, 0.55, '2,6,24', 0.4);
    },
    storm(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, p.bg); gr.addColorStop(0.65, p.bg2); gr.addColorStop(1, shade(p.bg2, 1.08)); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const r = rng(48);
      for (let i = 0; i < 26; i++) { const x = r() * W, y = r() * H * 0.6, rx = 200 + r() * 420, ry = 40 + r() * 90, cg = g.createRadialGradient(x, y, 0, x, y, rx); cg.addColorStop(0, `rgba(10,14,24,${0.10 + r() * 0.12})`); cg.addColorStop(1, 'rgba(10,14,24,0)'); g.save(); g.translate(x, y); g.scale(1, ry / rx); g.translate(-x, -y); g.fillStyle = cg; g.fillRect(x - rx, y - rx, rx * 2, rx * 2); g.restore(); }
      grain(g, W, H, 49, 12000, r => `rgba(220,230,255,${0.02 + r() * 0.03})`, r => `rgba(0,0,10,${0.05 + r() * 0.05})`);
      vignette(g, W, H, 0.5, '4,6,12');
    },
    punch(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H);
      grain(g, W, H, 50, 9000, r => `rgba(255,255,255,${0.1 + r() * 0.1})`, r => `rgba(60,50,40,${0.03 + r() * 0.04})`);
    },
  };
  const CACHE = {};
  function paint(g, id, W, H) {
    const p = pal(); if (!p || !PAINT[id]) return false;
    const key = id + W + 'x' + H;
    if (!CACHE[key]) { const cv = document.createElement('canvas'); cv.width = W; cv.height = H; PAINT[id](cv.getContext('2d'), W, H, p); CACHE[key] = cv; }
    g.drawImage(CACHE[key], 0, 0); return true;
  }

  // ───────── 氛围层（只由整片秒数 t 决定） ─────────
  const R0 = rng(733), STARS = Array.from({ length: 90 }, () => ({ x: R0(), y: R0() * 0.62, s: 0.8 + R0() * 2.2, ph: R0() * 6.28, sp: 0.6 + R0() * 1.6 }));
  const MOTES = Array.from({ length: 60 }, () => ({ x: R0(), y: R0(), s: 1 + R0() * 2.6, vx: (R0() - 0.5) * 0.006, vy: -0.003 - R0() * 0.008, ph: R0() * 6.28 }));
  const w01 = v => v - Math.floor(v);
  function stars(ctx, t, W, H, colr, k = 1) {
    ctx.save();
    for (const s of STARS) { const a = (0.35 + 0.65 * (0.5 + 0.5 * Math.sin(t * s.sp + s.ph))) * k; ctx.globalAlpha = a; ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(s.x * W, s.y * H, s.s, 0, Math.PI * 2); ctx.fill(); if (s.s > 2.4) { ctx.globalAlpha = a * 0.35; ctx.fillRect(s.x * W - s.s * 3, s.y * H - 0.6, s.s * 6, 1.2); ctx.fillRect(s.x * W - 0.6, s.y * H - s.s * 3, 1.2, s.s * 6); } }
    ctx.restore();
  }
  function motes(ctx, t, W, H, colr, k = 1, glow = 0) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (const m of MOTES) { const x = w01(m.x + m.vx * t) * W, y = w01(m.y + m.vy * t) * H, a = (0.18 + 0.22 * Math.sin(t * 1.1 + m.ph)) * k; if (a <= 0) continue; ctx.globalAlpha = a; if (glow) { const g = ctx.createRadialGradient(x, y, 0, x, y, m.s * glow); g.addColorStop(0, colr); g.addColorStop(1, rgba('#000000', 0)); ctx.fillStyle = g; ctx.fillRect(x - m.s * glow, y - m.s * glow, m.s * glow * 2, m.s * glow * 2); } else { ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(x, y, m.s, 0, Math.PI * 2); ctx.fill(); } }
    ctx.restore();
  }
  const ATMO = {
    'papercut-night'(ctx, t, W, H, p) { stars(ctx, t, W, H, p.c1, 0.8); },
    boxfolk(ctx, t, W, H, p) {
      stars(ctx, t, W, H, '#FFF6DE', 0.9);
      const c = (t % 9) / 9; if (c < 0.12) { const u = c / 0.12, x = W * (0.75 - 0.4 * u), y = H * (0.08 + 0.18 * u); ctx.save(); ctx.globalAlpha = Math.sin(u * Math.PI) * 0.8; const g = ctx.createLinearGradient(x, y, x + 160, y - 70); g.addColorStop(0, '#FFF6DE'); g.addColorStop(1, 'rgba(255,246,222,0)'); ctx.strokeStyle = g; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + 160, y - 70); ctx.stroke(); ctx.restore(); }
    },
    glowline(ctx, t, W, H, p) {
      motes(ctx, t, W, H, rgba(p.line, 0.9), 0.9, 5);
      const y = ((t * 0.06) % 1.3 - 0.15) * H; ctx.save(); const g = ctx.createLinearGradient(0, y - 60, 0, y + 60); g.addColorStop(0, rgba(p.line, 0)); g.addColorStop(0.5, rgba(p.line, 0.05)); g.addColorStop(1, rgba(p.line, 0)); ctx.fillStyle = g; ctx.fillRect(0, y - 60, W, 120); ctx.restore();
    },
    trailer(ctx, t, W, H, p) {
      motes(ctx, t, W, H, rgba(p.c4 || '#FFFFFF', 0.9), 1, 6);
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; const a = 0.06 + 0.03 * Math.sin(t * 0.4);
      for (const [ang, w] of [[-0.35, 0.12], [-0.1, 0.07], [0.22, 0.1]]) { ctx.save(); ctx.translate(W * 0.5, -H * 0.15); ctx.rotate(ang + Math.sin(t * 0.15 + ang) * 0.04); const g = ctx.createLinearGradient(0, 0, 0, H * 1.3); g.addColorStop(0, rgba(p.gold, a)); g.addColorStop(1, rgba(p.gold, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(-W * w * 0.1, 0); ctx.lineTo(W * w * 0.1, 0); ctx.lineTo(W * w, H * 1.3); ctx.lineTo(-W * w, H * 1.3); ctx.closePath(); ctx.fill(); ctx.restore(); }
      ctx.restore();
    },
    storm(ctx, t, W, H, p) {
      ctx.save();
      for (let i = 0; i < 5; i++) { const x = w01(0.1 + i * 0.23 + t * 0.006 * (1 + i * 0.3)) * (W + 900) - 450, y = H * (0.1 + 0.08 * i), rx = 380 + 60 * i; const g = ctx.createRadialGradient(x, y, 0, x, y, rx); g.addColorStop(0, 'rgba(8,11,20,0.22)'); g.addColorStop(1, 'rgba(8,11,20,0)'); ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.25); ctx.translate(-x, -y); ctx.fillStyle = g; ctx.fillRect(x - rx, y - rx, rx * 2, rx * 2); ctx.restore(); }
      motes(ctx, t, W, H, rgba(p.c1, 0.6), 0.5);
      ctx.restore();
    },
  };
  function atmo(ctx, id, t, W, H) { const p = pal(); if (!p || !ATMO[id]) return false; ATMO[id](ctx, t, W, H, p); return true; }

  // ───────── 字卡装饰 ─────────
  // 剪纸小件：带投影的平涂形状
  const cut = (ctx, path, fill, k = 1) => F.shape(ctx, path, fill, { style: 'paper', alpha: k });
  function hillsLayer(ctx, W, H, y, amp, seed, fill, off = 0) { const r = rng(seed), ph = [r() * 6, r() * 6, r() * 6]; cut(ctx, c => { c.moveTo(-20, H + 20); for (let x = -20; x <= W + 20; x += 24) c.lineTo(x, y - amp * (0.55 * Math.sin((x + off) / 260 + ph[0]) + 0.3 * Math.sin((x + off) / 120 + ph[1]) + 0.15 * Math.sin((x + off) / 55 + ph[2]))); c.lineTo(W + 20, H + 20); c.closePath(); }, fill); }
  function cloudCut(ctx, x, y, s, fill) { cut(ctx, c => { for (const [dx, dy, rr] of [[0, 0, 38], [42, -16, 50], [92, 0, 38], [46, 10, 36]]) { c.moveTo(x + (dx + rr) * s, y + dy * s); c.arc(x + dx * s, y + dy * s, rr * s, 0, Math.PI * 2); } }, fill); }
  function sunCut(ctx, x, y, r, fill, t) { cut(ctx, c => { const n = 12; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2 + t * 0.15; c.moveTo(x + Math.cos(a - 0.12) * r * 1.25, y + Math.sin(a - 0.12) * r * 1.25); c.lineTo(x + Math.cos(a) * r * 1.62, y + Math.sin(a) * r * 1.62); c.lineTo(x + Math.cos(a + 0.12) * r * 1.25, y + Math.sin(a + 0.12) * r * 1.25); c.closePath(); } }, shade(fill, 1.08)); cut(ctx, c => c.arc(x, y, r, 0, Math.PI * 2), fill); }
  const DECO = {
    papercut(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return;
      sunCut(ctx, W - 170, 140, 56, p.c1, t);
      cloudCut(ctx, ((t * 14) % (W + 400)) - 200, 84, 0.8, '#FFFFFF'); cloudCut(ctx, ((t * 9 + 900) % (W + 400)) - 200, 128, 0.6, '#FFFFFF');
      hillsLayer(ctx, W, H, H - 150, 60, 7, mix(p.grass, p.bg, 0.35), t * 6);
      hillsLayer(ctx, W, H, H - 80, 45, 9, p.grass, t * 10);
    },
    'papercut-night'(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return;
      const mx = W - 230, my = 170; ctx.save(); const g = ctx.createRadialGradient(mx, my, 0, mx, my, 220); g.addColorStop(0, rgba(p.c1, 0.35)); g.addColorStop(1, rgba(p.c1, 0)); ctx.fillStyle = g; ctx.fillRect(mx - 220, my - 220, 440, 440); ctx.restore();
      cut(ctx, c => { c.arc(mx, my, 70, 0, Math.PI * 2); c.moveTo(mx + 44 + 58, my - 24); c.arc(mx + 44, my - 24, 58, 0, Math.PI * 2, true); }, p.c1);
      hillsLayer(ctx, W, H, H - 150, 55, 11, mix(p.grass, p.bg, 0.3), t * 5);
      hillsLayer(ctx, W, H, H - 85, 40, 13, shade(p.grass, 0.8), t * 8);
      const r = rng(17); for (let i = 0; i < 5; i++) { const x = 140 + i * 390 + r() * 120, y = H - 120 - r() * 30; cut(ctx, c => { c.rect(x, y, 70, 54); c.moveTo(x - 10, y); c.lineTo(x + 35, y - 40); c.lineTo(x + 80, y); c.closePath(); }, shade(p.grass, 0.65)); ctx.save(); ctx.fillStyle = p.gold; ctx.shadowColor = p.gold; ctx.shadowBlur = 16; ctx.globalAlpha = 0.8 + 0.2 * Math.sin(t * 2 + i); ctx.fillRect(x + 22, y + 16, 24, 20); ctx.restore(); }
    },
    boxfolk(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return;
      const R = 1400, cx = W / 2, cy = H + R - 150, rot = t * 0.01;
      cut(ctx, c => c.arc(cx, cy, R, 0, Math.PI * 2), mix(p.box, p.bg, 0.45));
      ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot);
      for (const [a, kind] of [[-0.28, 'tree'], [-0.12, 'house'], [0.1, 'tree'], [0.24, 'house']]) {
        ctx.save(); ctx.rotate(a); ctx.translate(0, -R);
        if (kind === 'tree') { cut(ctx, c => { c.rect(-6, -40, 12, 40); }, shade(p.box, 0.6)); cut(ctx, c => { c.moveTo(0, -120); c.lineTo(36, -36); c.lineTo(-36, -36); c.closePath(); }, p.c2); }
        else { cut(ctx, c => { c.rect(-40, -60, 80, 60); c.moveTo(-50, -60); c.lineTo(0, -100); c.lineTo(50, -60); c.closePath(); }, p.box); ctx.save(); ctx.fillStyle = p.gold; ctx.shadowColor = p.gold; ctx.shadowBlur = 14; ctx.fillRect(-12, -44, 24, 22); ctx.restore(); }
        ctx.restore();
      }
      ctx.restore();
    },
    glowline(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return;
      const a = sm(ramp(u, 0, 0.6)), m = 110, L = 70;
      ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = p.line; ctx.lineWidth = 3; ctx.shadowColor = rgba(p.line, 0.9); ctx.shadowBlur = 12; ctx.lineCap = 'round';
      for (const [x, y, dx, dy] of [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m - 60, 1, -1], [W - m, H - m - 60, -1, -1]]) { ctx.beginPath(); ctx.moveTo(x, y + dy * L); ctx.lineTo(x, y); ctx.lineTo(x + dx * L, y); ctx.stroke(); }
      ctx.restore();
    },
    trailer(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'front') return;
      const bar = 70 * sm(ramp(u, 0, 0.5)); ctx.save(); ctx.fillStyle = '#000'; ctx.globalAlpha = 0.85; ctx.fillRect(0, 0, W, bar); ctx.fillRect(0, H - bar, W, bar); ctx.restore();
    },
    storm(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back' || !K.nature) return;
      K.nature.ridges(ctx, t, { layers: 3, y: H - 120, amp: 90, colors: [mix(p.bg2, p.bg, 0.2), shade(p.bg, 0.8), shade(p.bg, 0.55)], seed: 5 });
    },
    punch(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return;
      const k = sm(ramp(u, 0, 0.5));
      ctx.save(); ctx.fillStyle = p.gold; ctx.beginPath(); ctx.arc(W - 120 + (1 - k) * 300, H - 90, 260, 0, Math.PI * 2); ctx.fill();
      ctx.translate(130 - (1 - k) * 300, 120); ctx.rotate(-0.18 + Math.sin(t * 0.3) * 0.02); ctx.fillStyle = p.c1; ctx.fillRect(-170, -70, 340, 140); ctx.restore();
    },
  };
  function deco(ctx, id, s, u, len, W, H, layer) { const p = pal(); if (!p || !DECO[id]) return; DECO[id](ctx, s, u, len, W, H, layer, p, (s.at || 0) + u); }

  // ───────── 第二批：暗色数据地图、软件界面、字幕新闻、乐谱时间轴、深蓝词卡、数据实体化 ─────────
  const gridLines = (g, W, H, step, colr, w = 1) => { g.strokeStyle = colr; g.lineWidth = w; for (let x = 0; x <= W; x += step) { g.beginPath(); g.moveTo(x + 0.5, 0); g.lineTo(x + 0.5, H); g.stroke(); } for (let y = 0; y <= H; y += step) { g.beginPath(); g.moveTo(0, y + 0.5); g.lineTo(W, y + 0.5); g.stroke(); } };
  Object.assign(PAINT, {
    datamap(g, W, H, p) {
      const gr = g.createRadialGradient(W * 0.5, H * 0.45, 0, W * 0.5, H * 0.5, H * 1.1); gr.addColorStop(0, p.bg2); gr.addColorStop(1, p.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      // 经纬网：中间鼓起的弧线，像地球表面
      g.strokeStyle = rgba(p.line, 0.10); g.lineWidth = 1.2;
      for (let i = -6; i <= 6; i++) { g.beginPath(); for (let y = -20; y <= H + 20; y += 20) { const k = (y - H / 2) / (H * 0.9), x = W / 2 + i * 150 * Math.sqrt(Math.max(0, 1 - k * k)); y === -20 ? g.moveTo(x, y) : g.lineTo(x, y); } g.stroke(); }
      for (let j = -4; j <= 4; j++) { g.beginPath(); for (let x = -20; x <= W + 20; x += 20) { const k = (x - W / 2) / (W * 0.7), y = H / 2 + j * 110 + Math.sign(j) * 30 * (1 - k * k); x === -20 ? g.moveTo(x, y) : g.lineTo(x, y); } g.stroke(); }
      const r = rng(61); g.fillStyle = rgba(p.line, 0.22); for (let i = 0; i < 900; i++) { const x = r() * W, y = r() * H, d = Math.hypot((x - W / 2) / W, (y - H / 2) / H); if (r() < 1 - d * 1.6) g.fillRect(x, y, 2, 2); }
      grain(g, W, H, 62, 8000, r2 => `rgba(200,230,255,${0.02 + r2() * 0.03})`, r2 => `rgba(0,0,10,${0.05 + r2() * 0.05})`);
      vignette(g, W, H, 0.55, '2,6,14');
    },
    software(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H);
      const dark = (parseInt(p.bg.slice(1, 3), 16) < 128); g.fillStyle = rgba(dark ? '#FFFFFF' : '#000000', 0.06);
      for (let x = 24; x < W; x += 32) for (let y = 24; y < H; y += 32) g.fillRect(x, y, 2, 2);
      g.fillStyle = rgba(dark ? '#000000' : '#FFFFFF', dark ? 0.35 : 0.7); g.fillRect(0, 0, W, 36); g.fillStyle = rgba(dark ? '#FFFFFF' : '#000000', 0.08); g.fillRect(0, 36, W, 1);
      g.font = `600 18px ${SANS}`; g.fillStyle = rgba(dark ? '#FFFFFF' : '#000000', 0.55); g.textBaseline = 'middle'; ['  文件', '编辑', '运行', '视图', '帮助'].forEach((m, i) => g.fillText(m, 40 + i * 74, 18));
    },
    news(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, W, H); gr.addColorStop(0, p.bg2); gr.addColorStop(1, p.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      g.save(); g.globalAlpha = 0.06; g.strokeStyle = '#FFFFFF'; g.lineWidth = 2; for (let x = -H; x < W; x += 46) { g.beginPath(); g.moveTo(x, H); g.lineTo(x + H * 0.6, 0); g.stroke(); } g.restore();
      const gl = g.createRadialGradient(W * 0.82, H * 0.2, 0, W * 0.82, H * 0.2, H * 0.8); gl.addColorStop(0, rgba(p.c2, 0.16)); gl.addColorStop(1, rgba(p.c2, 0)); g.fillStyle = gl; g.fillRect(0, 0, W, H);
      const gb = g.createRadialGradient(W * 0.1, H * 0.85, 0, W * 0.1, H * 0.85, H * 0.7); gb.addColorStop(0, rgba(p.c3, 0.12)); gb.addColorStop(1, rgba(p.c3, 0)); g.fillStyle = gb; g.fillRect(0, 0, W, H);
      vignette(g, W, H, 0.45, '0,0,0');
    },
    score(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H);
      gridLines(g, W, H, 40, rgba(p.ink, 0.05)); gridLines(g, W, H, 160, rgba(p.ink, 0.10));
      fibers(g, W, H, 63, 900, r => rgba(p.ink, 0.015 + r() * 0.02));
    },
    wordcard(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, p.bg); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      g.save(); g.globalAlpha = 0.05; g.fillStyle = '#FFFFFF'; for (let x = -H; x < W; x += 90) { g.beginPath(); g.moveTo(x, H); g.lineTo(x + 40, H); g.lineTo(x + 40 + H * 0.5, 0); g.lineTo(x + H * 0.5, 0); g.closePath(); g.fill(); } g.restore();
      vignette(g, W, H, 0.3, '4,10,24');
    },
    datafy(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H);
      const hz = H * 0.66, sky = g.createLinearGradient(0, 0, 0, hz); sky.addColorStop(0, p.bg); sky.addColorStop(1, p.bg2); g.fillStyle = sky; g.fillRect(0, 0, W, hz);
      const glow = g.createRadialGradient(W / 2, hz, 0, W / 2, hz, W * 0.55); glow.addColorStop(0, rgba(p.line, 0.22)); glow.addColorStop(1, rgba(p.line, 0)); g.fillStyle = glow; g.fillRect(0, hz - H * 0.4, W, H * 0.8);
      g.strokeStyle = rgba(p.line, 0.16); g.lineWidth = 1.2;   // 透视地面网格
      for (let i = -14; i <= 14; i++) { g.beginPath(); g.moveTo(W / 2 + i * 30, hz); g.lineTo(W / 2 + i * 260, H); g.stroke(); }
      for (let j = 1; j <= 9; j++) { const y = hz + (H - hz) * Math.pow(j / 9, 1.8); g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
      grain(g, W, H, 64, 7000, r => `rgba(200,220,255,${0.02 + r() * 0.03})`, r => `rgba(0,0,0,${0.05 + r() * 0.05})`);
    },
  });
  Object.assign(ATMO, {
    datamap(ctx, t, W, H, p) { motes(ctx, t, W, H, rgba(p.line, 0.8), 0.7, 4); const y = ((t * 0.08) % 1.2 - 0.1) * H; ctx.save(); const g = ctx.createLinearGradient(0, y - 40, 0, y + 40); g.addColorStop(0, rgba(p.line, 0)); g.addColorStop(0.5, rgba(p.line, 0.06)); g.addColorStop(1, rgba(p.line, 0)); ctx.fillStyle = g; ctx.fillRect(0, y - 40, W, 80); ctx.restore(); },
    datafy(ctx, t, W, H, p) { motes(ctx, t, W, H, rgba(p.line, 0.85), 0.8, 5); },
    news(ctx, t, W, H, p) { const x = ((t * 0.05) % 1.4 - 0.2) * W; ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createLinearGradient(x - 300, 0, x + 300, 0); g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, 'rgba(255,255,255,0.035)'); g.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.fillRect(x - 300, 0, 600, H); ctx.restore(); },
  });
  Object.assign(DECO, {
    datamap(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.6)), m = 96, L = 64;
      ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = p.line; ctx.lineWidth = 3; ctx.shadowColor = rgba(p.line, 0.9); ctx.shadowBlur = 10; ctx.lineCap = 'round';
      for (const [x, y, dx, dy] of [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m - 60, 1, -1], [W - m, H - m - 60, -1, -1]]) { ctx.beginPath(); ctx.moveTo(x, y + dy * L); ctx.lineTo(x, y); ctx.lineTo(x + dx * L, y); ctx.stroke(); }
      ctx.shadowBlur = 0; ctx.font = `600 20px ${FONTS.mono}`; ctx.fillStyle = rgba(p.line, 0.75); ctx.textBaseline = 'middle';
      ctx.fillText(`LAT ${(31.2 + Math.sin(t * 0.2) * 0.5).toFixed(2)}°N   LON ${(121.5 + Math.cos(t * 0.2) * 0.5).toFixed(2)}°E`, m + 14, m - 26);
      ctx.textAlign = 'right'; ctx.fillText(`DATA · ${String(Math.floor(t * 10) % 1000).padStart(3, '0')}`, W - m - 14, m - 26); ctx.restore();
    },
    software(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.4)), x = 150, y = 96, w = W - 300, h = H - 250, dark = (parseInt(p.bg.slice(1, 3), 16) < 128);
      ctx.save(); ctx.globalAlpha *= a; ctx.shadowColor = 'rgba(0,0,0,0.4)'; ctx.shadowBlur = 50; ctx.shadowOffsetY = 18; ctx.fillStyle = p.chip; K.shots.rr(ctx, x, y, w, h, 16); ctx.fill(); ctx.shadowColor = 'transparent';
      ctx.fillStyle = dark ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.04)'; ctx.fillRect(x, y + 48, w, 1);
      for (const [i, col] of ['#FF5F57', '#FEBC2E', '#28C840'].entries()) { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x + 30 + i * 24, y + 24, 8, 0, Math.PI * 2); ctx.fill(); }
      ctx.font = `600 20px ${FONTS.mono}`; ctx.fillStyle = p.dim; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText((s.card && (s.card.file || s.card.kicker)) || 'lesson.py', x + w / 2, y + 24); ctx.restore();
    },
    news(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'front') return; const a = sm(ramp(u, 0.2, 0.7));
      ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = p.c2; ctx.fillRect(110, 76, 130, 46); ctx.font = `900 26px ${SANS}`; ctx.fillStyle = '#FFFFFF'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('科普', 175, 99);
      ctx.fillStyle = 'rgba(255,255,255,0.9)'; ctx.font = `700 22px ${FONTS.num}`; ctx.textAlign = 'left'; ctx.fillText((s.card && s.card.kicker) || 'KNOWLEDGE  NEWS', 260, 99);
      const live = 0.5 + 0.5 * Math.sin(t * 5); ctx.fillStyle = `rgba(255,59,59,${0.5 + 0.5 * live})`; ctx.beginPath(); ctx.arc(W - 150, 99, 9, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = '#FFFFFF'; ctx.fillText('LIVE', W - 132, 99); ctx.restore();
    },
    score(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const bpm = F.TL.bpm || 100, beat = Math.floor(t * bpm / 60), n = beat % 4;
      ctx.save(); ctx.font = `700 26px ${FONTS.mono}`; ctx.textBaseline = 'middle';
      for (let i = 0; i < 4; i++) { ctx.fillStyle = i === n ? p.gold : rgba(p.ink, 0.35); ctx.fillText(String(i + 1).padStart(2, '0'), 110 + i * 64, 92); }
      ctx.fillStyle = rgba(p.ink, 0.5); ctx.textAlign = 'right'; ctx.fillText(`♩=${bpm}   ${String(Math.floor(beat / 4) + 1).padStart(3, '0')}`, W - 110, 92);
      // 播放线：顶上一条刻度尺上走的橙色标，往下只拖一道很淡的线（不压字）
      const x = 100 + ((t * bpm / 60) % 16) / 16 * (W - 200); ctx.strokeStyle = rgba(p.ink, 0.25); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(100, 120); ctx.lineTo(W - 100, 120); ctx.stroke(); for (let i = 0; i <= 16; i++) { const xx = 100 + i / 16 * (W - 200); ctx.beginPath(); ctx.moveTo(xx, 120); ctx.lineTo(xx, i % 4 ? 128 : 136); ctx.stroke(); }
      ctx.fillStyle = p.gold; ctx.beginPath(); ctx.moveTo(x - 10, 106); ctx.lineTo(x + 10, 106); ctx.lineTo(x, 122); ctx.closePath(); ctx.fill(); ctx.strokeStyle = rgba(p.gold, 0.18); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, 124); ctx.lineTo(x, H - 230); ctx.stroke(); ctx.restore();
    },
    wordcard(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.4)), k = back(ramp(u, 0, 0.5));
      ctx.save(); ctx.globalAlpha *= a; ctx.translate(W / 2, H * 0.47); ctx.scale(0.92 + 0.08 * k, 0.92 + 0.08 * k); ctx.translate(-W / 2, -H * 0.47);
      ctx.shadowColor = 'rgba(0,0,0,0.35)'; ctx.shadowBlur = 40; ctx.shadowOffsetY = 14; ctx.fillStyle = p.chip; K.shots.rr(ctx, 170, 120, W - 340, H - 330, 34); ctx.fill(); ctx.shadowColor = 'transparent';
      ctx.fillStyle = p.gold; K.shots.rr(ctx, 170, 120, 16, H - 330, 8); ctx.fill(); ctx.restore();
    },
    datafy(ctx, s, u, len, W, H, layer, p, t) {
      // 侧边玻璃数据面板只给内容集中在中间的字卡；要点、对比、全诗这些占满宽度的字卡不放，免得压字
      if (layer !== 'back' || !['title', 'stat', 'chart', 'question', 'words', 'count', 'reveal', 'ask'].includes((s.card || {}).type)) return; const a = sm(ramp(u, 0.1, 0.7));
      ctx.save(); ctx.globalAlpha *= a * 0.9; ctx.fillStyle = 'rgba(255,255,255,0.05)'; ctx.strokeStyle = rgba(p.line, 0.35); ctx.lineWidth = 1.5; K.shots.rr(ctx, W - 360, 140, 250, H - 400, 18); ctx.fill(); ctx.stroke();
      ctx.font = `600 20px ${FONTS.mono}`; ctx.fillStyle = rgba(p.line, 0.8); ctx.textBaseline = 'middle'; for (let i = 0; i < 6; i++) { const v = (Math.sin(t * 0.7 + i) * 0.5 + 0.5); ctx.fillText(`${['NODE', 'FLOW', 'RATE', 'SUM', 'MAX', 'AVG'][i]}  ${(v * 100).toFixed(1)}`, W - 336, 186 + i * 52); ctx.fillStyle = rgba(p.line, 0.25); ctx.fillRect(W - 336, 206 + i * 52, 200 * v, 4); ctx.fillStyle = rgba(p.line, 0.8); }
      ctx.restore();
    },
  });

  // ───────── 第三批：歌词动态字、手账拼贴、像素 RPG、3D 卡通 ─────────
  const beatK = t => { const bpm = F.TL.bpm || 100, b = t * bpm / 60; return { b, f: b % 1, n: Math.floor(b) }; };
  function smiley(ctx, x, y, r, t, p) { const { f, n } = beatK(t), sq = 1 + 0.12 * Math.exp(-f * 6), tilt = (n % 2 ? 1 : -1) * 0.12; ctx.save(); ctx.translate(x, y); ctx.rotate(tilt); ctx.scale(sq, 2 - sq); ctx.fillStyle = p.gold; ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.fill(); ctx.strokeStyle = '#111111'; ctx.lineWidth = r * 0.08; ctx.stroke(); ctx.fillStyle = '#111111'; for (const sx of [-1, 1]) { ctx.beginPath(); ctx.ellipse(sx * r * 0.33, -r * 0.18, r * 0.09, r * 0.16, 0, 0, Math.PI * 2); ctx.fill(); } ctx.beginPath(); ctx.arc(0, r * 0.05, r * 0.5, 0.15 * Math.PI, 0.85 * Math.PI); ctx.lineWidth = r * 0.09; ctx.stroke(); ctx.restore(); }
  Object.assign(PAINT, {
    lyric(g, W, H, p) { g.fillStyle = p.bg; g.fillRect(0, 0, W, H); grain(g, W, H, 71, 9000, r => rgba(p.ink, 0.02 + r() * 0.03), r => rgba(p.ink, 0.02 + r() * 0.02)); },
    scrapbook(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); fibers(g, W, H, 72, 1600, r => rgba(p.ink, 0.02 + r() * 0.03));
      g.fillStyle = rgba(p.ink, 0.16); for (let x = 30; x < W; x += 36) for (let y = 30; y < H; y += 36) { g.beginPath(); g.arc(x, y, 1.8, 0, Math.PI * 2); g.fill(); }
      grain(g, W, H, 73, 9000, r => `rgba(255,255,255,${0.1 + r() * 0.1})`, r => rgba(p.ink, 0.02 + r() * 0.03)); vignette(g, W, H, 0.12, '60,50,40', 0.6);
    },
    pixel(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, p.bg); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const r = rng(74); g.fillStyle = p.ink; for (let i = 0; i < 110; i++) { const s2 = r() < 0.2 ? 12 : 6; g.globalAlpha = 0.3 + r() * 0.5; g.fillRect(Math.round(r() * W / 6) * 6, Math.round(r() * H * 0.7 / 6) * 6, s2, s2); } g.globalAlpha = 1;
      for (let x = 0; x < W; x += 48) { g.fillStyle = p.c3; g.fillRect(x, H - 72, 48, 24); g.fillStyle = shade(p.c3, 0.7); g.fillRect(x, H - 48, 48, 48); g.fillStyle = shade(p.c3, 1.2); g.fillRect(x + 12, H - 72, 12, 6); }
    },
    toy3d(g, W, H, p) {
      const gr = g.createRadialGradient(W * 0.5, H * 0.38, 0, W * 0.5, H * 0.45, H * 1.1); gr.addColorStop(0, shade(p.bg, 1.04)); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const fl = g.createLinearGradient(0, H * 0.72, 0, H); fl.addColorStop(0, rgba(p.bg2, 0)); fl.addColorStop(1, rgba(shade(p.bg2, 0.9), 0.9)); g.fillStyle = fl; g.fillRect(0, H * 0.72, W, H * 0.28);
      grain(g, W, H, 75, 6000, r => `rgba(255,255,255,${0.05 + r() * 0.08})`, r => rgba(p.ink, 0.01 + r() * 0.02));
    },
  });
  Object.assign(ATMO, {
    pixel(ctx, t, W, H, p) { ctx.save(); ctx.fillStyle = p.gold; for (let i = 0; i < 14; i++) { const ph = (t * 0.7 + i * 0.37) % 1; if (ph > 0.5) continue; ctx.globalAlpha = Math.sin(ph * 2 * Math.PI); const x = ((i * 397) % 1880) + 20, y = ((i * 211) % 600) + 40; ctx.fillRect(x - 3, y - 9, 6, 18); ctx.fillRect(x - 9, y - 3, 18, 6); } ctx.restore(); },
  });
  Object.assign(DECO, {
    lyric(ctx, s, u, len, W, H, layer, p, t) { if (layer !== 'back') return; smiley(ctx, W - 170, H - 300, 62, t, p); ctx.save(); ctx.font = `900 54px ${SANS}`; ctx.fillStyle = rgba(p.ink, 0.12); ctx.fillText('♪', 120, 180); ctx.fillText('♫', W - 260, 190); ctx.restore(); },
    scrapbook(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back' || !K.paper) return; const a = sm(ramp(u, 0, 0.4)); ctx.save(); ctx.globalAlpha *= a;
      K.paper.tape(ctx, 230, 130, 220, { rot: -0.5, color: p.c1 }); K.paper.tape(ctx, W - 230, 130, 220, { rot: 0.45, color: p.c3 });
      K.paper.tape(ctx, 200, H - 230, 180, { rot: 0.4, color: p.c4 }); K.paper.tape(ctx, W - 210, H - 230, 180, { rot: -0.4, color: p.c2 });
      ctx.strokeStyle = rgba(p.gold, 0.7); ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.beginPath(); const sx = W - 140, sy = H / 2; for (let i = 0; i <= 10; i++) { const a2 = -Math.PI / 2 + i * Math.PI * 0.8, r2 = i % 2 ? 14 : 34; i ? ctx.lineTo(sx + Math.cos(a2) * r2, sy + Math.sin(a2) * r2) : ctx.moveTo(sx + Math.cos(a2) * r2, sy + Math.sin(a2) * r2); } ctx.stroke(); ctx.restore();
    },
    pixel(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; ctx.save(); ctx.fillStyle = rgba(p.bg, 0.55); ctx.fillRect(110, 140, W - 220, H - 400); ctx.strokeStyle = p.ink; ctx.lineWidth = 8; ctx.strokeRect(118, 148, W - 236, H - 416); ctx.lineWidth = 3; ctx.strokeRect(132, 162, W - 264, H - 444); ctx.restore();
      if (K.pixel) { K.pixel.bar(ctx, 140, 70, 260, Math.min(1, t / Math.max(1, F.TL.duration)), { label: 'EXP', h: 24 }); K.pixel.ptext(ctx, `LV ${1 + Math.floor(t / Math.max(1, F.TL.duration) * 5)}`, W - 160, 82, { size: 36, align: 'right', color: p.gold }); }
    },
    toy3d(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.5));
      for (const [x, y, r, col, ph] of [[150, 170, 48, p.c1, 0], [W - 170, 200, 36, p.c2, 1.3], [210, H - 300, 30, p.c3, 2.1], [W - 220, H - 320, 52, p.c4, 0.7]]) F.shape(ctx, g => g.arc(x, y + Math.sin(t * 1.4 + ph) * 10, r, 0, Math.PI * 2), col, { style: 'soft3d', alpha: a, stroke: null });
    },
  });

  // ───────── 第四批：扁平、图片纪录片、科技、红色木刻、国风、水彩、白描、剪影四张、Manim、漫画、等轴、打卡地图、钴蓝、蓝图；水墨加山水 ─────────
  const W01 = v => v - Math.floor(v);
  // 平滑起伏的山脊（几条正弦叠加，种子定相位）；底层缓存和每帧都能用
  const ridgeF = (seed, amp) => { const r = rng(seed), fs = [[0.0021, 1], [0.0053, 0.45], [0.013, 0.18], [0.031, 0.06]].map(([f, a]) => [f * (0.8 + r() * 0.4), a, r() * 100]); return x => fs.reduce((s, [f, a, ph]) => s + Math.sin(x * f + ph) * a, 0) * amp; };
  function ridgesAt(g, W, H, y0, gap, n, amp, far, near, seed, dx = 0) { for (let i = 0; i < n; i++) { const f = ridgeF(seed + i * 17, amp * (0.6 + i * 0.35)), by = y0 + i * gap; g.fillStyle = mix(far, near, n === 1 ? 1 : i / (n - 1)); g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W + 10; x += 10) g.lineTo(x, by - f(x + dx * (i + 1))); g.lineTo(W, H); g.closePath(); g.fill(); } }
  function skyG(g, W, H, top, bot, stops = [[0.62, 0.55]]) { const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, top); for (const [at, k] of stops) gr.addColorStop(at, mix(top, bot, k)); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(0, 0, W, H); }
  function glowDisc(g, x, y, r, colr, spread = 5, a = 0.5) { const gl = g.createRadialGradient(x, y, r * 0.5, x, y, r * spread); gl.addColorStop(0, rgba(colr, a)); gl.addColorStop(1, rgba(colr, 0)); g.fillStyle = gl; g.fillRect(x - r * spread, y - r * spread, r * spread * 2, r * spread * 2); g.fillStyle = colr; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); }
  // 屋檐剪影（夜蓝剪影的近景）：几座带翘角的屋顶，窗里亮灯
  function eaves(g, W, H, y, colr, lamp, seed) {
    const r = rng(seed); let x = -40;
    while (x < W + 40) { const w = 220 + r() * 200, h = 80 + r() * 90, top = y - h, eave = 26 + r() * 14; g.fillStyle = colr;
      g.fillRect(x + 20, top, w - 40, H - top);
      g.beginPath(); g.moveTo(x - eave, top + 8); g.quadraticCurveTo(x + 10, top + 4, x + 40, top - 26); g.lineTo(x + w - 40, top - 26); g.quadraticCurveTo(x + w - 10, top + 4, x + w + eave, top + 8); g.lineTo(x + w - 20, top + 14); g.lineTo(x + 20, top + 14); g.closePath(); g.fill();
      g.beginPath(); g.moveTo(x + 60, top - 26); g.quadraticCurveTo(x + w / 2, top - 70 - r() * 20, x + w - 60, top - 26); g.closePath(); g.fill();
      if (lamp) { g.fillStyle = lamp; for (let k = 0; k < 2; k++) if (r() < 0.7) { const wx = x + 50 + r() * (w - 140), wy = top + 34 + r() * 20; g.globalAlpha = 0.9; g.fillRect(wx, wy, 34, 40); g.globalAlpha = 1; g.fillStyle = colr; g.fillRect(wx + 15, wy, 4, 40); g.fillRect(wx, wy + 18, 34, 4); g.fillStyle = lamp; } }
      x += w + 30 + r() * 80; }
  }
  // 祥云（国风）：几个相切的卷云头加一条云尾
  function cloudX(g, x, y, s, colr, a = 1) { g.save(); g.globalAlpha *= a; g.strokeStyle = colr; g.lineWidth = Math.max(2, s * 0.06); g.lineCap = 'round'; g.beginPath(); for (const [dx, dy, r] of [[0, 0, 0.32], [0.42, -0.12, 0.26], [0.78, 0.02, 0.2]]) { g.moveTo(x + (dx + r) * s, y + dy * s); g.arc(x + dx * s, y + dy * s, r * s, 0, Math.PI * 1.6); } g.moveTo(x - 0.3 * s, y + 0.3 * s); g.quadraticCurveTo(x + 0.4 * s, y + 0.45 * s, x + 1.2 * s, y + 0.25 * s); g.stroke(); g.restore(); }
  function sealMark(ctx, x, y, s, text, colr, font) { ctx.save(); ctx.translate(x, y); ctx.rotate(-0.04); ctx.fillStyle = colr; ctx.globalAlpha *= 0.9; ctx.fillRect(-s / 2, -s / 2, s, s); ctx.fillStyle = '#FFF4E6'; ctx.font = `700 ${s * 0.38}px ${font}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; const t2 = [...text]; if (t2.length >= 2) { ctx.fillText(t2[0], s * 0.2, -s * 0.2); ctx.fillText(t2[1], s * 0.2, s * 0.22); if (t2[2]) ctx.fillText(t2[2], -s * 0.2, -s * 0.2); if (t2[3]) ctx.fillText(t2[3], -s * 0.2, s * 0.22); } else ctx.fillText(text, 0, 2); ctx.restore(); }
  const BIG = ['title', 'quote', 'poem', 'end', 'question'];
  Object.assign(PAINT, {
    flat(g, W, H, p) { g.fillStyle = p.bg; g.fillRect(0, 0, W, H); for (const [x, y, r, c, a] of [[W * 0.04, H * 0.08, 230, p.c3, 0.28], [W * 0.97, H * 0.92, 280, p.c1, 0.14], [W * 0.92, H * 0.06, 96, p.c2, 0.22], [W * 0.08, H * 0.94, 70, p.c4, 0.2]]) { g.globalAlpha = a; g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); } g.globalAlpha = 1; },
    photo(g, W, H, p) { const gr = g.createRadialGradient(W * 0.5, H * 0.4, 0, W * 0.5, H * 0.45, H * 1.05); gr.addColorStop(0, p.bg2); gr.addColorStop(1, p.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H); grain(g, W, H, 81, 14000, r => `rgba(255,255,255,${0.02 + r() * 0.04})`, r => `rgba(0,0,0,${0.06 + r() * 0.08})`); vignette(g, W, H, 0.55, '0,0,0', 0.4); },
    tech(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, W, H); gr.addColorStop(0, p.bg); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      g.strokeStyle = rgba(p.line, 0.07); g.lineWidth = 1.2; const hr = 34, hw = hr * Math.sqrt(3); for (let y = 0, row = 0; y < H + hr; y += hr * 1.5, row++) for (let x = (row % 2) * hw / 2; x < W + hw; x += hw) { g.beginPath(); for (let k = 0; k < 6; k++) { const a = Math.PI / 6 + k * Math.PI / 3; k ? g.lineTo(x + Math.cos(a) * hr, y + Math.sin(a) * hr) : g.moveTo(x + Math.cos(a) * hr, y + Math.sin(a) * hr); } g.closePath(); g.stroke(); }
      const r = rng(82); g.lineWidth = 2; for (let i = 0; i < 22; i++) { let x = r() < 0.5 ? r() * W * 0.22 : W - r() * W * 0.22, y = r() * H; g.strokeStyle = rgba(p.line, 0.16 + r() * 0.12); g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 4; k++) { if (k % 2) y += (r() - 0.5) * 220; else x += (x < W / 2 ? 1 : -1) * (40 + r() * 160); g.lineTo(x, y); } g.stroke(); g.fillStyle = rgba(p.line, 0.35); g.beginPath(); g.arc(x, y, 4, 0, Math.PI * 2); g.fill(); }
      vignette(g, W, H, 0.45, '0,0,0', 0.5);
    },
    woodcut(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); fibers(g, W, H, 83, 1400, r => rgba(p.ink, 0.03 + r() * 0.04));
      const sx = W - 200, sy = 196; for (let k = 6; k >= 1; k--) { g.fillStyle = k % 2 ? p.gold : p.bg; g.beginPath(); g.arc(sx, sy, k * 18, 0, Math.PI * 2); g.fill(); }
      for (let i = 0; i < 4; i++) { const by = H * (0.74 + i * 0.07), f = ridgeF(84 + i * 9, 40 - i * 6); g.fillStyle = i % 2 ? p.ink : mix(p.ink, p.bg, 0.15); g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W + 10; x += 10) g.lineTo(x, by - Math.abs(f(x))); g.lineTo(W, H); g.closePath(); g.fill();
        g.save(); g.clip(); g.strokeStyle = rgba(p.bg, 0.5); g.lineWidth = 2; for (let k = 1; k < 6; k++) { g.beginPath(); for (let x = 0; x <= W + 10; x += 12) { const y = by - Math.abs(f(x)) + k * 11; x ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke(); } g.restore(); }
    },
    guofeng(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); g.strokeStyle = rgba(p.ink, 0.025); g.lineWidth = 1; for (let x = 0; x < W; x += 4) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); } for (let y = 0; y < H; y += 4) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
      grain(g, W, H, 85, 6000, r => `rgba(255,255,255,${0.08 + r() * 0.1})`, r => rgba(p.ink, 0.02 + r() * 0.02));
      for (const [x, y, s] of [[90, 120, 120], [W - 300, 100, 100], [140, H - 210, 90], [W - 260, H - 230, 130]]) cloudX(g, x, y, s, p.c1, 0.18);
      vignette(g, W, H, 0.12, '90,70,40', 0.6);
    },
    watercolor(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); grain(g, W, H, 86, 16000, r => `rgba(255,255,255,${0.2 + r() * 0.2})`, r => rgba(p.ink, 0.015 + r() * 0.02));
      const r = rng(87); for (const [x, y, s, c] of [[W * 0.02, H * 0.05, 340, p.c1], [W * 0.98, H * 0.96, 380, p.c4], [W * 0.95, H * 0.04, 200, p.c3], [W * 0.03, H * 0.97, 220, p.c2]]) for (let k = 0; k < 7; k++) { const rr2 = s * (0.4 + r() * 0.6), xx = x + (r() - 0.5) * s * 0.6, yy = y + (r() - 0.5) * s * 0.6; const gl = g.createRadialGradient(xx, yy, rr2 * 0.2, xx, yy, rr2); gl.addColorStop(0, rgba(c, 0.1)); gl.addColorStop(0.85, rgba(c, 0.14)); gl.addColorStop(1, rgba(c, 0)); g.fillStyle = gl; g.beginPath(); g.arc(xx, yy, rr2, 0, Math.PI * 2); g.fill(); }
    },
    sketch(g, W, H, p) { g.fillStyle = p.bg; g.fillRect(0, 0, W, H); grain(g, W, H, 88, 9000, r => rgba(p.ink, 0.015 + r() * 0.02), r => `rgba(0,0,0,${0.02 + r() * 0.03})`); },
    'silhouette-dusk'(g, W, H, p) {
      skyG(g, W, H, p.sky || p.bg, p.horizon || p.bg2, [[0.5, 0.25], [0.8, 0.8]]); glowDisc(g, W * 0.26, H * 0.74, 70, p.gold, 7, 0.45);
      ridgesAt(g, W, H, H * 0.72, H * 0.06, 4, 46, mix(p.horizon || p.bg2, p.line, 0.45), p.line, 91);
    },
    'silhouette-night'(g, W, H, p) {
      skyG(g, W, H, p.sky || p.bg, p.horizon || p.bg2, [[0.6, 0.5]]); const r = rng(92); g.fillStyle = rgba(p.ink, 0.8); for (let i = 0; i < 120; i++) { g.globalAlpha = 0.2 + r() * 0.6; g.beginPath(); g.arc(r() * W, r() * H * 0.6, 0.6 + r() * 1.4, 0, Math.PI * 2); g.fill(); } g.globalAlpha = 1;
      glowDisc(g, W * 0.82, H * 0.2, 58, p.moon || p.ink, 4, 0.35);
      ridgesAt(g, W, H, H * 0.74, 0, 1, 36, mix(p.line, p.horizon || p.bg2, 0.5), mix(p.line, p.horizon || p.bg2, 0.5), 93); eaves(g, W, H, H * 0.86, p.line, p.gold, 94);
    },
    healing(g, W, H, p) {
      skyG(g, W, H, p.sky || p.bg, p.horizon || p.bg2, [[0.55, 0.15], [0.8, 0.65]]); glowDisc(g, W * 0.3, H * 0.8, 80, '#FFE7B5', 5, 0.4);
      ridgesAt(g, W, H, H * 0.84, H * 0.05, 2, 28, mix(p.horizon || p.bg2, p.line, 0.55), p.line, 95);
    },
    noir(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); g.save(); g.globalCompositeOperation = 'lighter'; const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, rgba(p.gold, 0.16)); gr.addColorStop(1, rgba(p.gold, 0.03)); g.fillStyle = gr; g.beginPath(); g.moveTo(W * 0.46, 0); g.lineTo(W * 0.54, 0); g.lineTo(W * 0.72, H); g.lineTo(W * 0.28, H); g.closePath(); g.fill();
      const fl = g.createRadialGradient(W / 2, H * 0.9, 0, W / 2, H * 0.9, W * 0.3); fl.addColorStop(0, rgba(p.gold, 0.14)); fl.addColorStop(1, rgba(p.gold, 0)); g.fillStyle = fl; g.fillRect(0, H * 0.6, W, H * 0.4); g.restore();
      grain(g, W, H, 96, 12000, r => `rgba(255,255,255,${0.015 + r() * 0.03})`, r => `rgba(0,0,0,${0.08 + r() * 0.08})`); vignette(g, W, H, 0.7, '0,0,0', 0.35);
    },
    manim(g, W, H, p) { const gr = g.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, H); gr.addColorStop(0, p.bg2); gr.addColorStop(1, p.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H); },
    comic(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); g.fillStyle = rgba(p.ink, 0.16);
      for (const [cx, cy, R] of [[0, 0, 520], [W, H, 600]]) for (let y = cy - R; y <= cy + R; y += 18) for (let x = cx - R + ((Math.round(y / 18)) % 2) * 9; x <= cx + R; x += 18) { const d = Math.hypot(x - cx, y - cy) / R; if (d < 1 && x >= 0 && y >= 0 && x <= W && y <= H) { g.beginPath(); g.arc(x, y, 6.5 * (1 - d), 0, Math.PI * 2); g.fill(); } }
    },
    iso(g, W, H, p) {
      const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, p.bg); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      g.strokeStyle = rgba(p.ink, 0.06); g.lineWidth = 1.2; const s = 64, t30 = Math.tan(Math.PI / 6); for (let c = -H; c < W + H; c += s) { g.beginPath(); g.moveTo(c, 0); g.lineTo(c + H / t30, H); g.stroke(); g.beginPath(); g.moveTo(c, 0); g.lineTo(c - H / t30, H); g.stroke(); }
    },
    checkin(g, W, H, p) {
      const gr = g.createRadialGradient(W / 2, H * 0.5, 0, W / 2, H * 0.5, W * 0.7); gr.addColorStop(0, p.bg2); gr.addColorStop(1, p.bg); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      const blobs = [[0.28, 0.42, 0.16], [0.42, 0.55, 0.14], [0.62, 0.38, 0.2], [0.75, 0.62, 0.12], [0.5, 0.3, 0.1]]; const land = (x, y) => blobs.reduce((s, [bx, by, br]) => s + Math.exp(-(((x / W - bx) ** 2 + ((y / H - by) * H / W) ** 2) / (br * br))), 0);
      for (let y = 18; y < H; y += 22) for (let x = 18; x < W; x += 22) { const v = Math.min(1, land(x, y)); g.fillStyle = rgba(p.gold, 0.05 + v * 0.26); g.beginPath(); g.arc(x, y, 1.8 + v * 1.8, 0, Math.PI * 2); g.fill(); }
      vignette(g, W, H, 0.5, '0,0,0', 0.45);
    },
    cobalt(g, W, H, p) { g.fillStyle = p.bg; g.fillRect(0, 0, W, H); grain(g, W, H, 97, 12000, r => `rgba(255,255,255,${0.04 + r() * 0.06})`, r => `rgba(0,0,30,${0.05 + r() * 0.06})`); vignette(g, W, H, 0.3, '5,10,60', 0.5); },
    blueprint(g, W, H, p) {
      g.fillStyle = p.bg; g.fillRect(0, 0, W, H); g.lineWidth = 1; g.strokeStyle = rgba(p.line, 0.07); for (let x = 0; x < W; x += 24) { g.beginPath(); g.moveTo(x + 0.5, 0); g.lineTo(x + 0.5, H); g.stroke(); } for (let y = 0; y < H; y += 24) { g.beginPath(); g.moveTo(0, y + 0.5); g.lineTo(W, y + 0.5); g.stroke(); }
      g.strokeStyle = rgba(p.line, 0.16); for (let x = 0; x < W; x += 120) { g.beginPath(); g.moveTo(x + 0.5, 0); g.lineTo(x + 0.5, H); g.stroke(); } for (let y = 0; y < H; y += 120) { g.beginPath(); g.moveTo(0, y + 0.5); g.lineTo(W, y + 0.5); g.stroke(); }
      g.strokeStyle = rgba(p.line, 0.55); g.lineWidth = 3; g.strokeRect(40, 40, W - 80, H - 80); g.lineWidth = 1.2; g.strokeRect(52, 52, W - 104, H - 104);
      const bx = W - 392, by = 52; g.strokeStyle = rgba(p.line, 0.32); g.lineWidth = 1.2; g.strokeRect(bx, by, 340, 64); g.beginPath(); g.moveTo(bx, by + 32); g.lineTo(bx + 340, by + 32); g.moveTo(bx + 120, by); g.lineTo(bx + 120, by + 64); g.stroke();
      g.fillStyle = rgba(p.line, 0.4); g.font = `600 15px ${FONTS.mono}`; g.textBaseline = 'middle'; g.fillText('图号  NO.', bx + 10, by + 16); g.fillText('比例  1:10', bx + 10, by + 48); g.fillText('设计  —', bx + 132, by + 16); g.fillText('日期  —', bx + 132, by + 48);
    },
  });
  Object.assign(ATMO, {
    tech(ctx, t, W, H, p) { motes(ctx, t, W, H, rgba(p.line, 0.8), 0.6, 4); const y = W01(t * 0.07) * H * 1.2 - H * 0.1; ctx.save(); const g = ctx.createLinearGradient(0, y - 60, 0, y + 6); g.addColorStop(0, rgba(p.line, 0)); g.addColorStop(1, rgba(p.line, 0.1)); ctx.fillStyle = g; ctx.fillRect(0, y - 60, W, 66); ctx.restore(); },
    'silhouette-dusk'(ctx, t, W, H, p) { motes(ctx, t, W, H, rgba(p.gold, 0.7), 0.5, 3); if (K.silhouette) K.silhouette.birds(ctx, t, { x: -200 + W01(t / 40) * (W + 600), y: H * 0.3, n: 5, v: true, size: 18, speed: 0, color: p.line }); },
    'silhouette-night'(ctx, t, W, H, p) { stars(ctx, t, W, H, p.moon || p.ink, 0.5); },
    healing(ctx, t, W, H, p) {
      if (K.nature) K.nature.grass(ctx, t, { y: H + 6, n: 160, h: 70, color: p.line, color2: mix(p.line, p.horizon || p.bg2, 0.3), wind: 1, seed: 98 });
      ctx.save(); const r = rng(99); for (let i = 0; i < 26; i++) { const x = W01(r() + t * 0.01 * (r() - 0.5)) * W, y = H * (0.55 + r() * 0.35) + Math.sin(t * (0.6 + r()) + i) * 18, a = 0.4 + 0.6 * Math.max(0, Math.sin(t * (1 + r()) + i * 1.7)); ctx.globalAlpha = a; ctx.fillStyle = p.gold; ctx.shadowColor = p.gold; ctx.shadowBlur = 10; ctx.beginPath(); ctx.arc(x, y, 2.4, 0, Math.PI * 2); ctx.fill(); } ctx.restore();
    },
    noir(ctx, t, W, H, p) { ctx.save(); ctx.beginPath(); ctx.moveTo(W * 0.46, 0); ctx.lineTo(W * 0.54, 0); ctx.lineTo(W * 0.72, H); ctx.lineTo(W * 0.28, H); ctx.closePath(); ctx.clip(); motes(ctx, t, W, H, rgba(p.gold, 0.6), 0.9, 2); ctx.restore(); },
    cobalt(ctx, t, W, H, p) { ctx.save(); ctx.strokeStyle = rgba(p.line, 0.22); ctx.lineWidth = 1.2; const r = rng(100); for (let i = 0; i < 70; i++) { const x = r() * W, sp = 0.35 + r() * 0.4, y = W01(r() + t * sp) * (H + 200) - 100, len = 30 + r() * 50; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - len * 0.18, y + len); ctx.stroke(); } ctx.restore(); },
    checkin(ctx, t, W, H, p) { ctx.save(); for (const [x, y, ph] of [[0.3, 0.44, 0], [0.45, 0.57, 1.3], [0.63, 0.36, 2.2], [0.74, 0.6, 3.1]]) { const k = W01(t * 0.5 + ph * 0.2), px = x * W, py = y * H; ctx.strokeStyle = rgba(p.gold, 0.5 * (1 - k)); ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(px, py, 8 + k * 40, 0, Math.PI * 2); ctx.stroke(); ctx.fillStyle = rgba(p.gold, 0.8); ctx.beginPath(); ctx.arc(px, py, 5, 0, Math.PI * 2); ctx.fill(); } ctx.restore(); },
  });
  Object.assign(DECO, {
    flat(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const k = i => back(clamp((u - 0.1 - i * 0.12) / 0.4));
      ctx.save(); [[150, 170, p.c2, 'c'], [W - 160, 190, p.c3, 't'], [W - 210, H - 300, p.c4, 'r'], [190, H - 290, p.c1, 'c']].forEach(([x, y, c, kind], i) => { const kk = k(i); if (kk <= 0) return; ctx.save(); ctx.translate(x, y + Math.sin(t * 1.2 + i) * 6); ctx.scale(kk, kk); ctx.rotate(t * 0.15 * (i % 2 ? 1 : -1)); ctx.fillStyle = c; ctx.beginPath(); if (kind === 'c') ctx.arc(0, 0, 34, 0, Math.PI * 2); else if (kind === 't') { ctx.moveTo(0, -40); ctx.lineTo(36, 26); ctx.lineTo(-36, 26); ctx.closePath(); } else { ctx.roundRect ? ctx.roundRect(-30, -30, 60, 60, 14) : ctx.rect(-30, -30, 60, 60); } ctx.fill(); ctx.restore(); }); ctx.restore();
    },
    photo(ctx, s, u, len, W, H, layer, p, t) { if (layer !== 'back' || s.type === 'image') return; const a = sm(ramp(u, 0, 0.5)); ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = p.gold; ctx.fillRect(120, 110, 10, 64); ctx.strokeStyle = rgba(p.ink, 0.18); ctx.lineWidth = 1.5; ctx.strokeRect(90, 80, W - 180, H - 280); ctx.restore(); },
    tech(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.6)), m = 100, L = 60; ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = p.line; ctx.lineWidth = 3; ctx.shadowColor = rgba(p.line, 0.9); ctx.shadowBlur = 10;
      for (const [x, y, dx, dy] of [[m, m, 1, 1], [W - m, m, -1, 1], [m, H - m - 70, 1, -1], [W - m, H - m - 70, -1, -1]]) { ctx.beginPath(); ctx.moveTo(x, y + dy * L); ctx.lineTo(x, y); ctx.lineTo(x + dx * L, y); ctx.stroke(); }
      ctx.lineWidth = 2; ctx.shadowBlur = 6; const cx = W - 200, cy = 190; ctx.beginPath(); ctx.arc(cx, cy, 44, t * 1.2, t * 1.2 + Math.PI * 1.4); ctx.stroke(); ctx.beginPath(); ctx.arc(cx, cy, 30, -t * 1.8, -t * 1.8 + Math.PI * 0.9); ctx.stroke();
      ctx.shadowBlur = 0; ctx.fillStyle = rgba(p.line, 0.7); ctx.font = `600 18px ${FONTS.mono}`; ctx.fillText(`SYS ${(t % 100).toFixed(1).padStart(4, '0')}`, m + 14, m + 36); ctx.restore();
    },
    woodcut(ctx, s, u, len, W, H, layer, p, t) { if (layer !== 'back' || !BIG.includes(s.type)) return; const a = sm(ramp(u, 0.2, 0.6)); ctx.save(); ctx.globalAlpha *= a; sealMark(ctx, 200, H - 330, 92, s.seal || '红色', p.gold, FONTS.serif); ctx.restore(); },
    guofeng(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.6));
      if (['title', 'end'].includes(s.type)) { ctx.save(); ctx.globalAlpha *= a * 0.9; ctx.strokeStyle = rgba(p.c2, 0.5); ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(W / 2, H * 0.5, Math.min(H * 0.38, 410), 0, Math.PI * 2); ctx.stroke(); ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(W / 2, H * 0.5, Math.min(H * 0.38, 410) - 14, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
      ctx.save(); ctx.globalAlpha *= a; cloudX(ctx, 150 + Math.sin(t * 0.4) * 10, 150, 110, p.c2, 0.45); cloudX(ctx, W - 300 + Math.sin(t * 0.3 + 1) * 10, H - 300, 130, p.c1, 0.45); ctx.restore();
    },
    watercolor(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back' || !['title', 'question', 'end'].includes(s.type)) return; const k = sm(ramp(u, 0.05, 0.7)), y = s.type === 'question' ? H * 0.45 : H * 0.42, w = 820 * k;
      ctx.save(); ctx.fillStyle = rgba(p.c3, 0.35); ctx.beginPath(); ctx.moveTo(W / 2 - 410, y + 22); for (let x = 0; x <= w; x += 20) ctx.lineTo(W / 2 - 410 + x, y + 22 - Math.sin(x * 0.03) * 6 - 40); for (let x = w; x >= 0; x -= 20) ctx.lineTo(W / 2 - 410 + x, y + 46 + Math.cos(x * 0.025) * 7); ctx.closePath(); ctx.fill(); ctx.restore();
    },
    'silhouette-dusk'(ctx, s, u, len, W, H, layer, p, t) { if (layer !== 'back' || !['title', 'end', 'quote'].includes(s.type)) return; const a = sm(ramp(u, 0.3, 0.8)); ctx.save(); ctx.globalAlpha *= a; sealMark(ctx, W - 230, 200, 88, s.seal || '史记', p.c2, FONTS.serif); ctx.restore(); },
    comic(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.35));
      if (['title', 'question', 'words'].includes(s.type) && K.comic) { ctx.save(); ctx.globalAlpha *= a * 0.5; K.comic.speedlines(ctx, W / 2, H * 0.44, { r0: 420, n: 70, color: p.ink, seed: 3, t }); ctx.restore(); }
      ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = p.ink; ctx.lineWidth = 8; ctx.strokeRect(70, 60, W - 140, H - 270); ctx.restore();
    },
    iso(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back' || !K.iso) return; const a = sm(ramp(u, 0, 0.6)); ctx.save(); ctx.globalAlpha *= a;
      for (const [x, y, c, h, ph] of [[170, 260, p.c1, 1.4, 0], [W - 200, 240, p.c3, 1, 1.2], [230, H - 270, p.c4, 0.8, 2.1], [W - 230, H - 280, p.c2, 1.2, 0.7]]) { const P = K.iso.proj({ x, y: y + Math.sin(t * 1.1 + ph) * 8, s: 38 }); K.iso.box(ctx, P, -0.5, -0.5, 0, 1, 1, h, c); }
      ctx.restore();
    },
    checkin(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const D = Math.max(1, F.TL.duration), k = clamp(t / D), n = 5, x0 = 440, x1 = W - 440, y = 72, done = Math.floor(k * n + 1e-6);
      ctx.save(); ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.strokeStyle = rgba(p.ink, 0.18); ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x1, y); ctx.stroke(); ctx.strokeStyle = p.gold; ctx.shadowColor = p.gold; ctx.shadowBlur = 10; ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(x0 + (x1 - x0) * k, y); ctx.stroke(); ctx.shadowBlur = 0;
      for (let i = 0; i < n; i++) { const x = x0 + (x1 - x0) * i / (n - 1), on = i <= done && k >= i / (n - 1) - 1e-6; ctx.fillStyle = on ? p.gold : p.chip; ctx.strokeStyle = on ? p.gold : rgba(p.ink, 0.35); ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 14, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); if (on) { ctx.strokeStyle = p.bg; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x - 6, y); ctx.lineTo(x - 2, y + 5); ctx.lineTo(x + 7, y - 5); ctx.stroke(); } }
      ctx.fillStyle = p.ink; ctx.font = `700 24px ${font('body')}`; ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillText(`第 ${Math.min(n, Math.max(1, Math.ceil(k * n)))} 站 / 共 ${n} 站`, x0 - 28, y); ctx.restore();
    },
    blueprint(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back') return; const a = sm(ramp(u, 0, 0.5)); ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = rgba(p.line, 0.6); ctx.lineWidth = 2;
      for (const [x, y] of [[110, 120], [W - 110, H - 260], [110, H - 260]]) { ctx.beginPath(); ctx.moveTo(x - 22, y); ctx.lineTo(x + 22, y); ctx.moveTo(x, y - 22); ctx.lineTo(x, y + 22); ctx.stroke(); ctx.beginPath(); ctx.arc(x, y, 12, 0, Math.PI * 2); ctx.stroke(); }
      ctx.restore();
    },
    ink(ctx, s, u, len, W, H, layer, p, t) {
      if (layer !== 'back' || !K.shanshui || !BIG.includes(s.type)) return; const a = sm(ramp(u, 0, 0.8)); ctx.save(); ctx.globalAlpha *= a * 0.55;
      K.shanshui.mountains(ctx, t, { layers: 3, y: H - 200, h: 84, gap: 40, seed: 7, ink: p.ink, drift: 2 }); K.shanshui.mist(ctx, t, { n: 4, y0: H - 250, y1: H - 120, color: p.bg, alpha: 0.85 });
      ctx.restore();
    },
  });

  // ───────── 讲题：黑板 ─────────
  Object.assign(PAINT, {
    chalk(g, W, H, p) {
      const gr = g.createRadialGradient(W / 2, H * 0.45, 0, W / 2, H * 0.5, W * 0.75); gr.addColorStop(0, shade(p.bg, 1.06)); gr.addColorStop(1, p.bg2); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      grain(g, W, H, 101, 22000, r => rgba(p.ink, 0.015 + r() * 0.03), r => `rgba(0,0,0,${0.03 + r() * 0.04})`);
      const r = rng(102); g.lineCap = 'round';   // 没擦干净的粉笔印：几道淡淡的大弧
      for (let i = 0; i < 9; i++) { const x = r() * W, y = r() * H * 0.85, w = 180 + r() * 420; g.strokeStyle = rgba(p.ink, 0.025 + r() * 0.03); g.lineWidth = 30 + r() * 50; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + w / 2, y - 40 + r() * 80, x + w, y + (r() - 0.5) * 60); g.stroke(); }
      g.fillStyle = '#6B4A2E'; g.fillRect(0, 0, W, 14); g.fillRect(0, H - 14, W, 14); g.fillRect(0, 0, 14, H); g.fillRect(W - 14, 0, 14, H);   // 木框
      g.fillStyle = 'rgba(255,255,255,0.08)'; g.fillRect(14, 14, W - 28, 3);
    },
  });

  K.looks = { id: LOOK && LOOK.id, def: LOOK, pal, paint, atmo, deco, font, weight, FONTS, cut };
})();
