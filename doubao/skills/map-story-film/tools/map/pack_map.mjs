// 把地名表、自然要素、地形图层打包成片子直接加载的 mapdata.js（坐标统一换算成 Web 墨卡托世界像素）。
// 用法：node pack_map.mjs --places places.json --out mapdata.js [--z 9]
//         [--terrain 地形.json（同名 .png 放在旁边）] [--rivers a.json,b.json] [--lakes lakes.json] [--coast coast.json] [--land land.json]
//         [--detail d0.json,d1.json（推近镜头的细地形：同名 .png 和 _coast.json 放在旁边）]
// 规矩：地名表每条都要有 id、name、lon、lat、src（坐标出处）；不接受任何行政边界类数据。
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';

const argv = process.argv.slice(2);
const flag = name => { const i = argv.indexOf(name); return i < 0 ? null : argv[i + 1]; };
const placesP = flag('--places'), outP = flag('--out'), terrainP = flag('--terrain');
if (!placesP || !outP) { console.error('用法：node pack_map.mjs --places places.json --out mapdata.js [--z 9] [--terrain t.json] [--rivers a.json,b.json] [--lakes l.json] [--coast c.json] [--land d.json]'); process.exit(2); }
const BAN = /admin|boundar|border|countr|dispute|state|province|breakaway|sovereign/i;
const load = p => {
  if (BAN.test(path.basename(p))) { console.error(`拒绝：${p} 看起来是行政区划或边界数据`); process.exit(1); }
  const j = JSON.parse(readFileSync(p, 'utf8'));
  for (const f of [...(j.lines || []), ...(j.polygons || []), ...(j.rivers || [])]) {
    if (BAN.test(String(f.featurecla || ''))) { console.error(`拒绝：${p} 里有边界类要素（${f.featurecla}）`); process.exit(1); }
  }
  return j;
};

const terrain = terrainP ? JSON.parse(readFileSync(terrainP, 'utf8')) : null;
const z = terrain ? terrain.z : Number(flag('--z') || 9);
const Z = 256 * 2 ** z;
const proj = (lon, lat) => {
  const s = Math.sin((lat * Math.PI) / 180);
  return [+(((lon + 180) / 360) * Z).toFixed(2), +((0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * Z).toFixed(2)];
};

// 地名表校验：模型不许自己估坐标，每条都要写出处
const raw = JSON.parse(readFileSync(placesP, 'utf8')).places || [];
const errs = [], ids = new Set();
for (const p of raw) {
  if (!p.id || ids.has(p.id)) errs.push(`id 缺失或重复：${JSON.stringify(p.id)}`);
  ids.add(p.id);
  if (!p.name) errs.push(`${p.id}：缺 name`);
  if (typeof p.lon !== 'number' || typeof p.lat !== 'number' || Math.abs(p.lon) > 180 || Math.abs(p.lat) > 85) errs.push(`${p.id}：lon/lat 不是合法的十进制度`);
  if (!p.src || /^坐标来源/.test(p.src)) errs.push(`${p.id}：缺坐标出处 src`);
  if (p.lon === 0 && p.lat === 0) errs.push(`${p.id}：坐标还是模板里的 0,0`);
}
if (errs.length) { console.error('地名表有问题：\n  ' + errs.join('\n  ')); process.exit(1); }
const places = raw.map(p => { const [X, Y] = proj(p.lon, p.lat); return { ...p, X, Y }; });

const lineLayer = files => (files ? files.split(',') : []).flatMap(f => {
  const j = load(f);
  return (j.lines || j.rivers || []).map(r => ({ name: r.name_zh || r.name, parts: r.parts.map(pt => pt.map(([lon, lat]) => proj(lon, lat))) }));
});
const polyLayer = files => (files ? files.split(',') : []).flatMap(f => {
  const j = load(f);
  return (j.polygons || []).map(r => ({ name: r.name_zh || r.name, rings: r.rings.map(rg => rg.map(([lon, lat]) => proj(lon, lat))) }));
});
const rivers = lineLayer(flag('--rivers')), coast = lineLayer(flag('--coast'));
const lakes = polyLayer(flag('--lakes')), land = polyLayer(flag('--land'));
const sources = [];
for (const k of ['--rivers', '--lakes', '--coast', '--land']) for (const f of (flag(k) || '').split(',').filter(Boolean)) sources.push(load(f).source || f);
let terrainOut = null;
if (terrain) {
  const png = terrainP.replace(/\.json$/, '.png');
  if (!existsSync(png)) { console.error(`找不到地形图 ${png}`); process.exit(1); }
  terrainOut = { ...terrain, png: 'data:image/png;base64,' + readFileSync(png).toString('base64') };
  sources.push(terrain.attribution);
}
// 推近镜头的细地形：坐标换算成底图那一级的世界像素，引擎按镜头远近淡入
const detail = (flag('--detail') || '').split(',').filter(Boolean).map(f => {
  const d = JSON.parse(readFileSync(f, 'utf8')), png = f.replace(/\.json$/, '.png'), cf = f.replace(/\.json$/, '_coast.json'), k = 2 ** (z - d.z);
  if (!existsSync(png)) { console.error(`找不到细地形图 ${png}`); process.exit(1); }
  const coast = existsSync(cf) ? load(cf).lines.flatMap(l => l.parts.map(pt => pt.map(([lon, lat]) => proj(lon, lat)))) : [];
  return { z: d.z, X0: +(d.worldX0 * k).toFixed(2), Y0: +(d.worldY0 * k).toFixed(2), w: +(d.width * k).toFixed(2), h: +(d.height * k).toFixed(2), png: 'data:image/png;base64,' + readFileSync(png).toString('base64'), coast };
});
sources.push('地名坐标：见 places.json 每条的 src');
// 数据来源署名：写进交付说明，画面上不显示（用户 10-20 定的）。用了 OpenStreetMap 的坐标要署“© OpenStreetMap 贡献者”（ODbL 许可的要求），交付时提醒公开发布写进简介
const credits = [...(sources.some(s => /Natural Earth/.test(s)) ? ['Natural Earth'] : []), ...(terrain || sources.some(s => /Terrain Tiles/.test(s)) ? ['Terrain Tiles'] : []),
  ...(places.some(p => /OpenStreetMap|Nominatim/i.test(String(p.src || ''))) ? ['OpenStreetMap'] : [])];
const data = { z, ...(terrainOut ? { terrain: terrainOut } : {}), ...(detail.length ? { detail } : {}), rivers, lakes, coast, land, places, sources, credits };
writeFileSync(outP, `// 由 tools/map/pack_map.mjs 生成，不要手改；改地名表或数据后重新生成\nwindow.MAPDATA = ${JSON.stringify(data)};\n`);
console.log(`地名 ${places.length} 个，河流 ${rivers.length}、湖泊 ${lakes.length}、海岸线 ${coast.reduce((n, c) => n + c.parts.length, 0)} 段、陆地 ${land.length}${terrain ? `，地形 ${terrain.width}×${terrain.height}` : ''}${detail.length ? `，推近镜头的细地形 ${detail.length} 块` : ''} → ${outP}（${(readFileSync(outP).length / 1e6).toFixed(2)} MB）`);
console.log(`数据来源（写进交付说明）：${credits.join('、') || '（无）'}`);
for (const r of rivers) console.log(`  河流 ${r.name}：${r.parts.length} 段`);
for (const p of places) console.log(`  ${p.id} ${p.name}: X ${p.X} Y ${p.Y}`);
