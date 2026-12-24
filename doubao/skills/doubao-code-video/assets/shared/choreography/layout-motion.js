// Shared implementations; each region preserves its original lexical scope.
import {compileTrack as dependency_0} from "../time/timing.js";
import {rand as dependency_1} from "../time/timing.js";

// region layout-motion
const part_0 = (() => {

// Original, frame-addressable state helpers. No DOM, ticker or mutable simulation.
const unit = x => Math.max(0, Math.min(1, x));
const finite = (...xs) => xs.every(Number.isFinite);
const ease = p => p * p * (3 - 2 * p);
const mix = (a, b, p) => a + (b - a) * p;
function checkTime(frame, start, duration) {
  if (!finite(frame, start, duration) || duration <= 0) throw new Error('Finite time and positive duration required');
}
function boxes(rows) {
  if (!Array.isArray(rows) || !rows.length) throw new Error('Nonempty box array required');
  const map = new Map();
  for (const a of rows) {
    if (typeof a.id !== 'string' || !a.id || map.has(a.id) || !finite(a.x, a.y, a.w, a.h) || a.w <= 0 || a.h <= 0)
      throw new Error('Unique IDs and finite positive rectangles required');
    map.set(a.id, {id: a.id, x: a.x, y: a.y, w: a.w, h: a.h});
  }
  return map;
}

// Both layouts must contain the same IDs. Appearances/departures need separate tracks.
// Coordinates use one common space. Renderer handles image cropping and text separately.
function compileBoxLayout(from, to) {
  const a = boxes(from), b = boxes(to);
  if (a.size !== b.size || [...a.keys()].some(id => !b.has(id))) throw new Error('Matching box IDs required');
  const pairs = [...a].map(([id, box]) => [box, b.get(id)]);
  return progress => {
    if (!finite(progress)) throw new Error('Finite progress required');
    const p = ease(unit(progress));
    return pairs.map(([x, y]) => ({id: x.id, ...Object.fromEntries(['x','y','w','h'].map(k => [k,mix(x[k],y[k],p)]))}));
  };
}

// Displacement is measured from fixed anchors, never from last frame's moved points.
// Not a collision solver. Explicitly lay out important final positions when needed.
function neighborOffsets(anchors, {center, radius, amplitude, strength = 1} = {}) {
  if (!Array.isArray(anchors) || !center || !finite(center.x, center.y, radius, amplitude, strength) || radius <= 0 || strength < 0 || strength > 1)
    throw new Error('Finite center/radius/amplitude and strength in 0..1 required');
  const ids = new Set();
  return anchors.map(a => {
    if (typeof a.id !== 'string' || !a.id || ids.has(a.id) || !finite(a.x, a.y)) throw new Error('Unique anchor IDs and finite positions required');
    ids.add(a.id);
    const dx = a.x - center.x, dy = a.y - center.y, d = Math.hypot(dx, dy);
    const weight = unit(1 - d / radius) ** 2 * strength;
    const distance = amplitude * weight;
    return {id: a.id, dx: distance * (d ? dx / d : 1), dy: distance * (d ? dy / d : 0), weight};
  });
}

// origin is in cell-center coordinates: top-left cell is {x:0,y:0}.
// Returns row-major cells. Last cell finishes at start+spreadFrames+cellFrames.
function gridWave(frame, {rows, columns, origin, start = 0, spreadFrames, cellFrames} = {}) {
  checkTime(frame, start, cellFrames);
  if (![rows, columns].every(x => Number.isInteger(x) && x > 0) || !origin || !finite(origin.x, origin.y, spreadFrames) || spreadFrames < 0)
    throw new Error('Positive grid dimensions, finite origin and nonnegative spread required');
  const distances = Array.from({length: rows * columns}, (_, i) => Math.hypot(i % columns - origin.x, Math.floor(i / columns) - origin.y));
  const max = Math.max(...distances);
  return distances.map((d, i) => {
    const delay = max ? spreadFrames * d / max : 0;
    return {id: `cell-${i}`, row: Math.floor(i / columns), column: i % columns, delay,
      progress: ease(unit((frame - start - delay) / cellFrames))};
  });
}

// Copies share the project's path P(progress); each copy gets its own time offset.
// After all have arrived, mergeFrames removes earlier copies, retaining the last.
function repeaterStates(frame, {count, start = 0, gapFrames, travelFrames, mergeFrames} = {}) {
  checkTime(frame, start, travelFrames);
  if (!Number.isInteger(count) || count < 1 || !finite(gapFrames, mergeFrames) || gapFrames < 0 || mergeFrames <= 0)
    throw new Error('Positive count/merge duration and nonnegative gap required');
  const arrival = start + (count - 1) * gapFrames + travelFrames;
  const merge = ease(unit((frame - arrival) / mergeFrames));
  return Array.from({length: count}, (_, i) => {
    const local = frame - start - i * gapFrames;
    const progress = ease(unit(local / travelFrames));
    return {id: `copy-${i}`, progress, opacity: local < 0 ? 0 : i === count - 1 ? 1 : 1 - merge};
  });
}
return {compileBoxLayout,neighborOffsets,gridWave,repeaterStates};
})();
// endregion

// region presentation-mechanisms
const part_1 = (() => {

// Original frame-seekable building blocks. Coordinates are project pixels unless stated.
const clamp=x=>Math.min(1,Math.max(0,x));
const phase=(t,a,b)=>{if(!(b>a))throw new Error('Phase end must exceed start');return clamp((t-a)/(b-a));};
const smooth=x=>{x=clamp(x);return x*x*x*(x*(x*6-15)+10);};
const mix=(a,b,p)=>a+(b-a)*p;
function cubic(a,b,c,d,p){p=clamp(p);const q=1-p;return [0,1].map(i=>q*q*q*a[i]+3*q*q*p*b[i]+3*q*p*p*c[i]+p*p*p*d[i]);}
function curveTable(a,b,c,d,steps=128){
  if(!Number.isInteger(steps)||steps<2)throw new Error('Need at least two curve steps');
  const points=Array.from({length:steps+1},(_,i)=>cubic(a,b,c,d,i/steps));let total=0;
  const lengths=[0];for(let i=1;i<points.length;i++){total+=Math.hypot(points[i][0]-points[i-1][0],points[i][1]-points[i-1][1]);lengths.push(total);}
  return {points,lengths,total};
}
function pointOnCurve(table,p){
  const distance=clamp(p)*table.total;let i=1;while(i<table.lengths.length-1&&table.lengths[i]<distance)i++;
  const a=table.points[i-1],b=table.points[i],d=table.lengths[i]-table.lengths[i-1];const q=d?(distance-table.lengths[i-1])/d:0;
  return {x:mix(a[0],b[0],q),y:mix(a[1],b[1],q),angle:Math.atan2(b[1]-a[1],b[0]-a[0])};
}
function strokeWindow(path,head,tail=0){
  head=clamp(head);tail=Math.min(head,clamp(tail));const length=path.getTotalLength();
  path.style.strokeDasharray=`${(head-tail)*length} ${length*2}`;path.style.strokeDashoffset=String(-tail*length);
  path.style.opacity=head>tail?'1':'0';const tip=path.getPointAtLength(head*length);return {x:tip.x,y:tip.y,length};
}
function gatherCards(items,t,{start=0,stagger=.12,duration=.7,target,spread=.08}={}){
  if(!target||!items.length)throw new Error('Card targets/items required');
  const seen=new Set();return items.map((item,i)=>{
    if(!item.id||seen.has(item.id))throw new Error('Stable unique card IDs required');seen.add(item.id);
    const p=smooth(phase(t,start+i*stagger,start+i*stagger+duration));const from=item.from;
    const to=[target[0]+(i-(items.length-1)/2)*spread,target[1]];
    const xy=cubic(from,[from[0],from[1]-90],[to[0],to[1]+60],to,p);
    return {id:item.id,x:xy[0],y:xy[1],rotation:mix(item.rotation||0,0,p),scale:mix(1,.2,p),opacity:1-smooth(phase(p,.72,1)),z:item.z??i,progress:p};
  }).sort((a,b)=>a.z-b.z);
}
function explodedLayers(items,t,{start=0,end=1,origin=[0,0],width=300,height=160,gap=44,yaw=-.35,tilt=.55}={}){
  const p=smooth(phase(t,start,end));return items.map((item,i)=>{
    const z=(i-(items.length-1)/2)*gap*p;
    const project=(x,y)=>[origin[0]+x*Math.cos(yaw)-y*Math.sin(yaw),origin[1]+(x*Math.sin(yaw)+y*Math.cos(yaw))*Math.sin(tilt)-z];
    const corners=[[-width/2,-height/2],[width/2,-height/2],[width/2,height/2],[-width/2,height/2]].map(v=>project(...v));
    return {id:item.id,z,corners,labelAnchor:corners[1],opacity:1,progress:p};
  }); // Far-to-near input order must be declared by caller.
}
function branchGraph(nodes,edges,t){
  const byId=new Map(nodes.map(n=>[n.id,n]));if(byId.size!==nodes.length)throw new Error('Duplicate node IDs');
  return edges.map(e=>{
    const a=byId.get(e.from),b=byId.get(e.to);if(!a||!b)throw new Error('Unknown graph endpoint');
    // Optional named ports are node-local offsets; drawing and packet motion
    // can share the same boundary anchors instead of travelling through boxes.
    const port=(node,name)=>{
      if(name===undefined)return [node.x,node.y];
      const v=node.ports?.[name];
      if(!Array.isArray(v)||v.length!==2||!v.every(Number.isFinite))throw new Error(`Invalid graph port: ${node.id}.${name}`);
      return [node.x+v[0],node.y+v[1]];
    };
    const A=port(a,e.fromPort),B=port(b,e.toPort);
    if(![...A,...B].every(Number.isFinite))throw new Error('Nonfinite graph anchor');
    const bend=e.bend??(B[0]-A[0])*.45;
    const table=curveTable(A,[A[0]+bend,A[1]],[B[0]-bend,B[1]],B);
    const p=smooth(phase(t,e.start,e.end));return {...e,table,progress:p,tip:pointOnCurve(table,p),visible:t>=e.start};
  });
}
function collectionState(items,t,{startX=0,endX=320,start=0,end=4,ground=180,jump=.35}={}){
  const p=phase(t,start,end),x=mix(startX,endX,p);let lift=0;
  const states=items.map(item=>{const u=(t-item.at)/jump;const collected=t>=item.at;
    if(u>=-1&&u<=1)lift=Math.max(lift,Math.cos(u*Math.PI/2)*26);
    return {...item,collected,opacity:collected?0:1,slotOpacity:collected?.18:0};});
  return {x:Math.round(x),y:Math.round(ground-lift),items:states,count:states.filter(i=>i.collected).length,complete:states.every(i=>i.collected)};
}
function circleCover(width,height,center,p){
  const radius=Math.max(...[[0,0],[width,0],[0,height],[width,height]].map(([x,y])=>Math.hypot(x-center[0],y-center[1])));
  return {x:center[0],y:center[1],radius:radius*smooth(p)};
}
function galleryLayout(items,{columns=4,cellWidth=160,cellHeight=90,gap=14,origin=[0,0]}={}){
  if(columns<1||!Number.isInteger(columns))throw new Error('Positive integer columns required');
  return items.map((item,i)=>({id:item.id,x:origin[0]+i%columns*(cellWidth+gap),y:origin[1]+Math.floor(i/columns)*(cellHeight+gap),width:cellWidth,height:cellHeight}));
}
function radialLinks(center,items){return items.map(item=>({id:item.id,table:curveTable(center,[center[0],item.y],[item.x,center[1]],[item.x,item.y])}));}
function measuredCallout(box,{offset=12,length=25}={}){
  const {x,y,width:w,height:h}=box;return [[x-offset,y-offset,1,1],[x+w+offset,y-offset,-1,1],[x+w+offset,y+h+offset,-1,-1],[x-offset,y+h+offset,1,-1]].map(([a,b,sx,sy])=>[[a+sx*length,b],[a,b],[a,b+sy*length]]);
}
function screenAnchor(camera,point){return {x:(point[0]-camera.x)*camera.scale+camera.cx,y:(point[1]-camera.y)*camera.scale+camera.cy};}
return {phase,smooth,mix,cubic,curveTable,pointOnCurve,strokeWindow,gatherCards,explodedLayers,branchGraph,collectionState,circleCover,galleryLayout,radialLinks,measuredCallout,screenAnchor};
})();
// endregion

// region scene-mechanisms
const part_2 = (() => {
const compileTrack = dependency_0;
// Actual 2D geometry and compositing. These blocks do not auto-direct a film.

const finite = n => typeof n === 'number' && Number.isFinite(n);
const point = p => Array.isArray(p) && p.length===2 && p.every(finite);
const positive = n => finite(n) && n>0;

/** Scripted local dent with lateral bulge, not a physical clay simulation.
 * Output units: logical pixels/world units; angle: radians; times: integer frames.
 * Contact vertex is outline[0]. During press/hold/release, tip equals that vertex.
 */
function compileLocalPress({center=[0,0], rx=100, ry=100, angle=0,
  depth=24, spread=50, bulge=.16, samples=96, contactFrame,
  approachFrames=12, pressFrames=8, holdFrames=4, releaseFrames=14,
  retreatFrames=10, clearance=90}={}) {
  if (!point(center) || ![rx,ry,spread,clearance].every(positive) || !finite(angle) ||
      !finite(depth) || depth<0 || depth>ry*.55 || !finite(bulge) || bulge<0 || bulge>.5 ||
      !Number.isInteger(samples) || samples<16 || samples>2048 ||
      !Number.isSafeInteger(contactFrame) || contactFrame<0 ||
      ![approachFrames,pressFrames,releaseFrames,retreatFrames].every(n=>Number.isSafeInteger(n)&&n>0) ||
      !Number.isSafeInteger(holdFrames) || holdFrames<0 || contactFrame<approachFrames)
    throw new TypeError('Invalid local press geometry or frame stages');
  const c=Math.cos(angle), s=Math.sin(angle);
  const world=([x,y])=>[center[0]+c*x-s*y,center[1]+s*x+c*y];
  const full=contactFrame+pressFrames, released=full+holdFrames+releaseFrames;
  const keys=[{frame:contactFrame,value:0,ease:'smooth'},
    {frame:full,value:1,ease:holdFrames?'hold':'smooth'}];
  if(holdFrames) keys.push({frame:full+holdFrames,value:1,ease:'smooth'});
  keys.push({frame:released,value:0});
  const amountAt=compileTrack(keys);
  const clearanceAt=compileTrack([
    {frame:contactFrame-approachFrames,value:clearance,ease:'smooth'},
    {frame:contactFrame,value:0,ease:'hold'},
    {frame:released,value:0,ease:'smooth'},
    {frame:released+retreatFrames,value:clearance}
  ]);
  // Cache local sampling identity; vertex 0 stays the contact point throughout.
  const base=Array.from({length:samples},(_,i)=>{
    const theta=-Math.PI/2+2*Math.PI*i/samples;
    return {x:rx*Math.cos(theta),y:ry*Math.sin(theta),upper:Math.max(0,-Math.sin(theta))**3};
  });
  return frame=>{
    if(!finite(frame))throw new TypeError('Finite frame required');
    const amount=amountAt(frame),indent=depth*amount;
    const outline=base.map(p=>world([
      p.x*(1+bulge*amount*(1-p.upper*.65)),
      p.y+indent*Math.exp(-((p.x/spread)**2))*p.upper
    ]));
    const contactPoint=outline[0];
    const tip=world([0,-ry+indent-clearanceAt(frame)]);
    const touching=frame>=contactFrame&&frame<=released;
    const phase=frame<contactFrame-approachFrames?'before':frame<contactFrame?'approach':
      frame<full?'press':frame<full+holdFrames?'hold':frame<released?'release':
      frame<released+retreatFrames?'retreat':'after';
    return {outline,tip,contactPoint,normal:[s,-c],amount,touching,phase};
  };
}

function surface(width,height) {
  if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1)
    throw new TypeError('Stencil dimensions must be positive integers');
  if(typeof OffscreenCanvas!=='undefined') return new OffscreenCanvas(width,height);
  if(typeof document==='undefined')throw new Error('Canvas environment required');
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;return canvas;
}
function paint(canvas,draw) {
  const g=canvas.getContext('2d');
  g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';
  g.clearRect(0,0,canvas.width,canvas.height);
  g.save();try{draw(g);}finally{g.restore();}
}

/** Cache an arbitrary alpha mask (glyphs, paths or a real cutout) during setup.
 * Callbacks draw in local canvas coordinates. Input alpha is preserved.
 * Caller controls object identity, pose, layer order and scene camera.
 */
function makeAlphaWindow({width,height,drawMask}={}) {
  if(typeof drawMask!=='function')throw new TypeError('drawMask callback required');
  const mask=surface(width,height),inside=surface(width,height),outside=surface(width,height);
  paint(mask,drawMask);
  return Object.freeze({width,height,
    // Redraw the complete alpha bitmap; empty/transparent regions must also clear.
    // Reuses the three surfaces for moving masks instead of allocating per frame.
    updateMask(drawMask) {
      if(typeof drawMask!=='function')throw new TypeError('drawMask callback required');
      paint(mask,drawMask);
    },
    draw(ctx,{drawInside,drawOutside}={}) {
      if(!ctx||typeof ctx.drawImage!=='function'||typeof drawInside!=='function'||
        (drawOutside!==undefined&&typeof drawOutside!=='function'))
        throw new TypeError('Target context and drawing callbacks required');
      if(drawOutside){
        paint(outside,drawOutside);
        const g=outside.getContext('2d');g.save();
        try{g.globalCompositeOperation='destination-out';g.drawImage(mask,0,0);}finally{g.restore();}
        ctx.drawImage(outside,0,0);
      }
      paint(inside,drawInside);
      const g=inside.getContext('2d');g.save();
      try{g.globalCompositeOperation='destination-in';g.drawImage(mask,0,0);}finally{g.restore();}
      ctx.drawImage(inside,0,0);
    }
  });
}
return {compileLocalPress,makeAlphaWindow};
})();
// endregion

// region scene-operators
const part_3 = (() => {
const rand = dependency_1;
// Original time-derived scene data. These helpers do not draw, simulate fur or direct a film.

const finite=(n,label)=>{if(!Number.isFinite(n))throw new Error(label+' must be finite');};
const positive=(n,label)=>{finite(n,label);if(n<=0)throw new Error(label+' must be positive');};
const integer=(n,label)=>{if(!Number.isInteger(n)||n<1)throw new Error(label+' must be a positive integer');};
const unit=(n,label)=>{finite(n,label);if(n<0||n>1)throw new Error(label+' must be in 0..1');};
const clamp=n=>Math.max(0,Math.min(1,n));
const smooth=n=>{n=clamp(n);return n*n*(3-2*n);};
const mod=(n,p)=>((n%p)+p)%p;
function cueEnvelope(t,{start,attack=.15,hold=.3,release=.2}={}){
 finite(t,'time');finite(start,'start');
 for(const [k,n] of Object.entries({attack,hold,release})){finite(n,k);if(n<0)throw new Error(k+' must be nonnegative');}
 const age=t-start,total=attack+hold+release;
 if(age<0||age>=total)return 0;
 if(age<attack)return smooth(age/attack);
 if(age<attack+hold)return 1;
 return release>0?1-smooth((age-attack-hold)/release):0;
}
function commentAt(record,t,{viewportWidth=1920,padding=0}={}){
 finite(t,'time');positive(viewportWidth,'viewportWidth');finite(padding,'padding');if(padding<0)throw new Error('padding must be nonnegative');
 const {id,text,birth,width,laneY,speed,height=20}=record;
 finite(birth,'birth');positive(width,'width');finite(laneY,'laneY');positive(speed,'speed');positive(height,'height');
 const age=t-birth,x=viewportWidth+padding-speed*age;
 return {id,text,x,y:laneY,width,height,age,visible:age>=0&&x<viewportWidth&&x+width>0};
}
function regionWeatherAt(count,t,{x=0,y=0,width,height,start=0,end=Infinity,speed=120,segment=8,seed=731}={}){
 integer(count,'count');finite(t,'time');finite(x,'x');finite(y,'y');positive(width,'width');positive(height,'height');finite(start,'start');
 if(end!==Infinity)finite(end,'end');if(end<=start)throw new Error('end must be after start');positive(speed,'speed');positive(segment,'segment');
 if(!Number.isInteger(seed)||seed<0)throw new Error('seed must be a nonnegative integer');
 if(t<start||t>=end)return [];
 // Continuous rain field: prepopulated phases, each segment clipped to the box.
 // Caller must still clip to the actual window shape (e.g. an arch).
 return Array.from({length:count},(_,id)=>{
  const px=x+rand(id*2,seed)*width;
  const py=y+mod(speed*(t-start)+rand(id*2+1,seed)*height,height);
  return {id,x1:px,y1:py,x2:px,y2:Math.min(y+height,py+segment)};
 });
}
function ensembleAt(t,{count=6,start=0,duration=1,fromRadius=6,toRadius=2,center=[0,0],phase=0}={}){
 finite(t,'time');integer(count,'count');finite(start,'start');positive(duration,'duration');positive(fromRadius,'fromRadius');positive(toRadius,'toRadius');finite(phase,'phase');
 if(!Array.isArray(center)||center.length!==2||!center.every(Number.isFinite))throw new Error('center must be a finite 2D point');
 const p=smooth((t-start)/duration),radius=fromRadius+(toRadius-fromRadius)*p;
 return Array.from({length:count},(_,id)=>{const angle=phase+id*Math.PI*2/count;return {id,x:center[0]+Math.cos(angle)*radius,y:center[1]+Math.sin(angle)*radius,angleToCenter:angle+Math.PI,radius};});
}
function shellLayers({count=6,thickness=.02,density=.7}={}){
 integer(count,'count');positive(thickness,'thickness');unit(density,'density');
 return Array.from({length:count},(_,id)=>{const u=(id+1)/count;return {id,u,offset:u*thickness,density:density*(1-u)};});
}
function presetAt(entries,t){
 finite(t,'time');if(!Array.isArray(entries))throw new Error('entries must be an array');
 let previous=-Infinity;
 for(const e of entries){finite(e.start,'start');finite(e.end,'end');if(e.end<=e.start||e.start<previous)throw new Error('preset intervals must be ordered and disjoint');previous=e.end;}
 const index=entries.findIndex(e=>t>=e.start&&t<e.end);
 return index<0?null:{...entries[index],index,localTime:t-entries[index].start};
}
return {cueEnvelope,commentAt,regionWeatherAt,ensembleAt,shellLayers,presetAt};
})();
// endregion

export const compileBoxLayout = part_0.compileBoxLayout;
export const neighborOffsets = part_0.neighborOffsets;
export const gridWave = part_0.gridWave;
export const repeaterStates = part_0.repeaterStates;
export const phase = part_1.phase;
export const smooth = part_1.smooth;
export const mix = part_1.mix;
export const cubic = part_1.cubic;
export const curveTable = part_1.curveTable;
export const pointOnCurve = part_1.pointOnCurve;
export const strokeWindow = part_1.strokeWindow;
export const gatherCards = part_1.gatherCards;
export const explodedLayers = part_1.explodedLayers;
export const branchGraph = part_1.branchGraph;
export const collectionState = part_1.collectionState;
export const circleCover = part_1.circleCover;
export const galleryLayout = part_1.galleryLayout;
export const radialLinks = part_1.radialLinks;
export const measuredCallout = part_1.measuredCallout;
export const screenAnchor = part_1.screenAnchor;
export const compileLocalPress = part_2.compileLocalPress;
export const makeAlphaWindow = part_2.makeAlphaWindow;
export const cueEnvelope = part_3.cueEnvelope;
export const commentAt = part_3.commentAt;
export const regionWeatherAt = part_3.regionWeatherAt;
export const ensembleAt = part_3.ensembleAt;
export const shellLayers = part_3.shellLayers;
export const presetAt = part_3.presetAt;

// Shared values for actual progress drawing and slot ownership.
// Frame-pure values used directly by drawing.
const integer=(v,name)=>{if(!Number.isSafeInteger(v)||v<0)throw Error(name+' must be a nonnegative frame index');};
export function progressAt(frame,{startFrame,completeFrame,from=0,to=1}) {
  integer(startFrame,'startFrame');integer(completeFrame,'completeFrame');
  if(completeFrame<=startFrame||from<0||to>1||from>to)throw Error('Invalid progress interval');
  const u=Math.max(0,Math.min(1,(frame-startFrame)/(completeFrame-startFrame)));
  const value=from+(to-from)*u;
  return {value,percent:Math.floor(value*100+1e-7),complete:frame>=completeFrame};
}
export function slotAt(frame,entries,rect) {
  const active=entries.filter(e=>e.startFrame<=frame&&frame<e.endFrame);
  if(active.length>1)throw Error('Slot has overlapping occupants: '+active.map(e=>e.id).join(', '));
  return active.length?{...active[0],rect:[...rect]}:null;
}
