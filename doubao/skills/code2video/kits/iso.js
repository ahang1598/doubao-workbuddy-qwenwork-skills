// 积木：等轴 2.5D（普通脚本，挂在 window.KIT.iso）。等轴投影、地面网格、方块（三面明暗）、一批方块自动排远近、圆柱、小树、小人、
// 浮空标签、沿路径流动的箭头。讲城市、工厂流程、物流、生态系统、建筑结构；配“等轴”风格卡最搭。只由时间决定。
//   proj(o) → P                    等轴投影：o { x, y（原点像素）, s（一格边长像素） }；P(i, j, k) → [px, py]（i 往右下、j 往左下、k 往上）
//   grid(ctx, P, n, m, o)          地面：n × m 格；o { fill（地面色）, color（格线）, alpha }
//   box(ctx, P, i, j, k, w, d, h, color, o)  长方体（顶面亮、左面中、右面暗）：o { top（顶面另给颜色）, label, stroke, rise 0–1（从地面升起） }
//   boxes(ctx, P, list, o)         一批方块，自动按远近排序：list [{ i, j, k, w, d, h, color, label, rise }]
//   scene(ctx, P, list, o)         方块、圆柱、树、小人混在一起按远近排序再画（近的挡住远的）：list [{ kind 'box'/'cyl'/'tree'/'person', i, j, …各自的参数 }]
//   cyl(ctx, P, i, j, k, r, h, color, o)  圆柱（储罐、塔）：(i, j) 底面圆心
//   tree(ctx, P, i, j, s, o)       小树：o { color, t }
//   person(ctx, P, i, j, s, o)     小人：o { color, t（走路摆臂）, walk }
//   tag(ctx, P, i, j, k, text, o)  浮空标签（带引线）：o { up（引线多高，像素）, size, color, k 0–1 }
//   flow(ctx, P, pts, u, o)        沿路径流动：pts [[i, j, k], …]；o { n（同时几个）, speed（格/秒）, color, size }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, sm, back } = F;
  const C = () => F.col();
  const CO = Math.cos(Math.PI / 6), SI = 0.5;
  const proj = (o = {}) => { const x = o.x ?? F.W / 2, y = o.y ?? F.H * 0.3, s = o.s || 60; const P = (i, j, k = 0) => [x + (i - j) * s * CO, y + (i + j) * s * SI - k * s]; P.s = s; return P; };
  const poly = (ctx, pts, fill, stroke, lw = 1.5) => { ctx.beginPath(); pts.forEach(([a, b], n) => n ? ctx.lineTo(a, b) : ctx.moveTo(a, b)); ctx.closePath(); if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.lineJoin = 'round'; ctx.stroke(); } };
  function grid(ctx, P, n, m, o = {}) {
    const c = C(); poly(ctx, [P(0, 0), P(n, 0), P(n, m), P(0, m)], o.fill || mix(c.bg, c.ink, 0.06), null);
    ctx.save(); ctx.strokeStyle = rgba(o.color || c.ink, o.alpha ?? 0.14); ctx.lineWidth = 1.5; ctx.beginPath(); for (let i = 0; i <= n; i++) { const a = P(i, 0), b = P(i, m); ctx.moveTo(...a); ctx.lineTo(...b); } for (let j = 0; j <= m; j++) { const a = P(0, j), b = P(n, j); ctx.moveTo(...a); ctx.lineTo(...b); } ctx.stroke(); ctx.restore();
  }
  function box(ctx, P, i, j, k, w, d, h, color = '#7FA7D9', o = {}) {
    const hh = h * (o.rise == null ? 1 : sm(clamp(o.rise))); if (hh <= 0.001) return; const st = o.stroke === undefined ? rgba(shade(color, 0.55), 0.6) : o.stroke;
    poly(ctx, [P(i, j + d, k), P(i + w, j + d, k), P(i + w, j + d, k + hh), P(i, j + d, k + hh)], color, st);   // 左前面
    poly(ctx, [P(i + w, j, k), P(i + w, j + d, k), P(i + w, j + d, k + hh), P(i + w, j, k + hh)], shade(color, 0.78), st);   // 右前面
    poly(ctx, [P(i, j, k + hh), P(i + w, j, k + hh), P(i + w, j + d, k + hh), P(i, j + d, k + hh)], o.top || shade(color, 1.18), st);   // 顶面
    if (o.label) { const [px, py] = P(i + w / 2, j + d / 2, k + hh); const c = C(); ctx.save(); ctx.font = `800 ${Math.max(18, P.s * 0.36)}px ${c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = shade(color, 0.4); ctx.fillText(o.label, px, py); ctx.restore(); }
  }
  // 远近：按占地的最前角（i + w、j + d 之和）排，同样远时矮的先画
  const depth = b => (b.i + (b.w || (b.kind === 'cyl' ? b.r || 0.5 : 0.5))) + (b.j + (b.d || (b.kind === 'cyl' ? b.r || 0.5 : 0.5))) + (b.k || 0) * 0.01;
  function scene(ctx, P, list, o = {}) {
    [...list].sort((a, b) => depth(a) - depth(b)).forEach(b => {
      const kind = b.kind || 'box';
      if (kind === 'box') box(ctx, P, b.i, b.j, b.k || 0, b.w || 1, b.d || 1, b.h || 1, b.color, { label: b.label, rise: b.rise, top: b.top });
      else if (kind === 'cyl') cyl(ctx, P, b.i, b.j, b.k || 0, b.r || 0.5, b.h || 1, b.color, b);
      else if (kind === 'tree') tree(ctx, P, b.i, b.j, b.s || 1, { color: b.color, t: o.t ?? b.t });
      else if (kind === 'person') person(ctx, P, b.i, b.j, b.s || 1, { color: b.color, walk: b.walk, t: o.t ?? b.t });
    });
  }
  function boxes(ctx, P, list, o = {}) { scene(ctx, P, list.map(b => ({ ...b, kind: 'box' })), o); }
  function cyl(ctx, P, i, j, k, r, h, color = '#9CC3A6', o = {}) {
    const s = P.s, rx = r * s * CO * Math.SQRT2, ry = r * s * SI * Math.SQRT2, [bx, by] = P(i, j, k), [, ty] = P(i, j, k + h);
    const g = ctx.createLinearGradient(bx - rx, 0, bx + rx, 0); g.addColorStop(0, shade(color, 1.05)); g.addColorStop(0.6, color); g.addColorStop(1, shade(color, 0.7));
    ctx.beginPath(); ctx.moveTo(bx - rx, ty); ctx.lineTo(bx - rx, by); ctx.ellipse(bx, by, rx, ry, 0, Math.PI, 0, true); ctx.lineTo(bx + rx, ty); ctx.closePath(); ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = rgba(shade(color, 0.55), 0.6); ctx.lineWidth = 1.5; ctx.stroke();
    ctx.beginPath(); ctx.ellipse(bx, ty, rx, ry, 0, 0, Math.PI * 2); ctx.fillStyle = shade(color, 1.2); ctx.fill(); ctx.stroke();
  }
  function tree(ctx, P, i, j, s = 1, o = {}) {
    const [x, y] = P(i, j, 0), u = P.s * s, sw = Math.sin((o.t || 0) * 1.5 + i + j) * u * 0.02, colr = o.color || '#5DAA68';
    ctx.fillStyle = '#8A5A3B'; ctx.fillRect(x - u * 0.05, y - u * 0.5, u * 0.1, u * 0.5);
    ctx.fillStyle = shade(colr, 0.8); ctx.beginPath(); ctx.arc(x + u * 0.08 + sw, y - u * 0.72, u * 0.3, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(x - u * 0.04 + sw, y - u * 0.78, u * 0.28, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = shade(colr, 1.2); ctx.beginPath(); ctx.arc(x - u * 0.1 + sw, y - u * 0.86, u * 0.12, 0, Math.PI * 2); ctx.fill();
  }
  function person(ctx, P, i, j, s = 1, o = {}) {
    const [x, y] = P(i, j, 0), u = P.s * s * 0.9, colr = o.color || '#E07A5F', sw = o.walk ? Math.sin((o.t || 0) * 8) * 0.4 : 0;
    ctx.save(); ctx.strokeStyle = '#3A3A48'; ctx.lineWidth = u * 0.08; ctx.lineCap = 'round'; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(x + sd * u * 0.05, y - u * 0.3); ctx.lineTo(x + sd * u * 0.05 + Math.sin(sw * sd) * u * 0.2, y); ctx.stroke(); }
    ctx.fillStyle = colr; ctx.beginPath(); ctx.ellipse(x, y - u * 0.45, u * 0.13, u * 0.2, 0, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = '#F4C9A6'; ctx.beginPath(); ctx.arc(x, y - u * 0.75, u * 0.11, 0, Math.PI * 2); ctx.fill(); ctx.restore();
  }
  function tag(ctx, P, i, j, k, text, o = {}) {
    const c = C(), [x, y] = P(i, j, k), up = o.up ?? 70, kk = o.k == null ? 1 : back(clamp(o.k)), size = o.size || 28; if (kk <= 0) return;
    ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.6); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - up * kk); ctx.stroke(); ctx.fillStyle = c.ink; ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill();
    ctx.translate(x, y - up * kk); ctx.scale(kk, kk); ctx.font = `700 ${size}px ${c.bf}`; const w = ctx.measureText(text).width + size, h = size * 1.6;
    ctx.fillStyle = o.color || c.chip || '#FFFFFF'; ctx.shadowColor = 'rgba(0,0,0,0.18)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 4; ctx.beginPath(); ctx.roundRect ? ctx.roundRect(-w / 2, -h, w, h, h / 2) : ctx.rect(-w / 2, -h, w, h); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.fillStyle = c.ink; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(text, 0, -h / 2 + 1); ctx.restore();
  }
  function flow(ctx, P, pts, u = 0, o = {}) {
    const c = C(), colr = o.color || c.gold, segs = [], n = o.n || 4, sp = o.speed ?? 1.2, size = o.size || 12; let tot = 0;
    for (let q = 1; q < pts.length; q++) { const L = Math.hypot(pts[q][0] - pts[q - 1][0], pts[q][1] - pts[q - 1][1], (pts[q][2] || 0) - (pts[q - 1][2] || 0)); segs.push([pts[q - 1], pts[q], tot, L]); tot += L; }
    ctx.save(); ctx.strokeStyle = rgba(colr, 0.35); ctx.lineWidth = 4; ctx.setLineDash([10, 8]); ctx.beginPath(); pts.forEach((p, q) => { const [x, y] = P(p[0], p[1], p[2] || 0); q ? ctx.lineTo(x, y) : ctx.moveTo(x, y); }); ctx.stroke(); ctx.restore();
    for (let m = 0; m < n; m++) { const d = ((u * sp + m * tot / n) % tot + tot) % tot, sg = segs.find(s => d >= s[2] && d <= s[2] + s[3]) || segs[segs.length - 1], f = (d - sg[2]) / (sg[3] || 1);
      const ip = [0, 1, 2].map(z => (sg[0][z] || 0) + ((sg[1][z] || 0) - (sg[0][z] || 0)) * f), [x, y] = P(...ip), [x2, y2] = P(sg[1][0], sg[1][1], sg[1][2] || 0), a = Math.atan2(y2 - y, x2 - x);
      ctx.save(); ctx.translate(x, y); ctx.rotate(a); ctx.fillStyle = colr; ctx.beginPath(); ctx.moveTo(size, 0); ctx.lineTo(-size * 0.7, -size * 0.7); ctx.lineTo(-size * 0.3, 0); ctx.lineTo(-size * 0.7, size * 0.7); ctx.closePath(); ctx.fill(); ctx.restore(); }
  }
  K.iso = { proj, grid, box, boxes, scene, cyl, tree, person, tag, flow };
})();
