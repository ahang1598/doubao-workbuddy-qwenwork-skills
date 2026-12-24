// 估算每个地图镜头推得多近、整个画面看到哪一块（和 engine/player.js 的 frameOf、reserveOf 是同一套算法，取近似）。
// map-data.mjs 用它给推近的镜头补清楚的地形；story.mjs 用它提醒“这一幕底图会糊”。
const W = 1920, H = 1080, VIEW = { x0: 94, x1: 1826, y0: 80, y1: 856 };   // 和 player.js 的地图视窗一致（16:9）
export const VIEW_ASPECT = (VIEW.x1 - VIEW.x0) / (VIEW.y1 - VIEW.y0);
const CARD_W = {
  quote: c => Math.max((c.cols || []).length * 70 + 90, [...(c.src || '')].length * 28 + 60), portrait: () => 470, picture: () => 470,
  info: c => Math.max(...[c.title || '', ...(c.lines || [])].map(s => [...s].length)) * 32 + 90,
};
export const project = (lon, lat, z) => { const Z = 256 * 2 ** z, s = Math.sin((lat * Math.PI) / 180); return [((lon + 180) / 360) * Z, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * Z]; };
export const unproject = (X, Y, z) => { const Z = 256 * 2 ** z; return [(X / Z) * 360 - 180, (180 / Math.PI) * Math.atan(Math.sinh(Math.PI * (1 - (2 * Y) / Z)))]; };

// STORY：编译后的剧本（story.data.js 的 window.STORY，或 story.mjs 里同样结构的 scenes）；places：Map(id → { lon, lat })；z：底图缩放级别。
// 返回每个取景 { scene: 第几幕, k: 底图放大倍数（屏幕像素 / 底图像素）, box: [经度0, 纬度0, 经度1, 纬度1]（地图视窗里看到的范围；视窗外是渐隐的边和字幕区） }
export function shots(STORY, places, z) {
  const out = [], ZW = 256 * 2 ** z, maxScale = STORY.maxScale ?? 30;
  for (const s of STORY.scenes || []) {
    if (!s.map || !s.map.frame) continue;
    const res = { top: s.year ? 110 : 20, left: 0, right: 0 };
    if (STORY.kind === 'battle' && Object.keys(STORY.sides || {}).length > 1) res.top = Math.max(res.top, 60);
    if (s.card) res[s.card.side || 'right'] = (CARD_W[s.card.type] || (() => 470))(s.card) + 90;
    if (s.stat) res[s.stat.side || 'right'] = 640;
    for (const [ids, minKm] of [[s.map.frame, s.map.minKm], ...(s.map.steps || []).filter(st => st.frame).map(st => [st.frame, st.minKm || s.map.minKm])]) {   // 幕中推镜头可以另写 minKm
      const ps = ids.map(id => places.get(id)).filter(p => p && typeof p.lon === 'number');
      if (!ps.length) continue;
      const xy = ps.map(p => project(p.lon, p.lat, z));
      let X0 = Math.min(...xy.map(p => p[0])), X1 = Math.max(...xy.map(p => p[0])), Y0 = Math.min(...xy.map(p => p[1])), Y1 = Math.max(...xy.map(p => p[1]));
      const lat = ps.reduce((m, p) => m + p.lat, 0) / ps.length, minW = ((minKm || 160) * ZW) / (40075 * Math.cos((lat * Math.PI) / 180));
      if (X1 - X0 < minW) { const c = (X0 + X1) / 2; X0 = c - minW / 2; X1 = c + minW / 2; }
      if (Y1 - Y0 < minW * 0.5) { const c = (Y0 + Y1) / 2; Y0 = c - minW * 0.25; Y1 = c + minW * 0.25; }
      const pad = s.map.pad ?? 70, vx0 = VIEW.x0 + res.left, vx1 = VIEW.x1 - res.right, vy0 = VIEW.y0 + res.top, vy1 = VIEW.y1;
      const k = Math.min(maxScale, (vx1 - vx0 - 2 * pad) / (X1 - X0), (vy1 - vy0 - 2 * pad) / (Y1 - Y0));
      const cx = (vx0 + vx1) / 2, cy = (vy0 + vy1) / 2, CX = (X0 + X1) / 2 - (cx - W / 2) / k, CY = (Y0 + Y1) / 2;
      const [lon0, lat1] = unproject(CX + (VIEW.x0 - W / 2) / k, CY + (VIEW.y0 - cy) / k, z), [lon1, lat0] = unproject(CX + (VIEW.x1 - W / 2) / k, CY + (VIEW.y1 - cy) / k, z);
      out.push({ scene: s.i + 1, k: +k.toFixed(2), box: [lon0, lat0, lon1, lat1] });
    }
  }
  return out;
}

// 推近的镜头要补的细地形：底图放大超过 2.5 倍的取景，按放大倍数提高 1–3 级（放大降到 2.5 倍以内，最多提高 3 级），范围是地图视窗再外扩 5%。
// 同一级别里大半重叠的合成一块
export function detailPlan(list, z, maxZ = 11) {
  const want = list.filter(sh => sh.k > 2.5).map(sh => {
    const dz = Math.min(3, Math.max(1, Math.ceil(Math.log2(sh.k / 2.5)))), [a, b, c, d] = sh.box, mx = (c - a) * 0.05, my = (d - b) * 0.05;
    return { z: Math.min(maxZ, z + dz), box: [a - mx, b - my, c + mx, d + my], scenes: [sh.scene], k: sh.k };
  }).filter(p => p.z > z);
  const area = b => Math.max(0, b[2] - b[0]) * Math.max(0, b[3] - b[1]);
  const inter = (p, q) => area([Math.max(p[0], q[0]), Math.max(p[1], q[1]), Math.min(p[2], q[2]), Math.min(p[3], q[3])]);
  const merged = [];
  for (const p of want.sort((u, v) => v.k - u.k)) {
    const m = merged.find(q => q.z === p.z && inter(q.box, p.box) > 0.5 * Math.min(area(q.box), area(p.box)));
    if (m) { m.box = [Math.min(m.box[0], p.box[0]), Math.min(m.box[1], p.box[1]), Math.max(m.box[2], p.box[2]), Math.max(m.box[3], p.box[3])]; m.scenes = [...new Set([...m.scenes, ...p.scenes])]; m.k = Math.max(m.k, p.k); }
    else merged.push({ ...p });
  }
  return merged;
}
