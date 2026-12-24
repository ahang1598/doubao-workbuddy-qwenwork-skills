import {ease} from './shared/time/timing.js';
// Replace this draft with topic-specific DOM/SVG choreography.
export async function create({cfg,stage,TYPE}) {
  const label=document.createElement('div');stage.append(label);
  label.style.cssText=`position:absolute;inset:0;display:grid;place-items:center;background:${cfg.theme?.bg||'#fff'};color:${cfg.theme?.ink||'#111'};font-size:${cfg.width/30}px`;
  label.style.fontFamily='monospace'; // Diagnostic label, not the film typography.
  return {registry:{main:Object.assign(({shot,progress})=>{label.style.transform=`translateY(${ease(progress)*cfg.height*.03}px)`;label.textContent='DRAFT — implement the shot event';},{draft:true})}};
}
