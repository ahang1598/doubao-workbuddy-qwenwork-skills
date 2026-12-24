// 战役的地理（10-22 按 B 站讲战役的地图片改）：将旗（moves、units 写 name）、地形区域（terrain）、战场标记（marks：战船摆到河上、火攻烧船）、
// 州名势力名（regions：只写字、不画边界）、两地之间的一段河（river.between + label）。编译出来的数据对、质检能整片跑完（页面不报错）；写错了会拦下。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import path from 'node:path';
import { run, T, tmp, rm, writeJSON } from './helpers.mjs';

function film(scenes) {
  const dir = path.join(tmp('msf-battle-'), 'f');
  let r = run([T('new.mjs'), dir, '--title', '测试战役', '--kind', 'battle', '--theme', 'ink']);
  assert.equal(r.code, 0, r.out);
  const P = (id, name, lon, lat, kind) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true, ...(kind ? { kind } : {}) });
  writeJSON(path.join(dir, 'places.json'), { places: [P('chibi', '赤壁', 113.62, 29.885), P('wulin', '乌林', 113.596, 29.917), P('jiangling', '江陵', 112.21, 30.35),
    P('xiakou', '夏口', 114.2975, 30.595), P('chaisang', '柴桑', 115.954, 29.661), P('yunmeng', '云梦泽', 113.0, 30.12, 'feature')] });
  r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'places.json'), '--out', path.join(dir, 'mapdata.js')]);
  assert.equal(r.code, 0, r.out);
  writeJSON(path.join(dir, 'story.json'), { title: '测试战役', kind: 'battle', theme: 'ink', refs: ['《测试书》'],
    sides: { cao: { name: '曹操', color: 'blue' }, sun: { name: '孙权', color: 'red' } },
    scenes: [{ type: 'hook', show: ['chibi', 'wulin'], lines: ['号称水军八十万'] }, { type: 'title' }, ...scenes, { type: 'end', dur: 2 }] });
  return dir;
}
const compiled = dir => { const d = readFileSync(path.join(dir, 'story.data.js'), 'utf8'); return JSON.parse(d.slice(d.indexOf('{'), d.lastIndexOf('}') + 1)); };

test('战役：将旗、地形区域、战场标记、州名、河段都编译对了，质检整片跑完', { timeout: 240000 }, () => {
  const dir = film([
    { type: 'map', frame: ['jiangling', 'xiakou', 'chaisang'], river: { between: ['chaisang', 'jiangling'], label: '长江', line: 1 },
      regions: [{ name: '荆州', at: 'jiangling', dy: -120 }, { name: '江东', at: 'chaisang', side: 'sun' }],
      moves: [{ name: '周瑜', name2: '程普', side: 'sun', path: ['chaisang', 'xiakou', 'chibi'], lines: [1, 2] }, { name: '曹操', side: 'cao', path: ['jiangling', 'wulin'], line: 2 },
        { name: '刘备', side: 'sun', path: ['xiakou', 'chibi'], line: 2 }],   // 两军先后到赤壁会合：后到的停在它来的那一侧，不从先到的旗上横穿
      lines: ['周瑜程普逆江西上', '曹操顺江东下'] },
    { type: 'map', frame: ['chibi', 'wulin'], minKm: 30, labels: { wulin: 'right', chibi: 'left' },
      terrain: [{ type: 'marsh', at: 'yunmeng', r: 40 }],
      units: [{ name: '曹操', side: 'cao', at: 'wulin' }, { name: '周瑜', side: 'sun', at: 'chibi' }],
      marks: [{ type: 'ships', at: 'wulin', side: 'cao', chained: true, n: 6, label: '曹军战船' }, { type: 'camp', at: 'chibi', side: 'sun' }, { type: 'fire', at: 'wulin', line: 2, label: '火烧连船' }],
      lines: ['曹军战船首尾相接', '黄盖放火，烧了连船'] }]);
  try {
    const r = run([T('make.mjs'), dir, 'check', 'qa']);
    const st = compiled(dir), [, , s1, s2] = st.scenes;
    // 将旗：写了 name 就画旗（ch 取名字第一个字给质检用），name2 是并排的副将旗
    assert.deepEqual(s1.map.moves.map(m => [m.banner, m.banner2 ?? null, m.ch]), [['周瑜', '程普', '周'], ['曹操', null, '曹'], ['刘备', null, '刘']]);
    assert.deepEqual(s2.map.units.map(u => u.banner), ['曹操', '周瑜']);
    // 河段：两地之间的一段河，名字写在这一段旁边
    assert.deepEqual([s1.map.river.between, s1.map.river.label], [['chaisang', 'jiangling'], '长江']);
    // 州名、势力名：只是字（不画边界）；写了 side 用那一方的颜色
    assert.deepEqual(s1.map.regions.map(g => [g.name, g.at, !!g.color]), [['荆州', 'jiangling', false], ['江东', 'chaisang', true]]);
    // 地形区域：at 是山、湖、泽这类地名时，默认写它的名字
    assert.deepEqual([s2.map.terrain[0].type, s2.map.terrain[0].label, s2.map.terrain[0].r], ['marsh', '云梦泽', 40]);
    // 战场标记：战船连环、火攻跟着第 2 句出来
    const [ships, camp, fire] = s2.map.marks;
    assert.deepEqual([ships.type, ships.chained, ships.n, ships.label, camp.type, fire.type, fire.label], ['ships', true, 6, '曹军战船', 'camp', 'fire', '火烧连船']);
    assert.ok(Math.abs(fire.t - (s2.lines[1].a + 0.2)) < 0.01, `火攻在第 2 句出来：${fire.t}`);
    // 质检整片跑完（页面画战船、火、旗、河段时不报错）
    assert.ok(existsSync(path.join(dir, 'out', 'qa.md')), r.out);
    const qa = readFileSync(path.join(dir, 'out', 'qa.md'), 'utf8');
    assert.match(qa, /### 安全区（0）/, qa.slice(0, 1500));
    assert.match(qa, /### 文字重叠（0）/, qa.slice(0, 1500));   // 会合的几面将旗不叠在一起
  } finally { rm(path.dirname(dir)); }
});

test('战役：将旗名字太长、地形半径不对、州名太长、河段名没写 between，都会拦下或提醒', { timeout: 120000 }, () => {
  const dir = film([{ type: 'map', frame: ['chibi', 'wulin'],
    moves: [{ name: '曹孟德丞相', side: 'cao', path: ['jiangling', 'wulin'], line: 1 }, { side: 'sun', path: ['chaisang', 'chibi'], line: 1 }],
    terrain: [{ type: 'marsh', at: 'yunmeng', r: 0 }, { type: 'swamp', at: 'yunmeng' }],
    regions: [{ name: '荆州南郡江陵', at: 'jiangling' }],
    marks: [{ type: 'boats', at: 'wulin' }],
    river: { name: 'Yangtze', label: '长江' },
    lines: ['测试一句'] }]);
  try {
    const r = run([T('make.mjs'), dir, 'check']);
    assert.notEqual(r.code, 0, r.out);
    for (const re of [/name 写主将的名字（1–4 字/, /ch 要写一个字（如“备”），或者写 name/, /r 是这片地形的半径/, /type 只能是 marsh（沼泽）/, /name 写州名或势力名（不超过 4 字/,
      /type 只能是 fire（火攻）/, /label 要和 between 一起写/]) assert.match(r.out, re);
  } finally { rm(path.dirname(dir)); }
});
