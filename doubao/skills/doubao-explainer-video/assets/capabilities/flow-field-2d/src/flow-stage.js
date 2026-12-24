export function seededRandom(seed=1){let n=seed>>>0;return()=>{n=(n*1664525+1013904223)>>>0;return n/4294967296;};}

// Scene behaviors are independent of paint style. Plugins can sample velocity,
// inject dye/forces, mutate their own objects, and draw below or above the field.
export class FlowStage {
  constructor({field,background=null,seed=1,random=null,maxObjects=300}={}) {
    if(!field)throw new Error('FLOW_STAGE_FIELD_REQUIRED');
    if(random!==null&&typeof random!=='function')throw new Error('INVALID_FLOW_RANDOM');
    this.field=field;this.background=background;this.seed=seed;this.customRandom=random;this.random=random||seededRandom(seed);
    this.maxObjects=maxObjects;this.registry=new Map();this.objects=[];this.time=0;this.dt=0;this.sequence=0;
  }
  register(type,{update=()=>{},draw=()=>{},layer=1}={}) {
    if(typeof type!=='string'||!type||typeof update!=='function'||typeof draw!=='function'||!Number.isFinite(layer))throw new Error('INVALID_FLOW_BEHAVIOR');
    this.registry.set(type,{update,draw,layer});return this;
  }
  add(type,state={}) {
    if(!this.registry.has(type))throw new Error('UNKNOWN_FLOW_BEHAVIOR: '+type);
    const object={id:++this.sequence,born:this.time,...state,type};this.objects.push(object);
    if(this.objects.length>this.maxObjects)this.objects.splice(0,this.objects.length-this.maxObjects);
    return object;
  }
  clear(){this.objects=[];this.time=0;this.dt=0;this.sequence=0;this.random=this.customRandom||seededRandom(this.seed);this.field.clear();}
  step(dt,{wind=0}={}) {
    if(!Number.isFinite(dt)||dt<0||dt>1)throw new Error('INVALID_FLOW_DT');
    if(dt===0){this.dt=0;return;}
    this.field.step(dt,wind);this.time+=dt;this.dt=dt;
    for(const object of [...this.objects])this.registry.get(object.type)?.update(object,dt,this);
    this.objects=this.objects.filter(object=>object.alive!==false);
  }
  render(ctx,{width=ctx.canvas.width,height=ctx.canvas.height,fieldLayer=0,fieldStyle={},background=this.background}={}) {
    if(background){ctx.fillStyle=background;ctx.fillRect(0,0,width,height);}
    const sorted=[...this.objects].sort((a,b)=>this.registry.get(a.type).layer-this.registry.get(b.type).layer);
    let fieldDrawn=false;
    for(const object of sorted){const behavior=this.registry.get(object.type);
      if(!fieldDrawn&&behavior.layer>=fieldLayer){this.field.render(ctx,width,height,fieldStyle);fieldDrawn=true;}
      ctx.save();behavior.draw(object,ctx,{width,height,time:this.time,dt:this.dt,field:this.field,stage:this});ctx.restore();
    }
    if(!fieldDrawn)this.field.render(ctx,width,height,fieldStyle);
  }
}
