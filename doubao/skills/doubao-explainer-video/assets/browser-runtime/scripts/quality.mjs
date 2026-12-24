import fs from 'node:fs/promises';
import path from 'node:path';

export const DEFAULT_MINIMUM_SHORT_EDGE = 1080;
const invalid = (message) => {throw new Error(`[INVALID_RENDER_PROFILE] ${message}`);};

function validateProfile(profile) {
  if (!profile || typeof profile !== 'object' || Array.isArray(profile)) invalid('render-profile.json must be an object.');
  for (const key of Object.keys(profile)) if (!['mode', 'reason'].includes(key)) invalid(`Unknown render-profile field: ${key}.`);
  if (!['final', 'preview', 'custom'].includes(profile.mode)) invalid('mode must be final, preview or custom.');
  if (profile.reason !== undefined && (typeof profile.reason !== 'string' || !profile.reason.trim())) invalid('reason, when supplied, must be a nonempty string.');
  if (profile.mode === 'custom' && !profile.reason?.trim()) invalid('custom requires a nonempty reason recording the user-requested output size.');
  return {mode: profile.mode, ...(profile.reason === undefined ? {} : {reason: profile.reason.trim()})};
}

export async function readRenderProfile(root) {
  let contents;
  try {contents = await fs.readFile(path.join(root, 'render-profile.json'), 'utf8');}
  catch (error) {if (error.code === 'ENOENT') return {mode: 'final'}; throw error;}
  let profile;
  try {profile = JSON.parse(contents);} catch {invalid('render-profile.json must contain valid JSON.');}
  return validateProfile(profile);
}

export function validateRenderQuality(config, profile = {mode: 'final'}) {
  const selected = validateProfile(profile);
  for (const key of ['width', 'height']) if (!Number.isSafeInteger(config?.[key]) || config[key] < 1) invalid(`${key} must be a positive integer before quality validation.`);
  if (selected.mode === 'final' && Math.min(config.width, config.height) < DEFAULT_MINIMUM_SHORT_EDGE) {
    throw new Error(`[INSUFFICIENT_NATIVE_RESOLUTION] Final rendering requires a native short edge of at least ${DEFAULT_MINIMUM_SHORT_EDGE}px; requested ${config.width}×${config.height}. Render at the target size instead of upscaling. For an internal probe use render-profile.json {"mode":"preview"}; an explicit user-requested smaller delivery needs mode:"custom" and its reason.`);
  }
  return {...selected, width: config.width, height: config.height,
    minimumShortEdge: selected.mode === 'final' ? DEFAULT_MINIMUM_SHORT_EDGE : null,
    resolutionReady: selected.mode !== 'preview'};
}
