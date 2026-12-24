import assert from 'node:assert/strict';
import * as THREE from 'three';
import {createSculpture} from './scene.mjs';
const scene = createSculpture();
const snapshot = () => {
  const values = []; scene.object.traverse(node => values.push(...node.matrixWorld.elements)); return values;
};
scene.setTime(1.3); const expected = snapshot();
for (const t of [0, 0.2, 1, 2, 3, 10, -1, 2.5]) {
  scene.setTime(t);
  scene.object.traverse(node => {
    assert(node.matrixWorld.elements.every(Number.isFinite));
    if (!node.isMesh) return;
    assert(Math.abs(node.matrixWorld.determinant()) > 1e-6, 'A rendered solid must not collapse under its transform.');
    node.geometry.computeBoundingBox();
    const extent = node.geometry.boundingBox.getSize(new THREE.Vector3());
    assert(Math.min(extent.x, extent.y, extent.z) > 0, 'All sculpture geometry must have local thickness.');
  });
}
scene.setTime(1.3); assert.deepEqual(snapshot(), expected, 'Seeking must restore the same geometry state.');
assert.throws(() => scene.setTime(NaN));
scene.dispose(); scene.dispose(); assert.throws(() => scene.setTime(0));
console.log('Sculpture: finite 3D transforms, local thickness, random seek and disposal verified.');
