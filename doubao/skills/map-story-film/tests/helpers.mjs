// 测试共用：临时目录、跑命令（一律不联网、不碰本机真正的缓存和地名库）、做一条最小的片子
import { spawnSync } from 'node:child_process';
import { deflateSync } from 'node:zlib';
import { mkdtempSync, writeFileSync, readFileSync, rmSync, mkdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

export const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const T = f => path.join(ROOT, 'tools', f);
const SANDBOX = mkdtempSync(path.join(tmpdir(), 'msf-test-home-'));
export const ENV = { ...process.env, MSF_NO_NET: '1', MSF_DATA_DIR: path.join(SANDBOX, 'data'), MSF_CACHE_DIR: path.join(SANDBOX, 'cache') };
export const tmp = (prefix = 'msf-') => mkdtempSync(path.join(tmpdir(), prefix));
export const rm = d => rmSync(d, { recursive: true, force: true });
// 跑一个工具：返回 { code, out }（stdout + stderr）
export function run(args, opts = {}) {
  const r = spawnSync(process.execPath, args, { encoding: 'utf8', cwd: ROOT, env: { ...ENV, ...(opts.env || {}) }, timeout: opts.timeout ?? 300000 });
  return { code: r.status, out: `${r.stdout || ''}${r.stderr || ''}` };
}
export const readJSON = f => JSON.parse(readFileSync(f, 'utf8'));
export const writeJSON = (f, o) => writeFileSync(f, JSON.stringify(o, null, 2));

// 一条不用地图的最小片子（钩子 → 片名 → 若干幕 → 片尾），scenes 插在片名和片尾之间
export function plainFilm(scenes = [], { custom = '', facts = '' } = {}) {
  const dir = tmp('msf-film-');
  const r = run([T('new.mjs'), dir, '--title', '测试片', '--kind', 'journey', '--theme', 'ink']);
  if (r.code !== 0) throw new Error(r.out);
  writeJSON(path.join(dir, 'story.json'), {
    title: '测试片', kind: 'journey', theme: 'ink', person: { name: '玄奘', token: '奘', color: 'red' }, refs: ['《测试书》卷一'],
    scenes: [{ type: 'hook', bg: 'plain', lines: ['这是一条测试用的片子'], card: { type: 'info', title: '测试', lines: ['一行说明'] } }, { type: 'title' }, ...scenes, { type: 'end', dur: 2 }],
  });
  writeFileSync(path.join(dir, 'facts.md'), `# 账本\n\n| 片中说法 | 原文 | 出处 | 备注 |\n|---|---|---|---|\n${facts}`);
  writeFileSync(path.join(dir, 'custom.js'), custom || '// 没有自定义画面\n');
  mkdirSync(path.join(dir, 'assets/img'), { recursive: true });
  return dir;
}
// 一张合法的纯色 PNG（w×h）
export function png(w = 64, h = 64, rgba = [200, 160, 90, 255]) {   // rgba 也可以是 (x, y) => [r, g, b, a]
  const crc = b => { let c = ~0; for (const x of b) { c ^= x; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; } return ~c >>> 0; };
  const chunk = (type, data) => { const len = Buffer.alloc(4), cr = Buffer.alloc(4), td = Buffer.concat([Buffer.from(type, 'ascii'), data]); len.writeUInt32BE(data.length); cr.writeUInt32BE(crc(td)); return Buffer.concat([len, td, cr]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = 6;
  const raw = Buffer.alloc(h * (w * 4 + 1));
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) raw.set(typeof rgba === 'function' ? rgba(x, y) : rgba, y * (w * 4 + 1) + 1 + x * 4);
  return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
