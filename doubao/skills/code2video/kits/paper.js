// 积木：纸片层（普通脚本，挂在 window.KIT.paper）。剪纸绘本、手账拼贴、贴纸科普的物质感：投影、纸纹、撕边、胶带、白边贴纸。
//   layer(ctx, pathFn, fill, o)     一片剪纸：pathFn 只描路径；带投影和纸纹。o：{ shadow 投影大小（默认 1）, grain 纸纹浓淡（默认 0.5）, alpha }
//   card(ctx, x, y, w, h, o)        一张纸卡（圆角、投影、纸纹）：o { fill, r, rot, shadow }，(x, y) 是中心
//   torn(ctx, x, y, w, h, o)        撕边纸片：o { seed, fill, rot, edges 'tb'/'all'/'b' }
//   tear(ctx, x, y, w, h, u, o)     撕纸的过程：沿毛边线从上往下撕开，u 0–1；o { at 撕的位置, wave 波浪幅度（撕波浪线）, waves, open 张开角度, sep 撕完移开, fill, seed, rot }
//   tape(ctx, x, y, w, o)           一截纸胶带：o { rot, color, alpha }
//   sticker(ctx, pathFn, fill, o)   白边贴纸：o { border 白边宽, shadow }
//   grainOver(ctx, pathFn, a)       在一个形状里叠纸纹（自己画的形状也想有纸感时用）
//   stars(ctx, t, o)、moon(ctx, x, y, r, o)、cloud(ctx, x, y, s, o)  剪纸星星、月亮、云
(function () {
  const K = (window.KIT = window.KIT || {});
  const F = window.FILM, { rng, rgba, shade } = F;
  const C = () => F.col();
  let PAT = null;
  function pattern(ctx) {
    if (PAT) return PAT;
    const cv = document.createElement('canvas'); cv.width = cv.height = 256; const g = cv.getContext('2d'), r = rng(77);
    for (let i = 0; i < 2600; i++) { g.fillStyle = r() < 0.5 ? `rgba(255,255,255,${0.12 + r() * 0.18})` : `rgba(80,60,40,${0.05 + r() * 0.08})`; g.fillRect(r() * 256, r() * 256, 1 + r() * 1.5, 1 + r() * 1.5); }
    g.lineCap = 'round'; for (let i = 0; i < 90; i++) { const x = r() * 256, y = r() * 256, a = r() * Math.PI, l = 6 + r() * 18; g.strokeStyle = `rgba(90,70,50,${0.05 + r() * 0.06})`; g.lineWidth = 0.7; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
    return (PAT = ctx.createPattern(cv, 'repeat'));
  }
  function grainOver(ctx, pathFn, a = 0.5) { if (a <= 0) return; ctx.save(); ctx.beginPath(); pathFn(ctx); ctx.clip(); ctx.globalAlpha *= a; ctx.fillStyle = pattern(ctx); ctx.fillRect(-4000, -4000, 8000, 8000); ctx.restore(); }
  function layer(ctx, pathFn, fill, o = {}) {
    const k = o.shadow ?? 1;
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha;
    ctx.beginPath(); pathFn(ctx); ctx.shadowColor = `rgba(40,25,20,${0.28 * Math.min(1, k)})`; ctx.shadowBlur = 10 * k; ctx.shadowOffsetY = 5 * k; ctx.fillStyle = fill; ctx.fill();
    ctx.restore();
    ctx.save(); if (o.alpha != null) ctx.globalAlpha *= o.alpha; grainOver(ctx, pathFn, o.grain ?? 0.5); ctx.restore();
  }
  function card(ctx, x, y, w, h, o = {}) {
    const c = C(), fill = o.fill || c.chip || '#FFFDF6', r = o.r ?? 18;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0);
    layer(ctx, g => K.shots.rr(g, -w / 2, -h / 2, w, h, r), fill, { shadow: o.shadow ?? 1.2, grain: o.grain ?? 0.6, alpha: o.alpha });
    ctx.restore();
  }
  function torn(ctx, x, y, w, h, o = {}) {
    const c = C(), r = rng(o.seed || 3), fill = o.fill || c.chip || '#FFFDF6', ed = o.edges || 'tb';
    const path = g => {
      const jag = (x0, y0, x1, y1, on) => { const n = Math.max(2, Math.round(Math.hypot(x1 - x0, y1 - y0) / 14)); for (let i = 1; i <= n; i++) { const k = i / n, j = on ? (r() - 0.5) * 9 : 0; const nx = -(y1 - y0), ny = x1 - x0, L = Math.hypot(nx, ny) || 1; g.lineTo(x0 + (x1 - x0) * k + nx / L * j, y0 + (y1 - y0) * k + ny / L * j); } };
      g.moveTo(-w / 2, -h / 2); jag(-w / 2, -h / 2, w / 2, -h / 2, ed !== 'b'); jag(w / 2, -h / 2, w / 2, h / 2, ed === 'all'); jag(w / 2, h / 2, -w / 2, h / 2, true); jag(-w / 2, h / 2, -w / 2, -h / 2, ed === 'all'); g.closePath();
    };
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0); layer(ctx, path, fill, { shadow: 1, grain: 0.7, alpha: o.alpha }); ctx.restore();
  }
  function tape(ctx, x, y, w, o = {}) {
    const c = C(), h = o.h || 42;
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot ?? -0.12); ctx.globalAlpha *= o.alpha ?? 0.82;
    ctx.beginPath(); const z = 6; ctx.moveTo(-w / 2, -h / 2); for (let i = 0; i <= 6; i++) ctx.lineTo(w / 2 + (i % 2 ? -z : 0), -h / 2 + h * i / 6); ctx.lineTo(-w / 2, h / 2); for (let i = 6; i >= 0; i--) ctx.lineTo(-w / 2 + (i % 2 ? z : 0), -h / 2 + h * i / 6); ctx.closePath();
    ctx.fillStyle = o.color || c.c3 || '#F2A7A0'; ctx.fill(); ctx.globalAlpha *= 0.35; ctx.fillStyle = '#FFFFFF'; for (let i = -w / 2; i < w / 2; i += 22) ctx.fillRect(i, -h / 2, 8, h);
    ctx.restore();
  }
  function sticker(ctx, pathFn, fill, o = {}) {
    const b = o.border ?? 10;
    ctx.save(); ctx.beginPath(); pathFn(ctx); ctx.lineJoin = 'round'; ctx.lineWidth = b * 2; ctx.strokeStyle = '#FFFFFF'; ctx.shadowColor = 'rgba(40,25,20,0.25)'; ctx.shadowBlur = 10; ctx.shadowOffsetY = 4; ctx.stroke(); ctx.shadowColor = 'transparent'; ctx.fillStyle = '#FFFFFF'; ctx.fill(); ctx.restore();
    ctx.save(); ctx.beginPath(); pathFn(ctx); ctx.fillStyle = fill; ctx.fill(); ctx.restore();
  }
  function stars(ctx, t, o = {}) {
    const c = C(), r = rng(o.seed || 5), n = o.n || 14, W = F.W, H = F.H;
    for (let i = 0; i < n; i++) {
      const x = r() * W, y = r() * H * (o.y1 ?? 0.45), s = 10 + r() * 14, rot = r() * 6 + Math.sin(t * 0.8 + i) * 0.15, k = 0.75 + 0.25 * Math.sin(t * 2 + i * 1.7);
      layer(ctx, g => { for (let j = 0; j < 10; j++) { const a = j / 10 * Math.PI * 2 + rot, rr = j % 2 ? s * 0.45 : s; g.lineTo(x + Math.cos(a) * rr, y + Math.sin(a) * rr); } g.closePath(); }, o.color || c.c1 || '#F2D57E', { shadow: 0.6, alpha: k });
    }
  }
  function moon(ctx, x, y, r, o = {}) {
    const c = C(); if (o.glow !== false) { const g = ctx.createRadialGradient(x, y, 0, x, y, r * 3); g.addColorStop(0, rgba(o.color || c.c1 || '#F2D57E', 0.3)); g.addColorStop(1, rgba(o.color || c.c1 || '#F2D57E', 0)); ctx.fillStyle = g; ctx.fillRect(x - r * 3, y - r * 3, r * 6, r * 6); }
    layer(ctx, g => { g.arc(x, y, r, 0, Math.PI * 2); if (o.crescent !== false) { g.moveTo(x + r * 0.42 + r * 0.9, y - r * 0.25); g.arc(x + r * 0.42, y - r * 0.25, r * 0.9, 0, Math.PI * 2, true); } }, o.color || c.c1 || '#F2D57E');
  }
  function cloud(ctx, x, y, s = 1, o = {}) {
    layer(ctx, g => { for (const [dx, dy, rr] of [[0, 0, 38], [42, -16, 50], [92, 0, 38], [46, 10, 36]]) { g.moveTo(x + (dx + rr) * s, y + dy * s); g.arc(x + dx * s, y + dy * s, rr * s, 0, Math.PI * 2); } }, o.color || '#FFFFFF', { shadow: 0.8, alpha: o.alpha });
  }
  // 撕纸：一张纸（(x, y) 中心、w×h）沿一条毛边线从上往下撕开，u 0–1 是撕到哪；撕开的那半张绕撕口末端张开，撕口露出白色纸纤维。
  // o { at 撕的位置（占宽度的比例，默认 0.5）, wave 波浪幅度（像素，撕波浪线给 20–30）, waves 几道弯（默认 3）, open 张开角度（弧度，默认 0.22）,
  //     sep 0–1 撕完后右半张移开（配 apart 像素，默认 160）, fill, seed, rot }
  function tear(ctx, x, y, w, h, u, o = {}) {
    const c = C(), fill = o.fill || c.chip || '#FFFDF6', r = rng(o.seed || 5), N = Math.max(12, Math.round(h / 10)), ax = -w / 2 + w * (o.at ?? 0.5), wave = o.wave || 0, waves = o.waves || 3;
    const L = Array.from({ length: N + 1 }, (_, i) => { const t = i / N; return [ax + wave * Math.sin(2 * Math.PI * waves * t) + (i && i < N ? (r() - 0.5) * 7 : 0), -h / 2 + t * h]; });
    const uu = Math.max(0, Math.min(1, u)), pi = Math.round(uu * N), piv = L[pi], th = (o.open ?? 0.22) * uu, sep = (o.sep || 0) * (o.apart ?? 160);
    const poly = pts => g => { pts.forEach(([px, py], i) => (i ? g.lineTo(px, py) : g.moveTo(px, py))); g.closePath(); };
    const fiber = pts => { ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,0.95)'; ctx.lineWidth = 3.5; ctx.lineJoin = 'round'; ctx.beginPath(); pts.forEach(([px, py], i) => (i ? ctx.lineTo(px, py) : ctx.moveTo(px, py))); ctx.stroke(); ctx.restore(); };
    ctx.save(); ctx.translate(x, y); ctx.rotate(o.rot || 0);
    layer(ctx, poly([[-w / 2, -h / 2], ...L, [-w / 2, h / 2]]), fill, { shadow: 1, grain: 0.7 });   // 左半张不动
    if (pi < N) layer(ctx, poly([...L.slice(pi), [w / 2, h / 2], [w / 2, piv[1]]]), fill, { shadow: 1, grain: 0.7 });   // 还没撕到的下半截
    if (pi > 0) {
      fiber(L.slice(0, pi + 1));
      ctx.save(); ctx.translate(piv[0] + sep, piv[1]); ctx.rotate(th); ctx.translate(-piv[0], -piv[1]);   // 撕开的右上半张绕撕口末端张开
      const up = [...L.slice(0, pi + 1)].reverse();
      layer(ctx, poly([[w / 2, piv[1]], [w / 2, -h / 2], ...L.slice(0, pi + 1)]), fill, { shadow: 1, grain: 0.7 }); fiber(up);
      ctx.restore();
    }
    ctx.restore();
  }
  K.paper = { layer, card, torn, tear, tape, sticker, grainOver, stars, moon, cloud, pattern };
})();
