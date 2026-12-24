// 批量查坐标：按片子目录里的 places.list.txt 一次查完，写出 places.json、places.review.md（只列拿不准的）和 out/places_preview.png（路线预览）。
// 用法：node places.mjs <片子目录>            查名单里还没定下来的地名（places.json 里写了 "checked": true 的不再查）
//       node places.mjs <片子目录> --pick daba=2,yangping=1   审核单里第几个候选是对的，直接选它（记成 checked，下次不再查）
//       node places.mjs <片子目录> --pick daba=2 --pick yangping=1   --pick 可以写多次
//       node places.mjs --learn <片子目录>    片子做完后，把核对过的地名记进本机地名库（不改 skill 目录，见 paths.mjs），下次直接命中
// 名单每行：id | 片中写的名字 | 查询词（今地名、维基条目名，中英文都行，分号隔开） | 年份（中原州县写上，用来查 CHGIS） | 今地说明（显示在地名下面，可空） | 类型（可空；山、湖、沙漠这类只写字不画点的写 feature）
//   例：guazhou | 瓜州 | 瓜州; 锁阳城 | 629 | 今甘肃瓜州县东南
//       suye | 素叶城 | 碎叶城; Suyab | | 今吉尔吉斯斯坦托克马克附近
// 查询顺序：自带地名库和本机地名库 → 维基数据（一次请求批量查标签和别名，CC0 可商用）→ CHGIS 历史地名库（有年份时；只做核对：和别的来源一致时加分，本身不当坐标，数据不能商用）
//         → 维基数据搜索、OpenStreetMap（前面都没查到时）。几个来源坐标一致的加分，“省”“国家”这种面的中心点扣分，按名单顺序检查路线上离群的点。
// 古今异地：地名库里的条目可以带 era（[起, 止] 年）和 warn（提醒）。名单写了年份、又落在 era 里的条目优先；带 warn 的地名一定进审核单；
//         选中地名库条目而名单的“今地说明”和它对不上时，今地说明改用地名库的，并在审核单里写明。
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';
import { launch } from './cdp.mjs';
import { safeFetch } from './safe.mjs';
import { dataDir } from './paths.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const GAZ = path.join(root, 'data/gazetteer.json'), MYGAZ = path.join(dataDir(), 'gazetteer.json');   // 自带的（只读）、本机记下的
const ALLOW = ['query.wikidata.org', 'www.wikidata.org', 'chgis.hudci.org', 'nominatim.openstreetmap.org'];
const UA = { 'User-Agent': 'map-story-film/0.2 (education video research)' };
const sleep = ms => new Promise(r => setTimeout(r, ms));
const argv = process.argv.slice(2);
const learn = argv.includes('--learn');
const picks = new Map();
for (let i; (i = argv.indexOf('--pick')) >= 0;) for (const x of (argv.splice(i, 2)[1] || '').split(/[,，]/).map(x => x.trim()).filter(Boolean)) { const [id, n] = x.split('='); picks.set(id, Number(n)); }
const dir = path.resolve(argv.filter(a => a !== '--learn')[0] || '.');
const readGaz = f => { try { return existsSync(f) ? JSON.parse(readFileSync(f, 'utf8')) : { places: [] }; } catch { console.log(`  （${f} 读不出来，先不用它）`); return { places: [] }; } };
const loadGaz = () => ({ places: [...readGaz(MYGAZ).places.map(g => ({ ...g, mine: true })), ...readGaz(GAZ).places] });
const km = (a, b) => { const d = Math.PI / 180, h = Math.sin(((b.lat - a.lat) * d) / 2) ** 2 + Math.cos(a.lat * d) * Math.cos(b.lat * d) * Math.sin(((b.lon - a.lon) * d) / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); };

if (learn) { // 记进本机地名库（不改 skill 目录里自带的那份）
  const gaz = loadGaz(), mine = readGaz(MYGAZ), src = JSON.parse(readFileSync(path.join(dir, 'places.json'), 'utf8')).places || [];
  let added = 0, updated = 0;
  for (const p of src) {
    if (p.auto || typeof p.lon !== 'number' || !p.src || /^CHGIS\b/.test(p.src) || (p.conf === 'low' && !p.checked)) continue;
    const curated = gaz.places.find(g => g.name === p.name && g.warn && km(g, p) > 15);
    if (curated) { console.log(`  跳过「${p.name}」：和地名库里带提醒的条目相距 ${Math.round(km(curated, p))} 公里（${curated.warn}）`); continue; }
    const e = { name: p.name, sub: p.sub || '', lon: p.lon, lat: p.lat, src: p.src, ...(p.kind ? { kind: p.kind } : {}), from: path.basename(dir) };
    const i = mine.places.findIndex(g => g.name === e.name && (g.sub === e.sub || km(g, e) < 15));
    if (i >= 0) { mine.places[i] = { ...mine.places[i], ...e }; updated++; } else { mine.places.push(e); added++; }
  }
  try {
    mkdirSync(path.dirname(MYGAZ), { recursive: true });
    writeFileSync(MYGAZ, JSON.stringify({ note: '本机记下的地名（places.mjs --learn 写的），查地名时和 skill 自带的地名库一起用', places: mine.places }, null, 1));
    console.log(`本机地名库：新增 ${added} 条，更新 ${updated} 条，共 ${mine.places.length} 条 → ${MYGAZ}`);
  } catch (e) { console.log(`本机地名库写不进去（${e.code || e.message}：${MYGAZ}），这次跳过，不影响片子`); }
  process.exit(0);
}

const listP = path.join(dir, 'places.list.txt');
if (!existsSync(listP)) { console.error(`没有 ${listP}：先写名单，每行 id | 片中名 | 查询词 | 年份 | 今地说明`); process.exit(2); }
const rows = readFileSync(listP, 'utf8').split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#')).map((l, k) => {
  const [id, name, qs = '', year = '', sub = '', kind = ''] = l.split('|').map(s => s.trim());
  if (!/^[a-z][a-z0-9_]*$/.test(id || '')) { console.error(`第 ${k + 1} 行 id「${id}」只能用小写字母、数字、下划线`); process.exit(2); }
  return { id, name, sub, kind: kind || undefined, year: year ? Number(year) : null, queries: [...new Set([name, ...qs.split(/[;；]/).map(s => s.trim()).filter(Boolean)])] };
});
const old = existsSync(path.join(dir, 'places.json')) ? JSON.parse(readFileSync(path.join(dir, 'places.json'), 'utf8')).places || [] : [];
const keep = new Map(old.filter(p => p.checked && !picks.has(p.id)).map(p => [p.id, p]));

async function getJSON(url, opts = {}, tries = 3) { // 都走 safeFetch：只连上面几个数据源，限时、限大小
  let last = '';
  for (let k = 0; k < tries; k++) {
    if (k) await sleep(2000 * k);
    try {
      const { timeout = 20000, method = 'GET', body = null } = opts;   // 连不上的接口（比如云电脑里的 SPARQL）不要一直挂着
      const r = await safeFetch(url, { allow: ALLOW, method, body: body === null ? null : String(body), headers: { ...UA, ...(opts.headers || {}) }, timeout, maxBytes: 20 * 2 ** 20 });
      const t = r.body.toString('utf8');
      if (r.status === 429 || /too many requests/i.test(t)) { last = '限流'; await sleep(4000); continue; }
      if (!r.ok) { last = `HTTP ${r.status}`; continue; }
      return JSON.parse(t);
    } catch (e) {
      last = e.code === 'ETIMEDOUT' ? '超时' : e.message;
      if (e.code === 'EBLOCKED' || e.code === 'ENONET') break;   // 被安全规则拦下的、设了不联网的，重试也没用
    }
  }
  console.log(`  （${new URL(url).host} 没连上：${last}）`);
  return null;
}

/* ───────── 各个来源 ───────── */
const gaz = loadGaz();
function fromGaz(row) { // era：名单年份落在里面的加分，落在外面的降到很低（同名的另一个年代的地方）
  return gaz.places.filter(g => row.queries.includes(g.name)).map(g => {
    const inEra = g.era && row.year != null ? row.year >= g.era[0] && row.year <= g.era[1] : null;
    return { provider: '地名库', lon: g.lon, lat: g.lat, label: `${g.name}（${g.sub || '—'}${g.era ? `，${g.era[0]}–${g.era[1]} 年` : ''}${g.from ? '，' + g.from : ''}）`, gsub: g.sub || '', warn: g.warn || '',
      src: `${g.src}（${g.mine ? '本机地名库' : 'skill 地名库'}${g.from ? `，${g.from} 核对过` : ''}）`, base: inEra === true ? 15 : inEra === false ? 2 : 9 };
  });
}
const variants = q => /[a-z]/i.test(q) ? [`"${q.replace(/"/g, '')}"@en`] : ['zh', 'zh-hans', 'zh-cn', 'zh-hant', 'zh-tw'].map(l => `"${q}"@${l}`);
let sparqlDown = !!process.env.MSF_NO_SPARQL;   // 设这个环境变量可以直接跳过 SPARQL（测试用）
async function wikidataBatch(terms) { // 一次查完所有查询词的精确标签、别名
  const out = new Map();
  const list = [...new Set(terms)];
  for (let i = 0; i < list.length; i += 40) {
    const chunk = list.slice(i, i + 40);
    if (sparqlDown) { for (const [k, v] of await wikidataApiTerms(chunk)) out.set(k, v); continue; }
    const q = `SELECT ?term ?item ?label ?desc ?coord (GROUP_CONCAT(DISTINCT ?tl; separator="、") AS ?types) WHERE {
      VALUES ?term { ${chunk.flatMap(variants).join(' ')} }
      ?item rdfs:label|skos:altLabel ?term . ?item wdt:P625 ?coord .
      OPTIONAL { ?item rdfs:label ?label FILTER(LANG(?label) IN ("zh-hans","zh","zh-cn")) }
      OPTIONAL { ?item schema:description ?desc FILTER(LANG(?desc) IN ("zh-hans","zh","zh-cn")) }
      OPTIONAL { ?item wdt:P31 ?ty . ?ty rdfs:label ?tl FILTER(LANG(?tl) = "zh") }
    } GROUP BY ?term ?item ?label ?desc ?coord LIMIT 1000`;
    const j = await getJSON('https://query.wikidata.org/sparql', { method: 'POST', timeout: 30000, headers: { 'Content-Type': 'application/x-www-form-urlencoded', Accept: 'application/sparql-results+json' }, body: new URLSearchParams({ query: q }) }, 2);
    if (!j) { // 有的网络（如豆包工作云电脑）连不上 SPARQL 接口，但普通 API 能用：改成逐个查，结果一样，只是慢些
      sparqlDown = true;
      console.log('  （维基数据 SPARQL 接口连不上，改用维基数据 API 逐个查查询词，每个约 1 秒）');
      for (const [k, v] of await wikidataApiTerms(chunk)) out.set(k, v);
      continue;
    }
    for (const b of j?.results?.bindings || []) {
      const m = b.coord.value.match(/Point\(([-\d.]+) ([-\d.]+)\)/);
      if (!m) continue;
      const term = b.term.value, id = b.item.value.split('/').pop();
      const arr = out.get(term) || [];
      if (!arr.some(c => c.qid === id)) arr.push({ provider: '维基数据', qid: id, lon: +(+m[1]).toFixed(5), lat: +(+m[2]).toFixed(5), label: b.label?.value || term, desc: b.desc?.value || '', types: b.types?.value || '', src: `Wikidata ${id}${b.label ? ' ' + b.label.value : ''}`, base: 5 });
      out.set(term, arr);
    }
    await sleep(800);
  }
  return out;
}
// SPARQL 的替身：用 wbsearchentities 找标签或别名正好等于查询词的条目，再用 wbgetentities 取坐标、简介、类型
async function wikidataApiTerms(terms) {
  const API = 'https://www.wikidata.org/w/api.php?format=json&';
  const hits = new Map();
  for (const term of terms) {
    const s = await getJSON(`${API}action=wbsearchentities&search=${encodeURIComponent(term)}&language=${/[a-z]/i.test(term) ? 'en' : 'zh'}&uselang=zh&type=item&limit=12`);
    hits.set(term, [...new Set((s?.search || []).filter(x => x.label === term || x.match?.text === term).map(x => x.id))]);
    await sleep(300);
  }
  const ids = [...new Set([...hits.values()].flat())], ents = {};
  for (let i = 0; i < ids.length; i += 50) {
    const e = await getJSON(`${API}action=wbgetentities&ids=${ids.slice(i, i + 50).join('|')}&props=claims|labels|descriptions&languages=zh-hans|zh|zh-cn|en`);
    Object.assign(ents, e?.entities || {});
    await sleep(300);
  }
  const tyIds = [...new Set(Object.values(ents).flatMap(it => (it.claims?.P31 || []).map(c => c.mainsnak?.datavalue?.value?.id)).filter(Boolean))], tyLabel = {};
  for (let i = 0; i < tyIds.length; i += 50) {
    const e = await getJSON(`${API}action=wbgetentities&ids=${tyIds.slice(i, i + 50).join('|')}&props=labels&languages=zh|zh-hans|zh-cn`);
    for (const [id, it] of Object.entries(e?.entities || {})) tyLabel[id] = it.labels?.zh?.value || it.labels?.['zh-hans']?.value || it.labels?.['zh-cn']?.value || '';
    await sleep(300);
  }
  const out = new Map();
  for (const [term, list] of hits) {
    const arr = [];
    for (const id of list) {
      const it = ents[id], c = it?.claims?.P625?.[0]?.mainsnak?.datavalue?.value;
      if (!c || typeof c.longitude !== 'number') continue;
      const label = it.labels?.['zh-hans']?.value || it.labels?.zh?.value || it.labels?.['zh-cn']?.value || term;
      const desc = it.descriptions?.['zh-hans']?.value || it.descriptions?.zh?.value || it.descriptions?.['zh-cn']?.value || '';
      const types = [...new Set((it.claims?.P31 || []).map(x => tyLabel[x.mainsnak?.datavalue?.value?.id]).filter(Boolean))].join('、');
      arr.push({ provider: '维基数据', qid: id, lon: +c.longitude.toFixed(5), lat: +c.latitude.toFixed(5), label, desc, types, src: `Wikidata ${id} ${label}`, base: 5 });
    }
    if (arr.length) out.set(term, arr);
  }
  return out;
}
async function tgaz(q, yr) { // CHGIS（哈佛、复旦）：中原王朝的州县治所，按年份；数据非商用，只做核对和出处
  const j = await getJSON(`https://chgis.hudci.org/tgaz/placename?fmt=json&n=${encodeURIComponent(q)}${yr ? `&yr=${yr}` : ''}`, {}, 2);
  await sleep(600);
  return (j?.placenames || []).map(p => {
    const [lon, lat] = String(p['xy coordinates'] || '').split(',').map(Number);
    return Number.isFinite(lon) ? { provider: 'CHGIS', lon, lat, label: `${p.name}（${p['feature type'] || ''}，${p.years || ''}${p['parent name'] ? '，属' + p['parent name'] : ''}）`, desc: p['feature type'] || '', src: `CHGIS ${p.sys_id} ${p.name}（${p.years}）`, base: yr ? 6 : 3 } : null;
  }).filter(Boolean);
}
async function wikidataSearch(q) {
  const s = await getJSON(`https://www.wikidata.org/w/api.php?action=wbsearchentities&search=${encodeURIComponent(q)}&language=${/[a-z]/i.test(q) ? 'en' : 'zh'}&uselang=zh&type=item&limit=5&format=json`);
  await sleep(1500);
  const ids = (s?.search || []).map(x => x.id);
  if (!ids.length) return [];
  const e = await getJSON(`https://www.wikidata.org/w/api.php?action=wbgetentities&ids=${ids.join('|')}&props=claims|labels|descriptions&languages=zh-hans|zh|zh-cn|en&format=json`);
  await sleep(1500);
  return ids.map(id => {
    const it = e?.entities?.[id], c = it?.claims?.P625?.[0]?.mainsnak?.datavalue?.value;
    if (!c) return null;
    const label = it.labels?.['zh-hans']?.value || it.labels?.zh?.value || it.labels?.en?.value || q;
    const desc = it.descriptions?.['zh-hans']?.value || it.descriptions?.zh?.value || it.descriptions?.en?.value || '';
    return { provider: '维基数据搜索', qid: id, lon: +c.longitude.toFixed(5), lat: +c.latitude.toFixed(5), label, desc, types: '', src: `Wikidata ${id} ${label}`, base: 3 };
  }).filter(Boolean);
}
async function nominatim(q) {
  const j = await getJSON(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=jsonv2&limit=3&accept-language=zh`);
  await sleep(1200);
  return (j || []).map(r => ({ provider: 'OpenStreetMap', lon: +(+r.lon).toFixed(5), lat: +(+r.lat).toFixed(5), label: r.display_name.split(',').slice(0, 3).join(','), desc: `${r.category}/${r.type}`, src: `OpenStreetMap: ${r.display_name.split(',')[0]}`, base: 2 }));
}

/* ───────── 打分 ───────── */
const GOOD = /古城|故城|遗址|古国|古代|城市|县城|市镇|镇|寺|山口|关隘|关|湖|河|山|聚落|首都|都城|town|city|ruin|archaeolog|ancient/i;
const AREA = /省|国家|地区|一级行政区|行政区划|自治区|州 \(US\)|country|province|region|state/i;
const ANCIENT = /古|遗址|遺址|故城|故址|旧址|舊址|考古/;
function hint(c, row) { // “今地说明”里的字词出现在候选的名字、描述里：名字里每处算 2 分，描述里算 1 分，最多 4 分
  const sub = (row.sub || '').replace(/^今/, '').replace(/[，,、\s]/g, '');
  const grams = new Set();
  for (let i = 0; i + 1 < [...sub].length; i++) grams.add([...sub].slice(i, i + 2).join(''));
  let h = 0;
  for (const g of grams) { if ((c.label || '').includes(g)) h += 2; else if (`${c.desc || ''}`.includes(g)) h += 1; }
  return Math.min(4, h);
}
function score(c, row) {
  let s = c.base;
  if (c.label && row.queries.includes(c.label)) s += 2;
  const text = `${c.desc || ''} ${c.types || ''}`;
  c.hint = hint(c, row); s += c.hint;
  if (c.via && c.via !== row.name) s += 2;   // 名单里后面的查询词是专门写来区分同名的，用它命中的更可信
  if (ANCIENT.test(text)) s += 1;
  if (row.kind !== 'feature' && /河流|湖泊|高山湖|山峰|山脉|机场|機場|车站|車站|大学/.test(text)) s -= 3;   // 找城镇时，同名的河、湖、机场不要
  if (GOOD.test(text)) s += 1;
  if (AREA.test(text) && !/古国|故城|古城/.test(text)) s -= 3;
  if (/足球|俱乐部|公司|大学|球队|列车|车站|机场|小行星|电影|小说|游戏|文章/.test(text)) s -= 6;
  if (/虚构|演义|传说中/.test(text)) s -= 4;   // 小说里的地名，不能当史实坐标
  return s;
}

/* ───────── 逐个查 ───────── */
// 查到的候选存在片子目录的 places.cands.json：名单这一行没改（名字、查询词、年份、类型都一样）就直接用上次的候选、不联网。
// --pick 只是从审核单里选第几个，以前会把没核对的地名全部重新联网查一遍（云电脑上常超时，重查后候选顺序还可能变）
const CANDS = path.join(dir, 'places.cands.json');
const cache = (() => { try { return existsSync(CANDS) ? JSON.parse(readFileSync(CANDS, 'utf8')) : {}; } catch { return {}; } })();
const keyOf = r => [r.id, r.name, r.queries.join(';'), r.year ?? '', r.kind ?? ''].join('|');
const todo = rows.filter(r => !keep.has(r.id)), fresh = todo.filter(r => !cache[keyOf(r)]);
console.log(`名单 ${rows.length} 个地名，已核对 ${keep.size} 个，这次查 ${todo.length} 个${todo.length > fresh.length ? `（${todo.length - fresh.length} 个用上次查到的候选，不联网）` : ''}`);
const wd = fresh.length ? await wikidataBatch(fresh.flatMap(r => r.queries)) : new Map();
const results = [];
for (const row of rows) {
  if (keep.has(row.id)) { results.push({ row, chosen: keep.get(row.id), cands: [], conf: 'checked' }); continue; }
  const cached = cache[keyOf(row)];
  let cands = [...fromGaz(row), ...(cached ? cached.filter(c => c.provider !== '地名库').map(c => ({ ...c })) : row.queries.flatMap(q => (wd.get(q) || []).map(c => ({ ...c, via: q }))))];   // 地名库的候选每次现取（库可能更新过）
  if (!cached) {
    if (row.year) for (const q of row.queries.filter(q => !/[a-z]/i.test(q)).slice(0, 2)) cands.push(...await tgaz(q, row.year));
    if (!cands.some(c => c.base >= 5)) for (const q of row.queries.slice(0, 2)) { cands.push(...await wikidataSearch(q)); if (cands.length) break; }
    if (!cands.length) for (const q of row.queries.slice(1, 3)) cands.push(...await nominatim(q));
  }
  const seen = new Set();
  cands = cands.filter(c => { const k = c.qid || `${c.provider}${c.lon.toFixed(3)},${c.lat.toFixed(3)}`; if (seen.has(k)) return false; seen.add(k); return true; });   // 同一个条目被几个查询词命中，只留一个
  for (const c of cands) c.score = score(c, row);
  for (const c of cands) { const near = cands.filter(o => o !== c && o.provider !== c.provider && km(o, c) < 30); if (near.length) c.score += 3; c.agree = [...new Set(near.map(o => o.provider))]; }
  cands.sort((p, q) => q.score - p.score);
  cache[keyOf(row)] = cands.map(c => { const { score, agree, jump, outlier, ...rest } = c; return rest; });
  results.push({ row, cands });
  process.stdout.write(`  ${row.name}${cands.length ? '' : '（没查到）'}\n`);
}
// 路线检查：按名单顺序，离前后两点都远得出奇的点可疑（同名异地最常见的表现）；“远”按整条路线每段的中位数算
const pick = r => r.chosen || r.cands[0];
const legs = [];
for (let k = 1; k < results.length; k++) { const a = pick(results[k - 1]), b = pick(results[k]); if (a && b) legs.push(km(a, b)); }
const median = legs.length ? [...legs].sort((p, q) => p - q)[Math.floor(legs.length / 2)] : 500, far = Math.max(1500, 3 * median);
for (let k = 0; k < results.length; k++) {
  const r = results[k];
  if (r.chosen || !r.cands.length) continue;
  const prev = results.slice(0, k).reverse().map(pick).find(Boolean), next = results.slice(k + 1).map(pick).find(Boolean);
  for (const c of r.cands) {
    const dp = prev ? km(prev, c) : 0, dn = next ? km(next, c) : 0;
    c.jump = Math.min(dp || Infinity, dn || Infinity);
    if (prev && next && dp > far && dn > far) { c.score -= 4; c.outlier = true; }
  }
  // 不管名单顺序：离名单里其他所有地名都很远的候选也可疑（山脉、沙漠这类排在名单末尾的也查得到）
  const others = results.filter(o => o !== r && o.row.kind !== 'feature').map(pick).filter(Boolean);
  if (others.length) for (const c of r.cands) {
    const nearest = Math.min(...others.map(o => km(o, c)));
    if (nearest > Math.max(1500, 2 * median) && !c.outlier) { c.score -= 4; c.outlier = true; }
    c.nearest = nearest;
  }
  r.cands.sort((p, q) => q.score - p.score);
  // 前几名离得很近（15 公里内）时，挑古城、遗址那一个当出处
  const top = r.cands[0], old = r.cands.find(c => c !== top && km(c, top) < 15 && ANCIENT.test(`${c.desc} ${c.types}`) && !ANCIENT.test(`${top.desc} ${top.types}`) && c.score >= top.score - 2);
  if (old) { r.cands.splice(r.cands.indexOf(old), 1); r.cands.unshift(old); }
  // CHGIS 只拿来核对，不当坐标：排第一的是 CHGIS 时，换成最好的别家候选（CHGIS 和它一致的话，上面已经给它加过分）
  const other = r.cands.findIndex(c => c.provider !== 'CHGIS');
  if (r.cands[0]?.provider === 'CHGIS' && other > 0) r.cands.unshift(...r.cands.splice(other, 1));
}
// --pick：按审核单里的序号直接选（审核单列的就是排好序的前 5 个）
for (const r of results) {
  const n = picks.get(r.row.id);
  if (!n) continue;
  const c = r.cands[n - 1];
  if (!c) { console.log(`  --pick ${r.row.id}=${n}：没有第 ${n} 个候选（只有 ${r.cands.length} 个）`); continue; }
  if (c.provider === 'CHGIS') { console.log(`  --pick ${r.row.id}=${n}：这个是 CHGIS 的坐标，只能核对、不能用在片子里；选别的候选，或者查今地名手填`); continue; }
  r.chosen = { id: r.row.id, name: r.row.name, sub: r.row.sub, ...(r.row.kind ? { kind: r.row.kind } : {}), lon: c.lon, lat: c.lat, src: c.src, conf: 'checked', checked: true }; r.conf = 'checked';
}
for (const id of picks.keys()) if (!rows.some(r => r.id === id)) console.log(`  --pick：名单里没有 ${id}`);
// 地名库里这个名字带提醒（古今异地、同名多处）：一律进审核单
const warnOf = r => [...new Set(r.cands.filter(c => c.warn).map(c => c.warn))];
const PROV = /北京|天津|河北|山西|内蒙古|辽宁|吉林|黑龙江|上海|江苏|浙江|安徽|福建|江西|山东|河南|湖北|湖南|广东|广西|海南|重庆|四川|贵州|云南|西藏|陕西|甘肃|青海|宁夏|新疆|台湾/g;
const gramsOf = s => { // 今地说明的两字词，去掉省名和“一带、附近、西南”这类泛词，用来判断两种说法是不是同一个地方
  const a = [...String(s || '').replace(/今/g, '').replace(PROV, '').replace(/一带|附近|境内|以东|以西|以南|以北|东南|东北|西南|西北/g, '').replace(/[，,、·\s（）()。；;]/g, '')], g = new Set();
  for (let i = 0; i + 1 < a.length; i++) g.add(a[i] + a[i + 1]);
  return g;
};
const conf = r => {
  if (r.conf) return r.conf;
  const c = r.cands[0];
  if (!c || c.provider === 'CHGIS') return 'none';
  if (warnOf(r).length) return 'medium';
  if (c.outlier) return 'low';
  const rival = r.cands.find(o => o !== c && km(o, c) > 50 && o.score >= c.score - 1);   // 远处还有一个分数差不多的同名地方
  if (rival) return 'low';
  return c.score >= 9 && (c.agree.length || c.provider === '地名库' || c.hint >= 2) ? 'high' : c.score >= 6 ? 'medium' : 'low';
};

/* ───────── 写出 ───────── */
const places = results.map(r => {
  if (r.chosen) return r.chosen;
  const c = r.cands[0];
  if (!c) return { id: r.row.id, name: r.row.name, sub: r.row.sub, lon: 0, lat: 0, src: '没查到：手动查权威资料后填上 lon、lat、src，并写 "checked": true', conf: 'none' };
  if (c.provider === 'CHGIS') return { id: r.row.id, name: r.row.name, sub: r.row.sub, lon: 0, lat: 0, conf: 'none',
    src: `只有 CHGIS 查到（${c.lat}, ${c.lon}，只能核对）：用今地名、维基条目名重查，或查权威资料手填 lon、lat、src，并写 "checked": true` };
  // 选中的是地名库条目、名单的今地说明和它一个字词都对不上（多半是凭印象写的另一个同名地方）：改用地名库的说法
  let sub = r.row.sub;
  const gs = gramsOf(c.gsub);
  if (c.provider === '地名库' && c.gsub && sub && gs.size && ![...gramsOf(sub)].some(g => gs.has(g))) { r.subFixed = [sub, c.gsub]; sub = c.gsub; }
  else if (c.provider === '地名库' && c.gsub && !sub) sub = c.gsub;
  return { id: r.row.id, name: r.row.name, sub, ...(r.row.kind ? { kind: r.row.kind } : {}), lon: c.lon, lat: c.lat, src: c.src + (c.agree.length ? `；与 ${c.agree.join('、')} 一致` : ''), conf: conf(r) };
});
writeFileSync(CANDS, JSON.stringify(cache));   // 下次（比如 --pick）不用再联网查
writeFileSync(path.join(dir, 'places.json'), JSON.stringify({ note: '由 tools/places.mjs 生成。conf：high 多个来源一致；medium 只有一个可靠来源；low、none 要人看。核对过的条目写 "checked": true，再跑 places 不会被覆盖。', places }, null, 1));
const review = results.filter(r => !['high', 'checked'].includes(conf(r)));
const md = ['# 地名审核单', '', `共 ${rows.length} 个地名：${results.filter(r => conf(r) === 'high' || conf(r) === 'checked').length} 个已确定，下面 ${review.length} 个要看一眼。`,
  '看法：对照“今地说明”和候选的描述，选对的那个：`places.mjs <片子目录> --pick id=序号`。都不对就换查询词重跑，或者查权威资料手填 places.json 的 lon、lat、src 并加 "checked": true。', ''];
for (const r of review) {
  md.push(`## ${r.row.name}（${r.row.id}）${r.row.sub ? ' · ' + r.row.sub : ''} · ${conf(r)}`);
  for (const w of warnOf(r)) md.push(`- ⚠ 地名库提醒：${w}`);
  if (r.subFixed) md.push(`- ⚠ 名单写的今地说明“${r.subFixed[0]}”和选中的地名库条目对不上，已改成“${r.subFixed[1]}”。确认对了就把 places.list.txt 里这一行也改掉；你要讲的确实是另一个地方，就改查询词、写清年份重跑`);
  r.cands.slice(0, 5).forEach((c, i) => md.push(`${i + 1}. ${i || c.provider === 'CHGIS' ? '' : '**选中** '}${c.lat}, ${c.lon} · ${c.provider}${c.provider === 'CHGIS' ? '（只作核对，不能选）' : ''}${c.qid ? ` ${c.qid}` : ''} · ${c.label}${c.desc ? ' · ' + c.desc : ''}${c.types ? ' · ' + c.types : ''}${c.jump && c.jump !== Infinity ? ` · 离相邻地名 ${Math.round(c.jump)} 公里` : ''}`));
  if (r.cands.length > 1) md.push(`- 要换成第几个：\`node $S/tools/places.mjs <片子目录> --pick ${r.row.id}=序号\`（会记成已核对）`);
  if (!r.cands.length) md.push('- 没有候选');
  md.push('');
}
writeFileSync(path.join(dir, 'places.review.md'), md.join('\n'));

// 路线预览图：陆地轮廓 + 名单顺序连线 + 地名；颜色：绿 确定、橙 待看、红 没查到
const pts = places.filter(p => p.lon || p.lat);
if (pts.length) {
  const land = JSON.parse(readFileSync(path.join(root, 'data/natural-earth/ne_110m_land.geojson'), 'utf8'));
  const html = `<!doctype html><html><body style="margin:0"><canvas id="c" width="1600" height="1000"></canvas><script>
  const P = ${JSON.stringify(pts.map(p => ({ n: p.name, lon: p.lon, lat: p.lat, c: p.conf })))}, L = ${JSON.stringify(land.features.map(f => f.geometry))};
  const g = document.getElementById('c').getContext('2d');
  let x0 = Math.min(...P.map(p => p.lon)), x1 = Math.max(...P.map(p => p.lon)), y0 = Math.min(...P.map(p => p.lat)), y1 = Math.max(...P.map(p => p.lat));
  const mx = Math.max(2, (x1 - x0) * 0.15), my = Math.max(2, (y1 - y0) * 0.15); x0 -= mx; x1 += mx; y0 -= my; y1 += my;
  const k = Math.min(1500 / (x1 - x0), 900 / ((y1 - y0) / Math.cos((y0 + y1) / 2 * Math.PI / 180)));
  const X = lon => 50 + (lon - x0) * k, Y = lat => 50 + (y1 - lat) * k / Math.cos((y0 + y1) / 2 * Math.PI / 180);
  g.fillStyle = '#F2EEE4'; g.fillRect(0, 0, 1600, 1000); g.fillStyle = '#DCD3BE'; g.strokeStyle = '#B8AD94';
  for (const geo of L) for (const poly of geo.type === 'Polygon' ? [geo.coordinates] : geo.coordinates) for (const ring of poly) { g.beginPath(); ring.forEach(([a, b], i) => i ? g.lineTo(X(a), Y(b)) : g.moveTo(X(a), Y(b))); g.fill(); g.stroke(); }
  g.strokeStyle = 'rgba(150,40,30,0.5)'; g.lineWidth = 2; g.beginPath(); P.forEach((p, i) => i ? g.lineTo(X(p.lon), Y(p.lat)) : g.moveTo(X(p.lon), Y(p.lat))); g.stroke();
  P.forEach((p, i) => { const col = { high: '#2E7D32', checked: '#2E7D32', medium: '#E08A00', low: '#D35400', none: '#C0392B' }[p.c] || '#555';
    g.fillStyle = col; g.beginPath(); g.arc(X(p.lon), Y(p.lat), 6, 0, 7); g.fill();
    g.font = '600 20px "PingFang SC", sans-serif'; g.fillStyle = '#222'; g.fillText((i + 1) + ' ' + p.n, X(p.lon) + 9, Y(p.lat) - 8); });
  g.font = '18px sans-serif'; g.fillStyle = '#555'; g.fillText('按名单顺序连线；绿：确定  橙：只有一个来源  红：要人看', 50, 980);
  </script></body></html>`;
  mkdirSync(path.join(dir, 'out'), { recursive: true });
  const tmp = path.join(dir, 'out', '.places_preview.html');
  writeFileSync(tmp, html);
  const b = await launch({ width: 1600, height: 1000 });
  try {
    const pg = await b.open(pathToFileURL(tmp).href);
    const url = await pg.run(`document.getElementById('c').toDataURL('image/png')`);
    writeFileSync(path.join(dir, 'out', 'places_preview.png'), Buffer.from(url.split(',')[1], 'base64'));
  } finally { await b.close(); }
}
const cnt = c => places.filter(p => !p.checked && p.conf === c).length;
console.log(`\n地名表 → places.json（已核对 ${places.filter(p => p.checked).length}，确定 ${cnt('high')}，一个来源 ${cnt('medium')}，要人看 ${cnt('low') + cnt('none')}）`);
console.log(`审核单 → places.review.md（${review.length} 条）；路线预览 → out/places_preview.png`);
for (const r of review) { const c = r.cands[0]; console.log(`  ${conf(r).padEnd(6)} ${r.row.name}：${c ? `${c.lat}, ${c.lon} ${c.provider} ${c.label}${c.desc ? '（' + c.desc + '）' : ''}` : '没查到'}${warnOf(r).length ? `\n         ⚠ ${warnOf(r).join('；')}` : ''}${r.subFixed ? `\n         ⚠ 今地说明“${r.subFixed[0]}”已改成“${r.subFixed[1]}”` : ''}`); }
