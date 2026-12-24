// node tools/rig-grid.mjs <图片> [输出.png]：给角色图叠一张坐标格，照着写骨骼动画的 poly 和 pivot（kits/rig2d.js）。
// 细灰线每 50 像素；粗蓝线每 100 像素，上边、左边标像素数；红虚线标 0.1–0.9 的比例（写比例坐标时用）。要 ffmpeg、ffprobe。
import { spawnSync } from 'node:child_process';

const [src, outArg] = process.argv.slice(2);
if (!src) { console.error('用法：node tools/rig-grid.mjs <图片> [输出.png]'); process.exit(2); }
const out = outArg || src.replace(/(\.[^./]+)?$/, '.grid.png');
const pr = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', src], { encoding: 'utf8' });
const [W, H] = String(pr.stdout || '').trim().split('x').map(Number);
if (!W || !H) { console.error('读不出图片尺寸（要 ffprobe）：' + src); process.exit(1); }
const dec = spawnSync('ffmpeg', ['-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], { maxBuffer: W * H * 3 + (1 << 20) });
if (dec.status !== 0 || !dec.stdout || dec.stdout.length < W * H * 3) { console.error('图片解不开（要 ffmpeg）：' + src); process.exit(1); }
const px = Buffer.from(dec.stdout.subarray(0, W * H * 3));
const put = (x, y, c, a) => { if (x < 0 || y < 0 || x >= W || y >= H) return; const i = (y * W + x) * 3; for (let k = 0; k < 3; k++) px[i + k] = Math.round(px[i + k] * (1 - a) + c[k] * a); };
const GRAY = [120, 120, 120], BLUE = [30, 90, 220], RED = [220, 40, 40], WHITE = [255, 255, 255];
// 5×7 点阵数字
const FONT = { 0: ['01110', '10001', '10011', '10101', '11001', '10001', '01110'], 1: ['00100', '01100', '00100', '00100', '00100', '00100', '01110'], 2: ['01110', '10001', '00001', '00010', '00100', '01000', '11111'],
  3: ['11110', '00001', '00001', '01110', '00001', '00001', '11110'], 4: ['00010', '00110', '01010', '10010', '11111', '00010', '00010'], 5: ['11111', '10000', '11110', '00001', '00001', '10001', '01110'],
  6: ['00110', '01000', '10000', '11110', '10001', '10001', '01110'], 7: ['11111', '00001', '00010', '00100', '01000', '01000', '01000'], 8: ['01110', '10001', '10001', '01110', '10001', '10001', '01110'],
  9: ['01110', '10001', '10001', '01111', '00001', '00010', '01100'], '.': ['00000', '00000', '00000', '00000', '00000', '01100', '01100'] };
function text(s, x, y, c, k = 2) {   // 先描一圈白底，再写字
  [...s].forEach((ch, n) => { const g = FONT[ch]; if (!g) return; const ox = x + n * 6 * k;
    for (let r = 0; r < 7; r++) for (let q = 0; q < 5; q++) if (g[r][q] === '1') for (let i = -1; i <= k; i++) for (let j = -1; j <= k; j++) put(ox + q * k + i, y + r * k + j, WHITE, 0.85);
    for (let r = 0; r < 7; r++) for (let q = 0; q < 5; q++) if (g[r][q] === '1') for (let i = 0; i < k; i++) for (let j = 0; j < k; j++) put(ox + q * k + i, y + r * k + j, c, 1); });
}
for (let x = 0; x < W; x += 50) { const big = x % 100 === 0; for (let y = 0; y < H; y++) { put(x, y, big ? BLUE : GRAY, big ? 0.55 : 0.3); if (big) put(x + 1, y, BLUE, 0.4); } }
for (let y = 0; y < H; y += 50) { const big = y % 100 === 0; for (let x = 0; x < W; x++) { put(x, y, big ? BLUE : GRAY, big ? 0.55 : 0.3); if (big) put(x, y + 1, BLUE, 0.4); } }
for (let k = 1; k < 10; k++) {
  const x = Math.round(W * k / 10), y = Math.round(H * k / 10);
  for (let t = 0; t < H; t++) if (t % 10 < 6) put(x, t, RED, 0.75);
  for (let t = 0; t < W; t++) if (t % 10 < 6) put(t, y, RED, 0.75);
  text('0.' + k, x + 4, H - 22, RED); text('0.' + k, W - 46, y + 4, RED);
}
for (let x = 100; x < W; x += 100) text(String(x), x + 4, 4, BLUE);
for (let y = 100; y < H; y += 100) text(String(y), 4, y + 4, BLUE);
const enc = spawnSync('ffmpeg', ['-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', `${W}x${H}`, '-i', '-', out], { input: px });
if (enc.status !== 0) { console.error('写不出图：' + String(enc.stderr || '').slice(0, 300)); process.exit(1); }
console.log(`${out}（${W}×${H}；蓝线每 100 像素，红线是 0.1–0.9 的比例）`);
