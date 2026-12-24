import fs from 'node:fs';
import path from 'node:path';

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
    minimumShortEdge: profile.mode === 'final' ? 1080 : null, resolutionReady: profile.mode !== 'preview'};
}

export function protectFinalFromPreview(root, profile) {
  if (profile.mode !== 'preview' || !fs.existsSync(path.join(root, 'out/video.mp4'))) return;
  let previous;
  try {previous = JSON.parse(fs.readFileSync(path.join(root, 'out/render-result.json'), 'utf8'));} catch {}
  if (previous?.renderProfile?.mode !== 'preview') throw new Error('PREVIEW_WOULD_REPLACE_FINAL: use a separate preview project directory.');
}
