import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {buildScene,validateSceneSpec} from '../src/scene-spec.js';
import {validateSpatialPlan} from '../src/config.js';
import {createNavigator} from '../src/navigation.js';

const plan=JSON.parse(fs.readFileSync(new URL('../examples/basic.json',import.meta.url)));
const simple={bounds:{minX:-5,maxX:5,minZ:-3,maxZ:3},materials:{accent:{color:'#224488'}},nodes:[{id:'block',type:'box',size:[2,1,1],position:[1,.5,0],rotation:[0,Math.PI/2,0],material:'accent',collider:true}],lights:[],spawn:{x:-3,z:2},points:[]};
test('scene transforms drive collision bounds and material edits change rendered meshes',()=>{
  const a=buildScene(simple);assert(Math.abs(a.colliders[0].minX-.5)<1e-6);assert(Math.abs(a.colliders[0].maxZ-1)<1e-6);assert.equal(a.nodes.get('block').material.color.getHexString(),'224488');
  const changed=structuredClone(simple);changed.materials.accent.color='#bb5522';changed.nodes[0].position=[-1,.5,0];const b=buildScene(changed);assert.equal(b.nodes.get('block').material.color.getHexString(),'bb5522');assert(b.colliders[0].maxX<0);
});
test('small generic data builds geometry and supports a valid navigation loop',()=>{
  const world=buildScene(plan.scene),nav=createNavigator(world);assert.equal(world.bounds.maxX,3.8);assert.equal(world.nodes.size,4);assert(nav.routeChecks().every(r=>r.reachable&&r.segmentsVerified));
  world.update(2);const r=world.nodes.get('orbit').rotation.y;world.update(4);assert.notEqual(r,world.nodes.get('orbit').rotation.y);
  world.update(2);assert.equal(world.nodes.get('orbit').rotation.y,r);
});
test('configuration is importable and valid without document or window',()=>{
  assert.equal(typeof globalThis.document,'undefined');assert.equal(validateSpatialPlan(plan).preset,'custom');
  const implicit=structuredClone(plan);delete implicit.preset;assert.equal(validateSpatialPlan(implicit).preset,'custom');
});
test('old finished-house presets fail clearly instead of substituting a different scene',()=>{
  assert.throws(()=>validateSpatialPlan({schemaVersion:1,preset:'interior',palette:{wood:'#ffffff'}}),/EXTERNAL_SCENE_ASSET_REQUIRED/);
  assert.throws(()=>validateSpatialPlan({...plan,preset:'gallery'}),/explicit SceneSpec/);
});
test('malformed geometry and unsupported configuration fail instead of ignoring edits',()=>{
  const bad=structuredClone(simple);bad.nodes[0].size=[1,-2,3];assert.throws(()=>validateSceneSpec(bad),/size/);
  assert.throws(()=>validateSpatialPlan({...plan,palette:{wood:'#ffffff'}}),/materials and lights/);
  assert.throws(()=>validateSpatialPlan({...plan,camera:{...plan.camera,fov:0}}),/fov/);
  const spinning=structuredClone(simple);spinning.nodes[0].spin=[0,1,0];assert.throws(()=>validateSceneSpec(spinning),/spinning colliders/);
});
