// 一条命令准备地图数据：按 places.json 算范围 → 选缩放级别 → 地形瓦片（全机共享缓存）→ 山势图、海面、海岸线 → 河流 → 打包 mapdata.js。
// 用法：node map-data.mjs <片子目录> [--yes | --yes-under 20 | --cached] [--z 级别] [--bbox 经度0,纬度0,经度1,纬度1] [--margin 0.18] [--no-detail]
//   --yes-under 20：用户一开始就同意了“20 MB 以内的公开数据可以直接下”，这次要下的不超过这个数就直接下，超了照样只列清单
//   第一次要下载地形瓦片时，只列出张数、大小、来源就退出（退出码 3），同时说明不下载能怎么做；
//   把这些告诉用户、征得同意后加 --yes 再跑。缓存里有的不再下载。
//   --cached：不下载，只用缓存里的瓦片：先找能完整覆盖范围的最清楚的一级，不行就把范围收窄到缓存覆盖的部分（所有地名仍在里面）。
//   推近的镜头：剧本编译过（check 之后有 story.data.js）再跑一次，会给底图放大超过 2.5 倍的镜头补一块更清楚的地形（要下载的一样先列清单）；
//   --no-detail 不补。范围会按地图视窗的宽高比补齐，镜头框住全部地名时不露边。
// 合规：只画自然要素（地形、河流、湖泊、山脉沙漠名）和地名点线，不画任何国界、省界、疆域面；
//       范围会露出南海时直接拒绝（按规定要带南海诸岛插图，这套流程不画），请缩小范围。
import { spawnSync } from 'node:child_process';
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, rmSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { cacheDir, legacyCacheDirs } from './paths.mjs';
import { shots, detailPlan, project, unproject, VIEW_ASPECT } from './map/views.mjs';
import { applyCustomRivers } from './map/custom_rivers.mjs';

const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, '..');
const argv = process.argv.slice(2);
const flag = name => { const i = argv.indexOf(name); if (i < 0) return undefined; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const zArg = flag('--z'), bboxArg = flag('--bbox'), margin = Number(flag('--margin') ?? 0.18), yesUnder = Number(flag('--yes-under') || 0);
const yes = argv.includes('--yes'), cachedOnly = argv.includes('--cached'), noDetail = argv.includes('--no-detail');
const dir = path.resolve(argv.filter(a => !['--yes', '--cached', '--no-detail'].includes(a))[0] || '.');
const P = f => path.join(dir, f);
if (!existsSync(P('places.json'))) { console.error('没有 places.json：先跑 make.mjs <目录> places'); process.exit(2); }
const places = JSON.parse(readFileSync(P('places.json'), 'utf8')).places.filter(p => !p.auto);
const bad = places.filter(p => !p.lon && !p.lat || p.conf === 'none');
if (bad.length) { console.error(`这些地名还没有坐标：${bad.map(p => p.name).join('、')}（看 places.review.md）`); process.exit(2); }
const theme = existsSync(P('story.json')) ? (JSON.parse(readFileSync(P('story.json'), 'utf8')).theme || 'ink') : 'ink';
const style = theme === 'qinglv' ? 'qinglv' : ['ink', 'paper'].includes(theme) ? 'ink' : 'glow';
const node = args => spawnSync(process.execPath, args, { encoding: 'utf8' });

// 范围：全部地名外扩一圈（至少 1.2 度）
const SCS_LON = 104.5, SCS_LAT = 23;   // 东经 104.5 度以东、北纬 23 度以南就会露出南海
// 补成地图视窗的宽高比（约 2.2 : 1）：地名排得又高又窄时左右补，又扁又长时上下补，框住全部地名的镜头才不露边。
// 补的时候不往南海里补：东边紧挨南海时把要补的宽度挪到西边，南边紧挨南海时挪到北边
function fillAspect([a, b, c, d]) {
  const [X0, Y1] = project(a, b, 0), [X1, Y0] = project(c, d, 0), w = X1 - X0, h = Y1 - Y0;
  if (w / h < VIEW_ASPECT) {
    const add = ((h * VIEW_ASPECT - w) / 256) * 360;
    let east = add / 2, west = add / 2;
    if (b < SCS_LAT && c <= SCS_LON && c + east > SCS_LON) { const room = SCS_LON - c; west += east - room; east = room; }
    a -= west; c += east;
  } else if (w / h > VIEW_ASPECT * 1.15) {
    const add = w / VIEW_ASPECT - h;
    let north = add / 2, south = add / 2;
    const yS = Y1 + south, latS = unproject(X0, yS, 0)[1];
    if (c > SCS_LON && b >= SCS_LAT && latS < SCS_LAT) { const room = project(a, SCS_LAT, 0)[1] - Y1; north += south - room; south = room; }
    d = unproject(X0, Y0 - north, 0)[1]; b = unproject(X0, Y1 + south, 0)[1];
  }
  return [Math.max(-180, a), Math.max(-80, b), Math.min(180, c), Math.min(80, d)];
}
const around = ps => { // 一组地名外扩一圈
  const b = [Math.min(...ps.map(p => p.lon)), Math.min(...ps.map(p => p.lat)), Math.max(...ps.map(p => p.lon)), Math.max(...ps.map(p => p.lat))];
  const mx = Math.max(1.2, (b[2] - b[0]) * margin), my = Math.max(1.2, (b[3] - b[1]) * margin);
  return [b[0] - mx, b[1] - my, b[2] + mx, b[3] + my];
};
let [lon0, lat0, lon1, lat1] = fillAspect(bboxArg ? bboxArg.split(',').map(Number) : around(places));
// 南海：范围伸进东经 104.5 度以东、北纬 23 度以南，按规定要带南海诸岛插图，这套流程不画。
// 地名都不在那一带时，把范围的南边收到北纬 23 度；有地名在南海一带、或者收了以后会掉到图外，就拒绝，并给出两种只画一段的做法
if (lon1 > SCS_LON && lat0 < SCS_LAT) {
  const scs = places.filter(p => p.lon > SCS_LON && p.lat < SCS_LAT + 0.6), cut = places.filter(p => p.lat < SCS_LAT + 0.3 && !scs.includes(p));
  if (scs.length || cut.length) {
    const r1 = v => +v.toFixed(1), opt = (label, keep, clampFn, how) => {
      if (!keep.length) return `  ${label}：没有地名在这一段`;
      const bb = clampFn(fillAspect(around(keep))).map(r1), drop = places.filter(p => !keep.includes(p));
      return `  ${label}：保留 ${keep.length} 个地名（${keep.map(p => p.name).join('、')}）${drop.length ? `；从 places.list.txt 去掉 ${drop.map(p => p.name).join('、')}，重跑 places` : ''}；`
        + `再跑 make.mjs <目录> map --bbox ${bb.join(',')}。${how}`;
    };
    console.error([`范围会露出南海：${scs.length ? `${scs.map(p => p.name).join('、')} 在南海一带` : ''}${scs.length && cut.length ? '；' : ''}${cut.length ? `${cut.map(p => p.name).join('、')} 在北纬 23 度以南，和东边的地名放在一张图里会把南海带进来` : ''}。`,
      '按规定露出南海的地图要带南海诸岛插图，这套流程不画。地图只画一段，另一段用古画、引文卡、对照表或文字讲（交付时告诉用户为什么）：',
      opt('① 只画西段（东经 104.5 度以西）', places.filter(p => p.lon <= SCS_LON), b => [b[0], b[1], Math.min(b[2], SCS_LON), b[3]], '例如郑和下西洋讲满剌加以西的航程'),
      opt('② 只画北段（北纬 23.6 度以北）', places.filter(p => p.lat >= SCS_LAT + 0.6), b => [b[0], Math.max(b[1], SCS_LAT + 0.6), b[2], b[3]], '例如讲到刘家港、长乐出海为止'),
    ].join('\n'));
    process.exit(2);
  }
  lat0 = SCS_LAT; console.log('范围的东南角收到北纬 23 度，不露出南海');
}
const r4 = v => +v.toFixed(3);
[lon0, lat0, lon1, lat1] = [r4(lon0), r4(lat0), r4(lon1), r4(lat1)];
// 缩放级别：瓦片不超过 80 张、拼起来宽度不超过 5000 像素里最清楚的一级
const tileX = (lon, z) => Math.floor(((lon + 180) / 360) * 2 ** z);
const tileY = (lat, z) => { const r = (lat * Math.PI) / 180; return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * 2 ** z); };
const tilesAt = z => (tileX(lon1, z) - tileX(lon0, z) + 1) * (tileY(lat0, z) - tileY(lat1, z) + 1);
const fits = (z, b = [lon0, lat0, lon1, lat1]) => { const nx = tileX(b[2], z) - tileX(b[0], z) + 1, ny = tileY(b[1], z) - tileY(b[3], z) + 1; return nx * ny <= 80 && nx * 256 <= 5000; };
let z = Number(zArg || 0);
if (!z) { for (z = 9; z > 3; z--) if (fits(z)) break; }

// 地形瓦片：全机共享缓存（位置见 paths.mjs，每张约 95 KB，删掉只是下次要重新下载）；写不进去（比如在豆包工作的沙箱里）就放在片子目录里，
// 共享缓存和旧版本的缓存位置里已有的瓦片照样拿来用
const shared = path.join(cacheDir(), 'tiles');
let cache = shared;
try { mkdirSync(cache, { recursive: true }); writeFileSync(path.join(cache, '.write-test'), ''); }
catch { cache = P('data/tiles'); mkdirSync(cache, { recursive: true }); console.log(`共享缓存写不进去，地形瓦片放在 ${cache}`); }
const listDir = d => { try { return readdirSync(d).filter(f => f.endsWith('.png')); } catch { return []; } };
const local = new Set(listDir(cache));
const others = [...(cache === shared ? [] : [shared]), ...legacyCacheDirs().map(d => path.join(d, 'tiles'))].map(d => [d, new Set(listDir(d))]).filter(([, s]) => s.size);
const elsewhere = new Map(others.flatMap(([d, s]) => [...s].map(f => [f, d])));   // 文件名 → 在哪个只读缓存里
const has = (z, x, y) => local.has(`${z}_${x}_${y}.png`) || elsewhere.has(`${z}_${x}_${y}.png`);
const missingAt = (z, b = [lon0, lat0, lon1, lat1]) => { let n = 0; for (let y = tileY(b[3], z); y <= tileY(b[1], z); y++) for (let x = tileX(b[0], z); x <= tileX(b[2], z); x++) if (!has(z, x, y)) n++; return n; };
// 不下载时的退路：① 缓存里能完整覆盖范围的最清楚的一级；② 把范围收窄到缓存覆盖的部分（所有地名外扩 0.3 度仍在里面）
const tile2lon = (x, z) => (x / 2 ** z) * 360 - 180, tile2lat = (y, z) => { const n = Math.PI - (2 * Math.PI * y) / 2 ** z; return (180 / Math.PI) * Math.atan(Math.sinh(n)); };
function cachedPlan() {
  const core = [Math.min(...places.map(p => p.lon)) - 0.3, Math.min(...places.map(p => p.lat)) - 0.3, Math.max(...places.map(p => p.lon)) + 0.3, Math.max(...places.map(p => p.lat)) + 0.3];
  for (let zz = Math.min(z, 9); zz >= 4; zz--) {
    if (fits(zz) && !missingAt(zz)) return { z: zz, bbox: [lon0, lat0, lon1, lat1], how: `缓存里 ${zz} 级能完整覆盖原来的范围`, cost: zz < z ? '地形比下载的粗一级' : '' };
    // 按瓦片往里收：每次收掉缺瓦片最多的那一边的一列（一行），收到全在缓存里为止；不收进地名外扩 0.3 度的范围
    let X0 = tileX(lon0, zz), X1 = tileX(lon1, zz), Y0 = tileY(lat1, zz), Y1 = tileY(lat0, zz);
    const cX0 = tileX(core[0], zz), cX1 = tileX(core[2], zz), cY0 = tileY(core[3], zz), cY1 = tileY(core[1], zz);
    const miss = (xa, xb, ya, yb) => { let n = 0; for (let y = ya; y <= yb; y++) for (let x = xa; x <= xb; x++) if (!has(zz, x, y)) n++; return n; };
    while (miss(X0, X1, Y0, Y1)) {
      const opts = [[X0 < cX0, miss(X0, X0, Y0, Y1), () => X0++], [X1 > cX1, miss(X1, X1, Y0, Y1), () => X1--], [Y0 < cY0, miss(X0, X1, Y0, Y0), () => Y0++], [Y1 > cY1, miss(X0, X1, Y1, Y1), () => Y1--]]
        .filter(o => o[0] && o[1] > 0).sort((p, q) => q[1] - p[1]);
      if (!opts.length) break;
      opts[0][2]();
    }
    if (miss(X0, X1, Y0, Y1)) continue;
    // 瓦片边界往里收一点点再取 3 位小数：正好落在边界上会把隔壁那一列（行）也算进来
    const up = v => Math.ceil(v * 1000) / 1000, down = v => Math.floor(v * 1000) / 1000;
    const b = [Math.max(lon0, up(tile2lon(X0, zz))), Math.max(lat0, up(tile2lat(Y1 + 1, zz))), Math.min(lon1, down(tile2lon(X1 + 1, zz) - 1e-4)), Math.min(lat1, down(tile2lat(Y0, zz) - 1e-4))];
    if (fits(zz, b) && !missingAt(zz, b)) return { z: zz, bbox: b, how: `缓存里 ${zz} 级，范围收窄到经度 ${b[0]}–${b[2]}、纬度 ${b[1]}–${b[3]}（所有地名都在里面）`,
      cost: `${zz < z ? '地形粗一级、' : ''}范围小一些，镜头别拉得比地名更远` };
  }
  return null;
}
let missing = missingAt(z);
if (missing && cachedOnly) {
  const plan = cachedPlan();
  if (!plan) { console.error('缓存里的地形瓦片不够：没有哪一级能覆盖所有地名。要么征得用户同意后加 --yes 下载，要么去掉离得最远的地名'); process.exit(3); }
  z = plan.z; [lon0, lat0, lon1, lat1] = plan.bbox; missing = 0;
  console.log(`只用缓存：${plan.how}`);
}
console.log(`范围：经度 ${lon0}–${lon1}，纬度 ${lat0}–${lat1}；缩放级别 ${z}，地形瓦片 ${tilesAt(z)} 张`);
const bbox = [lon0, lat0, lon1, lat1].join(',');

// 推近的镜头补细地形（要先有 story.data.js：check 过的剧本才知道每个镜头推多近）
let patches = [];
const STORYF = P('story.data.js');
if (!noDetail && existsSync(STORYF)) {
  let ST = null;
  try { ST = JSON.parse(readFileSync(STORYF, 'utf8').replace(/^[\s\S]*?window\.STORY\s*=\s*/, '').replace(/;\s*$/, '')); } catch { console.log('story.data.js 读不出来：先 make.mjs <目录> check，再跑 map 补推近镜头的地形'); }
  if (ST) {
    const pmap = new Map(JSON.parse(readFileSync(P('places.json'), 'utf8')).places.map(p => [p.id, p]));
    const clip = b => [Math.max(b[0], lon0), Math.max(b[1], lat0), Math.min(b[2], lon1), Math.min(b[3], lat1)];
    patches = detailPlan(shots(ST, pmap, z), z).map(p => ({ ...p, box: clip(p.box).map(r4) })).filter(p => p.box[2] > p.box[0] && p.box[3] > p.box[1])
      .map(p => ({ ...p, n: (tileX(p.box[2], p.z) - tileX(p.box[0], p.z) + 1) * (tileY(p.box[1], p.z) - tileY(p.box[3], p.z) + 1) }));
    let total = 0;   // 一共最多 160 张（约 15 MB）：放大最厉害的镜头优先
    patches = patches.sort((p, q) => q.k - p.k).filter(p => (total + p.n <= 160 ? (total += p.n, true) : (console.log(`第 ${p.scenes.join('、')} 幕的细地形要 ${p.n} 张瓦片，超过总量上限，不补（这几幕底图会软一些）`), false)));
    if (cachedOnly) patches = patches.filter(p => !missingAt(p.z, p.box) || (console.log(`只用缓存：第 ${p.scenes.join('、')} 幕的细地形缓存里没有，不补`), false));
  }
} else if (!noDetail) console.log('还没有 story.data.js：写完剧本、check 通过后再跑一次 map，会给推近的镜头补清楚的地形');
const detailMissing = patches.reduce((s, p) => s + missingAt(p.z, p.box), 0);
const estMB = ((missing + detailMissing) * 95) / 1024, approved = yes || (yesUnder > 0 && estMB <= yesUnder);
if (!yes && approved && missing + detailMissing) console.log(`要下载地形瓦片 ${missing + detailMissing} 张、约 ${estMB.toFixed(1)} MB，在用户同意的 ${yesUnder} MB 以内，直接下载`);

const copyIn = (zz, b) => { // 别处的缓存只读：要用的瓦片复制到正在用的缓存里
  let n = 0;
  for (let y = tileY(b[3], zz); y <= tileY(b[1], zz); y++) for (let x = tileX(b[0], zz); x <= tileX(b[2], zz); x++) {
    const f = `${zz}_${x}_${y}.png`;
    if (!local.has(f) && elsewhere.has(f)) { try { writeFileSync(path.join(cache, f), readFileSync(path.join(elsewhere.get(f), f))); local.add(f); n++; } catch {} }
  }
  return n;
};
if (elsewhere.size) {
  const n = copyIn(z, [lon0, lat0, lon1, lat1]) + patches.reduce((s, p) => s + copyIn(p.z, p.box), 0);
  if (n) console.log(`从别处的缓存复制了 ${n} 张地形瓦片`);
}
if ((missing || detailMissing) && !approved) {
  console.log(`需要下载地形瓦片 ${missing + detailMissing} 张，约 ${(((missing + detailMissing) * 95) / 1024).toFixed(1)} MB（每张 60–120 KB）`
    + (detailMissing ? `：底图 ${missing} 张，推近镜头的细地形 ${detailMissing} 张（第 ${[...new Set(patches.filter(p => missingAt(p.z, p.box)).flatMap(p => p.scenes))].sort((a, b) => a - b).join('、')} 幕）` : ''));
  console.log('来源：AWS Terrain Tiles（Terrarium 编码的公开高程数据，片尾署名“AWS Terrain Tiles”），https://s3.amazonaws.com/elevation-tiles-prod/terrarium/');
  console.log(`缓存位置：${cache}（以后同一片地区的片子不用再下）`);
  console.log('把这些告诉用户，同意后加 --yes 再跑：node make.mjs <目录> map --yes');
  const plan = missing ? cachedPlan() : { how: '底图缓存里都有，推近镜头只用缓存里有的细地形', cost: '没补到的镜头底图会软一些' };
  console.log(plan ? `不下载也能做：加 --cached（${plan.how}${plan.cost ? '；' + plan.cost : ''}）` : '不下载的话：缓存里没有哪一级能覆盖所有地名，只能去掉离得最远的地名');
  process.exit(3);
}
const getTiles = (zz, b) => node([path.join(here, 'map/fetch_tiles.mjs'), '--bbox', b.join(','), '--z', String(zz), '--out', cache, '--yes']);
if (missing) {
  const r = getTiles(z, [lon0, lat0, lon1, lat1]);
  if (r.status) { console.error(r.stdout + r.stderr); process.exit(1); }
  console.log(`下载了 ${missing} 张地形瓦片`);
}
for (const p of patches) if (missingAt(p.z, p.box)) { const r = getTiles(p.z, p.box); if (r.status) { console.error(r.stdout + r.stderr); process.exit(1); } }
if (detailMissing) console.log(`下载了推近镜头的细地形瓦片 ${detailMissing} 张`);
mkdirSync(P('data'), { recursive: true });
const NE = path.join(root, 'data/natural-earth'), LAND = path.join(NE, 'ne_110m_land.geojson');
let r = node([path.join(here, 'map/terrain.mjs'), '--tiles', cache, '--z', String(z), '--bbox', bbox, '--style', style, '--out', P('data/terrain'), '--land', LAND, '--coast', P('data/coast.json')]);
if (r.status) { console.error(r.stdout + r.stderr); process.exit(1); }
console.log(r.stdout.trim().split("\n").filter(l => /地形|→|压掉|海面/.test(l)).slice(0, 4).join("\n"));
for (const f of readdirSync(P('data')).filter(f => /^detail_\d+/.test(f))) rmSync(P(`data/${f}`));   // 上次的细地形作废
const details = [];
patches.forEach((p, i) => {
  const rr = node([path.join(here, 'map/terrain.mjs'), '--tiles', cache, '--z', String(p.z), '--bbox', p.box.join(','), '--style', style, '--out', P(`data/detail_${i}`), '--land', LAND, '--coast', P(`data/detail_${i}_coast.json`)]);
  if (rr.status) { console.log(`第 ${p.scenes.join('、')} 幕的细地形没做成，跳过：${(rr.stderr || rr.stdout).trim().split('\n').pop()}`); return; }
  details.push(P(`data/detail_${i}.json`));
  console.log(`推近镜头的细地形 ${i + 1}：第 ${p.scenes.join('、')} 幕，${p.z} 级（底图放大 ${p.k} 倍 → ${(p.k / 2 ** (p.z - z)).toFixed(1)} 倍）`);
});

// 河流：Natural Earth 1:10m，按范围大小决定细到哪一级
const maxrank = z <= 5 ? 5 : z === 6 ? 6 : z === 7 ? 7 : 8;
r = node([path.join(here, 'map/geo_extract.mjs'), path.join(NE, 'ne_10m_rivers_lake_centerlines.geojson'), P('data/rivers.json'), '--bbox', bbox, '--maxrank', String(maxrank)]);
if (r.status) { console.error(r.stdout + r.stderr); process.exit(1); }
// 片子自己的河道（片子目录的 rivers.json，示意）：古今改道的河段换成当时的走向，随包数据里没有的小河手画（写法见 tools/map/custom_rivers.mjs）
if (existsSync(P('rivers.json'))) {
  const R = JSON.parse(readFileSync(P('data/rivers.json'), 'utf8'));
  let names;
  try { names = applyCustomRivers(R, JSON.parse(readFileSync(P('rivers.json'), 'utf8'))); } catch (e) { console.error(e.message); process.exit(1); }
  writeFileSync(P('data/rivers.json'), JSON.stringify(R));
  console.log(`片子自己的河道（示意）：${names.join('、')}`);
}
const extra = [];
if (existsSync(path.join(NE, 'ne_10m_lakes.geojson'))) {
  r = node([path.join(here, 'map/geo_extract.mjs'), path.join(NE, 'ne_10m_lakes.geojson'), P('data/lakes.json'), '--bbox', bbox, '--maxrank', String(maxrank)]);
  if (!r.status) extra.push('--lakes', P('data/lakes.json'));
}
// 山脉、沙漠、高原的名字：写进地名名单（类型 feature），和城镇一样用 places.mjs 从维基数据取代表点
const feats = [];
writeFileSync(P('data/places.packed.json'), JSON.stringify({ places: [...places, ...feats] }));
if (existsSync(P('data/coast.json'))) extra.push('--coast', P('data/coast.json'));
if (details.length) extra.push('--detail', details.join(','));
r = node([path.join(here, 'map/pack_map.mjs'), '--places', P('data/places.packed.json'), '--out', P('mapdata.js'), '--terrain', P('data/terrain.json'), '--rivers', P('data/rivers.json'), ...extra]);
if (r.status) { console.error(r.stdout + r.stderr); process.exit(1); }
const sum = r.stdout.split('\n').filter(l => /地名 \d+ 个|数据来源（写进交付说明）/.test(l));
console.log(sum.join('\n'));
console.log(`→ ${P('mapdata.js')}`);
