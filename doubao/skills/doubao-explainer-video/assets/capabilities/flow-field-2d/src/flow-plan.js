import {FlowField2D,parsePalette} from './flow-field.js';
const check=(ok,message)=>{if(!ok)throw new Error(message);};
const number=(n,min,max,label)=>check(Number.isFinite(n)&&n>=min&&n<=max,'INVALID_FLOW_PLAN: '+label);
const plain=(v,keys,label)=>check(v&&typeof v==='object'&&!Array.isArray(v)&&Object.keys(v).every(k=>keys.includes(k)),'INVALID_FLOW_PLAN: '+label);
const hex=c=>typeof c==='string'&&/^#[0-9a-f]{6}$/i.test(c);
export function resolveFlowSeed(planSeed=23,renderSeed=1) {
  for(const seed of [planSeed,renderSeed])check(Number.isInteger(seed)&&seed>=0&&seed<=4294967295,'INVALID_FLOW_SEED');
  return renderSeed===1?planSeed:(planSeed+Math.imul(renderSeed^1,0x9e3779b1))>>>0;
}
export function validateFlowPlan(value,{fps=24,frames=144,objectTypes=[]}={}) {
  check(Number.isInteger(fps)&&fps>=1&&fps<=120&&Number.isInteger(frames)&&frames>=1,'INVALID_FLOW_TIMELINE');
  check(Array.isArray(objectTypes)&&objectTypes.every(t=>typeof t==='string'&&t&&!['tracer','tracers'].includes(t)),'INVALID_FLOW_OBJECT_TYPES');
  const duration=frames/fps;
  plain(value,['schemaVersion','style','title','seed','background','palette','field','render','environment','objects','emitters','cues'],'unsupported root fields');
  check(value.schemaVersion===1,'INVALID_FLOW_PLAN: schemaVersion');
  if(value.style==='ink')throw new Error('FLOW_SCENE_MATERIALS_EXTERNAL: the fixed ink scene is in the separate scene-materials pack; use its reference recipe or provide custom object behaviors');
  check(value.style===undefined||value.style==='flow','INVALID_FLOW_PLAN: style must be flow');
  const plan={schemaVersion:1,style:'flow',title:value.title??'',seed:value.seed??23,
    background:value.background??'#f0eee7',palette:value.palette??['#303c43','#6497a4'],
    field:{width:168,height:96,velocityDissipation:.46,dyeDissipation:.085,vorticity:6,pressureIterations:14,...value.field},
    render:{gain:3,opacity:238,maxAlpha:218,blendMode:'source-over',...value.render},
    environment:{wind:0,...value.environment},objects:value.objects??[],emitters:value.emitters??[],cues:value.cues??[]};
  check(typeof plan.title==='string'&&plan.title.length<=80,'INVALID_FLOW_PLAN: title');
  check(Number.isInteger(plan.seed)&&plan.seed>=0&&plan.seed<=4294967295,'INVALID_FLOW_PLAN: seed');
  check(hex(plan.background),'INVALID_FLOW_PLAN: background');
  parsePalette(plan.palette);check(plan.palette.every(hex),'INVALID_FLOW_PLAN: hex colors required');
  if('field'in value)plain(value.field,['width','height','velocityDissipation','dyeDissipation','vorticity','pressureIterations'],'field');
  if('render'in value)plain(value.render,['gain','opacity','maxAlpha','blendMode'],'render');
  const probe=new FlowField2D({...plan.field,palette:plan.palette});probe.rgba(plan.render);
  check(['source-over','screen','lighter'].includes(plan.render.blendMode),'INVALID_FLOW_PLAN: blendMode');
  if('environment'in value)plain(value.environment,['wind'],'environment');
  number(plan.environment.wind,-5,5,'wind');
  check(Array.isArray(plan.objects)&&plan.objects.length<=120,'INVALID_FLOW_PLAN: objects');
  const ids=new Set(),types=new Set(['tracers',...objectTypes]);
  plan.objects=plan.objects.map((source,index)=>{
    plain(source,['id','type','x','y','startSec','endSec','size','height','opacity','count','color','data'],'object');
    const object={id:'object-'+index,startSec:0,endSec:Math.max(duration,(source.startSec??0)+1/fps),...source};
    check(typeof object.id==='string'&&object.id&&!ids.has(object.id),'INVALID_FLOW_PLAN: duplicate object id');ids.add(object.id);
    check(types.has(object.type),'FLOW_OBJECT_BEHAVIOR_REQUIRED: provide the object implementation or use the separate scene-materials pack for '+object.type);
    number(object.startSec,0,86400,'object start');number(object.endSec,0,86400,'object end');check(object.endSec>object.startSec,'INVALID_FLOW_PLAN: object interval');
    if(object.type==='tracers')check(Number.isInteger(object.count)&&object.count>=1&&object.count<=200,'INVALID_FLOW_PLAN: tracer count');
    else {number(object.x,0,1,'object x');number(object.y,0,1,'object y');}
    for(const key of ['size','height','opacity'])if(key in object)number(object[key],0,1,'object '+key);
    if('color'in object)check(Number.isInteger(object.color)&&object.color>=0&&object.color<plan.palette.length,'INVALID_FLOW_PLAN: object color');
    if('data'in object)check(object.data&&typeof object.data==='object'&&!Array.isArray(object.data),'INVALID_FLOW_PLAN: object data');
    return object;
  });
  check(plan.objects.reduce((count,o)=>count+(o.type==='tracers'?o.count:1),0)<=400,'INVALID_FLOW_PLAN: too many expanded objects');
  check(Array.isArray(plan.emitters)&&plan.emitters.length<=64,'INVALID_FLOW_PLAN: emitters');
  const emitterIds=new Set();
  plan.emitters=plan.emitters.map((source,index)=>{
    plain(source,['id','color','amount','radius','force','spin','path'],'emitter');
    const item={id:'emitter-'+index,color:0,amount:12,radius:1.8,force:9,spin:120,...source};
    check(typeof item.id==='string'&&item.id&&!emitterIds.has(item.id),'INVALID_FLOW_PLAN: duplicate emitter id');emitterIds.add(item.id);
    check(Number.isInteger(item.color)&&item.color>=0&&item.color<plan.palette.length,'INVALID_FLOW_PLAN: emitter color');
    number(item.amount,0,100,'emitter amount');number(item.radius,.2,20,'emitter radius');number(item.force,0,40,'emitter force');number(item.spin,-500,500,'emitter spin');
    check(Array.isArray(item.path)&&item.path.length>=2&&item.path.length<=256,'INVALID_FLOW_PLAN: emitter path');
    let previous=-1;
    for(const p of item.path){plain(p,['timeSec','x','y'],'path point');number(p.timeSec,0,86400,'path time');check(p.timeSec>previous,'INVALID_FLOW_PLAN: path times must increase');previous=p.timeSec;number(p.x,0,1,'path x');number(p.y,0,1,'path y');}
    return item;
  });
  check(Array.isArray(plan.cues)&&plan.cues.length<=128,'INVALID_FLOW_PLAN: cues');let previous=-1;
  for(const cue of plan.cues){plain(cue,['timeSec','wind'],'cue');number(cue.timeSec,0,86400,'cue time');number(cue.wind,-5,5,'cue wind');check(cue.timeSec>=previous,'INVALID_FLOW_PLAN: cue order');previous=cue.timeSec;}
  return JSON.parse(JSON.stringify(plan));
}

export function pointAt(path,timeSec) {
  if(timeSec<=path[0].timeSec)return{x:path[0].x,y:path[0].y};
  for(let i=1;i<path.length;i++)if(timeSec<=path[i].timeSec){const a=path[i-1],b=path[i],t=(timeSec-a.timeSec)/(b.timeSec-a.timeSec);return{x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t};}
  return{x:path.at(-1).x,y:path.at(-1).y};
}
