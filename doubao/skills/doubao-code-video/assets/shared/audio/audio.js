// Shared implementations; each region preserves its original lexical scope.


// region audio
const part_0 = (() => {

// Offline event sound synthesis. No live audio clock and no browser dependencies.
const finite = v => typeof v === 'number' && Number.isFinite(v);
const positive = v => finite(v) && v > 0;
const types = new Set(['click','impact','whoosh','chime','pulse','bed','tone']);
const hash = text => {let h=2166136261;for(const c of String(text)) h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0;};
const random = seed => {let s=seed>>>0;return ()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296*2-1;};};
function resolveSoundCues(cues, events, fps) {
  if (!positive(fps) || !Array.isArray(cues) || !Array.isArray(events)) throw new TypeError('Cues/events arrays and positive fps required');
  const map = new Map();
  for (const e of events) {
    if (!e || typeof e.id!=='string' || !e.id || map.has(e.id) || !Number.isSafeInteger(e.frame) || e.frame<0) throw new TypeError('Event needs unique id and nonnegative integer frame');
    map.set(e.id,e.frame);
  }
  return cues.map(c => {
    if (!c || typeof c.id!=='string' || !c.id) throw new TypeError('Sound cue needs id');
    if (c.eventId!==undefined && (c.frame!==undefined || c.time!==undefined)) throw new TypeError('Choose eventId, frame or time');
    let time;
    if (c.eventId!==undefined) {
      if (!map.has(c.eventId)) throw new TypeError(`Missing visual event ${c.eventId}`);
      time=map.get(c.eventId)/fps;
    } else if (c.frame!==undefined) {
      if (!Number.isSafeInteger(c.frame) || c.frame<0 || c.time!==undefined) throw new TypeError('Frame must be a nonnegative integer, without time');
      time=c.frame/fps;
    } else time=c.time;
    const offset=c.offset??0;
    if (!finite(time) || !finite(offset) || time+offset<0) throw new TypeError('Sound start must be finite and nonnegative');
    return {...c,time:time+offset};
  });
}
function synthesize(cues,options={}) {
  const {duration,sampleRate=48000,seed=731,peak,boundaryFade=0}=options;
  if(options.objects!==undefined)throw new TypeError('objects require design; basic synth uses authored cues');
  if (!positive(duration) || !Number.isInteger(sampleRate) || sampleRate<8000 || sampleRate>192000 || !Number.isSafeInteger(seed) || (peak!==undefined&&(!positive(peak)||peak>1)) || !finite(boundaryFade) || boundaryFade<0 || boundaryFade>duration) throw new TypeError('Invalid synthesis config');
  const n=Math.round(duration*sampleRate);
  if (n<1 || n>sampleRate*600) throw new RangeError('Synthesis supports up to 600 seconds per chunk');
  const channels=[new Float32Array(n),new Float32Array(n)], ids=new Set();
  for (const c of cues) {
    if (!c || !types.has(c.type) || typeof c.id!=='string' || !c.id || ids.has(c.id)) throw new TypeError('Unknown type or duplicate/missing sound id');
    if(c.sourceAnchor!==undefined||c.treatment!==undefined||c.profile!==undefined)throw new TypeError('sourceAnchor/treatment/profile require design (or prepare a source file for mix); basic synth does not apply them');
    ids.add(c.id);
    // Algorithms are explicit sound-design primitives, not a material/genre palette.
    // Missing decisions must not silently reproduce the same stock electronic sound.
    const dur=c.duration, f0=c.f0, f1=c.f1??f0, gain=c.gain, pan=c.pan??0;
    if (!finite(c.time) || c.time<0 || c.time>=duration || !positive(dur) || !positive(f0) || !positive(f1) || Math.max(f0,f1)>sampleRate*.4 || !finite(gain) || gain<0 || !finite(pan) || Math.abs(pan)>1) throw new TypeError(`Invalid cue ${c.id}: explicit duration/f0/gain, valid time/frequency/pan required`);
    const attack=c.attack??Math.min(.005,dur*.12), release=c.release??Math.min(.015,dur*.2), q=c.q??.7;
    if (![attack,release].every(v=>finite(v)&&v>=0&&v<=dur) || !finite(q) || q<.05 || q>30) throw new TypeError(`Invalid envelope/filter ${c.id}`);
    const partials=c.partials;
    if(c.type==='tone' && (!Array.isArray(partials)||!partials.length||partials.some(p=>!p||!positive(p.ratio)||!finite(p.gain)||p.gain<0||!finite(p.decay??0)||(p.decay??0)<0||p.ratio*Math.max(f0,f1)>=sampleRate*.45))) throw new TypeError(`Tone needs finite, non-aliasing partials: ${c.id}`);
    const rng=random(hash(c.id)^seed), start=Math.round(c.time*sampleRate), len=Math.max(2,Math.round(dur*sampleRate));
    const pl=Math.cos((pan+1)*Math.PI/4), pr=Math.sin((pan+1)*Math.PI/4);
    const k=Math.log(f1/f0)/dur;
    let low=0,x1=0,x2=0,y1=0,y2=0;
    for (let j=0;j<len && start+j<n;j++) {
      const t=j/sampleRate, u=j/(len-1);
      const env=Math.min(1,attack?t/attack:1,release?(len-1-j)/sampleRate/release:1);
      const phase=2*Math.PI*(Math.abs(k)<1e-8 ? f0*t : f0*Math.expm1(k*t)/k);
      const noise=rng(); low+=.12*(noise-low);
      let wave;
      if(c.type==='whoosh') {
        // Time-varying constant-peak bandpass: f0/f1 control the noise spectrum,
        // rather than an unused oscillator phase. State resets per cue for seeking.
        const w=2*Math.PI*f0*Math.exp(k*t)/sampleRate, alpha=Math.sin(w)/(2*q), a0=1+alpha;
        const filtered=(alpha*noise-alpha*x2+2*Math.cos(w)*y1-(1-alpha)*y2)/a0;
        x2=x1;x1=noise;y2=y1;y1=filtered;
        wave=filtered*Math.sin(Math.PI*u)*.7;
      }
      else if(c.type==='tone') wave=partials.reduce((sum,p)=>sum+p.gain*Math.sin(phase*p.ratio)*Math.exp(-(p.decay??0)*t),0);
      else if(c.type==='impact') wave=(Math.sin(phase)*.8+low*.4)*Math.exp(-u*6);
      else if(c.type==='click') wave=(Math.sin(phase)+(Math.max(f0,f1)*2<sampleRate*.45?.18*Math.sin(phase*2):0))*Math.exp(-u*7);
      else if(c.type==='chime') wave=(Math.sin(phase)+(Math.max(f0,f1)*2<sampleRate*.45?.22*Math.sin(phase*2):0)+(Math.max(f0,f1)*3<sampleRate*.45?.12*Math.sin(phase*3):0))*Math.exp(-u*4);
      else if(c.type==='bed') wave=(Math.sin(phase)*.35+low*.3);
      else wave=Math.sin(phase)*Math.exp(-u*5);
      // Film-boundary fades are authored decisions, separate from cue envelopes.
      const tail=boundaryFade?Math.min(1,(n-1-start-j)/(sampleRate*boundaryFade)):1;
      const value=wave*Math.max(0,env)*Math.max(0,tail)*gain;
      channels[0][start+j]+=value*pl; channels[1][start+j]+=value*pr;
    }
  }
  let max;
  if(peak!==undefined){max=0;for(const ch of channels)for(const v of ch)max=Math.max(max,Math.abs(v));}
  // Preserve authored gain unless the caller explicitly requests attenuation.
  const attenuation=peak!==undefined&&max>peak?peak/max:1;
  if(attenuation<1) for(const ch of channels) for(let i=0;i<n;i++) ch[i]*=attenuation;
  return {channels,sampleRate,duration:n/sampleRate,peak:max===undefined?undefined:max*attenuation,attenuation};
}
function encodeWav({channels,sampleRate}) {
  if (!Array.isArray(channels) || ![1,2].includes(channels.length) || !Number.isInteger(sampleRate) || sampleRate<=0 || !channels[0]?.length || channels.some(c=>c.length!==channels[0].length)) throw new TypeError('Equal nonempty mono/stereo PCM channels required');
  const frames=channels[0].length, dataSize=frames*channels.length*2;
  if(dataSize>0xffffffff-36) throw new RangeError('WAV too large');
  const out=new Uint8Array(44+dataSize), v=new DataView(out.buffer);
  const str=(i,s)=>{for(let j=0;j<s.length;j++)v.setUint8(i+j,s.charCodeAt(j));};
  str(0,'RIFF');v.setUint32(4,36+dataSize,true);str(8,'WAVE');str(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,channels.length,true);v.setUint32(24,sampleRate,true);v.setUint32(28,sampleRate*channels.length*2,true);v.setUint16(32,channels.length*2,true);v.setUint16(34,16,true);str(36,'data');v.setUint32(40,dataSize,true);
  for(let i=0;i<frames;i++) for(let c=0;c<channels.length;c++) {
    const x=channels[c][i];if(!finite(x))throw new TypeError('Nonfinite sample');
    if(Math.abs(x)>1)throw new RangeError('PCM overload: lower cue gains or explicitly choose synthesize peak; samples are not silently clipped');
    v.setInt16(44+(i*channels.length+c)*2,Math.round(x*(x<0?32768:32767)),true);
  }
  return out;
}
return {resolveSoundCues,synthesize,encodeWav};
})();
// endregion

// region audio-placement
const part_1 = (() => {

// File attack alignment. Source seconds stay independent of video frames.
const finite=v=>typeof v==='number'&&Number.isFinite(v);
function resolveAudioPlacement(track,timeline){
  const anchored=track.eventId!==undefined;
  if(!anchored){
    if(track.sourceAnchor!==undefined||track.eventOffset!==undefined)throw Error(`Track ${track.id}: sourceAnchor/eventOffset require eventId`);
    return {...track};
  }
  if(track.start!==undefined)throw Error(`Track ${track.id}: choose start or eventId`);
  if(!timeline||!finite(timeline.fps)||timeline.fps<=0||!Array.isArray(timeline.events))throw Error('Event-anchored audio requires --timeline with fps/events');
  const ids=new Set();
  for(const e of timeline.events){
    if(!e||typeof e.id!=='string'||!e.id||ids.has(e.id)||!Number.isSafeInteger(e.frame)||e.frame<0)throw Error('Timeline events need unique ids and nonnegative integer frames');
    ids.add(e.id);
  }
  const event=timeline.events.find(e=>e.id===track.eventId);
  if(!event)throw Error(`Missing visual event ${track.eventId}`);
  const anchor=track.sourceAnchor,trim=track.trimStart??0,offset=track.eventOffset??0;
  if(!finite(anchor)||anchor<0||!finite(trim)||trim<0||anchor<trim||!finite(offset))throw Error(`Track ${track.id}: sourceAnchor is a measured source-file time, at or after trimStart`);
  if(track.trimDuration!==undefined&&(!finite(track.trimDuration)||track.trimDuration<=0||anchor>=trim+track.trimDuration))throw Error(`Track ${track.id}: sourceAnchor must lie inside trimDuration`);
  const target=event.frame/timeline.fps+offset;
  if(target<0)throw Error(`Track ${track.id}: attack before film start`);
  const requestedStart=target-(anchor-trim),crop=Math.max(0,-requestedStart);
  // A pre-roll may start before frame zero; trim its prefix without moving the attack.
  // Source-local automation requires reauthoring after that trim, rather than silently shifting it.
  if(crop&&track.gainEnvelope!==undefined)throw Error(`Track ${track.id}: front crop changes gainEnvelope; prepare the source/envelope explicitly`);
  return {...track,start:Math.max(0,requestedStart),trimStart:trim+crop,
    ...(track.trimDuration===undefined?{}:{trimDuration:track.trimDuration-crop}),
    resolvedAttack:target,frontCrop:crop};
}
return {resolveAudioPlacement};
})();
// endregion

// region template-sounds
const part_2 = (() => {

// Optional project-authored procedural layers. Event names alone choose no sound.
function templateSoundCues(events,{fps,duration,soundMap}={}){
  if(!Array.isArray(events)||!Number.isFinite(fps)||fps<=0||!Number.isFinite(duration)||duration<=0)throw Error('Events/fps/duration required');
  if(!soundMap||typeof soundMap!=='object'||Array.isArray(soundMap))throw Error('An explicit project soundMap is required; no stock palette is supplied');
  return events.flatMap((e,i)=>{
    const layers=Object.hasOwn(soundMap,e.type)?soundMap[e.type]:undefined;
    if(!Array.isArray(layers)||!Number.isFinite(e.t)||e.t<0||e.t>=duration)throw Error('Unmapped/invalid source event '+JSON.stringify(e));
    // Authored source g/d/p are only hints, not instructions to rescale new audio.
    return layers.map((part,j)=>{
      if(!part||typeof part.type!=='string'||!Number.isFinite(part.duration)||part.duration<=0||!Number.isFinite(part.f0)||part.f0<=0||!Number.isFinite(part.gain)||part.gain<0||!Number.isFinite(part.offset??0))throw Error('Explicit duration/f0/gain and finite signed offset required for '+e.type);
      const {offset=0,...settings}=part;
      const time=e.t+offset;
      if(time<0||time>=duration)throw Error('Project sound layer starts outside film: '+e.type+'; author an in-range start or a trimmed source instead of clamping the attack');
      return {...settings,id:`unit-${i}-${j}`,sourceEventId:`unit-${i}`,sourceType:e.type,time};
    });
  });
}
return {templateSoundCues};
})();
// endregion

export const resolveSoundCues = part_0.resolveSoundCues;
export const synthesize = part_0.synthesize;
export const encodeWav = part_0.encodeWav;
export const resolveAudioPlacement = part_1.resolveAudioPlacement;
export const templateSoundCues = part_2.templateSoundCues;
