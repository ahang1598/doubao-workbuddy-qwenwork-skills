import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {measureAudio, measureWav, prepareProject, registerAudio, validatePlan} from '../scripts/project.mjs';
import {musicVolume} from '../src/music-volume.mjs';
import {contentProgress, contentReveal, sceneOpacity} from '../src/frame-state.mjs';

// Fixtures stay independent of the task-owned video-plan.json.
const demo = JSON.parse(fs.readFileSync(new URL('./fixtures/video-plan.json', import.meta.url), 'utf8'));
const writeJson = (file, value) => fs.writeFileSync(file, JSON.stringify(value, null, 2) + '\n');

function wav(seconds, {sampleRate = 8000, amplitude = 0, junk = false} = {}) {
  const sampleFrames = Math.round(seconds * sampleRate);
  const data = Buffer.alloc(sampleFrames * 2);
  for (let index = 0; index < sampleFrames; index++) data.writeInt16LE(Math.round(Math.sin(index * 0.2) * amplitude), index * 2);
  const fmt = Buffer.alloc(24);
  fmt.write('fmt ');
  fmt.writeUInt32LE(16, 4);
  fmt.writeUInt16LE(1, 8);
  fmt.writeUInt16LE(1, 10);
  fmt.writeUInt32LE(sampleRate, 12);
  fmt.writeUInt32LE(sampleRate * 2, 16);
  fmt.writeUInt16LE(2, 20);
  fmt.writeUInt16LE(16, 22);
  const header = Buffer.alloc(8);
  header.write('data');
  header.writeUInt32LE(data.length, 4);
  const chunks = [fmt];
  if (junk) {
    const metadata = Buffer.alloc(12);
    metadata.write('JUNK');
    metadata.writeUInt32LE(3, 4);
    metadata.write('abc', 8);
    chunks.push(metadata);
  }
  chunks.push(header, data);
  const body = Buffer.concat(chunks);
  const riff = Buffer.alloc(12);
  riff.write('RIFF');
  riff.writeUInt32LE(body.length + 4, 4);
  riff.write('WAVE', 8);
  return Buffer.concat([riff, body]);
}

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'code-video-tests-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  fs.mkdirSync(path.join(root, 'public', 'fonts'), {recursive: true});
  fs.mkdirSync(path.join(root, 'public', 'audio'), {recursive: true});
  // Validation fixture only. Render tests use the actual bundled font.
  fs.writeFileSync(path.join(root, 'public', 'fonts', 'NotoSansSC-Regular.otf'), Buffer.concat([Buffer.from('OTTO'), Buffer.alloc(32)]));
  fs.writeFileSync(path.join(root, 'public', 'fonts', 'OFL.txt'), 'Test license placeholder');
  const plan = structuredClone(demo);
  const save = () => writeJson(path.join(root, 'video-plan.json'), plan);
  save();
  writeJson(path.join(root, 'audio-registry.json'), {schemaVersion: 1, scenes: {}});
  return {root, plan, save};
}

function narrated(f, seconds = 2) {
  f.plan.audioMode = 'narration';
  f.plan.scenes[0].narration = {text: '先确定我们想解释的问题。', audioFile: 'audio/understand.wav'};
  delete f.plan.scenes[0].timing.silentSec;
  f.save();
  fs.writeFileSync(path.join(f.root, 'public', 'audio', 'understand.wav'), wav(seconds));
}

test('caption edits rebuild the visible intervals and stale audio bounds cannot render', t => {
  const f = fixture(t);
  narrated(f, 3);
  const narration = f.plan.scenes[0].narration;
  narration.captions = [
    {text: '先确定', startSec: 0, endSec: 1, timingSource: 'listening'},
    {text: '我们想解释的问题。', startSec: 1, endSec: 3, timingSource: 'listening'},
  ];
  f.save();
  registerAudio(f.root, f.plan.scenes[0].id);
  const before = prepareProject(f.root);
  assert.equal(before.scenes[0].captionFrames[1].startFrame, before.scenes[0].leadFrames + before.video.fps);
  narration.captions[0].endSec = .5;
  narration.captions[1].startSec = .5;
  f.save();
  const after = prepareProject(f.root);
  assert.notDeepEqual(after.scenes[0].captionFrames, before.scenes[0].captionFrames);
  assert.equal(after.durationInFrames, before.durationInFrames);
  narration.captions[1].endSec = 4;
  f.save();
  assert.throws(() => prepareProject(f.root), /OUT_OF_RANGE/);
});

test('editing a title and visual text updates generated content without editing components', (t) => {
  const f = fixture(t);
  const before = prepareProject(f.root);
  f.plan.scenes[0].title = '新的问题，新的标题';
  f.plan.footer = '画面底部的文字也来自同一份计划。';
  f.plan.scenes[0].visual.items[0].label = '观察证据';
  f.save();
  const after = prepareProject(f.root);
  assert.equal(after.scenes[0].title, '新的问题，新的标题');
  assert.equal(after.footer, f.plan.footer);
  assert.equal(after.scenes[0].visual.items[0].label, '观察证据');
  assert.equal(after.durationInFrames, before.durationInFrames);
  assert.equal(JSON.parse(fs.readFileSync(path.join(f.root, 'src/generated/timeline.json'))).scenes[0].title, after.scenes[0].title);
});

test('silent preparation is deterministic and never changes audio registration', (t) => {
  const f = fixture(t);
  const registry = fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8');
  assert.deepEqual(prepareProject(f.root, {write: false}), prepareProject(f.root, {write: false}));
  assert.equal(fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8'), registry);
});

test('duplicate stable IDs and missing fonts stop preparation', (t) => {
  const f = fixture(t);
  f.plan.scenes[1].id = f.plan.scenes[0].id;
  f.save();
  assert.throws(() => prepareProject(f.root), /DUPLICATE_SCENE_ID/);
  f.plan.scenes[1].id = 'new-id';
  f.save();
  fs.unlinkSync(path.join(f.root, 'public/fonts/NotoSansSC-Regular.otf'));
  assert.throws(() => prepareProject(f.root), /MISSING_FONT/);
});

test('new narration requires an explicit register-audio operation', (t) => {
  const f = fixture(t);
  narrated(f);
  assert.throws(() => prepareProject(f.root), /AUDIO_NOT_REGISTERED/);
  const entry = registerAudio(f.root, 'understand');
  assert.equal(entry.durationSec, 2);
  assert.match(entry.audioSha256, /^[a-f0-9]{64}$/);
  assert.match(entry.narrationSha256, /^[a-f0-9]{64}$/);
  const result = prepareProject(f.root);
  assert.equal(result.scenes[0].contentFrames, 48);
  assert.equal(result.scenes[1].startFrame, result.scenes[0].durationInFrames);
});

test('edited narration cannot silently bless old audio, even through registration', (t) => {
  const f = fixture(t);
  narrated(f);
  registerAudio(f.root, 'understand');
  const registry = fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8');
  f.plan.scenes[0].narration.text = '这里已经是不同的旁白内容。';
  f.save();
  assert.throws(() => prepareProject(f.root), /STALE_NARRATION/);
  assert.throws(() => registerAudio(f.root, 'understand'), /UNCHANGED_AUDIO_FOR_NEW_TEXT/);
  assert.equal(fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8'), registry);
});

test('longer replacement audio changes downstream starts only after explicit registration', (t) => {
  const f = fixture(t);
  narrated(f, 2);
  registerAudio(f.root, 'understand');
  const before = prepareProject(f.root);
  fs.writeFileSync(path.join(f.root, 'public/audio/understand.wav'), wav(3.25, {amplitude: 1000}));
  assert.throws(() => prepareProject(f.root), /STALE_AUDIO/);
  registerAudio(f.root, 'understand');
  const after = prepareProject(f.root);
  assert.equal(after.scenes[0].contentFrames - before.scenes[0].contentFrames, 30);
  assert.equal(after.scenes[1].startFrame - before.scenes[1].startFrame, 30);
  assert.equal(after.durationInFrames - before.durationInFrames, 30);
});

test('same-duration audio replacement is detected by bytes, not duration alone', (t) => {
  const f = fixture(t);
  narrated(f, 2);
  registerAudio(f.root, 'understand');
  fs.writeFileSync(path.join(f.root, 'public/audio/understand.wav'), wav(2, {amplitude: 2000}));
  assert.throws(() => prepareProject(f.root), /STALE_AUDIO/);
});

test('new narration and replacement audio can be registered and prepared', (t) => {
  const f = fixture(t);
  narrated(f, 2);
  registerAudio(f.root, 'understand');
  f.plan.scenes[0].narration.text = '新的内容需要重新生成对应的音频。';
  f.save();
  fs.writeFileSync(path.join(f.root, 'public/audio/understand.wav'), wav(2.75, {amplitude: 1200}));
  registerAudio(f.root, 'understand');
  assert.equal(prepareProject(f.root).scenes[0].contentSec, 2.75);
});

test('cue times are content-relative and invalid cue ranges are rejected', (t) => {
  const f = fixture(t);
  narrated(f, 2);
  f.plan.scenes[0].cues = [{id: 'first', timeSec: 0.5}];
  f.plan.scenes[0].visual.items[0].cue = 'first';
  f.save();
  registerAudio(f.root, 'understand');
  const result = prepareProject(f.root);
  assert.equal(result.scenes[0].cueFrames.first, result.scenes[0].leadFrames + 12);
  f.plan.scenes[0].cues[0].timeSec = 2;
  f.save();
  assert.throws(() => prepareProject(f.root), /INVALID_CUE/);
  f.plan.scenes[0].visual.items[0].cue = 'missing';
  f.save();
  assert.throws(() => prepareProject(f.root), /INVALID_CUE/);
});

test('actual WAV samples determine duration; metadata chunks and padding do not', () => {
  const result = measureWav(wav(1.25, {junk: true, sampleRate: 16000}));
  assert.equal(result.durationSec, 1.25);
  assert.equal(result.sampleFrames, 20000);
  assert.equal(result.sampleRate, 16000);
});

test('streaming and truncated WAVs are rejected with a normalize instruction', () => {
  const streaming = wav(1);
  streaming.writeUInt32LE(0xffffffff, 4);
  assert.throws(() => measureWav(streaming), /INVALID_WAV:.*Normalize/);
  assert.throws(() => measureWav(wav(1).subarray(0, 100)), /INVALID_WAV/);
});

test('unsupported external audio probing reports the optional dependency clearly', (t) => {
  const f = fixture(t);
  const audio = path.join(f.root, 'public/audio/test.mp3');
  fs.writeFileSync(audio, 'not used: ffprobe is intentionally absent in this test');
  assert.throws(() => measureAudio(audio, {ffprobe: path.join(f.root, 'no-ffprobe-here')}), /FFPROBE_REQUIRED/);
});

test('tampering with stored duration does not override actual audio measurement', (t) => {
  const f = fixture(t);
  narrated(f, 2);
  registerAudio(f.root, 'understand');
  const file = path.join(f.root, 'audio-registry.json');
  const registry = JSON.parse(fs.readFileSync(file));
  registry.scenes.understand.durationSec = 5;
  writeJson(file, registry);
  assert.throws(() => prepareProject(f.root), /INVALID_AUDIO_METADATA/);
});

test('scene count is derived and frame-rate changes preserve intended seconds', (t) => {
  const f = fixture(t);
  f.plan.scenes.pop();
  f.save();
  const at24 = prepareProject(f.root);
  assert.equal(at24.scenes[0].totalScenes, 2);
  f.plan.video.fps = 30;
  f.save();
  const at30 = prepareProject(f.root);
  assert.equal(at30.scenes[0].contentFrames / 30, at24.scenes[0].contentFrames / 24);
  assert.equal(at30.scenes[1].index, 1);
});

test('public assets cannot use traversal, URLs or escaping symlinks', (t) => {
  const f = fixture(t);
  f.plan.font.file = '../outside.otf';
  assert.throws(() => validatePlan(f.plan), /INVALID_ASSET_PATH/);
  f.plan.font.file = 'https://example.com/font.otf';
  assert.throws(() => validatePlan(f.plan), /INVALID_ASSET_PATH/);
  f.plan.font.file = 'fonts/escape.otf';
  const outside = path.join(f.root, 'outside.otf');
  fs.writeFileSync(outside, Buffer.concat([Buffer.from('OTTO'), Buffer.alloc(32)]));
  fs.symlinkSync(outside, path.join(f.root, 'public/fonts/escape.otf'));
  f.save();
  assert.throws(() => prepareProject(f.root), /INVALID_ASSET_PATH/);
});

function withMusic(f, {seconds = 2, loop = true, fadeInSec = 0.25, fadeOutSec = 0.5} = {}) {
  f.plan.audioMode = 'music';
  f.plan.music = {file: 'audio/music.wav', volume: 0.16, loop, fadeInSec, fadeOutSec};
  fs.writeFileSync(path.join(f.root, 'public/audio/music.wav'), wav(seconds, {amplitude: 700}));
  f.save();
}

test('optional looping music is measured and ends with the composition without a TTS binding', (t) => {
  const f = fixture(t);
  const registryBefore = fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8');
  withMusic(f);
  const result = prepareProject(f.root);
  assert.equal(result.music.durationSec, 2);
  assert.equal(result.music.loop, true);
  assert.equal(result.music.playbackFrames, result.durationInFrames);
  assert.equal(result.music.fadeInFrames, 6);
  assert.equal(result.music.fadeOutFrames, 12);
  assert.match(result.music.audioSha256, /^[a-f0-9]{64}$/);
  assert.equal(fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8'), registryBefore);
});

test('non-looping music ends at the earlier of its media end and the composition end', (t) => {
  const f = fixture(t);
  withMusic(f, {seconds: 2, loop: false});
  const short = prepareProject(f.root);
  assert.equal(short.music.playbackFrames, 48);
  withMusic(f, {seconds: 20, loop: false});
  const long = prepareProject(f.root);
  assert.equal(long.music.playbackFrames, long.durationInFrames);
});

test('missing, malformed and overly long music fades are rejected', (t) => {
  const f = fixture(t);
  withMusic(f, {seconds: 1, loop: false, fadeInSec: 0.75, fadeOutSec: 0.75});
  assert.throws(() => prepareProject(f.root), /INVALID_MUSIC_FADE/);
  fs.writeFileSync(path.join(f.root, 'public/audio/music.wav'), Buffer.from('broken'));
  assert.throws(() => prepareProject(f.root), /INVALID_WAV/);
  fs.unlinkSync(path.join(f.root, 'public/audio/music.wav'));
  assert.throws(() => prepareProject(f.root), /MISSING_MUSIC/);
});

test('music is optional alongside narration but cannot be mislabeled as silent', (t) => {
  const f = fixture(t);
  withMusic(f);
  f.plan.audioMode = 'silent';
  f.save();
  assert.throws(() => prepareProject(f.root), /silent plan cannot contain music/);
  narrated(f);
  registerAudio(f.root, 'understand');
  assert.ok(prepareProject(f.root).music);
  f.plan.music.loop = 4;
  f.save();
  assert.throws(() => prepareProject(f.root), /music.loop must be a boolean/);
});

test('music volume fades on the full timeline and is zero beyond the final frame', () => {
  const music = {volume: 0.2, playbackFrames: 100, fadeInFrames: 10, fadeOutFrames: 10};
  assert.equal(musicVolume(0, music), 0);
  assert.equal(musicVolume(5, music), 0.1);
  assert.equal(musicVolume(24, music), 0.2);
  assert.equal(musicVolume(94, music), 0.1);
  assert.equal(musicVolume(99, music), 0);
  assert.equal(musicVolume(100, music), 0);
});

test('a valid cue on the final content frame produces visible text instead of a transparent scene', (t) => {
  const f = fixture(t);
  const source = f.plan.scenes[2];
  source.timing = {leadSec: 0, silentSec: 2, tailSec: 0};
  source.cues = [{id: 'last-frame', timeSec: 1.99}];
  source.visual.cue = 'last-frame';
  f.plan.scenes = [source];
  f.save();
  const scene = prepareProject(f.root).scenes[0];
  const cue = scene.cueFrames['last-frame'];
  assert.equal(cue, 47);
  // These are the same parent and child opacity functions consumed by the
  // Scene and TextScene components; their product is the visible text alpha.
  const visibleAlpha = Array.from({length: scene.durationInFrames}, (_, frame) => sceneOpacity(frame, scene) * contentReveal(frame, scene, cue, Math.min(24 * 0.7, scene.contentFrames * 0.25)));
  assert.ok(visibleAlpha.slice(0, cue).every((value) => value === 0));
  assert.equal(visibleAlpha[cue], 1);
});

test('one- and two-frame scenes expose visible title, text and final curve states without a minimum-duration rule', (t) => {
  const f = fixture(t);
  f.plan.scenes = [f.plan.scenes[2]];
  for (const [seconds, frames] of [[0.01, 1], [0.06, 2]]) {
    f.plan.scenes[0].timing = {leadSec: 0, silentSec: seconds, tailSec: 0};
    f.save();
    const scene = prepareProject(f.root).scenes[0];
    assert.equal(scene.durationInFrames, frames);
    const titleAlpha = Array.from({length: frames}, (_, frame) => sceneOpacity(frame, scene));
    const textAlpha = titleAlpha.map((alpha, frame) => alpha * contentReveal(frame, scene, 0, 24 * 0.7));
    assert.ok(titleAlpha.every((value) => value === 1));
    assert.equal(Math.max(...textAlpha), 1);
    assert.equal(contentProgress(frames - 1, scene, 0, frames * 0.85), 1);
    assert.equal(contentReveal(frames - 1, scene, frames * 0.9, 24 * 0.4), 1);
  }
});

test('lead and tail fades never consume the content window, including a last-frame cue', (t) => {
  const f = fixture(t);
  const scene = prepareProject(f.root).scenes[0];
  const lastContent = scene.leadFrames + scene.contentFrames - 1;
  assert.equal(sceneOpacity(0, scene), 0);
  assert.ok(sceneOpacity(scene.leadFrames - 1, scene) < 1);
  assert.equal(sceneOpacity(scene.leadFrames, scene), 1);
  assert.equal(sceneOpacity(lastContent, scene), 1);
  assert.equal(sceneOpacity(lastContent, scene) * contentReveal(lastContent, scene, lastContent, 24), 1);
  assert.equal(sceneOpacity(scene.durationInFrames - 1, scene), 0);
});

test('art direction, composition and motion survive preparation without changing timings or audio registration', (t) => {
  const f = fixture(t);
  const first = prepareProject(f.root, {write: false});
  const registry = fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8');
  for (const direction of ['editorial', 'blueprint', 'cutout', 'minimal']) {
    f.plan.design = {direction, background: 'solid', rationale: 'This direction matches the intended audience.'};
    f.plan.scenes[0].composition = 'split';
    f.plan.scenes[0].motion = 'drift';
    f.save();
    const result = prepareProject(f.root, {write: false});
    assert.equal(result.design.direction, direction);
    assert.equal(result.design.background, 'solid');
    assert.equal(result.scenes[0].composition, 'split');
    assert.equal(result.scenes[0].motion, 'drift');
    assert.equal(result.durationInFrames, first.durationInFrames);
    assert.equal(fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8'), registry);
  }
});

test('existing plans without new design fields remain valid', (t) => {
  const f = fixture(t);
  delete f.plan.design;
  for (const scene of f.plan.scenes) { delete scene.composition; delete scene.motion; }
  f.save();
  const result = prepareProject(f.root, {write: false});
  assert.equal(result.scenes.length, f.plan.scenes.length);
  assert.equal(result.design.direction, 'editorial');
});

test('unknown design options and unreadable custom text palettes are rejected before rendering', (t) => {
  const f = fixture(t);
  f.plan.design = {direction: 'unimplemented'};
  assert.throws(() => validatePlan(f.plan), /INVALID_DESIGN/);
  f.plan.design = {direction: 'minimal', palette: {ink: '#fff', background: '#ffffff'}};
  assert.throws(() => validatePlan(f.plan), /LOW_TEXT_CONTRAST/);
  f.plan.design = {direction: 'minimal', palette: {accent: '#fff'}};
  assert.throws(() => validatePlan(f.plan), /LOW_TEXT_CONTRAST/);
  f.plan.design = {direction: 'minimal', palette: {accent: 'url(https://example.invalid/image)'}};
  assert.throws(() => validatePlan(f.plan), /INVALID_DESIGN/);
  f.plan.design = {direction: 'minimal', palette: {accent: '#036'}};
  assert.doesNotThrow(() => validatePlan(f.plan));
  f.plan.scenes[0].composition = 'unknown';
  assert.throws(() => validatePlan(f.plan), /INVALID_COMPOSITION/);
  f.plan.scenes[0].composition = 'poster';
  f.plan.scenes[0].motion = 'random';
  assert.throws(() => validatePlan(f.plan), /INVALID_MOTION/);
});

test('comparison content is data driven and retained in the generated scene', (t) => {
  const f = fixture(t);
  const visual = {kind: 'comparison', left: {label: 'Before', detail: 'Disconnected facts', value: 'A'}, right: {label: 'After', detail: 'Visible relationships', value: 'B'}, conclusion: 'Compare the relationship, not the decoration.'};
  f.plan.scenes[0].visual = visual;
  f.save();
  assert.deepEqual(prepareProject(f.root, {write: false}).scenes[0].visual, visual);
  f.plan.scenes[0].visual.right.label = 'Edited conclusion';
  f.save();
  assert.equal(prepareProject(f.root, {write: false}).scenes[0].visual.right.label, 'Edited conclusion');
});

test('diagram edges must reference real distinct nodes and node cues must exist', (t) => {
  const f = fixture(t);
  const visual = {kind: 'diagram', arrangement: 'radial', nodes: [{id: 'question', label: 'Question'}, {id: 'evidence', label: 'Evidence'}], edges: [{from: 'question', to: 'evidence', label: 'investigate'}]};
  f.plan.scenes[0].visual = visual;
  f.save();
  assert.deepEqual(prepareProject(f.root, {write: false}).scenes[0].visual, visual);
  visual.edges[0].to = 'missing';
  assert.throws(() => validatePlan(f.plan), /INVALID_DIAGRAM/);
  visual.edges[0].to = 'question';
  assert.throws(() => validatePlan(f.plan), /INVALID_DIAGRAM/);
  visual.edges[0].to = 'evidence';
  visual.nodes[1].cue = 'missing';
  assert.throws(() => validatePlan(f.plan), /INVALID_CUE/);
  delete visual.nodes[1].cue;
  visual.nodes[1].id = 'question';
  assert.throws(() => validatePlan(f.plan), /INVALID_DIAGRAM/);
});

test('restyling a narrated scene does not invalidate its actual audio or move its downstream timeline', (t) => {
  const f = fixture(t);
  narrated(f, 2.4);
  registerAudio(f.root, 'understand');
  const first = prepareProject(f.root, {write: false});
  const registry = fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8');
  f.plan.design = {direction: 'cutout', background: 'shapes'};
  f.plan.scenes[0].composition = 'poster';
  f.plan.scenes[0].motion = 'reveal';
  f.save();
  const second = prepareProject(f.root, {write: false});
  assert.equal(second.scenes[1].startFrame, first.scenes[1].startFrame);
  assert.equal(second.scenes[0].audioFile, first.scenes[0].audioFile);
  assert.equal(fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8'), registry);
});

function authored(f) {
  f.plan.design = {direction: 'custom', name: 'Task-owned layout', rationale: 'The objects and positions follow this content.', tokens: {accent: '#246'}};
  for (const scene of f.plan.scenes) {
    delete scene.composition;
    delete scene.motion;
    scene.visual = {kind: 'custom', renderer: 'focus', props: {message: scene.title}};
  }
  fs.mkdirSync(path.join(f.root, 'src', 'custom'), {recursive: true});
  fs.writeFileSync(path.join(f.root, 'src', 'custom', 'Focus.tsx'), 'export const FocusFrame = () => null;');
  writeJson(path.join(f.root, 'custom-renderers.json'), {schemaVersion: 1, renderers: {focus: {module: 'src/custom/Focus.tsx', exportName: 'FocusFrame', propsSchema: {type: 'object', required: ['message'], properties: {message: {type: 'string'}}, additionalProperties: false}}}});
  f.save();
}

test('content-authored plans generate a registry without adding their renderer id to core enums', (t) => {
  const f = fixture(t);
  authored(f);
  const result = prepareProject(f.root);
  assert.equal(result.design.direction, 'custom');
  assert.equal(result.scenes[0].visual.renderer, 'focus');
  assert.equal(result.scenes[0].composition, undefined);
  const source = fs.readFileSync(path.join(f.root, 'src/generated/custom-renderers.ts'), 'utf8');
  assert.match(source, /FocusFrame as CustomRenderer0/);
  assert.match(source, /"focus": CustomRenderer0/);
  f.plan.scenes[0].visual.props.message = 4;
  f.save();
  assert.throws(() => prepareProject(f.root), /INVALID_CUSTOM_PROPS/);
  assert.equal(fs.readFileSync(path.join(f.root, 'src/generated/custom-renderers.ts'), 'utf8'), source);
});

test('custom frames reuse registered audio and actual duration updates', (t) => {
  const f = fixture(t);
  authored(f);
  narrated(f, 2);
  registerAudio(f.root, 'understand');
  const first = prepareProject(f.root);
  fs.writeFileSync(path.join(f.root, 'public/audio/understand.wav'), wav(3.5, {amplitude: 1000}));
  assert.throws(() => prepareProject(f.root), /STALE_AUDIO/);
  registerAudio(f.root, 'understand');
  const second = prepareProject(f.root);
  assert.equal(second.scenes[1].startFrame - first.scenes[1].startFrame, 36);
  assert.deepEqual(second.scenes[0].visual, first.scenes[0].visual);
});

test('custom designs cannot silently select a preset layout or accept non-JSON content', (t) => {
  const f = fixture(t);
  f.plan.design = {direction: 'custom', name: 'Custom', rationale: 'Content-authored'};
  assert.throws(() => validatePlan(f.plan), /CUSTOM_DESIGN_REQUIRES_RENDERER/);
  authored(f);
  f.plan.scenes[0].composition = 'poster';
  assert.throws(() => validatePlan(f.plan), /CUSTOM_LAYOUT_IN_RENDERER/);
  delete f.plan.scenes[0].composition;
  f.plan.scenes[0].visual.props.value = Infinity;
  assert.throws(() => validatePlan(f.plan), /INVALID_JSON_DATA/);
});

test('unchanged preparation preserves generated files while content, registration and stale audio remain observable', (t) => {
  const f = fixture(t);
  authored(f);
  narrated(f, 2);
  registerAudio(f.root, 'understand');
  prepareProject(f.root);
  const timelineFile = path.join(f.root, 'src/generated/timeline.json');
  const mappingFile = path.join(f.root, 'src/generated/custom-renderers.ts');
  const oldTime = new Date('2000-01-01T00:00:00.000Z');
  const markOld = (file) => fs.utimesSync(file, oldTime, oldTime);
  const snapshot = (file) => ({content: fs.readFileSync(file, 'utf8'), mtime: fs.statSync(file).mtimeMs});
  markOld(timelineFile);
  markOld(mappingFile);
  const firstTimeline = snapshot(timelineFile);
  const firstMapping = snapshot(mappingFile);
  prepareProject(f.root);
  assert.deepEqual(snapshot(timelineFile), firstTimeline);
  assert.deepEqual(snapshot(mappingFile), firstMapping);

  f.plan.scenes[0].title = 'Updated explanation';
  f.plan.scenes[0].visual.props.message = 'Updated visible content';
  f.save();
  prepareProject(f.root);
  const changedTimeline = snapshot(timelineFile);
  assert.notEqual(changedTimeline.mtime, firstTimeline.mtime);
  assert.equal(JSON.parse(changedTimeline.content).scenes[0].visual.props.message, 'Updated visible content');
  assert.deepEqual(snapshot(mappingFile), firstMapping);

  fs.writeFileSync(path.join(f.root, 'src/custom/FocusV2.tsx'), 'export const FocusFrameV2 = () => null;');
  const registryFile = path.join(f.root, 'custom-renderers.json');
  const registry = JSON.parse(fs.readFileSync(registryFile, 'utf8'));
  registry.renderers.focus.module = 'src/custom/FocusV2.tsx';
  registry.renderers.focus.exportName = 'FocusFrameV2';
  writeJson(registryFile, registry);
  markOld(timelineFile);
  const unchangedTimeline = snapshot(timelineFile);
  prepareProject(f.root);
  assert.deepEqual(snapshot(timelineFile), unchangedTimeline);
  const changedMapping = snapshot(mappingFile);
  assert.notEqual(changedMapping.mtime, firstMapping.mtime);
  assert.match(changedMapping.content, /FocusFrameV2 as CustomRenderer0/);
  assert.match(changedMapping.content, /FocusV2\.tsx/);

  // A no-op write optimization must not become an audio-validation shortcut.
  const audioRegistry = fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8');
  fs.writeFileSync(path.join(f.root, 'public/audio/understand.wav'), wav(2, {amplitude: 1000}));
  assert.throws(() => prepareProject(f.root), /STALE_AUDIO/);
  assert.deepEqual(snapshot(timelineFile), unchangedTimeline);
  assert.deepEqual(snapshot(mappingFile), changedMapping);
  assert.equal(fs.readFileSync(path.join(f.root, 'audio-registry.json'), 'utf8'), audioRegistry);
});


test('independent subtitles share content offsets and half-open frame timing in music scenes', t => {
  const f = fixture(t);
  f.plan.scenes = [f.plan.scenes[0]];
  f.plan.video.fps = 30;
  withMusic(f);
  const scene = f.plan.scenes[0];
  scene.timing = {leadSec: .2, silentSec: 2, tailSec: .3};
  scene.captions = [{text: '路径上的墨迹会延续。', startSec: .01, endSec: 1.01, timingSource: 'authored'}];
  f.save();
  const prepared = prepareProject(f.root);
  const cue = prepared.scenes[0].captionFrames[0];
  assert.equal(prepared.audioMode, 'music');
  assert.equal(prepared.scenes[0].audioFile, null);
  assert.equal(prepared.scenes[0].leadFrames, 6);
  assert.equal(cue.startFrame, 7);
  assert.equal(cue.endFrame, 37);
  assert.equal(cue.layout.lines.join('').replace(/\s+/gu, ''), scene.captions[0].text);
  scene.captions[0].endSec = 2.1; f.save();
  assert.throws(() => prepareProject(f.root), /OUT_OF_RANGE/);
});

test('narrated captions add lead once and reject independent text overrides', t => {
  const f = fixture(t); narrated(f, 2);
  f.plan.video.fps = 30;
  const scene = f.plan.scenes[0]; scene.timing.leadSec = .2;
  scene.narration.captions = [{text: scene.narration.text, startSec: .01, endSec: 1.01, timingSource: 'sentence-audio'}];
  f.save(); registerAudio(f.root, scene.id);
  const cue = prepareProject(f.root).scenes[0].captionFrames[0];
  assert.equal(cue.startFrame, 7); assert.equal(cue.endFrame, 37);
  scene.captions = [{text: '与旁白不一致。', startSec: 0, endSec: 1, timingSource: 'authored'}];
  f.save();
  assert.throws(() => prepareProject(f.root), /CAPTION_SOURCE_CONFLICT/);
});

test('newline-heavy captions prepare bounded readable lines for landscape and portrait', t => {
  const f = fixture(t); f.plan.scenes = [f.plan.scenes[0]];
  const scene = f.plan.scenes[0];
  scene.captions = [{text: Array.from({length: 42}, () => '中').join('\n'), startSec: 0, endSec: 2, timingSource: 'authored'}];
  f.save();
  const horizontal = prepareProject(f.root).scenes[0].captionFrames[0].layout;
  assert.ok(horizontal.lines.length <= 2);
  assert.equal(horizontal.lines.join('').replace(/\s+/gu, '').length, 42);
  f.plan.video.width = 1080; f.plan.video.height = 1920; f.save();
  const vertical = prepareProject(f.root).scenes[0].captionFrames[0].layout;
  assert.ok(vertical.lines.length <= 3);
  assert.ok(vertical.fontSize >= 52);
  assert.equal(vertical.lines.join('').replace(/\s+/gu, '').length, 42);
});

test('published plan schema accepts independent subtitles and rejects narration overrides', async () => {
  const {default: Ajv2020} = await import('ajv/dist/2020.js');
  const schema = JSON.parse(fs.readFileSync(new URL('../schemas/video-plan.schema.json', import.meta.url)));
  const validate = new Ajv2020({strict: false}).compile(schema);
  const plan = structuredClone(demo);
  plan.scenes[0].captions = [{text: '自编字幕。', startSec: 0, endSec: 1, timingSource: 'authored'}];
  assert.equal(validate(plan), true, JSON.stringify(validate.errors));
  plan.audioMode = 'narration';
  plan.scenes[0].narration = {text: '当前口播。', audioFile: 'audio/current.wav'};
  delete plan.scenes[0].timing.silentSec;
  assert.equal(validate(plan), false);
  delete plan.scenes[0].captions;
  plan.scenes[0].narration.captions = [{text: '当前口播。', startSec: 0, endSec: 1, timingSource: 'sentence-audio'}];
  assert.equal(validate(plan), true, JSON.stringify(validate.errors));
});
