import test from 'node:test';
import assert from 'node:assert/strict';
import {Box3, BoxGeometry, Group, Mesh, MeshBasicMaterial, OrthographicCamera, PerspectiveCamera, Quaternion, Vector3} from 'three';
import {createScreenLabels, fitCameraToObject, layoutLabel, projectAnchor} from '../src/three-layout.mjs';

const close = (actual, expected, tolerance = 1e-6) => assert.ok(Math.abs(actual - expected) <= tolerance, `${actual} != ${expected}`);
const viewport = {x: 90, y: 40, width: 1000, height: 500};
function ortho() { const camera = new OrthographicCamera(-10, 10, 5, -5, 1, 100); camera.position.z = 10; camera.lookAt(0, 0, 0); return camera; }
function perspective() { const camera = new PerspectiveCamera(60, 2, 1, 20); camera.position.z = 10; camera.lookAt(0, 0, 0); return camera; }

test('nested local anchors include every parent rotation/scale/translation and current matrices', () => {
  const camera = ortho(), parent = new Group(), child = new Group();
  parent.position.set(2, 1, 0); parent.rotation.z = Math.PI / 2; parent.scale.setScalar(2);
  child.position.x = 1; parent.add(child);
  let p = projectAnchor({object: child, anchor: [.5, 0, 0], camera, viewport});
  close(p.worldPoint.x, 2); close(p.worldPoint.y, 4); close(p.x, 690); close(p.y, 90); assert.equal(p.visible, true);
  // No renderer call or manual updateMatrixWorld between these mutations and projection.
  parent.rotation.z = 0; parent.position.set(-2, 0, 0);
  p = projectAnchor({object: child, anchor: [.5, 0, 0], camera, viewport});
  close(p.x, 640); close(p.y, 290);
  camera.position.x = 1;
  p = projectAnchor({object: child, anchor: [.5, 0, 0], camera, viewport}); close(p.x, 590);
  parent.position.x = 2; camera.zoom = 2;
  p = projectAnchor({object: child, anchor: [.5, 0, 0], camera, viewport}); close(p.x, 990);
});

test('camera parent transforms are refreshed even before a renderer renders', () => {
  const camera = ortho(), rig = new Group(); rig.add(camera); rig.position.x = 3;
  let p = projectAnchor({anchor: [3, 0, 0], camera, viewport}); close(p.x, 590);
  rig.position.x = 5;
  p = projectAnchor({anchor: [3, 0, 0], camera, viewport}); close(p.x, 490);
});

for (const [name, makeCamera] of [['perspective', perspective], ['orthographic', () => { const c = ortho(); c.far = 20; return c; }]]) {
  test(`${name}: center, near/far and behind-camera visibility reasons are explicit`, () => {
    const camera = makeCamera();
    const project = anchor => projectAnchor({anchor, camera, viewport});
    const center = project([0, 0, 0]); close(center.x, 590); close(center.y, 290); assert.equal(center.reason, 'visible');
    assert.equal(project([0, 0, 11]).reason, 'behind-camera');
    assert.equal(project([0, 0, 9.5]).reason, 'near-clip');
    assert.equal(project([0, 0, -15]).reason, 'far-clip');
    assert.equal(project([100, 0, 0]).reason, 'outside-viewport');
    assert.equal(project([NaN, 0, 0]).reason, 'non-finite');
    assert.equal(project([0, 0, 9]).visible, true);
    assert.equal(project([0, 0, -10]).visible, true);
  });
}

test('hidden ancestors hide world labels, rather than leaving orphan annotations', () => {
  const parent = new Group(), child = new Group(); parent.add(child); parent.visible = false;
  assert.equal(projectAnchor({object: child, camera: ortho(), viewport}).reason, 'object-hidden');
});

test('leader begins at the real anchor and ends at the nearest label edge', () => {
  const result = layoutLabel({point: {x: 100, y: 100}, size: {width: 80, height: 30}, offset: [20, -10], verticalAlign: 'bottom'});
  assert.deepEqual(result.rectangle, {x: 120, y: 60, width: 80, height: 30});
  assert.deepEqual(result.leader, {from: {x: 100, y: 100}, to: {x: 120, y: 90}, visible: true});
  const intersecting = layoutLabel({point: [100, 100], size: {width: 80, height: 30}, align: 'center', verticalAlign: 'center'});
  assert.equal(intersecting.leader.visible, false);
});

test('offscreen label boxes remain offscreen unless explicitly constrained', () => {
  const options = {point: [95, 50], size: {width: 60, height: 20}, offset: [10, 0], bounds: {x: 0, y: 0, width: 100, height: 100}};
  const natural = layoutLabel(options); assert.equal(natural.rectangle.x, 105); assert.equal(natural.outOfBounds, true);
  const constrained = layoutLabel({...options, constrain: true}); assert.equal(constrained.rectangle.x, 40); assert.equal(constrained.outOfBounds, false);
  assert.deepEqual(constrained.leader.from, {x: 95, y: 50});
});

// Minimal DOM measurement adapter: tests inspect geometry/behavior, not source text.
class Element {
  constructor(document, tag) { this.ownerDocument = document; this.tagName = tag; this.style = {}; this.attributes = {}; this.children = []; this.textContent = ''; }
  setAttribute(key, value) { this.attributes[key] = String(value); }
  removeAttribute(key) { delete this.attributes[key]; }
  appendChild(child) { this.children.push(child); child.parentElement = this; return child; }
  removeChild(child) { this.children.splice(this.children.indexOf(child), 1); child.parentElement = null; }
  remove() { this.parentElement?.removeChild(this); }
  get firstChild() { return this.children[0]; }
  getBoundingClientRect() { return this.rect; }
  getBBox() {
    const size = Number(this.attributes['font-size']);
    const boxes = this.children.map(span => ({x: Number(span.attributes.x), y: Number(span.attributes.y) - size * .8,
      width: span.textContent.length * size * .55, height: size}));
    const left = Math.min(...boxes.map(b => b.x)), top = Math.min(...boxes.map(b => b.y));
    return {x: left, y: top, width: Math.max(...boxes.map(b => b.x + b.width)) - left, height: Math.max(...boxes.map(b => b.y + b.height)) - top};
  }
}
function dom({scale = 1} = {}) {
  const document = {defaultView: {getComputedStyle: () => ({position: 'relative'})}, fonts: {ready: Promise.resolve()}};
  document.createElementNS = (_, tag) => new Element(document, tag);
  const container = new Element(document, 'div'), canvas = new Element(document, 'canvas');
  Object.assign(container, {clientWidth: 1200, clientHeight: 700, offsetWidth: 1200, offsetHeight: 700,
    rect: {left: 50, top: 25, width: 1200 * scale, height: 700 * scale}});
  Object.assign(canvas, {width: 2000, height: 1000, clientWidth: 1000, clientHeight: 500,
    rect: {left: 50 + 100 * scale, top: 25 + 70 * scale, width: 1000 * scale, height: 500 * scale}});
  container.appendChild(canvas);
  return {container, canvas};
}

test('SVG screen labels use CSS viewport offsets and never double-apply drawing-buffer DPR', () => {
  const nodes = dom(), camera = ortho(), object = new Group();
  const labels = createScreenLabels({...nodes, camera});
  labels.addWorld({id: 'part', object, text: '喷头', offset: [20, -12]});
  let state = labels.update();
  assert.deepEqual(state.viewport, {x: 100, y: 70, width: 1000, height: 500});
  assert.deepEqual(state.labels[0].projectedAnchor, {x: 600, y: 320});
  const firstBox = state.labels[0].labelBox;
  nodes.canvas.width = 4000; nodes.canvas.height = 2000;
  state = labels.update(); assert.deepEqual(state.labels[0].labelBox, firstBox);
  assert.deepEqual(state.labels[0].leader.from, {x: 600, y: 320});
  const b = state.labels[0].labelBox, to = state.labels[0].leader.to;
  assert.ok(to.x === b.x || to.x === b.x + b.width || to.y === b.y || to.y === b.y + b.height);
  labels.dispose(); assert.equal(nodes.container.children.length, 1);
});

test('a scaled stage still produces local CSS pixels rather than page pixels', () => {
  const nodes = dom({scale: .5}); const labels = createScreenLabels({...nodes, camera: ortho()});
  labels.addWorld({id: 'center', text: '中心', anchor: [0, 0, 0]});
  const d = labels.update(); assert.deepEqual(d.viewport, {x: 100, y: 70, width: 1000, height: 500});
  assert.deepEqual(d.labels[0].projectedAnchor, {x: 600, y: 320}); labels.dispose();
});

test('HUD stays fixed while world labels move, and labels never inherit object scale', () => {
  const nodes = dom(), camera = ortho(), parent = new Group(), object = new Group(); parent.add(object);
  const labels = createScreenLabels({...nodes, camera});
  labels.addWorld({id: 'world', object, anchor: [1, 0, 0], text: '部件'});
  labels.addHud({id: 'hud', position: [30, 20], text: '固定说明'});
  const first = labels.update();
  parent.rotation.z = Math.PI / 2; parent.scale.setScalar(3); parent.position.x = 2;
  camera.position.x = .5;
  const second = labels.update();
  assert.notDeepEqual(second.labels[0].projectedAnchor, first.labels[0].projectedAnchor);
  close(second.labels[0].labelBox.width, first.labels[0].labelBox.width);
  close(second.labels[0].labelBox.height, first.labels[0].labelBox.height);
  assert.deepEqual(second.labels[1].labelBox, first.labels[1].labelBox);
  labels.setText('world', '更长的部件名称');
  assert.ok(labels.update().labels[0].labelBox.width > first.labels[0].labelBox.width);
  labels.remove('world'); assert.equal(labels.diagnostics().labels.length, 1); labels.dispose();
});

test('hidden projection diagnostics retain the real anchor and state; no edge clamping', () => {
  const nodes = dom(), object = new Group(); object.position.z = 11;
  const labels = createScreenLabels({...nodes, camera: perspective()});
  labels.addWorld({id: 'hidden', object, text: '后方'});
  let d = labels.update().labels[0]; assert.equal(d.visible, false); assert.equal(d.reason, 'behind-camera'); assert.equal(d.labelBox, null);
  object.position.set(100, 0, 0);
  d = labels.update().labels[0]; assert.equal(d.reason, 'outside-viewport'); assert.ok(d.projectedAnchor.x > 1100);
  object.position.set(0, 0, 0);
  d = labels.update().labels[0]; assert.equal(d.visible, true); assert.ok(d.labelBox.width > 0); labels.dispose();
});

function corners(box) {
  const result = [];
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) result.push([x, y, z]);
  return result;
}
for (const kind of ['perspective', 'orthographic']) {
  test(`${kind} fit retains direction/object transforms and respects asymmetric title padding`, () => {
    const parent = new Group(), object = new Mesh(new BoxGeometry(2, 6, 2), new MeshBasicMaterial());
    parent.rotation.y = .3; parent.position.set(2, 1, -1); parent.scale.set(1.5, .8, 1.2); object.rotation.z = .12; object.scale.set(1.2, 1, .8); parent.add(object);
    const camera = kind === 'perspective' ? new PerspectiveCamera(35, 1, .1, 1000) : new OrthographicCamera(-4, 6, 5, -3, .1, 1000);
    camera.position.set(5, 4, 10); camera.lookAt(2, 1, -1);
    const rotation = camera.quaternion.clone();
    const original = {position: object.position.clone(), rotation: object.quaternion.clone(), scale: object.scale.clone()};
    const view = {x: 80, y: 30, width: 1000, height: 700}, padding = {left: 40, right: 60, top: 145, bottom: 45};
    const result = fitCameraToObject(camera, parent, {viewport: view, padding});
    close(camera.quaternion.angleTo(rotation), 0);
    assert.ok(object.position.equals(original.position)); assert.ok(object.quaternion.equals(original.rotation)); assert.ok(object.scale.equals(original.scale));
    const box = new Box3().setFromObject(parent, true);
    for (const anchor of corners(box)) {
      const p = projectAnchor({anchor, camera, viewport: view}); assert.equal(p.visible, true);
      assert.ok(p.x >= view.x + padding.left - .001 && p.x <= view.x + view.width - padding.right + .001);
      assert.ok(p.y >= view.y + padding.top - .001 && p.y <= view.y + view.height - padding.bottom + .001);
    }
    assert.ok(result.target.distanceTo(result.center) > 0, 'asymmetric padding must move the optical target');
    object.geometry.dispose(); object.material.dispose();
  });
}

test('perspective fit also accounts for camera lens and view offsets', () => {
  const object = new Mesh(new BoxGeometry(2, 4, 3), new MeshBasicMaterial());
  const camera = new PerspectiveCamera(40, 1, .1, 100); camera.position.set(3, 2, 8); camera.lookAt(0, 0, 0); camera.filmOffset = 4;
  camera.setViewOffset(1800, 1200, 300, 100, 900, 600);
  const view = {x: 0, y: 0, width: 900, height: 600};
  fitCameraToObject(camera, object, {viewport: view, padding: {top: 90, bottom: 30, left: 20, right: 40}});
  for (const anchor of corners(new Box3().setFromObject(object))) {
    const p = projectAnchor({anchor, camera, viewport: view});
    assert.ok(p.x >= 20 - .001 && p.x <= 860 + .001 && p.y >= 90 - .001 && p.y <= 570 + .001);
  }
  object.geometry.dispose(); object.material.dispose();
});

test('invalid viewports, exhausted fit padding and empty objects fail clearly', () => {
  assert.throws(() => projectAnchor({camera: ortho(), viewport: {width: 0, height: 100}}), RangeError);
  assert.throws(() => fitCameraToObject(ortho(), new Group(), {viewport}), Error);
  assert.throws(() => fitCameraToObject(ortho(), new Group(), {viewport, padding: 600}), RangeError);
});

test('orthographic fitting includes a cropped camera view, not just its base frustum', () => {
  const object = new Mesh(new BoxGeometry(3, 5, 2), new MeshBasicMaterial());
  const camera = ortho(); camera.setViewOffset(2000, 1000, 250, 80, 1000, 500);
  fitCameraToObject(camera, object, {viewport, padding: {top: 85, bottom: 25, left: 30, right: 40}});
  for (const anchor of corners(new Box3().setFromObject(object))) {
    const p = projectAnchor({anchor, camera, viewport});
    assert.ok(p.x >= 120 - .001 && p.x <= 1050 + .001 && p.y >= 125 - .001 && p.y <= 515 + .001);
  }
  object.geometry.dispose(); object.material.dispose();
});

test('a scaled camera rig fails fitting explicitly instead of silently cropping the object', () => {
  const object = new Mesh(new BoxGeometry(1, 1, 1), new MeshBasicMaterial());
  const rig = new Group(), camera = ortho(); rig.scale.set(2, 1, 1); rig.add(camera);
  assert.throws(() => fitCameraToObject(camera, object, {viewport}), RangeError);
  object.geometry.dispose(); object.material.dispose();
});
