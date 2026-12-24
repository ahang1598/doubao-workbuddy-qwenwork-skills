// 剧本播放器：读 story.data.js 里的 STORY（tools/story.mjs 把 story.json 编译成它），按固定版式逐帧作画。
// 片子作者不改这个文件：要的画面写进 story.json；版式表达不了的画面写在片子目录的 custom.js 里（见 references/story-format.md）。
// 画面只由时间 t 决定；地名、人物标记交给 map.js 的自动避让；卡片放在镜头留出的一侧。
'use strict';
(() => {
  const ST = window.STORY;
  if (!ST) throw new Error('没有 STORY：先运行 make.mjs <片子目录> check 生成 story.data.js');
  const SC = ST.scenes, XF = 0.35;                               // XF：相邻两幕交叉淡化的半宽（秒）
  const POSTER = ST.format === 'poster';                         // 形势图：一幕地图，取最后一刻出一张 PNG
  const sceneA = (s, t) => env(t, s.t0 - XF, s.t1 + XF, 2 * XF, 2 * XF);
  const mergeIv = (iv, gap) => {
    const out = [];
    for (const r of [...iv].sort((p, q) => p[0] - q[0])) { const l = out[out.length - 1]; if (l && r[0] <= l[1] + gap) l[1] = Math.max(l[1], r[1]); else out.push([...r]); }
    return out;
  };
  const ivA = (iv, t) => iv.reduce((m, [a, b]) => Math.max(m, env(t, a - XF, b + XF, 2 * XF, 2 * XF)), 0);
  const MAP_SC = SC.filter(s => s.bg === 'map');
  const MAP_IV = mergeIv(MAP_SC.map(s => [s.t0, s.t1]), 0.01);
  const mapA = t => ivA(MAP_IV, t);
  const DIM = t => SC.reduce((m, s) => (s.dim ? Math.max(m, sceneA(s, t) * s.dim) : m), 0);   // 引文、对照这类幕把背景压暗
  const IMG = {};
  for (const [id, im] of Object.entries(ST.images || {})) IMG[id] = loadImage(im.file, { ai: im.ai });
  const HALO_DARK = 'rgba(6,10,24,0.85)', HALO_LIGHT = 'rgba(236,227,205,0.92)', HALO = LIGHT_THEME ? HALO_LIGHT : HALO_DARK;
  const RED = LIGHT_THEME ? '#9C2A22' : '#E0533A';

  /* ───────── 地图与镜头 ───────── */
  const MAP = window.MAPDATA && MAP_SC.length ? makeMap(window.MAPDATA, { labels: ST.labels || {}, terrainFeather: ST.terrainFeather ?? 140, maxScale: ST.maxScale ?? 30, parkLead: 0.5,
    view: { x0: LAYOUT.safe.x0 + 30, x1: LAYOUT.safe.x1 - 30, y0: LAYOUT.safe.y0 + 40, y1: LAYOUT.subY - 90 } }) : null;
  if (MAP_SC.length && !MAP) throw new Error('剧本里有地图幕，但没有 mapdata.js：先运行 make.mjs <片子目录> map');
  const ZW = window.MAPDATA ? 256 * 2 ** window.MAPDATA.z : 1;
  const pxPerKm = lat => ZW / (40075 * Math.cos((lat * Math.PI) / 180));
  const CARD_W = { quote: c => Math.max(c.cols.length * 70 + 90, [...(c.src || '')].length * 28 + 60), portrait: () => 470, picture: () => 470, info: c => Math.max(...[c.title || '', ...(c.lines || [])].map(s => [...s].length)) * 32 + 90 };
  function reserveOf(s) {
    const r = { top: s.year ? 110 : 20 };
    if (ST.kind === 'battle' && Object.keys(ST.sides || {}).length > 1) r.top = Math.max(r.top, 60);
    if (s.card) r[s.card.side] = CARD_W[s.card.type](s.card) + 90;
    if (s.stat) r[s.stat.side || 'right'] = 640;
    return r;
  }
  function frameOf(ids, s) {
    const ps = ids.map(id => MAP.P[id]).filter(Boolean);
    if (!ps.length) throw new Error(`第 ${s.i + 1} 幕取景没有可用的地名`);
    let X0 = Math.min(...ps.map(p => p.X)), X1 = Math.max(...ps.map(p => p.X)), Y0 = Math.min(...ps.map(p => p.Y)), Y1 = Math.max(...ps.map(p => p.Y));
    const lat = ps.reduce((m, p) => m + p.lat, 0) / ps.length, minW = (s.map.minKm || 160) * pxPerKm(lat);
    if (X1 - X0 < minW) { const cx = (X0 + X1) / 2; X0 = cx - minW / 2; X1 = cx + minW / 2; }
    if (Y1 - Y0 < minW * 0.5) { const cy = (Y0 + Y1) / 2; Y0 = cy - minW * 0.25; Y1 = cy + minW * 0.25; }
    const V = MAP.VIEW, res = reserveOf(s), pad = s.map.pad ?? 70;
    const vx0 = V.x0 + (res.left || 0), vx1 = V.x1 - (res.right || 0), vy0 = V.y0 + (res.top || 0), vy1 = V.y1 - (res.bottom || 0);
    const k = Math.min(ST.maxScale ?? 30, (vx1 - vx0 - 2 * pad) / (X1 - X0), (vy1 - vy0 - 2 * pad) / (Y1 - Y0));
    const cx = (vx0 + vx1) / 2, cy = (vy0 + vy1) / 2;
    // 镜头别超出地形数据：往数据里挪，取景的地名都还留在视窗里
    const [X, Y] = MAP.inside((X0 + X1) / 2 - (cx - W / 2) / k, (Y0 + Y1) / 2, k, cy, ps, { x0: vx0, x1: vx1, y0: vy0, y1: vy1 }, pad);
    return [X, Y, k, cy];
  }
  if (MAP) { // 镜头：相邻的地图幕之间推过去；中间隔着图片幕时，地图不在画面上，直接切
    const list = [];
    let prevEnd = null;
    for (const s of MAP_SC) {
      const F = frameOf(s.map.frame, s);
      if (!list.length) list.push([0, F]);
      else if (prevEnd !== null && Math.abs(prevEnd - s.t0) < 1e-6) list.push([s.t0, F, Math.min(1.8, Math.max(0.7, 0.3 * (s.t1 - s.t0)))]);
      else list.push([s.t0 - XF - 0.06, F, 0.04]);
      for (const st of s.map.steps || []) list.push([st.t, frameOf(st.frame, s), st.move ?? 1.4]);
      prevEnd = s.t1;
    }
    for (let i = 1; i < list.length; i++) { // 兜底：时刻递增、推移不跨到下一条
      if (list[i][0] <= list[i - 1][0]) list[i][0] = list[i - 1][0] + 0.02;
      const nx = list[i + 1];
      if (nx && list[i][0] + (list[i][2] ?? 0) > nx[0]) list[i][2] = Math.max(0.02, nx[0] - list[i][0] - 0.01);
    }
    MAP.shots(list);
  }
  // 标签方位：这一幕的 labels → 全片 labels → 地名表 → 默认在点上方
  const labelOf = (id, s) => (s && s.map && s.map.labels || {})[id] || (ST.labels || {})[id] || MAP.P[id]?.label || [0, -18, 'center'];
  const parkOff = (id, r, s) => { // 人物标记停在地名标签的另一侧
    const [dx, dy, al] = labelOf(id, s), g = r + 18;
    return al !== 'center' && Math.abs(dx) >= Math.abs(dy) ? [al === 'left' ? -g : g, 0] : [0, dy <= 0 ? g : -g];
  };

  // 地名：每个地名在各幕出现的时段合并起来，连着几幕都有的不闪；pri、今地名按所在那一幕
  const PL = {};
  for (const s of MAP_SC) for (const sh of s.map.show) {
    const p = (PL[sh.id] ||= { iv: [], seg: [] });
    p.iv.push([sh.t, s.t1]); p.seg.push([s.t0 - XF, s.t1 + XF, sh.pri ?? 1, sh.sub ? 1 : 0, sh.color, !!sh.key, (s.map.labels || {})[sh.id] || null, s]);
  }
  for (const p of Object.values(PL)) p.iv = mergeIv(p.iv, 0.8);
  function drawPlaces(t, c, A) {
    for (const [id, p] of Object.entries(PL)) {
      const a = A * p.iv.reduce((m, [x, y]) => Math.max(m, env(t, x, y + XF, 0.5, 2 * XF)), 0);
      if (a <= 0.003) continue;
      const seg = p.seg.find(([x, y]) => t >= x && t <= y) || p.seg[0];
      // 某一幕单独改了标签方位：进这一幕时从原方位淡到新方位，离开时淡回（不跳）
      const base = labelOf(id), mix = p.seg.reduce((m, g) => (g[6] ? Math.max(m, env(t, g[7].t0 - XF, g[7].t1 + XF, 0.5, 0.5)) : m), 0);
      const g6 = mix > 0 ? p.seg.filter(g => g[6]).sort((u, v) => env(t, v[7].t0 - XF, v[7].t1 + XF, 0.5, 0.5) - env(t, u[7].t0 - XF, u[7].t1 + XF, 0.5, 0.5))[0][6] : null;
      MAP.mark(id, c, a * 0.96, { pri: seg[2], sub: seg[3] * sm(ramp(t, p.iv[0][0] + 0.6, p.iv[0][0] + 1.2)), color: seg[4] || COL.ink, key: seg[5],
        label: base, ...(g6 && mix > 0.003 ? { label2: [...g6, mix] } : {}) });
    }
  }
  // 山脉、沙漠、高原的名字（Natural Earth）：按镜头远近挑重要的，优先级最低，挤了就让
  const FEATS = window.MAPDATA ? window.MAPDATA.places.filter(p => p.kind === 'feature' && p.auto) : [];
  function drawFeatures(t, c, A) {
    if (ST.geoNames === false || !FEATS.length) return;
    const viewKm = W / c.s / pxPerKm(FEATS[0].lat), maxRank = viewKm > 2500 ? 3 : viewKm > 900 ? 5 : 7;
    for (const f of FEATS) {
      if (f.rank > maxRank || PL[f.id]) continue;
      MAP.mark(f.id, c, A * 0.85, { pri: 0 });
    }
  }

  /* ───────── 人物行程（journey） ───────── */
  const LEGS = MAP_SC.filter(s => s.map.go).map(s => ({ ...s.map.go, s }));
  const pathLen = pts => { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return L; };
  function pointAt(pts, L, d) {
    let i = 1;
    while (i < pts.length - 1 && L[i] < d) i++;
    const u = clamp((d - L[i - 1]) / Math.max(1e-9, L[i] - L[i - 1]));
    return [lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u), Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])];
  }
  function strokePath(pts, L, d, color, a, w, dashed) {
    if (a <= 0.003 || d <= 0) return;
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (dashed) ctx.setLineDash([12, 9]);
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) { if (L[i] >= d) { const [x, y] = pointAt(pts, L, d); ctx.lineTo(x, y); break; } ctx.lineTo(pts[i][0], pts[i][1]); }
    ctx.stroke(); ctx.restore();
  }
  function personAt(t, c) { // 人物标记在 t 时刻的屏幕位置（走动时在线头上，走完停在地名标签的另一侧）
    let pos = null;
    for (const L of LEGS) {
      const pts = L.ids.map(id => MAP.at(id, c)), Ls = pathLen(pts), tot = Ls[Ls.length - 1];
      if (t <= L.a) { if (!pos) { const o = parkOff(L.ids[0], 26); pos = [pts[0][0] + o[0], pts[0][1] + o[1]]; } break; }
      const [hx, hy] = pointAt(pts, Ls, tot * eio(clamp((t - L.a) / (L.b - L.a))));
      { const o0 = parkOff(L.ids[0], 26), k = 1 - sm(ramp(t, L.a, L.a + 0.5)); pos = [hx + o0[0] * k, hy + o0[1] * k]; }
      if (t >= L.b - 0.5) { const o = parkOff(L.ids[L.ids.length - 1], 26), k = sm(ramp(t, L.b - 0.5, L.b + 0.1)); pos = [pos[0] + o[0] * k, pos[1] + o[1] * k]; }   // 到达前半秒就往停靠位置偏
    }
    return pos;
  }
  function drawJourney(t, c, A) {
    if (!LEGS.length || !ST.person || A <= 0.003) return;
    const col = ST.person.color, all = MAP_SC.some(s => s.map.trail === 'all' && t >= s.t0 - XF && t <= s.t1 + XF);
    const allA = MAP_SC.reduce((m, s) => (s.map.trail === 'all' ? Math.max(m, sceneA(s, t)) : m), 0);
    for (const L of LEGS) {
      if (t <= L.a) break;
      const pts = L.ids.map(id => MAP.at(id, c)), Ls = pathLen(pts), tot = Ls[Ls.length - 1];
      const p = clamp((t - L.a) / (L.b - L.a)), u = eio(p), done = t >= L.b;
      const fade = done ? lerp(1, 0.42, sm(clamp((t - L.b) / 2.5))) : 1;
      const la = A * Math.max(fade, all ? 0.95 * allA : 0);
      strokePath(pts, Ls, tot * u, col, la, 4.2, L.dashed);
      const [hx, hy, ang] = pointAt(pts, Ls, tot * u);
      if (!done) {
        glow(hx, hy, 80, la * 0.9);
        if (p > 0.04 && !L.dashed) arrow(hx - Math.cos(ang) * 10, hy - Math.sin(ang) * 10, hx, hy, col, la, 4.2, 18);
      }
    }
    const pos = personAt(t, c);
    if (!pos) return;
    const q = personAt(t - 1 / TL.fps, MAP.prevCam(t, c)) || pos;   // 上一帧在哪：给自动避让算速度
    MAP.token(ST.person.token, pos[0], pos[1], col, A, 26, { pri: 3, v: [pos[0] - q[0], pos[1] - q[1]] });
  }

  /* ───────── 战役：行军、驻军、事件 ───────── */
  // 同一幕里停在同一个地方的几支军队：第一支停在标签对面，第二、三支停到另外两边，不叠成一个
  const parkSlots = (id, r, s) => { const [ox, oy] = parkOff(id, r, s); return [[ox, oy], ox ? [0, -Math.abs(ox)] : [-Math.abs(oy), 0], ox ? [0, Math.abs(ox)] : [Math.abs(oy), 0]]; };
  for (const s of MAP_SC) {
    const used = new Map(), slot = id => { const k = used.get(id) || 0; used.set(id, k + 1); return parkSlots(id, 24, s)[k % 3]; };
    s.park = { moves: (s.map.moves || []).map(mv => mv.park || slot(mv.path[mv.path.length - 1][1])), units: (s.map.units || []).map(u => u.park || slot(u.at)) };   // 剧本写了 park 就停在那儿
  }
  function drawBattle(t, c, A) {
    for (const s of MAP_SC) {
      const m = s.map;
      if (t < s.t0 - XF - 1 || t > s.t1 + XF + 1) continue;
      if (m.trailMoves) { // 回顾全程：前面各幕的行军线一起画出来（不带军队标记）
        const ta = A * sceneA(s, t) * 0.85;
        if (ta > 0.003) for (const r of m.trailMoves) MAP.route(c, r.ids, 1, ta, { color: r.color, w: 3.6, dashed: r.dashed, smooth: false, arrow: !r.dashed });
      }
      for (const [k, mv] of (m.moves || []).entries()) {
        const end = mv.path[mv.path.length - 1][1], park = s.park.moves[k];
        MAP.march(t, c, { ch: mv.ch, ch2: mv.ch2, color: mv.color, path: mv.path, until: mv.until, dashed: mv.dashed, keep: mv.keep || 0, comet: 90, glow: 10, a: A, park });
        if (mv.dies) { const [x, y] = MAP.at(end, c); pulse(x + park[0], y + park[1], t, mv.dies, A, RED, 22, 74, 1.4); }   // 走到之后倒下
      }
      for (const [k, u] of (m.units || []).entries()) {
        const ua = A * env(t, u.a, u.b + XF, 0.4, 2 * XF) * (u.dies ? 1 - sm(ramp(t, u.dies, u.dies + 0.6)) : 1);
        const [x, y] = MAP.at(u.at, c), o = s.park.units[k], [qx, qy] = MAP.at(u.at, MAP.prevCam(t, c));
        if (u.dies) pulse(x + o[0], y + o[1], t, u.dies, A, RED, 22, 74, 1.4);
        if (ua > 0.003) MAP.token(u.ch, x + o[0], y + o[1], u.color, ua, 24, { v: [x - qx, y - qy] });
      }
    }
  }
  // 顶上的年份框、左上角的图例占着的地方
  const topBoxes = () => [...(YRS.length ? [[W / 2 - 270, 26, 540, 120]] : []),
    ...(ST.kind === 'battle' && Object.keys(ST.sides || {}).length > 1 ? [[LAYOUT.safe.x0 + 10, 30, 320, 40 + Object.keys(ST.sides).length * 42]] : [])];
  // t 时刻停着的人物、军队标记（走在路上的不算：过一会儿就走开了）
  function tokenBoxes(t, c) {
    const out = [], box = (x, y) => [x - 30, y - 30, 60, 60];
    if (LEGS.length && ST.person) { const p = personAt(t, c); if (p) out.push(box(p[0], p[1])); }
    for (const s of MAP_SC) {
      if (t < s.t0 - XF || t > s.t1 + XF) continue;
      for (const [k, mv] of (s.map.moves || []).entries()) { const [ta, end] = mv.path[mv.path.length - 1]; if (t >= ta && t <= mv.until) { const [x, y] = MAP.at(end, c), o = s.park.moves[k]; out.push(box(x + o[0], y + o[1])); } }
      for (const [k, u] of (s.map.units || []).entries()) if (t >= u.a && t <= u.b) { const [x, y] = MAP.at(u.at, c), o = s.park.units[k]; out.push(box(x + o[0], y + o[1])); }
    }
    return out;
  }
  // 这一幕显示的地名（圆点和名字）大概占哪儿
  function labelBoxes(s, c) {
    return (s.map.show || []).flatMap(sh => {
      const p = MAP.P[sh.id];
      if (!p || p.kind === 'feature') return [];
      const [x, y] = MAP.at(sh.id, c), [dx, dy, al] = labelOf(sh.id, s), lw = [...p.name].length * 36;
      const lx = al === 'center' ? x + dx - lw / 2 : al === 'right' ? x + dx - lw : x + dx;
      return [[lx, y + dy - 34, lw, 44], [x - 9, y - 9, 18, 18]];
    });
  }
  function chip(text, cx, cy, a, color) { // 地名旁边的一句小注：卡片底 + 字，登记成卡片，地名会让开
    const f = { size: 28, fam: FONT.serif, wt: 700 }, w = advance(text, f) + 34, h = 48, V = MAP.VIEW;
    const x = clamp(cx - w / 2, V.x0, V.x1 - w), y = clamp(cy - h / 2, V.y0, V.y1 - h);
    panel(x, y, w, h, a, { r: 8, s: `小注「${text}」` });
    txt(text, x + w / 2, y + 34, { ...f, color: color || COL.ink, align: 'center', a, role: 'label', bg: PANEL_BG });
  }
  // 这一幕的卡片占着的地方（小注要躲开）
  function cardBoxes(s) {
    const c = s.card;
    if (!c) return [];
    if (c.type === 'info') { const w = CARD_W.info(c), h = 96 + (c.lines || []).length * 48, [x, y] = cardBox(c, w, h); return [[x, y, w, h]]; }
    const w = CARD_W[c.type](c), V = MAP.VIEW;
    return [[c.side === 'left' ? LAYOUT.safe.x0 + 40 : LAYOUT.safe.x1 - 40 - w, V.y0, w, V.y1 - V.y0]];
  }
  // 小注放在哪：先试地名标签的上、下、右、左，取第一个不压住东西的（和以前一样）；
  // 都被占着时再往外找（八个方向、三档远近），挑压住年份框、图例、卡片、停着的人物军队标记、地名和前面几条小注最少的位置，
  // 放远了的画一条细线连回地名。一幕的小注按剧本顺序一起排、按这一幕最后的画面排一次，整幕不变（不会跳，也不受渲染顺序影响）。
  // 剧本里写了 dx、dy 就按写的（别的小注照样躲开它）
  const NOTE_AT = new Map(), NOTE_FONT = { size: 28, fam: FONT.serif, wt: 700 };
  function placeNotes(s) {
    const V = MAP.VIEW, h = 48, placed = [];
    const list = (s.map.notes || []).map(n => {
      const w = advance(n.text, NOTE_FONT) + 34, [, ldy, lal] = labelOf(n.at, s), top = Math.min(-7, ldy - 34, lal === 'center' && ldy > 0 ? -66 : 0);
      const te = Math.max(n.t, s.t1 - 0.5), ce = MAP.cam(te), [px, py] = MAP.at(n.at, ce);
      return { n, w, ldy, top, te, ce, rect: ([dx, dy]) => [clamp(px + dx - w / 2, V.x0, V.x1 - w), clamp(py + dy - h / 2, V.y0, V.y1 - h), w, h] };
    });
    const fixed = e => e.n.dx !== undefined || e.n.dy !== undefined;
    for (const e of list.filter(fixed)) { // 写了 dx、dy 的先占好位置，自动摆放的都要躲开它们
      const o = [e.n.dx ?? 0, e.n.dy ?? e.top - 30];
      placed.push(e.rect(o)); NOTE_AT.set(e.n, { o, far: false });
    }
    for (const e of list.filter(x => !fixed(x))) {
      const { w, ldy, top, te, ce, rect } = e;
      const near = [[0, top - 30], [0, Math.max(ldy, 0) + 104], [w / 2 + 40, -12], [-w / 2 - 40, -12]], out = [];
      for (const k of [1.6, 2.3, 3]) for (let i = 0; i < 8; i++) { const a = (i * Math.PI) / 4; out.push([Math.round(Math.cos(a) * (w / 2 + 40) * k), Math.round(Math.sin(a) * 64 * k) - 12]); }
      const block = [...topBoxes(), ...cardBoxes(s), ...tokenBoxes(te, ce), ...labelBoxes(s, ce), ...placed];
      const over = ([x, y]) => block.reduce((m, [bx, by, bw, bh]) => m + Math.max(0, Math.min(x + w, bx + bw) - Math.max(x, bx)) * Math.max(0, Math.min(y + h, by + bh) - Math.max(y, by)), 0);
      let best = Infinity, pick = near[0], far = false;
      for (const [i, cd] of [...near, ...out].entries()) { const o = over(rect(cd)); if (o < best - 1e-6) { best = o; pick = cd; far = i >= near.length; } if (best <= 0) break; }
      placed.push(rect(pick)); NOTE_AT.set(e.n, { o: pick, far });
    }
  }
  function notePlace(n, s) { if (!NOTE_AT.has(n)) placeNotes(s); return NOTE_AT.get(n); }
  function drawNotes(t, c, A) {
    for (const s of MAP_SC) for (const n of s.map.notes || []) {
      const na = A * env(t, n.t, (n.until ?? s.t1) + XF, 0.5, 2 * XF);
      if (na <= 0.003) continue;
      const [x, y] = MAP.at(n.at, c), col = n.kind === 'death' || n.kind === 'battle' ? RED : n.color;
      if (n.kind) pulse(x, y, t, n.t, na, col || COL.gold, 12, 64, 1.4);
      const { o: [ox, oy], far } = notePlace(n, s);
      if (far) line(x, y, x + ox, y + oy, col || COL.dim, na * 0.6, 1.5);   // 放远了：细线连回地名
      chip(n.text, x + ox, y + oy, na, col);
    }
  }
  function drawKm(t, c, A) { // 两地直线距离：虚线连起来，中间写数
    for (const s of MAP_SC) {
      const k = s.stat && s.stat.km;
      if (!k) continue;
      const a = A * env(t, s.stat.t, s.t1 + XF, 0.6, 2 * XF);
      if (a <= 0.003) continue;
      const [x0, y0] = MAP.at(k[0], c), [x1, y1] = MAP.at(k[1], c), u = eio(ramp(t, s.stat.t, s.stat.t + 1.4));
      line(x0, y0, lerp(x0, x1, u), lerp(y0, y1, u), COL.gold, a, 3.5, [14, 10]);
    }
  }
  function riverOpts(t, A) {
    const hl = [];
    for (const s of MAP_SC) {
      const r = s.map.river;
      if (!r) continue;
      const a = A * env(t, r.a, r.b + XF, 0.8, 2 * XF);
      if (a <= 0.003) continue;
      const L = MAP.river(r.name, r.part || 0);
      hl.push({ name: r.name, part: r.part || 0, s0: 0, s1: L.total, a: a * 0.55, color: r.color || COL.gold, w: 5 });
    }
    return hl;
  }
  const RIVERS = window.MAPDATA ? window.MAPDATA.rivers.flatMap((r, ri) => r.parts.map((_, part) => ({ name: ri, part }))) : [];   // 按序号引用：同名的河可能有好几条

  /* ───────── 顶部年份框、图例 ───────── */
  const YRS = MAP_SC.filter(s => s.year).map(s => ({ t0: s.t0, t1: s.t1, ...s.year }));
  function yearHUD(t, A) {
    if (!YRS.length || A <= 0.003) return;
    let k = -1;
    for (let i = 0; i < YRS.length; i++) if (t >= YRS[i].t0 - XF) k = i;
    if (k < 0) k = 0;
    const Y = YRS[k], P = YRS[k - 1], a = A * ivA(mergeIv(YRS.map(y => [y.t0, y.t1]), 0.01), t);
    if (a <= 0.003) return;
    const roll = P && P.year !== Y.year ? eio(ramp(t, Y.t0, Y.t0 + 0.9)) : 1, yv = Math.round(P && P.year !== Y.year ? lerp(P.year, Y.year, roll) : Y.year);
    const age = Y.age, w = age ? 520 : 440, x0 = W / 2 - w / 2, y0 = 30, h = 112;
    panel(x0, y0, w, h, a);
    txt(yv < 0 ? '公元前' : '公元', x0 + 28, y0 + 44, { size: 28, color: COL.dim, a, role: 'year', bg: PANEL_BG });
    txt(String(Math.abs(yv)), x0 + 24, y0 + 98, { size: 58, fam: FONT.didot, color: COL.gold, a, role: 'year', bg: PANEL_BG });
    const ea = a * (P && P.year !== Y.year ? sm(ramp(t, Y.t0 + 0.6, Y.t0 + 1.2)) : 1);
    if (Y.era) txt(Y.era, x0 + 190, y0 + 52, { size: 34, fam: FONT.serif, wt: 700, color: COL.ink, a: ea, role: 'year', bg: PANEL_BG });
    const sub = [Y.month, age ? `${ST.person.name} ${age} 岁（虚岁）` : null, Y.note].filter(Boolean).join(' · ');
    if (sub) txt(sub, x0 + 190, y0 + 94, { size: 28, color: COL.dim, a: ea, role: 'year', bg: PANEL_BG });
  }
  function legend(t, A) {
    const sides = Object.values(ST.sides || {});
    if (ST.kind !== 'battle' || sides.length < 2 || A <= 0.003) return;
    const x = LAYOUT.safe.x0 + 20, y = 40, w = 300, h = 28 + sides.length * 42;
    panel(x, y, w, h, A);
    sides.forEach((sd, i) => {
      line(x + 26, y + 36 + i * 42, x + 80, y + 36 + i * 42, sd.color, A, 5);
      txt(sd.name, x + 96, y + 46 + i * 42, { size: 30, fam: FONT.serif, wt: 700, color: sd.color, a: A, role: 'label', bg: PANEL_BG });
    });
  }

  /* ───────── 卡片 ───────── */
  function cardBox(card, w, h) {
    const V = MAP ? MAP.VIEW : { x0: 100, x1: W - 100, y0: 60, y1: LAYOUT.subY - 140 };
    const x = card.side === 'left' ? LAYOUT.safe.x0 + 40 : LAYOUT.safe.x1 - 40 - w;
    const y = clamp((V.y0 + V.y1) / 2 - h / 2 + 20, 170, LAYOUT.subY - 120 - h);
    return [x, y];
  }
  function drawCard(card, t, A) {
    const a = A * env(t, card.t, 1e9, 0.6, 0.6);
    if (a <= 0.003) return;
    if (card.type === 'quote') {
      const n = Math.max(...card.cols.map(s => [...s].length)), size = n > 8 ? 40 : 46;
      const w = Math.max(card.cols.length * (size + 22) + 90, advance(card.src || '', { size: 28 }) + 60), h = n * (size + 8) + 190, [x, y] = cardBox(card, w, h);
      quoteCard(card.cols, x, y, a, card.src, card.seal || '原文', { size });
    } else if (card.type === 'portrait' || card.type === 'picture') {
      const im = IMG[card.image], ar = im.naturalWidth ? im.naturalWidth / im.naturalHeight : 0.75;
      let h = 500, w = h * ar;
      if (w > 420) { w = 420; h = w / ar; }
      const [x, y] = cardBox(card, w + 32, h + 32 + (card.cap2 ? 112 : card.cap ? 74 : 0));
      framedImage(im, x + 16, y + 16, w, h, a, { cap: card.cap, cap2: card.cap2, ...(card.aiTag ? { aiTag: card.aiTag } : {}) });
    } else if (card.type === 'info') {
      const lines = card.lines || [], w = CARD_W.info(card), h = 96 + lines.length * 48, [x, y] = cardBox(card, w, h);
      panel(x, y, w, h, a);
      if (card.title) txt(card.title, x + 40, y + 60, { size: 36, fam: FONT.serif, wt: 700, color: COL.gold, a, role: 'label', bg: PANEL_BG });
      lines.forEach((s, i) => txt(s, x + 40, y + 110 + i * 48, { size: 30, color: COL.ink, a: a * sm(ramp(t, card.t + 0.3 + i * 0.25, card.t + 0.8 + i * 0.25)), role: 'label', bg: PANEL_BG }));
    }
  }

  /* ───────── 各类幕 ───────── */
  function dimLayer(a) { if (a <= 0.003) return; ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = LIGHT_THEME ? 'rgba(231,220,195,0.82)' : 'rgba(6,8,18,0.72)'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  function drawImageBg(s, t, A) {
    const im = IMG[s.image], kb = s.kb || { from: { zoom: 1.04 }, to: { zoom: 1.13 } };
    if (s.fit === 'contain') drawContain(im, A, { zoom: 1 + 0.04 * sm(ramp(t, s.t0 - XF, s.t1 + XF)) });   // 整幅显示，只轻轻推近
    else drawCover(im, A, kenBurns(t, s.t0 - XF, s.t1 + XF, kb.from, kb.to));
    scrim(A * 0.9, 0.45, 0.62);
    const meta = ST.images[s.image];
    if (meta && (meta.cap || meta.cap2)) { // 真图的出处：右下角
      const ca = A * env(t, s.t0 + 0.4, s.t1, 0.6, 0.5), text = [meta.cap, meta.cap2].filter(Boolean).join(' · ');
      const f = { size: 28 }, w = advance(text, f) + 32, x = LAYOUT.safe.x1 - w, y = LAYOUT.subY - 230;
      const bg = plate(x, y, w, 46, ca, { r: 8 });
      txt(text, x + 16, y + 33, { ...f, color: '#F4F1EA', a: ca, role: 'label', bg });
    }
  }
  function drawTitle(s, t, A) {
    if (s.image) drawImageBg(s, t, A);
    const drop = ST.drop, u = ramp(t, drop, drop + 0.9), fl = t >= drop ? Math.exp(-(t - drop) * 2.2) : 0;
    if (!LIGHT_THEME) glow(W / 2, H * 0.46, Math.max(W, H), 0.32 * fl);
    if (s.image || MAP) { // 字底下垫一层，地图和图片上都看得清
      ctx.save(); ctx.globalAlpha = A * 0.75;
      const g = ctx.createRadialGradient(W / 2, H * 0.47, 60, W / 2, H * 0.47, W * 0.42);
      g.addColorStop(0, LIGHT_THEME ? 'rgba(236,227,205,0.95)' : 'rgba(6,8,18,0.8)'); g.addColorStop(1, LIGHT_THEME ? 'rgba(236,227,205,0)' : 'rgba(6,8,18,0)');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); ctx.restore();
    }
    const size = [...ST.title].length > 6 ? 120 : 150;
    txt(ST.title, W / 2, H * 0.47, { size, fam: FONT.serif, wt: 700, grad: !LIGHT_THEME, color: COL.ink, halo: HALO, haloW: 10, glow: LIGHT_THEME ? 0 : 22, align: 'center', ls: 20,
      a: A * eo(u), scale: lerp(1.08, 1, eoExpo(u)), role: 'title' });
    if (ST.subtitle) txt(ST.subtitle, W / 2, H * 0.47 + 100, { size: 38, fam: FONT.serif, color: COL.dim, halo: HALO, align: 'center', ls: 4, a: A * sm(ramp(t, drop + 1.0, drop + 1.8)), role: 'title' });
  }
  function drawCompare(s, t, A) {
    const C = s.compare, rows = C.rows, colW = [190, 620, 620], w = colW.reduce((p, q) => p + q, 0) + 80, rh = 118, h = 150 + rows.length * rh;
    const x = W / 2 - w / 2, y = Math.max(150, (LAYOUT.subY - 110) / 2 - h / 2);
    panel(x, y, w, h, A);
    const cx = [x + 40, x + 40 + colW[0], x + 40 + colW[0] + colW[1]];
    txt(C.left, cx[1] + 20, y + 82, { size: 46, fam: FONT.serif, wt: 700, color: COL.dim, a: A, role: 'label', bg: PANEL_BG });
    txt(C.right, cx[2] + 20, y + 82, { size: 46, fam: FONT.serif, wt: 700, color: COL.gold, a: A, role: 'label', bg: PANEL_BG });
    line(x + 30, y + 116, x + w - 30, y + 116, COL.dim, A * 0.5, 1.5);
    rows.forEach((r, i) => {
      const ra = A * sm(ramp(t, r.t, r.t + 0.6)), yy = y + 116 + rh * i + 76;
      if (ra <= 0.003) return;
      if (r.label) txt(r.label, cx[0], yy, { size: 34, color: COL.dim, a: ra, role: 'label', bg: PANEL_BG });
      txt(r.l, cx[1] + 20, yy, { size: 42, fam: FONT.serif, color: COL.ink, a: ra * 0.85, role: 'label', bg: PANEL_BG });
      txt(r.r, cx[2] + 20, yy, { size: 42, fam: FONT.serif, wt: 700, color: COL.ink, a: ra, role: 'label', bg: PANEL_BG });
    });
  }
  function drawStat(s, t, A) {
    const st = s.stat, a = A * env(t, st.t, 1e9, 0.6, 0.6);
    if (a <= 0.003) return;
    const w = 560, h = st.label ? 300 : 240, x = st.side === 'left' ? LAYOUT.safe.x0 + 40 : LAYOUT.safe.x1 - 40 - w, y = MAP ? 300 : H / 2 - h / 2 - 60;
    panel(x, y, w, h, a);
    const u = eo(ramp(t, st.t, st.t + 1.2)), raw = String(st.value), pure = /^[\d,]+$/.test(raw), num = Number(raw.replace(/,/g, ''));
    const n = Math.round(num * u), shown = pure ? (raw.includes(',') ? String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ',') : String(n)) : raw;   // 纯数字从 0 数上去，带“约”“万”的直接写
    txt(shown, x + 40, y + 150, { size: 104, fam: FONT.didot, color: COL.gold, a, role: 'label', bg: PANEL_BG });
    if (st.unit) txt(st.unit, x + 50 + advance(String(st.value), { size: 104, fam: FONT.didot }), y + 150, { size: 44, fam: FONT.serif, wt: 700, color: COL.ink, a, role: 'label', bg: PANEL_BG });
    if (st.label) txt(st.label, x + 40, y + 230, { size: 30, color: COL.dim, a: a * sm(ramp(t, st.t + 0.8, st.t + 1.4)), role: 'label', bg: PANEL_BG });
  }
  function drawEnd(s, t, A) {
    dimLayer(A * 0.9);
    let y = 220;
    if (s.end.ask) { txt(s.end.ask, W / 2, y, { size: 52, fam: FONT.serif, wt: 700, color: COL.gold, align: 'center', a: A * sm(ramp(t, s.t0 + 0.3, s.t0 + 1.0)), role: 'end' }); y += 110; }
    txt('参考', W / 2, y, { size: 40, fam: FONT.serif, wt: 700, color: COL.ink, align: 'center', ls: 8, a: A, role: 'end' }); y += 66;
    const credits = [...(s.end.credits || [])];   // 地图数据来源不上画面，写进交付说明
    for (const r of [...(s.end.refs || []), ...credits]) { txt(r, W / 2, y, { size: 30, color: COL.ink, align: 'center', a: A * 0.95, role: 'end' }); y += 48; }
    txt(s.end.note || '画面由代码生成，地图只画山川与古地名，为示意', W / 2, y + 20, { size: 28, color: COL.dim, align: 'center', a: A, role: 'end' });
  }
  // 形势图底下一条：左边图名，右边出处和“示意”（地图数据来源不上画面，写进交付说明）
  function posterBand(A) {
    if (A <= 0.003) return;
    const y0 = LAYOUT.subY - 40, h = LAYOUT.safe.y1 - y0 - 6, x0 = LAYOUT.safe.x0 + 10, x1 = LAYOUT.safe.x1 - 10;
    panel(x0, y0, x1 - x0, h, A);
    txt(ST.title, x0 + 32, y0 + 70, { size: 52, fam: FONT.serif, wt: 700, color: COL.ink, a: A, role: 'title', bg: PANEL_BG });
    if (ST.subtitle) txt(ST.subtitle, x0 + 34, y0 + 112, { size: 28, color: COL.dim, a: A, role: 'title', bg: PANEL_BG });
    const lines = [`参考：${(ST.refs || []).join('；')}`, (ST.posterCredits || []).join(' · '), '地图只画山川与古地名，为示意'].filter(Boolean);
    lines.forEach((s, i) => txt(s, x1 - 32, y0 + h - 16 - (lines.length - 1 - i) * 38, { size: 28, color: COL.dim, align: 'right', a: A, role: 'end', bg: PANEL_BG }));
  }
  const API = { MAP, ST, sceneA, mapA, at: (id, c) => MAP.at(id, c), IMG, chip };
  window.FILM = API;
  function drawScene(s, t, A, c) {
    if (s.bg === 'image' && s.type !== 'title') drawImageBg(s, t, A);
    if (s.type === 'title') drawTitle(s, t, A);
    if (s.card) drawCard(s.card, t, A);
    if (s.compare) drawCompare(s, t, A);
    if (s.stat) drawStat(s, t, A);
    if (s.quote) {
      const q = s.quote, n = Math.max(...q.cols.map(x => [...x].length)), size = n > 8 ? 46 : 54, gap = size + 24;
      const w = Math.max(q.cols.length * gap + 90, advance(q.src || '', { size: 28 }) + 60), h = n * (size + 8) + 190;
      quoteCard(q.cols, W / 2 - w / 2, Math.max(60, (LAYOUT.subY - 120) / 2 - h / 2), A, q.src, q.seal || '原文', { size });
    }
    if (s.end) drawEnd(s, t, A);
    if (s.custom) {
      const f = (window.CUSTOM || {})[s.custom];
      if (!f) throw new Error(`第 ${s.i + 1} 幕要的自定义画面 ${s.custom} 在 custom.js 里没有定义`);
      f(t, s, A, c, API);
    }
  }

  /* ───────── 字幕：图片幕下垫暗底 ───────── */
  function drawLines(t) {
    const L = LAYOUT, size = L.subSize;
    for (const sb of TL.subs) {
      const a = env(t, sb.a, sb.b, 0.3, 0.3);
      if (!a) continue;
      const rise = (1 - sm(ramp(t, sb.a, sb.a + 0.3))) * 8, onPlate = !!sb.plate;
      let bg;
      if (onPlate) {
        const top = L.subY - size * 1.6, bot = sb.en ? L.enY + 40 : L.subY + size * 0.9, g = ctx.createLinearGradient(0, top, 0, bot);
        g.addColorStop(0, 'rgba(8,8,12,0)'); g.addColorStop(0.3, 'rgba(8,8,12,0.62)'); g.addColorStop(0.7, 'rgba(8,8,12,0.62)'); g.addColorStop(1, 'rgba(8,8,12,0)');
        ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = g; ctx.fillRect(0, top, W, bot - top); ctx.restore();
        bg = '#2a2a30';
      }
      const light = onPlate && LIGHT_THEME, fg = light ? '#F4F1EA' : COL.ink, hl = light ? mixHex(COL.gold, '#FFFFFF', 0.45) : COL.gold;
      richLine(sb.zh, sb.hl, L.subX, L.subY + rise, { size, fam: FONT.sans, wt: 500, color: fg, a, ...(hl !== COL.gold ? { hlColor: hl } : {}), ...(bg ? { bg } : {}), ...(onPlate || !MAP ? {} : { halo: HALO, haloW: 6 }) });
      if (sb.en && TL.subStyle?.en !== false) txt(sb.en, L.subX, L.enY + rise, { size: L.enSize, fam: FONT.latin, wt: 500, color: light ? '#CFCBC2' : COL.dim, align: 'center', a: a * 0.95, role: 'sub', group: 'sub', ...(bg ? { bg } : {}) });
    }
  }

  /* ───────── 一帧 ───────── */
  function render(t) {
    beginFrame();
    const mA = MAP ? mapA(t) : 0;
    let c = null;
    if (mA > 0.003) {
      c = MAP.cam(t);
      MAP.layer(t, c, { rivers: RIVERS.map(r => ({ ...r, a: 0.85 })), highlight: riverOpts(t, 1), qaA: mA * (1 - DIM(t)) });
      for (const s of MAP_SC) { // 给卡片、大数字留出的那一侧：地图在那里只是背景，登记给质检（露边检查扣掉这块）
        const A = sceneA(s, t), r = reserveOf(s), V = MAP.VIEW;
        if (A < 0.5) continue;
        if (r.right > 0) shape('reserve', V.x1 - r.right, V.y0, r.right, V.y1 - V.y0, 0, A);
        if (r.left > 0) shape('reserve', V.x0, V.y0, r.left, V.y1 - V.y0, 0, A);
      }
      ctx.save(); ctx.globalAlpha = mA; ctx.drawImage(MAP.canvas, 0, 0); ctx.restore();
      drawFeatures(t, c, mA); drawPlaces(t, c, mA); drawKm(t, c, mA); drawJourney(t, c, mA); drawBattle(t, c, mA); drawNotes(t, c, mA);
    }
    dimLayer(DIM(t));
    for (const s of SC) { const A = sceneA(s, t); if (A > 0.003) drawScene(s, t, A, c); }
    yearHUD(t, mA * (1 - DIM(t))); legend(t, mA * (1 - DIM(t)));
    if (POSTER) posterBand(mA);
    drawLines(t);
    finishFrame(t, POSTER ? { fadeIn: 0.001, fadeOut: 0.001 } : {});
  }
  exposeFilm(render, { facts: ST.facts || [], sources: MAP ? MAP.credits : [] });
})();
