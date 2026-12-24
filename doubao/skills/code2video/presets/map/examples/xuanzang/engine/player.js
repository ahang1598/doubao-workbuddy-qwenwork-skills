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
  // 人物标记：有头像（person.avatar）就画圆形头像，大一些；AI 画的头像第一次出现时旁边标几秒“AI 想象”
  const AVATAR = ST.person && ST.person.avatar ? IMG[ST.person.avatar] : null, TOK_R = AVATAR ? 34 : 26;
  const AVATAR_AI = !!(AVATAR && ST.images[ST.person.avatar]?.ai), FIRST_T = MAP_SC.length ? MAP_SC[0].t0 + 0.5 : 0;
  const HALO_DARK = 'rgba(6,10,24,0.85)', HALO_LIGHT = 'rgba(236,227,205,0.92)', HALO = LIGHT_THEME ? HALO_LIGHT : HALO_DARK;
  const RED = LIGHT_THEME ? '#9C2A22' : '#E0533A';

  /* ───────── 地图与镜头 ───────── */
  const MAP = window.MAPDATA && MAP_SC.length ? makeMap(window.MAPDATA, { labels: ST.labels || {}, terrainFeather: ST.terrainFeather ?? 140, maxScale: ST.maxScale ?? 30, parkLead: 0.5,
    view: { x0: (LAYOUT.frame || LAYOUT.safe).x0 + 30, x1: (LAYOUT.frame || LAYOUT.safe).x1 - 30, y0: (LAYOUT.frame || LAYOUT.safe).y0 + 40, y1: LAYOUT.subY - 90 } }) : null;   // 地图取景沿用原来的边距（地形范围不变）；卡片、图例、文字按安全区（四边 5%）排
  if (MAP_SC.length && !MAP) throw new Error('剧本里有地图幕，但没有 mapdata.js：先运行 make.mjs <片子目录> map');
  const ZW = window.MAPDATA ? 256 * 2 ** window.MAPDATA.z : 1;
  const RIVERS = window.MAPDATA ? window.MAPDATA.rivers.flatMap((r, ri) => r.parts.map((_, part) => ({ name: ri, part }))) : [];   // 按序号引用：同名的河可能有好几条
  const pxPerKm = lat => ZW / (40075 * Math.cos((lat * Math.PI) / 180));
  const CARD_W = { quote: c => Math.max(c.cols.length * 70 + 90, [...(c.src || '')].length * 28 + 60), portrait: () => 470, picture: () => 470, scene: () => SCENE_W + 32,
    info: c => Math.max(...[c.title || '', ...(c.lines || [])].map(s => [...s].length)) * 32 + 90 };
  const SCENE_W = 640, SCENE_H = 420;   // 插图卡（画中画）：横幅插图最宽 640、最高 420
  function reserveOf(s) {
    const r = { top: s.year ? 110 : 20 };   // 年份框底边在 166px，取景框从 100+110=210px 起，不会压住
    if (ST.kind === 'battle' && Object.keys(ST.sides || {}).length > 1) r.top = Math.max(r.top, 60);
    if (s.card) r[s.card.side] = CARD_W[s.card.type](s.card) + 90;
    if (s.stat) r[s.stat.side || 'right'] = 640;
    return r;
  }
  // 水军沿河走：一段路两头离同一条河（或相连的几段河）都不超过 15 公里，就大致顺着河道画（剧本写 "river": false 不顺河）
  const VIA = new Map();
  // 隔着河：两地相距 25 公里以内、两地中间的那条河从它们之间穿过（如赤壁与乌林、樊城与襄阳）。渡江的路横着过，不顺河走；隔江对峙时江面拉宽（见 STRAITS）
  const NOT_SITE = new Set(['feature', 'area', 'tag', 'river', 'gorge']);
  function acrossRiver(A, B) {
    if (NOT_SITE.has(A.kind) || NOT_SITE.has(B.kind)) return null;
    const k = pxPerKm((A.lat + B.lat) / 2), d = Math.hypot(B.X - A.X, B.Y - A.Y);
    if (d < 0.5 * k || d > 25 * k) return null;
    const rv = MAP.nearRiver((A.X + B.X) / 2, (A.Y + B.Y) / 2, 0.6 * d);
    if (!rv) return null;
    const [rx, ry, g] = rv.L.point(rv.s), side = P => (P.X - rx) * -Math.sin(g) + (P.Y - ry) * Math.cos(g);
    return side(A) * side(B) < 0 ? { rv, g, d } : null;
  }
  function viaOf(mv) {
    if (VIA.has(mv)) return VIA.get(mv);
    const ids = mv.path.map(([, id]) => id);
    const v = mv.river === false ? null : ids.slice(1).map((id, k) => { const A = MAP.P[ids[k]], B = MAP.P[id], k1 = pxPerKm((A.lat + B.lat) / 2); return acrossRiver(A, B) ? null : MAP.riverPath(A.X, A.Y, B.X, B.Y, 15 * k1, 16 * k1); });
    VIA.set(mv, v);
    return v;
  }
  function frameOf(ids, s, minKm) {   // minKm：幕中推镜头另写的宽度（不写用这一幕的）
    const ps = ids.map(id => MAP.P[id]).filter(Boolean);
    if (!ps.length) throw new Error(`第 ${s.i + 1} 幕取景没有可用的地名`);
    // 顺河走的军队：整条航线都要在画面里（河弯出去的地方不出画）
    const vs = s.map.moves ? s.map.moves.flatMap(mv => (viaOf(mv) || []).flatMap(v => v || [])) : [];
    let X0 = Math.min(...ps.map(p => p.X), ...vs.map(v => v[0])), X1 = Math.max(...ps.map(p => p.X), ...vs.map(v => v[0])), Y0 = Math.min(...ps.map(p => p.Y), ...vs.map(v => v[1])), Y1 = Math.max(...ps.map(p => p.Y), ...vs.map(v => v[1]));
    const lat = ps.reduce((m, p) => m + p.lat, 0) / ps.length, minW = (minKm || s.map.minKm || 160) * pxPerKm(lat);
    if (X1 - X0 < minW) { const cx = (X0 + X1) / 2; X0 = cx - minW / 2; X1 = cx + minW / 2; }
    if (Y1 - Y0 < minW * 0.5) { const cy = (Y0 + Y1) / 2; Y0 = cy - minW * 0.25; Y1 = cy + minW * 0.25; }
    const ban = [...(s.map.moves || []), ...(s.map.units || [])].some(x => x.banner);   // 将旗又高、插在地名旁边：边上多留点，别被画面边缘挡住
    const V = MAP.VIEW, res = reserveOf(s), pad = s.map.pad ?? Math.max(70 + 2 * (TOK_R - 26), ban ? 112 : 0);   // 头像标记大、停得远：边上多留点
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
      if (!list.length) { list.push([0, F]); s.settle = s.t0; }
      else if (prevEnd !== null && Math.abs(prevEnd - s.t0) < 1e-6) { const d = Math.min(1.8, Math.max(0.7, 0.3 * (s.t1 - s.t0))); list.push([s.t0, F, d]); s.settle = s.t0 + d; }
      else { list.push([s.t0 - XF - 0.06, F, 0.04]); s.settle = s.t0; }   // settle：镜头推到位的时刻（头像等镜头停稳再出来）
      for (const st of s.map.steps || []) list.push([st.t, frameOf(st.frame, s, st.minKm), st.move ?? 1.4]);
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

  // 河名：每一幕挑画面里露得最多的两三条主要河流，在河边写中文名（像地名一样参加自动避让，优先级最低，挤了先让）；剧本写 "riverNames": false 关掉
  const RIVER_ZH = { Yangtze: '长江', 'Chang Jiang': '长江', Jinsha: '金沙江', Huang: '黄河', Han: '汉水', Wei: '渭水', Huai: '淮河', Gan: '赣江', Xiang: '湘江', Yuan: '沅江',
    Min: '岷江', Dadu: '大渡河', Jialing: '嘉陵江', Wu: '乌江', Xi: '西江', Pearl: '珠江', Liao: '辽河', Songhua: '松花江', Amur: '黑龙江', Heilong: '黑龙江', Yalu: '鸭绿江',
    Tarim: '塔里木河', Lancang: '澜沧江', Nu: '怒江', Yarlung: '雅鲁藏布江', Fen: '汾河', Luo: '洛河', Jing: '泾河', Qiantang: '钱塘江', Hai: '海河', Hong: '红河',
    'Syr  Darya': '锡尔河', 'Syr Darya': '锡尔河', 'Amu  Darya': '阿姆河', 'Amu Darya': '阿姆河', Indus: '印度河', Ganges: '恒河' };
  if (MAP && ST.riverNames !== false) {
    const RV = window.MAPDATA.rivers || [], V = MAP.VIEW, m = 60;
    for (const s of MAP_SC) {
      if (!s.map || !s.map.show || s.map.riverNames === false) continue;   // 这一幕写了 "riverNames": false 就不写
      const c = MAP.cam(s.t1 - 0.5), best = new Map();
      for (const r of RV) {
        const zh = RIVER_ZH[r.name] || (/^[\u4e00-\u9fff]{1,6}$/.test(r.name) ? r.name : null);   // 片子自己加的河（rivers.json）直接写中文名
        if (!zh) continue;
        for (const pts of r.parts) {
          const vis = [];
          for (const [X, Y] of pts) { const [x, y] = MAP.toScr(X, Y, c); if (x > V.x0 + m && x < V.x1 - m && y > V.y0 + m && y < V.y1 - m) vis.push([X, Y, x, y]); }
          let len = 0; for (let i = 1; i < vis.length; i++) len += Math.hypot(vis[i][2] - vis[i - 1][2], vis[i][3] - vis[i - 1][3]);
          if (len > (best.get(zh)?.len || 0)) best.set(zh, { zh, len, vis });
        }
      }
      [...best.values()].filter(x => x.len >= 260 && x.zh !== s.map.river?.label).sort((p, q) => q.len - p.len).slice(0, 3).forEach((rv, k) => {   // 这一幕自己给河段写了名字的，不再重复写
        const [X, Y] = rv.vis[Math.floor(rv.vis.length / 2)], id = `~river${s.i}_${k}`;
        MAP.P[id] = { id, name: rv.zh, X, Y, kind: 'river', label: [0, -14, 'center'] };
        s.map.show.push({ id, pri: 0, t: +(s.t0 + 0.6).toFixed(2) });
      });
    }
  }

  /* ───────── 战役的地理：地形区域、战场标记、州名势力名、两地之间的一段河 ───────── */
  // 名字（云梦泽、曹军水寨、长江）当成只写字不画点的地名，一样参加自动避让；同一块地形、同一处标记连着几幕都有时，时段合并，不闪
  const TER_STYLE = {   // fill 淡色一片的颜色，ink 纹样和名字的颜色，stretch 默认拉成多扁（东西向）
    marsh: { fill: LIGHT_THEME ? [74, 118, 104] : [96, 190, 170], ink: LIGHT_THEME ? '#2E5B50' : '#8ED6C4', stretch: 1.6 },
    mountain: { fill: LIGHT_THEME ? [122, 92, 58] : [205, 165, 115], ink: LIGHT_THEME ? '#5E4326' : '#D9B98A', stretch: 1.3 },
    forest: { fill: LIGHT_THEME ? [62, 104, 56] : [120, 190, 110], ink: LIGHT_THEME ? '#2F5A2A' : '#9CD48E', stretch: 1.25 },
    plain: { fill: LIGHT_THEME ? [168, 146, 86] : [215, 196, 130], ink: LIGHT_THEME ? '#6B5A2A' : '#E0CC8A', stretch: 1.4 },
    water: { fill: LIGHT_THEME ? [60, 110, 150] : [90, 170, 230], ink: LIGHT_THEME ? '#2B5470' : '#9CCFEA', stretch: 1.3 },
    desert: { fill: LIGHT_THEME ? [180, 150, 96] : [222, 190, 130], ink: LIGHT_THEME ? '#7A5A28' : '#E6C68A', stretch: 1.5 },
  };
  const hash = str => { let h = 2166136261; for (const ch of str) h = Math.imul(h ^ ch.codePointAt(0), 16777619); return h >>> 0; };
  const TERR = new Map(), MARKS = new Map(), REGIONS = new Map(), RSEG = new Map();
  const MK_DY = { ships: 50, fire: 46, camp: 50, ambush: 48, flood: 46, clash: 48 };   // 标记的字写在下面多远
  function segPath(r) { // between 两个地名：两地之间沿河的折线（世界坐标；跨几段相连的河也行），去掉两头接到地名的那一小段
    if (RSEG.has(r)) return RSEG.get(r);
    const [A, B] = r.between.map(id => MAP.P[id]), P2 = MAP.riverPath(A.X, A.Y, B.X, B.Y, 20 * pxPerKm((A.lat + B.lat) / 2)), v = P2 ? P2.slice(1, -1) : null;
    RSEG.set(r, v);
    return v;
  }
  const SHIP_AT = new Set(MAP_SC.flatMap(s => (s.map.marks || []).filter(m => m.type === 'ships').map(m => m.at)));   // 有战船的地方：火攻烧船；别处的火攻围着地名烧（岸上的营寨、城）
  if (MAP) for (const s of MAP_SC) {
    for (const a of s.map.terrain || []) {
      const key = `${a.type}|${a.at}|${a.r}`, p = MAP.P[a.at];
      let T = TERR.get(key);
      if (!T) { // 一片不规则的圆（按名字定形状，每次一样），纹样的点撒在世界坐标里，跟着地图走
        const st = TER_STYLE[a.type], R = a.r * pxPerKm(p.lat), k = Math.sqrt(a.stretch ?? st.stretch), rnd = rng(hash(key));
        const ph = [rnd() * 6.283, rnd() * 6.283, rnd() * 6.283], f = th => 1 + 0.16 * Math.sin(2 * th + ph[0]) + 0.09 * Math.sin(3 * th + ph[1]) + 0.05 * Math.sin(5 * th + ph[2]);
        const ring = [];
        for (let i = 0; i < 72; i++) { const th = (i / 72) * Math.PI * 2, rr = R * f(th); ring.push([p.X + Math.cos(th) * rr * k, p.Y + Math.sin(th) * rr / k]); }
        const dots = [], g = R / 6;
        for (let gy = -1.4 * R; gy <= 1.4 * R; gy += g) for (let gx = -1.6 * R * k; gx <= 1.6 * R * k; gx += g) {
          const x = gx + (rnd() - 0.5) * g * 0.8, y = gy + (rnd() - 0.5) * g * 0.8, th = Math.atan2(y * k, x / k), e = Math.hypot(x / k, y * k) / (R * f(th)), u = rnd(), v = rnd();
          if (e < 0.92) dots.push([p.X + x, p.Y + y, u, e, v]);
        }
        TERR.set(key, T = { ...a, X: p.X, Y: p.Y, R, k, ring, dots, g, st, iv: [] });
      }
      T.iv.push([a.t, a.until ?? s.t1]);
      if (a.label) { const id = `~ter_${hash(key)}`; MAP.P[id] ||= { id, name: a.label, X: p.X, Y: p.Y, kind: 'area', ink: T.st.ink, label: [0, 10, 'center'] }; s.map.show.push({ id, pri: 1, t: a.t }); }
    }
    for (const mk of s.map.marks || []) {
      const key = `${mk.type}|${mk.at}`, p = MAP.P[mk.at];
      let K = MARKS.get(key);
      if (!K) {
        let X = p.X, Y = p.Y, rv = null;
        let bank = 0;
        if (mk.type === 'ships' || (mk.type === 'fire' && SHIP_AT.has(mk.at))) { // 战船（和烧船的火攻）摆到 30 公里以内最近的河上，靠着地名那一岸
          rv = MAP.nearRiver(p.X, p.Y, 30 * pxPerKm(p.lat));
          if (rv) { const [rx, ry, g] = rv.L.point(rv.s); [X, Y] = [rx, ry]; bank = (p.X - rx) * -Math.sin(g) + (p.Y - ry) * Math.cos(g) >= 0 ? 1 : -1; }
        }
        MARKS.set(key, K = { ...mk, X, Y, rv, bank, iv: [], n: mk.n ?? (mk.type === 'ships' ? 6 : 5) });
      }
      K.iv.push([mk.t, mk.until ?? s.t1]);
      if (mk.label) {
        const id = `~mk_${hash(key)}`, onRiver = !!K.rv;   // 河上的战船、火攻：字写在船队下游的那一头（每帧按船队实际排到哪儿挪，见 markLabels）；别的写在标记下面
        MAP.P[id] ||= { id, name: mk.label, X: K.X, Y: K.Y, kind: 'tag', ink: mk.type === 'fire' ? RED : mk.color, label: onRiver ? [0, 10, 'center'] : [0, MK_DY[mk.type] ?? 48, 'center'] };
        if (onRiver) K.labelId = id;
        s.map.show.push({ id, pri: 1, t: +(mk.t + 0.3).toFixed(2) });
      }
    }
    for (const rg of s.map.regions || []) { const key = `${rg.name}|${rg.at}`; let G = REGIONS.get(key); if (!G) REGIONS.set(key, G = { ...rg, iv: [] }); G.iv.push([rg.t, rg.until ?? s.t1]); }
    const r = s.map.river;
    const sp = r && r.label && r.between ? segPath(r) : null;
    if (sp) { // 河段的名字写在这一段的正中间
      const d = [0]; for (let k = 1; k < sp.length; k++) d.push(d[k - 1] + Math.hypot(sp[k][0] - sp[k - 1][0], sp[k][1] - sp[k - 1][1]));
      const k = d.findIndex(x => x >= d[d.length - 1] / 2), [X, Y] = sp[Math.max(0, k)], id = `~rseg${s.i}`;
      MAP.P[id] = { id, name: r.label, X, Y, kind: 'river', label: [0, -18, 'center'] }; s.map.show.push({ id, pri: 1, t: +(r.a + 0.8).toFixed(2) });
    }
  }
  for (const x of [...TERR.values(), ...MARKS.values(), ...REGIONS.values()]) x.iv = mergeIv(x.iv, 0.8);
  // 隔江相对（剧本不用写）：一幕里有人的两处地方（驻军、行军的起止、战船、营寨、火攻）隔着同一条河、相距 25 公里以内，
  // 镜头推近、两地在画面上拉开以后，视野里的河按同一个比例一起加宽（像把地图等比例放大），这条河慢慢挪到两地中间、两地各在一岸（随包的河道在几公里的尺度上不准，这是示意）；
  // 两岸的战船各排到自己那一岸。几幕都是这两处的合成一段
  const STRAITS = new Map();
  if (MAP) for (const s of MAP_SC) {
    const ids = new Set([...(s.map.units || []).map(u => u.at), ...(s.map.moves || []).flatMap(mv => [mv.path[0][1], mv.path[mv.path.length - 1][1]]),
      ...(s.map.marks || []).filter(m => ['ships', 'camp', 'fire'].includes(m.type)).map(m => m.at)]);
    const ps = [...ids].map(id => MAP.P[id]).filter(Boolean);
    let best = null;
    for (let i = 0; i < ps.length; i++) for (let j = i + 1; j < ps.length; j++) { const x = acrossRiver(ps[i], ps[j]); if (x && (!best || x.d < best.d)) best = { ...x, A: ps[i], B: ps[j] }; }
    if (!best) continue;
    const key = [best.A.id, best.B.id].sort().join('|');
    let S = STRAITS.get(key);
    if (!S) {
      const { A, B, rv, g, d } = best, M = [(A.X + B.X) / 2, (A.Y + B.Y) / 2], v = [Math.cos(g), Math.sin(g)], n = [-v[1], v[0]];
      const off = P => (P.X - M[0]) * n[0] + (P.Y - M[1]) * n[1];   // 离江心线多远（正负是哪一岸）
      STRAITS.set(key, S = { A, B, M, v, n, d, H: 0.7 * Math.min(Math.abs(off(A)), Math.abs(off(B))), name: rv.name, part: rv.part,
        side: { [A.id]: Math.sign(off(A)), [B.id]: Math.sign(off(B)) }, scenes: [] });
    }
    S.scenes.push(s);
  }
  for (const S of STRAITS.values()) S.iv = mergeIv(S.scenes.map(s => [s.t0, s.t1]), 0.01);   // 连着几幕合成一段：换幕交叉淡化时江面不先窄后宽
  window.__straits = t => [...STRAITS.values()].map(S => ({ a: S.A.id, b: S.B.id, km: +(S.d / pxPerKm(S.A.lat)).toFixed(1), scenes: S.scenes.map(s => s.i + 1), ...(t == null ? {} : { A: +ivA(S.iv, t).toFixed(3) }) }));   // 测试、排查用（给 t 时带上这一刻江面拉宽的透明度）
  const STRAIT_AT = new Map();   // 这一帧：地名 id → 它所在的那段江面（排战船用）
  function straitsAt(t, c) { // 这一帧哪几段江面在拉宽：wz 按两地在画面上拉开多远（120 像素起、300 像素拉满），a 再乘上这几幕的透明度
    STRAIT_AT.clear();
    const out = [];
    for (const S of STRAITS.values()) {
      const A = ivA(S.iv, t), wz = sm(clamp((S.d * c.s - 120) / 180));
      if (A <= 0.003 || wz <= 0.003) continue;
      const a = wz * A, w0 = 2.4 + 1.5 * c.s, Heff = lerp(w0 / 2, Math.max(w0, 2 * S.H * c.s) / 2, a) / c.s;   // 这一帧江面半宽（和 map.js 画河的宽度一致）
      const st = { ...S, wz, a, Heff };
      out.push(st); STRAIT_AT.set(S.A.id, st); STRAIT_AT.set(S.B.id, st);
    }
    return out;
  }
  const ivA2 = (iv, t) => iv.reduce((m, [a, b]) => Math.max(m, env(t, a, b + XF, 0.8, 2 * XF)), 0);
  const ivT0 = (iv, t) => iv.reduce((m, [a]) => (a <= t + 2 * XF ? a : m), iv[0][0]);   // t 所在（或刚过去）那一段从什么时候开始：火从这一刻烧起来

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
  // 每段路画成一道弧（往行进方向的右手边拱起），同两地来回就是两道分开的弧，不会叠成一条线、一个细长三角；
  // 走完的路段这一幕里留着，下一幕淡成浅浅的足迹，再往后收起来（不然一生走过的路会在地图上越积越乱，推近时变成横穿画面的斜线）；
  // trail: "all" 的幕（结尾回顾）把全部路段依次点亮。
  const LEGS = MAP_SC.filter(s => s.map.go).map(s => ({ ...s.map.go, s }));

  const MAPI = new Map(MAP_SC.map((s, i) => [s, i]));
  const BEND = ST.routeBend ?? 0.3;   // 弧的控制点离弦中点多远（弦长的几分之几）：0 是直线，0.3 时弧顶离弦约 15%
  function arcPts(ids, c) { // 一段路（经过几个地名）在屏幕上的点：每两地之间一道二次曲线
    const Q = ids.map(id => MAP.at(id, c)), out = [Q[0]];
    out.stops = [0];   // 每一站在这串点里的位置
    for (let i = 1; i < Q.length; i++) {
      const [x0, y0] = Q[i - 1], [x1, y1] = Q[i], dx = x1 - x0, dy = y1 - y0, n = Math.max(6, Math.min(48, Math.round(Math.hypot(dx, dy) / 14)));
      const mx = (x0 + x1) / 2 - dy * BEND, my = (y0 + y1) / 2 + dx * BEND;   // 屏幕坐标 y 朝下：(−dy, dx) 是行进方向的右手边
      for (let j = 1; j <= n; j++) { const u = j / n, v = 1 - u; out.push([v * v * x0 + 2 * v * u * mx + u * u * x1, v * v * y0 + 2 * v * u * my + u * u * y1]); }
      out.stops.push(out.length - 1);
    }
    return out;
  }
  // t 时刻沿路线走了多远：剧本编译时按字幕给每一站定了到达时刻（L.at）。出发时起步、到终点时缓下来，中途各站不停
  // （速度降到零会被当成停着的东西，旁边的地名换边让路，一走又换回来，看着像闪）：穿过各站按单调三次插值，速度连续、不倒退、不冲过站。
  // 没有 at 的（goLines）整段匀着走
  function distAt(L, pts, Ls, t) {
    const tot = Ls[Ls.length - 1];
    if (!L.at) return tot * eio(clamp((t - L.a) / (L.b - L.a)));
    const T = L.at, D = pts.stops.map(i => Ls[i]), n = T.length - 1;
    if (t <= T[0]) return 0;
    if (t >= T[n]) return tot;
    const dl = [], m = [0];
    for (let k = 0; k < n; k++) dl.push((D[k + 1] - D[k]) / Math.max(1e-6, T[k + 1] - T[k]));
    for (let k = 1; k < n; k++) m.push(dl[k - 1] > 0 && dl[k] > 0 ? (dl[k - 1] + dl[k]) / 2 : 0);
    m.push(0);
    for (let k = 0; k < n; k++) { // Fritsch–Carlson：限住切线，保证单调
      if (dl[k] <= 0) { m[k] = m[k + 1] = 0; continue; }
      const a = m[k] / dl[k], b = m[k + 1] / dl[k], r = a * a + b * b;
      if (r > 9) { const q = 3 / Math.sqrt(r); m[k] = q * a * dl[k]; m[k + 1] = q * b * dl[k]; }
    }
    let k = 0; while (k < n - 1 && t >= T[k + 1]) k++;
    const h = T[k + 1] - T[k], u = (t - T[k]) / h, u2 = u * u, u3 = u2 * u;
    return (2 * u3 - 3 * u2 + 1) * D[k] + (u3 - 2 * u2 + u) * h * m[k] + (-2 * u3 + 3 * u2) * D[k + 1] + (u3 - u2) * h * m[k + 1];
  }
  function legAlpha(L, t) { // 走完以后：本幕留着 → 下一幕开头 3 秒淡成浅浅的足迹，接上从哪儿来 → 再收起
    const nx = MAP_SC[MAPI.get(L.s) + 1], e1 = L.s.t1, e2 = nx ? Math.min(nx.t1, nx.t0 + 3) : e1;
    return 1 - 0.68 * sm(ramp(t, e1, e1 + 1.2)) - 0.32 * sm(ramp(t, e2, e2 + 1.2));
  }
  const pathLen = pts => { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return L; };
  function pointAt(pts, L, d) {
    let i = 1;
    while (i < pts.length - 1 && L[i] < d) i++;
    const u = clamp((d - L[i - 1]) / Math.max(1e-9, L[i] - L[i - 1]));
    return [lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u), Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])];
  }
  function strokePath(pts, L, d, color, a, w, dashed) {   // dashed：true（12/9 的断线）或断线样式数组
    if (a <= 0.003 || d <= 0) return;
    ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    if (dashed) ctx.setLineDash(dashed === true ? [12, 9] : dashed);
    ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) { if (L[i] >= d) { const [x, y] = pointAt(pts, L, d); ctx.lineTo(x, y); break; } ctx.lineTo(pts[i][0], pts[i][1]); }
    ctx.stroke(); ctx.restore();
  }
  function personAt(t, c) { // 人物标记在 t 时刻的屏幕位置（走动时在线头上，走完停在地名标签的另一侧）
    let pos = null;
    for (const L of LEGS) {
      const pts = arcPts(L.ids, c), Ls = pathLen(pts), tot = Ls[Ls.length - 1];
      if (t <= L.a) { if (!pos) { const o = parkOff(L.ids[0], TOK_R); pos = [pts[0][0] + o[0], pts[0][1] + o[1]]; } break; }
      const [hx, hy] = pointAt(pts, Ls, distAt(L, pts, Ls, t));
      { const o0 = parkOff(L.ids[0], TOK_R), k = 1 - sm(ramp(t, L.a, L.a + 0.5)); pos = [hx + o0[0] * k, hy + o0[1] * k]; }
      if (t >= L.b - 0.5) { const o = parkOff(L.ids[L.ids.length - 1], TOK_R), k = sm(ramp(t, L.b - 0.5, L.b + 0.1)); pos = [pos[0] + o[0] * k, pos[1] + o[1] * k]; }   // 到达前半秒就往停靠位置偏
    }
    return pos;
  }
  // 结尾回顾（trail: "all"）：全部路段按走过的先后依次点亮，3 秒左右亮完
  const RECAP = MAP_SC.filter(s => s.map.trail === 'all');
  function recapA(L, t) {
    let m = 0;
    for (const s of RECAP) {
      if (L.b > s.t1) continue;
      const k = LEGS.indexOf(L), dt = Math.min(0.35, 3 / Math.max(1, LEGS.length)), t0 = s.t0 + 0.3 + k * dt;
      m = Math.max(m, sceneA(s, t) * sm(ramp(t, t0, t0 + 0.6)));
    }
    return m;
  }
  // 路线怎么走的（剧本 by，编译时按字幕猜）：画法各不相同，一眼看得出是游历、舟行、行军还是流放
  const WATER = LIGHT_THEME ? '#3D6E8C' : '#7FC4E8', WOOD = LIGHT_THEME ? '#4A3A2A' : '#C9A56A';
  const MODE = {
    walk: { dash: [0.1, 13], w: 6.5 },              // 游历：一串足迹似的墨点
    ride: { w: 4.2 },                               // 骑行：实线
    boat: { w: 4.2, wave: 1, color: WATER },        // 舟行：水色的波纹线，人物坐在小船上
    march: { w: 6, chev: 1, color: RED },           // 行军：粗线带箭头纹，线头一面小旗
    exile: { dash: [11, 7], w: 4, ticks: 1, color: COL.dim },   // 流放：灰色断线，横着几道“锁”，人物带锁链
    flee: { dash: [6, 5], w: 4.2 },                 // 避乱：急促的短断线
    summon: { w: 2.4, double: 1, color: COL.gold }, // 奉诏：双线，像官道
  };
  const offsetPts = (pts, Ls, f) => pts.map((p, i) => { // 沿法线挪开：f(i) 像素
    const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], dx = b[0] - a[0], dy = b[1] - a[1], n = Math.hypot(dx, dy) || 1, k = f(i);
    return [p[0] - (dy / n) * k, p[1] + (dx / n) * k];
  });
  function strokeLeg(pts, Ls, d, M, col, a, legacyDash) {
    if (a <= 0.003 || d <= 0) return;
    const P = M.wave ? offsetPts(pts, Ls, i => 3.2 * Math.sin((Ls[i] / 24) * Math.PI * 2)) : pts, dash = legacyDash ? true : M.dash || false;
    if (!dash) strokePath(P, Ls, d, col, a * 0.16, 13, false);   // 外面一层淡淡晕开，像墨在纸上洇开
    if (M.double) { strokePath(offsetPts(pts, Ls, () => 3.4), Ls, d, col, a, M.w, dash); strokePath(offsetPts(pts, Ls, () => -3.4), Ls, d, col, a, M.w, dash); }
    else strokePath(P, Ls, d, col, a, M.w, dash);
    for (let sd = 40; (M.chev || M.ticks) && sd < d - 16; sd += M.chev ? 64 : 34) { // 行军的箭头纹、流放的横杠
      const [x, y, g] = pointAt(pts, Ls, sd), c1 = Math.cos(g), s1 = Math.sin(g);
      if (M.chev) for (const q of [0.6, -0.6]) line(x, y, x - Math.cos(g + q) * 11, y - Math.sin(g + q) * 11, col, a, 3);
      else line(x - s1 * 7, y + c1 * 7, x + s1 * 7, y - c1 * 7, col, a, 2.5);
    }
  }
  function headGlyph(by, x, y, ang, a) { // 线头的小东西：小船、小旗、锁链
    if (a <= 0.003) return;
    ctx.save(); ctx.globalAlpha = a;
    if (by === 'boat') {
      ctx.translate(x, y + 24); if (Math.cos(ang) < 0) ctx.scale(-1, 1);
      ctx.fillStyle = WOOD; ctx.beginPath(); ctx.moveTo(-34, -5); ctx.lineTo(40, -13); ctx.quadraticCurveTo(6, 18, -34, -5); ctx.fill();   // 船身，船头翘
      ctx.strokeStyle = WATER; ctx.lineWidth = 2; ctx.globalAlpha = a * 0.7; ctx.beginPath();
      for (const [x0, y0] of [[-50, 8], [-64, 13]]) { ctx.moveTo(x0, y0); ctx.quadraticCurveTo(x0 + 6, y0 - 5, x0 + 12, y0); }   // 船尾的水纹
      ctx.stroke();
    } else if (by === 'march') {
      ctx.strokeStyle = WOOD; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(x + 24, y - 4); ctx.lineTo(x + 24, y - 58); ctx.stroke();
      ctx.fillStyle = RED; ctx.beginPath(); ctx.moveTo(x + 24, y - 58); ctx.lineTo(x + 56, y - 48); ctx.lineTo(x + 24, y - 38); ctx.fill();
    } else if (by === 'exile') {
      ctx.strokeStyle = COL.dim; ctx.lineWidth = 3;
      for (const [cx, cy] of [[x + 24, y + 22], [x + 35, y + 28]]) { ctx.beginPath(); ctx.ellipse(cx, cy, 7, 5, 0.5, 0, Math.PI * 2); ctx.stroke(); }
    }
    ctx.restore();
  }
  // 路线标签（舟行、流放……）：挂在最长那一段的弧顶外侧，躲开地名、人物标记、卡片、头像；按到站时的画面找一次位置，走着的时候显示
  const TAG_AT = new Map(), TAG_F = { size: 28, fam: FONT.serif, wt: 700 };
  function tagPlace(L, ce) {
    if (TAG_AT.has(L)) return TAG_AT.get(L);
    const pts = arcPts(L.ids, ce), Ls = pathLen(pts), st = pts.stops;
    let k = 0; for (let j = 1; j < st.length - 1; j++) if (Ls[st[j + 1]] - Ls[st[j]] > Ls[st[k + 1]] - Ls[st[k]]) k = j;
    const mid = Math.round((st[k] + st[k + 1]) / 2), [mx, my, g] = pointAt(pts, Ls, Ls[mid]), nx = -Math.sin(g), ny = Math.cos(g);   // 弧往右手边拱：外侧是 (−sin, cos)
    const w = advance(L.how, TAG_F) + 34, h = 48, te = L.b, s = L.s;
    const along = []; for (let sd = 0; sd < Ls[Ls.length - 1]; sd += 24) { const [x, y] = pointAt(pts, Ls, sd); along.push([x - TOK_R - 6, y - TOK_R - 6, 2 * TOK_R + 12, 2 * TOK_R + 12]); }   // 人物一路走过的地方也躲开
    const block = [...topBoxes(s), ...cardBoxes(s), ...tokenBoxes(te, ce), ...labelBoxes(s, ce), ...avatarBoxes(s, ce), ...along];
    const over = ([x, y]) => block.reduce((m, [bx, by, bw, bh]) => m + Math.max(0, Math.min(x + w / 2 + 12, bx + bw) - Math.max(x - w / 2 - 12, bx)) * Math.max(0, Math.min(y + h / 2 + 12, by + bh) - Math.max(y - h / 2 - 12, by)), 0);
    let best = Infinity, pick = [0, 0];
    for (const r of [64, 96, -64, 130, -96, 170, -130]) for (const u of [0, 70, -70]) {   // 离路线至少 64 像素，人物走过的地方都躲开
      const o = [nx * r + Math.cos(g) * u, ny * r + Math.sin(g) * u], v = over([mx + o[0], my + o[1]]) + 0.01 * Math.hypot(...o);
      if (v < best) { best = v; pick = o; }
    }
    const r = { k: mid, o: pick }; TAG_AT.set(L, r); return r;
  }
  function drawJourney(t, c, A) {
    if (!LEGS.length || !ST.person || A <= 0.003) return;
    const col = ST.person.color;
    for (const L of LEGS) {
      if (t <= L.a) break;
      const done = t >= L.b, la = A * Math.max(done ? legAlpha(L, t) : 1, 0.9 * recapA(L, t));
      if (la <= 0.003) continue;
      const M = MODE[L.by] || MODE.ride, lc = M.color || col;
      const pts = arcPts(L.ids, c), Ls = pathLen(pts), d = distAt(L, pts, Ls, t);
      strokeLeg(pts, Ls, d, M, lc, la, L.dashed);
      const [hx, hy, ang] = pointAt(pts, Ls, d);
      if (!done) {
        glow(hx, hy, 80, la * 0.9);
        if (d > 6 && !L.dashed && L.by !== 'boat' && !M.dash) arrow(hx - Math.cos(ang) * 10, hy - Math.sin(ang) * 10, hx, hy, lc, la, 4.2, 18);
      }
      headGlyph(L.by, ...(personAt(t, c) || [hx, hy]), ang, A * env(t, L.a, L.b + 0.4, 0.4, 0.5));   // 走着的时候跟着人物
      if (L.how && t < L.b + 2.2) { // 路线标签
        const ta = A * env(t, L.a, L.b + 1.6, 0.5, 0.6) * (1 - recapA(L, t));
        if (ta > 0.003) {
          const { k, o } = tagPlace(L, MAP.cam(L.b)), [px, py] = pts[Math.min(k, pts.length - 1)], V = MAP.VIEW, w = advance(L.how, TAG_F) + 34;
          const x = clamp(px + o[0] - w / 2, V.x0, V.x1 - w), y = clamp(py + o[1] - 24, V.y0, V.y1 - 48);
          // 底板不登记成卡片：人物标记、地名不用给它让路（登记了，走得快的人物标记离它几百像素就会淡掉）
          ctx.save(); ctx.globalAlpha = ta * THEME.panel.fillA; ctx.fillStyle = THEME.panel.fill; roundRect(x, y, w, 48, 8); ctx.fill();
          ctx.globalAlpha = ta * THEME.panel.strokeA; ctx.strokeStyle = THEME.panel.stroke; ctx.lineWidth = THEME.panel.lw; ctx.stroke(); ctx.restore();
          txt(L.how, x + w / 2, y + 34, { ...TAG_F, color: L.by === 'boat' && LIGHT_THEME ? '#2B5470' : lc, align: 'center', a: ta, role: 'map', group: 'tag-' + L.how, bg: PANEL_BG });   // 字用深一点的水色，对比度够；算地图上的字（人物标记不用给它让路）
        }
      }
      (L.at || [L.a, L.b]).forEach((ta, j) => { if (j && t >= ta && t < ta + 1.4) { const [ex, ey] = pts[pts.stops[L.at ? j : pts.stops.length - 1]]; pulse(ex, ey, t, ta, A, col, 10, 46, 1.2); } });   // 每到一站，落脚处荡开一圈
    }
    const pos = personAt(t, c);
    if (!pos) return;
    const q = personAt(t - 1 / TL.fps, MAP.prevCam(t, c)) || pos;   // 上一帧在哪：给自动避让算速度（和地名一样按一帧算，口径一致）
    MAP.token(ST.person.token, pos[0], pos[1], col, A, TOK_R, { pri: 3, v: [pos[0] - q[0], pos[1] - q[1]], img: AVATAR, fx: ST.person.avatarFx, fy: ST.person.avatarFy });
    if (AVATAR_AI) { const a1 = A * env(t, FIRST_T, FIRST_T + 4, 0.4, 0.6), w = advance('AI 想象', { size: 28, wt: 600 }) + 28; if (a1 > 0.003) aiTag(pos[0] + TOK_R + 22 + w, pos[1] - 37, a1, 'AI 想象'); }
  }

  /* ───────── 战役：行军、驻军、事件 ───────── */
  // 同一幕里停在同一个地方的几支军队：第一支停在标签对面，第二、三支停到另外两边，不叠成一个
  const parkSlots = (id, r, s) => { const [ox, oy] = parkOff(id, r, s); return [[ox, oy], ox ? [0, -Math.abs(ox)] : [-Math.abs(oy), 0], ox ? [0, Math.abs(ox)] : [Math.abs(oy), 0]]; };
  // 将旗：插在地名标签的另一侧；同一处的几面旗并排（标签在上下时左右排开，标签在左右时往外排），旗顶对齐
  // 将旗的停靠位置：标签在上（下）时在点的下（上）方排一排，最多 5 个：正中、往画面中间一侧、另一侧、再往外两个；标签在左右时在另一侧往外排三个
  const bannerSpots = (id, name, s) => {
    const [hw, hh] = MAP.bannerHalf(name), [dx, dy, al] = labelOf(id, s), step = 2 * hw + 8;
    if (al !== 'center' && Math.abs(dx) >= Math.abs(dy)) { const sx = al === 'left' ? -1 : 1, x = sx * (hw + 20); return [[x, 0], [x + sx * step, 0], [x + 2 * sx * step, 0]]; }
    const y = dy <= 0 ? hh + 14 : -(hh + 14), toC = MAP.at(id, MAP.cam(s.t1 - 0.3))[0] > W / 2 ? -1 : 1;   // 第二面旗往画面中间那一侧插，靠边的地名不把旗插出画
    return [[0, y], [toC * step, y], [-toC * step, y], [2 * toC * step, y], [-2 * toC * step, y]];
  };
  for (const s of MAP_SC) {
    const ce = MAP.cam(s.t1 - 0.3), cnt = new Map(), taken = new Map();
    const circleSlot = id => { const k = cnt.get(id) || 0; cnt.set(id, k + 1); return parkSlots(id, 24, s)[k % 3]; };   // 圆圈标记（一个字、头像）照旧
    const free = (id, o, hw, hh) => !(taken.get(id) || []).some(([x, y, w2, h2]) => Math.abs(x - o[0]) < hw + w2 + 4 && Math.abs(y - o[1]) < hh + h2 + 2);
    const occupy = (id, o, hw, hh) => { if (!taken.has(id)) taken.set(id, []); taken.get(id).push([o[0], o[1], hw, hh]); };
    // 一面将旗停在哪：先到的停正中；后到的在空位里挑它来的那一侧（不从停着的旗身上横穿过去）；extra：副将旗并排在哪一侧（±1）
    const bannerAt = (id, b, from, extra) => {
      const [hw, hh] = MAP.bannerHalf(b), spots = bannerSpots(id, b, s), step = 2 * hw + 8, had = (taken.get(id) || []).length;
      const ok = spots.filter(o => free(id, o, hw, hh) && (!extra || free(id, [o[0] + extra * step, o[1]], hw, hh)));
      let pick = ok[0] || spots[had % spots.length];
      if (ok.length > 1 && had && from) { let bv = -Infinity; for (const o of ok) { const v = -(o[0] * from[0] + o[1] * from[1]) / (Math.hypot(o[0], o[1]) || 1); if (v > bv) { bv = v; pick = o; } } }
      occupy(id, pick, hw, hh); if (extra) occupy(id, [pick[0] + extra * step, pick[1]], hw, hh);
      return pick;
    };
    const approach = mv => { // 最后一段路从哪个方向来（屏幕上的单位向量，指向终点）
      const ids = mv.path.map(([, id]) => id), via = viaOf(mv), lv = via && via[ids.length - 2], end = MAP.at(ids[ids.length - 1], ce);
      const from = lv && lv.length > 3 ? MAP.toScr(...lv[Math.max(0, lv.length - 8)], ce) : MAP.at(ids[ids.length - 2], ce);
      const dx = end[0] - from[0], dy = end[1] - from[1], n = Math.hypot(dx, dy) || 1;
      return [dx / n, dy / n];
    };
    s.park = { moves: [], units: [], dir2: (s.map.moves || []).map(mv => (mv.banner2 && MAP.at(mv.path[mv.path.length - 1][1], ce)[0] > W / 2 ? -1 : 1)) };   // 副将的旗往画面中间那一侧插
    // 先分行军（按剧本顺序），再分驻军；剧本写了 park 就停在那儿（也算占了位置）
    const items = [...(s.map.moves || []).map((mv, k) => ({ kind: 'moves', k, id: mv.path[mv.path.length - 1][1], b: mv.banner, fixed: mv.park, mv })),
      ...(s.map.units || []).map((u, k) => ({ kind: 'units', k, id: u.at, b: u.banner, fixed: u.park }))];
    for (const it of items) {
      const extra = it.mv && it.mv.banner2 ? s.park.dir2[it.k] : 0;
      if (it.fixed) { s.park[it.kind][it.k] = it.fixed; if (it.b) occupy(it.id, it.fixed, ...MAP.bannerHalf(it.b)); continue; }
      s.park[it.kind][it.k] = it.b ? bannerAt(it.id, it.b, it.mv ? approach(it.mv) : null, extra) : circleSlot(it.id);
    }
    s.park.start = (s.map.moves || []).map(mv => startSlot(mv, s));
  }
  // 出发的位置：出发地有别的旗、头像停着时，先站在旁边空着、朝着要去的方向的位置（不压别人、不压地名），起步后半秒内并到路线上；
  // 没人停着就从地名圆点上出发（以前从圆点出发时，会压住停在那儿的旗，那面旗一帧之内被淡掉）
  function startSlot(mv, s) {
    if (!mv.banner && !mv.avatar) return null;
    const id = mv.path[0][1], t0 = mv.path[0][0], c = MAP.cam(t0), occ = [];
    (s.map.units || []).forEach((u, j) => { if (u.at === id && u.a <= t0 + 0.5 && u.b >= t0) occ.push([s.park.units[j], u.banner]); });
    (s.map.moves || []).forEach((m2, j) => { const e = m2.path[m2.path.length - 1]; if (m2 !== mv && e[1] === id && e[0] <= t0 + 0.5 && m2.until >= t0) occ.push([s.park.moves[j], m2.banner]); });
    if (!occ.length) return null;
    const [hw, hh] = mv.banner ? MAP.bannerHalf(mv.banner) : [32, 32], step = 2 * hw + 8, gy = hh + 14, gx = hw + 20;
    const cands = [[0, gy], [0, -gy], [gx, 0], [-gx, 0], [step, gy], [-step, gy], [step, -gy], [-step, -gy], [gx + step, 0], [-gx - step, 0]];
    const box = ([x, y], w2, h2) => [x - w2, y - h2, 2 * w2, 2 * h2], hit = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
    const [lx, ly, al] = labelOf(id, s), lw = [...MAP.P[id].name].length * 36, lab = [al === 'center' ? lx - lw / 2 : al === 'right' ? lx - lw : lx, ly - 34, lw, 44];
    const via = viaOf(mv), nx = via && via[0] ? via[0][Math.min(6, via[0].length - 1)] : null;
    const [x0, y0] = MAP.at(id, c), [x1, y1] = nx ? MAP.toScr(nx[0], nx[1], c) : MAP.at(mv.path[1][1], c), dl = Math.hypot(x1 - x0, y1 - y0) || 1;
    let best = null, bv = -Infinity;
    for (const o of cands) {
      const b = box(o, hw + 4, hh + 4);
      if (hit(b, lab) || occ.some(([q, bn]) => { const [w2, h2] = bn ? MAP.bannerHalf(bn) : [30, 30]; return hit(b, box(q, w2 + 4, h2 + 4)); })) continue;
      const v = (o[0] * (x1 - x0) + o[1] * (y1 - y0)) / dl / Math.hypot(o[0], o[1]);   // 朝着要去的方向
      if (v > bv) { bv = v; best = o; }
    }
    return best;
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
        MAP.march(t, c, { ch: mv.ch, ch2: mv.ch2, color: mv.color, path: mv.path, until: mv.until, dashed: mv.dashed, keep: mv.keep || 0, comet: 90, glow: 10, a: A, park, img: IMG[mv.avatar], img2: IMG[mv.avatar2], banner: mv.banner, banner2: mv.banner2, dir2: s.park.dir2[k], park0: s.park.start[k], via: viaOf(mv) });
        if (mv.dies) { const [x, y] = MAP.at(end, c); pulse(x + park[0], y + park[1], t, mv.dies, A, RED, 22, 74, 1.4); }   // 走到之后倒下
      }
      for (const [k, u] of (m.units || []).entries()) {
        const ua = A * env(t, u.a, u.b + XF, 0.4, 2 * XF) * (u.dies ? 1 - sm(ramp(t, u.dies, u.dies + 0.6)) : 1);
        const [x, y] = MAP.at(u.at, c), o = s.park.units[k], [qx, qy] = MAP.at(u.at, MAP.prevCam(t, c));
        if (u.dies) pulse(x + o[0], y + o[1], t, u.dies, A, RED, 22, 74, 1.4);
        if (ua > 0.003) MAP.token(u.ch, x + o[0], y + o[1], u.color, ua, u.avatar ? 32 : 24, { v: [x - qx, y - qy], img: IMG[u.avatar], banner: u.banner });
      }
    }
  }
  // 顶上的年份框、左上角的图例占着的地方
  // 图例在左上角；这一幕的卡片放在左边时挪到右上角，不压住卡片
  const legendRight = s => !!(s && s.card && s.card.side === 'left');
  const legendBox = right => { const w = 300, h = 28 + Object.keys(ST.sides || {}).length * 42; return [right ? LAYOUT.safe.x1 - 20 - w : LAYOUT.safe.x0 + 20, 40, w, h]; };
  const topBoxes = s => [...(YRS.length ? [[W / 2 - 270, 26, 540, 120]] : []),
    ...(ST.kind === 'battle' && Object.keys(ST.sides || {}).length > 1 ? [legendBox(legendRight(s))].map(([x, y, w, h]) => [x - 10, y - 10, w + 20, h + 20]) : [])];
  // t 时刻停着的人物、军队标记（走在路上的不算：过一会儿就走开了）
  function tokenBoxes(t, c) {
    const out = [], box = (x, y, b) => { if (!b) return [x - 30, y - 30, 60, 60]; const [hw, hh] = MAP.bannerHalf(b); return [x - hw - 4, y - hh - 4, 2 * hw + 8, 2 * hh + 8]; };   // 将旗按旗的大小
    if (LEGS.length && ST.person) { const p = personAt(t, c); if (p) out.push([p[0] - TOK_R - 4, p[1] - TOK_R - 4, 2 * TOK_R + 8, 2 * TOK_R + 8]); }
    for (const s of MAP_SC) {
      if (t < s.t0 - XF || t > s.t1 + XF) continue;
      for (const [k, mv] of (s.map.moves || []).entries()) {
        const [ta, end] = mv.path[mv.path.length - 1];
        if (t >= ta && t <= mv.until) { const [x, y] = MAP.at(end, c), o = s.park.moves[k]; out.push(box(x + o[0], y + o[1], mv.banner)); if (mv.banner2) out.push(box(x + o[0] + 52 * s.park.dir2[k], y + o[1], mv.banner2)); }
      }
      for (const [k, u] of (s.map.units || []).entries()) if (t >= u.a && t <= u.b) { const [x, y] = MAP.at(u.at, c), o = s.park.units[k]; out.push(box(x + o[0], y + o[1], u.banner)); }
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
      const block = [...topBoxes(s), ...cardBoxes(s), ...tokenBoxes(te, ce), ...labelBoxes(s, ce), ...avatarBoxes(s, ce), ...moveBoxes(s, ce), ...placed];
      const over = ([x, y]) => block.reduce((m, [bx, by, bw, bh]) => m + Math.max(0, Math.min(x + w, bx + bw) - Math.max(x, bx)) * Math.max(0, Math.min(y + h, by + bh) - Math.max(y, by)), 0);
      let best = Infinity, pick = near[0], far = false;
      for (const [i, cd] of [...near, ...out].entries()) { const o = over(rect(cd)); if (o < best - 1e-6) { best = o; pick = cd; far = i >= near.length; } if (best <= 0) break; }
      placed.push(rect(pick)); NOTE_AT.set(e.n, { o: pick, far });
    }
  }
  function notePlace(n, s) { if (!NOTE_AT.has(n)) placeNotes(s); return NOTE_AT.get(n); }
  // 这一幕军队要走的路（每 20 像素一个方块）：小注别压在路上，不然军队标记走到那儿会被小注挡住、淡掉
  function moveBoxes(s, c) {
    const out = [];
    for (const mv of s.map.moves || []) {
      const ids = mv.path.map(([, id]) => id), via = viaOf(mv);
      ids.slice(1).forEach((id, k) => {
        const pts = via && via[k] ? via[k].map(([X, Y]) => MAP.toScr(X, Y, c)) : [MAP.at(ids[k], c), MAP.at(id, c)];
        for (let i = 1; i < pts.length; i++) {
          const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], n = Math.max(1, Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 20));
          for (let j = 0; j < n; j++) { const x = lerp(x0, x1, j / n), y = lerp(y0, y1, j / n); out.push([x - 26, y - 26, 52, 52]); }
        }
      });
    }
    return out;
  }

  // 头像：人物出场、相逢时，地名旁边弹出一个圆形头像，下面写名字。按这一幕最后的画面找空地方放一次，整幕不动：
  // 绕着地名八个方向、三档远近试，挑压住年份框、卡片、人物标记、地名和别的头像最少的位置，细线连回地名。小注会躲开头像
  const AV_R = 76, AV_H = 2 * AV_R + 62, AV_AT = new Map();
  function placeAvatars(s) {
    const V = MAP.VIEW, placed = [];
    for (const av of s.avatars || []) {
      const te = Math.max(av.t, s.t1 - 0.5), ce = MAP.cam(te), [px, py] = MAP.at(av.at, ce), hw = avHalfW(av);   // 名字比头像宽时按名字牌算
      const box = ([dx, dy]) => { const cx = clamp(px + dx, V.x0 + hw + 8, V.x1 - hw - 8), cy = clamp(py + dy, V.y0 + AV_R + 8, V.y1 - AV_H + AV_R - 8); return [cx - hw - 8, cy - AV_R - 8, 2 * hw + 16, AV_H + 8, cx - px, cy - py]; };
      const ov = (b, list) => list.reduce((m, [bx, by, bw, bh]) => m + Math.max(0, Math.min(b[0] + b[2], bx + bw) - Math.max(b[0], bx)) * Math.max(0, Math.min(b[1] + b[3], by + bh) - Math.max(b[1], by)), 0);
      const pad = ([x, y, w, h], m) => [x - m, y - m, w + 2 * m, h + 2 * m];   // 地名离卡片、图片不到 8 像素就会让开：留足空隙
      const soft = [...topBoxes(s), ...cardBoxes(s), ...placed], hard = [...tokenBoxes(te, ce), ...labelBoxes(s, ce), ...altLabelBox(av.at, s, ce)].map(b => pad(b, 18));
      const over = b => ov(b, soft) + 4 * ov(b, hard);   // 压到地名（两侧都算：地名被挤开会换到另一侧）、人物标记罚得重
      let best = Infinity, pick = null;
      for (const k of [1, 1.45, 1.9, 2.4]) for (const i of [0, 4, 1, 7, 3, 5, 2, 6]) {   // 先试右、左，再试斜着、上下
        const a = (i * Math.PI) / 4, b = box([Math.cos(a) * (AV_R + 70) * k, Math.sin(a) * (AV_R + 70) * k - 20]), o = over(b) + 0.01 * Math.hypot(b[4], b[5]);
        if (o < best) { best = o; pick = b; }
      }
      placed.push(pick.slice(0, 4)); AV_AT.set(av, [pick[4], pick[5]]);
    }
  }
  function altLabelBox(id, s, c) { // 地名标签换到另一侧时占的地方
    const p = MAP.P[id];
    if (!p || p.kind === 'feature') return [];
    const [x, y] = MAP.at(id, c), [dx, dy, al] = labelOf(id, s), lw = [...p.name].length * 36;
    const [ax, ay, aal] = al === 'left' ? [-dx, dy, 'right'] : al === 'right' ? [-dx, dy, 'left'] : [dx, dy < 0 ? 40 : -18, 'center'];
    const lx = aal === 'center' ? x + ax - lw / 2 : aal === 'right' ? x + ax - lw : x + ax;
    return [[lx, y + ay - 34, lw, 44]];
  }
  const avHalfW = av => Math.max(AV_R, (advance(av.name, { size: 30, fam: FONT.serif, wt: 700 }) + 34) / 2);   // 头像连名字牌的半宽
  function avatarBoxes(s, c) { // 这一幕的头像占着的地方（小注躲开）
    return (s.avatars || []).map(av => { if (!AV_AT.has(av)) placeAvatars(s); const [px, py] = MAP.at(av.at, c), [ox, oy] = AV_AT.get(av), hw = avHalfW(av); return [px + ox - hw - 8, py + oy - AV_R - 8, 2 * hw + 16, AV_H + 8]; });
  }
  function drawAvatars(t, c, A) {
    for (const s of MAP_SC) for (const av of s.avatars || []) {
      const t0 = Math.max(av.t, (s.settle ?? s.t0) + 0.1), a = A * env(t, t0, (av.until ?? s.t1) + XF, 0.5, 2 * XF);   // 镜头推到位了再出来
      if (a <= 0.003) continue;
      if (!AV_AT.has(av)) placeAvatars(s);
      const V = MAP.VIEW, [px, py] = MAP.at(av.at, c), [ox0, oy0] = AV_AT.get(av), hw = avHalfW(av);
      const cx = clamp(px + ox0, V.x0 + hw + 8, V.x1 - hw - 8), cy = clamp(py + oy0, V.y0 + AV_R + 8, V.y1 - AV_H + AV_R - 8), ox = cx - px, oy = cy - py;
      const R = AV_R * lerp(0.86, 1, eo(ramp(t, t0, t0 + 0.5))), d = Math.hypot(ox, oy) || 1;
      line(px + (ox / d) * 10, py + (oy / d) * 10, cx - (ox / d) * (R + 6), cy - (oy / d) * (R + 6), COL.dim, a * 0.6, 1.5);   // 细线连回地名
      ctx.save(); ctx.globalAlpha = a * 0.96; ctx.fillStyle = PANEL_BG; ctx.beginPath(); ctx.arc(cx, cy, R + 6, 0, Math.PI * 2); ctx.fill(); ctx.restore();
      ctx.save(); ctx.beginPath(); ctx.arc(cx, cy, R, 0, Math.PI * 2); ctx.clip();
      drawCover(IMG[av.image], a, { x: cx - R, y: cy - R, w: 2 * R, h: 2 * R, zoom: av.zoom ?? 1, fx: av.fx ?? 0.5, fy: av.fy ?? 0.4, aiTag: false });   // AI 标签画在圆外面（裁进圆里就看不见了）
      ctx.restore();
      ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = LIGHT_THEME ? 'rgba(80,60,40,0.75)' : COL.gold; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.arc(cx, cy, R + 1, 0, Math.PI * 2); ctx.stroke(); ctx.restore();
      const f = { size: 30, fam: FONT.serif, wt: 700 }, w = advance(av.name, f) + 34, y = cy + R + 12;
      panel(cx - w / 2, y, w, 46, a, { r: 8, s: `头像「${av.name}」` });
      txt(av.name, cx, y + 33, { ...f, color: COL.ink, align: 'center', a, role: 'label', bg: PANEL_BG });
      shape('panel', cx - R, cy - R, 2 * R, 2 * R, 0, a, { s: `头像「${av.name}」` });   // 地名、人物标记让开它
      if (av.aiTag) aiTag(cx + R, cy + R - 66, a, av.aiTag);
    }
  }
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
  // 州名、势力名：淡淡的大字铺在那一带（只是字，不画边界、不涂疆域）
  function drawRegions(t, c, A) {
    for (const G of REGIONS.values()) {
      const a = A * ivA2(G.iv, t);
      if (a <= 0.003) continue;
      const [x, y] = MAP.at(G.at, c), n = [...G.name].length;
      txt(G.name, x + (G.dx || 0), y + (G.dy || 0), { size: 84, fam: FONT.serif, wt: 700, ls: n <= 2 ? 40 : 22, color: G.color || COL.ink, align: 'center', a: a * (LIGHT_THEME ? 0.2 : 0.24), role: 'decor' });
    }
  }
  // 地形区域：一片淡色 + 纹样（沼泽的水草、山地的山形、林地的小树……）。纹样的点撒在世界坐标里；镜头拉远时只留一部分（屏幕上约 40 像素一个），推近时慢慢多出来，不跳
  function drawTerrain(t, c, A) {
    for (const T of TERR.values()) {
      const a = A * ivA2(T.iv, t);
      if (a <= 0.003) continue;
      const [cx, cy] = MAP.toScr(T.X, T.Y, c), Rs = T.R * c.s;
      if (cx + 1.6 * Rs * T.k < 0 || cx - 1.6 * Rs * T.k > W || cy + 1.6 * Rs < 0 || cy - 1.6 * Rs > H) continue;
      const [fr, fg, fb] = T.st.fill, path = new Path2D();
      T.ring.forEach(([X, Y], i) => { const [x, y] = MAP.toScr(X, Y, c); i ? path.lineTo(x, y) : path.moveTo(x, y); });
      path.closePath();
      ctx.save(); ctx.globalAlpha = a; ctx.clip(path); ctx.translate(cx, cy); ctx.scale(T.k, 1 / T.k);
      const gr = ctx.createRadialGradient(0, 0, 0, 0, 0, 1.25 * Rs);
      gr.addColorStop(0, `rgba(${fr},${fg},${fb},0.30)`); gr.addColorStop(0.6, `rgba(${fr},${fg},${fb},0.22)`); gr.addColorStop(1, `rgba(${fr},${fg},${fb},0)`);
      ctx.fillStyle = gr; ctx.fillRect(-1.6 * Rs, -1.6 * Rs, 3.2 * Rs, 3.2 * Rs);
      ctx.restore();
      const q = clamp((T.g * c.s / 40) ** 2);
      ctx.save(); ctx.strokeStyle = T.st.ink; ctx.fillStyle = T.st.ink; ctx.lineWidth = 1.6; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
      for (const [X, Y, u, e, v] of T.dots) {
        const da = a * 0.55 * sm(clamp((q - u) / 0.12)) * (1 - sm(clamp((e - 0.6) / 0.32)));
        if (da <= 0.01) continue;
        const [x, y] = MAP.toScr(X, Y, c);
        if (x < -20 || x > W + 20 || y < -20 || y > H + 20) continue;
        ctx.globalAlpha = da; terrSym(T.type, x, y, v, t);
      }
      ctx.restore();
    }
  }
  function terrSym(type, x, y, v, t) {
    ctx.beginPath();
    if (type === 'marsh') { ctx.moveTo(x - 9, y); ctx.lineTo(x + 9, y); ctx.moveTo(x - 5, y - 1); ctx.lineTo(x - 7, y - 8); ctx.moveTo(x, y - 1); ctx.lineTo(x, y - 10); ctx.moveTo(x + 5, y - 1); ctx.lineTo(x + 7, y - 8); }   // 沼泽：一道水线上几根水草
    else if (type === 'mountain') { ctx.moveTo(x - 10, y + 4); ctx.lineTo(x - 2, y - 6); ctx.lineTo(x + 3, y); ctx.lineTo(x + 6, y - 3); ctx.lineTo(x + 11, y + 4); }   // 山地：山形
    else if (type === 'forest') { ctx.arc(x, y - 5, 5, 0, Math.PI * 2); ctx.moveTo(x, y); ctx.lineTo(x, y + 6); }   // 林地：小树
    else if (type === 'water') { const o = Math.sin(t * 1.2 + v * 6) * 2; ctx.moveTo(x - 10 + o, y); ctx.quadraticCurveTo(x - 5 + o, y - 4, x + o, y); ctx.quadraticCurveTo(x + 5 + o, y + 4, x + 10 + o, y); }   // 水泽：水纹，轻轻荡
    else if (type === 'desert') { for (const [dx, dy] of [[-5, 0], [3, -3], [5, 4]]) { ctx.moveTo(x + dx + 1.4, y + dy); ctx.arc(x + dx, y + dy, 1.4, 0, Math.PI * 2); } ctx.fill(); return; }   // 沙漠：几粒沙
    else { ctx.moveTo(x - 6, y); ctx.lineTo(x - 4, y - 5); ctx.moveTo(x + 2, y); ctx.lineTo(x + 4, y - 5); }   // 平原：几根草
    ctx.stroke();
  }
  // 战场标记：战船（沿河排开，铁索连环时用链子连起来）、火攻（同一处有战船就烧船，一条接一条烧起来）、营寨、伏兵、水淹、交战
  function markPts(K, c) { // 这处标记画在屏幕上哪几个点：沿河的按河的走向每隔 36 像素一个、两排错开；不在河边的围着地名
    const n = K.n;
    if (K.rv) {
      const pts = Array.from({ length: n }, (_, i) => { const [X, Y, g] = K.rv.L.point(K.rv.s + (i - (n - 1) / 2) * (32 / c.s)), [x, y] = MAP.toScr(X, Y, c), o = K.bank * (5 + (i % 2) * 9); return [x - Math.sin(g) * o, y + Math.cos(g) * o, g]; });
      const S = STRAIT_AT.get(K.at);
      if (!S) return pts;
      // 隔江相对、江面拉宽时：船排到这个地方那一岸的水边（按镜头远近从原来的位置平滑挪过去）
      const sd = S.side[K.at], g = Math.atan2(S.v[1], S.v[0]);
      return pts.map(([x, y, g0], i) => {
        const u = (i - (n - 1) / 2) * (32 / c.s), off = sd * (S.Heff - (8 + (i % 2) * 14) / c.s), [sx, sy] = MAP.toScr(S.M[0] + S.v[0] * u + S.n[0] * off, S.M[1] + S.v[1] * u + S.n[1] * off, c);
        return [lerp(x, sx, S.a), lerp(y, sy, S.a), S.a > 0.5 ? g : g0];
      });
    }
    const [x, y] = MAP.toScr(K.X, K.Y, c);
    return Array.from({ length: n }, (_, i) => { const g = (i / n) * Math.PI * 2 + 0.4; return [x + Math.cos(g) * 28, y + Math.sin(g) * 14, 0]; });
  }
  const SMOKE = LIGHT_THEME ? [70, 62, 56] : [170, 165, 160];
  function boat(x, y, g, color, a, burnt) { // 一条战船：船身、桅杆、阵营色的帆（船头朝着河的流向）
    ctx.save(); ctx.translate(x, y); ctx.scale(Math.cos(g) < 0 ? -1.25 : 1.25, 1.25); ctx.globalAlpha = a;
    ctx.fillStyle = mixHex(WOOD, '#17110C', burnt); ctx.beginPath(); ctx.moveTo(-16, -3); ctx.lineTo(16, -5); ctx.quadraticCurveTo(12, 6, 0, 6); ctx.quadraticCurveTo(-12, 6, -16, -3); ctx.fill();
    ctx.strokeStyle = mixHex(WOOD, '#17110C', burnt); ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(-1, -3); ctx.lineTo(-1, -21); ctx.stroke();
    if (burnt < 0.85) { ctx.globalAlpha = a * (1 - burnt); ctx.fillStyle = color; ctx.beginPath(); ctx.moveTo(-1, -20); ctx.lineTo(10, -16); ctx.lineTo(10, -6); ctx.lineTo(-1, -5); ctx.closePath(); ctx.fill(); }
    ctx.restore();
  }
  function flame(x, y, h, t, ph, a) { // 一簇火苗：底宽、往上收尖，忽高忽低、左右晃
    if (h < 1 || a <= 0.003) return;
    const k = 0.82 + 0.2 * Math.sin(t * 9 + ph) + 0.1 * Math.sin(t * 15.3 + ph * 2.1), hh = h * k, sw = Math.sin(t * 5 + ph) * h * 0.1;
    const gr = ctx.createLinearGradient(x, y, x, y - hh);
    gr.addColorStop(0, 'rgba(150,30,18,0.95)'); gr.addColorStop(0.35, 'rgba(226,88,28,0.95)'); gr.addColorStop(0.75, 'rgba(255,178,60,0.92)'); gr.addColorStop(1, 'rgba(255,226,140,0.7)');
    ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = gr; ctx.beginPath();
    ctx.moveTo(x - h * 0.3, y); ctx.quadraticCurveTo(x - h * 0.38, y - hh * 0.45, x + sw, y - hh); ctx.quadraticCurveTo(x + h * 0.38, y - hh * 0.45, x + h * 0.3, y); ctx.closePath(); ctx.fill(); ctx.restore();
  }
  function smoke(x, y, t, i, a) { // 往上飘、慢慢散开的烟
    for (let j = 0; j < 3; j++) {
      const p = ((t * 0.32 + i * 0.37 + j / 3) % 1 + 1) % 1, sa = a * 0.24 * (1 - p) * sm(clamp(p / 0.15));
      if (sa <= 0.004) continue;
      ctx.save(); ctx.globalAlpha = sa; ctx.fillStyle = `rgb(${SMOKE.join(',')})`; ctx.beginPath(); ctx.arc(x + Math.sin(p * 3 + i) * 6 + p * 16, y - p * 74, 6 + 16 * p, 0, Math.PI * 2); ctx.fill(); ctx.restore();
    }
  }
  function markLabels(c) { // 船队的字跟着船队：写在下游那一头再往外一点（船距按屏幕像素算，推拉镜头时船队在河上的长度会变）
    for (const K of MARKS.values()) {
      if (!K.labelId) continue;
      const S = K.type === 'fire' ? MARKS.get(`ships|${K.at}`) || K : K, n = S.n, sp = 32 / c.s, ext = ((n - 1) / 2) * sp + (36 + advance(MAP.P[K.labelId].name, { size: 28, fam: FONT.serif, wt: 700 }) / 2) / c.s, end = S.rv.s + ext;
      let [X, Y] = S.rv.L.point(Math.min(S.rv.L.total, end));
      const St = STRAIT_AT.get(K.at);
      if (St) { const off = St.side[K.at] * (St.Heff - 14 / c.s); X = lerp(X, St.M[0] + St.v[0] * ext + St.n[0] * off, St.a); Y = lerp(Y, St.M[1] + St.v[1] * ext + St.n[1] * off, St.a); }   // 江面拉宽时跟着船挪到那一岸
      Object.assign(MAP.P[K.labelId], { X, Y });
    }
  }
  function drawMarks(t, c, A) {
    for (const K of MARKS.values()) {
      const a = A * ivA2(K.iv, t);
      if (a <= 0.003) continue;
      const pts = markPts(K, c), [mx, my] = MAP.toScr(K.X, K.Y, c);
      if (mx < -300 || mx > W + 300 || my < -300 || my > H + 300) continue;
      if (K.type === 'ships') {
        const F = MARKS.get(`fire|${K.at}`);
        if (K.chained) for (let i = 1; i < pts.length; i++) line(pts[i - 1][0], pts[i - 1][1] + 1, pts[i][0], pts[i][1] + 1, LIGHT_THEME ? '#2A2420' : '#BBB2A6', a * 0.85, 2.2, [4, 3]);   // 铁索连环
        const f0 = F && ivA2(F.iv, t) > 0.003 ? ivT0(F.iv, t) : null;
        pts.forEach(([x, y, g], i) => boat(x, y + Math.sin(t * 1.8 + i * 1.3) * 1.2, g, K.color, a, f0 !== null ? 0.9 * clamp((t - f0 - i * 0.22) / 3) : 0));
      } else if (K.type === 'fire') {
        const S = MARKS.get(`ships|${K.at}`), on = S && ivA2(S.iv, t) > 0.003 ? markPts(S, c) : pts, f0 = ivT0(K.iv, t), u0 = eo(ramp(t, f0, f0 + 1.4));
        const gx = on.reduce((m, p) => m + p[0], 0) / on.length, gy = on.reduce((m, p) => m + p[1], 0) / on.length;   // 火光罩在烧着的船上（江面拉宽时船挪到了岸边）
        ctx.save(); // 火光映红一片
        const gr = ctx.createRadialGradient(gx, gy - 10, 0, gx, gy - 10, 150);
        gr.addColorStop(0, `rgba(255,120,40,${LIGHT_THEME ? 0.34 : 0.5})`); gr.addColorStop(1, 'rgba(255,120,40,0)');
        ctx.globalAlpha = a * u0 * (0.85 + 0.15 * Math.sin(t * 7)); if (!LIGHT_THEME) ctx.globalCompositeOperation = 'lighter';
        ctx.fillStyle = gr; ctx.fillRect(gx - 150, gy - 160, 300, 300); ctx.restore();
        on.forEach(([x, y], i) => {
          const t0 = f0 + i * 0.22, u = eo(ramp(t, t0, t0 + 0.9));
          if (u <= 0) return;
          smoke(x, y - 26 * u, t, i, a * u);
          flame(x - 8, y + 2, 22 * u, t, i * 1.7 + 2, a * 0.9); flame(x + 8, y + 2, 24 * u, t, i * 1.7 + 4, a * 0.9); flame(x, y + 3, 34 * u, t, i * 1.7, a);
        });
      } else if (K.type === 'camp') { // 营寨：一圈尖头木栅，中间一面阵营色小旗
        const r = K.r || 24;
        ctx.save(); ctx.globalAlpha = a * 0.16; ctx.fillStyle = K.color; ctx.beginPath(); ctx.ellipse(mx, my, r, r * 0.62, 0, 0, Math.PI * 2); ctx.fill();
        ctx.globalAlpha = a; ctx.strokeStyle = WOOD; ctx.lineWidth = 2.2; ctx.lineCap = 'round'; ctx.beginPath();
        for (let i = 0; i < 18; i++) { const g = (i / 18) * Math.PI * 2, px = mx + Math.cos(g) * r, py = my + Math.sin(g) * r * 0.62; ctx.moveTo(px, py + 4); ctx.lineTo(px, py - 6); }
        ctx.moveTo(mx, my + 2); ctx.lineTo(mx, my - 26); ctx.stroke();
        ctx.fillStyle = K.color; ctx.beginPath(); ctx.moveTo(mx, my - 26); ctx.lineTo(mx + 17, my - 21); ctx.lineTo(mx, my - 16); ctx.fill(); ctx.restore();
      } else if (K.type === 'ambush') { // 伏兵：虚线圈里几面小旗，忽隐忽现
        const r = K.r || 26, k = 0.6 + 0.25 * Math.sin(t * 2.2);
        ctx.save(); ctx.globalAlpha = a * k; ctx.strokeStyle = K.color; ctx.lineWidth = 2; ctx.setLineDash([5, 5]); ctx.beginPath(); ctx.ellipse(mx, my, r, r * 0.7, 0, 0, Math.PI * 2); ctx.stroke(); ctx.setLineDash([]);
        for (const [dx, dy] of [[-11, 4], [0, -6], [11, 4]]) { ctx.strokeStyle = WOOD; ctx.beginPath(); ctx.moveTo(mx + dx, my + dy + 6); ctx.lineTo(mx + dx, my + dy - 12); ctx.stroke(); ctx.fillStyle = K.color; ctx.beginPath(); ctx.moveTo(mx + dx, my + dy - 12); ctx.lineTo(mx + dx + 9, my + dy - 9); ctx.lineTo(mx + dx, my + dy - 6); ctx.fill(); }
        ctx.restore();
      } else if (K.type === 'flood') { // 水淹：一片水纹，一排排涌过来
        const r = K.r || 40;
        ctx.save(); ctx.globalAlpha = a * 0.22; ctx.fillStyle = WATER; ctx.beginPath(); ctx.ellipse(mx, my, r * 1.3, r * 0.8, 0, 0, Math.PI * 2); ctx.fill(); ctx.restore();
        ctx.save(); ctx.globalAlpha = a * 0.8; ctx.strokeStyle = WATER; ctx.lineWidth = 2;
        for (let j = -1; j <= 1; j++) for (let i = -2; i <= 2; i++) { const x = mx + i * 20 + (j % 2) * 10 + Math.sin(t * 2 + j) * 4, y = my + j * 15; if (Math.hypot((x - mx) / 1.3, y - my) > r) continue; ctx.beginPath(); ctx.moveTo(x - 9, y); ctx.quadraticCurveTo(x - 4.5, y - 4, x, y); ctx.quadraticCurveTo(x + 4.5, y + 4, x + 9, y); ctx.stroke(); }
        ctx.restore();
      } else if (K.type === 'clash') { // 交战：交叉的两把刀，一圈圈红色脉冲
        ctx.save(); ctx.globalAlpha = a; ctx.strokeStyle = RED; ctx.lineWidth = 3.6; ctx.lineCap = 'round'; ctx.beginPath();
        ctx.moveTo(mx - 14, my - 14); ctx.lineTo(mx + 14, my + 14); ctx.moveTo(mx + 14, my - 14); ctx.lineTo(mx - 14, my + 14); ctx.stroke();
        ctx.lineWidth = 2.6; ctx.beginPath(); ctx.moveTo(mx - 16, my + 6); ctx.lineTo(mx - 6, my + 16); ctx.moveTo(mx + 16, my + 6); ctx.lineTo(mx + 6, my + 16); ctx.stroke(); ctx.restore();
        const c0 = ivT0(K.iv, t);
        for (const k of [0, 0.8]) { const t0 = c0 + Math.floor((t - c0 - k) / 1.6) * 1.6 + k; if (t >= c0) pulse(mx, my, t, t0, a, RED, 14, 60, 1.4); }
      }
    }
  }
  // 两地之间的一段河（river.between）：像荧光笔一样描一道宽宽的金色，从第一个地名往第二个地名描过去（1.4 秒），沿着河道拐弯
  const HL_GOLD = LIGHT_THEME ? '#C9962E' : '#E8C46A';
  function drawRiverSeg(t, c, A) {
    for (const s of MAP_SC) {
      const r = s.map.river;
      if (!r || !r.between) continue;
      const a = A * env(t, r.a, r.b + XF, 0.8, 2 * XF), sp = a > 0.003 ? segPath(r) : null;
      if (!sp) continue;
      const pts = sp.map(([X, Y]) => MAP.toScr(X, Y, c)), Ls = pathLen(pts), d = Ls[Ls.length - 1] * eio(ramp(t, r.a, r.a + 1.4));
      strokePath(pts, Ls, d, r.color || HL_GOLD, a * 0.4, 16, false);
      strokePath(pts, Ls, d, r.color || HL_GOLD, a * 0.85, 3.5, false);
    }
  }
  function riverOpts(t, A) { // 高亮一条河（整条）
    const hl = [];
    for (const s of MAP_SC) {
      const r = s.map.river;
      if (!r) continue;
      const a = A * env(t, r.a, r.b + XF, 0.8, 2 * XF);
      if (a <= 0.003) continue;
      if (r.between) continue;   // 两地之间的一段由 drawRiverSeg 画
      const L = MAP.river(r.name, r.part || 0);
      hl.push({ name: r.name, part: r.part || 0, s0: 0, s1: L.total, a: a * 0.55, color: r.color || COL.gold, w: 5 });
    }
    return hl;
  }

  /* ───────── 顶部年份框、图例 ───────── */
  const YRS = MAP_SC.filter(s => s.year).map(s => ({ t0: s.t0, t1: s.t1, tr: s.year.t ?? s.t0, ...s.year }));   // tr：这一幕的年份什么时候翻（字幕说到那一年时）
  function yearHUD(t, A) {
    if (!YRS.length || A <= 0.003) return;
    let k = -1;
    for (let i = 0; i < YRS.length; i++) if (t >= YRS[i].tr - XF) k = i;
    if (k < 0) k = 0;
    const Y = YRS[k], P = YRS[k - 1], a = A * ivA(mergeIv(YRS.map(y => [y.t0, y.t1]), 0.01), t);
    if (a <= 0.003) return;
    const roll = P && P.year !== Y.year ? eio(ramp(t, Y.tr, Y.tr + 0.9)) : 1, yv = Math.round(P && P.year !== Y.year ? lerp(P.year, Y.year, roll) : Y.year);
    const age = Y.age, w = age ? 520 : 440, x0 = W / 2 - w / 2, y0 = LAYOUT.safe.y0, h = 112;   // 顶边留在安全区里（四边 5%）
    panel(x0, y0, w, h, a);
    txt(yv < 0 ? '公元前' : '公元', x0 + 28, y0 + 44, { size: 28, color: COL.dim, a, role: 'year', bg: PANEL_BG });
    txt(String(Math.abs(yv)), x0 + 24, y0 + 98, { size: 58, fam: FONT.didot, color: COL.gold, a, role: 'year', bg: PANEL_BG });
    const ea = a * (P && P.year !== Y.year ? sm(ramp(t, Y.tr + 0.6, Y.tr + 1.2)) : 1);
    if (Y.era) txt(Y.era, x0 + 190, y0 + 52, { size: 34, fam: FONT.serif, wt: 700, color: COL.ink, a: ea, role: 'year', bg: PANEL_BG });
    const sub = [Y.month, age ? `${ST.person.name} ${age} 岁（虚岁）` : null, Y.note].filter(Boolean).join(' · ');
    if (sub) txt(sub, x0 + 190, y0 + 94, { size: 28, color: COL.dim, a: ea, role: 'year', bg: PANEL_BG });
  }
  function legend(t, A) {
    const sides = Object.values(ST.sides || {});
    if (ST.kind !== 'battle' || sides.length < 2 || A <= 0.003) return;
    let aL = 0, aR = 0;
    for (const s of SC) { const k = sceneA(s, t); if (legendRight(s)) aR = Math.max(aR, k); else aL = Math.max(aL, k); }
    const aiGap = AI_USED ? sm(ramp(t, (TL.aiLabelHold ?? 4) - 0.3, (TL.aiLabelHold ?? 4) + 0.3)) : 1;   // 左上角先让给“AI 生成”标识，标识淡出后图例再出来
    for (const [right, k] of [[false, aL * aiGap], [true, aR]]) {
      const a = A * k;
      if (a <= 0.003) continue;
      const [x, y, w, h] = legendBox(right);
      panel(x, y, w, h, a);
      sides.forEach((sd, i) => {
        line(x + 26, y + 36 + i * 42, x + 80, y + 36 + i * 42, sd.color, a, 5);
        txt(sd.name, x + 96, y + 46 + i * 42, { size: 30, fam: FONT.serif, wt: 700, color: sd.color, a, role: 'label', bg: PANEL_BG });
      });
    }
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
    } else if (card.type === 'scene') { // 插图卡（画中画）：讲到某地发生的事，地图一侧弹出这件事的插图，框里的画慢慢推近
      const im = IMG[card.image], ar = im.naturalWidth ? im.naturalWidth / im.naturalHeight : 16 / 9;
      let w = SCENE_W, h = w / ar;
      if (h > SCENE_H) { h = SCENE_H; w = h * ar; }
      const [x, y] = cardBox(card, w + 32, h + 32 + (card.cap ? 74 : 0)), rise = (1 - eo(ramp(t, card.t, card.t + 0.7))) * 24;
      framedImage(im, x + 16, y + 16 + rise, w, h, a, { cap: card.cap, zoom: 1.02 + 0.06 * sm(ramp(t, card.t, card.t + 9)), ...(card.aiTag ? { aiTag: card.aiTag } : {}) });
    } else if (card.type === 'info') {
      const lines = card.lines || [], w = CARD_W.info(card), h = 96 + lines.length * 48, [x, y] = cardBox(card, w, h);
      panel(x, y, w, h, a);
      if (card.title) txt(card.title, x + 40, y + 60, { size: 36, fam: FONT.serif, wt: 700, color: COL.gold, a, role: 'label', bg: PANEL_BG });
      // rowT：每行等对应的那句字幕说到时再亮（编译时对好）；没有就照旧一下亮完
      lines.forEach((s, i) => { const r0 = card.rowT ? card.rowT[i] : card.t + 0.3 + i * 0.25; txt(s, x + 40, y + 110 + i * 48, { size: 30, color: COL.ink, a: a * sm(ramp(t, r0, r0 + 0.5)), role: 'label', bg: PANEL_BG }); });
    }
  }

  /* ───────── 各类幕 ───────── */
  function dimLayer(a) { if (a <= 0.003) return; ctx.save(); ctx.globalAlpha = a; ctx.fillStyle = LIGHT_THEME ? 'rgba(231,220,195,0.82)' : 'rgba(6,8,18,0.72)'; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  function drawImageBg(s, t, A) {
    const im = IMG[s.image], kb = s.kb || { from: { zoom: 1.04 }, to: { zoom: 1.13 } }, meta = ST.images[s.image];
    const tag = meta && meta.imagined ? { aiTag: 'AI 想象' } : {};   // AI 画的真实人物：一律标“AI 想象”
    if (s.fit === 'contain') drawContain(im, A, { zoom: 1 + 0.04 * sm(ramp(t, s.t0 - XF, s.t1 + XF)), ...tag });   // 整幅显示，只轻轻推近
    else drawCover(im, A, { ...kenBurns(t, s.t0 - XF, s.t1 + XF, kb.from, kb.to), ...tag });
    scrim(A * 0.9, 0.45, 0.62);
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
    const B = A * sm(ramp(t, s.t0 + XF, s.t0 + XF + 0.6));   // 上一幕（常常是整屏图）淡完了字再出来，不压在图上
    let y = 220;
    if (s.end.ask) { txt(s.end.ask, W / 2, y, { size: 52, fam: FONT.serif, wt: 700, color: COL.gold, align: 'center', a: A * sm(ramp(t, s.t0 + 0.3, s.t0 + 1.0)), role: 'end' }); y += 110; }
    txt('参考', W / 2, y, { size: 40, fam: FONT.serif, wt: 700, color: COL.ink, align: 'center', ls: 8, a: B, role: 'end' }); y += 66;
    const credits = [...(s.end.credits || [])];   // 地图数据来源不上画面，写进交付说明
    // 一行太长就换行（先在“；”“、”后面断，还长就按字断）；行太多时字小一号、行距收紧，都放进安全区
    const maxW = LAYOUT.safe.x1 - LAYOUT.safe.x0 - 160, lines0 = [...(s.end.refs || []), ...credits];
    const wrap = (str, f) => {
      if (advance(str, f) <= maxW) return [str];
      const out = []; let cur = '';
      for (const p of str.split(/(?<=[；;、，])/)) { if (cur && advance(cur + p, f) > maxW) { out.push(cur); cur = p; } else cur += p; }
      if (cur) out.push(cur);
      return out.flatMap(l => { if (advance(l, f) <= maxW) return [l]; const r = []; let c = ''; for (const ch of l) { if (c && advance(c + ch, f) > maxW) { r.push(c); c = ch; } else c += ch; } if (c) r.push(c); return r; });
    };
    const room = LAYOUT.safe.y1 - 70 - y;
    let f = { size: 30 }, gap = 48, lines = lines0.flatMap(l => wrap(l, f));
    if (lines.length * gap > room) { f = { size: 28 }; gap = 40; lines = lines0.flatMap(l => wrap(l, f)); }
    for (const r of lines) { txt(r, W / 2, y, { ...f, color: COL.ink, align: 'center', a: B * 0.95, role: 'end' }); y += gap; }
    txt(s.end.note || '画面由代码生成，地图只画山川与古地名，为示意', W / 2, y + 20, { size: 28, color: COL.dim, align: 'center', a: B, role: 'end' });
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
    STRAIT_AT.clear();
    const mA = MAP ? mapA(t) : 0;
    let c = null;
    if (mA > 0.003) {
      c = MAP.cam(t);
      const sts = straitsAt(t, c);   // 隔江相对的江面（只算不画时也要算：战船、船队的字的位置跟着它）
      if (!DRY) MAP.layer(t, c, { rivers: RIVERS.map(r => ({ ...r, a: 0.85 })), highlight: riverOpts(t, 1), qaA: mA * (1 - DIM(t)),   // 只算不画时不画底图（最费时，避让用不着）
        straits: sts.map(S => ({ M: S.M, v: S.v, n: S.n, H: S.H, d: S.d, a: S.a, name: S.name, part: S.part })) });
      for (const s of MAP_SC) { // 给卡片、大数字留出的那一侧：地图在那里只是背景，登记给质检（露边检查扣掉这块）
        const A = sceneA(s, t), r = reserveOf(s), V = MAP.VIEW;
        if (A < 0.5) continue;
        if (r.right > 0) shape('reserve', V.x1 - r.right, V.y0, r.right, V.y1 - V.y0, 0, A);
        if (r.left > 0) shape('reserve', V.x0, V.y0, r.left, V.y1 - V.y0, 0, A);
      }
      const dOn = driftOn(t);   // 地图和上面的标记一起缓慢推拉；卡片、年份框、字幕不动
      if (!DRY) { ctx.save(); ctx.globalAlpha = mA; ctx.drawImage(MAP.canvas, 0, 0); ctx.restore(); }
      markLabels(c); drawRegions(t, c, mA); drawTerrain(t, c, mA); drawRiverSeg(t, c, mA); drawFeatures(t, c, mA); drawPlaces(t, c, mA); drawKm(t, c, mA); drawMarks(t, c, mA);
      drawJourney(t, c, mA); drawBattle(t, c, mA); drawNotes(t, c, mA); drawAvatars(t, c, mA);
      driftOff(dOn);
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
