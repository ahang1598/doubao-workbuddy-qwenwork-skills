// 地名表工具（离线：只用自带地名库）：--pick 可以写多次；--learn 记进用户数据目录，不改 skill 目录里的地名库。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { writeFileSync, readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { run, T, ROOT, ENV, plainFilm, readJSON, rm } from './helpers.mjs';

const sha = f => createHash('sha1').update(readFileSync(f)).digest('hex');

test('--pick 写多次都生效；--learn 不改 skill 目录', { timeout: 180000 }, () => {
  const dir = plainFilm(), gaz = path.join(ROOT, 'data/gazetteer.json'), before = sha(gaz);
  try {
    writeFileSync(path.join(dir, 'places.list.txt'), 'yiling | 夷陵 | 夷陵; 宜昌 | | 今湖北宜昌\nxiaoting | 猇亭 | 猇亭 | | 今宜昌猇亭区\n');
    let r = run([T('places.mjs'), dir]);
    assert.equal(r.code, 0, r.out);
    r = run([T('places.mjs'), dir, '--pick', 'yiling=1', '--pick', 'xiaoting=1']);
    assert.equal(r.code, 0, r.out);
    const ps = readJSON(path.join(dir, 'places.json')).places;
    for (const id of ['yiling', 'xiaoting']) assert.equal(ps.find(p => p.id === id)?.checked, true, `${id} 应该记成已核对`);

    r = run([T('places.mjs'), '--learn', dir]);
    assert.equal(r.code, 0, r.out);
    assert.equal(sha(gaz), before, 'skill 自带的地名库不能被改');
    const mine = path.join(ENV.MSF_DATA_DIR, 'gazetteer.json');
    assert.ok(existsSync(mine), '核对过的地名要记进用户数据目录');
    assert.ok(readJSON(mine).places.some(p => p.name === '夷陵'));
  } finally { rm(dir); }
});

// 查到的候选存在 places.cands.json：再跑（比如 --pick）不重新联网查；巴丘、云梦泽这类容易查错的在地名库里，带提醒进审核单
test('候选存下来，--pick 不重新联网；巴丘、云梦泽从地名库取、带提醒', { timeout: 180000 }, () => {
  const dir = plainFilm();
  try {
    writeFileSync(path.join(dir, 'places.list.txt'), 'baqiu | 巴丘 | 巴丘 | 208 | 今湖南岳阳\nyunmeng | 云梦泽 | 云梦泽 | | 今江汉平原湖沼一带 | feature\nwulin | 乌林 | 乌林 | 208 | 今湖北洪湖东北\n');
    let r = run([T('places.mjs'), dir]);
    assert.equal(r.code, 0, r.out);
    assert.ok(existsSync(path.join(dir, 'places.cands.json')), '候选要存下来');
    assert.match(r.out, /台湾、江西都有叫巴丘的地方/);
    assert.match(r.out, /云南、湖北云梦县都不是/);
    r = run([T('places.mjs'), dir, '--pick', 'baqiu=1']);
    assert.equal(r.code, 0, r.out);
    assert.match(r.out, /用上次查到的候选，不联网/);
    const ps = readJSON(path.join(dir, 'places.json')).places, b = ps.find(p => p.id === 'baqiu'), y = ps.find(p => p.id === 'yunmeng');
    assert.equal(b.checked, true);
    assert.ok(Math.abs(b.lat - 29.38) < 0.05 && Math.abs(b.lon - 113.09) < 0.05, `巴丘应在岳阳：${b.lat},${b.lon}`);
    assert.ok(Math.abs(y.lat - 30.12) < 0.05 && y.kind === 'feature', '云梦泽取江汉平原的示意位置、只写字');
  } finally { rm(dir); }
});
