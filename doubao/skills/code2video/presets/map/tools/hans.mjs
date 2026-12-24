// 繁体转简体。画面上的字一律用简体：维基文库的原文多是繁体，引文、书名、地名上屏前都要转；facts.md 里照录原文。
// 用法：
//   node hans.mjs "此天上謫仙人也"     打印转成简体的文字（引文、书名先过一遍再写进剧本）
//   node hans.mjs <片子目录> [--dry]   把 story.json、places.json、assets.json、mapdata.js、custom.js 里的繁体字转成简体，
//                                      列出改了什么（--dry 只列不改）。不动：facts.md、sources/、文件路径、带 "hant" 的那一项
//                                      （只有讲字形本身时才保留繁体：在那一项写 "hant": "为什么要保留"）
// 对照表 data/hant.json 由 ICU 的 Hant-Hans 逐字转换生成，只收 GB2312 以外的字（简体里也用的乾、著、藉、徵等不算繁体），
// 另加 後→后、於→于、麽→么、夥→伙、摺→折、箝→钳。
import { readFileSync, writeFileSync, existsSync, statSync, realpathSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
export const HANT = JSON.parse(readFileSync(path.join(here, '..', 'data', 'hant.json'), 'utf8'));
export const toHans = s => String(s).replace(/[一-鿿]/g, c => HANT[c] || c);
export const hantChars = s => [...new Set([...String(s)].filter(c => HANT[c]))];

const FILES = ['story.json', 'places.json', 'assets.json', 'mapdata.js', 'custom.js'];
const isPath = s => /[\\/]/.test(s) || /\.(png|jpe?g|webp|gif|svg|json|txt|md|mjs|js|mp3|wav|mp4)$/i.test(s);

// 要原样保留的字串：带 "hant" 的那一项里的字（kept），以及含繁体的文件路径（paths）
export function keptStrings(dir) {
  const kept = new Set(), paths = new Set();
  const walk = (v, keep) => {
    if (typeof v === 'string') { if (!hantChars(v).length) return; (keep ? kept : isPath(v) ? paths : null)?.add(v); return; }
    if (Array.isArray(v)) { for (const x of v) walk(x, keep); return; }
    if (v && typeof v === 'object') { const k = keep || !!v.hant; for (const x of Object.values(v)) walk(x, k); }
  };
  for (const f of ['story.json', 'places.json', 'assets.json']) {
    const p = path.join(dir, f);
    if (!existsSync(p)) continue;
    try { walk(JSON.parse(readFileSync(p, 'utf8')), false); } catch { /* JSON 写错了：story.mjs 会报 */ }
  }
  return { kept: [...kept], paths: [...paths] };
}

// 转简体，protect 里的字串原样保留（先换成占位，转完再换回来）
export function convert(text, protect = []) {
  const marks = [];
  let t = text;
  for (const s of [...new Set(protect)].sort((a, b) => b.length - a.length)) {
    if (!t.includes(s)) continue;
    t = t.split(s).join(`\u0000${marks.length}\u0000`);
    marks.push(s);
  }
  return toHans(t).replace(/\u0000(\d+)\u0000/g, (_, i) => marks[+i]);
}

// 剧本里还有繁体字的地方（不含路径、带 hant 的项）：story.mjs 编译时提醒用
export function hantInStory(story) {
  const found = [];
  const walk = (v, keep) => {
    if (typeof v === 'string') { if (!keep && !isPath(v) && hantChars(v).length) found.push(v); return; }
    if (Array.isArray(v)) { for (const x of v) walk(x, keep); return; }
    if (v && typeof v === 'object') { const k = keep || !!v.hant; for (const x of Object.values(v)) walk(x, k); }
  };
  walk(story, false);
  return found;
}

const realOf = p => { try { return realpathSync(path.resolve(p)); } catch { return path.resolve(p); } };
if (process.argv[1] && realOf(process.argv[1]) === realOf(fileURLToPath(import.meta.url))) {   // 两边都取真实路径比：云电脑上技能目录是软链接
  const args = process.argv.slice(2), dry = args.includes('--dry'), rest = args.filter(a => a !== '--dry');
  if (!rest.length) { console.log('用法：node hans.mjs "要转的文字"｜node hans.mjs <片子目录> [--dry]'); process.exit(2); }
  if (!(rest.length === 1 && existsSync(rest[0]) && statSync(rest[0]).isDirectory())) { console.log(toHans(rest.join(' '))); process.exit(0); }
  const dir = path.resolve(rest[0]);
  const { kept, paths } = keptStrings(dir);
  let total = 0;
  for (const f of FILES) {
    const p = path.join(dir, f);
    if (!existsSync(p)) continue;
    const raw = readFileSync(p, 'utf8'), out = convert(raw, [...kept, ...paths]);
    if (out === raw) continue;
    const pairs = new Map();
    let n = 0;
    for (let i = 0; i < raw.length; i++) if (raw[i] !== out[i]) { n++; pairs.set(raw[i] + '→' + out[i], 1); }
    if (f.endsWith('.json')) JSON.parse(out);   // 只换字，不该把 JSON 弄坏；万一坏了就在这里停下
    if (!dry) writeFileSync(p, out);
    total += n;
    console.log(`${dry ? '会改' : '已改'} ${f}：${n} 个字（${[...pairs.keys()].slice(0, 30).join(' ')}${pairs.size > 30 ? ' …' : ''}）`);
    if (f === 'story.json') { // 列出改动的句子，方便核对
      const lit = s => s.match(/"(?:[^"\\]|\\.)*"/g) || [];
      const a = lit(raw), b = lit(out);
      const diff = a.map((x, i) => [x, b[i]]).filter(([x, y]) => x !== y);
      for (const [x, y] of diff.slice(0, 15)) console.log(`    ${x} → ${y}`);
      if (diff.length > 15) console.log(`    …还有 ${diff.length - 15} 处`);
    }
  }
  if (kept.length) console.log(`按 "hant" 保留繁体：${kept.slice(0, 8).map(s => `「${s.slice(0, 20)}」`).join('、')}${kept.length > 8 ? ` 等 ${kept.length} 处` : ''}`);
  if (paths.length) console.log(`文件路径里有繁体，没改：${paths.slice(0, 5).join('、')}`);
  console.log(total ? (dry ? `共 ${total} 个字要转（去掉 --dry 才会写入）` : `共转了 ${total} 个字；facts.md、sources/ 没动。重新跑 make.mjs <目录> qa（会先自动编译剧本）`) : '没有要转的繁体字');
}
