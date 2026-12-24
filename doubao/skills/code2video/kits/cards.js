// 积木：画面上的字和标注（普通脚本，挂在 window.KIT.cards；2D 片和 3D 模块片都能用）。
// 都是“给定时刻 t 画一次”的纯函数，透明度、弹出都按 t 算，不存状态。坐标是 1920×1080 画布上的像素。
// 透明度都和调用时的 ctx.globalAlpha 相乘：外面整组淡入淡出时，积木跟着淡。
//   wordCard   课文原词卡：白底大字 + 一条虚线指着实物（东西第一次出现时用，培智、低年级尤其要）
//   caption    两行要点框（准备段、讲要点时放画面下方）
//   pill       一行小条（跟做时把要点缩成一行放顶部，不挡脚）
//   subtitle   旁白字幕条
//   section    左上角“第几节 + 节名 + 进度条”面板
//   counter    右上角小面板（“第 2 个八拍（共 4 个）”“看示范 · 慢动作”）
//   beats      下方 8 个拍点，当前拍变红变大
//   trail      轨迹箭头：一串屏幕点画成渐显的粗线 + 箭头（画“接下来一个动作”要走的路）
//   burst      拍手、碰撞一下的放射线
//   star       一闪一闪的小星星
//   mark       右下角“示意动画”
(function () {
  const K = (window.KIT = window.KIT || {});
  const { clamp, sm, ramp, back, FONT } = window.FILM;
  const rr = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); };
  const fade = (t, t0, t1, a = 0.15, b = 0.2) => sm(ramp(t, t0, t0 + a)) * (1 - sm(ramp(t, t1 - b, t1)));

  function wordCard(ctx, { word, color = '#2f7a2f', anchor, offset = [0, -180], t, t0, t1, size = 72, W = 1920, ymax = 760 }) {
    if (t < t0 || t > t1 || !anchor) return;
    const pop = back(ramp(t, t0, t0 + 0.28)), a = fade(t, t0, t1, 0.12, 0.2);
    ctx.save(); ctx.globalAlpha *= a; ctx.font = `800 ${size}px ${FONT}`;
    const bw = ctx.measureText(word).width + size * 0.85, bh = size * 1.45;
    const cx = clamp(anchor.x + offset[0], bw / 2 + 30, W - bw / 2 - 30), cy = clamp(anchor.y + offset[1], bh / 2 + 30, ymax);
    ctx.strokeStyle = color; ctx.lineWidth = 4; ctx.setLineDash([2, 10]); ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(anchor.x, anchor.y); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(anchor.x, anchor.y, 9, 0, Math.PI * 2); ctx.fill();
    ctx.translate(cx, cy); ctx.scale(pop, pop);
    ctx.shadowColor = 'rgba(80,40,10,0.25)'; ctx.shadowBlur = 16; ctx.shadowOffsetY = 4; ctx.fillStyle = '#fffaf0'; rr(ctx, -bw / 2, -bh / 2, bw, bh, 22); ctx.fill(); ctx.shadowColor = 'transparent';
    ctx.strokeStyle = color; ctx.lineWidth = 5; ctx.stroke(); ctx.fillStyle = color; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(word, 0, size * 0.05);
    ctx.restore();
  }
  function caption(ctx, { main, detail = '', alpha = 1, y = 868, W = 1920, mainColor = '#c4520f', detailColor = '#3a2a1a', bg = 'rgba(255,250,240,0.93)' }) {
    if (alpha <= 0) return;
    ctx.save(); ctx.globalAlpha *= alpha; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `800 52px ${FONT}`; const w1 = ctx.measureText(main).width; ctx.font = `600 36px ${FONT}`; const w2 = detail ? ctx.measureText(detail).width : 0, bw = Math.max(w1, w2) + 90, bh = detail ? 136 : 88;
    ctx.fillStyle = bg; rr(ctx, W / 2 - bw / 2, y, bw, bh, 26); ctx.fill();
    ctx.fillStyle = mainColor; ctx.font = `800 52px ${FONT}`; ctx.fillText(main, W / 2, y + 44);
    if (detail) { ctx.fillStyle = detailColor; ctx.font = `600 36px ${FONT}`; ctx.fillText(detail, W / 2, y + 100); }
    ctx.restore();
  }
  function pill(ctx, { text, alpha = 1, y = 44, size = 32, W = 1920, color = '#3a2a1a', bg = 'rgba(255,250,240,0.93)' }) {
    if (alpha <= 0 || !text) return;
    ctx.save(); ctx.globalAlpha *= alpha; ctx.font = `700 ${size}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const bw = ctx.measureText(text).width + 64, bh = size * 2; ctx.fillStyle = bg; rr(ctx, W / 2 - bw / 2, y, bw, bh, bh / 2); ctx.fill(); ctx.fillStyle = color; ctx.fillText(text, W / 2, y + bh / 2 + 1);
    ctx.restore();
  }
  // 旁白字幕：lines 是时间轴里的 [{ at, len, text, who }]；who 有值时前面加“角色：”
  function subtitle(ctx, { lines, t, y = 960, size = 56, W = 1920, tail = 0.35, color = '#4a2c10', bg = 'rgba(255,250,240,0.9)', names = {} }) {
    let cur = null; for (const l of lines || []) if (t >= l.at - 0.05 && t < l.at + l.len + tail) cur = l;
    if (!cur) return;
    const a = sm(ramp(t, cur.at - 0.05, cur.at + 0.12)) * (1 - ramp(t, cur.at + cur.len + tail - 0.15, cur.at + cur.len + tail));
    const str = (cur.who && names[cur.who] ? names[cur.who] + '：' : '') + cur.text;
    ctx.save(); ctx.globalAlpha *= a; ctx.font = `800 ${size}px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const tw = ctx.measureText(str).width, bh = size * 1.6; ctx.fillStyle = bg; rr(ctx, W / 2 - tw / 2 - 40, y - bh / 2, tw + 80, bh, bh / 2); ctx.fill(); ctx.fillStyle = color; ctx.fillText(str, W / 2, y + 3);
    ctx.restore();
  }
  function section(ctx, { label, name, index, total, alpha = 1, tag = '' }) {
    if (alpha <= 0) return;
    ctx.save(); ctx.globalAlpha *= alpha; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(25,40,62,0.8)'; rr(ctx, 40, 36, 560, 132, 22); ctx.fill();
    ctx.textAlign = 'left'; ctx.fillStyle = '#ffd36b'; ctx.font = `700 34px ${FONT}`; ctx.fillText(label, 72, 74);
    ctx.fillStyle = '#fff'; ctx.font = `800 58px ${FONT}`; ctx.fillText(name, 72, 128);
    if (total) for (let k = 0; k < total; k++) { ctx.fillStyle = k < index ? '#7fb3ea' : k === index ? '#ff7a14' : 'rgba(255,255,255,0.35)'; const w = 560 / total - 10; rr(ctx, 40 + k * (w + 10), 180, w, 9, 4); ctx.fill(); }
    if (tag) { ctx.font = `700 26px ${FONT}`; const tw = ctx.measureText(tag).width + 40; ctx.fillStyle = 'rgba(255,122,20,0.92)'; rr(ctx, 40, 202, tw, 44, 22); ctx.fill(); ctx.fillStyle = '#fff'; ctx.textAlign = 'center'; ctx.fillText(tag, 40 + tw / 2, 225); }
    ctx.restore();
  }
  function counter(ctx, { text, alpha = 1, accent = false, W = 1920 }) {
    if (alpha <= 0) return;
    ctx.save(); ctx.globalAlpha *= alpha; ctx.font = `${accent ? 800 : 700} 38px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const bw = ctx.measureText(text).width + 64; ctx.fillStyle = accent ? 'rgba(255,122,20,0.95)' : 'rgba(25,40,62,0.8)'; rr(ctx, W - 40 - bw, 40, bw, 84, accent ? 42 : 22); ctx.fill(); ctx.fillStyle = '#fff'; ctx.fillText(text, W - 40 - bw / 2, 83);
    ctx.restore();
  }
  // b 是拍（0 是第一拍）；n 拍一组
  function beats(ctx, { b, n = 8, alpha = 1, y = 1012, gap = 92, W = 1920 }) {
    if (alpha <= 0) return;
    const k0 = ((Math.floor(b + 1e-4) % n) + n) % n, ph = b - Math.floor(b);
    ctx.save(); ctx.globalAlpha *= alpha; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (let k = 0; k < n; k++) {
      const x = W / 2 + (k - (n - 1) / 2) * gap, on = k === k0 && b >= 0, r = on ? 38 + 7 * (1 - clamp(ph * 3)) : 28;
      ctx.fillStyle = on ? '#e8402e' : k < k0 && b >= 0 ? 'rgba(25,40,62,0.75)' : 'rgba(25,40,62,0.45)'; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.font = `800 ${on ? 44 : 32}px ${FONT}`; ctx.fillText(String(k + 1), x, y + 2);
    }
    ctx.restore();
  }
  function trail(ctx, pts, alpha = 1, color = '#ff7a14') {
    if (!pts || pts.length < 3 || alpha <= 0) return;
    let len = 0; for (let i = 1; i < pts.length; i++) len += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y); if (len < 25) return;
    ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round'; const g0 = ctx.globalAlpha;
    for (const [col, wd] of [['rgba(255,255,255,0.85)', 15], [color, 8]]) for (let i = 1; i < pts.length; i++) { ctx.globalAlpha = g0 * alpha * (0.12 + 0.88 * i / (pts.length - 1)); ctx.strokeStyle = col; ctx.lineWidth = wd; ctx.beginPath(); ctx.moveTo(pts[i - 1].x, pts[i - 1].y); ctx.lineTo(pts[i].x, pts[i].y); ctx.stroke(); }
    const e = pts[pts.length - 1], d = pts[pts.length - 3], ang = Math.atan2(e.y - d.y, e.x - d.x);
    ctx.globalAlpha = g0 * alpha; ctx.translate(e.x, e.y); ctx.rotate(ang); ctx.fillStyle = color; ctx.strokeStyle = 'rgba(255,255,255,0.9)'; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(16, 0); ctx.lineTo(-12, -13); ctx.lineTo(-6, 0); ctx.lineTo(-12, 13); ctx.closePath(); ctx.stroke(); ctx.fill();
    ctx.restore();
  }
  function burst(ctx, p, u, color = '#ffb21e') {
    if (u < 0 || u > 1) return;
    ctx.save(); ctx.globalAlpha *= 1 - u; ctx.strokeStyle = color; ctx.lineWidth = 6; ctx.lineCap = 'round';
    for (let k = 0; k < 8; k++) { const a = k * Math.PI / 4 + 0.2, r0 = 30 + 40 * u, r1 = r0 + 26; ctx.beginPath(); ctx.moveTo(p.x + Math.cos(a) * r0, p.y + Math.sin(a) * r0); ctx.lineTo(p.x + Math.cos(a) * r1, p.y + Math.sin(a) * r1); ctx.stroke(); }
    ctx.restore();
  }
  function star(ctx, x, y, r, a = 1, color = '#ffd34d') {
    if (r <= 0.5 || a <= 0) return;
    ctx.save(); ctx.globalAlpha *= a; ctx.fillStyle = color; ctx.shadowColor = 'rgba(255,200,60,0.8)'; ctx.shadowBlur = 16;
    ctx.beginPath(); for (let k = 0; k < 8; k++) { const ang = k * Math.PI / 4, q = k % 2 ? r * 0.28 : r; ctx.lineTo(x + q * Math.cos(ang), y + q * Math.sin(ang)); } ctx.closePath(); ctx.fill(); ctx.restore();
  }
  function mark(ctx, text = '示意动画', W = 1920, H = 1080) { ctx.save(); ctx.textAlign = 'right'; ctx.textBaseline = 'middle'; ctx.fillStyle = 'rgba(40,50,60,0.55)'; ctx.font = `500 26px ${FONT}`; ctx.fillText(text, W - 40, H - 30); ctx.restore(); }
  K.cards = { rr, fade, wordCard, caption, pill, subtitle, section, counter, beats, trail, burst, star, mark };
})();
