import path from 'node:path';
import fs from 'node:fs';
import {validateRenderQuality} from './render-quality.mjs';

const fail = (message) => {throw new Error(`INVALID_RENDER_OPTIONS: ${message}`);};
const valueOptions = new Set(['profile', 'scene', 'frames', 'context-frames', 'concurrency', 'output']);

export function parseRenderOptions(argv) {
  const result = {profile: 'final'};
  const seen = new Set();
  for (let i = 0; i < argv.length; i++) {
    const argument = argv[i];
    if (argument === '--help' || argument === '-h') {result.help = true; continue;}
    if (argument === '--dry-run') {result.dryRun = true; continue;}
    if (argument === '--visual-only') {result.visualOnly = true; continue;}
    const match = /^--([a-z-]+)(?:=(.*))?$/.exec(argument);
    if (!match || !valueOptions.has(match[1])) fail(`Unknown option '${argument}'. Use --help; advanced native CLI options remain available through npm run render.`);
    const key = match[1];
    if (seen.has(key)) fail(`Duplicate --${key}.`);
    seen.add(key);
    let value = match[2];
    if (value === undefined) value = argv[++i];
    if (!value || value.startsWith('--')) fail(`--${key} needs a value.`);
    result[key] = value;
  }
  if (!['preview', 'final'].includes(result.profile)) fail('--profile must be preview or final.');
  if (result.scene && result.frames) fail('Choose --scene or --frames, not both.');
  if (result['context-frames'] !== undefined) {
    const value = result['context-frames'];
    if (!result.scene || !/^\d+$/.test(value) || !Number.isSafeInteger(Number(value))) fail('--context-frames needs --scene and a nonnegative integer.');
    result.contextFrames = Number(value);
    delete result['context-frames'];
  }
  if (result.concurrency !== undefined) {
    if (!/^[1-9]\d*$/.test(result.concurrency) || !Number.isSafeInteger(Number(result.concurrency))) fail('--concurrency must be a positive integer.');
    result.concurrency = Number(result.concurrency);
  }
  return result;
}

function canonicalDestination(file) {
  let current = path.resolve(file);
  const tail = [];
  while (!fs.existsSync(current) && path.dirname(current) !== current) {
    tail.unshift(path.basename(current));
    current = path.dirname(current);
  }
  try {current = fs.realpathSync(current);} catch { /* Use the absolute lexical path. */ }
  // Conservatively reserve case variants on every platform; on default macOS
  // and Windows volumes they are the same destination.
  return path.join(current, ...tail).normalize('NFC').toLowerCase();
}

export function assertSeparateOutput(root, profile, partial, output, visualOnly = false) {
  if (profile !== 'preview' && !partial && !visualOnly) return;
  const target = path.resolve(root, output), final = path.resolve(root, 'out/video.mp4');
  let sameFile = false;
  try {
    const a = fs.statSync(target), b = fs.statSync(final);
    sameFile = a.dev === b.dev && a.ino === b.ino;
  } catch { /* A future destination is checked by its canonical path. */ }
  if (sameFile || canonicalDestination(target) === canonicalDestination(final)) fail('A preview, partial, or visual-only render cannot replace out/video.mp4, including path aliases.');
}

// Scaling the rendered output leaves composition dimensions, layout, FPS and
// cue timing intact. Avoid odd H.264 output sizes instead of changing the plan.
export function previewScale(width, height) {
  if (Math.max(width, height) <= 1280) return 1;
  for (const scale of [0.5, 1 / 3, 0.25]) {
    const w = Math.round(width * scale), h = Math.round(height * scale);
    if (w >= 2 && h >= 2 && w % 2 === 0 && h % 2 === 0 && Math.max(w, h) <= 1280) return scale;
  }
  return 1;
}

export function buildRenderJob(prepared, options = {}) {
  const renderProfile = options.renderProfile ?? {mode: options.profile ?? 'final'};
  const profile = renderProfile.mode;
  if (!['preview', 'final', 'custom'].includes(profile)) fail('Invalid profile.');
  const total = prepared.durationInFrames;
  const {width, height, fps} = prepared.video;
  const quality = validateRenderQuality({width, height}, renderProfile);
  if (!Number.isSafeInteger(total) || total < 1 || ![width, height, fps].every((n) => Number.isFinite(n) && n > 0)) fail('Prepare a valid timeline first.');
  if (options.scene && options.frames) fail('Choose --scene or --frames.');
  const contextFrames = options.contextFrames ?? 0;
  if (!Number.isSafeInteger(contextFrames) || contextFrames < 0 || (options.contextFrames !== undefined && !options.scene)) fail('Context frames require a scene and a nonnegative integer.');
  let from = 0, to = total - 1, selection = null;
  if (options.scene) {
    const scene = prepared.scenes.find((item) => item.id === options.scene);
    if (!scene) fail(`Unknown scene '${options.scene}'.`);
    from = Math.max(0, scene.startFrame - contextFrames);
    to = Math.min(total - 1, scene.startFrame + scene.durationInFrames - 1 + contextFrames);
    selection = `scene-${scene.id}${contextFrames ? `-context-${contextFrames}` : ''}`;
  } else if (options.frames) {
    const match = /^(\d+)-(\d+)$/.exec(options.frames);
    if (!match) fail('--frames must be an inclusive range such as 0-179.');
    from = Number(match[1]); to = Number(match[2]);
    selection = `frames-${from}-${to}`;
  }
  if (![from, to].every(Number.isSafeInteger) || from < 0 || to < from || to >= total) fail(`Frame range must lie inside 0-${total - 1}.`);
  const partial = from !== 0 || to !== total - 1;
  const name = [options.visualOnly ? 'visual-only' : profile === 'preview' ? 'preview' : selection ? 'render' : 'video', selection].filter(Boolean).join('-');
  const output = options.output ?? `out/${name}.mp4`;
  if (typeof output !== 'string' || !output.toLowerCase().endsWith('.mp4')) fail('--output must name an MP4 file.');
  assertSeparateOutput(process.cwd(), profile, partial, output, options.visualOnly);
  const scale = profile === 'preview' ? previewScale(width, height) : 1;
  const args = ['render', 'src/index.ts', 'CodeVideo', output, '--codec=h264', '--audio-codec=aac'];
  if (selection) args.push(`--frames=${from}-${to}`);
  if (profile === 'preview') args.push(`--scale=${scale}`, '--image-format=jpeg', '--jpeg-quality=80', '--x264-preset=ultrafast', '--crf=28');
  else args.push('--scale=1', '--image-format=png', '--crf=18');
  if (options.concurrency !== undefined) {
    if (!Number.isSafeInteger(options.concurrency) || options.concurrency < 1) fail('Invalid concurrency.');
    args.push(`--concurrency=${options.concurrency}`);
  }
  return {
    profile, renderProfile: {...quality, width: Math.round(width * scale), height: Math.round(height * scale)},
    deliveryReady: false, visualOnly: Boolean(options.visualOnly),
    partial, from, to, contextFrames, frames: to - from + 1, durationSec: (to - from + 1) / fps,
    composition: {width, height, fps, totalFrames: total},
    expectedOutput: {width: Math.round(width * scale), height: Math.round(height * scale), fps},
    scale, output, args,
    pixelWorkRatio: (to - from + 1) / total * scale * scale,
  };
}

// Preserve advanced Remotion options while giving output/size/quality options
// one unambiguous meaning. Never hide a scaled draft behind the final filename.
export function buildNativeRenderJob(root, prepared, argv, renderProfile) {
  const names = new Set(['output', 'width', 'height', 'scale', 'frames', 'image-format', 'codec', 'crf', 'fps', 'every-nth-frame']);
  const values = {}, forwarded = [];
  const visualOnly = argv.includes('--visual-only');
  for (let index = 0; index < argv.length; index++) {
    const arg = argv[index];
    if (arg === '--visual-only') continue;
    if (arg.startsWith('--visual-only=')) fail('--visual-only takes no value.');
    const match = /^(?:--([a-z-]+)|(-o))(?:=(.*))?$/.exec(arg);
    const name = match?.[2] ? 'output' : match?.[1];
    if (!names.has(name)) {forwarded.push(arg); continue;}
    if (values[name] !== undefined) fail(`Duplicate --${name}.`);
    const value = match[3] ?? argv[++index];
    if (value === undefined || value.startsWith('--')) fail(`--${name} needs a value.`);
    values[name] = value;
    if (name !== 'output') forwarded.push(`--${name}=${value}`);
  }
  const width = values.width === undefined ? prepared.video.width : Number(values.width);
  const height = values.height === undefined ? prepared.video.height : Number(values.height);
  const scale = values.scale === undefined ? 1 : Number(values.scale);
  if (!Number.isFinite(scale) || scale <= 0) fail('--scale must be positive.');
  if (renderProfile.mode === 'final' && scale !== 1) fail('Final renders require --scale=1; use render:preview for drafts or custom with an explicit size request.');
  if (renderProfile.mode !== 'preview' && ((values['image-format'] && values['image-format'] !== 'png')
      || (values.codec && values.codec !== 'h264') || (values.crf !== undefined && (!/^\d+$/.test(values.crf) || Number(values.crf) > 18)))) {
    fail('Delivery requires PNG source frames, H.264, and CRF 18 or lower; preview may use faster settings.');
  }
  const expectedOutput = {width: Math.round(width * scale), height: Math.round(height * scale),
    fps: values.fps === undefined ? prepared.video.fps : Number(values.fps)};
  const quality = validateRenderQuality(expectedOutput, renderProfile);
  let from = 0, to = prepared.durationInFrames - 1;
  if (values.frames !== undefined) {
    const match = /^(\d+)(?:-(\d+))?$/.exec(values.frames);
    if (!match) fail('--frames must be one frame or an inclusive range.');
    from = Number(match[1]); to = Number(match[2] ?? match[1]);
    if (from > to || to >= prepared.durationInFrames) fail('Frame range exceeds the prepared timeline.');
  }
  const partial = from !== 0 || to !== prepared.durationInFrames - 1 || values['every-nth-frame'] !== undefined;
  const output = values.output ?? (visualOnly ? `out/visual-only${partial ? `-frames-${from}-${to}` : ''}.mp4` : renderProfile.mode === 'preview' ? 'out/preview.mp4' : partial ? `out/render-frames-${from}-${to}.mp4` : 'out/video.mp4');
  if (!output.toLowerCase().endsWith('.mp4')) fail('--output must name an MP4 file.');
  assertSeparateOutput(root, renderProfile.mode, partial, output, visualOnly);
  if (values['every-nth-frame'] === undefined) expectedOutput.frames = to - from + 1;
  const args = ['render', 'src/index.ts', 'CodeVideo', output, '--audio-codec=aac'];
  for (const [key, value] of [['codec', 'h264'], ['scale', '1'], ['image-format', 'png'], ['crf', '18']]) {
    if (values[key] === undefined) args.push(`--${key}=${value}`);
  }
  args.push(...forwarded);
  return {args, output, expectedOutput, renderProfile: quality, partial, from, to, visualOnly,
    deliveryReady: false, scale, sourceComposition: {width, height}};
}
