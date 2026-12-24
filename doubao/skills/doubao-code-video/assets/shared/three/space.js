// Shared implementations; each region preserves its original lexical scope.
import {clamp as dependency_0} from "../time/timing.js";
import {lerp as dependency_1} from "../time/timing.js";
import {rand as dependency_2} from "../time/timing.js";

// region constructive-space
const part_0 = (() => {

// Original open-curve parallel transport and ribbon construction.
// Caller supplies its own THREE. Coordinates/width: world units; twist: radians.
// Not a cloth simulator or closed-loop frame solver. Caller disposes geometry.
function curve(THREE, points) {
 if (!Array.isArray(points)||points.length<2||points.length>8192) throw new Error('points must have 2..8192 entries');
 const p=points.map(v=>{
  if(!Array.isArray(v)||v.length!==3||!v.every(Number.isFinite))throw new Error('each point must be a finite xyz array');
  return new THREE.Vector3(...v);
 });
 const segments=[],distance=[0];
 for(let i=1;i<p.length;i++){
  const d=p[i].clone().sub(p[i-1]),length=d.length();
  if(length<1e-8)throw new Error('adjacent duplicate points');
  segments.push(d.multiplyScalar(1/length));distance.push(distance[i-1]+length);
 }
 for(let i=1;i<segments.length;i++)if(segments[i-1].dot(segments[i])<-.9999)throw new Error('curve has a reversing cusp');
 const tangent=p.map((_,i)=>i===0?segments[0].clone():i===p.length-1?segments.at(-1).clone():segments[i-1].clone().add(segments[i]).normalize());
 return {p,tangent,distance};
}

function transportFrames(THREE, points, {initialNormal=[0,1,0]}={}) {
 const {p,tangent,distance}=curve(THREE,points);
 if(!Array.isArray(initialNormal)||initialNormal.length!==3||!initialNormal.every(Number.isFinite))throw new Error('initialNormal must be a finite xyz array');
 const n=new THREE.Vector3(...initialNormal);
 n.addScaledVector(tangent[0],-n.dot(tangent[0]));
 if(n.lengthSq()<1e-12){
  const t=tangent[0],axis=Math.abs(t.x)<=Math.abs(t.y)&&Math.abs(t.x)<=Math.abs(t.z)?[1,0,0]:Math.abs(t.y)<=Math.abs(t.z)?[0,1,0]:[0,0,1];
  n.set(...axis).addScaledVector(t,-new THREE.Vector3(...axis).dot(t));
 }
 n.normalize();const normal=[n.clone()],binormal=[tangent[0].clone().cross(n).normalize()];
 const rotation=new THREE.Quaternion();
 for(let i=1;i<p.length;i++){
  rotation.setFromUnitVectors(tangent[i-1],tangent[i]);
  const next=normal[i-1].clone().applyQuaternion(rotation);
  next.addScaledVector(tangent[i],-next.dot(tangent[i])).normalize();
  normal.push(next);binormal.push(tangent[i].clone().cross(next).normalize());
 }
 return {points:p,tangent,normal,binormal,distance,u:distance.map(d=>d/distance.at(-1))};
}

function ribbonGeometry(THREE, points, {width=.4,twist=0,initialNormal=[0,1,0],geometry=null}={}) {
 const frames=transportFrames(THREE,points,{initialNormal}),count=points.length;
 if(!Number.isFinite(twist))throw new Error('twist must be finite');
 const widths=Array.isArray(width)?width:Array(count).fill(width);
 if(widths.length!==count||!widths.every(v=>Number.isFinite(v)&&v>0))throw new Error('width must be positive, scalar or per-point array');
 if(geometry && (!geometry.isBufferGeometry||geometry.userData.ribbonCount!==count))throw new Error('reused geometry must have the same ribbon topology');
 const g=geometry||new THREE.BufferGeometry();
 if(!geometry){
  g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(count*6),3).setUsage(THREE.DynamicDrawUsage));
  g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(count*4),2).setUsage(THREE.DynamicDrawUsage));
  const indices=[];for(let i=0;i<count-1;i++){const a=i*2;indices.push(a,a+2,a+1,a+1,a+2,a+3);}
  g.setIndex(indices);g.userData.ribbonCount=count;
 }
 const pos=g.getAttribute('position'),uv=g.getAttribute('uv');
 for(let i=0;i<count;i++){
  const angle=twist*frames.u[i],side=frames.normal[i].clone().multiplyScalar(Math.cos(angle)).addScaledVector(frames.binormal[i],Math.sin(angle));
  for(let j=0;j<2;j++){
   const v=frames.points[i].clone().addScaledVector(side,(j?1:-1)*widths[i]/2);
   pos.setXYZ(i*2+j,v.x,v.y,v.z);uv.setXY(i*2+j,frames.u[i],j);
  }
 }
 pos.needsUpdate=true;uv.needsUpdate=true;
 g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();
 return g;
}
return {transportFrames,ribbonGeometry};
})();
// endregion

// region procedural-materials
const part_1 = (() => {

// Original, direct-render ShaderMaterial helpers. Caller owns the THREE version.
// Units: geometry world units, time seconds, uv repeat unitless. No PBR claims.
const output = enabled => enabled ? '#include <tonemapping_fragment>\n#include <colorspace_fragment>' : '';
function positive(n, name) { if (!Number.isFinite(n) || n <= 0) throw new Error(name+' must be positive'); }
function finite(n, name) { if (!Number.isFinite(n)) throw new Error(name+' must be finite'); }
function pair(a, name) { if (!Array.isArray(a) || a.length !== 2 || !a.every(x=>Number.isFinite(x)&&x>0)) throw new Error(name+' must have two positive numbers'); }

function makeTypeRibbon(THREE, texture, opts={}) {
 const {width=6.8,height=1.35,segments=192,amplitude=.3,frequency=1.8,speed=.7,
  twist=.45,repeat=[1,1],scroll=.12,outputTransform=true}=opts;
 if (!texture?.isTexture) throw new Error('texture must be a THREE.Texture');
 positive(width,'width');positive(height,'height');pair(repeat,'repeat');
 if (!Number.isInteger(segments)||segments<2||segments>4096) throw new Error('segments must be an integer in [2,4096]');
 for (const [key,value] of Object.entries({amplitude,frequency,speed,twist,scroll})) finite(value,key);
 const geometry=new THREE.PlaneGeometry(width,height,segments,8);
 const material=new THREE.ShaderMaterial({side:THREE.DoubleSide,transparent:true,
  uniforms:{uMap:{value:texture},uTime:{value:0},uAmplitude:{value:amplitude},
   uFrequency:{value:frequency},uSpeed:{value:speed},uTwist:{value:twist},
   uRepeat:{value:new THREE.Vector2(...repeat)},uScroll:{value:scroll}},
  vertexShader:`uniform float uTime,uAmplitude,uFrequency,uSpeed,uTwist;
   varying vec2 vUv; varying float vShade;
   void main(){vUv=uv;vec3 p=position;
    float angle=uTwist*sin(p.x*.65-uTime*.5);
    float c=cos(angle),s=sin(angle);
    p=vec3(p.x,p.y*c-p.z*s,p.y*s+p.z*c);
    float wave=sin(p.x*uFrequency-uTime*uSpeed);
    p.z+=uAmplitude*wave;vShade=.82+.18*cos(angle+wave*.3);
    gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.0);}`,
  fragmentShader:`uniform sampler2D uMap;uniform float uTime,uScroll;uniform vec2 uRepeat;
   varying vec2 vUv;varying float vShade;
   void main(){vec2 p=fract(vUv*uRepeat+vec2(uTime*uScroll,0.0));
    vec4 col=texture2D(uMap,p);gl_FragColor=vec4(col.rgb*vShade,col.a);
    ${output(outputTransform)}
   }`
 });
 const mesh=new THREE.Mesh(geometry,material);
 // Vertex deformation cannot use the static plane's bounding sphere for culling.
 mesh.frustumCulled=false;
 return mesh;
}

function makeContourField(THREE, opts={}) {
 const {seed=71,scale=2.4,warp=.65,speed=.09,density=12,lineWidth=.08,
  ink='#172433',accent='#d9573b',base='#eee8da',outputTransform=true}=opts;
 positive(scale,'scale');positive(density,'density');positive(lineWidth,'lineWidth');
 if(lineWidth>=1)throw new Error('lineWidth must be smaller than 1');
 for(const [key,value] of Object.entries({seed,warp,speed})) finite(value,key);
 return new THREE.ShaderMaterial({
  uniforms:{uTime:{value:0},uSeed:{value:seed},uScale:{value:scale},uWarp:{value:warp},
   uSpeed:{value:speed},uDensity:{value:density},uLineWidth:{value:lineWidth},
   uInk:{value:new THREE.Color(ink)},uAccent:{value:new THREE.Color(accent)},uBase:{value:new THREE.Color(base)}},
  vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
  fragmentShader:`varying vec2 vUv;
   uniform float uTime,uSeed,uScale,uWarp,uSpeed,uDensity,uLineWidth;
   uniform vec3 uInk,uAccent,uBase;
   float hash(vec2 p){p=fract(p*vec2(.1031,.11369));p+=dot(p,p.yx+19.19+uSeed*.01);return fract(p.x*p.y);}
   float valueNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.0-15.0)+10.0);
    return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);}
   float field(vec2 p){float a=.5,n=0.;for(int i=0;i<4;i++){n+=a*valueNoise(p);p=mat2(.8,-.6,.6,.8)*p*2.03+vec2(3.1,7.4);a*=.5;}return n/.9375;}
   void main(){vec2 p=vUv*uScale+vec2(uTime*uSpeed,-uTime*uSpeed*.4);
    vec2 q=vec2(field(p+vec2(1.7,3.2)),field(p+vec2(7.4,1.1)))-.5;
    float n=field(p+uWarp*q);
    float contour=abs(sin(n*uDensity*6.2831853));
    float line=1.-smoothstep(uLineWidth,uLineWidth+max(fwidth(contour),.002),contour);
    vec3 pigment=mix(uInk,uAccent,smoothstep(.42,.72,n));
    vec3 paper=mix(uBase,uAccent,.07*n);
    gl_FragColor=vec4(mix(paper,pigment,line),1.);
    ${output(outputTransform)}
   }`
 });
}
return {makeTypeRibbon,makeContourField};
})();
// endregion

// region relational-space
const part_2 = (() => {
const ribbonGeometry = part_0.ribbonGeometry;
// Own composition adapter built on THREE BufferGeometry/Mesh, no internal ticker.

function createRibbonSet(THREE,{paths,width=.16,materials,group=new THREE.Group()}={}) {
  if(!Array.isArray(paths)||!paths.length||!Array.isArray(materials)||!materials.length)throw new Error('paths/materials required');
  const meshes=paths.map((points,i)=>{
    const mesh=new THREE.Mesh(ribbonGeometry(THREE,points,{width,initialNormal:[1,0,0]}),materials[i%materials.length]);
    mesh.userData.objectId='thread-'+i;group.add(mesh);return mesh;
  });
  return {group,meshes,
    update(nextPaths,{reveal=1,twist=0}={}){
      if(!Array.isArray(nextPaths)||nextPaths.length!==meshes.length||!Number.isFinite(reveal)||!Number.isFinite(twist))throw new Error('Fixed paths and finite reveal/twist required');
      nextPaths.forEach((points,i)=>{
        ribbonGeometry(THREE,points,{width,twist,initialNormal:[1,0,0],geometry:meshes[i].geometry});
        const segments=points.length-1;
        meshes[i].geometry.setDrawRange(0,Math.floor(segments*Math.max(0,Math.min(1,reveal)))*6);
      });
    },
    dispose(){for(const m of meshes){group.remove(m);m.geometry.dispose();}}
  };
}
return {createRibbonSet};
})();
// endregion

// region repro-space
const part_3 = (() => {
const clamp = dependency_0;
const lerp = dependency_1;
const rand = dependency_2;
// Three passed by caller, so the project controls its single locked version.

function voxelMesh(THREE,blocks,{size=1}={}){const geo=new THREE.BoxGeometry(size,size,size),mat=new THREE.MeshLambertMaterial(),mesh=new THREE.InstancedMesh(geo,mat,blocks.length),obj=new THREE.Object3D(),color=new THREE.Color();blocks.forEach((b,i)=>{obj.position.set(b.x,b.y,b.z);obj.scale.setScalar(b.scale??1);obj.updateMatrix();mesh.setMatrixAt(i,obj.matrix);mesh.setColorAt(i,color.set(b.color));});mesh.instanceMatrix.needsUpdate=true;if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true;mesh.computeBoundingBox();mesh.computeBoundingSphere();return mesh;}
function cameraOnRail(camera,curve,u,{up=[0,1,0]}={}){u=clamp(u);camera.position.copy(curve.getPointAt(u));const tangent=curve.getTangentAt(u);if(tangent.lengthSq()<1e-10)throw Error('Camera rail has zero tangent');camera.up.set(...up);camera.lookAt(camera.position.clone().add(tangent));}
function surfaceSamples(count,{seed=731}={}){if(!Number.isInteger(count)||count<1)throw Error('Positive count');return Array.from({length:count},(_,i)=>{const u=rand(i*5,seed),v=rand(i*5+1,seed);return {id:i,start:[(rand(i*5+2,seed)-.5)*12,(rand(i*5+3,seed)-.5)*10,(rand(i*5+4,seed)-.5)*12],target:[(u-.5)*6,Math.sin(u*6)*.8+Math.cos(v*6)*.8,(v-.5)*6]};});}
function gatherPositions(samples,p,target=new Float32Array(samples.length*3)){if(target.length!==samples.length*3)throw Error('Buffer size mismatch');p=clamp(p);samples.forEach((s,i)=>s.start.forEach((v,k)=>target[i*3+k]=lerp(v,s.target[k],p)));return target;}
function branchPaths(THREE,{depth=4,branching=2,seed=731,length=1,radius=.05,maxSegments=256}={}){if(!Number.isInteger(depth)||depth<1||!Number.isInteger(branching)||branching<1||length<=0||radius<=0||!Number.isInteger(maxSegments)||maxSegments<1)throw Error('Invalid branch controls');const out=[];let id=0;function grow(start,dir,level,parent){if(level===0||out.length>=maxSegments)return;const key=id++,len=length*(.6+rand(key*7,seed)*.5),end=start.clone().addScaledVector(dir,len);const middle=start.clone().lerp(end,.5).add(new THREE.Vector3((rand(key*7+1,seed)-.5)*len*.2,0,(rand(key*7+2,seed)-.5)*len*.2));const path=new THREE.CatmullRomCurve3([start.clone(),middle,end]);const index=out.length;out.push({id:key,parent,curve:path,radius:radius*level/depth,length:path.getLength()});for(let j=0;j<branching;j++){const axis=new THREE.Vector3(rand(key*7+j+3,seed)-.5,rand(key*7+j+40,seed)-.5,rand(key*7+j+80,seed)-.5);if(axis.lengthSq()<1e-6)axis.set(1,0,0);const next=dir.clone().applyAxisAngle(axis.normalize(),.4+rand(key*13+j,seed)*.6).normalize();grow(end,next,level-1,index);}}grow(new THREE.Vector3(0,-2,0),new THREE.Vector3(0,1,0),depth,-1);return out;}
function signalSchedule(paths,{start=0,speed=3}={}){if(speed<=0)throw Error('Positive speed');const rows=[];for(const p of paths){const parent=p.parent<0?null:rows[p.parent];rows.push({start:parent?parent.end:start,end:(parent?parent.end:start)+p.length/speed});}return rows;}
return {voxelMesh,cameraOnRail,surfaceSamples,gatherPositions,branchPaths,signalSchedule};
})();
// endregion

// region spatial-cinematography
const part_4 = (() => {

// Project supplies its locked THREE module. All samples use absolute seconds.
const clamp = v => Math.max(0, Math.min(1, v));
const smoother = v => {const p=clamp(v);return p*p*p*(p*(p*6-15)+10);};
const phase = (t,start,end) => {if(!(end>start))throw Error('Positive phase span required');return smoother((t-start)/(end-start));};

/** Per-segment position/target splines, not a live OrbitControls recording.
 * times are seconds, positions/targets world units, fov/roll degrees, zoom a ratio.
 * Caller may replace paths, use linear speed or provide a custom easing function.
 */
function createCameraTrack(THREE,camera,segments){
  if(!camera.isPerspectiveCamera&&!camera.isOrthographicCamera)throw Error('Perspective or orthographic camera required');
  if(!Array.isArray(segments)||!segments.length)throw Error('Camera segments required');
  const defaultUp=camera.up.toArray();
  const tracks=segments.map((s,i)=>{
    if(!Number.isFinite(s.start)||!Number.isFinite(s.end)||s.end<=s.start||(i&&s.start!==segments[i-1].end))throw Error('Contiguous positive camera intervals required');
    if(typeof s.ease!=='function'&&!['linear','smoother'].includes(s.ease))throw Error('Choose camera ease: linear, smoother (stop at ends), or a function');
    const curve=(points)=>{
      if(!Array.isArray(points)||!points.length||points.some(p=>!Array.isArray(p)||p.length!==3||p.some(n=>!Number.isFinite(n))))throw Error('One or more finite xyz controls required');
      if(points.length===1){const point=new THREE.Vector3(...points[0]);return {getPointAt:(_,out)=>out.copy(point)};}
      const c=new THREE.CatmullRomCurve3(points.map(p=>new THREE.Vector3(...p)),false,'centripetal');c.arcLengthDivisions=512;c.updateArcLengths();return c;
    };
    if(camera.isOrthographicCamera&&s.fov!==undefined)throw Error('Orthographic framing uses frustum/zoom, not fov');
    const fov=camera.isPerspectiveCamera?(s.fov??[camera.fov,camera.fov]):null,roll=s.roll??[0,0],zoom=s.zoom??[camera.zoom,camera.zoom],up=s.up??defaultUp;
    if((fov&&(!Array.isArray(fov)||fov.length!==2||fov.some(v=>!Number.isFinite(v)||v<=0||v>=180)))||!Array.isArray(roll)||roll.length!==2||roll.some(v=>!Number.isFinite(v))||!Array.isArray(zoom)||zoom.length!==2||zoom.some(v=>!Number.isFinite(v)||v<=0))throw Error('Finite paired fov/roll and positive zoom required');
    if(!Array.isArray(up)||up.length!==3||up.some(v=>!Number.isFinite(v))||Math.hypot(...up)===0)throw Error('Finite nonzero up direction required');
    return {...s,fov,roll,zoom,up,position:curve(s.positions),target:curve(s.targets)};
  });
  const target=new THREE.Vector3(),axis=new THREE.Vector3(0,0,1),q=new THREE.Quaternion();
  return {sample(t){
    if(!Number.isFinite(t))throw Error('Finite camera time required');
    const s=tracks.find(s=>t<s.end)||tracks.at(-1),u=clamp((t-s.start)/(s.end-s.start));
    const eased=typeof s.ease==='function'?s.ease(u):s.ease==='linear'?u:smoother(u);
    if(!Number.isFinite(eased))throw Error('Camera easing must return a finite progress');
    const p=clamp(eased);
    s.position.getPointAt(p,camera.position);s.target.getPointAt(p,target);
    if(camera.position.distanceToSquared(target)<1e-10)throw Error('Camera and target coincide');
    camera.up.set(...s.up);
    const direction=target.clone().sub(camera.position).normalize();
    if(Math.abs(direction.dot(camera.up.clone().normalize()))>.9998)throw Error('Camera up singularity; choose a stable up/orientation path');
    camera.lookAt(target);q.setFromAxisAngle(axis,THREE.MathUtils.degToRad(s.roll[0]+(s.roll[1]-s.roll[0])*p));camera.quaternion.multiply(q);
    if(s.fov)camera.fov=s.fov[0]+(s.fov[1]-s.fov[0])*p;
    camera.zoom=s.zoom[0]+(s.zoom[1]-s.zoom[0])*p;camera.updateProjectionMatrix();camera.updateMatrixWorld(true);
    return {target:target.toArray(),segment:s.id||'',progress:p};
  }};
}

/** Reflection stage, separate from visible background and shadow lights.
 * panels have world-space position/size, color and radiance. MeshBasic panels
 * are visible in the PMREM, but are not direct lights in the production scene.
 */
function createReflectionStage(THREE,renderer,{wall=0xc9c5bd,intensity=.65,panels=[]}={}){
  const environment=new THREE.Scene();environment.background=new THREE.Color(wall).multiplyScalar(intensity);
  const owned=[];
  for(const panel of panels){
    const geometry=new THREE.PlaneGeometry(...panel.size),material=new THREE.MeshBasicMaterial({color:new THREE.Color(panel.color??0xffffff).multiplyScalar(panel.radiance??4),side:THREE.DoubleSide,toneMapped:false});
    const mesh=new THREE.Mesh(geometry,material);mesh.position.set(...panel.position);mesh.lookAt(...(panel.target||[0,0,0]));environment.add(mesh);owned.push(geometry,material);
  }
  const pmrem=new THREE.PMREMGenerator(renderer),target=pmrem.fromScene(environment,.035,.1,60);pmrem.dispose();owned.forEach(o=>o.dispose());
  return {texture:target.texture,dispose(){target.dispose();}};
}

/** Conservative 8-corner projected box. It cannot certify occlusion or beauty. */
function projectedBounds(THREE,object,camera,{width,height}){
  if(![width,height].every(v=>Number.isFinite(v)&&v>0))throw Error('Positive viewport required');
  object.updateWorldMatrix(true,true);camera.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(object),p=new THREE.Vector3(),view=new THREE.Vector3(),xy=[];let clipped=false;
  if(box.isEmpty())return {empty:true,clipped:true};
  for(let i=0;i<8;i++){
    p.set(i&1?box.max.x:box.min.x,i&2?box.max.y:box.min.y,i&4?box.max.z:box.min.z);view.copy(p).applyMatrix4(camera.matrixWorldInverse);
    p.project(camera);if(view.z>=-camera.near||view.z<=-camera.far)clipped=true;xy.push([(p.x+1)*width/2,(1-p.y)*height/2]);
  }
  return {empty:false,clipped,x:Math.min(...xy.map(p=>p[0])),y:Math.min(...xy.map(p=>p[1])),right:Math.max(...xy.map(p=>p[0])),bottom:Math.max(...xy.map(p=>p[1]))};
}

/** Geometry-backed attachment check. Parent and child share named local anchors. */
function attachmentError(THREE,a,anchorA,b,anchorB){
  a.updateWorldMatrix(true,false);b.updateWorldMatrix(true,false);
  return a.localToWorld(new THREE.Vector3(...anchorA)).distanceTo(b.localToWorld(new THREE.Vector3(...anchorB)));
}

function disposeScene(scene){
  const geometries=new Set(),materials=new Set(),textures=new Set();
  scene.traverse(o=>{if(o.geometry)geometries.add(o.geometry);for(const m of Array.isArray(o.material)?o.material:o.material?[o.material]:[]){materials.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v);}});
  geometries.forEach(g=>g.dispose());materials.forEach(m=>m.dispose());textures.forEach(t=>t.dispose());
  // Environment targets belong to their explicit owner, not to scene textures.
}
return {smoother,phase,createCameraTrack,createReflectionStage,projectedBounds,attachmentError,disposeScene};
})();
// endregion

// region three-production
const part_5 = (() => {

// Inject the project's locked THREE module. No bundled Three dependency.
function createPolylineReveal(THREE,points,{color=0x6fa9ff}={}){
  if(!Array.isArray(points)||points.length<2||points.some(p=>p.length!==3||p.some(v=>!Number.isFinite(v))))throw Error('Finite 3D polyline required');
  const rest=new Float32Array(points.flat()),positions=new Float32Array(rest),lengths=[0];
  for(let i=1;i<points.length;i++)lengths.push(lengths.at(-1)+Math.hypot(...points[i].map((v,k)=>v-points[i-1][k])));
  if(lengths.at(-1)<=0)throw Error('Nonzero path length required');
  const geometry=new THREE.BufferGeometry();geometry.setAttribute('position',new THREE.BufferAttribute(positions,3));
  geometry.computeBoundingSphere(); // Full path bounds cover every reveal state.
  const material=new THREE.LineBasicMaterial({color}),line=new THREE.Line(geometry,material);
  function sample(progress){
    if(!Number.isFinite(progress))throw Error('Finite progress required');
    const p=Math.max(0,Math.min(1,progress)),d=p*lengths.at(-1);
    let j=1;while(j<points.length-1&&lengths[j]<d)j++;
    const span=lengths[j]-lengths[j-1],q=span?(d-lengths[j-1])/span:0;
    positions.set(rest);
    const tip=points[j].map((v,k)=>points[j-1][k]+(v-points[j-1][k])*q);
    positions.set(tip,j*3);geometry.attributes.position.needsUpdate=true;
    geometry.setDrawRange(0,p>0?j+1:0);line.visible=p>0;
    return {tip,distance:d};
  }
  sample(0);return {line,sample,dispose(){geometry.dispose();material.dispose();}};
}
function createSectionClip(THREE,root,{normal=[0,1,0],constant=0}={}){
  if(normal.length!==3||normal.some(v=>!Number.isFinite(v))||Math.hypot(...normal)===0||!Number.isFinite(constant))throw Error('Finite clipping plane required');
  const plane=new THREE.Plane(new THREE.Vector3(...normal).normalize(),constant),changed=[];
  root.traverse(object=>{
    if(!object.isMesh)return;
    const original=object.material,clones=(Array.isArray(original)?original:[original]).map(m=>{
      const clone=m.clone();clone.clippingPlanes=[plane];clone.clipShadows=true;return clone;
    });object.material=Array.isArray(original)?clones:clones[0];changed.push({object,original,clones});
  });
  return {plane,sample(distance){if(!Number.isFinite(distance))throw Error('Finite distance required');plane.constant=-distance;},
    dispose(){for(const {object,original,clones}of changed){object.material=original;clones.forEach(m=>m.dispose());}}};
}
function projectWorldAnchor(THREE,worldPoint,camera,{width,height}){
  if(![width,height].every(v=>Number.isFinite(v)&&v>0))throw Error('Positive viewport required');
  camera.updateMatrixWorld(true);
  const p=new THREE.Vector3(...worldPoint),view=p.clone().applyMatrix4(camera.matrixWorldInverse),ndc=p.project(camera);
  return {x:(ndc.x+1)*width/2,y:(1-ndc.y)*height/2,depth:ndc.z,visible:view.z<0&&ndc.z>=-1&&ndc.z<=1&&Math.abs(ndc.x)<=1&&Math.abs(ndc.y)<=1};
}
function createMaskedDissolve(THREE,{texture,noiseTexture,edgeColor=0x99ddff,edgeWidth=.03}={}){
  if(!texture||!noiseTexture||!Number.isFinite(edgeWidth)||edgeWidth<=0)throw Error('Image/noise textures and positive edge width required');
  const uniforms={map:{value:texture},noiseMap:{value:noiseTexture},progress:{value:0},edgeWidth:{value:edgeWidth},edgeColor:{value:new THREE.Color(edgeColor)}};
  const material=new THREE.ShaderMaterial({uniforms,transparent:true,depthWrite:false,
    vertexShader:'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
    fragmentShader:`uniform sampler2D map;uniform sampler2D noiseMap;uniform float progress;uniform float edgeWidth;uniform vec3 edgeColor;varying vec2 vUv;
      void main(){vec4 c=texture2D(map,vUv);float n=texture2D(noiseMap,vUv).r;
        if(progress>=1.0||c.a<0.001)discard;
        float coverage=progress<=0.0?1.0:smoothstep(progress-fwidth(n),progress+fwidth(n),n);
        float edge=progress<=0.0?0.0:1.0-smoothstep(progress,progress+edgeWidth,n);
        gl_FragColor=vec4(mix(c.rgb,edgeColor,edge*.6),c.a*coverage);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`});
  return {material,sample(p){if(!Number.isFinite(p))throw Error('Finite progress required');uniforms.progress.value=Math.max(0,Math.min(1,p));},dispose(){material.dispose();}};
}
return {createPolylineReveal,createSectionClip,projectWorldAnchor,createMaskedDissolve};
})();
// endregion

export const transportFrames = part_0.transportFrames;
export const ribbonGeometry = part_0.ribbonGeometry;
export const makeTypeRibbon = part_1.makeTypeRibbon;
export const makeContourField = part_1.makeContourField;
export const createRibbonSet = part_2.createRibbonSet;
export const voxelMesh = part_3.voxelMesh;
export const cameraOnRail = part_3.cameraOnRail;
export const surfaceSamples = part_3.surfaceSamples;
export const gatherPositions = part_3.gatherPositions;
export const branchPaths = part_3.branchPaths;
export const signalSchedule = part_3.signalSchedule;
export const smoother = part_4.smoother;
export const phase = part_4.phase;
export const createCameraTrack = part_4.createCameraTrack;
export const createReflectionStage = part_4.createReflectionStage;
export const projectedBounds = part_4.projectedBounds;
export const attachmentError = part_4.attachmentError;
export const disposeScene = part_4.disposeScene;
export const createPolylineReveal = part_5.createPolylineReveal;
export const createSectionClip = part_5.createSectionClip;
export const projectWorldAnchor = part_5.projectWorldAnchor;
export const createMaskedDissolve = part_5.createMaskedDissolve;


/** Both sides share geometry and displacement; independent UVs keep rear text readable.
 * Textures must already be authored and loaded. Dispose geometries/materials on teardown.
 */
export function createTwoSidedSign(THREE,{width,height,frontTexture,backTexture,segments=16,epsilon=0.0001}={}){
 if(![width,height,epsilon].every(v=>Number.isFinite(v)&&v>0)||!Number.isInteger(segments)||segments<1||!frontTexture||!backTexture)throw Error('TwoSidedSign needs dimensions, front/back textures and positive segments');
 const frontGeometry=new THREE.PlaneGeometry(width,height,segments,segments),backGeometry=frontGeometry.clone();
 const uv=backGeometry.attributes.uv;for(let i=0;i<uv.count;i++)uv.setX(i,1-uv.getX(i));uv.needsUpdate=true;
 const front=new THREE.Mesh(frontGeometry,new THREE.MeshBasicMaterial({map:frontTexture,side:THREE.FrontSide,transparent:true}));
 const back=new THREE.Mesh(backGeometry,new THREE.MeshBasicMaterial({map:backTexture,side:THREE.BackSide,transparent:true}));
 const group=new THREE.Group();group.add(front,back);
 const base=frontGeometry.attributes.position.array.slice();
 const sample=(time,displace)=>{
  if(!Number.isFinite(time)||typeof displace!=='function')throw Error('sample(time, sharedDisplacement) required');
  for(let i=0;i<frontGeometry.attributes.position.count;i++){
   const x=base[i*3],y=base[i*3+1],z=displace(x,y,time);
   if(!Number.isFinite(z))throw Error('Wave returned nonfinite displacement');
   frontGeometry.attributes.position.setXYZ(i,x,y,z+epsilon);backGeometry.attributes.position.setXYZ(i,x,y,z-epsilon);
  }
  for(const geometry of [frontGeometry,backGeometry]){geometry.attributes.position.needsUpdate=true;geometry.computeVertexNormals();geometry.computeBoundingSphere();}
 };
 sample(0,()=>0);
 return {group,front,back,sample,dispose(){for(const m of [front,back]){m.geometry.dispose();m.material.dispose();}}};
}
/** Pure common phase; no accumulating clock and no per-side random phase. */
export function sharedWave({amplitude,wavelength,speed,phase=0,direction=[1,0]}={}){
 if(![amplitude,wavelength,speed,phase,...direction].every(Number.isFinite)||wavelength<=0||direction.length!==2||Math.hypot(...direction)===0)throw Error('Explicit amplitude, wavelength, speed and nonzero 2D direction required');
 const norm=Math.hypot(...direction);
 return (x,y,time)=>amplitude*Math.sin(2*Math.PI*((x*direction[0]+y*direction[1])/norm/wavelength-speed*time)+phase);
}
