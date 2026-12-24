/** Pure, random-access Y-up motion. All times are seconds, never wall-clock time. */
const TAU = Math.PI * 2;
const clamp = (value, low = 0, high = 1) => Math.max(low, Math.min(high, value));
const lerp = (a, b, amount) => a + (b - a) * amount;
const smooth = (value) => {const x = clamp(value); return x * x * x * (x * (x * 6 - 15) + 10);};
const freeze = (value) => {Object.values(value).forEach((child) => {if (child && typeof child === 'object') freeze(child);}); return Object.freeze(value);};

function finite(value, label) {
  if (typeof value !== 'number' || !Number.isFinite(value)) throw new TypeError(`${label} must be finite.`);
  return value;
}

function vector(value, label) {
  const result = Array.isArray(value) ? {x: value[0], y: value[1], z: value[2]} : {x: value?.x, y: value?.y, z: value?.z};
  for (const axis of ['x', 'y', 'z']) finite(result[axis], `${label}.${axis}`);
  return result;
}

const mix = (a, b, amount) => ({x: lerp(a.x, b.x, amount), y: lerp(a.y, b.y, amount), z: lerp(a.z, b.z, amount)});
const add = (a, b) => ({x: a.x + b.x, y: a.y + b.y, z: a.z + b.z});
const angleMix = (from, to, amount) => from + Math.atan2(Math.sin(to - from), Math.cos(to - from)) * amount;
const volumeScale = (y) => ({x: 1 / Math.sqrt(y), y, z: 1 / Math.sqrt(y)});

export const STORY_DURATION = 20;

export const DEFAULT_LAYOUT = freeze({
  dock: [-4.5, -2.7, -0.9, 0.9, 2.7, 4.5].map((x) => ({x, y: 0.62, z: 0})),
  terminal: {x: -2, y: 0.70, z: -2.3},
  file: {x: 0.4, y: 0.78, z: -3},
  button: {x: 4.4, y: 0.83, z: -3.1},
});

// Jump `end` is first ground contact, not the end of the following rebound.
export const STORY_TIMING = freeze({
  drop: {start: 0, end: 0.85},
  dockHop: {start: 1.2, end: 2.3},
  toTerminal: {start: 2.8, end: 4.2},
  typing: {start: 4.2, end: 6.5},
  toFile: {start: 6.5, end: 8},
  toButton: {start: 8.7, end: 10},
  press: {start: 10, end: 11},
  result: {start: 11, end: 13},
  toDockRight: {start: 13.4, end: 15.2},
  dockReturn: {start: 16, end: 18.2},
  ending: {start: 18.2, end: 20},
});

export const STORY_JUMPS = freeze([
  {id: 'drop', from: 'drop', to: 'dock0', ...STORY_TIMING.drop, height: 0, prepare: 0, settle: 0.32, fall: true, yawFrom: -0.15, yawTo: -0.15},
  {id: 'dock-hop', from: 'dock0', to: 'dock1', ...STORY_TIMING.dockHop, height: 1.15, prepare: 0.17, settle: 0.42, yawFrom: -0.15, yawTo: 0.22},
  {id: 'terminal-jump', from: 'dock1', to: 'terminal', ...STORY_TIMING.toTerminal, height: 1.75, prepare: 0.20, settle: 0.43, yawFrom: 0.22, yawTo: -0.18},
  {id: 'file-jump', from: 'terminal', to: 'file', ...STORY_TIMING.toFile, height: 1.65, prepare: 0.19, settle: 0.42, yawFrom: -0.18, yawTo: 0.30},
  {id: 'button-jump', from: 'file', to: 'button', ...STORY_TIMING.toButton, height: 1.6, prepare: 0.18, settle: 0.42, yawFrom: 0.30, yawTo: 0.15},
  {id: 'dock-right-jump', from: 'button', to: 'dock5', ...STORY_TIMING.toDockRight, height: 2.2, prepare: 0.22, settle: 0.48, yawFrom: 0.15, yawTo: -0.10},
  {id: 'dock-return', from: 'dock5', to: 'dock0', ...STORY_TIMING.dockReturn, height: 2.5, prepare: 0.24, settle: 0.55, yawFrom: -0.10, yawTo: -0.15},
]);

/** Signed, bounded-support force pulse: positive squash, negative rebound. */
export function impactPulse(time, impactTime, {duration = 0.65, strength = 1} = {}) {
  finite(time, 'time'); finite(impactTime, 'impactTime'); finite(duration, 'duration'); finite(strength, 'strength');
  if (duration <= 0 || strength < 0) throw new RangeError('Impact duration must be positive and strength nonnegative.');
  const u = (time - impactTime) / duration;
  if (u <= 0 || u >= 1) return 0;
  return strength * 1.6 * Math.sin(3 * Math.PI * u) * (1 - u) ** 3;
}

/**
 * Sample one jump, including preparation and post-contact rebound.
 * from/to: vectors (object or array); start/end/prepare/settle: seconds.
 * `end` is touchdown; after end+settle the actor is exactly at rest at `to`.
 * height is additional arc height above interpolation of the two stand points.
 * yaw is rotation about +Y; lean.x/lean.z are local world-axis tilt angles.
 */
export function sampleJump(spec, time) {
  finite(time, 'time');
  const from = vector(spec.from, 'from'), to = vector(spec.to, 'to');
  const start = finite(spec.start, 'start'), end = finite(spec.end, 'end');
  if (end <= start) throw new RangeError('Jump end must follow start.');
  const duration = end - start;
  const prepare = finite(spec.prepare ?? Math.min(0.2, duration * 0.16), 'prepare');
  const settle = finite(spec.settle ?? 0.45, 'settle');
  const height = finite(spec.height ?? 1.5, 'height');
  if (prepare < 0 || prepare >= duration || settle <= 0 || height < 0) throw new RangeError('Invalid jump phase durations or height.');
  const dx = to.x - from.x, dz = to.z - from.z;
  const horizontal = Math.hypot(dx, dz);
  const direction = horizontal > 0 ? {x: dx / horizontal, z: dz / horizontal} : {x: 0, z: 1};
  const yawFrom = finite(spec.yawFrom ?? 0, 'yawFrom');
  const yawTo = finite(spec.yawTo ?? (horizontal > 0 ? Math.atan2(dx, dz) : yawFrom), 'yawTo');
  const yawEnd = angleMix(yawFrom, yawTo, 1);
  const takeoff = start + prepare;
  const result = {
    pos: {...from}, yaw: yawFrom, bodyScale: volumeScale(1), lean: {x: 0, z: 0},
    limbSwing: 0, armSwing: 0, phase: 'before', contactTime: end,
    takeoffTime: takeoff, settleTime: end + settle, impact: 0, progress: clamp((time - start) / duration),
  };
  if (time < start) return result;
  if (time >= end + settle) return {...result, pos: {...to}, yaw: yawEnd, phase: 'after', progress: 1};
  result.yaw = angleMix(yawFrom, yawTo, smooth((time - start) / duration));
  if (prepare > 0 && time < takeoff) {
    const p = smooth((time - start) / prepare);
    result.phase = 'prepare';
    result.bodyScale = volumeScale(1 - 0.18 * p);
    result.lean = {x: -direction.z * 0.10 * p, z: direction.x * 0.10 * p};
    result.limbSwing = -0.32 * p;
    result.armSwing = -0.25 * p;
    return result;
  }
  if (time < end) {
    const flight = clamp((time - takeoff) / (end - takeoff));
    const travel = smooth(flight);
    const launch = smooth(flight / 0.17);
    const prepWeight = prepare > 0 ? 1 - launch : 0;
    result.phase = 'air';
    result.pos = mix(from, to, travel);
    result.pos.y = lerp(from.y, to.y, spec.fall ? flight * flight : travel) + height * 4 * flight * (1 - flight);
    result.bodyScale = volumeScale(1 - 0.18 * prepWeight + 0.14 * Math.sin(Math.PI * flight));
    const tilt = 0.23 * Math.sin(Math.PI * flight) - 0.10 * prepWeight;
    result.lean = {x: direction.z * tilt, z: -direction.x * tilt};
    result.limbSwing = 0.66 * Math.sin(TAU * flight) * Math.sin(Math.PI * flight) - 0.32 * prepWeight;
    result.armSwing = 0.58 * Math.sin(Math.PI * flight) - 0.25 * prepWeight;
    return result;
  }
  result.phase = 'land';
  result.pos = {...to};
  result.yaw = yawEnd;
  result.impact = impactPulse(time, end, {duration: settle});
  result.bodyScale = volumeScale(1 - 0.26 * result.impact);
  result.lean = {x: direction.z * 0.10 * result.impact, z: -direction.x * 0.10 * result.impact};
  result.limbSwing = -0.24 * result.impact;
  result.armSwing = -0.20 * result.impact;
  return result;
}

/** Fixed-keyframe interpolation. Repeated or out-of-order time queries are safe. */
export function sampleCamera(keyframes, time) {
  finite(time, 'time');
  if (!Array.isArray(keyframes) || keyframes.length === 0) throw new TypeError('Camera needs at least one keyframe.');
  const keys = keyframes.map((key) => {
    const position = vector(key.position ?? key.pos, 'camera.position');
    const target = vector(key.target, 'camera.target');
    const fov = finite(key.fov ?? 42, 'camera.fov');
    const focus = finite(key.focus ?? Math.hypot(position.x - target.x, position.y - target.y, position.z - target.z), 'camera.focus');
    if (fov <= 0 || fov >= 180 || focus <= 0) throw new RangeError('Invalid camera FOV or focus distance.');
    return {time: finite(key.time, 'camera.time'), position, target, fov, focus};
  });
  for (let i = 1; i < keys.length; i++) if (keys[i].time <= keys[i - 1].time) throw new RangeError('Camera keyframe times must increase strictly.');
  let index = 0;
  while (index < keys.length - 2 && time > keys[index + 1].time) index++;
  const a = keys[index], b = keys[Math.min(index + 1, keys.length - 1)];
  const progress = a === b ? 1 : clamp((time - a.time) / (b.time - a.time));
  const amount = smooth(progress);
  const position = mix(a.position, b.position, amount);
  return {position, pos: {...position}, target: mix(a.target, b.target, amount),
    fov: lerp(a.fov, b.fov, amount), focus: lerp(a.focus, b.focus, amount), segment: index, progress};
}

function storyLayout(layout = {}) {
  const dock = layout.dock ?? DEFAULT_LAYOUT.dock;
  if (!Array.isArray(dock) || dock.length !== 6) throw new TypeError('Story layout needs six dock stand points.');
  return {dock: dock.map((point) => vector(point, 'dock')),
    terminal: vector(layout.terminal ?? DEFAULT_LAYOUT.terminal, 'terminal'),
    file: vector(layout.file ?? DEFAULT_LAYOUT.file, 'file'),
    button: vector(layout.button ?? DEFAULT_LAYOUT.button, 'button')};
}

function anchor(layout, name) {
  if (name === 'drop') return add(layout.dock[0], {x: 0, y: 3.2, z: 0});
  if (/^dock[0-5]$/.test(name)) return layout.dock[Number(name.slice(-1))];
  return layout[name];
}

/** Resolved jump specs, useful for synchronizing receiving-object motion. */
export function storyJumps(layout = {}) {
  const resolved = storyLayout(layout);
  return STORY_JUMPS.map((jump) => ({...jump, from: {...anchor(resolved, jump.from)}, to: {...anchor(resolved, jump.to)}}));
}

/** Camera anchors follow layout translations rather than fixed scene coordinates. */
export function storyCameraKeyframes(layout = {}) {
  const l = storyLayout(layout);
  const lift = (point, y) => add(point, {x: 0, y, z: 0});
  const shot = (time, target, offset, fov) => ({time, target, position: add(target, vector(offset, 'camera offset')), fov});
  const center = mix(l.dock[0], l.button, 0.5);
  return [
    shot(0, lift(mix(l.dock[0], l.button, 0.3), 0.8), [9.2, 6.3, 12.6], 46),
    shot(1.0, lift(l.dock[0], 0.4), [8.8, 4.8, 11.2], 42),
    shot(2.7, lift(mix(l.dock[1], l.terminal, 0.55), 0.35), [7, 4.5, 9.9], 41),
    shot(4.2, lift(l.terminal, 0.30), [4.8, 3.6, 9.4], 39),
    shot(6.4, lift(l.terminal, 0.35), [5.1, 3.8, 9.5], 39),
    shot(8.1, lift(l.file, 0.35), [5.2, 3.8, 8.9], 40),
    shot(10, add(l.button, {x: -0.25, y: 0.4, z: 0}), [5, 3.4, 8.8], 38),
    shot(11.2, add(l.button, {x: -1.1, y: 0.8, z: 0.2}), [6, 4.2, 10.4], 41),
    shot(13, lift(center, 0.3), [10, 6.4, 13], 45),
    shot(15.3, add(l.dock[5], {x: -1.5, y: 0.3, z: -0.8}), [6.8, 5.3, 11.1], 42),
    shot(18.2, lift(mix(l.dock[0], l.button, 0.42), 0.3), [7.3, 6.3, 13.3], 44),
    shot(20, lift(center, 0.45), [7.4, 6.7, 14.5], 45),
  ];
}

function gate(time, enter, entered, exit, exited) {
  return smooth((time - enter) / (entered - enter)) * (1 - smooth((time - exit) / (exited - exit)));
}

/**
 * Full story state. `time` and `duration` are output seconds; all choreography
 * is uniformly remapped to the 20-second reference. Never retain this state
 * between frames: call again for any requested timestamp.
 */
export function evaluateStory(time, duration = STORY_DURATION, layout = {}) {
  finite(time, 'time'); finite(duration, 'duration');
  if (duration <= 0) throw new RangeError('Story duration must be positive.');
  const outputTime = clamp(time, 0, duration);
  const t = outputTime / duration * STORY_DURATION;
  const resolved = storyLayout(layout);
  const jumps = storyJumps(resolved);
  let selected = 0;
  for (let i = 1; i < jumps.length; i++) if (t >= jumps[i].start) selected = i;
  const actor = sampleJump(jumps[selected], t);
  actor.opacity = 1;
  actor.jumpId = jumps[selected].id;
  const typing = gate(t, 4.32, 4.52, 6.25, 6.5);
  actor.armSwing += typing * 0.34 * Math.sin((t - 4.32) * TAU * 5.5);
  actor.lean.x += typing * 0.09;
  const buttonPress = gate(t, 10.12, 10.45, 10.72, 11);
  actor.pos.y -= 0.12 * buttonPress;
  actor.bodyScale = volumeScale(actor.bodyScale.y * (1 - 0.10 * buttonPress));
  const tileImpulses = Array(6).fill(0);
  for (const jump of STORY_JUMPS) {
    if (/^dock[0-5]$/.test(jump.to)) tileImpulses[Number(jump.to.slice(-1))] += impactPulse(t, jump.end, {duration: jump.settle + 0.15});
    if (/^dock[0-5]$/.test(jump.from) && jump.prepare > 0 && t >= jump.start && t < jump.start + jump.prepare) {
      const u = (t - jump.start) / jump.prepare;
      tileImpulses[Number(jump.from.slice(-1))] += 0.15 * Math.sin(Math.PI * u) ** 2;
    }
  }
  let activeTile = -1;
  if (t < 1.2) activeTile = 0;
  else if (t < 2.8) activeTile = 1;
  else if (t >= 13.4 && t < 16) activeTile = 5;
  else if (t >= 16) activeTile = 0;
  return {
    time: outputTime, storyTime: t, duration, actor, activeTile, tileImpulses,
    terminalProgress: smooth((t - 4.4) / 1.9), typing,
    terminalImpulse: impactPulse(t, STORY_TIMING.toTerminal.end, {duration: 0.65}),
    fileOpacity: smooth((t - 7) / 0.7),
    fileImpulse: impactPulse(t, STORY_TIMING.toFile.end, {duration: 0.6}),
    buttonPress, buttonImpulse: impactPulse(t, STORY_TIMING.toButton.end, {duration: 0.6}),
    toastOpacity: gate(t, 10.85, 11.15, 13.05, 13.4),
    endTitleOpacity: smooth((t - 18.7) / 0.7),
    camera: sampleCamera(storyCameraKeyframes(resolved), t),
  };
}
