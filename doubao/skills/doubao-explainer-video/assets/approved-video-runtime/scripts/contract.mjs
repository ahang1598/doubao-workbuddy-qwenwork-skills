import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
export const hash=data=>createHash('sha256').update(data).digest('hex');
export const SOURCES={
  'mojing-v2':['ink.js','ink-fluid.js'],
  'qiju-v1':['home.js','home-scene.js','home-materials.js'],
};
export function validatePlan(p){
  const fail=m=>{throw new Error('APPROVED_PLAN_INVALID: '+m);};
  const keys=(value,allowed)=>value&&typeof value==='object'&&!Array.isArray(value)&&Object.keys(value).every(k=>allowed.includes(k));
  if(!keys(p,['schemaVersion','reference','video','seed','motion'])||p.schemaVersion!==1||!SOURCES[p.reference])fail('unknown reference or field');
  const v=p.video;if(!keys(v,['width','height','fps','durationSec'])||v.width!==1920||v.height!==1080||![30,60].includes(v.fps)
    ||!Number.isFinite(v.durationSec)||v.durationSec<1||v.durationSec>120||!Number.isInteger(v.durationSec*v.fps))fail('use the approved 1920x1080 composition, 30/60fps, and 1..120 seconds');
  if(!Number.isInteger(p.seed)||p.seed<0||p.seed>0xffffffff)fail('seed must be uint32');
  const ordered=(array,allowed)=>{if(!Array.isArray(array)||!array.length)fail('missing timeline');let previous=-1;for(const k of array){if(!keys(k,allowed)||!Number.isFinite(k.timeSec)||k.timeSec<0||k.timeSec>v.durationSec||k.timeSec<=previous)fail('timeline times must increase within the clip');previous=k.timeSec;}};
  if(p.reference==='mojing-v2'){
    if(!keys(p.motion,['pointer','commands']))fail('ink motion supports pointer and commands only');
    ordered(p.motion.pointer,['timeSec','x','y','down','shift','color','breakStroke']);
    for(const k of p.motion.pointer){if(![k.x,k.y].every(n=>Number.isFinite(n)&&n>=0&&n<=1))fail('pointer coordinates must be 0..1');for(const b of ['down','shift','breakStroke'])if(k[b]!==undefined&&typeof k[b]!=='boolean')fail('pointer flags must be boolean');if(k.color!==undefined&&(!Number.isInteger(k.color)||k.color<0||k.color>2))fail('ink color must be 0..2');}
    if(!Array.isArray(p.motion.commands))fail('commands must be an array');
    if(p.motion.commands.length)ordered(p.motion.commands,['timeSec','value']);
    for(const c of p.motion.commands)if(!['山','月','竹','梅','鱼','鸟','龙','风','雨','雪','火','昼','夜','空'].includes(c.value))fail('unsupported original command');
  }else{
    if(!keys(p.motion,['camera']))fail('camera is the only scene motion field');
    ordered(p.motion.camera,['timeSec','x','z','yaw','pitch']);
    for(const k of p.motion.camera)if(![k.x,k.z,k.yaw,k.pitch].every(Number.isFinite)||k.pitch<-.65||k.pitch>.6)fail('invalid camera pose');
  }
  return p;
}
export function assertSourceIdentity(root){
  const read=f=>JSON.parse(fs.readFileSync(path.join(root,f),'utf8'));
  const plan=validatePlan(read('reference-plan.json')),profile=read('source-profile.json'),record=read('reference-project.json');
  if(record.reference!==plan.reference||record.sourceId!=='effects-lab-v2-approved'||profile.sourceId!==record.sourceId
    ||hash(fs.readFileSync(path.join(root,'source-profile.json')))!==record.sourceProfileSha256)throw new Error('APPROVED_SOURCE_PROFILE_CHANGED: restore the original profile; do not re-sign');
  for(const folder of ['original','renderer'])for(const file of SOURCES[plan.reference]){
    const expected=profile[folder]?.[file],actual=hash(fs.readFileSync(path.join(root,folder,file)));
    if(actual!==expected||expected!==record.sourceHashes?.[folder]?.[file])throw new Error(`APPROVED_SOURCE_CHANGED: restore ${folder}/${file}; use the custom-effects workflow for redesign`);
  }
  for(const [relative,item] of Object.entries(record.copiedFiles||{})){
    if(relative==='reference-plan.json'||relative==='README.md')continue;
    if(hash(fs.readFileSync(path.join(root,relative)))!==item.sha256)throw new Error('APPROVED_PIPELINE_CHANGED: restore '+relative);
  }
  return {plan,profile,planHash:hash(fs.readFileSync(path.join(root,'reference-plan.json')))};
}
