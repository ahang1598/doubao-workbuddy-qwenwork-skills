// Optional check: run only after installing the documented p5.brush version.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as brush from 'p5.brush/src/index.js';

test('the pinned brush ESM entry exposes the scene API and HB brush', () => {
  for (const method of ['instance', 'load', 'seed', 'set', 'line', 'reDraw']) assert.equal(typeof brush[method], 'function', method);
  assert.ok(brush.box().includes('HB'));
  assert.doesNotThrow(() => brush.seed(123));
});
