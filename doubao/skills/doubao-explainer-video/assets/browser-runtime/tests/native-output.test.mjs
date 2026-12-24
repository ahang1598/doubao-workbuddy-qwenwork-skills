import test from 'node:test';
import assert from 'node:assert/strict';
import {installBrowserRuntime} from '../scripts/browser-core.mjs';
import {inspectCanvasResolution, inspectCanvasBlit} from '../scripts/canvas-quality.mjs';
import {createRenderTargetAudit} from '../scripts/render-target-quality.mjs';
import {makeWindow} from './runtime-fixture.mjs';

function fixture(t, options) {const values = makeWindow(options); const runtime = installBrowserRuntime(values.win); t.after(() => runtime.restore()); return {...values, runtime};}

test('setup and its first cached text draw wait for explicitly loaded CodeVideo', async (t) => {
  let resolveFont, setupCalled = false;
  const {runtime, win} = fixture(t, {fontLoad: () => new Promise(resolve => {resolveFont = resolve;})});
  const started = runtime.start(async ({fonts, fontFamily, viewport, stage, createTextLayer}) => {
    setupCalled = true;
    assert.equal(fontFamily, 'CodeVideo'); assert.equal(fonts.status, 'loaded');
    assert.equal([...win.document.fonts][0].status, 'loaded');
    assert.deepEqual(viewport, {width: 640, height: 360, cssWidth: 640, cssHeight: 360, pixelWidth: 640, pixelHeight: 360, pixelRatio: 1});
    const layer = createTextLayer(); assert.equal(layer.canvas.parentElement, stage);
    assert.equal(layer.canvas.width, 640); assert.equal(layer.context.font, '32px "CodeVideo"'); layer.clear();
    return {renderFrame() {}};
  }, {});
  await Promise.resolve(); assert.equal(setupCalled, false);
  resolveFont(); await started; assert.equal(setupCalled, true);
  await win.__codeVideoRenderFrame(0);
  assert.equal(win.__codeVideoGetEvidence().fonts.status, 'loaded');
});

test('a font load rejection prevents setup instead of permanently caching fallback text', async (t) => {
  const {runtime, win} = fixture(t, {fontLoad: async () => {throw new Error('bad font bytes');}});
  let calls = 0;
  await assert.rejects(runtime.start(async () => {calls++;}, {}), /FONT_LOAD_FAILED.*bad font bytes/s);
  assert.equal(calls, 0); assert.notEqual(win.__codeVideoReady, true);
});

test('full-page CSS transforms, shifted stage and changed DPR fail on later frames', async (t) => {
  for (const mutation of [({stage}) => {stage.style.transform = 'scale(.5)';}, ({stage}) => {stage.getBoundingClientRect = () => ({left: 12, top: 0, width: 640, height: 360});}, ({win}) => {win.devicePixelRatio = 2;}]) {
    const values = fixture(t);
    await values.runtime.start(async () => ({renderFrame(frame) {if (frame === 4) mutation(values);}}), {});
    await values.win.__codeVideoRenderFrame(0);
    await assert.rejects(values.win.__codeVideoRenderFrame(4), /STAGE_RESAMPLED|STAGE_GEOMETRY_CHANGED|VIEWPORT_MISMATCH/);
  }
});

test('screen font layers remain native and reject CSS blur', async (t) => {
  const {runtime, win} = fixture(t); let layer;
  await runtime.start(async ({createTextLayer}) => {layer = createTextLayer(); return {renderFrame(frame) {if (frame) layer.canvas.style.filter = 'blur(1px)';}};}, {});
  await win.__codeVideoRenderFrame(0);
  await assert.rejects(win.__codeVideoRenderFrame(1), /TEXT_LAYER_FILTERED/);
});

test('native-size canvases cannot hide low-resolution intermediate canvas blits', async (t) => {
  const {win, runtime} = fixture(t);
  await runtime.start(async ({canvas}) => {
    const ctx = canvas.getContext('2d'), low = new win.HTMLCanvasElement(); low.width = 320; low.height = 180;
    return {renderFrame(frame) {if (frame === 12) ctx.drawImage(low, 0, 0, 640, 360);}};
  }, {});
  await win.__codeVideoRenderFrame(0);
  await assert.rejects(win.__codeVideoRenderFrame(12), /UPSCALED_CANVAS_BLIT/);
});

for (const requestedBackend of ['p5', 'svg-canvas']) {
  test(`${requestedBackend} retains intentional brush scaling while native text layers remain strict`, async (t) => {
    const {win, runtime, canvas} = fixture(t, {requestedBackend});
    const context = canvas.getContext('2d'), originalDrawImage = context.drawImage;
    await runtime.start(async ({createTextLayer}) => {
      const low = new win.HTMLCanvasElement(); low.width = 64; low.height = 36;
      low.getContext('2d').fillRect(1, 1, 30, 20);
      const text = createTextLayer();
      assert.equal(context.drawImage, originalDrawImage);
      return {renderFrame(frame) {
        context.drawImage(low, 0, 0, 640, 360);
        if (frame) text.context.drawImage(low, 0, 0, 640, 360);
      }};
    }, {});
    await win.__codeVideoRenderFrame(0);
    assert.equal(win.__codeVideoGetEvidence().canvasBlits.scope, 'native-text-layer-blits');
    await assert.rejects(win.__codeVideoRenderFrame(1), /UPSCALED_CANVAS_BLIT/);
  });
}

test('blit checks use source crops and destination transforms, retaining explicit pixel art', () => {
  const source = {width: 1024, height: 1024, getContext() {}, dataset: {}};
  const ctx = {getTransform: () => ({a: 2, b: 0, c: 0, d: 2}), imageSmoothingEnabled: true};
  assert.throws(() => inspectCanvasBlit(ctx, source, [0, 0, 50, 50, 0, 0, 40, 40]), /UPSCALED_CANVAS_BLIT/);
  assert.doesNotThrow(() => inspectCanvasBlit(ctx, source, [0, 0, 200, 200]));
  source.dataset.codeVideoPixelArt = 'true'; ctx.imageSmoothingEnabled = false;
  assert.doesNotThrow(() => inspectCanvasBlit(ctx, source, [0, 0, 1200, 1200]));
});

test('retina canvas checks compare backing pixels with CSS pixels times DPR', () => {
  const {win, canvas} = makeWindow(); win.devicePixelRatio = 2;
  assert.throws(() => inspectCanvasResolution(win, canvas), /UPSCALED_RASTER_SOURCE/);
  canvas.width = 1280; canvas.height = 720;
  assert.equal(inspectCanvasResolution(win, canvas).displayedWidth, 1280);
});

test('registered primary render targets are checked on bind and every frame; small auxiliary targets are allowed', () => {
  const quality = createRenderTargetAudit(1920, 1080), target = {width: 1920, height: 1080};
  const renderer = {target: null, setRenderTarget(target) {this.target = target;}, getRenderTarget() {return this.target;}};
  const original = renderer.setRenderTarget;
  quality.trackRenderer(renderer); quality.watchPrimaryRenderTarget(target, {name: 'beauty'});
  renderer.setRenderTarget({width: 256, height: 256}); // Shadow/bloom is not declared primary.
  renderer.setRenderTarget(target); quality.assertHealthy();
  target.width = 960; target.height = 540;
  assert.throws(() => renderer.setRenderTarget(target), /UPSCALED_RENDER_TARGET.*beauty/);
  assert.throws(() => quality.assertHealthy(), /UPSCALED_RENDER_TARGET/);
  quality.restore(); assert.equal(renderer.setRenderTarget, original);
});

test('a post-frame diagnostic primary-target resize fails even though the final canvas stays native', async (t) => {
  const {runtime, win} = fixture(t); const target = {name: 'beauty', width: 640, height: 360};
  await runtime.start(async () => ({renderFrame(frame) {if (frame === 20) target.width = 320;}, diagnostics: () => ({primaryRenderTargets: [target]})}), {});
  await win.__codeVideoRenderFrame(0);
  await assert.rejects(win.__codeVideoRenderFrame(20), /UPSCALED_RENDER_TARGET/);
});
