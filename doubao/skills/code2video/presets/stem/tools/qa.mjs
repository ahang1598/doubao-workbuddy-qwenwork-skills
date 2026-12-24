// 质检：node qa.mjs <film.html> [report.md] [--from 秒 --to 秒] [--workers N]
// 全片每 0.25 秒取一帧，检查：字号、安全区、文字互相压住、字压在亮物体或图片上、对比度、太暗、一闪而过（字、公式出现不到 1 秒就没了）；
// 字幕字数与节奏；只有字幕、画面空着；片子声明的计算类事实（exposeFilm 的 facts）逐条核对；字幕里的阿拉伯数字是否都登记在 facts.md；
// 前提（剧本的 assume）和图表的数据来源有没有在画面上出现；图片是否都是片子目录里登记过的本地文件；用了 AI 图时片头的“AI 生成”标识；
// 画面上的字有没有繁体（剧本里写了 "hant" 的那一项除外）；页面有没有要访问片子目录以外的地址（渲染是断网的）。
// 推导太赶（一步还没看清就被下一步顶开）在编译剧本时就查了（story.mjs）。
// 同一个问题只报一条，后面列出它出现的所有时间段。几个浏览器并行取帧，2.5 分钟的片子几秒钟查完。
// --from/--to 只查一段（改某一幕时用，报告写到 out/qa_起-止.md）；片尾参考、太暗、前提、数据来源这类要看全片的项目只在完整质检里查。
// 有问题时退出码为 1。
import { launch, uses3d } from './cdp.mjs';
import { writeFileSync, readFileSync, existsSync, mkdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { availableParallelism } from 'node:os';
import path from 'node:path';
import { localImageProblem } from './safe.mjs';
import { HANT, hantChars, keptStrings } from './hans.mjs';
import { texMark, TEX_FIX } from './texmark.mjs';

const argv = process.argv.slice(2);
const flag = name => { const i = argv.indexOf(name); if (i < 0) return undefined; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const fromArg = flag('--from'), toArg = flag('--to'), workersArg = flag('--workers');
const [film, reportArg] = argv;
if (!film) { console.error('用法：node qa.mjs <film.html> [report.md] [--from 秒 --to 秒] [--workers N]'); process.exit(2); }
const partial = fromArg !== undefined || toArg !== undefined;
const filmDir = path.dirname(path.resolve(film));
const reportPath = reportArg || path.join(filmDir, 'out', partial ? `qa_${fromArg ?? 0}-${toArg ?? 'end'}.md` : 'qa.md');
const hantKept = keptStrings(filmDir).kept;   // 剧本里写了 "hant"、要保留繁体的字

const hex = h => {
  const m = h.match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
  if (!m) { const r = h.match(/rgba?\(([^)]+)\)/); if (r) return r[1].split(',').slice(0, 3).map(v => Number(v) / 255); return [0, 0, 0]; }
  const s = m[1].length === 3 ? [...m[1]].map(c => c + c).join('') : m[1];
  return [0, 2, 4].map(i => parseInt(s.slice(i, i + 2), 16) / 255);
};
const lin = c => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
const lum = rgb => 0.2126 * lin(rgb[0]) + 0.7152 * lin(rgb[1]) + 0.0722 * lin(rgb[2]);
const contrast = (fg, bg, a) => {
  const mix = fg.map((c, i) => a * c + (1 - a) * bg[i]);
  const [L1, L2] = [lum(mix), lum(bg)].sort((p, q) => q - p);
  return (L1 + 0.05) / (L2 + 0.05);
};
const inter = (p, q) => {
  const w = Math.min(p.x + p.w, q.x + q.w) - Math.max(p.x, q.x);
  const h = Math.min(p.y + p.h, q.y + q.h) - Math.max(p.y, q.y);
  return w > 0 && h > 0 ? w * h : 0;
};
const decimals = s => (String(s).split('.')[1] || '').length;
const n0 = v => (Number.isFinite(v) ? v.toFixed(0) : '?');
const bx = b => `(${n0(b.x)},${n0(b.y)},${n0(b.w)}×${n0(b.h)})`;

const tmpRoot = process.env.RENDER_TMP || undefined;
const url = pathToFileURL(path.resolve(film)).href;
const nWorkers = Math.max(1, Number(workersArg || Math.max(2, Math.min(6, availableParallelism() - 1))));
const browsers = [];
const issues = { size: [], safe: [], overlap: [], bright: [], contrast: [], dim: [], flash: [], blank: [], subs: [], facts: [], ledger: [], assume: [], sources: [], assets: [], ailabel: [], hant: [], tex: [], structure: [] };
const notes = [], factLines = [];
const started = Date.now();
try {
  const openPage = async () => {
    const b = await launch({ tmpRoot, webgl: uses3d(film) });
    browsers.push(b);
    const page = await b.open(url);
    if (!(await page.run('typeof window.__qa === "function"'))) throw new Error(`片子没有初始化（没调用 exposeFilm，或脚本出错）：\n${page.errors.join('\n')}`);
    await page.run('window.__ready');
    return page;
  };
  const first = await openPage();
  const TL = await first.run('__timeline');
  const isStory = await first.run('!!window.STORY');   // 剧本生成的片子：改法写剧本里的字段
  const meta = await first.run('__meta()');
  const assume = isStory ? await first.run('window.STORY.assume || []') : [];
  const [W, H] = meta.size, L = meta.layout;
  const RULES = {
    step: 0.25, minSize: 28, minSubSize: 48, safe: L.safe, visibleAlpha: 0.3, steadyAlpha: 0.78, flashSec: 1.0,
    contrastBg: meta.qaBg, contrastSmall: 4.5, contrastLarge: 3.0, maxChars: L.maxChars, minDur: TL.embedded ? 0.83 : 2.6, secPerChar: TL.embedded ? 0 : 0.2, ...(TL.qa || {}),
  };
  const from = Math.max(0, Number(fromArg ?? 0)), to = Math.min(TL.duration, Number(toArg ?? TL.duration));
  const times = [];
  for (let k = Math.ceil(from / RULES.step - 1e-9); k * RULES.step <= to + 1e-9; k++) times.push(+(k * RULES.step).toFixed(3));

  /* 字幕规则 */
  const subs = TL.subs || [];
  subs.forEach((s, i) => {
    const chars = [...s.zh.replace(/\s/g, '')].length;
    const dur = s.b - s.a;
    if (chars > RULES.maxChars) issues.subs.push(`${s.a}s「${s.zh}」${chars} 字，超过 ${RULES.maxChars}`);
    const need = Math.max(RULES.minDur, chars * RULES.secPerChar);
    if (dur + 1e-9 < need) issues.subs.push(`${s.a}s「${s.zh}」停留 ${dur.toFixed(1)}s，少于 ${need.toFixed(1)}s`);
    if (i && s.a < subs[i - 1].b + 0.15) issues.subs.push(`${s.a}s「${s.zh}」和上一句间隔不足 0.15s`);
    for (const h of s.hl || []) if (!s.zh.includes(h)) issues.subs.push(`${s.a}s 高亮词「${h}」不在字幕里`);
    if (s.b > TL.duration) issues.subs.push(`${s.a}s「${s.zh}」结束时间 ${s.b}s 超过片长 ${TL.duration}s`);
  });

  /* 计算类事实：片子在 exposeFilm 的 facts 里声明 */
  for (const f of meta.facts) {
    if ('check' in f) {
      const ok = f.check === true;
      factLines.push(`${ok ? '✓' : '✗'} ${f.say}`);
      if (!ok) issues.facts.push(`「${f.say}」判断不成立`);
      continue;
    }
    if (typeof f.calc !== 'number' || f.shown === undefined || !Number.isFinite(f.calc)) {
      issues.facts.push(`「${f.say}」缺 calc 或 shown，没法核对`);
      continue;
    }
    const shown = Number(String(f.shown).replace(/,/g, ''));
    const ok = f.approx ? Math.abs(shown - f.calc) / Math.max(1e-12, Math.abs(f.calc)) <= f.approx
      : Math.abs(shown - f.calc) <= 0.5 * Math.pow(10, -decimals(String(f.shown).replace(/,/g, ''))) + 1e-9;
    const calcStr = Number.isInteger(f.calc) ? String(f.calc) : String(Number(f.calc.toPrecision(8)));
    factLines.push(`${ok ? '✓' : '✗'} ${f.say}：写 ${f.shown}，算出 ${calcStr}${f.approx ? `（允许相对误差 ${f.approx * 100}%）` : ''}`);
    if (!ok) issues.facts.push(`「${f.say}」写的是 ${f.shown}，算出来是 ${calcStr}`);
  }
  if (!meta.facts.length) notes.push('片子没有声明计算类事实（exposeFilm 的 facts）。片中有算出来的数时，应该把公式写进 facts。');

  /* 事实账本：字幕里的每个阿拉伯数字都要在 facts.md 里出现 */
  const ledgerPath = path.join(filmDir, 'facts.md');
  if (!existsSync(ledgerPath)) issues.ledger.push('缺少事实账本 facts.md（和 film.html 放在同一目录）');
  else {
    const ledger = readFileSync(ledgerPath, 'utf8').replace(/(\d),(?=\d{3})/g, '$1');
    const computed = new Set(meta.facts.filter(f => f.shown !== undefined).map(f => String(f.shown).replace(/,/g, '').replace(/^[-−]/, '')));   // 计算类事实里的数：上面已经逐条核对过，不用再登记（负数去掉负号：字幕里取出来的数不带符号）
    for (const s of subs) {
      for (const raw of s.zh.match(/\d+(?:[.,]\d+)*/g) || []) {
        const n = raw.replace(/(\d),(?=\d{3})/g, '$1');
        if (computed.has(n)) continue;
        const re = new RegExp(`(?<![\\d.])${n.replace(/\./g, '\\.')}(?!\\d|\\.\\d)`);
        if (!re.test(ledger)) issues.ledger.push(`${s.a}s「${s.zh}」里的 ${raw} 没有登记在 facts.md`);
      }
    }
  }

  /* 素材清单：载入的每张图都要是片子目录里登记过的本地文件；AI 图只能当氛围图 */
  const assetsPath = path.join(filmDir, 'assets.json');
  let assetList = [];
  if (existsSync(assetsPath)) {
    try { assetList = JSON.parse(readFileSync(assetsPath, 'utf8')).assets || []; } catch (e) { issues.assets.push(`assets.json 不是合法的 JSON：${e.message}`); }
  }
  const norm = p => path.normalize(p).replace(/^\.\//, '');
  let noUse = 0;
  for (const im of meta.images) {
    const a = assetList.find(x => norm(x.file) === norm(im.path));
    if (!a) { issues.assets.push(`图片 ${im.path} 没有登记在 assets.json`); continue; }
    for (const k of ['source', 'license']) if (!a[k]) issues.assets.push(`assets.json 里 ${im.path} 缺 ${k}`);
    if (!!a.ai !== !!im.ai) issues.assets.push(`${im.path}：assets.json 写 ai=${!!a.ai}，片子里 loadImage 写 ai=${!!im.ai}，两边要一致`);
    if (a.ai && a.evidence === true) issues.assets.push(`${im.path}：AI 图不能当真图（evidence 写 false）；要表现真实的人、实验装置、手稿，换成搜来的真图，搜不到就用文字卡`);
    if (a.evidence === undefined) noUse++;
    const bad = localImageProblem(filmDir, im.path);
    if (bad) issues.assets.push(bad);
  }
  if (noUse) notes.push(`assets.json 里有 ${noUse} 张图没写 evidence（观众会当真的图写 true，只营造气氛的写 false），见 references/images.md`);
  const mixed = meta.images.some(i => i.ai) && meta.images.some(i => !i.ai);

  /* 逐帧取登记：几个浏览器并行 */
  const pages = [first, ...(await Promise.all(Array.from({ length: Math.max(0, Math.min(nWorkers, Math.ceil(times.length / 30)) - 1) }, openPage)))];
  const regs = new Array(times.length);
  await Promise.all(pages.map(async (pg, w) => {
    for (let i = w; i < times.length; i += pages.length) regs[i] = await pg.run(`__qa(${times[i].toFixed(3)})`);
  }));

  /* 逐帧检查：同一问题合并，记下出现的所有时刻 */
  const bg = hex(RULES.contrastBg);
  const maxAlpha = new Map();
  const allText = new Map();   // 字 → 清楚可见（≥ steadyAlpha）的帧数
  const hits = new Map();   // bucket|key → { bucket, msg, times }
  const hit = (bucket, key, t, msg) => { const k = bucket + '|' + key; const e = hits.get(k); if (e) e.times.push(t); else hits.set(k, { bucket, msg: typeof msg === 'function' ? msg() : msg, times: [t] }); };
  const blankT = [];         // 只有字幕、画面空着的帧（剧本片子才查：播放器把画面都登记了）
  const darkT = [];          // 3D 幕几乎全黑的帧：连着 1 秒以上才报（星空背景的幕，开幕时物体淡入前那半秒本来就黑；10-22 月相 3 次里 2 次被这半秒拦下、去翻源码）
  const sideT = [], sideWhat = new Map();   // 主画面空着、只剩一侧小卡片的帧，和那张卡片上的字
  const seen = new Map();    // 字 → 看得见（≥ 0.5）的帧序号（查“一闪而过”）
  let aiOk = 0, aiFrames = 0, endSeen = false;
  // 每段字全片最亮时的不透明度：对比度只在接近最亮时查（淡入淡出途中颜色本来就被底色冲淡，不算）
  const peak = new Map();
  for (const R of regs) for (const x of R.texts) { const k = `${x.role}|${x.s}`; if (x.a > (peak.get(k) || 0)) peak.set(k, x.a); }
  times.forEach((t, fi) => {
    const { shapes } = regs[fi];
    // 位置算不出来（NaN）的字：画不出来，也没法查。单独报出来，不参与后面的检查
    const texts = regs[fi].texts.filter(x => { if ([x.x, x.y, x.w, x.h].every(Number.isFinite)) return true; hit('structure', 'nan|' + x.s, t, () => `「${String(x.s).slice(0, 40)}」的位置算不出来（NaN），画面上看不到它：多半是 custom.js 里的坐标用了没定义的值；剧本生成的画面出现这个问题请告诉维护的人`); return false; });
    const vis = texts.filter(x => x.a >= RULES.visibleAlpha && x.w > 0);
    for (const x of vis) if (x.a >= RULES.steadyAlpha) allText.set(x.s, (allText.get(x.s) || 0) + 1);
    for (const x of texts) if (x.a >= 0.45 && x.w > 0 && !['sub', 'subline', 'decor', 'ailabel'].includes(x.role)) {
      const k = `${x.role}|${x.s}`, e = seen.get(k) || { fr: [], box: x };
      if (e.fr[e.fr.length - 1] !== fi) e.fr.push(fi);
      seen.set(k, e);
    }
    if (isStory && !vis.some(x => !['sub', 'subline', 'decor', 'assume'].includes(x.role)) && !shapes.some(sh => ['viz', 'image', 'panel', 'moon'].includes(sh.id) && (sh.a ?? 1) >= RULES.visibleAlpha)) blankT.push(t);
    if (shapes.some(sh => sh.id === 'dark3d' && (sh.a ?? 1) >= 0.6)) darkT.push(t);
    // 主画面空着、只剩一侧的小卡片（人物卡、信息卡）：字幕在讲的事画面上没有。画面上的东西全挤在左右一侧、加起来不到画面的 8%
    if (isStory) {
      const items = [...vis.filter(x => !['sub', 'subline', 'decor', 'assume'].includes(x.role)), ...shapes.filter(sh => ['viz', 'image', 'panel', 'moon'].includes(sh.id) && (sh.a ?? 1) >= RULES.visibleAlpha)]
        .filter(i => [i.x, i.y, i.w, i.h].every(Number.isFinite));
      if (items.length) {
        const x0 = Math.min(...items.map(i => i.x)), x1 = Math.max(...items.map(i => i.x + i.w)), y0 = Math.min(...items.map(i => i.y)), y1 = Math.max(...items.map(i => i.y + i.h));
        if ((x0 >= 0.62 * W || x1 <= 0.38 * W) && (x1 - x0) * (y1 - y0) < 0.08 * W * H) { sideT.push(t); sideWhat.set(t, items.find(i => i.s)?.s || ''); }
      }
    }
    if (vis.some(x => x.role === 'end')) endSeen = true;
    if (meta.ai && t <= 2 + 1e-9) {
      aiFrames++;
      const lab = texts.find(x => x.role === 'ailabel' && x.a >= 0.85 && /AI/.test(x.s) && /生成|合成/.test(x.s));
      if (lab && lab.h >= 0.05 * Math.min(W, H) - 0.5) aiOk++;
      else hit('ailabel', 'head', t, `片头没有清晰可见的“AI 生成”标识（字高要 ≥ 画面短边 5%，即 ${Math.ceil(0.05 * Math.min(W, H))}px）`);
    }
    if (mixed) for (const sh of shapes) { // 片子里同时有真图：AI 图上要有“AI 示意”
      if (!sh.ai || (sh.a ?? 1) < 0.6) continue;
      if (!vis.some(x => /AI/.test(x.s) && inter(x, sh) > 0.5 * x.w * x.h)) hit('ailabel', 'tag' + bx(sh), t, `AI 图 ${bx(sh)} 上没有“AI 示意”标注（片子里同时有照片、手稿这类真图，观众要分得清；drawCover 默认会加，别传 aiTag: false）`);
    }
    for (const x of texts) {
      if (x.role === 'decor' || x.role === 'subline' || x.role === 'ailabel') continue;
      const k = `${x.role}|${x.s}`;
      const prev = maxAlpha.get(k) || { a: 0, n: 0 };
      maxAlpha.set(k, { a: Math.max(prev.a, x.a), n: prev.n + 1 });
    }
    for (const x of vis) {
      if (x.role === 'subline') continue;
      const min = x.role === 'sub' && /[一-鿿]/.test(x.s) ? RULES.minSubSize : RULES.minSize;
      if (x.size + 1e-6 < min) hit('size', `${x.s}|${x.size.toFixed(0)}`, t, `「${x.s}」字号 ${x.size.toFixed(0)}px < ${min}px`);
      const S = RULES.safe;
      if (x.x < S.x0 || x.x + x.w > S.x1 || x.y < S.y0 || x.y + x.h > S.y1) {
        hit('safe', x.s, t, () => `「${x.s}」出了安全区（${bx(x)}；安全区 x ${S.x0}–${S.x1}、y ${S.y0}–${S.y1}）`);
      }
      if (x.a >= 0.85 && x.a >= 0.95 * (peak.get(`${x.role}|${x.s}`) || 1) && x.role !== 'decor') {
        const large = x.size >= 40;
        const c = contrast(hex(x.color), x.bg ? hex(x.bg) : typeof x.halo === 'string' ? hex(x.halo) : bg, x.a);   // 字压在色块上时，片子会登记那块的底色；有描边的字，按描边的颜色算
        const need = large ? RULES.contrastLarge : RULES.contrastSmall;
        if (c < need) hit('contrast', x.s, t, `「${x.s}」对比度 ${c.toFixed(2)} < ${need}`);
      }
      if (x.role !== 'decor') { // 画面上的字要用简体；剧本里写了 "hant" 的那一项（讲字形本身）除外
        const hc = hantChars(x.s);
        if (hc.length && !hantKept.some(k => k.includes(x.s.trim()))) hit('hant', x.s, t, () => `「${x.s}」有繁体字：${hc.map(c => `${c}→${HANT[c]}`).join('、')}`);
      }
      if (x.role !== 'decor' && x.role !== 'formula') { // 按公式排出来的字登记成 formula；别的字里有 ^\circ、\alpha 这类记号，就是原样露在画面上了
        const m = texMark(x.s);
        if (m) hit('tex', x.s, t, () => `「${x.s}」把公式记号 ${m} 原样画在了画面上：${TEX_FIX}`);
      }
    }
    for (let i = 0; i < vis.length; i++) {
      for (let j = i + 1; j < vis.length; j++) {
        const p = vis[i], q = vis[j];
        if (p.role === 'decor' || q.role === 'decor' || p.role === 'subline' || q.role === 'subline') continue;
        if (p.group && p.group === q.group) continue;
        const area = inter(p, q);
        if (area > 0.04 * Math.min(p.w * p.h, q.w * q.h)) {
          hit('overlap', [p.s, q.s].sort().join('|'), t, () => `「${p.s}」${bx(p)} 与「${q.s}」${bx(q)} 重叠`);
        }
      }
      const p = vis[i];
      if (p.role === 'decor' || p.role === 'subline' || p.halo || p.bg) continue;   // 有描边衬底或自带底色的字不怕压在亮物体上
      for (const sh of shapes) {
        if (sh.lum < 0.3) continue;
        if (inter(p, sh) > 0.02 * p.w * p.h) hit('bright', `${p.s}|${sh.id}`, t, `「${p.s}」压在${sh.id === 'image' ? '图片' : `亮物体 ${sh.id} `}上，没有衬板或描边`);
      }
    }
  });
  const ranges = ts => {
    const out = []; let a = ts[0], b = ts[0];
    for (const t of ts.slice(1)) { if (t - b <= RULES.step * 1.5 + 1e-9) b = t; else { out.push([a, b]); a = b = t; } }
    out.push([a, b]); return out;
  };
  const fmtR = rs => rs.slice(0, 6).map(([a, b]) => a === b ? `${a.toFixed(2)}s` : `${a.toFixed(2)}–${b.toFixed(2)}s`).join('、') + (rs.length > 6 ? ` 等 ${rs.length} 段` : '');
  for (const { bucket, msg, times: ts } of hits.values()) issues[bucket].push(`${fmtR(ranges(ts))}：${msg}`);

  /* 一闪而过：字、公式、标注看得见的时间连起来不到 1 秒（不算一直在变的计数器：同一个位置换了内容的） */
  // 同一处换了内容（“—”变成 51.4%、计数器一格格往上跳）：紧挨着的那一帧，同一个位置有别的字，而且那串字在这一段里不见了（一直在旁边的字不算）
  const here = fi => new Set(regs[fi].texts.filter(y => y.a >= 0.3).map(y => `${y.role}|${y.s}`));
  const sameSlot = (fi, box, s, role, inside) => fi >= 0 && fi < regs.length && regs[fi].texts.some(y => y.role === role && y.s !== s && y.a >= 0.3 && inter(y, box) > 0 && !here(inside).has(`${y.role}|${y.s}`));
  for (const [k, e] of seen) {
    const role = k.slice(0, k.indexOf('|')), s = k.slice(k.indexOf('|') + 1);
    const runs = []; let a = e.fr[0], b = e.fr[0];
    for (const f of e.fr.slice(1)) { if (f === b + 1) b = f; else { runs.push([a, b]); a = b = f; } }
    runs.push([a, b]);
    for (const [fa, fb] of runs) {
      const dur = (fb - fa + 1) * RULES.step;
      if (dur >= RULES.flashSec - 1e-9) continue;
      if (times[fa] <= from + 1e-9 || times[fb] >= to - 1e-9) continue;   // 查的这一段两头截断的不算
      const b0 = regs[fa].texts.find(y => `${y.role}|${y.s}` === k) || e.box, b1 = regs[fb].texts.find(y => `${y.role}|${y.s}` === k) || e.box;
      if (sameSlot(fa - 1, b0, s, role, fa) || sameSlot(fb + 1, b1, s, role, fb)) continue;   // 计数器、跑动的数
      issues.flash.push(`${times[fa].toFixed(2)}–${(times[fb] + RULES.step).toFixed(2)}s「${s.slice(0, 40)}」只露了约 ${dur.toFixed(2)} 秒就没了（至少 ${RULES.flashSec} 秒才看得清）。常见原因：until 写得太早、两样东西的 line 挨得太近、这一幕太短；让它多留一句字幕，或者干脆不放`);
    }
  }

  if (!partial) {
    for (const [k, { a, n }] of maxAlpha) {
      // 只看在画面上停留 ≥ 1 秒的文字（滚动中的数字这类过渡态不算）
      if (n >= 1 / RULES.step && a < RULES.steadyAlpha) issues.dim.push(`「${k.split('|').slice(1).join('|')}」全片最高不透明度 ${a.toFixed(2)} < ${RULES.steadyAlpha}`);
    }
    // 前提：剧本写了 assume，推导时要在画面上看得见（播放器默认挂在推导、演示类幕的左上角）
    if (assume.length) {
      const line = assume.join(' · '), n = allText.get(line) || 0;
      if (n * RULES.step < 2 - 1e-9) issues.assume.push(`剧本的前提「${line}」在画面上只清楚地出现了 ${(n * RULES.step).toFixed(1)} 秒：推导、演示类的幕（formula、plot、sim、geo……）默认会在左上角挂出来；这些幕都写了 "assume": false，或者没有这类幕时，给讲推导的那一幕写 "assume": true`);
    }
    // 图表旁的数据来源（bars、stat 的 source）
    for (const src of meta.sources) if (![...allText.keys()].some(s => s.includes(src))) issues.sources.push(`数据来源「${src}」没在画面上清楚地出现（图表被挡住、太淡，或者那一幕太短）`);
    if (!endSeen && !TL.embedded) issues.structure.push('没有片尾参考：片尾要列出处，文字用 role: \'end\'');   // 嵌在统一片子里时片尾在别的镜头
  }
  // 只有字幕、画面空着 3 秒以上
  if (blankT.length) for (const [a, b] of ranges(blankT)) if (b - a >= 3 - 1e-9)
    issues.blank.push(`${a.toFixed(2)}–${b.toFixed(2)}s 画面上只有字幕，空着 ${(b - a).toFixed(1)} 秒。给这几句配上画面：一句大字（big）、一行公式（tex）、猜题（guess）、一群人（crowd）、卡片（card），或者把这一幕的画面提前出现（line 写早一句）`);
  // 主画面空着、只剩一侧的小卡片 4 秒以上
  if (sideT.length) for (const [a, b] of ranges(sideT)) if (b - a >= 4 - 1e-9)
    issues.blank.push(`${a.toFixed(2)}–${b.toFixed(2)}s 主画面空着 ${(b - a).toFixed(1)} 秒，只剩一侧的小卡片（「${String(sideWhat.get(a)).slice(0, 16)}」那张）。字幕讲的事要上画面：一句大字（big）、一行公式（tex）、图表；或者把前面大字的 until 写晚，或者把卡片放到画面中间（"side": "center"）`);
  // 3D 画面几乎全黑 1 秒以上
  if (darkT.length) for (const [a, b] of ranges(darkT)) if (b - a >= 1 - 1e-9)
    issues.blank.push(`${a.toFixed(2)}–${b.toFixed(2)}s 3D 画面几乎全黑 ${(b - a).toFixed(1)} 秒：镜头可能对着空处、物体还没出现，或者 3D 渲染出错。用 contact 看这几秒，调 camera 的 pos、look`);
  // 渲染不联网，页面也只能读片子目录里的文件；有请求被拦下，说明哪里写了网址或目录外的路径（成片里会缺东西）
  const blocked = [...new Set(pages.flatMap(pg => pg.blocked || []))];
  if (blocked.length) issues.structure.push(`页面要访问片子目录以外的地址，已拦下（渲染不联网）：${blocked.slice(0, 4).join('、')}${blocked.length > 4 ? ` 等 ${blocked.length} 个` : ''}。图片、字体都放进片子目录、用相对路径；网上的图先下载、登记`);

  /* 只提示、不算问题的项目 */
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
  if (!partial) {
    if (TL.duration < 90 || TL.duration > 180) notes.push(`片长 ${mmss(TL.duration)}，常见在 2:00–2:40`);
    if (subs.length && (subs.length < 20 || subs.length > 40)) notes.push(`字幕 ${subs.length} 句，常见是 25–38 句`);
    if (TL.drop && (TL.drop < 8 || TL.drop > 22)) notes.push(`第一个重拍（片名）在 ${TL.drop}s，常见在 12–18s`);
    if (meta.ai) notes.push(`用了 AI 生成的图：片头标识 ${aiOk}/${aiFrames} 帧合格；发布时还要在平台上声明“内容由 AI 生成”`);
  } else notes.push(`这次只查了 ${from}–${to} 秒；片尾参考、前提、数据来源、“太暗”要看全片，只在完整质检里查`);

  const total = Object.values(issues).reduce((p, q) => p + q.length, 0);
  const sec = (title, arr) => `### ${title}（${arr.length}）\n${arr.length ? arr.map(x => `- ${x}`).join('\n') : '- 无'}\n`;
  const md = [
    `# 质检报告：${TL.title}${partial ? `（只查 ${from}–${to} 秒）` : ''}`, '',
    `画幅 ${W}×${H}（${L.kind}），主题 ${meta.theme}，抽查 ${times.length} 帧（每 ${RULES.step}s 一帧），共 **${total}** 个问题。`, '',
    `规则：字号 ≥ ${RULES.minSize}px（中文字幕 ≥ ${RULES.minSubSize}px）；文字在安全区 x ${RULES.safe.x0}–${RULES.safe.x1}、y ${RULES.safe.y0}–${RULES.safe.y1} 内；`,
    `可见文字互不重叠；文字不压在亮物体和图片上（有衬板、描边的除外）；稳定显示时对比度 ≥ ${RULES.contrastSmall}（40px 以上大字 ≥ ${RULES.contrastLarge}）；`,
    `每段文字最亮时不透明度 ≥ ${RULES.steadyAlpha}，露出来至少 ${RULES.flashSec} 秒；字幕每句 ≤ ${RULES.maxChars} 字、停留 ≥ max(${RULES.minDur}s, 字数×${RULES.secPerChar}s)、句间隔 ≥ 0.15s；`,
    '计算类事实逐条核对；字幕里的阿拉伯数字都要登记在 facts.md；前提、图表的数据来源要在画面上出现；素材登记、AI 标识按需检查；画面上的字用简体（剧本里写了 "hant" 的那一项除外）；普通文字里不能露出 ^\\circ、\\alpha 这类公式记号。',
    '每条问题前面是它出现的时间段，同一个问题只列一次；坐标写成 (x,y,宽×高)。', '',
    sec('字号', issues.size), sec('安全区', issues.safe), sec('文字重叠', issues.overlap), sec('字压在亮物体或图片上', issues.bright),
    sec('对比度', issues.contrast), sec('太暗', issues.dim), sec('一闪而过', issues.flash), sec('画面空着', issues.blank), sec('字幕规则', issues.subs), sec('计算类事实', issues.facts),
    sec('事实账本', issues.ledger), sec('前提没上屏', issues.assume), sec('数据来源', issues.sources), sec('素材登记', issues.assets), sec('AI 标识', issues.ailabel), sec('繁体字', issues.hant), sec('公式记号露出', issues.tex), sec('结构', issues.structure),
    '## 计算类事实明细', '', ...(factLines.length ? factLines.map(f => `- ${f}`) : ['- 无']), '',
    '## 提示（不算问题）', '', ...(notes.length ? notes.map(n => `- ${n}`) : ['- 无']), '',
  ].join('\n');
  mkdirSync(path.dirname(reportPath), { recursive: true });
  writeFileSync(reportPath, md);
  writeFileSync(reportPath.replace(/\.md$/, '.json'), JSON.stringify({ total, from, to, counts: Object.fromEntries(Object.entries(issues).map(([k, v]) => [k, v.length])), facts: factLines.length }, null, 1));
  console.log(`抽查 ${times.length} 帧（${pages.length} 个浏览器，${((Date.now() - started) / 1000).toFixed(1)} 秒），问题 ${total} 个 → ${reportPath}`);
  for (const [k, arr] of Object.entries(issues)) if (arr.length) { console.log(`  ${k}: ${arr.length}`); arr.slice(0, 10).forEach(x => console.log(`    - ${x}`)); if (arr.length > 10) console.log(`    …还有 ${arr.length - 10} 条，见报告`); }
  if (issues.hant.length) console.log('  繁体字的改法：node <skill>/tools/hans.mjs <片子目录> 一次转成简体（facts.md 照录原文，不动）；只有讲字形本身才保留繁体，在剧本那一项写 "hant": "保留的理由"');
  process.exitCode = total ? 1 : 0;
} finally {
  await Promise.all(browsers.map(b => b.close()));
}
