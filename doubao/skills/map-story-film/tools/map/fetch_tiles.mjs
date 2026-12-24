// 下载地形高程瓦片（AWS Terrain Tiles，Terrarium 编码，公开数据，署名“AWS Terrain Tiles”）。
// 先不加 --yes 跑一遍：只列出要下载的瓦片数量、来源和大约大小，给用户确认；用户同意后再加 --yes 下载。
// 用法：node fetch_tiles.mjs --bbox 经度0,纬度0,经度1,纬度1 --z 9 --out <瓦片目录> [--yes]
import { mkdirSync, existsSync, writeFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { safeFetch } from '../safe.mjs';

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); return i < 0 ? dflt : argv[i + 1]; };
const bbox = (flag('--bbox') || '').split(',').map(Number), z = Number(flag('--z', 9)), out = flag('--out'), yes = argv.includes('--yes');
if (bbox.length !== 4 || bbox.some(isNaN) || !out) { console.error('用法：node fetch_tiles.mjs --bbox 经度0,纬度0,经度1,纬度1 --z 9 --out <瓦片目录> [--yes]'); process.exit(2); }
const [lon0, lat0, lon1, lat1] = bbox;
const n = 2 ** z;
const tx = lon => Math.floor(((lon + 180) / 360) * n);
const ty = lat => { const r = (lat * Math.PI) / 180; return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * n); };
const x0 = tx(Math.min(lon0, lon1)), x1 = tx(Math.max(lon0, lon1)), y0 = ty(Math.max(lat0, lat1)), y1 = ty(Math.min(lat0, lat1));
const tiles = [];
for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) tiles.push([x, y]);
const URL = (x, y) => `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${z}/${x}/${y}.png`;
const todo = tiles.filter(([x, y]) => !existsSync(path.join(out, `${z}_${x}_${y}.png`)));
console.log(`范围：经度 ${lon0}–${lon1}，纬度 ${lat0}–${lat1}，缩放级别 ${z}`);
console.log(`瓦片：x ${x0}–${x1}，y ${y0}–${y1}，共 ${tiles.length} 张，其中 ${todo.length} 张还没下载`);
console.log(`来源：AWS Terrain Tiles（Terrarium），${URL('{x}', '{y}')}`);
console.log(`大小：每张约 60–120 KB，合计约 ${((todo.length * 95) / 1024).toFixed(1)} MB`);
console.log(`下一步：node terrain.mjs --tiles ${out} --z ${z} --bbox ${bbox.join(',')} --style ink|glow --out <名字>`);
if (tiles.length > 64) console.log('提醒：超过 64 张，范围太大或级别太高；区域图一般 z 8–9、十几到三十张就够');
if (!yes) { console.log('\n这次只列清单，没有下载。跟用户确认后加 --yes 下载。'); process.exit(0); }
mkdirSync(out, { recursive: true });
let bytes = 0;
for (const [x, y] of todo) { // 只连 s3.amazonaws.com，每张不超过 2 MB、必须是 PNG；网络抖动重试两次
  const file = path.join(out, `${z}_${x}_${y}.png`);
  let r = null, last = '';
  for (let k = 0; k < 3 && !r?.ok; k++) {
    if (k) await new Promise(res => setTimeout(res, 1500 * k));
    try { r = await safeFetch(URL(x, y), { allow: ['s3.amazonaws.com'], expect: 'png', maxBytes: 2 * 2 ** 20, timeout: 60000 }); last = `HTTP ${r.status}`; }
    catch (e) { last = e.message; if (['EBLOCKED', 'ENONET', 'ETOOBIG', 'EBADBODY'].includes(e.code)) break; }
  }
  if (!r?.ok) { console.error(`下载失败（${last}）：${URL(x, y)}`); process.exit(1); }
  writeFileSync(file, r.body);
  bytes += statSync(file).size;
}
console.log(`下载完成：${todo.length} 张，${(bytes / 1e6).toFixed(1)} MB → ${out}`);
