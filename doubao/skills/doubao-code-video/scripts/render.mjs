#!/usr/bin/env node
// Render authored picture/audio and publish the encoded output directly.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import {createRequire} from 'node:module';
import {spawn} from 'node:child_process';
import {runtimeResources,isMemoryFailure} from './runtime-resources.mjs';
import {captureParallel} from './parallel-render.mjs';
import {fileURLToPath} from 'node:url';
import {once} from 'node:events';
import {createHash} from 'node:crypto';
if (process.argv.includes('--help') || process.argv.includes('-h')) {
  console.log(`Usage: node render.mjs [--project DIRECTORY] [OPTIONS]
  --out PATH        MP4 output, or directory with --stills
  --stills S[,S]    Export timestamps in seconds
  --start FRAME     First frame, inclusive
  --end FRAME       Last frame, exclusive
  --draft           Working output (same image/audio pipeline)
  --audio FILE      Audio override, relative to project/public (non-Remotion)
  --frames DIR      Export PNG frames
  --resume          Resume an unchanged PNG export
  --encode          Encode existing --frames DIR into MP4
  --part-frames N   Render PNG segments of N frames, then encode once
  --chrome PATH     Chrome/Chromium executable
  --concurrency N   Frame workers (overrides CVS_CONCURRENCY; default auto CPU/RAM/engine/resolution)
  --scale N        Optional preview scale (0 < N <= 1; --stills/--draft only)
  --preset NAME    H.264 encoder preset (default medium; fast is opt-in)
  --gl RENDERER     Remotion Chromium GL backend
  --help, -h        Show help
Successful encoding publishes the output directly.
Compilation, resource loading and encoder errors still stop the running operation.`);
  process.exit(0);
}
const runStarted=Date.now();
const options = {};
for (let i=2;i<process.argv.length;i++) {
  const key=process.argv[i];
  if (['--resume','--draft','--encode'].includes(key)) {options[key.slice(2)]=true;continue;}
  if (!key.startsWith('--') || !process.argv[i+1] || process.argv[i+1].startsWith('--')) throw new Error(`Expected --option value: ${key}`);
  options[key.slice(2)]=process.argv[++i];
}
for(const key of Object.keys(options))if(!['project','out','audio','stills','chrome','start','end','frames','resume','draft','concurrency','gl','encode','part-frames','preset','scale'].includes(key))throw new Error(`Unknown option --${key}`);
if(options.stills&&options.draft)throw new Error('--draft applies to video output; do not combine it with --stills');
const root=fs.realpathSync(path.resolve(options.project||'.'));
const cfg=JSON.parse(fs.readFileSync(path.join(root,'video.json'),'utf8'));
const N=Math.round(cfg.fps*cfg.duration);
// These are execution requirements, not an extra quality pass.
if(!Number.isSafeInteger(N)||N<1||!Number.isFinite(cfg.fps)||cfg.fps<=0)throw new Error('Need a positive finite fps/duration and at least one frame');
if(!['canvas','html','three','remotion'].includes(cfg.engine))throw new Error('Unknown engine');
for(const key of ['width','height'])if(!Number.isSafeInteger(cfg[key])||cfg[key]<=0||cfg[key]%2)throw new Error(`${key} must be a positive even integer`);
const start=options.start===undefined?0:Number(options.start),end=options.end===undefined?N:Number(options.end);
if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||start<0||start>=end||end>N)throw new Error('Require 0 <= start < end <= total frames');
if(typeof cfg.entry!=='string'||!cfg.entry||path.isAbsolute(cfg.entry)||cfg.entry.split(/[\\/]/).includes('..')||/^[a-z]+:/i.test(cfg.entry))throw new Error('entry must be project-relative');
if(options.encode&&(!options.frames||options.stills||options['part-frames']||options.resume||options.start!==undefined||options.end!==undefined))throw Error('--encode requires --frames and no rendering range/options');
if(options['part-frames']!==undefined&&(!/^[1-9][0-9]*$/.test(options['part-frames'])||!Number.isSafeInteger(Number(options['part-frames']))||cfg.engine==='remotion'||options.stills||options.frames||options.start!==undefined||options.end!==undefined||options.resume))throw Error('--part-frames needs a positive integer and a full Canvas/HTML/Three video');
const videoOutput=options.encode||(!options.stills&&!options.frames);
if(cfg.transparent&&videoOutput)throw new Error('MP4 has no alpha; use --frames or --stills');
const audioValue=options.audio||cfg.audio;
if(cfg.silent&&audioValue)throw new Error('silent:true conflicts with audio');
let audio=audioValue?path.resolve(root,'public',audioValue):null;
if(options.concurrency!==undefined&&(!/^\d+$/.test(options.concurrency)||!Number.isSafeInteger(Number(options.concurrency))||Number(options.concurrency)<1))throw new Error('--concurrency must be a positive integer');
if(options.gl!==undefined&&!['angle','angle-egl','egl','swangle','swiftshader','vulkan'].includes(options.gl))throw new Error('Invalid --gl backend');
if(cfg.engine!=='remotion'&&options.gl!==undefined)throw new Error('--gl applies to Remotion only');
const previewScale=Number(options.scale??1);
if(!Number.isFinite(previewScale)||previewScale<=0||previewScale>1)throw Error('--scale must be in (0,1]');
if(options.scale!==undefined&&(!options.stills&&!options.draft||options.encode))throw Error('--scale is for explicitly requested stills/drafts only');
if([cfg.width*previewScale,cfg.height*previewScale].some(n=>!Number.isInteger(n)||n%2))throw Error('Scaled dimensions must be even integers');
const preset=options.preset||'medium';
if(!['ultrafast','superfast','veryfast','faster','fast','medium','slow','slower','veryslow'].includes(preset))throw Error('Unknown encoder preset');
const resources=!options.encode&&!options.concurrency&&!process.env.CVS_CONCURRENCY?await runtimeResources({engine:cfg.engine,width:cfg.width,height:cfg.height}):null;
const concurrencyValue=options.concurrency||process.env.CVS_CONCURRENCY||String(resources?.concurrency||1);
if(!/^\d+$/.test(concurrencyValue)||!Number.isSafeInteger(Number(concurrencyValue))||Number(concurrencyValue)<1)throw new Error('CVS_CONCURRENCY must be a positive integer');
let remotionConcurrency=Number(concurrencyValue);
const require=createRequire(path.join(root,'package.json'));
const chrome=options.chrome||process.env.CHROME_PATH||[
 '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/local/bin/chromium','/usr/local/bin/chromium-browser',
 '/usr/bin/google-chrome','/usr/bin/chromium','/usr/bin/chromium-browser','/snap/bin/chromium',
 `${process.env.PROGRAMFILES||'C:/Program Files'}/Google/Chrome/Application/chrome.exe`
].find(p=>fs.existsSync(p));
if(!options.encode&&(!chrome||!fs.existsSync(chrome)))throw new Error('Chrome not found. Set CHROME_PATH or --chrome');
const output=path.resolve(root,options.out||(options.stills?path.join(root,'out/stills'):path.join(root,options.draft?'out/draft.mp4':'out/video.mp4')));
if(options.stills&&(options.frames||options.resume||options.start!==undefined||options.end!==undefined))throw new Error('Do not combine still timestamps with frame ranges');
if(options.resume&&!options.frames)throw new Error('--resume requires --frames');
if(cfg.engine==='remotion'&&options.resume)throw new Error('PNG resume uses Canvas/HTML/Three; Remotion accepts frame ranges');
const framesDir=options.frames?path.resolve(root,options.frames):options['part-frames']?path.join(root,'out/frames'):null;
const captureMode=cfg.capture||(['canvas','three'].includes(cfg.engine)?'canvas':'screenshot');
if(!['canvas','screenshot'].includes(captureMode)||(captureMode==='canvas'&&!['canvas','three'].includes(cfg.engine)))throw new Error('Invalid capture mode for this engine');
const htmlRaster=cfg.engine==='html'?(cfg.htmlRaster||'cpu'):null;
const tracked=!!framesDir;
const loadedFiles=new Set(),fileHashes=new Map();
let renderRecordTime=0;
async function recordRender(kind,artifacts,range={start,end}){
 const directory=path.join(root,'analysis/renders');fs.mkdirSync(directory,{recursive:true});
 const record={schema:'code-video-render/3',time:new Date().toISOString(),kind,engine:cfg.engine,startFrame:range.start,endFrame:range.end,
  deliveryStatus:kind==='draft-video'?'draft':kind.includes('video')?'rendered':kind,
  elapsedMs:Date.now()-runStarted,renderOptions:{previewScale:cfg.engine==='remotion'&&options.scale===undefined?'project/default':previewScale,preset:cfg.engine==='remotion'&&!options.preset?'project/default':preset,concurrency:remotionConcurrency,automaticResources:resources,gl:options.gl||null,htmlRaster},artifacts:artifacts.map(p=>path.resolve(p))};
 renderRecordTime=Math.max(Date.now(),renderRecordTime+1);
 const target=path.join(directory,`${renderRecordTime}-${process.pid}.json`);fs.writeFileSync(target,JSON.stringify(record,null,2)+'\n');
 console.log(JSON.stringify({renderRecord:target}));
}
const mime={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.svg':'image/svg+xml','.woff2':'font/woff2','.woff':'font/woff','.ttf':'font/ttf','.otf':'font/otf','.mp3':'audio/mpeg','.wav':'audio/wav','.m4a':'audio/mp4','.mp4':'video/mp4','.webm':'video/webm','.glb':'model/gltf-binary','.gltf':'model/gltf+json','.wasm':'application/wasm','.hdr':'application/octet-stream','.ktx2':'image/ktx2'};
let server,browser,encoder,temporaryOutput;
function videoTarget(){const ext=path.extname(output)||'.mp4';temporaryOutput=output.slice(0,path.extname(output)?-ext.length:undefined)+`.render-${process.pid}${ext}`;return temporaryOutput;}
function publishVideo(){fs.renameSync(temporaryOutput,output);temporaryOutput=null;}
const errors = [];
const isWithin = file => file === root || file.startsWith(root + path.sep);
const times = options.stills ? options.stills.split(',').map(Number) : null;
if(cfg.engine!=='remotion'&&(times||framesDir))remotionConcurrency=1;
if (times && (times.some(t => !Number.isFinite(t) || t < 0 || t >= N / cfg.fps) || options.stills.split(',').some(t => !t.trim()))) throw new Error('Still times must be within the encoded duration');
const stillName = (i, t) => `${String(i).padStart(3,'0')}-${t.toFixed(3)}.png`;
const timestampFrame=t=>Math.min(N-1,Math.floor(t*cfg.fps+8*Number.EPSILON*Math.max(1,Math.abs(t*cfg.fps))));
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
function fileVersion(file) {
  const st=fs.statSync(file,{bigint:true});
  return [st.dev,st.ino,st.size,st.mtimeNs,st.ctimeNs].join(':');
}
async function hashFile(file) {
  const real=fs.realpathSync(file),version=fileVersion(real),cached=fileHashes.get(real);
  if(cached?.version===version)return cached.task;
  const entry={version};
  entry.task=(async()=>{
    const hash=createHash('sha256');
    for await (const chunk of fs.createReadStream(real))hash.update(chunk);
    const value=hash.digest('hex');
    if(fileVersion(real)!==version&&fileHashes.get(real)===entry)fileHashes.delete(real);
    return value;
  })();
  fileHashes.set(real,entry);
  try{return await entry.task;}
  catch(error){if(fileHashes.get(real)===entry)fileHashes.delete(real);throw error;}
}
async function renderFingerprint() {
  // Lazy images, video frames and dynamic imports may not have been requested
  // at frame zero. Hash project sources on disk, without decoding/preloading them.
  const files=new Set(loadedFiles);
  const omitted=new Set([framesDir,output].filter(Boolean).map(p=>fs.existsSync(p)?fs.realpathSync(p):path.resolve(p)));
  function walk(directory,ancestors=new Set()) {
    const real=fs.realpathSync(directory);
    if(!isWithin(real)||ancestors.has(real)||omitted.has(real))return;
    const visited=new Set(ancestors).add(real);
    for(const entry of fs.readdirSync(directory,{withFileTypes:true})) {
      if(['.git','node_modules','__pycache__','.cache','.venv'].includes(entry.name)||entry.name==='.DS_Store')continue;
      if(directory===root&&['out','analysis'].includes(entry.name))continue;
      const file=path.join(directory,entry.name),target=fs.realpathSync(file);
      if(omitted.has(target)||!isWithin(target))continue;
      const stat=fs.statSync(file);
      if(stat.isDirectory())walk(file,visited);
      else if(stat.isFile())files.add(path.relative(root,file).split(path.sep).join('/'));
    }
  }
  walk(root);
  const hashes=[];
  for(const relative of [...files].sort())hashes.push(['/'+relative.split('/').map(encodeURIComponent).join('/'),await hashFile(path.join(root,relative))]);
  return hashes;
}
async function runCLI(args) {
  await new Promise((resolve, reject) => {
    let diagnostic='';
    const child = spawn(process.execPath, args, {cwd:root, stdio:['inherit','pipe','pipe']});
    for(const [stream,target] of [[child.stdout,process.stdout],[child.stderr,process.stderr]])stream.on('data',chunk=>{target.write(chunk);diagnostic=(diagnostic+chunk).slice(-32768);});
    child.once('error', reject);
    child.once('close', code => code === 0 ? resolve() : reject(Object.assign(new Error(`Render exited ${code}`),{diagnostic})));
  });
}
async function encodeFrames(directory) {
  fs.mkdirSync(path.dirname(output),{recursive:true});
  let pattern='%08d.png';
  if(cfg.engine==='remotion'&&!fs.existsSync(path.join(directory,'00000000.png'))){
    const zero=fs.readdirSync(directory).find(n=>/^element-0+\.png$/.test(n));
    if(!zero)throw Error('Missing frame zero in Remotion PNG sequence');
    pattern='element-%0'+zero.match(/0+/)[0].length+'d.png';
  }
  const cmd=['-hide_banner','-loglevel','error','-xerror','-y','-framerate',String(cfg.fps),'-start_number','0','-i',path.join(directory,pattern)];
  if(audio)cmd.push('-i',audio,'-map','0:v:0','-map','1:a:0','-af','apad','-c:a','aac','-ar','48000','-b:a','192k');
  cmd.push('-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-crf','18','-preset',preset,'-frames:v',String(N),'-t',String(N/cfg.fps),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-movflags','+faststart',videoTarget());
  await new Promise((resolve,reject)=>{
    const child=spawn('ffmpeg',cmd,{cwd:root,stdio:'inherit'});
    child.once('error',reject);child.once('close',code=>code===0?resolve():reject(Error('FFmpeg exited '+code)));
  });
  publishVideo();await recordRender(options.draft?'draft-video':'video',[output]);
  console.log(JSON.stringify({output,frames:N}));
}
// Reuse the pinned CLI's config/bundler/renderer path, including project
// overrides and input props. Other installed versions retain their original CLI.
async function remotionStills(cli,common,version) {
  if(version!=='4.0.534')return false;
  const savedArgv=process.argv,savedCwd=process.cwd();
  const cleanup=[];
  let operationError;
  process.argv=[process.execPath,cli,'still',cfg.entry,cfg.composition||'Main',path.join(output,stillName(0,times[0])),...common,`--frame=${timestampFrame(times[0])}`];
  process.chdir(root);
  try {
    const fromCli=createRequire(cli);
    const {CliInternals}=fromCli('@remotion/cli');
    const {RenderInternals}=fromCli('@remotion/renderer');
    const {BrowserSafeApis}=fromCli('@remotion/renderer/client');
    const {NoReactInternals}=fromCli('remotion/no-react');
    const {bundleOnCliOrTakeServeUrl}=fromCli('./dist/setup-cache.js');
    const {getRendererPortFromConfigFileAndCliFlag}=fromCli('./dist/config/preview-server.js');
    const remotionRoot=RenderInternals.findRemotionRoot();
    const logLevel=await CliInternals.initializeCli(remotionRoot);
    const commandLine=CliInternals.parsedCli;
    const value=(name,...args)=>BrowserSafeApis.options[name].getValue({commandLine},...args).value;
    const {envVariables,inputProps}=CliInternals.getCliOptions({isStill:true,logLevel,indent:false});
    const serializedInputPropsWithCustomSchema=NoReactInternals.serializeJSONWithSpecialTypes({data:inputProps,indent:undefined,staticBase:null}).serializedString;
    const chromiumOptions={disableWebSecurity:value('disableWebSecurityOption'),enableMultiProcessOnLinux:value('enableMultiprocessOnLinuxOption'),gl:value('glOption'),headless:value('headlessOption'),ignoreCertificateErrors:value('ignoreCertificateErrorsOption'),userAgent:value('userAgentOption'),darkMode:value('darkModeOption')};
    const browserExecutable=value('browserExecutableOption'),chromeMode=value('chromeModeOption'),scale=value('scaleOption'),port=getRendererPortFromConfigFileAndCliFlag();
    const timeoutInMilliseconds=value('delayRenderTimeoutInMillisecondsOption');
    const offthreadVideoCacheSizeInBytes=value('offthreadVideoCacheSizeInBytesOption'),offthreadVideoThreads=value('offthreadVideoThreadsOption'),binariesDirectory=value('binariesDirectoryOption'),mediaCacheSizeInBytes=value('mediaCacheSizeInBytesOption');
    const {urlOrBundle,cleanup:cleanupBundle}=await bundleOnCliOrTakeServeUrl({
      fullPath:path.resolve(root,cfg.entry),remotionRoot,publicDir:value('publicDirOption'),onProgress:()=>{},indentOutput:false,logLevel,
      onDirectoryCreated:dir=>cleanup.push(()=>RenderInternals.deleteDirectory(dir)),quietProgress:true,quietFlag:CliInternals.quietFlagProvided(),outDir:null,gitSource:null,
      bufferStateDelayInMilliseconds:null,maxTimelineTracks:null,publicPath:value('publicPathOption'),audioLatencyHint:value('audioLatencyHintOption'),askAIEnabled:value('askAIOption'),keyboardShortcutsEnabled:value('keyboardShortcutsOption'),rspack:value('rspackOption'),shouldCache:value('bundleCacheOption'),bundlerOverride:null,rspackOverride:null,webpackOverride:null
    });
    cleanup.push(cleanupBundle);
    const sharedBrowser=await RenderInternals.internalOpenBrowser({browser:'chrome',browserExecutable,chromiumOptions,forceDeviceScaleFactor:scale,indent:false,viewport:null,logLevel,onBrowserDownload:()=>{},chromeMode});
    cleanup.push(()=>sharedBrowser.close({silent:true}));
    const sharedServer=await RenderInternals.prepareServer({offthreadVideoThreads:offthreadVideoThreads??RenderInternals.DEFAULT_RENDER_FRAMES_OFFTHREAD_VIDEO_THREADS,indent:false,port,remotionRoot,logLevel,webpackConfigOrServeUrl:urlOrBundle,offthreadVideoCacheSizeInBytes,binariesDirectory,forceIPv4:false,sampleRate:48000});
    cleanup.push(()=>sharedServer.closeServer(false));
    const shared={browserExecutable,chromiumOptions,envVariables,indent:false,serializedInputPropsWithCustomSchema,port,puppeteerInstance:sharedBrowser,logLevel,server:sharedServer,offthreadVideoCacheSizeInBytes,offthreadVideoThreads,binariesDirectory,onBrowserDownload:()=>{},chromeMode,mediaCacheSizeInBytes};
    const {config}=await CliInternals.getCompositionWithDimensionOverride({...shared,height:value('overrideHeightOption'),width:value('overrideWidthOption'),fps:value('overrideFpsOption'),durationInFrames:value('overrideDurationOption'),args:[cfg.composition||'Main',path.join(output,stillName(0,times[0]))],compositionIdFromUi:null,serveUrlOrWebpackUrl:urlOrBundle,timeoutInMilliseconds});
    const serializedResolvedPropsWithCustomSchema=NoReactInternals.serializeJSONWithSpecialTypes({data:config.props,indent:undefined,staticBase:null}).serializedString;
    const imageFormat=CliInternals.determineFinalStillImageFormat({configuredImageFormat:value('stillImageFormatOption'),downloadName:null,outName:path.join(output,stillName(0,times[0])),isLambda:false,fromUi:null}).format;
    const {handleOnArtifact}=fromCli('./dist/on-artifact.js');
    for(let i=0;i<times.length;i++){
      const {onArtifact}=handleOnArtifact({artifactState:{received:[]},compositionId:config.id,onProgress:()=>{}});
      await RenderInternals.internalRenderStill({...shared,composition:config,frame:timestampFrame(times[i]),output:path.join(output,stillName(i,times[i])),serveUrl:urlOrBundle,jpegQuality:value('jpegQualityOption'),imageFormat,timeoutInMilliseconds,scale,overwrite:value('overwriteOption',true),cancelSignal:null,onBrowserLog:null,serializedResolvedPropsWithCustomSchema,onArtifact,onDownload:()=>{},onLog:()=>{},licenseKey:value('publicLicenseKeyOption'),isProduction:null});
    }
    return true;
  } catch(error) {operationError=error;throw error;}
  finally {
    let cleanupError;
    for(const close of cleanup.reverse())try {await close();}catch(error){cleanupError??=error;}
    process.argv=savedArgv;process.chdir(savedCwd);
    if(!operationError&&cleanupError)throw cleanupError;
  }
}

async function main() {
  if(options.encode)return encodeFrames(framesDir);
  if (cfg.engine === 'remotion') {
    if (options.audio) throw new Error('For Remotion, place audio in public/ and set video.json audio');
    const packagePath = require.resolve('@remotion/cli/package.json');
    const pkg = JSON.parse(fs.readFileSync(packagePath, 'utf8'));
    const cli = path.resolve(path.dirname(packagePath), pkg.bin.remotion);
    // Remotion CLI --scale changes output sampling; DOM DPR is not used on this path.
    const common = [...(options.scale!==undefined?[`--scale=${previewScale}`]:[]),`--browser-executable=${chrome}`, '--chrome-mode=chrome-for-testing', ...(options.gl ? [`--gl=${options.gl}`] : [])];
    if (times) {
      fs.mkdirSync(output, {recursive:true});
      if(!await remotionStills(cli,common,pkg.version))
        for (let i=0; i<times.length; i++) await runCLI([cli, 'still', cfg.entry, cfg.composition || 'Main', path.join(output, stillName(i, times[i])), ...common, `--frame=${timestampFrame(times[i])}`]);
    } else {
      fs.mkdirSync(framesDir || path.dirname(output), {recursive:true});
      const target=framesDir||videoTarget();
      for(;;)try{
        await runCLI([cli, 'render', cfg.entry, cfg.composition || 'Main', target, ...common, `--concurrency=${remotionConcurrency}`, '--disable-shared-memory-capture', `--frames=${start}-${end-1}`, ...(framesDir ? ['--sequence', '--image-format=png'] : ['--codec=h264', '--pixel-format=yuv420p', '--color-space=bt709', '--crf=18',...(options.preset?[`--x264-preset=${preset}`]:[])])]);
        break;
      }catch(error){
        if(!resources||remotionConcurrency<=1||!isMemoryFailure(error.diagnostic||''))throw error;
        remotionConcurrency=Math.max(1,Math.floor(remotionConcurrency/2));
        console.error(`Memory allocation failed; retrying with ${remotionConcurrency} render workers.`);
      }
      if(!framesDir)publishVideo();
    }
    const artifacts=times?times.map((t,i)=>path.join(output,stillName(i,t))):framesDir?fs.readdirSync(framesDir).filter(n=>n.endsWith('.png')).map(n=>path.join(framesDir,n)):[output];
    await recordRender(times?'stills':framesDir?'frames':options.draft?'draft-video':'video',artifacts);
    return;
  }
  // Native engines use separate pages/processes: simultaneous frames never share mutable page state.
  if(!times&&!framesDir&&start===0&&end===N&&remotionConcurrency>1){
    const workers=resources?Math.min(remotionConcurrency,Math.max(1,Math.floor(N/Math.max(120,cfg.fps*3)))):remotionConcurrency;
    if(workers>1){
      const capture=await captureParallel({root,script:fileURLToPath(import.meta.url),start,end,workers,chrome,automatic:!!resources,previewScale});
      remotionConcurrency=capture.workers;
      try{await encodeFrames(capture.directory);}finally{capture.cleanup();}
      return;
    }
    remotionConcurrency=1;
  }
  const puppeteer = require('puppeteer-core');
  server = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://localhost');
      if(url.pathname==='/favicon.ico'){res.writeHead(204);return res.end();}
      let file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
      if (!isWithin(file)) {res.writeHead(403); return res.end();}
      if (fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
      const real = fs.realpathSync(file);
      // Allow node_modules symlinks for workspace development, other symlinks remain confined.
      if (!isWithin(real) && !file.startsWith(path.join(root, 'node_modules') + path.sep)) {res.writeHead(403); return res.end();}
      const relative=path.relative(root,file).split(path.sep).join('/');
      loadedFiles.add(relative);
      if(tracked)await hashFile(file);
      res.setHeader('Content-Type', mime[path.extname(file)] || 'application/octet-stream');
      const size = fs.statSync(file).size;
      res.setHeader('Accept-Ranges', 'bytes');
      const range = req.headers.range;
      if (range) {
        const match = /^bytes=(\d+)-(\d*)$/.exec(range);
        const start = match ? Number(match[1]) : NaN;
        const end = match && match[2] ? Math.min(Number(match[2]), size - 1) : size - 1;
        if (!Number.isFinite(start) || start < 0 || start > end) {res.writeHead(416, {'Content-Range':`bytes */${size}`}); return res.end();}
        res.writeHead(206, {'Content-Range':`bytes ${start}-${end}/${size}`, 'Content-Length':end-start+1});
        fs.createReadStream(file, {start,end}).on('error', () => res.destroy()).pipe(res);
      } else {
        res.setHeader('Content-Length', size);
        fs.createReadStream(file).on('error', () => res.destroy()).pipe(res);
      }
    } catch {res.writeHead(404); res.end();}
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const base = `http://127.0.0.1:${server.address().port}`;
  const browserArgs=['--autoplay-policy=no-user-gesture-required'];
  // HTML/SVG capture defaults to CPU after a tiled one-frame screenshot failure.
  // HTML containing GPU-dependent content may explicitly choose htmlRaster:auto.
  // Other engines keep their own raster policy; this never chooses an engine.
  if(cfg.canvasRaster==='cpu'||htmlRaster==='cpu')browserArgs.push('--disable-gpu');
  browser = await puppeteer.launch({executablePath:chrome, headless:true, args:browserArgs});
  const page = await browser.newPage();
  // DPR scales DOM screenshots, not the Canvas/WebGL drawing buffer.
  // Canvas/Three readback is scaled explicitly below; layout stays at cfg dimensions.
  await page.setViewport({width:cfg.width, height:cfg.height, deviceScaleFactor:previewScale});
  let failStartup;
  const startupFailure=new Promise((_,reject)=>{failStartup=reject;});
  startupFailure.catch(()=>{});
  page.on('pageerror', e => {errors.push(e.message);failStartup?.(new Error('Project startup: '+e.message));});
  page.on('response', response => {if(response.status()>=400) errors.push('HTTP '+response.status()+': '+response.url().split('?')[0]);});
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = req.url();
    if (url.startsWith(base + '/') || /^(data:|blob:|about:)/.test(url)) req.continue();
    else {errors.push(`External request blocked: ${url.split('?')[0]}`); req.abort();}
  });
  try {await Promise.race([startupFailure,(async()=>{
    await page.goto(new URL(cfg.entry, base + '/').href, {waitUntil:'networkidle0', timeout:60000});
    await page.waitForFunction(() => window.__ready === true, {timeout:60000});
  })()]);}
  catch(e) {throw new Error(errors.length ? errors.join('\n') : 'Project did not become ready: '+e.message);}
  finally {failStartup=null;}
  await page.evaluate(async () => {
    await document.fonts.ready;
    await Promise.all([...document.images].map(async img=>{
      if(!img.complete)await new Promise((resolve,reject)=>{
        img.addEventListener('load',resolve,{once:true});
        img.addEventListener('error',()=>reject(new Error('Image failed: '+img.currentSrc)),{once:true});
      });
      if(!img.naturalWidth)throw new Error('Empty image: '+img.currentSrc);
      await img.decode();
    }));
  });
  const selector = cfg.engine === 'html'  ? cfg.frameSelector : cfg.canvasSelector;
  const dimensions = await page.$eval(selector, (c, cfg) => {
    if (cfg.engine !== 'html' && !(c instanceof HTMLCanvasElement)) throw new Error('Selected element is not a canvas');
    c.style.position='fixed'; c.style.left='0'; c.style.top='0';
    c.style.width=cfg.width+'px'; c.style.height=cfg.height+'px';
    c.style.maxWidth='none'; c.style.maxHeight='none'; c.style.display='block';
    document.body.style.margin = '0';
    if (cfg.transparent) {document.body.style.background='transparent'; document.documentElement.style.background='transparent';}
    const box=c.getBoundingClientRect();
    return cfg.engine === 'html' ? [box.width,box.height] : [c.width,c.height];
  }, cfg);
  if (dimensions[0] !== cfg.width || dimensions[1] !== cfg.height) throw new Error(`Frame dimensions ${dimensions.join('x')} differ from video.json ${cfg.width}x${cfg.height}`);
  const canvas = await page.$(selector);
  async function frame(t) {
    await page.evaluate(async t => {
      if (typeof window.render !== 'function') throw new Error('Expected window.render(t)');
      await window.render(t);
    }, t);
    if (errors.length) throw new Error(errors.join('\n'));
    if (captureMode === 'canvas') {
      // Keep original canvas/WebGL rendering resolution, then downsample PNG.
      // Lower DPR alone does not reduce Three's offscreen GPU workload.
      const png = await canvas.evaluate((el,scale) => {
        if(scale===1)return el.toDataURL('image/png');
        const target=document.createElement('canvas');target.width=el.width*scale;target.height=el.height*scale;
        target.getContext('2d').drawImage(el,0,0,target.width,target.height);return target.toDataURL('image/png');
      },previewScale);
      if (!png.startsWith('data:image/png;base64,')) throw new Error('Canvas PNG readback failed');
      return Buffer.from(png.slice('data:image/png;base64,'.length), 'base64');
    }
    if(cfg.engine==='html') return page.screenshot({type:'png',omitBackground:!!cfg.transparent,captureBeyondViewport:false,clip:{x:0,y:0,width:cfg.width,height:cfg.height}});
    return canvas.screenshot({type:'png', omitBackground:!!cfg.transparent});
  }
  if (times) {
    fs.mkdirSync(output, {recursive:true});
    for (let i = 0; i < times.length; i++) fs.writeFileSync(path.join(output, stillName(i, times[i])), await frame(timestampFrame(times[i]) / cfg.fps));
    await recordRender('stills',times.map((t,i)=>path.join(output,stillName(i,t))));
    console.log(JSON.stringify({stills:times.length, output}));
    return;
  }
  if (framesDir) {
    fs.mkdirSync(framesDir, {recursive:true});
    const segmented=Number(options['part-frames']||0);
    const manifestFile=path.join(framesDir,'render-signature.json');
    const resume=options.resume||!!(segmented&&fs.existsSync(manifestFile));
    const fingerprint = await renderFingerprint();
    const signature = JSON.stringify({schema:2,cfg, previewScale,fingerprint, entry:fs.readFileSync(path.join(root,cfg.entry),'utf8'), renderer:fs.readFileSync(new URL(import.meta.url),'utf8'), chrome:await browser.version()});
    if (resume && (!fs.existsSync(manifestFile) || fs.readFileSync(manifestFile,'utf8') !== signature)) throw new Error('Resume inputs changed or signature missing; use a fresh directory');
    if (!resume && fs.readdirSync(framesDir).length) throw new Error('Frame directory is not empty; use --resume or a fresh directory');
    fs.writeFileSync(manifestFile,signature);
    const hashesFile=path.join(framesDir,'render-frames.json'),signatureSha256=digest(signature);
    let ledger={schema:'code-video-frames/1',signatureSha256,frames:{}};
    if(resume&&fs.existsSync(hashesFile)) {
      try {const saved=JSON.parse(fs.readFileSync(hashesFile,'utf8'));if(saved.signatureSha256===signatureSha256&&saved.frames&&typeof saved.frames==='object'&&!Array.isArray(saved.frames))ledger=saved;}catch{}
    }
    const saveLedger=()=>{fs.writeFileSync(hashesFile+'.tmp',JSON.stringify(ledger));fs.renameSync(hashesFile+'.tmp',hashesFile);};
    try {
      for(let first=start;first<end;first+=segmented||end-start){
        const last=Math.min(end,first+(segmented||end-start));
        for (let i=first;i<last;i++) {
          const name=`${String(i).padStart(8,'0')}.png`,file=path.join(framesDir,name);
          if (resume && fs.existsSync(file) && ledger.frames[name] && await hashFile(file)===ledger.frames[name]) continue;
          const png=await frame(i/cfg.fps); fs.writeFileSync(file+'.tmp',png); fs.renameSync(file+'.tmp',file);
          ledger.frames[name]=digest(png);
          if((i-first+1)%32===0)saveLedger();
        }
        if(segmented){
          saveLedger();
          await recordRender('frames',Array.from({length:last-first},(_,i)=>path.join(framesDir,`${String(i+first).padStart(8,'0')}.png`)),{start:first,end:last});
          console.log(JSON.stringify({framesDir,start:first,end:last}));
        }
      }
    } finally {saveLedger();}
    if(segmented)return encodeFrames(framesDir);
    await recordRender('frames',Array.from({length:end-start},(_,i)=>path.join(framesDir,`${String(i+start).padStart(8,'0')}.png`)));
    console.log(JSON.stringify({framesDir,start,end}));
    return;
  }
  if (cfg.transparent) throw new Error('Transparent output requires --frames or --stills; MP4 has no alpha');
  fs.mkdirSync(path.dirname(output), {recursive:true});
  const args = ['-hide_banner','-loglevel','error','-xerror','-y','-f','image2pipe','-framerate',String(cfg.fps),'-c:v','png','-i','pipe:0'];
  if (audio) args.push('-ss',String(start/cfg.fps),'-i',audio,'-map','0:v:0','-map','1:a:0','-af','apad','-c:a','aac','-b:a','192k','-ar','48000');
  args.push('-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709','-c:v','libx264','-crf','18','-preset',preset,'-r',String(cfg.fps),'-t',String((end-start) / cfg.fps),'-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-x264-params','colorprim=bt709:transfer=bt709:colormatrix=bt709:fullrange=off','-movflags','+faststart',videoTarget());
  encoder = spawn('ffmpeg',args,{stdio:['pipe','ignore','pipe']});
  let stderr = '';
  encoder.stderr.on('data', data => {stderr = (stderr + data).slice(-16000);});
  let encodeError;
  encoder.stdin.on('error', e => {encodeError = e;});
  const done = new Promise((resolve,reject) => {
    encoder.once('error',reject);
    encoder.once('close',code => code === 0 ? resolve() : reject(new Error(`FFmpeg exited ${code}: ${stderr}`)));
  });
  // Register immediately so an early encoder failure never becomes an unhandled rejection.
  done.catch(e => {encodeError = e;});
  for (let i = start; i < end; i++) {
    const png = await frame(i / cfg.fps);
    if (encodeError) throw encodeError;
    if (!encoder.stdin.write(png)) await Promise.race([once(encoder.stdin,'drain'), done.then(() => {throw new Error('FFmpeg closed before all frames were written');})]);
    if (i % Math.max(1,Math.round(cfg.fps * 2)) === 0) console.log(`Rendered ${i+1}/${N}`);
  }
  encoder.stdin.end();
  await done;
  encoder = null;
  publishVideo();
  await recordRender(options.draft?'draft-video':'video',[output]);
  console.log(JSON.stringify({output, frames:end-start, duration:(end-start)/cfg.fps, startFrame:start, audio:!!audio,
    deliveryStatus:options.draft?'draft':'rendered'}));
}
try {await main();}
catch (e) {console.error(e.stack || e); process.exitCode=1;}
finally {
  if (encoder?.pid && encoder.exitCode === null && encoder.signalCode === null) {
    const aborted=once(encoder,'close').catch(()=>{});
    encoder.stdin.destroy();encoder.kill('SIGKILL');await aborted;
  }
  if(temporaryOutput)fs.rmSync(temporaryOutput,{force:true});
  if (browser) await browser.close();
  if (server) await new Promise(resolve => server.close(resolve));
}
