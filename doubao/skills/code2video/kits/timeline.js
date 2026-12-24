// 积木：时间轴（普通脚本，挂在 window.KIT.timeline）。年代轴、事件、时期色带、年份滚动数字、拍点网格和播放线（乐谱时间轴）。只由时间决定。
//   axis(ctx, x0, x1, y, o)        横轴：o { from, to（年份或任意数）, step（刻度间隔）, color, width, grow 0–1（从左往右画出来）, fmt（刻度文字函数）, size }
//                                  返回 at(v) → x（数值换成横坐标）
//   event(ctx, x, y, o)            一个事件：圆点 + 竖线 + 文字框；o { label, sub（年份那行，默认不写）, side 1 上 / -1 下, len（竖线长）, color, appear 0–1, active（高亮） }
//   era(ctx, xa, xb, y, o)         一段时期色带：o { label, color, h, appear 0–1 }
//   history(ctx, u, o)             整条历史时间轴（最常用）：o { events [{ year, label, sub? }], from, to, x0, x1, y, t0（第一个事件出现的秒数）, step（每个事件隔几秒）,
//                                  eras [{ from, to, label, color }], step（刻度间隔） }；事件按顺序弹出，最新的高亮；返回 { at, current }
//   counter(ctx, x, y, u, o)       年份/数字滚动：o { from, to, t0, t1, size, color, fmt（显示格式，默认年份）, label }
//   grid(ctx, x, y, w, h, u, o)    拍点网格 + 播放线（乐谱时间轴风格）：o { bars 小节数, beats 每小节拍数, bpm, color, head（播放线颜色）, marks [{ at 第几拍, label }] }
//   yearText(v)                    年份写法：-138 → “前 138 年”，1609 → “1609 年”
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2.5, stroke: o.stroke, alpha: o.alpha });
  const yearText = v => (v < 0 ? `前 ${-v} 年` : `${v} 年`);
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 700} ${o.size || 28}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  function axis(ctx, x0, x1, y, o = {}) {
    const c = C(), from = o.from ?? 0, to = o.to ?? 100, g = clamp(o.grow ?? 1), at = v => lerp(x0, x1, (v - from) / ((to - from) || 1)), colr = o.color || c.ink, xe = lerp(x0, x1, g);
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = o.width || 4; ctx.lineCap = 'round'; if (ST() === 'line' || ST() === 'glow') { ctx.shadowColor = colr; ctx.shadowBlur = 10; }
    ctx.beginPath(); ctx.moveTo(x0, y); ctx.lineTo(xe, y); ctx.stroke();
    if (g >= 1) { ctx.beginPath(); ctx.moveTo(x1 + 18, y); ctx.lineTo(x1, y - 10); ctx.lineTo(x1, y + 10); ctx.closePath(); ctx.fillStyle = colr; ctx.fill(); }
    ctx.restore();
    const step = o.step || niceStep((to - from) / 6), fmt = o.fmt || (v => (Math.abs(to - from) >= 50 || from < 0 ? yearText(v).replace(' 年', '') : String(v)));
    for (let v = Math.ceil(from / step) * step; v <= to + 1e-9; v += step) { const x = at(v); if (x > xe + 1) break; ctx.save(); ctx.strokeStyle = rgba(colr, 0.7); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x, y - 10); ctx.lineTo(x, y + 10); ctx.stroke(); ctx.restore(); txt(ctx, fmt(v), x, y + 34, { size: o.size || 24, weight: 600, color: c.dim, font: c.nf }); }
    return at;
  }
  function niceStep(raw) { const p = Math.pow(10, Math.floor(Math.log10(Math.abs(raw) || 1))), m = raw / p; return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p; }
  function event(ctx, x, y, o = {}) {
    const c = C(), k = clamp(o.appear ?? 1); if (k <= 0) return;
    const side = o.side ?? 1, len = (o.len || 110) * sm(k), colr = o.color || (o.active ? c.gold : c.c1 || c.gold), size = o.size || 30;
    ctx.save(); ctx.globalAlpha *= clamp(k * 1.5);
    ctx.strokeStyle = rgba(colr, 0.8); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y - side * len); ctx.stroke();
    const r = (o.active ? 13 : 10) * back(clamp(k * 1.3)); P(ctx, g => g.arc(x, y, Math.max(0.1, r), 0, Math.PI * 2), colr, { lw: 2 });
    if (o.active) { ctx.save(); ctx.globalAlpha *= 0.35 + 0.2 * Math.sin((o.t || 0) * 4); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(x, y, r + 10, 0, Math.PI * 2); ctx.stroke(); ctx.restore(); }
    if (o.label) {
      ctx.font = `700 ${size}px ${c.bf || F.FONT}`; const w = Math.max(ctx.measureText(o.label).width, o.sub ? ctx.measureText(o.sub).width * 0.8 : 0) + 36, h = o.sub ? size * 2.5 : size * 1.6, by = y - side * len - (side > 0 ? h : 0);
      P(ctx, g => K.shots.rr(g, x - w / 2, by, w, h, 12), o.active ? mix(colr, c.chip || c.bg, 0.78) : (c.chip || c.bg), { lw: 2, stroke: rgba(colr, 0.8) });
      if (o.sub) { txt(ctx, o.sub, x, by + size * 0.75, { size: size * 0.75, color: colr, font: c.nf }); txt(ctx, o.label, x, by + size * 1.72, { size, color: c.ink }); }
      else txt(ctx, o.label, x, by + h / 2, { size, color: c.ink });
    }
    ctx.restore();
  }
  function era(ctx, xa, xb, y, o = {}) {
    const c = C(), k = clamp(o.appear ?? 1), h = o.h || 26, colr = o.color || c.c2 || c.gold; if (k <= 0) return;
    ctx.save(); ctx.globalAlpha *= k; P(ctx, g => K.shots.rr(g, xa, y - h / 2, (xb - xa) * sm(k), h, h / 2), rgba(colr, 0.55), { stroke: null }); ctx.restore();
    if (o.label) txt(ctx, o.label, (xa + xb) / 2, y, { size: Math.min(24, h * 0.8), color: c.ink, alpha: k, weight: 800 });
  }
  function history(ctx, u, o = {}) {
    const W = F.W, ev = o.events || [], ys = ev.map(e => e.year), from = o.from ?? Math.min(...ys) - Math.max(1, (Math.max(...ys) - Math.min(...ys)) * 0.08), to = o.to ?? Math.max(...ys) + Math.max(1, (Math.max(...ys) - Math.min(...ys)) * 0.08);
    const x0 = o.x0 ?? 170, x1 = o.x1 ?? W - 190, y = o.y ?? 560, t0 = o.t0 ?? 0.6, step = o.step ?? 1.6;
    const at = axis(ctx, x0, x1, y, { from, to, grow: sm(ramp(u, 0, Math.max(0.4, t0))), step: o.tick });
    for (const e of o.eras || []) era(ctx, at(e.from), at(e.to), y + 70, { label: e.label, color: e.color, appear: ramp(u, t0 * 0.5, t0 + 0.6) });
    let current = -1;
    ev.forEach((e, i) => { const ti = e.at ?? (t0 + i * step), k = ramp(u, ti, ti + 0.5); if (k > 0) current = i; });
    ev.forEach((e, i) => { const ti = e.at ?? (t0 + i * step); event(ctx, at(e.year), y, { label: e.label, sub: e.sub ?? yearText(e.year), side: e.side ?? (i % 2 ? -1 : 1), len: e.len ?? (i % 2 ? 90 : 120) + (i % 4 >= 2 ? 70 : 0), appear: ramp(u, ti, ti + 0.5), active: i === current, t: u, size: o.size || 28 }); });
    return { at, current };
  }
  function counter(ctx, x, y, u, o = {}) {
    const c = C(), from = o.from ?? 0, to = o.to ?? 100, k = sm(ramp(u, o.t0 ?? 0, o.t1 ?? 2)), v = Math.round(lerp(from, to, k)), fmt = o.fmt || yearText;
    txt(ctx, fmt(v), x, y, { size: o.size || 120, weight: 800, color: o.color || c.gold, font: c.nf });
    if (o.label) txt(ctx, o.label, x, y + (o.size || 120) * 0.72, { size: (o.size || 120) * 0.26, color: c.dim });
  }
  function grid(ctx, x, y, w, h, u, o = {}) {
    const c = C(), bars = o.bars || 4, beats = o.beats || 4, n = bars * beats, bpm = o.bpm || (F.TL.bpm || 100), colr = o.color || rgba(c.ink, 0.5), head = o.head || c.gold;
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 1;
    for (let i = 0; i <= n; i++) { const xx = x + w * i / n; ctx.globalAlpha = i % beats ? 0.35 : 0.9; ctx.lineWidth = i % beats ? 1 : 2; ctx.beginPath(); ctx.moveTo(xx, y); ctx.lineTo(xx, y + h); ctx.stroke(); if (i % beats === 0 && i < n) { ctx.globalAlpha = 0.9; txt(ctx, String(i / beats + 1).padStart(2, '0'), xx + 8, y - 16, { size: 22, align: 'left', color: c.dim, font: c.nf }); } }
    ctx.globalAlpha = 0.9; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w, y); ctx.moveTo(x, y + h); ctx.lineTo(x + w, y + h); ctx.stroke(); ctx.restore();
    const pos = (u * bpm / 60) % n;
    for (const m of o.marks || []) { const xx = x + w * m.at / n, on = pos >= m.at && pos < m.at + 1; P(ctx, g => K.shots.rr(g, xx + 3, y + h * 0.3, w / n - 6, h * 0.4, 6), on ? head : rgba(c.ink, 0.25), { stroke: null }); if (m.label) txt(ctx, m.label, xx + w / n / 2, y + h + 26, { size: 22, color: on ? head : c.dim }); }
    const hx = x + w * pos / n; ctx.save(); ctx.strokeStyle = head; ctx.lineWidth = 3; ctx.shadowColor = head; ctx.shadowBlur = 10; ctx.beginPath(); ctx.moveTo(hx, y - 8); ctx.lineTo(hx, y + h + 8); ctx.stroke(); ctx.fillStyle = head; ctx.beginPath(); ctx.moveTo(hx - 9, y - 18); ctx.lineTo(hx + 9, y - 18); ctx.lineTo(hx, y - 6); ctx.closePath(); ctx.fill(); ctx.restore();
    return { beat: Math.floor(pos), pos };
  }
  K.timeline = { axis, event, era, history, counter, grid, yearText, niceStep };
})();
