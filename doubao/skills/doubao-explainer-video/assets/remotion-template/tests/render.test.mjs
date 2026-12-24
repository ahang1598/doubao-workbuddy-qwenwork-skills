import test, {after} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {buildSync} from 'esbuild';
import React from 'react';

const root = fileURLToPath(new URL('../', import.meta.url));
const temporary = fs.mkdtempSync(path.join(os.tmpdir(), 'code-video-render-test-'));
after(() => fs.rmSync(temporary, {recursive: true, force: true}));
const output = path.join(temporary, 'frame.cjs');
const entry = `import React from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {SceneFrame} from ${JSON.stringify(path.join(root, 'src/SceneFrame.tsx'))};
export {fitText} from ${JSON.stringify(path.join(root, 'src/SvgText.tsx'))};
export function renderFrame(props){return renderToStaticMarkup(React.createElement(SceneFrame, props));}`;
buildSync({stdin: {contents: entry, resolveDir: root, loader: 'tsx'}, outfile: output, bundle: true, platform: 'node', format: 'cjs', logLevel: 'silent'});
const {renderFrame, fitText} = await import(pathToFileURL(output).href);
const sample = JSON.parse(fs.readFileSync(new URL('./fixtures/video-plan.json', import.meta.url), 'utf8'));
const scene = {
  id: 'example', title: '同一段内容', index: 0, totalScenes: 1,
  visual: {kind: 'text', statement: '让关系变得可见。', supporting: '画面承担解释，文字留下重点。'},
  composition: 'poster', motion: 'build', startFrame: 0, durationInFrames: 150,
  leadFrames: 6, contentFrames: 132, tailFrames: 12, contentSec: 5.5,
  audioFile: null, cueFrames: {},
};
const props = (direction = 'minimal') => ({scene: structuredClone(scene), frame: 90, prepared: {...sample, design: {direction}}});
const withoutColorsAndLabels = (svg) => svg.replace(/#[0-9a-fA-F]{3,8}/g, 'COLOR').replace(/data-(?:direction|composition|motion)="[^"]*"/g, '');

test('the actual SceneFrame is deterministic and retains its content', () => {
  const input = props();
  assert.equal(renderFrame(input), renderFrame(input));
  assert.match(renderFrame(input), /让关系变得可见/);
});

test('directions change geometry even with the same content, composition and solid background', () => {
  const frames = ['editorial', 'blueprint', 'cutout', 'minimal'].map((direction) => {
    const input = props(direction);
    input.prepared.design.background = 'solid';
    return withoutColorsAndLabels(renderFrame(input));
  });
  assert.equal(new Set(frames).size, 4);
});

test('composition choices alter actual frame geometry without altering content', () => {
  const frames = ['split', 'center', 'poster', 'stack'].map((composition) => {
    const input = props('editorial');
    input.scene.composition = composition;
    const svg = renderFrame(input);
    assert.ok(svg.replace(/<[^>]+>/g, '').includes('让关系变得可见。'));
    return withoutColorsAndLabels(svg);
  });
  assert.equal(new Set(frames).size, 4);
});

test('motion modes alter transforms at the same frame instead of only carrying different labels', () => {
  const frames = ['reveal', 'build', 'drift'].map((motion) => {
    const input = props('blueprint');
    input.frame = 10;
    input.scene.motion = motion;
    return withoutColorsAndLabels(renderFrame(input));
  });
  assert.equal(new Set(frames).size, 3);
});

test('long numeric values fit using the actual bundled-font digit advance', () => {
  const text = '1'.repeat(20);
  const result = fitText({text, width: 723, height: 200, size: 81, minSize: 27});
  assert.equal(result.lines.join(''), text);
  // NotoSansCJKsc-Regular's hmtx digit advance is 555/1000 em.
  assert.ok(result.lines.every((line) => line.length * 0.555 * result.size <= 723));
});

test('unfit text fails explicitly instead of cropping or overlapping later fields', () => {
  assert.throws(() => fitText({text: '长文字'.repeat(60), width: 100, height: 20, size: 40, minSize: 20}), /TEXT_LAYOUT_OVERFLOW/);
});

function diagramInput(edges, nodes = ['a', 'b', 'c']) {
  const input = props('editorial');
  input.frame = input.scene.leadFrames + input.scene.contentFrames - 1;
  input.scene.composition = 'center';
  input.scene.visual = {kind: 'diagram', arrangement: 'chain', nodes: nodes.map((id) => ({id, label: id.toUpperCase()})), edges};
  return input;
}

function points(svg, from, to) {
  const match = svg.match(new RegExp(`data-edge-from="${from}" data-edge-to="${to}"><path d="([^"]+)"`));
  assert.ok(match, `Missing rendered edge ${from} -> ${to}`);
  const values = match[1].match(/-?\d+(?:\.\d+)?/g).map(Number);
  return Array.from({length: values.length / 2}, (_, i) => ({x: values[i * 2], y: values[i * 2 + 1]}));
}

test('a skip edge avoids the actual intervening node rectangle', () => {
  const svg = renderFrame(diagramInput([{from: 'a', to: 'c'}]));
  const node = svg.match(/data-node="b"><g><rect ([^>]+)>/);
  assert.ok(node);
  const rectangle = Object.fromEntries(['x', 'y', 'width', 'height'].map((key) => [key, Number(node[1].match(new RegExp(`${key}="([^"]+)"`))[1])]));
  const line = points(svg, 'a', 'c');
  for (let i = 1; i < line.length; i++) {
    const a = line[i - 1], b = line[i];
    const horizontalHit = a.y === b.y && a.y > rectangle.y && a.y < rectangle.y + rectangle.height && Math.max(a.x, b.x) > rectangle.x && Math.min(a.x, b.x) < rectangle.x + rectangle.width;
    const verticalHit = a.x === b.x && a.x > rectangle.x && a.x < rectangle.x + rectangle.width && Math.max(a.y, b.y) > rectangle.y && Math.min(a.y, b.y) < rectangle.y + rectangle.height;
    assert.ok(!horizontalHit && !verticalHit, 'An A -> C edge must not appear to emerge from B');
  }
});

test('opposite directed edges use different geometric routes', () => {
  const svg = renderFrame(diagramInput([{from: 'a', to: 'b', label: 'Forward'}, {from: 'b', to: 'a', label: 'Feedback'}], ['a', 'b']));
  const normalize = (line) => line.slice(1).map((p, i) => [line[i], p].map((v) => `${v.x},${v.y}`).sort().join(':')).sort().join('|');
  assert.notEqual(normalize(points(svg, 'a', 'b')), normalize(points(svg, 'b', 'a')));
  assert.match(svg, /Forward/);
  assert.match(svg, /Feedback/);
});

test('diagram motion is shared by its nodes and connectors', () => {
  const input = diagramInput([{from: 'a', to: 'b'}], ['a', 'b']);
  input.scene.motion = 'drift';
  const svg = renderFrame(input);
  assert.match(svg, /data-diagram="true" transform="translate\(0 8\)"/);
  const nodes = svg.match(/<g[^>]*data-node="[^"]+"[^>]*>/g);
  assert.equal(nodes.length, 2);
  assert.ok(nodes.every((tag) => !tag.includes('transform=')), 'Only the common diagram group should move');
});

function customInput() {
  const input = props();
  input.width = 900;
  input.height = 600;
  input.prepared.title = 'PRESET_TITLE_SHOULD_NOT_APPEAR';
  input.prepared.footer = 'PRESET_FOOTER_SHOULD_NOT_APPEAR';
  input.prepared.design = {direction: 'custom', name: 'Content canvas', rationale: 'Free composition'};
  input.scene.visual = {kind: 'custom', renderer: 'task-frame', props: {message: 'Content chooses the frame'}};
  delete input.scene.composition;
  delete input.scene.motion;
  return input;
}

test('a registered custom SVG owns the complete frame, dimensions and timing', () => {
  const input = customInput();
  input.frame = 0;
  input.customRenderers = {'task-frame': ({data, frame, width, height}) => React.createElement('svg', {width, height, 'data-authored': 'yes'}, React.createElement('circle', {cx: 100 + frame, cy: 210, r: 30}), React.createElement('text', {x: 20, y: 50}, data.message))};
  const first = renderFrame(input);
  assert.match(first, /^<svg width="900" height="600" data-authored="yes"/);
  assert.match(first, /Content chooses the frame/);
  assert.doesNotMatch(first, /PRESET_|data-direction|data-composition|opacity="0"/);
  assert.equal(first, renderFrame(input));
  input.frame = 12;
  assert.match(renderFrame(input), /cx="112"/);
  input.scene.visual.props.message = 'Edited content';
  assert.match(renderFrame(input), /Edited content/);
});

test('custom HTML is returned as authored without a forced SVG or preset shell', () => {
  const input = customInput();
  input.customRenderers = {'task-frame': ({data}) => React.createElement('section', {'data-authored': 'html'}, data.message)};
  const html = renderFrame(input);
  assert.match(html, /^<section data-authored="html">/);
  assert.doesNotMatch(html, /<svg|PRESET_|data-direction/);
});

test('missing custom renderers and custom designs with preset visuals fail instead of falling back', () => {
  const input = customInput();
  assert.throws(() => renderFrame(input), /UNREGISTERED_CUSTOM_RENDERER/);
  input.scene.visual = {kind: 'text', statement: 'No fallback', supporting: ''};
  assert.throws(() => renderFrame(input), /CUSTOM_DESIGN_REQUIRES_CUSTOM_RENDERER/);
});
