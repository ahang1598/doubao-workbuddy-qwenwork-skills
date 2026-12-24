import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {createRequire} from 'node:module';
import vm from 'node:vm';
import {makeWindow} from './runtime-fixture.mjs';
import {buildProject, fingerprintProject, mimeType, renderHtml} from '../scripts/build.mjs';

// In an initialized project npm test resolves its own esbuild. Maintainers may
// point to an already-installed test project without installing in the skill.
const require = createRequire(process.env.CODE_VIDEO_TEST_PROJECT ? path.join(process.env.CODE_VIDEO_TEST_PROJECT, 'package.json') : import.meta.url);
const {build} = require('esbuild');
async function fixture(t, files) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'code-video-build-test-'));
  t.after(() => fs.rm(root, {recursive: true, force: true}));
  const contents = {
    'package.json': JSON.stringify({name: 'fixture', type: 'module'}),
    'video-config.json': JSON.stringify({width: 640, height: 360, fps: 24, frames: 48}),
    'scripts/browser-entry.js': 'import "../src/scene.js";', ...files,
  };
  for (const [file, content] of Object.entries(contents)) {
    await fs.mkdir(path.dirname(path.join(root, file)), {recursive: true});
    await fs.writeFile(path.join(root, file), content);
  }
  return root;
}

test('CSS imports emit linked CSS and local font assets entirely in memory', async (t) => {
  const root = await fixture(t, {
    'src/scene.js': 'import "./style.css"; globalThis.sceneLoaded = true;',
    'src/style.css': '@font-face {font-family: Test; src: url("./font.woff2")} canvas {background: red}',
    'src/font.woff2': Buffer.from([0, 1, 2, 3]),
  });
  const built = await buildProject(root, build, 'svg-canvas');
  assert.ok(built.files.has('/build/scene.js'));
  assert.ok(built.files.has('/build/scene.css'));
  assert.equal(built.files.get('/build/scene.css').mime, 'text/css; charset=utf-8');
  assert.match(Buffer.from(built.files.get('/build/scene.css').contents).toString(), /\/build\/assets\/font-/);
  assert.ok([...built.files.keys()].some((file) => file.endsWith('.woff2')));
  assert.match(renderHtml(built, {width: 640, height: 360}), /<link rel="stylesheet" href="\/build\/scene.css">/);
  await assert.rejects(fs.access(path.join(root, '.code-video-build')), {code: 'ENOENT'});
});

test('native modules, workers, stylesheets and WASM receive usable MIME types', () => {
  for (const extension of ['js', 'mjs']) assert.match(mimeType(`worker.${extension}`), /^application\/javascript/);
  assert.equal(mimeType('shader.wasm'), 'application/wasm');
  assert.match(mimeType('scene.css'), /^text\/css/);
});

test('a route label cannot substitute for an engine that contributes bundle code', async (t) => {
  const root = await fixture(t, {'src/scene.js': 'globalThis.sceneLoaded = true;'});
  await assert.rejects(buildProject(root, build, 'three'), /BACKEND_ENGINE_MISSING/);
  await assert.rejects(buildProject(root, build, 'p5'), /BACKEND_ENGINE_MISSING/);
});

test('bundle evidence records included package/version and rejects tree-shaken imports', async (t) => {
  const root = await fixture(t, {
    'src/scene.js': 'import {value} from "three"; globalThis.sceneValue = value;',
    'node_modules/three/package.json': JSON.stringify({name: 'three', version: '0.0.0-test-fixture', type: 'module', sideEffects: false, main: 'index.js'}),
    'node_modules/three/index.js': 'export const value = 41;',
  });
  const built = await buildProject(root, build, 'three');
  assert.equal(built.backendEvidence.requiredPackageIncluded, true);
  assert.equal(built.backendEvidence.bundledPackages[0].version, '0.0.0-test-fixture');
  assert.ok(built.backendEvidence.bundledPackages[0].bytesInOutput > 0);
  await fs.writeFile(path.join(root, 'src/scene.js'), 'import {value} from "three"; globalThis.sceneValue = 0;');
  await assert.rejects(buildProject(root, build, 'three'), /BACKEND_ENGINE_MISSING/);
});

test('source/config/package fingerprints change with inputs and absent lock stays null', async (t) => {
  const root = await fixture(t, {'src/scene.js': 'globalThis.sceneValue = 1;'});
  const built = await buildProject(root, build, 'svg-canvas');
  const configFile = path.join(root, 'video-config.json');
  const first = await fingerprintProject(root, built.metafile, configFile);
  assert.equal(first.packageLockSha256, null);
  assert.equal(first.renderProfileSha256, null);
  await fs.writeFile(path.join(root, 'src/scene.js'), 'globalThis.sceneValue = 2;');
  await fs.appendFile(configFile, '\n');
  await fs.writeFile(path.join(root, 'render-profile.json'), JSON.stringify({mode: 'preview'}));
  const second = await fingerprintProject(root, built.metafile, configFile);
  assert.notEqual(second.sourceSha256, first.sourceSha256);
  assert.notEqual(second.configSha256, first.configSha256);
  assert.equal(second.packageJsonSha256, first.packageJsonSha256);
  assert.notEqual(second.renderProfileSha256, first.renderProfileSha256);
});

test('the actual bundled bootstrap preserves a dependency top-level exception', async (t) => {
  const root = await fixture(t, {
    'src/scene.js': 'throw new Error("TOP_LEVEL_ENGINE_FAILURE"); export function setup() {}',
    'src/optional-modules.js': 'export const optionalModules = {};',
  });
  // Test the actual bootstrap and all its transitive local imports, not a hand-maintained subset.
  await fs.cp(new URL('../scripts/', import.meta.url), path.join(root, 'scripts'), {recursive: true});
  const built = await buildProject(root, build, 'svg-canvas');
  const {win} = makeWindow();
  vm.runInNewContext(Buffer.from(built.files.get('/build/scene.js').contents).toString(), {window: win});
  await new Promise(setImmediate);
  assert.match(win.__codeVideoError, /TOP_LEVEL_ENGINE_FAILURE/);
  assert.notEqual(win.__codeVideoReady, true);
});
