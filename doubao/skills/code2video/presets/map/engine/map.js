// 地图插件：Web 墨卡托世界坐标（MAPDATA 由 tools/map/pack_map.mjs 生成）、镜头关键帧、地形与河流图层、地名点位、路线、标记。
// 规矩：坐标只从地名表（places.json → MAPDATA.places）来，片子里不写经纬度；不画任何行政边界、国界、疆域面。
// 用法：const MAP = makeMap(window.MAPDATA); const c = MAP.cam(t); MAP.layer(t, c, {...}); ctx.drawImage(MAP.canvas, 0, 0); MAP.mark('id', c, a);
'use strict';
function makeMap(M, opt = {}) {
  const P = Object.fromEntries(M.places.map(p => [p.id, p]));
  const light = THEME_NAME === 'ink' || THEME_NAME === 'paper' || THEME_NAME === 'qinglv', QL = THEME_NAME === 'qinglv';
  // 河流与字的样式：浅底用墨蓝细线，暗底用发光的青蓝线
  const style = {
    river: light ? 'rgba(63,95,122,0.88)' : 'rgba(96,178,230,0.9)', flow: light ? 'rgba(190,212,226,0.85)' : 'rgba(214,240,255,0.85)',
    riverGlow: light ? 0 : 10, halo: light ? 'rgba(231,220,195,0.94)' : 'rgba(6,12,24,0.88)', dot: COL.bg,
    land: light ? 'rgba(120,95,60,0.07)' : 'rgba(127,170,210,0.08)', lake: light ? 'rgba(110,140,160,0.38)' : 'rgba(70,150,210,0.3)',
    coast: light ? 'rgba(63,95,122,0.7)' : 'rgba(150,200,235,0.6)',
    // 青绿古舆图：河画成双线（深边浅心），湖泊石青
    ...(QL ? { river: 'rgba(170,204,212,0.95)', riverEdge: 'rgba(46,95,120,0.92)', flow: 'rgba(244,250,250,0.7)', lake: 'rgba(120,170,186,0.55)', coast: 'rgba(46,95,120,0.8)', halo: 'rgba(230,217,186,0.94)' } : {}),
    ...(opt.style || {}),
  };
  // 视窗：地图内容在这里面显示，靠近边缘渐隐（下边让出字幕区）
  const SAFE = LAYOUT.frame || LAYOUT.safe;   // 取景框沿用原来的边距（文字的安全区另算，四边 5%；这个框本身已在安全区里）
  const VIEW = { x0: SAFE.x0 + 40, x1: SAFE.x1 - 40, y0: SAFE.y0 + 60, y1: LAYOUT.subY - 146, ...(opt.view || {}) };
  // e：渐隐带额外放宽多少像素（东西在屏幕上走得快时放宽，免得一两帧就从边上冒出来）
  const labelFade = (x, y, e = 0) => clamp((y - VIEW.y0) / (40 + e)) * clamp((VIEW.y1 - y) / (50 + e)) * clamp((x - VIEW.x0) / (40 + e)) * clamp((VIEW.x1 - x) / (40 + e));
  // 标签保护：标签比圆点宽，圆点还在视窗里时标签可能已经伸出安全区；靠近安全区边缘 24px 内渐隐（opt.labelGuard: false 关掉）
  const guard = (x0, x1, y0, y1, e = 0) => opt.labelGuard === false ? 1
    : clamp((x0 - SAFE.x0) / (24 + e)) * clamp((SAFE.x1 - x1) / (24 + e)) * clamp((y0 - SAFE.y0) / (24 + e)) * clamp((VIEW.y1 + 60 - y1) / (24 + e));
  // 把一张图（或画布）的四边羽化掉 f 像素，画到地图上不露直边；im 为 null 时做一块同样大小的实心遮罩
  function feather(im, f, w = im.naturalWidth || im.width, h = im.naturalHeight || im.height) {
    const tc = makeCanvas(w, h), g = tc.getContext('2d');
    if (im) g.drawImage(im, 0, 0); else { g.fillStyle = '#000'; g.fillRect(0, 0, w, h); }
    if (!(f > 0)) return tc;
    g.globalCompositeOperation = 'destination-out';
    for (const [x0, y0, x1, y1, rx, ry, rw, rh] of [[0, 0, f, 0, 0, 0, f, h], [w, 0, w - f, 0, w - f, 0, f, h], [0, 0, 0, f, 0, 0, w, f], [0, h, 0, h - f, 0, h - f, w, f]]) {
      const gr = g.createLinearGradient(x0, y0, x1, y1);
      gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)');
      g.fillStyle = gr; g.fillRect(rx, ry, rw, rh);
    }
    return tc;
  }
  // 地形图层；opt.terrainFeather（地形像素）> 0 时，加载后先把四边羽化，地形图不会在画面里露出直边
  let terrain = null, terrainSrc = null;
  if (M.terrain && M.terrain.png) {
    terrain = new Image();
    terrain.src = M.terrain.png;
    const f = opt.terrainFeather || 0;
    READY.push(terrain.decode().then(() => { terrainSrc = f > 0 ? feather(terrain, f) : terrain; }));
  }
  // 推近镜头的细地形（map-data.mjs 按剧本补的，坐标已换算成底图这一级）：底图放大到 1.4 倍以上时淡入，盖住底图
  const DETAIL = (M.detail || []).map(D => {
    const d = { ...D, im: new Image(), src: null, mask: null, a: 0 };
    d.im.src = D.png;
    READY.push(d.im.decode().then(() => {
      d.src = feather(d.im, 40);
      d.mask = feather(null, 10, Math.ceil(d.im.naturalWidth / 4), Math.ceil(d.im.naturalHeight / 4));   // 擦掉底图用的软边遮罩（小一些，画的时候放大）
    }));
    return d;
  });

  /* 河流：折线，统一成自西向东，按弧长 s（世界像素）取点 */
  function polyline(pts) {
    if (pts[0][0] > pts[pts.length - 1][0]) pts = pts.slice().reverse();
    const len = [0];
    for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const total = len[len.length - 1];
    function point(s) { // → [X, Y, 走向角]
      s = clamp(s, 0, total);
      let i = 1;
      while (i < pts.length - 1 && len[i] < s) i++;
      const u = (s - len[i - 1]) / Math.max(1e-9, len[i] - len[i - 1]);
      const [x0, y0] = pts[i - 1], [x1, y1] = pts[i];
      return [x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, Math.atan2(y1 - y0, x1 - x0)];
    }
    function arcOf(X, Y) { // 离 (X, Y) 最近的河上位置
      let best = Infinity, bs = 0;
      for (let i = 1; i < pts.length; i++) {
        const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], dx = x1 - x0, dy = y1 - y0, L2 = dx * dx + dy * dy;
        const u = clamp(((X - x0) * dx + (Y - y0) * dy) / Math.max(1e-9, L2));
        const d = Math.hypot(X - (x0 + dx * u), Y - (y0 + dy * u));
        if (d < best) { best = d; bs = len[i - 1] + u * Math.sqrt(L2); }
      }
      return bs;
    }
    function path(c, s0, s1, off = 0) { // 屏幕上的一段河（off：往河的左右两侧平移，单位世界像素）
      const p = new Path2D();
      const n = Math.max(2, Math.ceil((s1 - s0) / 2));
      for (let i = 0; i <= n; i++) {
        const [x, y, ang] = point(lerp(s0, s1, i / n));
        const [X, Y] = toScr(x - Math.sin(ang) * off, y + Math.cos(ang) * off, c);
        i ? p.lineTo(X, Y) : p.moveTo(X, Y);
      }
      return p;
    }
    const at = id => arcOf(P[id].X, P[id].Y);   // 地名在这条河上的位置
    return { pts, total, point, arcOf, path, at };
  }
  const rivers = M.rivers.map(r => ({ name: r.name, lines: r.parts.map(polyline) }));
  function river(name = 0, part = 0) {
    const r = typeof name === 'number' ? rivers[name] : rivers.find(x => x.name === name);
    if (!r) throw new Error(`MAPDATA 里没有这条河：${name}`);
    return r.lines[part];
  }
  // 离 (X, Y) 最近的河（世界像素，maxD 以内）：{ name: 河的序号, part, L, s 河上位置, d 距离 }；战船摆到河上、高亮两地之间的一段河用
  function nearRiver(X, Y, maxD = Infinity, only) {
    let best = null;
    rivers.forEach((r, ri) => {
      if (only !== undefined && r.name !== only && ri !== only) return;
      r.lines.forEach((L, part) => { const s = L.arcOf(X, Y), [x, y] = L.point(s), d = Math.hypot(x - X, y - Y); if (d < maxD && (!best || d < best.d)) best = { name: ri, part, L, s, d }; });
    });
    return best;
  }
  // 沿河的路线（世界坐标折线）：从 (X0, Y0) 到 (X1, Y1)，两头离河都不超过 maxD；可以跨几段相连的河（一段的端点落在另一段上就算连着，
  // 比如数据里分成好几段的长江、汉水汇进长江）。两头各接一小段到地名本身。找不到、或者沿河比直线绕远 3.5 倍以上，返回 null。
  // smooth（世界像素）：军队的路线只大致顺着河走，按这么宽做滑动平均，不描每一个小弯（荆江九曲回肠，照描的话路程是直线的两三倍，标记跑得飞快、一闪一闪）
  let LINKS = null;
  const PARTS = rivers.flatMap(r => r.lines);
  function smoothPath(pts, win) {
    const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const tot = L[L.length - 1], n = Math.max(2, Math.ceil(tot / Math.max(0.5, win / 8)));
    let q = [];
    for (let k = 0, i = 1; k <= n; k++) { const d = (tot * k) / n; while (i < pts.length - 1 && L[i] < d) i++; const u = clamp((d - L[i - 1]) / Math.max(1e-9, L[i] - L[i - 1])); q.push([lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u)]); }
    for (let pass = 0; pass < 3; pass++) q = q.map((p, k) => { const r = Math.min(4, k, q.length - 1 - k); if (!r) return p; let x = 0, y = 0; for (let j = -r; j <= r; j++) { x += q[k + j][0]; y += q[k + j][1]; } return [x / (2 * r + 1), y / (2 * r + 1)]; });
    return q;
  }
  function riverPath(X0, Y0, X1, Y1, maxD, smooth = 0) {
    const near = (X, Y) => { let b = null; PARTS.forEach((L, i) => { const s = L.arcOf(X, Y), [x, y] = L.point(s), d = Math.hypot(x - X, y - Y); if (d < maxD && (!b || d < b.d)) b = { i, s, d }; }); return b; };
    const A = near(X0, Y0), B = near(X1, Y1);
    if (!A || !B) return null;
    if (!LINKS) { // 哪两段河连着：端点离另一段不到 3 世界像素
      LINKS = PARTS.map(() => []);
      PARTS.forEach((L, i) => [0, L.total].forEach(se => {
        const [x, y] = L.point(se);
        PARTS.forEach((M, j) => { if (i === j) return; const s2 = M.arcOf(x, y), [mx, my] = M.point(s2); if (Math.hypot(mx - x, my - y) < 3) { LINKS[i].push({ j, from: se, to: s2 }); LINKS[j].push({ j: i, from: s2, to: se }); } });
      }));
    }
    const prev = new Map([[A.i, null]]), q = [A.i];
    while (q.length) { const i = q.shift(); if (i === B.i) break; for (const l of LINKS[i]) if (!prev.has(l.j)) { prev.set(l.j, { i, from: l.from, to: l.to }); q.push(l.j); } }
    if (!prev.has(B.i)) return null;
    const chain = [];
    for (let cur = B.i, endS = B.s; ;) { const p = prev.get(cur); if (!p) { chain.unshift([cur, A.s, endS]); break; } chain.unshift([cur, p.to, endS]); endS = p.from; cur = p.i; }
    const out = [[X0, Y0]];
    for (const [i, s0, s1] of chain) { const L = PARTS[i], n = Math.max(2, Math.ceil(Math.abs(s1 - s0) / 2)); for (let k = 0; k <= n; k++) { const [x, y] = L.point(lerp(s0, s1, k / n)); out.push([x, y]); } }
    out.push([X1, Y1]);
    let len = 0; for (let k = 1; k < out.length; k++) len += Math.hypot(out[k][0] - out[k - 1][0], out[k][1] - out[k - 1][1]);
    return len > 3.5 * Math.hypot(X1 - X0, Y1 - Y0) ? null : smooth > 0 ? smoothPath(out, smooth) : out;
  }

  /* 镜头：keys = [[t, X, Y, 缩放, 屏幕中心 y], …]；X、Y 也可以写地名 id（[t, 'id', 缩放, 屏幕中心 y]） */
  const toScr = (X, Y, c) => [(c.cx ?? W / 2) + (X - c.X) * c.s, c.cy + (Y - c.Y) * c.s];
  function norm(k) {
    if (typeof k[1] === 'string') { const p = P[k[1]]; if (!p) throw new Error(`地名表里没有：${k[1]}`); return [k[0], p.X, p.Y, k[2], k[3] ?? (VIEW.y0 + VIEW.y1) / 2]; }
    return [k[0], k[1], k[2], k[3], k[4] ?? (VIEW.y0 + VIEW.y1) / 2];
  }
  let CAM = (opt.cam || []).map(norm);
  function cam(t, keys) {
    const K = keys ? keys.map(norm) : CAM;
    if (!K.length) throw new Error('没有镜头关键帧：makeMap(M, { cam: [...] })');
    let i = 1;
    while (i < K.length - 1 && K[i][0] < t) i++;
    if (K.length === 1) { const k = K[0]; return { X: k[1], Y: k[2], s: k[3], cy: k[4] }; }
    const a = K[i - 1], b = K[i], u = eio(ramp(t, a[0], b[0]));
    return { X: lerp(a[1], b[1], u), Y: lerp(a[2], b[2], u), s: Math.exp(lerp(Math.log(a[3]), Math.log(b[3]), u)), cy: lerp(a[4], b[4], u) };
  }
  // 分镜式镜头：list = [[开始时刻, 取景, 推移秒数?], …]，取景是 frame() 的结果。每一条的意思是“从这一刻起用几秒（默认 move）
  // 推到这个取景，然后停住，直到下一条”。比手写关键帧省事，也不会因为少写一个停留帧而变成十几秒的慢推。
  function shots(list, move = 1.6) {
    const keys = [];
    list.forEach(([t, F, mv], i) => {
      if (!Array.isArray(F) || F.length < 3) throw new Error(`MAP.shots 第 ${i + 1} 条的取景不对，要写 MAP.frame(…) 的结果`);
      if (i === 0) { keys.push([t, ...F]); return; }
      const d = mv ?? move, next = list[i + 1];
      if (t <= list[i - 1][0]) throw new Error(`MAP.shots 第 ${i + 1} 条的时刻 ${t} 不比上一条晚`);
      if (next && t + d > next[0]) throw new Error(`MAP.shots 第 ${i + 1} 条：${t}s 起推 ${d}s，还没推完就到了下一条（${next[0]}s），缩短推移或错开时刻`);
      keys.push([t, ...list[i - 1][1]], [t + d, ...F]);
    });
    CAM = keys.map(norm);
    return keys;
  }
  // 让一组地名正好装进视窗：返回 [X, Y, 缩放, 屏幕中心 y]，可以直接放进镜头关键帧。
  // reserve 给画面某一侧留出空间放画像、引文卡：{ right: 520 } 表示右边 520px 不放地图内容（也可写 left / top / bottom）
  // 几个地名挨得很近时缩放会很大，最多放大到 opt.maxScale（默认 30），再大地形就糊成一片了
  function frame(ids, pad = 120, reserve = {}) {
    const ps = ids.map(id => { const p = P[id]; if (!p) throw new Error(`地名表里没有：${id}`); return p; });
    const xs = ps.map(p => p.X), ys = ps.map(p => p.Y);
    const X0 = Math.min(...xs), X1 = Math.max(...xs), Y0 = Math.min(...ys), Y1 = Math.max(...ys);
    const vx0 = VIEW.x0 + (reserve.left || 0), vx1 = VIEW.x1 - (reserve.right || 0), vy0 = VIEW.y0 + (reserve.top || 0), vy1 = VIEW.y1 - (reserve.bottom || 0);
    const s = Math.min(opt.maxScale ?? 30, (vx1 - vx0 - 2 * pad) / Math.max(1, X1 - X0), (vy1 - vy0 - 2 * pad) / Math.max(1, Y1 - Y0));
    const cx = (vx0 + vx1) / 2, cy = (vy0 + vy1) / 2;
    const X = (X0 + X1) / 2 - (cx - W / 2) / s, Y = (Y0 + Y1) / 2;
    return opt.inside ? [...inside(X, Y, s, cy, ps, { x0: vx0, x1: vx1, y0: vy0, y1: vy1 }, pad), s, cy] : [X, Y, s, cy];
  }
  // 取景别超出地形数据（露出空白、河流在一条线上被截断）：视窗超出时往数据里挪，但这组地名都还要留在视窗 v 里（离边 pad/2）。
  // makeMap 的 opt.inside 为真时 frame() 自动做（新片模板默认开）；剧本播放器自己取景时也调用它
  function inside(X, Y, k, cy, ps, v, pad) {
    const T = M.terrain;
    if (!T) return [X, Y];
    const fw = 0.6 * (opt.terrainFeather || 0) * (T.width / ((terrain && terrain.naturalWidth) || T.width));
    const D = [T.worldX0 + fw, T.worldY0 + fw, T.worldX0 + T.width - fw, T.worldY0 + T.height - fw];
    const w0 = X + (VIEW.x0 + 40 - W / 2) / k, w1 = X + (VIEW.x1 - 40 - W / 2) / k, h0 = Y + (VIEW.y0 + 20 - cy) / k, h1 = Y + (VIEW.y1 - 30 - cy) / k;
    const want = (a0, a1, d0, d1) => (a1 - a0 > d1 - d0 ? (d0 + d1) / 2 - (a0 + a1) / 2 : a0 < d0 ? d0 - a0 : a1 > d1 ? d1 - a1 : 0);
    const lo = (q, c0, e1) => Math.max(...ps.map(p => p[q] - c0 - e1 / k)), hi = (q, c0, e0) => Math.min(...ps.map(p => p[q] - c0 - e0 / k));
    const sx = clamp(want(w0, w1, D[0], D[2]), lo('X', X, v.x1 - pad / 2 - W / 2), hi('X', X, v.x0 + pad / 2 - W / 2));
    const sy = clamp(want(h0, h1, D[1], D[3]), lo('Y', Y, v.y1 - pad / 2 - cy), hi('Y', Y, v.y0 + pad / 2 - cy));
    return [X + (Number.isFinite(sx) ? sx : 0), Y + (Number.isFinite(sy) ? sy : 0)];
  }
  // 两个地名之间的大圆距离（公里），用来算“直线相距多远”，结果写进 FACTS
  function km(a, b) {
    const R = 6371, d = Math.PI / 180, A = P[a], B = P[b];
    if (!A || !B) throw new Error(`地名表里没有：${!A ? a : b}`);
    const h = Math.sin(((B.lat - A.lat) * d) / 2) ** 2 + Math.cos(A.lat * d) * Math.cos(B.lat * d) * Math.sin(((B.lon - A.lon) * d) / 2) ** 2;
    return 2 * R * Math.asin(Math.sqrt(h));
  }

  /* 图层：陆地 + 地形 + 湖泊 + 海岸线 + 河流 + 高亮段，四边渐隐。o：land、terrain、lakes、coast 各层透明度（默认 1）；
     river、riverProg 第一条河的透明度与画到哪；
     rivers: [{ name, part, a, prog }] 多条河；highlight: [s0, s1, a] 或 [{ name, part, s0, s1, a, color, w }] */
  const canvas = makeCanvas(W, H), mg = canvas.getContext('2d');
  let detailCover = 0;   // 这一帧细地形盖住了视窗的多少（0–1，乘过透明度）
  // 一张地形图画到 g 上的 (x, y, w, h)：放得很大时只取画面里的那一块，整张放大会超出画布上限、画成黑屏。
  // 缩放质量用 medium：和 high 肉眼看不出差别（像素差不到 1%），每帧省三成时间
  function blit(src, x0, y0, dw, dh, a, g = mg) {
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'medium'; g.globalAlpha = a;
    if (dw <= 16384 && dh <= 16384) { g.drawImage(src, x0, y0, dw, dh); return; }
    const kx = (src.naturalWidth || src.width) / dw, ky = (src.naturalHeight || src.height) / dh;
    const vx0 = Math.max(0, -x0), vy0 = Math.max(0, -y0), vx1 = Math.min(dw, W - x0), vy1 = Math.min(dh, H - y0);
    if (vx1 > vx0 && vy1 > vy0) g.drawImage(src, vx0 * kx, vy0 * ky, (vx1 - vx0) * kx, (vy1 - vy0) * ky, x0 + vx0, y0 + vy0, vx1 - vx0, vy1 - vy0);
  }
  // 地形（底图 + 推近镜头的细地形）按镜头缓存：缩放大图是一帧里最费时的一步，镜头停住的帧（占大半）直接用上一帧画好的
  const tcache = makeCanvas(W, H), tg = tcache.getContext('2d');
  let tkey = '';
  // 四边渐隐的遮罩只做一次（以前每帧画四条渐变）
  let EDGE = null;
  function mountains(g, T, c) {
    const placed = [], k = Math.sqrt(Math.max(0.3, c.s));
    for (const [px, py, e, prom] of T.peaks) {
      const [x, y] = toScr(T.worldX0 + px, T.worldY0 + py, c);
      if (x < -40 || y < -40 || x > W + 40 || y > H + 40) continue;
      const sz = Math.max(11, Math.min(34, (9 + prom / 110) * k));
      if (placed.some(([qx, qy, qs]) => Math.hypot(qx - x, qy - y) < (qs + sz) * 0.95)) continue;
      placed.push([x, y, sz]);
      g.save(); g.translate(x, y + sz * 0.35);
      const grd = g.createLinearGradient(0, -sz * 1.2, 0, 0); grd.addColorStop(0, '#2E6A8E'); grd.addColorStop(1, '#5E9A70');
      g.fillStyle = grd; g.strokeStyle = 'rgba(34,30,26,0.85)'; g.lineWidth = 1.4; g.lineJoin = 'round';
      const hill = (cx, h, w) => { g.beginPath(); g.moveTo(cx - w, 0); g.quadraticCurveTo(cx - w * 0.45, -h * 0.35, cx, -h); g.quadraticCurveTo(cx + w * 0.45, -h * 0.35, cx + w, 0); g.closePath(); g.fill(); g.stroke(); };
      hill(-sz * 0.55, sz * 0.75, sz * 0.5); hill(sz * 0.55, sz * 0.7, sz * 0.5); hill(0, sz * 1.15, sz * 0.62);
      g.strokeStyle = 'rgba(244,236,214,0.7)'; g.lineWidth = 1; g.beginPath(); g.moveTo(-sz * 0.12, -sz * 0.85); g.quadraticCurveTo(-sz * 0.2, -sz * 0.45, -sz * 0.36, -sz * 0.2); g.stroke();
      g.restore();
    }
  }
  function layer(t, c, o = {}) {
    detailCover = 0; for (const d of DETAIL) d.a = 0;
    mg.setTransform(1, 0, 0, 1, 0, 0); mg.globalCompositeOperation = 'source-over'; mg.globalAlpha = 1;
    mg.clearRect(0, 0, W, H);
    const ring = rg => { const p = new Path2D(); rg.forEach(([X, Y], i) => { const [x, y] = toScr(X, Y, c); i ? p.lineTo(x, y) : p.moveTo(x, y); }); p.closePath(); return p; };
    if (M.land && M.land.length && (o.land ?? 1) > 0) {
      mg.save(); mg.globalAlpha = o.land ?? 1; mg.fillStyle = style.land;
      for (const l of M.land) for (const rg of l.rings) mg.fill(ring(rg));
      mg.restore();
    }
    if (terrain && (o.terrain ?? 1) > 0) {
      const T = M.terrain, [x0, y0] = toScr(T.worldX0, T.worldY0, c), dw = T.width * c.s, dh = T.height * c.s, src = terrainSrc || terrain;
      const dets = [];
      for (const d of DETAIL) { // 细地形：底图放大到 1.4 倍以上时淡入
        const a = (o.terrain ?? 1) * clamp((c.s - 1.4) / 0.6);
        if (!d.src || a <= 0.003) continue;
        const [dx, dy] = toScr(d.X0, d.Y0, c), ddw = d.w * c.s, ddh = d.h * c.s;
        if (dx > W || dy > H || dx + ddw < 0 || dy + ddh < 0) continue;
        d.a = a; dets.push([d, dx, dy, ddw, ddh, a]);
        const iw = Math.max(0, Math.min(dx + ddw, VIEW.x1) - Math.max(dx, VIEW.x0)), ih = Math.max(0, Math.min(dy + ddh, VIEW.y1) - Math.max(dy, VIEW.y0));
        detailCover = Math.max(detailCover, (a * iw * ih) / ((VIEW.x1 - VIEW.x0) * (VIEW.y1 - VIEW.y0)));
      }
      const key = [c.X, c.Y, c.s, c.cy, c.cx ?? 0, o.terrain ?? 1, src === terrainSrc, ...dets.map(e => e[5])].join(',');
      if (key !== tkey) { // 镜头动了才重画：底图，再按遮罩擦掉细地形盖住的那块、盖上细地形
        tg.setTransform(1, 0, 0, 1, 0, 0); tg.globalCompositeOperation = 'source-over'; tg.globalAlpha = 1;
        tg.clearRect(0, 0, W, H);
        blit(src, x0, y0, dw, dh, o.terrain ?? 1, tg);
        for (const [d, dx, dy, ddw, ddh, a] of dets) {
          tg.globalCompositeOperation = 'destination-out'; blit(d.mask, dx, dy, ddw, ddh, a, tg);
          tg.globalCompositeOperation = 'source-over'; blit(d.src, dx, dy, ddw, ddh, a, tg);
        }
        if (QL && T.peaks) mountains(tg, T, c);   // 青绿古舆图：山顶画“山”形小山头
        tg.globalAlpha = 1;
        tkey = key;
      }
      mg.globalAlpha = 1;
      mg.drawImage(tcache, 0, 0);
      // 镜头超出地形数据：视窗里露出没有地形的空白（羽化掉的边也算），登记给质检
      const fw = 0.6 * (opt.terrainFeather || 0) * (T.width / (terrain.naturalWidth || T.width)) * c.s;
      const vw = VIEW.x1 - VIEW.x0, vh = VIEW.y1 - VIEW.y0, gl = x0 + fw - VIEW.x0, gr = VIEW.x1 - (x0 + dw - fw), gt = y0 + fw - VIEW.y0, gb = VIEW.y1 - (y0 + dh - fw);
      const qa = (o.terrain ?? 1) * (o.qaA ?? 1);   // qaA：地图实际以多大透明度出现在画面上（被压暗、淡出时露边看不出来）
      if (qa >= 0.5) for (const [side, g, x, y, w, h] of [['左', gl, VIEW.x0, VIEW.y0, gl, vh], ['右', gr, VIEW.x1 - gr, VIEW.y0, gr, vh], ['上', gt, VIEW.x0, VIEW.y0, vw, gt], ['下', gb, VIEW.x0, VIEW.y1 - gb, vw, gb]])
        if (g > (side === '下' ? 80 : side === '上' ? 60 : 40)) shape('mapedge', x, y, Math.min(w, vw), Math.min(h, vh), 0, qa, { side, gap: Math.round(g) });   // 登记露空白的那一条（上下边本来就渐隐，留得宽些；质检会扣掉被卡片、图片盖住的部分）
    }
    if (M.lakes && M.lakes.length && (o.lakes ?? 1) > 0) {
      mg.save(); mg.globalAlpha = o.lakes ?? 1; mg.fillStyle = style.lake; mg.strokeStyle = style.river; mg.lineWidth = 1.2;
      for (const l of M.lakes) for (const rg of l.rings) { const p = ring(rg); mg.fill(p); mg.stroke(p); }
      mg.restore();
    }
    // 海岸线：底图的和细地形的各一套；细地形盖住视窗时用它自己的（更准），底图的那套跟着淡出
    const coastA = o.coast ?? 1;
    const strokeParts = (parts, a) => {
      if (a <= 0.003) return;
      mg.save(); mg.globalAlpha = a; mg.strokeStyle = style.coast; mg.lineWidth = 1.4; mg.lineJoin = 'round';
      for (const pt of parts) { const p = new Path2D(); pt.forEach(([X, Y], i) => { const [x, y] = toScr(X, Y, c); i ? p.lineTo(x, y) : p.moveTo(x, y); }); mg.stroke(p); }
      mg.restore();
    };
    if (M.coast && M.coast.length) strokeParts(M.coast.flatMap(l => l.parts), coastA * (1 - detailCover));
    for (const d of DETAIL) if (d.a > 0.003 && d.coast && d.coast.length) strokeParts(d.coast, coastA * d.a);
    const list = o.rivers || (o.river > 0 ? [{ name: 0, part: 0, a: o.river, prog: o.riverProg ?? 1 }] : []);
    // 隔江相对、镜头推近时（player.js 算好 straits：M 两地中点、v 顺流、n 横江、H 拉满时的半宽、d 两地相距、a 拉宽了几成，世界坐标）：
    // 视野里的河按同一个比例一起加宽（像把地图等比例放大），这条河在很长一段里慢慢挪到两地中间，两地各在一岸（随包的河道在几公里的尺度上不准，这是示意）
    const St = (o.straits || []).filter(S => S.a > 0.003).sort((p, q) => q.a - p.a)[0] || null;
    const w0 = 2.4 + 1.5 * c.s, mul = St ? lerp(1, Math.max(1, (2 * St.H * c.s) / w0), St.a) : 1;
    let moved = null;
    if (St) {
      const RL = river(St.name, St.part), [rx, ry] = RL.point(RL.arcOf(St.M[0], St.M[1])), dx = (St.M[0] - rx) * St.a, dy = (St.M[1] - ry) * St.a;
      moved = RL.pts.map(([X, Y]) => { const s = (X - St.M[0]) * St.v[0] + (Y - St.M[1]) * St.v[1], q = (X - St.M[0]) * St.n[0] + (Y - St.M[1]) * St.n[1], f = Math.exp(-((s / (3 * St.d)) ** 2) - ((q / (2 * St.d)) ** 2)); return [X + dx * f, Y + dy * f]; });
    }
    const along = (pts, off) => pts.map(([x, y], k) => { const [x0, y0] = pts[Math.max(0, k - 1)], [x1, y1] = pts[Math.min(pts.length - 1, k + 1)], l = Math.hypot(x1 - x0, y1 - y0) || 1; return [x - ((y1 - y0) / l) * off, y + ((x1 - x0) / l) * off]; });
    const pathOf = pts => { const q = new Path2D(); pts.forEach(([x, y], i) => (i ? q.lineTo(x, y) : q.moveTo(x, y))); return q; };
    for (const r of list) {
      if (!(r.a > 0)) continue;
      const L = river(r.name ?? 0, r.part ?? 0), isSt = St && (r.name ?? 0) === St.name && (r.part ?? 0) === St.part;
      const scr = isSt ? moved.map(([X, Y]) => toScr(X, Y, c)) : null, path = isSt ? pathOf(scr) : L.path(c, 0, L.total * (r.prog ?? 1)), w = ((r.w ?? 2.4) + 1.5 * c.s) * mul;
      mg.save(); mg.globalAlpha = r.a; mg.lineJoin = 'round'; mg.lineCap = 'round';
      const bank = sm(clamp((w - 16) / 24));   // 江面宽了：先描一道岸线
      if (bank > 0.01) { mg.save(); mg.globalAlpha = r.a * 0.45 * bank; mg.strokeStyle = style.coast; mg.lineWidth = w + 3; mg.stroke(path); mg.restore(); }
      if (style.riverGlow) { mg.shadowColor = style.river; mg.shadowBlur = style.riverGlow; }
      if (style.riverEdge) { mg.strokeStyle = style.riverEdge; mg.lineWidth = w + 2.6; mg.stroke(path); }   // 双线河：先描深边
      mg.strokeStyle = style.river; mg.lineWidth = w; mg.stroke(path);
      mg.shadowBlur = 0;
      mg.strokeStyle = style.flow; mg.lineWidth = 1.3; mg.setLineDash([14, 22]); mg.lineDashOffset = -t * 26; mg.stroke(path);
      if (bank > 0.01 && scr) for (const f of [-0.28, 0.28]) { mg.globalAlpha = r.a * bank; mg.lineDashOffset = -t * 26 + f * 40; mg.stroke(pathOf(along(scr, f * w))); }   // 宽江面上多两道水流纹
      mg.restore();
    }
    const hl = o.highlight;
    const hls = !hl ? [] : typeof hl[0] === 'number' ? [{ s0: hl[0], s1: hl[1], a: hl[2] }] : Array.isArray(hl) ? hl : [hl];
    for (const h of hls) {
      const L = river(h.name ?? 0, h.part ?? 0);
      mg.save(); mg.globalAlpha = h.a; mg.strokeStyle = h.color || COL.gold; mg.lineWidth = (h.w ?? 5) + c.s; mg.lineCap = 'round';
      mg.stroke(L.path(c, h.s0, h.s1)); mg.restore();
    }
    if (o.fade !== false) edgeFade();
    return canvas;
  }
  function edgeFade() {
    if (!EDGE) { // 遮罩：实心画布按四条渐变擦淡（和以前每帧擦一遍的结果一样）
      EDGE = makeCanvas(W, H);
      const eg = EDGE.getContext('2d');
      eg.fillStyle = '#000'; eg.fillRect(0, 0, W, H);
      eg.globalCompositeOperation = 'destination-out';
      const b0 = VIEW.y1 - 30, b1 = VIEW.y1 + 90, t1 = VIEW.y0 - 10;
      const fades = [[0, b0, 0, b1, 0, b0, W, H - b0], [0, 0, 0, t1, 0, 0, W, t1], [0, 0, VIEW.x0, 0, 0, 0, VIEW.x0, H], [W, 0, VIEW.x1, 0, VIEW.x1, 0, W - VIEW.x1, H]];
      fades.forEach(([ax, ay, bx, by, rx, ry, rw, rh], i) => {
        const g = eg.createLinearGradient(ax, ay, bx, by);
        if (i === 0) { g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,1)'); }
        else { g.addColorStop(0, 'rgba(0,0,0,1)'); g.addColorStop(1, 'rgba(0,0,0,0)'); }
        eg.fillStyle = g; eg.fillRect(rx, ry, rw, rh);
      });
    }
    mg.globalCompositeOperation = 'destination-in'; mg.globalAlpha = 1;
    mg.drawImage(EDGE, 0, 0);
    mg.globalCompositeOperation = 'source-over';
  }

  /* 地名：圆点 + 名字（+ 一行“今某地”）。kind 为 feature/gorge 的（山、峡、湖）只写字不画点。
     o：sub 今地名的显示程度、color、label [dx, dy, 对齐] 临时改标签位置、pri 避让时的优先级（默认 1，越大越不让）、
        key 这一幕的重点地名（被挡住时质检算问题）、label2 [dx, dy, 对齐, 权重] 同时在另一个方位按权重显示（换方位时淡入淡出用） */
  const FS_NAME = { size: 34, fam: FONT.serif, wt: 700 }, FS_FEATURE = { size: 30, fam: FONT.serif, wt: 700, ls: 10 }, FS_SUB = { size: 28 }, FS_TAG = { size: 28, fam: FONT.serif, wt: 700 };
  // 只写字、不画点的：山峡湖（feature、gorge）、河名（river）、地形区域的名字（area，如“云梦泽”）、战场标记旁的字（tag，如“曹军水寨”）；p.ink 是字色
  const FEATURE_KINDS = new Set(['gorge', 'feature', 'river', 'area', 'tag']);
  const fsOf = p => (p.kind === 'tag' ? FS_TAG : FEATURE_KINDS.has(p.kind) ? FS_FEATURE : FS_NAME);
  // 地名符号：不同的地方画法不同。地名表“类型”一列写了就照写的，没写按名字猜（带“关”的是关隘、带“寺”的是寺观……）；一般的城池画方框（古地图就这么画）
  const SYM = { 都城: 'capital', 国都: 'capital', 京城: 'capital', 都: 'capital', capital: 'capital', 城: 'city', 州: 'city', 州城: 'city', 郡: 'city', 府: 'city', city: 'city',
    县: 'town', 镇: 'town', 村: 'town', 驿: 'town', town: 'town', 关: 'pass', 关隘: 'pass', pass: 'pass', 营: 'fort', 寨: 'fort', 营寨: 'fort', 堡: 'fort', 城堡: 'fort', fort: 'fort',
    渡: 'port', 渡口: 'port', 津: 'port', 港: 'port', 港口: 'port', port: 'port', 寺: 'temple', 寺观: 'temple', 庙: 'temple', 观: 'temple', temple: 'temple',
    山: 'peak', 峰: 'peak', 山峰: 'peak', peak: 'peak', 战场: 'battle', battle: 'battle' };
  const CAPITALS = /^(长安|洛阳|东都|西京|咸阳|镐京|建康|金陵|汴京|汴梁|东京|开封|临安|大都|北京|邺城|许都)$/;
  function symOf(p) {
    if (p.sym) return p.sym;
    const k = SYM[p.kind] || (CAPITALS.test(p.name) ? 'capital' : /关$/.test(p.name) ? 'pass' : /(寺|观|庙|庵)$/.test(p.name) ? 'temple' : /(渡|津)$/.test(p.name) ? 'port'
      : /(营|寨|垒|坞|堡)$/.test(p.name) ? 'fort' : /(山|峰|岭)$/.test(p.name) ? 'peak' : /(镇|村|驿)$/.test(p.name) ? 'town' : 'city');
    return (p.sym = k);
  }
  function drawSym(sym, x, y, color, a) {
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = style.dot; ctx.strokeStyle = color; ctx.lineWidth = 3; ctx.lineJoin = 'miter';
    const sq = (h, fill) => { ctx.beginPath(); ctx.rect(x - h, y - h, 2 * h, 2 * h); if (fill) ctx.fill(); ctx.stroke(); };
    if (sym === 'capital') { ctx.lineWidth = 3.4; sq(12, true); ctx.fillStyle = RED_INK; ctx.fillRect(x - 5, y - 5, 10, 10); }   // 都城：大方框，中间一块朱红
    else if (sym === 'city') { sq(7.5, true); ctx.fillStyle = color; ctx.fillRect(x - 2, y - 2, 4, 4); } // 州城：方框（城池）
    else if (sym === 'pass') { ctx.beginPath(); ctx.moveTo(x - 10, y + 8); ctx.lineTo(x - 10, y - 6); ctx.lineTo(x + 10, y - 6); ctx.lineTo(x + 10, y + 8); ctx.stroke(); ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x - 13, y - 8); ctx.lineTo(x + 13, y - 8); ctx.stroke(); }   // 关隘：城门
    else if (sym === 'fort') { ctx.beginPath(); ctx.moveTo(x - 5, y + 9); ctx.lineTo(x - 5, y - 11); ctx.stroke(); ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(x - 5, y - 11); ctx.lineTo(x + 10, y - 6); ctx.lineTo(x - 5, y - 1); ctx.fill(); }   // 营寨：小旗
    else if (sym === 'port') { ctx.beginPath(); ctx.arc(x, y - 3, 5, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.lineWidth = 2.2; ctx.beginPath(); for (const yy of [y + 6, y + 11]) { ctx.moveTo(x - 10, yy); ctx.quadraticCurveTo(x - 5, yy - 4, x, yy); ctx.quadraticCurveTo(x + 5, yy + 4, x + 10, yy); } ctx.stroke(); }   // 渡口：水纹
    else if (sym === 'temple') { ctx.beginPath(); ctx.moveTo(x - 11, y - 2); ctx.lineTo(x, y - 11); ctx.lineTo(x + 11, y - 2); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.rect(x - 6, y - 2, 12, 10); ctx.fill(); ctx.stroke(); }   // 寺观：屋顶加门
    else if (sym === 'peak') { ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(x - 10, y + 7); ctx.lineTo(x, y - 10); ctx.lineTo(x + 10, y + 7); ctx.closePath(); ctx.fill(); }   // 山峰：三角
    else if (sym === 'battle') { ctx.lineWidth = 3.4; ctx.beginPath(); ctx.moveTo(x - 9, y - 9); ctx.lineTo(x + 9, y + 9); ctx.moveTo(x + 9, y - 9); ctx.lineTo(x - 9, y + 9); ctx.stroke(); ctx.lineWidth = 2.4; ctx.beginPath(); ctx.moveTo(x - 11, y + 4); ctx.lineTo(x - 4, y + 11); ctx.moveTo(x + 11, y + 4); ctx.lineTo(x + 4, y + 11); ctx.stroke(); }   // 战场：交叉的刀
    else { ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.fillStyle = color; ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill(); }   // 县镇：圆点
    ctx.restore();
  }
  const RIVER_INK = LIGHT_THEME ? '#2B5470' : '#9CCFEA';   // 河名的字色（比河道深一点，压在地图上看得清）
  const RED_INK = LIGHT_THEME ? '#A8322A' : '#E0533A';
  function markItem(id, c, a, o) {
    if (a <= 0.003) return null;
    const p = P[id];
    if (!p) throw new Error(`地名表里没有：${id}`);
    const [x, y] = toScr(p.X, p.Y, c), lf = labelFade(x, y);
    if (lf <= 0.01) return null;
    const [dx, dy, al] = o.label || (opt.labels || {})[id] || p.label || [0, -18, 'center'];
    const color = o.color || COL.ink, sub = o.sub || 0;
    const feature = FEATURE_KINDS.has(p.kind);
    let ext = null, gd = 1;
    if (opt.labelGuard !== false) { // 按标签实际宽度算渐隐
      const fs = fsOf(p);
      const lw = Math.max(advance(p.name, fs), sub > 0.003 && p.sub ? advance(p.sub, FS_SUB) : 0);
      const lx = al === 'center' ? x + dx - lw / 2 : al === 'right' ? x + dx - lw : x + dx;
      ext = [Math.min(lx, x - 8), Math.max(lx + lw, x + 8), y + dy - fs.size, y + dy + (sub > 0.003 && p.sub ? 40 : 10)];
      gd = guard(...ext);
      a *= gd;
      if (a <= 0.003) return null;
    }
    return { kind: 'mark', id, p, x, y, dx, dy, al, color, sub, feature, a: a * lf, pri: o.pri ?? 1, c, lf, gd, ext, key: !!o.key, ...(o.label2 && !feature ? { mix: o.label2 } : {}) };
  }
  function drawLabel(m, dx, dy, al, la) {
    const { p, x, y, color, sub, id } = m;
    if (la <= 0.003) return;
    if (m.feature) { txt(p.name, x + dx, y + dy, { ...fsOf(p), color: p.ink || (p.kind === 'river' ? RIVER_INK : COL.dim), align: al, a: la, halo: style.halo, role: 'map' }); return; }
    txt(p.name, x + dx, y + dy, { size: 34, fam: FONT.serif, wt: 700, color, align: al, a: la, halo: style.halo, role: 'map', group: 'map-' + id });
    if (sub > 0.003 && p.sub) txt(p.sub, x + dx, y + dy + 32, { size: 28, color: COL.dim, align: al, a: la * sub, halo: style.halo, role: 'map', group: 'map-' + id });
  }
  function drawMark(m, labelMul = 1, dotMul = 1, fly = 1) {   // fly：镜头飞得快时字先隐去（圆点留着）
    const { x, y, color } = m;
    if (!m.feature) drawSym(symOf(m.p), x, y, color, m.a * dotMul);
    drawLabel(m, m.dx, m.dy, m.al, m.a * labelMul * fly);
    if (m.alt) drawLabel(m, m.alt[0], m.alt[1], m.alt[2], m.a * m.alt[3] * fly);
  }
  function mark(id, c, a, o = {}) {
    const m = markItem(id, c, a, o);
    if (!m) return;
    if (declutter) { m.T = ctx.getTransform(); Q.push(m); }
    else { if (m.mix) m.alt = m.mix; drawMark(m, m.mix ? 1 - m.mix[3] : 1); }
  }
  // 上一帧的镜头（算东西挪了多少用）：c 就是 cam(t) 时取 cam(t − 1 帧)；别的镜头当作没动，原样返回 c
  function prevCam(t, c) {
    if (t === undefined || !c || !CAM.length) return c;
    const n = cam(t);
    return Math.abs(c.X - n.X) < 1e-6 && Math.abs(c.Y - n.Y) < 1e-6 && Math.abs(c.s - n.s) < 1e-9 ? cam(t - 1 / (TL.fps || 30)) : c;
  }
  const at = (id, c, dX = 0, dY = 0) => { const p = P[id]; if (!p) throw new Error(`地名表里没有：${id}`); return toScr(p.X + dX, p.Y + dY, c); };

  /* 将旗：战役里的将领画成一面竖旗（阵营色旗面、竖写名字、下沿燕尾、顶上一根横杆），几位将领在一处时并排插（B 站讲战役的地图片都这么画，比圆圈里一个字好认） */
  const BAN = { w: 44, ch: 30, pad: 11, tail: 12 }, BAN_INK = LIGHT_THEME ? '#F7F1E3' : '#F4EFE6', BAN_POLE = LIGHT_THEME ? '#4A3A2A' : '#C9A56A';
  const bannerHalf = name => [BAN.w / 2, ([...name].length * BAN.ch + 2 * BAN.pad + BAN.tail) / 2];   // 旗的半宽、半高（中心就是军队所在）
  function drawBanner(k) {
    const { banner, x, y, color, a } = k, [hw, hh] = bannerHalf(banner), x0 = x - hw, x1 = x + hw, y0 = y - hh, y1 = y + hh, yt = y1 - BAN.tail;
    ctx.save(); ctx.globalAlpha = a;
    ctx.shadowColor = 'rgba(0,0,0,0.28)'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 2;
    ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y0); ctx.lineTo(x1, y1); ctx.lineTo(x, yt); ctx.lineTo(x0, y1); ctx.closePath(); ctx.fill();   // 旗面，下沿燕尾
    ctx.shadowColor = 'transparent'; ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    ctx.globalAlpha = a * 0.5; ctx.strokeStyle = BAN_INK; ctx.lineWidth = 1.4; ctx.lineJoin = 'miter';
    ctx.beginPath(); ctx.moveTo(x0 + 5, y0 + 6); ctx.lineTo(x1 - 5, y0 + 6); ctx.lineTo(x1 - 5, y1 - 8); ctx.lineTo(x, yt - 6); ctx.lineTo(x0 + 5, y1 - 8); ctx.closePath(); ctx.stroke();   // 旗面里一圈细线
    ctx.globalAlpha = a; ctx.strokeStyle = BAN_POLE; ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.beginPath(); ctx.moveTo(x0 - 7, y0 - 1); ctx.lineTo(x1 + 7, y0 - 1); ctx.stroke();   // 横杆
    ctx.restore();
    [...banner].forEach((ch, i) => txt(ch, x, y0 + BAN.pad + (i + 1) * BAN.ch - 4, { size: 28, fam: FONT.serif, wt: 700, color: BAN_INK, align: 'center', a, role: 'mark', bg: color }));
  }
  /* 标记：圆圈里一个字（人物、军队），靠近视窗边缘渐隐；k.banner 有名字时画成将旗 */
  function drawToken(k) {
    const { ch, x, y, color, a, r, img } = k;
    if (k.banner) { drawBanner(k); return; }
    if (img && img.naturalWidth) { // 头像：圆形裁切（脸在 fx、fy 处），外面一圈人物颜色的环；照样登记给质检（查遮挡、一闪）
      const src = typeof toned === 'function' ? toned(img) : img, iw = img.naturalWidth, ih = img.naturalHeight, kk = Math.max((2 * r) / iw, (2 * r) / ih) * (k.zoom || 1.6);
      const sw = (2 * r) / kk, sh = (2 * r) / kk, sx = clamp((k.fx ?? 0.5) * iw - sw / 2, 0, iw - sw), sy = clamp((k.fy ?? 0.3) * ih - sh / 2, 0, ih - sh);
      ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = style.dot; ctx.beginPath(); ctx.arc(x, y, r + 3, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.clip(); ctx.imageSmoothingQuality = 'medium'; ctx.drawImage(src, sx, sy, sw, sh, x - r, y - r, 2 * r, 2 * r); ctx.restore();
      ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
      REG.texts.push({ s: ch, size: 30, color, a, role: 'mark', bg: style.dot, x: x - r, y: y - r, w: 2 * r, h: 2 * r, o: REG.n++ });
      return;
    }
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = style.dot; ctx.strokeStyle = color; ctx.lineWidth = 3.5;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.restore();
    txt(ch, x, y + 11, { size: 30, fam: FONT.serif, wt: 700, color, align: 'center', a, role: 'mark', bg: style.dot });
  }
  // o.pri：两个人物标记交叉时，优先级高的不淡出（默认 1，一样高时先画的留着）；
  // o.v：[dx, dy] 这一帧比上一帧挪了多少像素（自动避让据此放宽地名的淡出范围；march 和剧本播放器会自己算，手画走动的标记时最好给）
  function token(ch, x, y, color, a, r = 24, o = {}) {   // o.img：用头像代替字（fx、fy 脸的位置，zoom 放大）；o.banner：画成将旗（旗上写这几个字）
    const im = o.img && o.img.naturalWidth ? { img: o.img, fx: o.fx, fy: o.fy, zoom: o.zoom } : o.banner ? { banner: o.banner } : {};
    if (declutter) { if (a > 0.003) Q.push({ kind: 'token', ch, x, y, color, a0: a, aIn: a, r, pri: o.pri ?? 1, v: o.v, v2: o.v2, T: ctx.getTransform(), ...im }); return; }
    const [hw, hh] = im.banner ? bannerHalf(im.banner) : [r, r];
    a *= labelFade(x, y) * guard(x - hw, x + hw, y - hh, y + hh);
    if (a <= 0.003) return;
    drawToken({ ch, x, y, color, a, r, ...im });
  }

  /* 自动避让（opt.declutter，默认开）：mark、token 先记下来，这一帧收尾时统一画（也可以自己在合适的图层位置调用 MAP.flush()）。
     - 人物标记挨得太近时互相推开；
     - 地名标签离人物标记、优先级更高的地名、别的文字、卡片、图片不到 8px 时渐渐淡出（圆点留着），离开后再淡回来；
       两者在屏幕上相对移动时（人物标记走过、镜头推拉），淡出范围按相对速度放宽到约 10 帧走完，不会一两帧就没了；
       原来的位置几乎全被挡住、挡它的又是停着的东西时，标签在圆点的另一侧（上↔下、左↔右）淡入，那边也挡住才真的看不见；
       被走过的人物标记挡住时只淡出再淡回，不换边；
       别的地名的圆点只有被标签真压住时才让；
     - 地名和人物标记压在卡片、图片上时整个淡出。
     都按位置连续变化，不会闪。被挡住的重要地名会记进质检报告的提示里。 */
  const declutter = opt.declutter !== false, GAP = opt.declutterGap ?? 8, KF = opt.declutterFrames ?? 10, BMAX = opt.declutterMaxBand ?? 400, EMAX = 300;
  let Q = [];
  /* 最短淡入淡出（opt.minFade 秒，默认 0.15；写 0 关掉）：上面这些避让每帧按当时的画面现算，东西走得快、停下、起步、互相扫过时，
     透明度可能一两帧之内就跳完（看起来是一闪）。所以把避让的结果再按时间抹平：前后各 2·RF 帧，先取最小、再取平均——
     要让的提前开始淡、挡着的那一刻已经淡完，挡的东西走了再慢慢回来；短于 RF 帧的冒头直接抹掉；从显到隐至少 2·RF+1 帧。
     前后帧的避让结果在每帧画之前先“只算不画”（PRE_RENDER），算过的记在 RAW 里：逐帧出片时每帧只多算一帧。 */
  const FPS = TL.fps || 30, RF = declutter && opt.minFade !== 0 ? Math.max(1, Math.round(((opt.minFade ?? 0.15) * FPS) / 2)) : 0;
  const RAW = new Map(), rawKey = t => Math.round(t * FPS * 64);
  function smoothVis(t, key, dflt) { // 这一项在 t 前后的原始比例（没画它的帧当作 dflt）→ 先取最小（半径 RF）再取平均（半径 RF）
    const r = [];
    for (let j = -2 * RF; j <= 2 * RF; j++) { const m = RAW.get(rawKey(t + j / FPS)); r.push(m && m.has(key) ? m.get(key) : dflt); }
    let s = 0;
    for (let i = 0; i <= 2 * RF; i++) { let e = 1; for (let j = i; j <= i + 2 * RF; j++) e = Math.min(e, r[j]); s += e; }
    return s / (2 * RF + 1);
  }
  const sep = (A, B) => Math.max(A.x - (B.x + B.w), B.x - (A.x + A.w), A.y - (B.y + B.h), B.y - (A.y + A.h));
  // 1：压住或贴着；0：隔开 g0 以上。圆点的 g0、g1 是负的：标签压进圆点几像素才让
  const near = (A, B, g0 = GAP, g1 = 0) => 1 - sm(clamp((sep(A, B) - g1) / (g0 - g1)));
  const sepC = (A, c) => Math.hypot(Math.max(A.x - c.x, 0, c.x - (A.x + A.w)), Math.max(A.y - c.y, 0, c.y - (A.y + A.h))) - c.r;   // 方框到圆的距离
  const altOf = m => m.al === 'left' ? [-m.dx, m.dy, 'right'] : m.al === 'right' ? [-m.dx, m.dy, 'left'] : [m.dx, m.dy < 0 ? 40 : -18, 'center'];
  const force = a => clamp(a / 0.4);                               // 障碍物越清楚，让得越多
  const union = bs => { const x0 = Math.min(...bs.map(b => b.x)), y0 = Math.min(...bs.map(b => b.y)); return { x: x0, y: y0, w: Math.max(...bs.map(b => b.x + b.w)) - x0, h: Math.max(...bs.map(b => b.y + b.h)) - y0 }; };
  function markBoxes(m, dx = m.dx, dy = m.dy, al = m.al) {
    const { p, x, y } = m;
    const name = measure(p.name, x + dx, y + dy, { ...fsOf(p), align: al });
    const sub = m.sub > 0.003 && p.sub ? measure(p.sub, x + dx, y + dy + 32, { ...FS_SUB, align: al }) : null;
    return { label: sub ? union([name, sub]) : name, dot: m.feature ? null : { x: x - 8, y: y - 8, w: 16, h: 16 } };
  }
  function flush(t) {
    if (!Q.length) return;
    const items = Q; Q = [];
    // 每样东西这一帧在屏幕上挪了多少像素：地名按镜头算（用的是 cam(t) 时），人物标记由画它的函数给（token 的 o.v），文字、卡片当作不动
    const toks = items.filter(k => k.kind === 'token'), marks = items.filter(k => k.kind === 'mark');
    // 走得快的：边缘渐隐带放宽（约 KF 帧走完）；地名每帧挪 24px 以上时字渐渐隐去，60px 以上（镜头在飞）时只留圆点，慢下来再淡回
    for (const m of marks) {
      const cp = prevCam(t, m.c), [px, py] = cp === m.c ? [m.x, m.y] : toScr(m.p.X, m.p.Y, cp);
      m.vx = m.x - px; m.vy = m.y - py;
      const sp = Math.hypot(m.vx, m.vy), e = Math.min(EMAX, KF * sp);
      if (e > 0.5) m.a *= (labelFade(m.x, m.y, e) / m.lf) * (m.ext && m.gd > 0 ? guard(...m.ext, e) / m.gd : 1);
      m.fly = 1 - sm(clamp((sp - 24) / 36));
    }
    for (const k of toks) { [k.vx, k.vy] = k.v || [0, 0]; [k.wx, k.wy] = k.v2 || [k.vx, k.vy]; [k.hw, k.hh] = k.banner ? bannerHalf(k.banner) : [k.r, k.r]; }   // w：半秒平均速度
    // 人物标记互相推开：沿“两者连线 + 一个固定的斜向偏置”推到刚好不挨着。叠在同一点上的（同一个地名）左右分开；
    // 一个从另一个身上经过、或者走到另一个所在的地方时，位置连续变化，不会一帧之内跳开。偶尔还挨着的，后画的那个淡一点。
    const BIAS = [0.95 * 0.45, 0.95 * 0.89];   // 单位长度 × 0.95，方向偏右下（不和水平、竖直的路线重合）
    for (let it = 0; it < 2; it++) for (let i = 0; i < toks.length; i++) for (let j = i + 1; j < toks.length; j++) {
      const A = toks[i], B = toks[j], need = A.r + B.r + 8;
      if (A.banner || B.banner) { // 将旗又高又窄：上下错开没用，左右并排推开。上下叠得越多推得越开（不会一帧之内跳开）；走着的旗让，停着的旗基本不动
        const dx = B.x - A.x, nx = A.hw + B.hw + 8, oy = A.hh + B.hh + 4 - Math.abs(B.y - A.y);
        if (oy <= 0 || Math.abs(dx) >= nx) continue;
        const va = Math.hypot(A.wx, A.wy), vb = Math.hypot(B.wx, B.wy), rv = Math.hypot(A.wx - B.wx, A.wy - B.wy);
        const still2 = 1 - sm(clamp((rv - 0.5) / 1.5));   // 一起走（半秒里相对速度小）的并排推开；擦身而过（相对速度每帧 2 像素以上）不推，推开会左右对调，只让快的那面淡一下
        const dir = dx >= 0 ? 1 : -1, k = (nx - Math.abs(dx)) * sm(clamp(oy / 24)) * still2;
        const sa = sm(clamp(A.a0)) * sm(clamp(B.a0)), ka = ((va + 0.25) / (va + vb + 0.5)) * sa;
        A.x -= dir * k * ka; B.x += dir * k * (sa - ka);
        continue;
      }
      const vx = B.x - A.x, vy = B.y - A.y, d2 = vx * vx + vy * vy;
      if (d2 >= need * need) continue;
      let ux = vx + BIAS[0] * need, uy = vy + BIAS[1] * need;
      const ul = Math.hypot(ux, uy) || 1; ux /= ul; uy /= ul;
      const vu = vx * ux + vy * uy, k = -vu + Math.sqrt(Math.max(0, vu * vu - d2 + need * need));   // 沿 u 推多远才分开
      const wa = sm(clamp(A.a0)), wb = sm(clamp(B.a0));   // 推开的力度随透明度平滑增加：一个标记淡入时，另一个慢慢让开，旁边的地名也就慢慢淡
      A.x -= ux * (k / 2) * wb; A.y -= uy * (k / 2) * wb; B.x += ux * (k / 2) * wa; B.y += uy * (k / 2) * wa;
    }
    for (let i = 0; i < toks.length; i++) for (let j = i + 1; j < toks.length; j++) {
      const A = toks[i], B = toks[j], ban = A.banner || B.banner, need = ban ? A.hw + B.hw + 8 : A.r + B.r + 8;
      // 将旗：两个方框叠进去多深（横竖取浅的那个），叠得越深越淡，连续变化
      const depth = ban ? Math.min(need - Math.abs(B.x - A.x), A.hh + B.hh + 4 - Math.abs(B.y - A.y)) : 0, d = ban ? need - depth : Math.hypot(B.x - A.x, B.y - A.y);
      if (d < need - 0.5) {
        const L = B.pri > A.pri ? A : B, O = L === A ? B : A, f = 1 - (1 - sm(clamp((d - 0.5 * need) / (0.45 * need)))) * clamp(O.a0 / 0.4);   // 对方刚淡入、还看不清时只让一点（不会一帧之内整个淡掉）
        if (ban && A.pri === B.pri) { // 将旗叠在一起：走得快的那面让（停着的不动），按速度连续分摊，不会忽然换成另一面淡
          const va = Math.hypot(A.wx, A.wy), vb = Math.hypot(B.wx, B.wy), q = 1 - sm(clamp((d - 0.5 * need) / (0.45 * need))), ka = sm(clamp((va - vb - 1.5) / 3 + 0.5));   // 一样快时后画的那面（B）让；前面那面（A）要快 3 像素/帧以上才全让。按速度连续变化，不会忽然换成另一面淡
          const fa = 1 - q * clamp(B.a0 / 0.4) * ka, fb = 1 - q * clamp(A.a0 / 0.4) * (1 - ka);
          A.a0 *= fa; B.a0 *= fb;
          for (const [X, Y, g] of [[A, B, fa], [B, A, fb]]) if (g < (X.tokF ?? 1)) { X.tokF = g; X.tokBy = `将旗「${Y.banner || Y.ch}」`; }
          continue;
        }
        L.a0 *= f;
        if (f < (L.tokF ?? 1)) { L.tokF = f; L.tokBy = `人物「${(L === A ? B : A).ch}」`; }   // 记下是谁让它淡的（质检报“人物标记被挡”用）
      }
    }
    const areas = REG.shapes.filter(s => (s.id === 'panel' || s.id === 'image') && !s.noAvoid).map(s => ({ box: s, a: s.a ?? 1, s: s.s || (s.id === 'panel' ? '卡片' : '图片') }));
    const texts = REG.texts.filter(x => x.role !== 'decor' && x.role !== 'subline' && x.w > 0).map(x => ({ box: x, a: x.a, s: `「${x.s}」` }));
    // 返回 [保留比例, 挡得最厉害的那个, 挡它的东西里“没在动”的比例]；me 是被挡的那个（带 vx、vy），淡出范围按相对速度放宽
    const fade = (box, list, me) => {
      let mul = 1, worst = null, wv = 0, still = 1;
      for (const o of list) {
        const r = me ? Math.hypot(me.vx - (o.vx || 0), me.vy - (o.vy || 0)) : 0, band = Math.min(BMAX, Math.max(GAP, KF * r));
        const v = force(o.a) * (o.circle ? 1 - sm(clamp(sepC(box, o.circle) / band)) : o.dot ? near(box, o.box, 2, -4) : near(box, o.box, band));
        if (v > 0) { mul *= 1 - v; still *= 1 - v * sm(clamp((r - 0.5) / 2)); if (v > wv) { wv = v; worst = o.s; } }
      }
      return [mul, worst, still];
    };
    const bigTexts = texts.filter(o => o.box.role !== 'map' && o.box.role !== 'mark');   // 片名、字幕、卡片、片尾这类字：人物标记也要让开
    for (const k of toks) {
      const e = Math.min(EMAX, KF * Math.hypot(k.vx, k.vy)), edge = labelFade(k.x, k.y, e) * guard(k.x - k.hw, k.x + k.hw, k.y - k.hh, k.y + k.hh, e);
      k.a = k.a0 * edge;
      k.box = { x: k.x - k.hw, y: k.y - k.hh, w: 2 * k.hw, h: 2 * k.hh };
      const [ma, wa] = fade(k.box, areas, k), [mt, wt] = fade(k.box, bigTexts, k);
      k.a *= ma * mt;
      // 本该看得见的人物标记被淡掉了：记下来，质检报“人物标记被挡”和挡它的是谁（停着的才算问题；走动的一会儿就过去）
      const keep = k.aIn > 0.003 ? k.a / k.aIn : 1;
      if (k.aIn >= 0.5 && keep < 0.8) {
        const why = [[edge, '画面边缘'], [ma, wa], [mt, wt], [k.tokF ?? 1, k.tokBy]].filter(([f, s]) => s && f < 0.999).sort((p, q) => p[0] - q[0]);
        REG.toks.push({ s: k.ch, mul: +keep.toFixed(3), by: why[0]?.[1] || '', ...(Math.hypot(k.vx, k.vy) > 1 ? { mv: 1 } : {}) });
      }
    }
    const tokObs = toks.map(k => ({ box: k.box, ...(k.banner ? {} : { circle: { x: k.x, y: k.y, r: k.r + 2 } }), a: k.a, s: k.banner ? `将旗「${k.banner}」` : `人物「${k.ch}」`, vx: k.vx, vy: k.vy }));
    const placed = [];
    const order = marks.map((m, i) => [m, i]).sort((p, q) => q[0].pri - p[0].pri || p[1] - q[1]).map(([m]) => m);
    for (const m of order) {
      const b = markBoxes(m), obs = [...areas, ...texts, ...tokObs, ...placed], mv = { vx: m.vx, vy: m.vy };
      const [dotMul] = b.dot ? fade(b.dot, areas, m) : [1];
      const [mul, by, still] = fade(b.label, obs, m);
      m.labelMul = mul; m.dotMul = dotMul; m.alt = null;
      let shown = mul;
      if (m.mix) { // 正在换方位：两处按权重各显示一部分，各自避让
        const [dx2, dy2, al2, w2] = m.mix, b2 = markBoxes(m, dx2, dy2, al2).label;
        const [mul2] = fade(b2, [...obs, { box: b.dot, a: m.a, s: '', dot: 1, ...mv }], m);
        m.labelMul = mul * (1 - w2); m.alt = [dx2, dy2, al2, mul2 * w2]; shown = m.labelMul + m.alt[3]; m.rawX = mul2;
        placed.push({ box: b2, a: m.a * m.alt[3], s: `地名「${m.p.name}」`, ...mv });
      }
      // 原位置几乎全被挡住、挡它的又是停着的东西：换到另一侧淡入（避免两处同时半显）；挡它的在走动时 still 趋于 0，只淡出不换边
      else if (mul < 0.15 && still > 0.003 && !m.feature && opt.labelAlt !== false) {
        const [adx, ady, aal] = altOf(m), ab = markBoxes(m, adx, ady, aal).label;
        const g = opt.labelGuard === false ? 1 : guard(ab.x, ab.x + ab.w, ab.y, ab.y + ab.h);
        const w = (1 - sm(mul / 0.15)) * still * fade(ab, [...obs, { box: b.dot, a: m.a, s: '', dot: 1, ...mv }], m)[0] * g;
        if (w > 0.003) { m.alt = [adx, ady, aal, w]; shown += w; placed.push({ box: ab, a: m.a * w, s: `地名「${m.p.name}」`, ...mv }); }
      }
      m.rawL = mul; m.rawD = dotMul; m.rawA = !m.mix && m.alt ? m.alt[3] : 0;   // 避让的原始比例（最短淡入淡出按前后帧抹平用）
      if (m.a >= 0.5 && shown < 0.8) REG.yields.push({ s: m.p.name, by: by || '', mul: +shown.toFixed(3), ...(m.key ? { key: 1 } : {}), ...(still < 0.5 ? { mv: 1 } : {}) });
      if (b.dot) placed.push({ box: b.dot, a: m.a * dotMul, s: `「${m.p.name}」的圆点`, dot: 1, ...mv });
      placed.push({ box: b.label, a: m.a * m.labelMul, s: `地名「${m.p.name}」`, ...mv });
    }
    if (RF) { // 最短淡入淡出：记下这一帧避让的原始结果；真正出图的这一帧（算过前后帧的）再按前后帧抹平
      const raw = new Map(), seen = new Map(), keyOf = (o, b) => { const n = seen.get(b) || 0; seen.set(b, n + 1); return (o.key2 = `${b}#${n}`); };
      for (const k of toks) raw.set(keyOf(k, `T${k.banner || ''}|${k.ch}|${k.color}`), k.aIn > 0.003 ? clamp(k.a / k.aIn) : 1);   // 人物标记：避让后 / 避让前
      for (const m of marks) { const id = keyOf(m, m.p.id); raw.set('L' + id, m.rawL); raw.set('D' + id, m.rawD); raw.set('A' + id, m.rawA); if (m.mix) raw.set('X' + id, m.rawX); }
      RAW.set(rawKey(t), raw);
      if (DRY) return;
      if (SMOOTH_T === rawKey(t)) {
        for (const k of toks) k.a = k.aIn * smoothVis(t, k.key2, 1);
        for (const m of marks) {
          const id = m.key2, L = smoothVis(t, 'L' + id, 1);
          m.dotMul = smoothVis(t, 'D' + id, 1);
          if (m.mix) { const [dx2, dy2, al2, w2] = m.mix; m.labelMul = L * (1 - w2); m.alt = [dx2, dy2, al2, smoothVis(t, 'X' + id, 1) * w2]; }
          else { m.labelMul = L; const w = smoothVis(t, 'A' + id, 0); m.alt = w > 0.003 ? [...(m.alt ? m.alt.slice(0, 3) : altOf(m)), w] : null; }
        }
      }
    }
    const draw = (k, f) => { ctx.save(); ctx.setTransform(k.T); f(); ctx.restore(); };
    for (const m of marks) if (m.a * Math.max(m.labelMul, m.dotMul, m.alt ? m.alt[3] : 0) > 0.003) draw(m, () => drawMark(m, m.labelMul, m.dotMul, m.fly));
    for (const k of toks) if (k.a > 0.003) draw(k, () => drawToken(k));
  }
  if (declutter) { FRAME_BEGIN.push(() => { Q = []; }); FRAME_END.push(t => flush(t)); }
  if (RF) PRE_RENDER.push((t, render) => { // 前后 2·RF 帧还没算过的，先“只算不画”一遍（画出来的会被这一帧整个盖掉）
    for (let j = -2 * RF; j <= 2 * RF; j++) {
      const tj = t + j / FPS;
      if (!j || tj < 0 || tj > TL.duration || RAW.has(rawKey(tj))) continue;
      dryRender(render, tj);
      if (!RAW.has(rawKey(tj))) RAW.set(rawKey(tj), new Map());   // 这一刻没有要避让的东西
    }
    while (RAW.size > 3000) RAW.delete(RAW.keys().next().value);
    SMOOTH_T = rawKey(t);
  });

  /* 行军：一支队伍按时刻走过一串地名，线头上是人物标记，走完停在终点旁边。
     m = { ch, color, path: [[出发时刻, 地名], [到达时刻, 地名], …], until（到这一刻淡出，默认最后到达后 3 秒），
           ch2 第二个人物、dashed 虚线（撤退、佯动）、comet 彗星头大小（默认 90，0 不要）、arrow（实线默认带箭头）、w 线宽、glow、
           a 整体透明度、park 走完停在哪（'auto' 停在终点标签的另一侧，[dx, dy] 自定，false 停在点上）、keep 淡出后留下的足迹透明度（默认 0）、
           token: false 不画人物标记、r 标记半径 }
     返回线头的屏幕坐标。行军线经过的是 places.json 里的地名，路线是示意，片尾要写明。 */
  function march(t, c, m) {
    const path = m.path, n = path.length - 1;
    if (!(n >= 1)) throw new Error(`MAP.march「${m.ch}」的 path 至少要有出发和到达两个点`);
    const t0 = path[0][0], tEnd = path[n][0], until = m.until ?? tEnd + 3;
    const fin = sm(ramp(t, t0 - 0.3, t0)), out = sm(ramp(t, until - 0.6, until));
    const base = m.a ?? 1, lineA = base * fin * (1 - (1 - (m.keep || 0)) * out), tokA = base * fin * (1 - out);
    if (lineA <= 0.003 && tokA <= 0.003) return null;
    const color = m.color || COL.gold, w = m.w ?? 4.5;
    const ease = (u, k) => n === 1 ? sm(u) : k === 0 ? u * u * (2 - u) : k === n - 1 ? 1 - (1 - u) * (1 - u) * (1 + u) : u;
    // 每一段路在屏幕上的折线：m.via[k] 有（沿河走的水军）就顺着河道，没有就是两地之间的直线
    const legsOf = cc => { const q = path.map(([, id]) => at(id, cc)); return path.slice(1).map((_, k) => (m.via && m.via[k] ? m.via[k].map(([X, Y]) => toScr(X, Y, cc)) : [q[k], q[k + 1]])); };
    const legs = legsOf(c), lens = legs.map(L => { const a = [0]; for (let i = 1; i < L.length; i++) a.push(a[i - 1] + Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1])); return a; });
    const headOf = (Ls, Ln, tt, draw) => { // tt 时刻线头在哪、走了多远（屏幕像素）（draw：顺手把走过的路 lineTo 出来）
      let h = [Ls[0][0][0], Ls[0][0][1], 0], mv = false, gone = 0;
      for (let k = 0; k < n; k++) {
        const ta = path[k][0], tb = path[k + 1][0];
        if (tt <= ta) break;
        const L = Ls[k], A2 = Ln[k], d = ease(ramp(tt, ta, tb), k) * A2[A2.length - 1];
        gone += d;
        let i = 1;
        while (i < L.length - 1 && A2[i] < d) { if (draw) ctx.lineTo(L[i][0], L[i][1]); i++; }
        const u = clamp((d - A2[i - 1]) / Math.max(1e-9, A2[i] - A2[i - 1]));
        h = [lerp(L[i - 1][0], L[i][0], u), lerp(L[i - 1][1], L[i][1], u), Math.atan2(L[i][1] - L[i - 1][1], L[i][0] - L[i - 1][0])];
        if (draw) ctx.lineTo(h[0], h[1]);
        if (tt < tb) { mv = true; break; }
      }
      return [h, mv, gone];
    };
    ctx.save(); ctx.globalAlpha = lineA; ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (m.dashed) ctx.setLineDash(m.dashed === true ? [12, 9] : m.dashed);
    if (m.glow) { ctx.shadowColor = color; ctx.shadowBlur = m.glow; }
    ctx.beginPath(); ctx.moveTo(legs[0][0][0], legs[0][0][1]);
    const [[hx, hy, ang], moving, gone] = headOf(legs, lens, t, true);
    if (t > t0 && lineA > 0.003) ctx.stroke();
    ctx.restore();
    if (moving && (m.comet ?? 90) > 0) glow(hx, hy, m.comet ?? 90, lineA * 0.9);
    if (moving && !m.dashed && m.arrow !== false && t > t0 + 0.15) arrow(hx - Math.cos(ang) * 10, hy - Math.sin(ang) * 10, hx, hy, color, lineA, w, 18);
    if (m.token !== false && tokA > 0.003) {
      const r = m.r ?? 24;
      let [px, py] = [0, 0];
      if (m.park !== false) {
        if (Array.isArray(m.park)) [px, py] = m.park;
        else { // 停在终点标签的另一侧
          const id = path[n][1], [ldx, ldy, al] = (opt.labels || {})[id] || P[id].label || [0, -18, 'center'], [bw, bh] = m.banner ? bannerHalf(m.banner) : [r, r];
          if (al !== 'center' && Math.abs(ldx) >= Math.abs(ldy)) px = al === 'left' ? -(bw + 16) : bw + 16; else py = ldy <= 0 ? bh + 16 : -(bh + 16);
        }
      }
      // opt.parkLead（秒）：到达前多久就往停靠位置偏，不在圆点上停一下再挪开（剧本播放器用 0.5；默认 0，老片子不变）
      const lead = opt.parkLead || 0, pEnd = (u => sm(ramp(u, tEnd - lead, tEnd + (lead ? 0.1 : 0.6))));
      // m.park0：出发前站在出发地旁边的哪儿（[dx, dy]），线头走出这段距离的 1.6 倍时并到路线上（按走了多远并，不按时间：不会先往回退）；不写就从地名圆点上出发
      const [p0x, p0y] = m.park0 || [0, 0], D0 = 1.6 * Math.hypot(p0x, p0y) || 1, pStart = g => 1 - sm(clamp(g / D0));
      const b = pEnd(t), b0 = pStart(gone), tx = hx + px * b + p0x * b0, ty = hy + py * b + p0y * b0;
      // 上一帧标记在哪（同样的算法、上一帧的镜头），给自动避让算速度
      const tp = t - 1 / (TL.fps || 30), cp = prevCam(t, c), pl = cp === c ? legs : legsOf(cp);
      const pn = cp === c ? lens : pl.map(L => { const a = [0]; for (let i = 1; i < L.length; i++) a.push(a[i - 1] + Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1])); return a; });
      const [[qx, qy], , goneP] = headOf(pl, pn, tp, false);
      const bp = pEnd(tp), bp0 = pStart(goneP), v = [tx - (qx + px * bp + p0x * bp0), ty - (qy + py * bp + p0y * bp0)];
      // 半秒前在哪：将旗之间“一起走”还是“擦身而过”看这半秒的平均速度（逐帧速度在减速、拐弯时变得快，拿它判断会让推开的力度一帧一跳）
      const th = t - 0.5, ch = cam(th), lh = legsOf(ch), nh = lh.map(L => { const a = [0]; for (let i = 1; i < L.length; i++) a.push(a[i - 1] + Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1])); return a; });
      const [[hx2, hy2], , goneH] = headOf(lh, nh, th, false), b2 = pEnd(th), b20 = pStart(goneH), F = 0.5 * (TL.fps || 30);
      const v2 = [(tx - (hx2 + px * b2 + p0x * b20)) / F, (ty - (hy2 + py * b2 + p0y * b20)) / F];
      token(m.ch, tx, ty, color, tokA, m.img ? Math.max(r, 32) : r, { v, v2, img: m.img, fx: m.fx, fy: m.fy, banner: m.banner });   // 主将有头像就画头像，写了名字画将旗
      if (m.banner2) token(m.banner2, tx + (m.dir2 || 1) * ((m.banner ? BAN.w / 2 : r) + 8 + BAN.w / 2), ty, color, tokA * 0.95, r, { v, v2, banner: m.banner2 });   // 副将的旗并排插在旁边（dir2：-1 插在左边）
      else if (m.ch2) token(m.ch2, tx + r * 1.9, ty, color, tokA * 0.95, r * 0.88, { v, img: m.img2 });
    }
    return [hx, hy];
  }

  /* 路线 */
  // 沿河的一段路线，末端带箭头；off 是离河道的偏移（世界像素，负数在北岸一侧）
  function riverRoute(c, s0, s1, a, o = {}) {
    if (s1 - s0 < 1 || a <= 0.003) return;
    const L = river(o.name ?? 0, o.part ?? 0), off = o.off ?? -11, color = o.color || COL.gold;
    const path = L.path(c, s0, s1, off);
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = o.w ?? 4.5; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (o.dashed) ctx.setLineDash([12, 9]);
    ctx.stroke(path); ctx.restore();
    if (o.arrow === false) return;
    const [x1, y1, ang] = L.point(s1), [xa, ya, angA] = L.point(s1 - 3);
    const [ex, ey] = toScr(x1 - Math.sin(ang) * off, y1 + Math.cos(ang) * off, c), [bx, by] = toScr(xa - Math.sin(angA) * off, ya + Math.cos(angA) * off, c);
    arrow(bx, by, ex, ey, color, a, o.w ?? 4.5, 18);
  }
  // 经过一串地名的路线（行军、航线）；prog 0→1 画到哪，末端可加发光的“彗星头”
  function route(c, ids, prog, a, o = {}) {
    if (a <= 0.003 || prog <= 0) return;
    const pts = ids.map(id => { const p = P[id]; if (!p) throw new Error(`地名表里没有：${id}`); return [p.X, p.Y]; });
    const dense = o.smooth === false ? pts : catmull(pts, 16);
    const len = [0];
    for (let i = 1; i < dense.length; i++) len.push(len[i - 1] + Math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]));
    const goal = len[len.length - 1] * clamp(prog);
    const color = o.color || COL.gold;
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = o.w ?? 4.5; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (o.dashed) ctx.setLineDash(o.dashed === true ? [12, 9] : o.dashed);
    if (o.glow) { ctx.shadowColor = color; ctx.shadowBlur = o.glow; }
    ctx.beginPath();
    let head = toScr(...dense[0], c), prev = head;
    ctx.moveTo(...head);
    for (let i = 1; i < dense.length; i++) {
      if (len[i] >= goal) {
        const u = (goal - len[i - 1]) / Math.max(1e-9, len[i] - len[i - 1]);
        head = toScr(lerp(dense[i - 1][0], dense[i][0], u), lerp(dense[i - 1][1], dense[i][1], u), c);
        prev = toScr(...dense[i - 1], c);
        ctx.lineTo(...head);
        break;
      }
      prev = head; head = toScr(...dense[i], c); ctx.lineTo(...head);
    }
    ctx.stroke(); ctx.restore();
    if (o.comet) glow(head[0], head[1], o.comet === true ? 90 : o.comet, a * 0.9, o.sprite || SPR_SOFT);
    if (o.arrow && Math.hypot(head[0] - prev[0], head[1] - prev[1]) > 0.5) {
      const ang = Math.atan2(head[1] - prev[1], head[0] - prev[0]);
      arrow(head[0] - Math.cos(ang) * 10, head[1] - Math.sin(ang) * 10, head[0], head[1], color, a, o.w ?? 4.5, 18);
    }
    return head;
  }
  function catmull(pts, k) { // 穿过各点的平滑曲线
    if (pts.length < 3) return pts;
    const out = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
      for (let j = 0; j < k; j++) {
        const u = j / k, u2 = u * u, u3 = u2 * u;
        out.push([0, 1].map(d => 0.5 * (2 * p1[d] + (-p0[d] + p2[d]) * u + (2 * p0[d] - 5 * p1[d] + 4 * p2[d] - p3[d]) * u2 + (-p0[d] + 3 * p1[d] - 3 * p2[d] + p3[d]) * u3)));
      }
    }
    out.push(pts[pts.length - 1]);
    return out;
  }

  /* 人物行程：stages = [{ ids: [地名…], t0, t1, dashed }]，按时间一段段画出来；走完的段淡成足迹留在图上。
     o：color、w 线宽、trail 足迹透明度（默认 0.42）、hold 刚走完的一段保持高亮几秒（默认 2.5）、final 收尾时把所有段提亮（0–1）、comet 彗星头大小 */
  function journey(t, c, stages, a, o = {}) {
    const color = o.color || COL.gold, trail = o.trail ?? 0.42, hold = o.hold ?? 2.5;
    stages.forEach(st => {
      if (t < st.t0) return;
      const prog = eo(ramp(t, st.t0, st.t1));
      const live = 1 - sm(ramp(t, st.t1 + hold, st.t1 + hold + 2));
      const sa = a * Math.max(trail + (1 - trail) * live, o.final || 0);
      route(c, st.ids, prog, sa, { color, w: o.w ?? 3.8, dashed: st.dashed, comet: t < st.t1 + 0.4 ? (o.comet ?? 70) : 0, arrow: live > 0.5 && !st.dashed });
    });
  }
  const journeyLegs = stages => stages.flatMap(st => st.ids.slice(1).map((id, i) => [st.ids[i], id]));
  const journeyKm = stages => journeyLegs(stages).reduce((s, [p, q]) => s + km(p, q), 0);

  // 数据来源（交给 exposeFilm 的 sources；写进交付说明，画面上不显示）
  const credits = M.credits || [
    ...((M.sources || []).some(s => /Natural Earth/.test(s)) ? ['Natural Earth'] : []),
    ...((M.sources || []).some(s => /Terrain Tiles/.test(s)) ? ['Terrain Tiles'] : []),
  ];
  return { P, VIEW, style, canvas, layer, cam, prevCam, frame, inside, shots, toScr, at, river, nearRiver, riverPath, bannerHalf, mark, token, flush, march, riverRoute, route, labelFade, credits, km, journey, journeyLegs, journeyKm,
    setCam: keys => { CAM = keys.map(norm); } };
}
