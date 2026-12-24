import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {readRenderProfile, validateRenderQuality, probeRenderOutput} from '../scripts/render-quality.mjs';
import {buildNativeRenderJob, buildRenderJob} from '../scripts/render-options.mjs';

const prepared = {video: {width: 1920, height: 1080, fps: 30}, durationInFrames: 120, scenes: []};
test('delivery rejects low native resolution but permits explicit preview and user dimensions', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'quality-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  assert.deepEqual(readRenderProfile(root), {mode: 'final'});
  assert.throws(() => validateRenderQuality({width: 640, height: 360}, {mode: 'final'}), /FINAL_RESOLUTION_TOO_LOW/);
  assert.equal(validateRenderQuality({width: 640, height: 360}, {mode: 'preview'}).deliveryReady, false);
  assert.throws(() => validateRenderQuality({width: 640, height: 360}, {mode: 'custom'}), /INVALID_RENDER_PROFILE/);
  assert.equal(validateRenderQuality({width: 1280, height: 720}, {mode: 'custom', reason: 'User requested a 720p embed'}).deliveryReady, false);
  fs.writeFileSync(path.join(root, 'render-profile.json'), '{"mode":"typo"}');
  assert.throws(() => readRenderProfile(root), /INVALID_RENDER_PROFILE/);
});

test('native CLI cannot disguise scaled or JPEG drafts as final media', () => {
  for (const args of [['--scale=.5'], ['--width=1280', '--height=720'], ['--image-format=jpeg'], ['--crf=28']]) {
    assert.throws(() => buildNativeRenderJob('.', prepared, args, {mode: 'final'}), /INVALID_RENDER_OPTIONS|FINAL_RESOLUTION_TOO_LOW/);
  }
  const partial = buildNativeRenderJob('.', prepared, ['--frames=5-8', '--output=out/selected.mp4'], {mode: 'final'});
  assert.equal(partial.output, 'out/selected.mp4');
  assert.equal(partial.expectedOutput.frames, 4);
  assert.equal(partial.deliveryReady, false);
  assert.throws(() => buildNativeRenderJob('.', prepared, ['--frames=5-8', '--output=out/video.mp4'], {mode: 'final'}), /cannot replace/);
  const custom = buildNativeRenderJob('.', prepared, ['--width=1280', '--height=720'], {mode: 'custom', reason: 'User requested 720p'});
  assert.equal(custom.renderProfile.minimumShortEdge, null);
  assert.equal(custom.deliveryReady, false);
  const preview = buildRenderJob(prepared, {renderProfile: {mode: 'preview'}});
  assert.equal(preview.deliveryReady, false);
  assert.equal(preview.output, 'out/preview.mp4');
});

test('real output metadata must agree; a full-size label cannot validate a smaller stream', t => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'probe-quality-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const target = path.join(root, 'video.mp4'); fs.writeFileSync(target, 'fixture');
  const response = width => ({status: 0, stdout: JSON.stringify({streams: [{codec_type: 'video', width,
    height: 1080, avg_frame_rate: '30/1', nb_read_frames: '120'}], format: {duration: '4'}})});
  const expected = {width: 1920, height: 1080, fps: 30, frames: 120};
  assert.throws(() => probeRenderOutput(root, target, expected, {run: () => response(640)}), /MEDIA_VERIFICATION_FAILED/);
  assert.equal(probeRenderOutput(root, target, expected, {run: () => response(1920)}).frames, 120);
  assert.throws(() => probeRenderOutput(root, target, expected, {run: () => ({status: 1, stderr: 'bad codec'})}), /FFPROBE_REQUIRED/);
});
