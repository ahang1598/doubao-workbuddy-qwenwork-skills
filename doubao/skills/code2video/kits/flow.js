// 积木：流程（普通脚本，挂在 window.KIT.flow）。节点、连线、步骤链、循环图、树状图、判断分支。只由时间决定，画法跟风格卡走。
//   node(ctx, x, y, w, h, text, o)   节点（(x, y) 是中心）：o { shape 'round'/'rect'/'pill'/'diamond'/'circle'/'hex', color, appear 0–1（弹出）, active（高亮）, size, icon（图标名，要 icons 积木）, sub（下一行小字） }
//                                    返回 { x, y, w, h }，给 link 用
//   link(ctx, a, b, o)               两个节点之间的箭头（自动接在边上）：o { color, curve（弯曲，-1–1）, label, dash, grow 0–1, flow（沿线流动的点，速度）, t }
//   chain(ctx, u, items, o)          一串步骤：items 文字数组或 { text, sub, icon }；o { dir 'h'/'v', x, y（中心）, gap, w, h, t0, step（每步隔几秒）, shape, size }；
//                                    依次弹出、箭头接上，当前步高亮；返回各节点
//   cycle(ctx, cx, cy, r, u, items, o)  循环图（水循环、细胞周期、四季）：o { t0, step, w, h, shape, spin（当前步高亮转动的速度） }
//   tree(ctx, root, x, y, u, o)      树状图（分类、知识结构）：root { text, children: [...] }；o { dx, dy, w, h, t0, step（每层隔几秒）, size }
//   branch(ctx, x, y, q, yes, no, u, o)  判断分支：菱形问题、“是/否”两条路；o { t0, w, h, dx, dy }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 3, stroke: o.stroke, alpha: o.alpha });
  function outline(g, shape, x, y, w, h) {
    if (shape === 'diamond') { g.moveTo(x, y - h / 2); g.lineTo(x + w / 2, y); g.lineTo(x, y + h / 2); g.lineTo(x - w / 2, y); g.closePath(); }
    else if (shape === 'circle') g.ellipse(x, y, w / 2, h / 2, 0, 0, Math.PI * 2);
    else if (shape === 'hex') { const k = h * 0.35; g.moveTo(x - w / 2 + k, y - h / 2); g.lineTo(x + w / 2 - k, y - h / 2); g.lineTo(x + w / 2, y); g.lineTo(x + w / 2 - k, y + h / 2); g.lineTo(x - w / 2 + k, y + h / 2); g.lineTo(x - w / 2, y); g.closePath(); }
    else K.shots.rr(g, x - w / 2, y - h / 2, w, h, shape === 'rect' ? 6 : shape === 'pill' ? h / 2 : 18);
  }
  function node(ctx, x, y, w = 260, h = 110, text = '', o = {}) {
    const c = C(), k = clamp(o.appear ?? 1), shape = o.shape || 'round'; if (k <= 0) return { x, y, w, h };
    const s = back(clamp(k * 1.25)), colr = o.color || (o.active ? c.gold : c.c1 || c.gold), fill = o.active ? mix(colr, c.chip || c.bg, 0.72) : (c.chip || c.bg);
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.translate(-x, -y); ctx.globalAlpha *= clamp(k * 1.6);
    if (o.active && (ST() === 'line' || ST() === 'glow')) { ctx.shadowColor = colr; ctx.shadowBlur = 24; }
    P(ctx, g => outline(g, shape, x, y, w, h), fill, { lw: o.active ? 4 : 3, stroke: colr });
    let ty = y; if (o.icon && K.icons) { K.icons.icon(ctx, o.icon, x, y - h * 0.18, h * 0.42, { t: o.t }); ty = y + h * 0.24; }
    const size = o.size || Math.min(34, h * 0.32);
    if (text) K.shots.block(ctx, text, x, o.sub ? ty - size * 0.45 : ty, { max: Math.max(4, Math.floor((w * (shape === 'diamond' ? 0.62 : 0.86)) / size)), size, weight: 700, color: c.ink, hl: c.gold, font: c.bf });
    if (o.sub) K.shots.block(ctx, o.sub, x, ty + size * 0.75, { max: Math.max(4, Math.floor(w * 0.9 / (size * 0.7))), size: size * 0.68, weight: 500, color: c.dim, font: c.bf });
    ctx.restore();
    return { x, y, w, h, shape };
  }
  // 线和节点边框的交点（矩形近似，菱形、圆形按包围盒）
  function edge(n, tx, ty) { const dx = tx - n.x, dy = ty - n.y; if (!dx && !dy) return [n.x, n.y]; const sx = (n.w / 2 + 6) / Math.abs(dx || 1e-6), sy = (n.h / 2 + 6) / Math.abs(dy || 1e-6), s = Math.min(sx, sy); return [n.x + dx * s, n.y + dy * s]; }
  function link(ctx, a, b, o = {}) {
    const c = C(), g = clamp(o.grow ?? 1); if (g <= 0) return;
    const [x0, y0] = edge(a, b.x, b.y), [x1, y1] = edge(b, a.x, a.y), cv = o.curve || 0, mx = (x0 + x1) / 2 - (y1 - y0) * cv * 0.5, my = (y0 + y1) / 2 + (x1 - x0) * cv * 0.5;
    const pt = s => [(1 - s) * (1 - s) * x0 + 2 * (1 - s) * s * mx + s * s * x1, (1 - s) * (1 - s) * y0 + 2 * (1 - s) * s * my + s * s * y1];
    const colr = o.color || rgba(c.ink, 0.75);
    ctx.save(); ctx.strokeStyle = colr; ctx.fillStyle = colr; ctx.lineWidth = o.width || 4; ctx.lineCap = 'round'; if (o.dash) ctx.setLineDash(o.dash); if (ST() === 'line' || ST() === 'glow') { ctx.shadowColor = colr; ctx.shadowBlur = 10; }
    ctx.beginPath(); for (let i = 0; i <= 30; i++) { const s = i / 30 * g * 0.97, [px, py] = pt(s); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); ctx.setLineDash([]);
    if (g > 0.95) { const [ex, ey] = pt(1), [bx, by] = pt(0.94), a2 = Math.atan2(ey - by, ex - bx), hd = 18; ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex - Math.cos(a2 - 0.45) * hd, ey - Math.sin(a2 - 0.45) * hd); ctx.lineTo(ex - Math.cos(a2 + 0.45) * hd, ey - Math.sin(a2 + 0.45) * hd); ctx.closePath(); ctx.fill(); }
    if (o.flow && g >= 1) { for (let i = 0; i < 3; i++) { const s = (((o.t || 0) * o.flow * 0.4 + i / 3) % 1), [px, py] = pt(s); ctx.beginPath(); ctx.arc(px, py, 6, 0, Math.PI * 2); ctx.fillStyle = c.gold; ctx.fill(); } }
    ctx.restore();
    if (o.label && g > 0.6) { const [lx, ly] = pt(0.5); ctx.save(); ctx.font = `700 24px ${c.bf || F.FONT}`; const w = ctx.measureText(o.label).width + 20; ctx.restore(); P(ctx, gg => K.shots.rr(gg, lx - w / 2, ly - 18, w, 36, 18), c.chip || c.bg, { lw: 2, stroke: colr }); ctx.save(); ctx.font = `700 24px ${c.bf || F.FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = c.ink; ctx.fillText(o.label, lx, ly); ctx.restore(); }
  }
  const itemOf = it => (typeof it === 'string' ? { text: it } : it);
  function chain(ctx, u, items, o = {}) {
    const W = F.W, H = F.H, n = items.length, dir = o.dir || (n <= 5 ? 'h' : 'v'), w = o.w || (dir === 'h' ? Math.min(300, (W - 260) / n - (o.gap ?? 80)) : 560), h = o.h || (dir === 'h' ? 150 : Math.min(110, (H - 340) / n - 30)), gap = o.gap ?? (dir === 'h' ? 80 : 34);
    const cx = o.x ?? W / 2, cy = o.y ?? H * 0.48, tot = dir === 'h' ? n * w + (n - 1) * gap : n * h + (n - 1) * gap, t0 = o.t0 ?? 0.4, step = o.step ?? 1.2;
    let cur = -1; items.forEach((it, i) => { const ti = itemOf(it).at ?? (t0 + i * step); if (u >= ti) cur = i; });
    const nodes = items.map((it, i) => { const d = itemOf(it), ti = d.at ?? (t0 + i * step), x = dir === 'h' ? cx - tot / 2 + w / 2 + i * (w + gap) : cx, y = dir === 'h' ? cy : cy - tot / 2 + h / 2 + i * (h + gap); return { d, ti, x, y }; });
    nodes.forEach((nd, i) => { if (i) link(ctx, { x: nodes[i - 1].x, y: nodes[i - 1].y, w, h }, { x: nd.x, y: nd.y, w, h }, { grow: sm(ramp(u, nd.ti - 0.35, nd.ti + 0.1)), flow: o.flow, t: u }); });
    return nodes.map((nd, i) => node(ctx, nd.x, nd.y, w, h, nd.d.text, { appear: ramp(u, nd.ti, nd.ti + 0.45), active: i === cur, icon: nd.d.icon, sub: nd.d.sub, shape: o.shape, size: o.size, t: u }));
  }
  function cycle(ctx, cx, cy, r, u, items, o = {}) {
    const n = items.length, w = o.w || 230, h = o.h || 100, t0 = o.t0 ?? 0.3, step = o.step ?? 1;
    const pos = items.map((it, i) => { const a = -Math.PI / 2 + i / n * Math.PI * 2; return { x: cx + Math.cos(a) * r, y: cy + Math.sin(a) * r }; });
    const all = t0 + n * step, cur = u < all ? Math.floor((u - t0) / step) : Math.floor(((u - all) * (o.spin ?? 0.5)) % n);
    pos.forEach((p, i) => { const q = pos[(i + 1) % n], ti = t0 + (i + 1) * step - 0.3; link(ctx, { ...p, w, h }, { ...q, w, h }, { curve: -0.35, grow: sm(ramp(u, ti, ti + 0.4)), flow: o.flow, t: u }); });
    return items.map((it, i) => { const d = itemOf(it), ti = t0 + i * step; return node(ctx, pos[i].x, pos[i].y, w, h, d.text, { appear: ramp(u, ti, ti + 0.45), active: i === cur, icon: d.icon, sub: d.sub, shape: o.shape || 'pill', size: o.size, t: u }); });
  }
  function tree(ctx, root, x, y, u, o = {}) {
    const dx = o.dx || 300, dy = o.dy || 190, w = o.w || 240, h = o.h || 90, t0 = o.t0 ?? 0.3, step = o.step ?? 0.9;
    const leaves = n => (n.children && n.children.length ? n.children.reduce((a, ch) => a + leaves(ch), 0) : 1);
    const place = (n, x0, depth) => { const L = leaves(n), cxn = x0 + (L * dx) / 2; n.__x = cxn; n.__y = y + depth * dy; n.__d = depth; let acc = x0; for (const ch of n.children || []) { place(ch, acc, depth + 1); acc += leaves(ch) * dx; } };
    place(root, x - leaves(root) * dx / 2, 0);
    const walk = (n, f) => { f(n); for (const ch of n.children || []) walk(ch, f); };
    walk(root, n => { for (const ch of n.children || []) link(ctx, { x: n.__x, y: n.__y, w, h }, { x: ch.__x, y: ch.__y, w, h }, { grow: sm(ramp(u, t0 + ch.__d * step - 0.3, t0 + ch.__d * step + 0.1)) }); });
    walk(root, n => node(ctx, n.__x, n.__y, w, h, n.text, { appear: ramp(u, t0 + n.__d * step, t0 + n.__d * step + 0.45), active: n.__d === 0, icon: n.icon, shape: n.__d === 0 ? 'pill' : o.shape, size: o.size }));
  }
  function branch(ctx, x, y, q, yes, no, u, o = {}) {
    const t0 = o.t0 ?? 0.3, w = o.w || 300, h = o.h || 170, dx = o.dx || 360, dy = o.dy || 230;
    const d = node(ctx, x, y, w, h, q, { shape: 'diamond', appear: ramp(u, t0, t0 + 0.5), active: true });
    const a = { x: x - dx, y: y + dy, w: 260, h: 100 }, b = { x: x + dx, y: y + dy, w: 260, h: 100 };
    link(ctx, d, a, { label: o.yesLabel || '是', grow: sm(ramp(u, t0 + 0.7, t0 + 1.1)) }); link(ctx, d, b, { label: o.noLabel || '否', grow: sm(ramp(u, t0 + 0.7, t0 + 1.1)) });
    node(ctx, a.x, a.y, a.w, a.h, yes, { appear: ramp(u, t0 + 1.1, t0 + 1.5) }); node(ctx, b.x, b.y, b.w, b.h, no, { appear: ramp(u, t0 + 1.1, t0 + 1.5) });
  }
  K.flow = { node, link, chain, cycle, tree, branch, outline };
})();
