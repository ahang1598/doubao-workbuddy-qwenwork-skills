import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveVisualPhase} from '../src/visual-phases.mjs';

const scene = {durationInFrames: 240, cueFrames: {detail: 64, carry: 160}};
const phases = [{id: 'whole', data: {zoom: 1}}, {id: 'detail', fromCue: 'detail'}, {id: 'carry', fromCue: 'carry'}];

test('several visual phases cover a single narrated scene without adding audio boundaries', () => {
  for (let frame = 0; frame < 240; frame++) {
    const result = resolveVisualPhase(scene, frame, phases);
    const expected = frame < 64 ? 0 : frame < 160 ? 1 : 2;
    assert.equal(result.index, expected);
    assert.equal(result.frame + result.from, frame);
    assert.ok(result.progress >= 0 && result.progress <= 1);
  }
  assert.equal(resolveVisualPhase(scene, 0, phases).phase.data.zoom, 1);
  assert.equal(resolveVisualPhase(scene, 63, phases).progress, 1);
  assert.equal(resolveVisualPhase(scene, 64, phases).frame, 0);
  assert.equal(resolveVisualPhase(scene, 239, phases).progress, 1);
});

test('prepared cue changes alter phase durations and do not add lead frames twice', () => {
  const revised = {...scene, cueFrames: {detail: 70, carry: 172}};
  assert.equal(resolveVisualPhase(scene, 64, phases).phase.id, 'detail');
  assert.equal(resolveVisualPhase(revised, 64, phases).phase.id, 'whole');
  assert.equal(resolveVisualPhase(revised, 70, phases).frame, 0);
  assert.equal(resolveVisualPhase(revised, 172, phases).durationInFrames, 68);
});

test('bad cue order, missing boundaries, duplicates and out of range frames fail explicitly', () => {
  for (const invalid of [[], [{id: 'x', fromCue: 'detail'}], [{id: 'x'}, {id: 'x', fromCue: 'detail'}], [{id: 'x'}, {id: 'y'}], [{id: 'x'}, {id: 'y', fromCue: 'missing'}], [{id: 'x'}, {id: 'y', fromCue: 'carry'}, {id: 'z', fromCue: 'detail'}]]) {
    assert.throws(() => resolveVisualPhase(scene, 0, invalid), /INVALID_VISUAL_PHASE/);
  }
  for (const frame of [-1, 240, 2.5, NaN]) assert.throws(() => resolveVisualPhase(scene, frame, phases), /INVALID_VISUAL_PHASE/);
  assert.throws(() => resolveVisualPhase({...scene, cueFrames: {detail: 240}}, 0, phases), /outside/);
  assert.equal(resolveVisualPhase({durationInFrames: 1, cueFrames: {}}, 0, [{id: 'only'}]).progress, 1);
});
