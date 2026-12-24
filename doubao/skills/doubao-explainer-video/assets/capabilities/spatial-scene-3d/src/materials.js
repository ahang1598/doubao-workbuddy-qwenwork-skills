import * as THREE from 'three';

const color=v=>typeof v==='string'&&/^#[0-9a-f]{6}$/i.test(v);
const finite=(v,a,b)=>typeof v==='number'&&Number.isFinite(v)&&v>=a&&v<=b;
export function validateMaterial(spec={}){
  if(!spec||typeof spec!=='object'||Array.isArray(spec))throw new Error('INVALID_MATERIAL: material must be an object');
  const allowed=['color','roughness','metalness','emissive','emissiveIntensity','opacity','transparent','doubleSided','pattern','colors','repeat','seed'];
  if(Object.keys(spec).some(k=>!allowed.includes(k)))throw new Error('INVALID_MATERIAL: unknown field');
  for(const k of ['color','emissive'])if(spec[k]!==undefined&&!color(spec[k]))throw new Error(`INVALID_MATERIAL: ${k} must be a #RRGGBB color`);
  for(const k of ['roughness','metalness','opacity'])if(spec[k]!==undefined&&!finite(spec[k],0,1))throw new Error(`INVALID_MATERIAL: ${k} must be in 0..1`);
  if(spec.emissiveIntensity!==undefined&&!finite(spec.emissiveIntensity,0,20))throw new Error('INVALID_MATERIAL: invalid emissiveIntensity');
  for(const k of ['transparent','doubleSided'])if(spec[k]!==undefined&&typeof spec[k]!=='boolean')throw new Error(`INVALID_MATERIAL: ${k} must be boolean`);
  if(spec.pattern!==undefined&&!['wood','stone','fabric','grid'].includes(spec.pattern))throw new Error('INVALID_MATERIAL: pattern must be wood, stone, fabric or grid');
  if(spec.colors!==undefined&&(!Array.isArray(spec.colors)||spec.colors.length!==2||!spec.colors.every(color)))throw new Error('INVALID_MATERIAL: colors needs two #RRGGBB colors');
  if(spec.repeat!==undefined&&(!Array.isArray(spec.repeat)||spec.repeat.length!==2||!spec.repeat.every(v=>finite(v,.01,100))))throw new Error('INVALID_MATERIAL: repeat needs two positive numbers');
  if(spec.seed!==undefined&&!Number.isSafeInteger(spec.seed))throw new Error('INVALID_MATERIAL: seed must be an integer');
  return spec;
}
export function createPatternTexture(spec,{createCanvas=()=>document.createElement('canvas')}={}){
  validateMaterial(spec);const c=createCanvas();c.width=c.height=256;const g=c.getContext('2d');
  if(!g)throw new Error('CANVAS_REQUIRED: procedural texture requires a 2D canvas');
  const colors=spec.colors||['#bba17e','#66523b'];let seed=spec.seed??71;
  const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
  g.fillStyle=colors[0];g.fillRect(0,0,256,256);g.strokeStyle=colors[1];
  if(spec.pattern==='wood')for(let i=0;i<280;i++){const x=rand()*256;g.globalAlpha=.02+rand()*.13;g.lineWidth=.2+rand();g.beginPath();g.moveTo(x,0);for(let y=0;y<=256;y+=12)g.lineTo(x+Math.sin(y*.025+i)*3,y);g.stroke();}
  if(spec.pattern==='stone')for(let i=0;i<14;i++){let x=rand()*256;g.globalAlpha=.035+rand()*.09;g.lineWidth=.5+rand()*2;g.beginPath();g.moveTo(x,-10);for(let y=-10;y<266;y+=9){x+=(rand()-.4)*16;g.lineTo(x,y);}g.stroke();}
  if(spec.pattern==='fabric')for(let i=0;i<256;i+=2){g.globalAlpha=i%4?.11:.22;g.beginPath();g.moveTo(i,0);g.lineTo(i,256);g.moveTo(0,i);g.lineTo(256,i);g.stroke();}
  if(spec.pattern==='grid'){g.globalAlpha=.45;g.lineWidth=2;g.strokeRect(1,1,254,254);}
  g.globalAlpha=1;const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(...(spec.repeat||[1,1]));t.anisotropy=4;return t;
}
export function createMaterial(spec={},options={}){
  validateMaterial(spec);const m=new THREE.MeshStandardMaterial({color:spec.color??'#e6e3db',roughness:spec.roughness??.7,metalness:spec.metalness??0,emissive:spec.emissive??'#000000',emissiveIntensity:spec.emissiveIntensity??0,opacity:spec.opacity??1,transparent:spec.transparent??false,side:spec.doubleSided?THREE.DoubleSide:THREE.FrontSide});
  if(spec.pattern)m.map=createPatternTexture(spec,options);
  if(m.transparent)m.depthWrite=false;
  return m;
}
export function createMaterialLibrary(specs={},options={}){return Object.fromEntries(Object.entries(specs).map(([id,spec])=>[id,createMaterial(spec,options)]));}
