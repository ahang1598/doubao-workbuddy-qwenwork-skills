// 积木：地理剖面（普通脚本，挂在 window.KIT.section）。地球内部圈层（切开一角）、岩层（可带断层、褶皱、化石）、土壤剖面、
// 地形剖面（地上河、V 形谷、U 形谷）、火山剖面、板块边界（张裂、碰撞、俯冲）。讲地理、地质。只由时间决定。
//   earth(ctx, x, y, r, o)                 地球内部圈层：o { k 0–1（切口张开）, labels（默认写）, bounds（写莫霍面、古登堡面） }
//   strata(ctx, x, y, w, h, layers, o)     岩层（(x, y) 左上角）：layers 从下往上（老 → 新）[{ name, color, h 相对厚度, fossil 'shell'/'fish'/'leaf'/'bone' }]；
//                                          o { fold（褶皱幅度，像素）, waves, fault { at 0–1（断层在顶边的位置）, dip（倾角，度）, off（错开多少像素）, k 0–1 }, labels, age（写“老”“新”） }
//   soil(ctx, x, y, w, h, o)               森林土壤剖面（有机层、腐殖质层、淋溶层、淀积层、母质层、母岩层）：o { labels, roots, hl [层号…] }
//   terrain(ctx, x, y, w, h, o)            地形剖面：o { preset 'suspended'（地上河）/'vvalley'/'uvalley', pts [[0–1, 0–1], …]（自己给高度）, waters [{ x0, x1, level }], k 0–1（水位涨）, labels }
//   volcano(ctx, x, y, s, o)               火山剖面（(x, y) 地面中心）：o { k 0–1（喷发强度）, t, labels }
//   plates(ctx, x, y, w, h, kind, o)       板块边界：kind 'diverge'（张裂）/'collide'（碰撞）/'subduct'（俯冲）；o { k 0–1（板块移动、山长高）, t, labels }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, rng } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2, stroke: o.stroke, alpha: o.alpha, style: o.style ?? (ST() === 'line' ? 'line' : ST() === 'sketch' ? 'sketch' : 'flat') });
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 700} ${o.size || 28}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle';
    if (o.halo !== false) { ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.strokeStyle = rgba(c.bg, 0.85); ctx.strokeText(s, x, y); } ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  const lead = (ctx, x0, y0, x1, y1) => { const c = C(); ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.7); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke(); ctx.fillStyle = c.ink; ctx.beginPath(); ctx.arc(x0, y0, 4, 0, Math.PI * 2); ctx.fill(); ctx.restore(); };
  const arrow = (ctx, x0, y0, x1, y1, colr, w = 7) => { ctx.save(); ctx.strokeStyle = colr; ctx.fillStyle = colr; ctx.lineWidth = w; ctx.lineCap = 'round'; const a = Math.atan2(y1 - y0, x1 - x0), hx = x1 - Math.cos(a) * w * 2.4, hy = y1 - Math.sin(a) * w * 2.4; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(hx, hy); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(hx - Math.sin(a) * w * 1.6, hy + Math.cos(a) * w * 1.6); ctx.lineTo(hx + Math.sin(a) * w * 1.6, hy - Math.cos(a) * w * 1.6); ctx.closePath(); ctx.fill(); ctx.restore(); };
  // 地球：半径比例按真实（地幔/外核界面 0.545、内核 0.19、上下地幔 0.896），地壳太薄，放大到 0.035 才看得见
  const LAYERS = [['地壳', 1, '#8C6A4F'], ['上地幔', 0.965, '#C9563C'], ['下地幔', 0.896, '#D9733F'], ['外核', 0.545, '#EDA040'], ['内核', 0.19, '#F6D46B']];
  function earth(ctx, x, y, r, o = {}) {
    const k = sm(clamp(o.k ?? 1)), a0 = -Math.PI / 2, a1 = a0 + k * Math.PI / 2;
    LAYERS.forEach(([, f, colr]) => P(ctx, g => g.arc(x, y, r * f, 0, Math.PI * 2), colr, { stroke: shade(colr, 0.75), lw: 1.5 }));
    // 没切开的部分盖上地表（海洋和几块陆地）
    ctx.save(); ctx.beginPath(); ctx.moveTo(x, y); ctx.arc(x, y, r + 1, a1, a0 + Math.PI * 2); ctx.closePath(); ctx.clip();
    P(ctx, g => g.arc(x, y, r, 0, Math.PI * 2), '#3F7FB5', { stroke: '#2C5F8A' });
    const R = rng(7); for (let i = 0; i < 7; i++) { const ang = R() * Math.PI * 2, d = R() * r * 0.7, rx = r * (0.14 + R() * 0.16), ry = rx * (0.5 + R() * 0.4); P(ctx, g => g.ellipse(x + Math.cos(ang) * d, y + Math.sin(ang) * d, rx, ry, R() * 3, 0, Math.PI * 2), '#6FA35A', { stroke: null }); }
    ctx.restore();
    // 球面高光
    ctx.save(); const hg = ctx.createRadialGradient(x - r * 0.4, y - r * 0.4, 0, x - r * 0.4, y - r * 0.4, r * 1.2); hg.addColorStop(0, 'rgba(255,255,255,0.18)'); hg.addColorStop(1, 'rgba(0,0,0,0.18)'); ctx.fillStyle = hg; ctx.beginPath(); ctx.moveTo(x, y); ctx.arc(x, y, r, a1, a0 + Math.PI * 2); ctx.closePath(); ctx.fill(); ctx.restore();
    if (k > 0.6 && o.labels !== false) {
      const al = clamp((k - 0.6) / 0.3), mid = a0 + Math.PI / 4;
      const marks = [['地壳', 0.983], ['地幔', 0.75], ['外核', 0.37], ['内核', 0.08]];
      marks.forEach(([name, f], i) => { const px = x + Math.cos(mid) * r * f, py = y + Math.sin(mid) * r * f, lx = x + r + 70, ly = y - r * 0.85 + i * r * 0.36; ctx.save(); ctx.globalAlpha *= al; lead(ctx, px, py, lx - 12, ly); txt(ctx, name, lx, ly, { align: 'left', size: Math.max(24, r * 0.12) }); ctx.restore(); });
      if (o.bounds) { ctx.save(); ctx.globalAlpha *= al; const c = C(), fs = Math.max(20, r * 0.085); for (const [name, f, depth] of [['莫霍面', 0.965, ''], ['古登堡面', 0.545, '约 2900 千米']]) { const yy = y - r * f; ctx.strokeStyle = c.ink; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x - 14, yy); ctx.lineTo(x + 14, yy); ctx.stroke(); txt(ctx, name, x - 22, yy + (f > 0.9 ? 12 : 0), { size: fs, align: 'right' }); if (depth) txt(ctx, depth, x - 22, yy + fs * 1.15, { size: fs * 0.8, align: 'right', weight: 500 }); } ctx.restore(); }
    }
  }
  // 化石小图
  function fossil(ctx, kind, x, y, s) {
    ctx.save(); ctx.strokeStyle = 'rgba(40,30,20,0.75)'; ctx.fillStyle = 'rgba(245,235,215,0.55)'; ctx.lineWidth = 2.2; ctx.lineCap = 'round';
    if (kind === 'shell') { const A = Math.PI * 4; ctx.beginPath(); ctx.arc(x, y, s * 0.42, 0, Math.PI * 2); ctx.fill(); ctx.beginPath(); for (let a = 0; a <= A; a += 0.12) { const rr = s * 0.42 * Math.exp(0.16 * (a - A)); const px = x + Math.cos(a) * rr, py = y + Math.sin(a) * rr; a === 0 ? ctx.moveTo(px, py) : ctx.lineTo(px, py); } ctx.stroke(); ctx.lineWidth = 1.4; for (let a = A - Math.PI * 2; a < A; a += 0.4) { const r1 = s * 0.42 * Math.exp(0.16 * (a - A)), r0 = r1 * 0.55; ctx.beginPath(); ctx.moveTo(x + Math.cos(a) * r0, y + Math.sin(a) * r0); ctx.lineTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1); ctx.stroke(); } }
    else if (kind === 'fish') { ctx.beginPath(); ctx.ellipse(x, y, s * 0.4, s * 0.16, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x + s * 0.38, y); ctx.lineTo(x + s * 0.6, y - s * 0.16); ctx.lineTo(x + s * 0.6, y + s * 0.16); ctx.closePath(); ctx.stroke(); for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.moveTo(x + i * s * 0.08, y - s * 0.13); ctx.lineTo(x + i * s * 0.08, y + s * 0.13); ctx.stroke(); } }
    else if (kind === 'leaf') { ctx.beginPath(); ctx.moveTo(x - s * 0.4, y + s * 0.1); ctx.quadraticCurveTo(x, y - s * 0.35, x + s * 0.4, y - s * 0.05); ctx.quadraticCurveTo(x, y + s * 0.3, x - s * 0.4, y + s * 0.1); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x - s * 0.4, y + s * 0.1); ctx.lineTo(x + s * 0.4, y - s * 0.05); ctx.stroke(); }
    else { ctx.lineWidth = s * 0.09; ctx.beginPath(); ctx.moveTo(x - s * 0.3, y); ctx.lineTo(x + s * 0.3, y); ctx.stroke(); for (const sx of [-1, 1]) for (const sy of [-1, 1]) { ctx.beginPath(); ctx.arc(x + sx * s * 0.33, y + sy * s * 0.06, s * 0.08, 0, Math.PI * 2); ctx.fillStyle = 'rgba(245,235,215,0.9)'; ctx.fill(); ctx.stroke(); } }
    ctx.restore();
  }
  const ROCK = ['#B9915F', '#D7B98A', '#9C7B5B', '#C9A27A', '#8E8A7C', '#C47E5A', '#A9A28C'];
  function strata(ctx, x, y, w, h, layers, o = {}) {
    const c = C(), n = layers.length, tot = layers.reduce((s, l) => s + (l.h || 1), 0), fold = o.fold || 0, waves = o.waves || 1, f = o.fault, fk = f ? sm(clamp(f.k ?? 1)) : 0;
    const cum = [0]; layers.forEach(l => cum.push(cum[cum.length - 1] + (l.h || 1)));
    const yb = (i, xx) => y + h - cum[i] / tot * h - fold * Math.sin((xx - x) / w * Math.PI * 2 * waves);
    const fx0 = f ? x + (f.at ?? 0.5) * w : 0, dx = f ? h / Math.tan((f.dip ?? 60) * Math.PI / 180) : 0, off = f ? (f.off ?? 60) * fk : 0;
    const side = (s) => { // s = 0 左盘、1 右盘
      ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
      if (f) { ctx.beginPath(); if (s === 0) { ctx.moveTo(x - 2, y - 2); ctx.lineTo(fx0, y - 2); ctx.lineTo(fx0 + dx, y + h + 2); ctx.lineTo(x - 2, y + h + 2); } else { ctx.moveTo(fx0, y - 2); ctx.lineTo(x + w + 2, y - 2); ctx.lineTo(x + w + 2, y + h + 2); ctx.lineTo(fx0 + dx, y + h + 2); } ctx.closePath(); ctx.clip(); }
      const sh = s === 1 ? off : 0;
      for (let i = 0; i < n; i++) { const l = layers[i], colr = l.color || ROCK[i % ROCK.length];
        P(ctx, g => { g.moveTo(x, yb(i, x) + sh); for (let xx = x; xx <= x + w + 8; xx += 8) g.lineTo(xx, yb(i, xx) + sh); for (let xx = x + w + 8; xx >= x; xx -= 8) g.lineTo(xx, yb(i + 1, xx) + sh); g.closePath(); }, colr, { stroke: shade(colr, 0.7), lw: 1.5 });
        const R = rng(31 + i * 7); ctx.fillStyle = rgba(shade(colr, 0.62), 0.5); for (let j = 0; j < w / 22; j++) { const xx = x + R() * w, yy = lerp(yb(i, xx), yb(i + 1, xx), 0.2 + R() * 0.6) + sh; i % 2 ? ctx.fillRect(xx, yy, 10 + R() * 12, 2) : (ctx.beginPath(), ctx.arc(xx, yy, 1.5 + R() * 1.6, 0, Math.PI * 2), ctx.fill()); }
        if (l.fossil) { const fxx = x + w * (s === 1 && f ? 0.78 : 0.3), fy = lerp(yb(i, fxx), yb(i + 1, fxx), 0.5) + sh; fossil(ctx, l.fossil, fxx, fy, Math.min(90, (yb(i, fxx) - yb(i + 1, fxx)) * 0.9)); }
      }
      ctx.restore();
    };
    side(0); if (f) { side(1); ctx.save(); ctx.strokeStyle = c.c2 || '#C0392B'; ctx.lineWidth = 5; ctx.setLineDash([16, 10]); ctx.beginPath(); ctx.moveTo(fx0, y); ctx.lineTo(fx0 + dx, y + h); ctx.stroke(); ctx.restore();
      if (fk > 0.05) { const mx = fx0 + dx * 0.5; arrow(ctx, mx - 40, y + h * 0.5 - 50, mx - 40, y + h * 0.5 - 50 - 50 * fk, c.ink, 5); arrow(ctx, mx + 40, y + h * 0.5 + 10, mx + 40, y + h * 0.5 + 10 + 50 * fk, c.ink, 5); } }
    ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.8); ctx.lineWidth = 3; ctx.strokeRect(x, y, w, h); ctx.restore();
    if (o.labels !== false) layers.forEach((l, i) => { if (!l.name) return; const top = Math.max(y, yb(i + 1, x + w) + (f ? off : 0)), bot = Math.min(y + h, yb(i, x + w) + (f ? off : 0)); if (bot - top < 22) return; txt(ctx, l.name, x + w + 24, (top + bot) / 2, { align: 'left', size: 26 }); });
    if (o.age) { arrow(ctx, x - 40, y + h - 10, x - 40, y + 20, c.dim, 4); txt(ctx, '新', x - 40, y - 4, { size: 24, color: c.dim }); txt(ctx, '老', x - 40, y + h + 24, { size: 24, color: c.dim }); }
  }
  const SOIL = [['有机层', 0.07, '#3B2A1E'], ['腐殖质层', 0.17, '#4E3524'], ['淋溶层', 0.15, '#B59C82'], ['淀积层', 0.2, '#9A5B3A'], ['母质层', 0.2, '#C7A77E'], ['母岩层', 0.21, '#8E8A84']];
  function soil(ctx, x, y, w, h, o = {}) {
    const c = C(); let yy = y;
    // 地面上的草
    ctx.save(); ctx.strokeStyle = '#5E9A44'; ctx.lineWidth = 3; ctx.lineCap = 'round'; const R0 = rng(5); for (let i = 0; i < w / 9; i++) { const gx = x + R0() * w, gh = 14 + R0() * 22; ctx.beginPath(); ctx.moveTo(gx, y); ctx.quadraticCurveTo(gx + (R0() - 0.5) * 10, y - gh * 0.6, gx + (R0() - 0.5) * 16, y - gh); ctx.stroke(); } ctx.restore();
    const labels = []; ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    SOIL.forEach(([name, f, colr], i) => { const hh = f * h, hl = (o.hl || []).includes(i); P(ctx, g => { g.moveTo(x, yy); for (let xx = x; xx <= x + w; xx += 20) g.lineTo(xx, yy + (i ? Math.sin(xx * 0.05 + i) * 4 : 0)); g.lineTo(x + w, yy + hh); g.lineTo(x, yy + hh); g.closePath(); }, colr, { stroke: null });
      const R = rng(11 + i); if (i >= 4) { for (let j = 0; j < (i === 5 ? 9 : 16); j++) { const sx = x + R() * w, sy = yy + R() * hh, sr = (i === 5 ? 22 : 6) + R() * (i === 5 ? 26 : 8); P(ctx, g => g.ellipse(sx, sy, sr, sr * 0.7, R() * 3, 0, Math.PI * 2), shade(colr, 0.8 + R() * 0.3), { stroke: shade(colr, 0.6), lw: 1.2 }); } }
      if (hl) { ctx.save(); ctx.strokeStyle = c.gold; ctx.lineWidth = 6; ctx.strokeRect(x - 4, yy, w + 8, hh); ctx.restore(); }
      labels.push([name, yy + hh / 2, hl]); yy += hh; });
    if (o.roots !== false) { ctx.save(); ctx.strokeStyle = 'rgba(214,190,150,0.8)'; ctx.lineCap = 'round'; const R = rng(9); for (let i = 0; i < 6; i++) { let rx = x + (i + 0.5) * w / 6, ry = y; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(rx, ry); for (let j = 0; j < 8; j++) { rx += (R() - 0.5) * 30; ry += h * 0.05 * (0.6 + R() * 0.6); ctx.lineTo(rx, ry); ctx.lineWidth = 4 - j * 0.4; } ctx.stroke(); } ctx.restore(); }
    ctx.restore();
    for (const [name, ly, hl] of labels) { if (o.labels !== false) txt(ctx, name, x + w + 24, ly, { align: 'left', size: 26, color: hl ? c.gold : c.ink }); }
    ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.7); ctx.lineWidth = 3; ctx.strokeRect(x, y, w, h); ctx.restore();
  }
  // 地形剖面：pts 里 x、高度都是 0–1；地上河 = 河床高出两岸地面，靠大堤挡着
  const TERR = {
    suspended: { pts: [[0, 0.22], [0.25, 0.24], [0.36, 0.26], [0.4, 0.62], [0.43, 0.62], [0.45, 0.44], [0.55, 0.44], [0.57, 0.62], [0.6, 0.62], [0.64, 0.26], [0.75, 0.24], [1, 0.22]], waters: [{ x0: 0.43, x1: 0.57, level: 0.58 }], labels: [['大堤', 0.415, 0.62, -1], ['地面', 0.15, 0.22, -1], ['大堤', 0.585, 0.62, -1]] },
    vvalley: { pts: [[0, 0.8], [0.15, 0.78], [0.42, 0.25], [0.48, 0.12], [0.52, 0.12], [0.58, 0.25], [0.85, 0.78], [1, 0.8]], waters: [{ x0: 0.46, x1: 0.54, level: 0.18 }], labels: [['V 形谷', 0.5, 0.5, 0]] },
    uvalley: { pts: [[0, 0.82], [0.12, 0.8], [0.2, 0.55], [0.26, 0.3], [0.34, 0.18], [0.5, 0.15], [0.66, 0.18], [0.74, 0.3], [0.8, 0.55], [0.88, 0.8], [1, 0.82]], waters: [], labels: [['U 形谷', 0.5, 0.5, 0]] } };
  function terrain(ctx, x, y, w, h, o = {}) {
    const c = C(), pre = TERR[o.preset] || {}, pts = o.pts || pre.pts || [[0, 0.3], [1, 0.3]], waters = o.waters || pre.waters || [], k = sm(clamp(o.k ?? 1));
    const gy = v => y + h - v * h, gx = v => x + v * w, at = xr => { for (let i = 1; i < pts.length; i++) if (xr <= pts[i][0]) { const [a, b] = [pts[i - 1], pts[i]]; return lerp(a[1], b[1], (xr - a[0]) / (b[0] - a[0] || 1)); } return pts[pts.length - 1][1]; };
    for (const wt of waters) { const lv = lerp(Math.min(...[wt.x0, wt.x1].map(at)) - 0.02, wt.level, k); ctx.save(); ctx.beginPath(); ctx.rect(gx(wt.x0), gy(lv), gx(wt.x1) - gx(wt.x0), h); ctx.clip(); P(ctx, g => g.rect(gx(wt.x0) - 2, gy(lv), gx(wt.x1) - gx(wt.x0) + 4, gy(0) - gy(lv)), '#4F8FC4', { stroke: null }); ctx.strokeStyle = 'rgba(255,255,255,0.6)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(gx(wt.x0), gy(lv)); ctx.lineTo(gx(wt.x1), gy(lv)); ctx.stroke(); ctx.restore(); }
    const ground = g => { g.moveTo(gx(0), gy(0) + 2); pts.forEach(([a, b]) => g.lineTo(gx(a), gy(b))); g.lineTo(gx(1), gy(0) + 2); g.closePath(); };
    P(ctx, ground, '#B7935F', { stroke: shade('#B7935F', 0.65), lw: 2.5 });
    ctx.save(); ctx.beginPath(); ground(ctx); ctx.clip(); [[0.12, '#A4824F'], [0.22, '#94744A']].forEach(([d, colr]) => { ctx.strokeStyle = rgba(colr, 0.8); ctx.lineWidth = 3; ctx.beginPath(); pts.forEach(([a, b], i) => i ? ctx.lineTo(gx(a), gy(b) + d * h) : ctx.moveTo(gx(a), gy(b) + d * h)); ctx.stroke(); }); ctx.restore();
    ctx.save(); ctx.strokeStyle = '#6FA35A'; ctx.lineWidth = 5; ctx.beginPath(); pts.forEach(([a, b], i) => i ? ctx.lineTo(gx(a), gy(b) - 2) : ctx.moveTo(gx(a), gy(b) - 2)); ctx.stroke(); ctx.restore();
    if (o.labels !== false) for (const [name, lx, ly, side] of (o.labelList || pre.labels || [])) txt(ctx, name, gx(lx), gy(ly) + (side < 0 ? -34 : side > 0 ? 34 : 0), { size: 28 });
    if (o.preset === 'suspended' && o.labels !== false) { const red = c.c2 || '#C0392B', ax = gx(0.5), y0 = gy(0.24), y1 = gy(0.44) + 3; ctx.save(); ctx.setLineDash([10, 8]); ctx.strokeStyle = rgba(red, 0.9); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(gx(0.2), y0); ctx.lineTo(gx(0.8), y0); ctx.stroke(); ctx.setLineDash([]); ctx.fillStyle = red; ctx.beginPath(); ctx.moveTo(ax, y0 - 2); ctx.lineTo(ax, y1 + 10); ctx.stroke(); for (const [yy, d] of [[y1, 1], [y0, -1]]) { ctx.beginPath(); ctx.moveTo(ax, yy); ctx.lineTo(ax - 9, yy + d * 16); ctx.lineTo(ax + 9, yy + d * 16); ctx.closePath(); ctx.fill(); } ctx.restore(); txt(ctx, '河床高出地面', ax + 18, (y0 + y1) / 2, { size: 26, color: red, align: 'left' }); }
  }
  function volcano(ctx, x, y, s, o = {}) {
    const c = C(), k = clamp(o.k ?? 0), t = o.t || 0, R = rng(13);
    // 地下：岩层和岩浆房
    P(ctx, g => g.rect(x - s * 1.6, y, s * 3.2, s * 0.9), '#8A6E55', { stroke: null });
    P(ctx, g => g.ellipse(x, y + s * 0.62, s * 0.5, s * 0.18, 0, 0, Math.PI * 2), '#E2572B', { stroke: '#9E2F14' });
    // 火山锥（层层堆积）和火山通道
    const cone = g => { g.moveTo(x - s * 1.2, y); g.lineTo(x - s * 0.14, y - s * 0.86); g.lineTo(x + s * 0.14, y - s * 0.86); g.lineTo(x + s * 1.2, y); g.closePath(); };
    P(ctx, cone, '#6E5A4D', { stroke: '#3E322A' });
    ctx.save(); ctx.beginPath(); cone(ctx); ctx.clip(); for (let i = 1; i < 5; i++) { ctx.strokeStyle = rgba('#3E322A', 0.45); ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(x - s * 1.2 + i * 0.06 * s, y); ctx.lineTo(x - s * 0.14, y - s * 0.86 + i * 0.12 * s); ctx.lineTo(x + s * 0.14, y - s * 0.86 + i * 0.12 * s); ctx.lineTo(x + s * 1.2 - i * 0.06 * s, y); ctx.stroke(); } ctx.restore();
    P(ctx, g => { g.moveTo(x - s * 0.05, y + s * 0.5); g.lineTo(x - s * 0.06, y - s * 0.86); g.lineTo(x + s * 0.06, y - s * 0.86); g.lineTo(x + s * 0.05, y + s * 0.5); g.closePath(); }, k > 0 ? '#F07A2E' : '#B9482A', { stroke: null });
    // 喷发：熔岩喷泉、火山灰云、熔岩顺坡流
    if (k > 0) {
      for (let i = 0; i < 40 * k; i++) { const ph = (t * 0.9 + R()) % 1, vx = (R() - 0.5) * s * 1.1, vy = s * (1.2 + R() * 0.8) * k, px = x + vx * ph, py = y - s * 0.86 - vy * ph + s * 1.6 * ph * ph; ctx.fillStyle = rgba(R() > 0.4 ? '#FF8A2A' : '#FFD15C', 1 - ph * 0.6); ctx.beginPath(); ctx.arc(px, py, 4 + R() * 6, 0, Math.PI * 2); ctx.fill(); }
      for (let i = 0; i < 9; i++) { const ph = (t * 0.25 + i / 9) % 1, px = x + Math.sin(i * 2.1) * s * 0.35 * ph + ph * s * 0.4, py = y - s * 0.9 - ph * s * 1.3 * (0.4 + k * 0.6), rr = s * (0.12 + ph * 0.3) * (0.5 + k * 0.5); ctx.fillStyle = rgba('#5A5552', 0.55 * (1 - ph) * k); ctx.beginPath(); ctx.arc(px, py, rr, 0, Math.PI * 2); ctx.fill(); }
      const lf = sm(clamp(k * 1.4)); ctx.save(); ctx.strokeStyle = '#FF7A22'; ctx.lineCap = 'round'; ctx.lineWidth = 10; ctx.shadowColor = '#FF7A22'; ctx.shadowBlur = 12; for (const sd of [-1, 1]) { ctx.beginPath(); ctx.moveTo(x + sd * s * 0.12, y - s * 0.84); ctx.lineTo(x + sd * s * (0.12 + 0.8 * lf), y - s * 0.84 * (1 - 0.72 * lf)); ctx.stroke(); } ctx.restore();
    }
    if (o.labels !== false) { txt(ctx, '岩浆房', x + s * 0.62, y + s * 0.62, { align: 'left', size: 26 }); txt(ctx, '火山通道', x + s * 0.2, y + s * 0.25, { align: 'left', size: 24 }); txt(ctx, '火山口', x + s * 0.3, y - s * 0.95, { align: 'left', size: 26 }); txt(ctx, '火山锥', x - s * 0.5, y - s * 0.22, { size: 26, color: '#FFFFFF', halo: false }); }
  }
  function plates(ctx, x, y, w, h, kind = 'diverge', o = {}) {
    // 都按框的比例画、裁在框里：说明一行在上 7%，板块顶面在 46%，板块厚 24%，下面是软流层
    const c = C(), k = sm(clamp(o.k ?? 1)), t = o.t || 0, mid = x + w / 2, top = y + h * 0.46, th = h * 0.24, fs = Math.max(20, Math.min(28, h * 0.07)), W2 = (s, xx, yy) => txt(ctx, s, xx, yy, { size: fs * 0.9, color: '#FFFFFF', halo: false });
    ctx.save(); ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    P(ctx, g => g.rect(x, top + th, w, y + h - top - th), '#D9733F', { stroke: null }); W2('软流层', x + w * 0.12, top + th + (y + h - top - th) / 2);
    const sea = (x0, x1, y1 = top) => P(ctx, g => g.rect(x0, y + h * 0.2, x1 - x0, y1 - y - h * 0.2), rgba('#4F8FC4', 0.85), { stroke: null });
    if (kind === 'diverge') {
      const gap = w * (0.03 + 0.12 * k), oce = '#5A6F82'; sea(x, x + w, top + th);
      P(ctx, g => g.rect(x - 4, top, mid - gap / 2 - x + 4, th), oce, { stroke: shade(oce, 0.7) }); P(ctx, g => g.rect(mid + gap / 2, top, x + w - mid - gap / 2 + 4, th), oce, { stroke: shade(oce, 0.7) });
      P(ctx, g => { g.moveTo(mid - gap / 2, top + th); g.quadraticCurveTo(mid, top - th * 0.25 * k, mid + gap / 2, top + th); g.closePath(); }, '#F07A2E', { stroke: null });
      for (const sd of [-1, 1]) arrow(ctx, mid + sd * (gap / 2 + w * 0.08), top + th * 0.3, mid + sd * (gap / 2 + w * 0.3), top + th * 0.3, '#FFFFFF', Math.max(4, h * 0.016));
      for (let i = 0; i < 3; i++) { const ph = (t * 0.4 + i / 3) % 1, ay = top + th + (y + h - top - th) * (0.8 - ph * 0.6); arrow(ctx, mid + (i - 1) * w * 0.05, ay, mid + (i - 1) * w * 0.05, ay - h * 0.08, rgba('#FFE08A', 1 - ph), 3.5); }
      W2('大洋板块', x + w * 0.2, top + th * 0.72); W2('大洋板块', x + w * 0.8, top + th * 0.72);
    } else if (kind === 'collide') {
      const colr = '#A07850', mh = h * (0.08 + 0.26 * k), sq = w * 0.04 * k;
      P(ctx, g => { g.moveTo(x - 4, top); g.lineTo(mid - w * 0.13 + sq, top); g.lineTo(mid - w * 0.035, top - mh); g.lineTo(mid + w * 0.01, top - mh * 0.82); g.lineTo(mid - w * 0.01, top + th); g.lineTo(x - 4, top + th); g.closePath(); }, colr, { stroke: shade(colr, 0.65) });
      P(ctx, g => { g.moveTo(x + w + 4, top); g.lineTo(mid + w * 0.13 - sq, top); g.lineTo(mid + w * 0.05, top - mh * 0.86); g.lineTo(mid + w * 0.01, top - mh * 0.82); g.lineTo(mid - w * 0.01, top + th); g.lineTo(x + w + 4, top + th); g.closePath(); }, shade(colr, 0.85), { stroke: shade(colr, 0.6) });
      if (k > 0.3) { ctx.save(); ctx.fillStyle = '#F4F4F4'; ctx.beginPath(); ctx.moveTo(mid - w * 0.035 - mh * 0.12, top - mh * 0.84); ctx.lineTo(mid - w * 0.035, top - mh); ctx.lineTo(mid + w * 0.01, top - mh * 0.82); ctx.lineTo(mid, top - mh * 0.74); ctx.closePath(); ctx.fill(); ctx.restore(); }
      arrow(ctx, x + w * 0.06, top + th * 0.5, x + w * 0.3, top + th * 0.5, '#FFFFFF', Math.max(4, h * 0.016)); arrow(ctx, x + w * 0.94, top + th * 0.5, x + w * 0.7, top + th * 0.5, '#FFFFFF', Math.max(4, h * 0.016));
      W2('大陆板块', x + w * 0.18, top + th * 0.82); W2('大陆板块', x + w * 0.82, top + th * 0.82);
    } else {
      const oce = '#5A6F82', con = '#A07850', bx = x + w * 0.42, d = 0.6 + 0.4 * k, ex = bx + w * 0.34 * d, ey = top + th + h * 0.3 * d, vx = bx + w * 0.32, vh = h * (0.1 + 0.08 * k);
      sea(x, bx + w * 0.02);
      P(ctx, g => { g.moveTo(x - 4, top); g.lineTo(bx, top); g.quadraticCurveTo(bx + w * 0.12, top + th * 0.1, ex, ey); g.lineTo(ex - w * 0.05, ey + th * 0.55); g.quadraticCurveTo(bx + w * 0.06, top + th * 1.1, bx - w * 0.05, top + th); g.lineTo(x - 4, top + th); g.closePath(); }, oce, { stroke: shade(oce, 0.7) });
      P(ctx, g => { g.moveTo(x + w + 4, top - h * 0.04); g.lineTo(vx + w * 0.07, top - h * 0.04); g.lineTo(vx + w * 0.012, top - vh); g.lineTo(vx - w * 0.012, top - vh); g.lineTo(vx - w * 0.07, top - h * 0.03); g.lineTo(bx + w * 0.03, top); g.quadraticCurveTo(bx + w * 0.12, top + th * 0.25, bx + w * 0.2, top + th); g.lineTo(x + w + 4, top + th); g.closePath(); }, con, { stroke: shade(con, 0.65) });
      ctx.save(); ctx.strokeStyle = '#F07A2E'; ctx.lineWidth = Math.max(3, h * 0.012); ctx.setLineDash([10, 7]); ctx.beginPath(); ctx.moveTo(bx + w * 0.26, top + th * 1.2); ctx.quadraticCurveTo(vx + w * 0.01, top + th * 0.4, vx, top - vh + 4); ctx.stroke(); ctx.restore();
      arrow(ctx, x + w * 0.05, top + th * 0.3, x + w * 0.27, top + th * 0.3, '#FFFFFF', Math.max(4, h * 0.016));
      txt(ctx, '海沟', bx + w * 0.01, top + h * 0.05, { size: fs * 0.85 }); txt(ctx, '火山', vx, top - vh - fs * 0.9, { size: fs * 0.9 });
      W2('大洋板块', x + w * 0.16, top + th * 0.72); W2('大陆板块', x + w * 0.86, top + th * 0.6);
    }
    ctx.restore();
    txt(ctx, kind === 'diverge' ? '海岭（板块张裂处）' : kind === 'collide' ? '碰撞挤压，隆起成山' : '大洋板块俯冲到大陆板块下面', mid, y + h * 0.07, { size: fs });
  }
  K.section = { earth, strata, soil, terrain, volcano, plates, fossil };
})();
