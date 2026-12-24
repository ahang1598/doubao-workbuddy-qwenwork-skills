import authoredPlan from '../flow-plan.json';
import {FlowTimeline} from './flow-timeline.js';
import {createFlowRenderer} from './flow-renderer.js';
import {resolveFlowSeed} from './flow-plan.js';

// Native video adapter. Only the capture runtime chooses which frame to draw.
export function setup({canvas,width,height,fps,frames,seed,fontFamily='CodeVideo'}) {
  const ctx=canvas.getContext('2d',{alpha:false});if(!ctx)throw new Error('CANVAS_2D_REQUIRED');
  const seedSources={plan:authoredPlan.seed??23,render:seed??1};
  seedSources.effective=resolveFlowSeed(seedSources.plan,seedSources.render);
  const plan={...authoredPlan,seed:seedSources.effective};
  const timeline=new FlowTimeline(plan,{fps,frames});
  const painter=createFlowRenderer(ctx,width,height,timeline,{fontFamily});
  let renderedFrame=null;
  return {
    renderFrame(frame){painter.draw(frame);renderedFrame=frame;},
    diagnostics(){return{capability:'flow-field-2d',mode:'video-frames',frame:renderedFrame,timeSec:renderedFrame===null?null:renderedFrame/fps,
      replayStrategy:'reset-and-fixed-step-replay',seed:timeline.plan.seed,seedSources:{...seedSources},style:timeline.plan.style,
      flowRaster:{width:timeline.field.canvas?.width??null,height:timeline.field.canvas?.height??null,method:'native-pixel-concentration-reconstruction'},
      environment:{...timeline.environment},objectCount:timeline.stage.objects.length,field:timeline.field.statistics(),
      requiredFinalization:'shared-composition-audio-and-captions',deliveryReady:false};},
    dispose(){painter.dispose();timeline.stage.clear();},
  };
}
