const randomFor=seed=>{let n=seed>>>0;return()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296;};};
function interpolate(track,time,fields,smooth=false){
  if(time<=track[0].timeSec)return {...track[0]};
  let a=track[0],b=a;for(const k of track){if(k.timeSec<=time)a=k;else{b=k;break;}b=a;}
  if(a===b)return {...a};
  let t=(time-a.timeSec)/(b.timeSec-a.timeSec);if(smooth)t=t*t*(3-2*t);
  const result={...a};for(const field of fields)result[field]=a[field]+(b[field]-a[field])*t;return result;
}
export async function installCapture(factory,plan){
  const container=document.getElementById('scene');let instance,last=-1,commandIndex=0;
  function create(){
    instance?.dispose();container.replaceChildren();
    instance=factory(container,{video:true,seed:plan.seed,random:randomFor(plan.seed)});
    if(instance.debug?.().error||instance.debug?.().ready===false)throw new Error('APPROVED_RENDERER_NOT_READY');
    instance.start();last=-1;commandIndex=0;
  }
  create();await document.fonts.ready;
  window.__approvedFrame=async frame=>{
    if(!Number.isInteger(frame)||frame<0||frame>=plan.video.fps*plan.video.durationSec)throw new Error('INVALID_CAPTURE_FRAME');
    if(frame<last)create();
    for(let n=last+1;n<=frame;n++){
      const time=n/plan.video.fps;
      if(plan.reference==='mojing-v2'){
        const p=interpolate(plan.motion.pointer,time,['x','y']);
        instance.pointerAt(p.x,p.y,{down:p.down??false,shift:p.shift??false,color:p.color??0,breakStroke:n===0||!!p.breakStroke});
        while(commandIndex<plan.motion.commands.length&&plan.motion.commands[commandIndex].timeSec<=time+1e-9)instance.command(plan.motion.commands[commandIndex++].value);
        instance.captureStep(1000+time*1000);
      }else{
        const p=interpolate(plan.motion.camera,time,['x','z','yaw','pitch'],true);
        instance.setVideoPose(p);instance.captureStep(time*1000);
      }
      last=n;
    }
    return instance.debug();
  };
  window.__approvedState=()=>({reference:plan.reference,lastFrame:last,state:instance.debug(),
    visibleControls:[...document.querySelectorAll('button,input,nav')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(e).visibility!=='hidden';}).length,
    canvases:[...document.querySelectorAll('canvas')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0;}).map(e=>({width:e.width,height:e.height,cssWidth:e.getBoundingClientRect().width,cssHeight:e.getBoundingClientRect().height}))});
  window.__approvedDispose=()=>instance.dispose();window.__approvedReady=true;
}
