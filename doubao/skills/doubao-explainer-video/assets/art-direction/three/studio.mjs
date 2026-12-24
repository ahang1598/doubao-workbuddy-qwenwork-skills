import * as THREE from 'three';

/** Explicit, optional product-lighting rig. Nothing runs on import. */
export function createStudio({
  canvas, width = 1920, height = 1080, pixelRatio = 1,
  renderer: externalRenderer, camera: externalCamera,
  background = '#e9e5dc', floorColor = '#e9e5dc', floorY = 0,
  exposure = 1, environmentIntensity = 0.85,
  environmentColors = ['#fff0d8', '#c7e4ef', '#ffffff'],
  keyIntensity = 3.2, fillIntensity = 0.7,
  keyPosition = [-3, 7, 5], shadows = true, shadowSize = 2048,
  view = {},
} = {}) {
  positive(width, 'width'); positive(height, 'height'); positive(pixelRatio, 'pixelRatio');
  const renderer = externalRenderer ?? new THREE.WebGLRenderer({
    canvas, antialias: true, alpha: false, preserveDrawingBuffer: true,
  });
  // Save shared-renderer settings, so disposing this rig does not change its next scene.
  const previous = {
    outputColorSpace: renderer.outputColorSpace, toneMapping: renderer.toneMapping,
    toneMappingExposure: renderer.toneMappingExposure,
    shadowEnabled: renderer.shadowMap.enabled, shadowType: renderer.shadowMap.type,
    size: renderer.getSize(new THREE.Vector2()), pixelRatio: renderer.getPixelRatio(),
  };
  renderer.setPixelRatio(pixelRatio); renderer.setSize(width, height, false);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = exposure;
  renderer.shadowMap.enabled = shadows;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(background);
  scene.environmentIntensity = environmentIntensity;
  const content = new THREE.Group();
  content.name = 'studio-content'; scene.add(content);

  // Large softboxes live only in the reflection environment, never in the shot.
  // This provides metal highlights without an HDRI download or a global light preset.
  const room = new THREE.Scene();
  room.background = new THREE.Color('#393934');
  const panels = [
    {at: [-4, 5, 4], size: [4.5, 6], color: environmentColors[0], power: 6},
    {at: [5, 3, 1], size: [2, 5], color: environmentColors[1], power: 3.5},
    {at: [0, 6, -3], size: [5, 3], color: environmentColors[2], power: 4.5},
  ];
  for (const p of panels) {
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(...p.size),
      new THREE.MeshBasicMaterial({color: new THREE.Color(p.color).multiplyScalar(p.power), side: THREE.DoubleSide}));
    panel.position.fromArray(p.at); panel.lookAt(0, 1, 0); room.add(panel);
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  let environment;
  try { environment = pmrem.fromScene(room, 0.08, 0.1, 30); }
  finally { disposeObject(room); pmrem.dispose(); }
  scene.environment = environment.texture;

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 200),
    new THREE.MeshStandardMaterial({color: floorColor, roughness: 0.92, metalness: 0}));
  floor.rotation.x = -Math.PI / 2; floor.position.y = floorY;
  floor.receiveShadow = shadows; scene.add(floor);
  const key = new THREE.DirectionalLight('#fff8ed', keyIntensity);
  key.position.fromArray(keyPosition); key.target.position.set(0, 1.5, 0);
  key.castShadow = shadows; key.shadow.mapSize.set(shadowSize, shadowSize);
  Object.assign(key.shadow.camera, {left: -4, right: 4, top: 5, bottom: -3, near: 0.5, far: 20});
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.normalBias = 0.018; key.shadow.bias = -0.00012;
  scene.add(key, key.target);
  const fill = new THREE.HemisphereLight('#f4f5ef', '#85755d', fillIntensity);
  scene.add(fill);
  const camera = externalCamera ?? new THREE.OrthographicCamera();
  // Supplied cameras retain their pose/frustum. Use composeCamera explicitly to reframe.
  if (!externalCamera) composeCamera(camera, {aspect: width / height, ...view});
  let disposed = false;
  return {
    renderer, scene, camera, content, floor, key, fill,
    resize(nextWidth, nextHeight, nextPixelRatio = renderer.getPixelRatio()) {
      if (disposed) throw new Error('Studio has been disposed.');
      positive(nextWidth, 'width'); positive(nextHeight, 'height'); positive(nextPixelRatio, 'pixelRatio');
      renderer.setPixelRatio(nextPixelRatio); renderer.setSize(nextWidth, nextHeight, false);
      if (camera.isPerspectiveCamera) camera.aspect = nextWidth / nextHeight;
      else if (camera.isOrthographicCamera) {
        const center = (camera.left + camera.right) / 2;
        const halfWidth = (camera.top - camera.bottom) * nextWidth / nextHeight / 2;
        camera.left = center - halfWidth; camera.right = center + halfWidth;
      }
      camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
    },
    render() { if (disposed) throw new Error('Studio has been disposed.'); renderer.render(scene, camera); },
    dispose() {
      if (disposed) return;
      disposed = true;
      scene.environment = null; environment.dispose(); key.dispose();
      disposeObject(floor); scene.clear();
      // Content ownership stays with the caller: dispose its geometry/materials separately.
      if (!externalRenderer) renderer.dispose();
      else {
        renderer.outputColorSpace = previous.outputColorSpace;
        renderer.toneMapping = previous.toneMapping;
        renderer.toneMappingExposure = previous.toneMappingExposure;
        renderer.shadowMap.enabled = previous.shadowEnabled;
        renderer.shadowMap.type = previous.shadowType;
        renderer.setPixelRatio(previous.pixelRatio);
        renderer.setSize(previous.size.x, previous.size.y, false);
      }
    },
  };
}

/** Orthographic framing; shiftX < 0 reserves room at the left of the shot. */
export function composeCamera(camera, {
  aspect = 16 / 9, viewHeight = 4.5, target = [0, 1.7, 0],
  direction = [2.6, 1.2, 9], distance = 12, shiftX = 0, shiftY = 0,
} = {}) {
  if (!camera.isOrthographicCamera) throw new TypeError('composeCamera requires an OrthographicCamera.');
  positive(aspect, 'aspect'); positive(viewHeight, 'viewHeight'); positive(distance, 'distance');
  const aim = vector(target, 'target'), ray = vector(direction, 'direction');
  if (ray.lengthSq() < 1e-12) throw new RangeError('direction must be non-zero.');
  if (![shiftX, shiftY].every(Number.isFinite)) throw new TypeError('Camera shifts must be finite.');
  camera.position.copy(aim).addScaledVector(ray.normalize(), distance);
  camera.lookAt(aim);
  camera.left = (shiftX - 0.5) * viewHeight * aspect;
  camera.right = (shiftX + 0.5) * viewHeight * aspect;
  camera.top = (shiftY + 0.5) * viewHeight;
  camera.bottom = (shiftY - 0.5) * viewHeight;
  camera.near = 0.01; camera.far = Math.max(100, distance * 4);
  camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
  return camera;
}

/** Dispose owned meshes only; texture ownership is intentionally explicit. */
export function disposeObject(object, {textures = []} = {}) {
  const resources = new Set(textures);
  object.traverse(node => {
    if (node.geometry) resources.add(node.geometry);
    for (const material of Array.isArray(node.material) ? node.material : [node.material]) {
      if (material) resources.add(material);
    }
  });
  for (const resource of resources) resource.dispose();
  object.removeFromParent();
}

function positive(value, name) {
  if (!Number.isFinite(value) || value <= 0) throw new RangeError(`${name} must be positive and finite.`);
}
function vector(value, name) {
  if (!Array.isArray(value) || value.length !== 3 || !value.every(Number.isFinite)) {
    throw new TypeError(`${name} must be a finite [x, y, z] array.`);
  }
  return new THREE.Vector3(...value);
}
