import test from 'node:test';
import assert from 'node:assert/strict';
import {installBrowserRuntime} from '../scripts/browser-core.mjs';
import {createCanvasBlitAudit} from '../scripts/canvas-blit-audit.mjs';
import {inspectCanvasBlit} from '../scripts/canvas-quality.mjs';
import {createFrameReceipt} from '../scripts/receipt.mjs';
import {makeWindow} from './runtime-fixture.mjs';

function fixture(t) {
  const values = makeWindow(); const runtime = installBrowserRuntime(values.win);
  t.after(() => runtime.restore()); return {...values, runtime};
}
function buffer(win) {const source = new win.HTMLCanvasElement(); source.width = 64; source.height = 36; source.id = 'soft-background'; return source;}
const errorCode = code => error => {assert.equal(error.message.startsWith(`[${code}]`), true, error.message); return true;};

test('explicit full-buffer gradient is allowed and its reason/actual enlargement appear in receipts', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({canvas, quality}) => {
    const main = canvas.getContext('2d'), effect = buffer(win), ctx = effect.getContext('2d');
    ctx.fillStyle = ctx.createLinearGradient(0, 0, 64, 36); ctx.fillStyle.addColorStop(0, '#123'); ctx.fillStyle.addColorStop(1, '#456');
    ctx.fillRect(0, 0, 64, 36);
    assert.equal(quality.allowLowResolutionEffect(effect, {kind: 'gradient', reason: 'Only a slowly varying background gradient; no scene detail or text.'}), effect);
    return {renderFrame() {main.drawImage(effect, 0, 0, 640, 360);}};
  }, {});
  await win.__codeVideoRenderFrame(0);
  const evidence = win.__codeVideoGetEvidence();
  const audit = evidence.canvasBlits;
  assert.equal(audit.status, 'passed'); assert.equal(audit.effectExceptions.length, 1);
  assert.equal(audit.effectExceptions[0].upscaledBlits, 1);
  assert.equal(audit.effectExceptions[0].lastBlit.destinationWidth, 640);
  assert.equal(audit.effectExceptions[0].lastBlit.cropWidth, 64);
  assert.equal(audit.effectExceptions[0].kind, 'gradient'); assert.ok(audit.effectExceptions[0].reason.length > 0);
  const receipt = createFrameReceipt({runId: 'gradient', requestedBackend: 'three', config: {width: 640, height: 360, fps: 24, frames: 1}, range: {start: 0, end: 0, count: 1}, renderedFrames: 1, backendEvidence: {}, browserEvidence: evidence});
  assert.equal(receipt.validation.canvasBlits, 'passed');
  assert.deepEqual(receipt.backendEvidence.canvasBlits.effectExceptions, audit.effectExceptions);
});

test('radial glow and genuinely filtered shadow primitives qualify without loosening other blits', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({canvas, quality}) => {
    const main = canvas.getContext('2d'), glow = buffer(win), shadow = buffer(win), ordinary = buffer(win);
    const gc = glow.getContext('2d'); gc.fillStyle = gc.createRadialGradient(32, 18, 0, 32, 18, 36); gc.fillRect(0, 0, 64, 36);
    const sc = shadow.getContext('2d'); sc.filter = 'blur(4px)'; sc.fillRect(15, 13, 34, 10); sc.filter = 'none';
    quality.allowLowResolutionEffect(glow, {kind: 'soft-glow', reason: 'Auxiliary radial glow only.'});
    quality.allowLowResolutionEffect(shadow, {kind: 'blurred-shadow', reason: 'Soft floor shadow, composited below the native model.'});
    return {renderFrame(frame) {
      main.drawImage(glow, 0, 0, 640, 360); main.drawImage(shadow, 0, 0, 640, 360);
      if (frame) main.drawImage(ordinary, 0, 0, 640, 360);
    }};
  }, {});
  await win.__codeVideoRenderFrame(0);
  await assert.rejects(win.__codeVideoRenderFrame(1), errorCode('UPSCALED_CANVAS_BLIT'));
});

test('effect exceptions require a supported purpose and a nonempty explicit reason', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({quality}) => {
    const effect = buffer(win);
    for (const value of [{kind: 'gradient'}, {kind: 'gradient', reason: ' '}, {kind: 'primary-scene', reason: 'Fast render'}, {kind: 'soft-glow', reason: 'Glow', name: ''}]) {
      assert.throws(() => quality.allowLowResolutionEffect(effect, value), errorCode('INVALID_EFFECT_DECLARATION'));
    }
    return {renderFrame() {}};
  }, {});
});

for (const operation of ['fillText', 'strokeText', 'drawImage', 'putImageData']) {
  test(`a low-resolution effect declaration cannot hide ${operation} content`, async t => {
    const {runtime, win} = fixture(t);
    await runtime.start(async ({canvas, quality}) => {
      const main = canvas.getContext('2d'), effect = buffer(win), ctx = effect.getContext('2d');
      quality.allowLowResolutionEffect(effect, {kind: 'blurred-shadow', reason: 'Claimed shadow must not authorize detailed content.'});
      ctx.filter = 'blur(4px)';
      if (operation === 'drawImage') ctx.drawImage(canvas, 0, 0, 64, 36);
      else if (operation === 'putImageData') ctx.putImageData({}, 0, 0);
      else ctx[operation]('Small label', 2, 12);
      return {renderFrame() {main.drawImage(effect, 0, 0, 640, 360);}};
    }, {});
    await assert.rejects(win.__codeVideoRenderFrame(0), errorCode('INVALID_EFFECT_CONTENT'));
  });
}

test('primary canvas, text layers and visible auxiliary canvases cannot use the exception', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({canvas, stage, createTextLayer, quality}) => {
    const options = {kind: 'gradient', reason: 'This is not a valid primary-buffer exemption.'};
    assert.throws(() => quality.allowLowResolutionEffect(canvas, options), errorCode('PROTECTED_EFFECT_SOURCE'));
    const text = createTextLayer();
    assert.throws(() => quality.allowLowResolutionEffect(text.canvas, options), errorCode('PROTECTED_EFFECT_SOURCE'));
    const visible = buffer(win); stage.appendChild(visible);
    assert.throws(() => quality.allowLowResolutionEffect(visible, options), errorCode('VISIBLE_EFFECT_SOURCE'));
    visible.remove(); return {renderFrame() {}};
  }, {});
});

test('sharp geometry and shadowBlur-only painting do not become soft merely by a declaration', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({canvas, quality}) => {
    const main = canvas.getContext('2d'), effect = buffer(win), ctx = effect.getContext('2d');
    quality.allowLowResolutionEffect(effect, {kind: 'blurred-shadow', reason: 'A shadowBlur property still leaves its source shape sharp.'});
    ctx.shadowBlur = 12; ctx.fillRect(8, 8, 30, 15);
    ctx.filter = 'blur(20px)'; // Setting a filter AFTER drawing does not blur the existing pixels.
    return {renderFrame() {main.drawImage(effect, 0, 0, 640, 360);}};
  }, {});
  await assert.rejects(win.__codeVideoRenderFrame(0), errorCode('INVALID_EFFECT_CONTENT'));
});

test('an exception remains content-checked when the source gains text on a later frame', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({canvas, quality}) => {
    const main = canvas.getContext('2d'), effect = buffer(win), ctx = effect.getContext('2d');
    ctx.fillStyle = '#456'; ctx.fillRect(0, 0, 64, 36);
    quality.allowLowResolutionEffect(effect, {kind: 'gradient', reason: 'A dedicated constant-color gradient base.'});
    return {renderFrame(frame) {if (frame) ctx.fillText('New low-resolution text', 1, 12); main.drawImage(effect, 0, 0, 640, 360);}};
  }, {});
  await win.__codeVideoRenderFrame(0);
  await assert.rejects(win.__codeVideoRenderFrame(4), errorCode('INVALID_EFFECT_CONTENT'));
});

test('a full-buffer gradient command cannot conceal a clipped sharp silhouette', async t => {
  const {runtime, win} = fixture(t);
  await runtime.start(async ({canvas, quality}) => {
    const main = canvas.getContext('2d'), effect = buffer(win), ctx = effect.getContext('2d');
    quality.allowLowResolutionEffect(effect, {kind: 'gradient', reason: 'A full fill is not enough if a sharp clip path is active.'});
    ctx.clip(); ctx.fillStyle = ctx.createLinearGradient(0, 0, 64, 36); ctx.fillRect(0, 0, 64, 36);
    return {renderFrame() {main.drawImage(effect, 0, 0, 640, 360);}};
  }, {});
  await assert.rejects(win.__codeVideoRenderFrame(0), errorCode('INVALID_EFFECT_CONTENT'));
});

test('unobserved or WebGL-produced content cannot be declared a low-frequency 2D effect', () => {
  const source = {width: 64, height: 36, getContext() {}, dataset: {}}, ctx = {getTransform: () => ({a: 1, b: 0, c: 0, d: 1}), imageSmoothingEnabled: true};
  const audit = createCanvasBlitAudit();
  audit.allowLowResolutionEffect(source, {kind: 'soft-glow', reason: 'A name cannot prove the pixel source.'});
  assert.throws(() => audit.inspect(ctx, source, [0, 0, 640, 360]), errorCode('UNVERIFIED_EFFECT_CONTENT'));
  audit.observeContext(source, 'webgl2');
  assert.throws(() => audit.inspect(ctx, source, [0, 0, 640, 360]), errorCode('INVALID_EFFECT_CONTENT'));
});

test('the original strict direct check and explicit nearest-neighbor pixelArt behavior remain intact', () => {
  const source = {width: 64, height: 36, getContext() {}, dataset: {codeVideoPixelArt: 'true'}};
  const ctx = {getTransform: () => ({a: 1, b: 0, c: 0, d: 1}), imageSmoothingEnabled: true};
  const audit = createCanvasBlitAudit();
  assert.throws(() => inspectCanvasBlit(ctx, source, [0, 0, 640, 360]), errorCode('UPSCALED_CANVAS_BLIT'));
  ctx.imageSmoothingEnabled = false;
  assert.doesNotThrow(() => audit.inspect(ctx, source, [0, 0, 640, 360]));
  assert.equal(audit.evidence().upscaledPixelArtBlits, 1);
  assert.equal(audit.evidence().effectExceptions.length, 0);
});
