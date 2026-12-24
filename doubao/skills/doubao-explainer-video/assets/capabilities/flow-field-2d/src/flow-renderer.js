// The renderer owns only the generic field and tracer drawing. Fixed scenery
// and its paint routines live in a separately supplied scene-materials pack.
export function createFlowRenderer(ctx,width,height,timeline,{fontFamily='CodeVideo'}={}) {
  const plan=timeline.plan;
  timeline.stage.register('tracer',{...timeline.stage.registry.get('tracer'),draw(o,c){
    if(o.trail.length<2)return;c.strokeStyle=plan.palette[o.color]+'66';c.lineWidth=Math.max(.6,height/1080);c.beginPath();
    o.trail.forEach((p,i)=>i?c.lineTo(p.x*width,p.y*height):c.moveTo(p.x*width,p.y*height));c.stroke();
    c.fillStyle=plan.palette[o.color]+'bb';c.beginPath();c.arc(o.x*width,o.y*height,Math.max(1,height/760),0,Math.PI*2);c.fill();
  }});
  return {
    draw(frame) {
      timeline.seek(frame);
      ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';
      ctx.fillStyle=plan.background;ctx.fillRect(0,0,width,height);
      timeline.stage.render(ctx,{width,height,fieldStyle:{...plan.render,palette:plan.palette}});
      if(plan.title){ctx.fillStyle=plan.palette[0];ctx.font=`${Math.round(height*.032)}px "${fontFamily}",sans-serif`;ctx.textAlign='center';ctx.textBaseline='top';ctx.fillText(plan.title,width*.5,height*.065);}
      ctx.restore();
    },
    dispose(){timeline.field.canvas=null;timeline.field.ctx=null;timeline.field.pixels=null;},
  };
}
