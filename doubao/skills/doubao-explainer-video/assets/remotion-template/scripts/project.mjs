import {createHash} from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {prepareCustomRenderers, validateJsonData} from './custom-renderers.mjs';
import {prepareCaptions, layoutCaption, frameBoundary} from '../src/captions.mjs';

const fail = (code, message) => { throw new Error(`${code}: ${message}`); };
const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const sha256 = (value) => createHash('sha256').update(value).digest('hex');
export const textHash = (text) => sha256(text.normalize('NFC').replace(/\r\n/g, '\n'));
const designTokens = JSON.parse(fs.readFileSync(new URL('../src/design-tokens.json', import.meta.url), 'utf8'));

function luminance(hex) {
  const normalized = hex.length === 4 ? '#' + [...hex.slice(1)].map((char) => char + char).join('') : hex;
  const linear = [1, 3, 5].map((offset) => parseInt(normalized.slice(offset, offset + 2), 16) / 255)
    .map((channel) => channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4);
  return linear[0] * 0.2126 + linear[1] * 0.7152 + linear[2] * 0.0722;
}

function contrast(a, b) {
  const values = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

function validateDesign(design) {
  if (isObject(design) && design.direction === 'custom') {
    object(design, ['direction', 'name', 'rationale', 'tokens'], ['direction', 'name', 'rationale'], 'design');
    string(design.name, 'design.name', 100);
    string(design.rationale, 'design.rationale', 1000);
    if (design.tokens !== undefined) {
      if (!isObject(design.tokens)) fail('INVALID_CUSTOM_DESIGN', 'design.tokens must be a JSON object.');
      validateJsonData(design.tokens, 'design.tokens');
    }
    return;
  }
  object(design, ['direction', 'background', 'palette', 'rationale'], ['direction'], 'design');
  if (!Object.hasOwn(designTokens, design.direction)) fail('INVALID_DESIGN', 'Choose editorial, blueprint, cutout or minimal; extend the renderer for a new direction.');
  if (design.background !== undefined && !['solid', 'paper', 'grid', 'shapes'].includes(design.background)) fail('INVALID_DESIGN', 'Unsupported background treatment.');
  if (design.rationale !== undefined) string(design.rationale, 'design.rationale', 500, true);
  if (design.palette !== undefined) {
    object(design.palette, ['background', 'surface', 'ink', 'secondary', 'accent', 'line'], [], 'design.palette');
    for (const [name, color] of Object.entries(design.palette)) {
      if (typeof color !== 'string' || !/^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i.test(color)) fail('INVALID_DESIGN', `design.palette.${name} must be a three- or six-digit hex color.`);
    }
  }
  const colors = {...designTokens[design.direction], ...design.palette};
  if (design.palette?.surface) colors.accentAlt = design.palette.surface;
  for (const background of design.direction === 'cutout' ? ['background', 'surface', 'accentAlt'] : ['background', 'surface']) {
    if (contrast(colors.ink, colors[background]) < 4.5 || contrast(colors.secondary, colors[background]) < 3 || contrast(colors.accent, colors[background]) < 3) {
      fail('LOW_TEXT_CONTRAST', `Body, secondary and highlighted text must remain readable against ${background}; revise the palette.`);
    }
  }
}

function object(value, allowed, required, label) {
  if (!isObject(value)) fail('INVALID_PLAN', `${label} must be an object.`);
  for (const key of Object.keys(value)) {
    if (!allowed.includes(key)) fail('INVALID_PLAN', `${label}.${key} is not supported.`);
  }
  for (const key of required) {
    if (!(key in value)) fail('INVALID_PLAN', `${label}.${key} is required.`);
  }
}

function string(value, label, max = 1000, allowEmpty = false) {
  if (typeof value !== 'string' || (!allowEmpty && !value.trim()) || value.length > max) {
    fail('INVALID_PLAN', `${label} must be ${allowEmpty ? 'a' : 'a nonempty'} string of at most ${max} characters.`);
  }
}

function number(value, label, min, max, integer = false) {
  if (!Number.isFinite(value) || value < min || value > max || (integer && !Number.isInteger(value))) {
    fail('INVALID_PLAN', `${label} must be ${integer ? 'an integer' : 'a number'} from ${min} to ${max}.`);
  }
}

function identifier(value, label) {
  if (typeof value !== 'string' || !/^[a-z][a-z0-9_-]{0,63}$/.test(value)) {
    fail('INVALID_PLAN', `${label} must be a stable lowercase identifier (letters, digits, - and _).`);
  }
}

function assetPath(value, label) {
  if (typeof value !== 'string' || !value || value.startsWith('/') || /[\\:\0?#]/.test(value) || value.split('/').includes('..')) {
    fail('INVALID_ASSET_PATH', `${label} must be a local path relative to public/, with no traversal or URL.`);
  }
}

export function validatePlan(plan) {
  object(plan, ['schemaVersion', 'title', 'footer', 'audioMode', 'music', 'video', 'font', 'scenes', 'design', 'subtitles'], ['schemaVersion', 'title', 'footer', 'audioMode', 'video', 'font', 'scenes'], 'plan');
  if (plan.subtitles != null) {
    object(plan.subtitles, ['enabled', 'reason'], ['enabled'], 'subtitles');
    if (typeof plan.subtitles.enabled !== 'boolean') fail('INVALID_SUBTITLES', 'enabled must be boolean.');
    if (!plan.subtitles.enabled && (typeof plan.subtitles.reason !== 'string' || !plan.subtitles.reason.trim()))
      fail('CAPTIONS_DISABLED_WITHOUT_REASON', "Record the user's explicit choice.");
  }
  if (plan.schemaVersion !== 1) fail('INVALID_PLAN', 'schemaVersion must be 1.');
  string(plan.title, 'title', 100);
  string(plan.footer, 'footer', 100, true);
  if (plan.design !== undefined) validateDesign(plan.design);
  if (!['silent', 'narration', 'music'].includes(plan.audioMode)) fail('INVALID_PLAN', 'audioMode must be silent, narration or music.');
  if (plan.music != null) {
    object(plan.music, ['file', 'volume', 'loop', 'fadeInSec', 'fadeOutSec'], ['file', 'volume', 'loop', 'fadeInSec', 'fadeOutSec'], 'music');
    assetPath(plan.music.file, 'music.file');
    number(plan.music.volume, 'music.volume', 0, 1);
    number(plan.music.fadeInSec, 'music.fadeInSec', 0, 60);
    number(plan.music.fadeOutSec, 'music.fadeOutSec', 0, 60);
    if (typeof plan.music.loop !== 'boolean') fail('INVALID_PLAN', 'music.loop must be a boolean.');
    if (plan.audioMode === 'silent') fail('INVALID_PLAN', 'A silent plan cannot contain music. Use audioMode=music for music-only video.');
  }
  if (plan.audioMode === 'music' && plan.music == null) fail('INVALID_PLAN', 'audioMode=music requires a music object.');
  object(plan.video, ['width', 'height', 'fps'], ['width', 'height', 'fps'], 'video');
  number(plan.video.width, 'video.width', 640, 3840, true);
  number(plan.video.height, 'video.height', 360, 2160, true);
  number(plan.video.fps, 'video.fps', 12, 60, true);
  if (plan.video.width % 2 || plan.video.height % 2) fail('INVALID_PLAN', 'H.264 output dimensions must be even.');
  object(plan.font, ['family', 'file', 'licenseFile'], ['family', 'file', 'licenseFile'], 'font');
  string(plan.font.family, 'font.family', 100);
  assetPath(plan.font.file, 'font.file');
  assetPath(plan.font.licenseFile, 'font.licenseFile');
  if (!/\.(otf|ttf|woff2?)$/i.test(plan.font.file)) fail('INVALID_PLAN', 'font.file must be an OTF, TTF, WOFF or WOFF2 file.');
  if (!Array.isArray(plan.scenes) || !plan.scenes.length || plan.scenes.length > 40) fail('INVALID_PLAN', 'Provide 1–40 scenes.');
  const ids = new Set();
  let narrated = 0;
  for (const [index, scene] of plan.scenes.entries()) {
    const label = `scenes[${index}]`;
    object(scene, ['id', 'title', 'timing', 'narration', 'captions', 'cues', 'visual', 'composition', 'motion'], ['id', 'title', 'timing', 'narration', 'visual'], label);
    identifier(scene.id, `${label}.id`);
    if (ids.has(scene.id)) fail('DUPLICATE_SCENE_ID', scene.id);
    ids.add(scene.id);
    string(scene.title, `${label}.title`, 60);
    if (scene.composition !== undefined && !['split', 'center', 'poster', 'stack'].includes(scene.composition)) fail('INVALID_COMPOSITION', `${scene.id}: unsupported scene composition.`);
    if (scene.motion !== undefined && !['reveal', 'build', 'drift'].includes(scene.motion)) fail('INVALID_MOTION', `${scene.id}: unsupported frame-driven motion.`);
    object(scene.timing, ['leadSec', 'tailSec', 'silentSec'], ['leadSec', 'tailSec'], `${label}.timing`);
    number(scene.timing.leadSec, `${label}.timing.leadSec`, 0, 5);
    number(scene.timing.tailSec, `${label}.timing.tailSec`, 0, 10);
    if (scene.narration === null) {
      number(scene.timing.silentSec, `${label}.timing.silentSec`, Number.EPSILON, 180);
      if (scene.captions !== undefined) {
        if (!Array.isArray(scene.captions) || !scene.captions.length) fail('INVALID_CAPTIONS', `${scene.id}: provide nonempty independent subtitle events.`);
        const text = scene.captions.map(item => item?.text ?? '').join('');
        prepareCaptions(text, scene.timing.silentSec, scene.captions, {independent: true});
      }
    } else {
      narrated++;
      if (scene.captions !== undefined) fail('CAPTION_SOURCE_CONFLICT', `${scene.id}: put narration-derived captions in narration.captions; independent scene.captions cannot override spoken text.`);
      object(scene.narration, ['text', 'audioFile', 'captions'], ['text', 'audioFile'], `${label}.narration`);
      string(scene.narration.text, `${label}.narration.text`, 50000);
      assetPath(scene.narration.audioFile, `${label}.narration.audioFile`);
      if ('silentSec' in scene.timing) fail('INVALID_PLAN', `${scene.id}: remove silentSec when narration is present; timing comes from the audio.`);
      if (plan.audioMode !== 'narration') fail('INVALID_PLAN', 'A narrated scene requires audioMode=narration.');
    }
    const cues = scene.cues ?? [];
    if (!Array.isArray(cues)) fail('INVALID_PLAN', `${label}.cues must be an array.`);
    const cueIds = new Set();
    let lastTime = -1;
    for (const cue of cues) {
      object(cue, ['id', 'timeSec'], ['id', 'timeSec'], `${label}.cue`);
      identifier(cue.id, `${label}.cue.id`);
      number(cue.timeSec, `${label}.cue.timeSec`, 0, 3600);
      if (cueIds.has(cue.id)) fail('DUPLICATE_CUE_ID', `${scene.id}/${cue.id}`);
      if (cue.timeSec < lastTime) fail('INVALID_CUE', `${scene.id}: cues must be ordered by timeSec.`);
      lastTime = cue.timeSec;
      cueIds.add(cue.id);
    }
    const useCue = (cue) => {
      if (cue === undefined) return;
      identifier(cue, `${label}.visual.cue`);
      if (!cueIds.has(cue)) fail('INVALID_CUE', `${scene.id}: visual references missing cue '${cue}'.`);
    };
    const visual = scene.visual;
    if (!isObject(visual)) fail('INVALID_PLAN', `${label}.visual must be an object.`);
    if (plan.design?.direction === 'custom' && visual.kind !== 'custom') fail('CUSTOM_DESIGN_REQUIRES_RENDERER', `${scene.id}: a custom design needs an authored full-frame renderer, not a preset visual.`);
    if (visual.kind === 'custom' && (scene.composition !== undefined || scene.motion !== undefined)) fail('CUSTOM_LAYOUT_IN_RENDERER', `${scene.id}: custom composition and motion belong in the authored renderer and its props, not preset fields.`);
    if (visual.kind === 'steps') {
      object(visual, ['kind', 'items'], ['kind', 'items'], `${label}.visual`);
      if (!Array.isArray(visual.items) || visual.items.length < 2 || visual.items.length > 5) fail('INVALID_PLAN', 'A steps visual needs 2–5 items.');
      for (const item of visual.items) {
        object(item, ['label', 'detail', 'cue'], ['label'], `${label}.visual.item`);
        string(item.label, `${label}.visual.item.label`, 20);
        if (item.detail !== undefined) string(item.detail, `${label}.visual.item.detail`, 50, true);
        useCue(item.cue);
      }
    } else if (visual.kind === 'curve') {
      object(visual, ['kind', 'values', 'xLabel', 'yLabel', 'dataKind', 'sourceLabel', 'cue'], ['kind', 'values', 'xLabel', 'yLabel', 'dataKind', 'sourceLabel'], `${label}.visual`);
      if (!Array.isArray(visual.values) || visual.values.length < 2 || visual.values.length > 50 || visual.values.some((n) => !Number.isFinite(n))) fail('INVALID_PLAN', 'A curve needs 2–50 finite numeric values.');
      string(visual.xLabel, 'curve.xLabel', 24);
      string(visual.yLabel, 'curve.yLabel', 24);
      string(visual.sourceLabel, 'curve.sourceLabel', 80);
      if (!['illustrative', 'provided', 'verified'].includes(visual.dataKind)) fail('INVALID_PLAN', 'curve.dataKind must describe the data source.');
      useCue(visual.cue);
    } else if (visual.kind === 'text') {
      object(visual, ['kind', 'statement', 'supporting', 'cue'], ['kind', 'statement', 'supporting'], `${label}.visual`);
      string(visual.statement, 'text.statement', 80);
      string(visual.supporting, 'text.supporting', 160, true);
      useCue(visual.cue);
    } else if (visual.kind === 'comparison') {
      object(visual, ['kind', 'left', 'right', 'conclusion', 'cue'], ['kind', 'left', 'right'], `${label}.visual`);
      for (const side of ['left', 'right']) {
        object(visual[side], ['label', 'detail', 'value'], ['label'], `${label}.visual.${side}`);
        string(visual[side].label, `${label}.visual.${side}.label`, 30);
        if (visual[side].detail !== undefined) string(visual[side].detail, `${label}.visual.${side}.detail`, 120, true);
        if (visual[side].value !== undefined) string(visual[side].value, `${label}.visual.${side}.value`, 32, true);
      }
      if (visual.conclusion !== undefined) string(visual.conclusion, `${label}.visual.conclusion`, 100, true);
      useCue(visual.cue);
    } else if (visual.kind === 'diagram') {
      object(visual, ['kind', 'arrangement', 'nodes', 'edges'], ['kind', 'nodes', 'edges'], `${label}.visual`);
      if (visual.arrangement !== undefined && !['chain', 'radial'].includes(visual.arrangement)) fail('INVALID_DIAGRAM', 'Choose a chain or radial arrangement.');
      if (!Array.isArray(visual.nodes) || visual.nodes.length < 2 || visual.nodes.length > 8) fail('INVALID_DIAGRAM', 'A diagram needs 2–8 nodes; split dense content into scenes.');
      if (!Array.isArray(visual.edges) || visual.edges.length > 16) fail('INVALID_DIAGRAM', 'A diagram supports up to 16 edges.');
      const nodeIds = new Set();
      for (const node of visual.nodes) {
        object(node, ['id', 'label', 'detail', 'cue'], ['id', 'label'], `${label}.visual.node`);
        identifier(node.id, `${label}.visual.node.id`);
        if (nodeIds.has(node.id)) fail('INVALID_DIAGRAM', `${scene.id}: duplicate node ${node.id}.`);
        nodeIds.add(node.id);
        string(node.label, `${label}.visual.node.label`, 24);
        if (node.detail !== undefined) string(node.detail, `${label}.visual.node.detail`, 80, true);
        useCue(node.cue);
      }
      for (const edge of visual.edges) {
        object(edge, ['from', 'to', 'label'], ['from', 'to'], `${label}.visual.edge`);
        if (!nodeIds.has(edge.from) || !nodeIds.has(edge.to) || edge.from === edge.to) fail('INVALID_DIAGRAM', `${scene.id}: an edge must connect two existing, distinct nodes.`);
        if (edge.label !== undefined) string(edge.label, `${label}.visual.edge.label`, 20, true);
      }
    } else if (visual.kind === 'custom') {
      object(visual, ['kind', 'renderer', 'props', 'assets'], ['kind', 'renderer', 'props'], `${label}.visual`);
      identifier(visual.renderer, `${label}.visual.renderer`);
      if (!isObject(visual.props)) fail('INVALID_CUSTOM_PROPS', `${scene.id}: custom props must be a JSON object.`);
      validateJsonData(visual.props, `${scene.id}.visual.props`);
      if (visual.assets !== undefined) {
        if (!Array.isArray(visual.assets) || visual.assets.some((asset) => typeof asset !== 'string')) fail('INVALID_CUSTOM_ASSETS', `${scene.id}: assets must list paths relative to public/.`);
        for (const asset of visual.assets) assetPath(asset, `${scene.id}.visual.assets`);
      }
    } else {
      fail('INVALID_PLAN', `${scene.id}: unsupported visual.kind '${visual.kind}'.`);
    }
  }
  if (plan.audioMode === 'narration' && !narrated) fail('INVALID_PLAN', 'audioMode=narration requires at least one narrated scene.');
  return plan;
}

function readJson(file, label) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')); }
  catch (error) { fail('INVALID_JSON', `${label}: ${error.message}`); }
}

function readPlan(root) {
  return validatePlan(readJson(path.join(root, 'video-plan.json'), 'video-plan.json'));
}

function readRegistry(root) {
  const file = path.join(root, 'audio-registry.json');
  if (!fs.existsSync(file)) return {schemaVersion: 1, scenes: {}};
  const registry = readJson(file, 'audio-registry.json');
  if (registry.schemaVersion !== 1 || !isObject(registry.scenes)) fail('INVALID_REGISTRY', 'Use schemaVersion=1 and a scenes object.');
  for (const [id, entry] of Object.entries(registry.scenes)) {
    if (!isObject(entry) || typeof entry.audioFile !== 'string' || !/^[a-f0-9]{64}$/.test(entry.audioSha256) || !/^[a-f0-9]{64}$/.test(entry.narrationSha256) || !Number.isFinite(entry.durationSec) || entry.durationSec <= 0) {
      fail('INVALID_REGISTRY', `${id}: registration is incomplete or malformed. Restore the registry or explicitly register the supplied audio again.`);
    }
  }
  return registry;
}

function resolveAsset(root, relative, code = 'MISSING_ASSET') {
  assetPath(relative, 'asset');
  const publicDir = path.join(root, 'public');
  const file = path.join(publicDir, relative);
  if (!fs.existsSync(file) || !fs.statSync(file).isFile() || fs.statSync(file).size === 0) fail(code, `Missing or empty public/${relative}.`);
  const base = fs.realpathSync(publicDir) + path.sep;
  if (!fs.realpathSync(file).startsWith(base)) fail('INVALID_ASSET_PATH', `${relative} resolves outside public/.`);
  return file;
}

const wavError = (detail) => fail('INVALID_WAV', `${detail} Normalize to a finalized PCM WAV before retrying (for example: ffmpeg -i input.wav -c:a pcm_s16le output.wav). Do not rename or re-register malformed bytes.`);

export function measureWav(buffer) {
  if (buffer.length < 12 || buffer.toString('ascii', 0, 4) !== 'RIFF' || buffer.toString('ascii', 8, 12) !== 'WAVE') wavError('Expected a finalized RIFF/WAVE file.');
  const riffSize = buffer.readUInt32LE(4);
  if (riffSize === 0xffffffff || riffSize + 8 !== buffer.length) wavError('RIFF size is incomplete, streaming, or inconsistent with the actual file.');
  let offset = 12;
  let format;
  let dataBytes = 0;
  while (offset < buffer.length) {
    if (offset + 8 > buffer.length) wavError('Truncated chunk header.');
    const name = buffer.toString('ascii', offset, offset + 4);
    const size = buffer.readUInt32LE(offset + 4);
    const start = offset + 8;
    if (size === 0xffffffff || start + size > buffer.length) wavError(`Invalid ${name} chunk length.`);
    if (name === 'fmt ') {
      if (format || size < 16) wavError('Missing, duplicate, or short format chunk.');
      let encoding = buffer.readUInt16LE(start);
      const channels = buffer.readUInt16LE(start + 2);
      const sampleRate = buffer.readUInt32LE(start + 4);
      const byteRate = buffer.readUInt32LE(start + 8);
      const blockAlign = buffer.readUInt16LE(start + 12);
      const bits = buffer.readUInt16LE(start + 14);
      if (encoding === 0xfffe) {
        if (size < 40 || buffer.readUInt16LE(start + 16) < 22) wavError('Invalid extensible WAV format.');
        const suffix = buffer.subarray(start + 28, start + 40).toString('hex');
        if (suffix !== '00001000800000aa00389b71') wavError('Unsupported extensible WAV subtype.');
        encoding = buffer.readUInt32LE(start + 24);
      }
      if (![1, 3].includes(encoding)) wavError('Only uncompressed PCM or IEEE float WAV is supported.');
      if (!channels || !sampleRate || !blockAlign || ![8, 16, 24, 32, 64].includes(bits)) wavError('Invalid audio format values.');
      if (encoding === 3 && ![32, 64].includes(bits)) wavError('Invalid IEEE float sample width.');
      if (blockAlign !== channels * (bits / 8) || byteRate !== sampleRate * blockAlign) wavError('Sample format and byte rate disagree.');
      format = {channels, sampleRate, blockAlign, byteRate};
    }
    if (name === 'data') dataBytes += size;
    offset = start + size + (size % 2);
    if (offset > buffer.length) wavError('Missing chunk padding byte.');
  }
  if (!format || !dataBytes || dataBytes % format.blockAlign) wavError('No complete, nonempty audio sample data.');
  return {format: 'wav', durationSec: dataBytes / format.byteRate, sampleRate: format.sampleRate, channels: format.channels, sampleFrames: dataBytes / format.blockAlign};
}

export function measureAudio(file, {ffprobe = process.env.FFPROBE_PATH || 'ffprobe'} = {}) {
  if (path.extname(file).toLowerCase() === '.wav') return measureWav(fs.readFileSync(file));
  if (!['.mp3', '.m4a', '.aac', '.flac', '.ogg'].includes(path.extname(file).toLowerCase())) fail('UNSUPPORTED_AUDIO', 'Use a finalized PCM WAV, or MP3/M4A/AAC/FLAC/OGG with ffprobe available.');
  const probe = spawnSync(ffprobe, ['-v', 'error', '-select_streams', 'a:0', '-show_entries', 'stream=duration,sample_rate,channels:format=duration', '-of', 'json', file], {encoding: 'utf8', timeout: 30000});
  if (probe.error?.code === 'ENOENT') fail('FFPROBE_REQUIRED', 'This audio format needs ffprobe. Install it, set FFPROBE_PATH, or supply a finalized PCM WAV (no ffprobe required).');
  if (probe.error || probe.status !== 0) fail('INVALID_AUDIO', `ffprobe failed: ${probe.error?.message || probe.stderr?.trim() || 'unknown error'}`);
  let metadata;
  try { metadata = JSON.parse(probe.stdout); } catch { fail('INVALID_AUDIO', 'ffprobe returned invalid JSON.'); }
  const stream = metadata.streams?.[0];
  const durationSec = [stream?.duration, metadata.format?.duration].map(Number).find((duration) => Number.isFinite(duration) && duration > 0);
  if (!stream || !Number.isFinite(durationSec) || durationSec <= 0) fail('INVALID_AUDIO', 'No usable audio stream or duration.');
  return {format: path.extname(file).slice(1).toLowerCase(), durationSec, sampleRate: Number(stream.sample_rate) || null, channels: Number(stream.channels) || null};
}

export function registerAudio(root, sceneId) {
  const plan = readPlan(root);
  const scene = plan.scenes.find((item) => item.id === sceneId);
  if (!scene?.narration) fail('INVALID_SCENE', `Scene '${sceneId}' must exist and have narration.text/audioFile.`);
  const file = resolveAsset(root, scene.narration.audioFile);
  const audioSha256 = sha256(fs.readFileSync(file));
  const narrationSha256 = textHash(scene.narration.text);
  const registry = readRegistry(root);
  const stale = Object.values(registry.scenes).some((entry) => entry.audioSha256 === audioSha256 && entry.narrationSha256 !== narrationSha256);
  if (stale) fail('UNCHANGED_AUDIO_FOR_NEW_TEXT', 'Narration changed but these audio bytes are already registered to different text. Generate or supply replacement audio before registering.');
  const metadata = measureAudio(file);
  registry.scenes[sceneId] = {audioFile: scene.narration.audioFile, narrationSha256, audioSha256, ...metadata};
  fs.writeFileSync(path.join(root, 'audio-registry.json'), JSON.stringify(registry, null, 2) + '\n');
  return registry.scenes[sceneId];
}

function writeGeneratedIfChanged(file, content) {
  try {
    if (fs.readFileSync(file, 'utf8') === content) return;
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
  }
  fs.writeFileSync(file, content);
}

export function prepareProject(root, {write = true} = {}) {
  const plan = readPlan(root);
  const custom = prepareCustomRenderers(root, plan);
  const fontFile = resolveAsset(root, plan.font.file, 'MISSING_FONT');
  const fontDescriptor = fs.openSync(fontFile, 'r');
  const fontHeader = Buffer.alloc(4);
  let signature;
  try {
    const bytesRead = fs.readSync(fontDescriptor, fontHeader, 0, 4, 0);
    signature = fontHeader.subarray(0, bytesRead).toString('hex');
  } finally {
    fs.closeSync(fontDescriptor);
  }
  if (!['4f54544f', '00010000', '774f4646', '774f4632', '74727565'].includes(signature)) fail('INVALID_FONT', `${plan.font.file} is not a recognized local font file.`);
  resolveAsset(root, plan.font.licenseFile, 'MISSING_FONT_LICENSE');
  const registry = readRegistry(root);
  const fps = plan.video.fps;
  let cursor = 0;
  const scenes = plan.scenes.map((scene, index) => {
    let contentSec = scene.timing.silentSec;
    let audioFile = null;
    if (scene.narration) {
      const entry = Object.hasOwn(registry.scenes, scene.id) ? registry.scenes[scene.id] : undefined;
      if (!entry) fail('AUDIO_NOT_REGISTERED', `${scene.id}: after generating new TTS, run npm run register-audio -- --scene=${scene.id}.`);
      if (entry.narrationSha256 !== textHash(scene.narration.text)) fail('STALE_NARRATION', `${scene.id}: narration changed. Generate replacement TTS, then explicitly register it.`);
      if (entry.audioFile !== scene.narration.audioFile) fail('STALE_AUDIO', `${scene.id}: audioFile changed. Register the replacement explicitly.`);
      const file = resolveAsset(root, scene.narration.audioFile);
      if (entry.audioSha256 !== sha256(fs.readFileSync(file))) fail('STALE_AUDIO', `${scene.id}: audio bytes changed. Register the replacement explicitly.`);
      const actual = measureAudio(file);
      if (!Number.isFinite(entry.durationSec) || Math.abs(actual.durationSec - entry.durationSec) > 0.000001) fail('INVALID_AUDIO_METADATA', `${scene.id}: registered duration disagrees with actual media. Register again after investigating.`);
      contentSec = actual.durationSec;
      audioFile = scene.narration.audioFile;
    }
    const leadFrames = Math.round(scene.timing.leadSec * fps);
    const contentFrames = Math.max(1, Math.ceil(contentSec * fps));
    const tailFrames = Math.round(scene.timing.tailSec * fps);
    const durationInFrames = leadFrames + contentFrames + tailFrames;
    const cueFrames = {};
    for (const cue of scene.cues ?? []) {
      if (cue.timeSec >= contentSec) fail('INVALID_CUE', `${scene.id}/${cue.id}: timeSec must be inside the ${contentSec.toFixed(3)}s content/audio segment, not lead or tail.`);
      cueFrames[cue.id] = leadFrames + Math.min(contentFrames - 1, Math.round(cue.timeSec * fps));
    }
    const captions = plan.subtitles?.enabled === false ? [] : scene.narration
      ? prepareCaptions(scene.narration.text, contentSec, scene.narration.captions)
      : scene.captions ? prepareCaptions(scene.captions.map(item => item.text).join(''), contentSec,
        scene.captions, {independent: true}) : [];
    const captionFrames = captions.map(item => ({
      ...item, layout: layoutCaption(item.text, plan.video),
      startFrame: leadFrames + frameBoundary(item.startSec, fps),
      endFrame: leadFrames + Math.min(contentFrames, frameBoundary(item.endSec, fps)),
    }));
    if (captionFrames.some(item => item.startFrame >= item.endFrame)) fail('CAPTION_TOO_SHORT', 'Caption interval is shorter than one video frame.');
    const result = {...scene, index, totalScenes: plan.scenes.length, startFrame: cursor, durationInFrames, leadFrames, contentFrames, tailFrames, contentSec, audioFile, cueFrames, captionFrames};
    cursor += durationInFrames;
    return result;
  });
  let music = null;
  if (plan.music) {
    const file = resolveAsset(root, plan.music.file, 'MISSING_MUSIC');
    const measured = measureAudio(file);
    const playbackFrames = plan.music.loop ? cursor : Math.min(cursor, Math.ceil(measured.durationSec * fps));
    const fadeInFrames = Math.round(plan.music.fadeInSec * fps);
    const fadeOutFrames = Math.round(plan.music.fadeOutSec * fps);
    if (fadeInFrames + fadeOutFrames > playbackFrames) fail('INVALID_MUSIC_FADE', 'Music fade-in plus fade-out must fit inside its actual playback length.');
    music = {...plan.music, durationSec: measured.durationSec, audioSha256: sha256(fs.readFileSync(file)), playbackFrames, fadeInFrames, fadeOutFrames};
  }
  const prepared = {schemaVersion: 1, title: plan.title, footer: plan.footer, design: plan.design ?? {direction: 'editorial'}, audioMode: plan.audioMode, music, video: plan.video, font: plan.font, durationInFrames: cursor, durationSec: cursor / fps, scenes};
  if (write) {
    const output = path.join(root, 'src', 'generated');
    fs.mkdirSync(output, {recursive: true});
    writeGeneratedIfChanged(path.join(output, 'timeline.json'), JSON.stringify(prepared, null, 2) + '\n');
    writeGeneratedIfChanged(path.join(output, 'custom-renderers.ts'), custom.source);
  }
  return prepared;
}
