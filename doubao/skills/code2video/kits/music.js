// 积木：乐谱（普通脚本，挂在 window.KIT.music）。五线谱、音符、旋律走谱、简谱、钢琴键盘、节拍器。音乐课、节奏、物理周期都能用。只由时间决定。
//   staff(ctx, x, y, w, o)              五线谱（(x, y) 第一线左端）：o { gap 线距, clef（画高音谱号）, time '4/4', color }；返回 pitchY('E4') → y
//   note(ctx, x, y, o)                  一个音符：o { dur 1 全 / 2 二分 / 4 四分 / 8 八分, color, active（高亮）, stemDown, r 符头大小 }
//   melody(ctx, x, y, w, notes, u, o)   旋律走谱：notes [{ p: 'C4', d: 拍数, lyric: '一' }]；o { bpm, t0, gap, color, head（当前音高亮色） }；当前那个音放大高亮，歌词在下面
//   jianpu(ctx, x, y, notes, u, o)      简谱：notes [{ n: 1–7（0 休止）, oct: 1 高八度点 / -1 低八度点, d: 拍数, lyric }]；o { bpm, t0, size, gap }
//   keyboard(ctx, x, y, w, h, o)        钢琴键盘：o { from 'C4', octaves, press ['E4', …]（按下的键，标亮）, labels（白键写唱名） }
//   metronome(ctx, x, y, h, u, o)       节拍器：摆杆按 bpm 左右摆，到拍点闪一下；o { bpm, color }
//   beatOf(u, o)                        第几拍：{ beat, frac }（按 bpm 和 t0）
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const STEP = { C: 0, D: 1, E: 2, F: 3, G: 4, A: 5, B: 6 }, SOLF = ['do', 're', 'mi', 'fa', 'sol', 'la', 'si'];
  const parse = p => { const m = /^([A-G])([#b]?)(\d)$/.exec(p || 'C4') || [0, 'C', '', '4']; return { step: STEP[m[1]], acc: m[2], oct: +m[3] }; };
  const diat = p => { const q = parse(p); return q.oct * 7 + q.step; };   // 自然音级序号（E4 是五线谱第一线）
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 700} ${o.size || 28}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  function staff(ctx, x, y, w, o = {}) {
    const c = C(), gap = o.gap || 26, colr = o.color || rgba(c.ink, 0.85);
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 2.2; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.moveTo(x, y + i * gap); ctx.lineTo(x + w, y + i * gap); ctx.stroke(); } ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x, y + 4 * gap); ctx.moveTo(x + w, y); ctx.lineTo(x + w, y + 4 * gap); ctx.stroke(); ctx.restore();
    if (o.clef !== false) clef(ctx, x + gap * 1.4, y, gap, colr);
    if (o.time) { const [a, b] = String(o.time).split('/'); txt(ctx, a, x + gap * 3.4, y + gap, { size: gap * 1.9, weight: 900, color: colr, font: c.nf }); txt(ctx, b, x + gap * 3.4, y + gap * 3, { size: gap * 1.9, weight: 900, color: colr, font: c.nf }); }
    const bottom = y + 4 * gap, e4 = diat('E4');
    return p => bottom - (diat(p) - e4) * gap / 2;
  }
  // 高音谱号：用曲线近似画出来（不依赖字体里有没有 𝄞）
  function clef(ctx, x, y, g, colr) {
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = g * 0.16; ctx.lineCap = 'round'; ctx.beginPath();
    ctx.moveTo(x + g * 0.2, y + g * 4.9); ctx.bezierCurveTo(x - g * 0.4, y + g * 5.3, x - g * 0.6, y + g * 4.3, x, y + g * 4.2);
    ctx.lineTo(x + g * 0.15, y - g * 1.2); ctx.bezierCurveTo(x + g * 0.3, y - g * 1.9, x + g * 1.1, y - g * 1.2, x + g * 0.6, y - g * 0.3);
    ctx.bezierCurveTo(x - g * 0.6, y + g * 1.4, x - g * 1.1, y + g * 2.6, x - g * 0.4, y + g * 3.4); ctx.bezierCurveTo(x + g * 0.4, y + g * 4.1, x + g * 1.4, y + g * 3.4, x + g * 1.1, y + g * 2.5);
    ctx.bezierCurveTo(x + g * 0.8, y + g * 1.7, x - g * 0.2, y + g * 1.9, x - g * 0.1, y + g * 2.8); ctx.stroke(); ctx.restore();
  }
  function note(ctx, x, y, o = {}) {
    const c = C(), r = o.r || 13, colr = o.color || (o.active ? c.gold : c.ink), d = o.dur || 4, s = o.active ? 1.25 : 1;
    ctx.save(); ctx.translate(x, y); ctx.scale(s, s); ctx.rotate(-0.35); if (o.active && (ST() === 'line' || ST() === 'glow')) { ctx.shadowColor = colr; ctx.shadowBlur = 16; }
    ctx.beginPath(); ctx.ellipse(0, 0, r * 1.25, r * 0.85, 0, 0, Math.PI * 2); if (d >= 4) { ctx.fillStyle = colr; ctx.fill(); } else { ctx.strokeStyle = colr; ctx.lineWidth = 3.5; ctx.stroke(); } ctx.restore();
    if (d >= 2) { const sx = o.stemDown ? x - r * 1.15 : x + r * 1.15, sy2 = o.stemDown ? y + r * 5.2 : y - r * 5.2; ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(sx, y); ctx.lineTo(sx, sy2); ctx.stroke(); if (d >= 8) { ctx.beginPath(); ctx.moveTo(sx, sy2); ctx.quadraticCurveTo(sx + r * 1.4 * (o.stemDown ? -1 : 1) * -1 + r * 1.6, sy2 + (o.stemDown ? -1 : 1) * r * 2, sx + r * 0.8, sy2 + (o.stemDown ? -1 : 1) * r * 3.4); ctx.stroke(); } ctx.restore(); }
  }
  const beatOf = (u, o = {}) => { const b = Math.max(0, (u - (o.t0 ?? 0.5)) * (o.bpm || F.TL.bpm || 90) / 60); return { beat: Math.floor(b), frac: b % 1, b }; };
  function curIndex(notes, b) { let acc = 0; for (let i = 0; i < notes.length; i++) { const d = notes[i].d || 1; if (b < acc + d) return i; acc += d; } return -1; }
  function melody(ctx, x, y, w, notes, u, o = {}) {
    const c = C(), gap = o.gap || 26, pitchY = staff(ctx, x, y, w, { gap, clef: true, time: o.time || '4/4' }), x0 = x + gap * 5, sp = (w - gap * 6) / Math.max(1, notes.reduce((a, n) => a + (n.d || 1), 0)), { b } = beatOf(u, o), ci = curIndex(notes, b);
    let acc = 0;
    notes.forEach((n, i) => { const nx = x0 + (acc + 0.5) * sp, ny = pitchY(n.p), on = i === ci, low = diat(n.p) < diat('B4');
      if (ny > y + 4 * gap + gap * 0.9) { ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.85); ctx.lineWidth = 2.2; for (let ly = y + 5 * gap; ly <= ny + 1; ly += gap) { ctx.beginPath(); ctx.moveTo(nx - 22, ly); ctx.lineTo(nx + 22, ly); ctx.stroke(); } ctx.restore(); }
      note(ctx, nx, ny, { dur: n.dur || ((n.d || 1) >= 4 ? 1 : (n.d || 1) >= 2 ? 2 : (n.d || 1) <= 0.5 ? 8 : 4), active: on, stemDown: !low, r: gap * 0.5 });
      if (n.lyric) txt(ctx, n.lyric, nx, y + 4 * gap + gap * 2.6, { size: gap * 1.25, weight: on ? 900 : 600, color: on ? (o.head || c.gold) : c.ink });
      acc += n.d || 1; });
    if (ci >= 0) { let a2 = 0; for (let i = 0; i < ci; i++) a2 += notes[i].d || 1; const hx = x0 + (a2 + (b - a2)) * sp; ctx.save(); ctx.strokeStyle = o.head || c.gold; ctx.globalAlpha *= 0.6; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(hx, y - gap * 1.5); ctx.lineTo(hx, y + 4 * gap + gap * 1.5); ctx.stroke(); ctx.restore(); }
    return ci;
  }
  function jianpu(ctx, x, y, notes, u, o = {}) {
    const c = C(), size = o.size || 64, gap = o.gap || size * 1.25, { b } = beatOf(u, o), ci = curIndex(notes, b);
    let xx = x;
    notes.forEach((n, i) => { const on = i === ci, colr = on ? (o.head || c.gold) : c.ink, d = n.d || 1;
      ctx.save(); if (on) { ctx.translate(xx, y); ctx.scale(1.18, 1.18); ctx.translate(-xx, -y); }
      txt(ctx, n.n === 0 ? '0' : String(n.n), xx, y, { size, weight: 800, color: colr, font: c.nf });
      if (n.oct > 0) { ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(xx, y - size * 0.72, size * 0.08, 0, Math.PI * 2); ctx.fill(); }
      if (n.oct < 0) { ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(xx, y + size * 0.7, size * 0.08, 0, Math.PI * 2); ctx.fill(); }
      if (d <= 0.5) { ctx.strokeStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(xx - size * 0.3, y + size * 0.55); ctx.lineTo(xx + size * 0.3, y + size * 0.55); ctx.stroke(); }
      ctx.restore();
      for (let k = 1; k < d; k++) txt(ctx, '-', xx + gap * k, y, { size, weight: 800, color: colr });
      if (n.lyric) txt(ctx, n.lyric, xx, y + size * 1.2, { size: size * 0.55, weight: on ? 900 : 600, color: on ? (o.head || c.gold) : c.dim });
      xx += gap * Math.max(1, d); });
    return ci;
  }
  function keyboard(ctx, x, y, w, h, o = {}) {
    const c = C(), from = parse(o.from || 'C4'), oct = o.octaves || 2, nW = oct * 7 + 1, kw = w / nW, press = new Set((o.press || []).map(p => { const q = parse(p); return q.oct * 12 + [0, 2, 4, 5, 7, 9, 11][q.step] + (q.acc === '#' ? 1 : q.acc === 'b' ? -1 : 0); })), base = from.oct * 12 + [0, 2, 4, 5, 7, 9, 11][from.step];
    for (let i = 0; i < nW; i++) { const st = (from.step + i) % 7, o2 = from.oct + Math.floor((from.step + i) / 7), midi = o2 * 12 + [0, 2, 4, 5, 7, 9, 11][st], on = press.has(midi);
      ctx.save(); ctx.fillStyle = on ? (c.gold || '#F6C453') : '#FFFFFF'; ctx.strokeStyle = '#222222'; ctx.lineWidth = 2; ctx.fillRect(x + i * kw, y, kw, h); ctx.strokeRect(x + i * kw, y, kw, h); ctx.restore();
      if (o.labels) txt(ctx, SOLF[st], x + i * kw + kw / 2, y + h - 26, { size: Math.min(24, kw * 0.36), weight: 700, color: on ? '#111111' : '#666666' }); }
    for (let i = 0; i < nW - 1; i++) { const st = (from.step + i) % 7; if (st === 2 || st === 6) continue; const o2 = from.oct + Math.floor((from.step + i) / 7), midi = o2 * 12 + [0, 2, 4, 5, 7, 9, 11][st] + 1, on = press.has(midi); ctx.fillStyle = on ? (c.gold || '#F6C453') : '#1B1B1F'; ctx.fillRect(x + (i + 1) * kw - kw * 0.3, y, kw * 0.6, h * 0.62); }
    void base;
  }
  function metronome(ctx, x, y, h, u, o = {}) {
    const c = C(), { beat, frac } = beatOf(u, { t0: 0, bpm: o.bpm }), a = Math.sin(Math.PI * (beat + frac)) * 0.45 * (beat % 2 ? -1 : 1), colr = o.color || c.gold;
    ctx.save(); ctx.fillStyle = c.chip || '#FFFFFF'; ctx.strokeStyle = c.ink; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x - h * 0.32, y); ctx.lineTo(x + h * 0.32, y); ctx.lineTo(x + h * 0.14, y - h); ctx.lineTo(x - h * 0.14, y - h); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.translate(x, y - h * 0.1); ctx.rotate(a); ctx.strokeStyle = colr; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, -h * 0.85); ctx.stroke(); ctx.fillStyle = colr; ctx.fillRect(-14, -h * 0.6, 28, 22); ctx.restore();
    if (frac < 0.12) { ctx.save(); ctx.globalAlpha *= 1 - frac / 0.12; ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(x, y - h - 30, 14, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
  }
  K.music = { staff, note, melody, jianpu, keyboard, metronome, beatOf, parse };
})();
