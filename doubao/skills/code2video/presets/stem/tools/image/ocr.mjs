// 检查图片里有没有字：node ocr.mjs <图片或目录…> [--max 1]
// 生图要求“画面里不出现任何文字”，识别出的字数超过 --max（默认 1）就判不合格，要重新生成或换一张。
// 只在 macOS 上可用（Vision 框架，第一次用时自动编译 ocr.swift 并缓存）。不合格时退出码为 1。
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { homedir, platform, tmpdir } from 'node:os';
import { createHash } from 'node:crypto';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const argv = process.argv.slice(2);
const mi = argv.indexOf('--max');
const max = mi >= 0 ? Number(argv.splice(mi, 2)[1]) : 1;
if (!argv.length) { console.error('用法：node ocr.mjs <图片或目录…> [--max 1]'); process.exit(2); }
if (platform() !== 'darwin') { console.error('OCR 只在 macOS 上可用；请人工逐张检查图里有没有字'); process.exit(2); }
const src = path.join(path.dirname(fileURLToPath(import.meta.url)), 'ocr.swift');
const hash = createHash('sha1').update(readFileSync(src)).digest('hex').slice(0, 10);
// 编译结果按源码哈希缓存；~/Library/Caches 写不进去（沙箱）时编到临时目录（不写 skill 目录）
// 10-23 由 math-story-film 改名：旧名字下已经编好的也认，新编的放新名字下
const dirs = [path.join(homedir(), 'Library/Caches/stem-story-film'), path.join(homedir(), 'Library/Caches/math-story-film'), path.join(homedir(), 'Library/Caches/map-story-film'), path.join(homedir(), 'Library/Caches/vibe-knowledge-film'), path.join(tmpdir(), 'stem-story-film-encoder')];
let bin = dirs.map(d => path.join(d, `ocr-${hash}`)).find(b => existsSync(b));
if (!bin) for (const d of [dirs[0], dirs[dirs.length - 1]]) {
  try { mkdirSync(d, { recursive: true }); } catch { continue; }
  const b = path.join(d, `ocr-${hash}`);
  if (spawnSync('swiftc', ['-O', '-suppress-warnings', src, '-o', b], { stdio: 'inherit' }).status === 0 && existsSync(b)) { bin = b; break; }
}
if (!bin) { console.error('编译 ocr.swift 失败（需要 Xcode 命令行工具）'); process.exit(2); }
const files = argv.flatMap(p => statSync(p).isDirectory()
  ? readdirSync(p).filter(f => /\.(png|jpe?g|webp)$/i.test(f)).sort().map(f => path.join(p, f)) : [p]);
const r = spawnSync(bin, files, { encoding: 'utf8' });
let bad = 0;
for (const line of r.stdout.trim().split('\n').filter(Boolean)) {
  const o = JSON.parse(line);
  if (o.error) { console.log(`? ${o.file}：${o.error}`); bad++; continue; }
  const ok = o.count <= max;
  if (!ok) bad++;
  console.log(`${ok ? '✓' : '✗'} ${o.file}：${o.count ? `识别出 ${o.count} 个字「${o.text.slice(0, 40)}」` : '没有字'}`);
}
console.log(bad ? `${bad} 张不合格（图里有字）：重新生成，或在提示词里再强调“不要任何文字”` : `全部合格（${files.length} 张）`);
process.exit(bad ? 1 : 0);
