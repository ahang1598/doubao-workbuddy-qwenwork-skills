import * as THREE from 'three';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {SSAOPass} from 'three/addons/postprocessing/SSAOPass.js';
import {OutputPass} from 'three/addons/postprocessing/OutputPass.js';
import {buildScene} from './scene-spec.js';
import {validateSpatialPlan} from './config.js';
import {createCameraSampler} from './camera.js';
import {createFrameDriver} from './frame-driver.js';

function seededConstruction(seed,operation){
  let state=(Number(seed)||1)>>>0;const original=Math.random;
  Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
  try{return operation();}finally{Math.random=original;}
}
function disposeWorld(world){
  const textures=new Set(),materials=new Set(),geometries=new Set();
  world.scene.traverse(object=>{if(object.geometry)geometries.add(object.geometry);for(const material of Array.isArray(object.material)?object.material:object.material?[object.material]:[]){materials.add(material);for(const value of Object.values(material))if(value?.isTexture)textures.add(value);}});
  textures.forEach(t=>t.dispose());materials.forEach(m=>m.dispose());geometries.forEach(g=>g.dispose());world.dispose?.();
}
/** Native Three frame source. No document chrome, input listeners, or RAF loop. */
export function createSpatialVideo({canvas,width,height,fps,frames,seed=1,quality},input){
  const plan=validateSpatialPlan(input,{fps,frames});
  const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false,preserveDrawingBuffer:true,powerPreference:'high-performance'});
  renderer.debug.checkShaderErrors=true;
  renderer.debug.onShaderError=(gl,program,vertex,fragment)=>{throw new Error(`[THREE_SHADER_ERROR] ${gl.getProgramInfoLog(program)||''}\n${gl.getShaderInfoLog(vertex)||''}\n${gl.getShaderInfoLog(fragment)||''}`);};
  renderer.setPixelRatio(1);renderer.setSize(width,height,false);renderer.outputColorSpace=THREE.SRGBColorSpace;
  renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.shadowMap.enabled=plan.effects.shadows;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.info.autoReset=false;
  quality?.trackRenderer(renderer);
  let world,camera,sampler,driver,pmrem,envTarget,composer,aoPass,beautyPass,outputPass;
  try{
    world=buildScene(plan.scene);
    pmrem=new THREE.PMREMGenerator(renderer);const environment=new RoomEnvironment();
    try{envTarget=pmrem.fromScene(environment,.04);world.scene.environment=envTarget.texture;}finally{environment.dispose();}
    world.scene.environmentIntensity=world.scene.userData.environmentIntensity??.4;
    renderer.toneMappingExposure=plan.effects.exposure??world.scene.userData.exposure??1.05;
    camera=new THREE.PerspectiveCamera(plan.camera.fov,width/height,plan.camera.near,plan.camera.far);
    sampler=createCameraSampler(plan.camera,world,{maxTimeSec:frames/fps});
    if(plan.effects.ambientOcclusion){
      const target=new THREE.WebGLRenderTarget(width,height,{type:THREE.HalfFloatType,samples:4});
      composer=new EffectComposer(renderer,target);beautyPass=new RenderPass(world.scene,camera);
      aoPass=seededConstruction(seed,()=>new SSAOPass(world.scene,camera,width,height,16));
      aoPass.kernelRadius=plan.effects.aoRadius;aoPass.minDistance=.0128/plan.camera.far;aoPass.maxDistance=1.28/plan.camera.far;
      aoPass.ssaoMaterial.uniforms.occlusionIntensity={value:plan.effects.aoIntensity};
      aoPass.ssaoMaterial.fragmentShader=aoPass.ssaoMaterial.fragmentShader.replace('uniform float maxDistance;','uniform float maxDistance;\n\tuniform float occlusionIntensity;').replace('vec3( 1.0 - occlusion )','vec3( 1.0 - occlusion * occlusionIntensity )');aoPass.ssaoMaterial.needsUpdate=true;
      const hideNonMeshes=aoPass._overrideVisibility.bind(aoPass);
      aoPass._overrideVisibility=()=>{hideNonMeshes();world.scene.traverse(object=>{const mats=Array.isArray(object.material)?object.material:object.material?[object.material]:[];if(object.isMesh&&object.visible&&mats.length&&mats.every(m=>m.transparent)){object.visible=false;aoPass._visibilityCache.push(object);}});};
      const sizeAO=aoPass.setSize.bind(aoPass);
      aoPass.setSize=(w,h)=>sizeAO(Math.max(1,Math.round(w*plan.effects.aoScale)),Math.max(1,Math.round(h*plan.effects.aoScale)));
      outputPass=new OutputPass();composer.addPass(beautyPass);composer.addPass(aoPass);composer.addPass(outputPass);composer.setSize(width,height);
      // Only the AO mask/normal intermediates are downsampled. Scene color and
      // both composer buffers retain the requested native video dimensions.
      quality?.watchPrimaryRenderTarget(composer.renderTarget1,{name:'spatial-scene-color-a'});
      quality?.watchPrimaryRenderTarget(composer.renderTarget2,{name:'spatial-scene-color-b'});
    }
    driver=createFrameDriver({fps,frames,sampler,world,camera,render(){renderer.info.reset();if(composer)composer.render(0);else renderer.render(world.scene,camera);}});
  }catch(error){if(world)disposeWorld(world);aoPass?.dispose();beautyPass?.dispose();outputPass?.dispose();composer?.dispose();envTarget?.dispose();pmrem?.dispose();renderer.dispose();throw error;}
  let disposed=false;
  return {
    renderFrame(frame){if(disposed)throw new Error('SPATIAL_VIDEO_DISPOSED');driver.renderFrame(frame);},
    diagnostics(){
      if(renderer.getContext().isContextLost())throw new Error('[THREE_CONTEXT_LOST] WebGL context was lost');
      const size=renderer.getDrawingBufferSize(new THREE.Vector2());
      return {engine:'three',capability:'spatial-scene-3d',artifactRole:'visual-only',...driver.diagnostics(),drawingBuffer:{width:size.x,height:size.y},drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,seed,
        ambientOcclusion:{enabled:!!composer,scale:plan.effects.aoScale,intensity:plan.effects.aoIntensity},
        primaryRenderTargets:composer?[{name:'spatial-scene-color-a',width:composer.renderTarget1.width,height:composer.renderTarget1.height},{name:'spatial-scene-color-b',width:composer.renderTarget2.width,height:composer.renderTarget2.height}]:[],
        inputListeners:false,applicationUI:false};
    },
    dispose(){if(disposed)return;disposed=true;disposeWorld(world);aoPass?.noiseTexture?.dispose();aoPass?.ssaoMaterial?.dispose();aoPass?.dispose();outputPass?.dispose();beautyPass?.dispose();composer?.dispose();envTarget?.dispose();pmrem?.dispose();renderer.dispose();}
  };
}
