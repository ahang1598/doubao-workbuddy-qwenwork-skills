// Project-authored sound objects, rendered offline through pinned open-source DSP.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {createRequire} from 'node:module';
import {spawnSync} from 'node:child_process';
import {resolveSoundCues} from './audio.js';
const root=path.dirname(fileURLToPath(import.meta.url));
const finite=v=>typeof v==='number'&&Number.isFinite(v);
const positive=v=>finite(v)&&v>0;
const hash=v=>createHash('sha256').update(v).digest();
const models={impact:['force','contact'],scrape:['grain','speed','force'],roll:['grain','speed','mass','depth'],crumple:['energy','rate','mass','fragmentation'],drop:['radius','depth','riseFactor'],flow:['avgRate','minRadius','maxRadius','minDepth','maxDepth'],wind:['speed'],motor:['rpm','load','coils','size','reson','gearRatio','harshness','rotorGain','gearGain','brushGain','airGain']};
const controlKeys={impact:['force'],scrape:['speed','force','activity'],roll:['speed','activity'],crumple:['activity'],drop:[],flow:['rate','activity'],wind:['speed','activity'],motor:['rpm','load','activity']};
// Optional authoring ranges only; synthesis uses the actual authored parameters.
export const SOUND_PROFILES={
  'soft-feedback':{backend:'web-audio',params:{},graph:{frequency:[70,1200],gain:.2,attack:.003,filterHz:2400}},
  'graphic-motion':{backend:'web-audio',params:{},graph:{frequency:[45,1800],gain:.4,attack:.006,filterHz:3200}},
  'soft-impact':{model:'impact',params:{contact:[.003,.018],force:[0,2]},modal:[[1800,1,.18],[4000,.15,.04],[6500,.04,.025],[Infinity,.015,.018]]},
  'resonant-impact':{model:'impact',params:{contact:[.0022,.012],force:[0,1.4]},modal:[[1800,.8,.3],[4000,.15,.1],[6500,.04,.04],[Infinity,.015,.025]]},
  'paper-friction':{model:'scrape',params:{grain:[0,.25],speed:[0,.35],force:[0,1]},modal:[[2500,.65,.012],[5000,.12,.004],[Infinity,.03,.002]]},
  'rolling':{model:'roll',params:{grain:[0,.25],speed:[0,.5],mass:[.001,.2],depth:[0,.002]},modal:[[1800,1,.12],[4000,.15,.025],[Infinity,.04,.012]]},
  'granular-paper':{model:'crumple',params:{energy:[0,1e-7],rate:[0,90],mass:[.0005,.01],fragmentation:[0,.8]},modal:[[1800,.5,.01],[4000,.4,.003],[Infinity,.1,.002]]},
  'liquid-drop':{model:'drop',params:{radius:[.001,.008],depth:[.2,.8],riseFactor:[0,.15]}},
  'liquid-flow':{model:'flow',params:{avgRate:[0,600],minRadius:[.0008,.003],maxRadius:[.001,.008],minDepth:[.1,.5],maxDepth:[.5,.9]}},
  'air-motion':{model:'wind',params:{speed:[0,.35]}},
  'small-motor':{model:'motor',params:{rpm:[0,2400],load:[0,.35],coils:[1,8],size:[.08,.3],reson:[0,.45],gearRatio:[1,4],harshness:[0,.2],rotorGain:[0,.16],gearGain:[0,.03],brushGain:[0,.08],airGain:[0,.1]}}
};
function checkCurves(controls={},model,duration){
  for(const [key,points] of Object.entries(controls)){
    if(!controlKeys[model].includes(key)||!Array.isArray(points)||points.length<2)throw Error('Unsupported or underspecified control '+key);
    let previous=-1;
    for(const point of points){
      if(!Array.isArray(point)||point.length!==2||!point.every(finite)||point[0]<0||point[0]>duration||point[0]<=previous||point[1]<0||(['activity','load'].includes(key)&&point[1]>1)||(model==='wind'&&point[1]>1)||(key==='rate'&&point[1]>100000))throw Error('Control points must have increasing local seconds and valid values: '+key);
      previous=point[0];
    }
    if(points[0][0]!==0||points.at(-1)[0]!==duration)throw Error('Control must explicitly cover the entire cue: '+key);
  }
}
function checkSDT(obj,c,sr){
  if(!Object.hasOwn(models,obj.model))throw Error('Unsupported SDT model '+obj.model+'; choose an available model or obtain a T2A/recorded source');
  const p=obj.params;
  if(!p||models[obj.model].some(k=>!finite(p[k])||p[k]<0)||Object.keys(p).some(k=>!models[obj.model].includes(k)))throw Error('Explicit supported SDT params required for '+obj.model);
  if(['impact','scrape','roll','crumple'].includes(obj.model)){
    if(!Array.isArray(obj.modes)||!obj.modes.length||obj.modes.length>64||obj.modes.some(m=>!positive(m.hz)||m.hz>=sr*.4||!positive(m.decay)||!positive(m.weight)||!positive(m.gain)))throw Error('Solid source needs non-aliasing modal hz/decay/weight/gain');
  }
  if(obj.model==='impact'&&(!positive(p.contact)||p.contact>c.duration))throw Error('Impact contact must fit its cue');
  if(['scrape','roll'].includes(obj.model)&&p.grain>1||obj.model==='crumple'&&(p.fragmentation>1||p.rate>sr)||obj.model==='wind'&&p.speed>1||obj.model==='motor'&&(p.load>1||p.coils<1||!Number.isInteger(p.coils)||!positive(p.size)||p.reson>1||p.harshness>1||['rotorGain','gearGain','brushGain','airGain'].some(k=>p[k]>1)))throw Error('SDT parameter outside its supported range');
  if(obj.model==='drop'&&(p.radius<.00015||p.radius>.15||p.depth>1||p.riseFactor>3))throw Error('Invalid bubble geometry');
  if(obj.model==='flow'&&(p.avgRate>100000||p.minRadius<.00015||p.maxRadius>.15||p.maxRadius<p.minRadius||p.minDepth>p.maxDepth||p.maxDepth>1))throw Error('Invalid flow geometry');
  checkCurves(c.controls,obj.model,c.duration);
}
function checkGraph(def,duration,sr){
  const layers=def?.layers??[def];
  if(!Array.isArray(layers)||!layers.length||layers.length>64)throw Error('Web Audio definition needs layers');
  const checkTree=v=>{if(typeof v==='number'&&!finite(v))throw Error('Nonfinite graph value');if(v&&typeof v==='object')for(const x of Object.values(v))checkTree(x);};
  checkTree(def);
  for(const l of layers){
    if(!l||!['sine','triangle','square','sawtooth','noise','wavetable'].includes(l.source?.type)||!finite(l.gain)||l.gain<0||!l.envelope)throw Error('Each offline layer needs a supported procedural source, explicit gain and envelope');
    const e=l.envelope;
    if(!['attack','decay','release'].every(k=>finite(e[k])&&e[k]>=0)||!finite(e.sustain)||e.sustain<0||e.sustain>1||!positive(e.attack+e.decay+e.release)||!finite(l.delay??0)||(l.delay??0)<0||(l.delay??0)+e.attack+e.decay+e.release>duration+1/sr)throw Error('Complete explicit ADSR and delay must fit the render window');
    if(l.source.type!=='noise'){
      const f=l.source.frequency;
      if(!(positive(f)&&f<sr*.4)&&!(positive(f?.start)&&positive(f?.end)&&Math.max(f.start,f.end)<sr*.4))throw Error('Source frequency outside supported band');
    }
    if(l.panner)throw Error('Use explicit stereo pan for offline video sounds');
    for(const f of l.filter?(Array.isArray(l.filter)?l.filter:[l.filter]):[])if(f.Q!==undefined)throw Error('Layer filter uses resonance, not Q; treatment uses q');
    for(const effect of l.effects??[])if(effect.type==='convolver')throw Error('External convolution buffers are not bundled in this procedural route');
  }
  for(const effect of def.effects??[])if(effect.type==='convolver')throw Error('External convolution buffers are not bundled');
}
function checkTreatment(t,sr){
  if(!t||typeof t!=='object'||Array.isArray(t)||Object.keys(t).some(k=>k!=='filters')||!Array.isArray(t.filters)||t.filters.length>8)throw Error('treatment needs an explicit filters array (up to eight)');
  for(const f of t.filters){
    if(!f||!['lowpass','peaking','highshelf'].includes(f.type)||!positive(f.hz)||f.hz>=sr*.4||Object.keys(f).some(k=>!['type','hz','q','gainDb'].includes(k)))throw Error('Unsupported treatment filter or frequency');
    if(f.type!=='highshelf'&&(!positive(f.q)||f.q>20))throw Error('lowpass/peaking need explicit q in (0,20]');
    if(f.type==='highshelf'&&f.q!==undefined)throw Error('highshelf uses fixed monotonic shelf slope S=1; omit q');
    if(f.type!=='lowpass'&&(!finite(f.gainDb)||Math.abs(f.gainDb)>24)||f.type==='lowpass'&&f.gainDb!==undefined)throw Error('peaking/highshelf need explicit gainDb in [-24,24]; lowpass has no gainDb');
  }
}
export function applySoundTreatment(channels,treatment,sr){
  // RBJ/W3C Audio EQ Cookbook coefficients: https://www.w3.org/TR/audio-eq-cookbook/
  // Causal source-local processing; no lookahead, resampling or hidden normalization.
  checkTreatment(treatment,sr);
  const out=channels.map(ch=>Float32Array.from(ch));
  for(const f of treatment.filters){
    const w=2*Math.PI*f.hz/sr,c=Math.cos(w),s=Math.sin(w),A=10**((f.gainDb??0)/40);
    const alpha=f.type==='highshelf'?s/Math.SQRT2:s/(2*f.q);
    let b0,b1,b2,a0,a1,a2;
    if(f.type==='lowpass'){b0=(1-c)/2;b1=1-c;b2=b0;a0=1+alpha;a1=-2*c;a2=1-alpha;}
    else if(f.type==='peaking'){b0=1+alpha*A;b1=-2*c;b2=1-alpha*A;a0=1+alpha/A;a1=-2*c;a2=1-alpha/A;}
    else{const u=2*Math.sqrt(A)*alpha;b0=A*((A+1)+(A-1)*c+u);b1=-2*A*((A-1)+(A+1)*c);b2=A*((A+1)+(A-1)*c-u);a0=(A+1)-(A-1)*c+u;a1=2*((A-1)-(A+1)*c);a2=(A+1)-(A-1)*c-u;}
    b0/=a0;b1/=a0;b2/=a0;a1/=a0;a2/=a0;
    for(const ch of out){let x1=0,x2=0,y1=0,y2=0;for(let i=0;i<ch.length;i++){const x=ch[i],y=b0*x+b1*x1+b2*x2-a1*y1-a2*y2;if(!finite(y))throw Error('Nonfinite treatment output');ch[i]=y;x2=x1;x1=x;y2=y1;y1=y;}}
  }
  return out;
}
function run(command,args){
  const result=spawnSync(command,args,{encoding:'utf8',maxBuffer:4*1024*1024});
  if(result.error||result.status!==0)throw Error(`${command} failed: ${result.error?.message??result.stderr}`);
}
function nativeEngine(cache){
  const source=path.join(root,'vendor/sdt/sdt-source.c'),adapter=path.join(root,'sdt-render.c');
  const key=hash(Buffer.concat([fs.readFileSync(source),fs.readFileSync(adapter),fs.readFileSync(fileURLToPath(import.meta.url)),Buffer.from(process.platform+process.arch)])).toString('hex').slice(0,16);
  const build=path.join(cache,'sdt-'+key),binary=path.join(build,'sdt-render');
  if(fs.existsSync(binary))return binary;
  fs.mkdirSync(build,{recursive:true});
  const workspace=fs.mkdtempSync(path.join(cache,'sdt-build-'));
  try {
  // Pinned upstream leaves modal force accumulators uninitialized. Initialize
  // them alongside velocity before the first DSP tick. The vendor source is a
  // mechanical amalgamation with licenses, not a runtime extraction archive.
  const resonator=fs.readFileSync(source,'utf8');
  const initialization='    x->v[mode] = 0.0;';
  if(resonator.split(initialization).length!==2)throw Error('Pinned SDT initialization patch no longer matches');
  const combined=path.join(workspace,'sdt-build.c');
  const adapterText=fs.readFileSync(adapter,'utf8').replace(/^#include "SDT[^"\n]+"\r?\n/gm,'');
  fs.writeFileSync(combined,resonator.replace(initialization,initialization+'\n    x->f[mode] = 0.0; // Local offline adapter: deterministic initial force.')+'\n#line 1 "sdt-render.c"\n'+adapterText);
  const temp=path.join(workspace,'sdt-render');
  run(process.env.CC||'cc',['-O2','-std=gnu99','-DNDEBUG',combined,'-lm','-o',temp]);
  fs.renameSync(temp,binary);return binary;
  } finally {fs.rmSync(workspace,{recursive:true,force:true});}
}
async function graphBrowser(){
  const require=createRequire(path.join(process.cwd(),'package.json'));
  let puppeteer;
  try{puppeteer=(await import(require.resolve('puppeteer-core'))).default;}
  catch{throw Error('Install the selected video project dependencies with npm ci; Web Audio design needs its puppeteer-core');}
  const chrome=process.env.CHROME_PATH||['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/Applications/Chromium.app/Contents/MacOS/Chromium','/usr/bin/google-chrome','/usr/bin/chromium','/usr/bin/chromium-browser'].find(p=>fs.existsSync(p));
  if(!chrome||!fs.existsSync(chrome))throw Error('Chrome not found; set CHROME_PATH');
  const browser=await puppeteer.launch({executablePath:chrome,headless:true});
  try {
    const page=await browser.newPage();
    const data=code=>'data:text/javascript;base64,'+Buffer.from(code).toString('base64');
    const engine=data(fs.readFileSync(path.join(root,'vendor/web-kits/engine.js'),'utf8'));
    await page.evaluate(async url=>{globalThis.sfxEngine=await import(url);},engine);
    return {browser,page};
  } catch(e){await browser.close();throw e;}
}
export async function synthesizeDesigned(spec,{events=[],cacheDir=process.env.CVS_AUDIO_CACHE||path.join(process.cwd(),'.code-video-cache/audio')}={}){
  const {duration,fps,objects}=spec,sr=spec.sampleRate??48000,seed=spec.seed??731;

  if(!positive(duration)||duration>600||!positive(fps)||!Number.isInteger(sr)||sr<8000||sr>192000||!Number.isSafeInteger(seed)||!objects||typeof objects!=='object'||Array.isArray(objects)||!Array.isArray(spec.cues)||!spec.cues.length)throw Error('Design spec needs duration/fps/objects/nonempty cues and valid sampleRate/seed');
  if(Math.abs(Math.round(duration*fps)/fps-duration)>1/sr)throw Error('Use the integer-frame film duration N/fps');
  if(spec.peak!==undefined&&(!positive(spec.peak)||spec.peak>1))throw Error('peak must be an explicit attenuation ceiling in (0,1]');
  const cues=resolveSoundCues(spec.cues,events,fps),ids=new Set(),n=Math.round(duration*sr);
  // Validate everything before dependency setup or rendering. No unknown sound fallback.
  for(const c of cues){
    if(ids.has(c.id))throw Error('Duplicate cue '+c.id);ids.add(c.id);
    if(!positive(c.duration)||c.duration<2/sr||c.duration>60||c.time>=duration||!finite(c.gain)||c.gain<0||!finite(c.pan??0)||Math.abs(c.pan??0)>1||!Object.hasOwn(objects,c.objectId))throw Error('Invalid authored cue '+c.id);
    if(c.allowTailCut!==undefined&&typeof c.allowTailCut!=='boolean')throw Error('allowTailCut must be an explicit boolean');
    const anchor=c.sourceAnchor??0;
    if(!finite(anchor)||anchor<0||anchor>=c.duration)throw Error('sourceAnchor must be a source-local second inside the cue: '+c.id);
    if(c.time-anchor+c.duration>duration+1/sr&&!c.allowTailCut)throw Error('Cue would be truncated at film end: '+c.id);
    const o=objects[c.objectId];
    if(o.treatment!==undefined)checkTreatment(o.treatment,sr);
    if(c.treatment!==undefined)checkTreatment(c.treatment,sr);
    if(o.backend==='sdt')checkSDT(o,c,sr);
    else if(o.backend==='web-audio'){if(c.controls)throw Error('Graph controls belong in explicit layer definitions, not SDT motion curves');checkGraph(o.definition,c.duration,sr);}
    else throw Error('Unsupported backend '+o.backend);
    for(const key of ['fadeIn','fadeOut'])if(!finite(c[key]??0)||(c[key]??0)<0||(c[key]??0)>c.duration)throw Error('Invalid fade '+c.id);
    if((c.fadeIn??0)+(c.fadeOut??0)>c.duration)throw Error('Fades overlap '+c.id);

  }
  fs.mkdirSync(cacheDir,{recursive:true});
  const work=fs.mkdtempSync(path.join(cacheDir,'render-')),channels=[new Float32Array(n),new Float32Array(n)];
  let graph;
  const placements=[];
  try{
    const binary=cues.some(c=>objects[c.objectId].backend==='sdt')?nativeEngine(cacheDir):null;
    for(const c of cues){
      const object=objects[c.objectId];
      const cueSeed=hash(seed+':'+c.id).readUInt32LE(),len=Math.round(c.duration*sr);
      let pcm;
      if(object.backend==='sdt'){
        const input=path.join(work,'input.json'),output=path.join(work,'output.f32');
        fs.writeFileSync(input,JSON.stringify({...object,controls:c.controls??{},duration:c.duration,sampleRate:sr,seed:cueSeed}));
        run(binary,[input,output]);const raw=fs.readFileSync(output);
        if(raw.length!==len*4)throw Error('Native PCM length mismatch '+c.id);
        const view=new DataView(raw.buffer,raw.byteOffset,raw.byteLength),mono=Float32Array.from({length:len},(_,i)=>os.endianness()==='LE'?view.getFloat32(i*4,true):view.getFloat32(i*4,false));pcm=[mono,mono];
      }else{
        graph??=await graphBrowser();
        const data=await graph.page.evaluate(async ({def,len,sr,seed})=>{
          let state=seed>>>0;
          const original=Math.random;
          Math.random=()=>{state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296;};
          try{
            const ctx=new OfflineAudioContext(2,len,sr);globalThis.sfxEngine.render(ctx,def,undefined,0,ctx.destination);
            const buffer=await ctx.startRendering();
            return [Array.from(buffer.getChannelData(0)),Array.from(buffer.getChannelData(1))];
          }finally{Math.random=original;}
        },{def:object.definition,len,sr,seed:cueSeed});
        pcm=data.map(v=>Float32Array.from(v));
      }
      const treatment=c.treatment??object.treatment;
      if(treatment)pcm=applySoundTreatment(pcm,treatment,sr);

      // Anchor the selected internal attack/crest, not necessarily sample zero.
      // Round target and anchor separately: their difference maps the anchor to
      // the target sample exactly, including a pre-roll cropped by frame zero.
      const anchor=c.sourceAnchor??0,start=Math.round(c.time*sr)-Math.round(anchor*sr),pan=c.pan??0;
      // SDT mono gets equal-power pan. Web Audio already carries its authored stereo field.
      const balance=object.backend==='sdt'?[Math.cos((pan+1)*Math.PI/4),Math.sin((pan+1)*Math.PI/4)]:[pan>0?Math.cos(pan*Math.PI/2):1,pan<0?Math.cos(-pan*Math.PI/2):1];
      const voiced=[new Float32Array(len),new Float32Array(len)];
      for(let j=0;j<len;j++)for(let ch=0;ch<2;ch++){
        const raw=pcm[ch][j];if(!finite(raw))throw Error('Nonfinite PCM '+c.id);
        const fade=Math.min(1,c.fadeIn?j/sr/c.fadeIn:1,c.fadeOut?(len-1-j)/sr/c.fadeOut:1);
        voiced[ch][j]=raw*fade*c.gain*balance[ch];
      }
      for(let j=0;j<len;j++)for(let ch=0;ch<2;ch++){
        if(start+j>=0&&start+j<n)channels[ch][start+j]+=voiced[ch][j];
      }
      placements.push({id:c.id,objectId:c.objectId,backend:object.backend,anchorTime:Math.round(c.time*sr)/sr,sourceAnchor:anchor,renderStart:start/sr,frontCrop:Math.max(0,-start)/sr});
    }
  }finally{if(graph)await graph.browser.close();fs.rmSync(work,{recursive:true,force:true});}
  // Explicit peak is a requested gain operation, not a quality pass or retry.
  let peak;
  if(spec.peak!==undefined){peak=0;for(const ch of channels)for(const x of ch)peak=Math.max(peak,Math.abs(x));}
  const attenuation=spec.peak!==undefined&&peak>spec.peak?spec.peak/peak:1;
  if(attenuation<1)for(const ch of channels)for(let i=0;i<n;i++)ch[i]*=attenuation;
  return {channels,sampleRate:sr,duration:n/sr,peak:peak===undefined?undefined:peak*attenuation,attenuation,placements};
}
