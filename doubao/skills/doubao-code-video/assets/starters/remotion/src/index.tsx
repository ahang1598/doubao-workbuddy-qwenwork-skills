import {transitionStyles,transitionWindow} from '../shared/transitions/scene-transition.js';
import production from '../production.json';
import * as shotModule from './shots';
import {compileShotProgram} from '../shared/choreography/shot-program.js';
import {initFonts,fontOptionsFromConfig,TYPE} from '../shared/type/typography.js';
import {scenePlan,validateTimelineScenes,frameAtTime} from '../shared/time/timing.js';
import {presetTiming,titleChunks} from '../shared/time/timing.js';
import React, {Fragment, useEffect, useState, useMemo} from 'react';
import {AbsoluteFill, Composition, Freeze, Img, cancelRender, continueRender, delayRender, registerRoot, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Audio, Video} from '@remotion/media';
import config from '../video.json';
import {Captions, type CaptionOptions} from './Captions';

const registry:Record<string,React.FC<any>>=shotModule.registry;
// Optional pure state function shares the browser production contract.
const state=(shotModule as any).state;

type TransitionType = 'fade' | 'wipe' | 'slide';
type Direction = 'left' | 'right' | 'up' | 'down';
type State = {x?: number; y?: number; w?: number; h?: number; rotate?: number; opacity?: number};
type Layer = State & {asset: string; start?: number; end?: number; z?: number; to?: State; motionDuration?: number; ease?: string; fit?: 'contain' | 'cover'};
type Transition = {type: TransitionType; duration?: number; direction?: Direction; ease?: 'linear' | 'smooth' | 'out'};
type Scene = {id: string; start: number; end: number; preset?: string; title?: string; background?: string;
  accent?: string; labels?: string[]; data?: {label: string; value: number}[]; max?: number; decimals?: number;
  unit?: string; presetTiming?: Record<string,number>; layers?: Layer[]; headline?: string | string[]; subtitle?: string | string[]; transition?: Transition};
type Word = {start: number; end: number; text: string};
type Caption = Word & {id: string; words?: Word[]};
type Timeline = {scenes: Scene[]; captions?: Caption[]; beats?: number[]};
type Asset = {id: string; kind: 'image' | 'video' | 'sequence'; path?: string; frames?: string[]; fps?: number;
  duration?: number; trim?: [number, number]; playbackRate?: number; endBehavior?: 'hold' | 'loop' | 'hide';
  anchor?: [number, number]; mask?: string; maskMode?: 'alpha' | 'luminance'; alpha?: boolean};
type Theme = {bg: string; ink: string; accent: string; muted: string; line: string; panel: string;
  captionBg: string; fontDisplay: string; fontBody: string};
type FontSpec = {family: string; file?: string; src?: string; weight?: string | number; style?: string; stretch?: string; unicodeRange?: string};
type Data = {timeline: Timeline; assets: Asset[]};

const cfg = config as {width:number; height:number; fps:number; duration:number;
  audio?: string; silent?: boolean; timeline?: string; assets?: string; creationKind?: string;
  transparent?: boolean; background?: string; captions?: CaptionOptions|false; theme?: Partial<Theme>; font?: string; fonts?: FontSpec[]; fontPrefer?: Record<string,string>; fontRoles?: Record<string,string>; fontFallback?: 'none'|'system'};

// Production shots own their design; timeline mode must supply its palette.
const theme: Partial<Theme> = {...cfg.theme};
if (cfg.creationKind !== 'production') {
  for (const key of ['bg','ink','accent','muted','line','panel','captionBg'] as const) {
    if (typeof theme[key] !== 'string' || !theme[key]?.trim()) throw new Error(`Timeline rendering requires project-authored theme.${key}`);
  }
}

import {clamp,clamp as clampRange,ease} from '../shared/time/timing.js';

const read = async (file: string) => {const response=await fetch(staticFile(file)); if (!response.ok) throw new Error(`Cannot load ${file}`); return response.json();};
const KineticLine: React.FC<{line: string; topPx: number; size: number; p: number; lineIndex: number; timing: Record<string,number>}>
  = ({line, topPx, size, p, lineIndex, timing}) => {
  const chunks = titleChunks(line);
  const cjk = /[\u4e00-\u9fff]/.test(line);
  return <div style={{position:'absolute', top:topPx, width:'100%', height:size*1.7, display:'flex',
    justifyContent:'center', alignItems:'center', overflow:'hidden'}}>
    {chunks.map((c, ci) => {
      const enterAt = timing.start + lineIndex*timing.lineStagger + ci*timing.chunkStagger;
      const cu = ease(clamp((p-enterAt)/timing.duration), 'out');
      return <span key={ci} style={{fontSize:size, fontWeight:700, fontFamily:theme.fontDisplay,
        color:theme.ink, lineHeight:1, marginRight: ci<chunks.length-1 ? (cjk?0:'0.32em') : 0,
        opacity:cu, transform:`translateY(${(1-cu)*size*.4}px)`}}>{c}</span>;
    })}
  </div>;
};

const Graphic: React.FC<{scene: Scene; timeline: Timeline; t: number; globalTime: number}> = ({scene,t,timeline,globalTime}) => {
  const {width: W,height: H, fps}=useVideoConfig();
  const R=Math.min(W/1920,H/1080), timing=presetTiming(scene,fps), accent=scene.accent || theme.accent;
  const font={fontFamily:theme.fontBody,fill:theme.ink,textAnchor:'middle' as const,dominantBaseline:'central' as const};
  if (scene.preset==='graph') {
    if (!Array.isArray(scene.labels) || scene.labels.length !== 3 || scene.labels.some(label=>typeof label!=='string'||!label.trim())) throw new Error('The selected three-node graph preset requires three project-authored labels');
    const beats=(timeline.beats || []).filter(b => b<=globalTime), last=beats[beats.length-1];
    const pulse=last===undefined ? 0 : Math.exp(-(globalTime-last)*18);
    return <svg width={W} height={H} style={{position:'absolute'}}>
      <line x1={W*.22} x2={W*.78} y1={H*.57} y2={H*.57} stroke={theme.line} strokeWidth={4*R}/>
      <circle cx={W*(.22+.56*ease((t-timing.travelStart)/timing.travelDuration))} cy={H*.57} r={(13+8*pulse)*R} fill={accent}/>
      {scene.labels.map((label,i) => <g key={i} opacity={ease((t-timing.start-i*timing.stagger)/timing.duration)}>
        <circle cx={W*(.22+i*.28)} cy={H*.57} r={70*R} fill={theme.panel} stroke={accent} strokeWidth={4*R}/>
        <text x={W*(.22+i*.28)} y={H*.57} fontSize={34*R} {...font}>{label}</text>
      </g>)}
    </svg>;
  }
  if (scene.preset==='morph') {
    const u=ease((t-timing.start)/timing.duration), size=210*R;
    return <svg width={W} height={H} style={{position:'absolute'}}><g transform={`translate(${W*.5} ${H*.56}) rotate(${u*90})`}><rect x={-size/2} y={-size/2} width={size} height={size} rx={(1-u)*size/2} fill={accent}/></g></svg>;
  }
  if (scene.preset==='bars') {
    const data=scene.data || [], peak=Math.max(1,...data.map(d=>Math.abs(d.value))), max=scene.max||peak;
    const hasNeg=data.some(d=>d.value<0), zeroX=hasNeg?W*.5:W*.2, maxLen=hasNeg?W*.3:W*.58;
    const top=H*.32, step=H*.48/Math.max(1,data.length);
    return <svg width={W} height={H} style={{position:'absolute'}}>
      <line x1={zeroX} x2={zeroX} y1={top-10*R} y2={top+step*data.length+10*R} stroke={theme.line} strokeWidth={2*R}/>
      {data.map((d,i) => {
        const u=ease((t-timing.start-i*timing.stagger)/timing.duration), y=top+i*step, len=maxLen*Math.abs(d.value)/max*u;
        return <g key={i}>
          <rect x={d.value>=0?zeroX:zeroX-len} y={y} width={len} height={step*.45} fill={accent}/>
          <text x={W*.1} y={y+step*.2} fontSize={28*R} {...font}>{d.label}</text>
          <text x={W*.88} y={y+step*.2} fontSize={26*R} {...font}>{(d.value*u).toFixed(scene.decimals||0)}{scene.unit||''}</text>
        </g>;
      })}
    </svg>;
  }
  if (scene.preset==='title') {
    // Entrance uses local seconds (t), not normalized progress.
    const lines=Array.isArray(scene.headline)?scene.headline:(scene.headline?[scene.headline]:[]);
    const subs=scene.subtitle?(Array.isArray(scene.subtitle)?scene.subtitle:[scene.subtitle]):[];
    return <AbsoluteFill>
      {lines.map((line,li)=> <KineticLine key={li} line={line} lineIndex={li}
        topPx={H*.42+li*110*R-(li===0?70*R:48*R)} size={(li===0?88:60)*R} p={t} timing={timing}/>)}
      {subs.map((s,si)=>{
        const cu=ease(clamp((t-timing.subtitleStart-si*timing.subtitleStagger)/timing.subtitleDuration));
        return <div key={si} style={{position:'absolute', top:`${66+si*5}%`, width:'100%',
          textAlign:'center', fontSize:32*R, fontFamily:theme.fontBody, fontSynthesis:'none', color:theme.ink, opacity:cu}}>{s}</div>;
      })}
    </AbsoluteFill>;
  }
  return null;
};

const Picture: React.FC<{layer: Layer; scene: Scene; asset: Asset; t: number}> = ({layer, scene, asset, t}) => {
  const {width: W, height: H, fps} = useVideoConfig();
  const start=layer.start || 0, end=layer.end ?? scene.end-scene.start;
  if (t < start || t >= end) return null;
  const local=t-start, u=ease(local/(layer.motionDuration || end-start),layer.ease);
  const value=(key: keyof State, fallback: number) => {const a=layer[key] ?? fallback; return a+((layer.to?.[key] ?? a)-a)*u;};
  const x=value('x',.5)*W, y=value('y',.55)*H, w=value('w',.35)*W, h=value('h',.5)*H;
  const [ax,ay]=asset.anchor || [.5,.5];
  let time=0;
  if (asset.kind !== 'image') {
    const duration=asset.kind==='sequence' ? asset.frames!.length/asset.fps! : asset.duration!;
    const [from,to]=asset.trim || [0,duration];
    time=from+local*(asset.playbackRate || 1);
    if (time>=to) {
      if (asset.endBehavior==='hide') return null;
      time=asset.endBehavior==='loop' ? from+(time-from)%(to-from) : Math.max(from,to-1/(asset.kind==='sequence' ? asset.fps! : fps));
    }
  }
  const mediaStyle: React.CSSProperties={width:'100%',height:'100%',objectFit:layer.fit||'contain'};
  const path=asset.kind==='sequence' ? asset.frames![Math.min(asset.frames!.length-1,frameAtTime(time,asset.fps!))] : asset.path!;
  const mask: React.CSSProperties=asset.mask ? {maskImage:`url("${staticFile(asset.mask)}")`,maskSize:'100% 100%',maskRepeat:'no-repeat',maskMode:asset.maskMode || 'luminance'} : {};
  return <div style={{position:'absolute',left:x-ax*w,top:y-ay*h,width:w,height:h,transform:`rotate(${value('rotate',0)}deg)`,transformOrigin:`${ax*100}% ${ay*100}%`,opacity:value('opacity',1),...mask}}>
    {asset.kind==='video' ? <Freeze frame={frameAtTime(time,fps)}><Video src={staticFile(path)} muted style={{width:'100%',height:'100%'}} objectFit={layer.fit||'contain'} fallbackOffthreadVideoProps={{transparent:asset.alpha}}/></Freeze> : <Img src={staticFile(path)} style={mediaStyle}/>}
  </div>;
};

const SceneView: React.FC<{scene: Scene; lt: number; gt: number; data: Data}> = ({scene, lt, gt, data}) => {
  const {width: W, height: H} = useVideoConfig();
  const R = Math.min(W/1920, H/1080);
  return <AbsoluteFill style={{backgroundColor: cfg.transparent ? scene.background : (scene.background || theme.bg)}}>
    <Graphic scene={scene} timeline={data.timeline} t={lt} globalTime={gt}/>
    {[...(scene.layers || [])].sort((a,b)=>(a.z||0)-(b.z||0)).map((layer,i)=>{
      const asset=data.assets.find(a=>a.id===layer.asset);
      if (!asset) throw new Error(`Missing asset ${layer.asset}`);
      return <Picture key={i} layer={layer} asset={asset} scene={scene} t={lt}/>;
    })}
    {scene.title ? <div style={{position:'absolute',top:'16%',width:'100%',textAlign:'center',
      fontSize:60*R, fontFamily:theme.fontDisplay, color:theme.ink}}>{scene.title}</div> : null}
  </AbsoluteFill>;
};

const enterStyle = (tr: Transition, u: number): React.CSSProperties => {
  const type: TransitionType = tr.type;
  const d: Direction = tr.direction || 'left';
  if (type==='fade') return {opacity:u};
  if (type==='wipe') {
    const side = (1-u)*100;
    const clip = d==='left' ? `inset(0 ${side}% 0 0)`
      : d==='right' ? `inset(0 0 0 ${side}%)`
      : d==='up' ? `inset(0 0 ${side}% 0)`
      : `inset(${side}% 0 0 0)`;
    return {clipPath:clip};
  }
  const dx=d==='left'?`${(1-u)*100}%`:d==='right'?`${-(1-u)*100}%`:'0%';
  const dy=d==='up'?`${(1-u)*100}%`:d==='down'?`${-(1-u)*100}%`:'0%';
  return {transform:`translate(${dx},${dy})`};
};

const Film: React.FC = () => {
  const frame=useCurrentFrame(), {fps,width,height}=useVideoConfig(), t=frame/fps;
  const R=Math.min(width/1920,height/1080);
  const [handle]=useState(()=>delayRender('Load timeline and assets'));
  const [fontHandle]=useState(()=>delayRender('Load custom fonts'));
  const [data,setData]=useState<Data>();
  const [fontsReady,setFontsReady]=useState(false);
  useEffect(()=>{
    let active=true;
    Promise.all([cfg.timeline ? read(cfg.timeline) : {scenes: []}, cfg.assets ? read(cfg.assets) : {assets: []}]).then(([timeline,manifest])=>{
      if (active) {
        if(cfg.creationKind!=='production')validateTimelineScenes(timeline.scenes,cfg.fps,'remotion');
        setData({timeline,assets:manifest.assets}); continueRender(handle);
      }
    }).catch(cancelRender);
    return ()=>{active=false;};
  },[handle]);
  useEffect(()=>{
    let active=true;
    initFonts(fontOptionsFromConfig(cfg,staticFile))
      .then(()=>{if(active){
        if(cfg.creationKind!=='production'){
          theme.fontDisplay=cfg.theme?.fontDisplay||TYPE.FAMILY.display;
          theme.fontBody=cfg.theme?.fontBody||TYPE.FAMILY.ui;
        }
        setFontsReady(true);continueRender(fontHandle);
      }}).catch(cancelRender);
    return ()=>{active=false;};
  },[fontHandle]);
  const program=useMemo(()=>data&&cfg.creationKind==='production'
    ?compileShotProgram({cfg,production,timeline:data.timeline,registry,state}):null,[data]);
  if (!data || !fontsReady) return null;
  if(cfg.creationKind==='production') {
    if(!program)throw new Error('Production program is unavailable');
    const env=program.sample(frame),Shot=registry[env.shot.renderer];
    const index=production.shots.findIndex(s=>s.id===env.shot.id);
    const previous=production.shots[index-1];
    const window=transitionWindow(env.shot,previous,frame,fps);
    let picture:React.ReactNode=<Shot {...env}/>;
    if(window){
      const oldEnv=program.sample(window.previousFrame),Old=registry[oldEnv.shot.renderer];
      const layers=transitionStyles(env.shot.transition,window.progress,{width,height});
      const Outgoing=(shotModule as any).transitionOutgoing,Bridge=(shotModule as any).transitionBridge;
      const transition={previous:oldEnv,current:env,progress:window.progress,frames:window.frames};
      picture=<AbsoluteFill style={{overflow:'hidden'}}>
        <div style={layers.old}>{Outgoing?<Outgoing {...transition}/>:<Freeze frame={window.previousFrame}><Old {...oldEnv} transitionRole="outgoing"/></Freeze>}</div>
        <div style={layers.next}><Shot {...env} transitionRole="incoming"/></div>
        {Bridge?<AbsoluteFill style={{zIndex:2,pointerEvents:"none"}}><Bridge {...transition}/></AbsoluteFill>:null}
      </AbsoluteFill>;
    }
    return <AbsoluteFill>{picture}<Captions rows={data.timeline.captions} time={t} width={width} height={height} options={cfg.captions} fontFamily={TYPE.FAMILY.ui} theme={theme}/>{!cfg.silent && cfg.audio ? <Audio src={staticFile(cfg.audio)}/> : null}</AbsoluteFill>;
  }
  if(cfg.creationKind!==undefined&&!['engine-smoke','timeline'].includes(cfg.creationKind))throw new Error('Unknown creationKind; choose production, engine-smoke or an explicitly authored timeline');
  const scenes=data.timeline.scenes;
  if(!Array.isArray(scenes)||!scenes.length)throw new Error('Timeline mode needs authored scenes; no film is generated from missing configuration');
  return <AbsoluteFill style={{backgroundColor:cfg.transparent ? 'transparent' : theme.bg,
    fontFamily:theme.fontBody, fontSynthesis:'none', color:theme.ink}}>
    {scenePlan(scenes,t,fps).map(({scene,lt,entering,previous,previousLT,u})=>{
      if (entering && scene.transition) return <Fragment key={scene.id}>
        {previous ? <SceneView scene={previous} gt={previous.start+previousLT} data={data} lt={previousLT}/> : null}
        <AbsoluteFill style={enterStyle(scene.transition,u)}>
          <SceneView scene={scene} lt={lt} gt={t} data={data}/>
        </AbsoluteFill>
      </Fragment>;
      return <SceneView key={scene.id} scene={scene} lt={lt} gt={t} data={data}/>;
    })}
    <Captions rows={data.timeline.captions} time={t} width={width} height={height} options={cfg.captions} fontFamily={TYPE.FAMILY.ui} theme={theme}/>
    {!cfg.silent && cfg.audio ? <Audio src={staticFile(cfg.audio)}/> : null}
  </AbsoluteFill>;
};

registerRoot(()=> <Composition id="Main" component={Film} width={cfg.width} height={cfg.height}
  fps={cfg.fps} durationInFrames={Math.round(cfg.duration*cfg.fps)}/>);
