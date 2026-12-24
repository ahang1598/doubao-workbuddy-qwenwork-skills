import {FlowField2D} from './flow-field.js';
import {FlowStage} from './flow-stage.js';
import {validateFlowPlan,pointAt} from './flow-plan.js';

// Capturing a frame is a read, never an input to the simulation. Seek backwards
// by restoring the seed and replaying the same complete fixed-size steps.
export class FlowTimeline {
  constructor(plan,{fps=24,frames=144,behaviors={}}={}) {
    if(!behaviors||typeof behaviors!=='object'||Array.isArray(behaviors))throw new Error('INVALID_FLOW_BEHAVIORS');
    this.fps=fps;this.frames=frames;this.plan=validateFlowPlan(plan,{fps,frames,objectTypes:Object.keys(behaviors)});
    this.field=new FlowField2D({...this.plan.field,palette:this.plan.palette});
    this.stage=new FlowStage({field:this.field,seed:this.plan.seed,maxObjects:400});
    for(const [type,behavior] of Object.entries(behaviors)){
      if(!behavior||typeof behavior!=='object')throw new Error('INVALID_FLOW_BEHAVIOR');
      this.stage.register(type,behavior);
      if(behavior.validate!==undefined){if(typeof behavior.validate!=='function')throw new Error('INVALID_FLOW_BEHAVIOR_VALIDATOR');for(const source of this.plan.objects.filter(o=>o.type===type))behavior.validate(source);}
    }
    this.stage.register('tracer',{layer:2,update(o,dt,stage){
      const velocity=stage.field.sample(o.x,o.y);o.trail.push({x:o.x,y:o.y});if(o.trail.length>14)o.trail.shift();
      o.x+=velocity.vx*dt*.75+Math.sin(stage.time*.5+o.phase)*dt*.005;
      o.y+=velocity.vy*dt*.75+Math.cos(stage.time*.4+o.phase)*dt*.005;
      if(o.x<0||o.x>1||o.y<0||o.y>1){o.x=stage.random();o.y=stage.random();o.trail=[];}
    }});
    this.reset();
  }
  reset() {
    this.stage.clear();this.currentFrame=0;this.environment={...this.plan.environment};this.instances=[];
    for(const source of this.plan.objects){
      if(source.type==='tracers')for(let i=0;i<source.count;i++)this.instances.push({...source,id:source.id+'.'+i,type:'tracer',x:this.stage.random(),y:this.stage.random(),phase:this.stage.random()*7,color:source.color??i%this.plan.palette.length,trail:[],born:source.startSec});
      else this.instances.push({...structuredClone(source),seed:this.stage.random()*999,born:source.startSec===0?-3:source.startSec});
    }
    this.selectObjects(0);this.environment=this.environmentAt(0);
  }
  selectObjects(time){this.stage.objects=this.instances.filter(o=>o.alive!==false&&o.startSec<=time&&time<o.endSec);}
  environmentAt(time){const result={...this.plan.environment};for(const cue of this.plan.cues){if(cue.timeSec>time)break;if('wind'in cue)result.wind=cue.wind;}return result;}
  advanceOne() {
    const next=this.currentFrame+1,from=this.currentFrame/this.fps,to=next/this.fps;
    this.selectObjects(from);
    for(const emitter of this.plan.emitters){
      const a=Math.max(from,emitter.path[0].timeSec),b=Math.min(to,emitter.path.at(-1).timeSec);if(b<=a)continue;
      const p=pointAt(emitter.path,a),q=pointAt(emitter.path,b),dx=q.x-p.x,dy=q.y-p.y;
      const samples=Math.max(1,Math.ceil(Math.hypot(dx*this.field.w,dy*this.field.h)/1.6));
      for(let i=1;i<=samples;i++){
        const s=i/samples;this.field.inject(p.x+dx*s,p.y+dy*s,dx*emitter.force/samples,dy*emitter.force/samples,
          emitter.color,emitter.amount*(b-a)/samples,emitter.radius,emitter.spin*(b-a)/samples);
      }
    }
    this.stage.step(1/this.fps,{wind:this.environmentAt((from+to)/2).wind});
    this.currentFrame=next;this.stage.time=to;this.selectObjects(to);this.environment=this.environmentAt(to);
  }
  seek(frame) {
    if(!Number.isSafeInteger(frame)||frame<0||frame>=this.frames)throw new Error('FLOW_FRAME_OUT_OF_RANGE');
    if(frame<this.currentFrame)this.reset();
    while(this.currentFrame<frame)this.advanceOne();
    return this;
  }
  snapshot(){return{frame:this.currentFrame,time:this.currentFrame/this.fps,environment:{...this.environment},
    objects:this.stage.objects.map(o=>({id:o.id,type:o.type,x:o.x,y:o.y,born:o.born,seed:o.seed,phase:o.phase,data:o.data,trail:o.trail?.map(p=>({...p}))})),field:this.field.statistics()};}
}
