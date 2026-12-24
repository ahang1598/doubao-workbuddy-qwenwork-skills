// 从维基文库取古籍原文存到本地，再按关键词逐字找出原句（不经过模型转述，引文就不会被改写）。
// 用法：
//   node wikisource.mjs search 大慈恩寺三藏法師傳              找页面名（卷名要按维基文库的写法，繁体）
//   node wikisource.mjs toc 三國志                            列出这部书的全部子页面（卷名、卷号补不补零以这里为准）
//   node wikisource.mjs get "大慈恩寺三藏法師傳/卷一" ["书/卷" …] [--out <目录>] [--find 关键词 …]
//                                                              取一卷或几卷原文 → <目录>/<页面名>.txt（默认 sources/）；
//                                                              带 --find 时取完马上在这几卷里找关键词（一次命令做完取书和找原句）
//   node wikisource.mjs find sources/大慈恩寺三藏法師傳_卷一.txt 過所 李大亮 [--ctx 40] [--max 8]   （第一个参数也可以是目录：找里面所有 .txt）
//                                                              逐字找出含关键词的句子，前后各带 ctx 个字；关键词简繁都试；
//                                                              落在〈〉里的（《三国志》的裴注等后人注文）标“注文”，引用时要写“裴注引某书”
// 维基文库限流很严：请求间隔 1.5 秒，带 User-Agent；同一卷取一次存下来，之后只在本地找。
import { writeFileSync, readFileSync, mkdirSync, existsSync, statSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { safeFetch } from '../safe.mjs';

const UA = { 'User-Agent': 'map-story-film/0.2 (education video research)' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const outDir = flag('--out', 'sources'), ctxN = Number(flag('--ctx', 40)), maxN = Number(flag('--max', 8));
const fi = argv.indexOf('--find'), findKeys = fi >= 0 ? argv.splice(fi).slice(1) : [];   // --find 后面的都是关键词
const [cmd, ...args] = argv;
const API = 'https://zh.wikisource.org/w/api.php';
async function api(params) {
  let last = '';
  for (let k = 0; k < 4; k++) {
    await sleep(1500 + k * 3000);
    try {
      const r = await safeFetch(`${API}?${new URLSearchParams({ format: 'json', formatversion: '2', ...params })}`, { allow: ['zh.wikisource.org'], headers: UA, maxBytes: 30 * 2 ** 20, timeout: 60000 }), t = r.body.toString('utf8');
      if (r.status === 429 || /too many requests/i.test(t)) { last = '限流'; continue; }
      return JSON.parse(t);
    } catch (e) { last = e.message; if (e.code === 'EBLOCKED' || e.code === 'ENONET') break; }
  }
  throw new Error(`维基文库连不上或一直限流（${last}），过几分钟再试`);
}
// 常用简繁对照（只覆盖找关键词时最常碰到的字；找不到时换繁体再试）
const PAIRS = '长長 东東 门門 关關 过過 传傳 军軍 将將 国國 汉漢 凉涼 灵靈 宝寶 经經 论論 师師 寺寺 罗羅 弥彌 迦迦 于於 余餘 万萬 里里 发發 归歸 还還 进進 远遠 边邊 战戰 时時 岁歲 华華 杀殺 谓謂 请請 敕敕 诏詔 书書 记記 问問 为為 无無 与與 这這 来來 从從 后後 处處 见見 观觀 应應 难難 闻聞 马馬 乌烏 鸟鳥 龙龍 凤鳳 风風 云雲 两兩 卫衛 烽烽 碛磧 沙沙 达達 颇頗 亲親 赐賜 兴興 复復 数數 众眾 业業 义義 尽盡 诸諸 说說 读讀 译譯 卷卷';
const S2T = new Map(), T2S = new Map();
for (const p of PAIRS.split(' ')) { const [s, t] = [...p]; S2T.set(s, t); T2S.set(t, s); }
const toT = s => [...s].map(c => S2T.get(c) || c).join(''), toS = s => [...s].map(c => T2S.get(c) || c).join('');

if (cmd === 'toc') {
  for (const book of args) {
    const titles = [];
    let cont = {};
    do {
      const j = await api({ action: 'query', list: 'allpages', apprefix: `${book}/`, apnamespace: '0', aplimit: '500', ...cont });
      titles.push(...(j.query?.allpages || []).map(p => p.title));
      cont = j.continue ? { apcontinue: j.continue.apcontinue } : null;
    } while (cont);
    // 书的首页上，各卷链接的文字往往带篇名（如“卷三十二 蜀書二 先主傳”），一起列出来，省得凭记忆对卷次
    const names = new Map();
    try {
      const h = (await api({ action: 'parse', page: book, prop: 'text', redirects: '1' })).parse?.text || '';
      for (const m of h.matchAll(/<a [^>]*title="([^"]+)"[^>]*>([\s\S]*?)<\/a>/g)) {
        const t = m[1].replace(/&amp;/g, '&'), label = m[2].replace(/<[^>]+>/g, '').trim();
        if (t.startsWith(`${book}/`) && label && label !== t.slice(book.length + 1)) names.set(t, (names.get(t) ? names.get(t) + ' ' : '') + label);
      }
      // 篇名常在链接外面（“卷三十二 先主傳”只有“卷三十二”是链接）：取链接后面同一行的文字
      for (const m of h.matchAll(/<a [^>]*title="([^"]+)"[^>]*>[\s\S]*?<\/a>([^<\n]{1,30})/g)) {
        const t = m[1].replace(/&amp;/g, '&'), tail = m[2].replace(/&nbsp;/g, ' ').trim();
        if (t.startsWith(`${book}/`) && tail && !/^[，。、；]/.test(tail)) names.set(t, `${names.get(t) || ''} ${tail}`.trim());
      }
    } catch {}
    console.log(`## ${book}（${titles.length} 页）`);
    if (!titles.length) console.log('  没有子页面：书名可能不对，先用 search 找');
    else if (names.size) for (const t of titles) console.log(`  ${t.slice(book.length + 1)}${names.get(t) ? '  ' + names.get(t) : ''}`);
    else console.log(titles.map(t => t.slice(book.length + 1)).join('  '));
  }
} else if (cmd === 'search') {
  for (const q of args) {
    const j = await api({ action: 'query', list: 'search', srsearch: q, srlimit: '15', srnamespace: '0' });
    console.log(`## ${q}`);
    for (const r of j.query.search) console.log(`  ${r.title}`);
  }
} else if (cmd === 'get') {
  mkdirSync(outDir, { recursive: true });
  const got = [];
  for (const page of args) {
    const j = await api({ action: 'parse', page, prop: 'text', redirects: '1' });
    if (j.error) { console.log(`${page}：${j.error.info}（用 search 找准页面名）`); continue; }
    const html = j.parse.text;
    const text = html.replace(/<sup[\s\S]*?<\/sup>/g, '').replace(/<(style|script)[\s\S]*?<\/\1>/g, '').replace(/<br\s*\/?>/g, '\n').replace(/<\/(p|div|h\d|li|tr)>/g, '\n')
      .replace(/<[^>]+>/g, '').replace(/&#(\d+);/g, (_, n) => String.fromCodePoint(+n)).replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
      .replace(/\[编辑\]/g, '').replace(/\n{3,}/g, '\n\n').trim();
    const file = path.join(outDir, `${page.replace(/[\\/:*?"<>|]/g, '_')}.txt`);
    writeFileSync(file, `来源：https://zh.wikisource.org/wiki/${encodeURIComponent(page)}（取于 ${new Date().toISOString().slice(0, 10)}）\n\n${text}\n`);
    console.log(`${file}  ${[...text].length} 字`);
    got.push(file);
  }
  if (findKeys.length) findAll(got, findKeys);
} else if (cmd === 'find') {
  const [file, ...keys] = args;
  if (!file || !existsSync(file) || !keys.length) { console.error('用法：node wikisource.mjs find <原文.txt 或目录> 关键词…'); process.exit(2); }
  findAll(statSync(file).isDirectory() ? readdirSync(file).filter(f => f.endsWith('.txt')).sort().map(f => path.join(file, f)) : [file], keys);
} else {
  console.error('用法：node wikisource.mjs search 书名 | toc 书名 | get "页面名" … [--out 目录] [--find 关键词…] | find <原文.txt 或目录> 关键词… [--ctx 40] [--max 8]');
  process.exit(2);
}

// 在几卷原文里找：只列找到的卷，最后说哪些关键词哪一卷都没有
function findAll(files, keys) {
  const hit = new Set();
  for (const f of files) {
    const lines = findIn(f, keys, hit);
    if (lines.length) console.log(`${files.length > 1 ? `\n== ${path.basename(f, '.txt')}\n` : ''}${lines.join('\n')}`);
  }
  const miss = keys.filter(k => !hit.has(k));
  if (miss.length) console.log(`\n没找到：${miss.join('、')}（试试繁体、异体字，或换个关键词）`);
}
// 在一卷原文里逐字找关键词（简繁都试），标出原句在正文还是注文里；返回要打印的行
function findIn(file, keys, hit) {
  const text = readFileSync(file, 'utf8').replace(/\s+/g, ''), out = [];
  const inNote = i => text.lastIndexOf('〈', i) > text.lastIndexOf('〉', i);   // 落在〈〉里：注文（裴注等），不是正文
  const noteSrc = i => { const m = text.slice(text.lastIndexOf('〈', i) + 1, i).match(/^〔?(《[^》]{1,12}》|[^《〈〉，。：]{1,10}《[^》]{1,12}》)/); return m ? m[1] : ''; };
  for (const k of keys) {
    const forms = [...new Set([k, toT(k), toS(k)])];
    let n = 0, more = 0;
    for (const f of forms) {
      let i = text.indexOf(f);
      while (i >= 0) {
        if (n >= maxN) { more++; i = text.indexOf(f, i + f.length); continue; }
        const a = Math.max(0, i - ctxN), b = Math.min(text.length, i + f.length + ctxN), note = inNote(i);
        out.push(`【${k}${f !== k ? `→${f}` : ''}】${note ? `（注文${noteSrc(i) ? '，引' + noteSrc(i) : ''}）` : '（正文）'}…${text.slice(a, i)}〔${f}〕${text.slice(i + f.length, b)}…`);
        n++; hit.add(k); i = text.indexOf(f, i + f.length);
      }
    }
    if (more) out.push(`【${k}】还有 ${more} 处没列出（--max 调大，或换个更具体的关键词）`);
  }
  return out;
}
