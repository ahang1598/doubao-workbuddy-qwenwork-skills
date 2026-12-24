#!/usr/bin/env node
// Local offline synthesis and multi-track mix; paths in mix JSON are relative to that JSON.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {once} from 'node:events';
import {createRequire} from 'node:module';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const FFMPEG=process.env.CVS_FFMPEG||'ffmpeg',FFPROBE=process.env.CVS_FFPROBE||'ffprobe';
const base=path.dirname(fileURLToPath(import.meta.url));
const modulePath=fs.existsSync(path.join(base,'shared/audio/audio.js')) ? './shared/audio/audio.js' : '../assets/shared/audio/audio.js';
const {resolveSoundCues,synthesize,encodeWav}=await import(modulePath);
const {resolveAudioPlacement}=await import(modulePath);
const args=process.argv.slice(2), mode=args.shift(), opt={};
if(!mode||['--help','-h'].includes(mode)){
 console.log('Usage: audio.mjs design|synth|mix --spec JSON --out WAV [--timeline JSON]\n       audio.mjs cues --project DIR [--chrome FILE] [--sound-map JSON]\n       audio.mjs voice-plan INPUT --out JSON [--capacity SECONDS --target SECONDS]');process.exit(0);
}
if(mode==='cues'){await extractTemplateCues(args);process.exit(0);}
if(mode==='voice-plan'){writeVoicePlan(args);process.exit(0);}
for(let i=0;i<args.length;i+=2){if(!['--spec','--timeline','--out'].includes(args[i]) || !args[i+1])throw Error('Use design|synth|mix --spec JSON --out WAV [--timeline JSON]'); opt[args[i].slice(2)]=args[i+1];}
if(!['design','synth','mix'].includes(mode)||!opt.spec||!opt.out)throw Error('Use design|synth|mix --spec JSON --out WAV [--timeline JSON]');
const specPath=path.resolve(opt.spec), spec=JSON.parse(fs.readFileSync(specPath,'utf8')), output=path.resolve(opt.out);
if(mode!=='design'&&spec.objects!==undefined)throw Error('objects belong to design; synth and file mix use cues or tracks');
fs.mkdirSync(path.dirname(output),{recursive:true});
if(mode==='synth'||mode==='design') {
  if(!Array.isArray(spec.cues)||!spec.cues.length)throw Error('Synthesis needs actual project-authored cues; an empty silent WAV is not completed audio. This tool is for SFX/sonification or explicitly requested procedural music, not a T2A fallback.');
  const timeline=opt.timeline?JSON.parse(fs.readFileSync(opt.timeline,'utf8')):{events:[]};
  if(opt.timeline && timeline.fps!==undefined && timeline.fps!==spec.fps)throw Error('Sound fps differs from timeline');
  if(opt.timeline && timeline.duration!==undefined && Math.abs(Math.round(timeline.duration*spec.fps)/spec.fps-spec.duration)>1/(spec.sampleRate??48000))throw Error('Sound duration must match the integer-frame timeline length');
  const cues=resolveSoundCues(spec.cues,timeline.events||[],spec.fps);
  if(mode==='design'&&!fs.existsSync(path.resolve(base,modulePath.replace('audio.js','designed-audio.mjs'))))throw Error('Program-designed SFX backend was not selected for this project. During creation include --modules shared/audio/designed-audio.mjs; for an existing project use the original skill scripts/project.py assets PROJECT shared/audio/designed-audio.mjs. Mix and synth do not require this backend.');
  const pcm=mode==='design'
    ? await (await import(modulePath.replace('audio.js','designed-audio.mjs'))).synthesizeDesigned(spec,{events:timeline.events||[]})
    : synthesize(cues,spec);
  fs.writeFileSync(output,encodeWav(pcm));
  console.log(JSON.stringify({out:output,events:cues.length,duration:pcm.duration,sampleRate:pcm.sampleRate,peak:pcm.peak,attenuation:pcm.attenuation,...(pcm.placements?{placements:pcm.placements}: {})}));
} else {
  const positive=v=>typeof v==='number'&&Number.isFinite(v)&&v>0;
  const nonnegative=v=>typeof v==='number'&&Number.isFinite(v)&&v>=0;
  const {duration,tracks}=spec, sr=spec.sampleRate??48000, master=spec.masterGain??1;
  if(!positive(duration)||!Number.isInteger(sr)||sr<8000||sr>192000||!nonnegative(master)||!Array.isArray(tracks)||!tracks.length)throw Error('Invalid mix config');
  const limiter=spec.limiter;
  if(limiter!==undefined && limiter!==false && (!limiter || typeof limiter!=='object' || Array.isArray(limiter) || !positive(limiter.limit) || limiter.limit<.0625 || limiter.limit>1))throw Error('limiter must be false, omitted, or {limit: amplitude in [0.0625,1]}');
  if(spec.duck!==undefined&&spec.duck!==false&&(!spec.duck||typeof spec.duck!=='object'||Array.isArray(spec.duck)))throw Error('duck must be an explicit settings object, false, or omitted');
  if(spec.duck){
    const {threshold,ratio,attackMs,releaseMs}=spec.duck;
    if(!positive(threshold)||threshold>1||!positive(ratio)||ratio<1||ratio>20||!positive(attackMs)||attackMs<.01||attackMs>2000||!positive(releaseMs)||releaseMs<.01||releaseMs>9000)throw Error('Choose all duck settings explicitly: threshold, ratio, attackMs, releaseMs; omit duck to leave the envelope unchanged');
  }
  const timeline=opt.timeline?JSON.parse(fs.readFileSync(opt.timeline,'utf8')):undefined;
  if(timeline && (!positive(timeline.fps)||!positive(timeline.duration)||Math.abs(Math.round(timeline.duration*timeline.fps)/timeline.fps-duration)>1/sr))throw Error('Mix duration must match integer-frame timeline length');
  if(timeline && spec.fps!==undefined && spec.fps!==timeline.fps)throw Error('Mix fps differs from timeline');
  const placements=[], voiceSources=[];
  const cli=['-hide_banner','-loglevel','error','-y'], filters=[], buses={voice:[],music:[],sfx:[],ambience:[]}, ids=new Set();
  const probedSources=new Map();
  tracks.forEach((source,i)=>{
    const t=resolveAudioPlacement(source,timeline);
    const start=t.start??0,trimStart=t.trimStart??0,gain=t.gain??1, fadeIn=t.fadeIn??0,fadeOut=t.fadeOut??0;
    if(!t.id||ids.has(t.id)||!Object.hasOwn(buses,t.role)||typeof t.path!=='string'||![start,trimStart,gain,fadeIn,fadeOut].every(nonnegative)||start>=duration)throw Error(`Invalid track ${t.id}`);
    ids.add(t.id);
    const input=path.resolve(path.dirname(specPath),t.path);
    if(input===output||!fs.existsSync(input))throw Error(`Input missing or equals output: ${input}`);
    cli.push('-i',input);
    let available=duration-start;
    if(t.trimDuration!==undefined){if(!positive(t.trimDuration))throw Error('trimDuration must be positive');available=Math.min(available,t.trimDuration);}
    if('allowShortSource' in t && typeof t.allowShortSource!=='boolean')throw Error('allowShortSource must be boolean');
    const stat=fs.statSync(input,{bigint:true});
    const probeKey=JSON.stringify([fs.realpathSync(input),String(stat.size),String(stat.mtimeNs),String(stat.ctimeNs)]);
    let info=probedSources.get(probeKey);
    if(!info){
      const probe=spawnSync(FFPROBE,['-v','error','-select_streams','a:0','-show_entries','stream=duration:format=duration','-of','json',input],{encoding:'utf8'});
      if(probe.error || probe.status!==0)throw Error(`Cannot probe track ${t.id}: ${probe.stderr||probe.error}`);
      info=JSON.parse(probe.stdout);probedSources.set(probeKey,info);
    }
    const stream=info.streams?.[0];
    const sourceDuration=Number(stream?.duration??info.format?.duration);
    if(!stream || !positive(sourceDuration))throw Error(`No finite audio duration in ${t.id}`);
    if('allowTailCut' in t && typeof t.allowTailCut!=='boolean')throw Error('allowTailCut must be boolean');
    // A video window must not silently truncate a sentence. trimDuration describes
    // an intentionally selected phrase; allowTailCut is for an authored interruption.
    const requested=Math.min(t.trimDuration??Infinity,sourceDuration-trimStart);
    if(t.role==='voice'&&requested>duration-start+Math.max(.025,1/sr)&&!t.allowTailCut)
      throw Error(`Voice ${t.id} would be cut by the film end. Finish the phrase, move/extend its window, or trim the source at a verified sentence boundary; allowTailCut:true is only for an intentional interruption.`);
    if(t.role==='voice')voiceSources.push({id:t.id,path:input,start,sourceDuration,trimStart,trimDuration:t.trimDuration??null});
    const active=Math.min(available,sourceDuration-trimStart);
    if(!positive(active))throw Error(`trimStart is beyond source audio: ${t.id}`);
    if(t.eventId!==undefined){
      if(t.sourceAnchor>=trimStart+active)throw Error(`Source attack is outside audible window: ${t.id}`);
      placements.push({id:t.id,eventId:t.eventId,attack:t.resolvedAttack,start,trimStart,frontCrop:t.frontCrop});
    }
    // Continuous beds must not silently become padded dead air. A deliberately short bed
    // can use trimDuration to define its actual window, or explicitly allowShortSource.
    // Allow 25ms container/codec duration rounding, not a musically significant gap.
    if(['music','ambience'].includes(t.role) && active<available-Math.max(.025,1/sr) && !t.allowShortSource)throw Error(`Track ${t.id} ends ${Number((available-active).toFixed(3))}s before its planned window. Supply a sufficient source, set trimDuration, or allowShortSource:true for intentional silence.`);
    if(fadeIn+fadeOut>active+1/sr)throw Error(`Track fades longer than active source: ${t.id}`);
    const f=[`aresample=${sr}`,`aformat=sample_fmts=fltp:channel_layouts=stereo`,`atrim=start=${trimStart}:duration=${active}`,'asetpts=PTS-STARTPTS',`volume=${gain}`];
    // Optional source-local level automation; no envelope or style is imposed by default.
    if(t.gainEnvelope!==undefined){
      const points=t.gainEnvelope;
      if(!Array.isArray(points)||points.length<2||points.some((p,j)=>!p||!nonnegative(p.time)||!nonnegative(p.gain)||(j===0?p.time!==0:p.time<=points[j-1].time)||p.time>active+1/sr))throw Error(`Invalid gainEnvelope in ${t.id}: use increasing source-local seconds starting at zero, inside the active source`);
      let expression=String(points.at(-1).gain);
      for(let j=points.length-2;j>=0;j--){const a=points[j],b=points[j+1],slope=(b.gain-a.gain)/(b.time-a.time);expression=`if(lt(t,${b.time}),${a.gain}+(${slope})*(t-${a.time}),${expression})`;}
      f.push(`volume='${expression}':eval=frame`);
    }
    // Fade the real audible source first; padding must not move its release into silence.
    if(fadeIn)f.push(`afade=t=in:st=0:d=${fadeIn}`);
    if(fadeOut)f.push(`afade=t=out:st=${Math.max(0,active-fadeOut)}:d=${fadeOut}`);
    f.push(`adelay=${Math.round(start*sr)}S:all=1`,`apad=whole_dur=${duration}`,`atrim=duration=${duration}`);
    filters.push(`[${i}:a]${f.join(',')}[t${i}]`);buses[t.role].push(`[t${i}]`);
  });
  const labels=[];
  for(const [role,list] of Object.entries(buses)) {
    if(!list.length)continue;
    filters.push(`${list.join('')}amix=inputs=${list.length}:duration=longest:normalize=0[${role}]`);labels.push(role);
  }
  const ducked=!!spec.duck && !!buses.voice.length && !!buses.music.length;
  if(ducked) {
    const d=spec.duck, {threshold,ratio}=d,attack=d.attackMs,release=d.releaseMs;
    filters.push('[voice]asplit=2[voiceAudible][voiceDetector]');
    filters.push(`[music][voiceDetector]sidechaincompress=threshold=${threshold}:ratio=${ratio}:attack=${attack}:release=${release}[musicDucked]`);
    labels[labels.indexOf('voice')]='voiceAudible';labels[labels.indexOf('music')]='musicDucked';
  }
  // Probe features as well as version: downstream builds may backport latency.
  let limiterMode='disabled',ffmpegVersion=null;
  if(limiter){
    const version=spawnSync(FFMPEG,['-version'],{encoding:'utf8'});
    const help=spawnSync(FFMPEG,['-hide_banner','-h','filter=alimiter'],{encoding:'utf8'});
    if(version.error||version.status!==0||help.error||help.status!==0)throw Error('Cannot probe ffmpeg/alimiter: '+(version.error||help.error||help.stderr));
    ffmpegVersion=version.stdout.split('\n')[0];
    const major=Number(ffmpegVersion.match(/version\s+(\d+)/)?.[1]);
    limiterMode=major>=5&&/\blatency\b/.test(help.stdout+help.stderr)?'native-latency':'two-stage-compatible';
  }
  const compatible=limiterMode==='two-stage-compatible';
  // The intermediate mix remains float: peaks must not clip before the limiter.

  const masterFilters=[`volume=${master}`];
  if(limiter&&!compatible)masterFilters.push(`alimiter=limit=${limiter.limit}:level=false:latency=true`);
  masterFilters.push(`atrim=duration=${duration}`,'asetpts=PTS-STARTPTS');
  filters.push(`${labels.map(l=>`[${l}]`).join('')}amix=inputs=${labels.length}:duration=longest:normalize=0,${masterFilters.join(',')}[out]`);
  const temporary=output+`.mix-${process.pid}.wav`;
  const intermediate=output+`.mix-${process.pid}.float.wav`;
  cli.push('-filter_complex',filters.join(';'),'-map','[out]','-ar',String(sr),'-ac','2','-c:a',compatible?'pcm_f32le':'pcm_s24le',compatible?intermediate:temporary);
  try {
    const result=spawnSync(FFMPEG,cli,{encoding:'utf8',maxBuffer:4*1024*1024});
    if(result.error)throw result.error;if(result.status!==0)throw Error(result.stderr);
    if(compatible){
      // 4.x has no automatic lookahead compensation. Pad the tail, limit with a
      // declared 5ms lookahead, then crop its ring-buffer delay (attack samples minus one).
      const delaySamples=Math.max(0,Math.floor(sr*0.005)-1),targetSamples=Math.round(duration*sr);
      const filter=`apad=pad_len=${delaySamples},alimiter=limit=${limiter.limit}:attack=5:level=false,atrim=start_sample=${delaySamples}:end_sample=${delaySamples+targetSamples},asetpts=PTS-STARTPTS`;
      const limited=spawnSync(FFMPEG,['-hide_banner','-loglevel','error','-y','-i',intermediate,'-af',filter,'-ar',String(sr),'-ac','2','-c:a','pcm_s24le',temporary],{encoding:'utf8',maxBuffer:4*1024*1024});
      if(limited.error||limited.status!==0)throw Error(limited.error||limited.stderr);
    }
    fs.renameSync(temporary,output);
    const distinctVoiceSources=[...new Set(voiceSources.map(t=>t.path))];
    console.log(JSON.stringify({out:output,tracks:tracks.length,duration,sampleRate:sr,masterGain:master,limiter:limiter||false,limiterMode,limiterPath:limiterMode==='native-latency'?'native':limiterMode==='two-stage-compatible'?'two-pass-4x':'disabled',ffmpegVersion,ducked,placements,voiceSources:distinctVoiceSources.length}));
  } finally {for(const f of [temporary,intermediate])if(fs.existsSync(f))fs.unlinkSync(f);}

}

async function extractTemplateCues(args){
 const {templateSoundCues}=await import(modulePath);
const opt={};
for(let i=0;i<args.length;i++){
 const key=args[i];
 if(!['--project','--chrome','--sound-map'].includes(key)||!args[i+1])throw Error('Use --project DIR [--chrome FILE] [--sound-map JSON]');
 opt[key.slice(2)]=args[++i];
}
const root=fs.realpathSync(path.resolve(opt.project||'.')),cfg=JSON.parse(fs.readFileSync(path.join(root,'video.json')));
const soundMap=opt['sound-map']?JSON.parse(fs.readFileSync(path.resolve(opt['sound-map']),'utf8')):undefined;
if((soundMap!==undefined)&&fs.existsSync(path.join(root,'sfx-spec.json')))throw Error('Preserve existing sfx-spec.json; edit it or archive it before regenerating');
if(cfg.engine!=='html'||cfg.entry!=='index.html')throw Error('Requires an HTML unit export');
const chrome=opt.chrome||process.env.CHROME_PATH||['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium'].find(p=>fs.existsSync(p));
if(!chrome)throw Error('Set --chrome or CHROME_PATH');
const require=createRequire(path.join(root,'package.json')),puppeteer=require('puppeteer-core');
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.svg':'image/svg+xml','.wav':'audio/wav'};
const server=http.createServer((req,res)=>{
 try{const u=new URL(req.url,'http://localhost');if(u.pathname==='/favicon.ico'){res.writeHead(204);return res.end();}
 const file=path.resolve(root,'.'+decodeURIComponent(u.pathname));const real=fs.realpathSync(file);
 if(!real.startsWith(root+path.sep)||!fs.statSync(real).isFile()){res.writeHead(403);return res.end();}
 res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream');fs.createReadStream(real).pipe(res);
 }catch{res.writeHead(404);res.end();}
});
let browser;
try{
 server.listen(0,'127.0.0.1');await once(server,'listening');const base=`http://127.0.0.1:${server.address().port}`;
 browser=await puppeteer.launch({executablePath:chrome,headless:true});const page=await browser.newPage();
 await page.setViewport({width:cfg.width,height:cfg.height});const errors=[];
 page.on('pageerror',e=>errors.push(e.message));await page.setRequestInterception(true);
 page.on('request',r=>r.url().startsWith(base+'/')||r.url().startsWith('data:')?r.continue():r.abort());
 await page.goto(base+'/index.html');await page.waitForFunction(()=>window.__ready===true,{timeout:30000});
 const raw=await page.evaluate(()=>window.unitSFX);if(errors.length)throw Error(errors.join('\n'));
 if(!Array.isArray(raw))throw Error('unitSFX must be an event array');
 const events=raw.map((e,i)=>{
  if(!e||typeof e.type!=='string'||!Number.isFinite(e.t)||e.t<0||e.t>=cfg.duration)throw Error('Invalid source event '+i);
  return {...e,id:`unit-${i}`,frame:Math.min(Math.ceil(cfg.duration*cfg.fps)-1,Math.round(e.t*cfg.fps))};
 });
 fs.writeFileSync(path.join(root,'sound-events.json'),JSON.stringify({duration:cfg.duration,fps:cfg.fps,events},null,2));
 let cues;
 if(soundMap!==undefined){
  cues=templateSoundCues(raw,{fps:cfg.fps,duration:cfg.duration,soundMap});
  const spec={duration:cfg.duration,fps:cfg.fps,sampleRate:48000,seed:cfg.seed??731,cues};
  fs.writeFileSync(path.join(root,'sfx-spec.json'),JSON.stringify(spec,null,2),{flag:'wx'});
 }
 console.log(JSON.stringify({events:events.length,inventory:'sound-events.json',spec:cues?'sfx-spec.json':null,palette:soundMap!==undefined?'project':'unassigned',mix:'unchanged'}));
}finally{if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}

}

function planVoice(data,capacity=120,target=capacity*.75){
 const positive=n=>typeof n==='number'&&Number.isFinite(n)&&n>0;
 if(!positive(capacity))throw Error('capacity must be positive and finite');
 if(!positive(target)||target>capacity)throw Error('Require a finite 0 < target <= capacity');
 const speakers=new Map(),groups=new Map(),ids=new Set(),order=[],takes=[];
 for(const s of data.speakers){if(typeof s.id!=='string'||!s.id||speakers.has(s.id))throw Error('Unique speaker ids required');speakers.set(s.id,s);groups.set(s.id,[]);}
 for(const u of data.utterances){
  if(typeof u.id!=='string'||!u.id||ids.has(u.id)||!speakers.has(u.speaker)||typeof u.text!=='string'||!u.text.trim()||!positive(u.estimatedSeconds))throw Error('Utterances need unique ids, known speaker, text and positive estimatedSeconds');
  if(u.estimatedSeconds>capacity)throw Error(u.id+': divide this utterance at an authored semantic boundary first');
  ids.add(u.id);groups.get(u.speaker).push(u);order.push(u.id);
 }
 const less=(a,b)=>{for(let i=0;i<a.length;i++){if(a[i]!==b[i])return a[i]<b[i];}return false;};
 for(const [sid,units] of groups){
  const count=units.length,best=Array(count+1).fill(null);best[count]={cost:[0,0,0],partition:[]};
  for(let i=count-1;i>=0;i--){let total=0;
   for(let j=i;j<count;j++){total+=units[j].estimatedSeconds;if(total>capacity+1e-9)break;
    const previous=best[j+1],cost=[previous.cost[0]+1,previous.cost[1]-Number(total>=target),previous.cost[2]+Math.max(0,target-total)**2,-total,...previous.cost.slice(3)];
    if(!best[i]||less(cost,best[i].cost))best[i]={cost,partition:[[i,j+1,total],...previous.partition]};
   }
  }
  let previousId=null,canonicalId=null;const speaker=speakers.get(sid),hasReference=!!speaker.reference;
  for(const [k,[i,j,seconds]] of (count?best[0].partition:[]).entries()){
   const takeId=`${sid}-take-${k+1}`;
   takes.push({id:takeId,speaker:sid,mode:hasReference||previousId?'a2a':'t2a',reference:hasReference?speaker.reference:null,referenceTake:hasReference?null:canonicalId,contextTake:previousId,utteranceIds:units.slice(i,j).map(u=>u.id),estimatedSeconds:Number(seconds.toFixed(4)),direction:speaker.direction??'',text:units.slice(i,j).map(u=>u.text).join('\n'),needsActualReference:!!previousId&&!hasReference});
   canonicalId=canonicalId||takeId;previousId=takeId;
  }
 }
 return {capacitySeconds:capacity,preferredLongTakeSeconds:target,takes,editOrder:order,timingIsEstimated:true,generated:false,listened:false,notes:["Picture gaps are inserted after generation; utterance ids preserve the edit order.", "Resolve the canonical A2A reference to real usable clean audio; keep the same approved voice anchor across takes.", "Actual speech may exceed estimates: check completeness, adjust delivery or repartition; do not truncate.", "No duration, voice ID, seed, URL or continuation parameter is inferred for a tool call."]};
}
function writeVoicePlan(args){
 const input=args.shift(),opt={};
 for(let i=0;i<args.length;i+=2){if(!['--out','--capacity','--target'].includes(args[i])||!args[i+1])throw Error('Use voice-plan INPUT --out JSON [--capacity SECONDS --target SECONDS]');opt[args[i].slice(2)]=args[i+1];}
 if(!input||!opt.out)throw Error('voice-plan needs INPUT and --out');
 const result=planVoice(JSON.parse(fs.readFileSync(input,'utf8')),opt.capacity===undefined?120:Number(opt.capacity),opt.target===undefined?undefined:Number(opt.target));
 fs.mkdirSync(path.dirname(path.resolve(opt.out)),{recursive:true});fs.writeFileSync(opt.out,JSON.stringify(result,null,2)+'\n');
 console.log(`${result.takes.length} planned takes; estimates only; no audio generated: ${opt.out}`);
}
