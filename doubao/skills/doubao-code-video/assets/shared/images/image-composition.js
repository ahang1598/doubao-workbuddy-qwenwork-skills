// Shared implementations; each region preserves its original lexical scope.


// region authored-media
const part_0 = (() => {

// Project-local compatibility layer for the vendored Adu DOM scene contracts.
// No network assets, realtime video seeking, silent evidence substitution or frame accumulation.
async function createAuthoredMedia(manifest) {
  const slots=manifest.slots, loaded=new Map(), requested=new Map(), cache=new Map();
  let state={time:0,sourceTime:manifest.start,frame:0,fps:60};
  const nativeSrc=Object.getOwnPropertyDescriptor(HTMLImageElement.prototype,'src');
  const nativeHTML=Object.getOwnPropertyDescriptor(Element.prototype,'innerHTML');
  const nativeCSS=Object.getOwnPropertyDescriptor(CSSStyleDeclaration.prototype,'cssText');
  const nativeBG=Object.getOwnPropertyDescriptor(CSSStyleDeclaration.prototype,'backgroundImage');
  const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('"','&quot;');
  // Missing optional texture is neutral, rather than an imposed paper treatment.
  const blank=document.createElement('canvas');blank.width=blank.height=1;
  const grain=blank.toDataURL();
  async function prepare(p) {
    if(p.kind==='program') {
      const m=await import(new URL(p.module,location.href));if(typeof m.draw!=='function')throw Error('Program media must export draw(ctx,state)');
      const c=document.createElement('canvas');c.width=p.width||960;c.height=p.height||540;
      return {...p,canvas:c,draw:m.draw};
    }
    if(p.kind==='image') {
      const im=new Image();nativeSrc.set.call(im,p.path);await im.decode();return p;
    }
    if(p.kind==='sequence')return p;
    if(p.kind==='wall') {
      const items=await Promise.all(p.items.map(prepare)),sprites=[];
      for(let i=0;i<items.length;i++) {
        const sheet=document.createElement('canvas');sheet.width=512;sheet.height=288;const c=sheet.getContext('2d');
        for(let f=0;f<16;f++) {const im=new Image();nativeSrc.set.call(im,providerURL(items[i],Math.floor(f/8*(items[i].sourceFps||60)),'wall-sprite-'+i));await im.decode();c.drawImage(im,f%4*128,Math.floor(f/4)*72,128,72);}
        sprites.push(sheet.toDataURL());
      }
      cache.clear();return {...p,items,sprites};
    }
    if(p.kind==='audio')return p;
    throw Error('Unknown media provider '+p.kind);
  }
  for(const [id,p]of Object.entries(slots))loaded.set(id,await prepare(p));
  function providerURL(p,sourceIndex=0,identity='') {
    if(p.kind==='image')return p.path;
    if(p.kind==='sequence') {
      // Source requests encode the authored playback phase. Resample into the supplied media fps.
      const sf=p.sourceFps||p.fps, index=Math.floor(Math.max(0,sourceIndex)/sf*p.fps+1e-6);
      const n=p.loop?index%p.count:Math.min(index,p.count-1);
      return p.pattern.replace(/%0(\d+)d/,(_,w)=>String(n+p.first).padStart(+w,'0'));
    }
    const key=identity+':'+sourceIndex+':'+state.frame;
    if(cache.has(key))return cache.get(key);
    let result;
    if(p.kind==='program') {
      const c=p.canvas,ctx=c.getContext('2d');ctx.reset();
      const r=p.draw(ctx,{...state,width:c.width,height:c.height,slotId:identity,sourceIndex,mediaTime:sourceIndex/(p.sourceFps||60),params:p.params||{}});
      if(r?.then)throw Error('Program draw must be synchronous and deterministic; preload dependencies before draw');
      result=c.toDataURL('image/png');
    } else throw Error('Wall is not an individual image');
    cache.set(key,result);return result;
  }
  function match(raw) {
    const s=String(raw).replace(/^\.\//,'');
    if(s==='assets/noise.png'&&!loaded.has('grainTexture'))return {grain:true};
    if(s.startsWith('talk/')||s==='assets/demo-presenter.svg')return {id:'$presenter',index:Math.max(0,Math.floor(state.time*(loaded.get('$presenter')?.sourceFps||60)+1e-6))};
    if(s.startsWith('sc/wall/'))return {id:'wall',index:Number(s.match(/(\d+)\.[^.]+$/)?.[1]||0)};
    for(const [id,p]of loaded) {
      for(const alias of p.aliases||[]) {
        if(alias===s)return {id,index:0};
        const prefix=alias.split(/[%{]/)[0];
        if(prefix!==alias&&s.startsWith(prefix))return {id,index:Math.max(0,Number(s.match(/(\d+)\.[^.]+$/)?.[1]||1)-1)};
        if(!alias.includes('/')&&s.startsWith('sc/'+alias+'/'))return {id,index:Math.max(0,Number(s.match(/(\d+)\.[^.]+$/)?.[1]||1)-1)};
      }
    }
    return null;
  }
  function resolve(raw) {
    if(!raw||String(raw).startsWith('data:')||String(raw).startsWith('media/'))return raw;
    const m=match(raw);if(m?.grain)return grain;
    if(m) {const p=loaded.get(m.id);if(!p)throw Error('Missing provider '+m.id);if(p.kind==='wall')return p.sprites[m.index%p.sprites.length];return providerURL(p,m.index,m.id);}
    if(/^(assets|sc|talk)\//.test(raw))throw Error('Unbound authored resource: '+raw);
    return raw;
  }
  function rewrite(text) {
    return String(text).replace(/\bsrc=(['"])([^'"]+)\1/g,(_,q,s)=>'src='+q+esc(resolve(s))+q+' data-authored-src="'+esc(s)+'"')
      .replace(/url\(\s*(['"]?)([^)'"\s]+)\1\s*\)/g,(_,q,s)=>`url("${resolve(s)}")`);
  }
  // Authored closures use both innerHTML and img.src. Keep their geometry intact while resolving media.
  Object.defineProperty(Element.prototype,'innerHTML',{...nativeHTML,set(s){nativeHTML.set.call(this,rewrite(s));}});
  Object.defineProperty(HTMLImageElement.prototype,'src',{...nativeSrc,set(s){requested.set(this,s);nativeSrc.set.call(this,resolve(s));}});
  Object.defineProperty(CSSStyleDeclaration.prototype,'cssText',{...nativeCSS,set(s){nativeCSS.set.call(this,rewrite(s));}});
  if(nativeBG?.set)Object.defineProperty(CSSStyleDeclaration.prototype,'backgroundImage',{...nativeBG,set(s){nativeBG.set.call(this,rewrite(s));}});
  function setFrame(im,s){im.src=s;}
  async function wait() {
    await Promise.all([...document.images].filter(im=>im.getAttribute('src')).map(async im=>{try{await im.decode();}catch{throw Error('Image decode failed: '+im.getAttribute('src').slice(0,140));}}));
  }
  function buildWall(parent,cols=27,tw=128,th=72,gap=6) {
    const p=loaded.get('wall');if(p?.kind!=='wall')throw Error('Wall slot requires kind:wall with distinct items');
    const rows=Math.ceil(p.items.length/cols),e=mk(parent,`<div style="position:relative;width:${cols*(tw+gap)-gap}px;height:${rows*(th+gap)-gap}px"></div>`,960,540,{ax:.5,ay:.5});
    e._cells=p.items.map((item,i)=>{const im=new Image();im.style.cssText=`position:absolute;left:${i%cols*(tw+gap)}px;top:${Math.floor(i/cols)*(th+gap)}px;width:${tw}px;height:${th}px;object-fit:cover;border-radius:5px`;nativeSrc.set.call(im,providerURL(item,0,'wall-'+i));e.firstChild.append(im);return im;});
    e._cols=cols;e._rows=rows;e._tw=tw;e._th=th;return e;
  }
  function wallTick(e,t,t0,rate=8){const p=loaded.get('wall');e._cells.forEach((im,i)=>{nativeSrc.set.call(im,providerURL(p.items[i],Math.max(0,Math.floor((t-t0)*(p.items[i].sourceFps||rate))),'wall-'+i));const d=Math.hypot(i%e._cols-e._cols/2,Math.floor(i/e._cols)-e._rows/2)/16;im.style.opacity=Math.max(0,Math.min(1,(t-t0-d*.5)*5));});}
  return {setFrame,wait,buildWall,wallTick,resolve,
    // Neutral full-container framing, or explicitly measured subject anchors.
    // Dynamic tracking belongs in the adapted scene; it is never inferred here.
    presenterFraming(){return {...(loaded.get('$presenter')?.framing??{cx:.5,cy:.5,h:1})};},
    begin(next){state=next;cache.clear();for(const im of document.images){const s=requested.get(im)||im.dataset.authoredSrc;if(s)nativeSrc.set.call(im,resolve(s));}},
    diagnostics(){return {providers:[...loaded.keys()],images:document.images.length,frame:state.frame};}};
}
return {createAuthoredMedia};
})();
// endregion

// region image-composition
const part_1 = (() => {

// Canvas drawing blocks. Source crops use intrinsic pixels; layout uses output units.
const finite = (v, name) => { if (!Number.isFinite(v)) throw new Error(`${name} must be finite`); return v; };
function dimensions(source) {
  const w = source.naturalWidth ?? source.videoWidth ?? source.width;
  const h = source.naturalHeight ?? source.videoHeight ?? source.height;
  if (!(w > 0 && h > 0)) throw new Error('Source must be loaded and have positive intrinsic dimensions');
  return [w, h];
}
function rectangle(r, name) {
  if (!Array.isArray(r) || r.length !== 4) throw new Error(`${name} must be [x,y,w,h]`);
  r.forEach(v => finite(v, name));
  if (r[2] <= 0 || r[3] <= 0) throw new Error(`${name} dimensions must be positive`);
}
function surface(w,h) {
  const c = typeof OffscreenCanvas !== 'undefined' ? new OffscreenCanvas(w,h) : document.createElement('canvas');
  c.width=w; c.height=h; return c;
}

/** Explicit crop, fit and anchor; angle is radians, pivot is normalized to the slot. */
function drawCrop(ctx, source, {crop, slot, fit='cover', anchor=[.5,.5], pivot=[.5,.5], angle=0, alpha=1, offset=[0,0], clip=true}={}) {
  const [iw,ih]=dimensions(source); crop=crop ?? [0,0,iw,ih];
  rectangle(crop,'crop'); rectangle(slot,'slot');
  if (crop[0]<0 || crop[1]<0 || crop[0]+crop[2]>iw || crop[1]+crop[3]>ih) throw new Error('crop exceeds source bounds');
  if (!['cover','contain'].includes(fit)) throw new Error('fit must be cover or contain');
  for (const [name,p] of [['anchor',anchor],['pivot',pivot],['offset',offset]]) {
    if (!Array.isArray(p) || p.length!==2) throw new Error(`${name} must have two components`);
    p.forEach(v=>finite(v,name));
  }
  if (anchor.some(v=>v<0||v>1) || pivot.some(v=>v<0||v>1)) throw new Error('anchor and pivot must be normalized');
  finite(angle,'angle'); finite(alpha,'alpha');
  const [x,y,w,h]=slot, [sx,sy,sw,sh]=crop;
  const scale=fit==='cover' ? Math.max(w/sw,h/sh) : Math.min(w/sw,h/sh);
  const dw=sw*scale, dh=sh*scale, px=pivot[0]*w, py=pivot[1]*h;
  ctx.save();
  try {
    ctx.globalAlpha*=Math.max(0,Math.min(1,alpha));
    ctx.translate(x+px,y+py); ctx.rotate(angle); ctx.translate(-px,-py);
    if(clip){ctx.beginPath();ctx.rect(0,0,w,h);ctx.clip();}
    ctx.drawImage(source,sx,sy,sw,sh,(w-dw)*anchor[0]+offset[0],(h-dh)*anchor[1]+offset[1],dw,dh);
  } finally {ctx.restore();}
}

/** Slots and timing are authored by the project; this function has no hidden clock. */
function drawStripMosaic(ctx, sources, strips) {
  if (!Array.isArray(sources) || !sources.length || !Array.isArray(strips)) throw new Error('sources and strips required');
  const ids=new Set();
  for (const strip of strips) {
    if (typeof strip.id!=='string' || !strip.id || ids.has(strip.id)) throw new Error('strips need unique nonempty string IDs');
    ids.add(strip.id);
    if (!Number.isInteger(strip.sourceIndex) || strip.sourceIndex<0 || strip.sourceIndex>=sources.length) throw new Error('invalid sourceIndex');
    drawCrop(ctx,sources[strip.sourceIndex],strip);
  }
}

/** Rec.709 luminance in linear light, two encoded-sRGB endpoints, original alpha. Cache in setup. */
function duotone(source,{dark=[20,36,100],light=[255,229,92],gamma=1}={}) {
  for(const c of [dark,light]) if(!Array.isArray(c)||c.length!==3||c.some(v=>!Number.isFinite(v)||v<0||v>255)) throw new Error('colors need three 0..255 components');
  if(!Number.isFinite(gamma)||gamma<=0) throw new Error('gamma must be positive');
  const [w,h]=dimensions(source),c=surface(w,h),g=c.getContext('2d',{willReadFrequently:true});
  g.drawImage(source,0,0); const data=g.getImageData(0,0,w,h),p=data.data;
  const linear=v=>{const s=v/255;return s<=.04045?s/12.92:((s+.055)/1.055)**2.4;};
  for(let i=0;i<p.length;i+=4){
    const u=(.2126*linear(p[i])+.7152*linear(p[i+1])+.0722*linear(p[i+2]))**gamma;
    for(let j=0;j<3;j++) p[i+j]=Math.round(dark[j]+(light[j]-dark[j])*u);
  }
  g.putImageData(data,0,0); return c;
}
return {drawCrop,drawStripMosaic,duotone};
})();
// endregion

// region load-images
const part_2 = (() => {

// Retain a bounded number of decoded source frames, not an eagerly decoded film.
// Returned media is borrowed until another getFrame call may evict it. Draw it
// before requesting more frames. Do not retain it as an independent asset.
function createImageSequence(files,load,{cacheSize=8,dispose=image=>{image.src='';}}={}){
 if(!Array.isArray(files)||!files.length||files.some(f=>typeof f!=='string'||!f)||typeof load!=='function'||!Number.isInteger(cacheSize)||cacheSize<1||typeof dispose!=='function')throw new TypeError('Paths, loader, disposer and positive integer cache size required');
 const cache=new Map();let queue=Promise.resolve();
 const getFrame=index=>{
  if(!Number.isSafeInteger(index)||index<0||index>=files.length)return Promise.reject(new RangeError(`Source frame ${index} outside 0..${files.length-1}`));
  // Serialize cache mutations as well as decode. Concurrent requests cannot evict
  // a still-pending image or leave a rejected promise permanently cached.
  const task=queue.then(async()=>{
   if(cache.has(index)){const image=cache.get(index);cache.delete(index);cache.set(index,image);return image;}
   while(cache.size>=cacheSize){const first=cache.keys().next().value;dispose(cache.get(first));cache.delete(first);}
   let image;try{image=await load(files[index]);}catch(error){throw new Error(`Sequence frame ${index} (${files[index]}): ${error.message}`,{cause:error});}
   cache.set(index,image);return image;
  });
  queue=task.then(()=>{},()=>{});return task;
 };
 return {getFrame,frameCount:files.length,get cachedFrames(){return cache.size;}};
}
return {createImageSequence};
})();
// endregion

export const createAuthoredMedia = part_0.createAuthoredMedia;
export const drawCrop = part_1.drawCrop;
export const drawStripMosaic = part_1.drawStripMosaic;
export const duotone = part_1.duotone;
export const createImageSequence = part_2.createImageSequence;
