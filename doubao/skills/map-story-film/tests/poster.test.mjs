// 形势图：只出一张图。质检过了出 PNG 和交付说明；重点地名被挡住时不出图（质检门对形势图一样是 fail-closed）。
// 离线：地图数据只打包地名（不下载地形）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, writeJSON, readJSON, rm, tmp } from './helpers.mjs';

function posterFilm(labels) {
  const dir = path.join(tmp('msf-poster-'), 'jt');
  let r = run([T('new.mjs'), dir, '--title', '街亭之战形势图', '--kind', 'battle', '--format', 'poster']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('qishan', '祁山', 105.394, 34.231), P('jieting', '街亭', 105.981, 34.999), P('chencang', '陈仓', 107.387, 34.306)] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
  assert.equal(r.code, 0, r.out);
  const s = readJSON(path.join(dir, 'story.json'));
  Object.assign(s, { subtitle: '建兴六年春，马谡失街亭', sides: { shu: { name: '蜀军', color: 'red' }, wei: { name: '魏军', color: 'blue' } }, refs: ['《三国志·蜀书·诸葛亮传》'], ...(labels ? { labels } : {}),
    scenes: [{ type: 'map', year: { year: 228, era: '建兴六年' }, key: ['jieting'], minKm: 260, units: [{ ch: '亮', side: 'shu', at: 'qishan' }],
      moves: [{ ch: '谡', side: 'shu', path: ['qishan', 'jieting'] }, { ch: '郃', side: 'wei', path: ['chencang', 'jieting'] }],
      notes: [{ at: 'jieting', text: '马谡依山扎营', kind: 'battle' }] }] });
  writeJSON(path.join(dir, 'story.json'), s);
  writeFileSync(path.join(dir, 'facts.md'), '# 账本\n| 片中说法 | 原文 | 出处 | 备注 |\n|---|---|---|---|\n| 228 年 | 建興六年 | 《三國志·諸葛亮傳》 | |\n');
  return dir;
}

test('形势图：重点地名被人物标记挡住就不出图；改了标签方位后出图', { timeout: 180000 }, () => {
  const bad = posterFilm(null), png = d => path.join(d, 'out', '街亭之战形势图.png');
  try {
    let r = run([T('make.mjs'), bad, 'poster']);
    assert.notEqual(r.code, 0, r.out);
    assert.match(readFileSync(path.join(bad, 'out', 'qa.md'), 'utf8'), /街亭」是这一幕讲的地方/);
    assert.ok(!existsSync(png(bad)), '质检不过不该出图');

    const s = readJSON(path.join(bad, 'story.json'));
    s.labels = { jieting: 'left' };
    writeJSON(path.join(bad, 'story.json'), s);
    r = run([T('make.mjs'), bad, 'poster']);
    assert.equal(r.code, 0, r.out);
    assert.ok(existsSync(png(bad)));
    assert.match(readFileSync(path.join(bad, 'out', '交付说明.md'), 'utf8'), /形势图：out\/街亭之战形势图\.png/);
  } finally { rm(path.dirname(bad)); }
});
