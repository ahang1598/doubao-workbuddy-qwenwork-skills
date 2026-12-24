// 积木：2D 卡通角色和场景小件（普通脚本，挂在 window.KIT.character2d）。故事片、绘本、低年级科学启蒙用。
// critter(ctx, x, y, s, opts)：站在 (x, y)（脚底）、缩放 s 的卡通动物。species 选 bear / rabbit / cat / dog / panda（耳朵和配色）。
//   opts：facing 1 / -1（朝右 / 朝左）、walk（走路相位，弧度，随时间增加）、bob（上下颠）、arms [前臂角, 后臂角]（0 朝下）、legs、
//         mouth 0–1（张嘴，接配音响度）、eyes 'open' / 'happy' / 'surprise'、blink 0/1、lick 0–1（伸舌头）、bag 'shoulder' / 'hand'、tilt（歪身子）、
//         apron（围裙）、glasses（眼镜）、scarf（头巾颜色）、fur / fur2（自定颜色）。
// bird(ctx, x, y, s, opts)：卡通小鸟（侧面），species 选 sparrow 麻雀 / chick 小鸡 / swallow 燕子 / crow 乌鸦 / tit 山雀。
//   opts：facing、flap 0–1（翅膀抬起，扇动给 0.5 + 0.5·sin）、fly（收腿）、pitch（身子俯仰，弧度，扑下来给负的）、hop（离地高度）、
//         beak 0–1（张嘴）、puff 0–1（炸毛：护崽、生气、冷）、eyes 'open' / 'angry' / 'scared'、blink。
// mouthOf(lines, who, t, fps)：按时间轴里这个角色的台词响度包络给 mouth（没配音时按字数假装张合）。
// 画法的教训：闭着的嘴画一道弯弯的笑，别画 ω（会被看成胡子）；小东西（盐、糖）画成一堆，别写字。
(function () {
  const K = (window.KIT = window.KIT || {});
  const { ctx: CTX, W, H, rng } = window.FILM;
  const INK = '#3b2a20';
  const capsule = (ctx, x1, y1, x2, y2, r, fill) => { ctx.save(); ctx.strokeStyle = fill; ctx.lineWidth = 2 * r; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.restore(); };
  const ellipse = (ctx, x, y, rx, ry, fill, rot = 0) => { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2); ctx.fillStyle = fill; ctx.fill(); };
  const SPECIES = {
    bear: { fur: '#9a6a43', fur2: '#d9b48c', inner: '#e2a98a', ears: 'round' },
    rabbit: { fur: '#f2ece6', fur2: '#ffffff', inner: '#f4b6c2', ears: 'long' },
    cat: { fur: '#f0a64a', fur2: '#fbe3c2', inner: '#f4b6c2', ears: 'pointy' },
    dog: { fur: '#c8955f', fur2: '#f1dcc0', inner: '#a86f42', ears: 'floppy' },
    panda: { fur: '#f5f5f2', fur2: '#ffffff', inner: '#2b2b2b', ears: 'round', patches: true },
  };
  function critter(ctx, x, y, s, o = {}) {
    const sp = SPECIES[o.species || 'bear'] || SPECIES.bear;
    const { facing = 1, walk = 0, bob = 0, arms = [0.3, -0.3], legs = null, mouth = 0, eyes = 'open', blink = 0, lick = 0, bag = null, tilt = 0, apron = false, glasses = false, scarf = null } = o;
    const fur = o.fur || sp.fur, fur2 = o.fur2 || sp.fur2, dark = sp.patches ? '#2b2b2b' : shade(fur, 0.85);
    ctx.save(); ctx.translate(x, y); ctx.scale(s * facing, s); ctx.rotate(tilt);
    const lg = legs || [Math.sin(walk) * 0.45, -Math.sin(walk) * 0.45], by = -Math.abs(Math.sin(walk)) * 6 + bob;
    const leg = (dx, a, back) => { const hx = dx, hy = -70 + by, fx = hx + Math.sin(a) * 62, fy = hy + Math.cos(a) * 62; capsule(ctx, hx, hy, fx, fy, 22, back ? shade(sp.patches ? dark : fur, 0.85) : (sp.patches ? dark : fur)); ellipse(ctx, fx + 8, fy + 4, 26, 15, shade(sp.patches ? dark : fur, 0.75)); };
    leg(-24, lg[1], true);
    ellipse(ctx, 0, -130 + by, 78, 92, fur); ellipse(ctx, 0, -118 + by, 50, 60, fur2);
    if (apron) { ctx.fillStyle = typeof apron === 'string' ? apron : '#f4b6c2'; ctx.beginPath(); ctx.roundRect(-46, -150 + by, 92, 100, 16); ctx.fill(); for (let i = 0; i < 6; i++) ellipse(ctx, -30 + (i % 3) * 30, -120 + by + Math.floor(i / 3) * 34, 5, 5, '#ffffff'); }
    leg(24, lg[0], false);
    if (bag === 'shoulder') { ctx.save(); ctx.strokeStyle = '#c0392b'; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(-40, -205 + by); ctx.lineTo(40, -90 + by); ctx.stroke(); ctx.restore(); ctx.fillStyle = '#e74c3c'; ctx.beginPath(); ctx.roundRect(28, -110 + by, 54, 46, 12); ctx.fill(); ellipse(ctx, 55, -88 + by, 8, 8, '#f9e79f'); }
    const armC = sp.patches ? dark : fur;
    const arm = (dx, a, front) => { const sx = dx, sy = -175 + by, ex = sx + Math.sin(a) * 70, ey = sy + Math.cos(a) * 70; capsule(ctx, sx, sy, ex, ey, 20, front ? armC : shade(armC, 0.88)); ellipse(ctx, ex, ey, 22, 22, front ? armC : shade(armC, 0.88)); return [ex, ey]; };
    arm(-62, arms[1], false); const hand = arm(62, arms[0], true);
    if (bag === 'hand') { ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.roundRect(hand[0] - 26, hand[1] + 6, 52, 44, 12); ctx.fill(); }
    const hy = -250 + by;
    ears(ctx, sp, hy, fur);
    ellipse(ctx, 0, hy, 78, 72, fur);
    if (sp.patches) { ellipse(ctx, -28, hy - 8, 20, 24, '#2b2b2b', -0.4); ellipse(ctx, 28, hy - 8, 20, 24, '#2b2b2b', 0.4); }
    if (scarf) { ctx.fillStyle = scarf; ctx.beginPath(); ctx.ellipse(0, hy - 20, 84, 60, 0, Math.PI, Math.PI * 2); ctx.fill(); for (let i = 0; i < 5; i++) ellipse(ctx, -50 + i * 25, hy - 48 + (i % 2) * 10, 5, 5, '#ffffff'); }
    ellipse(ctx, 0, hy + 26, 40, 30, fur2); ellipse(ctx, 0, hy + 12, 14, 10, INK);
    const eyeY = hy - 10;
    for (const ex of [-28, 28]) {
      if (eyes === 'happy') { ctx.save(); ctx.strokeStyle = sp.patches ? '#ffffff' : INK; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(ex, eyeY + 4, 10, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); ctx.restore(); }
      else if (blink > 0.5) capsule(ctx, ex - 9, eyeY, ex + 9, eyeY, 3, sp.patches ? '#ffffff' : INK);
      else { const big = eyes === 'surprise' ? 1.5 : 1; if (big > 1) ellipse(ctx, ex, eyeY, 15, 17, '#ffffff'); ellipse(ctx, ex, eyeY, 9 * big * 0.75, 11 * big * 0.75, sp.patches ? '#111' : INK); ellipse(ctx, ex + 3, eyeY - 4, 3, 3, '#ffffff'); }
    }
    if (glasses) { ctx.save(); ctx.strokeStyle = '#4a3b30'; ctx.lineWidth = 4; for (const ex of [-28, 28]) { ctx.beginPath(); ctx.arc(ex, eyeY, 18, 0, Math.PI * 2); ctx.stroke(); } ctx.beginPath(); ctx.moveTo(-10, eyeY); ctx.lineTo(10, eyeY); ctx.stroke(); ctx.restore(); }
    ellipse(ctx, -50, hy + 18, 12, 8, 'rgba(240,130,130,0.45)'); ellipse(ctx, 50, hy + 18, 12, 8, 'rgba(240,130,130,0.45)');
    const my = hy + 34;
    if (lick > 0) { ellipse(ctx, 0, my + 6, 14, 10, '#6b2d2d'); ellipse(ctx, 0, my + 14 + 10 * lick, 11, 12 * lick + 4, '#ef7d8f'); }
    else if (eyes === 'surprise' && mouth < 0.05) ellipse(ctx, 0, my + 6, 10, 13, '#6b2d2d');
    else if (mouth > 0.05) { ellipse(ctx, 0, my + 4, 14, 3 + 13 * mouth, '#6b2d2d'); ellipse(ctx, 0, my + 6 + 8 * mouth, 8, 3 + 5 * mouth, '#ef7d8f'); }
    else { ctx.save(); ctx.strokeStyle = '#6b3b2a'; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(0, my - 8, 13, 0.2 * Math.PI, 0.8 * Math.PI); ctx.stroke(); ctx.restore(); }
    ctx.restore();
  }
  function ears(ctx, sp, hy, fur) {
    if (sp.ears === 'long') for (const s of [-1, 1]) { ellipse(ctx, s * 30, hy - 110, 20, 62, fur, s * 0.12); ellipse(ctx, s * 30, hy - 106, 10, 46, sp.inner, s * 0.12); }
    else if (sp.ears === 'pointy') for (const s of [-1, 1]) { ctx.fillStyle = fur; ctx.beginPath(); ctx.moveTo(s * 30, hy - 50); ctx.lineTo(s * 66, hy - 112); ctx.lineTo(s * 74, hy - 40); ctx.closePath(); ctx.fill(); ctx.fillStyle = sp.inner; ctx.beginPath(); ctx.moveTo(s * 42, hy - 54); ctx.lineTo(s * 64, hy - 96); ctx.lineTo(s * 66, hy - 50); ctx.closePath(); ctx.fill(); }
    else if (sp.ears === 'floppy') for (const s of [-1, 1]) ellipse(ctx, s * 70, hy - 10, 24, 50, sp.inner, s * 0.35);
    else for (const s of [-1, 1]) { ellipse(ctx, s * 55, hy - 58, 26, 26, sp.patches ? '#2b2b2b' : fur); ellipse(ctx, s * 55, hy - 58, 14, 14, sp.inner); }
  }
  function shade(hex, k) { const n = parseInt(hex.slice(1), 16); const r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255; return `rgb(${Math.round(r * k)},${Math.round(g * k)},${Math.round(b * k)})`; }
  const blinkAt = (t, seed) => ((t * 0.37 + seed) % 1 < 0.035 ? 1 : 0);
  // 口型：lines 是时间轴里的 [{ at, len, who, env }]；没配音（env 为空）时按 6 Hz 假装张合
  function mouthOf(lines, who, t, fps = 30) {
    for (const l of lines || []) if (l.who === who && t >= l.at && t < l.at + l.len) {
      if (l.env && l.env.length) { const f = Math.floor((t - l.at) * fps); return l.env[Math.min(l.env.length - 1, f)] || 0; }
      return 0.25 + 0.25 * Math.sin((t - l.at) * 2 * Math.PI * 6);
    }
    return 0;
  }
  // 场景小件
  function sky(ctx, top = '#bfe3f5', bot = '#fff6e3') { const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, top); g.addColorStop(1, bot); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); }
  function cloud(ctx, x, y, s) { ctx.save(); ctx.globalAlpha *= 0.9; for (const [dx, dy, r] of [[0, 0, 40], [40, -14, 50], [90, 0, 40], [45, 12, 38]]) ellipse(ctx, x + dx * s, y + dy * s, r * s, r * s * 0.8, '#ffffff'); ctx.restore(); }
  function hills(ctx, off, y, col, amp, k) { ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(0, H); for (let x = 0; x <= W; x += 20) ctx.lineTo(x, y - amp * Math.sin((x + off) * k) - amp * 0.5 * Math.sin((x + off) * k * 2.3 + 1)); ctx.lineTo(W, H); ctx.fill(); }
  function tree(ctx, x, y, s) { capsule(ctx, x, y, x, y - 120 * s, 14 * s, '#8d6e4c'); for (const [dx, dy, r] of [[0, -170, 70], [-50, -130, 55], [50, -130, 55], [0, -110, 50]]) ellipse(ctx, x + dx * s, y + dy * s, r * s, r * s, dx === 0 && dy === -170 ? '#5fae4e' : '#6cbf58'); }
  function flowers(ctx, y, seed, off) { const r = rng(seed); for (let i = 0; i < 26; i++) { const x = ((r() * W * 1.4 - off) % (W * 1.4) + W * 1.4) % (W * 1.4) - 100, yy = y + r() * 60; for (let k = 0; k < 5; k++) ellipse(ctx, x + Math.cos(k * 1.26) * 7, yy + Math.sin(k * 1.26) * 7, 6, 6, ['#ffffff', '#ffd54f', '#f48fb1'][i % 3]); ellipse(ctx, x, yy, 4, 4, '#ffb300'); } }
  // 圆形转场：u 0→1 圆从全屏缩成一点（盖住），1→2 再张开；draw(ctx) 画下一场
  function circleWipe(ctx, u, cx = W / 2, cy = H / 2, color = '#1d1d1d') { const r = Math.hypot(W, H) * Math.abs(1 - u); ctx.save(); ctx.fillStyle = color; ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.arc(cx, cy, Math.max(0, r), 0, Math.PI * 2, true); ctx.fill('evenodd'); ctx.restore(); }
  // 卡通小鸟（侧面，朝右画，facing -1 朝左）：(x, y) 是脚底，飞的时候是身体下方；s=1 时身长约 180 像素
  const BIRDS = {
    sparrow: { back: '#8a5a32', back2: '#6b4423', belly: '#efe3cf', head: '#7b5a3c', cap: '#8a8f96', cheek: '#ffffff', bib: '#2b2b2b', beak: '#3d3d3d', leg: '#b07a55', tail: 'notch' },
    chick: { back: '#f6c94c', back2: '#efb42f', belly: '#fde7a4', head: '#f6c94c', beak: '#f08c2b', leg: '#f08c2b', tail: 'none', fluffy: true },
    swallow: { back: '#22305a', back2: '#141d3a', belly: '#f6f3ee', head: '#22305a', throat: '#c0392b', beak: '#222222', leg: '#555555', tail: 'fork' },
    crow: { back: '#2b2b30', back2: '#1b1b20', belly: '#3a3a40', head: '#2b2b30', beak: '#1b1b1b', leg: '#333333', tail: 'fan' },
    tit: { back: '#6b8f4e', back2: '#4f6f39', belly: '#f2d24b', head: '#1f2a44', cheek: '#ffffff', beak: '#333333', leg: '#5a6a7a', tail: 'notch' },
  };
  function bird(ctx, x, y, s, o = {}) {
    const b = BIRDS[o.species || 'sparrow'] || BIRDS.sparrow;
    const { facing = 1, flap = 0, fly = false, pitch = 0, hop = 0, beak = 0, puff = 0, eyes = 'open', blink = 0 } = o, pf = 1 + 0.22 * puff, by = fly ? -40 : -58;
    ctx.save(); ctx.translate(x, y - hop); ctx.scale(s * facing, s);
    if (!fly) for (const dx of [-6, 12]) { capsule(ctx, dx, by + 30, dx - 2, -4, 3.2, b.leg); capsule(ctx, dx - 2, -3, dx + 12, -2, 2.6, b.leg); capsule(ctx, dx - 2, -3, dx - 12, -1, 2.4, b.leg); }
    ctx.save(); ctx.translate(0, by); ctx.rotate(pitch);
    ctx.fillStyle = b.back2; ctx.beginPath();   // 尾巴
    if (b.tail === 'fork') { ctx.moveTo(-50, -6); ctx.lineTo(-122, -30); ctx.lineTo(-92, -8); ctx.lineTo(-124, 12); ctx.lineTo(-50, 8); }
    else if (b.tail === 'fan') { ctx.moveTo(-48, -8); ctx.lineTo(-112, -24); ctx.quadraticCurveTo(-124, 0, -110, 20); ctx.lineTo(-48, 10); }
    else if (b.tail === 'notch') { ctx.moveTo(-48, -10); ctx.lineTo(-108, -26); ctx.lineTo(-100, -6); ctx.lineTo(-110, 10); ctx.lineTo(-48, 8); }
    if (b.tail !== 'none') { ctx.closePath(); ctx.fill(); }
    if (b.fluffy || puff > 0.05) {   // 毛茸茸、炸毛：锯齿边
      ctx.fillStyle = b.back; ctx.beginPath(); const n = 30;
      for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2, rr = 1 + (i % 2 ? 0.07 : -0.02) * (0.6 + puff), px = Math.cos(a) * 62 * pf * rr, py = Math.sin(a) * 44 * pf * rr; i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); }
      ctx.fill();
    } else ellipse(ctx, 0, 0, 62 * pf, 44 * pf, b.back);
    ellipse(ctx, 14, 14 * pf, 44 * pf, 26 * pf, b.belly);
    ctx.save(); ctx.translate(-2, -16 * pf); ctx.rotate(-flap * 1.5);   // 翅膀：绕肩转，flap 1 时竖起来
    ctx.fillStyle = b.back2; ctx.beginPath(); ctx.moveTo(10, 0); ctx.quadraticCurveTo(-10, -26, -64, -4); ctx.quadraticCurveTo(-30, 26, 10, 0); ctx.fill();
    ctx.strokeStyle = shade(b.back2, 1.3); ctx.lineWidth = 3; ctx.lineCap = 'round'; for (const k of [0.35, 0.62]) { ctx.beginPath(); ctx.moveTo(-64 * k, -9 * k); ctx.lineTo(-64 * k - 10, 6); ctx.stroke(); }
    ctx.restore();
    const hx = 46, hy = -36 * pf, hs = 1 + 0.1 * puff;
    ellipse(ctx, hx, hy, 34 * hs, 32 * hs, b.head);
    if (b.cap) { ctx.fillStyle = b.cap; ctx.beginPath(); ctx.ellipse(hx - 2, hy - 13, 24, 13, -0.15, Math.PI, Math.PI * 2); ctx.fill(); }
    if (b.cheek) ellipse(ctx, hx + 6, hy + 10, 13, 9, b.cheek);
    if (b.throat) ellipse(ctx, hx + 18, hy + 20, 14, 10, b.throat);
    if (b.bib) ellipse(ctx, hx + 18, hy + 27, 8, 6, b.bib);
    const bx = hx + 30, bY = hy + 2, op = beak * 10;   // 嘴：上下两片，beak 张开
    ctx.fillStyle = b.beak; ctx.beginPath(); ctx.moveTo(bx - 4, bY - 7); ctx.lineTo(bx + 22, bY - 1 - op * 0.4); ctx.lineTo(bx - 2, bY + 1 - op * 0.2); ctx.fill();
    ctx.beginPath(); ctx.moveTo(bx - 2, bY + 1 + op * 0.2); ctx.lineTo(bx + 18, bY + 3 + op); ctx.lineTo(bx - 4, bY + 7); ctx.fill();
    const ex = hx + 12, ey = hy - 6;
    if (blink > 0.5) capsule(ctx, ex - 6, ey, ex + 6, ey, 2.5, INK);
    else { ellipse(ctx, ex, ey, 7, 8, '#ffffff'); const sc = eyes === 'scared'; ellipse(ctx, ex + 1, ey, sc ? 3.5 : 5.2, sc ? 3.5 : 6, INK); ellipse(ctx, ex + 3, ey - 3, 1.8, 1.8, '#ffffff'); }
    if (eyes === 'angry') { ctx.save(); ctx.strokeStyle = INK; ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(ex - 10, ey - 15); ctx.lineTo(ex + 8, ey - 8); ctx.stroke(); ctx.restore(); }
    ctx.restore(); ctx.restore();
  }
  K.character2d = { critter, bird, mouthOf, blinkAt, capsule, ellipse, shade, sky, cloud, hills, tree, flowers, circleWipe, SPECIES, BIRDS };
  void CTX;
})();
