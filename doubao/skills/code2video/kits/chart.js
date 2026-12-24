// 积木：图表（普通脚本，挂在 window.KIT.chart）。柱状、条形排名、折线、饼图和环图、仪表、象形统计（几个人里有几个）、
// 光柱（数据实体化：数据变成一根根发光的柱子，粒子往下落）、数字滚动。数据从 film.json 或 scene.js 里传，图表只负责画和动。只由时间决定。
//   bars(ctx, x, y, w, h, data, o)    柱状图（(x, y) 左下角）：data [{ label, value, color? }]；o { max, u, t0, step（一根根长出来的间隔）, fmt, hl（高亮第几根，从 0 起）, unit }
//   hbars(ctx, x, y, w, data, o)      条形排名（(x, y) 左上角）：o { rowH, max, u, t0, step, fmt, hl }
//   line(ctx, x, y, w, h, data, o)    折线（(x, y) 左下角）：data 数值数组或 [{ label, value }]；o { u, t0, t1（画完的秒数）, min, max, area（下面填色）, dots, color, labels, fmt }
//   pie(ctx, cx, cy, r, data, o)      饼图：data [{ label, value, color? }]；o { u, t0, t1, donut 0–1（中间挖空比例）, labels, center（中间写的字） }
//   gauge(ctx, cx, cy, r, k, o)       半圆仪表：k 0–1；o { label, fmt, color }
//   people(ctx, x, y, n, of, o)       象形统计：of 个小人里 n 个高亮（“每 10 人里有 7 人”）；o { cols, size, color, icon（图标名，默认小人）, u, t0, step }
//   pillars(ctx, x, y, w, data, u, o) 光柱：data [{ label, value }]；o { max, h（最高多高）, color, rain（往下落的粒子）, t0, step, fmt }
//   number(ctx, x, y, u, o)           数字滚动：o { from, to, t0, t1, fmt（如 v => v.toLocaleString() + ' 吨'）, size, color, label }
//   fmt(v, digits)                    数字写法：12345.6 → “12,346”
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back, rng } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  // 数据图形要看得清：白描卡画出来只剩淡线，退回平涂
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2, stroke: o.stroke, alpha: o.alpha, ...(ST() === 'sketch' ? { style: 'flat' } : {}) });
  const darkBg = () => { const b = (C().bg || '#000000').replace('#', ''); return b.length >= 6 && (0.2126 * parseInt(b.slice(0, 2), 16) + 0.7152 * parseInt(b.slice(2, 4), 16) + 0.0722 * parseInt(b.slice(4, 6), 16)) < 110; };
  const PAL = () => { const c = C(); return [c.c1, c.c2, c.c3, c.c4, c.gold].filter(Boolean).concat(['#5B9BD5', '#F08A3E', '#6DB36A', '#8E6CC8']); };
  const fmt = (v, d = 0) => Number(v).toLocaleString('zh-CN', { maximumFractionDigits: d, minimumFractionDigits: 0 });
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 700} ${o.size || 26}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  const val = d => (typeof d === 'number' ? d : d.value);
  function base(ctx, x, y, w, colr) { ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x - 10, y); ctx.lineTo(x + w + 10, y); ctx.stroke(); ctx.restore(); }
  function bars(ctx, x, y, w, h, data, o = {}) {
    const c = C(), n = data.length, max = o.max || Math.max(...data.map(val)) * 1.12, gap = w / n * 0.32, bw = w / n - gap, u = o.u ?? 99, t0 = o.t0 ?? 0.3, step = o.step ?? 0.35, pal = PAL(), f = o.fmt || (v => fmt(v) + (o.unit || ''));
    base(ctx, x, y, w, rgba(c.ink, 0.6));
    data.forEach((d, i) => {
      const k = back(clamp((u - t0 - i * step) / 0.7)), v = val(d) * Math.max(0, k), bh = h * v / max, bx = x + gap / 2 + i * (bw + gap), hl = o.hl === i, colr = d.color || (o.hl != null ? (hl ? c.gold : mix(c.dim || '#888888', c.bg || '#FFFFFF', 0.3)) : pal[i % pal.length]);
      if (bh > 0.5) P(ctx, g => K.shots.rr(g, bx, y - bh, bw, bh, Math.min(10, bw / 4)), colr, { stroke: ST() === 'flat' ? null : undefined });
      if (k > 0.3) txt(ctx, f(Math.round(val(d) * clamp(k))), bx + bw / 2, y - bh - 26, { size: o.size || 28, weight: 800, color: hl ? c.gold : c.ink, font: c.nf, alpha: clamp((k - 0.3) * 2) });
      if (d.label) txt(ctx, d.label, bx + bw / 2, y + 32, { size: o.labelSize || 26, weight: 600, color: c.dim });
    });
  }
  function hbars(ctx, x, y, w, data, o = {}) {
    const c = C(), rh = o.rowH || 76, max = o.max || Math.max(...data.map(val)) * 1.05, u = o.u ?? 99, t0 = o.t0 ?? 0.3, step = o.step ?? 0.3, pal = PAL(), lw = o.labelW || 220, f = o.fmt || (v => fmt(v) + (o.unit || ''));
    data.forEach((d, i) => {
      const k = sm(clamp((u - t0 - i * step) / 0.8)), yy = y + i * rh, bw = (w - lw - 140) * val(d) / max * k, hl = o.hl === i, colr = d.color || (o.hl != null ? (hl ? c.gold : mix(c.dim || '#888888', c.bg || '#FFFFFF', 0.3)) : pal[i % pal.length]);
      txt(ctx, d.label || '', x + lw - 20, yy + rh / 2, { size: 28, weight: 700, align: 'right', color: hl ? c.gold : c.ink });
      if (bw > 0.5) P(ctx, g => K.shots.rr(g, x + lw, yy + rh * 0.18, bw, rh * 0.64, rh * 0.18), colr, { stroke: null });
      if (k > 0.1) txt(ctx, f(Math.round(val(d) * k)), x + lw + bw + 16, yy + rh / 2, { size: 28, weight: 800, align: 'left', color: c.ink, font: c.nf });
    });
  }
  function line(ctx, x, y, w, h, data, o = {}) {
    const c = C(), vs = data.map(val), n = vs.length, min = o.min ?? Math.min(0, ...vs), max = o.max ?? Math.max(...vs) * 1.1, u = o.u ?? 99, k = sm(ramp(u, o.t0 ?? 0.3, o.t1 ?? 2.5)), colr = o.color || c.gold;
    const px = i => x + w * i / Math.max(1, n - 1), py = v => y - h * (v - min) / ((max - min) || 1), last = k * (n - 1);
    base(ctx, x, y, w, rgba(c.ink, 0.6)); ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.12); ctx.lineWidth = 1; for (let j = 1; j <= 4; j++) { ctx.beginPath(); ctx.moveTo(x, y - h * j / 4); ctx.lineTo(x + w, y - h * j / 4); ctx.stroke(); } ctx.restore();
    const pts = []; for (let i = 0; i <= Math.floor(last); i++) pts.push([px(i), py(vs[i])]); if (last % 1 && Math.ceil(last) < n) { const i = Math.floor(last), f = last - i; pts.push([lerp(px(i), px(i + 1), f), lerp(py(vs[i]), py(vs[i + 1]), f)]); }
    if (o.area && pts.length > 1) { ctx.save(); const g = ctx.createLinearGradient(0, y - h, 0, y); g.addColorStop(0, rgba(colr, 0.35)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(pts[0][0], y); pts.forEach(p => ctx.lineTo(p[0], p[1])); ctx.lineTo(pts[pts.length - 1][0], y); ctx.closePath(); ctx.fill(); ctx.restore(); }
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.width || 6; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; if (ST() === 'line' || ST() === 'glow') { ctx.shadowColor = colr; ctx.shadowBlur = 14; } ctx.beginPath(); pts.forEach((p, i) => (i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]))); ctx.stroke(); ctx.restore();
    if (o.dots !== false) pts.slice(0, Math.floor(last) + 1).forEach(p => P(ctx, g => g.arc(p[0], p[1], 9, 0, Math.PI * 2), colr, { lw: 2, stroke: c.bg || '#FFFFFF' }));
    if (pts.length) { const [ex, ey] = pts[pts.length - 1], i = Math.min(n - 1, Math.round(last)); txt(ctx, (o.fmt || fmt)(vs[i]), ex, ey - 34, { size: 30, weight: 800, color: colr, font: c.nf }); }
    data.forEach((d, i) => { if (d && d.label && (o.labels !== false)) txt(ctx, d.label, px(i), y + 32, { size: 24, weight: 600, color: c.dim }); });
  }
  function pie(ctx, cx, cy, r, data, o = {}) {
    const c = C(), tot = data.reduce((a, d) => a + val(d), 0) || 1, u = o.u ?? 99, k = sm(ramp(u, o.t0 ?? 0.3, o.t1 ?? 1.8)), pal = PAL(), hole = o.donut ?? 0.55;
    let a = -Math.PI / 2;
    data.forEach((d, i) => {
      const span = val(d) / tot * Math.PI * 2, end = Math.min(a + span, -Math.PI / 2 + k * Math.PI * 2); if (end > a) {
        P(ctx, g => { g.moveTo(cx + Math.cos(a) * r * hole, cy + Math.sin(a) * r * hole); g.arc(cx, cy, r, a, end); g.arc(cx, cy, r * hole, end, a, true); g.closePath(); }, d.color || pal[i % pal.length], { lw: 3, stroke: c.bg || '#FFFFFF' });
        if (o.labels !== false && end >= a + span - 1e-6) { const m = a + span / 2, lx = cx + Math.cos(m) * r * 1.28, ly = cy + Math.sin(m) * r * 1.22; txt(ctx, `${d.label || ''} ${Math.round(val(d) / tot * 100)}%`, lx, ly, { size: 26, weight: 700, color: c.ink, align: Math.cos(m) > 0.2 ? 'left' : Math.cos(m) < -0.2 ? 'right' : 'center' }); }
      }
      a += span;
    });
    if (o.center) txt(ctx, o.center, cx, cy, { size: r * 0.22, weight: 800, color: c.ink });
  }
  function gauge(ctx, cx, cy, r, k, o = {}) {
    const c = C(), kk = clamp(k), colr = o.color || c.gold;
    ctx.save(); ctx.lineCap = 'round'; ctx.lineWidth = r * 0.16; ctx.strokeStyle = rgba(c.ink, 0.12); ctx.beginPath(); ctx.arc(cx, cy, r, Math.PI, Math.PI * 2); ctx.stroke(); ctx.strokeStyle = colr; if (ST() === 'line' || ST() === 'glow') { ctx.shadowColor = colr; ctx.shadowBlur = 16; } ctx.beginPath(); ctx.arc(cx, cy, r, Math.PI, Math.PI * (1 + kk)); ctx.stroke(); ctx.restore();
    const a = Math.PI * (1 + kk); ctx.save(); ctx.strokeStyle = c.ink; ctx.lineWidth = 6; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(cx + Math.cos(a) * r * 0.78, cy + Math.sin(a) * r * 0.78); ctx.stroke(); ctx.fillStyle = c.ink; ctx.beginPath(); ctx.arc(cx, cy, 12, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    txt(ctx, (o.fmt || (v => `${Math.round(v * 100)}%`))(kk), cx, cy - r * 0.38, { size: r * 0.3, weight: 800, color: colr, font: c.nf });
    if (o.label) txt(ctx, o.label, cx, cy + 46, { size: 28, weight: 700, color: c.dim });
  }
  function people(ctx, x, y, n, of = 10, o = {}) {
    const c = C(), cols = o.cols || Math.min(of, 10), s = o.size || 80, u = o.u ?? 99, t0 = o.t0 ?? 0.2, step = o.step ?? 0.08;
    for (let i = 0; i < of; i++) {
      const k = back(clamp((u - t0 - i * step) / 0.4)); if (k <= 0) continue; const cx = x + (i % cols) * s * 1.1 + s / 2, cy = y + Math.floor(i / cols) * s * 1.45 + s / 2, on = i < n, colr = on ? (o.color || c.gold) : rgba(c.ink, 0.18);
      ctx.save(); ctx.translate(cx, cy); ctx.scale(k, k);
      if (o.icon && K.icons) K.icons.icon(ctx, o.icon, 0, 0, s, { color: colr });
      else { P(ctx, g => g.arc(0, -s * 0.3, s * 0.18, 0, Math.PI * 2), colr, { stroke: null }); P(ctx, g => K.shots.rr(g, -s * 0.24, -s * 0.08, s * 0.48, s * 0.6, s * 0.2), colr, { stroke: null }); }
      ctx.restore();
    }
  }
  const RR = rng(321), DROPS = Array.from({ length: 300 }, () => ({ x: RR(), ph: RR(), sp: 0.5 + RR() }));
  function pillars(ctx, x, y, w, data, u, o = {}) {
    const c = C(), n = data.length, max = o.max || Math.max(...data.map(val)), H = o.h || 520, colr = o.color || c.c1 || '#3FD0FF', t0 = o.t0 ?? 0.3, step = o.step ?? 0.4, sp = w / n, bw = Math.min(110, sp * 0.45), f = o.fmt || (v => fmt(v) + (o.unit || ''));
    // 地面发光
    ctx.save(); const gg = ctx.createRadialGradient(x + w / 2, y, 0, x + w / 2, y, w * 0.6); gg.addColorStop(0, rgba(colr, 0.28)); gg.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = gg; ctx.beginPath(); ctx.ellipse(x + w / 2, y, w * 0.6, 60, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    data.forEach((d, i) => {
      const k = sm(clamp((u - t0 - i * step) / 1.2)), hh = H * val(d) / max * k, cx = x + sp * (i + 0.5);
      ctx.save(); if (darkBg()) ctx.globalCompositeOperation = 'lighter';   // 浅底上提亮混合会冲没
      const g = ctx.createLinearGradient(0, y - hh, 0, y); g.addColorStop(0, rgba(d.color || colr, 0.95)); g.addColorStop(1, rgba(d.color || colr, 0.25)); ctx.fillStyle = g; ctx.fillRect(cx - bw / 2, y - hh, bw, hh);
      ctx.fillStyle = rgba('#FFFFFF', 0.5); ctx.fillRect(cx - bw / 2, y - hh, bw, 3);
      ctx.beginPath(); ctx.ellipse(cx, y, bw * 0.75, bw * 0.22, 0, 0, Math.PI * 2); ctx.fillStyle = rgba(d.color || colr, 0.5); ctx.fill();
      if (o.rain !== false && k > 0.05) for (let j = 0; j < 22; j++) { const dr = DROPS[(i * 22 + j) % DROPS.length], py = y - hh - 220 + ((u * 260 * dr.sp + dr.ph * 600) % (hh + 220)), px = cx - bw / 2 + dr.x * bw; ctx.globalAlpha = 0.55; ctx.fillStyle = darkBg() ? '#FFFFFF' : (d.color || colr); ctx.fillRect(px, py, 2, 12); }
      ctx.restore();
      if (k > 0.2) txt(ctx, f(Math.round(val(d) * k)), cx, y - hh - 30, { size: 30, weight: 800, color: darkBg() ? '#FFFFFF' : c.ink, font: c.nf, alpha: clamp((k - 0.2) * 2) });
      if (d.label) txt(ctx, d.label, cx, y + 44, { size: 26, weight: 700, color: c.dim });
    });
  }
  function number(ctx, x, y, u, o = {}) {
    const c = C(), k = sm(ramp(u, o.t0 ?? 0, o.t1 ?? 1.6)), v = lerp(o.from ?? 0, o.to ?? 100, k);
    txt(ctx, (o.fmt || (vv => fmt(Math.round(vv))))(v), x, y, { size: o.size || 140, weight: 800, color: o.color || c.gold, font: c.nf });
    if (o.label) txt(ctx, o.label, x, y + (o.size || 140) * 0.7, { size: (o.size || 140) * 0.24, weight: 700, color: c.dim });
  }
  K.chart = { bars, hbars, line, pie, gauge, people, pillars, number, fmt };
})();
