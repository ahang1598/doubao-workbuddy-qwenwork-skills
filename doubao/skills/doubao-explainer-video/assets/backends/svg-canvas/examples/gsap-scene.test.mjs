// Optional check: exercises real GSAP seeking with a recording Canvas context.
// It does not claim browser rasterization or visual QA.
import test from 'node:test';
import assert from 'node:assert/strict';
import * as installedGsap from 'gsap';
import {setup} from './gsap-scene.js';

test('real GSAP restores the same drawing state after backward/forward seeking', async () => {
  let commands = [];
  const context = new Proxy({}, {
    get: (_target, name) => (...args) => commands.push([name, ...args]),
    set: (_target, name, value) => {commands.push([name, value]); return true;},
  });
  const scene = await setup({canvas: {getContext: () => context}, width: 640, height: 360, fps: 24, frames: 48, loadOptional: async () => installedGsap});
  const draw = (frame) => {commands = []; scene.renderFrame(frame); return commands;};
  try {
    const final = draw(47);
    const first = draw(0);
    assert.notDeepEqual(first, final);
    assert.ok(first.some(([name, x]) => name === 'arc' && x === 90));
    assert.ok(final.some(([name, x]) => name === 'arc' && x === 550));
    draw(12);
    assert.deepEqual(draw(47), final);
  } finally {scene.dispose();}
});
