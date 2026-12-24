#!/usr/bin/env node
/** Optional PNG exporter. Dependencies belong to the selected native-canvas project. */
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {drawPromoSample, drawCodeIntro, drawOutro, SAMPLE_TIMELINE, DEFAULT_FONT} from './index.mjs';

const args = process.argv.slice(2);
const allowed = new Set(['--out', '--width', '--height', '--fps', '--frames', '--help']);
const config = {out: 'out/promo-canvas', width: 1280, height: 720, fps: 30, frames: false};
for (let i = 0; i < args.length; i++) {
  const arg = args[i];
  if (!allowed.has(arg)) throw new Error(`Unknown option: ${arg}`);
  if (arg === '--help') {
    console.log('node example-native.mjs --out DIR [--width 1280 --height 720 --fps 30] [--frames]\nDefault: representative PNGs. --frames: also export all 8 seconds. No audio or MP4 is produced.\nPROMO_CANVAS_MODULE may point to an existing @napi-rs/canvas index.js; PROMO_FONT may override the bundled font path.');
    process.exit(0);
  }
  if (arg === '--frames') config.frames = true;
  else {
    const value = args[++i];
    if (!value || value.startsWith('--')) throw new Error(`Missing value for ${arg}`);
    config[arg.slice(2)] = arg === '--out' ? value : Number(value);
  }
}
for (const key of ['width', 'height', 'fps']) if (!Number.isSafeInteger(config[key]) || config[key] <= 0) throw new Error(`${key} must be a positive integer.`);
const require = createRequire(import.meta.url);
const canvasPath = process.env.PROMO_CANVAS_MODULE || require.resolve('@napi-rs/canvas');
const {createCanvas, GlobalFonts} = await import(pathToFileURL(canvasPath).href);
const fontPath = process.env.PROMO_FONT || fileURLToPath(new URL('../../remotion-template/public/fonts/NotoSansSC-Regular.otf', import.meta.url));
if (!GlobalFonts.registerFromPath(fontPath, DEFAULT_FONT)) throw new Error(`Cannot register bundled font: ${fontPath}`);
const canvas = createCanvas(config.width, config.height), ctx = canvas.getContext('2d');
fs.mkdirSync(config.out, {recursive: true});
const render = (draw, time, name) => {
  draw(ctx, {...config, time, fontFamily: DEFAULT_FONT});
  fs.writeFileSync(path.join(config.out, name), canvas.toBuffer('image/png'));
};
for (const time of [0.6, 1.38, 2.5, 3.55, 4.55, 5.3, 6.5, 7.5]) render(drawPromoSample, time, `sample-${time.toFixed(2)}.png`);
render(drawCodeIntro, 1.8, 'code-intro.png');
render(drawOutro, 1.7, 'outro.png');
if (config.frames) {
  const dir = path.join(config.out, 'frames'); fs.mkdirSync(dir, {recursive: true});
  for (let n = 0; n < config.fps * 8; n++) render(drawPromoSample, n / config.fps, `frames/frame-${String(n).padStart(6, '0')}.png`);
}
fs.writeFileSync(path.join(config.out, 'canvas-manifest.json'), JSON.stringify({
  schemaVersion: 1, width: config.width, height: config.height, fps: config.fps,
  duration: 8, frames: config.frames ? config.fps * 8 : null,
  pattern: config.frames ? 'frames/frame-%06d.png' : null, startNumber: 0,
  source: 'assets/promo-showcase/canvas/sample.mjs', timeline: SAMPLE_TIMELINE,
  audioMode: 'silent-internal-visual-review', font: 'bundled NotoSansSC-Regular.otf',
}, null, 2) + '\n');
console.log(`Wrote ${config.frames ? config.fps * 8 + 10 : 10} PNGs to ${path.resolve(config.out)}. This is an internal visual sample, with no audio.`);
