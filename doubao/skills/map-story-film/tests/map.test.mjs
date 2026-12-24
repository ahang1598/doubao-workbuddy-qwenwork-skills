// 反例：地图合规和坐标来源。
// 露出南海的范围直接拒绝（退出码 2、不写 mapdata.js）；坐标取自 CHGIS 时剧本检查报错；用了 OpenStreetMap 的坐标，数据来源里自动记上它（写进交付说明）。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, plainFilm, writeJSON, rm, tmp } from './helpers.mjs';

const P = (id, name, lon, lat, src) => ({ id, name, lon, lat, src, conf: 'checked', checked: true });

test('地名在南海一侧（北纬 23.6 度以南、东经 104.5 度以东）：拒绝出地图', { timeout: 60000 }, () => {
  const dir = plainFilm();
  try {
    writeJSON(path.join(dir, 'places.json'), { places: [P('changan', '长安', 108.94, 34.34, 'Wikidata Q6501000'), P('danzhou', '儋州', 109.58, 19.52, 'Wikidata Q1209669')] });
    const r = run([T('make.mjs'), dir, 'map']);
    assert.equal(r.code, 2, r.out);
    assert.match(r.out, /南海/);
    assert.ok(!existsSync(path.join(dir, 'mapdata.js')), '拒绝时不能写 mapdata.js');
  } finally { rm(dir); }
});

test('坐标取自 CHGIS：剧本检查报错', { timeout: 60000 }, () => {
  const dir = plainFilm();
  try {
    writeJSON(path.join(dir, 'places.json'), { places: [P('guazhou', '瓜州', 96.03, 40.52, 'CHGIS hvd_110770 瓜州（622 ~ 709）')] });
    const r = run([T('make.mjs'), dir, 'check']);
    assert.equal(r.code, 1, r.out);
    assert.match(r.out, /CHGIS 只能用来核对/);
    writeJSON(path.join(dir, 'places.json'), { places: [P('guazhou', '瓜州', 96.2027, 40.2467, 'Wikidata Q17029168 锁阳城遗址；与 CHGIS 一致')] });
    assert.equal(run([T('make.mjs'), dir, 'check']).code, 0, '写“与 CHGIS 一致”的维基数据坐标可以用');
  } finally { rm(dir); }
});

test('用了 OpenStreetMap 的坐标：数据来源里记上它（写进交付说明）', { timeout: 60000 }, () => {
  const dir = tmp('msf-osm-');
  try {
    writeJSON(path.join(dir, 'p.json'), { places: [P('a', '五丈原', 107.63, 34.26, 'OpenStreetMap: 五丈原村'), P('b', '汉中', 107.02, 33.07, 'Wikidata Q75212')] });
    let r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'p.json'), '--out', path.join(dir, 'mapdata.js')]);
    assert.equal(r.code, 0, r.out);
    assert.match(readFileSync(path.join(dir, 'mapdata.js'), 'utf8'), /"credits":\[[^\]]*"OpenStreetMap"/);
    writeJSON(path.join(dir, 'p.json'), { places: [P('b', '汉中', 107.02, 33.07, 'Wikidata Q75212')] });
    r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'p.json'), '--out', path.join(dir, 'mapdata.js')]);
    assert.doesNotMatch(readFileSync(path.join(dir, 'mapdata.js'), 'utf8'), /"OpenStreetMap"/);
  } finally { rm(dir); }
});

test('拒收名字像行政区划、边界的数据', { timeout: 60000 }, () => {
  const dir = tmp('msf-ban-');
  try {
    writeJSON(path.join(dir, 'p.json'), { places: [P('b', '汉中', 107.02, 33.07, 'Wikidata Q75212')] });
    writeJSON(path.join(dir, 'admin_boundaries.json'), { lines: [] });
    const r = run([T('map/pack_map.mjs'), '--places', path.join(dir, 'p.json'), '--out', path.join(dir, 'mapdata.js'), '--rivers', path.join(dir, 'admin_boundaries.json')]);
    assert.notEqual(r.code, 0);
    assert.match(r.out, /行政区划或边界/);
  } finally { rm(dir); }
});
