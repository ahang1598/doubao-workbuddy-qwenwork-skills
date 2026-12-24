// 电影感的 3D：一套调好的组合，scene.js 里一行接上——ACES 色调、摄影棚环境光（反射、高光）、柔和阴影、雾，
// 后期：景深（BokehPass）、辉光（UnrealBloomPass，自发光、高光处泛光）、色差、暗角、胶片颗粒、上下黑边。
// 用法（references/freeform.md“电影感 3D”）：
//   import { cine, glow } from './lib/three/jsm/c2v/cine.js';
//   const C = cine(renderer, scene, camera, { bloom: 0.9, dof: { focus: 6 }, fog: '#0b1020' });
//   FILM.draw = t => { /* 摆物体、相机 */ C.render(t); ctx.drawImage(renderer.domElement, 0, 0); /* 再画 2D 标注 */ };
// 画面只由 t 决定：颗粒按 t 取随机数，多进程逐帧渲染也一致。云电脑没有显卡（软件模拟），辉光每帧多约四成时间，景深多一倍，只给 3D 幕用。
import * as THREE from 'three';
import { EffectComposer } from '../postprocessing/EffectComposer.js';
import { RenderPass } from '../postprocessing/RenderPass.js';
import { ShaderPass } from '../postprocessing/ShaderPass.js';
import { UnrealBloomPass } from '../postprocessing/UnrealBloomPass.js';
import { BokehPass } from '../postprocessing/BokehPass.js';
import { OutputPass } from '../postprocessing/OutputPass.js';
import { RoomEnvironment } from '../environments/RoomEnvironment.js';

// 最后一道（已经是显示用的 sRGB）：色差、暗角、颗粒、黑边
const GRADE = {
  uniforms: { tDiffuse: { value: null }, grain: { value: 0.035 }, vignette: { value: 0.35 }, ca: { value: 0.0015 }, bars: { value: 0 }, seed: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float grain, vignette, ca, bars, seed; varying vec2 vUv;
    float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + seed) * 43758.5453); }
    void main() {
      vec2 d = vUv - 0.5, o = d * ca;
      vec3 c = vec3(texture2D(tDiffuse, vUv + o).r, texture2D(tDiffuse, vUv).g, texture2D(tDiffuse, vUv - o).b);
      c *= mix(1.0, smoothstep(0.9, 0.25, length(d * vec2(1.0, 0.8))), vignette);
      c += (hash(floor(vUv * vec2(1920.0, 1080.0))) - 0.5) * grain;
      if (vUv.y < bars || vUv.y > 1.0 - bars) c = vec3(0.0);
      gl_FragColor = vec4(c, 1.0);
    }`,
};

// o：exposure 曝光（1）；env 环境光（true，写数字是强度）；shadows 柔和阴影（true）；fog 雾的颜色（不写没有）、fogDensity（0.02）；
//    bloom 辉光强度（0 关，0.4–0.9 常用）、bloomRadius（0.4）、bloomThreshold（0.85，亮过它的才泛光：自发光、高光）；
//    dof 景深 { focus 对焦距离（相机到主体，场景单位）, aperture（0.0006，越大背景越糊）, maxblur（0.008） }；
//    grain 颗粒（0.035）、vignette 暗角（0.35）、ca 色差（0.0015）、bars 上下黑边占画面高的比例（0；0.12 是宽银幕）
export function cine(renderer, scene, camera, o = {}) {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = o.exposure ?? 1;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  if (o.shadows !== false) { renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; }
  if (o.env !== false && !scene.environment) {
    const pm = new THREE.PMREMGenerator(renderer);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = typeof o.env === 'number' ? o.env : 0.6;
    pm.dispose();
  }
  if (o.fog) scene.fog = new THREE.FogExp2(o.fog, o.fogDensity ?? 0.02);
  const size = renderer.getSize(new THREE.Vector2());
  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(1); composer.setSize(size.x, size.y);
  composer.addPass(new RenderPass(scene, camera));
  let bokeh = null, bloom = null;
  if (o.dof) { const d = o.dof === true ? {} : o.dof; bokeh = new BokehPass(scene, camera, { focus: d.focus ?? 10, aperture: d.aperture ?? 0.0006, maxblur: d.maxblur ?? 0.008 }); composer.addPass(bokeh); }
  if (o.bloom) { bloom = new UnrealBloomPass(new THREE.Vector2(size.x, size.y), o.bloom, o.bloomRadius ?? 0.4, o.bloomThreshold ?? 0.85); composer.addPass(bloom); }
  composer.addPass(new OutputPass());
  const grade = new ShaderPass(GRADE);
  for (const k of ['grain', 'vignette', 'ca', 'bars']) if (o[k] != null) grade.uniforms[k].value = o[k];
  composer.addPass(grade);
  return {
    composer, bloom, bokeh, grade,
    focus(d) { if (bokeh) bokeh.uniforms.focus.value = d; },   // 拉焦：每帧按主体离相机的距离设
    render(t = 0) { grade.uniforms.seed.value = (t * 997.13) % 1000; composer.render(); },
  };
}

// 发光点：一张径向渐变的贴图做成的精灵（加色混合），不开辉光也有光晕。粒子、火花、恒星、等离子体用
export function glow(color = '#ffcc66', size = 1, strength = 1) {
  const cv = document.createElement('canvas'); cv.width = cv.height = 128;
  const g = cv.getContext('2d'), r = g.createRadialGradient(64, 64, 0, 64, 64, 64), c = new THREE.Color(color);
  const rgb = `${Math.round(c.r * 255)},${Math.round(c.g * 255)},${Math.round(c.b * 255)}`;
  r.addColorStop(0, `rgba(255,255,255,${strength})`); r.addColorStop(0.18, `rgba(${rgb},${0.85 * strength})`); r.addColorStop(0.5, `rgba(${rgb},${0.22 * strength})`); r.addColorStop(1, `rgba(${rgb},0)`);
  g.fillStyle = r; g.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  s.scale.setScalar(size);
  return s;
}
