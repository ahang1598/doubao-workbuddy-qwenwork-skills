// 积木：生物（普通脚本，挂在 window.KIT.bio）。细胞、黏膜上皮、病毒、吞噬细胞、淋巴细胞、抗体、血管、膜、DNA、染色体、线粒体、神经元。
// 画法跟风格卡走：课件发光线框（glowline）里是发光细线加半透明填色，剪纸里带投影，平涂里有细边。颜色默认取配色的 c1–c4、gold。
//   cell(ctx, x, y, r, o)            o { kind 'animal'/'plant'/'bacteria'/'rbc'/'lymph', t（细胞膜微微蠕动）, color, nucleus, organelles, seed, alpha }
//   epithelium(ctx, x0, x1, y, t, o) 黏膜：一排柱状上皮细胞（顶在 y），上面纤毛摆动、再上面一层黏液；o { h, cilia, mucus, goblet, color, breach { x, k }（破口：k 0–1 越大越开） }
//   virus(ctx, x, y, r, o)           o { kind 'corona'/'flu'/'phage', t, color, spikes, face { mood, mouth }（拟人，要 people 积木）, alpha }
//   phagocyte(ctx, x, y, r, t, o)    吞噬细胞（巨噬细胞）：伪足蠕动；o { reach { x, y, k }（伸向目标、k=1 包住）, inside [{ x, y, r }]（已吞进去的，画成小泡）, color, label }
//   lymphocyte(ctx, x, y, r, o)      淋巴细胞：o { kind 'B'/'T', t, color, active（活化时外圈发亮） }
//   antibody(ctx, x, y, s, o)        抗体（Y 形）：o { rot, color }
//   enzyme(ctx, x, y, s, o)          溶菌酶等小分子酶（带缺口的豆子）：o { rot, color }
//   vessel(ctx, x0, y0, x1, y1, t, o) 毛细血管，里面红细胞流动：o { width, flow, color }
//   bilayer(ctx, x0, x1, y, t, o)    磷脂双分子层（流动镶嵌，带蛋白质）：o { proteins, color, head }
//   dna(ctx, x0, y0, x1, y1, t, o)   双螺旋：o { turns, colors [链 1, 链 2], spin, bases }
//   chromosome(ctx, x, y, s, o)      染色体（X 形，sister 时两条臂）：o { color, rot, single }
//   mito(ctx, x, y, s, o)            线粒体：o { rot, color }
//   neuron(ctx, x, y, s, o)          神经元：o { t, pulse 0–1（冲动走到哪）, color, rot }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, rng, lerp } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 3, stroke: o.stroke, alpha: o.alpha, style: o.style });
  const lum = h => { if (!/^#/.test(h || '')) return 0.5; const n = parseInt(h.slice(1, 7), 16); return (0.2126 * ((n >> 16) & 255) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255; };
  const ok = (h, d) => (h && lum(h) > 0.22 && lum(h) < 0.93 ? h : d);   // 配色里太深（撞色风的纯黑）或太浅的不拿来涂细胞
  const pal = () => { const c = C(); return { cyto: ok(c.c1, '#5CC8D6'), pink: ok(c.c2, '#F28BA8'), green: ok(c.c3, '#8FD17A'), purple: ok(c.c4, '#B59BE8'), accent: ok(c.gold, '#F59E42'), ink: c.ink }; };
  // 蠕动的圆：半径随角度和时间轻轻起伏
  const blob = (x, y, r, t, seed = 1, amp = 0.06, n = 48, extra = null) => g => {
    for (let i = 0; i <= n; i++) { const a = i / n * Math.PI * 2; let rr = r * (1 + amp * Math.sin(3 * a + t * 1.3 + seed) + amp * 0.6 * Math.sin(5 * a - t * 0.9 + seed * 2)); if (extra) rr += extra(a); const px = x + Math.cos(a) * rr, py = y + Math.sin(a) * rr; i ? g.lineTo(px, py) : g.moveTo(px, py); }
    g.closePath();
  };
  function mito(ctx, x, y, s = 1, o = {}) {
    const q = pal(), colr = o.color || q.accent;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    P(ctx, g => g.ellipse(0, 0, 34, 16, 0, 0, Math.PI * 2), colr);
    ctx.strokeStyle = ST() === 'line' ? colr : shade(colr, 0.7); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(-26, 0); for (let i = 0; i < 6; i++) ctx.lineTo(-22 + i * 9, i % 2 ? -10 : 10); ctx.stroke();
    ctx.restore();
  }
  function cell(ctx, x, y, r, o = {}) {
    const q = pal(), t = o.t || 0, kind = o.kind || 'animal', seed = o.seed || 1;
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
    if (kind === 'rbc') { const colr = o.color || '#D9474B'; P(ctx, g => g.ellipse(x, y, r, r * 0.86, o.rot || 0, 0, Math.PI * 2), colr); P(ctx, g => g.ellipse(x, y, r * 0.45, r * 0.36, o.rot || 0, 0, Math.PI * 2), shade(colr, 0.82), { stroke: null }); ctx.restore(); return; }
    if (kind === 'bacteria') { const colr = o.color || q.green; ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.save(); ctx.strokeStyle = shade(colr, 0.7); ctx.lineWidth = 2.5; for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.moveTo(r * 1.4, -6 + i * 6); for (let k = 1; k <= 10; k++) ctx.lineTo(r * 1.4 + k * 8, -6 + i * 6 + Math.sin(k + t * 8 + i) * 6); ctx.stroke(); } ctx.restore(); P(ctx, g => K.shots.rr(g, -r * 1.5, -r * 0.6, r * 3, r * 1.2, r * 0.6), colr); P(ctx, g => g.ellipse(0, 0, r * 0.9, r * 0.25, 0, 0, Math.PI * 2), shade(colr, 0.8), { stroke: null }); ctx.restore(); return; }
    if (kind === 'plant') { const colr = o.color || q.green; P(ctx, g => K.shots.rr(g, x - r, y - r * 0.8, r * 2, r * 1.6, r * 0.18), shade(colr, 0.85)); P(ctx, g => K.shots.rr(g, x - r + 10, y - r * 0.8 + 10, r * 2 - 20, r * 1.6 - 20, r * 0.14), mix(colr, '#FFFFFF', 0.45)); P(ctx, g => g.ellipse(x + r * 0.15, y, r * 0.55, r * 0.42, 0, 0, Math.PI * 2), rgba(q.cyto, 0.35), { lw: 2 }); const R = rng(seed); for (let i = 0; i < 7; i++) P(ctx, g => g.ellipse(x + (R() - 0.5) * r * 1.5, y + (R() - 0.5) * r * 1.1, 16, 9, R() * 3, 0, Math.PI * 2), shade(colr, 0.75), { lw: 1.5 }); P(ctx, g => g.arc(x - r * 0.55, y - r * 0.3, r * 0.2, 0, Math.PI * 2), q.purple); ctx.restore(); return; }
    const colr = o.color || (kind === 'lymph' ? q.purple : q.cyto);
    P(ctx, blob(x, y, r, t, seed), ST() === 'line' ? colr : mix(colr, '#FFFFFF', 0.35));
    if (o.organelles !== false && kind === 'animal') { const R = rng(seed); for (let i = 0; i < 4; i++) { const a = R() * 6.28, d = r * (0.45 + R() * 0.25); mito(ctx, x + Math.cos(a) * d, y + Math.sin(a) * d, r / 160, { rot: R() * 3 }); } ctx.save(); ctx.fillStyle = rgba(q.ink, 0.35); for (let i = 0; i < 26; i++) { const a = R() * 6.28, d = r * (0.3 + R() * 0.6); ctx.beginPath(); ctx.arc(x + Math.cos(a) * d, y + Math.sin(a) * d, 2.2, 0, Math.PI * 2); ctx.fill(); } ctx.restore(); }
    if (o.nucleus !== false) { const nr = kind === 'lymph' ? r * 0.72 : r * 0.34; P(ctx, blob(x + (kind === 'lymph' ? 0 : r * 0.08), y - r * 0.05, nr, t * 0.6, seed + 3, 0.04), kind === 'lymph' ? shade(colr, 0.72) : q.purple, { lw: 2.5 }); P(ctx, g => g.arc(x + nr * 0.25, y - nr * 0.15, nr * 0.25, 0, Math.PI * 2), shade(kind === 'lymph' ? shade(colr, 0.72) : q.purple, 0.75), { stroke: null }); }
    ctx.restore();
  }
  function epithelium(ctx, x0, x1, y, t, o = {}) {
    const q = pal(), h = o.h || 170, cw = o.cw || 74, n = Math.max(2, Math.round((x1 - x0) / cw)), w = (x1 - x0) / n, colr = o.color || mix(q.pink, '#FFFFFF', ST() === 'line' ? 0 : 0.25);
    const br = o.breach || null;
    // 黏液层
    if (o.mucus !== false) { ctx.save(); const mh = o.mucusH || 70, g = ctx.createLinearGradient(0, y - mh - 30, 0, y); g.addColorStop(0, rgba(q.green, 0.05)); g.addColorStop(1, rgba(q.green, ST() === 'line' ? 0.22 : 0.35)); ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(x0, y); for (let x = x0; x <= x1; x += 12) ctx.lineTo(x, y - mh - Math.sin(x / 70 + t * 0.8) * 8); ctx.lineTo(x1, y); ctx.closePath(); ctx.fill(); ctx.restore(); }
    for (let i = 0; i < n; i++) {
      let cx = x0 + i * w; let dx = 0, tilt = 0;
      if (br) { const d = (cx + w / 2) - br.x, k = clamp(br.k || 0); if (Math.abs(d) < w * 1.5) { dx = Math.sign(d || 1) * k * w * 0.55 * (1 - Math.abs(d) / (w * 2.2)); tilt = Math.sign(d || 1) * k * 0.08; } }
      const gob = o.goblet !== false && i % 5 === 2;
      ctx.save(); ctx.translate(cx + w / 2 + dx, y + h); ctx.rotate(tilt); ctx.translate(-(cx + w / 2), -(y + h));
      P(ctx, g => K.shots.rr(g, cx + 3, y, w - 6, h, 12), gob ? mix(colr, '#FFFFFF', 0.35) : colr);
      if (gob) P(ctx, g => g.ellipse(cx + w / 2, y + h * 0.32, w * 0.3, h * 0.24, 0, 0, Math.PI * 2), rgba(q.green, 0.55), { lw: 2 });
      P(ctx, g => g.ellipse(cx + w / 2, y + h * 0.7, w * 0.22, h * 0.13, 0, 0, Math.PI * 2), ST() === 'line' ? q.purple : shade(q.purple, 0.9), { lw: 2 });
      if (o.cilia !== false && !gob) { ctx.save(); ctx.strokeStyle = ST() === 'line' ? q.cyto : shade(colr, 0.7); ctx.lineWidth = 2.5; ctx.lineCap = 'round'; if (ST() === 'line') { ctx.shadowColor = q.cyto; ctx.shadowBlur = 6; } for (let k = 0; k < 6; k++) { const bx = cx + 10 + k * (w - 20) / 5, ph = Math.sin(t * 5 - (cx + bx) / 60) * 0.6; ctx.beginPath(); ctx.moveTo(bx, y + 1); ctx.quadraticCurveTo(bx + Math.sin(ph) * 10, y - 14, bx + Math.sin(ph) * 22, y - 26); ctx.stroke(); } ctx.restore(); }
      ctx.restore();
    }
    // 基膜
    ctx.save(); ctx.strokeStyle = ST() === 'line' ? rgba(q.cyto, 0.7) : shade(colr, 0.6); ctx.lineWidth = 4; ctx.setLineDash([16, 10]); ctx.beginPath(); ctx.moveTo(x0, y + h + 6); ctx.lineTo(x1, y + h + 6); ctx.stroke(); ctx.restore();
    return { top: y, bottom: y + h + 6, cellW: w };
  }
  function virus(ctx, x, y, r, o = {}) {
    const q = pal(), t = o.t || 0, kind = o.kind || 'corona', colr = o.color || q.accent;
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.translate(x, y);
    if (kind === 'phage') {
      ctx.rotate(o.rot || 0); P(ctx, g => { for (let i = 0; i < 6; i++) { const a = -Math.PI / 2 + i / 6 * Math.PI * 2; g.lineTo(Math.cos(a) * r * 0.7, -r * 0.6 + Math.sin(a) * r * 0.7); } g.closePath(); }, colr);
      P(ctx, g => g.rect(-r * 0.12, -r * 0.05, r * 0.24, r * 0.9), shade(colr, 0.85)); ctx.save(); ctx.strokeStyle = ST() === 'line' ? colr : shade(colr, 0.6); ctx.lineWidth = r * 0.07; ctx.lineCap = 'round'; for (const sd of [-1, 1]) for (const k of [0.4, 0.8]) { ctx.beginPath(); ctx.moveTo(0, r * 0.85); ctx.lineTo(sd * r * 0.5 * k * 1.4, r * 1.05); ctx.lineTo(sd * r * 0.7 * k * 1.2, r * 1.35); ctx.stroke(); } ctx.restore();
    } else {
      ctx.rotate(t * 0.4 + (o.rot || 0)); const n = o.spikes || 14;
      for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; ctx.save(); ctx.rotate(a); ctx.strokeStyle = ST() === 'line' ? colr : shade(colr, 0.75); ctx.lineWidth = r * 0.08; ctx.beginPath(); ctx.moveTo(r * 0.9, 0); ctx.lineTo(r * 1.22, 0); ctx.stroke(); P(ctx, g => kind === 'flu' ? g.rect(r * 1.18, -r * 0.06, r * 0.16, r * 0.12) : g.arc(r * 1.28, 0, r * 0.12, 0, Math.PI * 2), kind === 'flu' ? q.green : q.pink, { lw: 1.5 }); ctx.restore(); }
      P(ctx, g => g.arc(0, 0, r, 0, Math.PI * 2), ST() === 'line' ? colr : mix(colr, '#FFFFFF', 0.15));
      if (!o.face) { ctx.save(); ctx.strokeStyle = rgba(ST() === 'line' ? colr : shade(colr, 0.6), 0.7); ctx.lineWidth = r * 0.06; ctx.beginPath(); for (let k = 0; k < 3; k++) { ctx.moveTo(-r * 0.5, -r * 0.3 + k * r * 0.3); ctx.quadraticCurveTo(0, -r * 0.45 + k * r * 0.3, r * 0.5, -r * 0.3 + k * r * 0.3); } ctx.stroke(); ctx.restore(); }
    }
    ctx.restore();
    if (o.face && K.people) { ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; K.people.face(ctx, x, y - r * 0.12, r / 70, { evil: true, mood: 'angry', ...o.face }); ctx.restore(); }
  }
  function phagocyte(ctx, x, y, r, t, o = {}) {
    const q = pal(), colr = o.color || mix(q.cyto, q.green, 0.25), rc = o.reach;
    let extra = null;
    if (rc && (rc.k || 0) > 0) { const ang = Math.atan2(rc.y - y, rc.x - x), dist = Math.hypot(rc.x - x, rc.y - y), k = clamp(rc.k), reach = Math.max(0, dist - r * 0.9) * k + (rc.r || 30) * k; extra = a => { let d = Math.atan2(Math.sin(a - ang), Math.cos(a - ang)); const sig = 0.35 + 0.35 * k; return reach * Math.exp(-(d * d) / (2 * sig * sig)) * (1 - 0.25 * Math.exp(-(d * d) / (2 * 0.05 * 0.05)) * (1 - k)); }; }
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
    // 伪足：本体加几个慢慢伸缩的突起
    const pods = a => (Math.max(0, Math.sin(2 * a + t * 0.7)) ** 6) * r * 0.32 + (Math.max(0, Math.sin(3 * a - t * 0.5 + 1)) ** 8) * r * 0.25;
    P(ctx, blob(x, y, r, t, o.seed || 2, 0.05, 72, a => pods(a) + (extra ? extra(a) : 0)), ST() === 'line' ? colr : mix(colr, '#FFFFFF', 0.3), { lw: 3.5 });
    P(ctx, blob(x - r * 0.12, y + r * 0.05, r * 0.36, t * 0.6, 5, 0.12), ST() === 'line' ? q.purple : shade(q.purple, 0.95), { lw: 2.5 });
    for (const v of o.inside || []) P(ctx, g => g.arc(v.x, v.y, v.r * 1.25, 0, Math.PI * 2), rgba(q.green, 0.25), { lw: 2 });
    const R = rng(o.seed || 2); ctx.fillStyle = rgba(q.accent, 0.6); for (let i = 0; i < 10; i++) { const a = R() * 6.28, d = r * (0.4 + R() * 0.4); ctx.beginPath(); ctx.arc(x + Math.cos(a) * d, y + Math.sin(a) * d, 5, 0, Math.PI * 2); ctx.fill(); }
    ctx.restore();
  }
  function lymphocyte(ctx, x, y, r, o = {}) {
    const q = pal(), t = o.t || 0, kind = o.kind || 'B', colr = o.color || (kind === 'B' ? q.purple : q.cyto);
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
    if (o.active) { const g = ctx.createRadialGradient(x, y, r * 0.8, x, y, r * 1.8); g.addColorStop(0, rgba(colr, 0.45)); g.addColorStop(1, rgba(colr, 0)); ctx.fillStyle = g; ctx.fillRect(x - r * 2, y - r * 2, r * 4, r * 4); }
    const n = 12;
    for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2 + t * 0.2; if (kind === 'B') antibody(ctx, x + Math.cos(a) * r * 1.08, y + Math.sin(a) * r * 1.08, r / 220, { rot: a + Math.PI / 2, color: q.accent }); else P(ctx, g => g.arc(x + Math.cos(a) * r * 1.02, y + Math.sin(a) * r * 1.02, r * 0.09, 0, Math.PI * 2), q.accent, { lw: 1.5 }); }
    cell(ctx, x, y, r, { kind: 'lymph', t, color: colr, seed: o.seed || (kind === 'B' ? 3 : 4) });
    ctx.restore();
  }
  function antibody(ctx, x, y, s = 1, o = {}) {
    const q = pal(), colr = o.color || q.accent;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s); ctx.strokeStyle = colr; ctx.lineWidth = 12; ctx.lineCap = 'round'; ctx.lineJoin = 'round'; if (ST() === 'line') { ctx.shadowColor = colr; ctx.shadowBlur = 10; }
    ctx.beginPath(); ctx.moveTo(0, 36); ctx.lineTo(0, 0); ctx.lineTo(-24, -30); ctx.moveTo(0, 0); ctx.lineTo(24, -30); ctx.stroke();
    if (ST() !== 'line') { ctx.strokeStyle = shade(colr, 1.25); ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(-6, -8); ctx.lineTo(-22, -28); ctx.moveTo(6, -8); ctx.lineTo(22, -28); ctx.stroke(); }
    ctx.restore();
  }
  function enzyme(ctx, x, y, s = 1, o = {}) {
    const q = pal(), colr = o.color || q.green;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    P(ctx, g => { g.arc(0, 0, 26, 0.45, Math.PI * 2 - 0.45); g.lineTo(6, 0); g.closePath(); }, colr);
    ctx.restore();
  }
  function vessel(ctx, x0, y0, x1, y1, t, o = {}) {
    const q = pal(), w = o.width || 120, a = Math.atan2(y1 - y0, x1 - x0), L = Math.hypot(x1 - x0, y1 - y0), colr = o.color || '#E46A6A';
    ctx.save(); ctx.translate(x0, y0); ctx.rotate(a);
    P(ctx, g => K.shots.rr(g, 0, -w / 2, L, w, w / 2), ST() === 'line' ? colr : mix(colr, '#FFFFFF', 0.65), { lw: 3 });
    ctx.save(); ctx.beginPath(); K.shots.rr(ctx, 0, -w / 2, L, w, w / 2); ctx.clip();
    const R = rng(o.seed || 8), n = Math.round(L / 70), sp = o.flow ?? 90;
    for (let i = 0; i < n; i++) { const px = ((i * L / n + t * sp * (0.8 + R() * 0.4)) % (L + 60)) - 30, py = (R() - 0.5) * w * 0.5; cell(ctx, px, py, w * 0.2, { kind: 'rbc', rot: R() * 3 + t * 0.5, color: colr }); }
    ctx.restore(); ctx.restore(); void q;
  }
  function bilayer(ctx, x0, x1, y, t, o = {}) {
    const q = pal(), head = o.head || (ST() === 'line' ? q.cyto : '#F2B66B'), tail = ST() === 'line' ? rgba(q.cyto, 0.6) : '#D9A35A', sp = 26, R = rng(o.seed || 6);
    ctx.save();
    for (const side of [-1, 1]) for (let x = x0; x <= x1; x += sp) {
      const wob = Math.sin(t * 2 + x / 40 + side) * 3, hy = y + side * 52 + wob;
      ctx.strokeStyle = tail; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(x - 4, hy - side * 10); ctx.lineTo(x - 4 + Math.sin(t + x) * 2, y + side * 8); ctx.moveTo(x + 4, hy - side * 10); ctx.lineTo(x + 4 + Math.sin(t + x + 1) * 2, y + side * 8); ctx.stroke();
      P(ctx, g => g.arc(x, hy, 11, 0, Math.PI * 2), head, { lw: 1.5 });
    }
    const n = o.proteins ?? 3; for (let i = 0; i < n; i++) { const px = x0 + (x1 - x0) * ((i + 0.5) / n) + Math.sin(t * 0.4 + i * 2) * 40 + (R() - 0.5) * 40; P(ctx, g => g.ellipse(px, y, 34, 78, 0, 0, Math.PI * 2), [q.purple, q.green, q.pink][i % 3]); }
    ctx.restore();
  }
  function dna(ctx, x0, y0, x1, y1, t, o = {}) {
    const q = pal(), L = Math.hypot(x1 - x0, y1 - y0), a = Math.atan2(y1 - y0, x1 - x0), turns = o.turns || L / 220, amp = o.amp || 46, cols = o.colors || [q.cyto, q.pink], spin = (o.spin ?? 1) * t * 2;
    ctx.save(); ctx.translate(x0, y0); ctx.rotate(a); ctx.lineCap = 'round';
    const N = Math.round(L / 6), pt = (k, ph) => [k * L, Math.sin(k * turns * Math.PI * 2 + spin + ph) * amp];
    const bases = ['#F28BA8', '#8FD17A', '#F5C76B', '#7FB2F0'];
    for (let i = 0; i <= turns * 10; i++) { const k = i / (turns * 10), [bx, by1] = pt(k, 0), [, by2] = pt(k, Math.PI), d = Math.cos(k * turns * Math.PI * 2 + spin); ctx.strokeStyle = bases[i % 4]; ctx.globalAlpha = 0.5 + 0.5 * Math.abs(d); ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(bx, by1); ctx.lineTo(bx, (by1 + by2) / 2); ctx.stroke(); ctx.strokeStyle = bases[(i + 2) % 4]; ctx.beginPath(); ctx.moveTo(bx, (by1 + by2) / 2); ctx.lineTo(bx, by2); ctx.stroke(); }
    ctx.globalAlpha = 1;
    for (const [ph, colr] of [[0, cols[0]], [Math.PI, cols[1]]]) { ctx.strokeStyle = colr; ctx.lineWidth = 10; if (ST() !== 'flat') { ctx.shadowColor = colr; ctx.shadowBlur = 12; } ctx.beginPath(); for (let i = 0; i <= N; i++) { const [px, py] = pt(i / N, ph); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); }
    ctx.restore();
  }
  function chromosome(ctx, x, y, s = 1, o = {}) {
    const q = pal(), colr = o.color || q.cyto;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s);
    const arm = (rot) => { ctx.save(); ctx.rotate(rot); P(ctx, g => K.shots.rr(g, -14, -6, 28, 92, 14), colr); ctx.fillStyle = rgba('#FFFFFF', 0.35); for (let k = 0; k < 3; k++) ctx.fillRect(-12, 18 + k * 22, 24, 6); ctx.restore(); };
    if (o.single) { arm(0); arm(Math.PI); } else { arm(0.32); arm(-0.32); arm(Math.PI + 0.32); arm(Math.PI - 0.32); }
    P(ctx, g => g.arc(0, 0, 12, 0, Math.PI * 2), shade(colr, 0.75));
    ctx.restore();
  }
  function neuron(ctx, x, y, s = 1, o = {}) {
    const q = pal(), colr = o.color || q.cyto, t = o.t || 0;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); ctx.scale(s, s); ctx.lineCap = 'round';
    ctx.strokeStyle = colr; ctx.lineWidth = 10; if (ST() !== 'flat') { ctx.shadowColor = colr; ctx.shadowBlur = 10; }
    const R = rng(o.seed || 9); for (let i = 0; i < 6; i++) { const a = Math.PI * 0.6 + R() * Math.PI * 0.8, l = 70 + R() * 50; ctx.beginPath(); ctx.moveTo(0, 0); const ex = Math.cos(a) * l, ey = Math.sin(a) * l; ctx.quadraticCurveTo(ex * 0.5 + 10, ey * 0.5 - 10, ex, ey); ctx.stroke(); ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(ex, ey); ctx.lineTo(ex + Math.cos(a + 0.5) * 30, ey + Math.sin(a + 0.5) * 30); ctx.moveTo(ex, ey); ctx.lineTo(ex + Math.cos(a - 0.5) * 30, ey + Math.sin(a - 0.5) * 30); ctx.stroke(); ctx.lineWidth = 10; }
    ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(420, 0); ctx.stroke(); ctx.shadowBlur = 0;
    for (let k = 0; k < 5; k++) P(ctx, g => K.shots.rr(g, 70 + k * 68, -14, 52, 28, 14), mix(colr, '#FFFFFF', 0.5), { lw: 2 });
    for (const a of [-0.5, 0, 0.5]) { ctx.strokeStyle = colr; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(420, 0); ctx.lineTo(420 + Math.cos(a) * 60, Math.sin(a) * 60); ctx.stroke(); P(ctx, g => g.arc(420 + Math.cos(a) * 66, Math.sin(a) * 66, 9, 0, Math.PI * 2), colr); }
    P(ctx, blob(0, 0, 46, t, 4, 0.05), ST() === 'line' ? colr : mix(colr, '#FFFFFF', 0.3)); P(ctx, g => g.arc(0, 0, 16, 0, Math.PI * 2), q.purple);
    if (o.pulse != null && o.pulse > 0 && o.pulse < 1 && K.fx) { ctx.save(); ctx.globalCompositeOperation = 'lighter'; K.fx.glowDot(ctx, 40 + o.pulse * 380, 0, 40, q.accent, 1); ctx.restore(); }
    ctx.restore();
  }
  K.bio = { cell, epithelium, virus, phagocyte, lymphocyte, antibody, enzyme, vessel, bilayer, dna, chromosome, mito, neuron };
})();
