// 几何作图：剧本里的 geo 幕（tools/story.mjs 编译好的 s.geo）。点、线段、射线、直线、多边形、圆和圆弧（像圆规一样画出来）、
// 角和直角记号、等长记号、参数曲线、文字；动点按 u（0→1）走，线段可以留下扫过的痕迹（trail）。
// 坐标是数学坐标（y 朝上），按 view 等比例放进舞台；画面只由 t 决定。写 custom.js 时也能直接调 vizGeo(G, t, A, box)。
'use strict';
function vizGeo(G, t, A, box) {
  const pad = 56, bw = box.x1 - box.x0 - 2 * pad, bh = box.y1 - box.y0 - 2 * pad - (G.note ? 34 : 0);
  const [vx0, vx1, vy0, vy1] = G.view, k = Math.min(bw / (vx1 - vx0), bh / (vy1 - vy0));
  const ox = (box.x0 + box.x1) / 2 - (k * (vx0 + vx1)) / 2, oy = box.y0 + pad + bh / 2 + (k * (vy0 + vy1)) / 2;
  const X = x => ox + k * x, Y = y => oy - k * y;
  const ease = { in: u => u * u, out: eo, linear: u => u }[G.ease] || eio;
  const uNow = G.move ? ease(ramp(t, G.move[0], G.move[1])) : 0;
  const at = (p, u) => { // 点在 u 时的坐标（定点不动）
    if (p.xy) return p.xy;
    const f = clamp(u) * (p.path.length - 1), i = Math.min(p.path.length - 2, Math.floor(f)), r = f - i;
    return [lerp(p.path[i][0], p.path[i + 1][0], r), lerp(p.path[i][1], p.path[i + 1][1], r)];
  };
  const S = (name, u = uNow) => { const [x, y] = at(G.pts[name], u); return [X(x), Y(y)]; };
  // 画面中心（自动摆标注时往外推）
  const names = Object.keys(G.pts), cen = names.length ? names.map(n => S(n)).reduce((m, [x, y]) => [m[0] + x / names.length, m[1] + y / names.length], [0, 0]) : [(box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2];
  const DIR = { above: [0, -1], below: [0, 1], left: [-1, 0], right: [1, 0], ne: [0.7, -0.7], nw: [-0.7, -0.7], se: [0.7, 0.7], sw: [-0.7, 0.7] };
  const away = (x, y) => { const dx = x - cen[0], dy = y - cen[1], d = Math.hypot(dx, dy); return d < 1 ? [0.7, -0.7] : [dx / d, dy / d]; };
  const vis = g => A * sm(ramp(t, g.t - 0.1, g.t + 0.3)) * (g.until ? 1 - sm(ramp(t, g.until - 0.5, g.until)) : 1);
  const prog = g => eio(ramp(t, g.t, g.t + g.dur));
  const colOf = g => g.color || (g.hl ? COL.gold : COL.ink);
  const pen = (a, col, w, dash) => { ctx.globalAlpha = a; ctx.strokeStyle = col; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.setLineDash(dash ? [14, 10] : []); };
  const head = (x, y, a) => glow(x, y, 46, a * 0.9);   // 画到哪儿，笔尖亮一下
  // 射线、直线伸到取景框边上
  const toEdge = (x0, y0, dx, dy) => {
    let best = 1e9;
    for (const [lim, v, p0] of [[box.x0, dx, x0], [box.x1, dx, x0], [box.y0, dy, y0], [box.y1, dy, y0]]) if (Math.abs(v) > 1e-9) { const s = (lim - p0) / v; if (s > 0) best = Math.min(best, s); }
    return [x0 + dx * best, y0 + dy * best];
  };
  const label = (s, x, y, a, o = {}) => { // 标注：数和单位用无衬线字，点名用公式字体（斜体字母）
    if (!s || a <= 0.01) return;
    if (o.tex) { const F = texLayout(s, o.size || 44); texDraw(F, x, y + (F.h - F.d) / 2, { a, align: 'center', color: o.color || COL.ink, bg: undefined }); return; }
    txt(s, x, y + (o.size || 32) * 0.35, { size: o.size || 32, fam: FONT.sans, wt: 600, color: o.color || COL.ink, align: 'center', a, role: 'label', halo: LIGHT_THEME ? COL.bg : 'rgba(6,10,24,0.9)', haloW: 8 });
  };
  const shown = new Map();   // 点 → 第一次出现的时刻（画点和点名）
  for (const g of G.shapes) for (const n of [...(g.p || []), ...(g.c ? [g.c] : []), ...(g.kind === 'point' && g.at ? [g.at] : [])]) if (!shown.has(n) || shown.get(n).t > g.t) shown.set(n, g);
  let any = 0;
  ctx.save();
  for (const g of G.shapes) {
    const a = vis(g), u = prog(g);
    if (a <= 0.003) continue;
    any = Math.max(any, a);
    const col = colOf(g), w = g.w || (g.hl ? 6 : 4);
    if (g.kind === 'seg' || g.kind === 'ray' || g.kind === 'through') {
      if (g.trail) { // 线段扫过的地方：把走过的位置都淡淡画上
        const n = Math.floor(uNow * 72);
        ctx.save(); pen(a * 0.16, col, Math.max(2, w - 1), false); ctx.beginPath();
        for (let j = 0; j <= n; j++) { const uj = j / 72, [x1, y1] = S(g.p[0], uj), [x2, y2] = S(g.p[1], uj); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); }
        ctx.stroke(); ctx.restore();
      }
      let [x1, y1] = S(g.p[0]), [x2, y2] = S(g.p[1]);
      if (g.kind !== 'seg') { const L = Math.hypot(x2 - x1, y2 - y1) || 1, dx = (x2 - x1) / L, dy = (y2 - y1) / L; [x2, y2] = toEdge(x1, y1, dx, dy); if (g.kind === 'through') [x1, y1] = toEdge(x1, y1, -dx, -dy); }
      ctx.save(); pen(a, col, w, g.dash); ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(lerp(x1, x2, u), lerp(y1, y2, u)); ctx.stroke(); ctx.restore();
      if (u > 0 && u < 1) head(lerp(x1, x2, u), lerp(y1, y2, u), a);
      if (g.label) {
        const [p1x, p1y] = S(g.p[0]), [p2x, p2y] = S(g.p[1]), mx = (p1x + p2x) / 2, my = (p1y + p2y) / 2, L = Math.hypot(p2x - p1x, p2y - p1y) || 1;
        let nx = -(p2y - p1y) / L, ny = (p2x - p1x) / L;   // 方向 A→B 的左手边
        const want = g.side === 'above' ? [0, -1] : g.side === 'below' ? [0, 1] : g.side === 'left' ? [nx, ny] : g.side === 'right' ? [-nx, -ny] : away(mx, my);
        if (nx * want[0] + ny * want[1] < 0) { nx = -nx; ny = -ny; }
        if (g.side === 'above' || g.side === 'below') { nx = want[0] * 0.2 + nx * 0.8; ny = want[1]; }
        label(g.label, mx + nx * 40, my + ny * 40, a * sm(ramp(t, g.t + g.dur * 0.7, g.t + g.dur + 0.3)), { color: g.color || (g.hl ? COL.gold : COL.ink) });
      }
    } else if (g.kind === 'poly') {
      const P = g.p.map(n => S(n)), n = P.length, ue = u * n;
      if (g.fill && u >= 1) { ctx.save(); ctx.globalAlpha = a * 0.2 * sm(ramp(t, g.t + g.dur, g.t + g.dur + 0.5)); ctx.fillStyle = g.fill === true ? col : g.fill; ctx.beginPath(); P.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); ctx.fill(); ctx.restore(); }
      ctx.save(); pen(a, col, w, g.dash); ctx.beginPath(); ctx.moveTo(P[0][0], P[0][1]);
      for (let i = 0; i < n && i < ue; i++) { const [x2, y2] = P[(i + 1) % n], f = Math.min(1, ue - i); ctx.lineTo(lerp(P[i][0], x2, f), lerp(P[i][1], y2, f)); }
      ctx.stroke(); ctx.restore();
      if (g.label) { const cx = P.reduce((m, p) => m + p[0], 0) / n, cy = P.reduce((m, p) => m + p[1], 0) / n; label(g.label, cx, cy, a * sm(ramp(t, g.t + g.dur, g.t + g.dur + 0.4)), { color: g.color || COL.ink }); }
    } else if (g.kind === 'circle' || g.kind === 'arc') {
      const [cx, cy] = S(g.c), r = g.r * k, a0 = g.kind === 'arc' ? (g.from * Math.PI) / 180 : 0, a1 = g.kind === 'arc' ? (g.to * Math.PI) / 180 : Math.PI * 2, am = lerp(a0, a1, u);
      ctx.save(); pen(a, col, w, g.dash); ctx.beginPath(); ctx.arc(cx, cy, r, -a0, -am, a1 > a0); ctx.stroke(); ctx.restore();   // 画布的 y 朝下：角度取负
      if (u > 0 && u < 1) { head(cx + r * Math.cos(am), cy - r * Math.sin(am), a); ctx.save(); pen(a * 0.5, col, 2, true); ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + r * Math.cos(am), cy - r * Math.sin(am)); ctx.stroke(); ctx.restore(); }   // 圆规的两条腿
      if (g.label) label(g.label, cx + (r + 40) * Math.cos((a0 + a1) / 2), cy - (r + 40) * Math.sin((a0 + a1) / 2), a * sm(ramp(t, g.t + g.dur, g.t + g.dur + 0.4)), { color: g.color || COL.ink });
    } else if (g.kind === 'curve') {
      const P = g.pts.map(([x, y]) => [X(x), Y(y)]), m = Math.max(2, Math.ceil(u * P.length));
      if (g.fill && u >= 1) { ctx.save(); ctx.globalAlpha = a * 0.2 * sm(ramp(t, g.t + g.dur, g.t + g.dur + 0.5)); ctx.fillStyle = g.fill === true ? col : g.fill; ctx.beginPath(); P.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.closePath(); ctx.fill(); ctx.restore(); }
      ctx.save(); pen(a, col, w, g.dash); ctx.beginPath(); for (let i = 0; i < m; i++) (i ? ctx.lineTo(P[i][0], P[i][1]) : ctx.moveTo(P[i][0], P[i][1])); ctx.stroke(); ctx.restore();
      if (u > 0 && u < 1) head(P[m - 1][0], P[m - 1][1], a);
      if (g.label) label(g.label, P[Math.floor(P.length * 0.25)][0], P[Math.floor(P.length * 0.25)][1] - 40, a * sm(ramp(t, g.t + g.dur, g.t + g.dur + 0.4)), { color: g.color || COL.ink });
    } else if (g.kind === 'angle' || g.kind === 'right') {
      const [ax, ay] = S(g.p[0]), [bx, by] = S(g.p[1]), [cx, cy] = S(g.p[2]);
      const t1 = Math.atan2(ay - by, ax - bx), t2 = Math.atan2(cy - by, cx - bx);
      let d = t2 - t1; while (d <= -Math.PI) d += 2 * Math.PI; while (d > Math.PI) d -= 2 * Math.PI;
      const ma = a * sm(ramp(t, g.t, g.t + 0.5)), short = Math.min(Math.hypot(ax - bx, ay - by), Math.hypot(cx - bx, cy - by));   // 小三角形里记号跟着缩小
      ctx.save(); pen(ma, g.color || COL.gold, 3, false); ctx.beginPath();
      if (g.kind === 'right') { const s = Math.min(26, Math.max(12, 0.25 * short)), ux = Math.cos(t1), uy = Math.sin(t1), vx = Math.cos(t2), vy = Math.sin(t2); ctx.moveTo(bx + ux * s, by + uy * s); ctx.lineTo(bx + (ux + vx) * s, by + (uy + vy) * s); ctx.lineTo(bx + vx * s, by + vy * s); }
      else ctx.arc(bx, by, Math.min(46, Math.max(16, 0.3 * short)), t1, t1 + d, d < 0);
      ctx.stroke(); ctx.restore();
      if (g.label) { // 角里放得下就放在角里，放不下（小三角形）就放到顶点外侧，免得压住别的记号
        const r = Math.min(46, Math.max(16, 0.3 * short)), din = Math.max(r + 30, Math.min(84, 0.55 * short));
        const inside = g.pos === 'inside' || (g.pos !== 'outside' && din <= 0.45 * short), mid = t1 + d / 2 + (inside ? 0 : Math.PI), dl = inside ? din : 46;
        label(g.label, bx + dl * Math.cos(mid), by + dl * Math.sin(mid), ma, { tex: /^[\\a-zA-Z0-9{}^_′ .]+$/.test(g.label), color: g.color || COL.gold });   // 和 tools/texmark.mjs 的 ANGLE_TEX 一致；带小数点的“7.2^\\circ”也按公式排
      }
    } else if (g.kind === 'ticks') {
      const [x1, y1] = S(g.p[0]), [x2, y2] = S(g.p[1]), L = Math.hypot(x2 - x1, y2 - y1) || 1, ux = (x2 - x1) / L, uy = (y2 - y1) / L, mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      ctx.save(); pen(a * sm(ramp(t, g.t, g.t + 0.4)), g.color || COL.gold, 3, false); ctx.beginPath();
      for (let i = 0; i < g.n; i++) { const o = (i - (g.n - 1) / 2) * 10; ctx.moveTo(mx + ux * o - uy * 14, my + uy * o + ux * 14); ctx.lineTo(mx + ux * o + uy * 14, my + uy * o - ux * 14); }
      ctx.stroke(); ctx.restore();
    } else if (g.kind === 'text') {
      const [x, y] = g.at ? S(g.at) : [X(g.xy[0]), Y(g.xy[1])], d = DIR[g.pos] || [0, -1];
      label(g.text, x + d[0] * 40, y + d[1] * 40, a, { size: g.size || 34, color: g.color || COL.ink });
    }
  }
  ctx.restore();
  // 点：在第一次被用到的那个图形画出来时出现；点名放在离图形中心远的一侧（或按 pos）
  for (const [n, g] of shown) {
    const p = G.pts[n];
    if (!p || p.hide) continue;
    const a = vis(g) * sm(ramp(t, g.t, g.t + 0.4));
    if (a <= 0.003) continue;
    const [x, y] = S(n);
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = COL.ink; ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    if (p.label) { const d = p.pos ? DIR[p.pos] : away(x, y); label(p.label, x + d[0] * 34, y + d[1] * 34, a, { tex: /^[A-Za-z][A-Za-z0-9_]*['′]*$/.test(p.label), size: 40 }); }
  }
  if (any > 0.3) shape('viz', box.x0, box.y0, box.x1 - box.x0, box.y1 - box.y0, 0, any);   // 有画面（质检“画面空着”用）
  if (G.note && any > 0.01) txt(G.note, box.x1 - 8, box.y1 - 6, { size: 28, color: COL.dim, align: 'right', a: any, role: 'label' });
}
