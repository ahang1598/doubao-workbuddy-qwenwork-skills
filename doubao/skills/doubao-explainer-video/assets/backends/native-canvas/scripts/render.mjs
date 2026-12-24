#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {drawFrame} from '../scene.mjs';
import {readRenderProfile, validateRenderQuality, protectFinalFromPreview} from './quality.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));

export function validateConfig(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)
      || Object.keys(data).sort().join(',') !== 'fps,frames,height,width') {
    throw new Error('INVALID_CONFIG: expected exactly width, height, fps, frames.');
  }
  for (const [key, value] of Object.entries(data)) {
    if (!Number.isSafeInteger(value) || value <= 0) throw new Error(`INVALID_CONFIG: ${key} must be a positive safe integer.`);
  }
  if (data.width % 2 || data.height % 2) throw new Error('INVALID_CONFIG: H.264 yuv420p dimensions must be even.');
  return data;
}

function command(executable, args) {
  const result = spawnSync(executable, args, {cwd: root, stdio: 'inherit'});
  if (result.error) throw new Error(`DEPENDENCY_OR_EXECUTION_FAILED: ${executable}: ${result.error.message}`);
  if (result.status !== 0) throw new Error(`COMMAND_FAILED: ${executable} exited ${result.status ?? result.signal}.`);
}

export async function run(argv = process.argv.slice(2)) {
  if (argv.includes('--help') || argv.includes('-h')) {
    console.log('Usage: node scripts/render.mjs [--frames-only]\nDefault: Canvas PNG frames + Python/PyAV MP4 + actual ffprobe verification.\n--frames-only: PNG sequence and manifest only; no Python/PyAV/ffprobe required.\nEnvironment: PYTHON, FFPROBE_PATH.');
    return;
  }
  if (argv.some((arg) => arg !== '--frames-only') || argv.length > 1) throw new Error('INVALID_OPTIONS: only --frames-only is supported.');
  const framesOnly = argv.includes('--frames-only');
  const settings = validateConfig(JSON.parse(fs.readFileSync(path.join(root, 'video-config.json'), 'utf8')));
  const profile = readRenderProfile(root);
  const quality = validateRenderQuality(settings, profile);
  protectFinalFromPreview(root, profile);
  const font = path.join(root, 'public/fonts/NotoSansSC-Regular.otf');
  if (!fs.existsSync(font) || fs.statSync(font).size === 0) throw new Error('MISSING_FONT: initialize this route with public/fonts/NotoSansSC-Regular.otf and OFL.txt.');
  let canvasPackage;
  try {canvasPackage = await import('@napi-rs/canvas');}
  catch (error) {throw new Error(`CANVAS_UNAVAILABLE: install this route's package.json dependencies for your Node/platform. ${error.message}`);}
  const {createCanvas, GlobalFonts} = canvasPackage;
  if (!GlobalFonts.registerFromPath(font, 'CodeVideo')) throw new Error('FONT_LOAD_FAILED: bundled Noto Sans SC could not be registered.');
  const python = process.env.PYTHON || 'python3';
  if (!framesOnly) command(python, [path.join(root, 'scripts/encode.py'), '--check']);
  const out = path.join(root, 'out');
  fs.mkdirSync(out, {recursive: true});
  const staging = fs.mkdtempSync(path.join(out, '.frames-'));
  const framesDir = path.join(out, 'frames');
  try {
    const canvas = createCanvas(settings.width, settings.height);
    const ctx = canvas.getContext('2d');
    for (let frame = 0; frame < settings.frames; frame++) {
      ctx.resetTransform();
      ctx.clearRect(0, 0, settings.width, settings.height);
      drawFrame(ctx, {...settings, frame});
      const png = canvas.toBuffer('image/png');
      if (!png.length) throw new Error(`EMPTY_FRAME: ${frame}`);
      fs.writeFileSync(path.join(staging, `frame-${String(frame).padStart(6, '0')}.png`), png);
    }
    const manifest = {schemaVersion: 1, backend: 'native-canvas', ...settings,
      pattern: 'frame-%06d.png', startNumber: 0, audioMode: 'silent', renderProfile: quality,
      sourceFrameSizeVerified: true, artifactRole: 'visual-only', deliveryStage: 'intermediate', deliveryReady: false};
    fs.writeFileSync(path.join(staging, 'frames-manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
    // out/frames is a generated artifact directory owned by this runner.
    fs.rmSync(framesDir, {recursive: true, force: true});
    fs.renameSync(staging, framesDir);
  } finally {fs.rmSync(staging, {recursive: true, force: true});}
  if (framesOnly) {
    const receipt = {schemaVersion: 1, backend: 'native-canvas', status: 'frames-only',
      output: 'out/frames/frames-manifest.json', expected: settings,
      framesRendered: settings.frames, metadataVerified: false, audioMode: 'silent',
      renderProfile: quality, resolutionReady: quality.resolutionReady, deliveryReady: false,
      artifactRole: 'visual-only', deliveryStage: 'intermediate', renderSucceeded: true, sourceFrameSizeVerified: true};
    fs.writeFileSync(path.join(out, 'render-result.json'), JSON.stringify(receipt, null, 2) + '\n');
    console.log(`Wrote ${settings.frames} PNG frames and out/frames/frames-manifest.json. No video was encoded.`);
    return receipt;
  }
  command(python, [path.join(root, 'scripts/encode.py')]);
  return JSON.parse(fs.readFileSync(path.join(out, 'render-result.json'), 'utf8'));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  run().catch((error) => {console.error(error.message); process.exitCode = 1;});
}
