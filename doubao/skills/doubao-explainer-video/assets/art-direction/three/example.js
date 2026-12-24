import * as THREE from 'three';
import {createStudio, disposeObject} from './studio.mjs';
import {wirePreviewUI} from './preview-export.js';

/** Original folding light: solid acrylic plates, moving brass hinges, machined base. */
export function createPleat({panels = 5, brass = '#a79b80', glass = '#b9d6cb'} = {}) {
  if (!Number.isInteger(panels) || panels < 3 || panels > 9) throw new RangeError('panels must be an integer from 3 to 9.');
  const object = new THREE.Group(); object.name = 'Pleat folding light';
  const metal = new THREE.MeshPhysicalMaterial({color: brass, metalness: 0.92, roughness: 0.31, anisotropy: 0.65});
  const dark = new THREE.MeshStandardMaterial({color: '#36433a', metalness: 0.7, roughness: 0.32});
  const acrylic = new THREE.MeshPhysicalMaterial({
    color: glass, metalness: 0, roughness: 0.13, transmission: 0.78,
    thickness: 0.075, ior: 1.49, attenuationColor: '#83b5a3', attenuationDistance: 1.2,
    clearcoat: 0.3, clearcoatRoughness: 0.15,
  });
  const amber = acrylic.clone();
  amber.color.set('#e9d1a8'); amber.attenuationColor.set('#d7ae70');
  const edge = new THREE.MeshPhysicalMaterial({color: '#729b89', metalness: 0, roughness: 0.22, transmission: 0.35, thickness: 0.075, ior: 1.49});
  const amberEdge = edge.clone(); amberEdge.color.set('#b99563');
  const diffuser = new THREE.MeshStandardMaterial({color: '#fff0d3', roughness: 0.5, emissive: '#ffe4ae', emissiveIntensity: 1.15});
  const mesh = (geometry, material, parent = object, casts = true) => {
    const m = new THREE.Mesh(geometry, material); m.castShadow = casts; m.receiveShadow = true; parent.add(m); return m;
  };
  const panelWidth = 0.49, baseWidth = panels * panelWidth + 0.03;
  const foot = mesh(roundedSlab(baseWidth - 0.11, 0.72, 0.055, 0.1), dark);
  foot.rotation.x = -Math.PI / 2; foot.position.y = 0.035;
  const base = mesh(roundedSlab(baseWidth, 0.78, 0.135, 0.13), metal);
  base.rotation.x = -Math.PI / 2; base.position.y = 0.13;
  const inset = mesh(roundedSlab(baseWidth - 0.12, 0.57, 0.018, 0.08), dark);
  inset.rotation.x = -Math.PI / 2; inset.position.y = 0.207;
  const control = mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.013, 40), metal);
  control.position.set(baseWidth * 0.36, 0.229, 0.21);
  const controlLine = mesh(new THREE.BoxGeometry(0.002, 0.001, 0.018), dark);
  controlLine.position.set(control.position.x, 0.2365, 0.21);

  const shade = new THREE.Group(); object.add(shade);
  const geometry = roundedSlab(panelWidth - 0.028, 2.12, 0.065, 0.05);
  const leaves = [], joints = [];
  for (let i = 0; i < panels; i++) {
    const warm = i === panels - 2;
    const leaf = mesh(geometry, warm ? [amber, amberEdge] : [acrylic, edge], shade, false);
    // Three's standard shadow maps treat transmission as opaque. Clear plates therefore
    // do not cast an artificial solid shadow; metal hardware supplies the contact cues.
    leaf.position.y = 1.43; leaves.push(leaf);
  }
  const rodGeometry = new THREE.CylinderGeometry(0.017, 0.017, 2.22, 20);
  const collarGeometry = new THREE.CylinderGeometry(0.027, 0.027, 0.065, 24);
  const stripGeometry = new THREE.BoxGeometry(0.016, 2.06, 0.019);
  for (let i = 0; i <= panels; i++) {
    const hinge = new THREE.Group(); shade.add(hinge); joints.push(hinge);
    const rod = mesh(rodGeometry, metal, hinge); rod.position.y = 1.37;
    for (const y of [0.29, 0.69, 2.04, 2.45]) {
      const collar = mesh(collarGeometry, metal, hinge); collar.position.y = y;
    }
    const led = mesh(stripGeometry, diffuser, hinge, false);
    led.position.set(0, 1.38, -0.025);
  }
  // Small point lights make the emitting strips influence the base; no bloom is needed.
  const warmLight = new THREE.PointLight('#ffdb9a', 0.7, 3, 2);
  warmLight.position.set(0.6, 0.45, -0.12); object.add(warmLight);
  const coolLight = new THREE.PointLight('#bcdde6', 0.45, 3, 2);
  coolLight.position.set(-0.6, 0.45, 0.15); object.add(coolLight);
  let disposed = false;
  return {
    object,
    setTime(seconds) {
      if (!Number.isFinite(seconds)) throw new TypeError('Time must be finite.');
      const time = ((seconds % 4) + 4) % 4, phase = time * Math.PI / 2;
      const fold = 0.57 + 0.17 * Math.cos(phase);
      // Every hinge is recomputed from absolute time, including when seeking backwards.
      const points = [new THREE.Vector3()];
      for (let i = 0; i < panels; i++) {
        const angle = (i % 2 ? -1 : 1) * fold;
        points.push(points[i].clone().add(new THREE.Vector3(panelWidth * Math.cos(angle), 0, -panelWidth * Math.sin(angle))));
      }
      const centerX = (points[0].x + points[panels].x) / 2;
      const centerZ = -panelWidth * Math.sin(fold) / 2;
      joints.forEach((joint, i) => joint.position.set(points[i].x - centerX, 0, points[i].z - centerZ));
      leaves.forEach((leaf, i) => {
        leaf.position.x = (points[i].x + points[i + 1].x) / 2 - centerX;
        leaf.position.z = (points[i].z + points[i + 1].z) / 2 - centerZ;
        leaf.rotation.y = (i % 2 ? -1 : 1) * fold;
      });
      object.rotation.y = -0.1 + Math.sin(phase) * 0.11;
    },
    dispose() { if (!disposed) { disposed = true; disposeObject(object); } },
  };
}

function roundedSlab(width, height, depth, radius) {
  const x = -width / 2, y = -height / 2, s = new THREE.Shape();
  s.moveTo(x + radius, y); s.lineTo(x + width - radius, y);
  s.quadraticCurveTo(x + width, y, x + width, y + radius);
  s.lineTo(x + width, y + height - radius);
  s.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
  s.lineTo(x + radius, y + height);
  s.quadraticCurveTo(x, y + height, x, y + height - radius);
  s.lineTo(x, y + radius); s.quadraticCurveTo(x, y, x + radius, y);
  const geometry = new THREE.ExtrudeGeometry(s, {
    depth: depth - 0.012, bevelEnabled: true, bevelSize: 0.006, bevelThickness: 0.006,
    bevelSegments: 3, steps: 1, curveSegments: 12,
  });
  geometry.translate(0, 0, -(depth - 0.012) / 2);
  return geometry;
}

/** The same deterministic interface as the Three browser scene runtime. */
export async function setup({canvas, width = 1280, height = 720, fps = 30}) {
  if (!Number.isFinite(fps) || fps <= 0) throw new RangeError('fps must be positive and finite.');
  const studio = createStudio({canvas, width, height, environmentIntensity: 1.05,
    view: {viewHeight: 3.48, target: [0, 1.27, 0], direction: [3.8, 2.1, 9], shiftX: -0.208},
  });
  studio.renderer.debug.checkShaderErrors = true;
  studio.renderer.debug.onShaderError = (gl, program, vertex, fragment) => {
    throw new Error(`[THREE_SHADER_ERROR] ${gl.getProgramInfoLog(program)}\n${gl.getShaderInfoLog(vertex)}\n${gl.getShaderInfoLog(fragment)}`);
  };
  const sculpture = createPleat(); studio.content.add(sculpture.object);
  return {
    ...studio,
    setTime(t) { sculpture.setTime(t); studio.render(); },
    renderFrame(frame) { sculpture.setTime(frame / fps); studio.render(); },
    diagnostics() {
      if (studio.renderer.getContext().isContextLost()) throw new Error('[THREE_CONTEXT_LOST]');
      return {engine: 'three', drawCalls: studio.renderer.info.render.calls, triangles: studio.renderer.info.render.triangles};
    },
    dispose() { sculpture.dispose(); studio.dispose(); },
  };
}

const demoCanvas = typeof document !== 'undefined' && document.querySelector('canvas[data-pleat-demo]');
if (demoCanvas) {
  const params = new URLSearchParams(location.search);
  const initial = Number(params.get('t') ?? 0);
  setup({canvas: demoCanvas}).then(async preview => {
    await document.fonts.ready;
    const cleanupUI = wirePreviewUI(preview, {canvas: demoCanvas,
      initialTime: Number.isFinite(initial) ? initial : 0, autoplay: params.get('play') === '1'});
    window.__artPreview = preview; window.__setTime = t => preview.setTime(t);
    document.documentElement.dataset.ready = 'true';
    addEventListener('pagehide', () => { cleanupUI(); preview.dispose(); }, {once: true});
  }).catch(error => {
    console.error(error); document.querySelector('[data-error]').textContent = `预览初始化失败：${error.message}`;
  });
}
