import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
import {createHash} from 'node:crypto';
import * as THREE from 'three';
import {ICON_KINDS, createTile, createDock, createPanel, createButton, createToast, createActor, createContactShadow, getLocalBounds, prepareProductFonts, projectedSurfacePixels} from '../src/product-motion/assets.mjs';

// Geometry/lifetime tests do not require rasterization. Maintainers can also
// exercise actual Canvas2D painting using an already-installed @napi-rs/canvas.
let nativeCanvas;
if (process.env.CODE_VIDEO_CANVAS_PROJECT) {
  const require = createRequire(path.join(process.env.CODE_VIDEO_CANVAS_PROJECT, 'package.json'));
  nativeCanvas = require('@napi-rs/canvas').createCanvas;
}
function mockCanvas(width, height) {
  const gradient = {addColorStop() {}};
  const context = new Proxy({}, {get(_target, key) {
    if (key === 'measureText') return (text) => ({width: Array.from(text).length * 18});
    if (key === 'createLinearGradient' || key === 'createRadialGradient') return () => gradient;
    return () => {};
  }, set() {return true;}});
  return {width, height, getContext: () => context};
}
const canvasFactory = nativeCanvas ?? mockCanvas;
const near = (actual, expected, epsilon = 2e-5) => assert.ok(Math.abs(actual - expected) < epsilon, `${actual} != ${expected}`);
function checkFinite(group) {
  group.updateMatrixWorld(true);
  group.traverse((object) => {
    for (const value of object.matrixWorld.elements) assert.ok(Number.isFinite(value));
    if (object.geometry) for (const attribute of Object.values(object.geometry.attributes)) for (const value of attribute.array) assert.ok(Number.isFinite(value));
  });
  const bounds = getLocalBounds(group);
  for (const value of [...bounds.min.toArray(), ...bounds.max.toArray()]) assert.ok(Number.isFinite(value));
  return bounds;
}
function collectResources(group) {
  const result = new Set();
  group.traverse((object) => {
    if (object.geometry) result.add(object.geometry);
    for (const material of object.material ? (Array.isArray(object.material) ? object.material : [object.material]) : []) {
      result.add(material); if (material.map) result.add(material.map);
    }
  });
  return result;
}

test('Dock dimensions and tile surfaces match the scene landing coordinates', () => {
  const dock = createDock({canvasFactory, tileWidth: 1.4, tileDepth: 1.4, gap: 0.4, padding: 0.3, thickness: 0.3, tileThickness: 0.2});
  try {
    const bounds = checkFinite(dock.group); near(bounds.min.y, 0); near(bounds.max.y, 0.5);
    near(dock.width, 11); near(dock.depth, 2); near(dock.baseTopY, 0.3); near(dock.topY, 0.5);
    assert.deepEqual(dock.tiles.map((tile) => tile.kind), [...ICON_KINDS]);
    dock.tiles.forEach((tile, index) => {near(tile.group.position.x, [-4.5, -2.7, -0.9, 0.9, 2.7, 4.5][index]); near(tile.group.position.y + tile.topY, 0.5);});
    dock.group.position.y = 0.12; near(dock.group.position.y + dock.topY, 0.62);
    dock.tiles[0].group.position.y += 0.1; near(dock.tiles[0].restPosition.y, 0.3);
  } finally {dock.dispose();}
});

test('all six procedural icons have finite geometry, normalized top UVs and own textures', () => {
  const tiles = ICON_KINDS.map((kind) => createTile({kind, canvasFactory}));
  try {
    assert.equal(new Set(tiles.map((tile) => tile.texture)).size, 6);
    for (const tile of tiles) {
      const bounds = checkFinite(tile.group); near(bounds.min.y, 0); near(bounds.max.y, tile.topY);
      near(bounds.max.x - bounds.min.x, tile.width); near(bounds.max.z - bounds.min.z, tile.depth);
      const face = tile.group.children.find((child) => child.material?.map);
      for (const value of face.geometry.getAttribute('uv').array) assert.ok(value >= -1e-6 && value <= 1 + 1e-6);
    }
    if (nativeCanvas) {
      const hashes = tiles.map((tile) => createHash('sha256').update(tile.texture.image.toBuffer('image/png')).digest('hex'));
      assert.equal(new Set(hashes).size, 6, 'The six icon images must be distinct.');
    }
  } finally {tiles.forEach((tile) => tile.dispose());}
});

test('panel content changes reuse the same canvas, texture and geometry without redundant uploads', () => {
  let canvases = 0;
  const panel = createPanel({canvasFactory: (w, h) => {canvases++; return canvasFactory(w, h);}, fontFamily: 'sans-serif', command: '> build', lines: ['A short result']});
  try {
    const texture = panel.texture, image = texture.image, resources = collectResources(panel.group), version = texture.version;
    assert.equal(panel.updateContent({command: '> build', lines: ['A short result']}), false);
    assert.equal(texture.version, version);
    assert.equal(panel.updateContent({command: '> build interface', status: 'Complete'}), true);
    assert.equal(panel.texture, texture); assert.equal(texture.image, image); assert.equal(canvases, 1);
    assert.equal(texture.version, version + 1); assert.equal(panel.textureUploads, 2);
    assert.deepEqual(collectResources(panel.group), resources);
    const bounds = checkFinite(panel.group); near(bounds.min.y, 0); near(bounds.max.y, panel.topY);
  } finally {panel.dispose();}
  assert.throws(() => panel.updateContent({title: 'Disposed'}), /disposed/);
});

test('browser, button, toast and shadow retain their documented floor and top surfaces', () => {
  const assets = [createPanel({kind: 'browser', canvasFactory, url: 'local.example', message: 'Ready', buttonLabel: 'Continue'}), createButton({canvasFactory, label: 'Run'}), createToast({canvasFactory, title: 'Done', message: 'Result saved', iconKind: 'file'}), createContactShadow({canvasFactory})];
  try {for (const asset of assets) {const bounds = checkFinite(asset.group); near(bounds.min.y, 0); near(bounds.max.y, asset.topY);}}
  finally {assets.forEach((asset) => asset.dispose());}
});

test('actor squash/lean/limbs remain grounded and are absolute under external transforms', () => {
  const actor = createActor();
  try {
    const original = actor.getBounds(); near(original.min.y, 0); near(original.max.y, 0.6);
    actor.group.position.set(2, 3, -4); actor.group.rotation.y = 0.35;
    const pose = {scale: [1.2, 0.62, 1.1], lean: {x: 0.18, z: -0.22}, limbSwing: 0.45, armSwing: 0.2, blink: 0.4};
    const first = actor.applyPose(pose); near(first.min.y, 0); checkFinite(actor.group);
    actor.applyPose({scale: [0.8, 1.3, 0.9], bodyLean: [0.2, 0.1, 0.3], limbSwing: [-0.4, 0.2, 0.5, -0.7], armSpread: 0.2});
    near(actor.getBounds().min.y, 0);
    const again = actor.applyPose(pose);
    for (let index = 0; index < 3; index++) {near(again.min.getComponent(index), first.min.getComponent(index)); near(again.max.getComponent(index), first.max.getComponent(index));}
    assert.deepEqual(actor.group.position.toArray(), [2, 3, -4]);
    actor.applyPose(); near(actor.topY, 0.6); near(actor.getBounds().min.y, 0);
    assert.throws(() => actor.applyPose({scale: [1, -1, 1]}), /positive/);
  } finally {actor.dispose();}
});

test('dispose releases each shared resource once and detaches complete assets', () => {
  for (const asset of [createActor(), createDock({canvasFactory}), createPanel({canvasFactory})]) {
    const parent = new THREE.Group(); parent.add(asset.group);
    const resources = collectResources(asset.group), counts = new Map();
    for (const resource of resources) {counts.set(resource, 0); resource.addEventListener('dispose', () => counts.set(resource, counts.get(resource) + 1));}
    asset.dispose(); asset.dispose();
    assert.equal(asset.group.parent, null);
    for (const count of counts.values()) assert.equal(count, 1);
  }
});

test('invalid dimensions, content and icon names fail before producing malformed assets', () => {
  assert.throws(() => createTile({canvasFactory, kind: 'brand-logo'}), /Unknown icon/);
  assert.throws(() => createPanel({canvasFactory, width: 0}), /positive/);
  assert.throws(() => createActor({radius: -1}), /nonnegative/);
  assert.throws(() => createDock({canvasFactory, width: 8, tileWidth: 1.4}), /disagrees/);
  const panel = createPanel({canvasFactory});
  try {assert.throws(() => panel.updateContent({lines: [42]}), /array of strings/);}
  finally {panel.dispose();}
});

test('camera zoom grows product text to its real output-pixel footprint without new textures or redundant repaints', () => {
  let canvases = 0;
  const panel = createPanel({width: 4, depth: 2, resolution: 64, command: '> sharp text',
    canvasFactory: (w, h) => {canvases++; return canvasFactory(w, h);}});
  const camera = new THREE.OrthographicCamera(-4, 4, 3, -3, .1, 100);
  camera.position.set(0, 8, 0); camera.up.set(0, 0, -1); camera.lookAt(0, 0, 0); camera.updateProjectionMatrix();
  const face = panel.group.children.find(object => object.material?.map);
  const view = {camera, width: 800, height: 600, oversample: 2, maxTextureSize: 2048, anisotropy: 8};
  try {
    const projected = projectedSurfacePixels(face, camera, 4, 2, view);
    near(projected.width, 400); near(projected.depth, 200);
    const texture = panel.texture, image = texture.image;
    const releasedSizes = [];
    texture.addEventListener('dispose', () => releasedSizes.push([image.width, image.height]));
    assert.equal(panel.ensureTextureResolution(view), true);
    assert.equal(texture.image.width, 1024); assert.equal(texture.image.height, 512);
    assert.equal(texture.anisotropy, 8);
    const uploads = panel.textureUploads;
    assert.equal(panel.ensureTextureResolution(view), false); assert.equal(panel.textureUploads, uploads);
    camera.zoom = 2; camera.updateProjectionMatrix();
    assert.equal(panel.ensureTextureResolution(view), true);
    assert.equal(texture.image.width, 2048); assert.equal(texture.image.height, 1024);
    camera.zoom = 1; camera.updateProjectionMatrix();
    assert.equal(panel.ensureTextureResolution(view), false);
    assert.equal(panel.texture, texture); assert.equal(texture.image, image); assert.equal(canvases, 1);
    assert.deepEqual(releasedSizes, [[64, 32], [1024, 512]], 'invalidate immutable GPU storage only when dimensions change');
  } finally {panel.dispose();}
});

test('font preparation waits for loaded faces and readiness before any text is painted', async () => {
  let loaded = false, ready, painted = 0;
  const calls = [];
  const fontSet = {ready: new Promise(resolve => {ready = resolve;}),
    async load(font) {calls.push(font); loaded = true; return [];}, check() {return loaded;}};
  assert.throws(() => createPanel({fontFamily: 'TestFace', fontSet,
    canvasFactory: (w, h) => {painted++; return canvasFactory(w, h);}}), /PRODUCT_FONT_NOT_READY/);
  assert.equal(painted, 0);
  let settled = false;
  const preparation = prepareProductFonts({fontFamily: 'TestFace', fontSet}).then(() => {settled = true;});
  await Promise.resolve(); assert.equal(settled, false);
  ready(); await preparation;
  assert.deepEqual(calls, ['400 32px TestFace', '600 32px TestFace']);
  const panel = createPanel({fontFamily: 'TestFace', fontSet, canvasFactory});
  try {
    const image = panel.texture.image, version = panel.texture.version;
    panel.refreshText();
    assert.equal(panel.texture.image, image); assert.equal(panel.texture.version, version + 1);
  } finally {panel.dispose();}
});

test('projection budgets refresh an unupdated camera parent rig, zoom and FOV', () => {
  const panel = createPanel({width: 4, depth: 2, resolution: 64, canvasFactory});
  const camera = new THREE.PerspectiveCamera(50, 800 / 600, .1, 100);
  camera.position.set(0, 8, 0); camera.up.set(0, 0, -1); camera.lookAt(0, 0, 0);
  const rig = new THREE.Group(); rig.add(camera);
  const face = panel.group.children.find(object => object.material?.map);
  const view = {camera, width: 800, height: 600, oversample: 1, maxTextureSize: 2048};
  try {
    const before = projectedSurfacePixels(face, camera, 4, 2, view);
    panel.ensureTextureResolution(view);
    const oldTextureWidth = panel.texture.image.width;
    rig.position.y = -3; // Deliberately do not update rig.matrixWorld externally.
    const nearer = projectedSurfacePixels(face, camera, 4, 2, view);
    near(nearer.width / before.width, (8 - panel.topY) / (5 - panel.topY));
    panel.ensureTextureResolution(view);
    assert.ok(panel.texture.image.width > oldTextureWidth, 'closer parent rig increases the texture budget');
    camera.zoom = 1.5; // Deliberately do not update projectionMatrix externally.
    const zoomed = projectedSurfacePixels(face, camera, 4, 2, view);
    near(zoomed.width, nearer.width * 1.5);
    camera.fov = 65;
    const wider = projectedSurfacePixels(face, camera, 4, 2, view);
    near(wider.width / zoomed.width, Math.tan(THREE.MathUtils.degToRad(25)) / Math.tan(THREE.MathUtils.degToRad(32.5)));
  } finally {panel.dispose();}
});

test('texture limits report inadequate native resolution instead of claiming clarity', () => {
  const panel = createPanel({width: 4, depth: 2, resolution: 64, canvasFactory});
  const camera = new THREE.OrthographicCamera(-4, 4, 3, -3, .1, 100);
  camera.position.set(0, 8, 0); camera.up.set(0, 0, -1); camera.lookAt(0, 0, 0);
  const view = {camera, width: 1280, height: 960, oversample: 1.5, maxTextureSize: 512};
  try {
    assert.equal(panel.textureDiagnostics().adequate, null, 'unmeasured is not a clarity claim');
    panel.ensureTextureResolution(view);
    const limited = panel.textureDiagnostics();
    assert.equal(limited.width, 512); near(limited.projectedWidth, 640);
    assert.equal(limited.adequate, false); assert.equal(limited.oversampleMet, false);
    near(limited.samplesPerProjectedPixel, .8);
    camera.zoom = .5;
    panel.ensureTextureResolution(view);
    assert.equal(panel.textureDiagnostics().adequate, true);
    assert.equal(panel.textureDiagnostics().oversampleMet, true);
  } finally {panel.dispose();}
});
