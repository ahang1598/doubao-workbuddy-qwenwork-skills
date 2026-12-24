// Task-specific adapter: timestamped joint targets, fixed-length 2D bones, explicit mirror.
// Angles are radians relative to the parent's direction; screen +Y points down.
const number = value => { if (!Number.isFinite(value)) throw new RangeError('Expected a finite number'); return value; };

/** Compile once. Every key has {time, root:{x,y}, angles:{boneId:radians}}.
 * Unwrapped angles are intentional: 0 -> 2*PI means a full turn, not a stationary pose.
 * No named exercise or anatomical correctness is implied by this generic rig.
 */
export function createFollowMotion({bones, keyframes, beats=[]}) {
  if (!Array.isArray(bones) || !bones.length || !Array.isArray(keyframes) || !keyframes.length) throw new RangeError('Bones and keyframes are required');
  const ids=new Set();
  const rig=bones.map(b=>{
    if (typeof b.id!=='string' || !b.id || ids.has(b.id) || (b.parent!=null && !ids.has(b.parent))) throw new RangeError('Unique bones must be in parent-first order');
    if (number(b.length)<=0) throw new RangeError('Bone length must be positive');
    ids.add(b.id); return {id:b.id,parent:b.parent??null,length:b.length};
  });
  const keys=keyframes.map((k,i)=>{
    number(k.time); if (i && k.time<=keyframes[i-1].time) throw new RangeError('Keyframe times must increase');
    const angles=Object.fromEntries(rig.map(b=>[b.id,number(k.angles?.[b.id])]));
    return {time:k.time,root:{x:number(k.root?.x),y:number(k.root?.y)},angles};
  });
  const pulses=beats.map((b,i)=>{
    const event=typeof b==='number'?{time:b}:{...b}; number(event.time);
    if (i && event.time<=(typeof beats[i-1]==='number'?beats[i-1]:beats[i-1].time)) throw new RangeError('Beat times must increase');
    return event;
  });
  return {
    /** Random-access sample; repeat/out-of-order calls do not advance simulation. */
    sample(time,{mirror=false,axisX=0,pin=null}={}) {
      number(time); number(axisX);
      let index=0;
      while (index<keys.length-1 && time>=keys[index+1].time) index++;
      const a=keys[index], b=keys[Math.min(index+1,keys.length-1)];
      const t=a===b?0:Math.max(0,Math.min(1,(time-a.time)/(b.time-a.time)));
      // Bounded easing: no unintended overshoot at a joint target.
      const u=t*t*(3-2*t), mix=(x,y)=>x+(y-x)*u;
      const root={x:mix(a.root.x,b.root.x),y:mix(a.root.y,b.root.y)}, joints=Object.create(null), directions=Object.create(null), segments=[];
      for (const bone of rig) {
        const from=bone.parent?joints[bone.parent]:root;
        const angle=(bone.parent?directions[bone.parent]:0)+mix(a.angles[bone.id],b.angles[bone.id]);
        const to={x:from.x+Math.cos(angle)*bone.length,y:from.y+Math.sin(angle)*bone.length};
        joints[bone.id]=to; directions[bone.id]=angle;
        segments.push({id:bone.id,parent:bone.parent,from:{...from},to:{...to}});
      }
      // Semantic left/right IDs remain anatomical; mirror changes coordinates, never IDs.
      const reflect=p=>({x:mirror?2*axisX-p.x:p.x,y:p.y});
      const worldRoot=reflect(root), worldJoints=Object.fromEntries(Object.entries(joints).map(([id,p])=>[id,reflect(p)]));
      let delta={x:0,y:0};
      if (pin) {
        if (!worldJoints[pin.joint]) throw new RangeError('Unknown pinned joint');
        delta={x:number(pin.target?.x)-worldJoints[pin.joint].x,y:number(pin.target?.y)-worldJoints[pin.joint].y};
      }
      const move=p=>({x:p.x+delta.x,y:p.y+delta.y});
      let beatIndex=-1;
      while (beatIndex+1<pulses.length && time>=pulses[beatIndex+1].time) beatIndex++;
      return {root:move(worldRoot),joints:Object.fromEntries(Object.entries(worldJoints).map(([id,p])=>[id,move(p)])),
        segments:segments.map(b=>({...b,from:move(reflect(b.from)),to:move(reflect(b.to))})),
        keyIndex:index,beatIndex,beat:beatIndex<0?null:{...pulses[beatIndex]},mirrored:mirror};
    },
  };
}

/** Optional Canvas schematic. Use sample().segments for SVG, React or custom styled drawing. */
export function drawFollowPose(ctx,pose,{color='#226c68',jointColor=color,lineWidth=14,jointRadius=5}={}) {
  ctx.save(); ctx.lineCap='round'; ctx.lineJoin='round'; ctx.lineWidth=lineWidth; ctx.strokeStyle=color; ctx.fillStyle=jointColor;
  for (const bone of pose.segments) {ctx.beginPath();ctx.moveTo(bone.from.x,bone.from.y);ctx.lineTo(bone.to.x,bone.to.y);ctx.stroke();}
  for (const p of Object.values(pose.joints)) {ctx.beginPath();ctx.arc(p.x,p.y,jointRadius,0,Math.PI*2);ctx.fill();}
  ctx.restore();
}
