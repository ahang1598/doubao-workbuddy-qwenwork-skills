// 公式写法（engine/tex.js）：常用的数学、几何、物理、化学写法都能解析；写错时报“第几个字附近”；测试页能画出来。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync, statSync } from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { ROOT, run, T, tmp, rm } from './helpers.mjs';

const ctx = vm.createContext({});
vm.runInContext(`${readFileSync(path.join(ROOT, 'engine/tex.js'), 'utf8')}\n;globalThis.texParse = texParse;`, ctx);
const parse = s => JSON.parse(JSON.stringify(ctx.texParse(s)));   // 转一道 JSON：vm 里的数组和这边的不是同一个 Array，deepEqual 会不认
const flat = n => (n.k === 'group' ? n.list.flatMap(flat) : [n, ...(n.sup ? flat(n.sup) : []), ...(n.sub ? flat(n.sub) : [])]);

test('常用写法都能解析', () => {
  const ok = [
    'P(A)=\\frac{m}{n}', 'P(\\text{全都不同})=\\prod_{k=0}^{22}\\frac{365-k}{365}\\approx 49.3\\%', '\\mathrm{C}_{n}^{m}=\\frac{n!}{m!\\,(n-m)!}', '\\binom{23}{2}=253',
    'x=\\frac{-b\\pm\\sqrt{b^2-4ac}}{2a}', '\\sqrt[3]{8}=2', '\\lim_{n\\to\\infty}\\left(1+\\frac{1}{n}\\right)^{n}=e', '\\log_{2}8=3,\\ \\lg 100=2', '\\sin^2\\alpha+\\cos^2\\alpha=1',
    '\\underbrace{\\frac{364}{365}\\times\\cdots}_{22\\text{个}}', '\\overline{x}=\\frac{1}{n}\\sum_{i=1}^{n}x_i', '\\vec{a}\\cdot\\vec{b}', '\\overrightarrow{AB}+\\overrightarrow{BC}=\\overrightarrow{AC}', '\\hat{y}=bx+a', '0.\\dot{3}',
    '\\triangle ABC\\backsim\\triangle DEF', '\\triangle ABO\\cong\\triangle CDO', '\\angle A=30^\\circ', '\\angle B=90^{\\circ}', '\\because AB\\parallel CD,\\ \\therefore\\angle 1=\\angle 2', 'AB\\perp CD', '\\odot O',
    'x\\leqslant 3,\\ y\\geqslant 0', 'v=\\frac{s}{t}', 'g=9.8\\,\\text{N/kg}', 'E_{\\text{k}}=\\frac{1}{2}mv^2', 'c=3\\times10^{8}\\,\\text{m/s}', '\\rho=\\frac{m}{V}', '\\Delta t',
    '\\xrightarrow[\\triangle]{\\text{MnO}_2}', '\\xlongequal{点燃}', '\\ce{2H2 + O2 ==[点燃] 2H2O}', '\\ce{CaCO3 ==[高温] CaO + CO2 ^}', '\\ce{2KClO3 ==[MnO2][△] 2KCl + 3O2 ^}',
    '\\ce{CuSO4 + 2NaOH = Cu(OH)2 v + Na2SO4}', '\\ce{Fe^3+ + 3OH- -> Fe(OH)3 v}', '\\ce{N2 + 3H2 <=>[高温、高压][催化剂] 2NH3}', '\\ce{CuSO4*5H2O}', '\\ce{SO4^2-}', '\\ce{NH4+}',
    '=\\hl{\\val{p23|%1}}'.replace(/\\val\{[^}]*\}/, '50.7\\%'), '\\red{\\dim{x}}', '1{,}000', 'P(\\text{至少两人同一天})',
  ];
  for (const s of ok) assert.doesNotThrow(() => parse(s), s);
});

test('度数、化学式、重音的结构对', () => {
  const deg = flat(parse('30^\\circ'));
  assert.deepEqual(deg.map(n => n.s), ['30', '°'], '30^\\circ 写成度，不当上标');
  const h2o = flat(parse('\\ce{2H2O}'));
  assert.deepEqual(h2o.filter(n => n.s).map(n => n.s), ['2', 'H', '2', 'O'], '系数 2 正常、H 后面的 2 是下标');
  const H = parse('\\ce{2H2O}').list[0].list.find(n => n.s === 'H');
  assert.equal(H.sub.list[0].s, '2');
  assert.equal(H.font, 'rm', '元素符号正体');
  const fe = parse('\\ce{Fe^3+}').list[0].list[0];
  assert.equal(fe.sup.list[0].s, '3+', '电荷是上标');
  const oh = parse('\\ce{OH-}').list[0].list;
  assert.equal(oh[oh.length - 1].sup.list[0].s, '−', '末尾的负号是电荷');
  const arrow = parse('\\ce{A ->[点燃] B}').list[0].list.find(n => n.k === 'xarrow');
  assert.equal(arrow.dir, 'right');
  assert.ok(arrow.up, '条件写在箭头上');
  assert.equal(parse('\\ce{A = B}').list[0].list.find(n => n.k === 'xarrow').dir, 'equal', '单独的 = 是等号');
  assert.equal(parse('\\ce{A <=> B}').list[0].list.find(n => n.k === 'xarrow').dir, 'harpoons');
  assert.ok(flat(parse('\\ce{CO2 ^}')).some(n => n.s === '↑'), '单独的 ^ 是气体');
  assert.ok(flat(parse('\\ce{BaSO4 v}')).some(n => n.s === '↓'), '单独的 v 是沉淀');
  assert.equal(parse('\\overline{AB}').list[0].a, 'bar');
  assert.equal(parse('\\vec{a}').list[0].a, 'arrow');
  assert.equal(parse('\\cong').list[0].s, '≌', '全等按国内教材印成 ≌');
  const st = parse('\\underset{\\text{底数}}{2}^{\\overset{\\text{指数}}{n}}').list[0];
  assert.equal(st.k, 'stack', '\\underset 是正下方写小字');
  assert.equal(st.sup.list[0].k, 'stack', '上标里的 \\overset 也认');
  const ub = parse('\\underbrace{2}_{\\text{底数}}^{n}').list[0];
  assert.ok(ub.sub && ub.sup, '\\underbrace 同时带下标（说明）和上标（指数）');
  assert.equal(parse('\\backsim').list[0].s, '∽');
});

test('写错时报第几个字附近、错在哪', () => {
  const bad = [
    ['\\frac{1}{2', /少了 }/], ['\\foo x', /不认识的命令 \\foo/], ['x^', /缺一个参数/], ['x^2^3', /重复的上标/], ['\\left( x', /\\left 要配一个 \\right/],
    ['a}', /多了一个 }/], ['\\sqrt[3{x}', /\\sqrt\[ 少了 \]/], ['\\text 中文', /\\text 后面要跟/], ['\\ce{H2 ^}x}', /多了一个 }|多出/], ['\\ce{2H2 + O2 ->[点燃 2H2O}', /少了 \]/],
    ['\\ce{^2-}', /开头不能是下标、电荷/], ['\\ce{H2@O}', /不认识「@」/],
  ];
  for (const [src, why] of bad) assert.throws(() => parse(src), e => /第 \d+ 个字附近/.test(e.message) && why.test(e.message), src);
});

test('测试页：把公式画成图，写错的单独列出来', { timeout: 120000 }, () => {
  const dir = tmp('msf-tex-');
  try {
    const out = path.join(dir, 'sheet.png');
    let r = run([T('texsheet.mjs'), out, '--tex', '\\ce{2H2 + O2 ==[点燃] 2H2O}', '--tex', '\\triangle ABC\\backsim\\triangle DEF', '--tex', '30^\\circ']);
    assert.equal(r.code, 0, r.out);
    assert.ok(existsSync(out) && statSync(out).size > 20000, '测试页要画出来');
    r = run([T('texsheet.mjs'), path.join(dir, 'bad.png'), '--tex', '\\frac{1}{2', '--tex', 'x^2']);
    assert.equal(r.code, 1, r.out);
    assert.match(r.out, /有 1 条写错了/);
    r = run([T('texsheet.mjs'), path.join(dir, 'all.png')]);   // 自带的一套常用公式
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /条公式都能排/);
  } finally { rm(dir); }
});
