// 登记图片（生图工具生成的 AI 图、即梦里生成后下载的、公有领域古画、自己拍的照片），写进 assets.json。
// 用法：node ingest.mjs <片子目录> [--file assets/img/xxx.jpg] [--source "即梦（人工生成）"] [--license "AI 生成（发布时需标识并声明）"] [--not-ai] [--attribution "署名"] [--fit "为什么合适"] [--mood]
//   --fit：真图（古画、文物、照片）写一句画的是什么、用在哪一幕、为什么合适（看过才写；commons.mjs get 会带上），交付说明里逐张列出给用户核对
//       node ingest.mjs <片子目录> --url look=<链接> --url zhuxi=<链接> …   生图工具给的链接：下载、存成 assets/img/<id>.jpg 并登记（plan.mjs 的清单里有提示词、有没有主角）
//   --url：只从豆包、火山方舟的图片域名下载（链接 24 小时内有效，生成完马上下），查文件头；同一个 id 再下一次就替换旧图（重新生成时用）。
//   --file：只登记这一张（来源不同的图要逐张登记，免得一张古画被记成 AI 图、或者反过来）；不给就登记 assets/img/ 里所有还没登记的图，来源、许可都记成同一个。
// evidence：观众会把这张图当真（史料图：古画画像、文物、古籍、古迹、历史照片）写 true，只营造气氛写 false。
//   AI 图一律 false；真图默认 true，拿古画只当气氛用（比如借一幅宋画表现山水）时加 --mood，画面上照样写清作品名。
// 扫描 assets/img/ 里还没登记的图；文件名以 images.json 的镜头 id 开头（如 s03_2.png）时，自动带上该镜头的提示词。
// 同时检查分辨率：16:9 成片要推拉，源图宽度最好 ≥ 2150 像素。
import { readFileSync, writeFileSync, existsSync, readdirSync, mkdirSync, rmSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { localImageProblem, safeFetch, IMAGE_MAX_BYTES } from '../safe.mjs';

const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const urls = [];
for (let u = flag('--url'); u !== undefined; u = flag('--url')) urls.push(u);
const source = flag('--source', urls.length ? '豆包工作生图（Seedream）' : '即梦（人工生成）'), notAi = argv.includes('--not-ai'), mood = argv.includes('--mood'), only = flag('--file');
const license = flag('--license', notAi ? null : 'AI 生成（发布时需标识并声明）'), attribution = flag('--attribution', null), fit = flag('--fit', null);
const [dirArg] = argv.filter(a => a !== '--not-ai' && a !== '--mood');
if (!dirArg) { console.error('用法：node ingest.mjs <片子目录> [--source 来源] [--license 许可] [--not-ai] [--attribution 署名]'); process.exit(2); }
if (notAi && !license) { console.error('非 AI 素材要写 --license（例如：公有领域、CC0、CC BY 4.0、自摄）'); process.exit(2); }
const dir = path.resolve(dirArg);
const assetsPath = path.join(dir, 'assets.json');
const assets = existsSync(assetsPath) ? JSON.parse(readFileSync(assetsPath, 'utf8')) : { assets: [] };
const plan = existsSync(path.join(dir, 'images.json')) ? JSON.parse(readFileSync(path.join(dir, 'images.json'), 'utf8')) : { shots: [] };

function imageSize(buf) { // PNG、JPEG、WebP 的宽高
  if (buf.readUInt32BE(0) === 0x89504e47) return [buf.readUInt32BE(16), buf.readUInt32BE(20)];
  if (buf[0] === 0xff && buf[1] === 0xd8) {
    let o = 2;
    while (o < buf.length) {
      if (buf[o] !== 0xff) { o++; continue; }
      const m = buf[o + 1], len = buf.readUInt16BE(o + 2);
      if (m >= 0xc0 && m <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(m)) return [buf.readUInt16BE(o + 7), buf.readUInt16BE(o + 5)];
      o += 2 + len;
    }
  }
  if (buf.toString('ascii', 0, 4) === 'RIFF' && buf.toString('ascii', 8, 12) === 'WEBP') {
    const fmt = buf.toString('ascii', 12, 16);
    if (fmt === 'VP8X') return [1 + buf.readUIntLE(24, 3), 1 + buf.readUIntLE(27, 3)];
    if (fmt === 'VP8 ') return [buf.readUInt16LE(26) & 0x3fff, buf.readUInt16LE(28) & 0x3fff];
    if (fmt === 'VP8L') { const b = buf.readUInt32LE(21); return [1 + (b & 0x3fff), 1 + ((b >> 14) & 0x3fff)]; }
  }
  return [0, 0];
}

// 生图工具给的链接：下载并登记（豆包工作的链接 aka.doubaocdn.com 会跳到 *.byteimg.com；火山方舟的在 *.volces.com 这些域名）
const GEN_HOSTS = ['aka.doubaocdn.com', '.doubaocdn.com', '.byteimg.com', '.volces.com', '.volccdn.com', '.bytepluses.com', '.byteplus.com'];
if (urls.length) {
  if (notAi) { console.error('--url 只用来下载生图工具生成的 AI 图；古画用 commons.mjs get，别的真图放进 assets/img/ 后用 --file 登记'); process.exit(2); }
  const jobs = urls.map(u => { const m = /^([A-Za-z][\w-]*)=(https:\/\/\S+)$/.exec(u); if (!m) { console.error(`--url 写成 id=链接（id 用英文字母开头）：${u}`); process.exit(2); } return { id: m[1], url: m[2] }; });
  mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
  let bad = 0;
  const one = async ({ id, url }) => {
    let res;
    try { res = await safeFetch(url, { allow: GEN_HOSTS, expect: 'image', maxBytes: IMAGE_MAX_BYTES, timeout: 120000 }); }
    catch (e) { bad++; console.error(`${id} 下载失败：${e.message}（链接过期了就重新生成这一张）`); return; }
    if (!res.ok) { bad++; console.error(`${id} 下载失败（HTTP ${res.status}）：链接过期了就重新生成这一张`); return; }
    const file = `assets/img/${id}.${res.kind}`, buf = res.body, [w, h] = imageSize(buf);
    for (const a of assets.assets.filter(x => x.id === id)) if (a.file !== file) rmSync(path.join(dir, a.file), { force: true });   // 同一个 id 重新生成：旧图删掉
    assets.assets = assets.assets.filter(x => x.id !== id);
    writeFileSync(path.join(dir, file), buf);
    const shot = plan.shots.find(x => x.id === id);
    assets.assets.push({ id, file, kind: 'ai', ai: true, evidence: false, ...(shot?.person ? { imagined: true } : {}), source, license,
      ...(shot ? { shot: shot.id, use: shot.use || '', prompt: shot.prompt } : {}), size: `${w}x${h}`, created: new Date().toISOString(), sha256: createHash('sha256').update(buf).digest('hex') });
    console.log(`${id} → ${file}（${w}×${h}${shot ? '' : '，images.json 里没有这个 id，没记提示词'}${shot?.person ? '，有主角：画面标“AI 想象”' : ''}）`);
  };
  for (let i = 0; i < jobs.length; i += 4) await Promise.all(jobs.slice(i, i + 4).map(one));   // 4 张一起下
  writeFileSync(assetsPath, JSON.stringify(assets, null, 1));
  console.log(`下载登记 ${jobs.length - bad} 张${bad ? `，${bad} 张失败` : ''} → ${assetsPath}`);
  if (process.platform === 'darwin') console.log('下一步：node ocr.mjs assets/img 查图里有没有字（有字就重新生成那一张）');
  process.exit(bad ? 1 : 0);
}

const imgDir = path.join(dir, 'assets/img');
if (only && !/^assets\/img\/[^/]+$/.test(only.replace(/^\.\//, ''))) { console.error('--file 要写 assets/img/ 下的文件，如 assets/img/xuanzang.jpg（先把图放进去）'); process.exit(2); }
const files = only ? [path.basename(only)] : existsSync(imgDir) ? readdirSync(imgDir).filter(f => /\.(png|jpe?g|webp)$/i.test(f)).sort() : [];
let added = 0;
for (const f of files) {
  const file = `assets/img/${f}`;
  if (assets.assets.some(a => path.normalize(a.file) === path.normalize(file))) { if (only) console.log(`${file} 已经登记过`); continue; }
  const bad = localImageProblem(dir, file);   // 只登记片子目录里真正的 png/jpg/webp（文件头对得上、不超过 30 MB、不是指到外面的链接）
  if (bad) { console.log(`跳过：${bad}`); continue; }
  const buf = readFileSync(path.join(dir, file));
  const [w, h] = imageSize(buf);
  const stem = path.basename(f, path.extname(f));
  const shot = plan.shots.find(s => stem === s.id || stem.startsWith(s.id + '_'));
  if (notAi && !fit) console.log(`  提醒：${stem} 是真图，没写 --fit（画的是什么、用在哪一幕、为什么合适）；交付说明要逐张列出给用户核对`);
  assets.assets.push({ id: stem, file, kind: notAi ? 'image' : 'ai', ai: !notAi, evidence: notAi && !mood, source, license, ...(attribution ? { attribution } : {}), ...(fit ? { fit } : {}),
    ...(shot ? { shot: shot.id, use: shot.use || '', prompt: shot.prompt } : {}), size: `${w}x${h}`, created: new Date().toISOString(),
    sha256: createHash('sha256').update(buf).digest('hex') });
  added++;
  const warn = w && w < 2150 ? `（宽 ${w}px：当整屏背景推拉会糊，最好 ≥ 2150px；放在画框里当小图不受影响）` : '';
  console.log(`登记 ${file}：${w}×${h}${shot ? `，镜头 ${shot.id}` : '，没对上 images.json 里的镜头'}${warn}`);
}
writeFileSync(assetsPath, JSON.stringify(assets, null, 1));
console.log(`新登记 ${added} 张，共 ${assets.assets.length} 条 → ${assetsPath}`);
if (added > 1 && !only) console.log(`这 ${added} 张的来源、许可都记成了“${source}”${notAi ? '（真图）' : '（AI 图）'}；不是同一个来源的，打开 assets.json 改，或者删掉这几条用 --file 逐张登记`);
if (added && !notAi) console.log('下一步：node ocr.mjs assets/img 检查图里有没有字');
