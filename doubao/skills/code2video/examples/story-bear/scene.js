// 小熊过河，糖不见了（幼儿园中班，科学启蒙：溶解）。角色、场景全部用代码画，口型跟着配音的响度动。
const { TL, W, H, ctx, clamp, lerp, sm, ramp, eio, eout, back, rng, text } = FILM;
const S = TL.scenes;                       // 各场起止时刻
const L = TL.lines;                        // [开始, 时长, 说话人, 文字, 口型包络（每帧）]
const FPS = TL.fps;
const COL = { sky1: '#bfe3f5', sky2: '#fff6e3', hill1: '#a7d58a', hill2: '#8cc56f', grass: '#9ccc65', path: '#e8cf9f', river: '#6fbfe6', river2: '#9fd6f0', fur: '#9a6a43', fur2: '#d9b48c', gfur: '#b98a63', ink: '#3b2a20' };

/* ───── 说话：当前时刻谁在说、嘴张多大 ───── */
function mouthOf(who, t) {
  for (const [a, len, sp, , env] of L) if (sp === who && t >= a && t < a + len) return env[Math.min(env.length - 1, Math.floor((t - a) * FPS))] || 0;
  return 0;
}
function subtitle(t) {
  for (const [a, len, sp, str] of L) if (t >= a - 0.1 && t < a + len + 0.2) {
    const al = sm(ramp(t, a - 0.1, a + 0.1)) * (1 - sm(ramp(t, a + len, a + len + 0.2)));
    const tag = sp === 'cub' ? '小熊：' : sp === 'grandma' ? '熊奶奶：' : '';
    ctx.save(); ctx.globalAlpha = al * 0.9; ctx.fillStyle = 'rgba(255,255,255,0.82)';
    ctx.font = '600 50px "PingFang SC",sans-serif'; const w = ctx.measureText(tag + str).width + 80;
    ctx.beginPath(); ctx.roundRect(W / 2 - w / 2, H - 140, w, 86, 43); ctx.fill(); ctx.restore();
    text(tag + str, W / 2, H - 97, { size: 50, weight: 600, color: sp === 'narr' ? '#3b2a20' : sp === 'cub' ? '#8a4b1c' : '#a3313a', alpha: al, shadow: 0 });
  }
}

/* ───── 角色：小熊和熊奶奶（以脚底中点为原点，放大倍数 s，facing 朝向） ───── */
function capsule(x1, y1, x2, y2, r, fill) {
  ctx.save(); ctx.strokeStyle = fill; ctx.lineWidth = r * 2; ctx.lineCap = 'round';
  ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.restore();
}
function ellipse(x, y, rx, ry, fill, rot = 0) { ctx.beginPath(); ctx.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2); ctx.fillStyle = fill; ctx.fill(); }
function bear(x, y, s, o) {
  const { facing = 1, walk = 0, bob = 0, arms = [0.3, -0.3], legs = null, mouth = 0, eyes = 'open', blink = 0, grandma = false, lick = 0, bag = null, tilt = 0 } = o;
  const fur = grandma ? COL.gfur : COL.fur, fur2 = COL.fur2;
  ctx.save(); ctx.translate(x, y); ctx.scale(s * facing, s); ctx.rotate(tilt);
  const lg = legs || [Math.sin(walk) * 0.45, -Math.sin(walk) * 0.45];
  const by = -Math.abs(Math.sin(walk)) * 6 + bob;
  // 腿（后面那条先画）
  const leg = (dx, a, dark) => { const hx = dx, hy = -70 + by, fx = hx + Math.sin(a) * 62, fy = hy + Math.cos(a) * 62;
    capsule(hx, hy, fx, fy, 22, dark ? '#82573a' : fur); ellipse(fx + 8, fy + 4, 26, 15, dark ? '#6f4930' : '#7d5236'); };
  leg(-24, lg[1], true);
  // 身体
  ellipse(0, -130 + by, 78, 92, fur);
  ellipse(0, -118 + by, 50, 60, grandma ? '#e8d5c0' : fur2);
  if (grandma) { // 围裙
    ctx.fillStyle = '#f4b6c2'; ctx.beginPath(); ctx.roundRect(-46, -150 + by, 92, 100, 16); ctx.fill();
    ctx.fillStyle = '#ffffff'; for (let i = 0; i < 6; i++) ellipse(-30 + (i % 3) * 30, -120 + by + Math.floor(i / 3) * 34, 5, 5, '#ffffff');
  }
  leg(24, lg[0], false);
  // 背着的小包（带子斜挎）
  if (bag === 'shoulder') {
    ctx.save(); ctx.strokeStyle = '#c0392b'; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(-40, -205 + by); ctx.lineTo(40, -90 + by); ctx.stroke(); ctx.restore();
    ctx.fillStyle = '#e74c3c'; ctx.beginPath(); ctx.roundRect(28, -110 + by, 54, 46, 12); ctx.fill();
    ctx.fillStyle = '#ffffff'; ellipse(55, -88 + by, 8, 8, '#f9e79f');
  }
  // 手臂
  const arm = (dx, a, front) => { const sx = dx, sy = -175 + by, ex = sx + Math.sin(a) * 70, ey = sy + Math.cos(a) * 70;
    capsule(sx, sy, ex, ey, 20, front ? fur : '#8a5d3b'); ellipse(ex, ey, 22, 22, front ? fur : '#8a5d3b'); return [ex, ey]; };
  arm(-62, arms[1], false);
  const hand = arm(62, arms[0], true);
  if (bag === 'hand') { // 手里提着（湿的）小包
    ctx.fillStyle = '#c0392b'; ctx.beginPath(); ctx.roundRect(hand[0] - 26, hand[1] + 6, 52, 44, 12); ctx.fill();
    ctx.fillStyle = 'rgba(120,190,240,0.75)'; for (let i = 0; i < 3; i++) ellipse(hand[0] - 12 + i * 12, hand[1] + 56 + ((i * 7) % 5), 3, 5, 'rgba(120,190,240,0.8)');
  }
  // 头
  const hy = -250 + by;
  ellipse(-55, hy - 58, 26, 26, fur); ellipse(55, hy - 58, 26, 26, fur);
  ellipse(-55, hy - 58, 14, 14, '#e2a98a'); ellipse(55, hy - 58, 14, 14, '#e2a98a');
  ellipse(0, hy, 78, 72, fur);
  if (grandma) { // 头巾和眼镜
    ctx.fillStyle = '#d64545'; ctx.beginPath(); ctx.ellipse(0, hy - 20, 84, 60, 0, Math.PI, Math.PI * 2); ctx.fill();
    for (let i = 0; i < 5; i++) ellipse(-50 + i * 25, hy - 48 + (i % 2) * 10, 5, 5, '#ffffff');
  }
  ellipse(0, hy + 26, 40, 30, fur2);
  ellipse(0, hy + 12, 14, 10, COL.ink);
  // 眼睛
  const eyeY = hy - 10;
  for (const ex of [-28, 28]) {
    if (eyes === 'happy') { ctx.save(); ctx.strokeStyle = COL.ink; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(ex, eyeY + 4, 10, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke(); ctx.restore(); }
    else if (blink > 0.5) { capsule(ex - 9, eyeY, ex + 9, eyeY, 3, COL.ink); }
    else { const big = eyes === 'surprise' ? 1.5 : 1; if (big > 1) ellipse(ex, eyeY, 15, 17, '#ffffff'); ellipse(ex, eyeY, 9 * big * 0.75, 11 * big * 0.75, COL.ink); ellipse(ex + 3, eyeY - 4, 3, 3, '#ffffff'); }
  }
  if (grandma) { ctx.save(); ctx.strokeStyle = '#4a3b30'; ctx.lineWidth = 4; for (const ex of [-28, 28]) { ctx.beginPath(); ctx.arc(ex, eyeY, 18, 0, Math.PI * 2); ctx.stroke(); } ctx.beginPath(); ctx.moveTo(-10, eyeY); ctx.lineTo(10, eyeY); ctx.stroke(); ctx.restore(); }
  // 脸颊
  ellipse(-50, hy + 18, 12, 8, 'rgba(240,130,130,0.45)'); ellipse(50, hy + 18, 12, 8, 'rgba(240,130,130,0.45)');
  // 嘴：说话时张开（高度跟配音响度），惊讶时是 O，舔东西时伸舌头
  const my = hy + 34;
  if (lick > 0) { ellipse(0, my + 6, 14, 10, '#6b2d2d'); ellipse(0, my + 14 + 10 * lick, 11, 12 * lick + 4, '#ef7d8f'); }
  else if (eyes === 'surprise' && mouth < 0.05) ellipse(0, my + 6, 10, 13, '#6b2d2d');
  else if (mouth > 0.05) { ellipse(0, my + 4, 14, 3 + 13 * mouth, '#6b2d2d'); ellipse(0, my + 6 + 8 * mouth, 8, 3 + 5 * mouth, '#ef7d8f'); }
  else { ctx.save(); ctx.strokeStyle = '#6b3b2a'; ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(0, my - 8, 13, 0.2 * Math.PI, 0.8 * Math.PI); ctx.stroke(); ctx.restore(); } // 闭嘴是一道弯弯的笑（ω 形会被看成胡子）
  ctx.restore();
}
const blinkAt = (t, seed) => { const p = (t * 0.37 + seed) % 1; return p < 0.035 ? 1 : 0; };

/* ───── 场景 ───── */
function sky(top = COL.sky1, bot = COL.sky2) { const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, top); g.addColorStop(1, bot); ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); }
function cloud(x, y, s) { ctx.save(); ctx.globalAlpha = 0.9; for (const [dx, dy, r] of [[0, 0, 40], [40, -14, 50], [90, 0, 40], [45, 12, 38]]) ellipse(x + dx * s, y + dy * s, r * s, r * s * 0.8, '#ffffff'); ctx.restore(); }
function hills(off, y, col, amp, k) { ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(0, H); for (let x = 0; x <= W; x += 20) ctx.lineTo(x, y - amp * Math.sin((x + off) * k) - amp * 0.5 * Math.sin((x + off) * k * 2.3 + 1)); ctx.lineTo(W, H); ctx.fill(); }
function tree(x, y, s) { capsule(x, y, x, y - 120 * s, 14 * s, '#8d6e4c'); for (const [dx, dy, r] of [[0, -170, 70], [-50, -130, 55], [50, -130, 55], [0, -110, 50]]) ellipse(x + dx * s, y + dy * s, r * s, r * s, dx === 0 && dy === -170 ? '#5fae4e' : '#6cbf58'); }
function flowers(y, seed, off) { const r = rng(seed); for (let i = 0; i < 26; i++) { const x = ((r() * W * 1.4 - off) % (W * 1.4) + W * 1.4) % (W * 1.4) - 100, yy = y + r() * 60; for (let k = 0; k < 5; k++) ellipse(x + Math.cos(k * 1.26) * 7, yy + Math.sin(k * 1.26) * 7, 6, 6, ['#ffffff', '#ffd54f', '#f48fb1'][i % 3]); ellipse(x, yy, 4, 4, '#ffb300'); } }

function forest(t, pan) {
  sky(); cloud(300 - pan * 0.1, 160, 1); cloud(1300 - pan * 0.1, 120, 0.8);
  hills(pan * 0.2, 560, COL.hill1, 40, 0.004); hills(pan * 0.4, 640, COL.hill2, 30, 0.006);
  for (let i = 0; i < 7; i++) tree(((i * 330 - pan * 0.6) % 2300 + 2300) % 2300 - 200, 700, 0.9 + (i % 2) * 0.2);
  ctx.fillStyle = COL.grass; ctx.fillRect(0, 700, W, H - 700);
  ctx.fillStyle = COL.path; ctx.beginPath(); ctx.ellipse(W / 2, 860, W * 0.75, 90, 0, 0, Math.PI * 2); ctx.fill();
  flowers(720, 3, pan);
}
function river(t) {
  sky(); cloud(400, 150, 0.9); cloud(1450, 110, 0.7);
  hills(0, 520, COL.hill1, 35, 0.005);
  ctx.fillStyle = COL.grass; ctx.fillRect(0, 560, W, H - 560);
  // 河：从左上到右下的一条带子，水波随时间流动
  ctx.save(); ctx.beginPath(); ctx.moveTo(0, 640); ctx.bezierCurveTo(600, 600, 1300, 700, W, 650); ctx.lineTo(W, 900); ctx.bezierCurveTo(1300, 950, 600, 860, 0, 900); ctx.closePath();
  const g = ctx.createLinearGradient(0, 620, 0, 920); g.addColorStop(0, COL.river2); g.addColorStop(1, COL.river); ctx.fillStyle = g; ctx.fill(); ctx.clip();
  ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.lineWidth = 4; ctx.lineCap = 'round';
  for (let i = 0; i < 18; i++) { const x = ((i * 150 + t * 80) % (W + 200)) - 100, y = 660 + (i * 53) % 220; ctx.beginPath(); ctx.moveTo(x, y); ctx.quadraticCurveTo(x + 20, y - 8, x + 40, y); ctx.stroke(); }
  ctx.restore();
  for (const [x, y] of STONES) { ellipse(x, y + 10, 70, 22, 'rgba(0,60,90,0.25)'); ellipse(x, y, 66, 26, '#9e9e9e'); ellipse(x - 10, y - 8, 40, 10, '#bdbdbd'); }
  flowers(940, 7, 0);
}
const STONES = [[520, 760], [800, 735], [1080, 760], [1360, 740]];
function house(t) {
  sky('#cfeaf7', '#fff3dd'); cloud(250, 130, 0.8);
  hills(100, 560, COL.hill1, 30, 0.005);
  ctx.fillStyle = COL.grass; ctx.fillRect(0, 640, W, H - 640);
  // 小屋
  const hx = 1280, hy = 700;
  ctx.fillStyle = '#fbe9c6'; ctx.fillRect(hx - 240, hy - 300, 480, 300);
  ctx.fillStyle = '#d65a4a'; ctx.beginPath(); ctx.moveTo(hx - 290, hy - 290); ctx.lineTo(hx, hy - 470); ctx.lineTo(hx + 290, hy - 290); ctx.fill();
  ctx.fillStyle = '#9b6b43'; ctx.beginPath(); ctx.roundRect(hx - 60, hy - 190, 120, 190, [50, 50, 0, 0]); ctx.fill();
  ellipse(hx + 35, hy - 95, 8, 8, '#f4d03f');
  ctx.fillStyle = '#9fd6f0'; ctx.fillRect(hx + 110, hy - 230, 90, 80); ctx.fillRect(hx - 200, hy - 230, 90, 80);
  ctx.fillStyle = '#7d5a3a'; ctx.fillRect(hx + 140, hy - 420, 40, 90);
  for (let i = 0; i < 3; i++) { const p = (t * 0.25 + i / 3) % 1; ctx.save(); ctx.globalAlpha = 0.6 * (1 - p); ellipse(hx + 160 + p * 40, hy - 440 - p * 120, 20 + 25 * p, 16 + 20 * p, '#ffffff'); ctx.restore(); }
  for (let i = 0; i < 6; i++) ellipse(300 + i * 140, 690 + (i % 2) * 20, 50, 36, '#7cc36a');
  flowers(760, 11, 0);
}

/* ───── 糖是怎么“不见”的：杯子里的放大镜 ───── */
function dissolve(t) {
  const u = t - S.explain[0];
  sky('#eaf6fb', '#fdf8ee');
  const cx = 620, cy = 560;
  // 杯子
  ctx.save(); ctx.fillStyle = 'rgba(160,215,240,0.45)'; ctx.beginPath(); ctx.moveTo(cx - 180, cy - 160); ctx.lineTo(cx - 150, cy + 250); ctx.lineTo(cx + 150, cy + 250); ctx.lineTo(cx + 180, cy - 160); ctx.closePath(); ctx.fill();
  ctx.strokeStyle = 'rgba(90,140,170,0.8)'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(cx - 200, cy - 260); ctx.lineTo(cx - 150, cy + 250); ctx.lineTo(cx + 150, cy + 250); ctx.lineTo(cx + 200, cy - 260); ctx.stroke(); ctx.restore();
  // 方糖：落进水里，一边变小一边散成小颗粒
  const drop = eout(ramp(u, 0.3, 1.2)), shrink = sm(ramp(u, 1.5, 8.5));
  const sz = 70 * (1 - shrink);
  if (sz > 2) { const y = lerp(cy - 380, cy + 170, drop); ctx.save(); ctx.translate(cx, y); ctx.rotate(0.2); ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#d7dde0'; ctx.lineWidth = 3; ctx.beginPath(); ctx.roundRect(-sz / 2, -sz / 2, sz, sz, 8); ctx.fill(); ctx.stroke(); ctx.restore(); }
  const r = rng(5), n = 160;
  for (let i = 0; i < n; i++) {
    const born = 1.5 + (i / n) * 7, a = u - born; if (a < 0) continue;
    const ang = r() * 6.28, rad = Math.min(1, a / 3.5) * (40 + r() * 230);
    const x = cx + Math.cos(ang) * rad * 0.7 + Math.sin(a * 2 + i) * 6, y = cy + 170 - Math.abs(Math.sin(ang)) * rad * 1.1 + Math.cos(a * 1.7 + i) * 6;
    ctx.save(); ctx.globalAlpha = 0.85 * (1 - 0.5 * Math.min(1, a / 6)); ellipse(x, Math.min(cy + 235, Math.max(cy - 140, y)), 4, 4, '#ffffff'); ctx.restore();
  }
  // 放大镜：看得见“很小很小的颗粒”
  const zm = sm(ramp(u, 3.2, 4.2));
  if (zm > 0) {
    const mx = 1330, my = 520, R = 300 * zm;
    ctx.save(); ctx.beginPath(); ctx.arc(mx, my, R, 0, Math.PI * 2); ctx.fillStyle = '#d6eef8'; ctx.fill(); ctx.clip();
    const rr = rng(9);
    for (let i = 0; i < 70; i++) { const x = mx - 280 + rr() * 560 + Math.sin(u * 1.3 + i) * 10, y = my - 280 + rr() * 560 + Math.cos(u * 1.1 + i * 2) * 10; ellipse(x, y, 16, 16, '#7fc4e8'); ellipse(x - 4, y - 5, 5, 5, '#b9e2f5'); }
    for (let i = 0; i < 26; i++) { const x = mx - 260 + rr() * 520 + Math.sin(u * 2 + i * 3) * 18, y = my - 260 + rr() * 520 + Math.cos(u * 1.6 + i) * 18; ellipse(x, y, 11, 11, '#ffffff'); ctx.save(); ctx.strokeStyle = '#f5b041'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, 11, 0, 7); ctx.stroke(); ctx.restore(); }
    ctx.restore();
    ctx.save(); ctx.strokeStyle = '#6d4c41'; ctx.lineWidth = 16; ctx.beginPath(); ctx.arc(mx, my, R, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 26; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(mx - R * 0.72, my + R * 0.72); ctx.lineTo(mx - R * 1.05, my + R * 1.05); ctx.stroke(); ctx.restore();
    ctx.save(); ctx.strokeStyle = 'rgba(90,140,170,0.6)'; ctx.setLineDash([10, 10]); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(cx + 60, cy + 120); ctx.lineTo(mx - R * 0.95, my + R * 0.2); ctx.stroke(); ctx.restore();
    const la = sm(ramp(u, 4.4, 5.0));
    ellipse(1080, 860, 11, 11, '#ffffff'); ctx.save(); ctx.globalAlpha = la; ctx.strokeStyle = '#f5b041'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(1080, 860, 11, 0, 7); ctx.stroke(); ctx.restore();
    text('糖变成的小颗粒', 1106, 860, { size: 36, weight: 700, color: '#a0522d', align: 'left', alpha: la, shadow: 0 });
    ellipse(1460, 860, 16, 16, '#7fc4e8');
    text('水的小颗粒', 1486, 860, { size: 36, weight: 700, color: '#2e86c1', align: 'left', alpha: la, shadow: 0 });
  }
  const tw = sm(ramp(t, L[TL.solveLine][0], L[TL.solveLine][0] + 0.4));
  text('溶解', cx, 170, { size: 96, weight: 800, color: '#e67e22', alpha: tw, shadow: 0 });
}

function question(t) {
  const u = t - S.ask[0];
  sky('#fff4e0', '#ffe9c7');
  ctx.fillStyle = '#d7a86e'; ctx.fillRect(0, 760, W, H - 760);
  const items = [['方糖', 520], ['盐', 960], ['小石子', 1400]];
  items.forEach(([name, x], k) => {
    const a = back(ramp(u, 0.3 + k * 0.35, 0.9 + k * 0.35));
    ctx.save(); ctx.translate(x, 690); ctx.scale(a, a);
    if (k === 0) { ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#ccd'; ctx.lineWidth = 4; ctx.beginPath(); ctx.roundRect(-70, -70, 140, 140, 14); ctx.fill(); ctx.stroke(); }
    if (k === 1) { // 小碟子里一小堆白盐
      ellipse(0, 48, 125, 34, '#b3d9ee'); ellipse(0, 40, 110, 26, '#d8eef8');
      ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.moveTo(-85, 42); ctx.quadraticCurveTo(-30, -60, 0, -58); ctx.quadraticCurveTo(30, -60, 85, 42); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = '#dfe6ea'; ctx.lineWidth = 3; ctx.stroke();
      const r = rng(3); for (let i = 0; i < 40; i++) { const x = -70 + r() * 140, y = 30 - r() * (80 - Math.abs(x) * 0.9); ellipse(x, Math.max(-50, y), 2.5, 2.5, '#e6edf1'); } }
    if (k === 2) { ellipse(0, 20, 110, 70, '#8d8d8d'); ellipse(-20, 0, 50, 18, '#a9a9a9'); }
    ctx.restore();
    text(name, x, 840, { size: 48, weight: 700, color: '#5d4037', alpha: a, shadow: 0 });
  });
  const qa = sm(ramp(u, 1.6, 2.2));
  text('放进水里，谁会“不见”？', W / 2, 260, { size: 72, weight: 800, color: '#d35400', alpha: qa, shadow: 0 });
}

/* ───── 时间轴上的表演 ───── */
FILM.draw = t => {
  const inS = k => t >= S[k][0] && t < S[k][1];
  if (inS('walk')) {
    const u = (t - S.walk[0]) / (S.walk[1] - S.walk[0]);
    forest(t, u * 900);
    const x = lerp(300, 1300, eio(u));
    bear(x, 880, 1.0, { walk: t * 7, arms: [Math.sin(t * 7) * 0.5, -Math.sin(t * 7) * 0.5], mouth: mouthOf('cub', t), blink: blinkAt(t, 0.1), bag: 'shoulder' });
    // 小包特写：三块方方的糖
    const ia = sm(ramp(t, TL.bagIn, TL.bagIn + 0.4)) * (1 - sm(ramp(t, TL.bagIn + 3.0, TL.bagIn + 3.4)));
    if (ia > 0) {
      ctx.save(); ctx.globalAlpha = ia; ctx.fillStyle = '#fff8ea'; ctx.beginPath(); ctx.arc(1520, 330, 220, 0, 7); ctx.fill(); ctx.lineWidth = 10; ctx.strokeStyle = '#e74c3c'; ctx.stroke();
      ctx.fillStyle = '#e74c3c'; ctx.beginPath(); ctx.roundRect(1400, 300, 240, 170, 30); ctx.fill();
      for (let i = 0; i < 3; i++) { ctx.fillStyle = '#ffffff'; ctx.strokeStyle = '#d0d7dc'; ctx.lineWidth = 3; ctx.beginPath(); ctx.roundRect(1430 + i * 70, 230 + (i % 2) * 18, 56, 56, 8); ctx.fill(); ctx.stroke(); }
      for (let i = 0; i < 4; i++) { const p = (t * 1.5 + i / 4) % 1; ctx.globalAlpha = ia * (1 - p); text('✦', 1440 + i * 60, 210 - p * 40, { size: 30, color: '#f4d03f', shadow: 0 }); }
      ctx.restore();
    }
  } else if (inS('river')) {
    river(t);
    // 依次跳上石头；第 3 块上脚下一滑，小包掉进河里；再捞起来
    const u = t - S.river[0], hop = TL.hop, slip = TL.slip - S.river[0], fish = TL.fish - S.river[0];
    const k = Math.min(STONES.length - 1, Math.floor(u / hop)), f = (u % hop) / hop;
    let [x0, y0] = k === 0 ? [300, 820] : STONES[k - 1], [x1, y1] = STONES[Math.min(k, STONES.length - 1)];
    if (u > slip) { [x0, y0] = STONES[2]; [x1, y1] = STONES[2]; }
    const jf = u > slip ? 0 : f;
    const x = lerp(x0, x1, eio(jf)), y = lerp(y0, y1, jf) - Math.sin(jf * Math.PI) * 90 - 26;
    const slipping = u > slip && u < slip + 1.2, wob = slipping ? Math.sin((u - slip) * 18) * 0.25 * (1 - (u - slip) / 1.2) : 0;
    const bagState = u < slip ? 'shoulder' : u > fish ? 'hand' : null;
    bear(x, y, 0.85, { walk: u > slip ? 0 : jf * 6, arms: slipping ? [-1.9, 1.9] : [0.4, -0.4], tilt: wob, mouth: mouthOf('cub', t), eyes: slipping || (u > slip && u < fish) ? 'surprise' : 'open', blink: blinkAt(t, 0.3), bag: bagState });
    // 小包在河里漂、溅起水花
    if (u > slip && u < fish) {
      const fu = u - slip, bx = 1180 + fu * 40, by = 820 + Math.sin(fu * 3) * 6;
      if (fu < 0.5) { const p = fu / 0.5; ctx.save(); ctx.globalAlpha = 1 - p; for (let i = 0; i < 8; i++) ellipse(bx + Math.cos(i * 0.8) * 60 * p, by - 40 * Math.sin(i * 0.8 + 0.3) * p - 20 * p, 8, 12, '#ffffff'); ctx.restore(); }
      ctx.fillStyle = '#e74c3c'; ctx.beginPath(); ctx.roundRect(bx - 28, by - 22, 56, 42, 12); ctx.fill();
      for (let i = 0; i < 3; i++) { const p = (fu * 0.8 + i / 3) % 1; ctx.save(); ctx.globalAlpha = 0.6 * (1 - p); ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(bx, by + 18, 40 + 60 * p, 10 + 12 * p, 0, 0, 7); ctx.stroke(); ctx.restore(); }
    }
  } else if (inS('house')) {
    house(t);
    const u = t - S.house[0];
    const xc = lerp(200, 760, eio(ramp(u, 0, 2.2)));
    const opened = t >= TL.openBag, licking = t >= TL.lick && t < TL.lick + 1.6, happy = t >= TL.happy;
    const sur = opened && !happy;
    bear(xc, 900, 0.95, { walk: u < 2.2 ? u * 7 : 0, arms: opened ? [-0.9, -0.2] : [0.4, -0.4], mouth: mouthOf('cub', t), eyes: happy ? 'happy' : sur ? 'surprise' : 'open', blink: blinkAt(t, 0.5), bag: opened ? 'hand' : 'hand', lick: licking ? sm(ramp(t, TL.lick, TL.lick + 0.3)) * (0.6 + 0.4 * Math.sin(t * 14)) : 0 });
    const ga = sm(ramp(u, 0.6, 1.4));
    ctx.save(); ctx.globalAlpha = ga; bear(1080, 900, 1.05, { facing: -1, grandma: true, mouth: mouthOf('grandma', t), arms: [0.3 + 0.2 * Math.sin(t * 2), -0.3], blink: blinkAt(t, 0.8), bob: Math.sin(t * 1.5) * 2 }); ctx.restore();
    // 打开小包：空的；问号
    if (opened && !happy) {
      const qa = sm(ramp(t, TL.openBag + 0.3, TL.openBag + 0.7));
      for (let i = 0; i < 3; i++) text('？', xc + 30 + i * 70, 520 - i * 40 + Math.sin(t * 4 + i) * 8, { size: 80 + i * 10, weight: 800, color: '#e67e22', alpha: qa, shadow: 0 });
    }
    if (happy) { const ha = sm(ramp(t, TL.happy, TL.happy + 0.4)); for (let i = 0; i < 5; i++) text('♥', xc - 120 + i * 60, 520 + Math.sin(t * 3 + i) * 12, { size: 46, color: '#ec7063', alpha: ha, shadow: 0 }); }
  } else if (inS('explain')) {
    dissolve(t);
  } else {
    question(t);
  }
  // 片名
  const ta = sm(ramp(t, 0.2, 0.8)) * (1 - sm(ramp(t, 3.2, 3.8)));
  if (ta > 0) { ctx.save(); ctx.globalAlpha = ta * 0.85; ctx.fillStyle = 'rgba(255,255,255,0.75)'; ctx.beginPath(); ctx.roundRect(W / 2 - 360, 70, 720, 130, 65); ctx.fill(); ctx.restore(); text('小熊过河：糖不见了', W / 2, 136, { size: 70, weight: 800, color: '#8a4b1c', alpha: ta, shadow: 0 }); }
  // 换场：圆形转场
  for (const k of ['river', 'house', 'explain', 'ask']) {
    const d = t - S[k][0];
    if (d > -0.35 && d < 0.35) { const p = 1 - Math.abs(d) / 0.35; ctx.fillStyle = `rgba(255,248,235,${p})`; ctx.fillRect(0, 0, W, H); }
  }
  subtitle(t);
};
