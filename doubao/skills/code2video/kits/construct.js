// 积木：作图（普通脚本，挂在 window.KIT.construct）。坐标系、函数图像一笔笔画出来、尺规作图（垂直平分线、角平分线，分步带圆规）、
// 轨迹（抛物线、椭圆的定义）、傅里叶本轮（一串圆叠出方波、锯齿波）。“Manim 作图”风格卡的主力。只由时间决定。
//   axes(ctx, o) → ax                坐标系：o { x, y（原点像素）, sx, sy（每单位多少像素）, xr [-5, 5], yr [-3, 3], grid, step 1, labels（写刻度数）, k 0–1（轴画出来）, color }；
//                                    返回 ax { X(v), Y(v) }（坐标 → 像素）
//   plot(ctx, ax, fn, o)             函数图像：o { from, to, k 0–1（画到哪）, color, lw, label（如 'y = x²'）, labelAt（标签放在哪个 x） }
//   point(ctx, x, y, o)              点（像素坐标）：o { r, color, label, dx, dy, k 0–1（弹出） }
//   segment(ctx, a, b, k, o)         线段 a → b（[x, y] 像素）画到 k：o { color, lw, dash, ext（两头各延长多少倍） }
//   arc(ctx, cx, cy, r, a0, a1, k, o)  圆规画弧（弧度，k 0–1 画到哪）：o { color, lw, compass（画出圆规） }
//   bisector(ctx, A, B, u, o)        作线段 AB 的垂直平分线：u 是秒数，分四步（连 AB → 两段弧 → 交点 → 连线）；o { step 1.2, r（半径，默认 0.7·AB）, labels }
//   angleBisector(ctx, O, A, B, u, o)  作角 AOB 的平分线（同上分步）；o { step, r1, r2, labels }
//   locus(ctx, ax, kind, u, o)       轨迹：kind 'parabola'（到焦点和准线距离相等，o.p）/'ellipse'（到两焦点距离之和不变，o.a、o.c）；o { dur（走完的秒数）, color }
//   epicycles(ctx, x, y, u, o)       傅里叶本轮：o { terms [{ r, f, p }] 或 preset 'square'/'saw' + n（几个圆）+ R（第一个圆半径）, speed（每秒转几圈）, trace（尾迹秒数）, wave（把高度展开成波，写波起点 x） }
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rgba, mix, clamp, lerp, sm, back } = F;
  const C = () => F.col();
  const LC = (c, o) => o.color || c.gold;
  const dot = (ctx, x, y, r, colr) => { ctx.fillStyle = colr; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); };
  const label = (ctx, s, x, y, o = {}) => { const c = C(); ctx.save(); ctx.font = `${o.weight || 700} ${o.size || 30}px ${o.font || c.nf || c.bf}`; ctx.textAlign = o.align || 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 6; ctx.lineJoin = 'round'; ctx.strokeStyle = rgba(c.bg, 0.85); ctx.strokeText(s, x, y); ctx.fillStyle = o.color || c.ink; ctx.fillText(s, x, y); ctx.restore(); };
  function axes(ctx, o = {}) {
    const c = C(), x0 = o.x ?? F.W / 2, y0 = o.y ?? F.H / 2, sx = o.sx || 80, sy = o.sy || sx, [xa, xb] = o.xr || [-5, 5], [ya, yb] = o.yr || [-3, 3], k = sm(clamp(o.k ?? 1)), step = o.step || 1, colr = o.color || rgba(c.ink, 0.85);
    const X = v => x0 + v * sx, Y = v => y0 - v * sy;
    ctx.save();
    if (o.grid !== false) { ctx.strokeStyle = rgba(c.ink, 0.1 * k); ctx.lineWidth = 1.5; ctx.beginPath(); for (let v = Math.ceil(xa / step) * step; v <= xb; v += step) { ctx.moveTo(X(v), Y(ya)); ctx.lineTo(X(v), Y(yb)); } for (let v = Math.ceil(ya / step) * step; v <= yb; v += step) { ctx.moveTo(X(xa), Y(v)); ctx.lineTo(X(xb), Y(v)); } ctx.stroke(); }
    ctx.strokeStyle = colr; ctx.fillStyle = colr; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(X(xa), y0); ctx.lineTo(lerp(X(xa), X(xb) + 24, k), y0); ctx.moveTo(x0, Y(ya)); ctx.lineTo(x0, lerp(Y(ya), Y(yb) - 24, k)); ctx.stroke();
    if (k > 0.95) { const ah = (px, py, dx, dy) => { ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(px - dx * 16 - dy * 8, py - dy * 16 + dx * 8); ctx.lineTo(px - dx * 16 + dy * 8, py - dy * 16 - dx * 8); ctx.closePath(); ctx.fill(); }; ah(X(xb) + 26, y0, 1, 0); ah(x0, Y(yb) - 26, 0, -1);
      label(ctx, o.xl || 'x', X(xb) + 30, y0 + 30, { size: 30, color: colr }); label(ctx, o.yl || 'y', x0 - 28, Y(yb) - 26, { size: 30, color: colr });
      if (o.labels !== false) { for (let v = Math.ceil(xa / step) * step; v <= xb; v += step) if (Math.abs(v) > 1e-9) { ctx.fillRect(X(v) - 1.5, y0 - 7, 3, 14); label(ctx, String(+v.toFixed(2)), X(v), y0 + 28, { size: 24, weight: 500, color: rgba(c.ink, 0.75) }); }
        for (let v = Math.ceil(ya / step) * step; v <= yb; v += step) if (Math.abs(v) > 1e-9) { ctx.fillRect(x0 - 7, Y(v) - 1.5, 14, 3); label(ctx, String(+v.toFixed(2)), x0 - 26, Y(v), { size: 24, weight: 500, color: rgba(c.ink, 0.75), align: 'right' }); }
        label(ctx, 'O', x0 - 22, y0 + 24, { size: 24, weight: 500, color: rgba(c.ink, 0.75) }); } }
    ctx.restore(); return { X, Y, x0, y0, sx, sy, xr: [xa, xb], yr: [ya, yb] };
  }
  function plot(ctx, ax, fn, o = {}) {
    const c = C(), a = o.from ?? ax.xr[0], b = o.to ?? ax.xr[1], k = clamp(o.k ?? 1), end = lerp(a, b, k), n = 480, lim = (ax.yr[1] - ax.yr[0]) * 1.5;
    if (k <= 0) return; ctx.save(); ctx.strokeStyle = LC(c, o); ctx.lineWidth = o.lw || 5; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; if (o.glow !== false) { ctx.shadowColor = LC(c, o); ctx.shadowBlur = 10; }
    ctx.beginPath(); let on = false, last = null; for (let i = 0; i <= n; i++) { const xv = lerp(a, end, i / n), yv = fn(xv); if (!isFinite(yv) || Math.abs(yv) > lim) { on = false; continue; } const px = ax.X(xv), py = ax.Y(yv); on ? ctx.lineTo(px, py) : ctx.moveTo(px, py); on = true; last = [px, py]; }
    ctx.stroke(); ctx.restore(); if (last && k < 1) dot(ctx, last[0], last[1], 7, LC(c, o));
    if (o.label && k > 0.7) { const lx = o.labelAt ?? lerp(a, b, 0.85), ly = fn(lx); ctx.save(); ctx.globalAlpha *= clamp((k - 0.7) / 0.3); label(ctx, o.label, ax.X(lx) + 16, ax.Y(ly) - 34, { size: 32, color: LC(c, o), align: 'left' }); ctx.restore(); }
  }
  function point(ctx, x, y, o = {}) {
    const c = C(), k = o.k == null ? 1 : back(clamp(o.k)); if (k <= 0) return;
    dot(ctx, x, y, (o.r || 8) * k, o.color || c.ink); if (o.label) label(ctx, o.label, x + (o.dx ?? 22), y + (o.dy ?? -24), { size: o.size || 32, color: o.color || c.ink });
  }
  function segment(ctx, a, b, k = 1, o = {}) {
    const c = C(), e = o.ext || 0, A = [a[0] - (b[0] - a[0]) * e, a[1] - (b[1] - a[1]) * e], B = [b[0] + (b[0] - a[0]) * e, b[1] + (b[1] - a[1]) * e], kk = clamp(k); if (kk <= 0) return;
    ctx.save(); ctx.strokeStyle = o.color || c.ink; ctx.lineWidth = o.lw || 3; ctx.lineCap = 'round'; if (o.dash) ctx.setLineDash(o.dash);
    ctx.beginPath(); if (o.fromMid) { const m = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2]; ctx.moveTo(lerp(m[0], A[0], kk), lerp(m[1], A[1], kk)); ctx.lineTo(lerp(m[0], B[0], kk), lerp(m[1], B[1], kk)); } else { ctx.moveTo(A[0], A[1]); ctx.lineTo(lerp(A[0], B[0], kk), lerp(A[1], B[1], kk)); } ctx.stroke(); ctx.restore();
  }
  function compassAt(ctx, cx, cy, px, py, c) {
    const mx = (cx + px) / 2, my = (cy + py) / 2, d = Math.hypot(px - cx, py - cy), nx = -(py - cy) / (d || 1), ny = (px - cx) / (d || 1), sgn = ny < 0 ? 1 : -1, hx = mx + nx * d * 0.55 * sgn, hy = my + ny * d * 0.55 * sgn;
    ctx.save(); ctx.strokeStyle = rgba(c.ink, 0.75); ctx.lineWidth = 5; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(hx, hy); ctx.lineTo(px, py); ctx.stroke(); ctx.fillStyle = rgba(c.ink, 0.85); ctx.beginPath(); ctx.arc(hx, hy, 8, 0, Math.PI * 2); ctx.fill(); ctx.fillRect(hx - 3, hy - 26, 6, 18); ctx.restore();
  }
  function arc(ctx, cx, cy, r, a0, a1, k = 1, o = {}) {
    const c = C(), kk = clamp(k); if (kk <= 0) return; const ae = lerp(a0, a1, kk);
    ctx.save(); ctx.strokeStyle = o.color || rgba(c.ink, 0.6); ctx.lineWidth = o.lw || 2.5; ctx.beginPath(); ctx.arc(cx, cy, r, a0, ae, a1 < a0); ctx.stroke(); ctx.restore();
    if (o.compass && kk < 1) compassAt(ctx, cx, cy, cx + Math.cos(ae) * r, cy + Math.sin(ae) * r, c);
  }
  const ph = (u, i, st) => clamp((u - i * st) / st);
  function bisector(ctx, A, B, u, o = {}) {
    const c = C(), st = o.step || 1.2, d = Math.hypot(B[0] - A[0], B[1] - A[1]), r = o.r || d * 0.7, th = Math.acos(Math.min(1, d / 2 / r)), ang = Math.atan2(B[1] - A[1], B[0] - A[0]);
    const M = [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], h = Math.sqrt(Math.max(0, r * r - d * d / 4)), n = [-(B[1] - A[1]) / d, (B[0] - A[0]) / d], P = [M[0] + n[0] * h, M[1] + n[1] * h], Q = [M[0] - n[0] * h, M[1] - n[1] * h];
    segment(ctx, A, B, sm(ph(u, 0, st)), { lw: 4 }); point(ctx, A[0], A[1], { label: o.labels === false ? '' : 'A', dx: -26, dy: 30 }); point(ctx, B[0], B[1], { label: o.labels === false ? '' : 'B', dx: 26, dy: 30 });
    const k1 = ph(u, 1, st); arc(ctx, A[0], A[1], r, ang - th - 0.3, ang + th + 0.3, sm(clamp(k1 * 2)), { compass: true }); arc(ctx, B[0], B[1], r, ang + Math.PI + th + 0.3, ang + Math.PI - th - 0.3, sm(clamp(k1 * 2 - 1)), { compass: true });
    const k2 = ph(u, 2, st); if (k2 > 0) { point(ctx, P[0], P[1], { k: k2 * 2, color: LC(c, o), label: o.labels === false ? '' : 'P', dx: 24, dy: -20 }); point(ctx, Q[0], Q[1], { k: k2 * 2 - 0.3, color: LC(c, o), label: o.labels === false ? '' : 'Q', dx: 24, dy: 24 }); }
    const k3 = ph(u, 3, st); if (k3 > 0) { segment(ctx, P, Q, sm(k3), { color: LC(c, o), lw: 4, ext: 0.25, fromMid: true }); if (k3 > 0.8) { const s = 18, ux = (B[0] - A[0]) / d, uy = (B[1] - A[1]) / d; ctx.save(); ctx.strokeStyle = LC(c, o); ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(M[0] + ux * s, M[1] + uy * s); ctx.lineTo(M[0] + ux * s + n[0] * s, M[1] + uy * s + n[1] * s); ctx.lineTo(M[0] + n[0] * s, M[1] + n[1] * s); ctx.stroke(); ctx.restore(); point(ctx, M[0], M[1], { r: 6, label: o.labels === false ? '' : 'M', dx: -24, dy: 30 }); } }
    return { P, Q, M };
  }
  function angleBisector(ctx, O, A, B, u, o = {}) {
    const c = C(), st = o.step || 1.2, ua = [A[0] - O[0], A[1] - O[1]], ub = [B[0] - O[0], B[1] - O[1]], la = Math.hypot(...ua), lb = Math.hypot(...ub), ea = [ua[0] / la, ua[1] / la], eb = [ub[0] / lb, ub[1] / lb];
    const r1 = o.r1 || Math.min(la, lb) * 0.45, D = [O[0] + ea[0] * r1, O[1] + ea[1] * r1], E = [O[0] + eb[0] * r1, O[1] + eb[1] * r1], de = Math.hypot(E[0] - D[0], E[1] - D[1]), r2 = o.r2 || de * 0.8;
    const Mm = [(D[0] + E[0]) / 2, (D[1] + E[1]) / 2], hh = Math.sqrt(Math.max(0, r2 * r2 - de * de / 4)), nn = [-(E[1] - D[1]) / de, (E[0] - D[0]) / de], P1 = [Mm[0] + nn[0] * hh, Mm[1] + nn[1] * hh], P2 = [Mm[0] - nn[0] * hh, Mm[1] - nn[1] * hh], P = Math.hypot(P1[0] - O[0], P1[1] - O[1]) > Math.hypot(P2[0] - O[0], P2[1] - O[1]) ? P1 : P2;
    const k0 = sm(ph(u, 0, st)); segment(ctx, O, A, k0, { lw: 4 }); segment(ctx, O, B, k0, { lw: 4 }); point(ctx, O[0], O[1], { label: o.labels === false ? '' : 'O', dx: -26, dy: 0 });
    const k1 = ph(u, 1, st), aa = Math.atan2(ea[1], ea[0]), ab = Math.atan2(eb[1], eb[0]); let a1 = ab; if (a1 < aa) a1 += Math.PI * 2; if (a1 - aa > Math.PI) { a1 -= Math.PI * 2; }
    arc(ctx, O[0], O[1], r1, aa - 0.15 * Math.sign(a1 - aa), a1 + 0.15 * Math.sign(a1 - aa), sm(clamp(k1 * 1.5)), { compass: true }); if (k1 > 0.66) { point(ctx, D[0], D[1], { r: 6, k: (k1 - 0.66) * 3 }); point(ctx, E[0], E[1], { r: 6, k: (k1 - 0.66) * 3 }); }
    const k2 = ph(u, 2, st), ap = Math.atan2(P[1] - D[1], P[0] - D[0]), bp = Math.atan2(P[1] - E[1], P[0] - E[0]); arc(ctx, D[0], D[1], r2, ap - 0.35, ap + 0.35, sm(clamp(k2 * 2)), { compass: true }); arc(ctx, E[0], E[1], r2, bp + 0.35, bp - 0.35, sm(clamp(k2 * 2 - 1)), { compass: true });
    const k3 = ph(u, 3, st); if (k3 > 0) { point(ctx, P[0], P[1], { k: k3 * 2, color: LC(c, o), label: o.labels === false ? '' : 'P', dx: 24, dy: -20 }); const far = [O[0] + (P[0] - O[0]) * 2.2, O[1] + (P[1] - O[1]) * 2.2]; segment(ctx, O, far, sm(k3), { color: LC(c, o), lw: 4 }); }
    return { P, D, E };
  }
  function locus(ctx, ax, kind = 'parabola', u = 0, o = {}) {
    const c = C(), dur = o.dur || 6, colr = LC(c, o), k = clamp(u / dur);
    if (kind === 'parabola') {
      const p = o.p || 1, xa = ax.xr[0] * 0.85, xb = ax.xr[1] * 0.85, Fp = [ax.X(0), ax.Y(p)];
      ctx.save(); ctx.setLineDash([10, 8]); ctx.strokeStyle = rgba(c.ink, 0.6); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(ax.X(ax.xr[0]), ax.Y(-p)); ctx.lineTo(ax.X(ax.xr[1]), ax.Y(-p)); ctx.stroke(); ctx.restore(); label(ctx, '准线', ax.X(ax.xr[1]) - 40, ax.Y(-p) + 28, { size: 26, color: rgba(c.ink, 0.75) });
      point(ctx, Fp[0], Fp[1], { color: c.c2 || '#E86F5A', label: '焦点', dx: 46, dy: 0 });
      plot(ctx, ax, x => x * x / (4 * p), { from: xa, to: xb, k, color: colr, glow: true });
      if (k > 0 && k < 1.01) { const xv = lerp(xa, xb, k), yv = xv * xv / (4 * p), Pp = [ax.X(xv), ax.Y(yv)], Dp = [ax.X(xv), ax.Y(-p)]; segment(ctx, Pp, Fp, 1, { color: c.c1 || '#5B9BD5', lw: 3 }); segment(ctx, Pp, Dp, 1, { color: c.c1 || '#5B9BD5', lw: 3 }); point(ctx, Pp[0], Pp[1], { color: colr, r: 9 }); const dist = Math.hypot(xv, yv - p).toFixed(2); label(ctx, dist, (Pp[0] + Fp[0]) / 2 + 30, (Pp[1] + Fp[1]) / 2, { size: 26, color: c.c1 || '#5B9BD5' }); label(ctx, dist, Dp[0] + 40, (Pp[1] + Dp[1]) / 2, { size: 26, color: c.c1 || '#5B9BD5' }); }
    } else {
      const a = o.a || 3, cc = o.c || 2, b = Math.sqrt(a * a - cc * cc), F1 = [ax.X(-cc), ax.Y(0)], F2 = [ax.X(cc), ax.Y(0)], th = k * Math.PI * 2;
      ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 5; ctx.shadowColor = colr; ctx.shadowBlur = 10; ctx.beginPath(); for (let i = 0; i <= 200; i++) { const a2 = th * i / 200, px = ax.X(a * Math.cos(a2)), py = ax.Y(b * Math.sin(a2)); i ? ctx.lineTo(px, py) : ctx.moveTo(px, py); } ctx.stroke(); ctx.restore();
      point(ctx, F1[0], F1[1], { color: c.c2 || '#E86F5A', label: 'F₁', dy: 30, dx: 0 }); point(ctx, F2[0], F2[1], { color: c.c2 || '#E86F5A', label: 'F₂', dy: 30, dx: 0 });
      const Pp = [ax.X(a * Math.cos(th)), ax.Y(b * Math.sin(th))]; segment(ctx, F1, Pp, 1, { color: c.c1 || '#5B9BD5', lw: 3 }); segment(ctx, F2, Pp, 1, { color: c.c1 || '#5B9BD5', lw: 3 }); point(ctx, Pp[0], Pp[1], { color: colr, r: 9 });
      label(ctx, `${Math.hypot(a * Math.cos(th) + cc, b * Math.sin(th)).toFixed(2)} + ${Math.hypot(a * Math.cos(th) - cc, b * Math.sin(th)).toFixed(2)} = ${(2 * a).toFixed(2)}`, ax.X(0), ax.Y(-b) + 60, { size: 30, color: c.c1 || '#5B9BD5' });
    }
  }
  function terms(o) {
    if (o.terms) return o.terms; const n = o.n || 5, R = o.R || 120, out = [];
    if (o.preset === 'saw') for (let i = 1; i <= n; i++) out.push({ r: 2 * R / (i * Math.PI) * 1.4, f: i, p: i % 2 ? 0 : Math.PI });
    else for (let i = 0; i < n; i++) { const m = 2 * i + 1; out.push({ r: 4 * R / (m * Math.PI), f: m, p: 0 }); }
    return out;
  }
  function epicycles(ctx, x, y, u, o = {}) {
    const c = C(), T = terms(o), w = (o.speed ?? 0.25) * Math.PI * 2, colr = LC(c, o), trace = o.trace ?? 4;
    const tip = tt => { let px = x, py = y; for (const t of T) { const a = t.f * w * tt + (t.p || 0); px += t.r * Math.cos(a); py -= t.r * Math.sin(a); } return [px, py]; };
    let px = x, py = y; ctx.save(); ctx.lineWidth = 2;
    for (const t of T) { const a = t.f * w * u + (t.p || 0), nx = px + t.r * Math.cos(a), ny = py - t.r * Math.sin(a); ctx.strokeStyle = rgba(c.ink, 0.22); ctx.beginPath(); ctx.arc(px, py, Math.abs(t.r), 0, Math.PI * 2); ctx.stroke(); ctx.strokeStyle = rgba(c.ink, 0.7); ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(nx, ny); ctx.stroke(); px = nx; py = ny; }
    ctx.restore(); dot(ctx, px, py, 7, colr);
    const pts = []; for (let tt = Math.max(0, u - trace); tt <= u + 1e-6; tt += 1 / 60) pts.push([tt, ...tip(tt)]);
    ctx.save(); ctx.strokeStyle = colr; ctx.lineWidth = 4; ctx.shadowColor = colr; ctx.shadowBlur = 8;
    if (o.wave != null) { const x0 = o.wave, sp = o.waveSpeed || 120; ctx.beginPath(); pts.forEach(([tt, , yy], i) => { const wx = x0 + (u - tt) * sp; i ? ctx.lineTo(wx, yy) : ctx.moveTo(wx, yy); }); ctx.stroke(); ctx.shadowBlur = 0; ctx.setLineDash([6, 6]); ctx.lineWidth = 2; ctx.strokeStyle = rgba(c.ink, 0.5); ctx.beginPath(); ctx.moveTo(px, py); ctx.lineTo(x0, py); ctx.stroke(); }
    else { ctx.beginPath(); pts.forEach(([, xx, yy], i) => i ? ctx.lineTo(xx, yy) : ctx.moveTo(xx, yy)); ctx.stroke(); }
    ctx.restore(); return { tip: [px, py] };
  }
  K.construct = { axes, plot, point, segment, arc, bisector, angleBisector, locus, epicycles, label };
})();
