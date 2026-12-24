// 出片把关是 fail-closed 的：
// 质检不过（自定义画面把字写到安全区外）→ 不出片、退出码 1；--force → 只出“未准出草稿”（文件名、画面都标出来）、退出码 4；
// 跳过质检直接 frames encode → 不出终稿；改好以后重新出片 → 终稿，旧草稿删掉，交付说明写好；剧本没改时再出片不重跑质检。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, existsSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, mathFilm, rm } from './helpers.mjs';

const badText = `window.CUSTOM = { edge(t, s, A) { txt('这行字出了安全区', 4, 30, { size: 40, color: COL.ink, a: A, role: 'label' }); } };\n`;
const mp4s = d => (existsSync(path.join(d, 'out')) ? readdirSync(path.join(d, 'out')).filter(f => f.endsWith('.mp4')) : []);

test('质检不过就不出片；--force 出未准出草稿；跳过质检也出不了终稿；交付说明', { timeout: 600000 }, () => {
  const dir = mathFilm([{ type: 'custom', custom: 'edge', dur: 2 }, { type: 'formula', lines: ['一年 365 天，算一算'], steps: [{ tex: 'P\\approx\\val{p|%1}', line: 1 }] }],
    { custom: badText, assume: ['一年按 365 天'] });
  try {
    let r = run([T('make.mjs'), dir]);
    assert.equal(r.code, 1, `质检不过应该退出码 1：\n${r.out.slice(-800)}`);
    assert.match(r.out, /质检有问题，没有出片/);
    assert.deepEqual(mp4s(dir), [], '质检不过不该有成片');

    r = run([T('make.mjs'), dir, 'frames', 'encode']);   // 绕开质检
    assert.notEqual(r.code, 0, `没有通过全片质检，不该出终稿：\n${r.out.slice(-800)}`);
    assert.match(r.out, /还没有通过全片质检/);
    assert.deepEqual(mp4s(dir), []);

    r = run([T('make.mjs'), dir, '--force']);
    assert.equal(r.code, 4, `--force 出草稿应该退出码 4：\n${r.out.slice(-800)}`);
    assert.deepEqual(mp4s(dir), ['测试片（未准出草稿）.mp4']);
    assert.match(readFileSync(path.join(dir, 'out', '交付说明.md'), 'utf8'), /这是未准出草稿/);
    assert.match(readFileSync(path.join(dir, 'out', '交付说明.md'), 'utf8'), /“说法核对”没有登记/, '账本没登记定性说法时，交付说明要提醒补上');
    assert.match(readFileSync(path.join(dir, 'film.html'), 'utf8'), /"draft":true/, '草稿版的画面要带“未准出草稿”标记');

    // 改好之后重新出片：出终稿、写交付说明，旧草稿删掉（免得发错）
    writeFileSync(path.join(dir, 'custom.js'), `window.CUSTOM = { edge(t, s, A) { txt('这行字在安全区里', 960, 560, { size: 40, color: COL.ink, a: A, role: 'label', align: 'center' }); } };\n`);
    writeFileSync(path.join(dir, 'facts.md'), readFileSync(path.join(dir, 'facts.md'), 'utf8') + '\n## 说法核对\n\n| 片中说法 | 依据 | 核对结果 |\n|---|---|---|\n| 人数越多，撞上的可能越大 | 23 人 50.7%、50 人 97.0% | 对 |\n');
    r = run([T('make.mjs'), dir]);
    assert.equal(r.code, 0, r.out.slice(-1200));
    assert.deepEqual(mp4s(dir), ['测试片.mp4']);
    const note = readFileSync(path.join(dir, 'out', '交付说明.md'), 'utf8');
    for (const k of ['成片：out/测试片.mp4', '不要只写路径', '质检：0 个问题', '算出来的数 1 个', '前提假设：一年按 365 天', '公式推导：第 4 幕 1 步', '没有配音', '没有竖屏版和配音', '替用户定了什么', '请老师复核', '片中的定性说法', '人数越多，撞上的可能越大（依据：23 人 50.7%、50 人 97.0%）'])
      assert.ok(note.includes(k), `交付说明缺「${k}」：\n${note}`);
    assert.doesNotMatch(readFileSync(path.join(dir, 'film.html'), 'utf8'), /"draft":true/);

    // 剧本、引擎、图片都没改：再出一次片不重跑质检
    r = run([T('make.mjs'), dir]);
    assert.equal(r.code, 0, r.out.slice(-800));
    assert.match(r.out, /沿用那次的结果/);
  } finally { rm(dir); }
});
