import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import ts from 'typescript';
import {prepareCustomRenderers, validateJsonData} from '../scripts/custom-renderers.mjs';

const propsSchema = {
  $schema: 'https://json-schema.org/draft/2020-12/schema',
  type: 'object',
  required: ['headline', 'nodes', 'settings'],
  additionalProperties: false,
  properties: {
    headline: {type: 'string', minLength: 1},
    nodes: {type: 'array', minItems: 1, items: {$ref: '#/$defs/node'}},
    settings: {type: 'object', additionalProperties: true},
  },
  $defs: {node: {type: 'object', required: ['label', 'weight'], additionalProperties: false, properties: {label: {type: 'string'}, weight: {type: 'number', minimum: 0}}}},
};

const data = () => ({headline: '一段全新的解释', nodes: [{label: '问题', weight: 0.75}], settings: {enabled: true, detail: null, samples: [1, 2, {name: '想法'}], literalText: '() => this is ordinary text'}});
const scene = (renderer = 'orbit-map', props = data(), assets) => ({id: 'custom-story', visual: {kind: 'custom', renderer, props, ...(assets === undefined ? {} : {assets})}});

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'custom-renderer-test-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  fs.mkdirSync(path.join(root, 'src/custom'), {recursive: true});
  fs.mkdirSync(path.join(root, 'public/media'), {recursive: true});
  const writeModule = (relative = 'src/custom/Orbit.tsx') => {
    fs.mkdirSync(path.dirname(path.join(root, relative)), {recursive: true});
    // Preparation must only inspect this path, never evaluate its contents.
    fs.writeFileSync(path.join(root, relative), 'throw new Error("MODULE_MUST_NOT_EXECUTE_DURING_PREPARE");\nexport function OrbitFrame() { return null; }\nexport default OrbitFrame;\n');
  };
  writeModule();
  const registry = {schemaVersion: 1, renderers: {'orbit-map': {module: 'src/custom/Orbit.tsx', exportName: 'OrbitFrame', propsSchema: structuredClone(propsSchema)}}};
  const save = () => fs.writeFileSync(path.join(root, 'custom-renderers.json'), JSON.stringify(registry, null, 2) + '\n');
  save();
  return {root, registry, save, writeModule};
}

test('preset-only plans generate an empty typed registry without requiring or reading a manifest', (t) => {
  const f = fixture(t);
  fs.unlinkSync(path.join(f.root, 'custom-renderers.json'));
  const prepared = prepareCustomRenderers(f.root, {scenes: [{visual: {kind: 'text'}}]});
  assert.deepEqual(prepared.rendererIds, []);
  assert.match(prepared.source, /import type \{CustomRendererMap\} from "\.\.\/custom-types"/);
  assert.match(prepared.source, /export const customRenderers = \{\n\} satisfies CustomRendererMap/);
  fs.writeFileSync(path.join(f.root, 'custom-renderers.json'), 'malformed but unrelated');
  assert.deepEqual(prepareCustomRenderers(f.root, {scenes: []}), prepared);
});

test('a nonpreset task-authored renderer validates local schema and yields an import map without executing or writing', (t) => {
  const f = fixture(t);
  const before = fs.readFileSync(path.join(f.root, 'custom-renderers.json'), 'utf8');
  const input = {scenes: [scene()]};
  const prepared = prepareCustomRenderers(f.root, input);
  assert.deepEqual(prepared.rendererIds, ['orbit-map']);
  assert.match(prepared.source, /import \{OrbitFrame as CustomRenderer0\} from "\.\.\/custom\/Orbit\.tsx"/);
  assert.match(prepared.source, /"orbit-map": CustomRenderer0/);
  assert.doesNotMatch(prepared.source, /MODULE_MUST_NOT_EXECUTE|一段全新的解释/);
  assert.equal(fs.readFileSync(path.join(f.root, 'custom-renderers.json'), 'utf8'), before);
  assert.equal(fs.existsSync(path.join(f.root, 'src/generated')), false);
  assert.deepEqual(input.scenes[0].visual.props, data());
});

test('schema mismatches fail with the property path and do not coerce or discard content', (t) => {
  const f = fixture(t);
  const props = data();
  props.nodes[0].weight = '0.75';
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', props)]}), /INVALID_CUSTOM_PROPS:.*\/nodes\/0\/weight/);
  assert.equal(props.nodes[0].weight, '0.75');
  props.nodes[0].weight = 1;
  props.unexpected = 'keep this rather than silently removing it';
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', props)]}), /INVALID_CUSTOM_PROPS/);
  assert.ok(Object.hasOwn(props, 'unexpected'));
});

test('missing registration, registry and source module each fail explicitly', (t) => {
  const f = fixture(t);
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('new-concept')]}), /UNKNOWN_CUSTOM_RENDERER/);
  fs.unlinkSync(path.join(f.root, 'src/custom/Orbit.tsx'));
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /INVALID_CUSTOM_MODULE/);
  fs.unlinkSync(path.join(f.root, 'custom-renderers.json'));
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /MISSING_CUSTOM_REGISTRY/);
});

test('only used renderer IDs are imported, deterministically sorted, including default exports', (t) => {
  const f = fixture(t);
  f.writeModule('src/custom/Closing.ts');
  f.registry.renderers['a-closing'] = {module: 'src/custom/Closing.ts', exportName: 'default', propsSchema: true};
  f.registry.renderers['unused-broken'] = {module: 'src/custom/DoesNotExist.tsx', exportName: 'Wrong', propsSchema: {$ref: 'https://unrelated.invalid/schema'}};
  f.save();
  const first = prepareCustomRenderers(f.root, {scenes: [scene(), scene('a-closing', {quote: '收束'}), scene()]});
  const second = prepareCustomRenderers(f.root, {scenes: [scene('a-closing', {quote: '其他文案'}), scene()]});
  assert.deepEqual(first, second);
  assert.deepEqual(first.rendererIds, ['a-closing', 'orbit-map']);
  assert.match(first.source, /import CustomRenderer0 from "\.\.\/custom\/Closing\.ts"/);
  assert.match(first.source, /import \{OrbitFrame as CustomRenderer1\}/);
  assert.doesNotMatch(first.source, /unused-broken|DoesNotExist/);
});

test('module traversal, URLs, declarations and injected export names are rejected', (t) => {
  const f = fixture(t);
  for (const module of ['src/../outside.tsx', '/tmp/Outside.tsx', 'https://example.com/Frame.tsx', 'src/custom/Frame.d.ts', 'public/Frame.tsx', 'src/custom/Frame.js']) {
    f.registry.renderers['orbit-map'].module = module;
    f.save();
    assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /INVALID_CUSTOM_MODULE/);
  }
  f.registry.renderers['orbit-map'].module = 'src/custom/Orbit.tsx';
  f.registry.renderers['orbit-map'].exportName = 'OrbitFrame}; throw new Error("inject"); //';
  f.save();
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /INVALID_CUSTOM_MODULE/);
});

test('module symlinks must remain runtime TypeScript within the real src tree', (t) => {
  const f = fixture(t);
  fs.writeFileSync(path.join(f.root, 'Outside.tsx'), 'export default function Outside(){}');
  fs.symlinkSync(path.join(f.root, 'Outside.tsx'), path.join(f.root, 'src/custom/Escape.tsx'));
  f.registry.renderers['orbit-map'].module = 'src/custom/Escape.tsx';
  f.save();
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /INVALID_CUSTOM_MODULE/);
  fs.writeFileSync(path.join(f.root, 'src/custom/OnlyTypes.d.ts'), 'declare const Frame: unknown;');
  fs.symlinkSync(path.join(f.root, 'src/custom/OnlyTypes.d.ts'), path.join(f.root, 'src/custom/Typed.tsx'));
  f.registry.renderers['orbit-map'].module = 'src/custom/Typed.tsx';
  f.save();
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /INVALID_CUSTOM_MODULE/);
});

test('declared assets must be real nonempty files inside public', (t) => {
  const f = fixture(t);
  fs.writeFileSync(path.join(f.root, 'public/media/proof.svg'), '<svg xmlns="http://www.w3.org/2000/svg"/>');
  assert.deepEqual(prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', data(), ['media/proof.svg'])]}).rendererIds, ['orbit-map']);
  for (const asset of ['media/missing.png', '../private.png', 'https://example.com/image.png', 'media']) {
    assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', data(), [asset])]}), /INVALID_CUSTOM_ASSET/);
  }
  fs.writeFileSync(path.join(f.root, 'private.png'), 'private fixture');
  fs.symlinkSync(path.join(f.root, 'private.png'), path.join(f.root, 'public/media/escaped.png'));
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', data(), ['media/escaped.png'])]}), /INVALID_CUSTOM_ASSET/);
  fs.writeFileSync(path.join(f.root, 'public/media/empty.png'), '');
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', data(), ['media/empty.png'])]}), /INVALID_CUSTOM_ASSET/);
});

test('schemas are self-contained and synchronous, while literal data may contain a $ref string', (t) => {
  const f = fixture(t);
  for (const schema of [{$ref: 'https://example.invalid/remote.json'}, {$async: true, type: 'object'}, {type: 'object', properties: {node: {$ref: 'other-schema.json'}}}]) {
    f.registry.renderers['orbit-map'].propsSchema = schema;
    f.save();
    assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene()]}), /INVALID_CUSTOM_SCHEMA/);
  }
  f.registry.renderers['orbit-map'].propsSchema = {type: 'object', properties: {literal: {const: {$ref: 'this is a data value'}}}, required: ['literal']};
  f.save();
  assert.deepEqual(prepareCustomRenderers(f.root, {scenes: [scene('orbit-map', {literal: {$ref: 'this is a data value'}})]}).rendererIds, ['orbit-map']);
});

test('file paths are escaped in generated imports rather than interpolated as code', (t) => {
  const f = fixture(t);
  const module = 'src/custom/Quote"Frame.tsx';
  f.writeModule(module);
  f.registry.renderers['orbit-map'].module = module;
  f.save();
  const result = prepareCustomRenderers(f.root, {scenes: [scene()]});
  assert.ok(result.source.includes('from ' + JSON.stringify('../custom/Quote"Frame.tsx') + ';'));
  assert.throws(() => prepareCustomRenderers(f.root, {scenes: [scene('invalid"id')]}), /INVALID_CUSTOM_RENDERER/);
});

test('same-name .ts and .tsx modules resolve to the exact file registered', (t) => {
  const f = fixture(t);
  f.writeModule('src/custom/Orbit.ts');
  for (const extension of ['tsx', 'ts']) {
    f.registry.renderers['orbit-map'].module = `src/custom/Orbit.${extension}`;
    f.save();
    const result = prepareCustomRenderers(f.root, {scenes: [scene()]});
    const match = result.source.match(/import \{OrbitFrame as CustomRenderer0\} from ("[^"\n]+");/);
    assert.ok(match);
    const specifier = JSON.parse(match[1]);
    assert.equal(specifier, `../custom/Orbit.${extension}`);
    const resolution = ts.resolveModuleName(specifier, path.join(f.root, 'src/generated/custom-renderers.ts'), {
      moduleResolution: ts.ModuleResolutionKind.Node10,
      allowImportingTsExtensions: true,
      noEmit: true,
    }, ts.sys);
    assert.equal(resolution.resolvedModule?.resolvedFileName, path.join(f.root, `src/custom/Orbit.${extension}`));
  }
});

test('JSON validation accepts arbitrary finite data, code-like text and repeated references', () => {
  const shared = {text: 'console.log("still just text")', finite: -1.25};
  const value = {left: shared, right: shared, values: [null, false, 0], empty: Object.create(null)};
  assert.equal(validateJsonData(value, 'props'), value);
});

test('JSON validation rejects values serialization would omit, alter or execute', () => {
  for (const value of [undefined, NaN, Infinity, 1n, Symbol('value'), () => 1, new Date(), new Map(), new (class Example {})()]) {
    assert.throws(() => validateJsonData({value}, 'props'), /INVALID_JSON_DATA/);
  }
  let invoked = false;
  const accessor = Object.defineProperty({}, 'value', {enumerable: true, get() { invoked = true; return 1; }});
  assert.throws(() => validateJsonData(accessor), /INVALID_JSON_DATA/);
  assert.equal(invoked, false);
  const proxy = new Proxy({}, {ownKeys() { invoked = true; return []; }});
  assert.throws(() => validateJsonData(proxy), /INVALID_JSON_DATA/);
  assert.equal(invoked, false);
  assert.throws(() => validateJsonData([, 1]), /INVALID_JSON_DATA/);
  const extra = [];
  extra[4294967295] = 'not an array element';
  assert.throws(() => validateJsonData(extra), /INVALID_JSON_DATA/);
  const cycle = {};
  cycle.self = cycle;
  assert.throws(() => validateJsonData(cycle), /INVALID_JSON_DATA/);
});
