import test from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import {sampleFrames, resolveEffects, configureRenderer, addStudioLighting, makeContactShadow, gradientBackground, createProductPipeline} from '../src/product-motion/effects.mjs';

test('shutter samples are deterministic, centered and never outside the clip', () => {
  const middle = sampleFrames(30, 600, 4, 0.5);
  assert.equal(middle.reduce((a, b) => a + b) / middle.length, 30);
  assert.deepEqual(sampleFrames(30, 600, 4, 0.5), middle);
  assert.ok(sampleFrames(0, 600, 4, 0.5).every(t => t >= 0));
  assert.ok(sampleFrames(599, 600, 4, 0.5).every(t => t <= 599));
  assert.deepEqual(sampleFrames(0, 1, 4, 1), [0, 0, 0, 0]);
});

test('every quality profile preserves sharp geometry unless blur is explicitly requested', () => {
  for (const quality of ['preview', 'balanced', 'high']) {
    assert.equal(resolveEffects({quality}).depthOfField, false);
    assert.equal(resolveEffects({quality}).motionSamples, 1);
  }
  const intentional = resolveEffects({quality: 'balanced', depthOfField: true, motionSamples: 4, shutter: 0.7, aperture: 0.002});
  assert.equal(intentional.depthOfField, true); assert.equal(intentional.motionSamples, 4);
  assert.equal(intentional.shutter, 0.7); assert.equal(intentional.aperture, 0.002);
  assert.equal(resolveEffects({quality: 'high', shutter: 0}).motionSamples, 1);
});

test('invalid quality controls are rejected instead of silently changing results', () => {
  for (const value of [{quality: 'unknown'}, {motionSamples: 0}, {shutter: -1}, {maxBlur: 0.5}, {depthOfField: 'yes'}, {msaa: 3}]) assert.throws(() => resolveEffects(value));
  assert.throws(() => sampleFrames(-1, 10));
  assert.throws(() => sampleFrames(10, 10));
});

// Real Three objects and postprocessing passes, with a renderer that records
// texture provenance instead of performing GPU work. These are API/state tests,
// not a substitute for browser shader compilation or visual review.
class TraceRenderer {
  constructor() {
    this.target = null;
    this.pixelRatio = 1;
    this.width = 64; this.height = 36;
    this.autoClear = true;
    this.autoClearColor = this.autoClearDepth = this.autoClearStencil = true;
    this.shadowMap = {enabled: false, type: null, autoUpdate: true, needsUpdate: false};
    this.capabilities = {maxSamples: 2};
    this.debug = {};
    this.clearColor = new THREE.Color('#304050');
    this.clearAlpha = 0.5;
    this.events = [];
    this.screenValue = null;
  }
  setPixelRatio(value) {this.pixelRatio = value;}
  getPixelRatio() {return this.pixelRatio;}
  setSize(width, height) {this.width = width; this.height = height;}
  getSize(target) {return target.set(this.width, this.height);}
  getRenderTarget() {return this.target;}
  setRenderTarget(target) {this.target = target;}
  getClearColor(target) {return target.copy(this.clearColor);}
  getClearAlpha() {return this.clearAlpha;}
  setClearColor(value, alpha) {this.clearColor.set(value); if (alpha !== undefined) this.clearAlpha = alpha;}
  setClearAlpha(value) {this.clearAlpha = value;}
  clear() {if (this.target) this.target.texture.userData.traceValue = 0;}
  render(object) {
    if (object.isScene) {
      const depth = Boolean(object.overrideMaterial?.isMeshDepthMaterial);
      this.events.push({kind: depth ? 'depth' : 'beauty', background: object.background,
        contactVisible: object.getObjectByName('contact')?.visible,
        shadowAutoUpdate: this.shadowMap.autoUpdate});
      if (depth && this.failDepth) throw new Error('intentional depth failure');
      this.target.texture.userData.traceValue = depth ? -1000 : object.userData.sample;
      return;
    }
    const uniforms = object.material.uniforms;
    if (uniforms.current) {
      const current = uniforms.current.value.userData.traceValue;
      const weight = uniforms.weight.value;
      this.target.texture.userData.traceValue = weight >= 0.999 ? current
        : uniforms.previous.value.userData.traceValue * (1 - weight) + current * weight;
      this.events.push({kind: 'accumulate', weight, toneMapped: object.material.toneMapped});
    } else if (uniforms.tColor) {
      this.target.texture.userData.traceValue = uniforms.tColor.value.userData.traceValue + 100;
      this.events.push({kind: 'bokeh', focus: uniforms.focus.value});
    } else if (uniforms.tDiffuse) {
      this.screenValue = uniforms.tDiffuse.value.userData.traceValue;
      this.events.push({kind: 'output', defines: {...object.material.defines}});
    } else {
      throw new Error('Unexpected fullscreen pass in trace renderer');
    }
  }
}

function canvasFactory(width, height) {
  const gradient = {addColorStop() {}};
  return {width, height, getContext() {return {createLinearGradient: () => gradient,
    createRadialGradient: () => gradient, fillRect() {}, fillStyle: null};}};
}

function fixture(depthOfField = true) {
  const renderer = new TraceRenderer();
  const settings = resolveEffects({quality: 'high', motionSamples: 3, shutter: 0.6, depthOfField});
  configureRenderer(renderer, settings);
  const scene = new THREE.Scene();
  scene.background = new THREE.Texture();
  const contact = new THREE.Mesh(new THREE.PlaneGeometry(), new THREE.MeshBasicMaterial());
  contact.name = 'contact'; contact.userData.excludeFromProductDepth = true;
  scene.add(contact);
  const camera = new THREE.PerspectiveCamera(45, 64 / 36, 0.1, 100);
  const pipeline = createProductPipeline({renderer, scene, camera, width: 64, height: 36, settings});
  const applied = [];
  const apply = (frame) => {scene.userData.sample = frame; applied.push(frame); return {focusDistance: frame + 5};};
  return {renderer, scene, camera, contact, pipeline, apply, applied};
}

test('directional shadow projection actually uses the configured bounds and depth range', () => {
  const scene = new THREE.Scene();
  const lighting = addStudioLighting(scene, resolveEffects());
  const expected = new THREE.OrthographicCamera(-10, 10, 10, -10, 0.5, 35);
  assert.deepEqual(lighting.key.shadow.camera.projectionMatrix.elements, expected.projectionMatrix.elements);
  assert.equal(lighting.key.shadow.mapSize.x, 1024);
  lighting.dispose();
  assert.equal(scene.children.length, 0);
});

test('painted canvas colors are sRGB inputs and contact shadows do not write depth', () => {
  const background = gradientBackground(canvasFactory);
  const shadow = makeContactShadow({canvasFactory});
  assert.equal(background.colorSpace, THREE.SRGBColorSpace);
  assert.equal(shadow.mesh.material.map.colorSpace, THREE.SRGBColorSpace);
  assert.equal(shadow.mesh.material.depthWrite, false);
  assert.equal(shadow.mesh.userData.excludeFromProductDepth, true);
  shadow.update({x: 1, y: 0.6, z: 2, height: 2});
  const raisedOpacity = shadow.mesh.material.opacity;
  shadow.update({x: 1, y: 0.6, z: 2, height: 0});
  assert.ok(shadow.mesh.material.opacity > raisedOpacity);
  shadow.dispose(); background.dispose();
});

test('composer readBuffer follows both RenderPass and BokehPass swaps on random seeks', () => {
  const oldDelta = THREE.Clock.prototype.getDelta;
  THREE.Clock.prototype.getDelta = () => {throw new Error('wall-clock fallback was used');};
  try {
    for (const enabled of [false, true]) {
      const f = fixture(enabled);
      try {
        for (const frame of [10, 2, 10, 0, 59, 10]) {
          const outputCount = f.renderer.events.filter(event => event.kind === 'output').length;
          f.pipeline.render(frame, 60, f.apply);
          const samples = sampleFrames(frame, 60, 3, 0.6);
          const expected = samples.reduce((sum, value) => sum + value, 0) / samples.length + (enabled ? 100 : 0);
          assert.ok(Math.abs(f.renderer.screenValue - expected) < 1e-10);
          assert.equal(f.scene.userData.sample, frame, 'restore nominal scene after shutter samples');
          assert.equal(f.renderer.events.filter(event => event.kind === 'output').length, outputCount + 1);
          assert.equal(f.renderer.getRenderTarget(), null);
        }
        assert.equal(f.pipeline.diagnostics().msaa, 2, 'respect the actual renderer sample limit');
      } finally {f.pipeline.dispose();}
    }
  } finally {THREE.Clock.prototype.getDelta = oldDelta;}
});

test('depth prepass excludes fake shadow sprites and the painted background only during depth', () => {
  const f = fixture();
  const background = f.scene.background;
  try {
    f.pipeline.render(10, 60, f.apply);
    const beauty = f.renderer.events.filter(event => event.kind === 'beauty');
    const depth = f.renderer.events.filter(event => event.kind === 'depth');
    assert.equal(beauty.length, 3); assert.equal(depth.length, 3);
    assert.ok(beauty.every(event => event.background === background && event.contactVisible === true));
    assert.ok(depth.every(event => event.background === null && event.contactVisible === false));
    assert.ok(depth.every(event => event.shadowAutoUpdate === false), 'avoid rebuilding beauty shadows in the depth override');
    assert.equal(f.scene.background, background);
    assert.equal(f.contact.visible, true);
    assert.equal(f.renderer.shadowMap.autoUpdate, true);
  } finally {f.pipeline.dispose();}
});

test('linear shutter accumulation reaches one ACES and sRGB OutputPass per final image', () => {
  const f = fixture();
  try {
    f.pipeline.render(10, 60, f.apply);
    const accumulation = f.renderer.events.filter(event => event.kind === 'accumulate');
    assert.deepEqual(accumulation.map(event => event.weight), [1, 0.5, 1 / 3]);
    assert.ok(accumulation.every(event => event.toneMapped === false));
    const output = f.renderer.events.filter(event => event.kind === 'output');
    assert.equal(output.length, 1);
    assert.ok(Object.hasOwn(output[0].defines, 'ACES_FILMIC_TONE_MAPPING'));
    assert.ok(Object.hasOwn(output[0].defines, 'SRGB_TRANSFER'));
  } finally {f.pipeline.dispose();}
});

test('resize keeps beauty, depth, shutter targets and camera at output resolution despite display DPR', () => {
  const f = fixture();
  try {
    f.renderer.setPixelRatio(2);
    f.pipeline.resize(180, 320);
    const d = f.pipeline.diagnostics();
    assert.equal(f.renderer.getPixelRatio(), 1);
    assert.deepEqual([f.renderer.width, f.renderer.height], [180, 320]);
    assert.equal(f.camera.aspect, 180 / 320);
    assert.ok(d.primaryRenderTargets.every(target => target.width === 180 && target.height === 320));
    assert.deepEqual(d.depthRenderTarget, {width: 180, height: 320});
    f.pipeline.render(7, 60, f.apply);
    assert.ok(Math.abs(f.renderer.screenValue - 107) < 1e-10);
    assert.throws(() => f.pipeline.resize(0, 100), /positive integers/);
    assert.deepEqual(f.pipeline.diagnostics().composerSize, {width: 180, height: 320});
  } finally {f.pipeline.dispose();}
});

test('a failing depth pass restores visibility, background, renderer and nominal seek state', () => {
  const f = fixture();
  const background = f.scene.background;
  const color = f.renderer.clearColor.clone();
  const override = new THREE.MeshNormalMaterial();
  f.scene.overrideMaterial = override;
  f.renderer.failDepth = true;
  try {
    assert.throws(() => f.pipeline.render(17, 60, f.apply), /intentional depth failure/);
    assert.equal(f.contact.visible, true);
    assert.equal(f.scene.background, background);
    assert.equal(f.scene.overrideMaterial, override);
    assert.equal(f.renderer.autoClear, true);
    assert.equal(f.renderer.shadowMap.autoUpdate, true);
    assert.ok(f.renderer.clearColor.equals(color));
    assert.equal(f.renderer.getClearAlpha(), 0.5);
    assert.equal(f.renderer.getRenderTarget(), null);
    assert.equal(f.scene.userData.sample, 17);
    f.renderer.failDepth = false;
    f.pipeline.render(3, 60, f.apply);
    assert.ok(Math.abs(f.renderer.screenValue - 103) < 1e-10, 'failure does not contaminate a later random seek');
  } finally {f.pipeline.dispose(); override.dispose();}
});
