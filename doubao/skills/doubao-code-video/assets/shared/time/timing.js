// Shared implementations; each region preserves its original lexical scope.


// region motion
const part_0 = (() => {

// Original helpers: states depend only on time and stable object IDs.
const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const lerp=(a,b,p)=>a+(b-a)*p;
const smooth=x=>{x=clamp(x);return x*x*(3-2*x)};
const outCubic=x=>1-(1-clamp(x))**3;
const progress=(t,start,duration)=>clamp((t-start)/duration);
function rand(id,seed=731){let x=Math.imul((id|0)^seed,0x45d9f3b);x=Math.imul(x^(x>>>16),0x45d9f3b);return ((x^(x>>>16))>>>0)/4294967296;}
const exposure=(t,drawFPS=12)=>Math.floor(t*drawFPS)/drawFPS;
function spring(t,zeta=.62,omega=14){if(t<=0)return 0;const wd=omega*Math.sqrt(1-zeta*zeta);return 1-Math.exp(-zeta*omega*t)*(Math.cos(wd*t)+zeta*omega/wd*Math.sin(wd*t));}
const glyphs=text=>[...new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(text)].map(x=>x.segment);
function imageRect(iw,ih,bw,bh,fit='contain'){const k=fit==='cover'?Math.max(bw/iw,bh/ih):Math.min(bw/iw,bh/ih);return {x:(bw-iw*k)/2,y:(bh-ih*k)/2,w:iw*k,h:ih*k};}
function fitText(ctx,text,maxWidth,maxSize,minSize=20){
  if(![maxWidth,maxSize,minSize].every(Number.isFinite)||maxWidth<=0||minSize<=0||maxSize<minSize)throw new TypeError('Positive width and valid font range required');
  const original=ctx.font;
  if(!/\b[\d.]+px\b/.test(original))throw new TypeError('fitText requires a pixel font size');
  const set=n=>{ctx.font=original.replace(/\b[\d.]+px\b/,`${n}px`);};
  let lo=minSize,hi=maxSize;set(lo);
  if(ctx.measureText(text).width>maxWidth){ctx.font=original;throw new RangeError('Text needs line wrapping');}
  for(let i=0;i<18;i++){const n=(hi+lo)/2;set(n);if(ctx.measureText(text).width<=maxWidth)lo=n;else hi=n;}
  set(lo);return lo;
}
async function fontReady(name,url){const f=new FontFace(name,`url(${url})`);await f.load();document.fonts.add(f);await document.fonts.ready;return name;}
function pathPoint(points,p){const lengths=[0];for(let i=1;i<points.length;i++)lengths.push(lengths.at(-1)+Math.hypot(points[i][0]-points[i-1][0],points[i][1]-points[i-1][1]));const target=clamp(p)*lengths.at(-1);let i=1;while(i<lengths.length-1&&lengths[i]<target)i++;const q=(target-lengths[i-1])/(lengths[i]-lengths[i-1]||1);return points[i-1].map((v,k)=>lerp(v,points[i][k],q));}
return {clamp,lerp,smooth,outCubic,progress,rand,exposure,spring,glyphs,imageRect,fitText,fontReady,pathPoint};
})();
// endregion

// region keyframes
const part_1 = (() => {

// Absolute-frame tracks. Compile once; sample independently of render order.
const finite = value => typeof value === 'number' && Number.isFinite(value);
const copy = value => Array.isArray(value) ? value.slice() : value;

function cubicBezier(x1, y1, x2, y2) {
  if (![x1, y1, x2, y2].every(finite) || x1 < 0 || x1 > 1 || x2 < 0 || x2 > 1)
    throw new TypeError('Bezier controls must be finite; x controls must be in [0,1]');
  const at = (s, a, b) => 3 * (1 - s) ** 2 * s * a + 3 * (1 - s) * s ** 2 * b + s ** 3;
  return u => {
    if (!finite(u)) throw new TypeError('Bezier input must be finite');
    if (u <= 0) return 0;
    if (u >= 1) return 1;
    let lo = 0, hi = 1;
    for (let i = 0; i < 36; i++) {
      const mid = (lo + hi) / 2;
      if (at(mid, x1, x2) < u) lo = mid; else hi = mid;
    }
    return at((lo + hi) / 2, y1, y2);
  };
}

function compileTrack(keyframes) {
  if (!Array.isArray(keyframes) || !keyframes.length)
    throw new TypeError('Track needs at least one keyframe');
  const vector = Array.isArray(keyframes[0]?.value);
  const width = vector ? keyframes[0].value.length : 0;
  if (vector && !width) throw new TypeError('Vector value must not be empty');
  const curves = {
    linear: u => u,
    smooth: u => u * u * (3 - 2 * u),
    hold: () => 0
  };
  const nodes = Array.from(keyframes, (node, i) => {
    if (!node || !Number.isSafeInteger(node.frame) || (i && node.frame <= keyframes[i - 1].frame))
      throw new TypeError('Keyframes must have strictly increasing safe integer frames');
    const valid = vector
      ? Array.isArray(node.value) && node.value.length === width && Array.from(node.value).every(finite)
      : finite(node.value);
    if (!valid) throw new TypeError('Values must be finite scalars or matching finite vectors');
    const ease = node.ease ?? 'linear';
    const curve = typeof ease === 'function' ? ease : Object.hasOwn(curves, ease) ? curves[ease] : null;
    if (!curve) throw new TypeError('Unknown track easing');
    return {frame: node.frame, value: copy(node.value), curve};
  });
  return frame => {
    if (!finite(frame)) throw new TypeError('Sample frame must be finite');
    if (frame <= nodes[0].frame) return copy(nodes[0].value);
    if (frame >= nodes.at(-1).frame) return copy(nodes.at(-1).value);
    let lo = 0, hi = nodes.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (nodes[mid].frame <= frame) lo = mid; else hi = mid;
    }
    const a = nodes[lo], b = nodes[hi];
    if (frame === a.frame) return copy(a.value);
    const u = a.curve((frame - a.frame) / (b.frame - a.frame));
    if (!finite(u)) throw new TypeError('Custom easing must return a finite number');
    return vector
      ? a.value.map((value, i) => value + (b.value[i] - value) * u)
      : a.value + (b.value - a.value) * u;
  };
}


// C1 Hermite track. Missing interior tangents continue motion where component
// slopes agree; endpoints, plateaus and reversals stop. Explicit velocities win.
// Units are value/frame, NOT value/second. This is not a path/physics solver.
function compileMotionTrack(keyframes, {tangents = 'auto'} = {}) {
  if (!['auto','stop'].includes(tangents))
    throw new TypeError('Motion tangents must be auto or stop');
  if (!Array.isArray(keyframes) || keyframes.length < 2)
    throw new TypeError('Motion track needs at least two nodes');
  const vector=Array.isArray(keyframes[0]?.value), width=vector?keyframes[0].value.length:1;
  if (!width) throw new TypeError('Nonempty motion value required');
  const unpack=v=>vector?v:[v];
  const nodes=Array.from(keyframes,(k,i)=>{
    if (!k || !Number.isSafeInteger(k.frame) || i && k.frame<=keyframes[i-1].frame)
      throw new TypeError('Motion frames must be strictly increasing safe integers');
    const v=unpack(k.value), d=k.velocity===undefined?null:unpack(k.velocity);
    if (Array.isArray(k.value)!==vector || v.length!==width || !Array.from(v).every(finite) ||
        (k.velocity!==undefined && (!Array.isArray(d) || Array.isArray(k.velocity)!==vector || d.length!==width || !Array.from(d).every(finite))))
      throw new TypeError('Motion values and velocities must be matching finite scalars/vectors');
    return {frame:k.frame,v:[...v],d:d?[...d]:null};
  });
  // Shape-preserving weighted harmonic mean (per component). Only inferred
  // tangents are limited; authored velocities may intentionally overshoot.
  for (let i=0;i<nodes.length;i++) {
    const k=nodes[i];
    if (k.d) continue;
    k.d=Array(width).fill(0);
    if (tangents==='stop' || i===0 || i===nodes.length-1) continue;
    const a=nodes[i-1],b=nodes[i+1],h0=k.frame-a.frame,h1=b.frame-k.frame;
    k.d=k.v.map((v,j)=>{
      const s0=(v-a.v[j])/h0,s1=(b.v[j]-v)/h1;
      if (!s0 || !s1 || Math.sign(s0)!==Math.sign(s1)) return 0;
      const w0=2*h1+h0,w1=h1+2*h0;
      return (w0+w1)/(w0/s0+w1/s1);
    });
  }
  const pack=v=>vector?v:v[0];
  return frame=>{
    if (!finite(frame)) throw new TypeError('Motion sample must be finite');
    if (frame<nodes[0].frame || frame>nodes.at(-1).frame) {
      const k=frame<nodes[0].frame?nodes[0]:nodes.at(-1);
      return {value:pack([...k.v]),velocity:pack(Array(width).fill(0))};
    }
    let lo=0,hi=nodes.length-1;
    while(hi-lo>1){const m=(lo+hi)>>1;if(nodes[m].frame<=frame)lo=m;else hi=m;}
    const a=nodes[lo],b=nodes[hi],h=b.frame-a.frame,u=(frame-a.frame)/h,u2=u*u,u3=u2*u;
    return {
      value:pack(a.v.map((v,i)=>(2*u3-3*u2+1)*v+(u3-2*u2+u)*h*a.d[i]+(-2*u3+3*u2)*b.v[i]+(u3-u2)*h*b.d[i])),
      velocity:pack(a.v.map((v,i)=>(6*u2-6*u)*v/h+(3*u2-4*u+1)*a.d[i]+(-6*u2+6*u)*b.v[i]/h+(3*u2-2*u)*b.d[i]))
    };
  };
}

// Retargetable, time-invariant spring. Nodes change the TARGET, not the current
// position. Superposed step responses preserve position AND velocity on a new
// target, including during an unfinished move. No mutable simulation history.
// frequency is natural frequency in Hz; returned velocity is value/frame.
function compileSpringTrack(keyframes, {fps, frequency, damping} = {}) {
  if (![fps, frequency, damping].every(v => finite(v) && v > 0))
    throw new TypeError('Spring needs explicit positive finite fps, frequency (Hz), and damping ratio');
  // Reuse the value/frame validation and defensive copying of compileTrack.
  if (!Array.isArray(keyframes) || !keyframes.length)
    throw new TypeError('Spring needs at least one initial-rest node');
  if (keyframes.some(k => k && (k.ease !== undefined || k.velocity !== undefined)))
    throw new TypeError('Spring nodes set targets; ease and velocity are not supported');
  const validate = compileTrack(keyframes);
  const vector = Array.isArray(keyframes[0].value);
  const nodes = keyframes.map(k => ({frame: k.frame, value: validate(k.frame)}));
  const unpack = v => vector ? v : [v];
  const initial = unpack(nodes[0].value);
  const pack = v => vector ? v : v[0];
  const changes = nodes.slice(1).map((k, i) => {
    const delta = unpack(k.value).map((v, j) => v - unpack(nodes[i].value)[j]);
    if (!delta.every(finite)) throw new TypeError('Spring target differences overflow');
    return {frame: k.frame, delta};
  });
  const omega = 2 * Math.PI * frequency;
  const critical = Math.abs(damping - 1) < 1e-8;
  const decayRate = damping * omega;
  const root = damping < 1 ? Math.sqrt(1 - damping * damping)
    : Math.sqrt(damping - 1) * Math.sqrt(damping + 1);
  const fast = damping > 1 && !critical ? omega * (damping + root) : omega;
  const slow = damping > 1 && !critical ? omega / (damping + root) : omega;
  if (![omega, decayRate, fast, slow].every(v => finite(v) && v > 0))
    throw new TypeError('Spring parameters exceed the supported numeric range');
  const response = t => {
    if (t <= 0) return [0, 0];
    if (critical) {
      const x = omega * t, e = Math.exp(-x);
      return e === 0 ? [1, 0] : [1 - e * (1 + x), omega * x * e];
    }
    if (damping < 1) {
      const e = Math.exp(-decayRate * t);
      if (e === 0) return [1, 0];
      const phase = omega * root * t;
      return [1 - e * (Math.cos(phase) + damping / root * Math.sin(phase)),
        omega / root * e * Math.sin(phase)];
    }
    const a = Math.exp(-slow * t), b = Math.exp(-fast * t), r = slow / fast;
    return [1 - (a - r * b) / (1 - r), slow * (a - b) / (1 - r)];
  };
  return frame => {
    if (!finite(frame)) throw new TypeError('Spring sample must be finite');
    const value = [...initial], velocity = Array(initial.length).fill(0);
    for (const change of changes) {
      if (frame <= change.frame) break;
      const [amount, speed] = response((frame - change.frame) / fps);
      change.delta.forEach((d, j) => {
        value[j] += d * amount;
        velocity[j] += d * (speed / fps);
      });
    }
    if (!value.every(finite) || !velocity.every(finite))
      throw new RangeError('Spring sample overflow');
    return {value: pack(value), velocity: pack(velocity)};
  };
}
return {cubicBezier,compileTrack,compileMotionTrack,compileSpringTrack};
})();
// endregion

// region event-time-map
const part_2 = (() => {

// Source seconds <-> output integer frames. No real-time clock or mutable cursor.
function createEventTimeMap({fps,anchors,windows=[]}) {
  if(!Number.isFinite(fps)||fps<=0||!Array.isArray(anchors)||anchors.length<2)throw Error('Positive fps and at least two anchors required');
  const points=anchors.map(a=>({...a}));
  for(let i=0;i<points.length;i++){
    const a=points[i],b=points[i-1];
    if(!Number.isFinite(a.sourceTime)||!Number.isSafeInteger(a.outputFrame)||a.outputFrame<0||
       (b&&(a.sourceTime<=b.sourceTime||a.outputFrame<=b.outputFrame)))throw Error('Source times and integer output frames must increase strictly');
  }
  if(points[0].outputFrame!==0)throw Error('First output frame must be zero');
  function interpolate(value,key,outKey){
    if(!Number.isFinite(value))throw Error('Finite sample required');
    value=Math.max(points[0][key],Math.min(points.at(-1)[key],value));
    let i=1;while(i<points.length-1&&points[i][key]<value)i++;
    const a=points[i-1],b=points[i],p=(value-a[key])/(b[key]-a[key]);
    return a[outKey]+p*(b[outKey]-a[outKey]);
  }
  const sourceAtFrame=frame=>interpolate(frame,'outputFrame','sourceTime');
  const frameAtSource=time=>interpolate(time,'sourceTime','outputFrame');
  for(const w of windows){
    if(!Number.isFinite(w.start)||!Number.isFinite(w.end)||w.end<=w.start||w.start<points[0].sourceTime||w.end>points.at(-1).sourceTime)throw Error('Window outside source range');
    const span=frameAtSource(w.end)-frameAtSource(w.start);
    if(w.minFrames!==undefined&&(!Number.isSafeInteger(w.minFrames)||w.minFrames<1||span+1e-7<w.minFrames))throw Error('Reading/action window compressed: '+(w.id||''));
    if(w.maxSpeed!==undefined){
      if(!Number.isFinite(w.maxSpeed)||w.maxSpeed<=0)throw Error('Positive maxSpeed required');
      for(let i=1;i<points.length;i++){
        const a=points[i-1],b=points[i];
        if(a.sourceTime<w.end&&b.sourceTime>w.start&&(b.sourceTime-a.sourceTime)*fps/(b.outputFrame-a.outputFrame)>w.maxSpeed+1e-7)throw Error('Action segment too fast: '+(w.id||''));
      }
    }
  }
  return {sourceAtFrame,frameAtSource,totalFrames:points.at(-1).outputFrame,duration:points.at(-1).outputFrame/fps,anchors:points};
}
return {createEventTimeMap};
})();
// endregion

// region preset-timing
const part_3 = (() => {

// Timing belongs to an explicitly selected timeline preset, never to a whole film.
const finite = n => typeof n === 'number' && Number.isFinite(n);
function titleChunks(line) {
  if (typeof line !== 'string') throw new TypeError('Title lines must be strings');
  if ((/[A-Za-z]/.test(line) && !/[\u4e00-\u9fff]/.test(line)) || /\s/.test(line)) return line.split(/\s+/).filter(Boolean);
  // Split Unicode code points, keeping surrogate pairs together.
  const chars = Array.from(line), chunks = [];
  for (let i=0; i<chars.length; i+=3) chunks.push(chars.slice(i,i+3).join(''));
  return chunks;
}
const lines = value => value == null ? [] : Array.isArray(value) ? value : [value];
function presetTiming(scene, fps) {
  const D=scene.end-scene.start, kind=scene.preset??'none';
  if (!finite(D)||D<=0||!finite(fps)||fps<=0) throw new TypeError('Positive scene duration and fps required');
  const presets = {
    none:{},
    graph:{start:0,duration:D*.14,stagger:D*.24,travelStart:0,travelDuration:D*.78},
    morph:{start:0,duration:D*.72},
    bars:{start:0,duration:D*.65,stagger:D*.08},
    title:{start:.08,duration:.28,lineStagger:.18,chunkStagger:.07,subtitleStart:.55,subtitleStagger:.12,subtitleDuration:.3},
  };
  if (!Object.hasOwn(presets,kind)) throw new Error(`Unknown timeline preset: ${kind}`);
  const defaults=presets[kind];
  const overrides=scene.presetTiming===undefined?{}:scene.presetTiming;
  if (!overrides||typeof overrides!=='object'||Array.isArray(overrides)) throw new TypeError('presetTiming must be an object');
  for (const [key,value] of Object.entries(overrides)) {
    if (!Object.hasOwn(defaults,key)||!finite(value)||value<0||(/Duration$|^duration$/.test(key)&&value===0))
      throw new TypeError(`Invalid ${kind} presetTiming.${key}`);
  }
  const timing={...defaults,...overrides};
  let complete=0;
  if (kind==='graph') {
    if (!Array.isArray(scene.labels)||scene.labels.length!==3||scene.labels.some(s=>typeof s!=='string'||!s.trim()))
      throw new Error('The selected three-node graph preset requires three project-authored labels');
    complete=Math.max(timing.start+2*timing.stagger+timing.duration,timing.travelStart+timing.travelDuration);
  } else if (kind==='bars') {
    if (!Array.isArray(scene.data)||!scene.data.length||scene.data.some(d=>!d||typeof d.label!=='string'||!finite(d.value)))
      throw new Error('bars needs labels and finite values');
    complete=timing.start+(scene.data.length-1)*timing.stagger+timing.duration;
  } else if (kind==='morph') complete=timing.start+timing.duration;
  else if (kind==='title') {
    lines(scene.headline).forEach((line,i)=>{
      const count=titleChunks(line).length;
      if (count) complete=Math.max(complete,timing.start+i*timing.lineStagger+(count-1)*timing.chunkStagger+timing.duration);
    });
    lines(scene.subtitle).forEach((line,i)=>{
      if(typeof line!=='string')throw new TypeError('Subtitle lines must be strings');
      if(line)complete=Math.max(complete,timing.subtitleStart+i*timing.subtitleStagger+timing.subtitleDuration);
    });
  }
  // The endpoint is excluded: completion must be visible in a real output frame.
  const lastFrameTime=(Math.ceil(scene.end*fps-1e-9)-1)/fps-scene.start;
  if (complete>lastFrameTime+1e-9) throw new RangeError(`Scene ${scene.id}: ${kind} preset animation exceeds the last output frame; adapt presetTiming, content or shot length`);
  return timing;
}
return {titleChunks,presetTiming};
})();
// endregion

// region scene-time
const part_4 = (() => {
const presetTiming = part_3.presetTiming;
// Common timeline semantics for Canvas and Remotion; array order is compositing order.

function framePosition(time,fps) {
  if(!Number.isFinite(time)||!Number.isFinite(fps)||fps<=0)throw new TypeError('Finite time and positive fps required');
  const value=time*fps,nearest=Math.round(value);
  // Snap only floating-point roundoff at an integer boundary, not genuine
  // sub-frame trims. For example (123 / 30) * 30 is slightly below 123.
  return Math.abs(value-nearest)<=8*Number.EPSILON*Math.max(1,Math.abs(value))?nearest:value;
}
const frameAtTime=(time,fps)=>Math.floor(framePosition(time,fps));
function transitionTiming(scene) {
  const tr=scene.transition;
  if (tr==null) return null;
  if (!tr||typeof tr!=='object'||Array.isArray(tr)||!['fade','wipe','slide'].includes(tr.type))
    throw new TypeError(`Scene ${scene.id}: choose transition.type explicitly; omit transition for a cut`);
  const duration=tr.duration === undefined ? .4 : tr.duration;
  const ease=tr.ease===undefined?'out':tr.ease;
  if(Object.keys(tr).some(k=>!['type','duration','ease','direction'].includes(k)))throw new TypeError(`Scene ${scene.id}: unsupported transition field`);
  if (!Number.isFinite(duration)||duration<=0||duration>scene.end-scene.start) throw new RangeError(`Scene ${scene.id}: invalid transition.duration`);
  if (!['linear','smooth','out'].includes(ease)) throw new TypeError(`Scene ${scene.id}: invalid transition.ease`);
  if (tr.direction!==undefined&&!['left','right','up','down'].includes(tr.direction)) throw new TypeError(`Scene ${scene.id}: invalid transition.direction`);
  return {...tr,duration,ease};
}
function validateTimelineScenes(scenes,fps,engine) {
  if(!Array.isArray(scenes)||!scenes.length)throw new Error('Timeline mode needs authored scenes; no film is generated from missing configuration');
  for(const scene of scenes){
    presetTiming(scene,fps);
    const tr=transitionTiming(scene);
    if(engine==='remotion'&&tr&&!['fade','wipe','slide'].includes(tr.type))throw new Error(`Scene ${scene.id}: ${tr.type} requires a custom Remotion adapter`);
  }
}
function scenePlan(scenes, t, fps) {
  if (!Number.isFinite(t) || !Number.isFinite(fps) || fps <= 0) throw new TypeError('Finite time and positive fps required');
  const active = scenes.filter(s => s.start <= t && t < s.end);
  const activeSet = new Set(active);
  return active.map(scene => {
    const lt = t - scene.start, tr = transitionTiming(scene);
    const duration = tr?.duration ?? 1;
    const entering = !!tr && lt < duration;
    let previous = null;
    if (entering) {
      for (let i = scenes.indexOf(scene) - 1; i >= 0; i--) {
        if (scenes[i].start <= scene.start && scenes[i].end >= scene.start) {
          if (!activeSet.has(scenes[i])) previous = scenes[i];
          break;
        }
      }
    }
    const last = previous ? Math.max(0, (Math.ceil(framePosition(previous.end,fps)) - 1) / fps - previous.start) : 0;
    const p = Math.max(0, Math.min(1, lt / duration));
    const u=tr?.ease==='linear'?p:tr?.ease==='smooth'?p*p*(3-2*p):1-(1-p)**3;
    return {scene, lt, entering, previous, previousLT: last, rawU:p, u};
  });
}
return {frameAtTime,transitionTiming,validateTimelineScenes,scenePlan};
})();
// endregion

export const clamp = part_0.clamp;
export const lerp = part_0.lerp;
export const smooth = part_0.smooth;
export const outCubic = part_0.outCubic;
export const progress = part_0.progress;
export const rand = part_0.rand;
export const exposure = part_0.exposure;
export const spring = part_0.spring;
export const glyphs = part_0.glyphs;
export const imageRect = part_0.imageRect;
export const fitText = part_0.fitText;
export const fontReady = part_0.fontReady;
export const pathPoint = part_0.pathPoint;
export const cubicBezier = part_1.cubicBezier;
export const compileTrack = part_1.compileTrack;
export const compileMotionTrack = part_1.compileMotionTrack;
export const compileSpringTrack = part_1.compileSpringTrack;
export const createEventTimeMap = part_2.createEventTimeMap;
export const titleChunks = part_3.titleChunks;
export const presetTiming = part_3.presetTiming;
export const frameAtTime = part_4.frameAtTime;
export const transitionTiming = part_4.transitionTiming;
export const validateTimelineScenes = part_4.validateTimelineScenes;
export const scenePlan = part_4.scenePlan;

/** Starter-compatible easing. Always sample from the absolute frame clock. */
export function ease(u,type='smooth'){u=clamp(u);return type==='linear'?u:type==='out'?1-(1-u)**3:u*u*(3-2*u);}
/** Only persistent world layers: the incoming subject may still fade from zero. */
export function worldOpacity(alpha,floor=0.001){
 if(!Number.isFinite(alpha)||!Number.isFinite(floor)||floor<=0||floor>1)throw Error('worldOpacity requires finite alpha and 0 < floor <= 1');
 return Math.max(floor,clamp(alpha));
}
