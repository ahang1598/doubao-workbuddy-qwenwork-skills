// 剧本编译（tools/story.mjs）：vars 引用换成算出来的数并登记成计算类事实；作者写的数要进账本；
// 查来的数据要标来源；前提、until、推导节奏、保留名字、繁体、几何作图这些写错时 check 就拦下，写清第几幕、怎么改。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { writeFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { run, T, rm, mathFilm, storyData, readJSON, writeJSON, ROOT } from './helpers.mjs';

const check = dir => run([T('make.mjs'), dir, 'check']);
const formula = (steps, lines) => ({ type: 'formula', lines, steps });

test('{变量|格式} 和 \\val{} 换成算出来的数，登记成计算类事实', () => {
  const dir = mathFilm([formula([{ tex: 'P=1-\\prod_{k=0}^{22}\\frac{365-k}{365}', line: 1 }, { tex: 'P\\approx\\hl{\\val{p|%1}}', line: 2 }],
    ['一年 365 天，算一算', '结果是【{p|%1}】'])], { vars: { p: '1 - prod(k=0..22, (365-k)/365)', n: 'first(n=1..400, 1 - prod(k=0..n-1, (365-k)/365) >= 0.5)' } });
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /p = 0\.507297/);
    const S = storyData(dir), sc = S.scenes.find(s => s.type === 'formula');
    assert.equal(sc.lines[1].zh, '结果是50.7%');
    assert.deepEqual(sc.lines[1].hl, ['50.7%']);
    assert.match(sc.formula.steps[1].tex, /50\.7\\%/);
    const f = S.facts.find(x => x.say.startsWith('p（%1）'));
    assert.ok(f && f.shown === '50.7' && Math.abs(f.calc - 50.72972) < 1e-3, JSON.stringify(S.facts));
  } finally { rm(dir); }
});

test('引用了没定义的变量、作者写的数没进账本、公式写错：一次全列出来', () => {
  const dir = mathFilm([formula([{ tex: '\\frac{1}{2', line: 1 }, { tex: 'x', line: 2 }], ['结果是 {q|%1}', '50 个人里，算一算'])]);
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /没有定义的变量：q/);
    assert.match(r.out, /「50 个人里，算一算」里的 50 没有登记在 facts\.md/);
    assert.match(r.out, /第 3 幕（formula）第 1 步：公式「\\frac\{1\}\{2」第 \d+ 个字附近：少了 }/);
    assert.ok(!existsSync(path.join(dir, 'film.html')), '剧本有错就不生成 film.html');
  } finally { rm(dir); }
});

test('直接写数的柱子是查来的数据：要写 source，会标在图旁边', () => {
  const bars = src => ({ type: 'bars', lines: ['原高 146.6 米', '现在 138.5 米'], ...(src ? { source: src } : {}), unit: '米',
    items: [{ label: '原高', value: 146.6, fmt: '.1', line: 1 }, { label: '现在', value: 138.5, fmt: '.1', line: 2 }] });
  const facts = '| 原高 146.6 米、现在 138.5 米 | 信息框 | 维基百科 |\n';
  let dir = mathFilm([bars(null)], { facts });
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /「原高」、「现在」直接写了数，是查来的数据：写 "source"/);
  } finally { rm(dir); }
  dir = mathFilm([bars('维基百科 Great Pyramid of Giza')], { facts });
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.deepEqual(storyData(dir).sources, ['维基百科 Great Pyramid of Giza']);
  } finally { rm(dir); }
});

test('前提：没写 assume 时提醒；写了就在推导的幕上屏；太长时报错', () => {
  let dir = mathFilm([formula([{ tex: 'x', line: 1 }], ['算一算'])], { assume: undefined });
  try {
    const s = JSON.parse(require_('story', dir)); delete s.assume; writeFileSync(path.join(dir, 'story.json'), JSON.stringify(s));
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /写进 "assume"/);
  } finally { rm(dir); }
  dir = mathFilm([formula([{ tex: 'x', line: 1 }], ['算一算']), { type: 'hook', lines: ['讲边界'], big: { text: '边界', line: 1 } }], { assume: ['一年按 365 天', '每天出生的可能性一样'] });
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    const S = storyData(dir);
    assert.deepEqual(S.assume, ['一年按 365 天', '每天出生的可能性一样']);
    assert.equal(S.scenes.find(s => s.type === 'formula').assume, true, '推导的幕挂前提');
    assert.equal(S.scenes.filter(s => s.type === 'hook').some(s => s.assume), false, '钩子不挂');
  } finally { rm(dir); }
  dir = mathFilm([formula([{ tex: 'x', line: 1 }], ['算一算'])], { assume: ['一年按 365 天，不算二月二十九日这一天', '每天出生的可能性一样', '生日之间互不影响', '没有双胞胎'] });
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /超过 20 字|一行放不下/);
  } finally { rm(dir); }
});

test('until 写在出现那句之前、推导一句里出两步、保留的变量名：check 拦下', () => {
  const dir = mathFilm([
    { type: 'hook', lines: ['第一句', '第二句'], big: { text: '大字', line: 2, until: 2 } },
    formula([{ tex: 'a=1', line: 1 }, { tex: 'b=2', line: 1 }], ['一句里出两步']),
  ], { vars: { p: '0.5', constructor: '1', pi: '3' } });
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /until 写的第 2 句不在出现的那句（第 2 句）之后/);
    assert.match(r.out, /第 1 步：完整显示只有 0\.0 秒就被下一步顶开.*同一句字幕里出现/);
    assert.match(r.out, /vars\.constructor：constructor 是保留的名字/);
    assert.match(r.out, /vars\.pi：pi 是保留的名字/);
  } finally { rm(dir); }
});

test('剧本里有繁体字：check 提醒用 hans.mjs 转', () => {
  const dir = mathFilm([{ type: 'quote', text: ['割之彌細', '所失彌少'], src: '刘徽注《九章算术》', lines: ['刘徽这样说'] }]);
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /剧本里 2 处有繁体（如「割之彌細」「所失彌少」/);
    assert.match(r.out, /hans\.mjs/);
  } finally { rm(dir); }
});

test('几何作图：点没定义、动点没写 move、kind 写错，都报第几个图形', () => {
  const dir = mathFilm([{ type: 'geo', lines: ['画一画', '再画'], points: { A: [0, 0], B: [3, 0], P: ['cos(pi*u)', 'sin(pi*u)'] },
    shapes: [{ seg: ['A', 'C'], line: 1 }, { line: 2 }, { circle: 'A', r: -1, line: 1 }, { angle: ['A', 'B'], line: 2 }, { seg: ['A', 'P'], line: 1 }] }]);
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /第 3 幕（geo）第 1 个图形：点 C 没有在 points 里定义/);
    assert.match(r.out, /第 2 个图形：要写其中一种：seg \/ ray \/ through/);
    assert.match(r.out, /第 3 个图形：r 写正数/);
    assert.match(r.out, /第 4 个图形：angle 写三个点/);
    assert.match(r.out, /点 P：坐标里用了 u（动点）：这一幕要写 "move"/);
  } finally { rm(dir); }
});

// 读剧本原文（测试里改字段用）
import { readFileSync } from 'node:fs';
function require_(what, dir) { return readFileSync(path.join(dir, `${what}.json`), 'utf8'); }

test('写了人教版：用了 \\binom、\\le、\\sim 时提醒；⩽ 的写法不提醒', () => {
  const dir = mathFilm([formula([{ tex: '\\binom{23}{2}=253', line: 1 }, { tex: 'x\\le 3,\\ \\triangle ABC\\sim\\triangle DEF', line: 2 }], ['组合数', '不等号和相似'])],
    { extra: { textbook: '人教版初中数学 九年级 概率初步' }, facts: '| 253 | C(23,2) | 算出 |\n| 3 | 例子 | — |\n' });
  try {
    let r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /教材口径：剧本写的是人教版：组合数写 \\mathrm\{C\}.*不等号印成 ⩽ ⩾.*相似写 \\backsim/);
    const s = JSON.parse(require_('story', dir));
    s.scenes[2].steps = [{ tex: '\\mathrm{C}_{23}^{2}=253', line: 1 }, { tex: 'x\\leqslant 3,\\ \\triangle ABC\\backsim\\triangle DEF', line: 2 }];
    writeFileSync(path.join(dir, 'story.json'), JSON.stringify(s));
    r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.doesNotMatch(r.out, /教材口径/);
  } finally { rm(dir); }
});

test('对数阶梯写 at：第几步在第几句时到，计数和字幕对得上；写反了报错', () => {
  const ladder = at => ({ type: 'ladder', f: '0.1e-3 * 2^n', from: 0, to: 42, unit: 'm', lines: ['开始对折', '第 14 次，一人高', '第 27 次，越过珠峰', '第 42 次，到月球'], ...(at ? { at } : {}),
    refs: [{ label: '一个人', v: 1.7, icon: 'person' }] });
  const facts = '| 14、27、42 次 | 对折次数 | 算出 |\n| 0.1 毫米 | 纸厚 | 设定 |\n| 1.7 米 | 人高 | 设定 |\n';
  let dir = mathFilm([ladder([[14, 2], [27, 3], [42, 4]])], { facts });
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    const sc = storyData(dir).scenes.find(s => s.ladder);
    const K = sc.ladder.keys;
    const nAt = t => { if (t <= K[0][0]) return K[0][1]; for (let i = 1; i < K.length; i++) if (t <= K[i][0]) { const [a, x] = K[i - 1], [b, y] = K[i]; return x + ((y - x) * (t - a)) / (b - a); } return K[K.length - 1][1]; };   // 和引擎的 keyed 一样按直线插值
    const shown = t => Math.floor(nAt(t) + 1e-9);   // 画面上的“第几次”
    for (const [n, k] of [[14, 2], [27, 3], [42, 4]]) {
      const { a, b } = sc.lines[k - 1];
      assert.equal(shown(a + 0.2), n, `第 ${k} 句一出来，计数就是第 ${n} 步`);
      // 字幕还在屏幕上时计数停在这一步，快换句时才往下一步爬
      for (let t = a + 0.2; t <= b - 0.4; t += 0.1) assert.equal(shown(t), n, `${t.toFixed(1)} 秒：字幕写第 ${n} 次，计数是 ${nAt(t).toFixed(1)}`);
    }
    const climb = K.findIndex(([, v]) => v === 27) - 1;   // 第 27 步前面那个关键帧：从这里开始爬
    assert.ok(K[climb][1] === 14 && K[climb + 1][0] - K[climb][0] >= 0.8 - 1e-9, `从第 14 步爬到第 27 步至少要 0.8 秒：${JSON.stringify(K)}`);
  } finally { rm(dir); }
  dir = mathFilm([ladder([[27, 3], [14, 2]])], { facts });
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /步数和句子都要从前往后排/);
  } finally { rm(dir); }
});

test('阶梯字幕点名“第 N 次到某参照物”：N 不是第一次到的那一步就提醒（测评里“第 14 次，到一个人高”只有 1.64 米）', () => {
  const ladder = lines => ({ type: 'ladder', f: '0.1e-3 * 2^n', from: 0, to: 20, unit: 'm', lines, refs: [{ label: '一个人', v: 1.7, icon: 'person' }] });
  const facts = '| 14、15 次 | 对折次数 | 算出 |\n| 0.1 毫米 | 纸厚 | 设定 |\n| 1.7 米 | 人高 | 设定 |\n';
  let dir = mathFilm([ladder(['开始对折', '第 14 次，到一个人高'])], { facts });
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /阶梯点名/);
    assert.match(r.out, /第一次到「一个人」是第 15 步，字幕写的是第 14 步/);
  } finally { rm(dir); }
  dir = mathFilm([ladder(['开始对折', '第 15 次，比一个人高'])], { facts });
  try { assert.doesNotMatch(check(dir).out, /阶梯点名/); } finally { rm(dir); }
});

test('八、九年级写了章节号就提醒核实；七年级上册 2.3、只写章名、账本里有目录出处的不提醒', () => {
  const sc = [formula([{ tex: 'P=\\frac{1}{2}', line: 1 }], ['抛一枚硬币'])];
  const cases = [
    ['人教版《数学》九年级上册 第二十五章 概率初步', '', true],
    ['人教版《数学》八年级下册 17.1 勾股定理', '', true],
    ['人教版《数学》七年级上册 2.3 有理数的乘方', '', false],
    ['人教版初中数学 九年级 概率初步', '', false],
    ['人教版《数学》九年级上册 第二十五章 概率初步', '| 第二十五章 概率初步 | 现行目录 | https://example.com/toc |\n', false],
  ];
  for (const [textbook, facts, warned] of cases) {
    const dir = mathFilm(sc, { extra: { textbook }, facts: '| 1、2、17 | 例子 | — |\n' + facts });
    try {
      const r = check(dir);
      assert.equal(r.code, 0, r.out);
      (warned ? assert.match : assert.doesNotMatch)(r.out, /教材章节号/, `${textbook}：\n${r.out}`);
    } finally { rm(dir); }
  }
});

test('facts.md 没有“说法核对”就提醒；登记了定性结论就不提醒', () => {
  const sc = [formula([{ tex: 'P=\\frac{1}{2}', line: 1 }], ['抛一枚硬币'])];
  let dir = mathFilm(sc, { facts: '| 1、2 | 例子 | — |\n' });
  try { assert.match(check(dir).out, /说法核对.*还没有这一节/); } finally { rm(dir); }
  dir = mathFilm(sc, { facts: '| 1、2 | 例子 | — |\n\n## 说法核对\n\n| 片中说法 | 依据 | 核对结果 |\n|---|---|---|\n| （例）示例行不算 | — | — |\n' });
  try { assert.match(check(dir).out, /说法核对.*是空的/); } finally { rm(dir); }
  dir = mathFilm(sc, { facts: '| 1、2 | 例子 | — |\n\n## 说法核对\n\n| 片中说法 | 依据 | 核对结果 |\n|---|---|---|\n| 正反面一样可能 | 硬币均匀，教材古典概型的假设 | 对 |\n' });
  try { assert.doesNotMatch(check(dir).out, /说法核对/); } finally { rm(dir); }
});

test('阶梯的第一个点名放在开始那一句：报清楚原因和改法（不说“比前一个早了”）', () => {
  const dir = mathFilm([{ type: 'ladder', f: '0.1e-3 * 2^n', from: 0, to: 20, unit: 'm', lines: ['第 15 次，比一个人高', '第 20 次，越过三十层楼'], at: [[15, 1], [20, 2]],
    refs: [{ label: '一个人', v: 1.7, icon: 'person' }] }], { facts: '| 15、20 次 | 对折 | 算出 |\n| 0.1 毫米 | 纸厚 | 设定 |\n| 1.7 米 | 人高 | 设定 |\n' });
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /第一个点名不能放在阶梯开始的那一句/);
    assert.doesNotMatch(r.out, /比前一个早了/);
  } finally { rm(dir); }
});

test('连着 30 秒以上只有字（公式、字卡、表格）：分镜表后面打一行“只有字的最长一段”；中间隔一幅会动的图就不打', () => {
  const words = ['先把这件事说清楚', '再往下推一步看看', '这里还要多说几句', '最后得出一个结论'];
  const hook = () => ({ type: 'hook', lines: words });
  const plot = { type: 'plot', f: 'x^2', var: 'x', from: 0, to: 2, lines: ['把它画出来看看'] };
  let dir = mathFilm([hook(), hook(), hook()]);
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /只有字的最长一段：第 3–5 幕（hook、hook、hook），0:\d\d\.\d–\d:\d\d\.\d，\d+ 秒。关键步骤落在这一段的话，配一个会动的图/);
  } finally { rm(dir); }
  dir = mathFilm([hook(), plot, hook(), plot, hook()]);
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.doesNotMatch(r.out, /只有字的最长一段/);
  } finally { rm(dir); }
});

test('几何点的 label 里写了 {变量}：报错并给出改法（点名不替换变量，要用文字）', () => {
  const dir = mathFilm([{ type: 'geo', lines: ['数轴上的一个点'], points: { O: [0, 0], A: { at: ['p', 0], label: '{p|.2}' } }, shapes: [{ seg: ['O', 'A'], line: 1 }] }]);
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /点 A：label「\{p\|\.2\}」：点的 label 只写点名，不替换 \{变量\}；要在点旁边写数，加一个文字 \{ "text": "\{p\|\.2\}", "at": "A"/);
  } finally { rm(dir); }
});

test('3D 镜头（three）：编译出太阳、镜头的关键帧和物体出现的时刻；只有用了 3D 的片子才载入 three.js', () => {
  const sc = { type: 'three', note: '示意图', lines: ['先看第一句话', '再看第二句话'], sun: [{ elev: 10 }, { line: 2, elev: 30, dur: 2 }],
    camera: [{ pos: [0, 2, 10], look: [0, 0, 0] }, { line: 2, pos: ['p', 3, 10], look: '你' }],
    objects: [{ person: '你', at: [0, 0, 0] }, { cone: { apex: '你', axis: 'antisun', angle: 42, len: 30 }, line: 2, clip: 'ground', ghost: 0.2, label: '圆锥' }] };
  let dir = mathFilm([sc], { vars: { p: '1+1' } });
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /3D 镜头 1 幕、共 \d+ 秒/);
    const th = storyData(dir).scenes.find(s => s.three).three;
    assert.equal(th.sun.length, 2);
    assert.equal(th.sun[1].elev, 30);
    assert.ok(Math.abs(th.sun[1].t1 - th.sun[1].t0 - 2) < 0.05, JSON.stringify(th.sun[1]));
    assert.deepEqual(th.cam[1].pos, [2, 3, 10]);
    assert.equal(th.cam[1].look, '你');
    const cone = th.objs.find(o => o.kind === 'cone');
    assert.equal(cone.angle, 42);
    assert.equal(cone.clip, 'ground');
    assert.ok(cone.t > th.objs[0].t);
    assert.match(readFileSync(path.join(dir, 'film.html'), 'utf8'), /engine\/vendor\/three\.min\.js/);
  } finally { rm(dir); }
  dir = mathFilm([formula([{ tex: 'P=\\frac{1}{2}', line: 1 }], ['抛一枚硬币'])], { facts: '| 1、2 | 例子 | — |\n' });
  try { check(dir); assert.doesNotMatch(readFileSync(path.join(dir, 'film.html'), 'utf8'), /three/); } finally { rm(dir); }
});

test('3D 镜头写错：没写 camera、物体种类不认识、点没定义、角度出界、动点没写 move 都报；没写 note、3D 合计超过 90 秒提醒', () => {
  let dir = mathFilm([{ type: 'three', lines: ['只有一句话'], points: { M: ['cos(u)', 0, 0] },
    objects: [{ cube: 1 }, { cone: { apex: 'X', axis: 'antisun', angle: 120, len: 3 } }, { sphere: 'M', r: 1 }] }]);
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /要写 camera/);
    assert.match(r.out, /第 1 个物体：要写其中一种：person \/ rays/);
    assert.match(r.out, /点 X 没有定义/);
    assert.match(r.out, /angle 是半顶角，在 0–90 度之间/);
    assert.match(r.out, /坐标里用了 u（动点）：这一幕要写 "move"/);
    assert.match(r.out, /3D 镜头要写 note/);
  } finally { rm(dir); }
  const long = () => ({ type: 'three', note: '示意图', camera: [{ pos: [0, 2, 10], look: [0, 0, 0] }], objects: [{ person: '你', at: [0, 0, 0] }],
    lines: Array.from({ length: 12 }, () => '这是一句比较长的字幕用来凑时长') });
  dir = mathFilm([long(), long()]);
  try {
    const r = check(dir);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /3D 镜头合计 \d+ 秒，超过 90 秒/);
  } finally { rm(dir); }
});

test('普通文字里写了公式记号（\\alpha、a^n、v_t）：check 报错并给改法；角的标注 7.2^\\circ（带小数点）、简单点名 A_1 照常按公式排，不报', () => {
  const geo = { type: 'geo', lines: ['先看一个角', '再看 a^n 这一条边'],
    points: { O: [0, 0], A: [3, 0], B: { at: [2, 2], label: 'A_1' }, C: { at: [0, 2], label: '\\beta' } },
    shapes: [{ angle: ['A', 'O', 'B'], line: 1, label: '7.2^\\circ' }, { seg: ['O', 'C'], line: 1, label: '\\alpha' }, { text: 'v_t', at: 'A', line: 2 }] };
  const dir = mathFilm([geo], { facts: '| 角度 7.2 度 | 示意 | 测试 |\n' });
  try {
    const r = check(dir);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /「\\alpha」里的 \\alpha 是公式记号，这里按普通文字显示，会原样露在画面上：度数直接写“°”/);
    assert.match(r.out, /「v_t」里的 v_t 是公式记号/);
    assert.match(r.out, /字幕「再看 a\^n 这一条边」里的 a\^n 是公式记号/);
    assert.match(r.out, /点 C：label「\\beta」里的 \\beta 是公式记号/);
    assert.doesNotMatch(r.out, /7\.2\^\\circ」里/);
    assert.doesNotMatch(r.out, /点 B：/);
    assert.match(r.out, /剧本有 4 个问题/);
  } finally { rm(dir); }
});

test('片尾写了“评论区”：check 提醒看用途（课堂片换说法，平台科普片可以留着）；示例的结尾不写', () => {
  const dir = mathFilm([]);
  try {
    const f = path.join(dir, 'story.json'), s = readJSON(f);
    s.scenes[s.scenes.length - 1].lines = ['评论区说说你的答案'];
    writeJSON(f, s);
    let r = check(dir);
    assert.match(r.out, /片尾：结尾写了“评论区”：课堂、作业用的片子换成“拿起笔算一算”/);
    s.scenes[s.scenes.length - 1].lines = ['拿起笔算一算'];
    writeJSON(f, s);
    r = check(dir);
    assert.doesNotMatch(r.out, /评论区/);
  } finally { rm(dir); }
  for (const ex of ['birthday', 'shadow', 'rainbow']) assert.doesNotMatch(readFileSync(path.join(ROOT, 'examples', ex, 'story.json'), 'utf8'), /评论区/, `示例 ${ex} 的结尾别写“评论区”（豆包会照着学）`);
});

test('公式里直接写 pH：check 提醒写 \\mathrm{pH}；写成 \\mathrm{pH} 的不提醒', () => {
  let dir = mathFilm([formula([{ tex: 'pH=-\\lg c', line: 1 }], ['酸碱度的定义'])]);
  try { assert.match(check(dir).out, /公式：pH 在公式里会排成斜体：写 \\mathrm\{pH\}/); } finally { rm(dir); }
  dir = mathFilm([formula([{ tex: '\\mathrm{pH}=-\\lg c', line: 1 }], ['酸碱度的定义'])]);
  try { assert.doesNotMatch(check(dir).out, /pH 在公式里会排成斜体/); } finally { rm(dir); }
});

test('几何图只占取景不到四成：check 提醒，点名没用上的隐藏点或手写的 view；正常取景不提醒', () => {
  const base = { type: 'geo', lines: ['先看一个正方形'], shapes: [{ poly: ['A', 'B', 'C', 'D'], line: 1 }] };
  const sq = { A: [0, 0], B: [1, 0], C: [1, 1], D: [0, 1] };
  let dir = mathFilm([{ ...base, points: { ...sq, Far: { at: [8, 8], hide: true } } }]);
  try { assert.match(check(dir).out, /取景：看得见的图只占取景的 \d+%，画出来会很小：没被图形用到的隐藏点 Far 把取景撑大了/); } finally { rm(dir); }
  dir = mathFilm([{ ...base, points: sq, view: [-4, 5, -4, 5] }]);
  try { assert.match(check(dir).out, /看得见的图只占取景的 11%，画出来会很小：手写的 view 比图大很多/); } finally { rm(dir); }
  dir = mathFilm([{ ...base, points: { ...sq, M: { at: [1, 1], hide: true } }, shapes: [...base.shapes, { seg: ['A', 'M'], line: 1 }] }]);
  try { assert.doesNotMatch(check(dir).out, /看得见的图只占取景/); } finally { rm(dir); }
});
