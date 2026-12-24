import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {validateCameraPlan,createCameraSampler} from '../src/camera.js';
import {createFrameDriver} from '../src/frame-driver.js';

const track={mode:'keyframes',fov:60,keyframes:[{timeSec:0,position:[0,1,4],lookAt:[0,1,0]},{timeSec:2,position:[4,1,4],lookAt:[0,1,0],fov:50}]};
test('camera keyframes sample absolute time and clamp to the last shot',()=>{
  const sampler=createCameraSampler(track);assert.deepEqual(sampler.sample(0).position,[0,1,4]);assert.deepEqual(sampler.sample(1).position,[2,1,4]);assert.equal(sampler.sample(1).fov,55);assert.deepEqual(sampler.sample(7).position,[4,1,4]);
  assert.deepEqual(sampler.sample(.5),sampler.sample(.5));assert.throws(()=>sampler.sample(-1));
});
test('same frame is identical after forward, jump and reverse access; object updates are absolute',()=>{
  const world={rotation:0,update(t){this.rotation=t*.4;}},snapshots=[];
  const camera={position:{set(...v){this.value=v;}},up:{set(...v){this.value=v;}},lookAt(...v){this.target=v;},updateProjectionMatrix(){},updateMatrixWorld(){}};
  const driver=createFrameDriver({fps:30,frames:121,sampler:createCameraSampler(track),world,camera,render(time,frame){snapshots.push({frame,time,position:[...camera.position.value],target:[...camera.target],fov:camera.fov,rotation:world.rotation});}});
  for(const frame of [0,30,60,90,30,90,0])driver.renderFrame(frame);
  assert.deepEqual(snapshots[1],snapshots[4]);assert.deepEqual(snapshots[3],snapshots[5]);assert.deepEqual(snapshots[0],snapshots[6]);assert.equal(snapshots[4].rotation,.4);assert.throws(()=>driver.renderFrame(121),/INVALID_FRAME/);
});
test('tour replay uses a fixed step and is independent of requested frame order',()=>{
  const points=[{id:'a',x:-3,z:3,yaw:0},{id:'b',x:-3,z:-3,yaw:1},{id:'c',x:3,z:-3,yaw:2},{id:'d',x:3,z:3,yaw:3}];
  const world={bounds:{minX:-5,maxX:5,minZ:-5,maxZ:5},colliders:[{minX:-1,maxX:1,minZ:-2,maxZ:2}],points,spawn:points[0]};
  const sampler=createCameraSampler({mode:'tour',speed:2,dwellSec:.2,fixedStepSec:1/60},world,{maxTimeSec:30});
  const at8=sampler.sample(8);sampler.sample(20);sampler.sample(2);assert.deepEqual(sampler.sample(8),at8);sampler.reset();assert.deepEqual(sampler.sample(8),at8);assert(sampler.diagnostics().routes.every(r=>r.reachable&&r.segmentsVerified));assert.throws(()=>sampler.sample(31));
});
test('ambiguous timelines and interactive fields are rejected',()=>{
  assert.throws(()=>validateCameraPlan({...track,keyframes:[track.keyframes[1]]}),/timeSec 0/);
  assert.throws(()=>validateCameraPlan({...track,keyframes:[track.keyframes[0],track.keyframes[0]]}),/increasing/);
  assert.throws(()=>validateCameraPlan({...track,mouseSensitivity:1}),/unknown/);
  const plan=JSON.parse(fs.readFileSync(new URL('../examples/basic.json',import.meta.url)));assert.equal(plan.camera.mode,'keyframes');
});
