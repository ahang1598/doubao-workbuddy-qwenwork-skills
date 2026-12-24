import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';

export function validateRenderProfile(profile) {
  if (!profile || typeof profile !== 'object' || Array.isArray(profile)
      || Object.keys(profile).some(key => !['mode', 'reason'].includes(key))
      || !['final', 'preview', 'custom'].includes(profile.mode)
      || (profile.reason !== undefined && (typeof profile.reason !== 'string' || !profile.reason.trim()))
      || (profile.mode === 'custom' && !profile.reason?.trim())) {
    throw new Error('INVALID_RENDER_PROFILE: use {mode:"final"|"preview"|"custom",reason?:string}; custom requires the user\'s explicit size request.');
  }
  return {mode: profile.mode, ...(profile.reason === undefined ? {} : {reason: profile.reason.trim()})};
}

export function readRenderProfile(root) {
  const file = path.join(root, 'render-profile.json');
  return validateRenderProfile(fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, 'utf8')) : {mode: 'final'});
}

export function validateRenderQuality(config, profile) {
  validateRenderProfile(profile);
  if (![config.width, config.height].every(n => Number.isSafeInteger(n) && n > 0 && n % 2 === 0)) {
    throw new Error('INVALID_RENDER_DIMENSIONS: width and height must be positive even integers.');
  }
  if (profile.mode === 'final' && Math.min(config.width, config.height) < 1080) {
    throw new Error('FINAL_RESOLUTION_TOO_LOW: render natively with a short edge of at least 1080 pixels; use a separate preview project for low-resolution tests, or custom with an explicit user size request.');
  }
  return {...validateRenderProfile(profile), width: config.width, height: config.height,
    minimumShortEdge: profile.mode === 'final' ? 1080 : null, deliveryReady: false};
}

export function protectFinalFromPreview(root, profile) {
  if (profile.mode !== 'preview' || !fs.existsSync(path.join(root, 'out/video.mp4'))) return;
  let previous;
  try {previous = JSON.parse(fs.readFileSync(path.join(root, 'out/render-result.json'), 'utf8'));} catch {}
  if (previous?.renderProfile?.mode !== 'preview') throw new Error('PREVIEW_WOULD_REPLACE_FINAL: use a separate preview project directory.');
}

export function probeRenderOutput(root, target, expected, {run = spawnSync} = {}) {
  if (!fs.existsSync(target) || !fs.statSync(target).isFile() || fs.statSync(target).size === 0) {
    throw new Error('RENDER_OUTPUT_MISSING: renderer did not produce a nonempty video.');
  }
  const result = run(process.env.FFPROBE_PATH || 'ffprobe', ['-v', 'error', '-count_frames',
    '-show_entries', 'stream=codec_type,width,height,avg_frame_rate,nb_read_frames:format=duration', '-of', 'json', target],
  {cwd: root, encoding: 'utf8', timeout: 120000});
  if (result.error || result.status !== 0) throw new Error(`FFPROBE_REQUIRED: actual output verification failed; install ffprobe or set FFPROBE_PATH. ${result.error?.message || result.stderr || ''}`);
  let data;
  try {data = JSON.parse(result.stdout);} catch {throw new Error('MEDIA_VERIFICATION_FAILED: invalid ffprobe output.');}
  const videos = data.streams?.filter(s => s.codec_type === 'video') ?? [];
  if (videos.length !== 1) throw new Error('MEDIA_VERIFICATION_FAILED: expected one video stream.');
  const s = videos[0], rate = String(s.avg_frame_rate).split('/').map(Number);
  const actual = {width: s.width, height: s.height, fps: rate.length === 2 ? rate[0] / rate[1] : rate[0],
    frames: Number(s.nb_read_frames), durationSec: Number(data.format?.duration),
    audioStreams: data.streams.filter(item => item.codec_type === 'audio').length};
  if (actual.width !== expected.width || actual.height !== expected.height
      || !Number.isFinite(actual.fps) || actual.fps <= 0 || !Number.isSafeInteger(actual.frames) || actual.frames <= 0
      || !Number.isFinite(actual.durationSec) || actual.durationSec <= 0
      || (expected.fps !== undefined && Math.abs(actual.fps - expected.fps) > 0.00001)
      || (expected.frames !== undefined && actual.frames !== expected.frames)) {
    throw new Error(`MEDIA_VERIFICATION_FAILED: expected ${JSON.stringify(expected)}; actual ${JSON.stringify(actual)}.`);
  }
  return actual;
}
