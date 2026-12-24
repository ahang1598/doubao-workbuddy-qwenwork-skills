import * as THREE from 'three';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {BokehPass} from 'three/addons/postprocessing/BokehPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {FullScreenQuad} from 'three/addons/postprocessing/Pass.js';

export const QUALITY = Object.freeze({
  preview: {motionSamples: 1, depthOfField: false, shadowMapSize: 512, msaa: 0},
  balanced: {motionSamples: 1, depthOfField: false, shadowMapSize: 1024, msaa: 2},
  high: {motionSamples: 1, depthOfField: false, shadowMapSize: 2048, msaa: 4},
});

export function resolveEffects(settings = {}) {
  const quality = settings.quality ?? 'balanced';
  if (!Object.hasOwn(QUALITY, quality)) throw new Error('Unknown product-motion quality profile.');
  const result = {...QUALITY[quality], shutter: 0.45, aperture: 0.0007, maxBlur: 0.0045, exposure: 1.05, ...settings, quality};
  if (!Number.isSafeInteger(result.motionSamples) || result.motionSamples < 1 || result.motionSamples > 8) throw new Error('motionSamples must be an integer from 1 to 8.');
  if (typeof result.depthOfField !== 'boolean') throw new Error('depthOfField must be a boolean.');
  for (const [name, low, high] of [['shutter', 0, 1], ['aperture', 0, 0.025], ['maxBlur', 0, 0.02], ['exposure', 0.1, 4]]) {
    if (!Number.isFinite(result[name]) || result[name] < low || result[name] > high) throw new Error(`${name} is outside the supported range.`);
  }
  if (![256, 512, 1024, 2048].includes(result.shadowMapSize)) throw new Error('shadowMapSize must be 256, 512, 1024 or 2048.');
  if (![0, 2, 4].includes(result.msaa)) throw new Error('msaa must be 0, 2 or 4.');
  if (result.shutter === 0) result.motionSamples = 1;
  return result;
}

// Sub-frame positions are explicit inputs, never an accumulated previous frame.
export function sampleFrames(frame, totalFrames, samples = 1, shutter = 0.45) {
  if (!Number.isFinite(frame) || !Number.isSafeInteger(totalFrames) || totalFrames < 1 || frame < 0 || frame > totalFrames - 1) throw new Error('Invalid capture frame.');
  if (!Number.isSafeInteger(samples) || samples < 1 || samples > 8 || !Number.isFinite(shutter) || shutter < 0 || shutter > 1) throw new Error('Invalid shutter sampling.');
  if (samples === 1 || shutter === 0) return [frame];
  return Array.from({length: samples}, (_, i) => Math.min(totalFrames - 1, Math.max(0, frame + ((i + 0.5) / samples - 0.5) * shutter)));
}

export function configureRenderer(renderer, settings) {
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = settings.exposure;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.debug.checkShaderErrors = true;
  renderer.debug.onShaderError = (gl, program, vertex, fragment) => {
    throw new Error(`[PRODUCT_SHADER_ERROR] ${gl.getProgramInfoLog(program) || ''}\n${gl.getShaderInfoLog(vertex) || ''}\n${gl.getShaderInfoLog(fragment) || ''}`);
  };
}

export function addStudioLighting(scene, settings) {
  const ambient = new THREE.HemisphereLight('#e3edff', '#b49a87', 1.7);
  const key = new THREE.DirectionalLight('#fff0df', 3.0);
  key.position.set(-3.5, 9, 6); key.castShadow = true;
  key.shadow.mapSize.set(settings.shadowMapSize, settings.shadowMapSize);
  Object.assign(key.shadow.camera, {left: -10, right: 10, top: 10, bottom: -10, near: 0.5, far: 35});
  // LightShadow.updateMatrices() updates its view matrix, not this projection.
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.bias = -0.00015; key.shadow.normalBias = 0.018;
  const fill = new THREE.DirectionalLight('#bbd4ff', 0.8); fill.position.set(7, 5, -5);
  scene.add(ambient, key, fill);
  return {key, dispose() {scene.remove(ambient, key, fill); key.shadow.dispose();}};
}

export function gradientBackground(canvasFactory = (w, h) => Object.assign(document.createElement('canvas'), {width: w, height: h})) {
  const canvas = canvasFactory(32, 512), ctx = canvas.getContext('2d');
  const gradient = ctx.createLinearGradient(0, 0, 0, 512);
  gradient.addColorStop(0, '#d5e4f2'); gradient.addColorStop(0.48, '#f8ece6'); gradient.addColorStop(1, '#edc3ae');
  ctx.fillStyle = gradient; ctx.fillRect(0, 0, 32, 512);
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export function makeContactShadow({radius = 0.7, opacity = 0.22, canvasFactory = (w, h) => Object.assign(document.createElement('canvas'), {width: w, height: h})} = {}) {
  const canvas = canvasFactory(128, 128), ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(64, 64, 4, 64, 64, 61);
  g.addColorStop(0, 'rgba(38,28,24,0.85)'); g.addColorStop(0.45, 'rgba(38,28,24,0.3)'); g.addColorStop(1, 'rgba(38,28,24,0)');
  ctx.fillStyle = g; ctx.fillRect(0, 0, 128, 128);
  const texture = new THREE.CanvasTexture(canvas); texture.colorSpace = THREE.SRGBColorSpace;
  const material = new THREE.MeshBasicMaterial({map: texture, transparent: true, depthWrite: false, opacity, toneMapped: false});
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  mesh.rotation.x = -Math.PI / 2;
  mesh.userData.excludeFromProductDepth = true;
  return {mesh,
    update({x, y, z, height = 0, strength = 1}) {
      const altitude = Math.max(0, height);
      mesh.position.set(x, y + 0.008, z);
      mesh.scale.set(radius * (1 + altitude * 0.18), radius * (0.78 + altitude * 0.16), 1);
      material.opacity = opacity * strength / (1 + altitude * 0.65);
    },
    dispose() {mesh.geometry.dispose(); material.dispose(); texture.dispose();},
  };
}

// Contact-shadow sprites are visual approximations and must not write opaque
// rectangular depth into the DOF prepass.
class ProductBokehPass extends BokehPass {
  render(renderer, ...args) {
    const hidden = [];
    const background = this.scene.background;
    const overrideMaterial = this.scene.overrideMaterial;
    const clearColor = renderer.getClearColor(new THREE.Color());
    const clearAlpha = renderer.getClearAlpha();
    const autoClear = renderer.autoClear;
    const renderTarget = renderer.getRenderTarget();
    const shadowAutoUpdate = renderer.shadowMap.autoUpdate;
    const shadowNeedsUpdate = renderer.shadowMap.needsUpdate;
    this.scene.traverse((object) => {if (object.visible && object.userData.excludeFromProductDepth) {hidden.push(object); object.visible = false;}});
    // Three's texture-background material has allowOverride=false. Leaving it
    // enabled here paints color into packed depth instead of the far-plane clear.
    this.scene.background = null;
    // The beauty pass already refreshed shadows for this exact sub-frame.
    renderer.shadowMap.autoUpdate = false;
    renderer.shadowMap.needsUpdate = false;
    try {super.render(renderer, ...args);} finally {
      for (const object of hidden) object.visible = true;
      this.scene.background = background;
      this.scene.overrideMaterial = overrideMaterial;
      renderer.setClearColor(clearColor, clearAlpha);
      renderer.autoClear = autoClear;
      renderer.shadowMap.autoUpdate = shadowAutoUpdate;
      renderer.shadowMap.needsUpdate = shadowNeedsUpdate;
      renderer.setRenderTarget(renderTarget);
    }
  }
}

export function createProductPipeline({renderer, scene, camera, width, height, settings}) {
  const validateSize = (w, h) => {
    if (![w, h].every(value => Number.isSafeInteger(value) && value > 0)) throw new Error('Product viewport width and height must be positive integers.');
  };
  validateSize(width, height);
  // Width/height always mean output pixels, independent of the host display DPR.
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  if (camera.isPerspectiveCamera) {camera.aspect = width / height; camera.updateProjectionMatrix();}
  const target = new THREE.WebGLRenderTarget(width, height, {type: THREE.HalfFloatType});
  target.samples = Math.min(settings.msaa, renderer.capabilities.maxSamples ?? 0);
  const composer = new EffectComposer(renderer, target);
  composer.setPixelRatio(1);
  composer.renderToScreen = false;
  const main = new RenderPass(scene, camera); composer.addPass(main);
  const bokeh = settings.depthOfField ? new ProductBokehPass(scene, camera, {focus: 12, aperture: settings.aperture, maxblur: settings.maxBlur}) : null;
  if (bokeh) composer.addPass(bokeh);
  composer.setSize(width, height);
  const a = new THREE.WebGLRenderTarget(width, height, {type: THREE.HalfFloatType, depthBuffer: false});
  const b = a.clone();
  const material = new THREE.ShaderMaterial({
    uniforms: {previous: {value: null}, current: {value: null}, weight: {value: 1}},
    vertexShader: 'varying vec2 vUv; void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}',
    fragmentShader: 'uniform sampler2D previous;uniform sampler2D current;uniform float weight;varying vec2 vUv;void main(){vec4 c=texture2D(current,vUv);gl_FragColor=weight>=0.999?c:mix(texture2D(previous,vUv),c,weight);}',
    depthTest: false, depthWrite: false, blending: THREE.NoBlending, toneMapped: false,
  });
  const quad = new FullScreenQuad(material), output = new OutputPass(); output.renderToScreen = true;
  let sampled = 0;
  return {
    resize(nextWidth, nextHeight) {
      validateSize(nextWidth, nextHeight);
      width = nextWidth; height = nextHeight;
      renderer.setPixelRatio(1); renderer.setSize(width, height, false);
      composer.setPixelRatio(1); composer.setSize(width, height);
      a.setSize(width, height); b.setSize(width, height);
      if (camera.isPerspectiveCamera) {camera.aspect = width / height; camera.updateProjectionMatrix();}
      output.setSize(width, height);
    },
    render(frame, frames, applyFrame) {
      let previous = b, destination = a;
      const samples = sampleFrames(frame, frames, settings.motionSamples, settings.shutter);
      const renderTarget = renderer.getRenderTarget(), autoClear = renderer.autoClear;
      const overrideMaterial = scene.overrideMaterial;
      try {
        samples.forEach((sample, index) => {
          const state = applyFrame(sample);
          if (bokeh) bokeh.uniforms.focus.value = Math.max(camera.near + 0.01, state?.focusDistance ?? 12);
          // Explicit delta avoids EffectComposer's wall-clock fallback.
          composer.render(0);
          material.uniforms.previous.value = previous.texture;
          material.uniforms.current.value = composer.readBuffer.texture;
          material.uniforms.weight.value = 1 / (index + 1);
          renderer.setRenderTarget(destination); renderer.clear(); quad.render(renderer);
          [previous, destination] = [destination, previous];
        });
        // Accumulate linear light first, then tone-map and encode sRGB once.
        output.render(renderer, null, previous);
        sampled = samples.length;
      } finally {
        scene.overrideMaterial = overrideMaterial;
        renderer.autoClear = autoClear;
        renderer.setRenderTarget(renderTarget);
        applyFrame(frame); // Restore nominal scene state even after a failed pass.
      }
    },
    diagnostics() {return {quality: settings.quality, motionSamples: sampled, depthOfField: Boolean(bokeh), shadowMapSize: settings.shadowMapSize, msaa: target.samples,
      viewport: {width, height, pixelRatio: 1}, composerSize: {width: composer.readBuffer.width, height: composer.readBuffer.height},
      accumulationSize: {width: a.width, height: a.height},
      primaryRenderTargets: [composer.renderTarget1, composer.renderTarget2, a, b].map((buffer, index) => ({
        name: ['beauty-a', 'beauty-b', 'accumulation-a', 'accumulation-b'][index], width: buffer.width, height: buffer.height, samples: buffer.samples})),
      depthRenderTarget: bokeh ? {width: bokeh._renderTargetDepth.width, height: bokeh._renderTargetDepth.height} : null};},
    dispose() {bokeh?.dispose(); main.dispose?.(); composer.dispose(); a.dispose(); b.dispose(); material.dispose(); quad.dispose(); output.dispose();},
  };
}
