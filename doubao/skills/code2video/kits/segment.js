// 积木：线段图（普通脚本，挂在 window.KIT.seg）。小学应用题画数量关系：一条量一行，每段按数值定长，段上写数、段下画大括号写总数或问号；
// 可以把一段平均分成几份、点亮其中几份（分数应用题的“单位 1”）。字卡 type "segments" 也用它。只由“画到第几段”决定。
//   layout(rows, w) → { scale, max }      按最长的一行算每单位多少像素（w 是线段区的宽）
//   row(ctx, x, y, row, scale, k, o)       画一行：row { label（行首名字）, parts [{ v 数值, text 段上的字, hl 高亮, split 平均分几份, take 点亮几份, line（字卡里第几句出现） }], total（大括号下的字，如“？”） }；
//                                          k 画到第几段（可带小数，最后一段从左往右长出来）；o { h 线段粗细, size 字号, color }
//   draw(ctx, x, y, w, rows, k, o)         画整张线段图（各行左端对齐、同一比例）：o { gap 行距, label 宽 }；返回每段出现的步数总数
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, clamp, sm } = F;
  const C = () => F.col();
  function layout(rows, w) { const max = Math.max(1e-9, ...rows.map(r => (r.parts || []).reduce((s, p) => s + (+p.v || 0), 0))); return { scale: w / max, max }; }
  function brace(ctx, x0, x1, y, d, colr, text, size, a) {
    ctx.save(); ctx.globalAlpha *= a; ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.lineCap = 'round'; const m = (x0 + x1) / 2, q = Math.min(18, (x1 - x0) / 4);
    ctx.beginPath(); ctx.moveTo(x0, y); ctx.quadraticCurveTo(x0, y + d / 2, x0 + q, y + d / 2); ctx.lineTo(m - q, y + d / 2); ctx.quadraticCurveTo(m, y + d / 2, m, y + d); ctx.quadraticCurveTo(m, y + d / 2, m + q, y + d / 2); ctx.lineTo(x1 - q, y + d / 2); ctx.quadraticCurveTo(x1, y + d / 2, x1, y); ctx.stroke(); ctx.restore();
    if (text) F.text(text, m, y + d + size * 0.75 * Math.sign(d || 1), { size, weight: 700, color: colr, shadow: 0, alpha: a });
  }
  function row(ctx, x, y, r, scale, k, o = {}) {
    const c = C(), h = o.h || 10, size = o.size || 34, ink = o.color || c.ink, parts = r.parts || [];
    if (r.label) F.text(r.label, x - 24, y, { size: size * 1.05, weight: 700, color: ink, shadow: 0, align: 'right' });
    let px = x, step = 0;
    parts.forEach((p, i) => {
      const len = (+p.v || 0) * scale, a = clamp(k - step), grow = sm(a); step++; if (a <= 0) { px += len; return; }
      const colr = p.hl ? c.gold : ink, x1 = px + len * grow;
      ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = h * 0.45; ctx.lineCap = 'butt'; ctx.beginPath(); ctx.moveTo(px, y); ctx.lineTo(x1, y); ctx.stroke();
      ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(px, y - h * 1.4); ctx.lineTo(px, y + h * 1.4); if (grow > 0.98) { ctx.moveTo(px + len, y - h * 1.4); ctx.lineTo(px + len, y + h * 1.4); } ctx.stroke();
      if (p.split > 1) { for (let j = 1; j < p.split; j++) { const xx = px + len * j / p.split; if (xx > x1) break; ctx.beginPath(); ctx.moveTo(xx, y - h); ctx.lineTo(xx, y + h); ctx.stroke(); }
        if (p.take) { ctx.fillStyle = rgba(c.gold, 0.35); ctx.fillRect(px, y - h, Math.min(len * p.take / p.split, x1 - px), h * 2); } }
      ctx.restore();
      if (p.text) F.text(p.text, px + len / 2, y - h * 1.4 - size * 0.7, { size, weight: 700, color: colr, shadow: 0, alpha: sm(clamp((a - 0.6) / 0.4)) });
      px += len;
    });
    if (r.total != null) { const a = clamp(k - parts.length + 1 - (r.totalLate ? 1 : 0)); if (a > 0) brace(ctx, x, px, y + h * 1.8, 30, r.hl ? c.gold : ink, String(r.total), size, sm(a)); }
    return { end: px, steps: parts.length };
  }
  function draw(ctx, x, y, w, rows, k, o = {}) {
    const gap = o.gap || 170, { scale } = layout(rows, w); let used = 0;
    rows.forEach((r, i) => { const n = (r.parts || []).length; row(ctx, x, y + i * gap, r, scale, k - used, o); used += n; });
    return used;
  }
  const steps = rows => rows.reduce((s, r) => s + (r.parts || []).length, 0);
  K.seg = { layout, row, draw, steps, brace };
})();
