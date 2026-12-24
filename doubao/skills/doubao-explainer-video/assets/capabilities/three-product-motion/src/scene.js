import * as THREE from 'three';
import plan from '../product-motion.json';
import fontUrl from '../public/fonts/NotoSansSC-Regular.otf';
import {createDock, createPanel, createTile, createButton, createToast, createActor, prepareProductFonts} from './product-motion/assets.mjs';
import {evaluateStory, DEFAULT_LAYOUT} from './product-motion/motion.mjs';
import {resolveEffects, configureRenderer, addStudioLighting, gradientBackground, makeContactShadow, createProductPipeline} from './product-motion/effects.mjs';

/** Editable reference scene. Geometry, motion and effects can also be used separately. */
export async function setup({canvas, width, height, fps, frames}) {
  const font = new FontFace('ProductMotion', `url(${JSON.stringify(fontUrl)})`);
  await font.load(); document.fonts.add(font);
  const common = {fontFamily: 'ProductMotion, sans-serif'};
  await prepareProductFonts(common);
  const settings = resolveEffects(plan.effects);
  const renderer = new THREE.WebGLRenderer({canvas, antialias: false, preserveDrawingBuffer: true});
  renderer.setSize(width, height, false); configureRenderer(renderer, settings);
  const scene = new THREE.Scene();
  const background = gradientBackground(); scene.background = background;
  const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 100);
  const lights = addStudioLighting(scene, settings);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), new THREE.ShadowMaterial({opacity: 0.16}));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true;
  // Shadow-only ground should not blur the background as an opaque surface.
  floor.userData.excludeFromProductDepth = true; scene.add(floor);

  const dock = createDock({...common, tileWidth: 1.4, tileDepth: 1.4, gap: 0.4, padding: 0.3, thickness: 0.3, tileThickness: 0.2, tileRadius: 0.22});
  dock.group.position.y = 0.12;
  const terminal = createPanel({...common, kind: 'terminal', width: 4.4, depth: 3, thickness: 0.18, title: 'A little command', lines: ['An idea starts here.']});
  terminal.group.position.set(-2.6, 0.52, -3.1);
  const file = createTile({...common, kind: 'file', width: 1.35, depth: 1.65, thickness: 0.18, radius: 0.18});
  file.group.position.set(0.4, 0.6, -3);
  const browser = createPanel({...common, kind: 'browser', width: 4, depth: 3.2, thickness: 0.14, title: plan.browserTitle, url: 'ideas.local / motion', lines: [plan.browserTitle, 'One click can start something.']});
  browser.group.position.set(4.3, 0.49, -4.3);
  const button = createButton({...common, width: 2.25, depth: 0.7, thickness: 0.2, label: plan.buttonLabel});
  button.group.position.set(4.4, 0.63, -3.1);
  const toast = createToast({...common, width: 3.3, depth: 0.9, title: plan.toastTitle, message: plan.toastMessage});
  toast.group.position.set(3.65, 1.4, -5.5);
  const actor = createActor({color: plan.actorColor, width: 0.86, depth: 0.64, bodyHeight: 0.63, legHeight: 0.15});
  const assets = [dock, terminal, file, browser, button, toast, actor];
  const texturedAssets = [...dock.tiles, terminal, file, browser, button, toast];
  const textureLimits = {maxTextureSize: renderer.capabilities.maxTextureSize,
    anisotropy: Math.min(8, renderer.capabilities.getMaxAnisotropy())};
  for (const asset of assets) scene.add(asset.group);
  const shadow = makeContactShadow({radius: 0.62, opacity: 0.24}); scene.add(shadow.mesh);

  const title = document.createElement('div');
  Object.assign(title.style, {position: 'absolute', left: '5.5%', top: '7%', color: '#41424d', fontFamily: 'ProductMotion, sans-serif', pointerEvents: 'none', maxWidth: '80%'});
  const heading = document.createElement('div'), caption = document.createElement('div');
  heading.textContent = plan.title; caption.textContent = plan.endCaption;
  Object.assign(heading.style, {fontSize: `${width * 0.034}px`, fontWeight: '700', letterSpacing: '-0.045em'});
  Object.assign(caption.style, {fontSize: `${width * 0.013}px`, marginTop: `${width * 0.006}px`, color: '#777784'});
  title.append(heading, caption); canvas.parentElement.append(title);
  // DOM explanations remain screen text. Only the actual product surface carries
  // perspective-painted terminal/button text; it is budgeted against its projection below.
  function updateTitleLayout() {
    const cssWidth = canvas.clientWidth || width, cssHeight = canvas.clientHeight || height;
    Object.assign(title.style, {left: `${canvas.offsetLeft + cssWidth * 0.055}px`, top: `${canvas.offsetTop + cssHeight * 0.07}px`, maxWidth: `${cssWidth * 0.8}px`});
    heading.style.fontSize = `${cssWidth * 0.034}px`;
    caption.style.fontSize = `${cssWidth * 0.013}px`; caption.style.marginTop = `${cssWidth * 0.006}px`;
  }
  updateTitleLayout();
  const resizeObserver = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(updateTitleLayout);
  resizeObserver?.observe(canvas);
  const pipeline = createProductPipeline({renderer, scene, camera, width, height, settings});
  let nominal = null;
  const duration = frames / fps;

  const surfacePoint = new THREE.Vector3(), surfaceNormal = new THREE.Vector3(), localProbe = new THREE.Vector3();
  const surfaceNormalMatrix = new THREE.Matrix3(), surfaceInverse = new THREE.Matrix4();
  function surfaceAt(asset, x, z, localTop = asset.topY) {
    for (let object = asset.group; object; object = object.parent) if (!object.visible) return null;
    asset.group.updateWorldMatrix(true, false);
    const matrix = asset.group.matrixWorld;
    surfacePoint.set(0, localTop, 0).applyMatrix4(matrix);
    surfaceNormal.set(0, 1, 0).applyMatrix3(surfaceNormalMatrix.getNormalMatrix(matrix)).normalize();
    if (Math.abs(surfaceNormal.y) < 1e-6) return null;
    const y = surfacePoint.y - (surfaceNormal.x * (x - surfacePoint.x) + surfaceNormal.z * (z - surfacePoint.z)) / surfaceNormal.y;
    localProbe.set(x, y, z).applyMatrix4(surfaceInverse.copy(matrix).invert());
    if (Math.abs(localProbe.x) > asset.width / 2 || Math.abs(localProbe.z) > asset.depth / 2) return null;
    return y;
  }
  function supportAt(x, z) {
    let y = 0;
    const base = surfaceAt(dock, x, z, dock.baseTopY);
    if (base !== null) y = Math.max(y, base);
    for (const asset of [...dock.tiles, terminal, file, browser, button]) {
      const surface = surfaceAt(asset, x, z);
      if (surface !== null) y = Math.max(y, surface);
    }
    return y;
  }
  function applyFrame(frame) {
    const state = evaluateStory(frame / fps, duration, DEFAULT_LAYOUT);
    nominal = state;
    dock.tiles.forEach((tile, index) => {tile.group.position.copy(tile.restPosition); tile.group.position.y -= state.tileImpulses[index] * 0.09;});
    terminal.group.position.y = 0.52 - state.terminalImpulse * 0.06;
    file.group.visible = state.fileOpacity > 0.001;
    file.group.scale.setScalar(Math.max(0.001, state.fileOpacity));
    file.group.position.y = 0.6 - state.fileImpulse * 0.07 + (1 - state.fileOpacity) * 0.3;
    button.group.position.y = 0.63 - state.buttonPress * 0.12 - state.buttonImpulse * 0.045;
    toast.group.visible = state.toastOpacity > 0.001;
    toast.group.scale.setScalar(Math.max(0.001, state.toastOpacity));
    toast.group.position.y = 1.4 + (1 - state.toastOpacity) * 0.45;
    const chars = Array.from(plan.terminalCommand);
    terminal.updateContent({command: '> ' + chars.slice(0, Math.floor(chars.length * state.terminalProgress)).join(''),
      lines: state.terminalProgress > 0.98 ? [plan.terminalResult] : [], status: state.terminalProgress > 0.98 ? 'READY' : ''});
    const a = state.actor;
    actor.group.position.set(a.pos.x, a.pos.y, a.pos.z);
    // Motion owns button pressing; the receiving object contributes impact only.
    if (['prepare', 'land', 'after'].includes(a.phase)) {
      let offset = 0;
      if (Math.abs(a.pos.z) < 0.01) {
        const index = DEFAULT_LAYOUT.dock.findIndex((point) => Math.abs(point.x - a.pos.x) < 0.01);
        if (index >= 0) offset = -state.tileImpulses[index] * 0.09;
      } else if (Math.abs(a.pos.x - DEFAULT_LAYOUT.terminal.x) < 0.01) offset = -state.terminalImpulse * 0.06;
      else if (Math.abs(a.pos.x - DEFAULT_LAYOUT.file.x) < 0.01) offset = -state.fileImpulse * 0.07;
      else if (Math.abs(a.pos.x - DEFAULT_LAYOUT.button.x) < 0.01) offset = -state.buttonImpulse * 0.045;
      actor.group.position.y += offset;
    }
    actor.group.rotation.y = a.yaw;
    actor.applyPose({scale: [a.bodyScale.x, a.bodyScale.y, a.bodyScale.z], lean: a.lean, limbSwing: a.limbSwing, armSwing: a.armSwing});
    const support = supportAt(a.pos.x, a.pos.z);
    shadow.update({x: a.pos.x, z: a.pos.z, y: support, height: actor.group.position.y - support});
    const c = state.camera;
    camera.position.set(c.position.x, c.position.y, c.position.z);
    camera.fov = c.fov; camera.lookAt(c.target.x, c.target.y, c.target.z);
    camera.updateProjectionMatrix(); camera.updateMatrixWorld(true);
    for (const asset of texturedAssets) asset.ensureTextureResolution({camera, width, height, ...textureLimits});
    const focusPoint = new THREE.Vector3().copy(actor.group.position).add(new THREE.Vector3(0, 0.35, 0));
    const focusDistance = -focusPoint.applyMatrix4(camera.matrixWorldInverse).z;
    title.style.opacity = String(state.endTitleOpacity);
    return {focusDistance};
  }

  // Reserve the largest projected text budget before the first GPU upload. A
  // close-up sought first must not make a later wide shot sharper than a fresh seek.
  let lastFrame = 0;
  function prepareTextureBudget() {
    for (let frame = 0; frame < frames; frame++) applyFrame(frame);
    applyFrame(lastFrame);
  }
  prepareTextureBudget();

  return {
    renderFrame(frame) {pipeline.render(frame, frames, applyFrame); lastFrame = frame;},
    resize(size, nextHeight) {
      const nextWidth = typeof size === 'object' ? size.width : size;
      nextHeight = typeof size === 'object' ? size.height : nextHeight;
      pipeline.resize(nextWidth, nextHeight); width = nextWidth; height = nextHeight;
      updateTitleLayout(); prepareTextureBudget();
    },
    diagnostics() {
      if (renderer.getContext().isContextLost()) throw new Error('[THREE_CONTEXT_LOST] Product scene context was lost.');
      let meshes = 0, triangles = 0;
      scene.traverse((object) => {if (object.isMesh) {meshes++; triangles += (object.geometry.index?.count ?? object.geometry.attributes.position?.count ?? 0) / 3;}});
      return {engine: 'three', capability: 'three-product-motion', revision: THREE.REVISION, meshes, triangles,
        actorPosition: actor.group.position.toArray(), actorPhase: nominal?.actor.phase, storyTime: nominal?.storyTime,
        cameraPosition: camera.position.toArray(), terminalTextureUploads: terminal.textureUploads,
        textures: texturedAssets.map(asset => ({name: asset.group.name, ...asset.textureDiagnostics()})), ...pipeline.diagnostics()};
    },
    dispose() {
      pipeline.dispose(); for (const asset of assets) asset.dispose(); shadow.dispose(); lights.dispose();
      floor.geometry.dispose(); floor.material.dispose(); background.dispose(); renderer.dispose();
      resizeObserver?.disconnect(); title.remove(); document.fonts.delete(font);
    },
  };
}
