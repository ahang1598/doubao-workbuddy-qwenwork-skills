// 数学画面组件：公式推导、函数图像、装箱（日历）、两两连线、模拟、柱状对比、猜题、大字。
// 剧本播放器（player.js）按剧本调用；写 custom.js 时也可以直接用（见 references/engine-api.md）。
// 约定：画面只由时间 t 决定；box 是这块画面能用的区域 { x0, x1, y0, y1 }；A 是整幕的透明度；字一律 ≥ 28px。
'use strict';
const VZ_RED = () => (LIGHT_THEME ? '#9C2A22' : '#F07A5F');   // 浅色主题用深一点的红：宣纸底上 #B03A2E 对比度只有 4.42
// 数按格式写成画面上的字（和 tools/calc.mjs 的 format 一致）
function vizFmt(v, f = '') {
  if (!Number.isFinite(v)) return '';
  let m;
  if (!f) return Number.isInteger(v) || Math.abs(v - Math.round(v)) < 1e-9 ? String(Math.round(v)) : String(Number(v.toPrecision(3)));
  if (f === 'int') return String(Math.round(v));
  if ((m = f.match(/^\.(\d)$/))) return v.toFixed(+m[1]);
  if ((m = f.match(/^%(\d)?$/))) return `${(v * 100).toFixed(m[1] ? +m[1] : 0)}%`;
  if (f === ',') return String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  if ((m = f.match(/^~(\d)$/))) return String(Number(v.toPrecision(+m[1])));
  if ((m = f.match(/^万(\d)?$/))) { const d = m[1] ? +m[1] : 0, ax = Math.abs(v), [u, k] = ax >= 1e12 ? ['万亿', 1e12] : ax >= 1e8 ? ['亿', 1e8] : ax >= 1e4 ? ['万', 1e4] : ['', 1]; return `${(v / k).toFixed(u ? d : 0)}${u ? ' ' + u : ''}`; }
  if ((m = f.match(/^sci(\d)?$/))) { const d = m[1] ? +m[1] : 1, e = Math.floor(Math.log10(Math.abs(v))); return `${(v / 10 ** e).toFixed(d)}×10${String(e).replace(/-/g, '⁻').replace(/\d/g, c => '⁰¹²³⁴⁵⁶⁷⁸⁹'[c])}`; }
  return String(v);
}
// 登记“这里有画面”（质检查“只有字幕、画面空着”用）
const vizMark = (box, a) => { if (a > 0.3) shape('viz', box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0, 0, a); };
// 小人图标：头 + 身子（ok 时实心）
function vizPerson(x, y, s, color, a, solid = true) {
  if (a <= 0.003) return;
  ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = color; ctx.strokeStyle = color; ctx.lineWidth = Math.max(1.5, s * 0.08);
  ctx.beginPath(); ctx.arc(x, y - s * 0.32, s * 0.2, 0, Math.PI * 2); solid ? ctx.fill() : ctx.stroke();
  ctx.beginPath(); ctx.moveTo(x - s * 0.3, y + s * 0.42); ctx.quadraticCurveTo(x - s * 0.3, y - s * 0.06, x, y - s * 0.06); ctx.quadraticCurveTo(x + s * 0.3, y - s * 0.06, x + s * 0.3, y + s * 0.42); ctx.closePath();
  solid ? ctx.fill() : ctx.stroke(); ctx.restore();
}
function vizChip(text, cx, cy, a, color, o = {}) { // 一小块带底的标注
  const f = { size: o.size || 30, fam: FONT.sans, wt: 600 }, w = advance(text, f) + 30, h = (o.size || 30) + 22;
  const x = clamp(cx - w / 2, LAYOUT.safe.x0 + 4, LAYOUT.safe.x1 - w - 4), y = cy - h / 2;
  panel(x, y, w, h, a, { r: 8 });
  txt(text, x + w / 2, y + h / 2 + (o.size || 30) * 0.36, { ...f, color: color || COL.ink, align: 'center', a, role: 'label', bg: PANEL_BG, regBox: { x, y, w, h } });   // 按整块底色登记：底色压到别的字，质检才算重叠
  return { x, y, w, h };
}

/* ───────── 公式推导：一步一行，新的一步从左往右擦出来，旧的变淡；最多同屏 4 步，多了往上推 ───────── */
function vizFormula(F, t, A, box) {
  const steps = F.steps, LEAD = 0.6;   // 新的一步出现前 LEAD 秒，旧的几行先让开位置，免得叠在一起
  const n = steps.filter(s => t >= s.t - LEAD).length;
  if (!n) return;
  const lay = steps.map(s => texLayout(s.tex, s.size || (box.x1 - box.x0 < 1300 ? 56 : 64)));
  const slotH = k => lay[k].h + lay[k].d + (steps[k].note ? 52 : 0);
  const MAXV = F.mode === 'replace' ? 1 : 4;
  const layoutFor = m => { // m 步出现时，各步的中心 y（不在窗口里的给 null）
    const first = Math.max(0, m - MAXV), ids = []; for (let k = first; k < m; k++) ids.push(k);
    const gap = 46, total = ids.reduce((p, k) => p + slotH(k), 0) + gap * (ids.length - 1);
    let y = (box.y0 + box.y1) / 2 - total / 2;
    const pos = {};
    for (const k of ids) { pos[k] = y + lay[k].h; y += slotH(k) + gap; }
    return pos;
  };
  const u = eio(ramp(t, steps[n - 1].t - LEAD, steps[n - 1].t)), now = layoutFor(n), before = n > 1 ? layoutFor(n - 1) : now;
  for (let k = 0; k < n; k++) {
    if (t < steps[k].t - 0.01) continue;   // 还没到这一步：位置已经让出来了，字等到时刻再擦出来
    const y1 = now[k], y0 = before[k] ?? y1;
    if (y0 === undefined) continue;   // 早就挤出窗口的步（一幕 6 步时的第 1 步）：不画（以前这里会算出 NaN 的位置）
    const leaving = y1 === undefined, yy = leaving ? y0 - 40 * u : lerp(y0, y1, k === n - 1 ? 1 : u);
    const latest = k === n - 1, rv = latest ? sm(ramp(t, steps[k].t, steps[k].t + 0.7)) : 1;
    let a = A * (latest ? 1 : lerp(1, 0.42, k === n - 2 ? u : 1));
    if (leaving) a *= 1 - u;
    if (F.mode === 'replace' && !latest) a = A * (1 - u);
    if (a <= 0.003 || yy === undefined) continue;
    const cx = (box.x0 + box.x1) / 2;
    texDraw(lay[k], cx, yy, { a, align: 'center', reveal: rv, glow: latest && !LIGHT_THEME ? 6 : 0 });
    if (steps[k].note) txt(steps[k].note, cx, yy + lay[k].d + 44, { size: 30, color: COL.dim, align: 'center', a: a * sm(ramp(t, steps[k].t + 0.5, steps[k].t + 1.0)), role: 'label' });
  }
}

/* ───────── 函数图像：坐标轴、刻度、曲线（在 draw 时段里从左往右画出）、参考线、标记点 ───────── */
function vizPlot(Pl, t, A, box) {
  const L = box.x0 + 150, R = box.x1 - 60, T = box.y0 + 60, B = box.y1 - (Pl.xLabel ? 106 : 70);   // 有 x 轴名时多留一行：轴名放在刻度数字下面，曲线和标记点碰不到它
  const X = x => L + ((x - Pl.x0) / (Pl.x1 - Pl.x0)) * (R - L), Y = y => B - ((y - Pl.y0) / (Pl.y1 - Pl.y0)) * (B - T);
  const ax = A * sm(ramp(t, Pl.draw[0] - 0.6, Pl.draw[0]));
  if (ax <= 0.003) return;
  vizMark(box, ax);
  // 网格与刻度
  for (const v of Pl.yTicks) { const y = Y(v); line(L, y, R, y, COL.dim, ax * 0.18, 1); txt(vizFmt(v, Pl.yFmt === '%' ? '%' : Pl.yFmt), L - 18, y + 10, { size: 28, color: COL.dim, align: 'right', a: ax, role: 'label' }); }
  for (const v of Pl.xTicks) { const x = X(v); line(x, B, x, B + 10, COL.dim, ax * 0.8, 2); txt(vizFmt(v, Pl.xFmt), x, B + 44, { size: 28, color: COL.dim, align: 'center', a: ax, role: 'label' }); }
  line(L, B, R + 20, B, COL.ink, ax * 0.85, 2.5); line(L, B, L, T - 20, COL.ink, ax * 0.85, 2.5);
  if (Pl.xLabel) txt(Pl.xLabel, R + 10, B + 88, { size: 30, color: COL.ink, align: 'right', a: ax, role: 'label' });   // 原来在轴的右端上方，右下角的点和它的标签会压上去（10-22 G1B）
  if (Pl.yLabel) txt(Pl.yLabel, L + 16, T - 26, { size: 30, color: COL.ink, a: ax, role: 'label' });
  // 参考线
  for (const h of Pl.hlines) {
    const ha = A * sm(ramp(t, h.t, h.t + 0.6)), y = Y(h.y);
    if (ha <= 0.003) continue;
    line(L, y, L + (R - L) * eo(ramp(t, h.t, h.t + 0.8)), y, COL.dim, ha * 0.9, 2, [10, 8]);
    if (h.label) txt(h.label, R, y - 14, { size: 28, color: COL.dim, align: 'right', a: ha, role: 'label' });
  }
  // 曲线
  const u = eio(ramp(t, Pl.draw[0], Pl.draw[1])), xEnd = lerp(Pl.x0, Pl.x1, u);
  const curve = (pts, col, w, dash, a) => {
    const vis = pts.filter(p => Number.isFinite(p[1]) && p[0] <= xEnd + 1e-9);
    if (vis.length < 2 || a <= 0.003) return null;
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    if (dash) ctx.setLineDash(dash);
    if (!LIGHT_THEME) { ctx.shadowColor = col; ctx.shadowBlur = 10; }
    ctx.beginPath(); vis.forEach(([x, y], k) => (k ? ctx.lineTo(X(x), Y(clamp(y, Pl.y0, Pl.y1))) : ctx.moveTo(X(x), Y(clamp(y, Pl.y0, Pl.y1))))); ctx.stroke(); ctx.restore();
    return vis[vis.length - 1];
  };
  if (Pl.pts2) { const e = curve(Pl.pts2, COL.dim, 3, [12, 9], A * 0.9); if (e && Pl.f2Label && u >= 1) txt(Pl.f2Label, X(e[0]) - 10, Y(e[1]) - 18, { size: 28, color: COL.dim, align: 'right', a: A * sm(ramp(t, Pl.draw[1], Pl.draw[1] + 0.5)), role: 'label' }); }
  const head = curve(Pl.pts, COL.gold, 5, null, A);
  if (head && u > 0 && u < 1) glow(X(head[0]), Y(head[1]), 70, A * 0.8);
  if (head && Pl.fLabel && u >= 1) txt(Pl.fLabel, X(head[0]) - 12, Y(head[1]) - 22, { size: 30, color: COL.gold, align: 'right', a: A * sm(ramp(t, Pl.draw[1], Pl.draw[1] + 0.5)), role: 'label' });
  // 标记点：竖虚线 + 点 + 标注
  Pl.marks.forEach((m, k) => {
    const ma = A * sm(ramp(t, m.t, m.t + 0.5)), x = X(m.x), y = Y(clamp(m.y, Pl.y0, Pl.y1)), col = m.color || COL.gold;
    if (ma <= 0.003) return;
    line(x, B, x, B - (B - y) * eo(ramp(t, m.t, m.t + 0.6)), col, ma * 0.9, 2, [8, 7]);
    line(L, y, L + (x - L) * eo(ramp(t, m.t + 0.2, m.t + 0.8)), y, col, ma * 0.6, 2, [8, 7]);
    pulse(x, y, t, m.t, ma, col, 10, 44, 1.2);
    ctx.save(); ctx.globalAlpha = ma; ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, 9, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    if (m.label) {
      const right = x < (L + R) / 2, f = { size: 32, fam: FONT.sans, wt: 600 }, w = advance(m.label, f) + 32;
      const cx = right ? x + 30 + w / 2 : x - 30 - w / 2, cy = clamp(y + (k % 2 ? 56 : -56), T + 30, B - 40);
      vizChip(m.label, cx, cy, ma, col, { size: 32 });
    }
  });
}

/* ───────── 装箱：items 个东西落进 n 个格子（365 天时排成日历），撞到同一格的标红 ───────── */
const VZ_MONTHS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
function vizBinPos(Bn, b, box) { // 第 b 格的中心
  if (Bn.layout === 'calendar') {
    let m = 0, d = b;
    while (d >= VZ_MONTHS[m]) d -= VZ_MONTHS[m++];
    const cs = Math.min(36, (box.x1 - box.x0 - 120) / 31), x0 = (box.x0 + box.x1) / 2 - (31 * cs) / 2 + 40, y0 = box.y1 - 12 * cs - 10;
    return { x: x0 + d * cs + cs / 2, y: y0 + m * cs + cs / 2, cs, m, d, x0, y0 };
  }
  const cols = Bn.cols || Math.ceil(Math.sqrt(Bn.n * 2.2)), rows = Math.ceil(Bn.n / cols);
  const cs = Math.min(48, (box.x1 - box.x0) / cols, (box.y1 - box.y0 - 140) / rows), x0 = (box.x0 + box.x1) / 2 - (cols * cs) / 2, y0 = box.y1 - rows * cs - 10;
  return { x: x0 + (b % cols) * cs + cs / 2, y: y0 + Math.floor(b / cols) * cs + cs / 2, cs, x0, y0 };
}
function vizBins(Bn, t, A, box) {
  const red = VZ_RED(), k = Bn.items.filter(it => t >= it.t).length;
  vizMark(box, A);
  // 格子
  ctx.save(); ctx.globalAlpha = A * 0.5; ctx.strokeStyle = COL.dim; ctx.lineWidth = 1;
  for (let b = 0; b < Bn.n; b++) { const p = vizBinPos(Bn, b, box), s = p.cs * 0.8; ctx.strokeRect(p.x - s / 2, p.y - s / 2, s, s); }
  ctx.restore();
  if (Bn.layout === 'calendar') { const p0 = vizBinPos(Bn, 0, box); for (let m = 0; m < 12; m++) txt(`${m + 1}月`, p0.x0 - 16, p0.y0 + m * p0.cs + p0.cs / 2 + 10, { size: 28, color: COL.dim, align: 'right', a: A, role: 'label' }); }
  // 人：一排小人，落进格子时点亮
  const n = Bn.items.length, ps = Math.min(46, (box.x1 - box.x0) / (n + 1)), px0 = (box.x0 + box.x1) / 2 - (n * ps) / 2 + ps / 2, py = box.y0 + 46;
  const hitIdx = new Set(); Bn.items.forEach((it, j) => { if (it.hit >= 0 && t >= it.t) { hitIdx.add(j); hitIdx.add(it.hit); } });
  Bn.items.forEach((it, j) => {
    const on = sm(ramp(t, it.t, it.t + 0.35)), col = hitIdx.has(j) ? red : on > 0.5 ? COL.gold : COL.dim;
    vizPerson(px0 + j * ps, py, ps * 0.9, col, A * (0.45 + 0.55 * on), on > 0.5);
  });
  // 落点
  const filled = new Map();
  Bn.items.forEach((it, j) => {
    const on = sm(ramp(t, it.t, it.t + 0.35));
    if (on <= 0.003) return;
    const p = vizBinPos(Bn, it.b, box), s = p.cs * 0.8, hit = it.hit >= 0;
    // 从小人落到格子里的那一下：一个小亮点沿直线落下
    if (t < it.t + 0.35) { const u = eo(ramp(t, it.t, it.t + 0.35)), sx = px0 + j * ps, sy = py + ps * 0.5; glow(lerp(sx, p.x, u), lerp(sy, p.y, u), 40, A * 0.9); }
    ctx.save(); ctx.globalAlpha = A * on; ctx.fillStyle = hit ? red : COL.gold; ctx.fillRect(p.x - s / 2, p.y - s / 2, s, s); ctx.restore();
    if (hit) pulse(p.x, p.y, t, it.t, A, red, 10, 70, 1.4);
    filled.set(it.b, (filled.get(it.b) || 0) + 1);
  });
  // 撞上的那一格：标出日期
  const firstHit = Bn.items.find(it => it.hit >= 0 && t >= it.t);
  if (firstHit) {
    const p = vizBinPos(Bn, firstHit.b, box), ha = A * sm(ramp(t, firstHit.t + 0.2, firstHit.t + 0.7));
    const label = Bn.layout === 'calendar' ? `${p.m + 1}月${p.d + 1}日：两人同一天` : `第 ${firstHit.b + 1} 格：撞了`;
    vizChip(label, p.x, p.y - p.cs * 0.5 - 40, ha, red, { size: 30 });
  }
  return k;
}

/* ───────── 两两连线：n 个人围一圈；先连“你”和其他人，再连全部 ───────── */
function vizPairs(Pr, t, A, box) {
  const n = Pr.n, cx = box.x0 + (box.x1 - box.x0) * 0.4, cy = (box.y0 + box.y1) / 2 + 10, R = Math.min((box.y1 - box.y0) / 2 - 50, 300);
  const pt = k => { const ang = Math.PI / 2 + (k / n) * Math.PI * 2; return [cx + R * Math.cos(ang), cy + R * Math.sin(ang)]; };
  const red = VZ_RED();
  vizMark(box, A);
  // 全部连线：按顺序一条条画出
  const pairs = []; for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) pairs.push([i, j]);
  const ua = eio(ramp(t, Pr.allT[0], Pr.allT[1])), shown = Math.floor(pairs.length * ua);
  ctx.save(); ctx.globalAlpha = A * 0.32; ctx.strokeStyle = COL.gold; ctx.lineWidth = 1.2;
  ctx.beginPath(); for (let q = 0; q < shown; q++) { const [i, j] = pairs[q], [x1, y1] = pt(i), [x2, y2] = pt(j); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); } ctx.stroke(); ctx.restore();
  // 和“你”有关的线
  let youN = 0;
  if (Pr.you && Pr.youT) {
    const uy = eio(ramp(t, Pr.youT[0], Pr.youT[1])), m = (n - 1) * uy, [x0, y0] = pt(0);
    youN = Math.floor(m + 1e-6);
    ctx.save(); ctx.globalAlpha = A * 0.95; ctx.strokeStyle = red; ctx.lineWidth = 2.5;
    ctx.beginPath(); for (let j = 1; j <= Math.ceil(m); j++) { const f = Math.min(1, m - (j - 1)), [x, y] = pt(j); ctx.moveTo(x0, y0); ctx.lineTo(lerp(x0, x, f), lerp(y0, y, f)); } ctx.stroke(); ctx.restore();
  }
  for (let k = 0; k < n; k++) { const [x, y] = pt(k); vizPerson(x, y, 34, k === 0 && Pr.you ? red : COL.ink, A, true); }
  if (Pr.you) { const [x, y] = pt(0); txt(Pr.youLabel, x, y + 56, { size: 32, fam: FONT.sans, wt: 700, color: red, align: 'center', a: A, role: 'label' }); }
  // 右边计数
  const px = box.x0 + (box.x1 - box.x0) * 0.72, rows = [];
  if (Pr.you && Pr.youT) rows.push({ label: `和${Pr.youLabel}有关`, v: youN, col: red, a: sm(ramp(t, Pr.youT[0] - 0.2, Pr.youT[0] + 0.3)) });
  rows.push({ label: '任意两人', v: shown, col: COL.gold, a: sm(ramp(t, Pr.allT[0] - 0.2, Pr.allT[0] + 0.3)) });
  rows.forEach((r, k) => {
    const y = cy - 70 + k * 150, a = A * r.a;
    if (a <= 0.003) return;
    txt(r.label, px, y, { size: 34, color: COL.dim, a, role: 'label' });
    txt(`${r.v} 对`, px, y + 76, { size: 72, fam: FONT.didot, color: r.col, a, role: 'label' });
  });
}

/* ───────── 模拟：一格一次（pi 是往正方形里撒点），右边是成功次数和比例 ───────── */
function vizSim(Sm, t, A, box) {
  const N = Sm.results.length, u = ramp(t, Sm.t0, Sm.t1), m = Math.min(N, Math.floor(N * u * u + (u > 0 ? 1 : 0)));   // 先慢后快：开头能看清一个个出来
  let hits = 0; for (let k = 0; k < m; k++) hits += Sm.results[k];
  const red = VZ_RED(), panelW = 520, gx0 = box.x0 + 20, gx1 = box.x1 - panelW - 40;
  vizMark(box, A);
  if (Sm.kind === 'pi') { // 正方形里撒点，落在圆里的点亮
    const S = Math.min(gx1 - gx0, box.y1 - box.y0 - 40), x0 = gx0 + (gx1 - gx0 - S) / 2, y0 = (box.y0 + box.y1) / 2 - S / 2, R = rng(9973);
    ctx.save(); ctx.globalAlpha = A * 0.8; ctx.strokeStyle = COL.dim; ctx.lineWidth = 2; ctx.strokeRect(x0, y0, S, S);
    ctx.beginPath(); ctx.arc(x0 + S / 2, y0 + S / 2, S / 2, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
    for (let k = 0; k < m; k++) { // 位置用另一串固定随机数，只为好看；落圈与否用编译时的结果
      let px, py; do { px = R(); py = R(); } while ((((px * 2 - 1) ** 2 + (py * 2 - 1) ** 2) <= 1) !== !!Sm.results[k]);
      ctx.save(); ctx.globalAlpha = A * 0.85; ctx.fillStyle = Sm.results[k] ? COL.gold : COL.dim; ctx.fillRect(x0 + px * S - 2, y0 + py * S - 2, 4, 4); ctx.restore();
    }
  } else {
    const aw = gx1 - gx0, ah = box.y1 - box.y0 - 70, cols = Math.max(5, Math.round(Math.sqrt((N * aw) / ah))), rows = Math.ceil(N / cols);
    const cs = Math.min(aw / cols, ah / rows), x0 = gx0 + (aw - cols * cs) / 2, y0 = box.y0 + 50 + (ah - rows * cs) / 2;
    ctx.save();
    ctx.globalAlpha = A * 0.35; ctx.strokeStyle = COL.dim; ctx.lineWidth = 1;
    for (let k = m; k < N; k++) ctx.strokeRect(x0 + (k % cols) * cs + 2, y0 + Math.floor(k / cols) * cs + 2, cs - 4, cs - 4);
    for (let k = 0; k < m; k++) { ctx.globalAlpha = A * (Sm.results[k] ? 0.95 : 0.4); ctx.fillStyle = Sm.results[k] ? COL.gold : COL.dim; ctx.fillRect(x0 + (k % cols) * cs + 2, y0 + Math.floor(k / cols) * cs + 2, cs - 4, cs - 4); }
    ctx.restore();
  }
  // 计数面板
  const px = box.x1 - panelW, py = (box.y0 + box.y1) / 2 - 220 + 25, rate = m ? (Sm.kind === 'pi' ? (4 * hits) / m : hits / m) : 0;
  panel(px, py, panelW, 440, A);
  txt(`已经模拟 ${m} ${Sm.unit}`, px + 40, py + 72, { size: 38, color: COL.ink, a: A, role: 'label', bg: PANEL_BG });
  txt(`${Sm.hitLabel} ${hits} ${Sm.unit}`, px + 40, py + 134, { size: 38, color: COL.gold, a: A, role: 'label', bg: PANEL_BG });
  txt(Sm.kind === 'pi' ? '4 × 比例 ≈' : '比例', px + 40, py + 206, { size: 32, color: COL.dim, a: A, role: 'label', bg: PANEL_BG });
  txt(m ? (Sm.kind === 'pi' ? rate.toFixed(3) : vizFmt(rate, '%1')) : '—', px + 40, py + 318, { size: 110, fam: FONT.didot, color: COL.gold, a: A, role: 'label', bg: PANEL_BG });
  if (Sm.theory !== null && Sm.theory !== undefined) txt(`理论值 ${Sm.kind === 'pi' ? Sm.theory.toFixed(3) : vizFmt(Sm.theory, '%1')}`, px + 40, py + 396, { size: 34, color: COL.dim, a: A * sm(ramp(t, Sm.t1, Sm.t1 + 0.6)), role: 'label', bg: PANEL_BG });
  if (Sm.label) txt(Sm.label, (gx0 + gx1) / 2, box.y0 + 24, { size: 32, color: COL.dim, align: 'center', a: A, role: 'label' });
}

/* ───────── 柱状对比：横着长出来，数写在柱头 ───────── */
function vizBars(Br, t, A, box) {
  const n = Br.items.length, rh = Math.min(210, (box.y1 - box.y0) / n), y0 = (box.y0 + box.y1) / 2 - (n * rh) / 2;
  const lf = { size: 44, fam: FONT.sans, wt: 500 }, labW = Math.max(...Br.items.map(it => advance(it.label, lf))) + 50;
  const totalW = Math.min(box.x1 - box.x0, labW + 1100), x0 = (box.x0 + box.x1) / 2 - totalW / 2 + labW, x1 = x0 + totalW - labW - 230;
  Br.items.forEach((it, k) => {
    const a = A * sm(ramp(t, it.t - 0.2, it.t + 0.3)), u = eo(ramp(t, it.t, it.t + 1.0)), y = y0 + k * rh + rh / 2;
    if (a <= 0.003) return;
    vizMark({ x0, x1, y0: y - 40, y1: y + 40 }, a);
    const col = it.color || (it.hl ? COL.gold : COL.dim), len = (x1 - x0) * clamp(it.v / (Br.max || 1)) * u, h = Math.min(84, rh * 0.45);
    txt(it.label, x0 - 30, y + 16, { ...lf, color: COL.ink, align: 'right', a, role: 'label' });
    ctx.save(); ctx.globalAlpha = a * 0.16; ctx.fillStyle = COL.dim; roundRect(x0, y - h / 2, x1 - x0, h, 8); ctx.fill(); ctx.restore();   // 满格的底槽
    ctx.save(); ctx.globalAlpha = a * (it.hl ? 1 : 0.8); ctx.fillStyle = col;
    if (it.hl && !LIGHT_THEME) { ctx.shadowColor = col; ctx.shadowBlur = 18; }
    roundRect(x0, y - h / 2, Math.max(3, len), h, 8); ctx.fill(); ctx.restore();
    txt(it.text, x0 + Math.max(len, 0) + 26, y + 26, { size: 76, fam: FONT.didot, color: it.hl ? COL.gold : COL.ink, a: a * sm(ramp(t, it.t + 0.5, it.t + 1.0)), role: 'label' });
  });
  // 查来的数据：来源标在图的右下角
  if (Br.source) txt(`数据：${Br.source}`, x1 + 200, y0 + n * rh + 10, { size: 28, color: COL.dim, align: 'right', a: A * sm(ramp(t, Br.items[0].t, Br.items[0].t + 0.6)), role: 'label' });
}

/* ───────── 猜题：问题 + 2–4 个选项，揭晓时对的那个亮起来 ───────── */
function vizGuess(G, t, A, box) {
  A *= G.until ? 1 - sm(ramp(t, G.until - 0.5, G.until)) : 1;
  const a0 = A * sm(ramp(t, G.t - 0.2, G.t + 0.4)), cx = (box.x0 + box.x1) / 2;
  if (a0 <= 0.003) return;
  vizMark(box, a0);
  const n = G.options.length, w = Math.min(400, (box.x1 - box.x0 - (n - 1) * 50) / n), h = 170, gap = 50, x0 = cx - (n * w + (n - 1) * gap) / 2;
  const blockH = (G.q ? 110 : 0) + h, top = (box.y0 + box.y1) / 2 - blockH / 2, y = top + (G.q ? 110 : 0);
  if (G.q) txt(G.q, cx, top + 56, { size: 60, fam: FONT.serif, wt: 700, color: COL.ink, align: 'center', a: a0, role: 'label' });
  const rv = G.reveal ? sm(ramp(t, G.reveal, G.reveal + 0.6)) : 0;
  G.options.forEach((o, k) => {
    const a = A * sm(ramp(t, G.t + k * 0.25, G.t + k * 0.25 + 0.5)), right = k + 1 === G.answer;
    if (a <= 0.003) return;
    const aa = a * (right ? 1 : 1 - 0.6 * rv), x = x0 + k * (w + gap);
    panel(x, y, w, h, aa);
    if (right && rv > 0) { ctx.save(); ctx.globalAlpha = aa * rv; ctx.strokeStyle = COL.gold; ctx.lineWidth = 4; if (!LIGHT_THEME) { ctx.shadowColor = COL.gold; ctx.shadowBlur = 18; } roundRect(x, y, w, h, 12); ctx.stroke(); ctx.restore(); }
    const f = { size: 64, fam: FONT.sans, wt: 700 }, tw = advance(o, f), size = tw > w - 48 ? Math.max(36, Math.floor((64 * (w - 48)) / tw)) : 64;   // 字多时缩小字号放进框里（原来固定 64 号，6 个字就满，10-22 Sc1B3 的 7 字选项溢出框外）
    txt(o, x + w / 2, y + h / 2 + size * 0.375, { ...f, size, color: right && rv > 0.5 ? COL.gold : COL.ink, align: 'center', a: aa, role: 'label', bg: PANEL_BG });
  });
}

/* ───────── 一群人：n 个小人排成几排（钩子里“一个班 50 个人”），在 t 起的一秒多里依次出现；返回占到的底边 y ───────── */
function vizCrowd(Cr, t, A, box) {
  A *= Cr.until ? 1 - sm(ramp(t, Cr.until - 0.5, Cr.until)) : 1;
  vizMark(box, A * sm(ramp(t, Cr.t, Cr.t + 0.5)));
  const n = Cr.n, perRow = n <= 30 ? n : Math.ceil(n / Math.ceil(n / 25)), rows = Math.ceil(n / perRow), s = Math.min(58, (box.x1 - box.x0) / (perRow + 1));
  const yMid = (box.y0 + box.y1) / 2 - (rows * s * 1.25) / 2 + s * 0.5, yTop = box.y0 + s * 0.6;
  const y0 = Cr.moveAt ? lerp(yMid, yTop, eio(ramp(t, Cr.moveAt - 0.4, Cr.moveAt + 0.4))) : Cr.top ? yTop : yMid, x0 = (box.x0 + box.x1) / 2 - ((perRow - 1) * s) / 2;   // 先在中间，猜题出来时让到上方
  for (let k = 0; k < n; k++) {
    const a = A * sm(ramp(t, Cr.t + (k / n) * 1.2, Cr.t + (k / n) * 1.2 + 0.3));
    vizPerson(x0 + (k % perRow) * s, y0 + Math.floor(k / perRow) * s * 1.25, s * 0.8, COL.ink, a * (Cr.dim ? lerp(1, 0.45, sm(ramp(t, Cr.dim, Cr.dim + 0.6))) : 1), true);
  }
  return y0 + (rows - 1) * s * 1.25 + s * 0.6;
}

/* ───────── 参照物线稿：人、楼、高塔、山、飞机、空间站、月球（左下角为基准，高约 h） ───────── */
function vizIcon(kind, x, y, h, a) { // (x, y) 是图标底边中点
  if (a <= 0.003) return;
  ctx.save(); goldStroke(a, Math.max(2, h * 0.03)); ctx.beginPath();
  const k = h / 110;
  const P = (dx, dy) => [x + dx * k, y - dy * k];
  const poly = pts => pts.forEach(([dx, dy], i) => { const [px, py] = P(dx, dy); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); });
  switch (kind) {
    case 'person': { const [hx, hy] = P(0, 98); ctx.moveTo(hx + 11 * k, hy); ctx.arc(hx, hy, 11 * k, 0, Math.PI * 2); poly([[0, 86], [0, 40]]); poly([[-22, 64], [0, 76], [22, 64]]); poly([[0, 40], [-14, 0]]); poly([[0, 40], [14, 0]]); break; }
    case 'building': { const [bx, by] = P(-30, 112); ctx.rect(bx, by, 60 * k, 112 * k); for (let r = 0; r < 6; r++) for (let c = 0; c < 3; c++) { const [wx, wy] = P(-22 + c * 16, 102 - r * 16); ctx.rect(wx, wy, 8 * k, 9 * k); } break; }
    case 'tower': poly([[0, 120], [-6, 90], [-12, 90], [-18, 50], [-26, 50], [-40, 0], [-20, 0], [0, 30], [20, 0], [40, 0], [26, 50], [18, 50], [12, 90], [6, 90], [0, 120]]); poly([[-22, 50], [22, 50]]); break;
    case 'mountain': poly([[-92, 0], [-36, 56], [-20, 44], [0, 96], [46, 38], [60, 48], [96, 0]]); poly([[-14, 74], [-4, 66], [6, 74], [16, 68]]); break;
    case 'plane': poly([[-60, 40], [60, 40]]); poly([[-10, 40], [-30, 10], [-20, 10], [10, 40]]); poly([[-10, 40], [-30, 70], [-20, 70], [10, 40]]); poly([[-56, 40], [-62, 56], [-52, 56], [-44, 40]]); break;
    case 'iss': poly([[-72, 30], [72, 30]]); for (const dx of [-72, -52, 52, 72]) { const [rx, ry] = P(dx - 8, 52); ctx.rect(rx, ry, 16 * k, 44 * k); } { const [rx, ry] = P(-14, 38); ctx.rect(rx, ry, 28 * k, 16 * k); } break;
    case 'moon': { const [cx, cy] = P(0, 48), r = 46 * k; ctx.moveTo(cx + r, cy); ctx.arc(cx, cy, r, 0, Math.PI * 2); for (const [dx, dy, rr] of [[-16, 60, 9], [14, 36, 12], [8, 70, 6], [-20, 30, 5]]) { const [qx, qy] = P(dx, dy); ctx.moveTo(qx + rr * k, qy); ctx.arc(qx, qy, rr * k, 0, Math.PI * 2); } break; }
    default: { const [dx, dy] = P(0, 20); ctx.moveTo(dx + 10 * k, dy); ctx.arc(dx, dy, 10 * k, 0, Math.PI * 2); }
  }
  ctx.stroke(); ctx.restore();
}
// 长度（米）写成人能读的：毫米、厘米、米、千米、万千米
function vizLen(m) {
  const r = v => String(Number(v.toPrecision(3)));
  if (m < 0.01) return `${r(m * 1000)} 毫米`;
  if (m < 1) return `${r(m * 100)} 厘米`;
  if (m < 1000) return `${r(m)} 米`;
  const km = m / 1000;
  if (km < 1e4) return `${r(km)} 千米`;
  if (km < 1e8) return `${r(km / 1e4)} 万千米`;
  return `${r(km / 1e8)} 亿千米`;
}

/* ───────── 对数阶梯：一个量一步步长大（对折、翻倍），在对数刻度上往上爬，越过参照物时点亮 ───────── */
function vizLadder(Ld, t, A, box) {
  const u = Ld.ease === 'in' ? Math.pow(ramp(t, Ld.t0, Ld.t1), 1.6) : ramp(t, Ld.t0, Ld.t1);
  const nC = Ld.keys ? keyed(Ld.keys, t, x => x) : lerp(Ld.from, Ld.to, u);   // 写了 at：按“第几步在第几句”的关键帧走，计数和字幕对得上
  const lg = n => { const i = clamp(Math.floor(n - Ld.from), 0, Ld.vals.length - 2), f = n - Ld.from - i; return lerp(Math.log10(Ld.vals[i][1]), Math.log10(Ld.vals[i + 1][1]), clamp(f)); };
  vizMark(box, A);
  const lo0 = Math.floor(Math.min(lg(Ld.from), ...Ld.refs.map(r => Math.log10(r.v))));
  const PXD = Ld.pxPerDecade || 70, top = box.y0 + 70, bot = box.y1 - 10, vis = (bot - top) / PXD;
  const cur = lg(nC), camLo = Math.max(lo0, cur - vis * 0.72);           // 镜头跟着往上走：当前高度留在画面上部
  const Y = l => bot - (l - camLo) * PXD, fade = y => clamp((y - top + 10) / 50) * clamp((bot + 10 - y) / 30);
  const ax = box.x0 + Math.max(170, (box.x1 - box.x0) * 0.17), sx = ax + 90;
  // 刻度：每格 ×10
  txt('对数刻度 · 每格 ×10', ax, box.y0 + 30, { size: 28, color: COL.dim, align: 'center', a: A, role: 'label' });
  line(ax, top - 20, ax, bot, COL.gold, A * 0.45, 2);
  for (let k = Math.ceil(camLo); k <= camLo + vis + 0.01; k++) {
    const y = Y(k), fa = A * fade(y);
    if (fa <= 0.01) continue;
    line(ax - 12, y, ax + 12, y, COL.gold, fa, 2);
    txt(Ld.unit === 'm' ? vizLen(10 ** k) : `10^${k}${Ld.unit ? ' ' + Ld.unit : ''}`, ax - 24, y + 10, { size: 28, color: COL.dim, align: 'right', a: fa, role: fa < 0.95 * A ? 'decor' : 'label' });   // 滚到边上渐隐时不算质检
  }
  // 纸堆（量）：从底下长上来
  const yTop = Y(cur), yBase = Math.min(bot, Y(lg(Ld.from)));
  ctx.save(); ctx.globalAlpha = A; const g = ctx.createLinearGradient(0, yTop, 0, yBase);
  g.addColorStop(0, COL.goldHi); g.addColorStop(1, rgba(COL.goldDeep, 0.5)); ctx.fillStyle = g;
  if (!LIGHT_THEME) { ctx.shadowColor = rgba(COL.gold, 0.5); ctx.shadowBlur = 18; }
  ctx.fillRect(sx - 22, Math.max(top - 20, yTop), 44, Math.max(3, yBase - Math.max(top - 20, yTop))); ctx.restore();
  if (yTop > top - 20) glow(sx, yTop, 140, A * 0.7);
  // 参照物：在自己的高度上，量越过时点亮；高度挨得太近（标签会叠）的错开到右边一列
  if (!Ld._cols) {
    const last = [];
    Ld._cols = new Map();
    for (const r of [...Ld.refs].sort((p, q) => p.v - q.v)) {
      const l = Math.log10(r.v);
      let c = 0;
      while (last[c] !== undefined && (l - last[c]) * PXD < 76) c++;
      last[c] = l; Ld._cols.set(r, c);
    }
  }
  for (const r of Ld.refs) {
    const l = Math.log10(r.v), y = Y(l), fa = A * fade(y);
    if (fa <= 0.01) continue;
    const reached = cur >= l - 1e-9, lit = fa * (reached ? 1 : 0.4), ix = sx + 240 + Ld._cols.get(r) * 350;
    if (reached) { const since = (cur - l) / Math.max(1e-6, (lg(Ld.to) - lg(Ld.from)) / Math.max(0.1, Ld.t1 - Ld.t0)); if (since < 1.2) dashLine(sx + 30, y, ix - 110, y, fa * (1 - since / 1.2), [6, 8]); }
    vizIcon(r.icon || 'dot', ix, y + 10, 70, lit);
    txt(r.label, ix + 110, y + 4, { size: 34, color: reached ? COL.ink : COL.dim, a: lit, role: 'label' });
    txt(r.text || (Ld.unit === 'm' ? vizLen(r.v) : vizFmt(r.v, Ld.fmt)), ix + 110, y + 44, { size: 28, color: COL.dim, a: lit, role: 'label' });
  }
  // 计数：第几步、现在多大
  const n = Math.floor(nC + 1e-9), v = Ld.vals[clamp(n - Ld.from, 0, Ld.vals.length - 1)][1], px = box.x1 - 420, py = box.y0 + 40;
  panel(px, py, 420, 200, A);
  txt((Ld.step || '第 {n} 步').replace('{n}', n), px + 36, py + 80, { size: 56, fam: FONT.serif, wt: 700, color: COL.gold, a: A, role: 'label', bg: PANEL_BG });
  txt(Ld.unit === 'm' ? vizLen(v) : `${vizFmt(v, Ld.fmt)}${Ld.unit ? ' ' + Ld.unit : ''}`, px + 36, py + 154, { size: 44, fam: FONT.sans, wt: 600, color: COL.ink, a: A, role: 'label', bg: PANEL_BG });
}

/* ───────── 大字：画面中间一句话 ───────── */
function vizBig(Bg, t, A, box) {
  const a = A * sm(ramp(t, Bg.t, Bg.t + 0.6)) * (Bg.until ? 1 - sm(ramp(t, Bg.until - 0.5, Bg.until)) : 1), cx = (box.x0 + box.x1) / 2, cy = (box.y0 + box.y1) / 2;
  if (a <= 0.003) return;
  txt(Bg.text, cx, cy + 20, { size: [...Bg.text].length > 10 ? 72 : 88, fam: FONT.serif, wt: 700, color: Bg.color || COL.ink, grad: !Bg.color && !LIGHT_THEME, glow: LIGHT_THEME ? 0 : 14, align: 'center', a, scale: lerp(1.05, 1, eo(ramp(t, Bg.t, Bg.t + 0.8))), role: 'label' });
  if (Bg.sub) txt(Bg.sub, cx, cy + 100, { size: 36, color: COL.dim, align: 'center', a: a * sm(ramp(t, Bg.t + 0.6, Bg.t + 1.2)), role: 'label' });
}
