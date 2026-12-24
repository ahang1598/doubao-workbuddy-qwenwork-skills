import * as THREE from 'three';
import {createStudio, composeCamera, disposeObject} from '../../art-direction/three/studio.mjs';

/** Original material study. All visible solids are meshes, never rotated image cards. */
export function createSculpture() {
  const object = new THREE.Group();
  const moving = [];
  const material = (color, more = {}) => new THREE.MeshPhysicalMaterial({color, roughness: 0.25, ...more});
  const cream = material('#faf4e8', {roughness: 0.55});
  const orange = material('#f48049', {roughness: 0.22, clearcoat: 0.8, clearcoatRoughness: 0.15});
  const mint = material('#9ccfc2', {roughness: 0.2, clearcoat: 0.7});
  const lavender = material('#b8a8df', {roughness: 0.32});
  const gold = material('#d4be74', {metalness: 1, roughness: 0.15});
  const glass = material('#f3f6ff', {roughness: 0.07, transmission: 0.96, thickness: 0.9, ior: 1.45});
  const blue = material('#7cbcd8', {clearcoat: 0.8});
  const pink = material('#e8adc3', {roughness: 0.23, clearcoat: 0.65});
  const sphere = new THREE.SphereGeometry(1, 64, 32);
  function add(geometry, mat, at, scale = 1, casts = true) {
    const m = new THREE.Mesh(geometry, mat);
    m.position.fromArray(at); m.scale.setScalar(scale);
    m.castShadow = casts; m.receiveShadow = true;
    object.add(m); return m;
  }
  const base = add(new THREE.CylinderGeometry(1.22, 1.24, 0.24, 96, 1), cream, [0, 0.12, 0]);
  const knot = add(new THREE.TorusKnotGeometry(0.76, 0.255, 192, 32, 2, 3), orange, [0, 1.64, 0]);
  const halo = add(new THREE.TorusGeometry(0.39, 0.105, 28, 80), mint, [-1.82, 2.24, -0.1]);
  halo.rotation.set(0.42, 0.7, 0.15);
  add(sphere, glass, [-1.87, 0.62, 0.85], 0.58, false);
  add(sphere, gold, [1.85, 0.91, 0.12], 0.52);
  const pinkBall = add(sphere, pink, [2.05, 1.79, -0.2], 0.29);
  add(sphere, blue, [1.61, 0.29, 1.2], 0.27);
  const jewel = add(new THREE.IcosahedronGeometry(0.38, 1), lavender, [-1.44, 0.52, -0.72]);
  jewel.rotation.set(0.2, 0.5, 0.1);
  const stackGeometry = new THREE.CylinderGeometry(0.3, 0.3, 0.09, 64);
  for (let i = 0; i < 6; i++) add(stackGeometry, i % 2 ? cream : blue, [0.35, 0.048 + i * 0.095, 1.57]);
  moving.push([pinkBall, pinkBall.position.y, 0.075, 0.7]);
  let disposed = false;
  return {
    object, knot, base,
    setTime(seconds) {
      if (!Number.isFinite(seconds)) throw new TypeError('Time must be finite.');
      if (disposed) throw new Error('Scene is disposed.');
      const phase = seconds * Math.PI / 2;
      knot.rotation.set(0.12 + 0.12 * Math.sin(phase), phase * 0.35, 0.3 + 0.08 * Math.cos(phase));
      halo.rotation.y = 0.7 + 0.3 * Math.sin(phase + 0.2);
      for (const [m, y, amplitude, offset] of moving) m.position.y = y + amplitude * Math.sin(phase + offset);
      object.updateMatrixWorld(true);
    },
    dispose() { if (!disposed) { disposed = true; disposeObject(object); } },
  };
}

export async function setup({canvas, width = 1280, height = 720, fps = 30} = {}) {
  if (!Number.isFinite(fps) || fps <= 0) throw new RangeError('fps must be positive.');
  const studio = createStudio({canvas, width, height, background: '#efe5da', floorColor: '#efe5da',
    environmentIntensity: 0.88, exposure: 0.95, keyIntensity: 2.6,
    view: {viewHeight: 4.1, target: [0, 1.2, 0], direction: [2.4, 2.6, 9]},
  });
  const sculpture = createSculpture(); studio.content.add(sculpture.object);
  const setTime = t => {
    sculpture.setTime(t);
    const angle = 0.12 + 0.11 * Math.sin(t * 0.6);
    composeCamera(studio.camera, {aspect: width / height, viewHeight: 4.1,
      target: [0, 1.2, 0], direction: [Math.sin(angle) * 9, 2.5, Math.cos(angle) * 9]});
    studio.render();
  };
  return {
    setTime,
    renderFrame(frame) { if (!Number.isFinite(frame)) throw new TypeError('Frame must be finite.'); setTime(frame / fps); },
    diagnostics() {
      if (studio.renderer.getContext().isContextLost()) throw new Error('THREE_CONTEXT_LOST');
      return {engine: 'three', drawCalls: studio.renderer.info.render.calls, triangles: studio.renderer.info.render.triangles};
    },
    dispose() { sculpture.dispose(); studio.dispose(); },
  };
}
