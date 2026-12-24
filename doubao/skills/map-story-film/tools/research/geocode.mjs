// 查地名坐标：给一张名单，依次查 skill 自带地名库 → 英文维基百科 → 中文维基百科 → OpenStreetMap（Nominatim），
// 列出每个来源给的候选坐标，写出地名表草稿。草稿只是候选，要人（模型）逐条看过、挑对了再用。
// 用法：
//   node geocode.mjs <名单.txt> [--out places.draft.json]
//     名单每行：id | 古地名 | 今地说明 | 查询词1; 查询词2; …   （查询词用维基条目名或今地名，中英文都可以）
//     例：wuzhangyuan | 五丈原 | 今陕西岐山 | Wuzhang Plains; 五丈原; 五丈原村
//   node geocode.mjs --learn <片子的 places.json>    把核对过的地名表记进本机地名库（不改 skill 目录，位置见 tools/paths.mjs）
// 一般用 tools/places.mjs（批量、多源比对）；这个是逐个查的旧工具，留着查单个地名。
// 维基百科和维基数据的接口限流很严，脚本每次请求间隔 1.3 秒；Nominatim 规定每秒不超过 1 次。联网都走 safeFetch，只连下面几个站。
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { safeFetch } from '../safe.mjs';
import { dataDir } from '../paths.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const GAZ = path.join(root, 'data/gazetteer.json'), MYGAZ = path.join(dataDir(), 'gazetteer.json');
const ALLOW = ['en.wikipedia.org', 'zh.wikipedia.org', 'nominatim.openstreetmap.org'];
const UA = { 'User-Agent': 'map-story-film/0.2 (education video research)' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const argv = process.argv.slice(2);
const flag = (name, dflt) => { const i = argv.indexOf(name); if (i < 0) return dflt; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const learn = flag('--learn'), outP = flag('--out');
const readGaz = f => { try { return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : { places: [] }; } catch { return { places: [] }; } };
const loadGaz = () => ({ places: [...readGaz(MYGAZ).places, ...readGaz(GAZ).places] });

if (learn) { // 把核对过的地名记进本机地名库：同名同今地的更新，其余追加（skill 自带的那份不动）
  const mine = readGaz(MYGAZ), src = JSON.parse(readFileSync(learn, 'utf8')).places || [];
  let added = 0, updated = 0;
  for (const p of src) {
    if (p.kind === 'feature' || typeof p.lon !== 'number' || !p.src || /^CHGIS\b/.test(p.src)) continue;
    const e = { name: p.name, sub: p.sub || '', lon: p.lon, lat: p.lat, src: p.src, from: path.basename(path.dirname(path.resolve(learn))) };
    const i = mine.places.findIndex(g => g.name === e.name && g.sub === e.sub);
    if (i >= 0) { mine.places[i] = { ...mine.places[i], ...e }; updated++; } else { mine.places.push(e); added++; }
  }
  try {
    mkdirSync(path.dirname(MYGAZ), { recursive: true });
    writeFileSync(MYGAZ, JSON.stringify({ note: '本机记下的地名', places: mine.places }, null, 1));
    console.log(`本机地名库：新增 ${added} 条，更新 ${updated} 条，共 ${mine.places.length} 条 → ${MYGAZ}`);
  } catch (e) { console.log(`本机地名库写不进去（${e.code || e.message}），这次跳过`); }
  process.exit(0);
}

const [listP] = argv;
if (!listP) { console.error('用法：node geocode.mjs <名单.txt> [--out places.draft.json]，或 node geocode.mjs --learn <places.json>'); process.exit(2); }
const rows = readFileSync(listP, 'utf8').split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#')).map(l => {
  const [id, name, sub = '', qs = ''] = l.split('|').map(s => s.trim());
  return { id, name, sub, queries: qs.split(/[;；]/).map(s => s.trim()).filter(Boolean) };
});
const gaz = loadGaz();
const km = (a, b) => { const d = Math.PI / 180, h = Math.sin(((b.lat - a.lat) * d) / 2) ** 2 + Math.cos(a.lat * d) * Math.cos(b.lat * d) * Math.sin(((b.lon - a.lon) * d) / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); };
async function getJSON(url) {
  for (let k = 0; k < 3; k++) {
    await sleep(1300 + k * 2000);
    try {
      const r = await safeFetch(url, { allow: ALLOW, headers: UA, maxBytes: 5 * 2 ** 20 }), t = r.body.toString('utf8');
      if (r.status === 429 || /too many requests/i.test(t)) continue;   // 限流：等一会儿再试
      return JSON.parse(t);
    } catch (e) { if (e.code === 'EBLOCKED' || e.code === 'ENONET') break; /* 网络或非 JSON，重试 */ }
  }
  return null;
}
async function wiki(lang, q) {
  const j = await getJSON(`https://${lang}.wikipedia.org/api/rest_v1/page/summary/${encodeURIComponent(q.replace(/ /g, '_'))}`);
  if (!j?.coordinates) return [];
  return [{ provider: `${lang}.wikipedia`, query: q, lon: +j.coordinates.lon.toFixed(5), lat: +j.coordinates.lat.toFixed(5), label: `${j.title}${j.description ? '：' + j.description : ''}`, src: `${lang === 'en' ? 'Wikipedia' : 'zh.wikipedia'}: ${j.title}` }];
}
async function osm(q) {
  const j = await getJSON(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=jsonv2&limit=3&accept-language=zh`);
  return (j || []).map(r => ({ provider: 'openstreetmap', query: q, lon: +(+r.lon).toFixed(5), lat: +(+r.lat).toFixed(5), label: `${r.category}/${r.type}：${r.display_name}`, src: `OpenStreetMap: ${r.display_name.split(',')[0]}` }));
}

const out = [];
for (const row of rows) {
  const cands = [];
  for (const g of gaz.places) if (g.name === row.name || row.queries.includes(g.name)) cands.push({ provider: 'gazetteer', query: g.name, lon: g.lon, lat: g.lat, label: `${g.name}（${g.sub || '无今地说明'}，来自 ${g.from || '地名库'}）`, src: g.src });
  if (!cands.length) {
    for (const q of row.queries) {
      if (/[a-z]/i.test(q)) cands.push(...await wiki('en', q)); else cands.push(...await wiki('zh', q));
      if (cands.length) break;
    }
    for (const q of row.queries.slice(0, 2)) cands.push(...await osm(q));
  }
  const best = cands[0];
  const far = cands.filter(c => best && km(best, c) > 30);
  console.log(`\n${row.id}  ${row.name}（${row.sub}）`);
  if (!cands.length) console.log('  ✗ 没查到，换查询词（维基条目名、今地名）再试，或者手动查权威资料');
  cands.slice(0, 6).forEach((c, i) => console.log(`  ${i ? ' ' : '→'} ${c.lat}, ${c.lon}  [${c.provider}] ${c.label.slice(0, 80)}`));
  if (far.length) console.log(`  ！ 有 ${far.length} 个候选离第一个超过 30 公里，逐个确认`);
  out.push({ id: row.id, name: row.name, sub: row.sub, lon: best?.lon ?? 0, lat: best?.lat ?? 0, src: best?.src ?? '坐标来源：待查', candidates: cands.slice(0, 6) });
}
const dst = outP || path.join(path.dirname(path.resolve(listP)), 'places.draft.json');
writeFileSync(dst, JSON.stringify({ note: '草稿：每条都要看过 candidates 再定。定稿时删掉 candidates 字段，存成 places.json。', places: out }, null, 1));
console.log(`\n草稿 → ${dst}`);
