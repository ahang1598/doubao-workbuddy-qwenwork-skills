import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {runNativeRender} from '../scripts/render-native.mjs';
import {markEvent} from '../scripts/mark.mjs';
const probe = (_root, _target, expected) => ({...expected, durationSec: expected.frames / expected.fps, audioStreams: 0});
function placeholderMovie(root, args) {
  if (args[1] === 'render' && !args.includes('--help')) fs.writeFileSync(path.resolve(root, args[4]), 'Test media placeholder; probe is explicitly mocked.');
}

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'native-timing-test-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const plan = JSON.parse(fs.readFileSync(new URL('./fixtures/video-plan.json', import.meta.url)));
  fs.mkdirSync(path.join(root, 'public/fonts'), {recursive: true});
  fs.writeFileSync(path.join(root, 'public', plan.font.file), Buffer.concat([Buffer.from('OTTO'), Buffer.alloc(32)]));
  fs.writeFileSync(path.join(root, 'public', plan.font.licenseFile), 'Fixture only');
  fs.writeFileSync(path.join(root, 'video-plan.json'), JSON.stringify(plan));
  fs.writeFileSync(path.join(root, 'audio-registry.json'), '{"schemaVersion":1,"scenes":{}}');
  fs.writeFileSync(path.join(root, 'delivery-requirements.json'), JSON.stringify({schemaVersion: 1, purpose: 'explanation', audio: 'silent', reason: 'Explicit silent user fixture'}));
  for (const [name, entry] of [['typescript', 'bin/tsc'], ['@remotion/cli', 'remotion-cli.js']]) {
    const dir = path.join(root, 'node_modules', name);
    fs.mkdirSync(path.dirname(path.join(dir, entry)), {recursive: true});
    fs.writeFileSync(path.join(dir, 'package.json'), JSON.stringify({name, version: '0.0.0-test'}));
    fs.writeFileSync(path.join(dir, entry), 'throw new Error("TEST_ONLY");');
  }
  return root;
}

test('native render preserves extra arguments and separates partial output with explicit high-quality defaults', (t) => {
  const root = fixture(t), calls = [];
  const extra = ['--concurrency=3', '--frames', '10-20', '--props={"label":"private-argument-value"}'];
  const report = runNativeRender(root, extra, {probe, log: () => {}, run: (bin, args, options) => {calls.push({bin, args, options}); placeholderMovie(root, args); return {status: 0};}});
  assert.equal(calls.length, 2);
  assert.deepEqual(calls[0].args.slice(1), ['--noEmit']);
  const publishedArgs = calls[1].args.slice(1); publishedArgs[3] = report.output;
  assert.deepEqual(publishedArgs, ['render', 'src/index.ts', 'CodeVideo', 'out/render-frames-10-20.mp4', '--audio-codec=aac', '--codec=h264', '--scale=1', '--image-format=png', '--crf=18', '--concurrency=3', '--frames=10-20', '--props={"label":"private-argument-value"}']);
  assert.equal(report.status, 'command-complete');
  assert.equal(report.artifactQualityVerified, false);
  assert.equal(report.nativeDimensionsVerified, true);
  assert.equal(report.deliveryReady, false);
  assert.equal(report.includesModelAuthoringOrTts, false);
  for (const key of ['prepareMs', 'typecheckMs', 'renderMs', 'totalMs']) assert.ok(report.timings[key] >= 0);
  const stored = fs.readFileSync(path.join(root, 'diagnostics/render-latest.json'), 'utf8');
  assert.equal(JSON.parse(stored).runId, report.runId);
  assert.ok(!stored.includes('private-argument-value'));
});

test('typecheck failure prevents rendering and leaves a failure record', (t) => {
  const root = fixture(t); let count = 0;
  assert.throws(() => runNativeRender(root, [], {log: () => {}, run: () => {count++; return {status: 2};}}), /TYPECHECK_FAILED/);
  assert.equal(count, 1);
  const report = JSON.parse(fs.readFileSync(path.join(root, 'diagnostics/render-latest.json')));
  assert.equal(report.status, 'failed');
  assert.equal(report.stage, 'typecheck');
  assert.equal(report.timings.renderMs, undefined);
});

test('prepare failure invokes no child and later runs preserve individual history', (t) => {
  const root = fixture(t);
  const plan = fs.readFileSync(path.join(root, 'video-plan.json'));
  fs.writeFileSync(path.join(root, 'video-plan.json'), '{}');
  assert.throws(() => runNativeRender(root, [], {log: () => {}, run: () => {throw new Error('SHOULD_NOT_RUN');}}), /INVALID/);
  assert.equal(JSON.parse(fs.readFileSync(path.join(root, 'diagnostics/render-latest.json'))).stage, 'prepare');
  fs.writeFileSync(path.join(root, 'video-plan.json'), plan);
  runNativeRender(root, [], {probe, log: () => {}, run: (_bin, args) => {placeholderMovie(root, args); return {status: 0};}});
  assert.equal(fs.readdirSync(path.join(root, 'diagnostics')).filter(name => /^render-(?!latest).+\.json$/.test(name)).length, 2);
});

test('native render error and help are not recorded as successful artifact validation', (t) => {
  const root = fixture(t); let count = 0;
  assert.throws(() => runNativeRender(root, [], {log: () => {}, run: () => ++count === 1 ? {status: 0} : {status: null, signal: 'SIGTERM'}}), /RENDER_FAILED/);
  assert.equal(JSON.parse(fs.readFileSync(path.join(root, 'diagnostics/render-latest.json'))).stage, 'render');
  const help = runNativeRender(root, ['--help'], {log: () => {}, run: () => ({status: 0})});
  assert.equal(help.status, 'help');
  assert.equal(help.artifactQualityVerified, false);
});

test('workflow marks persist only valid event labels and timestamps', (t) => {
  const root = fixture(t);
  markEvent(root, 'start'); markEvent(root, 'voice-start'); markEvent(root, 'voice-ready');
  const rows = fs.readFileSync(path.join(root, 'diagnostics/workflow.jsonl'), 'utf8').trim().split('\n').map(JSON.parse);
  assert.deepEqual(rows.map(row => row.event), ['start', 'voice-start', 'voice-ready']);
  assert.ok(rows.every(row => Number.isFinite(Date.parse(row.at))));
  assert.throws(() => markEvent(root, 'https://private.example'), /INVALID_TIMING_EVENT/);
  assert.equal(fs.readFileSync(path.join(root, 'diagnostics/workflow.jsonl'), 'utf8').trim().split('\n').length, 3);
});

test('an existing movie cannot stand in for missing or incorrectly sized new render output', t => {
  const root = fixture(t);
  fs.mkdirSync(path.join(root, 'out'), {recursive: true});
  const final = path.join(root, 'out/video.mp4'); fs.writeFileSync(final, 'Previous verified movie');
  assert.throws(() => runNativeRender(root, [], {log: () => {}, run: () => ({status: 0})}), /RENDER_OUTPUT_MISSING/);
  assert.equal(fs.readFileSync(final, 'utf8'), 'Previous verified movie');
  assert.throws(() => runNativeRender(root, [], {log: () => {},
    run: (_bin, args) => {placeholderMovie(root, args); return {status: 0};},
    probe: () => {throw new Error('MEDIA_VERIFICATION_FAILED: unexpected 640x360 stream');},
  }), /MEDIA_VERIFICATION_FAILED/);
  assert.equal(fs.readFileSync(final, 'utf8'), 'Previous verified movie');
  assert.ok(!fs.readdirSync(path.join(root, 'out')).some(name => name.startsWith('.render-')));
});
