export type Point={x:number;y:number};
export type Rect=Point&{width:number;height:number};
export type Path={d:string;length:number;at(progress:number):Point};
export type Node=Rect&{id:string;parent?:string|null;[key:string]:unknown};
export function compileRadialWave<T extends Point&{id:string}>(options:{points:T[];origin:[number,number];startFrame?:number;durationFrames?:number}):(frame:number)=>(T&{scale:number;opacity:number})[];
export function compileComparisonSweep(options:{rect:Rect;startFrame?:number;durationFrames?:number;from?:number;anticipation?:number;overshoot?:number;hold?:number;to?:number}):(frame:number)=>{value:number;x:number;rect:Rect;first:Rect;second:Rect};
export function compileMatchIris(options:{anchor:[number,number];viewport:{width:number;height:number};startFrame?:number;durationFrames?:number;discRadius?:number;ringRadius?:number;ringWidth?:number}):(frame:number)=>{anchor:[number,number];radius:number;width:number;clipRadius:number;complete:boolean};
export function roundedCascadeEdge(from:[number,number],to:[number,number],options?:{radius?:number}):Path;
export function compileDiagramCascade<T extends Node>(options:{nodes:T[];startFrame?:number;nodeFrames?:number;edgeFrames?:number;gap?:number;radius?:number}):(frame:number)=>(T&{progress:number;startFrame:number;edge:null|{d:string;length:number;progress:number;head:Point}})[];
