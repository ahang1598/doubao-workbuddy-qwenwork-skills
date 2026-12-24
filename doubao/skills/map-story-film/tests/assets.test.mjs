// 反例：图片只认片子目录里的本地文件。剧本检查要拦下网址、绝对路径、..、指到目录外的链接、内容不是图片的文件、超过 30 MB 的文件；
// 自定义脚本绕过剧本直接 loadImage 网址，引擎也要拒绝，本机的服务一次请求都收不到。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import { writeFileSync, symlinkSync, openSync, ftruncateSync, closeSync, existsSync } from 'node:fs';
import path from 'node:path';
import { run, T, plainFilm, writeJSON, png, rm, tmp } from './helpers.mjs';

const imageScene = { type: 'image', image: 'x', lines: ['这一幕是一张图'] };
function withAsset(file, prepare) {
  const dir = plainFilm([imageScene]);
  prepare?.(dir);
  writeJSON(path.join(dir, 'assets.json'), { assets: [{ id: 'x', file, kind: 'image', ai: false, evidence: true, source: '测试', license: '公有领域' }] });
  return dir;
}

test('剧本检查拦下不安全的图片路径，本机服务收不到请求', { timeout: 120000 }, async () => {
  const hits = [];
  const srv = http.createServer((q, r) => { hits.push(q.url); r.end(); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const P = srv.address().port, outside = tmp('msf-outside-');
  writeFileSync(path.join(outside, 'secret.png'), png(4, 4));
  const cases = [
    [`http://127.0.0.1:${P}/a.png`, /网址/], [`https://example.com/a.png`, /网址/], ['file:///etc/hosts', /网址/], [`//127.0.0.1:${P}/a.png`, /网址/],
    ['/etc/hosts', /绝对路径/], [path.join(outside, 'secret.png'), /绝对路径/], ['../secret.png', /\.\./], ['assets/img/../../secret.png', /\.\./],
    ['assets/img/a.png?x=1', /\? #/], ['assets/img/a.gif', /不是 png/],
    ['assets/img/link.png', /目录外面/, d => symlinkSync(path.join(outside, 'secret.png'), path.join(d, 'assets/img/link.png'))],
    ['assets/img/fake.png', /内容不是/, d => writeFileSync(path.join(d, 'assets/img/fake.png'), '<html><script>fetch("http://127.0.0.1")</script>')],
    ['assets/img/huge.png', /超过 30 MB/, d => { writeFileSync(path.join(d, 'assets/img/huge.png'), png(4, 4)); const fd = openSync(path.join(d, 'assets/img/huge.png'), 'r+'); ftruncateSync(fd, 31 * 2 ** 20); closeSync(fd); }],
    ['assets/img/missing.png', /不存在/],
  ];
  try {
    for (const [file, why, prep] of cases) {
      const dir = withAsset(file, prep);
      const r = run([T('make.mjs'), dir, 'check']);
      assert.notEqual(r.code, 0, `${file} 应该被 check 拦下：\n${r.out}`);
      assert.match(r.out, why, `${file} 的报错不对：\n${r.out}`);
      assert.ok(!existsSync(path.join(dir, 'film.html')), `${file}：检查没过就不该生成 film.html`);
      rm(dir);
    }
    const ok = withAsset('assets/img/good.png', d => writeFileSync(path.join(d, 'assets/img/good.png'), png(64, 64)));
    const r = run([T('make.mjs'), ok, 'check']);
    assert.equal(r.code, 0, `正常的本地图片要能通过：\n${r.out}`);
    rm(ok);
    assert.deepEqual(hits, []);
  } finally { srv.close(); rm(outside); }
});

test('custom.js 直接 loadImage 网址：引擎拒绝、渲染失败，本机服务收不到请求', { timeout: 120000 }, async () => {
  const hits = [];
  const srv = http.createServer((q, r) => { hits.push(q.url); r.end(); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r));
  const P = srv.address().port;
  const dir = plainFilm([{ type: 'custom', custom: 'peek', dur: 2 }], {
    custom: `const IMX = loadImage('http://127.0.0.1:${P}/steal.png');\nwindow.CUSTOM = { peek(t, s, A) {} };\n` });
  try {
    const r = run([T('make.mjs'), dir, 'stills', '9']);
    assert.notEqual(r.code, 0, `应该渲染失败：\n${r.out}`);
    assert.match(r.out, /图片只能用片子目录里的本地文件/);
    assert.deepEqual(hits, []);
  } finally { srv.close(); rm(dir); }
});
