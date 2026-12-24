// 有详有略（10-22 用户：“对剧本提出了要求：有详有略，对高潮部分要重点阐述”）：高潮那几幕写 climax，
// check 提醒没标高潮、高潮太短、镜头不比别的幕近；focus 里能写 minKm 一句句推近；没写 accent 时重拍落在高潮第一幕
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, writeJSON } from './helpers.mjs';

function film(scenes) {
  const dir = path.join(tmp('msf-climax-'), 'f');
  let r = run([T('new.mjs'), dir, '--title', '测试高潮', '--kind', 'battle', '--theme', 'ink']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
  writeJSON(path.join(dir, 'places.json'), { places: [P('chibi', '赤壁', 113.62, 29.885), P('wulin', '乌林', 113.596, 29.917), P('jiangling', '江陵', 112.21, 30.35),
    P('xiakou', '夏口', 114.2975, 30.595), P('chaisang', '柴桑', 115.954, 29.661)] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
  assert.equal(r.code, 0, r.out);
  writeJSON(path.join(dir, 'story.json'), { title: '测试高潮', kind: 'battle', theme: 'ink', refs: ['《测试书》'],
    sides: { cao: { name: '曹操', color: 'blue' }, sun: { name: '孙权', color: 'red' } },
    scenes: [{ type: 'hook', show: ['chibi', 'wulin'], lines: ['号称水军八十万'] }, { type: 'title' }, ...scenes, { type: 'end', dur: 2 }] });
  return dir;
}
const wide = (lines, extra = {}) => ({ type: 'map', frame: ['jiangling', 'xiakou', 'chaisang'], units: [{ name: '曹操', side: 'cao', at: 'jiangling' }], lines, ...extra });
const compiled = dir => { const d = readFileSync(path.join(dir, 'story.data.js'), 'utf8'); return JSON.parse(d.slice(d.indexOf('{'), d.lastIndexOf('}') + 1)); };

test('有详有略：没标高潮、高潮太短又不比别的幕近，check 都会提醒', { timeout: 120000 }, () => {
  const four = [wide(['曹操南下']), wide(['刘备南逃']), wide(['孙刘结盟']), wide(['两军对峙'])];
  let dir = film([...four, wide(['黄盖放火'])]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /有详有略：没有标出高潮/);
  } finally { rm(path.dirname(dir)); }
  dir = film([...four, wide(['黄盖放火'], { climax: true })]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /有详有略：高潮（第 7 幕）只有 \d+ 秒，占正文 \d+%/);
    assert.match(r.out, /有详有略：高潮那几幕的镜头没比别的幕近/);
    const st = compiled(dir);
    assert.equal(st.scenes[6].accent, true, '没写 accent：重拍落在高潮第一幕');
  } finally { rm(path.dirname(dir)); }
});

test('有详有略：高潮拆开讲、focus 带 minKm 往近里推，就不再提醒', { timeout: 120000 }, () => {
  const dir = film([wide(['曹操南下，荆州投降', '刘备南逃夏口']), wide(['孙刘结盟', '两军对峙']),
    { type: 'map', climax: true, frame: ['chibi', 'wulin'], minKm: 30, units: [{ name: '曹操', side: 'cao', at: 'wulin' }],
      lines: ['黄盖说：曹军战船首尾相接', '可以一把火烧掉', '他挑了几十艘战船，装满柴草'] },
    { type: 'map', climax: true, frame: ['chibi', 'wulin'], minKm: 20, focus: [{ line: 3, minKm: 8 }], units: [{ name: '曹操', side: 'cao', at: 'wulin' }],
      moves: [{ name: '黄盖', side: 'sun', path: ['chibi', 'wulin'], lines: [1, 3], stay: false }], marks: [{ type: 'fire', at: 'wulin', line: 3 }],
      lines: ['那天东南风急，船到江心扬起帆', '曹军都出营观看', '离北岸二里多，同时点火', '大火一直烧到岸上的营寨'] },
    wide(['曹操北归'])]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.doesNotMatch(r.out, /有详有略/, r.out);
    const s = compiled(dir).scenes[5];
    assert.deepEqual([s.climax, s.map.steps.length, s.map.steps[0].minKm, s.map.steps[0].frame], [true, 1, 8, ['chibi', 'wulin']], 'focus 不写 frame 就推这一幕的取景');
  } finally { rm(path.dirname(dir)); }
});
