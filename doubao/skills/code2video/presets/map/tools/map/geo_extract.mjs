// 从 Natural Earth 的 GeoJSON 里裁出一个经纬度范围：线（河流、海岸线）按范围截断，面（湖泊、陆地）按范围裁切。
// 只接受自然要素；文件名或要素类别像行政区划、国界、省界的，一律拒绝（历史片不画任何现代边界）。
// 用法：node geo_extract.mjs <in.geojson> <out.json> --bbox 经度0,纬度0,经度1,纬度1 [--names 长江,Yangtze] [--minrank 0 --maxrank 8]
import { readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const bbox = (flag('--bbox') || '').split(',').map(Number), names = flag('--names'), maxrank = Number(flag('--maxrank', 99));
const [src, out] = argv;
if (!src || !out || bbox.length !== 4 || bbox.some(isNaN)) { console.error('用法：node geo_extract.mjs <in.geojson> <out.json> --bbox 经度0,纬度0,经度1,纬度1 [--names 名字1,名字2] [--maxrank 8]'); process.exit(2); }
const BAN = /admin|boundar|border|countr|dispute|state|province|breakaway|map_unit|sovereign/i;
if (BAN.test(path.basename(src))) { console.error(`拒绝：${path.basename(src)} 看起来是行政区划或边界数据。地图只用自然要素（河流、湖泊、海岸线、陆地、地形）。`); process.exit(1); }
const [lon0, lat0, lon1, lat1] = [Math.min(bbox[0], bbox[2]), Math.min(bbox[1], bbox[3]), Math.max(bbox[0], bbox[2]), Math.max(bbox[1], bbox[3])];
const inBox = ([x, y]) => x >= lon0 && x <= lon1 && y >= lat0 && y <= lat1;
const want = names ? names.split(',').map(s => s.trim()) : null;
const r5 = p => [+p[0].toFixed(5), +p[1].toFixed(5)];

// 多边形按矩形裁切（Sutherland–Hodgman）
function clipRing(ring) {
  const edges = [[p => p[0] >= lon0, (a, b) => cutX(a, b, lon0)], [p => p[0] <= lon1, (a, b) => cutX(a, b, lon1)],
    [p => p[1] >= lat0, (a, b) => cutY(a, b, lat0)], [p => p[1] <= lat1, (a, b) => cutY(a, b, lat1)]];
  let pts = ring;
  for (const [inside, cut] of edges) {
    if (!pts.length) break;
    const res = [];
    for (let i = 0; i < pts.length; i++) {
      const cur = pts[i], prev = pts[(i + pts.length - 1) % pts.length];
      if (inside(cur)) { if (!inside(prev)) res.push(cut(prev, cur)); res.push(cur); }
      else if (inside(prev)) res.push(cut(prev, cur));
    }
    pts = res;
  }
  return pts;
}
const cutX = (a, b, x) => [x, a[1] + ((b[1] - a[1]) * (x - a[0])) / (b[0] - a[0])];
const cutY = (a, b, y) => [a[0] + ((b[0] - a[0]) * (y - a[1])) / (b[1] - a[1]), y];

const gj = JSON.parse(readFileSync(src, 'utf8'));
const lines = [], polygons = [];
let refused = 0;
for (const f of gj.features) {
  const g = f.geometry, pr = f.properties || {};
  if (!g) continue;
  if (BAN.test(String(pr.featurecla || '')) || BAN.test(String(pr.type || ''))) { refused++; continue; }
  if ((pr.scalerank ?? 0) > maxrank) continue;
  const nm = pr.name || pr.NAME || null, zh = pr.name_zh || pr.name_zht || pr.NAME_ZH || null;
  if (want && !want.some(w => w === nm || w === zh)) continue;
  if (g.type === 'LineString' || g.type === 'MultiLineString') {
    const parts = [];
    for (const line of g.type === 'LineString' ? [g.coordinates] : g.coordinates) {
      let cur = [];
      for (const p of line) { if (inBox(p)) cur.push(r5(p)); else if (cur.length) { if (cur.length > 1) parts.push(cur); cur = []; } }
      if (cur.length > 1) parts.push(cur);
    }
    if (parts.length) lines.push({ name: nm, name_zh: zh, scalerank: pr.scalerank ?? null, featurecla: pr.featurecla ?? null, parts });
  } else if (g.type === 'Polygon' || g.type === 'MultiPolygon') {
    const rings = [];
    for (const poly of g.type === 'Polygon' ? [g.coordinates] : g.coordinates) {
      const c = clipRing(poly[0]).map(r5);   // 只取外环；湖中岛之类的内环在示意图里可以忽略
      if (c.length > 2) rings.push(c);
    }
    if (rings.length) polygons.push({ name: nm, name_zh: zh, scalerank: pr.scalerank ?? null, featurecla: pr.featurecla ?? null, rings });
  }
}
const source = `Natural Earth ${path.basename(src, '.geojson')} (public domain)`;
writeFileSync(out, JSON.stringify({ source, bbox: [lon0, lat0, lon1, lat1], lines, polygons }));
console.log(`${source} → ${out}：线 ${lines.length} 条，面 ${polygons.length} 个${refused ? `，拒绝了 ${refused} 个边界类要素` : ''}`);
for (const r of [...lines, ...polygons].slice(0, 30)) {
  const n = r.parts ? r.parts.reduce((s, p) => s + p.length, 0) : r.rings.reduce((s, p) => s + p.length, 0);
  console.log(`  ${r.name || '（无名）'} | ${r.name_zh || ''} | rank ${r.scalerank} | ${r.featurecla} | ${r.parts ? `段 ${r.parts.length}` : `环 ${r.rings.length}`} | 点 ${n}`);
}
