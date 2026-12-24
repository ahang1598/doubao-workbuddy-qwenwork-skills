import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {readRenderProfile, validateRenderQuality} from '../scripts/quality.mjs';
import {inspectCanvasResolution} from '../scripts/canvas-quality.mjs';
import {createFrameReceipt} from '../scripts/receipt.mjs';

test('default final rejects 360p and accepts native landscape, portrait and square HD', () => {
  assert.throws(() => validateRenderQuality({width: 640, height: 360}), /INSUFFICIENT_NATIVE_RESOLUTION/);
  for (const [width, height] of [[1920, 1080], [1080, 1920], [1080, 1080], [3840, 2160]]) {
    const quality = validateRenderQuality({width, height});
    assert.equal(quality.mode, 'final'); assert.equal(quality.resolutionReady, true);
    assert.equal(quality.deliveryReady, undefined);
    assert.equal(quality.minimumShortEdge, 1080);
  }
});

test('preview remains nondeliverable; user-sized custom requires a recorded reason', () => {
  const config = {width: 640, height: 360};
  assert.equal(validateRenderQuality(config, {mode: 'preview'}).resolutionReady, false);
  for (const profile of [{mode: 'custom'}, {mode: 'custom', reason: ' '}, {mode: 'fast'}, {mode: 'final', skip: true}]) {
    assert.throws(() => validateRenderQuality(config, profile), /INVALID_RENDER_PROFILE/);
  }
  const custom = validateRenderQuality(config, {mode: 'custom', reason: ' User requested 640×360 embed '});
  assert.equal(custom.resolutionReady, true); assert.equal(custom.minimumShortEdge, null);
  assert.equal(custom.reason, 'User requested 640×360 embed');
});

test('missing profile defaults to final; malformed profile cannot silently downgrade it', async (t) => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'code-video-quality-'));
  t.after(() => fs.rm(root, {recursive: true, force: true}));
  assert.deepEqual(await readRenderProfile(root), {mode: 'final'});
  await fs.writeFile(path.join(root, 'render-profile.json'), '{');
  await assert.rejects(readRenderProfile(root), /INVALID_RENDER_PROFILE/);
  await fs.writeFile(path.join(root, 'render-profile.json'), '{"mode":"preview"}');
  assert.deepEqual(await readRenderProfile(root), {mode: 'preview'});
});

test('real CLI rejects a low-resolution final job before dependencies and browser discovery', async (t) => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'code-video-quality-cli-'));
  t.after(() => fs.rm(root, {recursive: true, force: true}));
  await fs.cp(new URL('../scripts/', import.meta.url), path.join(root, 'scripts'), {recursive: true});
  await fs.writeFile(path.join(root, 'video-config.json'), JSON.stringify({width: 640, height: 360, fps: 24, frames: 48}));
  const result = spawnSync(process.execPath, [path.join(root, 'scripts/render.mjs')], {encoding: 'utf8', env: {...process.env, CODE_VIDEO_BROWSER_EXECUTABLE: '/definitely-missing-browser'}});
  assert.equal(result.status, 1); assert.match(result.stderr, /INSUFFICIENT_NATIVE_RESOLUTION/);
  assert.doesNotMatch(result.stderr, /BROWSER_NOT_FOUND|MISSING_DEPENDENCY/);
  await assert.rejects(fs.access(path.join(root, 'out')), {code: 'ENOENT'});
});

function canvasFixture({width = 1920, height = 1080, displayWidth = 1920, displayHeight = 1080, pixelArt = false, imageRendering = 'auto'} = {}) {
  const canvas = {id: 'canvas', width, height, dataset: pixelArt ? {codeVideoPixelArt: 'true'} : {},
    getBoundingClientRect: () => ({width: displayWidth, height: displayHeight})};
  const win = {getComputedStyle: () => ({width: `${displayWidth}px`, height: `${displayHeight}px`, display: 'block', visibility: 'visible', opacity: '1', imageRendering})};
  return {win, canvas};
}

test('internal 360p canvas stretched onto 1080p output is rejected', () => {
  const {win, canvas} = canvasFixture({width: 640, height: 360});
  assert.throws(() => inspectCanvasResolution(win, canvas), /UPSCALED_RASTER_SOURCE.*640×360.*1920×1080/);
  canvas.width = 1920; canvas.height = 1080;
  assert.equal(inspectCanvasResolution(win, canvas).sources[0].width, 1920);
});

test('WebGL actual drawing buffer must be native-sized even when canvas attributes look correct', () => {
  const {win, canvas} = canvasFixture();
  assert.throws(() => inspectCanvasResolution(win, canvas, [{drawingBufferWidth: 960, drawingBufferHeight: 540}]), /UPSCALED_RASTER_SOURCE.*webgl-drawing-buffer/);
  assert.equal(inspectCanvasResolution(win, canvas, [{drawingBufferWidth: 1920, drawingBufferHeight: 1080}]).sources.length, 2);
});

test('intentional pixel art requires both declaration and nearest-neighbour presentation', () => {
  for (const options of [{pixelArt: true}, {imageRendering: 'pixelated'}]) {
    const {win, canvas} = canvasFixture({width: 320, height: 180, ...options});
    assert.throws(() => inspectCanvasResolution(win, canvas), /UPSCALED_RASTER_SOURCE/);
  }
  const {win, canvas} = canvasFixture({width: 320, height: 180, pixelArt: true, imageRendering: 'pixelated'});
  assert.equal(inspectCanvasResolution(win, canvas).pixelArt, true);
});

test('full HD, preview and partial frames remain visual intermediates', () => {
  const config = {width: 1920, height: 1080, fps: 30, frames: 60};
  const args = {runId: 'quality', requestedBackend: 'svg-canvas', config, range: {start: 0, end: 59, count: 60}, renderedFrames: 60, seed: 1, fingerprints: {}, backendEvidence: {}, browserEvidence: {}, bundleOutputs: [], servedAssets: []};
  const full = createFrameReceipt({...args, renderProfile: validateRenderQuality(config)});
  assert.equal(full.deliveryReady, false); assert.equal(full.actual.sourceFrameSizeVerified, true);
  assert.equal(full.resolutionReady, true); assert.equal(full.renderSucceeded, true);
  assert.equal(full.artifactRole, 'visual-only'); assert.equal(full.deliveryStage, 'intermediate');
  assert.equal(full.hasAudio, false);
  const preview = createFrameReceipt({...args, renderProfile: validateRenderQuality(config, {mode: 'preview'})});
  assert.equal(preview.deliveryReady, false);
  const partial = createFrameReceipt({...args, renderProfile: validateRenderQuality(config), range: {start: 0, end: 5, count: 6}, renderedFrames: 6});
  assert.equal(partial.deliveryReady, false);
  assert.equal(partial.resolutionReady, false);
});
