import React, {useContext} from 'react';
import {AbsoluteFill, Freeze, Internals, useVideoConfig} from 'remotion';
import {templateRegistry} from './registry';
import {motionTiming, sourceFrameAt, type PhaseAnchor, type Pace} from './runtime';
import {productionOptics, type SelectedOptics} from './runtime';
export {motionTiming, sourceFrameAt};
export type {PhaseAnchor, Pace, SelectedOptics};
export type MotionVariant='default'|'preferred'|'reference';
// Preserve the original source clock independently of output composition length.
const SourceClock:React.FC<{frame:number;duration:number;children:React.ReactNode}>=({frame,duration,children})=>{
 const manager=useContext(Internals.CompositionManager),config=useVideoConfig();
 const value={...manager,currentCompositionMetadata:{...config,durationInFrames:duration,fps:30,width:1920,height:1080}};
 return <Internals.CompositionManager.Provider value={value}><Internals.SequenceContext.Provider value={null}><Freeze frame={frame}>{children}</Freeze></Internals.SequenceContext.Provider></Internals.CompositionManager.Provider>;
};
type MotionProps={template:string;instanceId?:string;frame:number;pace?:Pace|'source';variant?:MotionVariant;anchors?:PhaseAnchor[];endBehavior?:'hide'|'hold';optics?:SelectedOptics;layout?:{scale?:number;x?:number;y?:number;fit?:'contain'|'cover'};background?:string};
export const MotionShot:React.FC<MotionProps>=({template,instanceId,frame,pace,variant='default',anchors,endBehavior='hide',optics,layout={},background='transparent'})=>{
 const item=(templateRegistry as Record<string,any>)[template];
 if(!item)throw new Error('Unknown motion template: '+template);
 if(!['default','preferred','reference'].includes(variant))throw new Error('Unknown motion variant');
 const {width,height,fps}=useVideoConfig();
 // Fidelity is the default. Clarity variants and condensed phase maps require
 // an explicit choice; legacy SelectedShot / CuratedShot keep their defaults.
 const resolved=variant==='default'?'reference':variant;
 const chosenPace=pace??'source';
 const sourceTiming={anchors:[{at:0,source:0},{at:Math.ceil(item.durationInFrames*fps/30)-1,source:item.durationInFrames-1}],frames:Math.ceil(item.durationInFrames*fps/30)};
 const timing=anchors?{anchors,frames:anchors[anchors.length-1]?.at+1}:chosenPace==='source'?sourceTiming:motionTiming(template,chosenPace,fps);
 if(!Number.isFinite(frame)||!['hide','hold'].includes(endBehavior))throw new Error('Invalid frame/end behavior');
 const source=sourceFrameAt(frame,timing.anchors,item.durationInFrames-1);
 if(frame<0||(frame>=timing.frames&&endBehavior!=='hold'))return null;
 const scale=(layout.fit==='cover'?Math.max(width/1920,height/1080):Math.min(width/1920,height/1080))*(layout.scale??1);
 if(!Number.isFinite(scale)||scale<=0)throw new Error('Invalid motion layout scale');
 if(resolved==='reference'&&optics!==undefined)throw new Error('Use preferred variant for optical controls');
 const opticalProps=resolved==='preferred'?productionOptics(template,optics):{};
 const Component=resolved==='reference'?(item.referenceComponent??item.component):item.component;
 return <AbsoluteFill style={{overflow:'hidden',background}}>
  <div data-curated-template={template} data-curated-instance={instanceId} data-curated-source-frame={Math.round(source)} style={{position:'absolute',left:width/2+(layout.x??0),top:height/2+(layout.y??0),width:1920,height:1080,transform:`translate(-50%,-50%) scale(${scale})`,transformOrigin:'center'}}>
   <SourceClock frame={Math.round(source)} duration={item.durationInFrames}><Component {...opticalProps} assetVariant={resolved}/></SourceClock>
  </div>
 </AbsoluteFill>;
};
// Compatibility names share the implementation and preserve their original defaults.
export const SelectedShot:React.FC<MotionProps>=props=><MotionShot {...props} variant={props.variant??'preferred'} pace={props.pace??'source'}/>;
export const CuratedShot:React.FC<MotionProps>=props=><MotionShot {...props} variant={props.variant??'reference'} pace={props.pace??'compact'}/>;
const ProductionShot:React.FC<{shot:any;localFrame:number;cfg:any;mode?:'motion'|'selected'|'curated'}>=({shot,localFrame,cfg,mode='motion'})=>{
 const motions=shot.motions??(shot.motion?[shot.motion]:[]);
 if(!Array.isArray(motions)||!motions.length)throw new Error('Shot needs motion or motions bindings');
 const Shot=mode==='selected'?SelectedShot:mode==='curated'?CuratedShot:MotionShot;
 return <>{motions.map((m:any,i:number)=>{
  const from=m.startFrame??0,to=m.endFrame??shot.endFrame-shot.startFrame;
  if(localFrame<from||localFrame>=to)return null;
  const id=m.id||`${shot.id}-${i}`;
  return <Shot key={id} instanceId={id} template={m.template} frame={localFrame-from} pace={m.pace} variant={m.variant} anchors={m.anchors} endBehavior={m.endBehavior} optics={m.optics} layout={m.layout} background={cfg.theme?.bg}/>;
 })}</>;
};
export const MotionProductionShot:React.FC<any>=props=><ProductionShot {...props}/>;
export const SelectedProductionShot:React.FC<any>=props=><ProductionShot {...props} mode="selected"/>;
export const CuratedProductionShot:React.FC<any>=props=><ProductionShot {...props} mode="curated"/>;
