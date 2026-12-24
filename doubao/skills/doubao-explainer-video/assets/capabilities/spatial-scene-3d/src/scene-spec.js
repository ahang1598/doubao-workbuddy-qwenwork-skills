import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {createMaterial,createMaterialLibrary,validateMaterial} from './materials.js';
import {validateBounds} from './navigation.js';

const fail=m=>{throw new Error(`INVALID_SCENE_SPEC: ${m}`);};
const finite=n=>typeof n==='number'&&Number.isFinite(n);
const vector=(v,n,label)=>{if(!Array.isArray(v)||v.length!==n||!v.every(finite))fail(`${label} needs ${n} finite numbers`);};
const hex=v=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v);
const positive=(v,label)=>{if(!finite(v)||v<=0||v>10000)fail(`${label} must be positive`);};
export function validateSceneSpec(spec){
  if(!spec||typeof spec!=='object'||Array.isArray(spec))fail('scene must be an object');
  const allowed=['bounds','background','fog','materials','lights','nodes','spawn','points','map','environmentIntensity','exposure'];
  if(Object.keys(spec).some(k=>!allowed.includes(k)))fail('unknown scene field');
  validateBounds(spec.bounds);
  if(spec.background!==undefined&&!hex(spec.background))fail('background must be #RRGGBB');
  for(const k of ['environmentIntensity','exposure'])if(spec[k]!==undefined&&(!finite(spec[k])||spec[k]<0||spec[k]>10))fail(`invalid ${k}`);
  if(spec.fog){if(!hex(spec.fog.color)||!finite(spec.fog.near)||!finite(spec.fog.far)||spec.fog.near<0||spec.fog.far<=spec.fog.near)fail('fog requires color and increasing near/far');}
  if(!spec.materials||typeof spec.materials!=='object'||Array.isArray(spec.materials))fail('materials dictionary required');
  for(const value of Object.values(spec.materials))validateMaterial(value);
  if(!Array.isArray(spec.nodes)||spec.nodes.length>2000)fail('nodes must be an array of at most 2000 nodes');
  const ids=new Set();let total=0;
  function node(n,depth=0,insideCollider=false){
    if(!n||typeof n!=='object'||depth>24||++total>4000)fail('invalid scene graph or graph too deep');
    if(!['group','box','roundedBox','sphere','cylinder','plane','torus'].includes(n.type))fail(`unknown node type ${n.type}`);
    const fields=['id','type','material','position','rotation','scale','size','radius','radiusTop','radiusBottom','height','tube','segments','bevel','children','collider','castShadow','receiveShadow','spin'];
    if(Object.keys(n).some(k=>!fields.includes(k)))fail('unknown node field');
    if(n.id!==undefined){if(typeof n.id!=='string'||!n.id||ids.has(n.id))fail('node IDs must be unique strings');ids.add(n.id);}
    for(const k of ['position','rotation','scale'])if(n[k]!==undefined)vector(n[k],3,k);
    if(n.scale?.some(v=>v<=0))fail('scale must be positive');
    for(const k of ['collider','castShadow','receiveShadow'])if(n[k]!==undefined&&typeof n[k]!=='boolean')fail(`${k} must be boolean`);
    if(n.spin!==undefined)vector(n.spin,3,'spin');
    if((n.collider||insideCollider)&&n.spin)fail('spinning colliders need a dynamic physics adapter; static navigation cannot follow them');
    if(n.type!=='group'){
      if(typeof n.material==='string'){if(!spec.materials[n.material])fail(`unknown material ${n.material}`);}else if(n.material)validateMaterial(n.material);
      if(['box','roundedBox','plane'].includes(n.type)){vector(n.size,n.type==='plane'?2:3,'size');if(n.size.some(v=>v<=0))fail('size must be positive');}
      if(n.type==='sphere'||n.type==='torus')positive(n.radius,'radius');
      if(n.type==='torus')positive(n.tube,'tube');
      if(n.type==='cylinder'){positive(n.height,'height');if(!finite(n.radiusTop)||n.radiusTop<0||!finite(n.radiusBottom)||n.radiusBottom<=0)fail('invalid cylinder radii');}
      if(n.bevel!==undefined&&(!finite(n.bevel)||n.bevel<0))fail('invalid bevel');
      if(n.segments!==undefined&&(!Number.isInteger(n.segments)||n.segments<3||n.segments>128))fail('segments must be 3..128');
    }
    if(n.children!==undefined){if(!Array.isArray(n.children))fail('children must be an array');n.children.forEach(c=>node(c,depth+1,insideCollider||n.collider));}
  }
  spec.nodes.forEach(n=>node(n));
  if(!Array.isArray(spec.lights)||spec.lights.length>32)fail('lights array required, at most 32');
  for(const light of spec.lights){
    if(Object.keys(light).some(k=>!['type','color','groundColor','intensity','position','target','distance','decay','angle','penumbra','castShadow'].includes(k)))fail('unknown light field');
    if(!['hemisphere','directional','point','spot','ambient'].includes(light.type))fail('unsupported light type');
    if(!hex(light.color)||!finite(light.intensity)||light.intensity<0||light.intensity>500)fail('invalid light color/intensity');
    if(light.groundColor&&!hex(light.groundColor))fail('invalid ground color');
    for(const k of ['position','target'])if(light[k]!==undefined)vector(light[k],3,k);
    for(const k of ['distance','decay','angle','penumbra'])if(light[k]!==undefined&&(!finite(light[k])||light[k]<0))fail(`invalid light ${k}`);
    if(light.castShadow!==undefined&&typeof light.castShadow!=='boolean')fail('castShadow must be boolean');
  }
  const point=(p,label)=>{if(!p||!finite(p.x)||!finite(p.z)||p.yaw!==undefined&&!finite(p.yaw)||p.pitch!==undefined&&!finite(p.pitch))fail(`invalid ${label}`);};
  point(spec.spawn,'spawn');if(!Array.isArray(spec.points))fail('points array required');spec.points.forEach(p=>point(p,'point'));
  if(spec.map){
    if(spec.map.regions!==undefined){if(!Array.isArray(spec.map.regions))fail('map.regions must be array');for(const r of spec.map.regions){validateBounds(r);if(r.color&&!hex(r.color))fail('invalid region color');}}
    if(spec.map.walls!==undefined){if(!Array.isArray(spec.map.walls))fail('map.walls must be array');for(const w of spec.map.walls)for(const k of ['x1','z1','x2','z2'])if(!finite(w[k]))fail('invalid map wall');}
    if(spec.map.rooms!==undefined){if(!Array.isArray(spec.map.rooms))fail('map.rooms must be array');for(const r of spec.map.rooms){point(r,'map room');if(typeof r.name!=='string')fail('map room needs name');}}
  }
  return spec;
}
export function applyLighting(scene,lights,bounds){
  const made=[];
  for(const spec of lights){
    let light;
    if(spec.type==='hemisphere')light=new THREE.HemisphereLight(spec.color,spec.groundColor||'#716b60',spec.intensity);
    if(spec.type==='ambient')light=new THREE.AmbientLight(spec.color,spec.intensity);
    if(spec.type==='directional')light=new THREE.DirectionalLight(spec.color,spec.intensity);
    if(spec.type==='point')light=new THREE.PointLight(spec.color,spec.intensity,spec.distance??0,spec.decay??2);
    if(spec.type==='spot')light=new THREE.SpotLight(spec.color,spec.intensity,spec.distance??0,spec.angle??Math.PI/4,spec.penumbra??.7,spec.decay??2);
    if(spec.position)light.position.set(...spec.position);if(spec.target&&light.target){light.target.position.set(...spec.target);scene.add(light.target);}
    if(spec.castShadow&&light.shadow){light.castShadow=true;light.shadow.mapSize.set(1024,1024);light.shadow.bias=-.0002;light.shadow.normalBias=.02;
      if(spec.type==='directional'){const span=Math.max(bounds.maxX-bounds.minX,bounds.maxZ-bounds.minZ);Object.assign(light.shadow.camera,{left:-span,right:span,top:span,bottom:-span,near:.1,far:span*4});}}
    scene.add(light);made.push(light);
  }
  return made;
}
export function buildScene(spec,options={}){
  validateSceneSpec(spec);const scene=new THREE.Scene();scene.background=new THREE.Color(spec.background||'#e1e5e3');
  if(spec.fog)scene.fog=new THREE.Fog(spec.fog.color,spec.fog.near,spec.fog.far);
  scene.userData.environmentIntensity=spec.environmentIntensity??.4;scene.userData.exposure=spec.exposure??1.05;
  const materials=createMaterialLibrary(spec.materials,options),collidable=[],nodes=new Map(),animated=[];
  function geometry(n){switch(n.type){case'box':return new THREE.BoxGeometry(...n.size);case'roundedBox':return new RoundedBoxGeometry(...n.size,3,Math.min(n.bevel??.08,...n.size.map(v=>v*.24)));case'plane':return new THREE.PlaneGeometry(...n.size);case'sphere':return new THREE.SphereGeometry(n.radius,n.segments??32,20);case'cylinder':return new THREE.CylinderGeometry(n.radiusTop,n.radiusBottom,n.height,n.segments??32);case'torus':return new THREE.TorusGeometry(n.radius,n.tube,12,n.segments??64);}}
  function add(n,parent){const object=n.type==='group'?new THREE.Group():new THREE.Mesh(geometry(n),typeof n.material==='string'?materials[n.material]:createMaterial(n.material||{},options));
    if(n.id){object.name=n.id;nodes.set(n.id,object);}if(n.position)object.position.set(...n.position);if(n.rotation)object.rotation.set(...n.rotation);if(n.scale)object.scale.set(...n.scale);
    object.castShadow=n.castShadow??true;object.receiveShadow=n.receiveShadow??true;parent.add(object);
    if(n.collider)collidable.push(object);if(n.spin)animated.push({object,base:object.rotation.toArray().slice(0,3),spin:n.spin});for(const child of n.children||[])add(child,object);
  }
  spec.nodes.forEach(n=>add(n,scene));scene.updateMatrixWorld(true);
  const colliders=collidable.map(object=>{const box=new THREE.Box3().setFromObject(object);if(box.isEmpty())throw new Error('INVALID_COLLIDER: collider contains no geometry');return {id:object.name,minX:box.min.x,maxX:box.max.x,minZ:box.min.z,maxZ:box.max.z};});
  applyLighting(scene,spec.lights,spec.bounds);
  const b={...spec.bounds};const defaultWalls=[{x1:b.minX,z1:b.minZ,x2:b.maxX,z2:b.minZ},{x1:b.maxX,z1:b.minZ,x2:b.maxX,z2:b.maxZ},{x1:b.maxX,z1:b.maxZ,x2:b.minX,z2:b.maxZ},{x1:b.minX,z1:b.maxZ,x2:b.minX,z2:b.minZ}];
  return {scene,bounds:b,colliders,spawn:{...spec.spawn},points:spec.points.map(p=>({...p})),nodes,
    plan:{bounds:b,regions:spec.map?.regions||[{...b,color:'#314a57'}],walls:spec.map?.walls||defaultWalls,rooms:spec.map?.rooms||[]},
    update(t){if(!Number.isFinite(t))throw new Error('INVALID_TIME: update expects seconds');for(const a of animated)a.object.rotation.set(...a.base.map((v,i)=>v+a.spin[i]*t));},
  };
}
