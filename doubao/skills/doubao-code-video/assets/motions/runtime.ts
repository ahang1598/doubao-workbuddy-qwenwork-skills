export type AssetVariant="preferred"|"reference";
const referencePaths:Record<string,string>={
  "textures/live/card3.png": "textures/live/card3-reference.png",
  "textures/live/card6.png": "textures/live/card6-reference.png",
  "textures/live/card7.png": "textures/live/card7-reference.png",
  "textures/live/card9.png": "textures/live/card9-reference.png",
  "textures/live/detail-full.png": "textures/live/detail-full-reference.png",
  "textures/live/nav.png": "textures/live/nav-reference.png",
  "textures/live/projects-empty.png": "textures/live/projects-empty-reference.png",
  "textures/live/projects-full.png": "textures/live/projects-full-reference.png",
  "textures/live/wbr-full.png": "textures/live/wbr-full-reference.png"
};
export const motionAssetPath=(path:string,variant:AssetVariant="preferred")=>variant==="reference"?(referencePaths[path]??path):path;

// Explicit preferred variants opt into a clear baseline; MotionShot defaults
// to the original reference implementation and source clock.
export type SelectedOptics = {
  depthBlur?: number; // radius in the 1920×1080 source stage's CSS pixels
  motionBlur?: boolean; // temporal sampling; supported by basic-3d-scene only
  decorativeLight?: number; // 0..1; stage wash / neon edge and background props
  vignette?: number; // 0..1
  grain?: number; // 0..1
};
const clearDefaults: Record<string, SelectedOptics> = {
  'basic-3d-scene': {depthBlur: 0, motionBlur: false, decorativeLight: 0, vignette: 0, grain: 0},
  'graze-face-tour': {depthBlur: 0, decorativeLight: 0, vignette: 0, grain: 0},
};
export function productionOptics(template: string, overrides?: SelectedOptics): SelectedOptics {
  const defaults = clearDefaults[template];
  if (overrides !== undefined && (overrides === null || typeof overrides !== 'object' || Array.isArray(overrides))) {
    throw new Error('optics must be an object');
  }
  if (!defaults) {
    if (overrides !== undefined) throw new Error('optics is not supported by ' + template);
    return {};
  }
  const result = {...defaults};
  for (const [key, value] of Object.entries(overrides ?? {})) {
    if (!Object.prototype.hasOwnProperty.call(defaults, key)) throw new Error('Unsupported optics field for ' + template + ': ' + key);
    if (value === undefined) continue;
    if (key === 'motionBlur') {
      if (typeof value !== 'boolean') throw new Error('motionBlur must be boolean');
    } else if (typeof value !== 'number' || !Number.isFinite(value) || value < 0 || (key !== 'depthBlur' && value > 1)) {
      throw new Error('Invalid optics value: ' + key);
    }
    Object.assign(result, {[key]: value});
  }
  return result;
}

import profiles from './timing-profiles.json';
export type PhaseAnchor={at:number;source:number};
export type Pace='compact'|'standard'|'explain';
export function motionTiming(template:string,pace:Pace='compact',fps=30){
 const row=(profiles as any)[template]?.presets[pace];
 if(!row||!Number.isFinite(fps)||fps<=0)throw new Error('Unknown motion/pace or invalid fps');
 const anchors:PhaseAnchor[]=row.anchors30.map((a:PhaseAnchor)=>({at:Math.round(a.at*fps/30),source:a.source}));
 if(anchors.some((a,i)=>i>0&&a.at<=anchors[i-1].at))throw new Error('FPS too low to preserve motion phases');
 return {anchors,frames:anchors[anchors.length-1].at+1};
}
export function sourceFrameAt(frame:number,anchors:PhaseAnchor[],maxFrame:number){
 if(anchors.length<2||anchors.some((a,i)=>!Number.isInteger(a.at)||a.at<0||!Number.isFinite(a.source)||a.source<0||a.source>maxFrame||(i>0&&(a.at<=anchors[i-1].at||a.source<anchors[i-1].source))))throw new Error('Use ordered output-frame/source-frame anchors inside the source');
 if(frame<=anchors[0].at)return anchors[0].source;
 for(let i=1;i<anchors.length;i++)if(frame<=anchors[i].at){const a=anchors[i-1],b=anchors[i];return a.source+(b.source-a.source)*(frame-a.at)/(b.at-a.at);}
 return anchors[anchors.length-1].source;
}
