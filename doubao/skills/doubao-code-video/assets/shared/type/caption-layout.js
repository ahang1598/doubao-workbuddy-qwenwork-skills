const fitCache = new Map();
// Run after initFonts (the Film entry already waits for it). Measure the exact
// browser wrapping/padding used below, not a CJK/Latin character-count guess.
export function fitCaption(text,family,base,min,width,lineHeight,maxLines) {
  if(typeof document==='undefined'||!document.body)
    throw new Error('fitCaption requires a browser document.body after font loading; Node SSR needs supplied font measurements or a separate renderer');
  if(![base,min,width,lineHeight,maxLines].every(n=>Number.isFinite(n)&&n>0))
    throw new Error('Caption sizes and maxLines must be positive finite values');
  min=Math.min(min,base);
  const key=JSON.stringify([text,family,base,min,width,lineHeight,maxLines]);
  const cached=fitCache.get(key);if(cached)return cached;
  const probe=document.createElement('div');
  Object.assign(probe.style,{position:'fixed',left:'-100000px',top:'0',visibility:'hidden',
    width:width+'px',boxSizing:'border-box',fontFamily:family,fontWeight:'400',fontStyle:'normal',
    fontSynthesis:'none',lineHeight:String(lineHeight),whiteSpace:'pre-wrap',overflowWrap:'anywhere',
    padding:'.25em .4em',border:'0',margin:'0'});
  probe.textContent=text;document.body.appendChild(probe);
  const fits=size=>{
    probe.style.fontSize=size+'px';
    // Vertical padding is .5em; allow subpixel layout rounding, not an extra line.
    return probe.getBoundingClientRect().height<=size*(lineHeight*maxLines+.5)+.5
      &&probe.scrollWidth<=width+1;
  };
  let result;
  try {
    if(fits(base))result={fontSize:base,fits:true};
    else if(!fits(min))result={fontSize:min,fits:false};
    else {
      let low=min,high=base;
      for(let i=0;i<12;i++){const mid=(low+high)/2;if(fits(mid))low=mid;else high=mid;}
      result={fontSize:Math.floor(low*100)/100,fits:true};
    }
  } finally {probe.remove();}
  // Bounded cache is independent of frame and word highlight colors.
  if(fitCache.size>=256)fitCache.clear();fitCache.set(key,result);
  return result;
}

