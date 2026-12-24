import test from 'node:test';
import assert from 'node:assert/strict';
import {validateConfig, parseFrameRange, parseArgs, outputPath, frameFilename, browserLaunchOptions} from '../scripts/config.mjs';

const config = {width: 640, height: 360, fps: 24, frames: 48};
test('the final valid frame is N-1 and a one-frame scene is renderable', () => {
  assert.deepEqual(parseFrameRange(undefined, 48), {start: 0, end: 47, count: 48});
  assert.deepEqual(parseFrameRange('47-47', 48), {start: 47, end: 47, count: 1});
  assert.deepEqual(parseFrameRange(undefined, 1), {start: 0, end: 0, count: 1});
  assert.throws(() => parseFrameRange('0-48', 48), /inside/);
  assert.throws(() => parseFrameRange('9-2', 48), /inside/);
  assert.throws(() => parseFrameRange('-1-3', 48), /START-END/);
  assert.equal(frameFilename(47), 'frame-000047.png');
});
test('invalid timing and canvas values fail before rendering', () => {
  assert.deepEqual(validateConfig(config), config);
  for (const [key, value] of [['width', 0], ['height', 360.5], ['fps', NaN], ['fps', 0], ['frames', 0], ['frames', 1.5]]) assert.throws(() => validateConfig({...config, [key]: value}));
  assert.throws(() => validateConfig({...config, duration: 2}), /Unknown/);
});
test('output paths cannot target source or escape the project', () => {
  for (const candidate of ['/tmp/render', '../elsewhere', 'out/../src', '.', 'src', 'public/frames', 'node_modules/out', 'out\\frames']) assert.throws(() => outputPath('/project', candidate));
  assert.equal(outputPath('/project', 'out/preview'), '/project/out/preview');
});
test('CLI rejects silent mistakes and preserves explicit options', () => {
  assert.equal(parseArgs(['--seed=0', '--mp4']).seed, 0);
  assert.equal(parseArgs(['--overwrite']).overwrite, true);
  assert.equal(parseArgs(['--requested-backend=three', '--run-id=sample-run'])['requested-backend'], 'three');
  assert.throws(() => parseArgs(['--requested-backend=remotion']), /requested-backend/);
  assert.throws(() => parseArgs(['--run-id=../escape']), /run-id/);
  for (const args of [['--wat'], ['--seed=-1'], ['--seed=1', '--seed=2'], ['--mp4=false'], ['--out=']]) assert.throws(() => parseArgs(args));
});
test('browser host flags remain explicit argument arrays and preserve defaults', () => {
  assert.deepEqual(browserLaunchOptions(), {args:['--hide-scrollbars','--force-device-scale-factor=1'],pipe:false});
  assert.deepEqual(browserLaunchOptions({CODE_VIDEO_BROWSER_ARGS_JSON:'["--single-process","--use-angle=swiftshader"]',CODE_VIDEO_BROWSER_PIPE:'1'}),
    {args:['--hide-scrollbars','--force-device-scale-factor=1','--single-process','--use-angle=swiftshader'],pipe:true});
  for (const value of ['not json','{}','[null]','[""]','["bad\\nflag"]']) assert.throws(()=>browserLaunchOptions({CODE_VIDEO_BROWSER_ARGS_JSON:value}));
  assert.throws(()=>browserLaunchOptions({CODE_VIDEO_BROWSER_PIPE:'yes'}));
});
