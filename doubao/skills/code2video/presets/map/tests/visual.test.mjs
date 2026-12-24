// 画面别停太久（10-27 用户：“那能不能优化下好看？”——10-26 GSB 里新版讲清楚全赢、好看全输，本机样片画面停住 6 秒以上的时间占全片 45–63%）：
// check 找出一个画面八秒以上没有变化、只在换字幕的地方；清单卡一行对一句字幕地亮出来，结尾回答时画面跟着字幕走
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, writeJSON } from './helpers.mjs';

function film(scenes) {
  const dir = path.join(tmp('msf-vis-'), 'f');
  const r = run([T('new.mjs'), dir, '--title', '测试画面', '--kind', 'battle', '--theme', 'ink']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('guandu', '官渡', 114.01, 34.73), P('wuchao', '乌巢', 114.42, 35.04), P('yangwu', '阳武', 113.96, 35.05), P('xu', '许都', 114.02, 33.99)] });
  writeJSON(path.join(dir, 'story.json'), { title: '测试画面', kind: 'battle', theme: 'ink', refs: ['《测试书》'], question: '兵少的曹操凭什么赢？',
    cast: [{ name: '曹操', famous: true }, { name: '袁绍', famous: true }], sides: { cao: { name: '曹操', color: 'red' }, yuan: { name: '袁绍', color: 'blue' } },
    scenes: [{ type: 'hook', show: ['guandu'], lines: ['兵少的曹操，凭什么赢？'] }, { type: 'title' }, ...scenes,
      { type: 'compare', left: '曹操', right: '袁绍', answer: true, rows: [['谋士的话', '听', '不听']], lines: ['曹操听劝，袁绍不听'] }, { type: 'end', dur: 2 }] });
  return dir;
}
const check = dir => { const r = run([T('make.mjs'), dir, 'check']); assert.equal(r.code, 0, r.out); return r.out; };
const four = ['两军在官渡相持了好几个月，谁也不让', '曹军的粮食一天比一天少，因为路远', '袁绍的谋士劝他分兵去偷袭许都城', '可袁绍听不进去，还把谋士骂了一顿'];

test('画面停住：同一个画面讲四句、只换字幕，check 提醒；中间推一次镜头、出一条小注就不提醒', { timeout: 120000 }, () => {
  let dir = film([{ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], lines: four }]);
  try {
    assert.match(check(dir), /画面停住：第 3 幕 \d:\d\d–\d:\d\d，\d+ 秒画面没有变化，只在换字幕（「两军在官渡相持了好几个月/);
  } finally { rm(path.dirname(dir)); }
  dir = film([{ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], lines: four, notes: [{ at: 'guandu', text: '粮快吃完了', line: 2 }], focus: [{ line: 3, frame: ['guandu', 'xu'] }] }]);
  try {
    assert.doesNotMatch(check(dir), /画面停住/);
  } finally { rm(path.dirname(dir)); }
});

test('清单卡：每行等和它最像的那句字幕说到时才亮；对不上的照旧一下亮完', { timeout: 120000 }, () => {
  const card = lines => ({ type: 'info', side: 'left', title: '为什么输', lines });
  const dir = film([{ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], lines: ['回到开头：袁绍为什么会输？', '兵多却不听劝，谋士投奔了对面', '粮仓离大营太远，守得也不严'],
    card: card(['兵多不听劝', '粮仓离得远']) },
  { type: 'map', frame: ['guandu', 'xu'], lines: ['后来曹操一步步统一了北方'], card: { ...card(['占城：今越南南部', '古里：今印度西南岸']), side: 'right' } }]);
  try {
    check(dir);
    const data = readFileSync(path.join(dir, 'story.data.js'), 'utf8'), S = JSON.parse(data.slice(data.indexOf('{'), data.lastIndexOf('}') + 1));
    const [a, b] = S.scenes.filter(s => s.card && s.card.type === 'info');
    assert.ok(Array.isArray(a.card.rowT) && a.card.rowT.length === 2, '第一张卡的两行各对一句');
    assert.ok(Math.abs(a.card.rowT[0] - (a.lines[1].a + 0.2)) < 0.05 && Math.abs(a.card.rowT[1] - (a.lines[2].a + 0.2)) < 0.05, `第 2、3 句说到时才亮：${a.card.rowT}`);
    assert.equal(b.card.rowT, undefined, '对不上字幕的清单照旧一下亮完');
  } finally { rm(path.dirname(dir)); }
});

test('第 1 句的 focus 当这一幕的取景（不然会截短换幕的推移、地名一闪）；后面拉回来没写 minKm 的，用这一幕原来的宽度', { timeout: 120000 }, () => {
  const dir = film([{ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], minKm: 120, lines: four,
    focus: [{ line: 1, frame: ['wuchao'], minKm: 40 }, { line: 3, frame: ['guandu', 'wuchao', 'yangwu'] }] }]);
  try {
    check(dir);
    const data = readFileSync(path.join(dir, 'story.data.js'), 'utf8'), S = JSON.parse(data.slice(data.indexOf('{'), data.lastIndexOf('}') + 1));
    const m = S.scenes.find(s => s.lines[0] && s.lines[0].zh === four[0]).map;
    assert.deepEqual(m.frame, ['wuchao'], '第 1 句的推近变成这一幕的取景');
    assert.equal(m.minKm, 40);
    assert.equal(m.steps.length, 1, '只剩第 3 句拉回来那一下');
    assert.equal(m.steps[0].minKm, 120, '拉回来用这一幕原来的宽度');
  } finally { rm(path.dirname(dir)); }
});

test('标记按标签对到 until 之后的那句、一直看不见时，check 报错', { timeout: 120000 }, () => {
  const lines = ['袁绍的粮仓在乌巢，堆满了粮车', '曹操一把火烧掉了乌巢的粮仓'];
  let dir = film([{ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], lines, marks: [{ type: 'camp', at: 'wuchao', side: 'yuan', label: '一把火', until: 1 }] }]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.notEqual(r.code, 0);
    assert.match(r.out, /第 1 个战场标记：从第 2 句才出来，until 却在第 1 句结束，一直看不见/);
  } finally { rm(path.dirname(dir)); }
  dir = film([{ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], lines, marks: [{ type: 'camp', at: 'wuchao', side: 'yuan', label: '一把火', line: 1, until: 1 }] }]);
  try { check(dir); } finally { rm(path.dirname(dir)); }
});
