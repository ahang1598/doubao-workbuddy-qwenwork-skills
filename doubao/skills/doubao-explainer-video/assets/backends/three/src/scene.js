import * as THREE from 'three';
import {createScreenLabels, fitCameraToObject} from './three-layout.mjs';
import {assertLayoutFrame} from '../layout/layout.mjs';

// A small real-WebGL smoke scene. Replace its geometry for the actual subject.
// Keep the screen-label/viewport/font contracts when adapting it.
export async function setup({canvas, stage = canvas.parentElement, width, height, fps, frames, seed, fontFamily = 'CodeVideo'}) {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, preserveDrawingBuffer: true});
  renderer.debug.checkShaderErrors = true;
  renderer.debug.onShaderError = (gl, program, vertex, fragment) => {
    throw new Error(`[THREE_SHADER_ERROR] ${gl.getProgramInfoLog(program) || ''}\n${gl.getShaderInfoLog(vertex) || ''}\n${gl.getShaderInfoLog(fragment) || ''}`);
  };
  renderer.setPixelRatio(1); renderer.setSize(width, height, false);
  renderer.setClearColor('#111827'); renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
  camera.position.set(0, 0.4, 7); camera.lookAt(0, 0, 0);
  scene.add(new THREE.HemisphereLight('#bce7ff', '#333048', 2.3));
  const key = new THREE.DirectionalLight('#ffffff', 3); key.position.set(3, 4, 5); scene.add(key);
  const parent = new THREE.Group(), pivot = new THREE.Group(); scene.add(parent); parent.add(pivot);
  const coreGeometry = new THREE.IcosahedronGeometry(0.72, 1);
  const coreMaterial = new THREE.MeshStandardMaterial({color: '#63ddc5', roughness: 0.45, metalness: 0.2, flatShading: true});
  const core = new THREE.Mesh(coreGeometry, coreMaterial); pivot.add(core);
  const ringGeometry = new THREE.TorusGeometry(1.28, 0.018, 8, 96);
  const ringMaterial = new THREE.MeshBasicMaterial({color: '#9daace'});
  const ringA = new THREE.Mesh(ringGeometry, ringMaterial); ringA.rotation.x = Math.PI * 0.5; pivot.add(ringA);
  const ringB = new THREE.Mesh(ringGeometry, ringMaterial); ringB.rotation.y = Math.PI * 0.5; pivot.add(ringB);
  const orbGeometry = new THREE.SphereGeometry(0.12, 20, 12);
  const orbMaterial = new THREE.MeshStandardMaterial({color: '#ffce73', roughness: 0.4});
  const orb = new THREE.Mesh(orbGeometry, orbMaterial); pivot.add(orb);
  const px = width / 1920;
  fitCameraToObject(camera, parent, {viewport: {width, height}, padding: {top: height * .22, bottom: height * .22, left: width * .25, right: width * .25}});
  const labels = createScreenLabels({camera, canvas, container: stage, fontFamily,
    fontSize: 32 * px, padding: 10 * px, lineWidth: Math.max(1, 2 * px)});
  labels.addHud({id: 'title', text: '三维场景 · 部件标注跟随', position: [width * .05625, height * .065], fontSize: 48 * px, backgroundOpacity: 0});
  labels.addHud({id: 'footer', text: '', position: [width * .05625, height * .92], fontSize: 26 * px, backgroundOpacity: 0});
  labels.addWorld({id: 'core', object: core, anchor: [0, .35, 0], text: '中心部件', offset: [-140 * px, -70 * px], align: 'right'});
  labels.addWorld({id: 'orb', object: orb, anchor: [0, 0, 0], text: '运动部件', offset: [65 * px, 35 * px], verticalAlign: 'top', color: '#ffdf9a'});
  let lastLayout, frameCount = 0, lastFrame = 0;
  return {
    renderFrame(frame) {
      lastFrame = frame;
      const time = frame / fps;
      const progress = frames === 1 ? 1 : frame / (frames - 1);
      const angle = time * 1.2 + (seed % 360) * Math.PI / 180;
      parent.position.set(.16 * Math.sin(time), .04 * Math.cos(time), 0);
      parent.scale.set(1 + .035 * Math.sin(time), 1, 1);
      pivot.rotation.set(0.3 + Math.sin(time * 0.6) * 0.12, progress * Math.PI * 0.7, 0.1);
      core.rotation.set(0.2, time * 0.6, 0.1);
      orb.position.set(Math.cos(angle) * 1.28, 0, Math.sin(angle) * 1.28);
      renderer.render(scene, camera);
      labels.setText('footer', `Three.js · 当前帧 ${frame} / ${frames - 1} · 内部无声回归画面`);
      const state = labels.update();
      lastLayout = {frame, viewport: {width, height}, boxes: state.labels.filter(item => item.visible).map(item => ({id: item.id, ...item.labelBox}))};
      assertLayoutFrame(lastLayout); frameCount++;
    },
    diagnostics() {
      if (renderer.getContext().isContextLost()) throw new Error('[THREE_CONTEXT_LOST] WebGL context was lost.');
      const size = renderer.getDrawingBufferSize(new THREE.Vector2());
      return {engine: 'three', drawCalls: renderer.info.render.calls, triangles: renderer.info.render.triangles,
        frame: lastFrame, drawingBuffer: {width: size.x, height: size.y}, antialias: renderer.getContext().getContextAttributes().antialias,
        screenLabels: labels.diagnostics(), layoutFrames: lastLayout ? [lastLayout] : [], layoutFramesChecked: frameCount,
        layoutScope: 'declared-labels-checked-each-render-call'};
    },
    dispose() {
      for (const item of [coreGeometry, coreMaterial, ringGeometry, ringMaterial, orbGeometry, orbMaterial]) item.dispose();
      labels.dispose(); renderer.dispose();
    },
  };
}
