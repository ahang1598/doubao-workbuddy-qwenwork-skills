import path from 'node:path';

const fail = (message) => {throw new Error(`[INVALID_RENDER_CONFIG] ${message}`);};
export function validateConfig(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) fail('video-config.json must be an object.');
  const keys = ['width', 'height', 'fps', 'frames'];
  for (const key of Object.keys(value)) if (!keys.includes(key)) fail(`Unknown video-config field: ${key}.`);
  for (const key of keys) if (!Object.hasOwn(value, key)) fail(`Missing video-config field: ${key}.`);
  for (const key of ['width', 'height']) if (!Number.isSafeInteger(value[key]) || value[key] < 1 || value[key] > 8192) fail(`${key} must be an integer from 1 to 8192.`);
  if (!Number.isFinite(value.fps) || value.fps < 1 || value.fps > 240) fail('fps must be a finite number from 1 to 240.');
  if (!Number.isSafeInteger(value.frames) || value.frames < 1 || value.frames > 1000000) fail('frames must be an integer from 1 to 1000000.');
  return {...value};
}

export function parseFrameRange(value, total) {
  if (value === undefined) return {start: 0, end: total - 1, count: total};
  const match = /^(0|[1-9]\d*)-(0|[1-9]\d*)$/.exec(value);
  if (!match) fail('--frames must be START-END, with both endpoints included.');
  const start = Number(match[1]), end = Number(match[2]);
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || end < start || end >= total) fail(`Frame range must be inside 0-${total - 1}.`);
  return {start, end, count: end - start + 1};
}

export function parseArgs(args) {
  const result = {out: 'out', config: 'video-config.json', seed: 1, mp4: false, overwrite: false};
  const seen = new Set();
  for (const argument of args) {
    const match = /^--([a-z][a-z0-9-]*)(?:=(.*))?$/.exec(argument);
    if (!match || !['out', 'config', 'seed', 'frames', 'mp4', 'overwrite', 'help', 'requested-backend', 'run-id'].includes(match[1])) fail(`Unknown argument: ${argument}. Use --help.`);
    const [, key, value] = match;
    if (seen.has(key)) fail(`Duplicate --${key}.`);
    seen.add(key);
    if (['mp4', 'overwrite', 'help'].includes(key)) {
      if (value !== undefined) fail(`--${key} does not take a value.`);
      result[key] = true;
    } else {
      if (!value) fail(`--${key} requires =VALUE.`);
      result[key] = value;
    }
  }
  const seed = Number(result.seed);
  if (!Number.isSafeInteger(seed) || seed < 0 || seed > 0xffffffff) fail('--seed must be an integer from 0 to 4294967295.');
  result.seed = seed;
  if (result['requested-backend'] !== undefined && !['svg-canvas', 'p5', 'three'].includes(result['requested-backend'])) fail('--requested-backend must be svg-canvas, p5 or three.');
  if (result['run-id'] !== undefined && !/^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$/.test(result['run-id'])) fail('--run-id must be a safe identifier of at most 128 characters.');
  return result;
}

export function outputPath(root, relative) {
  if (typeof relative !== 'string' || !relative || path.isAbsolute(relative) || /[\\\u0000-\u001f]/.test(relative)) fail('--out must be a project-relative directory.');
  const parts = relative.split('/');
  if (parts.some((part) => !part || part === '.' || part === '..')) fail('--out cannot contain empty, . or .. path segments.');
  if (['src', 'scripts', 'public', 'tests', 'node_modules', '.git'].includes(parts[0])) fail('--out cannot overwrite source, dependencies or assets.');
  return path.resolve(root, relative);
}

export const frameFilename = (frame) => `frame-${String(frame).padStart(6, '0')}.png`;

// Explicit host compatibility settings; no shell parsing or browser download.
export function browserLaunchOptions(env = {}) {
  let extra = [];
  if (env.CODE_VIDEO_BROWSER_ARGS_JSON !== undefined) {
    try {extra = JSON.parse(env.CODE_VIDEO_BROWSER_ARGS_JSON);}
    catch {fail('CODE_VIDEO_BROWSER_ARGS_JSON must be a JSON array of argument strings.');}
    if (!Array.isArray(extra) || extra.length > 64 || extra.some(arg => typeof arg !== 'string' || !arg || /[\u0000\r\n]/.test(arg))) {
      fail('CODE_VIDEO_BROWSER_ARGS_JSON must contain at most 64 nonempty argument strings.');
    }
  }
  if (env.CODE_VIDEO_BROWSER_PIPE !== undefined && !['0', '1'].includes(env.CODE_VIDEO_BROWSER_PIPE)) {
    fail('CODE_VIDEO_BROWSER_PIPE must be 0 or 1.');
  }
  return {args: ['--hide-scrollbars', '--force-device-scale-factor=1', ...extra],
    pipe: env.CODE_VIDEO_BROWSER_PIPE === '1'};
}
