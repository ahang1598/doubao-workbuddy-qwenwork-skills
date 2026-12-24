// Pure layout in one declared coordinate space. Measure real content first;
// draw directly from the returned boxes. These functions never shrink or drop items.
const finite=v=>Number.isFinite(v);
function rect(r){
  if(!Array.isArray(r)||r.length!==4||!r.every(finite)||r[2]<=0||r[3]<=0)throw new TypeError('Positive [x,y,width,height] required');
  return r;
}
const nonnegative=(v,name)=>{if(!finite(v)||v<0)throw new TypeError(`${name} must be finite and nonnegative`);return v;};
export function insetRect(bounds,padding=0){
  const [x,y,w,h]=rect(bounds);
  const p=typeof padding==='number'?{top:padding,right:padding,bottom:padding,left:padding}:padding;
  if(!p||Object.keys(p).some(k=>!['top','right','bottom','left'].includes(k)))throw new TypeError('Padding needs top/right/bottom/left');
  const {top=0,right=0,bottom=0,left=0}=p;
  [top,right,bottom,left].forEach(v=>nonnegative(v,'Padding'));
  return rect([x+left,y+top,w-left-right,h-top-bottom]).slice();
}
function itemsOf(items){
  if(!Array.isArray(items)||!items.length)throw new TypeError('Nonempty measured items required');
  const ids=new Set();
  for(const item of items){
    if(typeof item.id!=='string'||!item.id||ids.has(item.id))throw new TypeError('Unique stable item IDs required');ids.add(item.id);
    if(!finite(item.height)||item.height<=0||item.width!==undefined&&(!finite(item.width)||item.width<=0))throw new TypeError('Positive measured item dimensions required');
  }
}
export function stackLayout(items,{bounds,gap=0,align='start'}={}){
  const [x,y,w,h]=rect(bounds);itemsOf(items);nonnegative(gap,'Gap');
  if(!['start','center','end'].includes(align))throw new TypeError('Alignment must be start/center/end');
  const required=items.reduce((s,i)=>s+i.height,0)+gap*(items.length-1);
  if(required>h+1e-7)throw new RangeError(`Stack needs ${required}px height; available ${h}px. Reflow or recompose.`);
  let cy=y;
  const placed=items.map(item=>{
    const iw=item.width??w;if(iw>w+1e-7)throw new RangeError(`Item ${item.id} needs ${iw}px width; available ${w}px`);
    const box=[x+(w-iw)*(align==='center'?.5:align==='end'?1:0),cy,iw,item.height];cy+=item.height+gap;
    return {...item,box};
  });
  return {bounds:bounds.slice(),height:required,items:placed};
}
// Heights must be measured at the returned column width formula, not guessed.
// Each row uses its tallest item; equalRows reserves the tallest row for all rows.
export function gridLayout(items,{bounds,columns=1,columnGap=0,rowGap=0,equalRows=false}={}){
  const [x,y,w,h]=rect(bounds);itemsOf(items);nonnegative(columnGap,'Column gap');nonnegative(rowGap,'Row gap');
  if(!Number.isSafeInteger(columns)||columns<1)throw new TypeError('Positive integer columns required');
  const columnWidth=(w-(columns-1)*columnGap)/columns;
  if(columnWidth<=0)throw new RangeError('Columns and gaps leave no content width');
  const rows=Math.ceil(items.length/columns),heights=Array(rows).fill(0);
  items.forEach((item,i)=>{
    if((item.width??columnWidth)>columnWidth+1e-7)throw new RangeError(`Item ${item.id} exceeds column width ${columnWidth}`);
    heights[Math.floor(i/columns)]=Math.max(heights[Math.floor(i/columns)],item.height);
  });
  if(equalRows)heights.fill(Math.max(...heights));
  const required=heights.reduce((a,b)=>a+b,0)+(rows-1)*rowGap;
  if(required>h+1e-7)throw new RangeError(`Grid needs ${required}px height; available ${h}px. Change columns, grouping or frame.`);
  const offsets=[];let cy=y;for(const rh of heights){offsets.push(cy);cy+=rh+rowGap;}
  return {bounds:bounds.slice(),columnWidth,height:required,rowHeights:heights,
    items:items.map((item,i)=>({...item,box:[x+(i%columns)*(columnWidth+columnGap),offsets[Math.floor(i/columns)],columnWidth,heights[Math.floor(i/columns)]]}))};
}
