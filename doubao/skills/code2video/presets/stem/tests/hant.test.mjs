// 繁体字：引《九章算术》、刘徽注这类古籍时最容易照抄繁体。质检报出来；hans.mjs 一次转好后清零；
// facts.md 照录原文不动；写了 "hant" 的那一项不动；简体里也用的字（乾隆、著作、狼藉）不算繁体。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, rm, mathFilm, readJSON, qaJSON } from './helpers.mjs';
import { toHans, hantChars } from '../tools/hans.mjs';

test('繁体转简体：只转纯繁体字', () => {
  assert.equal(toHans('割之彌細，所失彌少'), '割之弥细，所失弥少');
  assert.equal(toHans('《九章算術》'), '《九章算术》');
  assert.equal(toHans('乾隆年间的著作，杯盘狼藉'), '乾隆年间的著作，杯盘狼藉');
  assert.deepEqual(hantChars('祖沖之的圓周率'), ['沖', '圓']);
});

test('质检拦下画面上的繁体；hans.mjs 转好后清零，账本、"hant" 那一项不动', { timeout: 240000 }, () => {
  const dir = mathFilm([
    { type: 'quote', text: ['割之彌細', '所失彌少'], src: '刘徽注《九章算術》', lines: ['刘徽讲割圆术'] },
    { type: 'quote', text: ['圓'], src: '《说文解字》', hant: '讲字形：圆字原来的写法', lines: ['圆字原来这样写'] },
  ], { facts: '| 刘徽讲割圆术 | 割之彌細，所失彌少，割之又割，以至於不可割 | 刘徽注《九章算術·方田》 |\n' });
  try {
    let r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.notEqual(r.code, 0, r.out);
    assert.match(r.out, /剧本里 \d+ 处有繁体/, 'check 先提醒');
    assert.ok(qaJSON(dir).counts.hant >= 1, r.out);
    let qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /彌→弥/);
    assert.doesNotMatch(qa, /「圓」有繁体字/, '写了 "hant" 的那一项不报');

    r = run([T('hans.mjs'), dir]);
    assert.equal(r.code, 0, r.out);
    const s = readJSON(path.join(dir, 'story.json'));
    assert.deepEqual(s.scenes.find(x => x.src === '刘徽注《九章算术》')?.text, ['割之弥细', '所失弥少']);
    assert.deepEqual(s.scenes.find(x => x.hant)?.text, ['圓'], '"hant" 那一项原样保留');
    assert.match(readFileSync(path.join(dir, 'facts.md'), 'utf8'), /割之彌細/, '账本照录原文，不动');

    r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.doesNotMatch(r.out, /剧本里 \d+ 处有繁体/);
    assert.equal(qaJSON(dir).counts.hant, 0, readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8'));
  } finally { rm(dir); }
});
