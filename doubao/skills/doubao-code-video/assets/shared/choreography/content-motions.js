// Source-derived geometry for real content. The original full demonstrations are separate.
// Call the sampler every frame; draw all returned geometry with the film's own artwork.
const clamp=x=>Math.max(0,Math.min(1,x)),mix=(a,b,t)=>a+(b-a)*t;
const out=x=>1-(1-x)**3;
const hash=n=>{const v=Math.sin(n*127.3)*43758.5453;return v-Math.floor(v)};
function window(start,duration){if(!Number.isFinite(start)||!Number.isFinite(duration)||duration<=0)throw Error('Finite start and positive duration required');}
function rect(r){return r&&['x','y','width','height'].every(k=>Number.isFinite(r[k]))&&r.width>0&&r.height>0;}

// letter-drop-physics: accelerating stagger, gravitational fall, two decaying
// rebounds, impact squash, contact shadows, final group straighten. Each slot is
// a measured grapheme (or an explicit object), not a demo brand or fixed font.
export function compileLetterDrop({slots,startFrame=0,durationFrames=150,drop=720}={}){
  window(startFrame,durationFrames);
  if(!Array.isArray(slots)||!slots.length||slots.some(s=>!s.id||!rect(s))||new Set(slots.map(s=>s.id)).size!==slots.length||!Number.isFinite(drop)||drop<=0)throw Error('Unique measured slots and positive drop required');
  const yAt=t=>t<=0?-drop:t<24?-drop+drop*(t/24)**2:t<40?-drop*.3*4*((t-24)/16)*(1-(t-24)/16):t<48?-drop*.09*4*((t-40)/8)*(1-(t-40)/8):0;
  return frame=>{
    const f=(frame-startFrame)/durationFrames*150;
    const snap=out(clamp((f-110)/6)),pulse=.06*out(clamp((f-108)/2))*(1-snap);
    return slots.map((slot,i)=>{
      const t=f-(4+36*(1-(1-i/Math.max(1,slots.length-1))**1.5)),dy=yAt(t),vy=yAt(t+.5)-yAt(t-.5);
      let squash=0;for(const [at,k] of [[24,1],[40,.45],[48,.18]]){const d=t-at;if(d>=0&&d<=16)squash+=k*Math.exp(-d/2.6)*Math.cos(d*.85);}
      const rotate=(hash(i+1)-.5)*12*out(clamp((t-24)/6))*(1-out(clamp((f-110)/8)));
      const stretch=Math.min(1,Math.abs(vy)/(drop/12))*.1*(t<24?1:.6),lift=clamp(-dy/(drop*7/12));
      return {...slot,sourceId:'letter-drop-physics',x:slot.x,y:slot.y+dy-Math.sin(Math.abs(rotate)*Math.PI/180)*slot.width/2,
        rotate,scaleX:(1-stretch*.55)*(1+.15*squash)+pulse,scaleY:(1+stretch)*(1-.2*squash)+pulse,
        opacity:t<0?0:1,shadow:{opacity:(t<0?0:.2)*(1-lift*.85)*clamp((t+2)/8),width:slot.width*mix(.74,1.3,lift)*(1+.12*Math.max(0,squash)),blur:mix(7,28,lift)},velocityY:vy*150/durationFrames};
    });
  };
}

// hashtag-to-pill-materialize: timed typing -> materialization at the same
// measured text anchor -> settle -> shrink/translate into an actual layout slot
// -> reveal. Preserves the source 48/66/80/83 phases and cubic Bezier movement.
function cubic(x){let lo=0,hi=1;const at=(t,a,b)=>3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3;for(let i=0;i<32;i++){const u=(lo+hi)/2;if(at(u,.5,.25)<x)lo=u;else hi=u;}return at((lo+hi)/2,0,1);}
export function compilePillMaterialize({id,graphemes,from,to,startFrame=0,durationFrames=132}={}){
  window(startFrame,durationFrames);
  if(!id||!Array.isArray(graphemes)||!graphemes.length||!rect(from)||!rect(to))throw Error('ID, intact graphemes and measured source/destination rectangles required');
  // Uniform scaling keeps text, icon and surface together; callers must size the
  // target slot to this aspect ratio instead of distorting the object.
  if(Math.abs(from.width/from.height-to.width/to.height)>1e-4)throw Error('Pill endpoints must have the same aspect ratio');
  const starts=[];let at=8;graphemes.forEach((_,i)=>{starts.push(at);at+=4+Math.floor(hash(i+20260717)*3)});
  // Fit long real text into the source typing phase instead of delaying morph.
  const typeScale=starts[starts.length-1]>43?35/(starts[starts.length-1]-8):1;
  return frame=>{
    const f=(frame-startFrame)/durationFrames*132,p=cubic(clamp((f-66)/14)),settle=1+.03*(1-out(clamp((f-48)/3)));
    return {id,sourceId:'hashtag-to-pill-materialize',phase:f<48?'typing':f<66?'materialize':f<80?'handoff':f<83?'land':'reveal',
      typedCount:starts.filter(t=>f>=8+(t-8)*typeScale).length,
      x:mix(from.x+from.width/2,to.x+to.width/2,p),y:mix(from.y+from.height/2,to.y+to.height/2,p),
      width:from.width,height:from.height,scale:mix(1,to.width/from.width,p)*settle,
      lift:10*(1-clamp((p-.35)/.65)),materialized:f>=48,revealed:f>=83,opacity:frame<startFrame?0:1};
  };
}
