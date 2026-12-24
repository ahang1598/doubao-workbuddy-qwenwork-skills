import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {hash,validatePlan,assertSourceIdentity} from '../scripts/contract.mjs';

const plan=()=>({schemaVersion:1,reference:'mojing-v2',seed:23,video:{width:1920,height:1080,fps:30,durationSec:12},motion:{pointer:[{timeSec:0,x:.3,y:.3},{timeSec:12,x:.8,y:.4}],commands:[{timeSec:4,value:'龙'}]}});
function fixture(){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'approved-video-'));
 const profile={schemaVersion:1,sourceId:'effects-lab-v2-approved',original:{},renderer:{}};
 for(const folder of ['original','renderer']){
  fs.mkdirSync(path.join(root,folder));
  for(const file of ['ink.js','ink-fluid.js']){const text=`${folder}/${file}`;fs.writeFileSync(path.join(root,folder,file),text);profile[folder][file]=hash(text);}
 }
 const encoded=JSON.stringify(profile);fs.writeFileSync(path.join(root,'source-profile.json'),encoded);
 fs.writeFileSync(path.join(root,'reference-plan.json'),JSON.stringify(plan()));
 fs.writeFileSync(path.join(root,'reference-project.json'),JSON.stringify({reference:'mojing-v2',sourceId:profile.sourceId,sourceProfileSha256:hash(encoded),sourceHashes:profile,copiedFiles:{}}));
 return root;
}
test('timeline edits are supported but design fields and changed aspect are rejected',()=>{
 assert.equal(validatePlan(plan()).reference,'mojing-v2');
 const duration=plan();duration.video.durationSec=15;assert.equal(validatePlan(duration).video.durationSec,15);
 const style=plan();style.palette=['#ff0000'];assert.throws(()=>validatePlan(style),/APPROVED_PLAN_INVALID/);
 const aspect=plan();aspect.video.width=1080;assert.throws(()=>validatePlan(aspect),/APPROVED_PLAN_INVALID/);
});
test('invalid events fail before capture',()=>{
 const p=plan();p.motion.pointer[1].timeSec=-1;assert.throws(()=>validatePlan(p),/timeline/);
 const word=plan();word.motion.commands[0].value='rebuild scene';assert.throws(()=>validatePlan(word),/unsupported/);
});
test('editing an approved renderer is rejected without automatic re-signing',()=>{
 const root=fixture();try{assertSourceIdentity(root);fs.appendFileSync(path.join(root,'renderer/ink.js'),' changed');assert.throws(()=>assertSourceIdentity(root),/APPROVED_SOURCE_CHANGED/);}finally{fs.rmSync(root,{recursive:true});}
});
test('re-signing the profile cannot silently replace the bound original',()=>{
 const root=fixture();try{const p=JSON.parse(fs.readFileSync(path.join(root,'source-profile.json')));p.renderer['ink.js']='0'.repeat(64);fs.writeFileSync(path.join(root,'source-profile.json'),JSON.stringify(p));assert.throws(()=>assertSourceIdentity(root),/APPROVED_SOURCE_PROFILE_CHANGED/);}finally{fs.rmSync(root,{recursive:true});}
});
