import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {FlowField2D,FlowStage,FlowTimeline,validateFlowPlan,pointAt,seededRandom,resolveFlowSeed} from '../src/index.js';
const read=name=>JSON.parse(readFileSync(new URL('../examples/'+name+'.json',import.meta.url),'utf8'));
const digest=model=>{const hash=createHash('sha256');for(const array of [model.field.u,model.field.v,...model.field.inks])hash.update(new Uint8Array(array.buffer));hash.update(JSON.stringify(model.snapshot()));return hash.digest('hex');};
const small=name=>({...read(name),field:{width:44,height:32}});

test('numerical core changes palette and channel count without an ink theme',()=>{
  const f=new FlowField2D({width:44,height:32,palette:['#ff0000','#0000ff']});f.inject(.5,.5,0,0,0,1);
  const center=(22+16*44)*4,a=f.rgba(),b=f.rgba({palette:['#00ff00','#ffffff']});
  assert(a[center]>200&&a[center+3]>0);assert.equal(b[center],0);assert(b[center+1]>200);
  assert.equal(f.sample(.5,.5).concentrations.length,2);assert.throws(()=>f.rgba({palette:['#fff000']}),/CHANNEL_MISMATCH/);
});
test('fixed dt and seed produce identical state when seeking sequentially or randomly',()=>{
  const plan=small('flow'),sequential=new FlowTimeline(plan,{fps:24,frames:144}),expected=new Map();
  for(let n=0;n<144;n++){sequential.seek(n);if([0,12,37,60,95,143].includes(n))expected.set(n,digest(sequential));}
  const randomOrder=new FlowTimeline(plan,{fps:24,frames:144});
  for(const n of [95,12,143,37,0,60,60,12,143]){randomOrder.seek(n);assert.equal(digest(randomOrder),expected.get(n),'frame '+n);}
  assert(randomOrder.field.statistics().finite);
});
test('same frame repeats are reads and never inject additional dye',()=>{
  const m=new FlowTimeline(small('flow'));m.seek(100);const before=digest(m),pixels=m.field.rgba();
  for(let i=0;i<4;i++){m.seek(100);assert.equal(digest(m),before);assert.deepEqual(m.field.rgba(),pixels);}
  m.seek(0);assert.equal(m.field.statistics().dye,0);assert.equal(m.stage.time,0);
});
test('objects and environment cues use frame/fps time',()=>{
  const m=new FlowTimeline(small('flow'));m.seek(28);assert.equal(m.stage.objects.length,0);
  m.seek(29);assert.equal(m.stage.objects.length,36);assert.equal(m.snapshot().time,29/24);
  m.seek(79);assert.equal(m.environment.wind,0);m.seek(80);assert.equal(m.environment.wind,.8);
  m.seek(12);assert.equal(m.environment.wind,0);
});
test('emitter amount, path and field configuration change actual simulation',()=>{
  const plan=small('flow'),baseline=new FlowTimeline(plan);baseline.seek(90);
  const changed=structuredClone(plan);changed.emitters[0].amount=0;const empty=new FlowTimeline(changed);empty.seek(90);assert.notEqual(digest(empty),digest(baseline));
  const moved=structuredClone(plan);moved.emitters[0].path[1].y=.8;const path=new FlowTimeline(moved);path.seek(90);assert.notEqual(digest(path),digest(baseline));
  const dissipated=new FlowTimeline({...plan,field:{width:44,height:32,dyeDissipation:8}});dissipated.seek(90);assert(dissipated.field.statistics().dye<baseline.field.statistics().dye);
});
test('paths interpolate clip-relative times and short renders keep future visual cues',()=>{
  const p=pointAt([{timeSec:1,x:.1,y:.3},{timeSec:3,x:.5,y:.7}],2);assert(Math.abs(p.x-.3)<1e-12);assert.equal(p.y,.5);
  const plan=read('flow');assert.doesNotThrow(()=>validateFlowPlan(plan,{fps:24,frames:48}));
  const m=new FlowTimeline({...plan,field:{width:32,height:24}},{fps:24,frames:48});m.seek(47);assert.equal(m.environment.wind,0);
  assert.throws(()=>m.seek(48),/OUT_OF_RANGE/);assert.throws(()=>m.seek(-1),/OUT_OF_RANGE/);
});
test('invalid plans fail before frame production',()=>{
  const p=small('flow');const duplicate=structuredClone(p);duplicate.emitters[0].path[1].timeSec=0;assert.throws(()=>validateFlowPlan(duplicate),/times must increase/);
  assert.throws(()=>validateFlowPlan({...p,interactive:true}),/unsupported root fields/);
  assert.throws(()=>validateFlowPlan({...p,cues:[{timeSec:1,weather:'hail'}]}),/cue/);
  assert.throws(()=>validateFlowPlan({...p,field:{width:0}}),/GRID/);
  assert.throws(()=>validateFlowPlan({...p,objects:[{type:'tracers',count:200},{type:'tracers',count:200},{type:'tracers',count:200}]}),/too many/);
});
test('custom behavior hooks retain the shared field and deterministic random source',()=>{
  const field=new FlowField2D({width:32,height:24}),stage=new FlowStage({field,seed:7});
  stage.register('mote',{update(o,dt,s){o.x+=dt;s.field.inject(o.x,.5,0,0,0,.3);}});stage.add('mote',{x:.2});stage.step(.025);
  assert.equal(stage.objects[0].x,.225);assert(field.statistics().dye>0);assert.equal(stage.random(),seededRandom(7)());
  const before=stage.time;stage.step(0);assert.equal(stage.time,before);stage.clear();assert.equal(stage.random(),seededRandom(7)());
});
test('native density rasterization keeps the auxiliary canvas at final pixel size',()=>{
  const field=new FlowField2D({width:32,height:24});field.inject(.5,.5,.01,0,0,.8);
  assert.deepEqual(field.rasterize(32,24),field.rgba());
  const makeCanvas=()=>{const canvas={width:0,height:0};const context={canvas,createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),putImageData(image){assert.equal(image.data.length,canvas.width*canvas.height*4);}};canvas.getContext=()=>context;return canvas;};
  const target={canvas:{ownerDocument:{createElement:makeCanvas}},save(){},restore(){},drawImage(source,x,y,w,h){assert.equal(source.width,w);assert.equal(source.height,h);}};
  field.render(target,320,180);assert.equal(field.canvas.width,320);assert.equal(field.canvas.height,180);assert(field.pixels.data.some((v,i)=>i%4===3&&v>0));
  const before=field.pixels.data.slice();field.render(target,320,180);assert.deepEqual(field.pixels.data,before);
  field.render(target,640,360);assert.equal(field.canvas.width,640);assert.equal(field.canvas.height,360);
});
test('default render seed preserves plan seed and explicit variants stay deterministic',()=>{
  assert.equal(resolveFlowSeed(23,1),23);assert.equal(resolveFlowSeed(57,1),57);
  assert.notEqual(resolveFlowSeed(23,2),23);assert.equal(resolveFlowSeed(23,2),resolveFlowSeed(23,2));
  const a=new FlowTimeline({...small('flow'),seed:resolveFlowSeed(23,1)}),b=new FlowTimeline({...small('flow'),seed:resolveFlowSeed(57,1)});
  a.seek(60);b.seek(60);assert.notEqual(digest(a),digest(b));
  assert.throws(()=>resolveFlowSeed('23',1),/INVALID_FLOW_SEED/);
});

test('fixed scenery requires external materials instead of a silent fallback',()=>{
  const p=small('flow');
  assert.throws(()=>validateFlowPlan({...p,style:'ink'}),/SCENE_MATERIALS_EXTERNAL/);
  assert.throws(()=>validateFlowPlan({...p,objects:[{id:'dragon',type:'dragon',x:.5,y:.4}]}),/OBJECT_BEHAVIOR_REQUIRED/);
});
test('custom timeline behavior is explicit, drawable and resets nested state on replay',()=>{
  const p={...small('flow'),objects:[{id:'marker',type:'marker',x:.25,y:.4,data:{angle:0}}]};
  let drew=0;
  const behaviors={marker:{update(o,dt,stage){o.x+=dt*.01;o.data.angle+=dt;stage.field.inject(o.x,o.y,0,0,0,dt);},draw(){drew++;},validate(o){assert.equal(typeof o.data.angle,'number');}}};
  const m=new FlowTimeline(p,{behaviors});m.seek(60);const expected=digest(m);
  m.stage.registry.get('marker').draw(m.stage.objects[0],{},{});assert.equal(drew,1);
  m.seek(0);assert.equal(m.stage.objects[0].data.angle,0);m.seek(60);assert.equal(digest(m),expected);
  assert.equal(p.objects[0].data.angle,0);
});
