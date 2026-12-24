import React, {useMemo} from 'react';
import {needsWordGap} from '../shared/type/typography.js';

export type Word = {start:number;end:number;text:string};
export type Caption = Word & {id:string;words?:Word[]};
export type CaptionOptions = {enabled?:boolean;mode?:'sentence'|'word';fontFamily?:string;fontSize?:number;
  minFontSize?:number;maxLines?:number;color?:string;activeColor?:string;background?:string;
  bottom?:number;maxWidth?:number;lineHeight?:number};
import {fitCaption} from '../shared/type/caption-layout.js';
export {fitCaption} from '../shared/type/caption-layout.js';

const CaptionRow:React.FC<{row:Caption;time:number;width:number;scale:number;
  o:CaptionOptions;family:string;theme:Record<string,any>}>=({row,time,width,scale,o,family,theme})=>{
  const wordMode=(o.mode==='word'||o.mode===undefined)&&!!row.words?.length;
  const text=wordMode?row.words!.map((word,i)=>(i&&needsWordGap(row.words![i-1].text,word.text)?' ':'')+word.text).join(''):row.text;
  const maxWidth=Math.min(width,o.maxWidth??width*.88),base=o.fontSize??32*scale;
  const min=o.minFontSize??Math.min(base,20*scale),lineHeight=o.lineHeight??1.35,maxLines=o.maxLines??2;
  const fit=useMemo(()=>fitCaption(text,family,base,min,maxWidth,lineHeight,maxLines),
    [text,family,base,min,maxWidth,lineHeight,maxLines]);
  // If minimum size still exceeds the target, keep every character visible.
  // Split the cue on real phrase times during authoring; never clip/retime here.
  return <div data-caption-fit={fit.fits?'fit':'overflow'} style={{width:'max-content',maxWidth,boxSizing:'border-box',
    fontFamily:family,fontWeight:400,fontStyle:'normal',fontSize:fit.fontSize,lineHeight,
    fontSynthesis:'none',color:o.color??theme.ink??'#111',background:o.background??theme.captionBg??'rgba(255,255,255,.92)',
    whiteSpace:'pre-wrap',overflowWrap:'anywhere',textAlign:'center',padding:'.25em .4em'}}>
    {wordMode?row.words!.map((word,index)=>{
      const previous=row.words![index-1],space=previous&&needsWordGap(previous.text,word.text);
      return <span key={index} style={{color:word.start<=time&&time<word.end?(o.activeColor??theme.accent??o.color??theme.ink):undefined}}>{space?' ':''}{word.text}</span>;
    }):row.text}
  </div>;
};

// Shared production/timeline overlay. All custom sizes are CURRENT composition
// pixels; defaults alone adapt to the viewport. Times are global [start,end).
export const Captions:React.FC<{rows?:Caption[];time:number;width:number;height:number;
  options?:CaptionOptions|false;fontFamily:string;theme:Record<string,any>}>=
  ({rows=[],time,width,height,options,fontFamily,theme})=>{
    if(options===false||options?.enabled===false||!rows.length)return null;
    const o=options||{},scale=Math.min(width/1920,height/1080);
    const active=rows.filter(row=>row.start<=time&&time<row.end);
    if(!active.length)return null;
    return <div style={{position:'absolute',zIndex:100,pointerEvents:'none',left:0,right:0,
      bottom:o.bottom??height*.075,display:'flex',flexDirection:'column',alignItems:'center',gap:8*scale}}>
      {active.map(row=><CaptionRow key={row.id} row={row} time={time} width={width} scale={scale}
        o={o} family={o.fontFamily||fontFamily} theme={theme}/>)}</div>;
  };
