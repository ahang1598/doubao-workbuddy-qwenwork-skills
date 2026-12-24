// 质检（tools/qa.mjs）查数理片自己的风险：只有字幕、画面空着；字一闪而过；剧本的前提没上屏；画面上有繁体字。
// 一条片子里故意放进这几种问题，各项都要报出来，并写清时间段和改法；跑动的计数器（模拟的“已经模拟 N 个班”）不算一闪。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, rm, mathFilm, qaJSON, storyData, regAt } from './helpers.mjs';

const flashJS = `window.CUSTOM = { flash(t, s, A) {
  const a = A * env(t, s.lines[0].a + 1, s.lines[0].a + 1.5, 0.05, 0.05);   // 只露半秒
  if (a > 0.01) txt('一闪就没了', 960, 400, { size: 60, color: COL.ink, a, align: 'center', role: 'label' });
} };\n`;

test('画面空着、一闪而过、前提没上屏、繁体字：都报出来；模拟的计数器不算一闪', { timeout: 240000 }, () => {
  const dir = mathFilm([
    { type: 'hook', lines: ['这几句只有字幕', '画面上什么也没有', '一直空着'] },
    { type: 'hook', custom: 'flash', lines: ['这里有个字一闪而过', '后面还有一句'], big: { text: '大字一直在', line: 1 } },
    { type: 'formula', assume: false, lines: ['推导这一幕不挂前提', '再写一步'], steps: [{ tex: 'P=\\frac{1}{2}', line: 1 }, { tex: 'P=0.5', line: 2 }] },
    { type: 'quote', text: ['割之彌細', '所失彌少'], src: '刘徽注《九章算术》', lines: ['刘徽这样说'] },
    { type: 'sim', assume: false, kind: 'coin', p: 0.5, trials: 200, seed: 7, result: 'r', lines: ['抛 200 次硬币', '正面占了 {r|%1}'] },
  ], { assume: ['硬币两面一样重'], custom: flashJS, facts: '| 抛 200 次硬币 | 模拟次数，作者设定 | — |\n| P=0.5 | 硬币正反等可能 | — |\n' });
  try {
    const r = run([T('make.mjs'), dir, 'qa']);
    assert.equal(r.code, 1, r.out);
    const q = qaJSON(dir).counts, md = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.ok(q.blank >= 1, `应该报“画面空着”：\n${md}`);
    assert.match(md, /画面上只有字幕，空着 \d+\.\d 秒/);
    assert.equal(q.flash, 1, `应该只报 1 处“一闪而过”（计数器不算）：\n${md}`);
    assert.match(md, /「一闪就没了」只露了约 0\.\d+ 秒就没了/);
    assert.equal(q.assume, 1, `应该报“前提没上屏”：\n${md}`);
    assert.match(md, /剧本的前提「硬币两面一样重」在画面上只清楚地出现了 0\.0 秒/);
    assert.ok(q.hant >= 1, `应该报“繁体字”：\n${md}`);
    assert.match(md, /彌→弥/);
  } finally { rm(dir); }
});

test('前提默认挂在推导的幕上，质检能看到；只查一段时不查前提', { timeout: 240000 }, () => {
  const dir = mathFilm([
    { type: 'formula', lines: ['推导第一步', '推导第二步'], steps: [{ tex: 'P=\\frac{1}{2}', line: 1 }, { tex: 'P=0.5', line: 2 }] },
  ], { assume: ['硬币两面一样重'], facts: '| P=0.5 | 硬币正反等可能 | — |\n' });
  try {
    let r = run([T('make.mjs'), dir, 'qa']);
    assert.equal(qaJSON(dir).counts.assume, 0, r.out);
    r = run([T('make.mjs'), dir, 'qa', '--from', '0', '--to', '5']);
    assert.match(readFileSync(path.join(dir, 'out', 'qa_0-5.md'), 'utf8'), /前提、数据来源、“太暗”要看全片/);
  } finally { rm(dir); }
});

test('一幕 6 步推导：最早那一步被挤出画面时不崩、位置不是 NaN', { timeout: 240000 }, () => {
  const steps = ['a=1', 'b=a+1', 'c=b+1', 'd=c+1', 'e=d+1', 'f=e+1'].map((tex, k) => ({ tex, line: k + 1 }));
  const dir = mathFilm([{ type: 'formula', lines: ['第一步', '第二步', '第三步', '第四步', '第五步', '第六步'], steps }], { assume: [] });
  try {
    const r = run([T('make.mjs'), dir, 'qa']);
    assert.doesNotMatch(r.out, /TypeError|Cannot read/, r.out.slice(-800));
    assert.equal(qaJSON(dir).counts.structure, 0, readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8'));
  } finally { rm(dir); }
});

test('主画面空着、只剩一侧的小卡片 4 秒以上：报出来；卡片旁边一直有大字时不报', { timeout: 240000 }, () => {
  const card = { type: 'info', side: 'right', title: '王虹', lines: ['纽约大学柯朗研究所', '与扎尔合作'], line: 1 };
  const dir = mathFilm([
    { type: 'hook', lines: ['三维挂谷集合，维数必为三', '三篇论文，主证明一百多页', '她获得了菲尔兹奖', '第三位获奖的女性数学家'], big: { text: '维数必为三', line: 1, until: 2 }, card },
    { type: 'hook', lines: ['这一幕卡片旁边一直有大字', '大字一直在', '还在'], big: { text: '大字一直在', line: 1 }, card: { ...card, title: '旁边有大字' } },
  ]);
  try {
    run([T('make.mjs'), dir, 'qa']);
    const md = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(md, /主画面空着 \d+\.\d 秒，只剩一侧的小卡片（「王虹」那张）/, md);
    assert.doesNotMatch(md, /「旁边有大字」那张/, md);
  } finally { rm(dir); }
});

test('字幕里算出来的负数（-3）：质检不当成没登记的数', { timeout: 240000 }, () => {
  const dir = mathFilm([{ type: 'formula', lines: ['代入一半，得 {c|int}'], steps: [{ tex: '8\\times 0.5^3-6\\times 0.5-1=\\val{c|int}', line: 1 }], hold: 1.5 }],
    { vars: { c: '8*0.5^3-6*0.5-1' }, facts: '| 8、6、0.5、1 | 演示用（结果那个数故意不登记） | — |\n' });
  try {
    run([T('make.mjs'), dir, 'qa']);
    const md = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.equal(qaJSON(dir).counts.ledger || 0, 0, md);
  } finally { rm(dir); }
});

test('画面上把公式记号原样画了出来（自定义画面写了 \\alpha）：质检报出来；角的标注 7.2^\\circ 按公式排，不报', { timeout: 240000 }, () => {
  const leakJS = `window.CUSTOM = { leak(t, s, A) { txt('\\\\alpha 角', 960, 300, { size: 60, color: COL.ink, a: A, align: 'center', role: 'label' }); } };\n`;
  const dir = mathFilm([
    { type: 'geo', lines: ['先看一个角', '角的大小标在旁边'], points: { O: [0, 0], A: [3, 0], B: [2, 2] },
      shapes: [{ seg: ['O', 'A'], line: 1 }, { seg: ['O', 'B'], line: 1 }, { angle: ['A', 'O', 'B'], line: 1, label: '7.2^\\circ' }] },
    { type: 'hook', custom: 'leak', lines: ['这一幕故意画错一个字', '后面还有一句'], big: { text: '大字一直在', line: 1 } },
  ], { custom: leakJS, facts: '| 角度 7.2 度 | 示意 | 测试 |\n' });
  try {
    run([T('make.mjs'), dir, 'qa']);
    const md = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.equal(qaJSON(dir).counts.tex, 1, md);
    assert.match(md, /「\\alpha 角」把公式记号 \\alpha 原样画在了画面上/);
    assert.doesNotMatch(md, /7\.2\^\\circ」把公式记号/);
  } finally { rm(dir); }
});

test('函数图：右下角的标记点和 x 轴名不再压在一起（轴名挪到刻度数字下面）；带底色的小标签按整块底色登记', { timeout: 240000 }, async () => {
  const sc = { type: 'plot', f: '-3*x', var: 'x', from: 0, to: 3, xLabel: '第二个乘数', yLabel: '积', lines: ['换成 -3 开头：乘 1、乘 2、乘 3', '得 -3、-6、-9'],
    marks: [{ x: 1, label: '-3', line: 2 }, { x: 2, label: '-6', line: 2 }, { x: 3, label: '-9', line: 2 }] };
  const dir = mathFilm([sc], { facts: '| -3、-6、-9、1、2、3 | 演示用 | — |\n' });
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.equal(qaJSON(dir).counts.overlap || 0, 0, r.out.slice(-1500));
    const s = storyData(dir).scenes.find(x => x.plot), t = s.lines[1].b - 0.3;
    const R = await regAt(dir, t), find = s0 => R.texts.find(x => x.s === s0);
    const xl = find('第二个乘数'), chip = find('-9'), ticks = ['0', '0.5', '1', '1.5', '2', '2.5', '3'].map(find).filter(Boolean);
    assert.ok(xl && chip && ticks.length >= 5, JSON.stringify(R.texts.map(x => x.s)));
    assert.ok(xl.y > Math.max(...ticks.map(k => k.y + k.h)), `轴名要在刻度数字下面：${JSON.stringify({ xl, tick: ticks[0] })}`);
    assert.ok(chip.h >= 40, `小标签要按整块底色登记（高 ≥ 40）：${JSON.stringify(chip)}`);
    const inter = (p, q) => Math.max(0, Math.min(p.x + p.w, q.x + q.w) - Math.max(p.x, q.x)) * Math.max(0, Math.min(p.y + p.h, q.y + q.h) - Math.max(p.y, q.y));
    assert.equal(inter(xl, chip), 0, JSON.stringify({ xl, chip }));
  } finally { rm(dir); }
});

test('猜题：7、8 个字的选项自动缩小字号，放得进框里', { timeout: 240000 }, async () => {
  const sc = { type: 'hook', lines: ['月亮为什么会变样子？', '先猜一猜'], guess: { q: '月亮为什么会变样子？', options: ['月亮自己变了', '被地球影子挡住', '看到的亮面一直变'], answer: 3, line: 1 } };
  const dir = mathFilm([sc]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out.slice(-1500));
    const s = storyData(dir).scenes.find(x => x.guess), R = await regAt(dir, s.lines[1].b - 0.3);
    for (const o of sc.guess.options) {
      const x = R.texts.find(y => y.s === o);
      assert.ok(x, `没画出「${o}」`);
      assert.ok(x.w <= 400 - 40, `「${o}」宽 ${Math.round(x.w)}，放不进 400 宽的框`);
    }
  } finally { rm(dir); }
});
