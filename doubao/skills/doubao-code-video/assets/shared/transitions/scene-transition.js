// Local deterministic DOM/Remotion presentations. Concept references (not shader copies):
// https://github.com/gl-transitions/gl-transitions (SimpleZoom, CrossZoom, DirectionalWarp)
// https://www.remotion.dev/docs/transitions/presentations/custom
export const transitionKinds=['zoom-through','zoom-out','pan','whip-pan','iris','diagonal-reveal','split-open','crossfade'];
const clamp=x=>Math.max(0,Math.min(1,x));
const smooth=x=>{x=clamp(x);return x*x*x*(x*(x*6-15)+10);};
const lerp=(a,b,u)=>a+(b-a)*u;
export function transitionStyles(spec,progress,{width=1920,height=1080}={}) {
  const {type='zoom-through',direction='left',strength=.3,focus=[.5,.5]}=spec;
  if(!transitionKinds.includes(type))throw new Error(`Unknown transition: ${type}`);
  if(!Number.isFinite(progress)||!Number.isFinite(strength)||strength<0||strength>1)throw new Error('Transition progress/strength invalid');
  if(!Array.isArray(focus)||focus.length!==2||focus.some(x=>!Number.isFinite(x)||x<0||x>1))throw new Error('focus must be normalized [x,y]');
  if(!['left','right','up','down'].includes(direction))throw new Error('Invalid transition direction');
  if(!(width>0&&height>0))throw new Error('Invalid transition dimensions');
  const p=clamp(progress),u=smooth(p),blend=smooth((p-.18)/.64),pulse=Math.sin(Math.PI*p);
  const common={position:'absolute',inset:0,transformOrigin:`${focus[0]*100}% ${focus[1]*100}%`,willChange:'transform,opacity,clip-path'};
  const old={...common},next={...common};
  if(p===0)return {old:{...old,opacity:1},next:{...next,opacity:0}};
  if(p===1)return {old:{...old,opacity:0},next:{...next,opacity:1}};
  // Keep an opaque full-frame layer under the blend, avoiding a dark alpha valley.
  if(type==='zoom-through'){
    old.transform=`scale(${1+strength*u})`;
    next.transform=`scale(${1+strength*(1-u)})`;next.opacity=blend;
  }else if(type==='zoom-out'){
    old.transform=`scale(${1-strength*.35*u})`;old.opacity=1-blend;old.zIndex=1;
    next.transform=`scale(${1+strength*1.8*(1-u)})`;next.opacity=1;
  }else if(type==='pan'||type==='whip-pan'){
    old.transformOrigin=next.transformOrigin='50% 50%';
    const sign=direction==='left'||direction==='up'?-1:1,vertical=direction==='up'||direction==='down';
    const distance=(type==='whip-pan'?.22:.12)*strength;
    const transform=(v,scale)=>`translate(${vertical?0:v*100}%,${vertical?v*100:0}%) scale(${scale})`;
    const overscan=type==='whip-pan'?pulse*.04:0;
    old.transform=transform(sign*distance*u,1+2*distance*u+overscan);
    next.transform=transform(-sign*distance*(1-u),1+2*distance*(1-u)+overscan);next.opacity=blend;
    if(type==='whip-pan'){old.filter=next.filter=`blur(${pulse*strength*10}px)`;}
  }else if(type==='iris'){
    const radius=Math.hypot(Math.max(focus[0],1-focus[0])*width,Math.max(focus[1],1-focus[1])*height);
    next.clipPath=`circle(${radius*u}px at ${focus[0]*100}% ${focus[1]*100}%)`;
    next.transform=`scale(${1+strength*.15*(1-u)})`;
  }else if(type==='diagonal-reveal'){
    const x=u*220-20;
    next.clipPath=`polygon(0 0, ${x+20}% 0, ${x-20}% 100%, 0 100%)`;
  }else if(type==='split-open'){
    next.clipPath=`inset(0 ${(1-u)*50}% 0 ${(1-u)*50}%)`;
    next.transform=`scale(${1+strength*.15*(1-u)})`;
  }else next.opacity=u;
  return {old,next};
}
export function interpolateHandoff(from,to,progress){
  const u=smooth(progress),result={};
  for(const k of ['x','y','width','height','rotation','radius']){
    if(!Number.isFinite(from[k])||!Number.isFinite(to[k]))throw new Error(`Handoff needs finite ${k} on both sides`);
    result[k]=lerp(from[k],to[k],u);
  }
  return result;
}
export function transitionWindow(shot,previous,frame,fps){
  if(!shot.transition||!previous)return null;
  const n=shot.transition.frames??Math.round((shot.transition.seconds??.45)*fps);
  if(!Number.isSafeInteger(n)||n<2||n>=shot.endFrame-shot.startFrame)throw new Error(`Shot ${shot.id}: transition needs 2..shotLength-1 frames`);
  const f=frame-shot.startFrame;
  return f>=0&&f<n?{progress:f/(n-1),previousFrame:previous.endFrame-1,frames:n}:null;
}
