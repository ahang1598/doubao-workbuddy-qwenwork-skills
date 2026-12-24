// 积木：画风滤镜（film.json 写 "style": "vangogh" / "pixel" / "woodcut" / "halftone" / "cyanotype"，或风格卡自带 filter 时运行时自动用；普通脚本，挂在 window.KIT.brush）。
// 每一帧先照常画好（字卡、自由画面），再按画面颜色重画成一笔笔厚涂的短笔触：天空、大片色块里顺着漩涡走，物体边上顺着轮廓走，
// 笔触带一道亮边（像颜料堆起来），边缘描深蓝线。笔触位置固定（种子不变），只有方向缓缓转、颜色跟着画面变，帧间不闪。字幕不过滤镜。
(function () {
  const K = (window.KIT = window.KIT || {});
  const STYLES = {
    vangogh: { n: 9000, len: [14, 30], w: [5, 9], swirl: 0.75, outline: 'rgba(28,46,98,0.55)', light: 0.22, sat: 1.25, tint: [0, 0, 0] },
  };
  let SM = null, PTS = null, SRC = null;
  function setup(W, H, st) {
    SM = document.createElement('canvas'); SM.width = 320; SM.height = 180;
    SRC = document.createElement('canvas'); SRC.width = W; SRC.height = H;
    const r = window.FILM.rng(1889), cols = Math.round(Math.sqrt(st.n * W / H)), rows = Math.round(st.n / cols);
    PTS = [];
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) PTS.push({ x: (i + r()) / cols * W, y: (j + r()) / rows * H, l: st.len[0] + r() * (st.len[1] - st.len[0]), w: st.w[0] + r() * (st.w[1] - st.w[0]), j: r(), p: r() * 6.28 });
    for (let i = PTS.length - 1; i > 0; i--) { const k = Math.floor(r() * (i + 1)); [PTS[i], PTS[k]] = [PTS[k], PTS[i]]; }   // 打乱先后，避免一行行叠出条纹
  }
  const sat = (c, s) => { const m = (c[0] + c[1] + c[2]) / 3; return c.map(v => Math.max(0, Math.min(255, m + (v - m) * s))); };
  // 把 ctx 上已经画好的这一帧重画成笔触。t 用来让漩涡缓缓转
  // ───── 另外四种整帧滤镜（风格卡自带，或 film.json 写 style）：像素、版画、漫画网点、蓝晒。字幕不过滤镜 ─────
  let LO = null, LG = null;
  const lowres = (ctx, W, H, k) => { if (!LO || LO.width !== Math.round(W / k)) { LO = document.createElement('canvas'); LO.width = Math.round(W / k); LO.height = Math.round(H / k); LG = LO.getContext('2d', { willReadFrequently: true }); } LG.imageSmoothingEnabled = true; LG.drawImage(ctx.canvas, 0, 0, LO.width, LO.height); return LG; };
  const hex = h => { const v = (h || '#000000').replace('#', ''); return [parseInt(v.slice(0, 2), 16), parseInt(v.slice(2, 4), 16), parseInt(v.slice(4, 6), 16)]; };
  function pixel(ctx, W, H) {   // 每 4 像素一格（6 格时字卡小字看不清）、颜色压到风格卡的 16 色里，放大时不抹边
    const g = lowres(ctx, W, H, 4), im = g.getImageData(0, 0, LO.width, LO.height), d = im.data, L = window.FILM.look;
    const pal = L && L.pal ? [...new Set(['bg', 'bg2', 'ink', 'dim', 'gold', 'chip', 'c1', 'c2', 'c3', 'c4', 'line', 'skin', 'grass'].map(k => L.pal[k]).filter(v => /^#[0-9a-fA-F]{6}$/.test(v || '')))].map(hex) : null;
    if (pal && pal.length) for (let i = 0; i < d.length; i += 4) { let best = 0, bd = 1e9; for (let j = 0; j < pal.length; j++) { const dr = d[i] - pal[j][0], dg = d[i + 1] - pal[j][1], db = d[i + 2] - pal[j][2], dd = dr * dr * 0.3 + dg * dg * 0.59 + db * db * 0.11; if (dd < bd) { bd = dd; best = j; } } d[i] = pal[best][0]; d[i + 1] = pal[best][1]; d[i + 2] = pal[best][2]; }
    g.putImageData(im, 0, 0); ctx.save(); ctx.imageSmoothingEnabled = false; ctx.drawImage(LO, 0, 0, W, H); ctx.restore();
  }
  function woodcut(ctx, W, H, t) {   // 版画：只留墨色和纸色两三层，中间调是一道道刻线
    const g = lowres(ctx, W, H, 2), im = g.getImageData(0, 0, LO.width, LO.height), d = im.data, w = LO.width, L = window.FILM.look, ink = hex((L && L.pal && (L.pal.line || L.pal.ink)) || '#1A0E0A'), paper = hex((L && L.pal && L.pal.bg) || '#EFE6D2'), red = hex((L && L.pal && L.pal.gold) || '#C8381E');
    for (let i = 0, p = 0; i < d.length; i += 4, p++) {
      const x = p % w, y = (p / w) | 0, lum = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / 255, sat = Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]), reddish = d[i] > d[i + 1] * 1.35 && d[i] > d[i + 2] * 1.35 && sat > 60;
      const line = ((y + Math.round(Math.sin(x * 0.02) * 2)) % 5) < 2;
      const c = reddish ? red : lum < 0.3 ? ink : lum < 0.62 ? (line ? ink : paper) : paper;
      d[i] = c[0]; d[i + 1] = c[1]; d[i + 2] = c[2];
    }
    g.putImageData(im, 0, 0); ctx.save(); ctx.imageSmoothingEnabled = false; ctx.drawImage(LO, 0, 0, W, H); ctx.restore();
  }
  function halftone(ctx, W, H) {   // 漫画：颜色压成几档，暗部铺网点
    const g = lowres(ctx, W, H, 2), im = g.getImageData(0, 0, LO.width, LO.height), d = im.data, w = LO.width;
    for (let i = 0, p = 0; i < d.length; i += 4, p++) {
      const x = p % w, y = (p / w) | 0, lum = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / 255;
      for (let k = 0; k < 3; k++) d[i + k] = Math.min(255, Math.round(d[i + k] / 64) * 64 + 20);
      if (lum < 0.55) { const cx = (x % 5) - 2, cy = (y % 5) - 2, r = (0.55 - lum) * 6; if (cx * cx + cy * cy < r * r) { d[i] *= 0.35; d[i + 1] *= 0.35; d[i + 2] *= 0.35; } }
    }
    g.putImageData(im, 0, 0); ctx.save(); ctx.imageSmoothingEnabled = false; ctx.drawImage(LO, 0, 0, W, H); ctx.restore();
  }
  function cyanotype(ctx, W, H) {   // 蓝晒：亮的变白、暗的变普鲁士蓝
    const g = lowres(ctx, W, H, 2), im = g.getImageData(0, 0, LO.width, LO.height), d = im.data, blue = [24, 52, 140], white = [236, 242, 250];
    for (let i = 0; i < d.length; i += 4) { const lum = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / 255, k = Math.pow(lum, 1.3); for (let j = 0; j < 3; j++) d[i + j] = blue[j] + (white[j] - blue[j]) * k; }
    g.putImageData(im, 0, 0); ctx.save(); ctx.imageSmoothingEnabled = true; ctx.drawImage(LO, 0, 0, W, H); ctx.restore();
  }
  const ALT = { pixel, woodcut, halftone, cyanotype };
  function apply(ctx, W, H, t, name = 'vangogh') {
    if (ALT[name]) { ALT[name](ctx, W, H, t); return; }
    const st = STYLES[name] || STYLES.vangogh;
    if (!PTS) setup(W, H, st);
    const sg = SM.getContext('2d', { willReadFrequently: true }); sg.drawImage(ctx.canvas, 0, 0, SM.width, SM.height);
    const px = sg.getImageData(0, 0, SM.width, SM.height).data, sw = SM.width, sh = SM.height;
    const lum = (x, y) => { x = Math.max(0, Math.min(sw - 1, x)); y = Math.max(0, Math.min(sh - 1, y)); const i = (y * sw + x) * 4; return 0.3 * px[i] + 0.59 * px[i + 1] + 0.11 * px[i + 2]; };
    // 亮团（星星、月亮、灯）：周围的笔触沿同心圆转，像《星月夜》
    const blobs = [];
    for (let y = 2; y < sh - 2; y += 3) for (let x = 2; x < sw - 2; x += 3) {
      const L = lum(x, y); if (L < 205) continue;
      if (L >= lum(x - 3, y) && L >= lum(x + 3, y) && L >= lum(x, y - 3) && L >= lum(x, y + 3) && !blobs.some(b => Math.hypot(b.x - x, b.y - y) < 10)) blobs.push({ x, y });
      if (blobs.length > 14) break;
    }
    const BX = blobs.map(b => ({ x: b.x / sw * W, y: b.y / sh * H }));
    const g = SRC.getContext('2d'); g.drawImage(ctx.canvas, 0, 0);
    // 底：原画面稍微糊一点，笔触之间的缝不露白
    ctx.save(); ctx.filter = 'blur(3px) saturate(1.15)'; ctx.drawImage(SRC, 0, 0); ctx.filter = 'none';
    ctx.lineCap = 'round';
    for (const s of PTS) {
      const sx = Math.min(sw - 1, Math.floor(s.x / W * sw)), sy = Math.min(sh - 1, Math.floor(s.y / H * sh)), i = (sy * sw + sx) * 4;
      const gx = lum(sx + 1, sy) - lum(sx - 1, sy), gy = lum(sx, sy + 1) - lum(sx, sy - 1), edge = Math.min(1, Math.hypot(gx, gy) / 60);
      // 方向：边上顺着轮廓（垂直于亮度梯度），平处顺着漩涡场
      // 打旋的流场：几组大漩涡叠起来，随时间缓缓转
      const fx = Math.sin(s.y * 0.0062 + Math.sin(s.x * 0.0041 + t * 0.1) * 1.8), fy = Math.cos(s.x * 0.0055 + Math.cos(s.y * 0.0047 - t * 0.08) * 1.8);
      let ang = Math.atan2(fy, fx) * st.swirl + s.p * 0.12;
      let near = null, nd = 1e9; for (const b of BX) { const d = Math.hypot(s.x - b.x, s.y - b.y); if (d < nd) { nd = d; near = b; } }
      if (near && nd < 230) ang = Math.atan2(s.y - near.y, s.x - near.x) + Math.PI / 2 + Math.sin(nd * 0.05) * 0.12;   // 绕着亮团转
      const along = Math.atan2(gy, gx) + Math.PI / 2; if (edge > 0.25) ang = along;
      const bend = (s.j - 0.5) * s.l * 0.35;
      const c = sat([px[i], px[i + 1], px[i + 2]], st.sat), k = 0.88 + s.j * 0.24;
      const dx = Math.cos(ang) * s.l / 2, dy = Math.sin(ang) * s.l / 2;
      ctx.strokeStyle = `rgb(${c[0] * k | 0},${c[1] * k | 0},${c[2] * k | 0})`; ctx.lineWidth = s.w;
      const nx = -dy / (s.l / 2) * bend, ny = dx / (s.l / 2) * bend;   // 笔触带一点弯
      ctx.beginPath(); ctx.moveTo(s.x - dx, s.y - dy); ctx.quadraticCurveTo(s.x + nx, s.y + ny, s.x + dx, s.y + dy); ctx.stroke();
      ctx.strokeStyle = `rgba(255,250,235,${st.light * (0.4 + s.j * 0.6)})`; ctx.lineWidth = s.w * 0.28;   // 亮边：颜料堆起来的高光
      ctx.beginPath(); ctx.moveTo(s.x - dx - 1.5, s.y - dy - 1.5); ctx.lineTo(s.x + dx * 0.6 - 1.5, s.y + dy * 0.6 - 1.5); ctx.stroke();
      if (edge > 0.55 && s.j < 0.5) { ctx.strokeStyle = st.outline; ctx.lineWidth = 2.6; ctx.beginPath(); ctx.moveTo(s.x - dx * 0.8, s.y - dy * 0.8); ctx.lineTo(s.x + dx * 0.8, s.y + dy * 0.8); ctx.stroke(); }
    }
    ctx.restore();
  }
  K.brush = { apply, STYLES };
})();
