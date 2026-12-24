import {createHtmlCaptions} from './shared/type/caption-layer.js';
import {installBrowserProgram} from './shared/choreography/shot-program.js';
import {initFonts,fontOptionsFromConfig,TYPE} from './shared/type/typography.js';
const cfg=await fetch('./video.json').then(r=>r.json());
await initFonts(fontOptionsFromConfig(cfg));
const stage=document.querySelector('#stage'),frame=document.querySelector('#frame');
frame.style.width=cfg.width+'px';frame.style.height=cfg.height+'px';
if(cfg.creationKind==='production'){
 stage.replaceChildren();stage.style.transform='none';stage.style.width=cfg.width+'px';stage.style.height=cfg.height+'px';
 const program=await installBrowserProgram({cfg,stage,TYPE});
 window.__ready=false;
 const captions=createHtmlCaptions({frame,cfg,timeline:program.sample(0).timeline,TYPE});
 const drawPicture=window.render;
 window.render=async t=>{await drawPicture(t);captions.draw(program.sample(Math.min(program.info.totalFrames-1,Math.max(0,Math.round(t*cfg.fps)))).time);};
 await window.render(0);window.__ready=true;
}else if(cfg.creationKind==='engine-smoke'){
// Responsive composition rather than center-cropping the wide design.
if(cfg.height>cfg.width){
 stage.style.width='900px';stage.style.height='1600px';stage.style.transform=`scale(${cfg.width/900},${cfg.height/1600})`;
 const style=document.createElement('style');style.textContent=`h1{top:170px;font-size:100px;width:740px}.counter{display:none}.sub{top:440px}.orb{left:250px;top:710px}.core{left:350px;top:810px}.track{bottom:170px;right:90px}.module{font-size:24px}.second h1{font-size:114px;top:330px;width:740px}.second .sub{top:770px;width:740px}.pulse{width:720px}`;document.head.append(style);
}else stage.style.transform=`scale(${cfg.width/1600},${cfg.height/900})`;
if(cfg.title)document.querySelector('#title').firstChild.textContent=cfg.title;
document.querySelector('#frame').style.fontFamily=TYPE.FAMILY.ui;
for(const h of document.querySelectorAll('h1'))h.style.fontFamily=TYPE.FAMILY.display;
const D=cfg.duration,split=D*.53,tl=gsap.timeline({paused:true});
tl.fromTo('h1#title',{y:100,opacity:0},{y:0,opacity:1,duration:D*.09,ease:'power3.out'},0)
.fromTo('.sub:not(.second .sub)',{y:30,opacity:0},{y:0,opacity:1,duration:D*.07},D*.07)
.fromTo('.orb',{scale:.15,rotation:-90,opacity:0},{scale:1,rotation:0,opacity:1,duration:D*.12,ease:'power3.out'},D*.08)
.fromTo('.core',{scale:0},{scale:1,duration:D*.12,ease:'back.out(1.4)'},D*.11)
.fromTo('.module',{y:40,opacity:0},{y:0,opacity:1,duration:D*.06,stagger:D*.035},D*.18)
.fromTo('.pulse',{scaleX:0},{scaleX:1,duration:split,ease:'none'},0)
.to('.orb',{rotation:60,duration:split-D*.2,ease:'none'},D*.2)
.to('.wipe',{xPercent:100,duration:D*.045,ease:'power2.in'},split-D*.045)
.set('.second',{visibility:'visible'},split)
.fromTo('.second h1',{y:100,opacity:0},{y:0,opacity:1,duration:D*.1,ease:'power3.out',immediateRender:false},split)
.fromTo('.second .sub',{y:35,opacity:0},{y:0,opacity:1,duration:D*.07,immediateRender:false},split+D*.09)
.fromTo('.ball',{x:0},{x:cfg.height>cfg.width?580:1280,duration:D*.23,ease:'power2.inOut',immediateRender:false},split+D*.15);
window.render=t=>{tl.seek(Math.max(0,Math.min(D,t)),false);};
await document.fonts.ready;window.render(0);window.__ready=true;

}else throw Error('Choose creationKind:production with an authored program, or explicitly engine-smoke for the diagnostic demo');
