// 关键地形推近、第一视角、隔江相对（10-22 用户：“叙述在一些地方可以配合第一视角；地图在必要时候应该拉近，对应的重点区域应该放大，
// 以展示和战争或者传记密切相关的地形”，“不是 case by case 改，是规则层面改”）：
// check 提醒讲到地形却没推近、高潮里没有第一视角；plan.mjs 给第一视角的图出“镜头就是当事人的眼睛”的提示词；
// 两处有人的地方隔着同一条河时引擎自动认出来（推近时江面按比例加宽、两地各在一岸），岸上的火攻围着地名烧
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { run, T, tmp, rm, writeJSON } from './helpers.mjs';

function film(scenes, extraPlaces = []) {
  const dir = path.join(tmp('msf-terrain-'), 'f');
  let r = run([T('new.mjs'), dir, '--title', '测试地形', '--kind', 'battle', '--theme', 'ink']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat, kind) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true, ...(kind ? { kind } : {}) });
  writeJSON(path.join(dir, 'places.json'), { places: [P('chibi', '赤壁', 113.62, 29.885), P('wulin', '乌林', 113.596, 29.917), P('jiangling', '江陵', 112.21, 30.35),
    P('xiakou', '夏口', 114.2975, 30.595), P('chaisang', '柴桑', 115.954, 29.661), P('caoying', '曹营', 113.578, 29.928, '营'), ...extraPlaces] });
  // 一条从赤壁（南岸）和乌林（北岸）之间穿过的“长江”（测试用的简化地图本来没有河）
  writeJSON(path.join(dir, 'rivers.json'), { rivers: [{ name: 'Yangtze', name_zh: '长江', parts: [[[112.2, 29.3], [113.4, 29.8], [113.85, 30.0], [114.3, 30.6], [115.9, 29.75]]] }] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js'), '--rivers', path.join(dir, 'rivers.json')]);
  assert.equal(r.code, 0, r.out);
  writeJSON(path.join(dir, 'story.json'), { title: '测试地形', kind: 'battle', theme: 'ink', refs: ['《测试书》'],
    sides: { cao: { name: '曹操', color: 'blue' }, sun: { name: '孙权', color: 'red' } },
    scenes: [{ type: 'hook', show: ['chibi', 'wulin'], lines: ['号称水军八十万'] }, { type: 'title' }, ...scenes, { type: 'end', dur: 2 }] });
  return dir;
}
const wide = (lines, extra = {}) => ({ type: 'map', frame: ['jiangling', 'xiakou', 'chaisang'], units: [{ name: '曹操', side: 'cao', at: 'jiangling' }], lines, ...extra });

test('关键地形、第一视角：讲到江面却是全景、高潮里没有第一视角，check 提醒；第一视角的图按当事人的眼睛出提示词', { timeout: 120000 }, () => {
  let dir = film([wide(['曹操南下']), wide(['长江江面宽阔，北军不习水战']), wide(['孙刘结盟']),
    { type: 'map', climax: true, frame: ['chibi', 'wulin'], minKm: 20, units: [{ name: '曹操', side: 'cao', at: 'wulin' }], lines: ['黄盖放火', '火烧连船', '曹军大败'] }]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /关键地形：第 4 幕（“江面”）讲到起作用的地形，镜头还是全景/);
    assert.match(r.out, /第一视角：高潮里还没有第一视角的画面/);
  } finally { rm(path.dirname(dir)); }
  dir = film([wide(['曹操南下']), wide(['孙刘结盟']), wide(['两军对峙']),
    { type: 'map', climax: true, frame: ['chibi', 'wulin'], minKm: 20, units: [{ name: '曹操', side: 'cao', at: 'wulin' }], lines: ['黄盖放火', '火烧连船'],
      card: { type: 'scene', image: 'bow', pic: '从黄盖的船头望向北岸，曹军战船首尾相接连成一片，东南风鼓满船帆，黄昏', line: 1 } }]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    assert.doesNotMatch(r.out, /第一视角：/, 'pic 写成“从……望向……”就算第一视角');
    const p = run([T('image/plan.mjs'), dir, '--json']);
    assert.equal(p.code, 0, p.out);
    const shot = JSON.parse(readFileSync(path.join(dir, 'images.json'), 'utf8')).shots.find(x => x.id === 'bow');
    assert.match(shot.prompt, /第一视角：镜头就是当事人的眼睛/);
    assert.equal(shot.refs, undefined, '第一视角看不到当事人的脸，不拿定妆像当参考');
  } finally { rm(path.dirname(dir)); }
});

test('隔江相对：两处有人的地方隔着同一条河，引擎自动认出来；推近时质检照常过，岸上的营寨着火围着地名烧', { timeout: 240000 }, async () => {
  const dir = film([wide(['曹操南下', '孙刘结盟']),
    { type: 'map', frame: ['chibi', 'wulin'], minKm: 14, units: [{ name: '曹操', side: 'cao', at: 'wulin' }, { name: '周瑜', side: 'sun', at: 'chibi' }],
      moves: [{ name: '黄盖', side: 'sun', path: ['chibi', 'wulin'], line: 2, stay: false }],
      marks: [{ type: 'ships', at: 'wulin', side: 'cao', chained: true, n: 6 }, { type: 'camp', at: 'caoying', side: 'cao' },
        { type: 'fire', at: 'wulin', line: 2 }, { type: 'fire', at: 'caoying', line: 3 }],
      lines: ['东南风急', '黄盖的船冲进连船', '大火烧到岸上营寨'] }]);
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa']);
    const qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /### 文字重叠（0）/, qa.slice(0, 1500));
    const { launch } = await import(pathToFileURL(T('cdp.mjs')).href);
    const b = await launch({ tmpRoot: path.dirname(dir) });
    try {
      const page = await b.open(pathToFileURL(path.join(dir, 'film.html')).href);
      await page.run('window.__ready');
      const st = await page.run('__straits()');
      assert.deepEqual(st.map(x => [x.a, x.b].sort()), [['chibi', 'wulin']], JSON.stringify(st));
      assert.ok(st[0].km > 3 && st[0].km < 6, JSON.stringify(st));
      assert.deepEqual(page.errors, [], r.out);
    } finally { await b.close(); }
  } finally { rm(path.dirname(dir)); }
});

test('隔江相对：连着几幕都是这两处，换幕时江面不先窄后宽（交叉淡化那一下拉宽程度不掉）', { timeout: 120000 }, async () => {
  const across = lines => ({ type: 'map', frame: ['chibi', 'wulin'], minKm: 14, units: [{ name: '曹操', side: 'cao', at: 'wulin' }, { name: '周瑜', side: 'sun', at: 'chibi' }], lines });
  const dir = film([wide(['曹操南下']), across(['两军隔江对峙']), across(['黄盖献计']), across(['东南风起'])]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 0, r.out);
    const { launch } = await import(pathToFileURL(T('cdp.mjs')).href);
    const b = await launch({ tmpRoot: path.dirname(dir) });
    try {
      const page = await b.open(pathToFileURL(path.join(dir, 'film.html')).href);
      await page.run('window.__ready');
      const sc = await page.run('STORY.scenes.map(s => [s.t0, s.t1])');
      const [st] = await page.run('__straits()');
      assert.deepEqual(st.scenes, [4, 5, 6], JSON.stringify(st));
      for (const k of [4, 5]) { // 第 4→5、5→6 幕交接那一刻
        const [x] = await page.run(`__straits(${sc[k - 1][1]})`);
        assert.ok(x.A > 0.99, `第 ${k}→${k + 1} 幕交接时江面拉宽程度掉到 ${x.A}`);
      }
      const [pre] = await page.run(`__straits(${sc[2][1] - 0.4})`), [post] = await page.run(`__straits(${sc[5][1] + 0.4})`);
      assert.ok(pre.A < 0.01 && post.A < 0.01, '这几幕之外不拉宽');
      assert.deepEqual(page.errors, []);
    } finally { await b.close(); }
  } finally { rm(path.dirname(dir)); }
});
