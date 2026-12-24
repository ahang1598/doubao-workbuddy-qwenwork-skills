// 积木：测验（普通脚本，挂在 window.KIT.quiz）。选择题、判断题、填空题、倒计时圆环、对错印章。字卡 type "quiz" 也用它。只由时间决定。
//   choice(ctx, x, y, w, q, opts, o)   选择题（(x, y) 题目顶边中点往左 w/2 起排，w 总宽）：o { ans 正确项下标, u, t0（选项开始出现）, step, reveal（揭晓的秒数）, pick（观众选的下标，选错标红）, size, cols 1/2 }
//   truefalse(ctx, x, y, w, stmt, ans, o)  判断题：ans true/false；o { u, reveal, size }
//   blank(ctx, x, y, str, ans, o)      填空题：str 里 ___ 是空（一行内）；o { u, reveal, size }
//   timer(ctx, x, y, r, sec, u, o)     倒计时圆环：sec 总秒数，u 已过的秒数；o { label（圈下小字）, color }
//   mark(ctx, x, y, s, ok, k)          对勾 / 叉印章：k 0–1 弹出来
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, clamp, sm, ramp, back } = F;
  const C = () => F.col(), ST = c => (['flat', 'paper', 'glow', 'ink', 'soft3d'].includes(c.style) ? c.style : 'flat');
  const LET = 'ABCDEF', FILT = () => (F.TL.style || ''), MONO = () => /woodcut|cyanotype/.test(FILT());
  const GOODC = () => (MONO() ? C().ink : '#2FA36B'), BADC = () => (MONO() ? (FILT() === 'woodcut' ? C().gold : mix(C().ink, C().bg, 0.55)) : '#D64541'), ONC = () => (MONO() ? C().bg : '#FFFFFF');
  const appear = (u, at, d = 0.4) => sm(ramp(u, at, at + d));
  const rr = (g, x, y, w, h, r) => { g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); };
  function mark(ctx, x, y, s, ok, k = 1) {
    const p = back(clamp(k)); if (p <= 0) return;
    ctx.save(); ctx.translate(x, y); ctx.scale(p, p); ctx.rotate(ok ? -0.08 : 0.08);
    ctx.fillStyle = ok ? GOODC() : BADC(); ctx.beginPath(); ctx.arc(0, 0, s / 2, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = ONC(); ctx.lineWidth = s * 0.13; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.beginPath();
    if (ok) { ctx.moveTo(-s * 0.22, 0); ctx.lineTo(-s * 0.05, s * 0.17); ctx.lineTo(s * 0.24, -s * 0.16); } else { ctx.moveTo(-s * 0.17, -s * 0.17); ctx.lineTo(s * 0.17, s * 0.17); ctx.moveTo(s * 0.17, -s * 0.17); ctx.lineTo(-s * 0.17, s * 0.17); }
    ctx.stroke(); ctx.restore();
  }
  function question(ctx, q, x, y, w, size, u, c) {
    const S = K.shots, max = Math.max(8, Math.floor(w / (size * 1.05))), n = S.wrap(q, max).length;
    S.block(ctx, q, x, y + n * size * 1.35 / 2, { max, size, weight: c.tw || 800, color: c.ink, hl: c.gold, alpha: appear(u, 0.1), font: c.tf });
    return n * size * 1.35;
  }
  function choice(ctx, x, y, w, q, opts, o = {}) {
    const c = C(), u = o.u ?? 99, size = o.size || 46, n = opts.length, rev = o.reveal ?? Infinity, kr = clamp((u - rev) / 0.5), done = u >= rev;
    const cols = o.cols || (n === 4 && opts.every(s => String(s).length <= 9) ? 2 : 1), t0 = o.t0 ?? 0.7, step = o.step ?? 0.4;
    const qh = question(ctx, q, x, y, w, size * 1.1, u, c), top = y + qh + size * 0.9, gap = 28, bw = cols === 2 ? (w - gap) / 2 : Math.min(w, 1100), bh = size * 1.9, x0 = x - (cols === 2 ? w / 2 : bw / 2);
    opts.forEach((txt, i) => {
      const a = appear(u, t0 + i * step); if (a <= 0) return;
      const bx = x0 + (cols === 2 ? (i % 2) * (bw + gap) : 0), by = top + (cols === 2 ? Math.floor(i / 2) : i) * (bh + gap), right = i === o.ans, picked = i === o.pick;
      const fill = done && right ? mix(GOODC(), c.chip || '#FFFFFF', 0.15 * (1 - kr)) : done && picked ? mix(BADC(), c.chip || '#FFFFFF', 0.2) : (c.chip || c.soft || '#FFFFFF');
      ctx.save(); ctx.globalAlpha *= a * (done && !right && !picked ? 1 - 0.55 * kr : 1); ctx.translate(0, (1 - a) * 20);
      F.shape(ctx, g => rr(g, bx, by, bw, bh, bh * 0.28), fill, { stroke: done && right ? GOODC() : rgba(c.ink, 0.35), lw: 3, style: ST(c) });
      const lc = done && (right || picked) ? ONC() : c.gold; ctx.fillStyle = done && (right || picked) ? rgba(ONC(), 0.25) : rgba(c.gold, 0.18); ctx.beginPath(); ctx.arc(bx + bh * 0.55, by + bh / 2, bh * 0.32, 0, Math.PI * 2); ctx.fill();
      ctx.font = `900 ${size * 0.8}px ${c.nf || c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = lc; ctx.fillText(LET[i], bx + bh * 0.55, by + bh / 2 + 2);
      ctx.font = `600 ${size}px ${c.bf}`; ctx.textAlign = 'left'; ctx.fillStyle = done && (right || picked) ? ONC() : c.ink; ctx.fillText(String(txt), bx + bh * 1.05, by + bh / 2 + 2, bw - bh * 1.4);
      ctx.restore();
      if (done && right) mark(ctx, bx + bw - bh * 0.5, by + bh / 2, bh * 0.7, true, (u - rev) / 0.45);
      if (done && picked && !right) mark(ctx, bx + bw - bh * 0.5, by + bh / 2, bh * 0.7, false, (u - rev) / 0.45);
    });
    const rows = cols === 2 ? Math.ceil(n / 2) : n; return { bottom: top + rows * (bh + gap) - gap };
  }
  function truefalse(ctx, x, y, w, stmt, ans, o = {}) {
    const c = C(), u = o.u ?? 99, size = o.size || 52, rev = o.reveal ?? Infinity, done = u >= rev, kr = clamp((u - rev) / 0.5);
    const qh = question(ctx, stmt, x, y, w, size, u, c), by = y + qh + size * 1.2, bw = 300, bh = 150;
    [[true, '对', x - bw - 40], [false, '错', x + 40]].forEach(([v, label, bx], i) => {
      const a = appear(u, 0.8 + i * 0.3); if (a <= 0) return; const right = v === ans, pop = done && right ? 1 + 0.08 * Math.sin(Math.min(1, kr) * Math.PI) : 1;
      ctx.save(); ctx.globalAlpha *= a * (done && !right ? 1 - 0.6 * kr : 1); ctx.translate(bx + bw / 2, by + bh / 2); ctx.scale(pop, pop);
      F.shape(ctx, g => rr(g, -bw / 2, -bh / 2, bw, bh, 36), done && right ? GOODC() : (c.chip || '#FFFFFF'), { stroke: done && right ? GOODC() : rgba(c.ink, 0.35), lw: 3, style: ST(c) });
      ctx.font = `900 ${size * 1.5}px ${c.tf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = done && right ? ONC() : (v ? GOODC() : BADC()); ctx.fillText(label, -18, 4);
      ctx.restore(); mark(ctx, bx + bw - 34, by + 30, 62, v, done && right ? (u - rev) / 0.45 : 0);
    });
    return { bottom: by + bh };
  }
  function blank(ctx, x, y, str, ans, o = {}) {
    const c = C(), u = o.u ?? 99, rev = o.reveal ?? Infinity, kr = sm(clamp((u - rev) / 0.5)), parts = String(str).split(/_{2,}/), a = appear(u, 0.1);
    let size = o.size || 60; ctx.save(); ctx.font = `700 ${size}px ${c.bf}`;
    const slotW = Math.max(ctx.measureText(String(ans)).width + size, size * 3), total = () => parts.reduce((s, p) => s + ctx.measureText(p).width, 0) + slotW * (parts.length - 1);
    while (total() > F.W - 320 && size > 30) { size -= 2; ctx.font = `700 ${size}px ${c.bf}`; }
    let px = x - total() / 2; ctx.textBaseline = 'middle'; ctx.textAlign = 'left'; ctx.globalAlpha *= a;
    parts.forEach((p, i) => { ctx.fillStyle = c.ink; ctx.fillText(p, px, y); px += ctx.measureText(p).width;
      if (i < parts.length - 1) { ctx.strokeStyle = c.gold; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(px + 8, y + size * 0.55); ctx.lineTo(px + slotW - 8, y + size * 0.55); ctx.stroke();
        if (kr > 0) { ctx.save(); ctx.globalAlpha *= kr; ctx.fillStyle = c.gold; ctx.textAlign = 'center'; ctx.font = `900 ${size}px ${c.bf}`; ctx.fillText(String(ans), px + slotW / 2, y - (1 - kr) * 20); ctx.restore(); }
        else if (Math.floor(u * 2) % 2 === 0) { ctx.fillStyle = rgba(c.gold, 0.6); ctx.fillRect(px + slotW / 2 - 3, y - size * 0.4, 6, size * 0.8); }
        px += slotW; } });
    ctx.restore(); return { bottom: y + size };
  }
  function timer(ctx, x, y, r, sec, u, o = {}) {
    const c = C(), left = Math.max(0, sec - u), k = clamp(u / sec), hot = left <= 3, colr = hot ? BADC() : (o.color || c.gold), beat = hot && left > 0 ? 1 + 0.06 * Math.max(0, Math.cos((left % 1) * Math.PI * 2)) : 1;
    ctx.save(); ctx.translate(x, y); ctx.scale(beat, beat);
    ctx.strokeStyle = rgba(c.ink, 0.15); ctx.lineWidth = r * 0.16; ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 2); ctx.stroke();
    ctx.strokeStyle = colr; ctx.lineCap = 'round'; ctx.beginPath(); ctx.arc(0, 0, r, -Math.PI / 2, -Math.PI / 2 + (1 - k) * Math.PI * 2); ctx.stroke();
    ctx.fillStyle = colr; ctx.font = `900 ${r * 0.95}px ${c.nf || c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(String(Math.ceil(left)), 0, r * 0.05);
    ctx.restore(); if (o.label) { ctx.save(); ctx.fillStyle = c.dim; ctx.font = `600 ${Math.max(20, r * 0.36)}px ${c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(o.label, x, y + r * 1.5); ctx.restore(); }
  }
  K.quiz = { choice, truefalse, blank, timer, mark };
})();
