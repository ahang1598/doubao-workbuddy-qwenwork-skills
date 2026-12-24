export type Rect={x:number;y:number;width:number;height:number};
export type Slot=Rect&{id:string;[key:string]:unknown};
export type Dropped<T extends Slot>=T&{sourceId:'letter-drop-physics';rotate:number;scaleX:number;scaleY:number;opacity:number;velocityY:number;shadow:{opacity:number;width:number;blur:number}};
export function compileLetterDrop<T extends Slot>(options:{slots:T[];startFrame?:number;durationFrames?:number;drop?:number}):(frame:number)=>Dropped<T>[];
export function compilePillMaterialize(options:{id:string;graphemes:string[];from:Rect;to:Rect;startFrame?:number;durationFrames?:number}):(frame:number)=>{id:string;sourceId:'hashtag-to-pill-materialize';phase:'typing'|'materialize'|'handoff'|'land'|'reveal';typedCount:number;x:number;y:number;width:number;height:number;scale:number;lift:number;materialized:boolean;revealed:boolean;opacity:number};
