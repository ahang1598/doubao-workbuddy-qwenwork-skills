import {createNavigator,angleDelta} from './navigation.js';

const fail=m=>{throw new Error(`INVALID_CAMERA_PLAN: ${m}`);};
const number=(v,min,max,label)=>{if(typeof v!=='number'||!Number.isFinite(v)||v<min||v>max)fail(`${label} must be ${min}..${max}`);};
const vector=(v,label)=>{if(!Array.isArray(v)||v.length!==3||!v.every(n=>typeof n==='number'&&Number.isFinite(n)))fail(`${label} needs three finite numbers`);};
const mix=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
export function validateCameraPlan(input){
  if(!input||typeof input!=='object'||Array.isArray(input))fail('camera must be an object');
  const mode=input.mode??'keyframes';if(!['keyframes','tour'].includes(mode))fail('mode must be keyframes or tour');
  const keys=mode==='keyframes'?['mode','fov','near','far','up','interpolation','keyframes']:['mode','fov','near','far','up','eyeHeight','lookDistance','fixedStepSec','speed','dwellSec','radius','gridStep','start','points'];
  if(Object.keys(input).some(k=>!keys.includes(k)))fail('unknown camera field');
  const result={...input,mode,fov:input.fov??58,near:input.near??.06,far:input.far??160,up:input.up??[0,1,0]};
  number(result.fov,20,100,'fov');number(result.near,.001,10,'near');number(result.far,result.near+.01,10000,'far');vector(result.up,'up');if(Math.hypot(...result.up)<1e-8)fail('up vector must be nonzero');
  if(mode==='keyframes'){
    result.interpolation=input.interpolation??'smooth';if(!['smooth','linear'].includes(result.interpolation))fail('interpolation must be smooth or linear');
    if(!Array.isArray(input.keyframes)||!input.keyframes.length||input.keyframes.length>1000)fail('provide 1..1000 keyframes');
    let previous=-1;
    result.keyframes=input.keyframes.map((key,index)=>{
      if(!key||typeof key!=='object'||Object.keys(key).some(k=>!['timeSec','position','lookAt','fov'].includes(k)))fail('invalid keyframe fields');
      number(key.timeSec,0,86400,'keyframe.timeSec');if(key.timeSec<=previous)fail('keyframe times must be strictly increasing');previous=key.timeSec;
      vector(key.position,'keyframe.position');vector(key.lookAt,'keyframe.lookAt');if(Math.hypot(...key.position.map((v,i)=>v-key.lookAt[i]))<1e-7)fail('position and lookAt must differ');
      if(key.fov!==undefined)number(key.fov,20,100,'keyframe.fov');
      return {...key,position:[...key.position],lookAt:[...key.lookAt],fov:key.fov??result.fov};
    });
    if(result.keyframes[0].timeSec!==0)fail('first keyframe must be at timeSec 0');
  }else{
    const defaults={eyeHeight:1.65,lookDistance:3,fixedStepSec:1/60,speed:1.02,dwellSec:2,radius:.25,gridStep:.35};
    Object.assign(result,{...defaults,...input,mode,fov:result.fov,near:result.near,far:result.far,up:result.up});
    number(result.eyeHeight,.3,5,'eyeHeight');number(result.lookDistance,.1,50,'lookDistance');number(result.fixedStepSec,1/240,.1,'fixedStepSec');number(result.speed,.05,20,'speed');number(result.dwellSec,0,60,'dwellSec');number(result.radius,.05,2,'radius');number(result.gridStep,.1,5,'gridStep');
    const point=(p,label)=>{if(!p||typeof p!=='object')fail(`${label} must be a viewpoint`);number(p.x,-10000,10000,`${label}.x`);number(p.z,-10000,10000,`${label}.z`);if(p.yaw!==undefined)number(p.yaw,-10000,10000,`${label}.yaw`);};
    if(input.start)point(input.start,'start');if(input.points!==undefined){if(!Array.isArray(input.points)||input.points.length<2)fail('tour points need at least two viewpoints');input.points.forEach(p=>point(p,'points'));}
  }
  return result;
}
export function sampleKeyframes(camera,timeSec){
  number(timeSec,0,86400,'sample time');const frames=camera.keyframes;
  let a=frames[0],b=a;
  for(let i=1;i<frames.length;i++){b=frames[i];if(timeSec<=b.timeSec)break;a=b;}
  let u=a===b?0:Math.max(0,Math.min(1,(timeSec-a.timeSec)/(b.timeSec-a.timeSec)));
  if(camera.interpolation==='smooth')u=u*u*(3-2*u);
  const position=mix(a.position,b.position,u),lookAt=mix(a.lookAt,b.lookAt,u);
  if(Math.hypot(...position.map((v,i)=>v-lookAt[i]))<1e-7)fail('interpolated lookAt meets the camera; adjust keyframes');
  return {position,lookAt,up:[...camera.up],fov:a.fov+(b.fov-a.fov)*u,timeSec};
}
/** Fixed-step simulation memoization. Seeking backwards only reads past poses. */
export function createCameraSampler(input,world,{maxTimeSec=600}={}){
  const camera=validateCameraPlan(input);number(maxTimeSec,0,86400,'maximum time');
  if(camera.mode==='keyframes')return {sample:t=>sampleKeyframes(camera,t),reset(){},diagnostics:()=>({mode:'keyframes',interpolation:camera.interpolation})};
  if(!world)fail('tour requires scene bounds, colliders and viewpoints');
  const options={bounds:world.bounds,colliders:world.colliders,spawn:camera.start??world.spawn,points:camera.points??world.points,radius:camera.radius,gridStep:camera.gridStep,speed:camera.speed,dwellSec:camera.dwellSec};
  if(!options.points||options.points.length<2)fail('tour requires at least two scene viewpoints');
  let navigator,poses,checks;
  const pose=()=>({x:navigator.state.x,z:navigator.state.z,yaw:navigator.state.yaw,pitch:navigator.state.pitch});
  function reset(){navigator=createNavigator(options);checks=navigator.routeChecks();if(checks.some(c=>!c.reachable||!c.segmentsVerified))fail('tour has an unreachable leg');navigator.setTour(true);poses=[pose()];}
  reset();
  function sample(timeSec){
    number(timeSec,0,maxTimeSec,'tour sample time');const value=timeSec/camera.fixedStepSec,low=Math.floor(value+1e-10),high=Math.ceil(value-1e-10);
    if(high>200000)fail('tour replay exceeds 200000 fixed steps; use a larger fixedStepSec');
    while(poses.length<=high){navigator.tickTour(camera.fixedStepSec);if(navigator.state.routeFailures)fail('tour could not complete its planned path');poses.push(pose());}
    const a=poses[low],b=poses[Math.max(low,high)],u=Math.max(0,Math.min(1,value-low));
    const x=a.x+(b.x-a.x)*u,z=a.z+(b.z-a.z)*u,yaw=a.yaw+angleDelta(a.yaw,b.yaw)*u,pitch=a.pitch+(b.pitch-a.pitch)*u;
    const position=[x,camera.eyeHeight,z],cos=Math.cos(pitch),lookAt=[x+Math.sin(yaw)*cos*camera.lookDistance,camera.eyeHeight+Math.sin(pitch)*camera.lookDistance,z-Math.cos(yaw)*cos*camera.lookDistance];
    return {position,lookAt,up:[...camera.up],fov:camera.fov,timeSec};
  }
  return {sample,reset,diagnostics:()=>({mode:'tour',fixedStepSec:camera.fixedStepSec,cachedSteps:poses.length-1,routes:checks.map(c=>({...c}))})};
}
