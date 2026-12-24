import {ease} from './shared/time/timing.js';
// Replace this draft with topic-specific drawing. Registry names match production.shots.
// Reuse production.objects/design and shot.staging; timeline.events owns event frames.
// In create: load resources, measure text, compile tracks; state samples absolute frames.
export async function create({cfg,stage,TYPE}) {
  const ctx=stage.getContext('2d');
  return {context:{ctx},registry:{main:Object.assign(({shot,localTime,progress})=>{
    ctx.clearRect(0,0,cfg.width,cfg.height);ctx.fillStyle=cfg.theme?.bg||'#fff';ctx.fillRect(0,0,cfg.width,cfg.height);
    ctx.fillStyle=cfg.theme?.ink||'#111';ctx.textAlign='center';ctx.font=`${cfg.width/30}px monospace`;
    ctx.fillText('DRAFT — implement the shot event',cfg.width/2,cfg.height/2+ease(progress)*cfg.height*.03);
  },{draft:true})}};
}
