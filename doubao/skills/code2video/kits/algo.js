// 积木：算法（普通脚本，挂在 window.KIT.algo）。数组格子（下标、指针、交换动画）、排序柱、二分查找、栈和队列、链表、
// 二叉树（按数组排）、图（结点和边、访问顺序）、网格（迷宫、动态规划表）、约瑟夫环。讲信息科技、算法、数据结构。只由时间决定。
//   array(ctx, x, y, vals, o)        一排格子（(x, y) 第一个格子左上角）：o { size, hl [下标…]（高亮）, ptrs { i: 2, j: 5 }（指针名 → 下标）, swap [a, b, k 0–1]（交换动画）, done [下标…]（排好的变灰绿）, index（写下标） }
//   sortBars(ctx, x, y, w, h, vals, o)  排序柱（(x, y) 左下角）：o 同 array（hl、swap、done）
//   bsearch(ctx, x, y, vals, lo, hi, o)  二分查找：画出 lo、hi、mid 三个指针，范围外的格子变暗；o { size, found }
//   stack(ctx, x, y, items, o)       栈（从下往上叠）：o { push 0–1（最上面那个正在放进来）, label '栈' }
//   queue(ctx, x, y, items, o)       队列（从右进、左出）：o { k 0–1（队首正在出去） }
//   linked(ctx, x, y, vals, o)       链表：格子 + 指针箭头，最后指向 null；o { hl }
//   btree(ctx, x, y, vals, o)        二叉树（vals 按层序数组，null 是空）：o { dx, dy, hl [下标…], path [下标…]（高亮一条路径） }
//   graph(ctx, nodes, edges, o)      图：nodes [{ id, x, y }]，edges [[a, b]]；o { visit [id…]（访问顺序，按 u 逐个点亮）, u, t0, step, directed }
//   grid(ctx, x, y, rows, cols, o)   网格：o { s 格子大小, cells { 'r,c': '墙'/'起'/'终'/数字 }, path [[r, c], …]（按 u 画出来）, u, t0, step }
//   ring(ctx, cx, cy, r, n, o)       约瑟夫环：n 个人围一圈；o { out [被淘汰的编号…，按顺序], u, t0, step, cur（当前数到谁） }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col();
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2.5, stroke: o.stroke, alpha: o.alpha, style: o.style ?? (((F.look && F.look.style) === 'line') ? 'line' : 'flat') });
  const MONO = '"SF Mono","Menlo","Noto Sans Mono CJK SC","PingFang SC",monospace';
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 800} ${o.size || 30}px ${o.font || MONO}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(String(s), x, y); ctx.restore(); };
  const cellCol = (c, i, o) => (o.done || []).includes(i) ? mix(c.c3 || '#6DB36A', c.chip || '#FFFFFF', 0.45) : (o.hl || []).includes(i) ? mix(c.gold, c.chip || '#FFFFFF', 0.35) : (c.chip || '#FFFFFF');
  function arrowDown(ctx, x, y, label, colr) { ctx.save(); ctx.fillStyle = colr; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - 12, y - 20); ctx.lineTo(x + 12, y - 20); ctx.closePath(); ctx.fill(); ctx.restore(); txt(ctx, label, x, y - 40, { size: 26, color: colr }); }
  function array(ctx, x, y, vals, o = {}) {
    const c = C(), s = o.size || 96, sw = o.swap, xs = vals.map((_, i) => x + i * s);
    if (sw) { const [a, b, k] = sw, e = sm(clamp(k)); xs[a] = lerp(x + a * s, x + b * s, e); xs[b] = lerp(x + b * s, x + a * s, e); }
    vals.forEach((v, i) => { const lift = sw && (i === sw[0] || i === sw[1]) ? -Math.sin(clamp(sw[2]) * Math.PI) * s * 0.6 * (i === sw[0] ? 1 : -1) : 0;
      P(ctx, g => g.rect(xs[i] + 3, y + 3 + lift, s - 6, s - 6), cellCol(c, i, o), { stroke: rgba(c.ink, 0.6) }); txt(ctx, v, xs[i] + s / 2, y + s / 2 + lift, { size: s * 0.38 });
      if (o.index !== false) txt(ctx, i, x + i * s + s / 2, y + s + 26, { size: 22, weight: 600, color: c.dim }); });
    Object.entries(o.ptrs || {}).forEach(([name, i], k) => arrowDown(ctx, x + i * s + s / 2, y - 8 - (k % 2) * 46, name, [c.c1, c.c2, c.gold, c.c3][k % 4] || c.gold));
  }
  function sortBars(ctx, x, y, w, h, vals, o = {}) {
    const c = C(), n = vals.length, bw = w / n, max = Math.max(...vals), sw = o.swap, xs = vals.map((_, i) => x + i * bw);
    if (sw) { const [a, b, k] = sw, e = sm(clamp(k)); xs[a] = lerp(x + a * bw, x + b * bw, e); xs[b] = lerp(x + b * bw, x + a * bw, e); }
    vals.forEach((v, i) => { const bh = h * v / max, colr = (o.done || []).includes(i) ? (c.c3 || '#6DB36A') : (o.hl || []).includes(i) ? c.gold : (c.c1 || '#5B9BD5'); P(ctx, g => g.rect(xs[i] + bw * 0.12, y - bh, bw * 0.76, bh), colr, { stroke: null }); if (n <= 16) txt(ctx, v, xs[i] + bw / 2, y - bh - 22, { size: Math.min(26, bw * 0.4) }); });
  }
  function bsearch(ctx, x, y, vals, lo, hi, o = {}) {
    const c = C(), s = o.size || 90, mid = Math.floor((lo + hi) / 2);
    vals.forEach((v, i) => { const out = i < lo || i > hi; ctx.save(); ctx.globalAlpha *= out ? 0.3 : 1; P(ctx, g => g.rect(x + i * s + 3, y + 3, s - 6, s - 6), i === mid ? mix(c.gold, c.chip || '#FFFFFF', 0.3) : (c.chip || '#FFFFFF'), { stroke: rgba(c.ink, 0.6) }); ctx.restore(); txt(ctx, v, x + i * s + s / 2, y + s / 2, { size: s * 0.36, alpha: out ? 0.35 : 1 }); });
    arrowDown(ctx, x + lo * s + s / 2, y - 8, 'lo', c.c1 || '#5B9BD5'); arrowDown(ctx, x + hi * s + s / 2, y - 8, 'hi', c.c2 || '#E86F5A'); if (mid !== lo && mid !== hi) arrowDown(ctx, x + mid * s + s / 2, y - 8, 'mid', c.gold); else txt(ctx, 'mid', x + mid * s + s / 2, y + s + 30, { size: 24, color: c.gold });
    if (o.found != null) { ctx.save(); ctx.strokeStyle = c.c3 || '#6DB36A'; ctx.lineWidth = 6; ctx.strokeRect(x + o.found * s, y, s, s); ctx.restore(); }
  }
  function stack(ctx, x, y, items, o = {}) {
    const c = C(), w = 240, h = 70, k = clamp(o.push ?? 1);
    ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x - w / 2 - 10, y - (items.length + 1.5) * h); ctx.lineTo(x - w / 2 - 10, y + 6); ctx.lineTo(x + w / 2 + 10, y + 6); ctx.lineTo(x + w / 2 + 10, y - (items.length + 1.5) * h); ctx.stroke(); ctx.restore();
    items.forEach((v, i) => { const top = i === items.length - 1, dy = top ? (1 - sm(k)) * -260 : 0; ctx.save(); ctx.globalAlpha *= top ? clamp(k * 2) : 1; P(ctx, g => g.rect(x - w / 2, y - (i + 1) * h + dy, w, h - 4), top ? mix(c.gold, c.chip || '#FFFFFF', 0.4) : (c.chip || '#FFFFFF'), { stroke: rgba(c.ink, 0.6) }); ctx.restore(); txt(ctx, v, x, y - (i + 0.5) * h + dy - 2, { size: 30, alpha: top ? clamp(k * 2) : 1 }); });
    txt(ctx, o.label || '栈', x, y + 46, { size: 28, color: c.dim, font: c.bf });
  }
  function queue(ctx, x, y, items, o = {}) {
    const c = C(), w = 110, h = 90, k = clamp(o.k ?? 0);
    ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x - 20, y - 8); ctx.lineTo(x + items.length * w + 40, y - 8); ctx.moveTo(x - 20, y + h + 8); ctx.lineTo(x + items.length * w + 40, y + h + 8); ctx.stroke(); ctx.restore();
    items.forEach((v, i) => { const dx = i === 0 ? -k * 220 : -k * w; ctx.save(); ctx.globalAlpha *= i === 0 ? 1 - k : 1; P(ctx, g => g.rect(x + i * w + 4 + dx, y, w - 8, h), i === 0 ? mix(c.gold, c.chip || '#FFFFFF', 0.4) : (c.chip || '#FFFFFF'), { stroke: rgba(c.ink, 0.6) }); ctx.restore(); txt(ctx, v, x + i * w + w / 2 + dx, y + h / 2, { size: 30, alpha: i === 0 ? 1 - k : 1 }); });
    txt(ctx, '出 ←', x - 70, y + h / 2, { size: 26, color: c.dim, font: c.bf }); txt(ctx, '← 进', x + items.length * w + 100, y + h / 2, { size: 26, color: c.dim, font: c.bf });
  }
  function linked(ctx, x, y, vals, o = {}) {
    const c = C(), w = 130, h = 80, gap = 80;
    vals.forEach((v, i) => { const xx = x + i * (w + gap); P(ctx, g => g.rect(xx, y, w, h), (o.hl || []).includes(i) ? mix(c.gold, c.chip || '#FFFFFF', 0.4) : (c.chip || '#FFFFFF'), { stroke: rgba(c.ink, 0.6) }); ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.5); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(xx + w * 0.68, y); ctx.lineTo(xx + w * 0.68, y + h); ctx.stroke(); ctx.restore(); txt(ctx, v, xx + w * 0.34, y + h / 2, { size: 32 });
      const ax = xx + w * 0.84, ex = i < vals.length - 1 ? xx + w + gap : xx + w + gap * 0.9; ctx.save(); ctx.strokeStyle = c.ink; ctx.fillStyle = c.ink; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(ax, y + h / 2); ctx.lineTo(ex - 6, y + h / 2); ctx.stroke(); ctx.beginPath(); ctx.moveTo(ex, y + h / 2); ctx.lineTo(ex - 14, y + h / 2 - 8); ctx.lineTo(ex - 14, y + h / 2 + 8); ctx.closePath(); ctx.fill(); ctx.restore(); if (i === vals.length - 1) txt(ctx, 'null', ex + 40, y + h / 2, { size: 26, color: c.dim }); });
  }
  function btree(ctx, x, y, vals, o = {}) {
    const c = C(), dy = o.dy || 140, depth = Math.ceil(Math.log2(vals.length + 1)), dx0 = o.dx || 110 * Math.pow(2, depth - 2), pos = [];
    vals.forEach((v, i) => { if (v == null) return; const d = Math.floor(Math.log2(i + 1)), k = i - (Math.pow(2, d) - 1), n = Math.pow(2, d), span = dx0 * 2 * 2, px = x - span / 2 + (k + 0.5) * span / n, py = y + d * dy; pos[i] = [px, py]; });
    pos.forEach((p, i) => { if (!p || i === 0) return; const par = Math.floor((i - 1) / 2), pp = pos[par]; if (!pp) return; const on = (o.path || []).includes(i) && (o.path || []).includes(par); ctx.save(); ctx.strokeStyle = on ? c.gold : rgba(c.ink, 0.5); ctx.lineWidth = on ? 6 : 3; ctx.beginPath(); ctx.moveTo(pp[0], pp[1]); ctx.lineTo(p[0], p[1]); ctx.stroke(); ctx.restore(); });
    pos.forEach((p, i) => { if (!p) return; const on = (o.hl || []).includes(i) || (o.path || []).includes(i); P(ctx, g => g.arc(p[0], p[1], 40, 0, Math.PI * 2), on ? mix(c.gold, c.chip || '#FFFFFF', 0.3) : (c.chip || '#FFFFFF'), { stroke: on ? c.gold : rgba(c.ink, 0.6), lw: 3 }); txt(ctx, vals[i], p[0], p[1], { size: 30 }); });
  }
  function graph(ctx, nodes, edges, o = {}) {
    const c = C(), u = o.u ?? 99, t0 = o.t0 ?? 0.3, step = o.step ?? 0.8, visit = o.visit || [], vt = id => { const k = visit.indexOf(id); return k < 0 ? Infinity : t0 + k * step; }, at = id => nodes.find(n => n.id === id);
    for (const [a, b] of edges) { const A = at(a), B = at(b); if (!A || !B) continue; const on = u >= Math.max(vt(a), vt(b)); ctx.save(); ctx.strokeStyle = on ? c.gold : rgba(c.ink, 0.4); ctx.lineWidth = on ? 5 : 3; ctx.beginPath(); ctx.moveTo(A.x, A.y); ctx.lineTo(B.x, B.y); ctx.stroke(); if (o.directed) { const ang = Math.atan2(B.y - A.y, B.x - A.x), ex = B.x - Math.cos(ang) * 46, ey = B.y - Math.sin(ang) * 46; ctx.fillStyle = ctx.strokeStyle; ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex - Math.cos(ang - 0.4) * 18, ey - Math.sin(ang - 0.4) * 18); ctx.lineTo(ex - Math.cos(ang + 0.4) * 18, ey - Math.sin(ang + 0.4) * 18); ctx.closePath(); ctx.fill(); } ctx.restore(); }
    for (const n of nodes) { const k = u >= vt(n.id) ? back(clamp((u - vt(n.id)) / 0.4)) : 0, on = k > 0; P(ctx, g => g.arc(n.x, n.y, 42 * (1 + 0.15 * (on ? 1 - clamp((u - vt(n.id)) / 0.6) : 0)), 0, Math.PI * 2), on ? mix(c.gold, c.chip || '#FFFFFF', 0.3) : (c.chip || '#FFFFFF'), { stroke: on ? c.gold : rgba(c.ink, 0.6), lw: 3 }); txt(ctx, n.label ?? n.id, n.x, n.y, { size: 30 }); if (on && visit.length) txt(ctx, visit.indexOf(n.id) + 1, n.x + 40, n.y - 40, { size: 22, color: c.gold }); }
  }
  function grid(ctx, x, y, rows, cols, o = {}) {
    const c = C(), s = o.s || 70, cells = o.cells || {}, u = o.u ?? 99, path = o.path || [], t0 = o.t0 ?? 0.3, step = o.step ?? 0.25;
    for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) { const v = cells[`${r},${q}`], wall = v === '墙', pi = path.findIndex(([pr, pq]) => pr === r && pq === q), lit = pi >= 0 && u >= t0 + pi * step;
      P(ctx, g => g.rect(x + q * s + 2, y + r * s + 2, s - 4, s - 4), wall ? shade(c.ink, 1.1) : lit ? mix(c.gold, c.chip || '#FFFFFF', 0.4) : v === '起' ? mix(c.c1 || '#5B9BD5', '#FFFFFF', 0.4) : v === '终' ? mix(c.c2 || '#E86F5A', '#FFFFFF', 0.4) : (c.chip || '#FFFFFF'), { stroke: rgba(c.ink, 0.25), lw: 1.5 });
      if (v != null && !wall) txt(ctx, v, x + q * s + s / 2, y + r * s + s / 2, { size: s * 0.36, font: c.bf || MONO }); }
  }
  function ring(ctx, cx, cy, r, n, o = {}) {
    const c = C(), u = o.u ?? 99, t0 = o.t0 ?? 0.5, step = o.step ?? 0.8, out = o.out || [];
    for (let i = 1; i <= n; i++) { const a = -Math.PI / 2 + (i - 1) / n * Math.PI * 2, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r, k = out.indexOf(i), gone = k >= 0 && u >= t0 + k * step, hot = k >= 0 && u >= t0 + k * step - 0.4 && !gone, cur = o.cur === i;
      ctx.save(); ctx.globalAlpha *= gone ? 0.25 : 1; P(ctx, g => g.arc(x, y, 38, 0, Math.PI * 2), hot ? (c.c2 || '#E86F5A') : cur ? c.gold : (c.c1 || '#5B9BD5'), { lw: 3 }); ctx.restore(); txt(ctx, i, x, y, { size: 28, color: '#FFFFFF', alpha: gone ? 0.4 : 1 });
      if (gone) { ctx.save(); ctx.strokeStyle = c.c2 || '#E86F5A'; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(x - 24, y - 24); ctx.lineTo(x + 24, y + 24); ctx.moveTo(x + 24, y - 24); ctx.lineTo(x - 24, y + 24); ctx.stroke(); ctx.restore(); txt(ctx, `第${k + 1}个出列`, x, y + 62, { size: 20, font: c.bf, color: c.dim }); } }
  }
  K.algo = { array, sortBars, bsearch, stack, queue, linked, btree, graph, grid, ring };
})();
