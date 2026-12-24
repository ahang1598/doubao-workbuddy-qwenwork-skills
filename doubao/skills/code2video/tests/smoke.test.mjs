// 冒烟测试：新建片子（模板、示例）→ build（没有配音的路径）→ check → 出一张静帧。离线，约半分钟。
// node --test tests/*.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, existsSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const C = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const env = { ...process.env, C2V_TTS: 'none' };
const node = (...args) => spawnSync(process.execPath, args, { encoding: 'utf8', env, timeout: 120000 });

test('旧写法模板新建（--legacy）→ build → check → stills', () => {
  const root = mkdtempSync(path.join(tmpdir(), 'c2v-')), F = path.join(root, 'demo');
  try {
    let r = node(path.join(C, 'tools/new.mjs'), F, '--title', '测试', '--form', 'demo', '--query', '测一下', '--legacy');
    assert.equal(r.status, 0, r.stderr);
    for (const f of ['build.mjs', 'scene.js', 'facts.md']) assert.ok(existsSync(path.join(F, f)), f);
    r = node(path.join(C, 'tools/make.mjs'), F, 'build'); assert.equal(r.status, 0, r.stderr);
    assert.ok(existsSync(path.join(F, 'film.html')) && existsSync(path.join(F, 'out/audio.wav')));
    r = node(path.join(C, 'tools/make.mjs'), F, 'check'); assert.equal(r.status, 0, r.stderr);
    assert.match(readFileSync(path.join(F, 'out/check.md'), 'utf8'), /片长/);
    r = node(path.join(C, 'tools/make.mjs'), F, 'stills', '1.0'); assert.equal(r.status, 0, r.stderr);
    assert.ok(existsSync(path.join(F, 'out/stills/t_0001.00.png')));
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test('示例新建（故事片）→ build → stills', () => {
  const root = mkdtempSync(path.join(tmpdir(), 'c2v-')), F = path.join(root, 'bear');
  try {
    let r = node(path.join(C, 'tools/new.mjs'), F, '--example', 'story-bear'); assert.equal(r.status, 0, r.stderr);
    assert.doesNotMatch(readFileSync(path.join(F, 'build.mjs'), 'utf8'), /'\.\.\/\.\.\/engine\//, '引擎路径要改成绝对路径');
    r = node(path.join(C, 'tools/make.mjs'), F, 'build'); assert.equal(r.status, 0, r.stderr);
    r = node(path.join(C, 'tools/make.mjs'), F, 'stills', '5.0'); assert.equal(r.status, 0, r.stderr);
    assert.ok(existsSync(path.join(F, 'out/stills/t_0005.00.png')));
  } finally { rmSync(root, { recursive: true, force: true }); }
});

test('积木和预设都在', () => {
  for (const f of ['kits/cards.js', 'kits/hands2d.js', 'kits/fold3d.js', 'kits/character2d.js', 'kits/human3d/rig.js', 'kits/human3d/poses.js', 'kits/fluid/sim.js', 'vendor/three/three.module.js', 'presets/map/PRESET.md', 'presets/stem/PRESET.md'])
    assert.ok(existsSync(path.join(C, f)), f);
});
