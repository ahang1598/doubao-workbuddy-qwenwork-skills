import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {spawnSync} from 'node:child_process';
import puppeteer from 'puppeteer-core';
import {buildReference} from './build.mjs';
import {assertSourceIdentity,hash} from './contract.mjs';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
async function run(){
  const overwrite=process.argv.slice(2).includes('--overwrite');
  if(process.argv.slice(2).some(a=>a!=='--overwrite'))throw new Error('Only --overwrite is supported; edit reference-plan.json for timeline changes');
  const built=await buildReference(root),video=built.plan.video,frames=video.fps*video.durationSec;
  const executablePath=process.env.CODE_VIDEO_BROWSER_EXECUTABLE,ffmpeg=process.env.FFMPEG_PATH;
  if(!executablePath||!path.isAbsolute(executablePath)||!fs.existsSync(executablePath))throw new Error('Set CODE_VIDEO_BROWSER_EXECUTABLE to an installed Chrome/Chromium executable');
  if(!ffmpeg||!path.isAbsolute(ffmpeg)||!fs.existsSync(ffmpeg))throw new Error('Set FFMPEG_PATH to a local FFmpeg executable');
  const args=JSON.parse(process.env.CODE_VIDEO_BROWSER_ARGS_JSON||'[]');if(!Array.isArray(args)||args.some(a=>typeof a!=='string'))throw new Error('Invalid browser argument array');
  const out=path.join(root,'out');
  if(fs.existsSync(out)&&fs.lstatSync(out).isSymbolicLink())throw new Error('UNSAFE_OUTPUT: out cannot be a symlink');
  fs.mkdirSync(out,{recursive:true});
  for(const name of ['render.mp4','render-result.json','frames'])if(fs.existsSync(path.join(out,name))&&!overwrite)throw new Error('OUTPUT_EXISTS: use --overwrite for an intentional replacement');
  for(const name of ['render.mp4','render-result.json','frames'])if(fs.existsSync(path.join(out,name))&&fs.lstatSync(path.join(out,name)).isSymbolicLink())throw new Error('UNSAFE_OUTPUT: linked output '+name);
  if(overwrite&&fs.existsSync(path.join(out,'frames'))&&fs.readdirSync(path.join(out,'frames')).some(name=>!/^frame-\d{6}\.png$/.test(name)||!fs.lstatSync(path.join(out,'frames',name)).isFile()))throw new Error('UNSAFE_OUTPUT: frames contains unrelated files');
  const temp=fs.mkdtempSync(path.join(out,'.capture-'));fs.mkdirSync(path.join(temp,'frames'));fs.writeFileSync(path.join(temp,'index.html'),built.html);
  let browser;const errors=[];let state;
  try{
    browser=await puppeteer.launch({executablePath,headless:true,pipe:process.env.CODE_VIDEO_BROWSER_PIPE==='1',args});
    const page=await browser.newPage();page.on('pageerror',e=>errors.push(e.message));
    await page.setViewport({width:video.width,height:video.height,deviceScaleFactor:1});
    await page.setRequestInterception(true);page.on('request',request=>{const u=request.url();if(u.startsWith('file:')||u.startsWith('data:')||u.startsWith('blob:'))request.continue();else request.abort();});
    await page.goto(pathToFileURL(path.join(temp,'index.html')).href,{waitUntil:'load'});
    await page.waitForFunction(()=>window.__approvedReady||window.__approvedError,{timeout:30000});
    const startup=await page.evaluate(()=>window.__approvedError);if(startup)throw new Error(startup);
    for(let frame=0;frame<frames;frame++){
      await page.evaluate(n=>window.__approvedFrame(n),frame);
      if(errors.length)throw new Error(errors.join('\n'));
      state=await page.evaluate(()=>window.__approvedState());
      if(state.visibleControls)throw new Error('VISIBLE_APPLICATION_CONTROLS: video must not contain operating controls');
      if(!state.canvases.some(c=>c.width===video.width&&c.height===video.height&&c.cssWidth===video.width&&c.cssHeight===video.height))throw new Error('NATIVE_SCENE_CANVAS_MISSING');
      await page.screenshot({path:path.join(temp,'frames',`frame-${String(frame).padStart(6,'0')}.png`),type:'png'});
      if(frame%30===0||frame===frames-1)console.log(`Captured ${frame+1}/${frames}`);
    }
    await page.evaluate(()=>window.__approvedDispose());
    if(assertSourceIdentity(root).planHash!==built.planHash)throw new Error('PLAN_CHANGED_DURING_RENDER');
    const encoded=spawnSync(ffmpeg,['-hide_banner','-loglevel','error','-nostdin','-y','-framerate',String(video.fps),'-i',path.join(temp,'frames/frame-%06d.png'),'-frames:v',String(frames),'-an','-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',path.join(temp,'render.mp4')],{encoding:'utf8'});
    if(encoded.status!==0)throw new Error('VIDEO_ENCODING_FAILED: '+encoded.stderr?.slice(-800));
    const receipt={schemaVersion:1,status:'visual-video-rendered',reference:built.plan.reference,sourceId:built.profile.sourceId,sourceIdentityVerified:true,sourceHashes:built.profile,
      planSha256:built.planHash,bundleSha256:built.bundleHash,video:{...video,frames},output:'out/render.mp4',outputSha256:hash(fs.readFileSync(path.join(temp,'render.mp4'))),
      sourceRasterPolicy:'Approved renderer and original simulation-grid interpolation retained; final viewport and scene canvas captured at native size.',
      referenceState:state,artifactRole:'visual-only',deliveryReady:false,audioConnectionPending:true};
    fs.writeFileSync(path.join(temp,'render-result.json'),JSON.stringify(receipt,null,2));
    for(const name of ['render.mp4','render-result.json','frames']){if(overwrite&&fs.existsSync(path.join(out,name)))fs.rmSync(path.join(out,name),{recursive:true});fs.renameSync(path.join(temp,name),path.join(out,name));}
    console.log(JSON.stringify({status:receipt.status,reference:receipt.reference,frames,output:receipt.output,deliveryReady:false}));
  }finally{if(browser)await browser.close();fs.rmSync(temp,{recursive:true,force:true});}
}
run().catch(error=>{console.error(error.message);process.exitCode=1;});
