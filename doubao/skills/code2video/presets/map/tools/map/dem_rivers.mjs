// 从高程瓦片推算河道：Natural Earth 里没有的小河（赤水河、淝水之类），在给定的途经点之间沿谷底找一条路径。
// 做法：拼接高程 → 相邻途经点之间求“代价最小路径”（每走一格的代价随高出谷底的高度平方增长，所以路径贴着谷底走）。
// 途经点用地名表里沿河城镇、渡口的坐标，按上游到下游排；每个点先吸附到附近最低的格子。
// 结果是“由高程数据推算的河道（示意）”：片尾照常署名 AWS Terrain Tiles，并注明“河道为推算示意”。
// 用法：node dem_rivers.mjs --tiles <瓦片目录> --z 9 --bbox 经度0,纬度0,经度1,纬度1 --out rivers_dem.json
//         --trace "赤水河:经度,纬度>经度,纬度>…>经度,纬度"   （可写多个 --trace）
//         [--snap 6]  途经点吸附半径（像素）  [--soft 30]  高出谷底多少米代价翻倍左右，越小越贴谷底
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { inflateSync } from 'node:zlib';
import path from 'node:path';

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); return i < 0 ? dflt : argv[i + 1]; };
const all = name => argv.flatMap((a, i) => (a === name ? [argv[i + 1]] : []));
const dir = flag('--tiles'), z = Number(flag('--z', 9)), bbox = (flag('--bbox') || '').split(',').map(Number), out = flag('--out');
const traces = all('--trace'), snapR = Number(flag('--snap', 6));
if (!dir || !out || bbox.length !== 4 || bbox.some(isNaN) || !traces.length) {
  console.error('用法：node dem_rivers.mjs --tiles <瓦片目录> --z 9 --bbox 经度0,纬度0,经度1,纬度1 --out rivers_dem.json --trace "名字:经度,纬度>经度,纬度>…" [--snap 6]');
  process.exit(2);
}

/* 拼接高程（Terrarium：高程 = R×256 + G + B/256 − 32768） */
function decodePNG(buf) {
  let off = 8, w, h, ct, idat = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off), type = buf.toString('ascii', off + 4, off + 8), data = buf.subarray(off + 8, off + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); ct = data[9]; }
    else if (type === 'IDAT') idat.push(data); else if (type === 'IEND') break;
    off += 12 + len;
  }
  const bpp = ct === 6 ? 4 : 3, stride = w * bpp, raw = inflateSync(Buffer.concat(idat)), px = Buffer.alloc(h * stride);
  for (let y = 0; y < h; y++) {
    const f = raw[y * (stride + 1)], src = raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1));
    for (let i = 0; i < stride; i++) {
      const a = i >= bpp ? px[y * stride + i - bpp] : 0, b = y ? px[(y - 1) * stride + i] : 0, c = y && i >= bpp ? px[(y - 1) * stride + i - bpp] : 0;
      let v = src[i];
      if (f === 1) v += a; else if (f === 2) v += b; else if (f === 3) v += (a + b) >> 1;
      else if (f === 4) { const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c); v += pa <= pb && pa <= pc ? a : pb <= pc ? b : c; }
      px[y * stride + i] = v & 255;
    }
  }
  return { w, h, bpp, px };
}
const nT = 2 ** z, T = 256, WORLD = T * nT;
const tileX = lon => Math.floor(((lon + 180) / 360) * nT);
const tileY = lat => { const r = (lat * Math.PI) / 180; return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * nT); };
const x0 = tileX(Math.min(bbox[0], bbox[2])), x1 = tileX(Math.max(bbox[0], bbox[2])), y0 = tileY(Math.max(bbox[1], bbox[3])), y1 = tileY(Math.min(bbox[1], bbox[3]));
const W = (x1 - x0 + 1) * T, H = (y1 - y0 + 1) * T, N = W * H, elev = new Float32Array(N);
for (let ty = y0; ty <= y1; ty++) for (let tx = x0; tx <= x1; tx++) {
  const f = path.join(dir, `${z}_${tx}_${ty}.png`);
  if (!existsSync(f)) { console.error(`缺瓦片 ${f}：先用 fetch_tiles.mjs 下载同一范围`); process.exit(1); }
  const { px, bpp } = decodePNG(readFileSync(f));
  for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) {
    const i = (y * T + x) * bpp;
    elev[((ty - y0) * T + y) * W + (tx - x0) * T + x] = px[i] * 256 + px[i + 1] + px[i + 2] / 256 - 32768;
  }
}
const toLonLat = (px, py) => {
  const X = x0 * T + px + 0.5, Y = y0 * T + py + 0.5;
  return [(X / WORLD) * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - (2 * Y) / WORLD))) * 180) / Math.PI];
};
const toPix = (lon, lat) => {
  const s = Math.sin((lat * Math.PI) / 180);
  return [((lon + 180) / 360) * WORLD - x0 * T, (0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * WORLD - y0 * T];
};

/* 最小代价路径（Dijkstra）：代价 = 步长 × (1 + ((高程 − 段内参考高程) / soft)²) */
const soft = Number(flag('--soft', 30));
const heapK = new Float64Array(N * 2), heapV = new Int32Array(N * 2);
let hn = 0;
const push = (k, v) => { let i = hn++; while (i > 0) { const p = (i - 1) >> 1; if (heapK[p] <= k) break; heapK[i] = heapK[p]; heapV[i] = heapV[p]; i = p; } heapK[i] = k; heapV[i] = v; };
const pop = () => {
  const v = heapV[0], k = heapK[--hn], vv = heapV[hn];
  let i = 0;
  while (true) { let c = 2 * i + 1; if (c >= hn) break; if (c + 1 < hn && heapK[c + 1] < heapK[c]) c++; if (heapK[c] >= k) break; heapK[i] = heapK[c]; heapV[i] = heapV[c]; i = c; }
  heapK[i] = k; heapV[i] = vv;
  return v;
};
const NB = [[-1, -1, Math.SQRT2], [0, -1, 1], [1, -1, Math.SQRT2], [-1, 0, 1], [1, 0, 1], [-1, 1, Math.SQRT2], [0, 1, 1], [1, 1, Math.SQRT2]];
const dist = new Float64Array(N), prev = new Int32Array(N);
function leastCost(a, b) {
  dist.fill(Infinity); prev.fill(-1); hn = 0;
  const zRef = Math.min(elev[a], elev[b]);
  dist[a] = 0; push(0, a);
  while (hn) {
    const c = pop();
    if (c === b) break;
    const dc = dist[c];
    if (heapK[0] < 0) break;
    const cx = c % W, cy = (c - cx) / W;
    for (const [dx, dy, len] of NB) {
      const nx = cx + dx, ny = cy + dy;
      if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
      const n = ny * W + nx, h = Math.max(0, elev[n] - zRef) / soft;
      const nd = dc + len * (1 + h * h);
      if (nd < dist[n]) { dist[n] = nd; prev[n] = c; push(nd, n); }
    }
  }
  if (prev[b] < 0 && a !== b) return null;
  const out = [];
  for (let i = b; i >= 0; i = prev[i]) { out.push([i % W, Math.floor(i / W)]); if (i === a) break; }
  return out.reverse();
}
function snap([px, py]) { // 吸附到附近最低的格子（城镇坐标常离河道一两公里）
  let best = Infinity, bi = -1;
  for (let dy = -snapR; dy <= snapR; dy++) for (let dx = -snapR; dx <= snapR; dx++) {
    if (dx * dx + dy * dy > snapR * snapR) continue;
    const x = Math.round(px) + dx, y = Math.round(py) + dy;
    if (x < 0 || y < 0 || x >= W || y >= H) continue;
    const i = y * W + x;
    if (elev[i] < best) { best = elev[i]; bi = i; }
  }
  if (bi < 0) { console.error(`途经点 ${toLonLat(px, py).map(v => v.toFixed(3)).join(',')} 不在 --bbox 范围里`); process.exit(1); }
  return bi;
}
function simplify(pts, tol) { // Douglas–Peucker
  if (pts.length < 3) return pts;
  const keep = new Uint8Array(pts.length); keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let md = 0, mi = -1;
    const [ax, ay] = pts[a], [bx, by] = pts[b], L = Math.hypot(bx - ax, by - ay) || 1e-9;
    for (let i = a + 1; i < b; i++) { const d = Math.abs((bx - ax) * (ay - pts[i][1]) - (ax - pts[i][0]) * (by - ay)) / L; if (d > md) { md = d; mi = i; } }
    if (md > tol) { keep[mi] = 1; stack.push([a, mi], [mi, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}
function chaikin(pts, n = 2) {
  for (let k = 0; k < n; k++) {
    const o = [pts[0]];
    for (let i = 0; i < pts.length - 1; i++) { const [a, b] = [pts[i], pts[i + 1]]; o.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]], [0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]); }
    o.push(pts[pts.length - 1]); pts = o;
  }
  return pts;
}

const lines = [];
for (const spec of traces) {
  const [name, route] = spec.split(':');
  const wps = route.split('>').map(p => snap(toPix(...p.split(',').map(Number))));
  const pix = [];
  for (let w = 1; w < wps.length; w++) {
    const seg = leastCost(wps[w - 1], wps[w]);
    if (!seg) { console.error(`「${name}」第 ${w} 段找不到路径`); process.exit(1); }
    pix.push(...(w > 1 ? seg.slice(1) : seg));
  }
  const pts = chaikin(simplify(pix, 0.6)).map(([x, y]) => toLonLat(x, y).map(v => +v.toFixed(5)));
  const kmPerPx = (40075 * Math.cos((((bbox[1] + bbox[3]) / 2) * Math.PI) / 180)) / WORLD;
  let steps = 0; for (let i = 1; i < pix.length; i++) steps += Math.hypot(pix[i][0] - pix[i - 1][0], pix[i][1] - pix[i - 1][1]);
  const zs = wps.map(i => Math.round(elev[i]));
  lines.push({ name, name_zh: name, featurecla: 'River (DEM-derived, schematic)', parts: [pts] });
  console.log(`${name}：${wps.length} 个途经点，河道长约 ${(steps * kmPerPx).toFixed(0)} 公里，${pts.length} 点；途经点高程 ${zs.join(' → ')} 米`);
  if (zs.some((z, i) => i && z > zs[i - 1] + 30)) console.log('  提醒：途经点高程不是从上游往下游递减，检查顺序是否写反、点是否落在河道上');
}
writeFileSync(out, JSON.stringify({ source: `AWS Terrain Tiles 高程推算的河道（示意），z${z}`, bbox, lines, polygons: [] }));
console.log(`→ ${out}。片尾写“河道由 AWS Terrain Tiles 高程推算，为示意”`);
