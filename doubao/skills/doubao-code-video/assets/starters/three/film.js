import {createThreeCaptions} from './shared/type/caption-layer.js';
import {installBrowserProgram} from './shared/choreography/shot-program.js';
import {initFonts,fontOptionsFromConfig,TYPE} from './shared/type/typography.js';
import * as THREE from 'three';
const cfg=await fetch('./video.json').then(r=>r.json()),W=cfg.width,H=cfg.height;
await initFonts(fontOptionsFromConfig(cfg));
const canvas=document.querySelector('#frame');canvas.width=W;canvas.height=H;
if(cfg.creationKind==='production'){
  const program=await installBrowserProgram({cfg,stage:canvas,TYPE,THREE});
  window.__ready=false;
  const initial=program.sample(0),captions=createThreeCaptions({THREE,cfg,timeline:initial.timeline,TYPE});
  const drawPicture=window.render;
  window.render=async t=>{
    await drawPicture(t);
    const env=program.sample(Math.min(program.info.totalFrames-1,Math.max(0,Math.round(t*cfg.fps))));
    captions.draw(env.time,env.context.renderer);
  };
  await window.render(0);window.__ready=true;
}else throw Error('Use creationKind:production with an authored shot program');
