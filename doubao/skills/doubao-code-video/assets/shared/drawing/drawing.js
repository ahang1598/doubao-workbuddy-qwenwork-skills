// Shared implementations; each region preserves its original lexical scope.
import {clamp as dependency_0} from "../time/timing.js";
import {lerp as dependency_1} from "../time/timing.js";
import {smooth as dependency_2} from "../time/timing.js";
import {rand as dependency_3} from "../time/timing.js";
import {clamp as dependency_4} from "../time/timing.js";
import {outCubic as dependency_5} from "../time/timing.js";
import {rand as dependency_6} from "../time/timing.js";
import {smooth as dependency_7} from "../time/timing.js";
import {rand as dependency_8} from "../time/timing.js";
import {clamp as dependency_9} from "../time/timing.js";
import {lerp as dependency_10} from "../time/timing.js";
import {smooth as dependency_11} from "../time/timing.js";
import {rand as dependency_12} from "../time/timing.js";
import {rand as dependency_13} from "../time/timing.js";
import {clamp as dependency_14} from "../time/timing.js";
import {lerp as dependency_15} from "../time/timing.js";
import {smooth as dependency_16} from "../time/timing.js";
import {rand as dependency_17} from "../time/timing.js";

// region creative
const part_0 = (() => {
const clamp = dependency_0;
const lerp = dependency_1;
const smooth = dependency_2;
const rand = dependency_3;
// Original compositional building blocks. All animation is evaluated from time.

const TAU=Math.PI*2;
const easeInOut=x=>{x=clamp(x);return x<.5?4*x*x*x:1-(-2*x+2)**3/2};
function hit(t,at,decay=9){return t<at?0:Math.exp(-(t-at)*decay)}
function cueEnvelope(t,cues,{attack=.025,release=.18}={}){let value=0;for(const at of cues){const u=t-at;if(u<0||u>release*6)continue;value=Math.max(value,(1-Math.exp(-u/attack))*Math.exp(-u/release));}return value;}
function polyline(points,p,closed=false){if(!points.length)throw Error('Empty path');const pts=closed?[...points,points[0]]:points;if(pts.length===1)return pts[0].slice();const d=[0];for(let i=1;i<pts.length;i++)d.push(d.at(-1)+Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]));if(!d.at(-1))return pts[0].slice();const target=clamp(p)*d.at(-1);let j=1;while(j<d.length-1&&d[j]<target)j++;const u=(target-d[j-1])/(d[j]-d[j-1]||1);return [lerp(pts[j-1][0],pts[j][0],u),lerp(pts[j-1][1],pts[j][1],u)]}
function resample(points,count=96,closed=true){if(!Number.isInteger(count)||count<2)throw Error('count >= 2');return Array.from({length:count},(_,i)=>polyline(points,i/(closed?count:count-1),closed));}
function matchContours(a,b){if(a.length!==b.length||!a.length)throw Error('Equal nonempty point counts required');let best=Infinity,result;for(const direction of [1,-1])for(let shift=0;shift<b.length;shift++){let score=0;const candidate=a.map((_,i)=>b[(shift+direction*i+b.length*2)%b.length]);for(let i=0;i<a.length;i++)score+=(a[i][0]-candidate[i][0])**2+(a[i][1]-candidate[i][1])**2;if(score<best){best=score;result=candidate;}}return result;}
const morphPoints=(a,b,p)=>{if(a.length!==b.length)throw Error('Equal counts required');return a.map((q,i)=>[lerp(q[0],b[i][0],p),lerp(q[1],b[i][1],p)]);};
function glyphPoints(text,{font='900 280px sans-serif',width=600,height=400,step=8,threshold=150}={}){const c=document.createElement('canvas');c.width=width;c.height=height;const g=c.getContext('2d',{willReadFrequently:true});g.font=font;g.textAlign='center';g.textBaseline='middle';g.fillStyle='#fff';g.fillText(text,width/2,height/2);const pixels=g.getImageData(0,0,width,height).data,out=[];for(let y=step/2;y<height;y+=step)for(let x=step/2;x<width;x+=step)if(pixels[(Math.floor(y)*width+Math.floor(x))*4+3]>threshold)out.push([x-width/2,y-height/2]);if(!out.length)throw Error('No glyph samples; load font first');return out;}
function project(point,{focal=600,cx=960,cy=540,near=5}={}){const [x,y,z]=point;if(z<=near)return null;const k=focal/z;return {x:cx+x*k,y:cy+y*k,scale:k,z};}
function rotate3([x,y,z],ay=0,ax=0){let a=x*Math.cos(ay)+z*Math.sin(ay),b=-x*Math.sin(ay)+z*Math.cos(ay);return [a,y*Math.cos(ax)-b*Math.sin(ax),y*Math.sin(ax)+b*Math.cos(ax)]}
function orbitParticle(id,t,{count=1200,radius=300,depth=220,seed=731}={}){const u=(id+.5)/count;const az=id*2.399963229728653+t*.2;const y=1-2*u,r=Math.sqrt(Math.max(0,1-y*y));const pulse=1+.05*Math.sin(t*2+rand(id,seed)*TAU);return [Math.cos(az)*r*radius*pulse,y*radius*pulse,Math.sin(az)*r*depth*pulse];}
function twoBone(root,target,l1,l2,bend=1){if(l1<=0||l2<=0)throw Error('Positive bone lengths required');const dx=target[0]-root[0],dy=target[1]-root[1];const dist=Math.hypot(dx,dy),d=clamp(dist,Math.abs(l1-l2)+1e-6,l1+l2-1e-6);const angle=Math.atan2(dy,dx),a=Math.acos(clamp((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1));const elbow=[root[0]+l1*Math.cos(angle+bend*a),root[1]+l1*Math.sin(angle+bend*a)];const end=[root[0]+d*Math.cos(angle),root[1]+d*Math.sin(angle)];return {elbow,end,reachable:dist<=l1+l2&&dist>=Math.abs(l1-l2)};}
function ribbon(t,{samples=160,x=0,y=0,width=900,amplitude=150,phase=0,frequency=2}={}){return Array.from({length:samples},(_,i)=>{const u=i/(samples-1);return [x+u*width,y+Math.sin(u*TAU*frequency-t*2+phase)*amplitude*Math.sin(Math.PI*u)];});}
function strokePath(ctx,points,{progress=1,width=2,color='#fff',closed=false}={}){if(points.length<2||progress<=0)return;const n=Math.max(1,Math.ceil((points.length-1)*clamp(progress)));ctx.save();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineJoin='round';ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...points[0]);for(let i=1;i<=n&&i<points.length;i++)ctx.lineTo(...points[i]);if(closed&&progress>=1)ctx.closePath();ctx.stroke();ctx.restore();}
function ring(ctx,x,y,r,{start=-Math.PI/2,progress=1,width=2,color='#fff'}={}){if(r<=0||progress<=0)return;ctx.save();ctx.beginPath();ctx.strokeStyle=color;ctx.lineWidth=width;ctx.arc(x,y,r,start,start+TAU*clamp(progress));ctx.stroke();ctx.restore();}
function circleReveal(ctx,x,y,r,draw){ctx.save();ctx.beginPath();ctx.arc(x,y,Math.max(0,r),0,TAU);ctx.clip();try{draw();}finally{ctx.restore();}}
function drawImagePivot(ctx,image,{x,y,scale=1,angle=0,pivot=[.5,.5],opacity=1}={}){ctx.save();ctx.globalAlpha*=opacity;ctx.translate(x,y);ctx.rotate(angle);ctx.scale(scale,scale);ctx.drawImage(image,-image.width*pivot[0],-image.height*pivot[1]);ctx.restore();}
function wrapCJK(ctx,text,maxWidth){const units=[...new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(text)].map(s=>s.segment);const lines=[];let line='';const noStart=/^[，。！？：；、）】》”’]/,noEnd=/[（【《“‘]$/;for(const ch of units){if(ch==='\n'){lines.push(line);line='';continue;}if(line&&ctx.measureText(line+ch).width>maxWidth&&!noStart.test(ch)){if(noEnd.test(line)){const a=[...new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(line)].map(s=>s.segment);const last=a.pop();lines.push(a.join(''));line=last+ch;}else{lines.push(line);line=ch;}}else line+=ch;}if(line)lines.push(line);if(lines.some(s=>ctx.measureText(s).width>maxWidth*1.05))throw Error('Text wider than box after punctuation wrapping; reflow or reduce font');return lines;}
function placeLabels(labels,{bounds,obstacles=[],gap=10}={}){const placed=[];const intersects=(a,b)=>a.x<b.x+b.w+gap&&a.x+a.w+gap>b.x&&a.y<b.y+b.h+gap&&a.y+a.h+gap>b.y;for(const label of labels.slice().sort((a,b)=>(b.priority||0)-(a.priority||0)||String(a.id).localeCompare(String(b.id)))){let chosen=null;for(const [dx,dy] of label.offsets||[[20,-35],[20,10],[-label.w-20,-35],[-label.w-20,10]]){const box={...label,x:label.anchor[0]+dx,y:label.anchor[1]+dy};if(bounds&&(box.x<bounds.x||box.y<bounds.y||box.x+box.w>bounds.x+bounds.w||box.y+box.h>bounds.y+bounds.h))continue;if([...obstacles,...placed].some(b=>intersects(box,b)))continue;chosen=box;break;}if(chosen)placed.push(chosen);}return placed;}
function makeGrain(seed=731,{width=320,height=180,count=3000,alpha=.055}={}){const c=document.createElement('canvas');c.width=width;c.height=height;const g=c.getContext('2d');for(let i=0;i<count;i++){g.fillStyle=rand(i,seed)>.5?'#fff':'#000';g.globalAlpha=alpha;g.fillRect(rand(i+count,seed)*width,rand(i+2*count,seed)*height,1,1);}return c;}
return {TAU,easeInOut,hit,cueEnvelope,polyline,resample,matchContours,morphPoints,glyphPoints,project,rotate3,orbitParticle,twoBone,ribbon,strokePath,ring,circleReveal,drawImagePivot,wrapCJK,placeLabels,makeGrain};
})();
// endregion

// region hit-effects
const part_1 = (() => {
const clamp = dependency_4;
const outCubic = dependency_5;
const rand = dependency_6;
// Hit / punch effects for fast-cut, beat-driven motion design.
// Every operator is a pure, deterministic function of absolute time `t`
// (seconds) and stable IDs; nothing accumulates between frames.

const PI=Math.PI;
const band=(t,at,d)=>{if(![t,at,d].every(Number.isFinite)||d<=0)throw new TypeError('Finite time and positive duration required');const u=(t-at)/d;return u<0||u>=1?null:u;};
const fraction=(v,name)=>{if(!Number.isFinite(v)||v<=0||v>=1)throw new RangeError(`${name} must be between 0 and 1`);};

// 2) Screen shake: decaying stepped jitter so it renders identically on
//    every pass. `amp` is in the project's spatial units (pixels @1080).
function shakeOffset(t,{at=0,duration=.42,amp=20,freq=30,seed=11,decay=2.4}={}){
  const u=band(t,at,duration);
  if(u===null)return {x:0,y:0,r:0,active:false};
  const env=Math.exp(-decay*u)*(1-u),phase=Math.floor((t-at)*freq);
  const h=n=>{const x=Math.imul(phase+n*2654435761,374761393^Math.imul(seed,668265263));return ((x>>>0)%1000)/500-1;};
  return {x:h(1)*amp*env,y:h(7)*amp*env*.72,r:h(13)*1.7*env,active:true};
}

// 3) Impact scale: instant punch-in zoom that settles back to `base`.
function impactScale(t,{at=0,duration=.5,base=1,punch=.18,rise=.22}={}){
  fraction(rise,'rise');
  const u=band(t,at,duration);
  if(u===null)return {scale:base,u:0};
  const k=u<rise?outCubic(u/rise):1-outCubic((u-rise)/(1-rise));
  return {scale:base+punch*k,u};
}

// 4) Impact zoom = punch scale + a small positional kick (whole-frame).
function impactZoom(t,o={}){
  const s=impactScale(t,o);
  const u=band(t,o.at??0,o.duration??.5);
  const kick=u===null?0:Math.sin(u*PI)*(o.drift??10);
  return {scale:s.scale,x:kick,y:0};
}

// 5) Glitch burst: RGB split amount + horizontal displaced slices.
//    Feed `rgb` to channelShift and draw the slices by copying rows.
function glitchState(t,{at=0,duration=.36,amount=14,slices=9,seed=5}={}){
  const u=band(t,at,duration);
  if(u===null)return {active:false,rgb:0,slices:[]};
  if(!Number.isInteger(slices)||slices<0)throw new TypeError('Nonnegative integer slices required');
  const env=Math.exp(-3*u)*(1-u),phase=Math.floor((t-at)*24);
  const rnd=n=>{const x=Math.imul(phase+n*97,374761393^Math.imul(seed,668265263));return ((x>>>0)%1000)/1000;};
  const sl=Array.from({length:slices},(_,i)=>({y:rnd(i),h:.02+rnd(i+50)*.07,shift:(rnd(i+20)-.5)*amount*2*env}));
  return {active:true,rgb:Math.round(amount*env),slices:sl};
}

// Reuse a full-frame work surface; slices never replace the complete base.
const glitchBuffers=new WeakMap();
function drawGlitch(ctx,src,w,h,g){
  if(!g.active)return ctx.drawImage(src,0,0);
  let buffer=glitchBuffers.get(src);
  if(!buffer){buffer=ctx.canvas.ownerDocument ? ctx.canvas.ownerDocument.createElement('canvas') : new OffscreenCanvas(w,h);glitchBuffers.set(src,buffer);}
  if(buffer.width!==w)buffer.width=w;if(buffer.height!==h)buffer.height=h;
  const b=buffer.getContext('2d',{willReadFrequently:true});
  b.clearRect(0,0,w,h);b.drawImage(src,0,0,w,h);
  for(const s of g.slices){
    const y=Math.max(0,Math.min(h-1,Math.floor(s.y*h))),hh=Math.min(h-y,Math.max(1,Math.floor(s.h*h)));
    const shift=((Math.round(s.shift)%w)+w)%w;
    b.clearRect(0,y,w,hh);b.drawImage(src,0,y,w,hh,shift,y,w,hh);
    if(shift)b.drawImage(src,0,y,w,hh,shift-w,y,w,hh);
  }
  const offset=Math.abs(Math.round(g.rgb||0));
  if(offset){
    const image=b.getImageData(0,0,w,h),source=image.data.slice(),out=image.data;
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const i=(y*w+x)*4;let alpha=0;
      for(let ch=0;ch<3;ch++){
        const sx=x+(ch===0?-offset:ch===2?offset:0),j=(y*w+sx)*4;
        const a=sx>=0&&sx<w?source[j+3]:0;
        out[i+ch]=a?source[j+ch]:0;alpha=Math.max(alpha,a);
      }
      out[i+3]=alpha;
    }
    b.putImageData(image,0,0);
  }
  ctx.drawImage(buffer,0,0);
}

// 6) Radial speed lines that shoot outward from a centre (normalized 0..1).
function speedLines(t,{at=0,duration=.36,count=20,length=140,seed=3,center=[.5,.5],spin=0}={}){
  const u=band(t,at,duration);
  if(u===null)return [];
  const env=Math.exp(-2.6*u),grow=clamp(u*3);
  return Array.from({length:count},(_,i)=>{
    const a=(i/count)*PI*2+rand(i,seed)*.25+spin;
    return {angle:a,len:length*env*grow,alpha:env,center};
  });
}

// 7) Whip pan: fast one-direction sweep with motion-blur strength.
function whipPan(t,{at=0,duration=.34,distance=120,axis='x'}={}){
  const u=band(t,at,duration);
  if(u===null)return {offset:0,offsetY:0,blur:0};
  const offset=Math.sin(u*PI)*distance, blur=Math.sin(u*PI)*14;
  return {offset:axis==='x'?offset:0,offsetY:axis==='y'?offset:0,blur};
}

// 9) Beat-snapped hit pulse (stronger, sharper than beatPulse).
function hitPulse(t,beats,{decay=16,amp=1}={}){
  let last=-1;
  for(const b of beats){if(b<=t)last=b;else break;}
  if(last<0)return 0;
  return amp*Math.exp(-(t-last)*decay);
}
function snapToBeat(time,beats){
  if(!Number.isFinite(time)||!beats.length||beats.some(b=>!Number.isFinite(b)))throw new TypeError('Finite event and nonempty beats required');
  let best=beats[0],bd=Infinity;
  for(const b of beats){const d=Math.abs(b-time);if(d<bd){bd=d;best=b;}}
  return {beat:best,delta:time-best};
}

// 10) Musical grid arithmetic only; no energy-to-shot-length heuristic.
function beatInterval(bpm,{subdiv=1}={}){
  if(![bpm,subdiv].every(v=>Number.isFinite(v)&&v>0))throw new TypeError('Positive BPM and subdivision required');
  return 60/bpm/subdiv;
}
return {shakeOffset,impactScale,impactZoom,glitchState,drawGlitch,speedLines,whipPan,hitPulse,snapToBeat,beatInterval};
})();
// endregion

// region optical-effects
const part_2 = (() => {
const smooth = dependency_7;
const rand = dependency_8;
// Optical effects: sparkle/star glints, diamond highlights and lens flare.
// Pure and deterministic; draw helpers take a 2D context, field helpers
// return stable records from time and IDs.

const PI=Math.PI;

// 1) Four-point sparkle (star glint). `size` is the outer radius.
function drawSparkle(ctx,x,y,size,{points=4,rotation=0,color='#ffffff',alpha=1,inner=.26}={}){
  ctx.save();ctx.translate(x,y);ctx.rotate(rotation);ctx.globalAlpha*=alpha;ctx.fillStyle=color;
  ctx.beginPath();
  for(let i=0;i<points*2;i++){
    const r=i%2?size*inner:size,a=i*PI/points-PI/2;
    ctx[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r);
  }
  ctx.closePath();ctx.fill();
  // soft additive core
  ctx.globalAlpha*=.5;ctx.beginPath();ctx.arc(0,0,size*inner*.9,0,PI*2);ctx.fill();
  ctx.restore();
}

// 2) Stable sparkle field: fixed positions that twinkle on their own phase.
function sparkleField(count,{width,height,seed=17,margin=.05,rate=2.4}={}){
  return Array.from({length:count},(_,i)=>{
    const x=(margin+rand(i,seed)*(1-margin*2))*width;
    const y=(margin+rand(i+99,seed)*(1-margin*2))*height;
    return {id:i,x,y,phase:rand(i+7,seed)*PI*2,rate:rate*(.6+rand(i+3,seed)*.8),base:8+rand(i+5,seed)*22};
  });
}
// Twinkle scale/alpha at time t for one record.
function twinkleAt(r,t){
  const w=.5+.5*Math.sin(t*r.rate+r.phase);
  return {x:r.x,y:r.y,size:r.base*(.4+w),alpha:w*w,rotation:t*.4+r.phase};
}

// 3) Sparkle burst: glints radiating from a centre and fading.
function sparkleBurst(count,{at=0,duration=.9,origin=[0,0],speed=260,spread=PI*2,direction=-PI/2,seed=23,size=26}={}){
  const recs=[];
  for(let i=0;i<count;i++){
    const a=direction+(rand(i*4,seed)-.5)*spread;
    recs.push({id:i,origin:origin.slice(),v:[Math.cos(a)*speed*(.5+rand(i+1,seed)),Math.sin(a)*speed*(.5+rand(i+1,seed))],
      rot:rand(i+2,seed)*PI,size:size*(.6+rand(i+3,seed))});
  }
  return {at,duration,records:recs};
}
function burstAt(b,t){
  const u=(t-b.at)/b.duration;
  if(u<0||u>1)return [];
  const env=1-smooth(u),age=t-b.at;
  return b.records.map(r=>({x:r.origin[0]+r.v[0]*age,y:r.origin[1]+r.v[1]*age,
    size:r.size*(.5+env),alpha:env,rotation:r.rot+u*2}));
}

// 4) Faceted diamond (logo/highlight). Draws outline + internal facets.
function drawDiamond(ctx,cx,cy,s,{rotation=0,fill='#bfe3ff',stroke='#eaf6ff',alpha=1,facets=true,glint=0}={}){
  ctx.save();ctx.translate(cx,cy);ctx.rotate(rotation);ctx.globalAlpha*=alpha;
  const top=[[-.5,-.5],[.5,-.5],[.62,-.18],[0,.62],[-.62,-.18]];
  const P=q=>[q[0]*s,q[1]*s];
  ctx.beginPath();top.forEach((q,i)=>{const p=P(q);ctx[i?'lineTo':'moveTo'](p[0],p[1]);});ctx.closePath();
  ctx.fillStyle=fill;ctx.fill();ctx.lineWidth=Math.max(1.5,s*.03);ctx.strokeStyle=stroke;ctx.stroke();
  if(facets){
    ctx.globalAlpha*=.55;ctx.beginPath();
    ctx.moveTo(-.62*s,-.18*s);ctx.lineTo(.62*s,-.18*s);
    ctx.moveTo(-.5*s,-.5*s);ctx.lineTo(0,-.18*s);ctx.lineTo(.5*s,-.5*s);
    ctx.moveTo(0,-.18*s);ctx.lineTo(0,.62*s);
    ctx.stroke();
  }
  ctx.restore();
  if(glint>0){const x=s*.28,y=-s*.3;drawSparkle(ctx,cx+x*Math.cos(rotation)-y*Math.sin(rotation),cy+x*Math.sin(rotation)+y*Math.cos(rotation),s*.34,{alpha:glint*alpha,rotation:rotation+PI/4});}
}

// 5) Lens flare: ghost circles + core + horizontal streak along a line.
//    pos=[x,y] is the light source in pixels; intensity 0..1.
function drawLensFlare(ctx,pos,intensity,{w,h,color=[255,240,210],ghosts=5}={}){
  if(intensity<=.01)return;
  const cx=w*.5,cy=h*.5;
  ctx.save();ctx.globalCompositeOperation='lighter';
  // horizontal + vertical streak through the source
  const ss=Math.max(w,h)*.9;
  const g=ctx.createLinearGradient(pos[0]-ss,pos[1],pos[0]+ss,pos[1]);
  const c=`rgba(${color[0]},${color[1]},${color[2]},`;
  g.addColorStop(0,c+'0)');g.addColorStop(.5,c+intensity*.55+')');g.addColorStop(1,c+'0)');
  ctx.fillStyle=g;ctx.fillRect(pos[0]-ss,pos[1]-1,ss*2,2);
  const g2=ctx.createLinearGradient(pos[0],pos[1]-ss,pos[0],pos[1]+ss);
  g2.addColorStop(0,c+'0)');g2.addColorStop(.5,c+intensity*.35+')');g2.addColorStop(1,c+'0)');
  ctx.fillStyle=g2;ctx.fillRect(pos[0]-1,pos[1]-ss,2,ss*2);
  // bright core
  const rg=ctx.createRadialGradient(pos[0],pos[1],0,pos[0],pos[1],h*.16);
  rg.addColorStop(0,c+intensity+')');rg.addColorStop(1,c+'0)');
  ctx.fillStyle=rg;ctx.beginPath();ctx.arc(pos[0],pos[1],h*.16,0,PI*2);ctx.fill();
  // ghosts spaced toward the opposite corner
  const axis=Math.hypot(cx-pos[0],cy-pos[1]);
  for(let i=1;i<=ghosts&&axis>h*.12;i++){
    const k=i/(ghosts+1),x=pos[0]+(cx-pos[0])*k*1.8,y=pos[1]+(cy-pos[1])*k*1.8;
    const r=h*.03*(1-k*.5)*intensity;
    ctx.beginPath();ctx.arc(x,y,r,0,PI*2);
    ctx.fillStyle=`rgba(${color[0]},${color[1]},${color[2]},${intensity*.18})`;ctx.fill();
    ctx.strokeStyle=`rgba(${color[0]},${color[1]},${color[2]},${intensity*.4})`;ctx.lineWidth=1.5;ctx.stroke();
  }
  ctx.restore();
}
return {drawSparkle,sparkleField,twinkleAt,sparkleBurst,burstAt,drawDiamond,drawLensFlare};
})();
// endregion

// region repro-effects
const part_3 = (() => {
const clamp = dependency_9;
const lerp = dependency_10;
const smooth = dependency_11;
const rand = dependency_12;
// Deterministic Canvas pixel, mask, timing and data primitives.

function surface(w,h){if(!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1)throw Error('Positive integer dimensions');const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
function pixels(source){const w=source.naturalWidth||source.width,h=source.naturalHeight||source.height,c=surface(w,h),g=c.getContext('2d',{willReadFrequently:true});g.drawImage(source,0,0);return g.getImageData(0,0,w,h);}
const lum=(p,i)=>.2126*p[i]+.7152*p[i+1]+.0722*p[i+2];
function keyPixels(image,{mode='white',low=210,high=250,color=[0,0,0]}={}){
 if(!['white','black','green','silhouette','mask'].includes(mode)||high<=low)throw Error('Invalid key mode/thresholds');
 const out=new ImageData(new Uint8ClampedArray(image.data),image.width,image.height),p=out.data;
 for(let i=0;i<p.length;i+=4){const a=p[i+3],l=lum(p,i);let keep=1;
  if(mode==='mask'){keep=l/255;p[i]=p[i+1]=p[i+2]=255;}
  else if(mode==='white'||mode==='silhouette')keep=1-smooth((l-low)/(high-low));
  else if(mode==='black')keep=smooth((l-low)/(high-low));
  else {const excess=p[i+1]-Math.max(p[i],p[i+2]);keep=1-smooth((excess-low)/(high-low));}
  if(mode==='silhouette'){p[i]=color[0];p[i+1]=color[1];p[i+2]=color[2];}
  p[i+3]=a*keep;
 }return out;
}
function imageFromPixels(image){const c=surface(image.width,image.height);c.getContext('2d').putImageData(image,0,0);return c;}
function alphaMask(source,mask){const a=pixels(source),b=pixels(mask);if(a.width!==b.width||a.height!==b.height)throw Error('Mask dimensions differ');for(let i=0;i<a.data.length;i+=4)a.data[i+3]*=lum(b.data,i)/255*b.data[i+3]/255;return imageFromPixels(a);}
function silhouette(source,color=[0,0,0]){const a=pixels(source);for(let i=0;i<a.data.length;i+=4){a.data[i]=color[0];a.data[i+1]=color[1];a.data[i+2]=color[2];}return imageFromPixels(a);}
function halftone(source,{cell=10,ink='#111',background=null}={}){if(!Number.isInteger(cell)||cell<2)throw Error('cell >=2');const a=pixels(source),c=surface(a.width,a.height),g=c.getContext('2d');if(background){g.fillStyle=background;g.fillRect(0,0,c.width,c.height);}g.fillStyle=ink;
 for(let y=0;y<a.height;y+=cell)for(let x=0;x<a.width;x+=cell){let sum=0,weight=0;const bw=Math.min(cell,a.width-x),bh=Math.min(cell,a.height-y);for(let yy=y;yy<y+bh;yy++)for(let xx=x;xx<x+bw;xx++){const i=(yy*a.width+xx)*4,alpha=a.data[i+3]/255;sum+=(1-lum(a.data,i)/255)*alpha;weight++;}const r=Math.min(bw,bh)*.5*Math.sqrt(sum/weight);if(r>0){g.beginPath();g.arc(x+bw/2,y+bh/2,r,0,Math.PI*2);g.fill();}}return c;}
function channelShift(image,offset=4){if(!Number.isInteger(offset))throw Error('Integer channel offset');const out=new ImageData(image.width,image.height),p=image.data,q=out.data;
 for(let y=0;y<image.height;y++)for(let x=0;x<image.width;x++){const i=(y*image.width+x)*4;q[i+3]=p[i+3];for(let ch=0;ch<3;ch++){const sx=x+(ch===0?-offset:ch===2?offset:0);if(sx>=0&&sx<image.width){const j=(y*image.width+sx)*4;q[i+ch]=p[j+3]?p[j+ch]:0;}}}return out;}
function pixelate(source,{factor=8}={}){if(!Number.isInteger(factor)||factor<1)throw Error('Positive integer factor');const a=pixels(source),small=surface(Math.max(1,Math.ceil(a.width/factor)),Math.max(1,Math.ceil(a.height/factor))),s=small.getContext('2d');s.imageSmoothingEnabled=false;s.drawImage(source,0,0,small.width,small.height);const c=surface(a.width,a.height),g=c.getContext('2d');g.imageSmoothingEnabled=false;g.drawImage(small,0,0,c.width,c.height);return c;}
function scanlines(ctx,w,h,{gap=4,alpha=.12,color='#000'}={}){if(gap<1)throw Error('gap >=1');ctx.save();ctx.globalAlpha*=alpha;ctx.fillStyle=color;for(let y=0;y<h;y+=gap)ctx.fillRect(0,y,w,1);ctx.restore();}
function coverRadius(w,h,x=w/2,y=h/2){return Math.max(...[[0,0],[w,0],[0,h],[w,h]].map(([a,b])=>Math.hypot(a-x,b-y)));}
function wipe(ctx,{shape='circle',u,w,h,x=w/2,y=h/2},draw){if(!['circle','rect','diagonal'].includes(shape))throw Error('Unknown wipe');u=clamp(u);if(u===0)return;ctx.save();try{ctx.beginPath();if(shape==='circle')ctx.arc(x,y,coverRadius(w,h,x,y)*u,0,Math.PI*2);if(shape==='rect'){const a=Math.max(x,w-x)*u,b=Math.max(y,h-y)*u;ctx.rect(x-a,y-b,a*2,b*2);}if(shape==='diagonal'){const z=(w+h)*u;ctx.moveTo(0,0);ctx.lineTo(z,0);ctx.lineTo(0,z);ctx.closePath();}ctx.clip();draw();}finally{ctx.restore();}}
function exposureIndex(t,table,{fps=30,loop=false}={}){if(!table.length||fps<=0)throw Error('Exposure table/fps required');let end=0;for(const [a,b] of table){if(!Number.isInteger(a)||!Number.isInteger(b)||a!==end||b<=a)throw Error('Exposure intervals must be contiguous from zero');end=b;}let f=Math.max(0,Math.floor(t*fps));if(loop)f%=end;else f=Math.min(f,end-1);return table.findIndex(([a,b])=>f>=a&&f<b);}
function stagger(t,index,{start=0,gap=.2,duration=.4}={}){if(duration<=0||gap<0)throw Error('Invalid timing');return smooth((t-start-index*gap)/duration);}
function contourLines(t,{layers=18,width=960,samples=121,spacing=10,amplitude=18,seed=731}={}){if(!Number.isInteger(layers)||layers<1||!Number.isInteger(samples)||samples<2||width<=0||spacing<0)throw Error('Invalid contour controls');return Array.from({length:layers},(_,j)=>Array.from({length:samples},(_,i)=>{const x=i/(samples-1)*width;return [x,-j*spacing+Math.sin(x*.016+t*.8+j*.7)*amplitude+Math.cos(x*.006+j*.9+rand(j,seed))*amplitude*.4];}));}
function radialLayout(count,open,{radius=3.2,rotation=0}={}){if(!Number.isInteger(count)||count<1)throw Error('Positive count');return Array.from({length:count},(_,i)=>{const a=rotation+i/count*Math.PI*2,r=radius*clamp(open);return {x:Math.cos(a)*r,y:Math.sin(a)*r,angle:a};});}
function rollingAngle(distance,radius){if(radius<=0)throw Error('Positive radius');return -distance/radius;}
function histogram(values,edges){if(edges.length<2||edges.some((v,i)=>!Number.isFinite(v)||i&&v<=edges[i-1]))throw Error('Increasing finite edges');const counts=Array(edges.length-1).fill(0);let underflow=0,overflow=0;for(const v of values){if(!Number.isFinite(v))throw Error('Finite data only');if(v<edges[0]){underflow++;continue;}if(v>edges.at(-1)){overflow++;continue;}let k=counts.length-1;for(let i=0;i<counts.length;i++)if(v<edges[i+1]){k=i;break;}counts[k]++;}return {edges:edges.slice(),counts,underflow,overflow};}
function valueNoise(x,y,seed){const a=Math.floor(x),b=Math.floor(y),u=smooth(x-a),v=smooth(y-b),at=(i,j)=>rand(Math.imul(i,374761393)^Math.imul(j,668265263),seed);return lerp(lerp(at(a,b),at(a+1,b),u),lerp(at(a,b+1),at(a+1,b+1),u),v);}
function inkField(t,{width=96,height=96,seed=731,duration=2,color=[20,20,20]}={}){if(duration<=0)throw Error('Positive duration');const out=new ImageData(width,height),p=out.data,u=clamp(t/duration);for(let y=0;y<height;y++)for(let x=0;x<width;x++){const nx=(x/width-.5)*2,ny=(y/height-.5)*2,wx=nx+(valueNoise(nx*3+t*.2,ny*3,seed)-.5)*.3,wy=ny+(valueNoise(nx*3,ny*3-t*.2,seed+1)-.5)*.3;let density=0,amp=.5,f=3;for(let k=0;k<4;k++){density+=amp*valueNoise(wx*f,wy*f,seed+k*31);amp*=.5;f*=2;}const edge=.12+u*.85+(density-.45)*.32,r=Math.hypot(wx,wy),alpha=1-smooth((r-edge)/.1+.5),i=(y*width+x)*4;p[i]=color[0];p[i+1]=color[1];p[i+2]=color[2];p[i+3]=alpha*(.55+density*.4)*255;}return out;}
return {surface,pixels,keyPixels,imageFromPixels,alphaMask,silhouette,halftone,channelShift,pixelate,scanlines,coverRadius,wipe,exposureIndex,stagger,contourLines,radialLayout,rollingAngle,histogram,inkField};
})();
// endregion

// region style-operators
const part_4 = (() => {
const rand = dependency_13;
// Original deterministic style primitives. Output data, not an automatic director.

const finite=(v,name)=>{if(!Number.isFinite(v))throw new Error(name+' must be finite');};
const integer=(v,min,name)=>{if(!Number.isInteger(v)||v<min)throw new Error(name+' must be an integer >= '+min);};
function points2(points){
 if(!Array.isArray(points)||points.length<2||!points.every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)))throw new Error('points must be finite 2D arrays');
 return points;
}
function exposureIndex(t,{fps=24,on=2,offset=0}={}){
 finite(t,'time');finite(offset,'offset');finite(fps,'fps');if(fps<=0)throw new Error('fps must be positive');integer(on,1,'on');
 return Math.floor((t-offset)*fps/on+1e-10);
}
function boilPolyline(points,t,{fps=24,on=2,offset=0,amplitude=1.2,seed=731,id=0,variants=3,lockEnds=true}={}){
 points2(points);finite(amplitude,'amplitude');if(amplitude<0)throw new Error('amplitude must be nonnegative');integer(variants,1,'variants');integer(seed,0,'seed');integer(id,0,'id');
 const index=exposureIndex(t,{fps,on,offset}),v=((index%variants)+variants)%variants;
 const phase=rand(id*97+v*17,seed)*Math.PI*2;
 return points.map((p,i)=>{
  if(amplitude===0 || (lockEnds && (i===0 || i===points.length-1)))return p.slice();
  const u=i/(points.length-1),a=points[Math.max(0,i-1)],b=points[Math.min(points.length-1,i+1)];
  const dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy)||1;
  const envelope=lockEnds?Math.sin(Math.PI*u):1;
  const displacement=amplitude*envelope*(.7*Math.sin(u*Math.PI*4+phase)+.3*Math.sin(u*Math.PI*9+phase*1.7));
  return [p[0]-dy/length*displacement,p[1]+dx/length*displacement];
 });
}
function measurePolyline(points){
 points2(points);const distance=[0],copy=points.map(p=>p.slice());
 for(let i=1;i<copy.length;i++)distance.push(distance.at(-1)+Math.hypot(copy[i][0]-copy[i-1][0],copy[i][1]-copy[i-1][1]));
 if(distance.at(-1)<=0)throw new Error('path length must be positive');
 return {points:copy,distance,length:distance.at(-1)};
}
function revealPolyline(path,p){
 finite(p,'progress');if(!path?.points||!(path.length>0))throw new Error('use measurePolyline first');
 const limit=Math.max(0,Math.min(1,p))*path.length,out=[path.points[0].slice()];
 if(limit===0)return out;
 for(let i=1;i<path.points.length;i++){
  if(path.distance[i]<=limit){out.push(path.points[i].slice());continue;}
  const prev=path.distance[i-1],span=path.distance[i]-prev,u=span>0?(limit-prev)/span:0;
  out.push(path.points[i-1].map((v,k)=>v+(path.points[i][k]-v)*u));break;
 }
 return out;
}
function cyclePalette(palette,shift,{from=0,to=palette.length-1}={}){
 if(!Array.isArray(palette)||!palette.length||palette.length>256||!palette.every(p=>Array.isArray(p)&&p.length===4&&p.every(v=>Number.isInteger(v)&&v>=0&&v<=255)))throw new Error('palette must contain 1..256 RGBA byte arrays');
 integer(from,0,'from');integer(to,from,'to');if(to>=palette.length)throw new Error('palette range out of bounds');
 if(!Number.isInteger(shift))throw new Error('shift must be integer');
 const count=to-from+1,mod=n=>((n%count)+count)%count;
 return palette.map((p,i)=>(i<from||i>to?p:palette[from+mod(i-from+shift)]).slice());
}
function indexedPixels(indices,width,height,palette,{shift=0,from=0,to=palette.length-1,transparentIndex=null}={}){
 integer(width,1,'width');integer(height,1,'height');const colors=cyclePalette(palette,shift,{from,to});
 if(!indices||indices.length!==width*height)throw new Error('index dimensions mismatch');
 if(transparentIndex!==null && (!Number.isInteger(transparentIndex)||transparentIndex<0||transparentIndex>=colors.length))throw new Error('transparent index out of range');
 const data=new Uint8ClampedArray(width*height*4);
 for(let i=0;i<indices.length;i++){
  const index=indices[i];if(!Number.isInteger(index)||index<0||index>=colors.length)throw new Error('pixel index out of range');
  data.set(colors[index],i*4);if(index===transparentIndex)data[i*4+3]=0;
 }
 return {width,height,data};
}
return {exposureIndex,boilPolyline,measurePolyline,revealPolyline,cyclePalette,indexedPixels};
})();
// endregion

// region visual-operators
const part_5 = (() => {
const clamp = dependency_14;
const lerp = dependency_15;
const smooth = dependency_16;
const rand = dependency_17;
// General visual operators. Inputs use seconds and project-defined spatial units.

const positive=(x,name)=>{if(!Number.isFinite(x)||x<=0)throw Error(name+' must be positive and finite');};
const integer=(x,name)=>{positive(x,name);if(!Number.isInteger(x))throw Error(name+' must be an integer');};
function makeEmitter(count,{seed=731,start=0,span=2,life=1.5,origin=[0,0],speed=100,spread=Math.PI*2,direction=-Math.PI/2}={}){integer(count,'count');positive(life,'life');if(!Number.isFinite(span)||span<0||!Number.isFinite(start)||!Number.isFinite(speed)||!Number.isFinite(spread)||origin.length!==2||origin.some(v=>!Number.isFinite(v)))throw Error('Invalid emitter parameters');return Array.from({length:count},(_,id)=>{const a=direction+(rand(id*4,seed)-.5)*spread,s=speed*(.5+rand(id*4+1,seed));return {id,birth:start+span*rand(id*4+2,seed),life:life*(.7+.6*rand(id*4+3,seed)),origin:origin.slice(),velocity:[Math.cos(a)*s,Math.sin(a)*s]};});}
function emitterAt(records,t,{gravity=[0,0]}={}){return records.map(r=>{const age=t-r.birth,visible=age>=0&&age<r.life,a=clamp(age,0,r.life);return {id:r.id,visible,x:r.origin[0]+r.velocity[0]*a+.5*gravity[0]*a*a,y:r.origin[1]+r.velocity[1]*a+.5*gravity[1]*a*a,alpha:visible?1-smooth(a/r.life):0,age};});}
function rk4(p,t,dt,field,id){const a=field(p[0],p[1],t,id),b=field(p[0]+a[0]*dt/2,p[1]+a[1]*dt/2,t+dt/2,id),c=field(p[0]+b[0]*dt/2,p[1]+b[1]*dt/2,t+dt/2,id),d=field(p[0]+c[0]*dt,p[1]+c[1]*dt,t+dt,id);const q=p.map((v,k)=>v+dt*(a[k]+2*b[k]+2*c[k]+d[k])/6);if(q.some(v=>!Number.isFinite(v)))throw Error('Nonfinite flow state');return q;}
function bakeFlow(initial,field,{duration=4,hz=60}={}){positive(duration,'duration');positive(hz,'hz');integer(initial.length,'particle count');if(initial.some(p=>p.length!==2||p.some(v=>!Number.isFinite(v))))throw Error('Flow requires finite 2D positions');const steps=Math.ceil(duration*hz),dt=duration/steps,count=initial.length,data=new Float32Array((steps+1)*count*2);let points=initial.map(p=>p.slice());for(let f=0;f<=steps;f++){points.forEach((p,i)=>data.set(p,(f*count+i)*2));if(f<steps)points=points.map((p,i)=>rk4(p,f*dt,dt,field,i));}return {count,steps,dt,duration,data};}
function sampleFlow(cache,t,buffer=new Float32Array(cache.count*2)){if(buffer.length!==cache.count*2)throw Error('Flow buffer size mismatch');const f=clamp(t/cache.dt,0,cache.steps),a=Math.min(Math.floor(f),cache.steps-1),u=f-a;for(let k=0;k<buffer.length;k++)buffer[k]=lerp(cache.data[a*buffer.length+k],cache.data[(a+1)*buffer.length+k],u);return buffer;}
function trailAt(position,t,{seconds=.3,samples=12,start=0}={}){positive(seconds,'trail duration');integer(samples,'trail samples');if(samples<2)throw Error('At least 2 trail samples');const out=[];for(let i=0;i<samples;i++){const age=seconds*(1-i/(samples-1)),at=t-age;if(at>=start)out.push({at,position:position(at),alpha:1-age/seconds});}return out;}
function explodeAt(parts,p,{center=[0,0,0],strength=2}={}){return parts.map((part,i)=>{const v=part.direction||part.position.map((x,k)=>x-center[k]),n=Math.hypot(...v);if(n===0&&!part.direction)throw Error('Central part requires explicit explode direction');const d=n?v.map(x=>x/n):[0,0,0];return {id:part.id??i,position:part.position.map((x,k)=>x+d[k]*strength*clamp(p)),direction:d};});}
function dissolvePixels(image,p,{seed=731,softness=.08,cell=4}={}){if(!Number.isFinite(p))throw Error('Finite dissolve progress');positive(softness,'softness');integer(cell,'cell');const q=new ImageData(new Uint8ClampedArray(image.data),image.width,image.height);p=clamp(p);for(let y=0;y<image.height;y++)for(let x=0;x<image.width;x++){const i=(y*image.width+x)*4,key=Math.imul(Math.floor(x/cell),374761393)^Math.imul(Math.floor(y/cell),668265263),threshold=rand(key,seed),coverage=p===0?0:p===1?1:smooth((p-threshold)/softness+.5);q.data[i+3]*=coverage;}return q;}
function shutterTimes(t,{fps=30,shutter=.5,samples=5,from=0,to=Infinity}={}){positive(fps,'fps');integer(samples,'samples');if(!Number.isFinite(shutter)||shutter<0||shutter>1||from>to)throw Error('Invalid shutter bounds');return Array.from({length:samples},(_,i)=>({time:clamp(t+(samples===1?0:i/(samples-1)-.5)*shutter/fps,from,to),weight:1/samples}));}
function gridPositions(count,{cols=8,dx=40,dy=40,origin=[0,0]}={}){integer(count,'count');integer(cols,'cols');return Array.from({length:count},(_,i)=>[origin[0]+i%cols*dx,origin[1]+Math.floor(i/cols)*dy]);}
function sampleFlowPoint(cache,id,t){if(!Number.isInteger(id)||id<0||id>=cache.count)throw Error('Flow particle id outside cache');const f=clamp(t/cache.dt,0,cache.steps),a=Math.min(Math.floor(f),cache.steps-1),u=f-a;return [0,1].map(k=>lerp(cache.data[(a*cache.count+id)*2+k],cache.data[((a+1)*cache.count+id)*2+k],u));}
return {makeEmitter,emitterAt,bakeFlow,sampleFlow,trailAt,explodeAt,dissolvePixels,shutterTimes,gridPositions,sampleFlowPoint};
})();
// endregion

export const TAU = part_0.TAU;
export const easeInOut = part_0.easeInOut;
export const hit = part_0.hit;
export const cueEnvelope = part_0.cueEnvelope;
export const polyline = part_0.polyline;
export const resample = part_0.resample;
export const matchContours = part_0.matchContours;
export const morphPoints = part_0.morphPoints;
export const glyphPoints = part_0.glyphPoints;
export const project = part_0.project;
export const rotate3 = part_0.rotate3;
export const orbitParticle = part_0.orbitParticle;
export const twoBone = part_0.twoBone;
export const ribbon = part_0.ribbon;
export const strokePath = part_0.strokePath;
export const ring = part_0.ring;
export const circleReveal = part_0.circleReveal;
export const drawImagePivot = part_0.drawImagePivot;
export const wrapCJK = part_0.wrapCJK;
export const placeLabels = part_0.placeLabels;
export const makeGrain = part_0.makeGrain;
export const shakeOffset = part_1.shakeOffset;
export const impactScale = part_1.impactScale;
export const impactZoom = part_1.impactZoom;
export const glitchState = part_1.glitchState;
export const drawGlitch = part_1.drawGlitch;
export const speedLines = part_1.speedLines;
export const whipPan = part_1.whipPan;
export const hitPulse = part_1.hitPulse;
export const snapToBeat = part_1.snapToBeat;
export const beatInterval = part_1.beatInterval;
export const drawSparkle = part_2.drawSparkle;
export const sparkleField = part_2.sparkleField;
export const twinkleAt = part_2.twinkleAt;
export const sparkleBurst = part_2.sparkleBurst;
export const burstAt = part_2.burstAt;
export const drawDiamond = part_2.drawDiamond;
export const drawLensFlare = part_2.drawLensFlare;
export const surface = part_3.surface;
export const pixels = part_3.pixels;
export const keyPixels = part_3.keyPixels;
export const imageFromPixels = part_3.imageFromPixels;
export const alphaMask = part_3.alphaMask;
export const silhouette = part_3.silhouette;
export const halftone = part_3.halftone;
export const channelShift = part_3.channelShift;
export const pixelate = part_3.pixelate;
export const scanlines = part_3.scanlines;
export const coverRadius = part_3.coverRadius;
export const wipe = part_3.wipe;
export const exposureIndex = part_3.exposureIndex;
export const stagger = part_3.stagger;
export const contourLines = part_3.contourLines;
export const radialLayout = part_3.radialLayout;
export const rollingAngle = part_3.rollingAngle;
export const histogram = part_3.histogram;
export const inkField = part_3.inkField;
export const styleExposureIndex = part_4.exposureIndex;
export const boilPolyline = part_4.boilPolyline;
export const measurePolyline = part_4.measurePolyline;
export const revealPolyline = part_4.revealPolyline;
export const cyclePalette = part_4.cyclePalette;
export const indexedPixels = part_4.indexedPixels;
export const makeEmitter = part_5.makeEmitter;
export const emitterAt = part_5.emitterAt;
export const bakeFlow = part_5.bakeFlow;
export const sampleFlow = part_5.sampleFlow;
export const trailAt = part_5.trailAt;
export const explodeAt = part_5.explodeAt;
export const dissolvePixels = part_5.dissolvePixels;
export const shutterTimes = part_5.shutterTimes;
export const gridPositions = part_5.gridPositions;
export const sampleFlowPoint = part_5.sampleFlowPoint;
