import {installBrowserProgram} from './shared/choreography/shot-program.js';
import {scenePlan,validateTimelineScenes,frameAtTime} from './shared/time/timing.js';
import {presetTiming,titleChunks} from './shared/time/timing.js';
import {initFonts,fontOptionsFromConfig,TYPE,needsWordGap as needGap} from './shared/type/typography.js';
import {createImageSequence} from './shared/images/image-composition.js';
const loadJSON = async url => {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Cannot load ${url}: ${response.status}`);
  return response.json();
};
const cfg = await loadJSON('./video.json');
const sourceURL = file => `./public/${file}`;
const timeline = cfg.timeline ? await loadJSON(sourceURL(cfg.timeline)) : {scenes: []};
const manifest = cfg.assets ? await loadJSON(sourceURL(cfg.assets)) : {assets: []};
const canvas = document.querySelector('#frame');
canvas.width = cfg.width; canvas.height = cfg.height;
let ctx = canvas.getContext('2d', cfg.canvasRaster==='cpu' ? {willReadFrequently:true} : undefined);
const W = cfg.width, H = cfg.height, R = Math.min(W / 1920, H / 1080);

await initFonts(fontOptionsFromConfig(cfg));

import {clamp,clamp as clampRange,ease} from './shared/time/timing.js';

const assets = new Map();
const image = async file => {const img = new Image(); img.src = sourceURL(file); try {await img.decode();} catch(error) {throw new Error(`Image decode failed (${file}): ${error.message}`,{cause:error});} return img;};
for (const asset of manifest.assets) {
  if (['model','texture','font'].includes(asset.kind)) continue; // consumed only by explicit custom code

  const item = {...asset};
  if (item.kind === 'video') {
    item.media = document.createElement('video'); item.media.muted = true; item.media.preload = 'auto';
    await new Promise((resolve, reject) => {item.media.onloadeddata = resolve; item.media.onerror = () => reject(new Error(`Video failed: ${item.path}`)); item.media.src = sourceURL(item.path);});
    if (Math.abs(item.media.duration - item.duration) > 1 / cfg.fps + .05) throw new Error(`Wrong duration for ${item.id}`);
  } else if (item.kind === 'sequence') {
    item.sequence=createImageSequence(item.frames,image,{cacheSize:item.cacheSize??8});
    item.getFrame=item.sequence.getFrame;item.frameCount=item.sequence.frameCount;
  }
  else item.media = await image(item.path);
  if (item.mask) {
    const img = await image(item.mask);
    const mask = document.createElement('canvas'); mask.width = img.width; mask.height = img.height;
    const mc = mask.getContext('2d'); mc.drawImage(img, 0, 0);
    if ((item.maskMode || 'luminance') === 'luminance') {
      const data = mc.getImageData(0, 0, mask.width, mask.height);
      for (let i=0; i<data.data.length; i+=4) data.data[i+3] = (.2126*data.data[i] + .7152*data.data[i+1] + .0722*data.data[i+2]) * data.data[i+3] / 255;
      mc.putImageData(data, 0, 0);
    }
    item.maskImage = mask;
  }
  assets.set(item.id, item);
}
if(cfg.creationKind==='production'){
  await installBrowserProgram({cfg,stage:canvas,assets,TYPE});
}else{
if(cfg.creationKind!==undefined&&!['engine-smoke','timeline'].includes(cfg.creationKind))throw Error('Unknown creationKind; choose production, engine-smoke or an explicitly authored timeline');
validateTimelineScenes(timeline.scenes,cfg.fps,'canvas');
const presetPlans=new Map(timeline.scenes.map(scene=>[scene.id,presetTiming(scene,cfg.fps)]));
// Legacy timeline rendering consumes this project's design, without a stock palette.
const theme = {
  ...cfg.theme,
  fontDisplay: cfg.theme?.fontDisplay || TYPE.FAMILY.display,
  fontBody: cfg.theme?.fontBody || TYPE.FAMILY.ui,
};
for (const key of ['bg','ink','accent','muted','line','panel','captionBg']) {
  if (typeof theme[key] !== 'string' || !theme[key].trim()) throw Error(`Timeline rendering requires project-authored theme.${key}`);
}

const scratch = document.createElement('canvas');
scratch.width = W; scratch.height = H;
const sc = scratch.getContext('2d');

function text(value, x, y, size, color = theme.ink, maxWidth = W * .86, family = theme.fontBody) {
  ctx.fillStyle = color; ctx.font = `${size}px ${family}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.fillText(value, x, y, maxWidth);
}

// Kinetic-type line: chunks rise from below a line mask, staggered a few frames.
function kineticLine(line, y, size, t, lineIndex, timing) {
  ctx.font = `700 ${size}px ${theme.fontDisplay}`;
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const chunks = titleChunks(line);
  const wordGap = ctx.measureText(' ').width;
  const cjk = /[\u4e00-\u9fff]/.test(line);
  const widths = chunks.map(c => ctx.measureText(c).width);
  const total = widths.reduce((a, b) => a + b, 0) + (cjk ? 0 : wordGap * (chunks.length - 1));
  let x = (W - total) / 2;
  chunks.forEach((c, ci) => {
    const enterAt = timing.start + lineIndex * timing.lineStagger + ci * timing.chunkStagger;
    const cu = ease(clamp((t - enterAt) / timing.duration), 'out');
    ctx.save();
    ctx.beginPath(); ctx.rect(0, y - size, W, size * 2); ctx.clip();
    ctx.globalAlpha = cu; ctx.fillStyle = theme.ink;
    ctx.fillText(c, x + widths[ci] / 2, y + (1 - cu) * size * .4);
    ctx.restore();
    x += widths[ci] + (cjk ? 0 : wordGap);
  });
}

function preset(scene, t, globalTime) {
  const timing=presetPlans.get(scene.id);
  const accent = scene.accent || theme.accent;
  const kind = scene.preset || 'none';
  if (kind === 'graph') {
    if (!Array.isArray(scene.labels) || scene.labels.length !== 3 || scene.labels.some(label=>typeof label!=='string'||!label.trim())) throw Error('The selected three-node graph preset requires three project-authored labels');
    const lastBeat = (timeline.beats || []).filter(b => b <= globalTime).at(-1);
    const pulse = lastBeat === undefined ? 0 : Math.exp(-(globalTime-lastBeat)*18);
    const points = [.22,.5,.78].map(x => [W*x,H*.57]);
    ctx.strokeStyle = theme.line; ctx.lineWidth = 4*R;
    ctx.beginPath(); ctx.moveTo(...points[0]); ctx.lineTo(...points[2]); ctx.stroke();
    ctx.fillStyle = accent; ctx.beginPath(); ctx.arc(W*(.22+.56*ease((t-timing.travelStart)/timing.travelDuration)),H*.57,(13+8*pulse)*R,0,Math.PI*2); ctx.fill();
    points.forEach(([x,y],i) => {
      ctx.globalAlpha = ease((t-timing.start-i*timing.stagger)/timing.duration); ctx.fillStyle = theme.panel; ctx.strokeStyle = accent;
      ctx.beginPath(); ctx.arc(x,y,70*R,0,Math.PI*2); ctx.fill(); ctx.stroke(); text(scene.labels[i],x,y,34*R);
    });
    ctx.globalAlpha = 1;
  } else if (kind === 'morph') {
    const u = ease((t-timing.start)/timing.duration), size = 210*R;
    ctx.save(); ctx.translate(W*.5,H*.56); ctx.rotate(u*Math.PI/2);
    ctx.fillStyle = accent; ctx.beginPath(); ctx.roundRect(-size/2,-size/2,size,size,(1-u)*size/2); ctx.fill(); ctx.restore();
  } else if (kind === 'bars') {
    const data = scene.data || [];
    const peak = Math.max(1, ...data.map(d => Math.abs(d.value)));
    const max = scene.max || peak;
    const hasNeg = data.some(d => d.value < 0);
    const zeroX = hasNeg ? W*.5 : W*.2;
    const maxLen = hasNeg ? W*.3 : W*.58;
    const top = H*.32, step = H*.48 / Math.max(1, data.length);
    ctx.strokeStyle = theme.line; ctx.lineWidth = 2*R;
    ctx.beginPath(); ctx.moveTo(zeroX, top - 10*R); ctx.lineTo(zeroX, top + step*data.length + 10*R); ctx.stroke();
    data.forEach((d,i) => {
      const u = ease((t-timing.start-i*timing.stagger)/timing.duration), y = top + i*step;
      const len = maxLen * Math.abs(d.value) / max * u;
      ctx.fillStyle = accent;
      ctx.fillRect(d.value >= 0 ? zeroX : zeroX - len, y, len, step*.45);
      text(d.label, W*.1, y+step*.2, 28*R);
      text(`${(d.value*u).toFixed(scene.decimals || 0)}${scene.unit || ''}`, W*.88, y+step*.2, 26*R);
    });
  } else if (kind === 'title') {
    // Entrance timing uses local seconds, so a longer cover shot does not
    // delay the headline/subtitle appearing.
    const lines = Array.isArray(scene.headline) ? scene.headline : (scene.headline ? [scene.headline] : []);
    lines.forEach((line, li) => kineticLine(line, H*.42 + li*110*R, (li === 0 ? 88 : 60)*R, t, li, timing));
    const subs = scene.subtitle ? (Array.isArray(scene.subtitle) ? scene.subtitle : [scene.subtitle]) : [];
    subs.forEach((s, si) => {
      const cu = ease(clamp((t-timing.subtitleStart-si*timing.subtitleStagger)/timing.subtitleDuration));
      ctx.globalAlpha = cu; text(s, W/2, H*.66 + si*48*R, 32*R, theme.ink);
    });
    ctx.globalAlpha = 1;
  }
}

async function seek(video, time) {
  if (Math.abs(video.currentTime-time) < .00001 && video.readyState >= 2 && !video.seeking) return;
  await new Promise((resolve,reject) => {
    const timer=setTimeout(() => finish(new Error(`Video seek timeout at ${time}`)),10000);
    function finish(error) {clearTimeout(timer); video.removeEventListener('seeked',ready); video.removeEventListener('error',failed); error ? reject(error) : resolve();}
    function ready() {finish();} function failed() {finish(new Error('Video decoding failed'));}
    video.addEventListener('seeked',ready,{once:true}); video.addEventListener('error',failed,{once:true}); video.currentTime=time;
  });
}

async function drawLayer(layer, scene, t) {
  const start=layer.start || 0, end=layer.end ?? scene.end-scene.start;
  if (t < start || t >= end) return;
  const item=assets.get(layer.asset); if (!item) throw new Error(`Missing asset ${layer.asset}`);
  let media=item.media;
  const local=t-start;
  if (item.kind !== 'image') {
    const duration=item.kind === 'sequence' ? item.frames.length/item.fps : item.duration;
    const [from,to]=item.trim || [0,duration];
    let time=from+local*(item.playbackRate || 1);
    if (time >= to) {
      if (item.endBehavior === 'hide') return;
      time=item.endBehavior === 'loop' ? from+(time-from)%(to-from) : Math.max(from,to-1/(item.kind === 'sequence' ? item.fps : cfg.fps));
    }
    if (item.kind === 'sequence') media=await item.getFrame(Math.min(item.frameCount-1,frameAtTime(time,item.fps)));
    else await seek(media,time);
  }
  const u=ease(local/(layer.motionDuration || end-start),layer.ease);
  const defaults={x:.5,y:.55,w:.35,h:.5,rotate:0,opacity:1};
  const state=Object.fromEntries(Object.entries(defaults).map(([key,value]) => {const a=layer[key] ?? value; return [key,a+((layer.to?.[key] ?? a)-a)*u];}));
  const w=state.w*W,h=state.h*H;
  const [ax,ay]=item.anchor || [.5,.5];
  const iw=media.videoWidth || media.width, ih=media.videoHeight || media.height;
  const fitMode = layer.fit || 'contain';
  const fit=fitMode==='cover' ? Math.max(w/iw,h/ih) : Math.min(w/iw,h/ih);
  const dw=iw*fit,dh=ih*fit;
  sc.clearRect(0,0,W,H); sc.save(); sc.translate(state.x*W,state.y*H); sc.rotate(state.rotate*Math.PI/180);
  sc.translate(-ax*w,-ay*h);
  if (fitMode==='cover') {sc.beginPath(); sc.rect(0,0,w,h); sc.clip();}
  sc.drawImage(media,(w-dw)/2,(h-dh)/2,dw,dh);
  if (item.maskImage) {sc.globalCompositeOperation='destination-in'; sc.drawImage(item.maskImage,0,0,w,h);}
  sc.restore(); ctx.save(); ctx.globalAlpha*=state.opacity; ctx.drawImage(scratch,0,0); ctx.restore();
}

function captions(t) {
  const active=(timeline.captions || []).filter(c => c.start <= t && t < c.end);
  active.forEach((caption,i) => {
    const y=H*.89-i*H*.08;
    ctx.fillStyle=theme.captionBg; ctx.fillRect(W*.06,y-25*R,W*.88,50*R);
    const words=caption.words || [];
    if (!words.length) return text(caption.text,W/2,y,32*R);
    ctx.textBaseline='middle';
    const layout = size => {
      ctx.font=`${size}px ${theme.fontBody}`;
      const gap=ctx.measureText(' ').width;
      const pieces=words.map(w => ({w, wd:ctx.measureText(w.text).width}));
      let total=0;
      pieces.forEach((pc,idx) => {total += pc.wd; if (idx>0 && needGap(pieces[idx-1].w.text, pc.w.text)) total += gap;});
      return {pieces,total,gap};
    };
    let info=layout(32*R);
    const factor=Math.min(1,W*.84/Math.max(info.total,1));
    if (factor<1) info=layout(32*R*factor);
    let x=(W-info.total)/2;
    ctx.textAlign='left';
    info.pieces.forEach((pc,idx) => {
      if (idx>0 && needGap(info.pieces[idx-1].w.text, pc.w.text)) x += info.gap;
      ctx.fillStyle=t>=pc.w.start && t<pc.w.end ? theme.accent : theme.ink;
      ctx.fillText(pc.w.text,x,y); x+=pc.wd;
    });
  });
}

// Render entering content once into a group surface. Fade the whole group,
// not individual children (which produces double-alpha and ghost edges).
const group = document.createElement('canvas'); group.width=W; group.height=H;
const gc = group.getContext('2d');
async function renderSceneContent(scene, lt, gt) {
  ctx.save();
  try {
    if (scene.background || !cfg.transparent) {ctx.fillStyle=scene.background || theme.bg; ctx.fillRect(0,0,W,H);}
    preset(scene,lt,gt);
    for (const layer of [...(scene.layers || [])].sort((a,b) => (a.z || 0)-(b.z || 0))) await drawLayer(layer,scene,lt);
    if (scene.title) text(scene.title,W/2,H*.2,60*R);
  } finally {ctx.restore();}
}
async function composeEntering(scene, t, tr, u) {
  const main=ctx;
  gc.clearRect(0,0,W,H);
  ctx=gc;
  try {
    if (!cfg.transparent) {ctx.fillStyle=scene.background || theme.bg; ctx.fillRect(0,0,W,H);}
    await renderSceneContent(scene,t-scene.start,t);
  } finally {ctx=main;}
  ctx.save();
  try {
    const d=tr.direction || 'left', type=tr.type;
    if (type==='fade') {
      ctx.globalAlpha*=u;
      ctx.drawImage(group,0,0);
    } else if (type==='wipe') {
      ctx.beginPath();
      if (d==='left') ctx.rect(0,0,W*u,H);
      else if (d==='right') ctx.rect(W*(1-u),0,W*u,H);
      else if (d==='up') ctx.rect(0,0,W,H*u);
      else ctx.rect(0,H*(1-u),W,H*u);
      ctx.clip();
      ctx.drawImage(group,0,0);
    } else {
      ctx.translate(d==='left'?W*(1-u):d==='right'?-W*(1-u):0,
        d==='up'?H*(1-u):d==='down'?-H*(1-u):0);
      ctx.drawImage(group,0,0);
    }
  } finally {ctx.restore();}
}
window.render = async t => {
  ctx.clearRect(0,0,W,H);
  if (!cfg.transparent) {ctx.fillStyle=theme.bg; ctx.fillRect(0,0,W,H);}
  for (const plan of scenePlan(timeline.scenes || [],t,cfg.fps)) {
    const {scene,lt,entering,previous,previousLT,u}=plan;
    if (entering) {
      if (previous) await renderSceneContent(previous,previousLT,previous.start+previousLT);
      await composeEntering(scene,t,scene.transition,u);
    } else await renderSceneContent(scene,lt,t);
  }
  captions(t);
};
await document.fonts.ready;
await window.render(0);
window.__ready = true;

}
