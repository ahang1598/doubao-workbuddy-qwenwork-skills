// 公式测试页：把公式画成图，看排得对不对（上下标、分式、根号、化学式、几何记号），不用先做片子。
// 用法：node texsheet.mjs [输出.png] [--tex "公式" …] [--file 公式表.txt] [--theme gold] [--size 54]
//   不给公式：画一套常用公式（数学、几何、物理、化学，约 40 条，分几页）。--file：一行一条，# 开头的是注释。
//   输出 out.png、out_2.png……；写错的公式画成红字，写明错在哪。公式里不能用 \val{}（那是剧本编译时替换的）。
// 和片子一样在断网的无头浏览器里画，用的是 skill 里的 engine/core.js、engine/tex.js，字体按本机实际情况兜底（云电脑上没有 STIXGeneral）。
import { launch } from './cdp.mjs';
import { mkdtempSync, mkdirSync, copyFileSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2), list = [];
let theme = 'gold', size = 54, file = null, outArg = null;
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--tex') list.push(argv[++i]);
  else if (argv[i] === '--file') file = argv[++i];
  else if (argv[i] === '--theme') theme = argv[++i];
  else if (argv[i] === '--size') size = Number(argv[++i]);
  else if (!argv[i].startsWith('--')) outArg = argv[i];
}
const out = path.resolve(outArg || 'texsheet.png');
if (file) for (const l of readFileSync(file, 'utf8').split('\n')) if (l.trim() && !l.trim().startsWith('#')) list.push(l.trim());
const DEFAULT = [
  '# 数学', 'P(A)=\\frac{m}{n}', 'P(\\text{至少两人同一天})=1-\\prod_{k=0}^{22}\\frac{365-k}{365}\\approx 50.7\\%', '\\mathrm{C}_{n}^{m}=\\frac{n!}{m!\\,(n-m)!},\\quad \\mathrm{A}_{n}^{m}=n(n-1)\\cdots(n-m+1)',
  'x=\\frac{-b\\pm\\sqrt{b^2-4ac}}{2a}', 'S_n=\\frac{a_1(1-q^n)}{1-q}\\quad(q\\neq 1)', '\\lim_{n\\to\\infty}\\left(1+\\frac{1}{n}\\right)^{n}=e', '\\log_{2}8=3,\\quad \\lg 100=2,\\quad \\ln e=1',
  '\\sin^2\\alpha+\\cos^2\\alpha=1', '\\overline{x}=\\frac{1}{n}\\sum_{i=1}^{n}x_i,\\quad s^2=\\frac{1}{n}\\sum_{i=1}^{n}(x_i-\\overline{x})^2', '\\vec{a}\\cdot\\vec{b}=|\\vec{a}|\\,|\\vec{b}|\\cos\\theta',
  '0.\\dot{3}=\\frac{1}{3},\\quad x\\geqslant 0,\\quad y\\leqslant 3', '0.1\\,\\text{mm}\\times 2^{42}\\approx 44\\text{ 万千米}', '\\underbrace{\\frac{364}{365}\\times\\cdots\\times\\frac{364}{365}}_{22\\text{个}}',
  '# 几何', '\\triangle ABC\\backsim\\triangle DEF\\ \\Rightarrow\\ \\frac{AB}{DE}=\\frac{BC}{EF}', '\\triangle ABO\\cong\\triangle CDO,\\quad \\angle A=30^\\circ', '\\because AB\\parallel CD,\\quad \\therefore\\ \\angle 1=\\angle 2',
  'AB\\perp CD,\\quad \\odot O \\text{ 的半径 } r=\\frac{1}{2}AB', '\\overrightarrow{AB}+\\overrightarrow{BC}=\\overrightarrow{AC}', '\\frac{BO}{OA}=\\frac{EF}{FD}\\ \\Rightarrow\\ BO=\\frac{201\\times 2}{3}=134\\,\\text{m}',
  '# 物理', 'v=\\frac{s}{t},\\quad \\rho=\\frac{m}{V},\\quad G=mg,\\ g=9.8\\,\\text{N/kg}', 'h=\\frac{1}{2}gt^2,\\quad v=\\sqrt{2gh}\\approx 14\\,\\text{m/s}', 'E_{\\text{k}}=\\frac{1}{2}mv^2,\\quad p=\\frac{F}{S},\\quad I=\\frac{U}{R}',
  'Q=I^2Rt,\\quad c=3\\times 10^{8}\\,\\text{m/s},\\quad 1\\,\\text{km/h}=\\frac{1}{3.6}\\,\\text{m/s}',
  '# 化学', '\\ce{2H2 + O2 ==[点燃] 2H2O}', '\\ce{CaCO3 ==[高温] CaO + CO2 ^}', '\\ce{2KClO3 ==[MnO2][△] 2KCl + 3O2 ^}', '\\ce{CuSO4 + 2NaOH = Cu(OH)2 v + Na2SO4}',
  '\\ce{Fe^3+ + 3OH- -> Fe(OH)3 v}', '\\ce{N2 + 3H2 <=>[高温、高压][催化剂] 2NH3}', '\\ce{CuSO4*5H2O},\\quad \\ce{SO4^2-},\\quad \\ce{NH4+}',
];
const items = (list.length ? list : DEFAULT).map(s => (s.startsWith('# ') ? { head: s.slice(2) } : { tex: s }));

const work = mkdtempSync(path.join(tmpdir(), 'texsheet-'));
try {
  mkdirSync(path.join(work, 'engine'));
  for (const f of ['core.js', 'tex.js']) copyFileSync(path.join(here, '..', 'engine', f), path.join(work, 'engine', f));
  writeFileSync(path.join(work, 'sheet.html'), `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><style>html,body{margin:0;background:#000}</style></head><body>
<canvas id="c"></canvas>
<script id="timeline" type="application/json">${JSON.stringify({ title: '公式测试页', theme, size: [1920, 1080], duration: 1, fps: 30, subs: [] })}</script>
<script src="engine/core.js"></script><script src="engine/tex.js"></script>
<script>
const ITEMS = ${JSON.stringify(items).replace(/</g, '\\u003c')}, SIZE = ${Number(size) || 54};
// 分页：每条按实际高度从上往下排，排不下就换页（第一次用时算，字体那时已经就绪）
let PAGES = null;
const lay = it => { if (it.head) return { h: 70 }; try { const F = texLayout(it.tex, SIZE); return { F, h: F.h + F.d + 70 }; } catch (e) { return { err: e.message, h: SIZE + 70 }; } };
function paginate() {
  if (PAGES) return PAGES;
  PAGES = [[]];
  let y = 60;
  for (const it of ITEMS) { const L = lay(it); if (y + L.h > 1050 && PAGES[PAGES.length - 1].length) { PAGES.push([]); y = 60; } PAGES[PAGES.length - 1].push(it); y += L.h; }
  return PAGES;
}
function render(t) {
  const pages = paginate(), page = pages[Math.min(pages.length - 1, Math.floor(t))] || [];
  beginFrame();
  let y = 60;
  for (const it of page) {
    const L = lay(it);
    if (it.head) { txt(it.head, 80, y + 44, { size: 40, fam: FONT.serif, wt: 700, color: COL.gold, role: 'label' }); y += L.h; continue; }
    if (L.F) texDraw(L.F, 120, y + L.F.h, { align: 'left' });
    else txt('写错了：' + L.err.slice(0, 80), 120, y + SIZE * 0.8, { size: 30, color: '#F07A5F', role: 'label' });
    txt(it.tex.length > 110 ? it.tex.slice(0, 108) + '…' : it.tex, 120, y + L.h - 34, { size: 22, fam: 'Menlo, monospace', color: COL.dim, role: 'decor' });
    y += L.h;
  }
}
exposeFilm(render, {});
</script></body></html>`);
  const b = await launch();
  try {
    const page = await b.open(pathToFileURL(path.join(work, 'sheet.html')).href);
    if (!(await page.run('typeof window.__frame === "function"'))) throw new Error(`测试页没有初始化：\n${page.errors.join('\n')}`);
    await page.run('window.__ready');
    const n = await page.run('paginate().length'), ext = path.extname(out), stem = out.slice(0, out.length - ext.length);
    mkdirSync(path.dirname(out), { recursive: true });
    for (let k = 0; k < n; k++) {
      const len = await page.run(`(window.__png = __frame(${k + 0.5}, 'image/png')).length`);
      let data = '';
      for (let i = 0; i < len; i += 800000) data += await page.run(`window.__png.slice(${i}, ${i + 800000})`);
      const f = k ? `${stem}_${k + 1}${ext}` : out;
      writeFileSync(f, Buffer.from(data.slice(data.indexOf(',') + 1), 'base64'));
      console.log(f);
    }
    const bad = await page.run(`ITEMS.filter(it => it.tex).map(it => { try { texParse(it.tex); return null; } catch (e) { return e.message; } }).filter(Boolean)`);
    if (bad.length) { console.log(`有 ${bad.length} 条写错了：\n  - ${bad.join('\n  - ')}`); process.exitCode = 1; }
    else console.log(`${items.filter(x => x.tex).length} 条公式都能排；用 Read 一页页看图：上下标、分式、括号有没有错位，符号有没有缺字（缺字会显示成方框）`);
  } finally { await b.close(); }
} finally {
  rmSync(work, { recursive: true, force: true });
}
