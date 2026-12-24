// 省时间的几样工具：出片前就查出“一闪”（不用渲染完再返工）；查史料在整个目录里一次找完；下载额度以内直接下、超了只列清单。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync, mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, ROOT, ENV, plainFilm, writeJSON, png, rm, tmp } from './helpers.mjs';

test('出全片前的质检查出地名一闪：不渲染、不出片；平滑淡入不算', { timeout: 300000 }, () => {
  const custom = `window.CUSTOM = { pop(t, s, A) {
    const hard = t > s.t0 + 1.0 ? 1 : 0, soft = Math.min(1, Math.max(0, (t - s.t0 - 0.5) / 0.6));
    txt('长安', 600, 500, { size: 40, color: COL.ink, a: A * hard, role: 'map', bg: '#E7DCC3' });
    txt('洛阳', 1200, 500, { size: 40, color: COL.ink, a: A * soft, role: 'map', bg: '#E7DCC3' });
    // 以前每 0.1 秒取一次、跳 0.8 以上才细查，下面两种会漏掉，出完片才报“地名硬切”
    txt('襄阳', 600, 700, { size: 40, color: COL.ink, a: A * (t < s.t0 + 1.5 ? 0.6 : 0), role: 'map', bg: '#E7DCC3' });   // 0.6 一帧之内没了
    txt('江陵', 1200, 700, { size: 40, color: COL.ink, a: A * (Math.round(t * 30) === Math.round((s.t0 + 1.25) * 30) ? 0 : 1), role: 'map', bg: '#E7DCC3' });   // 只消失一帧
  } };\n`;
  const dir = plainFilm([{ type: 'custom', custom: 'pop', dur: 3 }], { custom });
  try {
    const r = run([T('make.mjs'), dir]);
    assert.equal(r.code, 1, r.out.slice(-800));
    const qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /「长安」突然出现/);
    assert.doesNotMatch(qa, /「洛阳」突然/, '0.6 秒的淡入不算一闪');
    assert.match(qa, /「襄阳」突然消失/, '透明度 0.6 一帧之内没了也要查出来');
    assert.match(qa, /「江陵」突然消失/, '只消失一帧也要查出来');
    assert.ok(!existsSync(path.join(dir, '.frames')) || !readdirSync(path.join(dir, '.frames')).some(f => f.endsWith('.jpg')), '查出一闪就不该开始渲染');
    assert.ok(!readdirSync(path.join(dir, 'out')).some(f => f.endsWith('.mp4')));
  } finally { rm(dir); }
});

test('查史料：在整个目录里一次找完，只列找到的卷，最后说哪些没找到', () => {
  const r = run([T('research/wikisource.mjs'), 'find', path.join(ROOT, 'examples/xuanzang/sources'), '莫賀延', '李大亮', '这个词不存在', '--max', '1', '--ctx', '8']);
  assert.equal(r.code, 0, r.out);
  assert.match(r.out, /== 大唐大慈恩寺三藏法師傳_卷01/);
  assert.match(r.out, /〔莫賀延〕/);
  assert.match(r.out, /没找到：这个词不存在/);
  assert.doesNotMatch(r.out, /== 西遊記/, '没找到的卷不列');
});

test('下载额度：超了只列清单（退出码 3），在额度内直接下（离线时下载失败）', { timeout: 120000 }, () => {
  const dir = plainFilm();
  try {
    const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
    writeJSON(path.join(dir, 'places.json'), { places: [P('a', '襄阳', 112.1, 32.0), P('b', '江陵', 112.2, 30.3)] });
    let r = run([T('make.mjs'), dir, 'map', '--yes-under', '0.01']);
    assert.equal(r.code, 3, r.out);
    assert.match(r.out, /需要下载地形瓦片/);
    r = run([T('make.mjs'), dir, 'map', '--yes-under', '500']);
    assert.match(r.out, /在用户同意的 500 MB 以内，直接下载/);
    assert.notEqual(r.code, 0, '测试里不联网，下载会失败');
    assert.match(r.out, /不联网|MSF_NO_NET/);
  } finally { rm(dir); }
});
