export declare const transitionKinds:string[];
export declare function transitionStyles(spec:any,progress:number,size?:{width:number;height:number}):{old:any;next:any};
export declare function interpolateHandoff(from:any,to:any,progress:number):any;
export declare function transitionWindow(shot:any,previous:any,frame:number,fps:number):null|{progress:number;previousFrame:number;frames:number};
