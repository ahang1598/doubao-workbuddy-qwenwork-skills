// 质检：node qa.mjs <film.html> [report.md] [--from 秒 --to 秒] [--workers N]
// 全片每 0.25 秒取一帧，检查：字号、安全区、文字互相压住、字压在亮物体或图片上、对比度、太暗；
// 字幕字数与节奏；片子声明的计算类事实（exposeFilm 的 facts）；字幕里的阿拉伯数字是否都登记在 facts.md；
// 图片是否都登记在 assets.json；用了 AI 图时片头的“AI 生成”标识；
// 画面上的字有没有繁体（剧本里写了 "hant" 的那一项除外）。
// 同一个问题只报一条，后面列出它出现的所有时间段。几个浏览器并行取帧，2.5 分钟的片子几秒钟查完。
// --from/--to 只查一段（改某一幕时用，报告写到 out/qa_起-止.md）；片尾署名、太暗这类要看全片的项目只在完整质检里查。
// --flicker 另查“地名、人物标记一闪”（每 0.1 秒取一次透明度，跳得厉害的地方再按 30 帧/秒细查）：make.mjs 出全片前的质检会带上，
//   在渲染之前就查出来，不用等出完片再返工。
// 有问题时退出码为 1。
import { launch } from './cdp.mjs';
import { localImageProblem } from './safe.mjs';
import { HANT, hantChars, keptStrings } from './hans.mjs';
import { writeFileSync, readFileSync, existsSync, mkdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { availableParallelism } from 'node:os';
import path from 'node:path';

const argv = process.argv.slice(2);
const flag = name => { const i = argv.indexOf(name); if (i < 0) return undefined; const v = argv[i + 1]; argv.splice(i, 2); return v; };
const fromArg = flag('--from'), toArg = flag('--to'), workersArg = flag('--workers');
const flickerArg = argv.includes('--flicker');
if (flickerArg) argv.splice(argv.indexOf('--flicker'), 1);
const [film, reportArg] = argv;
if (!film) { console.error('用法：node qa.mjs <film.html> [report.md] [--from 秒 --to 秒] [--workers N]'); process.exit(2); }
const partial = fromArg !== undefined || toArg !== undefined;
const filmDir = path.dirname(path.resolve(film));
const hantKept = keptStrings(filmDir).kept;   // 剧本里写了 "hant"、要保留繁体的字
const reportPath = reportArg || path.join(filmDir, 'out', partial ? `qa_${fromArg ?? 0}-${toArg ?? 'end'}.md` : 'qa.md');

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
const bx = b => `(${b.x.toFixed(0)},${b.y.toFixed(0)},${b.w.toFixed(0)}×${b.h.toFixed(0)})`;

const tmpRoot = process.env.RENDER_TMP || undefined;
const url = pathToFileURL(path.resolve(film)).href;
const nWorkers = Math.max(1, Number(workersArg || Math.max(2, Math.min(6, availableParallelism() - 1))));
const browsers = [];
const issues = { size: [], safe: [], overlap: [], bright: [], contrast: [], dim: [], keyhid: [], tokhid: [], flicker: [], mapedge: [], blank: [], subs: [], facts: [], ledger: [], sources: [], assets: [], ailabel: [], hant: [], structure: [] };
const notes = [], factLines = [];
const started = Date.now();
try {
  const openPage = async () => {
    const b = await launch({ tmpRoot });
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
  const [W, H] = meta.size, L = meta.layout;
  const RULES = {
    step: 0.25, minSize: 28, minSubSize: 48, safe: L.safe, visibleAlpha: 0.3, steadyAlpha: 0.78,
    contrastBg: meta.qaBg, contrastSmall: 4.5, contrastLarge: 3.0, maxChars: L.maxChars, minDur: TL.embedded ? 0.83 : 2.6, secPerChar: TL.embedded ? 0 : 0.2, ...(TL.qa || {}),
  };
  const from = Math.max(0, Number(fromArg ?? 0)), to = Math.min(TL.duration, Number(toArg ?? TL.duration));
  const times = [];
  for (let k = Math.ceil(from / RULES.step - 1e-9); k * RULES.step <= to + 1e-9; k++) times.push(+(k * RULES.step).toFixed(3));
  if (TL.poster && !partial) times.splice(0, times.length, +(TL.poster.t - 0.25).toFixed(3), TL.poster.t);   // 形势图只看出图的那一刻（和前面一帧）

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
    const computed = new Set(meta.facts.filter(f => f.shown !== undefined).map(f => String(f.shown).replace(/,/g, '')));   // 计算类事实里的数：上面已经逐条核对过，不用再登记
    for (const s of subs) {
      for (const raw of s.zh.match(/\d+(?:[.,]\d+)*/g) || []) {
        const n = raw.replace(/(\d),(?=\d{3})/g, '$1');
        if (computed.has(n)) continue;
        const re = new RegExp(`(?<![\\d.])${n.replace(/\./g, '\\.')}(?!\\d|\\.\\d)`);
        if (!re.test(ledger)) issues.ledger.push(`${s.a}s「${s.zh}」里的 ${raw} 没有登记在 facts.md`);
      }
    }
  }

  /* 素材清单：载入的每张图都要登记在 assets.json；AI 图只能当氛围图 */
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
    if (a.ai && a.evidence === true) issues.assets.push(`${im.path}：AI 图不能当史料图（evidence 写 false）；要表现真实的人、物、地方，换成搜来的真图，搜不到就用代码画的名片卡、剪影`);
    if (a.evidence === undefined) noUse++;
    const bad = localImageProblem(filmDir, im.path);
    if (bad) issues.assets.push(bad);
  }
  if (noUse) notes.push(`assets.json 里有 ${noUse} 张图没写 evidence（观众会当真的史料图写 true，只营造气氛的写 false），见 references/images.md`);
  const mixed = meta.images.some(i => i.ai) && meta.images.some(i => !i.ai);

  /* 逐帧取登记：几个浏览器并行 */
  const pages = [first, ...(await Promise.all(Array.from({ length: Math.max(0, Math.min(nWorkers, Math.ceil(times.length / 30)) - 1) }, openPage)))];
  const regs = new Array(times.length);
  await Promise.all(pages.map(async (pg, w) => {
    for (let i = w; i < times.length; i += pages.length) regs[i] = await pg.run(`__qa(${times[i].toFixed(3)}, 1)`);   // 抽查不算前后帧（快；避让按这一帧原样，只会更显眼）
  }));

  /* 地名、人物标记一闪：按出片的帧率逐帧取各地名、标记的透明度，相邻两帧跳了一半以上就算。
     和出全片时 render.mjs 报的“地名硬切”是同一套取法、同一个标准（同一帧四个以上一起跳的是换场，不算）：这里过了，出片就不会再报。
     （以前每 0.1 秒取一次、跳 0.8 以上才细查，跳 0.5–0.8 的和不到 0.1 秒就恢复的一闪漏掉了，出完片才发现，又得重出一遍） */
  if (flickerArg) {
    const alphas = ts => `(${JSON.stringify(ts)}).map(t => { __qa(t); const m = {}; for (const x of REG.texts) if (x.role === 'map' || x.role === 'mark') { const k = x.role + ':' + x.s; m[k] = Math.max(m[k] || 0, x.a ?? 1); } return m; })`;
    const jumps = (P, Q, th) => { const j = []; for (const k of new Set([...Object.keys(P), ...Object.keys(Q)])) { const d = (Q[k] || 0) - (P[k] || 0); if (Math.abs(d) >= th) j.push([k, d]); } return j.length < 4 ? j : []; };
    const fps = TL.fps || 30, fts = [];
    for (let f = Math.ceil(from * fps - 1e-9); f / fps <= to + 1e-9; f++) fts.push(+(f / fps).toFixed(4));
    const A = new Array(fts.length), per = Math.ceil(fts.length / pages.length);
    await Promise.all(pages.map(async (pg, w) => { // 每个浏览器取连续的一段（镜头停住时地形不用重画，快）
      for (let i = w * per; i < Math.min(fts.length, (w + 1) * per); i += 30) {
        const part = fts.slice(i, Math.min(i + 30, (w + 1) * per, fts.length));
        (await pg.run(alphas(part))).forEach((m, j) => { A[i + j] = m; });
      }
    }));
    const found = new Map();
    for (let i = 0; i + 1 < fts.length; i++) for (const [k, d] of jumps(A[i], A[i + 1], 0.5)) {
      const name = k.replace(/^map:/, '').replace(/^mark:/, '人物标记'), e = found.get(k + (d > 0 ? '+' : '-')) || { name, d, ts: [] };
      e.ts.push(fts[i + 1]); found.set(k + (d > 0 ? '+' : '-'), e);
    }
    for (const e of found.values()) issues.flicker.push(`${[...new Set(e.ts)].sort((p, q) => p - q).slice(0, 6).map(t => t.toFixed(2) + 's').join('、')}「${e.name}」${e.d > 0 ? '突然出现' : '突然消失'}（一帧之内透明度跳了一半以上，看起来是一闪）`);
    if (issues.flicker.length) issues.flicker[issues.flicker.length - 1] += '。常见原因和改法：小注、卡片压住了停着的人物标记（给小注写 dx、dy 挪开，或换这一幕的标签方位 labels）；两个地名标签叠在一起、一个淡入时另一个换边（给其中一个换方位）；镜头一两帧之内跳到别处（两幕之间别插不带地图的幕，或加 focus 推移）';
  }

  /* 逐帧几何检查：同一问题合并，记下出现的所有时刻 */
  const bg = hex(RULES.contrastBg);
  const maxAlpha = new Map();
  const allText = new Set();
  const hits = new Map();   // bucket|key → { bucket, msg, times }
  const hit = (bucket, key, t, msg) => { const k = bucket + '|' + key; const e = hits.get(k); if (e) e.times.push(t); else hits.set(k, { bucket, msg: typeof msg === 'function' ? msg() : msg, times: [t] }); };
  const yields = new Map(); // 地名 → { times, by: Map(挡住它的 → 次数) }
  const tokY = new Map();   // 人物标记 → { hid: 停着却被淡掉的时刻, at: [时刻, 挡它的] }
  const edges = new Map();  // 露边的一侧 → { times, gap }
  const blankT = [];         // 只有字幕、画面空着的帧（剧本片子才查：播放器把画面都登记了）
  let aiOk = 0, aiFrames = 0, endSeen = false;
  // 每段字全片最亮时的不透明度：对比度只在接近最亮时查（淡入淡出途中颜色本来就被底色冲淡，不算）
  const peak = new Map();
  for (const R of regs) for (const x of R.texts) { const k = `${x.role}|${x.s}`; if (x.a > (peak.get(k) || 0)) peak.set(k, x.a); }
  times.forEach((t, fi) => {
    const { texts, shapes, yields: ys = [], toks: tks = [] } = regs[fi];
    for (const y of tks) { const e = tokY.get(y.s) || { hid: [], at: [] }; if ((y.mul ?? 0) < 0.5 && !y.mv) { e.hid.push(t); e.at.push([t, y.by]); } tokY.set(y.s, e); }
    const covers = shapes.filter(sh => (sh.id === 'panel' || sh.id === 'image' || sh.id === 'reserve') && (sh.a ?? 1) >= 0.6);   // reserve：剧本给卡片留出的那一侧
    for (const sh of shapes) if (sh.id === 'mapedge' && (sh.a ?? 1) >= 0.5) { // 露空白的那一条大半被卡片、图片盖住时看不出来，不算
      const cov = covers.reduce((m, c) => m + inter(sh, c), 0) / Math.max(1, sh.w * sh.h);
      if (cov >= 0.6) continue;
      const e = edges.get(sh.side) || { times: [], gap: 0 }; e.times.push(t); e.gap = Math.max(e.gap, sh.gap || 0); edges.set(sh.side, e);
    }
    for (const y of ys) { // mul：自动避让后还剩几成；< 0.5 算“淡掉了”；key：这一幕的重点地名
      const e = yields.get(y.s) || { times: [], hid: [], keyHid: [], by: new Map(), at: [] };
      e.times.push(t); if ((y.mul ?? 0) < 0.5) (y.key && !y.mv ? e.keyHid : e.hid).push(t);   // mv：挡它的东西正走过去，过一会儿就让开，不算问题
      e.by.set(y.by, (e.by.get(y.by) || 0) + 1); e.at.push([t, y.by]); yields.set(y.s, e);
    }
    const vis = texts.filter(x => x.a >= RULES.visibleAlpha && x.w > 0);
    for (const x of vis) allText.add(x.s);
    for (const x of vis) { // 画面上的字要用简体；剧本里写了 "hant" 的那一项（讲字形本身）除外
      if (x.role === 'decor') continue;
      const hc = hantChars(x.s);
      if (hc.length && !hantKept.some(k => k.includes(x.s.trim()))) hit('hant', x.s, t, () => `「${x.s}」有繁体字：${hc.map(c => `${c}→${HANT[c]}`).join('、')}`);
    }
    if (isStory && !vis.some(x => !['sub', 'subline', 'decor'].includes(x.role)) && !shapes.some(sh => ['viz', 'image', 'panel', 'moon'].includes(sh.id) && (sh.a ?? 1) >= RULES.visibleAlpha)) blankT.push(t);
    if (vis.some(x => x.role === 'end')) endSeen = true;
    if (meta.ai && t <= 2 + 1e-9) {
      aiFrames++;
      const lab = texts.find(x => x.role === 'ailabel' && x.a >= 0.85 && /AI/.test(x.s) && /生成|合成/.test(x.s));
      if (lab && lab.h >= 0.05 * Math.min(W, H) - 0.5) aiOk++;
      else hit('ailabel', 'head', t, `片头没有清晰可见的“AI 生成”标识（字高要 ≥ 画面短边 5%，即 ${Math.ceil(0.05 * Math.min(W, H))}px）`);
    }
    if (mixed) for (const sh of shapes) { // 片子里同时有真图：AI 图上要有“AI 示意”
      if (!sh.ai || (sh.a ?? 1) < 0.6) continue;
      if (!vis.some(x => /AI/.test(x.s) && inter(x, sh) > 0.5 * x.w * x.h)) hit('ailabel', 'tag' + bx(sh), t, `AI 图 ${bx(sh)} 上没有“AI 示意”标注（片子里同时有古画、照片这类真图，观众要分得清；drawCover 默认会加，别传 aiTag: false）`);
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
        const c = contrast(hex(x.color), x.bg ? hex(x.bg) : bg, x.a);   // 字压在色块上时，片子会登记那块的底色
        const need = large ? RULES.contrastLarge : RULES.contrastSmall;
        if (c < need) hit('contrast', x.s, t, `「${x.s}」对比度 ${c.toFixed(2)} < ${need}`);
      }
    }
    for (let i = 0; i < vis.length; i++) {
      for (let j = i + 1; j < vis.length; j++) {
        const p = vis[i], q = vis[j];
        if (p.role === 'decor' || q.role === 'decor' || p.role === 'subline' || q.role === 'subline') continue;
        if (p.group && p.group === q.group) continue;
        const area = inter(p, q);
        if (area > 0.04 * Math.min(p.w * p.h, q.w * q.h)) {
          hit('overlap', [p.s, q.s].sort().join('|'), t, () => {
            const own = [p, q].filter(x => x.role !== 'map' && x.role !== 'mark').map(x => `「${x.s}」`);
            const tip = own.length ? `${own.join('、')}是片子自己用 txt 写的，自动避让管不到：挪开它或错开时间` : '';
            return `「${p.s}」${bx(p)} 与「${q.s}」${bx(q)} 重叠${tip ? `。${tip}` : ''}`;
          });
        }
      }
      const p = vis[i];
      // 字先画、卡片（年份框、图例、小注底板）后画又盖在它上面：字被挡住了，画面上看不全
      if (p.o !== undefined && p.role !== 'decor') for (const sh of shapes) {
        if (sh.id !== 'panel' || sh.o === undefined || sh.o < p.o || (sh.a ?? 1) < 0.6) continue;
        if (inter(p, sh) > 0.2 * p.w * p.h) hit('overlap', `${p.s}|covered${bx(sh)}`, t, `「${p.s}」${bx(p)} 被后画的卡片 ${bx(sh)}（年份框、图例、别的卡片）盖住了：挪开这段字（小注写 dx、dy），或换个取景让它离开那里`);
      }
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
  // 按挡住它的东西给修法：人物标记从不让路，只能挪人物或换标签方位；别的地名可以靠优先级
  const fixFor = by => /^人物/.test(by) ? '人物标记不会让路：把它挪开（MAP.march 的 park、token 的位置），或改这个地名的标签方位（makeMap 的 labels）'
    : /^地名|圆点/.test(by) ? '这个地名更重要就在 MAP.mark 里加 pri: 2，或者改它的标签方位（makeMap 的 labels）'
    : /卡片|图片/.test(by) ? '卡片、图片盖住了它：取景时给卡片留出位置（MAP.frame 的 reserve），或者挪开卡片'
    : '片子自己写的字挡住了它：挪开那段字，或改这个地名的标签方位（makeMap 的 labels）';
  const blocker = name => { const e = yields.get(name); if (!e) return null; return [...e.by.entries()].sort((p, q) => q[1] - p[1])[0][0]; };
  if (!partial) {
    for (const [k, { a, n }] of maxAlpha) {
      // 只看在画面上停留 ≥ 1 秒的文字（滚动中的年份数字这类过渡态不算）
      if (n >= 1 / RULES.step && a < RULES.steadyAlpha) {
        const name = k.split('|').slice(1).join('|'), by = k.startsWith('map|') ? blocker(name) : null;
        issues.dim.push(`「${name}」全片最高不透明度 ${a.toFixed(2)} < ${RULES.steadyAlpha}` + (by ? `：自动避让一直让它给${by}让路。${fixFor(by)}` : ''));
      }
    }
    if (!endSeen && !TL.embedded) issues.structure.push('没有片尾参考：片尾要列出处和“示意”说明，文字用 role: \'end\'');   // 嵌在统一片子里时片尾在别的镜头
  }
  // 渲染不联网，页面也只能读片子目录里的文件；有请求被拦下，说明哪里写了网址或目录外的路径（成片里会缺东西）
  const blocked = [...new Set(pages.flatMap(pg => pg.blocked || []))];
  if (blocked.length) issues.structure.push(`页面要访问片子目录以外的地址，已拦下（渲染不联网）：${blocked.slice(0, 4).join('、')}${blocked.length > 4 ? ` 等 ${blocked.length} 个` : ''}。图片、字体都放进片子目录、用相对路径；网上的图先下载、登记`);
  // 被自动避让淡掉的地名：连续 2 秒以上的列出来，看看是不是重要的地名被挡住了
  const hidden = [];
  const blockerIn = (e, a, b) => { const c = new Map(); for (const [t, by] of e.at) if (t >= a - 1e-9 && t <= b + 1e-9) c.set(by, (c.get(by) || 0) + 1); return [...c.entries()].sort((p, q) => q[1] - p[1])[0]?.[0] || '别的元素'; };
  for (const [name, e] of yields) if (e.hid.length) for (const [a, b] of ranges(e.hid)) if (b - a >= 2 - 1e-9) hidden.push(`「${name}」${a.toFixed(2)}–${b.toFixed(2)}s 给${blockerIn(e, a, b)}让路，淡掉了`);
  // 重点地名（剧本里这一幕的 key、小注讲的地方；手写代码里 MAP.mark 的 key）被停着的东西挡住 1.5 秒以上：算问题
  const keyFix = by => isStory
    ? (/^人物/.test(by) ? '人物标记停在了标签那一侧：这一幕的 labels 把它的标签换到另一侧（top / bottom / left / right），人物会自动停到对面'
      : /^小注/.test(by) ? `${by}压住了它：删掉这条小注的 dx、dy，让它自动避开（会躲开地名、人物标记、年份框和图例）`
      : /卡片|图片/.test(by) ? '卡片或图片压住了它：卡片换一侧（side），或者取景留位置'
      : '别的地名或字挡住了它：这一幕的 labels 给它换个方位，或者把挡它的地名从这一幕的 show 里拿掉')
    : fixFor(by);
  const keyhidList = [];   // 给 fix.mjs 用：哪个地名、哪段时间、被什么挡
  for (const [name, e] of yields) if (e.keyHid.length) for (const [a, b] of ranges(e.keyHid)) if (b - a >= (TL.poster ? 0 : 1.5) - 1e-9) {   // 形势图只有这一刻，被挡就算
    const by = blockerIn(e, a, b);
    keyhidList.push({ name, a, b, by });
    issues.keyhid.push(`${a.toFixed(2)}–${b.toFixed(2)}s「${name}」是这一幕讲的地方，却给${by}让路，看不见。${keyFix(by)}${isStory && !/卡片|图片/.test(by) ? '（可以先跑 make.mjs <目录> fix：自动试标签方位、挪小注，挑能过质检的）' : ''}`);
  }
  // 停着的人物标记被小注、卡片、别的标记或画面边缘淡掉 1.5 秒以上（形势图：出图那一刻被淡掉就算）。以前不报，agent 只能去读引擎
  const tokFix = by => /^小注/.test(by) ? `${by}压住了它：删掉这条小注的 dx、dy，让它自动避开（会躲开地名、人物标记、年份框和图例），或者跑 make.mjs <目录> fix`
    : /^卡片|^图片/.test(by) ? '卡片或图片压住了它：卡片换一侧（side），或者取景（frame）给它留出位置'
    : /^人物/.test(by) ? '和别的人物标记挨得太近，被让掉了：给其中一支写 park（停在哪：[dx, dy] 像素），或者换取景把两处拉开'
    : by === '画面边缘' ? '离画面边缘太近：取景往里收（frame），或者写 park 往里挪'
    : '被字挡住了：挪开那段字（小注删掉 dx、dy 或换个 dx、dy；卡片换 side）';
  const tokhidList = [];   // 给 fix.mjs 用
  for (const [name, e] of tokY) if (e.hid.length) for (const [a, b] of ranges(e.hid)) if (b - a >= (TL.poster ? 0 : 1.5) - 1e-9) {
    const by = blockerIn(e, a, b);
    tokhidList.push({ name, a, b, by });
    issues.tokhid.push(`${a.toFixed(2)}–${b.toFixed(2)}s 人物标记「${name}」停着，却被${by}挡住，看不见。${tokFix(by)}`);
  }
  // 只有字幕、画面空着 3 秒以上
  if (blankT.length) for (const [a, b] of ranges(blankT)) if (b - a >= 3 - 1e-9)
    issues.blank.push(`${a.toFixed(2)}–${b.toFixed(2)}s 画面上只有字幕，空着 ${(b - a).toFixed(1)} 秒。给这几句配上画面：一句大字（big）、一行公式（tex）、猜题（guess）、一群人（crowd）、卡片（card），或者把这一幕的画面提前出现（line 写早一句）`);
  // 镜头超出了地形数据：视窗里露出空白
  for (const [side, e] of edges) for (const [a, b] of ranges(e.times)) if (b - a >= 1 - 1e-9)   // 镜头推移途中一闪而过的不算
    issues.mapedge.push(`${a.toFixed(2)}–${b.toFixed(2)}s 镜头超出了地形数据，${side}边露出最多 ${e.gap}px 空白。` + (isStory
      ? '这一幕的取景（frame，或 show、moves 里离得最远的那个地名）收紧一点，别带离战场太远的山脉地名；要么重跑 map 时把范围放大（--margin 0.3，可能要下载瓦片）'
      : '取景（MAP.frame）别带离得太远的地名，或缩小镜头；要么重新准备地图数据时把范围放大'));
  if (hidden.length) notes.push(`自动避让淡掉的地名（${hidden.length} 段）。确认没有该看见却看不见的；要它留着：挡它的是别的地名就加 pri: 2，是人物标记就挪人物或改标签方位（labels），是卡片就在取景时留位置（reserve）：\n${hidden.slice(0, 12).map(s => `  - ${s}`).join('\n')}${hidden.length > 12 ? `\n  - 还有 ${hidden.length - 12} 段，见 qa.md` : ''}`);

  /* 只提示、不算问题的项目 */
  const mmss = s => `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;
  if (!partial) {
    if (TL.duration < 90 || TL.duration > 180) notes.push(`片长 ${mmss(TL.duration)}，话题里表现好的多在 2:00–2:30`);
    if (subs.length && (subs.length < 20 || subs.length > 38)) notes.push(`字幕 ${subs.length} 句，常见是 25–35 句`);
    if (TL.drop && (TL.drop < 8 || TL.drop > 22)) notes.push(`第一个重拍（片名）在 ${TL.drop}s，常见在 12–18s`);
    if (meta.ai) notes.push(`用了 AI 生成的图：片头标识 ${aiOk}/${aiFrames} 帧合格；发布时还要在抖音“高级设置”里声明“内容由 AI 生成”`);
  } else notes.push(`这次只查了 ${from}–${to} 秒；片尾署名、片尾参考、“太暗”要看全片，只在完整质检里查`);

  const total = Object.values(issues).reduce((p, q) => p + q.length, 0);
  const sec = (title, arr) => `### ${title}（${arr.length}）\n${arr.length ? arr.map(x => `- ${x}`).join('\n') : '- 无'}\n`;
  const md = [
    `# 质检报告：${TL.title}${partial ? `（只查 ${from}–${to} 秒）` : ''}`, '',
    `画幅 ${W}×${H}（${L.kind}），主题 ${meta.theme}，抽查 ${times.length} 帧（每 ${RULES.step}s 一帧），共 **${total}** 个问题。`, '',
    `规则：字号 ≥ ${RULES.minSize}px（中文字幕 ≥ ${RULES.minSubSize}px）；文字在安全区 x ${RULES.safe.x0}–${RULES.safe.x1}、y ${RULES.safe.y0}–${RULES.safe.y1} 内；`,
    `可见文字互不重叠；文字不压在亮物体和图片上（有衬板、描边的除外）；稳定显示时对比度 ≥ ${RULES.contrastSmall}（40px 以上大字 ≥ ${RULES.contrastLarge}）；`,
    `每段文字最亮时不透明度 ≥ ${RULES.steadyAlpha}；字幕每句 ≤ ${RULES.maxChars} 字、停留 ≥ max(${RULES.minDur}s, 字数×${RULES.secPerChar}s)、句间隔 ≥ 0.15s；`,
    '计算类事实逐条核对；字幕里的阿拉伯数字都要登记在 facts.md；素材登记、AI 标识按需检查；画面上的字用简体（剧本里写了 "hant" 的那一项除外）。',
    '每条问题前面是它出现的时间段，同一个问题只列一次；坐标写成 (x,y,宽×高)。', '',
    sec('字号', issues.size), sec('安全区', issues.safe), sec('文字重叠', issues.overlap), sec('字压在亮物体或图片上', issues.bright),
    sec('对比度', issues.contrast), sec('太暗', issues.dim), sec('重点地名被挡', issues.keyhid), sec('人物标记被挡', issues.tokhid), sec('地名、人物标记一闪', issues.flicker), sec('地图露边', issues.mapedge), sec('画面空着', issues.blank), sec('字幕规则', issues.subs), sec('计算类事实', issues.facts),
    sec('事实账本', issues.ledger), sec('素材登记', issues.assets), sec('AI 标识', issues.ailabel), sec('繁体字', issues.hant), sec('结构', issues.structure),
    '## 计算类事实明细', '', ...(factLines.length ? factLines.map(f => `- ${f}`) : ['- 无']), '',
    '## 提示（不算问题）', '', ...(notes.length ? notes.map(n => `- ${n}`) : ['- 无']), '',
  ].join('\n');
  mkdirSync(path.dirname(reportPath), { recursive: true });
  writeFileSync(reportPath, md);
  writeFileSync(reportPath.replace(/\.md$/, '.json'), JSON.stringify({ total, from, to, counts: Object.fromEntries(Object.entries(issues).map(([k, v]) => [k, v.length])), keyhid: keyhidList, tokhid: tokhidList }, null, 1));
  console.log(`抽查 ${times.length} 帧（${pages.length} 个浏览器，${((Date.now() - started) / 1000).toFixed(1)} 秒），问题 ${total} 个 → ${reportPath}`);
  for (const [k, arr] of Object.entries(issues)) if (arr.length) { console.log(`  ${k}: ${arr.length}`); arr.slice(0, 10).forEach(x => console.log(`    - ${x}`)); if (arr.length > 10) console.log(`    …还有 ${arr.length - 10} 条，见报告`); }
  if (hidden.length) console.log(`  提示：自动避让淡掉了 ${hidden.length} 段地名，见报告末尾`);
  if (issues.hant.length) console.log('  繁体字的改法：node <skill>/tools/hans.mjs <片子目录> 一次转成简体（facts.md 照录原文，不动）；只有讲字形本身才保留繁体，在剧本那一项写 "hant": "保留的理由"');
  process.exitCode = total ? 1 : 0;
} finally {
  await Promise.all(browsers.map(b => b.close()));
}
