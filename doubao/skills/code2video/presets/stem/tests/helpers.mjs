// 测试共用：临时目录、跑命令（一律不联网）、做一条最小的数理片
import { spawnSync } from 'node:child_process';
import { deflateSync } from 'node:zlib';
import { mkdtempSync, writeFileSync, readFileSync, rmSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const T = f => path.join(ROOT, 'tools', f);
export const ENV = { ...process.env, MSF_NO_NET: '1' };
export const tmp = (prefix = 'msf-') => mkdtempSync(path.join(tmpdir(), prefix));
export const rm = d => rmSync(d, { recursive: true, force: true });
// 跑一个工具：返回 { code, out }（stdout + stderr）
export function run(args, opts = {}) {
  const r = spawnSync(process.execPath, args, { encoding: 'utf8', cwd: ROOT, env: { ...ENV, ...(opts.env || {}) }, timeout: opts.timeout ?? 300000 });
  return { code: r.status, out: `${r.stdout || ''}${r.stderr || ''}` };
}
export const readJSON = f => JSON.parse(readFileSync(f, 'utf8'));
export const writeJSON = (f, o) => writeFileSync(f, JSON.stringify(o, null, 2));
// 读编译出来的 STORY（story.data.js）
export const storyData = dir => JSON.parse(readFileSync(path.join(dir, 'story.data.js'), 'utf8').replace(/^[\s\S]*?window\.STORY\s*=\s*/, '').replace(/;\s*$/, ''));
export const qaJSON = dir => readJSON(path.join(dir, 'out', 'qa.json'));
// 某一时刻质检看到的那份登记：画面上的字（texts，带包围盒）和形状（shapes）。先跑过 check（生成 film.html）
export async function regAt(dir, t) {
  const { launch } = await import(pathToFileURL(T('cdp.mjs')).href);
  const b = await launch({});
  try {
    const page = await b.open(pathToFileURL(path.join(dir, 'film.html')).href);
    await page.run('window.__ready');
    return await page.run(`__qa(${Number(t)})`);
  } finally { await b.close(); }
}

// 一条最小的数理片（钩子 → 片名 → 若干幕 → 片尾）。o：vars、assume、facts（追加到账本的行）、custom（custom.js）、extra（全片字段）
export function mathFilm(scenes = [], o = {}) {
  const dir = tmp('msf-film-');
  const r = run([T('new.mjs'), dir, '--title', '测试片', '--theme', 'gold']);
  if (r.code !== 0) throw new Error(r.out);
  writeJSON(path.join(dir, 'story.json'), {
    title: '测试片', theme: 'gold', vars: o.vars || { p: '1 - prod(k=0..22, (365-k)/365)' }, assume: o.assume ?? [], refs: ['人教版初中数学 九年级 概率初步'], ...(o.extra || {}),
    scenes: [{ type: 'hook', lines: ['这是一条测试用的片子'], big: { text: '测试片', line: 1 } }, { type: 'title' }, ...scenes, { type: 'end', dur: 2 }],
  });
  writeFileSync(path.join(dir, 'facts.md'), `# 账本\n\n| 片中说法 | 口径 | 出处 |\n|---|---|---|\n| 一年 365 天 | 不算闰日 | 教材 |\n${o.facts || ''}`);
  writeFileSync(path.join(dir, 'custom.js'), o.custom || '// 没有自定义画面\n');
  mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
  return dir;
}
// 一张合法的纯色 PNG（w×h）
export function png(w = 64, h = 64, rgba = [200, 160, 90, 255]) {
  const crc = b => { let c = ~0; for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; } return ~c >>> 0; };
  const chunk = (type, data) => { const len = Buffer.alloc(4), cr = Buffer.alloc(4), td = Buffer.concat([Buffer.from(type, 'ascii'), data]); len.writeUInt32BE(data.length); cr.writeUInt32BE(crc(td)); return Buffer.concat([len, td, cr]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  const raw = Buffer.alloc(h * (w * 4 + 1));
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) raw.set(rgba, y * (w * 4 + 1) + 1 + x * 4);
  return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
