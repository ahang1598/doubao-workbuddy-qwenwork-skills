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
