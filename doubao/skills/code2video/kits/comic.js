// 积木：漫画（普通脚本，挂在 window.KIT.comic）。分格版面（格子依次出现，每格里自己画）、集中线和动感线、拟声大字、旁白框、网点。
// 配“漫画”风格卡最搭；对话气泡用 KIT.type.bubble（kind 'shout' 是爆炸框，'think' 是云朵框）。只由时间决定。
//   page(ctx, layout, draw, o)       分格：layout '2x2'/'3h'（三横条）/'3v'（三竖条）/'1+2'（上大下二）/'2+1'/'L'（左大右二）或自己给 [[x, y, w, h], …]（都是 0–1）；
//                                    draw(i, r) 在第 i 格里画（已裁好，r { x, y, w, h, k 出现进度 }）；o { x, y, w, h（版面）, gap, border, u, t0, step（各格依次出现）, tilt（格子微斜） }
//   speedlines(ctx, x, y, o)         速度线：o { kind 'radial'（集中线，冲着 (x, y)）/'h'（横向动感线）, r0（中间留空半径）, n, color, seed, t（抖动）, alpha }
//   sfx(ctx, text, x, y, o)          拟声大字（“砰！”“嗖——”）：o { size, color, stroke, rot, k 0–1（弹出）, shake, t }
//   caption(ctx, text, x, y, o)      旁白框（方框黄底，(x, y) 左上角）：o { w（最大宽）, size, fill }
//   halftone(ctx, x, y, w, h, o)     网点渐变：o { color, dir 'down'/'up'/'radial', size（网点间距）, alpha }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, clamp, sm, back, rng } = F;
  const C = () => F.col();
  const dark = h => { const v = String(h || '#FFFFFF').replace('#', ''); return v.length >= 6 && (0.2126 * parseInt(v.slice(0, 2), 16) + 0.7152 * parseInt(v.slice(2, 4), 16) + 0.0722 * parseInt(v.slice(4, 6), 16)) / 255 < 0.4; };
  const LINE = () => { const c = C(); return dark(c.chip || c.bg) ? c.ink : '#111111'; };   // 格子是深色的就用浅色线
  const LAY = { '2x2': [[0, 0, 0.5, 0.5], [0.5, 0, 0.5, 0.5], [0, 0.5, 0.5, 0.5], [0.5, 0.5, 0.5, 0.5]], '3h': [[0, 0, 1, 1 / 3], [0, 1 / 3, 1, 1 / 3], [0, 2 / 3, 1, 1 / 3]], '3v': [[0, 0, 1 / 3, 1], [1 / 3, 0, 1 / 3, 1], [2 / 3, 0, 1 / 3, 1]],
    '1+2': [[0, 0, 1, 0.56], [0, 0.56, 0.5, 0.44], [0.5, 0.56, 0.5, 0.44]], '2+1': [[0, 0, 0.5, 0.44], [0.5, 0, 0.5, 0.44], [0, 0.44, 1, 0.56]], L: [[0, 0, 0.58, 1], [0.58, 0, 0.42, 0.5], [0.58, 0.5, 0.42, 0.5]] };
  function page(ctx, layout = '2x2', draw = () => {}, o = {}) {
    const c = C(), X = o.x ?? 120, Y = o.y ?? 80, Wd = o.w ?? F.W - 240, Hd = o.h ?? F.H - 260, gap = o.gap ?? 22, bd = o.border ?? 7, u = o.u ?? 99, t0 = o.t0 ?? 0, step = o.step ?? 0.6, R = rng(o.seed || 4);
    const cells = Array.isArray(layout) ? layout : (LAY[layout] || LAY['2x2']);
    cells.forEach(([a, b, w, h], i) => {
      const k = clamp((u - t0 - i * step) / 0.35), rx = X + a * Wd + gap / 2, ry = Y + b * Hd + gap / 2, rw = w * Wd - gap, rh = h * Hd - gap, tl = (o.tilt ?? 0.006) * (R() - 0.5) * 2;
      if (k <= 0) return; const p = back(k);
      ctx.save(); ctx.translate(rx + rw / 2, ry + rh / 2); ctx.rotate(tl); ctx.scale(0.92 + 0.08 * p, 0.92 + 0.08 * p); ctx.globalAlpha *= clamp(k * 1.6); ctx.translate(-(rx + rw / 2), -(ry + rh / 2));
      ctx.fillStyle = o.fill || c.chip || '#FFFFFF'; ctx.fillRect(rx, ry, rw, rh);
      ctx.save(); ctx.beginPath(); ctx.rect(rx, ry, rw, rh); ctx.clip(); draw(i, { x: rx, y: ry, w: rw, h: rh, k }); ctx.restore();
      ctx.strokeStyle = o.color || LINE(); ctx.lineWidth = bd; ctx.lineJoin = 'miter'; ctx.strokeRect(rx, ry, rw, rh); ctx.restore();
    });
  }
  function speedlines(ctx, x, y, o = {}) {
    const R = rng(o.seed || 9), n = o.n || 90, colr = o.color || LINE(), t = o.t || 0, jit = Math.floor(t * 12);
    ctx.save(); ctx.globalAlpha *= o.alpha ?? 0.85; ctx.fillStyle = colr;
    if ((o.kind || 'radial') === 'radial') { const r0 = o.r0 ?? 260, far = Math.hypot(F.W, F.H); for (let i = 0; i < n; i++) { const a = (i + R() * 0.8) / n * Math.PI * 2 + ((jit * 7 + i) % 5) * 0.002, w = 0.004 + R() * 0.012, r1 = r0 * (1 + R() * 0.5); ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1); ctx.lineTo(x + Math.cos(a - w) * far, y + Math.sin(a - w) * far); ctx.lineTo(x + Math.cos(a + w) * far, y + Math.sin(a + w) * far); ctx.closePath(); ctx.fill(); } }
    else { const x0 = o.x0 ?? 0, x1 = o.x1 ?? F.W, y0 = o.y0 ?? 0, y1 = o.y1 ?? F.H; for (let i = 0; i < n; i++) { const yy = y0 + R() * (y1 - y0), len = (x1 - x0) * (0.2 + R() * 0.5), sx = x0 + R() * (x1 - x0) - ((t * 900 * (0.6 + R())) % (x1 - x0)), th = 1 + R() * 4; ctx.beginPath(); ctx.moveTo(sx, yy); ctx.lineTo(sx + len, yy - th / 2); ctx.lineTo(sx + len, yy + th / 2); ctx.closePath(); ctx.fill(); } }
    ctx.restore();
  }
  function sfx(ctx, text, x, y, o = {}) {
    const c = C(), k = o.k == null ? 1 : clamp(o.k), p = back(k); if (p <= 0) return;
    const size = o.size || 150, sh = o.shake ? Math.sin((o.t || 0) * 60) * o.shake * (1 - k * 0.5) : 0;
    ctx.save(); ctx.translate(x + sh, y); ctx.rotate(o.rot ?? -0.12); ctx.scale(p, p); ctx.transform(1, 0, -0.18, 1, 0, 0);
    ctx.font = `900 ${size}px ${c.tf || c.bf}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineJoin = 'round';
    ctx.lineWidth = size * 0.22; ctx.strokeStyle = '#111111'; ctx.strokeText(text, 6, 8); ctx.lineWidth = size * 0.16; ctx.strokeStyle = o.stroke || '#FFFFFF'; ctx.strokeText(text, 0, 0);
    const g = ctx.createLinearGradient(0, -size / 2, 0, size / 2); g.addColorStop(0, o.color || c.gold || '#FFCC00'); g.addColorStop(1, mix(o.color || c.gold || '#FFCC00', '#D23B2C', 0.55)); ctx.fillStyle = g; ctx.fillText(text, 0, 0);
    ctx.restore();
  }
  function caption(ctx, text, x, y, o = {}) {
    const c = C(), size = o.size || 34, lines = K.shots.wrap(text, Math.floor((o.w || 600) / size)).map(l => l.map(t => t.replace(/^【|】$/g, '')).join(''));
    ctx.save(); ctx.font = `700 ${size}px ${c.bf}`; const w = Math.max(...lines.map(l => ctx.measureText(l).width)) + size * 1.2, h = lines.length * size * 1.3 + size * 0.8;
    ctx.fillStyle = o.fill || '#FFF3B0'; ctx.fillRect(x, y, w, h); ctx.strokeStyle = '#111111'; ctx.lineWidth = 4; ctx.strokeRect(x, y, w, h);
    ctx.fillStyle = '#111111'; ctx.textBaseline = 'middle'; lines.forEach((l, i) => ctx.fillText(l, x + size * 0.6, y + size * 0.4 + (i + 0.5) * size * 1.3)); ctx.restore();
    return { w, h };
  }
  function halftone(ctx, x, y, w, h, o = {}) {
    const s = o.size || 16, colr = o.color || LINE(), dir = o.dir || 'down';
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip(); ctx.fillStyle = colr; ctx.globalAlpha *= o.alpha ?? 0.35;
    for (let yy = y; yy <= y + h + s; yy += s) for (let xx = x + ((Math.round((yy - y) / s)) % 2) * s / 2; xx <= x + w + s; xx += s) {
      const k = dir === 'down' ? (yy - y) / h : dir === 'up' ? 1 - (yy - y) / h : 1 - Math.hypot(xx - x - w / 2, yy - y - h / 2) / (Math.hypot(w, h) / 2);
      const r = s * 0.48 * clamp(k); if (r > 0.4) { ctx.beginPath(); ctx.arc(xx, yy, r, 0, Math.PI * 2); ctx.fill(); } }
    ctx.restore();
  }
  K.comic = { page, speedlines, sfx, caption, halftone, LAYOUTS: Object.keys(LAY) };
})();
