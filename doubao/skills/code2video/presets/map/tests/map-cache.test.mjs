// 地图数据（离线）：缓存里只有一部分瓦片时，不加 --yes 只列清单、退出码 3、不下载；加 --cached 用满缓存里有的瓦片出地图（含海面和海岸线）。
// 瓦片是测试自己画的 Terrarium 高程图：西边是山，东边一条海。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { run, T, ENV, plainFilm, writeJSON, png, rm } from './helpers.mjs';

const terrarium = e => { const v = e + 32768; return [Math.floor(v / 256), Math.floor(v) % 256, Math.round((v % 1) * 256) % 256, 255]; };

test('只用缓存出地图：范围收在缓存里，海面、海岸线都有；缺瓦片时不加 --yes 不下载', { timeout: 180000 }, () => {
  const z = 7, tiles = path.join(ENV.MSF_CACHE_DIR, 'tiles');
  mkdirSync(tiles, { recursive: true });
  const lonOf = X => (X / (256 * 2 ** z)) * 360 - 180;
  for (let ty = 50; ty <= 53; ty++) for (let tx = 105; tx <= 108; tx++)   // 东经 115.3–123.75 度、北纬约 27–36.6 度；东经 122 度以东是海（东海）
    writeFileSync(path.join(tiles, `${z}_${tx}_${ty}.png`), png(256, 256, (x, y) => { const X = tx * 256 + x; return terrarium(lonOf(X) > 122 ? -60 : 900 + 300 * Math.sin((X + y) / 25)); }));
  const dir = plainFilm();
  try {
    const P = (id, name, lon, lat) => ({ id, name, lon, lat, src: `Wikidata 测试 ${name}`, conf: 'checked', checked: true });
    writeJSON(path.join(dir, 'places.json'), { places: [P('a', '寿春', 116.8, 32.6), P('b', '建业', 118.8, 32.05), P('c', '海门', 120.5, 31.9)] });
    let r = run([T('make.mjs'), dir, 'map']);
    assert.equal(r.code, 3, `缺瓦片时应该只列清单、退出码 3：\n${r.out}`);
    assert.match(r.out, /需要下载地形瓦片 \d+ 张/);
    assert.match(r.out, /不下载也能做：加 --cached/);
    assert.ok(!existsSync(path.join(dir, 'mapdata.js')));

    r = run([T('make.mjs'), dir, 'map', '--cached']);
    assert.equal(r.code, 0, r.out);
    const m = JSON.parse(readFileSync(path.join(dir, 'mapdata.js'), 'utf8').replace(/^[\s\S]*?window\.MAPDATA\s*=\s*/, '').replace(/;\s*$/, ''));
    assert.equal(m.terrain.z, z);
    assert.ok(m.terrain.x0 >= 105 && m.terrain.x1 <= 108 && m.terrain.y0 >= 50 && m.terrain.y1 <= 53, `范围要收在缓存里：${JSON.stringify(m.terrain.bbox)}`);
    assert.ok(m.coast.length && m.coast[0].parts.length > 0, '东边那条海要描出海岸线');
    assert.ok(m.credits.includes('Terrain Tiles'));
  } finally { rm(dir); }
});
