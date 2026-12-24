export function titleChunks(line:string):string[];
export function presetTiming(scene:{id?:string;start:number;end:number;preset?:string;presetTiming?:Record<string,number>;headline?:string|string[];subtitle?:string|string[];labels?:string[];data?:{label:string;value:number}[]},fps:number):Record<string,number>;

type TimelineTransition={type:string;duration?:number;direction?:string;ease?:'linear'|'smooth'|'out'};
export function frameAtTime(time:number,fps:number):number;
export function transitionTiming(scene:{id?:string;start:number;end:number;transition?:TimelineTransition}): (TimelineTransition & {duration:number;ease:string}) | null;
export function validateTimelineScenes(scenes:unknown[],fps:number,engine?:string):void;
export function scenePlan<T extends {id?:string;start:number;end:number;transition?:TimelineTransition}>(scenes:T[],t:number,fps:number):{scene:T;lt:number;entering:boolean;previous:T|null;previousLT:number;rawU:number;u:number}[];

export function rand(id: any, seed?: number): number;
export function spring(t: any, zeta?: number, omega?: number): number;
export function imageRect(iw: any, ih: any, bw: any, bh: any, fit?: string): {
    x: number;
    y: number;
    w: number;
    h: number;
};
export function fitText(ctx: any, text: any, maxWidth: any, maxSize: any, minSize?: number): number;
export function fontReady(name: any, url: any): Promise<any>;
export function pathPoint(points: any, p: any): any;
export function clamp(x: any, a?: number, b?: number): number;
export function lerp(a: any, b: any, p: any): any;
export function smooth(x: any): number;
export function outCubic(x: any): number;
export function progress(t: any, start: any, duration: any): number;
export function exposure(t: any, drawFPS?: number): number;
export function glyphs(text: any): string[];

export function cubicBezier(x1: any, y1: any, x2: any, y2: any): (u: any) => number;
export function compileTrack(keyframes: any): (frame: any) => any;
export function compileMotionTrack(keyframes: any, { tangents }?: {
    tangents?: string;
}): (frame: any) => {
    value: any;
    velocity: any;
};
export function compileSpringTrack(keyframes: any, { fps, frequency, damping }: {fps:number;frequency:number;damping:number}): (frame: any) => {
    value: any;
    velocity: any;
};

export function createEventTimeMap({ fps, anchors, windows }: {
    fps: any;
    anchors: any;
    windows?: any[];
}): {
    sourceAtFrame: (frame: any) => any;
    frameAtSource: (time: any) => any;
    totalFrames: any;
    duration: number;
    anchors: any[];
};

export function ease(u:number,type?:string):number;
export function worldOpacity(alpha:number,floor?:number):number;
