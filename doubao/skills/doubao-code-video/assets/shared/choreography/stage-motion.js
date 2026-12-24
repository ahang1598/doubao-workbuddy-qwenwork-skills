// Shared implementations; each region preserves its original lexical scope.
import {compileTrack as dependency_0} from "../time/timing.js";
import {resample as dependency_1} from "../drawing/drawing.js";
import {matchContours as dependency_2} from "../drawing/drawing.js";
import {morphPoints as dependency_3} from "../drawing/drawing.js";

// region stage-motion
const part_0 = (() => {
const compileTrack = dependency_0;
const resample = dependency_1;
const matchContours = dependency_2;
const morphPoints = dependency_3;
// Fine 2D production: cached contour correspondence, hierarchical rigs and camera tracks.


const finite=v=>typeof v==='number'&&Number.isFinite(v);
const mul=(a,b)=>[a[0]*b[0]+a[2]*b[1],a[1]*b[0]+a[3]*b[1],a[0]*b[2]+a[2]*b[3],a[1]*b[2]+a[3]*b[3],a[0]*b[4]+a[2]*b[5]+a[4],a[1]*b[4]+a[3]*b[5]+a[5]];
const matrixOK=m=>Array.isArray(m)&&m.length===6&&m.every(finite);
// Canvas affine matrices; keep the full matrix (including shear/reflection).
function multiplyMatrix2D(a,b) {
  if(!matrixOK(a)||!matrixOK(b))throw new TypeError('Two finite Canvas matrices required');
  const result=mul(a,b);
  if(!result.every(finite))throw new RangeError('Matrix product overflow');
  return result;
}
function invertMatrix2D(m) {
  if(!matrixOK(m))throw new TypeError('Finite Canvas matrix required');
  const [a,b,c,d,e,f]=m, size=Math.max(Math.abs(a),Math.abs(b),Math.abs(c),Math.abs(d));
  if(size===0)throw new RangeError('Singular parent matrix');
  // Normalize first so very small, uniformly scaled matrices remain invertible.
  const an=a/size,bn=b/size,cn=c/size,dn=d/size,det=an*dn-bn*cn;
  if(Math.abs(det)<=Number.EPSILON*16)throw new RangeError('Singular or ill-conditioned parent matrix');
  const ai=dn/det/size,bi=-bn/det/size,ci=-cn/det/size,di=an/det/size;
  const result=[ai,bi,ci,di,-ai*e-ci*f,-bi*e-di*f];
  if(!result.every(finite))throw new RangeError('Matrix inverse overflow');
  return result;
}
function reparentMatrix2D({worldMatrix,parentMatrix}={}) {
  // Sample both at the SAME handoff frame. Returns new local, not world pose.
  return multiplyMatrix2D(invertMatrix2D(parentMatrix),worldMatrix);
}
const transformPoint=(m,[x,y])=>[m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5]];
function compileRig(nodes) {
  if(!Array.isArray(nodes)||!nodes.length)throw new TypeError('Rig needs nodes');
  const lookup=new Map(), sorted=[], visiting=new Set(), done=new Set();
  for(const node of nodes){if(!node||typeof node.id!=='string'||!node.id||lookup.has(node.id))throw new TypeError('Unique rig ids required');lookup.set(node.id,node);}
  function visit(node){
    if(done.has(node.id))return;
    if(visiting.has(node.id))throw new TypeError('Rig cycle');
    visiting.add(node.id);
    if(node.parent){if(!lookup.has(node.parent))throw new TypeError('Missing parent');visit(lookup.get(node.parent));}
    const tracks={};
    for(const [key,fallback] of Object.entries({x:0,y:0,angle:0,scale:1})) {
      if(node.tracks?.[key]){
        if(node.tracks[key].some(k=>!finite(k.value)||(key==='scale'&&k.value<=0)))throw new TypeError('Rig scalar values; scale > 0');
        tracks[key]=compileTrack(node.tracks[key]);
      } else {const value=node[key]??fallback;if(!finite(value)||(key==='scale'&&value<=0))throw new TypeError('Invalid rig value');tracks[key]=()=>value;}
    }
    const pivot=node.pivot??[0,0],attach=node.attach;
    if(!Array.isArray(pivot)||pivot.length!==2||!pivot.every(finite))throw new TypeError('Finite local pivot');
    if(attach&&(!node.parent||!Array.isArray(attach)||attach.length!==2||!attach.every(finite)))throw new TypeError('attach needs a parent and its local xy anchor');
    sorted.push({id:node.id,parent:node.parent,tracks,pivot,attach});visiting.delete(node.id);done.add(node.id);
  }
  for(const n of nodes)visit(n);
  return frame=>{
    if(!finite(frame))throw new TypeError('Finite frame required');
    const out=new Map();
    for(const n of sorted){
      const x=n.tracks.x(frame),y=n.tracks.y(frame),angle=n.tracks.angle(frame),scale=n.tracks.scale(frame);
      if(scale<=0)throw new RangeError('Rig scale overshot below zero');
      const c=Math.cos(angle)*scale,s=Math.sin(angle)*scale;
      // pivot maps to parent attach + x/y. Connected parts use x=y=0.
      const ax=(n.attach?.[0]??0)+x,ay=(n.attach?.[1]??0)+y;
      const local=[c,s,-s,c,ax-c*n.pivot[0]+s*n.pivot[1],ay-s*n.pivot[0]-c*n.pivot[1]];
      out.set(n.id,{id:n.id,matrix:n.parent?mul(out.get(n.parent).matrix,local):local});
    }
    return out;
  };
}
function pinRig(state,{nodeId,localPoint=[0,0],worldPoint}={}) {
  if(!state.has(nodeId)||!worldPoint||![...localPoint,...worldPoint].every(finite))throw new TypeError('Valid pin node and points required');
  const actual=transformPoint(state.get(nodeId).matrix,localPoint), dx=worldPoint[0]-actual[0],dy=worldPoint[1]-actual[1];
  return new Map([...state].map(([id,node])=>{const matrix=node.matrix.slice();matrix[4]+=dx;matrix[5]+=dy;return[id,{...node,matrix}];}));
}
function contactResponse(frame,{eventFrame,duration=20,amplitude=1,cycles=1.5,damping=5}={}) {
  if(![frame,eventFrame,duration,amplitude,cycles,damping].every(finite)||duration<=0||cycles<=0||damping<0)throw new TypeError('Invalid contact response');
  const u=(frame-eventFrame)/duration;
  if(u<=0||u>=1)return 0;
  const fade=1-u*u*(3-2*u);
  return amplitude*Math.sin(u*Math.PI*2*cycles)*Math.exp(-damping*u)*fade;
}
function compileContourMorph(a,b,{count=128,startFrame,endFrame,ease='smooth'}={}) {
  for(const points of [a,b])if(!Array.isArray(points)||points.length<3||points.some(p=>!Array.isArray(p)||p.length!==2||!p.every(finite)))throw new TypeError('Single closed xy contours required');
  if(!Number.isInteger(count)||count<8||count>512||!Number.isSafeInteger(startFrame)||!Number.isSafeInteger(endFrame)||startFrame>=endFrame)throw new TypeError('Invalid morph range/count');
  const from=resample(a,count,true),to=matchContours(from,resample(b,count,true));
  const progress=compileTrack([{frame:startFrame,value:0,ease},{frame:endFrame,value:1}]);
  return frame=>morphPoints(from,to,progress(frame));
}
function compileCamera({x,y,zoom}) {
  const tx=compileTrack(x),ty=compileTrack(y),tz=compileTrack(zoom);
  if([...x,...y,...zoom].some(k=>!finite(k.value))||zoom.some(k=>k.value<=0))throw new TypeError('Scalar camera tracks with positive zoom');
  return frame=>{const z=tz(frame);if(z<=0)throw new RangeError('Camera zoom overshoot');return {x:tx(frame),y:ty(frame),zoom:z};};
}
function applyCamera(ctx,camera,width,height) {
  if(![camera.x,camera.y,camera.zoom,width,height].every(finite)||camera.zoom<=0||width<=0||height<=0)throw new TypeError('Invalid camera');
  ctx.translate(width/2,height/2);ctx.scale(camera.zoom,camera.zoom);ctx.translate(-camera.x,-camera.y);
}
return {multiplyMatrix2D,invertMatrix2D,reparentMatrix2D,transformPoint,compileRig,pinRig,contactResponse,compileContourMorph,compileCamera,applyCamera};
})();
// endregion

// region figure-pose
const part_1 = (() => {

// Planar pose geometry, not an art style, walking cycle, or automatic anatomy judge.
// Lengths use one local unit. Limb angles are absolute radians from +x; the
// second angle is relative to the first. Torso lean is clockwise from upright.
const finite = n => typeof n === 'number' && Number.isFinite(n);
const point = p => Array.isArray(p) && p.length === 2 && p.every(finite);
const add = (p, a, n) => [p[0] + Math.cos(a) * n, p[1] + Math.sin(a) * n];
const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));

function compileFigurePose(dimensions) {
  const keys = ['torso', 'neck', 'shoulderWidth', 'hipWidth', 'headRadius',
    'upperArm', 'forearm', 'thigh', 'shin'];
  const d = Object.fromEntries(keys.map(k => [k, dimensions?.[k]]));
  if (keys.some(k => !finite(d[k]) || d[k] <= 0))
    throw new TypeError('Explicit positive figure dimensions required');
  return ({pelvis, lean, limbs} = {}) => {
    if (!point(pelvis) || !finite(lean)) throw new TypeError('Finite pelvis and lean required');
    const local = (x, y) => [pelvis[0] + x * Math.cos(lean) - y * Math.sin(lean),
      pelvis[1] + x * Math.sin(lean) + y * Math.cos(lean)];
    const joints = {pelvis: pelvis.slice(), chest: local(0, -d.torso),
      neck: local(0, -d.torso - d.neck),
      leftShoulder: local(-d.shoulderWidth / 2, -d.torso),
      rightShoulder: local(d.shoulderWidth / 2, -d.torso),
      leftHip: local(-d.hipWidth / 2, 0), rightHip: local(d.hipWidth / 2, 0)};
    const chains = {}, segments = [];
    for (const side of ['left', 'right']) for (const kind of ['Arm', 'Leg']) {
      const id = side + kind, pose = limbs?.[id];
      const arm = kind === 'Arm', root = joints[side + (arm ? 'Shoulder' : 'Hip')];
      const a = arm ? d.upperArm : d.thigh, b = arm ? d.forearm : d.shin;
      let middle, end, reachable = true;
      if (pose?.target !== undefined) {
        if (!point(pose.target) || ![1, -1].includes(pose.bend))
          throw new TypeError(`${id}: IK needs finite target and bend +/-1`);
        const dx = pose.target[0] - root[0], dy = pose.target[1] - root[1];
        const distance = Math.hypot(dx, dy), length = clamp(distance, Math.abs(a - b), a + b);
        const angle = distance ? Math.atan2(dy, dx) : 0;
        const turn = length ? Math.acos(clamp((a * a + length * length - b * b) / (2 * a * length), -1, 1)) : Math.PI / 2;
        middle = add(root, angle + pose.bend * turn, a);
        end = add(root, angle, length);
        reachable = distance >= Math.abs(a - b) - 1e-8 && distance <= a + b + 1e-8;
      } else {
        if (!finite(pose?.angle) || !finite(pose?.joint))
          throw new TypeError(`${id}: explicit angle/joint or IK target required`);
        middle = add(root, pose.angle, a); end = add(middle, pose.angle + pose.joint, b);
      }
      joints[side + (arm ? 'Elbow' : 'Knee')] = middle;
      joints[side + (arm ? 'Hand' : 'Ankle')] = end;
      chains[id] = {root, middle, end, reachable};
      segments.push({id: id + '-upper', a: root, b: middle, length: a},
        {id: id + '-lower', a: middle, b: end, length: b});
    }
    return {joints, chains, segments,
      head: {center: local(0, -d.torso - d.neck - d.headRadius), radius: d.headRadius}};
  };
}
return {compileFigurePose};
})();
// endregion

// region relational-motion
const part_2 = (() => {

// Original deterministic geometry helpers. Shapes remain project art direction.
const clamp=u=>Math.max(0,Math.min(1,u));
const mix=(a,b,u)=>a+(b-a)*u;
const phase=(frame,start,end)=>{if(!(end>start))throw new Error('Invalid phase');const u=clamp((frame-start)/(end-start));return u*u*(3-2*u);};

// Two strands: depth changes sign at each projected crossing. Units: world.
// Moving along the SAME points drives line reveal, travelling objects and SFX cues.
function braidPoints({length=8,radius=.8,turns=2,phase=0,strand=0,amount=1,samples=193}={}) {
  if (![length,radius,turns,phase,amount].every(Number.isFinite)||length<=0||radius<0||!Number.isInteger(samples)||samples<3||![0,1].includes(strand)||amount<0||amount>1)throw new Error('Invalid braid');
  return Array.from({length:samples},(_,i)=>{const u=i/(samples-1),a=u*turns*Math.PI*2+phase+strand*Math.PI;
    return [mix((strand?1:-1)*radius,Math.cos(a)*radius,amount),(u-.5)*length,Math.sin(a)*radius*amount];});
}

// Horizontal/vertical paper threads with a reproducible over-under height.
// This is a designed weave surface, not a cloth simulation.
function weavePoints({axis=0,index=0,count=9,spacing=.45,lift=.09,amount=1,samples=193}={}) {
  if(![0,1].includes(axis)||!Number.isInteger(count)||count<2||!Number.isInteger(index)||index<0||index>=count||!Number.isInteger(samples)||samples<3||!Number.isFinite(spacing)||spacing<=0||!Number.isFinite(lift)||lift<0||!Number.isFinite(amount)||amount<0||amount>1)throw new Error('Invalid weave');
  const half=(count-1)*spacing/2,fixed=index*spacing-half;
  return Array.from({length:samples},(_,i)=>{const v=i/(samples-1)*2*half;
    const z=Math.cos(Math.PI*(v/spacing+index))*(axis?-1:1)*lift*amount;
    return axis?[fixed,v-half,z]:[v-half,fixed,z];});
}

// Stable screen-space registration. Canvas or UV adapters use the same rectangles.
// crop: [sx,sy,sw,sh] in SOURCE pixels; destination: [x,y,w,h] in logical units.
function sliceLayout({sourceWidth,sourceHeight,destination,rows=8,progress=0,spread=160}={}) {
  if (![sourceWidth,sourceHeight].every(v=>Number.isFinite(v)&&v>0)||!Array.isArray(destination)||destination.length!==4||!destination.every(Number.isFinite)||destination[2]<=0||destination[3]<=0||!Number.isInteger(rows)||rows<1||!Number.isFinite(progress)||!Number.isFinite(spread))throw new Error('Invalid slice layout');
  const [x,y,w,h]=destination,p=clamp(progress);
  return Array.from({length:rows},(_,i)=>({id:'slice-'+i,
    crop:[0,i*sourceHeight/rows,sourceWidth,sourceHeight/rows],
    rect:[x+(i%2?-1:1)*spread*(1-p),y+i*h/rows,w,h/rows],opacity:p}));
}
function drawSlices(ctx,source,options){
  const pieces=sliceLayout(options);ctx.save();
  const alpha=ctx.globalAlpha;
  try{for(const p of pieces){ctx.globalAlpha=alpha*p.opacity;ctx.drawImage(source,...p.crop,...p.rect);}}
  finally{ctx.restore();}return pieces;
}

// Continuous field -> ordered target. Match stable IDs once; interpolate every frame.
function compileFormation(from,to){
  if(!Array.isArray(from)||!Array.isArray(to)||!from.length||from.length!==to.length)throw new Error('Matching point arrays required');
  const target=new Map(to.map(v=>[v.id,v]));
  const ids=new Set();const pairs=from.map(a=>{const b=target.get(a.id);
    if(!a.id||ids.has(a.id)||!b||![a.x,a.y,a.z??0,b.x,b.y,b.z??0].every(Number.isFinite))throw new Error('Unique stable IDs with finite coordinates required');
    ids.add(a.id);return [a,b];});
  if(target.size!==to.length)throw new Error('Duplicate target IDs');
  return u=>pairs.map(([a,b])=>({id:a.id,x:mix(a.x,b.x,clamp(u)),y:mix(a.y,b.y,clamp(u)),z:mix(a.z??0,b.z??0,clamp(u))}));
}
return {phase,braidPoints,weavePoints,sliceLayout,drawSlices,compileFormation};
})();
// endregion

// region soft-contact
const part_3 = (() => {

// A reversible, centered LOCAL sphere indentation with a co-source tool tip.
// Designed deformation, not plastic clay / cloth / volume-conserving simulation.
function compileSpherePress({geometry,radius=1,influence=.55,bulge=.12}={}) {
 if(!geometry?.attributes?.position||![radius,influence,bulge].every(Number.isFinite)||radius<=0||influence<=0||influence>=radius||bulge<0)throw new Error('Sphere position geometry and valid local dimensions required');
 const position=geometry.attributes.position,rest=Float32Array.from(position.array);
 for(let i=0;i<position.count;i++)if(Math.abs(Math.hypot(rest[i*3],rest[i*3+1],rest[i*3+2])-radius)>radius*1e-4)throw new Error('Only an origin-centered sphere of the supplied radius is supported');
 const depthOK=d=>{if(!Number.isFinite(d)||d<0||d>radius*.45)throw new RangeError('Press depth must be 0..0.45 radius');};
 const displaced=(x,y,z,depth)=>{
   const r=Math.hypot(x,y),front=Math.max(0,Math.min(1,(z/radius-.25)/.35));
   const w=r<influence?(1-(r/influence)**2)**2:0;
   const radial=1+bulge*depth/radius*Math.exp(-(((z/radius-.35)/.4)**2));
   return [x*radial,y*radial,z-depth*w*front];
 };
 return {
   // All units local world units. Callers use mesh.localToWorld for tool/camera.
   tipAt(depth){depthOK(depth);return [0,0,radius-depth];},
   surfaceAt(x,y,depth){depthOK(depth);if(![x,y].every(Number.isFinite)||x*x+y*y>radius*radius)throw new RangeError('Point outside front sphere');return displaced(x,y,Math.sqrt(radius*radius-x*x-y*y),depth);},
   update(depth){depthOK(depth);for(let i=0;i<position.count;i++){
     const p=displaced(rest[i*3],rest[i*3+1],rest[i*3+2],depth);position.setXYZ(i,...p);
   }position.needsUpdate=true;geometry.computeVertexNormals();geometry.computeBoundingBox();geometry.computeBoundingSphere();return {depth,tip:this.tipAt(depth)};},
   rest
 };
}
return {compileSpherePress};
})();
// endregion

export const multiplyMatrix2D = part_0.multiplyMatrix2D;
export const invertMatrix2D = part_0.invertMatrix2D;
export const reparentMatrix2D = part_0.reparentMatrix2D;
export const transformPoint = part_0.transformPoint;
export const compileRig = part_0.compileRig;
export const pinRig = part_0.pinRig;
export const contactResponse = part_0.contactResponse;
export const compileContourMorph = part_0.compileContourMorph;
export const compileCamera = part_0.compileCamera;
export const applyCamera = part_0.applyCamera;
export const compileFigurePose = part_1.compileFigurePose;
export const phase = part_2.phase;
export const braidPoints = part_2.braidPoints;
export const weavePoints = part_2.weavePoints;
export const sliceLayout = part_2.sliceLayout;
export const drawSlices = part_2.drawSlices;
export const compileFormation = part_2.compileFormation;
export const compileSpherePress = part_3.compileSpherePress;
