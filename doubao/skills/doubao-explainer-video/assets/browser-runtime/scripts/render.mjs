import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {validateConfig, parseFrameRange, parseArgs, outputPath, frameFilename, browserLaunchOptions} from './config.mjs';
import {buildProject, fingerprintProject, mimeType, renderHtml, sha256} from './build.mjs';
import {watchPageErrors} from './page-errors.mjs';
import {createFrameReceipt} from './receipt.mjs';
import {readRenderProfile, validateRenderQuality} from './quality.mjs';

const root = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const help = `Independent browser video renderer (no Remotion).
  npm run render -- [--frames=0-47] [--out=out] [--seed=1] [--overwrite] [--mp4]
  Coordination: --requested-backend=svg-canvas|p5|three --run-id=IDENTIFIER
  --frames is an inclusive range on the full scene timeline; filenames retain global frame numbers.
  CODE_VIDEO_BROWSER_EXECUTABLE=/absolute/path/to/chrome selects an existing browser.
  CODE_VIDEO_BROWSER_ARGS_JSON='["--some-host-option"]' passes explicit host compatibility flags.
  CODE_VIDEO_BROWSER_PIPE=1 uses a process pipe for browser automation.
  No browser is downloaded. --mp4 requires FFMPEG_PATH=/absolute/path/to/ffmpeg.
  Default output: out/frames/frame-000000.png ... and out/render-result.json.
  The supplied scene is a silent internal smoke test; add the selected narration or music before delivery.
`;

function executable(file) {
  try {fs.accessSync(file, fs.constants.X_OK); return fs.statSync(file).isFile();} catch {return false;}
}
function browserExecutable() {
  if (process.env.CODE_VIDEO_BROWSER_EXECUTABLE) {
    const file = process.env.CODE_VIDEO_BROWSER_EXECUTABLE;
    if (!path.isAbsolute(file) || !executable(file)) throw new Error('[BROWSER_NOT_FOUND] CODE_VIDEO_BROWSER_EXECUTABLE must name an existing executable by absolute path.');
    return file;
  }
  const candidates = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    path.join(os.homedir(), 'Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
    '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
    ...['PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'].flatMap((key) => process.env[key] ? [path.join(process.env[key], 'Google/Chrome/Application/chrome.exe')] : []),
  ];
  const found = candidates.find(executable);
  if (!found) throw new Error('[BROWSER_NOT_FOUND] No local Chrome/Chromium executable found. Set CODE_VIDEO_BROWSER_EXECUTABLE. This renderer never downloads a browser.');
  return found;
}

async function assertOutputIsLocal(directory) {
  // Reject symlink output components before creating directories or overwriting files.
  let current = root;
  for (const part of path.relative(root, directory).split(path.sep)) {
    current = path.join(current, part);
    try {if ((await fsp.lstat(current)).isSymbolicLink()) throw new Error(`[UNSAFE_OUTPUT] ${current} is a symlink.`);}
    catch (error) {if (error.code !== 'ENOENT') throw error;}
  }
}

async function prepareOutput(directory, overwrite) {
  await assertOutputIsLocal(directory);
  await fsp.mkdir(directory, {recursive: true});
  const frameDirectory = path.join(directory, 'frames');
  await assertOutputIsLocal(frameDirectory);
  await fsp.mkdir(frameDirectory, {recursive: true});
  const existingFrames = await fsp.readdir(frameDirectory);
  const resultFile = path.join(directory, 'render-result.json');
  const movieFile = path.join(directory, 'render.mp4');
  for (const file of [resultFile, movieFile]) {
    try {if (!(await fsp.lstat(file)).isFile()) throw new Error(`[UNSAFE_OUTPUT] ${file} is not a regular file.`);}
    catch (error) {if (error.code !== 'ENOENT') throw error;}
  }
  if (!overwrite && (existingFrames.length || fs.existsSync(resultFile) || fs.existsSync(movieFile))) {
    throw new Error('[OUTPUT_EXISTS] Use a new --out directory or --overwrite to replace this renderer\'s frame/result files.');
  }
  if (overwrite) {
    if (existingFrames.some((name) => !/^frame-\d{6}\.png$/.test(name))) throw new Error('[UNSAFE_OUTPUT] The frames directory contains files not owned by this renderer; choose another --out.');
    for (const name of existingFrames) {
      const file = path.join(frameDirectory, name);
      if (!(await fsp.lstat(file)).isFile()) throw new Error('[UNSAFE_OUTPUT] Frame output must contain regular PNG files only.');
    }
    await Promise.all(existingFrames.map((name) => fsp.unlink(path.join(frameDirectory, name))));
    await fsp.rm(resultFile, {force: true});
    await fsp.rm(movieFile, {force: true});
  }
  return {frameDirectory, resultFile, movieFile};
}

async function startServer(built, config, servedAssets) {
  const html = renderHtml(built, config);
  const server = http.createServer(async (request, response) => {
    try {
      const pathname = decodeURIComponent(new URL(request.url, 'http://127.0.0.1').pathname);
      if (pathname === '/') {
        response.writeHead(200, {'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store'});
        response.end(html); return;
      }
      const generated = built.files.get(pathname);
      if (generated) {
        response.writeHead(200, {'Content-Type': generated.mime, 'Cache-Control': 'no-store'});
        response.end(generated.contents); return;
      }
      if (pathname === '/favicon.ico') {response.writeHead(204); response.end(); return;}
      if (!pathname.startsWith('/assets/')) {response.writeHead(404); response.end('Not found'); return;}
      const base = await fsp.realpath(path.join(root, 'public'));
      const relativeBase = path.relative(await fsp.realpath(root), base);
      if (!relativeBase || relativeBase === '..' || relativeBase.startsWith(`..${path.sep}`) || path.isAbsolute(relativeBase)) throw new Error('public/ must remain inside this project.');
      const target = await fsp.realpath(path.resolve(base, pathname.slice('/assets/'.length)));
      const relative = path.relative(base, target);
      if (!relative || relative.startsWith(`..${path.sep}`) || relative === '..' || path.isAbsolute(relative) || !(await fsp.stat(target)).isFile()) throw new Error('Asset is outside public/.');
      const data = await fsp.readFile(target);
      servedAssets.set(relative.split(path.sep).join('/'), sha256(data));
      response.writeHead(200, {'Content-Type': mimeType(target), 'Cache-Control': 'no-store'});
      response.end(data);
    } catch {
      response.writeHead(404); response.end('Local asset not found.');
    }
  });
  await new Promise((resolve, reject) => {
    server.once('error', (error) => reject(new Error(`[LOCAL_SERVER_UNAVAILABLE] Cannot bind the local asset server: ${error.message}. The current environment must permit loopback HTTP serving.`)));
    server.listen(0, '127.0.0.1', resolve);
  });
  return {server, origin: `http://127.0.0.1:${server.address().port}`};
}

async function encode(ffmpeg, config, range, frameDirectory, movieFile) {
  const args = ['-hide_banner', '-loglevel', 'error', '-n', '-framerate', String(config.fps), '-start_number', String(range.start), '-i', path.join(frameDirectory, 'frame-%06d.png'), '-frames:v', String(range.count), '-an', '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', movieFile];
  await new Promise((resolve, reject) => {
    const child = spawn(ffmpeg, args, {stdio: ['ignore', 'ignore', 'pipe']});
    let stderr = '';
    child.stderr.on('data', (chunk) => {stderr = (stderr + chunk).slice(-12000);});
    child.once('error', reject);
    child.once('exit', (code, signal) => code === 0 ? resolve() : reject(new Error(`[ENCODE_FAILED] ffmpeg exited ${code ?? signal}: ${stderr}`)));
  });
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  if (options.help) {console.log(help); return;}
  const launchOptions = browserLaunchOptions(process.env);
  const runId = options['run-id'] ?? randomUUID();
  const startedAt = new Date().toISOString();
  const configFile = path.resolve(root, options.config);
  const config = validateConfig(JSON.parse(await fsp.readFile(configFile, 'utf8')));
  // Reject low-resolution final jobs before loading engines, finding a browser or overwriting outputs.
  const profile = await readRenderProfile(root);
  const renderProfile = validateRenderQuality(config, profile);
  const packageData = JSON.parse(await fsp.readFile(path.join(root, 'package.json'), 'utf8'));
  let projectRecord;
  try {projectRecord = JSON.parse(await fsp.readFile(path.join(root, 'backend-project.json'), 'utf8'));}
  catch (error) {if (error.code !== 'ENOENT') throw error;}
  const requestedBackend = options['requested-backend'] ?? projectRecord?.backend ?? packageData.codeVideoBackend;
  if (!['svg-canvas', 'p5', 'three'].includes(requestedBackend)) throw new Error('[BACKEND_UNKNOWN] Select svg-canvas, p5 or three.');
  if (packageData.codeVideoBackend !== requestedBackend || (projectRecord?.backend && projectRecord.backend !== requestedBackend)) throw new Error('[BACKEND_DECLARATION_MISMATCH] Requested route, package.json and backend-project.json must agree. Reinitialize the correct template instead of relabeling it.');
  const range = parseFrameRange(options.frames, config.frames);
  const output = outputPath(root, options.out);
  const executablePath = browserExecutable();
  const ffmpeg = process.env.FFMPEG_PATH;
  if (options.mp4 && (!ffmpeg || !path.isAbsolute(ffmpeg) || !executable(ffmpeg))) throw new Error('[FFMPEG_NOT_FOUND] --mp4 requires FFMPEG_PATH pointing to an existing ffmpeg executable. PNG export does not need FFmpeg.');
  if (options.mp4 && (config.width % 2 || config.height % 2)) throw new Error('[ENCODE_SIZE] The optional yuv420p MP4 path requires even width and height; PNG supports odd dimensions.');
  let build, puppeteer;
  try {({build} = await import('esbuild')); ({default: puppeteer} = await import('puppeteer-core'));}
  catch (error) {throw new Error(`[MISSING_DEPENDENCY] Install this selected project's package.json dependencies before rendering. ${error.message}`);}
  const built = await buildProject(root, build, requestedBackend);
  const fingerprints = await fingerprintProject(root, built.metafile, configFile);
  const bundleOutputs = [...built.files].map(([url, file]) => ({url, sha256: file.sha256})).sort((a, b) => a.url.localeCompare(b.url));
  fingerprints.bundleSha256 = sha256(JSON.stringify(bundleOutputs));
  const files = await prepareOutput(output, options.overwrite);
  let browser, server, monitor;
  const servedAssets = new Map();
  let renderedFrames = 0;
  try {
    const local = await startServer(built, {...config, seed: options.seed, requestedBackend}, servedAssets);
    server = local.server;
    browser = await puppeteer.launch({executablePath, headless: true, ...launchOptions, timeout: 30000});
    const page = await browser.newPage();
    monitor = watchPageErrors(page);
    await page.setViewport({width: config.width, height: config.height, deviceScaleFactor: 1});
    await page.setRequestInterception(true);
    page.on('request', (request) => {
      const url = request.url();
      if (url.startsWith(`${local.origin}/`) || url.startsWith('data:') || url.startsWith('blob:')) request.continue().catch(() => {});
      else {monitor.fail(`Remote resource blocked; use a local public/ asset: ${url}`); request.abort().catch(() => {});}
    });
    await monitor.race(page.goto(local.origin, {waitUntil: 'load', timeout: 0}), 'Page navigation');
    await monitor.race(page.waitForFunction(() => window.__codeVideoReady || window.__codeVideoError, {timeout: 0}), 'Scene readiness');
    const startupError = await page.evaluate(() => window.__codeVideoError);
    if (startupError) throw new Error(startupError);
    monitor.assertHealthy();
    for (let frame = range.start; frame <= range.end; frame++) {
      await monitor.race(page.evaluate((index) => window.__codeVideoRenderFrame(index), frame), `Scene frame ${frame}`);
      monitor.assertHealthy();
      const destination = path.join(files.frameDirectory, frameFilename(frame));
      await monitor.race(page.screenshot({path: destination, type: 'png', omitBackground: true, fromSurface: true, captureBeyondViewport: false, clip: {x: 0, y: 0, width: config.width, height: config.height, scale: 1}}), `Screenshot ${frame}`);
      await monitor.race(page.evaluate(() => window.__codeVideoValidateCapture()), `Capture geometry ${frame}`);
      const png = await fsp.readFile(destination);
      if (png.length < 24 || png.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a' || png.readUInt32BE(16) !== config.width || png.readUInt32BE(20) !== config.height) throw new Error(`[CAPTURE_INVALID] Frame ${frame} is not the requested PNG size.`);
      renderedFrames++;
      if (renderedFrames === 1 || renderedFrames % 24 === 0 || frame === range.end) console.log(`Captured ${renderedFrames}/${range.count}; scene frame ${frame}.`);
    }
    const browserEvidence = await monitor.race(page.evaluate(() => window.__codeVideoGetEvidence()), 'Renderer diagnostics');
    await monitor.race(page.evaluate(() => window.__codeVideoDispose()), 'Scene cleanup');
    monitor.assertHealthy();
    const current = await fingerprintProject(root, built.metafile, configFile);
    for (const key of ['sourceSha256', 'configSha256', 'renderProfileSha256', 'packageJsonSha256', 'packageLockSha256']) if (current[key] !== fingerprints[key]) throw new Error(`[INPUT_CHANGED_DURING_RENDER] ${key} changed; render again from one consistent project revision.`);
    const result = createFrameReceipt({runId, requestedBackend, config, renderProfile, range, renderedFrames, seed: options.seed, fingerprints, backendEvidence: built.backendEvidence, browserEvidence, bundleOutputs, servedAssets: [...servedAssets].map(([file, hash]) => ({path: `public/${file}`, sha256: hash})), startedAt, finishedAt: new Date().toISOString()});
    // Preserve a truthful frame result even if optional encoding fails later.
    await fsp.writeFile(files.resultFile, JSON.stringify(result, null, 2) + '\n');
    if (options.mp4) {await encode(ffmpeg, config, range, files.frameDirectory, files.movieFile); result.video = 'render.mp4'; result.status = 'complete'; result.validation.video = 'encoded-not-probed'; result.finishedAt = new Date().toISOString(); await fsp.writeFile(files.resultFile, JSON.stringify(result, null, 2) + '\n');}
    console.log(`Rendered ${renderedFrames} frames. Result: ${files.resultFile}`);
  } finally {
    monitor?.stop();
    try {if (browser) await browser.close();}
    finally {if (server) await new Promise((resolve) => {server.close(resolve); server.closeAllConnections();});}
  }
}
main().catch((error) => {console.error(error.stack || error.message); process.exitCode = 1;});
