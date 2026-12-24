// 自动修“重点地名被挡”：形势图里街亭被停在旁边的军队标记挡住，fix 自己试标签方位，改完能出图；改动前的剧本留了备份。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, writeJSON, readJSON, rm, tmp } from './helpers.mjs';

test('fix：自动给被挡的重点地名换标签方位，之后形势图能过质检', { timeout: 300000 }, () => {
  const dir = path.join(tmp('msf-fix-'), 'jt');
  let r = run([T('new.mjs'), dir, '--title', '街亭之战形势图', '--kind', 'battle', '--format', 'poster']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('qishan', '祁山', 105.394, 34.231), P('jieting', '街亭', 105.981, 34.999), P('chencang', '陈仓', 107.387, 34.306)] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
  const s = readJSON(path.join(dir, 'story.json'));
  Object.assign(s, { subtitle: '建兴六年春', sides: { shu: { name: '蜀军', color: 'red' }, wei: { name: '魏军', color: 'blue' } }, refs: ['《三国志·蜀书·诸葛亮传》'],
    scenes: [{ type: 'map', year: { year: 228, era: '建兴六年' }, key: ['jieting'], minKm: 260, units: [{ ch: '亮', side: 'shu', at: 'qishan' }],
      moves: [{ ch: '谡', side: 'shu', path: ['qishan', 'jieting'] }, { ch: '郃', side: 'wei', path: ['chencang', 'jieting'] }],
      notes: [{ at: 'jieting', text: '马谡依山扎营', kind: 'battle' }] }] });
  writeJSON(path.join(dir, 'story.json'), s);
  writeFileSync(path.join(dir, 'facts.md'), '# 账本\n| 片中说法 | 原文 | 出处 | 备注 |\n|---|---|---|---|\n| 228 年 | 建興六年 | 《三國志·諸葛亮傳》 | |\n');
  try {
    r = run([T('make.mjs'), dir, 'poster']);
    assert.notEqual(r.code, 0, '先确认改之前是过不了的');
    r = run([T('make.mjs'), dir, 'fix']);
    assert.equal(r.code, 0, r.out.slice(-1500));
    assert.match(r.out, /「街亭」（第 1 幕）标签改到 (top|bottom|left|right)/);
    assert.ok(readJSON(path.join(dir, 'story.json')).scenes[0].labels?.jieting, '剧本里那一幕加上了 labels');
    assert.ok(existsSync(path.join(dir, 'out', 'story.before-fix.json')));
    r = run([T('make.mjs'), dir, 'poster']);
    assert.equal(r.code, 0, r.out.slice(-1200));
  } finally { rm(path.dirname(dir)); }
});

test('fix：小注压住人物标记，质检点名是哪条小注；fix 把它改成自动避让后形势图能过', { timeout: 300000 }, () => {
  const dir = path.join(tmp('msf-fix-note-'), 'qs');
  let r = run([T('new.mjs'), dir, '--title', '诸葛亮北伐形势图', '--kind', 'battle', '--format', 'poster']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('qishan', '祁山', 105.394, 34.231), P('jieting', '街亭', 105.981, 34.999), P('chencang', '陈仓', 107.387, 34.306)] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
  const s = readJSON(path.join(dir, 'story.json'));
  Object.assign(s, { subtitle: '建兴六年春', sides: { shu: { name: '蜀军', color: 'red' }, wei: { name: '魏军', color: 'blue' } }, refs: ['《三国志·蜀书·诸葛亮传》'],
    scenes: [{ type: 'map', year: { year: 228, era: '建兴六年' }, key: ['jieting'], minKm: 260, labels: { jieting: 'left' }, units: [{ ch: '亮', side: 'shu', at: 'qishan' }],
      moves: [{ ch: '谡', side: 'shu', path: ['qishan', 'jieting'] }, { ch: '郃', side: 'wei', path: ['chencang', 'jieting'] }],
      notes: [{ at: 'qishan', text: '诸葛亮出祁山', dx: 0, dy: 40 }] }] });   // 手写的位置正好压在“亮”上
  writeJSON(path.join(dir, 'story.json'), s);
  writeFileSync(path.join(dir, 'facts.md'), '# 账本\n| 片中说法 | 原文 | 出处 | 备注 |\n|---|---|---|---|\n| 228 年 | 建興六年 | 《三國志·諸葛亮傳》 | |\n');
  try {
    r = run([T('make.mjs'), dir, 'poster']);
    assert.notEqual(r.code, 0, '先确认改之前是过不了的');
    assert.match(readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8'), /人物标记「亮」停着，却被小注「诸葛亮出祁山」挡住/, '质检要点名是哪条小注');
    r = run([T('make.mjs'), dir, 'fix']);
    assert.equal(r.code, 0, r.out.slice(-1500));
    assert.match(r.out, /小注「诸葛亮出祁山」（第 1 幕）去掉了 dx、dy/);
    const note = readJSON(path.join(dir, 'story.json')).scenes[0].notes[0];
    assert.ok(note.dx === undefined && note.dy === undefined, '剧本里这条小注的 dx、dy 去掉了');
    r = run([T('make.mjs'), dir, 'poster']);
    assert.equal(r.code, 0, r.out.slice(-1200));
  } finally { rm(path.dirname(dir)); }
});
