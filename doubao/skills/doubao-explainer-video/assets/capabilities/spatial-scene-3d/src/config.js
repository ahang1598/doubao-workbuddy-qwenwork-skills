import {validateSceneSpec} from './scene-spec.js';
import {validateCameraPlan} from './camera.js';
const fail=m=>{throw new Error(`INVALID_SPATIAL_PLAN: ${m}`);};
const number=(v,a,b,name)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<a||v>b)fail(`${name} must be ${a}..${b}`);};
export function validateSpatialPlan(plan,{fps,frames}={}){
  if(!plan||typeof plan!=='object'||Array.isArray(plan)||plan.schemaVersion!==1)fail('schemaVersion:1 is required');
  if(plan.preset==='interior')throw new Error('EXTERNAL_SCENE_ASSET_REQUIRED: the approved house is in the separate material pack; supply it to init_approved_video.py --materials rather than rebuilding another house');
  if(Object.keys(plan).some(k=>!['schemaVersion','preset','scene','camera','effects'].includes(k)))fail('unknown plan field; materials and lights belong inside scene');
  if(plan.preset!==undefined&&plan.preset!=='custom')fail('use preset:custom with explicit SceneSpec data; this capability does not bundle finished scene presets');
  validateSceneSpec(plan.scene);
  const camera=validateCameraPlan(plan.camera);
  if(fps!==undefined||frames!==undefined){number(fps,1,240,'fps');if(!Number.isSafeInteger(frames)||frames<1)fail('frames must be a positive integer');if(camera.mode==='keyframes'&&camera.keyframes.at(-1).timeSec>frames/fps+1e-9)fail('camera keyframes exceed video duration; extend video-config.json or shorten the camera track');}
  const effects={ambientOcclusion:true,shadows:true,aoScale:.6,aoRadius:.58,aoIntensity:.7,...plan.effects};
  if(plan.effects!==undefined&&(!plan.effects||typeof plan.effects!=='object'||Array.isArray(plan.effects)))fail('effects must be an object');
  if(Object.keys(effects).some(k=>!['ambientOcclusion','shadows','aoScale','aoRadius','aoIntensity','exposure'].includes(k)))fail('unknown effects field');
  for(const k of ['ambientOcclusion','shadows'])if(typeof effects[k]!=='boolean')fail(`${k} must be boolean`);
  number(effects.aoScale,.25,1,'aoScale');number(effects.aoRadius,.05,5,'aoRadius');number(effects.aoIntensity,0,1,'aoIntensity');if(effects.exposure!==undefined)number(effects.exposure,.1,5,'exposure');
  return {...plan,preset:'custom',camera,effects};
}
