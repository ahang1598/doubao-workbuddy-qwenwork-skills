import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_LAYOUT, STORY_DURATION, STORY_TIMING, STORY_JUMPS,
  sampleJump, impactPulse, sampleCamera, storyJumps, storyCameraKeyframes, evaluateStory,
} from '../src/product-motion/motion.mjs';

const near = (a, b, tolerance = 1e-8) => assert.ok(Math.abs(a - b) <= tolerance, `${a} differs from ${b}`);
const nearVector = (a, b, tolerance) => {for (const axis of ['x', 'y', 'z']) near(a[axis], b[axis], tolerance);};
const jump = {from: {x: -2, y: 0.7, z: 1}, to: {x: 3, y: 1.2, z: -2}, start: 1, end: 2.5, height: 1.8, prepare: 0.2, settle: 0.5};

test('a jump prepares, follows an arc, makes exact contact, and settles at its destination', () => {
  assert.deepEqual(sampleJump(jump, 0).pos, jump.from);
  const prep = sampleJump(jump, 1.15);
  assert.equal(prep.phase, 'prepare');
  assert.ok(prep.bodyScale.y < 1);
  nearVector(prep.pos, jump.from);
  const flight = sampleJump(jump, 1.85);
  assert.equal(flight.phase, 'air');
  assert.ok(flight.pos.y > Math.max(jump.from.y, jump.to.y) + 1);
  assert.ok(flight.pos.x > jump.from.x && flight.pos.x < jump.to.x);
  assert.ok(Math.abs(flight.lean.x) + Math.abs(flight.lean.z) > 0);
  assert.ok(Math.abs(flight.armSwing) > 0.1);
  const contact = sampleJump(jump, jump.end);
  assert.equal(contact.phase, 'land');
  assert.deepEqual(contact.pos, jump.to);
  assert.equal(contact.contactTime, jump.end);
  assert.ok(sampleJump(jump, jump.end + 0.06).bodyScale.y < 1);
  assert.ok(sampleJump(jump, jump.end + 0.25).bodyScale.y > 1);
  const rest = sampleJump(jump, 8);
  assert.deepEqual(rest.pos, jump.to);
  assert.deepEqual(rest.bodyScale, {x: 1, y: 1, z: 1});
  near(rest.limbSwing, 0);
});

test('jump sampling is continuous at preparation, takeoff, contact and end of settling', () => {
  for (const t of [jump.start, jump.start + jump.prepare, jump.end, jump.end + jump.settle]) {
    const left = sampleJump(jump, t - 1e-7), at = sampleJump(jump, t), right = sampleJump(jump, t + 1e-7);
    for (const state of [left, right]) {
      nearVector(state.pos, at.pos, 1e-5);
      nearVector(state.bodyScale, at.bodyScale, 1e-5);
      near(state.yaw, at.yaw, 1e-5);
      near(state.limbSwing, at.limbSwing, 1e-5);
    }
  }
});

test('ground contact is translation invariant and input vectors are never mutated', () => {
  const offset = {x: 11, y: 3, z: -7};
  const translate = (point) => Object.fromEntries(['x', 'y', 'z'].map((axis) => [axis, point[axis] + offset[axis]]));
  const original = JSON.stringify(jump);
  const shifted = {...jump, from: translate(jump.from), to: translate(jump.to)};
  for (const t of [0, 1, 1.19, 1.7, 2.5, 2.65, 4]) {
    const a = sampleJump(jump, t), b = sampleJump(shifted, t);
    nearVector(b.pos, translate(a.pos));
    nearVector(b.bodyScale, a.bodyScale);
    near(b.yaw, a.yaw);
  }
  assert.equal(JSON.stringify(jump), original);
});

test('impact has finite support and both compression and rebound without retained state', () => {
  near(impactPulse(-1, 0), 0);
  near(impactPulse(0, 0), 0);
  near(impactPulse(0.65, 0), 0);
  near(impactPulse(10, 0), 0);
  assert.ok(impactPulse(0.08, 0) > 0);
  assert.ok(impactPulse(0.32, 0) < 0);
  const values = [0.3, 0.04, 0.64, -2, 0.32].map((t) => impactPulse(t, 0));
  assert.deepEqual(values, [0.3, 0.04, 0.64, -2, 0.32].map((t) => impactPulse(t, 0)));
});

test('camera interpolates from fixed keyframes and is continuous at every key', () => {
  const keys = storyCameraKeyframes();
  for (const key of keys) {
    const at = sampleCamera(keys, key.time);
    nearVector(at.position, key.position);
    nearVector(at.target, key.target);
    near(at.fov, key.fov);
    for (const delta of [-1e-6, 1e-6]) {
      const beside = sampleCamera(keys, key.time + delta);
      nearVector(at.position, beside.position, 1e-4);
      nearVector(at.target, beside.target, 1e-4);
      near(at.fov, beside.fov, 1e-4);
      near(at.focus, beside.focus, 1e-4);
    }
  }
  const t = 7.1;
  const captured = sampleCamera(keys, t);
  sampleCamera(keys, 18); sampleCamera(keys, 0); sampleCamera(keys, t - 0.001);
  assert.deepEqual(sampleCamera(keys, t), captured);
  assert.ok(captured.progress > 0 && captured.progress < 1);
  nearVector(sampleCamera(keys, -10).position, keys[0].position);
  nearVector(sampleCamera(keys, 50).position, keys.at(-1).position);
});

test('explicit camera focus and FOV interpolate with the same fixed easing', () => {
  const keys = [
    {time: 0, pos: [0, 2, 8], target: [0, 0, 0], fov: 30, focus: 4},
    {time: 2, pos: [2, 4, 6], target: [1, 1, 0], fov: 50, focus: 12},
  ];
  const midpoint = sampleCamera(keys, 1);
  near(midpoint.fov, 40);
  near(midpoint.focus, 8);
  nearVector(midpoint.position, {x: 1, y: 3, z: 7});
});

test('the story visits the defined stand points in the exact contact order', () => {
  const resolved = storyJumps();
  assert.equal(resolved.length, STORY_JUMPS.length);
  for (const spec of resolved) {
    const state = evaluateStory(spec.end);
    nearVector(state.actor.pos, spec.to);
    assert.equal(state.actor.jumpId, spec.id);
  }
  assert.equal(evaluateStory(0).actor.opacity, 1);
  assert.ok(evaluateStory(0).actor.pos.y > DEFAULT_LAYOUT.dock[0].y + 3);
  assert.equal(evaluateStory(20).activeTile, 0);
  nearVector(evaluateStory(20).actor.pos, DEFAULT_LAYOUT.dock[0]);
  near(evaluateStory(20).endTitleOpacity, 1);
});

test('story sampling is identical at random access and sequential timestamps', () => {
  const ordered = Array.from({length: 481}, (_, i) => i / 24);
  const reference = new Map(ordered.map((t) => [t, evaluateStory(t)]));
  const shuffled = [...ordered].reverse().filter((_, i) => i % 2).concat(ordered.filter((_, i) => i % 2 === 0));
  for (const t of shuffled) assert.deepEqual(evaluateStory(t), reference.get(t));
});

test('duration remapping changes speed uniformly and preserves the choreography', () => {
  for (const duration of [8, 20, 37]) {
    for (const fraction of [0, 0.06, 0.21, 0.37, 0.5, 0.64, 0.82, 0.91, 1]) {
      const a = evaluateStory(fraction * STORY_DURATION, STORY_DURATION);
      const b = evaluateStory(fraction * duration, duration);
      nearVector(a.actor.pos, b.actor.pos, 1e-10);
      nearVector(a.actor.bodyScale, b.actor.bodyScale, 1e-10);
      nearVector(a.camera.position, b.camera.position, 1e-10);
      near(a.buttonPress, b.buttonPress, 1e-10);
      near(a.toastOpacity, b.toastOpacity, 1e-10);
    }
  }
  assert.deepEqual(evaluateStory(-5).actor, evaluateStory(0).actor);
  assert.deepEqual(evaluateStory(100).actor, evaluateStory(20).actor);
});

test('receiving surfaces respond at contact and action overlays follow the timeline', () => {
  assert.ok(evaluateStory(STORY_TIMING.drop.end + 0.08).tileImpulses[0] > 0);
  assert.ok(evaluateStory(STORY_TIMING.dockHop.end + 0.08).tileImpulses[1] > 0);
  assert.ok(evaluateStory(STORY_TIMING.toTerminal.end + 0.08).terminalImpulse > 0);
  assert.ok(evaluateStory(STORY_TIMING.toFile.end + 0.08).fileImpulse > 0);
  assert.ok(evaluateStory(10.6).buttonPress > 0.99);
  assert.ok(evaluateStory(10.6).actor.pos.y < DEFAULT_LAYOUT.button.y);
  near(evaluateStory(6.5).terminalProgress, 1);
  near(evaluateStory(8).fileOpacity, 1);
  near(evaluateStory(12).toastOpacity, 1);
  near(evaluateStory(14).toastOpacity, 0);
  assert.ok(evaluateStory(5).typing > 0.99);
});

test('a translated layout moves both the actor and camera without changing motion', () => {
  const offset = {x: 3, y: 2, z: -4};
  const move = (p) => ({x: p.x + offset.x, y: p.y + offset.y, z: p.z + offset.z});
  const layout = {dock: DEFAULT_LAYOUT.dock.map(move), terminal: move(DEFAULT_LAYOUT.terminal), file: move(DEFAULT_LAYOUT.file), button: move(DEFAULT_LAYOUT.button)};
  for (const t of [0, 2.3, 5, 7, 10.6, 15, 20]) {
    const original = evaluateStory(t), translated = evaluateStory(t, 20, layout);
    nearVector(translated.actor.pos, move(original.actor.pos));
    nearVector(translated.camera.position, move(original.camera.position));
    nearVector(translated.camera.target, move(original.camera.target));
  }
});

test('malformed times, vectors and unordered camera keys fail explicitly', () => {
  assert.throws(() => sampleJump({...jump, end: 0}, 1));
  assert.throws(() => sampleJump({...jump, from: [0, NaN, 0]}, 1));
  assert.throws(() => impactPulse(0, 0, {duration: 0}));
  assert.throws(() => evaluateStory(0, 0));
  assert.throws(() => evaluateStory(NaN));
  assert.throws(() => evaluateStory(1, 20, {dock: []}));
  assert.throws(() => sampleCamera([{time: 1, pos: [0, 1, 2], target: [0, 0, 0]}, {time: 1, pos: [1, 1, 2], target: [0, 0, 0]}], 1));
});
