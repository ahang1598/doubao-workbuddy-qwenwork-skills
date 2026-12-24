// Shared implementations; each region preserves its original lexical scope.
import {compileTrack as dependency_0} from "../time/timing.js";
import {compileTrack as dependency_1} from "../time/timing.js";

// region event-choreography
const part_0 = (() => {
const compileTrack = dependency_0;
// Compile once from timeline.events; sample absolute output frames in any order.

const integer = n => Number.isSafeInteger(n);

function compileEventSheet(events, {fps, totalFrames} = {}) {
  if (!Array.isArray(events) || !Number.isFinite(fps) || fps <= 0 ||
      !integer(totalFrames) || totalFrames < 1) throw new TypeError('events, positive fps and totalFrames required');
  const records = new Map();
  for (const e of events) {
    if (!e || typeof e.id !== 'string' || !e.id || records.has(e.id) ||
        !integer(e.frame) || e.frame < 0 || e.frame >= totalFrames)
      throw new TypeError('Events need unique IDs and integer frames inside the film');
    records.set(e.id, Object.freeze({...e}));
  }
  const get = id => {
    if (!records.has(id)) throw new RangeError(`Missing event: ${id}`);
    return records.get(id);
  };
  return Object.freeze({
    fps, totalFrames,
    frame: id => get(id).frame,
    seconds: id => get(id).frame / fps,
    // Resolve relative pose offsets ONCE. The resulting track is an actual function.
    track(id, relativeKeys) {
      const origin = get(id).frame;
      if (!Array.isArray(relativeKeys) || !relativeKeys.length) throw new TypeError('Relative keyframes required');
      const keys = relativeKeys.map(k => {
        if (!k || !integer(k.offset)) throw new TypeError('Key offset must be an integer frame');
        const frame = origin + k.offset;
        if (frame < 0 || frame >= totalFrames) throw new RangeError('Relative keyframe outside film');
        return {frame, value:k.value, ease:k.ease};
      });
      return compileTrack(keys);
    },
    at(frame, id, {attack=0, hold=0, release=0} = {}) {
      if (!Number.isFinite(frame) || ![attack,hold,release].every(n => integer(n) && n >= 0))
        throw new TypeError('Finite frame and nonnegative integer stage lengths required');
      const origin = get(id).frame, age = frame - origin;
      const smooth = x => x*x*(3-2*x);
      let phase, amount;
      if (age < -attack) {phase='before';amount=0;}
      else if (age < 0) {phase='attack';amount=smooth((age+attack)/attack);}
      else if (age < hold) {phase='hold';amount=1;}
      else if (release && age < hold+release) {phase='release';amount=1-smooth((age-hold)/release);}
      else {phase='after';amount=0;}
      return {id,frame:origin,age,phase,amount,occurred:age>=0};
    },
    // Same canonical event records go to audio.js resolveSoundCues or audio.mjs.
    events: () => [...records.values()].map(e => ({...e}))
  });
}
return {compileEventSheet};
})();
// endregion

// region element-lifecycle
const part_1 = (() => {
const compileTrack = dependency_1;
// Independent element lifetimes and authored property tracks; no page preset.


function compileElements(elements,{totalFrames}={}) {
  if(!Array.isArray(elements)||!Number.isSafeInteger(totalFrames)||totalFrames<1)
    throw new TypeError('Element list and positive integer totalFrames required');
  const ids=new Set();
  const compiled=elements.map(element=>{
    const {id,startFrame,endFrame,tracks}=element||{};
    if(typeof id!=='string'||!id||ids.has(id))throw new TypeError('Unique element ID required');
    ids.add(id);
    if(!Number.isSafeInteger(startFrame)||!Number.isSafeInteger(endFrame)||startFrame<0||startFrame>=endFrame||endFrame>totalFrames)
      throw new RangeError(`Element ${id}: require integer [startFrame,endFrame) inside film`);
    if(!tracks||typeof tracks!=='object'||Array.isArray(tracks)||!Object.keys(tracks).length)
      throw new TypeError(`Element ${id}: authored property tracks required`);
    const properties=Object.entries(tracks).map(([name,keys])=>{
      if(!name||!Array.isArray(keys)||keys.some(k=>!k||k.frame<startFrame||k.frame>=endFrame))
        throw new RangeError(`Element ${id}/${name}: keys must be inside its lifetime`);
      return [name,compileTrack(keys)];
    });
    return {id,startFrame,endFrame,properties};
  });
  return Object.freeze({sample(frame){
    if(!Number.isSafeInteger(frame)||frame<0||frame>=totalFrames)throw new RangeError('Frame outside film');
    return Object.fromEntries(compiled.map(({id,startFrame,endFrame,properties})=>[
      id,frame<startFrame||frame>=endFrame?{active:false}:{active:true,
        values:Object.fromEntries(properties.map(([name,track])=>[name,track(frame)]))}
    ]));
  }});
}
return {compileElements};
})();
// endregion

// region shot-program
const part_2 = (() => {
const compileEventSheet = part_0.compileEventSheet;
// Project-specific shot functions, bound to a frame-based production plan.
// This dispatcher validates coverage and calls real code; it does not invent art.




function compileShotProgram({cfg, production, timeline, registry, context={}, state=undefined}) {
  if(state!==undefined&&typeof state!=='function')throw new TypeError('state must be a pure function of the sampled environment');
  const totalFrames=Math.round(cfg.fps*cfg.duration);
  const shots=production.shots;
  if (!Array.isArray(shots)||!shots.length) throw new Error('production.shots needs at least one shot');
  const ids=new Set(); let end=0;
  for (const shot of shots) {
    if (typeof shot.id!=='string'||!shot.id||ids.has(shot.id)) throw new Error('Shot IDs must be unique');
    ids.add(shot.id);
    if (!Number.isSafeInteger(shot.startFrame)||!Number.isSafeInteger(shot.endFrame)||
        shot.startFrame!==end||shot.endFrame<=end||shot.endFrame>totalFrames)
      throw new Error(`Shot ${shot.id}: contiguous integer [startFrame,endFrame) required`);
    if (typeof registry[shot.renderer]!=='function') throw new Error(`Missing shot renderer: ${shot.renderer}`);
    if (!['draft','implemented'].includes(shot.status)) throw new Error(`Shot ${shot.id}: status must be draft or implemented`);
    if (shot.status==='implemented' && registry[shot.renderer].draft===true)
      throw new Error(`Shot ${shot.id}: replace the starter draft renderer before marking it implemented`);
    end=shot.endFrame;
  }
  if (end!==totalFrames) throw new Error('Shot plan does not cover the encoded film');
  const events=compileEventSheet(timeline.events||[],{fps:cfg.fps,totalFrames});
  const bindings=shots.map(s=>({id:s.id,renderer:s.renderer,startFrame:s.startFrame,endFrame:s.endFrame,status:s.status}));
  const info={ready:shots.every(s=>s.status==='implemented'),totalFrames,bindings};
  const sample=frame=>{
    if (!Number.isSafeInteger(frame)||frame<0||frame>=totalFrames) throw new RangeError('Frame outside film');
    const shot=shots.find(s=>s.startFrame<=frame&&frame<s.endFrame);
    const env={cfg,production,timeline,events,context,shot,frame,time:frame/cfg.fps,
      localFrame:frame-shot.startFrame,localTime:(frame-shot.startFrame)/cfg.fps,
      progress:(frame-shot.startFrame)/(shot.endFrame-shot.startFrame)};
    if(state){
      env.state=state(env);
      if(env.state&&typeof env.state.then==='function')throw new TypeError('state(env) must be synchronous; await resources in create before sampling');
    }
    return env;
  };
  return {info,sample,draw:frame=>{const env=sample(frame);return registry[env.shot.renderer](env);}};
}

async function installBrowserProgram({cfg,stage,assets,TYPE,THREE}) {
  const read=async url=>{const r=await fetch(url);if(!r.ok)throw new Error(`Cannot load ${url}`);return r.json();};
  const [production,timeline,module]=await Promise.all([
    read('./production.json'),read('./public/'+cfg.timeline),import(new URL('../../'+cfg.program,import.meta.url))
  ]);
  if(typeof module.create!=='function')throw new Error('Shot module must export async create(env)');
  const {registry,context={},state}=await module.create({cfg,stage,assets,TYPE,THREE,production,timeline});
  const program=compileShotProgram({cfg,production,timeline,registry,context,state});
  window.__production=program.info;
  // Promise is awaited by the renderer. No ticker or callback-only event triggers.
  window.render=t=>{
    const frame=Math.min(program.info.totalFrames-1,Math.max(0,Math.round(t*cfg.fps)));
    // Each sampled frame owns all its pixels and drawing state. In particular,
    // clearRect alone cannot undo a leaked clip, transform or composite mode.
    const ctx=stage?.getContext?.('2d');
    if(ctx){
      if(typeof ctx.reset==='function')ctx.reset();
      else stage.width=stage.width;
    }
    return program.draw(frame);
  };
  await window.render(0);window.__ready=true;
  return program;
}
return {compileShotProgram,installBrowserProgram};
})();
// endregion

export const compileEventSheet = part_0.compileEventSheet;
export const compileElements = part_1.compileElements;
export const compileShotProgram = part_2.compileShotProgram;
export const installBrowserProgram = part_2.installBrowserProgram;
