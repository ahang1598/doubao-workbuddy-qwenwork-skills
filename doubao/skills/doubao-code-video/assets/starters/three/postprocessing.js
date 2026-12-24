import { Vector2 } from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// Ordinary scene-wide bloom, opt-in. Does not implement selective bloom.
// Renderer tone mapping / color space are owned by the calling project.
export function createFilmComposer(renderer, scene, camera, {
  width, height, bloom = {},
}) {
  if (!Number.isInteger(width) || width < 1 ||
      !Number.isInteger(height) || height < 1) {
    throw new Error('Composer requires positive integer output dimensions');
  }
  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(1);
  composer.setSize(width, height);
  const base = new RenderPass(scene, camera);
  const glow = new UnrealBloomPass(new Vector2(width, height),
    bloom.strength ?? 0.2, bloom.radius ?? 0.2, bloom.threshold ?? 1);
  glow.enabled = bloom.enabled === true;
  const output = new OutputPass();
  composer.addPass(base);
  composer.addPass(glow);
  composer.addPass(output);
  return {
    composer, bloom: glow,
    render() { composer.render(0); },
    resize(w, h) {
      if (!Number.isInteger(w) || w < 1 || !Number.isInteger(h) || h < 1) {
        throw new Error('Composer requires positive integer output dimensions');
      }
      composer.setSize(w, h);
    },
    dispose() {
      base.dispose(); glow.dispose(); output.dispose(); composer.dispose();
    },
  };
}
