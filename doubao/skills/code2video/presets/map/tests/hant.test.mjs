// 繁体字：画面上出现繁体就不准出；hans.mjs 一次转好后能过。facts.md 照录原文不动；写了 "hant" 的那一项、文件路径不动；
// 简体里也用的字（乾隆、著作、狼藉）不算繁体。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, symlinkSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, plainFilm, readJSON, writeJSON, ROOT } from './helpers.mjs';
import { toHans, hantChars } from '../tools/hans.mjs';

test('繁体字：只转纯繁体字，乾隆、著作、狼藉不动；文件路径不改', () => {
  assert.equal(toHans('此天上謫仙人也《舊唐書》'), '此天上谪仙人也《旧唐书》');
  assert.equal(toHans('乾隆年间的著作，杯盘狼藉'), '乾隆年间的著作，杯盘狼藉');
  assert.deepEqual(hantChars('会猎於吴，後人所绘'), ['於', '後']);
  const dir = tmp('msf-hant-');
  try {
    writeJSON(path.join(dir, 'story.json'), { title: '觀瀑', image: 'assets/img/李白觀瀑圖.jpg' });
    const r = run([T('hans.mjs'), dir]);
    assert.equal(r.code, 0, r.out);
    assert.deepEqual(readJSON(path.join(dir, 'story.json')), { title: '观瀑', image: 'assets/img/李白觀瀑圖.jpg' });
  } finally { rm(dir); }
});

test('繁体字：质检拦下画面上的繁体；hans.mjs 转好后这一项清零，账本、"hant" 那一项不动', { timeout: 240000 }, () => {
  const dir = plainFilm([
    { type: 'quote', text: ['治水軍八十萬眾', '方與將軍會獵於吳'], src: '《江表傳》', lines: ['曹操写信给孙权'] },
    { type: 'quote', text: ['馬'], src: '《说文解字》', hant: '讲字形：马字原来的写法', lines: ['马字原来这样写'] },
  ], { facts: '| 曹操写信给孙权 | 今治水軍八十萬眾，方與將軍會獵於吳 | 《三國志·吳主傳》裴注引《江表傳》 | |\n' });
  try {
    const s = readJSON(path.join(dir, 'story.json'));
    s.refs = ['《三國志·吳書·吳主傳》'];
    writeJSON(path.join(dir, 'story.json'), s);
    let r = run([T('make.mjs'), dir, 'check', 'qa']);
    assert.notEqual(r.code, 0, r.out);
    assert.match(r.out, /剧本里 \d+ 处有繁体/, 'check 先提醒');
    let qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /### 繁体字（[1-9]/);
    assert.match(qa, /獵→猎/);
    assert.doesNotMatch(qa, /「馬」有繁体字/, '写了 "hant" 的那一项不报');

    r = run([T('hans.mjs'), dir]);
    assert.equal(r.code, 0, r.out);
    const s2 = readJSON(path.join(dir, 'story.json'));
    assert.deepEqual(s2.refs, ['《三国志·吴书·吴主传》']);
    assert.deepEqual(s2.scenes.find(x => x.src === '《江表传》')?.text, ['治水军八十万众', '方与将军会猎于吴']);
    assert.deepEqual(s2.scenes.find(x => x.hant)?.text, ['馬'], '"hant" 那一项原样保留');
    assert.match(readFileSync(path.join(dir, 'facts.md'), 'utf8'), /今治水軍八十萬眾/, '账本照录原文，不动');

    r = run([T('make.mjs'), dir, 'check', 'qa']);   // 这条最小片子里片名淡出时会和下一幕叠一下（别的检查），这里只看繁体字这一项
    assert.doesNotMatch(r.out, /剧本里 \d+ 处有繁体/);
    qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /### 繁体字（0）/);
  } finally { rm(dir); }
});

test('技能目录是软链接时（豆包工作的云电脑就是这样），hans.mjs、encode.mjs 从命令行跑照样有输出', () => {
  const dir = tmp('msf-link-'), link = path.join(dir, 'skill');
  try {
    symlinkSync(ROOT, link);
    const h = run([path.join(link, 'tools', 'hans.mjs'), '割之彌細']);
    assert.match(h.out, /割之弥细/, `软链接路径下 hans.mjs 没有输出：${JSON.stringify(h.out)}`);
    assert.equal(h.code, 0, h.out);
    const e = run([path.join(link, 'tools', 'encode.mjs')]);   // 不带参数只打印用法，用不到 ffmpeg
    assert.match(e.out, /用法/, `软链接路径下 encode.mjs 没有输出：${JSON.stringify(e.out)}`);
    assert.equal(e.code, 2, e.out);
  } finally { rm(dir); }
});
