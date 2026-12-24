import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {assertSeparateOutput, parseRenderOptions, previewScale, buildRenderJob} from '../scripts/render-options.mjs';
import {runProfile} from '../scripts/render.mjs';

const prepared = {
  video: {width: 1920, height: 1080, fps: 24}, durationInFrames: 480,
  audioMode: 'narration', music: {file: 'audio/music.wav', volume: 0.1},
  scenes: [{id: 'opening', startFrame: 0, durationInFrames: 120}, {id: 'mechanism', startFrame: 120, durationInFrames: 200}, {id: 'closing', startFrame: 320, durationInFrames: 160}],
};

test('preview reduces output work without changing the authored composition, frame count or audio', () => {
  const before = structuredClone(prepared);
  const job = buildRenderJob(prepared, {profile: 'preview'});
  assert.deepEqual(prepared, before);
  assert.deepEqual(job.composition, {width: 1920, height: 1080, fps: 24, totalFrames: 480});
  assert.deepEqual(job.expectedOutput, {width: 960, height: 540, fps: 24});
  assert.equal(job.frames, 480);
  assert.equal(job.pixelWorkRatio, 0.25);
  assert.equal(job.output, 'out/preview.mp4');
  assert.ok(job.args.includes('--image-format=jpeg'));
  assert.ok(job.args.includes('--x264-preset=ultrafast'));
  assert.ok(!job.args.some((arg) => /^--(fps|muted|every-nth-frame)/.test(arg)));
});

test('formal profile keeps native quality defaults and independent partial destinations', () => {
  const full = buildRenderJob(prepared);
  assert.deepEqual(full.args, ['render', 'src/index.ts', 'CodeVideo', 'out/video.mp4', '--codec=h264', '--audio-codec=aac', '--scale=1', '--image-format=png', '--crf=18']);
  assert.equal(full.scale, 1);
  assert.equal(full.pixelWorkRatio, 1);
  const scene = buildRenderJob(prepared, {scene: 'mechanism'});
  assert.deepEqual([scene.from, scene.to, scene.frames], [120, 319, 200]);
  assert.equal(scene.partial, true);
  assert.equal(scene.output, 'out/render-scene-mechanism.mp4');
  assert.ok(scene.args.includes('--frames=120-319'));
});

test('frame ranges preserve global positions including a transition and a final-frame selection', () => {
  const transition = buildRenderJob(prepared, {profile: 'preview', frames: '118-122'});
  assert.equal(transition.frames, 5);
  assert.deepEqual([transition.from, transition.to], [118, 122]);
  assert.ok(transition.args.includes('--frames=118-122'));
  const last = buildRenderJob(prepared, {profile: 'preview', frames: '479-479'});
  assert.equal(last.frames, 1);
  assert.equal(last.durationSec, 1 / 24);
});

test('invalid selections and draft destinations fail rather than silently rendering another range', () => {
  for (const frames of ['-1-9', '2-1', '0-480', '0,4', '1-', 'NaN-4']) assert.throws(() => buildRenderJob(prepared, {frames}), /INVALID_RENDER_OPTIONS/);
  assert.throws(() => buildRenderJob(prepared, {scene: 'missing'}), /Unknown scene/);
  assert.throws(() => buildRenderJob(prepared, {scene: 'opening', frames: '0-2'}), /Choose/);
  assert.throws(() => buildRenderJob(prepared, {profile: 'preview', output: 'out/video.mp4'}), /cannot replace/);
  assert.throws(() => buildRenderJob(prepared, {frames: '0-9', output: 'out/video.mp4'}), /cannot replace/);
  assert.throws(() => buildRenderJob(prepared, {output: 'out/video.gif'}), /MP4/);
});

test('scene context is calculated from the current prepared timeline, clipped to the video bounds', () => {
  const options = parseRenderOptions(['--profile=preview', '--scene=mechanism', '--context-frames=12']);
  const first = buildRenderJob(prepared, options);
  assert.deepEqual([first.from, first.to], [108, 331]);
  const changed = structuredClone(prepared);
  changed.scenes[1].durationInFrames += 24;
  changed.scenes[2].startFrame += 24;
  changed.durationInFrames += 24;
  const second = buildRenderJob(changed, options);
  assert.deepEqual([second.from, second.to], [108, 355]);
  assert.equal(second.frames - first.frames, 24);
  assert.equal(buildRenderJob(prepared, {scene: 'opening', contextFrames: 12}).from, 0);
  assert.equal(buildRenderJob(prepared, {scene: 'closing', contextFrames: 12}).to, 479);
  assert.throws(() => parseRenderOptions(['--context-frames=12']), /needs --scene/);
});

test('preview sizing stays even for H.264 and handles portrait and unusual dimensions', () => {
  assert.equal(previewScale(1080, 1920), 0.5);
  assert.equal(previewScale(3840, 2160), 1 / 3);
  assert.equal(previewScale(1280, 720), 1);
  for (const [width, height] of [[1922, 1080], [2000, 2000], [3840, 2160], [1080, 1920]]) {
    const scale = previewScale(width, height);
    assert.equal(Math.round(width * scale) % 2, 0);
    assert.equal(Math.round(height * scale) % 2, 0);
  }
});

test('options accept normal npm forms and reject ambiguous or unsupported input', () => {
  assert.deepEqual(parseRenderOptions(['--profile=preview', '--scene', 'opening', '--concurrency=2']), {profile: 'preview', scene: 'opening', concurrency: 2});
  assert.equal(parseRenderOptions(['--dry-run']).dryRun, true);
  for (const args of [['--profile=unknown'], ['--scene'], ['--scene=x', '--scene=y'], ['--scene=x', '--frames=0-9'], ['--concurrency=0'], ['--concurrency=2.5'], ['--skip-validation']]) assert.throws(() => parseRenderOptions(args), /INVALID_RENDER_OPTIONS/);
});

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'render-profile-test-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const plan = JSON.parse(fs.readFileSync(new URL('./fixtures/video-plan.json', import.meta.url), 'utf8'));
  fs.mkdirSync(path.join(root, 'public', 'fonts'), {recursive: true});
  fs.writeFileSync(path.join(root, 'public', plan.font.file), Buffer.concat([Buffer.from('OTTO'), Buffer.alloc(32)]));
  fs.writeFileSync(path.join(root, 'public', plan.font.licenseFile), 'Test-only font placeholder');
  fs.writeFileSync(path.join(root, 'video-plan.json'), JSON.stringify(plan));
  fs.writeFileSync(path.join(root, 'audio-registry.json'), JSON.stringify({schemaVersion: 1, scenes: {}}));
  fs.writeFileSync(path.join(root, 'delivery-requirements.json'), JSON.stringify({schemaVersion: 1, purpose: 'explanation', audio: 'silent', reason: 'Explicit silent user fixture'}));
  // Fake executable locations exercise orchestration without pretending to
  // typecheck or render a real video in these unit tests.
  for (const [name, entry] of [['typescript', 'bin/tsc'], ['@remotion/cli', 'remotion-cli.js']]) {
    const dir = path.join(root, 'node_modules', name);
    fs.mkdirSync(path.dirname(path.join(dir, entry)), {recursive: true});
    fs.writeFileSync(path.join(dir, 'package.json'), JSON.stringify({name, version: '0.0.0-test'}));
    fs.writeFileSync(path.join(dir, entry), 'throw new Error("TEST_STUB_MUST_NOT_EXECUTE");');
  }
  return root;
}

test('profile orchestrates one typecheck and one render, records timing, and dry-run invokes neither', (t) => {
  const root = fixture(t), calls = [];
  const run = (executable, args, options) => {
    calls.push({executable, args, options});
    if (args[1] === 'render') fs.writeFileSync(path.resolve(root, args[4]), 'Test runner placeholder, not real media');
    return {status: 0};
  };
  const result = runProfile(root, ['--profile=preview', '--scene=understand'], {run, probe: (_root, _target, expected) => ({...expected, durationSec: expected.frames / expected.fps, audioStreams: 0}), log: () => {}});
  assert.equal(calls.length, 2);
  assert.equal(calls[0].args[1], '--noEmit');
  assert.equal(calls[1].args[1], 'render');
  assert.ok(calls.every((call) => call.options.cwd === root));
  assert.equal(result.status, 'complete');
  assert.ok(result.timings.prepareMs >= 0 && result.timings.typecheckMs >= 0 && result.timings.renderMs >= 0);
  assert.equal(result.includesModelAuthoringOrTts, false);
  assert.equal(result.deliveryReady, false);
  assert.equal(result.renderProfile.mode, 'preview');
  const report = JSON.parse(fs.readFileSync(path.resolve(root, result.job.output) + '.timings.json'));
  assert.equal(report.job.partial, true);
  assert.equal(JSON.parse(fs.readFileSync(path.join(root, 'out/render-latest.timings.json'))).status, 'complete');
  runProfile(root, ['--dry-run'], {run: () => {throw new Error('Unexpected child process');}, log: () => {}});
  assert.throws(() => runProfile(root, ['--profile=preview', '--output=out/video.mp4'], {run, log: () => {}}), /cannot replace/);
  assert.ok(!fs.existsSync(path.join(root, 'out', 'video.mp4.timings.json')));
});

test('failed typecheck prevents rendering and records failure instead of a successful preview', (t) => {
  const root = fixture(t), calls = [];
  assert.throws(() => runProfile(root, ['--profile=preview'], {run: (...args) => {calls.push(args); return {status: 2};}, log: () => {}}), /TYPECHECK_FAILED/);
  assert.equal(calls.length, 1);
  assert.ok(!fs.existsSync(path.join(root, 'out', 'preview.mp4')));
  const report = JSON.parse(fs.readFileSync(path.join(root, 'out', 'preview.mp4.timings.json')));
  assert.equal(report.status, 'failed');
  assert.equal(report.stage, 'typecheck');
  assert.ok(!('renderMs' in report.timings));
});

test('formal output protection covers relative roots, case variants and aliases', (t) => {
  const root = fixture(t);
  fs.mkdirSync(path.join(root, 'out'));
  const final = path.join(root, 'out/video.mp4');
  fs.writeFileSync(final, 'Keep this formal video');
  fs.symlinkSync(final, path.join(root, 'out/alias.mp4'));
  fs.linkSync(final, path.join(root, 'out/hardlink.mp4'));
  for (const output of ['out/video.mp4', 'out/VIDEO.mp4', 'out/alias.mp4', 'out/hardlink.mp4']) {
    assert.throws(() => assertSeparateOutput(path.relative(process.cwd(), root), 'preview', false, output), /cannot replace/);
    assert.throws(() => runProfile(path.relative(process.cwd(), root), ['--profile=preview', `--output=${output}`], {run: () => {throw new Error('Must not execute');}, log: () => {}}), /cannot replace/);
  }
  assert.equal(fs.readFileSync(final, 'utf8'), 'Keep this formal video');
  assert.ok(!fs.existsSync(final + '.timings.json'));
  assert.equal(JSON.parse(fs.readFileSync(path.join(root, 'out/render-latest.timings.json'))).status, 'failed');
});

test('prepare failures also leave a dated failure-stage report and do not start children', (t) => {
  const root = fixture(t);
  fs.unlinkSync(path.join(root, 'public/fonts/NotoSansSC-Regular.otf'));
  assert.throws(() => runProfile(root, ['--profile=preview'], {run: () => {throw new Error('Must not execute');}, log: () => {}}), /MISSING_FONT/);
  const report = JSON.parse(fs.readFileSync(path.join(root, 'out/render-latest.timings.json')));
  assert.equal(report.stage, 'prepare');
  assert.equal(report.status, 'failed');
  assert.equal(report.job, null);
  assert.ok(report.timings.prepareMs >= 0);
  assert.ok(Number.isFinite(Date.parse(report.startedAt)));
});
