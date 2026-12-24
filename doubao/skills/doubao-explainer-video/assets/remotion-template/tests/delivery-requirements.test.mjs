import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {validateDeliveryRequirements, readDeliveryRequirements, checkDeliveryPlan, checkDeliveryOutput} from '../scripts/delivery-requirements.mjs';
import {prepareProject, registerAudio} from '../scripts/project.mjs';
import {runNativeRender} from '../scripts/render-native.mjs';
import {runProfile} from '../scripts/render.mjs';
import {buildNativeRenderJob, buildRenderJob} from '../scripts/render-options.mjs';

const explanation = {schemaVersion: 1, purpose: 'explanation'};
const silent = {...explanation, audio: 'silent', reason: 'The user explicitly requested a silent visual.'};
const job = {renderProfile: {mode: 'final'}, partial: false, from: 0, to: 47, visualOnly: false};
const narrated = () => ({audioMode: 'narration', video: {width: 1920, height: 1080, fps: 24},
  durationInFrames: 48, music: null, scenes: [{id: 'opening', startFrame: 0, leadFrames: 0, contentFrames: 48,
    audioFile: 'audio/current.wav', narration: {text: '当前讲解。'},
    captionFrames: [{text: '当前讲解。', startFrame: 0, endFrame: 48}]}]});

test('purpose determines delivery defaults independently of missing media', () => {
  assert.deepEqual(validateDeliveryRequirements(explanation), {...explanation, audio: 'narration', captions: true});
  assert.deepEqual(validateDeliveryRequirements({schemaVersion: 1, purpose: 'showcase'}),
    {schemaVersion: 1, purpose: 'showcase', audio: 'music', captions: false});
  assert.deepEqual(validateDeliveryRequirements(silent), {...silent, captions: false});
  assert.throws(() => checkDeliveryPlan({audioMode: 'silent', scenes: []}, explanation), /DELIVERY_AUDIO_MISMATCH/);
  assert.throws(() => checkDeliveryPlan({...narrated(), scenes: []}, explanation), /NARRATION_REQUIRED/);
});

test('sound and subtitle exceptions require explicit reasons and invalid contracts fail closed', () => {
  for (const value of [{...explanation, audio: 'silent'}, {...explanation, captions: false},
    {schemaVersion: 1, purpose: 'showcase', audio: 'narration'}]) {
    assert.throws(() => validateDeliveryRequirements(value), /DELIVERY_EXCEPTION_REQUIRES_REASON/);
  }
  for (const value of [{...explanation, audio: null}, {...explanation, captions: null},
    {...explanation, reason: 1}, {...explanation, skipped: true}, {...explanation, schemaVersion: 2}]) {
    assert.throws(() => validateDeliveryRequirements(value), /INVALID_DELIVERY_REQUIREMENTS/);
  }
  const noCaptions = validateDeliveryRequirements({...explanation, captions: false, reason: 'User requested no subtitles'});
  const prepared = narrated(); prepared.scenes[0].captionFrames = [];
  assert.equal(checkDeliveryPlan(prepared, noCaptions).passed, true);
});

test('narration requires current complete subtitle events, not labels or a nonempty side file', () => {
  const prepared = narrated();
  assert.equal(checkDeliveryPlan(prepared, explanation).captionEvents, 1);
  prepared.scenes[0].captionFrames = [];
  assert.throws(() => checkDeliveryPlan(prepared, explanation), /CAPTIONS_REQUIRED/);
  prepared.scenes[0].captionFrames = [{text: '旧文案。', startFrame: 0, endFrame: 48}];
  assert.throws(() => checkDeliveryPlan(prepared, explanation), /CAPTION_TEXT_MISMATCH/);
  prepared.scenes[0].captionFrames = [{text: '当前讲解。', startFrame: 0, endFrame: 49}];
  assert.throws(() => checkDeliveryPlan(prepared, explanation), /INVALID_DELIVERY_CAPTIONS/);
});

test('encoded delivery needs one audio stream and successful mastering; dimensions alone are insufficient', () => {
  const prepared = narrated(), checks = checkDeliveryPlan(prepared, explanation);
  for (const audioStreams of [0, 2]) assert.throws(() => checkDeliveryOutput(prepared, job, checks, {audioStreams}, {verified: true}), /ENCODED_AUDIO_MISSING/);
  assert.throws(() => checkDeliveryOutput(prepared, job, checks, {}, {verified: true}), /AUDIO_STREAM_CHECK_MISSING/);
  for (const master of [null, {}, {verified: false}]) assert.throws(() => checkDeliveryOutput(prepared, job, checks, {audioStreams: 1}, master), /AUDIO_MASTER_REQUIRED/);
  assert.equal(checkDeliveryOutput(prepared, job, checks, {audioStreams: 1}, {verified: true}).deliveryReady, true);
  assert.equal(checkDeliveryOutput(prepared, {...job, partial: true}, checks, {audioStreams: 1}, {verified: true}).deliveryReady, false);
  assert.equal(checkDeliveryOutput(prepared, {...job, renderProfile: {mode: 'preview'}}, checks, {audioStreams: 1}, {verified: true}).deliveryReady, false);
});

test('showcase music and user-requested silence remain supported', () => {
  const prepared = {...narrated(), audioMode: 'music', music: {file: 'music.wav', volume: 1, playbackFrames: 48}, scenes: []};
  const checks = checkDeliveryPlan(prepared, {schemaVersion: 1, purpose: 'showcase'});
  assert.equal(checkDeliveryOutput(prepared, job, checks, {audioStreams: 1}, {verified: true}).deliveryReady, true);
  prepared.music.volume = 0;
  assert.throws(() => checkDeliveryPlan(prepared, checks.requirements), /MUSIC_REQUIRED/);
  prepared.audioMode = 'silent'; prepared.music = null;
  const silentChecks = checkDeliveryPlan(prepared, silent);
  assert.equal(checkDeliveryOutput(prepared, job, silentChecks, {audioStreams: 0}, null).deliveryReady, true);
  assert.throws(() => checkDeliveryOutput(prepared, job, silentChecks, {audioStreams: 1}, null), /UNEXPECTED_ENCODED_AUDIO/);
});

function fixture(t, withNarration = false) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'delivery-guard-test-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const plan = JSON.parse(fs.readFileSync(new URL('./fixtures/video-plan.json', import.meta.url), 'utf8'));
  fs.mkdirSync(path.join(root, 'public/fonts'), {recursive: true});
  fs.writeFileSync(path.join(root, 'public', plan.font.file), Buffer.concat([Buffer.from('OTTO'), Buffer.alloc(32)]));
  fs.writeFileSync(path.join(root, 'public', plan.font.licenseFile), 'Test-only font fixture');
  if (withNarration) {
    plan.scenes = [plan.scenes[0]]; plan.audioMode = 'narration';
    plan.scenes[0].narration = {text: '当前讲解。', audioFile: 'audio/current.wav'};
    delete plan.scenes[0].timing.silentSec;
    // A finalized synthetic WAV exercises timing and registration only; these
    // tests mock rendering/mastering and do not claim to validate real speech.
    const samples = 48000, wav = Buffer.alloc(44 + samples * 2);
    wav.write('RIFF'); wav.writeUInt32LE(wav.length - 8, 4); wav.write('WAVEfmt ', 8);
    wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
    wav.writeUInt32LE(48000, 24); wav.writeUInt32LE(96000, 28); wav.writeUInt16LE(2, 32); wav.writeUInt16LE(16, 34);
    wav.write('data', 36); wav.writeUInt32LE(samples * 2, 40);
    fs.mkdirSync(path.join(root, 'public/audio')); fs.writeFileSync(path.join(root, 'public/audio/current.wav'), wav);
  }
  fs.writeFileSync(path.join(root, 'video-plan.json'), JSON.stringify(plan));
  fs.writeFileSync(path.join(root, 'audio-registry.json'), '{"schemaVersion":1,"scenes":{}}');
  fs.writeFileSync(path.join(root, 'delivery-requirements.json'), JSON.stringify(explanation));
  if (withNarration) registerAudio(root, plan.scenes[0].id);
  for (const [name, entry] of [['typescript', 'bin/tsc'], ['@remotion/cli', 'remotion-cli.js']]) {
    const dir = path.join(root, 'node_modules', name);
    fs.mkdirSync(path.dirname(path.join(dir, entry)), {recursive: true});
    fs.writeFileSync(path.join(dir, 'package.json'), JSON.stringify({name, version: '0.0.0-test'}));
    fs.writeFileSync(path.join(dir, entry), 'throw new Error("MOCK_ONLY");');
  }
  return root;
}

const fakeRun = (_bin, args) => {
  if (args[1] === 'render') fs.writeFileSync(args[4], 'Mock rendered media, not a playable result');
  return {status: 0};
};
const fakeProbe = audioStreams => (_root, _target, expected) => ({...expected, audioStreams, durationSec: expected.frames / expected.fps});

test('normal native, final, and preview exports reject the unchanged silent example before any child process', t => {
  const root = fixture(t);
  assert.equal(prepareProject(root, {write: false}).audioMode, 'silent', 'Independent prepare remains available for visual development');
  for (const [render, args] of [[runNativeRender, []], [runProfile, []], [runProfile, ['--profile=preview']]]) {
    let invoked = false;
    assert.throws(() => render(root, args, {run: () => {invoked = true; throw new Error('Must not run');}, log: () => {}}), /DELIVERY_AUDIO_MISMATCH/);
    assert.equal(invoked, false);
  }
  fs.unlinkSync(path.join(root, 'delivery-requirements.json'));
  assert.throws(() => runNativeRender(root, [], {log: () => {}}), /DELIVERY_REQUIREMENTS_MISSING/);
  assert.equal(readDeliveryRequirements(root, {visualOnly: true}), null);
});

test('visual-only renders are explicit intermediates and cannot replace the final destination', t => {
  const root = fixture(t); fs.unlinkSync(path.join(root, 'delivery-requirements.json'));
  for (const render of [runNativeRender, runProfile]) {
    const report = render(root, ['--visual-only'], {run: fakeRun, probe: fakeProbe(0), log: () => {}});
    assert.equal(report.deliveryReady, false); assert.equal(report.deliveryChecks.passed, false);
    assert.equal(report.visualOnly, true); assert.equal(report.artifactKind, 'intermediate');
    assert.throws(() => render(root, ['--visual-only', '--output=out/video.mp4'], {log: () => {}}), /cannot replace/);
  }
  const prepared = prepareProject(root, {write: false});
  assert.equal(buildRenderJob(prepared, {visualOnly: true}).output, 'out/visual-only.mp4');
  assert.ok(!buildNativeRenderJob(root, prepared, ['--visual-only'], {mode: 'final'}).args.includes('--visual-only'));
});

test('render orchestration blocks removed captions and lost encoded audio, preserving any existing final', t => {
  const root = fixture(t, true), planFile = path.join(root, 'video-plan.json');
  const plan = JSON.parse(fs.readFileSync(planFile));
  plan.subtitles = {enabled: false, reason: 'Fixture omission: not reflected in the actual request'};
  fs.writeFileSync(planFile, JSON.stringify(plan));
  assert.throws(() => runNativeRender(root, [], {run: fakeRun, log: () => {}}), /CAPTIONS_REQUIRED/);
  delete plan.subtitles; fs.writeFileSync(planFile, JSON.stringify(plan));
  fs.mkdirSync(path.join(root, 'out'), {recursive: true});
  const final = path.join(root, 'out/video.mp4'); fs.writeFileSync(final, 'Existing final');
  for (const render of [runNativeRender, runProfile]) {
    assert.throws(() => render(root, [], {run: fakeRun, probe: fakeProbe(0), master: () => ({verified: true}), log: () => {}}), /ENCODED_AUDIO_MISSING/);
    assert.equal(fs.readFileSync(final, 'utf8'), 'Existing final');
    assert.throws(() => render(root, [], {run: fakeRun, probe: fakeProbe(1), master: () => null, log: () => {}}), /AUDIO_MASTER_REQUIRED/);
  }
});

test('successful narrated exports record combined checks and reject requirements changed during rendering', t => {
  const root = fixture(t, true);
  for (const render of [runNativeRender, runProfile]) {
    const report = render(root, [], {run: fakeRun, probe: fakeProbe(1), master: () => ({verified: true}), log: () => {}});
    assert.equal(report.deliveryReady, true); assert.equal(report.deliveryChecks.passed, true);
    assert.equal(report.deliveryChecks.audioStreams, 1); assert.equal(report.deliveryChecks.captionEvents, 1);
  }
  const stored = JSON.parse(fs.readFileSync(path.join(root, 'diagnostics/render-latest.json')));
  assert.equal(stored.deliveryReady, true); assert.equal(stored.deliveryChecks.passed, true);
  for (const render of [runNativeRender, runProfile]) {
    fs.writeFileSync(path.join(root, 'delivery-requirements.json'), JSON.stringify(explanation));
    assert.throws(() => render(root, [], {run: (bin, args) => {
      const result = fakeRun(bin, args);
      if (args[1] === 'render') fs.writeFileSync(path.join(root, 'delivery-requirements.json'), JSON.stringify(silent));
      return result;
    }, probe: fakeProbe(1), master: () => ({verified: true}), log: () => {}}), /DELIVERY_REQUIREMENTS_CHANGED/);
  }
});


test('independent subtitles satisfy music and silent contracts without counterfeit narration', () => {
  const text = '能量沿着路径传递。';
  const event = {text, startSec: .1, endSec: 1.5, timingSource: 'authored'};
  const prepared = {audioMode: 'music', durationInFrames: 48,
    music: {file: 'music.wav', volume: .8, playbackFrames: 48}, scenes: [{
      id: 'motion', startFrame: 0, leadFrames: 0, contentFrames: 48,
      narration: null, audioFile: null, captions: [event],
      captionFrames: [{...event, startFrame: 3, endFrame: 36}],
    }]};
  const requirements = {schemaVersion: 1, purpose: 'showcase', audio: 'music', captions: true};
  assert.equal(checkDeliveryPlan(prepared, requirements).captionEvents, 1);
  prepared.audioMode = 'silent'; prepared.music = null;
  assert.equal(checkDeliveryPlan(prepared, {...silent, captions: true}).captionEvents, 1);
  prepared.scenes[0].captionFrames[0].text = '被替换的内容。';
  assert.throws(() => checkDeliveryPlan(prepared, {...silent, captions: true}), /CAPTION_TEXT_MISMATCH/);
  prepared.scenes[0].captionFrames = [];
  assert.throws(() => checkDeliveryPlan(prepared, {...silent, captions: true}), /CAPTIONS_REQUIRED/);
});
