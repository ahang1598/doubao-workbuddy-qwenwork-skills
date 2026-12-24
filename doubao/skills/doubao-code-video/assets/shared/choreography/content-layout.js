// Content geometry only. Supply the current film's artwork, real font metrics and events.
const finite=(...v)=>v.every(Number.isFinite);
const clamp=v=>Math.min(1,Math.max(0,v));
export function graphemes(text,locale='zh'){
  if(!Intl.Segmenter)throw Error('Intl.Segmenter required for intact grapheme clusters');
  return [...new Intl.Segmenter(locale,{granularity:'grapheme'}).segment(text)].map(s=>s.segment);
}
export function layoutText({text,measure,maxWidth,lineHeight,locale='zh',letterSpacing=0}){
  if(typeof measure!=='function'||!finite(maxWidth,lineHeight,letterSpacing)||maxWidth<=0||lineHeight<=0)throw Error('Need actual font measure, width and line height');
  const rows=[];let line='';
  const width=s=>measure(s)+Math.max(0,graphemes(s,locale).length-1)*letterSpacing;
  for(const g of [...new Intl.Segmenter(locale,{granularity:'word'}).segment(String(text))].map(s=>s.segment)){
    if(g==='\n'){rows.push(line);line='';continue;}
    if(line&&width(line+g)>maxWidth){rows.push(line);line=g;}else line+=g;
    if(width(g)>maxWidth)throw Error('An unbroken word exceeds the slot; enlarge the slot or select an explicit smaller font');
  }
  rows.push(line);
  return {lines:rows.map((text,i)=>({text,x:0,y:i*lineHeight,width:width(text)})),height:rows.length*lineHeight,lineHeight};
}
export function containRect(source,slot,padding=0){
  if(!finite(source.width,source.height,slot.x,slot.y,slot.width,slot.height,padding)||source.width<=0||source.height<=0||slot.width<=2*padding||slot.height<=2*padding)throw Error('Positive source and usable slot required');
  const scale=Math.min((slot.width-2*padding)/source.width,(slot.height-2*padding)/source.height);
  return {x:slot.x+(slot.width-source.width*scale)/2,y:slot.y+(slot.height-source.height*scale)/2,width:source.width*scale,height:source.height*scale,scale};
}
export function focusTransform({target,viewport,padding=0,maxScale=Infinity}){
  const fit=containRect(target,viewport,padding),scale=Math.min(fit.scale,maxScale);
  if(!(scale>0))throw Error('Positive scale required');
  return {scale,x:viewport.x+viewport.width/2-(target.x+target.width/2)*scale,y:viewport.y+viewport.height/2-(target.y+target.height/2)*scale};
}
export function anchoredLabel({anchor,size,offset={x:0,y:0},bounds}){
  if(!finite(anchor.x,anchor.y,size.width,size.height,offset.x,offset.y)||size.width<=0||size.height<=0)throw Error('Actual anchor and label size required');
  let x=anchor.x+offset.x,y=anchor.y+offset.y;
  if(bounds){if(size.width>bounds.width||size.height>bounds.height)throw Error('Label exceeds available bounds');x=Math.min(bounds.x+bounds.width-size.width,Math.max(bounds.x,x));y=Math.min(bounds.y+bounds.height-size.height,Math.max(bounds.y,y));}
  const edge={x:Math.max(x,Math.min(x+size.width,anchor.x)),y:Math.max(y,Math.min(y+size.height,anchor.y))};
  return {box:{x,y,...size},line:{from:{...anchor},to:edge}};
}
export function sampleHandoff(frame,{from,to,startFrame,endFrame,id}){
  if(!id||!finite(frame,startFrame,endFrame)||endFrame<=startFrame)throw Error('Stable ID and actual frame window required');
  const p=clamp((frame-startFrame)/(endFrame-startFrame)),u=p*p*(3-2*p);
  const out={id,progress:p};for(const key of ['x','y','width','height','rotation']){if(from[key]!==undefined||to[key]!==undefined){if(!finite(from[key],to[key]))throw Error('Both handoff endpoints must define '+key);out[key]=from[key]+(to[key]-from[key])*u;}}
  return out;
}
export function activeTokens(tokens,time){
  if(!Number.isFinite(time))throw Error('Actual time required');
  return tokens.map(token=>{if(!finite(token.start,token.end)||token.end<=token.start)throw Error('Aligned token interval required');return {...token,active:token.start<=time&&time<token.end};});
}
export function frameLayout({rect,inset=0,header=0}){
  if(!finite(rect.x,rect.y,rect.width,rect.height,inset,header)||inset<0||header<0||rect.width<=2*inset||rect.height<=2*inset+header)throw Error('Frame needs a usable content region');
  return {outer:{...rect},header:{x:rect.x+inset,y:rect.y+inset,width:rect.width-2*inset,height:header},content:{x:rect.x+inset,y:rect.y+inset+header,width:rect.width-2*inset,height:rect.height-2*inset-header}};
}

// Card regions use measured line heights. Do not position icons by font size.
export function cardRegions({rect,padding=24,gap=16,titleHeight,bodyHeight,iconSize=0}){
  if(!rect||!finite(rect.x,rect.y,rect.width,rect.height,padding,gap,titleHeight,bodyHeight,iconSize)||[padding,gap,titleHeight,bodyHeight,iconSize].some(v=>v<0))throw Error('Measured nonnegative card dimensions required');
  const width=rect.width-2*padding,headHeight=Math.max(titleHeight,iconSize),height=headHeight+(bodyHeight?gap+bodyHeight:0);
  if(width<=0||height>rect.height-2*padding||width<=iconSize+(iconSize?gap:0))throw Error('Content exceeds card; enlarge, split or change the authored layout');
  return {title:{x:rect.x+padding+(iconSize?iconSize+gap:0),y:rect.y+padding+(headHeight-titleHeight)/2,width:width-(iconSize?iconSize+gap:0),height:titleHeight},
    icon:iconSize?{x:rect.x+padding,y:rect.y+padding+(headHeight-iconSize)/2,width:iconSize,height:iconSize}:null,
    body:{x:rect.x+padding,y:rect.y+padding+headHeight+(bodyHeight?gap:0),width,height:bodyHeight}};
}

// Endpoints live outside object bounds, so a request dot and stroke cannot run
// through their own card text. For dense diagrams reserve separate routing lanes.
export function boxConnector({from,to,gap=8,axis='vertical'}){
  if(![from,to].every(r=>r&&finite(r.x,r.y,r.width,r.height)&&r.width>0&&r.height>0)||!finite(gap)||gap<0||!['vertical','horizontal'].includes(axis))throw Error('Positive boxes, axis and nonnegative gap required');
  let points;
  if(axis==='vertical'){
    const direction=Math.sign(to.y+to.height/2-from.y-from.height/2)||1;
    const a={x:from.x+from.width/2,y:from.y+(direction>0?from.height+gap:-gap)},b={x:to.x+to.width/2,y:to.y+(direction>0?-gap:to.height+gap)};
    if((b.y-a.y)*direction<0)throw Error('No connector lane; separate boxes or use another axis');
    const mid=(a.y+b.y)/2;points=[a,{x:a.x,y:mid},{x:b.x,y:mid},b];
  }else{
    const direction=Math.sign(to.x+to.width/2-from.x-from.width/2)||1;
    const a={x:from.x+(direction>0?from.width+gap:-gap),y:from.y+from.height/2},b={x:to.x+(direction>0?-gap:to.width+gap),y:to.y+to.height/2};
    if((b.x-a.x)*direction<0)throw Error('No connector lane; separate boxes or use another axis');
    const mid=(a.x+b.x)/2;points=[a,{x:mid,y:a.y},{x:mid,y:b.y},b];
  }
  const lengths=points.slice(1).map((p,i)=>Math.hypot(p.x-points[i].x,p.y-points[i].y)),length=lengths.reduce((a,b)=>a+b,0);
  return {points,length,d:points.map((p,i)=>`${i?'L':'M'}${p.x} ${p.y}`).join(' '),at(progress){let distance=clamp(progress)*length;for(let i=0;i<lengths.length;i++){if(lengths[i]&&distance<=lengths[i]){const p=points[i],q=points[i+1],t=distance/lengths[i];return {x:p.x+(q.x-p.x)*t,y:p.y+(q.y-p.y)*t};}distance-=lengths[i];}return {...points[points.length-1]};}};
}
