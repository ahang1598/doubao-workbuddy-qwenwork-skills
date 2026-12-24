// 积木：化学（普通脚本，挂在 window.KIT.chem）。原子（球棍颜色按元素）、原子结构示意（电子绕核分层转）、常见分子球棍模型、
// 离子、化学式（自动下标、上标电荷）、反应式（箭头上写条件）、元素周期表格子、离子晶体。只由时间决定，画法跟风格卡走。
//   atom(ctx, x, y, r, el, o)            一个原子球：el 元素符号；o { label（写符号，默认写）, color }
//   bohr(ctx, x, y, r, el, o)            原子结构示意：el 元素符号或 { p 质子数, e [2, 8, 1] 每层电子 }；o { t（电子转）, label, nucleus（写 +11） }
//   molecule(ctx, x, y, s, name, o)      分子球棍：name 'H2O'/'CO2'/'O2'/'H2'/'N2'/'CH4'/'NH3'/'HCl'/'NaCl'；o { rot, t（轻轻转）, labels }
//   ion(ctx, x, y, r, el, charge, o)     离子：charge 如 '+'、'2-'
//   formula(ctx, str, x, y, o)           化学式：'H2SO4'、'SO4^2-'、'Na^+'（数字自动下标，^ 后面是电荷上标）；o { size, color, align }
//   reaction(ctx, x, y, left, right, o)  反应式：left/right 化学式数组（可带系数 '2H2'）；o { cond（箭头上的条件，如“点燃”）, size, k 0–1（右边出现） }
//   element(ctx, x, y, s, el, o)         周期表格子：原子序数、符号、名称、相对原子质量；o { hl }
//   lattice(ctx, x, y, n, s, o)          离子晶体（NaCl 平面示意）：o { a 'Na', b 'Cl' }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, shade, clamp, lerp, sm, ramp, back } = F;
  const C = () => F.col(), ST = () => (F.look && F.look.style) || 'flat';
  const P = (ctx, pathFn, fill, o = {}) => F.shape(ctx, pathFn, fill, { lw: o.lw ?? 2, stroke: o.stroke, alpha: o.alpha, style: o.style });
  // CPK 配色和周期表数据（前 20 号和常用的几个）
  const E = { H: [1, '氢', 1.008, '#F2F2F2'], He: [2, '氦', 4.003, '#D9FFFF'], Li: [3, '锂', 6.941, '#CC80FF'], Be: [4, '铍', 9.012, '#C2FF00'], B: [5, '硼', 10.81, '#FFB5B5'], C: [6, '碳', 12.01, '#505050'], N: [7, '氮', 14.01, '#3050F8'], O: [8, '氧', 16.00, '#FF0D0D'], F: [9, '氟', 19.00, '#90E050'], Ne: [10, '氖', 20.18, '#B3E3F5'],
    Na: [11, '钠', 22.99, '#AB5CF2'], Mg: [12, '镁', 24.31, '#8AFF00'], Al: [13, '铝', 26.98, '#BFA6A6'], Si: [14, '硅', 28.09, '#F0C8A0'], P: [15, '磷', 30.97, '#FF8000'], S: [16, '硫', 32.07, '#FFFF30'], Cl: [17, '氯', 35.45, '#1FF01F'], Ar: [18, '氩', 39.95, '#80D1E3'], K: [19, '钾', 39.10, '#8F40D4'], Ca: [20, '钙', 40.08, '#3DFF00'],
    Fe: [26, '铁', 55.85, '#E06633'], Cu: [29, '铜', 63.55, '#C88033'], Zn: [30, '锌', 65.38, '#7D80B0'], Ag: [47, '银', 107.9, '#C0C0C0'], Au: [79, '金', 197.0, '#FFD123'] };
  const SHELLS = n => { const out = []; let left = n; for (const cap of [2, 8, 8, 18]) { if (left <= 0) break; out.push(Math.min(cap, left)); left -= cap; } return out; };
  const txt = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; ctx.font = `${o.weight || 800} ${o.size || 28}px ${o.font || c.bf || F.FONT}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  const lum = h => { const v = (h || '#888888').replace('#', ''); return (0.2126 * parseInt(v.slice(0, 2), 16) + 0.7152 * parseInt(v.slice(2, 4), 16) + 0.0722 * parseInt(v.slice(4, 6), 16)) / 255; };
  function atom(ctx, x, y, r = 40, el = 'C', o = {}) {
    const col = o.color || (E[el] ? E[el][3] : '#AAAAAA');
    P(ctx, g => g.arc(x, y, r, 0, Math.PI * 2), col, { lw: 2, stroke: ST() === 'line' ? undefined : shade(col, 0.7) });
    if (ST() !== 'line') { ctx.save(); const g = ctx.createRadialGradient(x - r * 0.35, y - r * 0.35, 0, x - r * 0.35, y - r * 0.35, r * 0.7); g.addColorStop(0, 'rgba(255,255,255,0.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.restore(); }
    if (o.label !== false) txt(ctx, el, x, y + 1, { size: r * 0.85, color: lum(col) > 0.6 ? '#222222' : '#FFFFFF' });
  }
  function bohr(ctx, x, y, r = 200, el = 'Na', o = {}) {
    const c = C(), d = typeof el === 'string' ? { p: (E[el] || [6])[0], e: SHELLS((E[el] || [6])[0]) } : el, t = o.t || 0, n = d.e.length;
    P(ctx, g => g.arc(x, y, r * 0.16, 0, Math.PI * 2), c.c2 || '#E86F5A', { lw: 2 });
    txt(ctx, o.nucleus || `+${d.p}`, x, y, { size: r * 0.12, color: '#FFFFFF' });
    d.e.forEach((cnt, i) => { const rr = r * (0.32 + 0.68 * (i + 1) / n); ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.35); ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, rr, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
      for (let k = 0; k < cnt; k++) { const a = k / cnt * Math.PI * 2 + t * (0.6 - i * 0.12); P(ctx, g => g.arc(x + Math.cos(a) * rr, y + Math.sin(a) * rr, r * 0.04, 0, Math.PI * 2), c.c1 || '#5B9BD5', { lw: 1.5 }); }
      if (o.counts !== false) txt(ctx, String(cnt), x + rr * 0.72, y - rr * 0.72, { size: r * 0.08, color: c.dim }); });
    if (o.label) txt(ctx, typeof el === 'string' ? `${el} ${(E[el] || [])[1] || ''}` : o.label, x, y + r + 40, { size: 34 });
  }
  // 分子：原子相对坐标（单位：键长）、键
  const MOL = {
    H2O: { a: [['O', 0, 0], ['H', -0.8, 0.6], ['H', 0.8, 0.6]], b: [[0, 1, 1], [0, 2, 1]] },
    CO2: { a: [['C', 0, 0], ['O', -1.15, 0], ['O', 1.15, 0]], b: [[0, 1, 2], [0, 2, 2]] },
    O2: { a: [['O', -0.6, 0], ['O', 0.6, 0]], b: [[0, 1, 2]] }, H2: { a: [['H', -0.45, 0], ['H', 0.45, 0]], b: [[0, 1, 1]] }, N2: { a: [['N', -0.55, 0], ['N', 0.55, 0]], b: [[0, 1, 3]] },
    CH4: { a: [['C', 0, 0], ['H', 0, -1], ['H', -0.95, 0.35], ['H', 0.95, 0.35], ['H', 0.15, 0.9]], b: [[0, 1, 1], [0, 2, 1], [0, 3, 1], [0, 4, 1]] },
    NH3: { a: [['N', 0, 0], ['H', -0.9, 0.5], ['H', 0.9, 0.5], ['H', 0, -0.95]], b: [[0, 1, 1], [0, 2, 1], [0, 3, 1]] },
    HCl: { a: [['H', -0.6, 0], ['Cl', 0.55, 0]], b: [[0, 1, 1]] }, NaCl: { a: [['Na', -0.65, 0], ['Cl', 0.65, 0]], b: [] },
  };
  const RAD = { H: 0.28, C: 0.4, N: 0.38, O: 0.38, Cl: 0.48, Na: 0.5 };
  function molecule(ctx, x, y, s = 140, name = 'H2O', o = {}) {
    const m = MOL[name]; if (!m) { if (F.warn) F.warn('chem:' + name, `chem.molecule：没有「${name}」，可用 ${Object.keys(MOL).join(' ')}`); return; }
    const rot = (o.rot || 0) + Math.sin((o.t || 0) * 0.8) * 0.15 * (o.t != null ? 1 : 0), pos = m.a.map(([el, ax, ay]) => [el, x + (ax * Math.cos(rot) - ay * Math.sin(rot)) * s, y + (ax * Math.sin(rot) + ay * Math.cos(rot)) * s]);
    for (const [i, j, ord] of m.b) { const [, x0, y0] = pos[i], [, x1, y1] = pos[j], a = Math.atan2(y1 - y0, x1 - x0), nx = -Math.sin(a), ny = Math.cos(a); for (let k = 0; k < ord; k++) { const off = (k - (ord - 1) / 2) * s * 0.09; ctx.save(); ctx.strokeStyle = ST() === 'line' ? (C().line || '#FFFFFF') : '#9A9A9A'; ctx.lineWidth = s * 0.07; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x0 + nx * off, y0 + ny * off); ctx.lineTo(x1 + nx * off, y1 + ny * off); ctx.stroke(); ctx.restore(); } }
    pos.slice().sort((p, q) => p[2] - q[2]).forEach(([el, px, py]) => atom(ctx, px, py, s * (RAD[el] || 0.4), el, { label: o.labels !== false }));
    if (o.name !== false) formula(ctx, name, x, y + s * 1.25, { size: Math.max(26, s * 0.24) });
  }
  function ion(ctx, x, y, r = 50, el = 'Na', charge = '+', o = {}) {
    atom(ctx, x, y, r, el, o);
    const neg = /-/.test(charge), cx = x + r * 0.78, cy = y - r * 0.78; P(ctx, g => g.arc(cx, cy, r * 0.32, 0, Math.PI * 2), neg ? '#3B6FD4' : '#D9534F', { lw: 1.5 }); txt(ctx, charge.replace('-', '−'), cx, cy + 1, { size: r * 0.36, color: '#FFFFFF' });
  }
  function formula(ctx, str, x, y, o = {}) {
    const c = C(), size = o.size || 48, f = o.font || c.nf || F.FONT, col = o.color || c.ink, [body, chg] = String(str).split('^');
    const parts = []; for (const m of body.matchAll(/(\d+|[^\d]+)/g)) parts.push({ s: m[0], sub: /^\d+$/.test(m[0]) && parts.length > 0 && !/^[\s+→=]+$/.test(parts[parts.length - 1].s.slice(-1)) });
    ctx.save(); ctx.textBaseline = 'middle'; ctx.fillStyle = col; let w = 0; for (const p of parts) { ctx.font = `700 ${p.sub ? size * 0.6 : size}px ${f}`; w += ctx.measureText(p.s).width; } if (chg) { ctx.font = `700 ${size * 0.55}px ${f}`; w += ctx.measureText(chg).width; }
    let px = o.align === 'left' ? x : o.align === 'right' ? x - w : x - w / 2;
    for (const p of parts) { ctx.font = `700 ${p.sub ? size * 0.6 : size}px ${f}`; ctx.fillText(p.s, px, y + (p.sub ? size * 0.28 : 0)); px += ctx.measureText(p.s).width; }
    if (chg) { ctx.font = `700 ${size * 0.55}px ${f}`; ctx.fillText(chg.replace('-', '−'), px, y - size * 0.38); }
    ctx.restore(); return w;
  }
  function reaction(ctx, x, y, left = [], right = [], o = {}) {
    const c = C(), size = o.size || 56, k = clamp(o.k ?? 1), gap = size * 0.5;
    ctx.save(); ctx.font = `700 ${size}px ${c.nf || F.FONT}`; const plus = ctx.measureText(' + ').width; ctx.restore();
    const measure = arr => arr.reduce((a, s, i) => a + formulaWidth(ctx, s, size) + (i ? plus : 0), 0), lw = measure(left), rw = measure(right), aw = size * 2.2, tot = lw + gap + aw + gap + rw; let px = x - tot / 2;
    const draw = (arr, alpha) => arr.forEach((s, i) => { if (i) { txt(ctx, '+', px + plus / 2, y, { size, alpha }); px += plus; } ctx.save(); ctx.globalAlpha *= alpha; formula(ctx, s, px, y, { size, align: 'left' }); ctx.restore(); px += formulaWidth(ctx, s, size); });
    draw(left, 1); px += gap;
    ctx.save(); ctx.strokeStyle = c.ink; ctx.fillStyle = c.ink; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(px, y); ctx.lineTo(px + aw * sm(clamp(k * 2)), y); ctx.stroke(); if (k > 0.5) { ctx.beginPath(); ctx.moveTo(px + aw, y); ctx.lineTo(px + aw - 16, y - 9); ctx.lineTo(px + aw - 16, y + 9); ctx.closePath(); ctx.fill(); } ctx.restore();
    if (o.cond) txt(ctx, o.cond, px + aw / 2, y - size * 0.62, { size: size * 0.45, color: c.gold });
    px += aw + gap; draw(right, clamp(k * 2 - 1));
  }
  function formulaWidth(ctx, s, size) { const c = C(), f = c.nf || F.FONT; let w = 0; const [body, chg] = String(s).split('^'); ctx.save(); for (const m of body.matchAll(/(\d+|[^\d]+)/g)) { const sub = /^\d+$/.test(m[0]) && m.index > 0; ctx.font = `700 ${sub ? size * 0.6 : size}px ${f}`; w += ctx.measureText(m[0]).width; } if (chg) { ctx.font = `700 ${size * 0.55}px ${f}`; w += ctx.measureText(chg).width; } ctx.restore(); return w; }
  function element(ctx, x, y, s = 160, el = 'Na', o = {}) {
    const c = C(), d = E[el] || [0, el, 0, '#CCCCCC'];
    P(ctx, g => K.shots.rr(g, x - s / 2, y - s / 2, s, s, s * 0.08), o.hl ? mix(c.gold, c.chip || '#FFFFFF', 0.7) : (c.chip || '#FFFFFF'), { lw: 3, stroke: o.hl ? c.gold : rgba(c.ink, 0.5) });
    txt(ctx, String(d[0]), x - s * 0.3, y - s * 0.32, { size: s * 0.16, weight: 700, color: c.dim, align: 'left' });
    txt(ctx, el, x, y - s * 0.02, { size: s * 0.38, color: c.ink }); txt(ctx, d[1], x, y + s * 0.26, { size: s * 0.15, weight: 700, color: c.ink }); txt(ctx, String(d[2]), x, y + s * 0.4, { size: s * 0.11, weight: 600, color: c.dim });
  }
  function lattice(ctx, x, y, n = 5, s = 70, o = {}) {
    const a = o.a || 'Na', b = o.b || 'Cl';
    ctx.save(); ctx.strokeStyle = rgba(C().ink, 0.25); ctx.lineWidth = 2; for (let i = 0; i < n; i++) { ctx.beginPath(); ctx.moveTo(x, y + i * s); ctx.lineTo(x + (n - 1) * s, y + i * s); ctx.moveTo(x + i * s, y); ctx.lineTo(x + i * s, y + (n - 1) * s); ctx.stroke(); } ctx.restore();
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const isA = (i + j) % 2 === 0; ion(ctx, x + i * s, y + j * s, isA ? s * 0.26 : s * 0.36, isA ? a : b, isA ? '+' : '-', { label: true }); }
  }
  K.chem = { atom, bohr, molecule, ion, formula, reaction, element, lattice, E };
})();
