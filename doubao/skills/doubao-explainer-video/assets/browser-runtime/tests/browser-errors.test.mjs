import test from 'node:test';
import assert from 'node:assert/strict';
import {EventEmitter} from 'node:events';
import {watchPageErrors} from '../scripts/page-errors.mjs';
import {installBrowserRuntime} from '../scripts/browser-core.mjs';
import {createFrameReceipt} from '../scripts/receipt.mjs';
import {makeWindow} from './runtime-fixture.mjs';

test('a top-level page error interrupts readiness with the actual exception', async () => {
  const page = new EventEmitter(), monitor = watchPageErrors(page);
  try {
    const waiting = monitor.race(new Promise(() => {}), 'Scene readiness', 1000);
    page.emit('pageerror', new Error('engine initializer exploded'));
    await assert.rejects(waiting, /PAGE_ERROR.*engine initializer exploded/s);
  } finally {monitor.stop();}
});

test('console shader failures remain fatal even before an awaited operation starts', async () => {
  const page = new EventEmitter(), monitor = watchPageErrors(page);
  try {
    page.emit('console', {type: () => 'error', text: () => 'THREE.WebGLProgram: shader link failed'});
    await assert.rejects(monitor.race(new Promise(() => {}), 'Frame', 1000), /PAGE_CONSOLE_ERROR.*shader link failed/);
    assert.throws(() => monitor.assertHealthy(), /shader link failed/);
  } finally {monitor.stop();}
});

function fakeWindow(t) {
  const {win, canvas, stage} = makeWindow();
  const runtime = installBrowserRuntime(win);
  t.after(() => runtime.restore());
  return {win, canvas, stage, runtime};
}

test('context loss fails a frame instead of allowing blank PNG success', async (t) => {
  const {win, canvas, runtime} = fakeWindow(t);
  await runtime.start(async ({canvas}) => {canvas.getContext('webgl2'); return {renderFrame() {}};}, {});
  canvas.lost = true;
  await assert.rejects(win.__codeVideoRenderFrame(0), /CANVAS_CONTEXT_LOST/);
});

test('contextlost events are captured on secondary canvases too', async (t) => {
  const {win, runtime} = fakeWindow(t);
  const secondary = new win.HTMLCanvasElement(); secondary.getContext('webgl');
  secondary.dispatchEvent(new Event('webglcontextlost'));
  assert.throws(() => runtime.assertHealthy(), /WEBGL_CONTEXT_LOST/);
});

test('runtime records only successfully resolved optional modules and diagnostics', async (t) => {
  const {win, runtime} = fakeWindow(t);
  let loads = 0;
  await runtime.start(async ({canvas, loadOptional}) => {
    canvas.getContext('2d'); await loadOptional('gsap'); await loadOptional('gsap');
    return {renderFrame() {}, diagnostics: () => ({draws: 1})};
  }, {gsap: async () => {loads++; return {};}, unused: async () => ({})});
  await win.__codeVideoRenderFrame(47);
  assert.equal(loads, 1);
  const evidence = win.__codeVideoGetEvidence();
  assert.deepEqual(evidence.loadedOptionalModules, ['gsap']);
  assert.deepEqual(evidence.contextTypes, ['2d']);
  assert.deepEqual(evidence.diagnostics, {draws: 1});
  assert.equal(evidence.rasterResolution.status, 'passed');
  await assert.rejects(win.__codeVideoRenderFrame(48), /outside/);
});

test('failed optional loads cannot appear in runtime evidence', async (t) => {
  const {runtime} = fakeWindow(t);
  await assert.rejects(runtime.start(async ({loadOptional}) => {await loadOptional('brush');}, {brush: async () => {throw new Error('load failed');}}), /load failed/);
  assert.deepEqual(runtime.evidence().loadedOptionalModules, []);
});

test('a diagnostics exception fails rendering and cannot be hidden by a valid frame function', async (t) => {
  const {win, runtime} = fakeWindow(t);
  await runtime.start(async () => ({renderFrame() {}, diagnostics() {throw new Error('shader not ready');}}), {});
  await assert.rejects(win.__codeVideoRenderFrame(0), /shader not ready/);
});

test('a scene cannot shrink its main canvas after setup and pass a native-size screenshot', async (t) => {
  const {win, runtime} = fakeWindow(t);
  await runtime.start(async ({canvas}) => {
    canvas.getContext('2d');
    return {renderFrame(frame) {if (frame === 16) {canvas.width = 320; canvas.height = 180;}}};
  }, {});
  await win.__codeVideoRenderFrame(0);
  await assert.rejects(win.__codeVideoRenderFrame(16), /UPSCALED_RASTER_SOURCE/);
});

test('receipts separate technical frame completion from unreviewed visuals', () => {
  const args = {runId: 'test-run', requestedBackend: 'three', config: {width: 640, height: 360, fps: 24, frames: 48}, range: {start: 12, end: 23, count: 12}, renderedFrames: 12, seed: 1, fingerprints: {}, backendEvidence: {requiredPackage: 'three', requiredPackageIncluded: true}, browserEvidence: {loadedOptionalModules: [], contextTypes: ['webgl2']}, bundleOutputs: [], servedAssets: []};
  const result = createFrameReceipt(args);
  assert.equal(result.status, 'frames-only'); assert.equal(result.runId, 'test-run');
  assert.equal(result.validation.visual, 'not-reviewed'); assert.equal(result.hasAudio, false);
  assert.equal(result.frameCount, 12); assert.equal(result.firstFrame, 'frames/frame-000012.png');
  assert.equal(result.video, undefined);
  assert.equal(result.deliveryReady, false);
  assert.throws(() => createFrameReceipt({...args, renderedFrames: 11}), /INCOMPLETE_CAPTURE/);
  assert.throws(() => createFrameReceipt({...args, backendEvidence: {requiredPackage: 'three', requiredPackageIncluded: false}}), /UNVERIFIED_ENGINE_BUNDLE/);
});
