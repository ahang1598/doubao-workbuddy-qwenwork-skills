// 《圆的面积》自由画面幕：小熊发问、手剪纸圆、越分越像长方形、半周和半径对上长和宽。画面只由 u 决定。
const { ctx, W, H, sm, ramp, lerp, clamp, eio, back, FONT } = FILM;
const C = { ink: '#23262F', dim: '#585C68', red: '#B83D28', orange: '#E8A33D', blue: '#4F86C6', green: '#2F8F5B', paper: '#FFFDF6' };
const label = (s, x, y, o = {}) => FILM.text(s, x, y, { size: 44, weight: 700, color: C.ink, shadow: 0, ...o });
const lerpAng = (a, b, p) => { let d = b - a; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI; return a + d * p; };

// 扇形：顶点 (ax, ay)，中轴朝 axis，张角 th，半径 R
function sector(ax, ay, R, axis, th, color, alpha = 1) {
  ctx.save(); ctx.globalAlpha *= alpha; ctx.beginPath(); ctx.moveTo(ax, ay); ctx.arc(ax, ay, R, axis - th / 2, axis + th / 2); ctx.closePath();
  ctx.fillStyle = color; ctx.fill(); ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.lineWidth = Math.max(1, 3 - th); ctx.stroke(); ctx.restore();
}
// n 份：在圆里的位置 → 拼成的位置（上半圆弧朝上、顶点朝下；下半圆反过来，插在空里）
function poses(n, R, cx, cy, x0, yTop) {
  const th = 2 * Math.PI / n, c = 2 * R * Math.sin(th / 2), h = R * Math.cos(th / 2), half = n / 2, out = [];
  for (let k = 0; k < n; k++) {
    const phi = -Math.PI + (k + 0.5) * th, top = k < half;
    const i = top ? k : n - 1 - k;   // 下半圆倒着排，和上半圆一格错开
    const to = top ? { x: x0 + (i + 0.5) * c, y: yTop + h, a: -Math.PI / 2 } : { x: x0 + (i + 1) * c, y: yTop, a: Math.PI / 2 };
    out.push({ phi, top, from: { x: cx, y: cy, a: phi }, to, th, color: top ? C.orange : C.blue });
  }
  return { list: out, width: (half + 0.5) * c, height: h };
}
function drawPieces(P, R, pTop, pBot, gap = 0, alpha = 1) {
  for (const s of P.list) {
    const p = s.top ? pTop : pBot, e = eio(p);
    const gx = Math.cos(s.phi) * gap * (1 - e), gy = Math.sin(s.phi) * gap * (1 - e);
    sector(lerp(s.from.x, s.to.x, e) + gx, lerp(s.from.y, s.to.y, e) + gy, R, lerpAng(s.from.a, s.to.a, e), s.th, s.color, alpha);
  }
}

// ── 1. 小熊和圆饼 ──
FILM.scene('pancake', (u, shot) => {
  const L = FILM.linesOf(shot), ch = KIT.character2d;
  ctx.fillStyle = '#C99A62'; ctx.fillRect(0, 820, W, H - 820); ctx.fillStyle = '#B5864F'; ctx.fillRect(0, 820, W, 14);
  // 盘子和圆饼
  const px = 980, py = 700;
  ctx.fillStyle = '#FFFFFF'; ctx.beginPath(); ctx.ellipse(px, py + 40, 250, 70, 0, 0, Math.PI * 2); ctx.fill();
  ctx.strokeStyle = '#E3D8C4'; ctx.lineWidth = 4; ctx.stroke();
  const glow = 0.5 + 0.5 * Math.sin(u * 4);
  const pr = 190, pc = { x: px, y: py - 120 };
  ctx.save(); ctx.translate(pc.x, pc.y);
  ctx.fillStyle = '#E9B562'; ctx.beginPath(); ctx.arc(0, 0, pr, 0, Math.PI * 2); ctx.fill();
  ctx.fillStyle = 'rgba(160,96,36,0.45)'; for (let i = 0; i < 9; i++) { const a = i * 2.4, r = 40 + (i * 37) % 120; ctx.beginPath(); ctx.ellipse(Math.cos(a) * r, Math.sin(a) * r, 16, 11, a, 0, Math.PI * 2); ctx.fill(); }
  if (u > L[2].a) { ctx.strokeStyle = `rgba(184,61,40,${0.5 + 0.4 * glow})`; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(0, 0, pr + 8, 0, Math.PI * 2); ctx.stroke(); }
  ctx.restore();
  // 热气
  ctx.strokeStyle = 'rgba(120,110,100,0.35)'; ctx.lineWidth = 5; ctx.lineCap = 'round';
  for (let i = -1; i <= 1; i++) { ctx.beginPath(); for (let k = 0; k <= 20; k++) { const y = pc.y - pr - 20 - k * 6, x = pc.x + i * 50 + Math.sin(k * 0.5 + u * 3 + i) * 10; k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); } ctx.stroke(); }
  // 小熊
  const talking = FILM.mouth(shot, '小熊', u), lift = sm(ramp(u, L[0].a, L[0].a + 0.6)) * (1 - sm(ramp(u, L[1].a, L[1].a + 0.6)));
  ch.critter(ctx, 470, 900, 1.25, { species: 'bear', facing: 1, mouth: talking, eyes: u < L[1].a ? 'surprise' : 'open', blink: ch.blinkAt(u, 3), arms: [0.3 + 1.9 * lift, -0.3], scarf: '#4F86C6' });
  // 问号
  const q = back(ramp(u, L[0].a + 0.4, L[0].a + 0.9));
  if (q > 0) FILM.text('?', pc.x + 150, pc.y - 220, { size: 120 * q, weight: 800, color: C.red, shadow: 0 });
  // 长方形：长 × 宽
  const r = sm(ramp(u, L[1].a, L[1].a + 0.7));
  if (r > 0) {
    ctx.save(); ctx.globalAlpha = r; const x = 1290, y = 400, w = 380, h = 230;   // 右边“宽”字留在安全区里（四边 5%）
    ctx.fillStyle = 'rgba(184,61,40,0.08)'; ctx.fillRect(x, y, w, h); ctx.strokeStyle = C.red; ctx.lineWidth = 6; ctx.strokeRect(x, y, w, h);
    label('长', x + w / 2, y - 36, { color: C.red }); label('宽', x + w + 40, y + h / 2, { color: C.red });
    label('面积 = 长 × 宽', x + w / 2, y + h + 60, { size: 46 });
    ctx.restore();
  }
  // 圆 → 长方形？
  const ar = sm(ramp(u, L[2].a + 0.3, L[2].a + 1.1));
  if (ar > 0) {
    ctx.save(); ctx.globalAlpha = ar; ctx.strokeStyle = C.ink; ctx.lineWidth = 7; ctx.setLineDash([16, 12]);
    ctx.beginPath(); ctx.moveTo(pc.x + pr + 30, pc.y); ctx.lineTo(lerp(pc.x + pr + 30, 1360, ar), lerp(pc.y, 515, ar)); ctx.stroke(); ctx.restore();
    if (ar > 0.9) FILM.text('?', 1290, 430, { size: 90, weight: 800, color: C.red, shadow: 0 });
  }
});

// ── 2. 手把纸圆剪成八份，上下两半展开、对插 ──
FILM.scene('cut', (u, shot) => {
  const L = FILM.linesOf(shot), n = 8, R = 230, cx = W / 2, cy = 470;
  const P = poses(n, R, cx, cy, cx - (n / 2 + 0.5) * 2 * R * Math.sin(Math.PI / n) / 2, 380);
  // 剪开：八条半径依次划出来
  const cutP = ramp(u, L[0].a + 0.3, L[0].b - 0.2), cuts = Math.floor(cutP * 4 + 1e-6);
  const pTop = ramp(u, L[1].a, L[1].b + 0.4), pBot = ramp(u, L[2].a, L[2].b + 0.2);
  drawPieces(P, R, pTop, pBot, 14 * sm(ramp(u, L[0].b - 0.3, L[0].b + 0.3)));
  if (pTop <= 0) {
    ctx.save(); ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 5; ctx.setLineDash([14, 10]);
    for (let i = 0; i < Math.min(4, cuts + 1); i++) {
      const a = i * Math.PI / 4, f = i < cuts ? 1 : (cutP * 4 - cuts);
      ctx.beginPath(); ctx.moveTo(cx - Math.cos(a) * R * f, cy - Math.sin(a) * R * f); ctx.lineTo(cx + Math.cos(a) * R * f, cy + Math.sin(a) * R * f); ctx.stroke();
    }
    ctx.restore();
    if (cutP > 0 && cutP < 1) { // 拿剪刀的手沿着正在剪的那条线走
      const i = Math.min(3, cuts), a = i * Math.PI / 4, f = cutP * 4 - cuts, x = cx + Math.cos(a) * R * lerp(-1, 1, f), y = cy + Math.sin(a) * R * lerp(-1, 1, f);
      KIT.hands.hand(ctx, x, y, 200, 1.25, 'pinch', false);
    }
  }
  // 推着上下两半走的手
  if (pTop > 0 && pTop < 1) KIT.hands.hand(ctx, lerp(cx, cx - 120, eio(pTop)), lerp(cy - 160, 300, eio(pTop)), 160, 1.2, 'grip', false);
  if (pBot > 0 && pBot < 1) KIT.hands.hand(ctx, lerp(cx, cx + 150, eio(pBot)), lerp(cy + 170, 640, eio(pBot)), 20, 1.2, 'grip', true);
  if (u > L[0].a) label('平均分成 8 份', W / 2, 860, { size: 42, color: C.dim, alpha: sm(ramp(u, L[0].a, L[0].a + 0.5)) * (1 - sm(ramp(u, L[1].a, L[1].a + 0.4))) });
});

// ── 3. 越分越像长方形：8 → 16 → 32 → 无限 ──
FILM.scene('more', (u, shot) => {
  const L = FILM.linesOf(shot), R = 210, yTop = 520;
  const stage = [8, 16, 32], slots = [[330, 210], [960, 210], [1590, 210]];
  stage.forEach((n, k) => {
    const c = 2 * R * Math.sin(Math.PI / n), w = (n / 2 + 0.5) * c, x0 = W / 2 - w / 2;
    const start = k === 0 ? -1 : L[k].a, end = k < 2 ? L[k + 1].a : L[3].a;
    const P = poses(n, R, W / 2, 640, x0, yTop);
    if (u < end + 0.6) { // 正在讲的这一份：k=0 已经拼好；16、32 从圆里拼出来
      const p = k === 0 ? 1 : ramp(u, start + 0.2, start + 1.8), shrink = sm(ramp(u, end - 0.1, end + 0.6));
      ctx.save(); ctx.translate(lerp(W / 2, slots[k][0], shrink), lerp(yTop + R / 2, slots[k][1], shrink)); ctx.scale(lerp(1, 0.42, shrink), lerp(1, 0.42, shrink)); ctx.translate(-W / 2, -(yTop + R / 2));
      if (u >= start) drawPieces(P, R, p, p);
      ctx.restore();
      if (u >= start && shrink < 0.5) label(`${n} 份`, W / 2 + w / 2 + 150, yTop + R / 2, { size: 52, color: C.red, alpha: sm(ramp(u, start + 0.2, start + 0.8)) });
    } else { // 讲完缩到上面一排，留着对比
      ctx.save(); ctx.translate(slots[k][0], slots[k][1]); ctx.scale(0.42, 0.42); ctx.translate(-W / 2, -(yTop + R / 2)); drawPieces(P, R, 1, 1); ctx.restore();
      label(`${n} 份`, slots[k][0], slots[k][1] + 120, { size: 34, color: C.dim });
    }
  });
  // 一直分下去：长方形
  const r = sm(ramp(u, L[3].a, L[3].a + 1.2));
  if (r > 0) {
    const w = Math.PI * R, x = W / 2 - w / 2;
    ctx.save(); ctx.globalAlpha = r; const g = ctx.createLinearGradient(0, yTop, 0, yTop + R); g.addColorStop(0, C.orange); g.addColorStop(0.5, '#C7A86B'); g.addColorStop(1, C.blue);
    ctx.fillStyle = g; ctx.fillRect(x, yTop, w, R); ctx.strokeStyle = C.ink; ctx.lineWidth = 4; ctx.strokeRect(x, yTop, w, R); ctx.restore();
    label('长方形', W / 2, yTop + R + 110, { size: 52, color: C.red, alpha: r });
  }
  if (u < L[1].a) { // 第一句：近似的平行四边形，虚线框出来
    const n = 8, c = 2 * R * Math.sin(Math.PI / n), w = (n / 2 + 0.5) * c, x0 = W / 2 - w / 2, h = R * Math.cos(Math.PI / n), a = sm(ramp(u, L[0].a + 0.3, L[0].a + 1));
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = C.red; ctx.lineWidth = 4; ctx.setLineDash([12, 10]);
    ctx.beginPath(); ctx.moveTo(x0 + c / 2, yTop + h); ctx.lineTo(x0, yTop); ctx.lineTo(x0 + w - c / 2, yTop); ctx.lineTo(x0 + w, yTop + h); ctx.closePath(); ctx.stroke(); ctx.restore();
  }
});

// ── 4. 半个圆周拉直成长，半径成宽 ──
FILM.scene('match', (u, shot) => {
  const L = FILM.linesOf(shot), R = 190, cx = 470, cy = 560, w = Math.PI * R, x0 = 900, y0 = 470;
  // 圆（上半橙、下半蓝）和长方形
  sector(cx, cy, R, -Math.PI / 2, Math.PI, C.orange); sector(cx, cy, R, Math.PI / 2, Math.PI, C.blue);
  const g = ctx.createLinearGradient(0, y0, 0, y0 + R); g.addColorStop(0, C.orange); g.addColorStop(0.5, '#C7A86B'); g.addColorStop(1, C.blue);
  ctx.fillStyle = g; ctx.fillRect(x0, y0, w, R); ctx.strokeStyle = C.ink; ctx.lineWidth = 3; ctx.strokeRect(x0, y0, w, R);
  // 面积不变
  const e = sm(ramp(u, L[0].a + 0.2, L[0].a + 0.8)) * (1 - sm(ramp(u, L[1].a - 0.2, L[1].a + 0.3)));
  if (e > 0) { label('=', (cx + R + x0) / 2, cy, { size: 110, color: C.red, alpha: e }); label('面积不变', (cx + R + x0) / 2, cy + 110, { size: 40, color: C.red, alpha: e }); }
  // 上半圆周：从圆上剥下来，拉直放到长上
  const p = eio(ramp(u, L[1].a + 0.3, L[1].a + 2.2));
  ctx.save(); ctx.strokeStyle = C.red; ctx.lineWidth = 11; ctx.lineCap = 'round'; ctx.beginPath();
  for (let k = 0; k <= 60; k++) {
    const s = k / 60, a = -Math.PI + s * Math.PI, ax = cx + Math.cos(a) * R, ay = cy + Math.sin(a) * R;
    const lift = Math.sin(p * Math.PI) * 60, bx = x0 + s * w, by = y0;
    const x = lerp(ax, bx, p), y = lerp(ay, by, p) - lift; k ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
  }
  if (u > L[1].a) ctx.stroke(); ctx.restore();
  const t1 = sm(ramp(u, L[1].a + 1.8, L[1].a + 2.5));
  if (t1 > 0) { label('长 = 半个圆周 = πr', x0 + w / 2, y0 - 60, { size: 50, color: C.red, alpha: t1 }); }
  // 半径：从圆心横过去，转成竖的放到宽上
  const q = eio(ramp(u, L[2].a + 0.2, L[2].a + 1.8));
  if (u > L[2].a) {
    const ax0 = cx, ay0 = cy, ax1 = cx + R, ay1 = cy, bx0 = x0, by0 = y0, bx1 = x0, by1 = y0 + R;
    ctx.save(); ctx.strokeStyle = C.green; ctx.lineWidth = 11; ctx.lineCap = 'round'; ctx.beginPath();
    ctx.moveTo(lerp(ax0, bx0, q), lerp(ay0, by0, q)); ctx.lineTo(lerp(ax1, bx1, q), lerp(ay1, by1, q)); ctx.stroke(); ctx.restore();
    label('r', cx + R / 2, cy - 34, { size: 40, color: C.green, alpha: 1 - q });
  }
  const t2 = sm(ramp(u, L[2].a + 1.6, L[2].a + 2.2));
  if (t2 > 0) label('宽 = r', x0 - 110, y0 + R / 2, { size: 50, color: C.green, alpha: t2 });
});
