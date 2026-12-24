// 在维基共享资源（commons.wikimedia.org）上找公有领域的古画、文物、古籍书影。
// 用法：
//   node commons.mjs search 关键词 [关键词…]            搜文件（中英文关键词都试，如“三顧茅廬”“Zhuge Liang painting”）
//   node commons.mjs info "File:文件名" […]             许可、藏处（Credit）、年代、作者、尺寸、原图大小
//   node commons.mjs preview "File:文件名" […] --out <目录> [--width 600]
//                                                      取小缩略图（每张几百 KB），用 Read 亲眼看画面对不对
//   node commons.mjs get "File:文件名" --to <片子目录> [--width 3840] [--attribution "作品名 · 藏处"] [--mood]
//                                                      正式下载（用户同意过下载才下）：存进片子目录的 assets/img/，同时登记进 assets.json
//                                                      （来源、许可、藏处都从维基共享资源的说明里取），打印剧本里要写的图片 id；
//                                                      不给 --width 下原图（太大或是 TIFF 时会提示改用 --width 3840）。用 --out <目录> 只下载不登记
// 只用许可为 Public domain、CC0 的（CC BY 要在片尾署名，CC BY-SA 尽量不用）；优先有博物馆藏处的。
// 请求间隔 1.5 秒，带 User-Agent（维基接口限流很严）。
// 联网都走 safeFetch：接口只连 commons.wikimedia.org，图片只从 upload.wikimedia.org 下，单张不超过 30 MB，只收 png、jpg、webp（看 MIME 和文件头）。
import { writeFileSync, mkdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { safeFetch, IMAGE_MAX_BYTES } from '../safe.mjs';

const API = 'https://commons.wikimedia.org/w/api.php';
const UA = { 'User-Agent': 'stem-story-film/0.3 (education video research)' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const to = flag('--to'), width = flag('--width'), attribution = flag('--attribution'), mood = argv.includes('--mood');
if (mood) argv.splice(argv.indexOf('--mood'), 1);
const out = to ? path.join(to, 'assets/img') : flag('--out');
const [cmd, ...args] = argv;
const strip = s => (s || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();

async function api(params) {
  let last = '';
  for (let k = 0; k < 4; k++) { // 限流和网络超时都等一会儿重试
    await sleep(1500 + k * 3000);
    try {
      const r = await safeFetch(`${API}?${new URLSearchParams({ format: 'json', ...params })}`, { allow: ['commons.wikimedia.org'], headers: UA, maxBytes: 20 * 2 ** 20 });
      const t = r.body.toString('utf8');
      try { return JSON.parse(t); } catch { last = t.slice(0, 120); if (!/too many requests/i.test(t)) throw new Error(last); }
    } catch (e) { last = e.message; if (e.code === 'EBLOCKED' || e.code === 'ENONET') break; }
  }
  throw new Error(`维基接口连不上或一直限流（${last}），过几分钟再试`);
}
async function download(url) { // 下载也重试；返回 { buf, kind }
  let last = '';
  for (let k = 0; k < 3; k++) {
    await sleep(1500 + k * 3000);
    try {
      const r = await safeFetch(url, { allow: ['upload.wikimedia.org'], headers: UA, expect: 'image', maxBytes: IMAGE_MAX_BYTES, timeout: 120000 });
      if (r.ok) return { buf: r.body, kind: r.kind };
      last = `HTTP ${r.status}`;
    } catch (e) { last = e.message; if (['EBLOCKED', 'ENONET', 'ETOOBIG', 'EBADBODY'].includes(e.code)) break; }
  }
  throw new Error(`下载失败（${last}）：${url}`);
}
async function info(titles, w) {
  const j = await api({ action: 'query', titles: titles.join('|'), prop: 'imageinfo', iiprop: 'url|size|mime|extmetadata', ...(w ? { iiurlwidth: w } : {}) });
  return Object.values(j.query.pages).map(p => {
    const ii = p.imageinfo?.[0], m = ii?.extmetadata || {};
    const g = k => strip(m[k]?.value).slice(0, 300);
    return ii ? { title: p.title, page: ii.descriptionurl, url: ii.url, thumb: ii.thumburl, thumbSize: ii.thumbwidth ? `${ii.thumbwidth}x${ii.thumbheight}` : '',
      size: `${ii.width}x${ii.height}`, bytes: ii.size, mime: ii.mime, name: g('ObjectName'), desc: g('ImageDescription'), date: g('DateTimeOriginal'),
      artist: g('Artist'), credit: g('Credit'), license: g('LicenseShortName') } : { title: p.title, missing: true };
  });
}
const kb = n => `${(n / 1024).toFixed(0)} KB`;
const safeName = t => t.replace(/^File:/, '').replace(/[\\/:*?"<>|\s]+/g, '_');

if (cmd === 'search') {
  for (const q of args) {
    const j = await api({ action: 'query', list: 'search', srnamespace: '6', srlimit: '10', srsearch: q });
    console.log(`## ${q}`);
    for (const r of j.query.search) console.log(`  ${r.title} | ${strip(r.snippet).slice(0, 100)}`);
  }
} else if (cmd === 'info') {
  for (const it of await info(args)) {
    if (it.missing) { console.log(`== ${it.title}：没有这个文件`); continue; }
    const ok = /public domain|cc0|pd/i.test(it.license);
    console.log(`== ${it.title}\n  许可：${it.license}${ok ? '' : '  ← 不是公有领域，慎用'}\n  尺寸：${it.size}，原图 ${kb(it.bytes)}\n  名称：${it.name}\n  年代：${it.date}\n  作者：${it.artist}\n  出处：${it.credit}\n  说明：${it.desc}\n  页面：${it.page}`);
    if (!it.credit && !it.desc) console.log('  ！ 没有出处和说明，准确性没法核对，尽量别用');
  }
} else if (cmd === 'preview' || cmd === 'get') {
  if (!out) { console.error(cmd === 'get' ? '要给 --to <片子目录>（下载并登记）或 --out <目录>（只下载）' : '要给 --out <目录>'); process.exit(2); }
  mkdirSync(out, { recursive: true });
  const w = cmd === 'preview' ? (width || 600) : width;
  for (const it of await info(args, w)) {
    if (it.missing) { console.log(`${it.title}：没有这个文件`); continue; }
    const url = w ? it.thumb : it.url;
    if (!w && (it.bytes > IMAGE_MAX_BYTES || !/^image\/(png|jpeg|webp)$/.test(it.mime))) { // 原图太大或不是常见格式（TIFF 等）：取缩略图
      console.log(`${it.title}：原图 ${kb(it.bytes)}、${it.mime}，不直接下；加 --width 3840 取 JPEG/PNG 缩略图`); continue;
    }
    let buf, kind;
    try { ({ buf, kind } = await download(url)); } catch (e) { console.log(`${it.title}：${e.message}`); continue; }
    const ext = `.${kind}`;   // 扩展名按文件头定
    const file = path.join(out, `${cmd === 'preview' ? 'preview_' : ''}${safeName(path.basename(it.title, path.extname(it.title)))}${ext}`);
    writeFileSync(file, buf);
    console.log(`${file}  ${w ? it.thumbSize : it.size}  ${kb(buf.length)}`);
    if (cmd === 'get') {
      const src = `${it.name || it.title}${it.credit ? '；' + it.credit : ''}；图源 ${it.page}`;
      if (to) { // 下载完直接登记：省得再跑一次 ingest
        const att = attribution || [it.name || path.basename(it.title, path.extname(it.title)).replace(/^File:/, ''), it.credit].filter(Boolean).join(' · ').slice(0, 60);
        const r = spawnSync(process.execPath, [path.join(path.dirname(fileURLToPath(import.meta.url)), 'ingest.mjs'), to, '--file', path.relative(to, file).split(path.sep).join('/'), '--not-ai',
          '--source', src, '--license', it.license || '公有领域', '--attribution', att, ...(mood ? ['--mood'] : [])], { encoding: 'utf8' });
        console.log(`  ${(r.stdout || r.stderr).trim().split('\n')[0]}`);
        console.log(`  剧本里写图片 id「${path.basename(file, path.extname(file))}」${attribution ? '' : `；图注先用了维基共享资源的说明「${att}」，最好在 assets.json 里改成“作品名 · 藏处”的中文`}`);
      } else console.log(`  登记（裁切后放进 assets/img 再运行）：node $SKILL/tools/image/ingest.mjs <片子目录> --file assets/img/<文件名> --not-ai --source "${src.replace(/"/g, "'")}" --license "${it.license}" --attribution "<作品名 · 藏处>"`);
    }
  }
} else {
  console.error('用法：node commons.mjs search|info|preview|get …（见文件开头说明）');
  process.exit(2);
}
