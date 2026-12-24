// 地形预处理：把 Terrarium 高程瓦片拼起来，算山体阴影，输出透明底的山势图层（PNG）和坐标说明（JSON）。
// 用法：node terrain.mjs --tiles <瓦片目录> --z 9 --bbox 经度0,纬度0,经度1,纬度1 --style ink|glow|qinglv --out <输出路径前缀> [--preview]
//                        [--land ne_110m_land.geojson --coast <海岸线.json>]
//   ink   浅底用：背光面和陡坡着墨，平原留白（宣纸水墨、米色纸本）
//   glow  暗底用：迎光面泛冷光，像夜里的山脊（暗金、冰蓝、蓝图）
//   qinglv 青绿古舆图：山按相对高低铺石绿到石青，背光陡坡用墨勾，平地留绢色；另外找出山峰位置（peaks），引擎在山顶画“山”形小山头
//   --land：分出海和陆地。高程在海平面以下、又和真正的海面（在粗略的陆地轮廓以外、比海平面低 10 米以上）连成一片的才算海，
//           吐鲁番、死海这类内陆洼地不会被当成海。海面铺一层淡蓝灰、不画海底起伏；--coast 再按海陆分界描出海岸线（经纬度折线）。
// 输出 <前缀>.png、<前缀>.json；--preview 另出一张合成在底色上的预览图 <前缀>_preview.png。
// Terrarium 编码：高程(米) = R×256 + G + B/256 − 32768。不依赖任何 npm 包，PNG 编解码用 Node 自带的 zlib。
import { readFileSync, writeFileSync } from 'node:fs';
import { inflateSync, deflateSync } from 'node:zlib';
import path from 'node:path';

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); return i < 0 ? dflt : argv[i + 1]; };
const dir = flag('--tiles'), z = Number(flag('--z', 9)), bbox = (flag('--bbox') || '').split(',').map(Number);
const style = flag('--style', 'ink'), outBase = flag('--out'), wantPreview = argv.includes('--preview'), landP = flag('--land'), coastP = flag('--coast');
if (!dir || !outBase || bbox.length !== 4 || bbox.some(isNaN) || !['ink', 'glow', 'qinglv'].includes(style)) {
  console.error('用法：node terrain.mjs --tiles <瓦片目录> --z 9 --bbox 经度0,纬度0,经度1,纬度1 --style ink|glow|qinglv --out <输出路径前缀> [--preview]');
  process.exit(2);
}
const nT = 2 ** z;
const tileX = lon => Math.floor(((lon + 180) / 360) * nT);
const tileY = lat => { const r = (lat * Math.PI) / 180; return Math.floor(((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2) * nT); };
const x0 = tileX(Math.min(bbox[0], bbox[2])), x1 = tileX(Math.max(bbox[0], bbox[2])), y0 = tileY(Math.max(bbox[1], bbox[3])), y1 = tileY(Math.min(bbox[1], bbox[3]));
const outPng = outBase + '.png', outJson = outBase + '.json', previewPng = wantPreview ? outBase + '_preview.png' : null;

function decodePNG(buf) {
  const sig = buf.subarray(0, 8).toString('hex');
  if (sig !== '89504e470d0a1a0a') throw new Error('not a PNG');
  let off = 8, w, h, bitDepth, colorType, idat = [];
  while (off < buf.length) {
    const len = buf.readUInt32BE(off), type = buf.toString('ascii', off + 4, off + 8), data = buf.subarray(off + 8, off + 8 + len);
    if (type === 'IHDR') { w = data.readUInt32BE(0); h = data.readUInt32BE(4); bitDepth = data[8]; colorType = data[9]; if (data[12]) throw new Error('interlaced PNG not supported'); }
    else if (type === 'IDAT') idat.push(data);
    else if (type === 'IEND') break;
    off += 12 + len;
  }
  if (bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) throw new Error(`unsupported PNG ${bitDepth}/${colorType}`);
  const bpp = colorType === 6 ? 4 : 3, stride = w * bpp, raw = inflateSync(Buffer.concat(idat)), px = Buffer.alloc(h * stride);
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
const crcTable = new Uint32Array(256).map((_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
const crc32 = b => { let c = 0xffffffff; for (const x of b) c = crcTable[(c ^ x) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const td = Buffer.concat([Buffer.from(type, 'ascii'), data]), crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(td));
  return Buffer.concat([len, td, crc]);
}
function encodeRGBA(w, h, rgba) {
  const raw = Buffer.alloc(h * (w * 4 + 1));
  for (let y = 0; y < h; y++) { raw[y * (w * 4 + 1)] = 0; rgba.copy(raw, y * (w * 4 + 1) + 1, y * w * 4, (y + 1) * w * 4); }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
}

// 拼接高程
const T = 256, W = (x1 - x0 + 1) * T, H = (y1 - y0 + 1) * T, elev = new Float32Array(W * H);
for (let ty = y0; ty <= y1; ty++) for (let tx = x0; tx <= x1; tx++) {
  const { px, bpp } = decodePNG(readFileSync(path.join(dir, `${z}_${tx}_${ty}.png`)));
  for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) {
    const i = (y * T + x) * bpp;
    elev[((ty - y0) * T + y) * W + (tx - x0) * T + x] = px[i] * 256 + px[i + 1] + px[i + 2] / 256 - 32768;
  }
}
// 个别像素的无效值（比如陕南山区里冒出 -989 米）会在山体阴影里画出黑坑：比 0.1% 分位还低 100 米以上的压回去
{
  const s = Float32Array.from(elev).sort(), floor = s[Math.floor(s.length * 0.001)] - 100;
  let n = 0;
  for (let i = 0; i < elev.length; i++) if (elev[i] < floor) { elev[i] = floor; n++; }
  if (n) console.log(`压掉了 ${n} 个异常低的高程像素（低于 ${Math.round(floor)} 米）`);
}
let emin = Infinity, emax = -Infinity;
for (const e of elev) { if (e < emin) emin = e; if (e > emax) emax = e; }

/* ───────── 海陆 ───────── */
const ZW = T * 2 ** z, worldX0 = x0 * T, worldY0 = y0 * T;
const pxOf = (lon, lat) => { const sn = Math.sin((lat * Math.PI) / 180); return [((lon + 180) / 360) * ZW - worldX0, (0.5 - Math.log((1 + sn) / (1 - sn)) / (4 * Math.PI)) * ZW - worldY0]; };
const lonLatOf = (px, py) => [+(((worldX0 + px) / ZW) * 360 - 180).toFixed(5), +((180 / Math.PI) * Math.atan(Math.sinh(Math.PI * (1 - (2 * (worldY0 + py)) / ZW)))).toFixed(5)];
let sea = null;
if (landP) {
  // 1. 粗略的陆地轮廓（Natural Earth 1:110m）按扫描线填进像素格：只用来找“真正的海”在哪里起头
  const g = JSON.parse(readFileSync(landP, 'utf8')), edges = [];
  for (const f of g.features) for (const poly of f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates) for (const ring of poly) {
    const pts = ring.map(([lo, la]) => pxOf(lo, Math.max(-85, Math.min(85, la))));
    for (let i = 0; i + 1 < pts.length; i++) { const [a, b] = [pts[i], pts[i + 1]]; if (a[1] !== b[1] && Math.max(a[1], b[1]) >= 0 && Math.min(a[1], b[1]) <= H) edges.push(a[1] < b[1] ? [a[0], a[1], b[0], b[1]] : [b[0], b[1], a[0], a[1]]); }
  }
  const land = new Uint8Array(W * H);
  for (let y = 0; y < H; y++) {
    const cy = y + 0.5, xs = [];
    for (const [ax, ay, bx, by] of edges) if (cy >= ay && cy < by) xs.push(ax + ((cy - ay) * (bx - ax)) / (by - ay));
    xs.sort((p, q) => p - q);
    for (let k = 0; k + 1 < xs.length; k += 2) for (let x = Math.max(0, Math.ceil(xs[k] - 0.5)); x < Math.min(W, Math.ceil(xs[k + 1] - 0.5)); x++) land[y * W + x] = 1;
  }
  // 2. 从“轮廓以外、低于海平面 10 米以上”的像素出发，往四周低于海平面的像素灌水
  sea = new Uint8Array(W * H);
  const q = new Int32Array(W * H);
  let qh = 0, qt = 0;
  for (let i = 0; i < W * H; i++) if (!land[i] && elev[i] < -10) { sea[i] = 1; q[qt++] = i; }
  while (qh < qt) {
    const i = q[qh++], x = i % W;
    for (const j of [x > 0 ? i - 1 : -1, x < W - 1 ? i + 1 : -1, i - W, i + W]) if (j >= 0 && j < W * H && !sea[j] && elev[j] <= 0) { sea[j] = 1; q[qt++] = j; }
  }
  // 3. 太小的陆地碎块（不到 12 个像素、又不贴边的小岛和噪点）并进海里，海岸线才干净
  const seen = new Uint8Array(W * H);
  for (let i = 0; i < W * H; i++) {
    if (sea[i] || seen[i]) continue;
    let h = 0, t = 0, edge = false; q[t++] = i; seen[i] = 1;
    while (h < t && t <= 12) { const k = q[h++], x = k % W, y = (k / W) | 0; if (x === 0 || y === 0 || x === W - 1 || y === H - 1) edge = true;
      for (const j of [x > 0 ? k - 1 : -1, x < W - 1 ? k + 1 : -1, k - W, k + W]) if (j >= 0 && j < W * H && !sea[j] && !seen[j]) { seen[j] = 1; q[t++] = j; } }
    if (t <= 12 && !edge) for (let k = 0; k < t; k++) sea[q[k]] = 1;
  }
  let n = 0; for (let i = 0; i < W * H; i++) n += sea[i];
  console.log(`海面 ${((100 * n) / (W * H)).toFixed(1)}%`);
}

// 山体阴影（光从西北来），地面分辨率按纬度换算
const latOf = yWorld => { const n = Math.PI - (2 * Math.PI * yWorld) / (T * 2 ** z); return (180 / Math.PI) * Math.atan(Math.sinh(n)); };
const az = (315 * Math.PI) / 180, alt = (40 * Math.PI) / 180;
const shade = new Float32Array(W * H), relief = new Float32Array(W * H);
for (let y = 1; y < H - 1; y++) {
  const lat = latOf(y0 * T + y), res = (156543.03392 * Math.cos((lat * Math.PI) / 180)) / 2 ** z;
  for (let x = 1; x < W - 1; x++) {
    const e = (dx, dy) => elev[(y + dy) * W + x + dx];
    const dzdx = (e(1, -1) + 2 * e(1, 0) + e(1, 1) - e(-1, -1) - 2 * e(-1, 0) - e(-1, 1)) / (8 * res);
    const dzdy = (e(-1, 1) + 2 * e(0, 1) + e(1, 1) - e(-1, -1) - 2 * e(0, -1) - e(1, -1)) / (8 * res);
    const slope = Math.atan(1.6 * Math.hypot(dzdx, dzdy)), aspect = Math.atan2(dzdy, -dzdx);
    shade[y * W + x] = Math.max(0, Math.cos(Math.PI / 2 - alt) * Math.cos(slope) + Math.sin(Math.PI / 2 - alt) * Math.sin(slope) * Math.cos(az - aspect));
    relief[y * W + x] = slope;
  }
}
// ink：背光面和陡坡着墨，平原留白；glow：迎光面和山脊泛光。都做两遍模糊，边缘柔和
// 高程按本图范围归一（低处 15% 分位起算），平原地区也能看出起伏
const sorted = Float32Array.from(elev).sort(), lowE = sorted[Math.floor(sorted.length * 0.15)], highE = sorted[Math.floor(sorted.length * 0.995)];
const ink = new Float32Array(W * H), QC = new Float32Array(W * H);   // QC：青绿的相对高度（0 平地–1 高山）
for (let i = 0; i < W * H; i++) {
  if (sea && sea[i]) continue;   // 海面不画海底起伏
  const e = elev[i], high = style === 'ink' ? Math.min(1, Math.max(0, (e - 150) / 1400)) : Math.min(1, Math.max(0, (e - lowE) / Math.max(200, highE - lowE)));
  if (style === 'qinglv') {   // 墨只勾背光的陡坡（像皴笔），颜色另算
    const dark = Math.max(0, 0.8 - shade[i]) / 0.8, hr = Math.min(1, Math.max(0, (e - lowE) / Math.max(200, highE - lowE)));
    ink[i] = Math.min(1, Math.pow(dark, 1.5) * Math.min(1, relief[i] * 1.8) * (0.35 + 0.65 * hr) * 1.25);
    QC[i] = hr;
  } else if (style === 'ink') {
    const dark = Math.max(0, 0.82 - shade[i]) / 0.82;
    ink[i] = Math.min(1, Math.pow(dark, 1.15) * (0.25 + 0.75 * high) * 1.05 + Math.min(1, relief[i] * 1.2) * 0.18 * high);
  } else {
    const lit = Math.max(0, shade[i] - 0.45) / 0.55;
    ink[i] = Math.min(1, Math.pow(lit, 1.6) * (0.15 + 0.85 * high) * 0.9 + Math.min(1, relief[i] * 1.4) * 0.22 * high);
  }
}
function blur(a, r) {
  const tmp = new Float32Array(W * H), out = new Float32Array(W * H), k = 2 * r + 1;
  for (let y = 0; y < H; y++) { let s = 0; for (let x = -r; x <= r; x++) s += a[y * W + Math.min(W - 1, Math.max(0, x))]; for (let x = 0; x < W; x++) { tmp[y * W + x] = s / k; s += a[y * W + Math.min(W - 1, x + r + 1)] - a[y * W + Math.max(0, x - r)]; } }
  for (let x = 0; x < W; x++) { let s = 0; for (let y = -r; y <= r; y++) s += tmp[Math.min(H - 1, Math.max(0, y)) * W + x]; for (let y = 0; y < H; y++) { out[y * W + x] = s / k; s += tmp[Math.min(H - 1, y + r + 1) * W + x] - tmp[Math.max(0, y - r) * W + x]; } }
  return out;
}
const soft = blur(ink, 2), wash = blur(ink, 7);
const seaA = sea ? blur(Float32Array.from(sea), 1) : null;   // 海面一层淡色，边缘柔一点
const SEA = style === 'ink' ? [48, 98, 156, 0.38] : [24, 62, 108, 0.55];   // 浅底：淡花青；暗底：深蓝
const rgba = Buffer.alloc(W * H * 4);
const qc = style === 'qinglv' ? blur(QC, 3) : null;
const ss = (a, b, x) => { const u = Math.min(1, Math.max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u); };
for (let i = 0; i < W * H; i++) {
  if (qc) {   // 青绿：石绿 → 石青按高低过渡，迎光面淡一点；墨线压在上面
    const h = qc[i], amt = ss(0.1, 0.75, h) * 0.5, blue = ss(0.6, 1.0, h), lit = 0.9 + 0.1 * shade[i];   // 淡雅：石绿为主，石青只给最高的山
    let R = (118 + (72 - 118) * blue) * lit, G = (160 + (124 - 160) * blue) * lit, B = (124 + (156 - 124) * blue) * lit, A = amt;
    const m = Math.min(1, soft[i] * 0.95 + wash[i] * 0.25) * 0.72;
    if (m > 0.003) { const tot = m + A * (1 - m); R = (34 * m + R * A * (1 - m)) / tot; G = (30 * m + G * A * (1 - m)) / tot; B = (26 * m + B * A * (1 - m)) / tot; A = tot; }
    const w = seaA ? seaA[i] * 0.42 : 0;
    if (w > 0.003) { const tot = A + w * (1 - A); R = (R * A + 70 * w * (1 - A)) / tot; G = (G * A + 128 * w * (1 - A)) / tot; B = (B * A + 150 * w * (1 - A)) / tot; A = tot; }
    rgba[i * 4] = Math.round(R); rgba[i * 4 + 1] = Math.round(G); rgba[i * 4 + 2] = Math.round(B); rgba[i * 4 + 3] = Math.round(Math.min(1, A) * 255);
    continue;
  }
  const a = Math.min(1, soft[i] * 0.75 + wash[i] * 0.45);
  const [r, g, b] = style === 'ink' ? [38, 34, 30] : [176, 204, 230];
  let A = a * (style === 'ink' ? 235 / 255 : 200 / 255), R = r, G = g, B = b;
  const w = seaA ? seaA[i] * SEA[3] : 0;
  if (w > 0.003) { const tot = A + w * (1 - A); R = (r * A + SEA[0] * w * (1 - A)) / tot; G = (g * A + SEA[1] * w * (1 - A)) / tot; B = (b * A + SEA[2] * w * (1 - A)) / tot; A = tot; }
  rgba[i * 4] = Math.round(R); rgba[i * 4 + 1] = Math.round(G); rgba[i * 4 + 2] = Math.round(B); rgba[i * 4 + 3] = Math.round(A * 255);
}
if (sea && coastP) writeFileSync(coastP, JSON.stringify({ source: 'AWS Terrain Tiles（按高程分出的海陆分界）', lines: [{ name: '海岸线', parts: coastLines(sea) }] }));
writeFileSync(outPng, encodeRGBA(W, H, rgba));
if (previewPng) { // 合成到宣纸底色上，方便肉眼检查
  const pv = Buffer.alloc(W * H * 4);
  const base = style === 'ink' ? [232, 220, 194] : style === 'qinglv' ? [230, 217, 186] : [10, 14, 30];
  for (let i = 0; i < W * H; i++) { const a = rgba[i * 4 + 3] / 255; for (let k = 0; k < 3; k++) pv[i * 4 + k] = Math.round(base[k] * (1 - a) + rgba[i * 4 + k] * a); pv[i * 4 + 3] = 255; }
  writeFileSync(previewPng, encodeRGBA(W, H, pv));
}
// 海岸线：海陆分界用“行进方块”描成折线，再化简、磨圆，换成经纬度。离图边 90 像素以内的不要（引擎会把地形四边羽化掉，海岸线也不该伸到那里）
function coastLines(m) {
  const at = (x, y) => m[y * W + x], segs = [], ends = new Map();
  const key = (x, y, v) => `${v}${x},${y}`;   // h：(x,y)-(x+1,y) 两个像素中心之间；v：(x,y)-(x,y+1)
  const P = { h: (x, y) => [x + 1, y + 0.5], v: (x, y) => [x + 0.5, y + 1] };
  for (let y = 0; y + 1 < H; y++) for (let x = 0; x + 1 < W; x++) {
    const c = at(x, y) | (at(x + 1, y) << 1) | (at(x + 1, y + 1) << 2) | (at(x, y + 1) << 3);
    if (c === 0 || c === 15) continue;
    const T_ = ['h', x, y], R_ = ['v', x + 1, y], B_ = ['h', x, y + 1], L_ = ['v', x, y];
    const pairs = { 1: [[L_, T_]], 2: [[T_, R_]], 3: [[L_, R_]], 4: [[R_, B_]], 5: [[L_, T_], [R_, B_]], 6: [[T_, B_]], 7: [[L_, B_]], 8: [[B_, L_]], 9: [[B_, T_]], 10: [[T_, R_], [B_, L_]], 11: [[B_, R_]], 12: [[R_, L_]], 13: [[R_, T_]], 14: [[T_, L_]] }[c];
    for (const [a, b] of pairs) {
      const ka = key(a[1], a[2], a[0]), kb = key(b[1], b[2], b[0]), id = segs.length;
      segs.push([ka, kb, P[a[0]](a[1], a[2]), P[b[0]](b[1], b[2])]);
      for (const k of [ka, kb]) (ends.get(k) || ends.set(k, []).get(k)).push(id);
    }
  }
  const used = new Uint8Array(segs.length), lines = [];
  for (let s0 = 0; s0 < segs.length; s0++) {
    if (used[s0]) continue;
    used[s0] = 1;
    const line = [segs[s0][2], segs[s0][3]];
    for (const dir of [1, 0]) { // 先往后接，再往前接
      let k = dir ? segs[s0][1] : segs[s0][0];
      for (;;) {
        const nx = (ends.get(k) || []).find(i => !used[i]);
        if (nx === undefined) break;
        used[nx] = 1;
        const [ka, kb, pa, pb] = segs[nx], fwd = ka === k;
        dir ? line.push(fwd ? pb : pa) : line.unshift(fwd ? pb : pa);
        k = fwd ? kb : ka;
      }
    }
    lines.push(line);
  }
  const simplify = (pts, tol) => { // Douglas–Peucker
    if (pts.length < 3) return pts;
    const keep = new Uint8Array(pts.length); keep[0] = keep[pts.length - 1] = 1;
    const st = [[0, pts.length - 1]];
    while (st.length) {
      const [a, b] = st.pop(), [ax, ay] = pts[a], [bx, by] = pts[b], L = Math.hypot(bx - ax, by - ay) || 1e-9;
      let best = -1, bi = -1;
      for (let i = a + 1; i < b; i++) { const d = Math.abs((bx - ax) * (ay - pts[i][1]) - (ax - pts[i][0]) * (by - ay)) / L; if (d > best) { best = d; bi = i; } }
      if (best > tol) { keep[bi] = 1; st.push([a, bi], [bi, b]); }
    }
    return pts.filter((_, i) => keep[i]);
  };
  const chaikin = pts => pts.length < 3 ? pts : [pts[0], ...pts.slice(0, -1).flatMap((p, i) => { const q = pts[i + 1]; return [[0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]], [0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]]]; }), pts[pts.length - 1]];
  const IN = 90, inside = ([x, y]) => x >= IN && x <= W - IN && y >= IN && y <= H - IN, parts = [];
  for (const l of lines) { // 先按边框切（原始点很密，切口误差不到一像素），再化简、磨圆
    let cur = [];
    const flush = () => { if (cur.length > 1) parts.push(chaikin(chaikin(simplify(cur, 0.7)))); cur = []; };
    for (const p of l) { if (inside(p)) cur.push(p); else flush(); }
    flush();
  }
  return parts.filter(pt => pt.length >= 2 && pt.reduce((s, p, i) => s + (i ? Math.hypot(p[0] - pt[i - 1][0], p[1] - pt[i - 1][1]) : 0), 0) >= 8).map(pt => pt.map(([x, y]) => lonLatOf(x, y)));
}

let peaks = [];
if (style === 'qinglv') {
  const S = 40, cand = [];
  for (let gy = 0; gy < H; gy += S) for (let gx = 0; gx < W; gx += S) {
    let bi = -1, be = -1e9; for (let y = gy; y < Math.min(H, gy + S); y++) for (let x = gx; x < Math.min(W, gx + S); x++) { const v = elev[y * W + x]; if (v > be) { be = v; bi = y * W + x; } }
    if (bi < 0 || (sea && sea[bi])) continue;
    const x = bi % W, y = Math.floor(bi / W); let ring = 0, n = 0;
    for (let a = 0; a < 12; a++) { const xx = Math.round(x + Math.cos(a * Math.PI / 6) * S), yy = Math.round(y + Math.sin(a * Math.PI / 6) * S); if (xx >= 0 && yy >= 0 && xx < W && yy < H) { ring += elev[yy * W + xx]; n++; } }
    const prom = be - ring / Math.max(1, n);
    if (be > lowE + 0.3 * (highE - lowE) && prom > 120) cand.push([x, y, Math.round(be), Math.round(prom)]);
  }
  peaks = cand.sort((p, q) => q[2] - p[2]).slice(0, 600);
  console.log(`山峰 ${peaks.length} 个`);
}
writeFileSync(outJson, JSON.stringify({
  source: 'AWS Terrain Tiles (Terrarium), z' + z, attribution: 'Terrain Tiles: Mapzen / AWS Open Data（含 SRTM、GMTED、ETOPO1 等来源）',
  style, bbox, z, x0, x1, y0, y1, worldX0: x0 * T, worldY0: y0 * T, width: W, height: H, elevMin: Math.round(emin), elevMax: Math.round(emax), ...(peaks.length ? { peaks } : {}),
}, null, 1));
console.log(`地形 ${W}×${H}，高程 ${Math.round(emin)}–${Math.round(emax)} 米 → ${outPng}`);
