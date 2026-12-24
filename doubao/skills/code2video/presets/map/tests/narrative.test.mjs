// 讲清楚（10-23 用户：“最大的问题是叙事有跳跃感，前后因果不明确”；“用这种方式多做几个，找到规律优化 skill”）：
// check 按学生视角提醒——没写要回答的问题、钩子没问、结尾没答；点名的人第一次出场没交代身份；字幕里有文言词；一幕几句都只说发生了什么；写出通读稿
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, writeJSON } from './helpers.mjs';

function film(story) {
  const dir = path.join(tmp('msf-narr-'), 'f');
  const r = run([T('new.mjs'), dir, '--title', '测试讲清楚', '--kind', 'battle', '--theme', 'ink']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('guandu', '官渡', 114.01, 34.73), P('wuchao', '乌巢', 114.42, 35.04), P('yangwu', '阳武', 113.96, 35.05), P('xu', '许都', 114.02, 33.99)] });
  writeJSON(path.join(dir, 'story.json'), { title: '测试讲清楚', kind: 'battle', theme: 'ink', refs: ['《测试书》'],
    sides: { cao: { name: '曹操', color: 'red' }, yuan: { name: '袁绍', color: 'blue' } }, ...story });
  return dir;
}
const map = (lines, extra = {}) => ({ type: 'map', frame: ['guandu', 'wuchao', 'yangwu'], lines, ...extra });
const check = dir => { const r = run([T('make.mjs'), dir, 'check']); assert.equal(r.code, 0, r.out); return r.out; };

test('讲清楚：没写问题、钩子没问、结尾没答，check 都提醒；写了问题、钩子问出来、结尾用对照回答就不提醒', { timeout: 120000 }, () => {
  const body = [map(['袁绍南下，因为想吞掉曹操']), map(['曹操守官渡，挡住去许都的路']), map(['许攸投奔曹操，因为家人被抓']), map(['曹军烧了乌巢，袁军于是崩溃'])];
  let dir = film({ scenes: [{ type: 'hook', show: ['guandu'], lines: ['袁绍兵多，曹操兵少'] }, { type: 'title' }, ...body, { type: 'end', dur: 2 }] });
  try {
    const out = check(dir);
    assert.match(out, /讲清楚：没写这部片要回答的问题/);
    assert.match(out, /讲清楚：没写人物表/);
  } finally { rm(path.dirname(dir)); }
  dir = film({ question: '兵少的曹操凭什么赢？', scenes: [{ type: 'hook', show: ['guandu'], lines: ['袁绍兵多，曹操兵少'] }, { type: 'title' }, ...body, { type: 'end', dur: 2 }] });
  try {
    const out = check(dir);
    assert.match(out, /讲清楚：钩子没把问题抛出来/);
    assert.match(out, /讲清楚：结尾没回答开头的问题/);
  } finally { rm(path.dirname(dir)); }
  dir = film({ question: '兵少的曹操凭什么赢？', cast: [{ name: '曹操', famous: true }, { name: '袁绍', famous: true }],
    scenes: [{ type: 'hook', show: ['guandu'], lines: ['袁绍兵多，曹操兵少', '兵少的曹操，凭什么赢？'] }, { type: 'title' }, ...body,
      { type: 'compare', left: '曹操', right: '袁绍', answer: true, rows: [['谋士的话', '听', '不听']], lines: ['曹操听劝，袁绍不听'] }, { type: 'end', dur: 2 }] });
  try {
    const out = check(dir);
    assert.doesNotMatch(out, /讲清楚：/, out);
    assert.ok(existsSync(path.join(dir, 'out', '通读.md')), '写出通读稿');
    const read = readFileSync(path.join(dir, 'out', '通读.md'), 'utf8');
    assert.match(read, /问题：兵少的曹操凭什么赢？/);
    assert.match(read, /这个人是谁？为什么会这样？和上一句什么关系？/);
    assert.match(read, /1\. 兵少的曹操|2\. 兵少的曹操/);
  } finally { rm(path.dirname(dir)); }
});

test('讲清楚：点名的人第一次出场没交代身份、字幕里有文言词、一幕几句都只说发生了什么，check 提醒；改好就不提醒', { timeout: 120000 }, () => {
  const base = { question: '兵少的曹操凭什么赢？', cast: [{ name: '曹操', famous: true }, { name: '许攸', who: '袁绍的谋士' }] };
  const hook = { type: 'hook', show: ['guandu'], lines: ['兵少的曹操，凭什么赢？'] }, end = { type: 'end', dur: 2 };
  const answer = { type: 'compare', left: '曹操', right: '袁绍', answer: true, rows: [['谋士的话', '听', '不听']], lines: ['曹操听劝，袁绍不听'] };
  let dir = film({ ...base, scenes: [hook, { type: 'title' },
    map(['十月，袁军粮草屯在乌巢', '许攸投奔曹操', '曹操亲率五千人夜袭乌巢']),             // 三句都只说发生了什么；许攸没交代身份
    map(['曹操跣足出迎，遂定计', '因为乌巢守备不严']), map(['曹军烧了乌巢，袁军于是崩溃']), map(['因为粮没了，袁军散了']), answer, end] });
  try {
    const out = check(dir);
    assert.match(out, /人物交代：「许攸」第一次出现在第 3 幕「许攸投奔曹操」，前后句都没交代他是谁（袁绍的谋士）/);
    assert.match(out, /白话：第 4 幕「曹操跣足出迎，遂定计」（[遂跣、]+）/);
    assert.match(out, /因果：第 3 幕（「十月，袁军粮草屯在乌巢」…）/);
  } finally { rm(path.dirname(dir)); }
  dir = film({ ...base, scenes: [hook, { type: 'title' },
    map(['十月，袁军粮草屯在乌巢', '谋士许攸家人被抓，一怒投奔曹操', '曹操于是亲率五千人夜袭乌巢']),
    map(['曹操光着脚出来迎接，“吾事济矣”', '因为乌巢守备不严']), map(['曹军烧了乌巢，袁军于是崩溃']), map(['因为粮没了，袁军散了']), answer, end] });
  try {
    const out = check(dir);
    assert.doesNotMatch(out, /人物交代|白话：|因果：/, out);   // 引号里的原话不算文言字幕
  } finally { rm(path.dirname(dir)); }
});
