// New font selection: CDN/web fonts -> template-library font files -> fonts
// installed in the actual render environment. Honor specified/verified choices.
// Acquisition is a creative workflow, not performed by initFonts. No binaries ship
// with the skill. Await initFonts before measuring actual text.
import {glyphs} from '../time/timing.js';

// For complete ASR word tokens, not arbitrary grapheme/subword fragments. Keep
// supplied whitespace and unspaced CJK runs. This does not implement RTL layout.
export function needsWordGap(prev,cur){
  const left=String(prev).replace(/[.,!?;:)\]”’]+$/u,''),right=String(cur);
  if(!left||!right||/\s$/u.test(left)||/^\s/u.test(right))return false;
  if(!/[\p{L}\p{N}\p{M}]$/u.test(left)||! /^[\p{L}\p{N}]/u.test(right))return false;
  const a=Array.from(left.replace(/\p{M}+$/u,'')).pop()||'',b=Array.from(right)[0];
  return !/[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}]/u.test(a+b);
}

const GENERIC=new Set(['sans-serif','serif','monospace','cursive']);
const quote=f=>GENERIC.has(f)?f:`"${f}"`;
const stackFor=list=>list.map(quote).join(',');

// Style examples and explicit system-compatibility candidates, not a font whitelist
// or source-priority implementation. Production may explicitly choose any family.
export const FONT_CANDIDATES={
  latinDisplay:['Noto Sans Display','Archivo','Montserrat','Anton','Archivo Black','Helvetica Neue','Arial Black','Impact','Bahnschrift','Futura','sans-serif'],
  latinCondensed:['Bebas Neue','Noto Sans Display Condensed','Arial Narrow','Helvetica Neue','sans-serif'],
  latinBody:['Inter','Lato','Noto Sans','Helvetica Neue','Arial','Segoe UI','sans-serif'],
  latinSerifDisplay:['Playfair Display','Noto Serif Display','Didot','Bodoni 72','Playfair Display','Georgia','serif'],
  latinSerifBody:['Noto Serif','Georgia','Times New Roman','serif'],
  monoLatin:['Noto Mono','Liberation Mono','Menlo','Consolas','Courier New','monospace'],
  cjkHei:['Noto Sans CJK SC','Source Han Sans SC','PingFang SC','Microsoft YaHei','WenQuanYi Zen Hei','sans-serif'],
  cjkSong:['Noto Serif CJK SC','Source Han Serif SC','Songti SC','SimSun','serif'],
  cjkMono:['Noto Sans Mono CJK SC','Noto Sans Mono','Source Han Mono SC','monospace'],
  hand:['Caveat','Bradley Hand','Segoe Print','cursive'],
  kai:['AR PL UKai CN','Kaiti SC','STKaiti','KaiTi','LXGW WenKai','serif'],
};

// ---- Is a family actually installed? ----
// document.fonts.check() returns true even for a missing name (it only asks whether
// fallback can render), so it cannot detect availability. Instead compare metrics
// of a probe string rendered with each generic baseline vs. with the candidate on
// top: an installed face changes the metrics; an absent one leaves them identical.
const PROBE_STR='ABCDEFGHILMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz .0123456789天地玄黄宇宙洪荒';
const BASE_FONTS=['monospace','sans-serif','serif'];
let probeCtx;
function metricSig(font){
  probeCtx ??= document.createElement('canvas').getContext('2d');
  probeCtx.font=font;
  const m=probeCtx.measureText(PROBE_STR);
  return `${(m.width*100|0)}|${(m.actualBoundingBoxAscent*100|0)}|${(m.actualBoundingBoxDescent*100|0)}`;
}
function familyInstalled(family){
  if(GENERIC.has(family))return true;
  try{
    const base=BASE_FONTS.map(b=>metricSig(`100px ${b}`));
    return BASE_FONTS.some((b,i)=>metricSig(`100px "${family}",${b}`)!==base[i]);
  }catch(e){return false;}
}
// Synchronous: first installed candidate; falls back to the generic last entry.
export function firstAvailable(list){
  if(!Array.isArray(list)||!list.length)throw new TypeError('Font candidates required');
  for(const f of list){ if(familyInstalled(f)) return f; }
  return list[list.length-1];
}
// Async confirmation via local() — catches the rare metric-collision false negative.
export async function familyAvailable(family){
  if(familyInstalled(family))return true;
  try{
    const face=new FontFace(`__probe_${family.replace(/\W/g,'')}`,`local("${family}")`);
    await face.load(); return true;
  }catch(e){return false;}
}
export async function firstInstalled(list){
  if(!Array.isArray(list)||!list.length)throw new TypeError('Font candidates required');
  for(const f of list){ if(await familyAvailable(f)) return f; }
  return list[list.length-1];
}

// Register a VERIFIED file/URL acquired from CDN, library, or a specified source:
// src may be a file copied into the project (e.g. './public/fonts/Anton.ttf') or
// a verified CDN URL (https://…). Both are loaded and added before rendering.
const registered=new Set(), loads=new Map();
export async function registerFont(family,src,o={}){
  if(!family||!src)throw new TypeError('Font family and src required');
  const descriptors={weight:String(o.weight??'normal'),style:o.style||'normal',stretch:o.stretch||'normal',unicodeRange:o.unicodeRange||'U+0-10FFFF'};
  const url=new URL(src,document.baseURI).href,key=JSON.stringify([family,url,descriptors]);
  if(!loads.has(key))loads.set(key,(async()=>{
    const face=new FontFace(family,`url(${JSON.stringify(url)})`,descriptors);
    await face.load();document.fonts.add(face);registered.add(family);return face;
  })());
  try{return await loads.get(key);}catch(error){loads.delete(key);throw new Error(`Font failed: ${family} ${url}`,{cause:error});}
}
export const loadProjectFonts=(decls=[])=>Promise.all(decls.map(d=>registerFont(d.family,d.src,d)));

// One configuration adapter for all four engines. Keep the single-file font
// alias working, but let explicit fonts / role preferences override that alias.
// resolveFile differs between a static browser project and Remotion staticFile().
export function fontOptionsFromConfig(cfg={},resolveFile=file=>'./public/'+file){
  const fonts=(cfg.fonts||[]).map(f=>({...f,src:f.src||resolveFile(f.file)}));
  if(cfg.font&&!fonts.some(f=>f.family==='VideoFont')){
    fonts.push({family:'VideoFont',src:resolveFile(cfg.font)});
  }
  return {fonts,prefer:{...(cfg.font?{latinDisplay:'VideoFont',latinBody:'VideoFont'}:{}),...(cfg.fontPrefer||{})},
    roles:cfg.fontRoles||{},fallback:cfg.fontFallback??(cfg.creationKind==='engine-smoke'?'system':'none')};
}

// Resolve only chosen components. Unused roles need no font acquisition; accessing
// an unchosen stack gives an actionable error instead of silently picking a look.
const resolvedStacks={};
/** @type {Record<string,string>} */
const FAMILY=new Proxy(resolvedStacks,{get(target,key){
  if(typeof key!=='string'||key==='then'||key==='toJSON')return Reflect.get(target,key);
  if(!Object.hasOwn(target,key)||!target[key])throw new Error(`Font stack '${key}' is unselected. Set the relevant fontPrefer component, or pass an explicitly chosen family to the drawing call. Use fontFallback:system only for intentional system fallback.`);
  return target[key];
}});
async function buildStacks(prefer={},fallback='none'){
  if(!['none','system'].includes(fallback))throw new Error('Font fallback must be none or explicitly system');
  if(!prefer||typeof prefer!=='object'||Array.isArray(prefer))throw new Error('Font preferences must be an object');
  for(const key of Object.keys(prefer))if(!(key in FONT_CANDIDATES))throw new Error(`Unknown font component: ${key}`);
  const selected={};
  for(const [comp,list] of Object.entries(FONT_CANDIDATES)){
    const p=prefer[comp];
    if(p!==undefined&&(typeof p!=='string'||!p.trim()))throw new Error(`Invalid preferred family: ${comp}`);
    if(p && !(registered.has(p)||await familyAvailable(p)))throw new Error(`Preferred font unavailable: ${comp}=${p}`);
    if(p)selected[comp]=p;
    else if(fallback==='system')selected[comp]=await firstInstalled(list);
  }
  const s=selected,st=(generic,...f)=>{
    const chosen=f.filter(Boolean);
    return chosen.length?stackFor([...new Set([...chosen,generic])]):null;
  };
  const ui=st('sans-serif',s.latinBody,s.cjkHei),display=st('sans-serif',s.latinDisplay,s.cjkHei);
  return {selected,stacks:{ui,display,sans:ui,grotesk:display,black:display,
    condensed:st('sans-serif',s.latinCondensed,s.cjkHei),
    serif:st('serif',s.latinSerifDisplay,s.cjkSong),serifItalic:st('serif',s.latinSerifDisplay,s.cjkSong),
    serifBody:st('serif',s.latinSerifBody,s.cjkSong),mono:st('monospace',s.monoLatin,s.cjkMono),
    hand:st('cursive',s.hand,s.kai),kai:st('serif',s.kai,s.cjkSong),
    cjkDisplay:st('sans-serif',s.cjkHei),cjkHei:st('sans-serif',s.cjkHei),cjkSong:st('serif',s.cjkSong),
    monoCjk:st('monospace',s.cjkMono)}};
}

// Semantic aliases are editable; they do not choose a font family.
const DEFAULT_ROLES={hero:'display',sub:'ui',lyric:'ui',body:'ui',meta:'mono'};
const ROLE={...DEFAULT_ROLES};

// modular scale tuned for a 1080-wide vertical canvas
const SCALE={display:210, h1:140, h2:104, h3:72, body:44, small:34, credit:27};
const SPACING={
  // letter-spacing in em; CJK literary gets AIR, big latin display gets tight
  latinDisplay:-.02, latinBody:.0, cjkLiterary:.12, cjkBody:.04, cjkTitle:-.01,
  lineTitle:1.12, lineBody:1.55, lineLoose:1.8,
};
// layout: margins, columns, safe zones (1080x1920 reference)
const LAYOUT={margin:78, gutter:36, rule:3, safeBottom:78, safeRight:78,
  columns:6, colW:(1080-78*2-36*5)/6};

export const TYPE={FAMILY,ROLE,SCALE,SPACING,LAYOUT};

// Reference values are design starting points, not a fixed output size.
export function createType(width,height,o={}){
  if(!Number.isFinite(width)||!Number.isFinite(height)||width<=0||height<=0)throw new TypeError('Positive frame dimensions required');
  const k=Math.min(width/1080,height/1920),margin=o.margin??width*78/1080,gutter=o.gutter??width*36/1080,columns=o.columns??6;
  const safe={top:0,right:0,bottom:0,left:0,...o.safeInsets};
  if(![margin,gutter,...Object.values(safe)].every(v=>Number.isFinite(v)&&v>=0)||!Number.isInteger(columns)||columns<1||Object.keys(safe).some(k=>!['top','right','bottom','left'].includes(k)))throw new TypeError('Nonnegative layout dimensions and integer columns required');
  const left=Math.max(margin,safe.left),right=Math.max(margin,safe.right),bottom=Math.max(margin,safe.bottom),top=Math.max(margin,safe.top);
  const colW=(width-left-right-gutter*(columns-1))/columns;
  if(colW<=0||height-top-bottom<=0)throw new RangeError('Insets and grid leave no content area');
  const sizes={...Object.fromEntries(Object.entries(SCALE).map(([key,value])=>[key,value*k])),...o.scale};
  if(Object.values(sizes).some(v=>!Number.isFinite(v)||v<=0))throw new TypeError('Positive finite type sizes required');
  return {FAMILY,ROLE,SPACING:{...SPACING,...o.spacing},SCALE:sizes,
    LAYOUT:{...LAYOUT,margin,gutter,columns,rule:Math.max(1,3*k),safeTop:top,safeLeft:left,safeBottom:bottom,safeRight:right,colW}};
}

let fontsResolved=false;
export let FONT_REPORT=null;
// fonts: explicit verified [{family,src,weight,style,stretch}]; prefer maps
// FONT_CANDIDATES component keys to exact family names. Failure is explicit.
export async function initFonts(o={}){
  if(o.families||o.baseURL)throw new Error('Use initFonts({fonts:[{family,src}],prefer}); bundled fonts are not provided');
  await loadProjectFonts(o.fonts||[]);
  await document.fonts.ready;
  const {selected,stacks}=await buildStacks(o.prefer,o.fallback);
  const roles={...DEFAULT_ROLES,...o.roles};
  if(Object.values(roles).some(key=>typeof key!=='string'||!Object.hasOwn(stacks,key)))throw new Error('fontRoles values must name known font stacks');
  Object.assign(resolvedStacks,stacks);for(const key of Object.keys(ROLE))delete ROLE[key];Object.assign(ROLE,roles);fontsResolved=true;
  const genericComponents=Object.keys(selected).filter(k=>GENERIC.has(selected[k]));
  FONT_REPORT={selected,stacks:{...stacks},genericComponents,registered:[...registered],
    requested:o.prefer||{},fallback:o.fallback??'none',roles:{...roles},unselectedStacks:Object.keys(stacks).filter(k=>!stacks[k]),declared:(o.fonts||[]).map(f=>({family:f.family,weight:f.weight??'normal',style:f.style||'normal'})),
    coverageNote:'Registration and role selection only; not proof of per-glyph coverage, actual drawing usage or source-priority decisions.'};
  globalThis.__fontReport=FONT_REPORT;
  if(genericComponents.length)console.warn('Font roles need actual-text verification or licensed font acquisition:',genericComponents.join(', '));
  return TYPE;
}
export const loadFonts=initFonts;
export const isFontsResolved=()=>fontsResolved;

const isCJK=ch=>/[\u3000-\u9fff\uff00-\uffef\u3040-\u30ff]/.test(ch);
const spaceWidth=(ctx,text)=>ctx.measureText(text).width;

// set ctx font + alignment + letter-spacing
export function prepare(ctx,o={}){
  const family=o.family||FAMILY.ui;
  const size=o.size||SCALE.body;
  const weight=o.weight||400;
  const style=o.style?o.style+' ':'';
  ctx.font=`${style}${weight} ${size}px ${family}`;
  ctx.textAlign=o.align||'left';
  ctx.textBaseline=o.baseline||'top';
  if('letterSpacing' in ctx){ctx.letterSpacing=o.spacing!==undefined?`${o.spacing}em`:'0em';}
}

// advanced width for a single run, honouring em letter-spacing (manual fallback)
function runWidth(ctx,text,size,spacing){
  let w=spaceWidth(ctx,text);
  if(spacing&&!('letterSpacing' in ctx)){const chars=glyphs(text);w=chars.reduce((sum,ch)=>sum+spaceWidth(ctx,ch),0)+spacing*size*Math.max(0,chars.length-1);}
  return w;
}

// break text into visual lines that fit `width`. CJK wraps per glyph; latin per word.
export function breakLines(ctx,text,width,size,spacing){
  if(!Number.isFinite(width)||width<=0)throw new TypeError('Positive text width required');
  const out=[];
  for(const paragraph of String(text).split('\n')){
    const units=[];let word='';
    const flush=()=>{if(word){units.push(word);word='';}};
    for(const ch of glyphs(paragraph)){
      if(isCJK(ch)||/\s/u.test(ch)){flush();units.push(ch);}else word+=ch;
    }
    flush();
    // Keep common closing punctuation with its preceding unit.
    const tokens=[];
    for(const unit of units){if(/^[，。！？、；：）》】」』]/u.test(unit)&&tokens.length)tokens[tokens.length-1]+=unit;else tokens.push(unit);}
    let line='';
    const push=()=>{out.push(line);line='';};
    for(const token of tokens){
      if(!line&&/^\s+$/u.test(token))continue;
      if(runWidth(ctx,line+token,size,spacing)>width&&line){line=line.trimEnd();push();}
      if(/^\s+$/u.test(token)&&!line)continue;
      if(runWidth(ctx,token,size,spacing)<=width){line+=token;continue;}
      for(const ch of glyphs(token)){
        if(runWidth(ctx,ch,size,spacing)>width)throw new RangeError('Text glyph exceeds width; enlarge layout or reduce size');
        if(runWidth(ctx,line+ch,size,spacing)>width&&line)push();
        line+=ch;
      }
    }
    line=line.trimEnd();
    push();
  }
  return out;
}

function drawRun(ctx,text,x,y,size,spacing,method='fillText'){
  if(!spacing||'letterSpacing' in ctx){ctx[method](text,x,y);return;}
  let cx=x;
  for(const ch of glyphs(text)){ctx[method](ch,cx,y);cx+=spaceWidth(ctx,ch)+spacing*size;}
}

// Measure before painting. A supplied height is a constraint, never an implicit clip.
export function layoutBlock(ctx,text,o={}){
  const type=createType(ctx.canvas.width,ctx.canvas.height);
  const requested=o.size??type.SCALE.body,width=o.width??ctx.canvas.width-type.LAYOUT.margin*2;
  const height=o.height??Infinity,spacing=o.spacing??0,minSize=o.minSize??requested*.65;
  if(!Number.isFinite(requested)||requested<=0||!(height>0)||!Number.isFinite(width)||width<=0)throw new TypeError('Positive text dimensions required');
  if(o.fit&&o.fit!=='shrink')throw new TypeError('fit must be shrink');
  if(o.fit&&(!Number.isFinite(minSize)||minSize<=0||minSize>requested))throw new TypeError('Invalid minimum font size');
  const measure=size=>{
    prepare(ctx,{...o,size,align:'left',baseline:'top'});
    const lineH=size*(o.lineHeight??SPACING.lineBody);
    if(!Number.isFinite(lineH)||lineH<=0)throw new TypeError('Positive line height required');
    const lines=breakLines(ctx,text,width,size,spacing),widths=lines.map(s=>runWidth(ctx,s,size,spacing));
    const stroke=o.stroke?(o.stroke.width??size*.06)/2:0;
    let left=Infinity,right=-Infinity,top=Infinity,bottom=-Infinity;
    lines.forEach((line,i)=>{
      const w=widths[i],m=ctx.measureText(line),lx=o.align==='center'?-w/2:o.align==='right'?-w:0;
      left=Math.min(left,lx-(m.actualBoundingBoxLeft??0)-stroke);
      right=Math.max(right,lx+(m.actualBoundingBoxRight??w)+stroke);
      top=Math.min(top,i*lineH-(m.actualBoundingBoxAscent??0)-stroke);
      bottom=Math.max(bottom,i*lineH+(m.actualBoundingBoxDescent??size)+stroke);
    });
    // Canvas 'top' is an em-box baseline, not the top of actual ink. Some
    // fonts extend above it. Move all line baselines together so the block
    // really starts at y; use the same offset for measuring and drawing.
    const baselineOffset=Math.max(0,-top);
    top+=baselineOffset;bottom+=baselineOffset;
    const blockHeight=Math.max(lines.length*lineH,bottom);
    const origin=o.align==='center'?-width/2:o.align==='right'?-width:0;
    const fits=blockHeight<=height&&left>=origin-.75&&right<=origin+width+.75;
    return {size,lineH,baselineOffset,lines,widths,width:Math.max(0,...widths),height:blockHeight,ink:[left,top,right-left,bottom-top],fits};
  };
  ctx.save();try{
    let result;
    try{result=measure(requested);}catch(e){if(!o.fit||!(e instanceof RangeError))throw e;}
    if(o.fit&&(!result||!result.fits)){
      let lo=minSize,hi=requested;result=measure(lo);
      if(!result.fits)throw new RangeError('Text cannot fit at minimum size; enlarge the box or split the content');
      // Shrinking changes wraps; retain the last actually measured fitting candidate.
      for(let i=0;i<18;i++){const mid=(lo+hi)/2;let m;try{m=measure(mid);}catch(e){if(!(e instanceof RangeError))throw e;}
        if(m?.fits){lo=mid;result=m;}else hi=mid;}
    }
    if(Number.isFinite(height)&&!result.fits)throw new RangeError(`Text exceeds ${width}×${height}: needs ${result.width.toFixed(1)}×${result.height.toFixed(1)}`);
    return result;
  }finally{ctx.restore();}
}

// Draw a text block; returns measured {width,height}. x,y is the block origin and
// `align` positions the block relative to x (left/center/right).
export function drawBlock(ctx,text,x,y,o={}){
  ctx.save();
  try{
  const measured=layoutBlock(ctx,text,o),{size,lineH,baselineOffset,lines}=measured;
  const spacing=o.spacing??0;
  prepare(ctx,{...o,size,align:'left',baseline:'top'});
  const align=o.align||'left';
  lines.forEach((ln,li)=>{
    const w=runWidth(ctx,ln,size,spacing);
    let lx=x;
    if(align==='center')lx=x-w/2;
    else if(align==='right')lx=x-w;
    // text effects (restrained defaults)
    if(o.shadow){ctx.save();ctx.shadowColor=o.shadow.color||'rgba(0,0,0,.35)';ctx.shadowBlur=o.shadow.blur||size*.18;ctx.shadowOffsetY=o.shadow.y||size*.06;}
    if(o.stroke){ctx.lineWidth=o.stroke.width||size*.06;ctx.strokeStyle=o.stroke.color||'#000';drawRun(ctx,ln,lx,y+baselineOffset+li*lineH,size,spacing,'strokeText');}
    if(o.fill!==undefined)ctx.fillStyle=o.fill;
    drawRun(ctx,ln,lx,y+baselineOffset+li*lineH,size,spacing);
    if(o.shadow)ctx.restore();
  });
  return {width:measured.width,height:measured.height,lines:lines.length,size,ink:measured.ink};
  }finally{ctx.restore();}
}

// Measure every part before painting. Eyebrow wrapping must move the title;
// a fixed offset based on font size is not a valid multi-line layout.
export function layoutHeadline(ctx,o){
  const type=o.type||createType(ctx.canvas.width,ctx.canvas.height),scale=type.SCALE,layout=type.LAYOUT,k=scale.body/SCALE.body;
  const {x,y,width,eyebrow,title,standfirst,fill=ctx.fillStyle,accent=fill,align='left',family=FAMILY.grotesk,size=scale.h1}=o;
  if(![x,y,width].every(Number.isFinite)||width<=0)throw new TypeError('Finite headline origin and positive width required');
  for(const key of ['eyebrowGap','titleGap'])if(o[key]!==undefined&&(!Number.isFinite(o[key])||o[key]<0))throw new RangeError(`${key} must be finite and nonnegative`);
  let cy=y,rule=null;const parts=[];
  const add=(id,text,style)=>{
    const measured=layoutBlock(ctx,text,{...style,width,align});
    if(!measured.fits)throw new RangeError('Headline ink exceeds available width');
    parts.push({id,text,x,y:cy,options:{...style,width,height:measured.height,align}});cy+=measured.height;
  };
  if(eyebrow){
    add('eyebrow',eyebrow,{size:scale.small,weight:600,family:FAMILY.ui,spacing:.18,fill:accent});
    cy+=o.eyebrowGap??scale.small*.35;
    if(o.rule){
      const rw=align==='center'?width/2:width;
      rule={x:align==='center'?x-rw/2:align==='right'?x-rw:x,y:cy,width:rw,lineWidth:layout.rule,fill:accent};cy+=26*k;
    }
  }
  add('title',title,{size,weight:o.weight??800,family,spacing:SPACING.latinDisplay,lineHeight:SPACING.lineTitle,fill});
  if(standfirst){
    cy+=o.titleGap??18*k;
    add('standfirst',standfirst,{size:scale.body,weight:400,family:FAMILY.ui,lineHeight:SPACING.lineBody,fill:o.muted??fill});
  }
  const height=cy-y;
  if(o.height!==undefined&&(!Number.isFinite(o.height)||o.height<=0||height>o.height))throw new RangeError(`Headline needs ${height}px; available ${o.height}px`);
  return {height,parts,rule};
}
export function drawHeadline(ctx,o){
  const plan=layoutHeadline(ctx,o);
  ctx.save();try{
    for(const part of plan.parts)drawBlock(ctx,part.text,part.x,part.y,part.options);
    if(plan.rule){const r=plan.rule;ctx.strokeStyle=r.fill;ctx.lineWidth=r.lineWidth;ctx.beginPath();ctx.moveTo(r.x,r.y);ctx.lineTo(r.x+r.width,r.y);ctx.stroke();}
    return plan.height;
  }finally{ctx.restore();}
}

// Centred lyric line; per-glyph choreography is implemented by the project.
export function drawLyric(ctx,text,x,y,o={}){
  ctx.save();
  try{
  const size=o.size||createType(ctx.canvas.width,ctx.canvas.height).SCALE.h3;
  prepare(ctx,{family:o.family||FAMILY.sans,size,weight:o.weight||600,align:'center',baseline:'middle',spacing:o.spacing});
  if(o.stroke){ctx.lineWidth=o.stroke.width||size*.05;ctx.strokeStyle=o.stroke.color||'rgba(0,0,0,.45)';ctx.strokeText(text,x,y);}
  if(o.shadow){ctx.shadowColor=o.shadow.color||'rgba(0,0,0,.4)';ctx.shadowBlur=o.shadow.blur||10;}
  if(o.fill!==undefined)ctx.fillStyle=o.fill;ctx.fillText(text,x,y);
  }finally{ctx.restore();}
}

// Lower-third caption; optional accent bar and platform-specific insets are explicit.
export function drawLowerThird(ctx,text,o={}){
  ctx.save();
  try{
    const type=o.type||createType(ctx.canvas.width,ctx.canvas.height,{safeInsets:o.safeInsets}),layout=type.LAYOUT;
    const x=o.x??layout.safeLeft,width=o.width??(ctx.canvas.width-x-layout.safeRight),size=o.size??type.SCALE.h3;
    const k=type.SCALE.body/SCALE.body,inset=o.accent?26*k:0,fill=o.fill??ctx.fillStyle;
    const options={width:width-inset,size,weight:o.weight??700,family:o.family||FAMILY.ui,fill,lineHeight:type.SPACING.lineTitle};
    const measured=layoutBlock(ctx,text,options),y=o.y??(ctx.canvas.height-layout.safeBottom-measured.height);
    if(y<layout.safeTop&&o.y===undefined)throw new RangeError('Lower third exceeds safe content area; resize or recompose');
    if(o.accent){ctx.fillStyle=o.accent;ctx.fillRect(x,y,8*k,measured.height);}
    return drawBlock(ctx,text,x+inset,y,options);
  }finally{ctx.restore();}
}

// Credit uses the same measured block and content insets as the lower third.
export function drawCredit(ctx,text,o={}){
  const type=o.type||createType(ctx.canvas.width,ctx.canvas.height,{safeInsets:o.safeInsets}),layout=type.LAYOUT;
  const align=o.align||'right',x=o.x??(align==='right'?ctx.canvas.width-layout.safeRight:layout.safeLeft);
  const options={width:o.width??(ctx.canvas.width-layout.safeLeft-layout.safeRight),size:o.size??type.SCALE.credit,
    weight:o.weight??500,family:o.family||FAMILY.ui,fill:o.fill??ctx.fillStyle,align};
  const measured=layoutBlock(ctx,text,options),y=o.y??(ctx.canvas.height-layout.safeBottom-measured.height);
  if(y<layout.safeTop&&o.y===undefined)throw new RangeError('Credit exceeds safe content area; resize or recompose');
  return drawBlock(ctx,text,x,y,options);
}

// Vertical CJK line (right-to-left literary layout); returns nothing.
export function drawVertical(ctx,text,x,y,o={}){
  ctx.save();
  try{
  const size=o.size||createType(ctx.canvas.width,ctx.canvas.height).SCALE.body;
  prepare(ctx,{family:o.family||FAMILY.kai,size,weight:o.weight||400,align:'center',baseline:'top'});
  let yy=y;
  for(const ch of glyphs(String(text))){
    if(ch==='/'||ch===','){yy+=size*.5;continue;}
    if(o.fill!==undefined)ctx.fillStyle=o.fill;ctx.fillText(ch,x,yy);yy+=size*1.06;
  }
  }finally{ctx.restore();}
}

// Kinetic runs: each item is an independently shaped glyph/word (not a full
// typesetting engine). Group ligatures/connected scripts in one item. Measure
// after fonts resolve; use the returned layout for drawing and subsequent transforms.
export function measureGlyph(ctx,text,o={}){
  if(typeof text!=='string'||!text.length)throw new TypeError('Nonempty glyph/word string required');
  const size=o.size??SCALE.body;
  if(!Number.isFinite(size)||size<=0)throw new TypeError('Positive font size required');
  ctx.save();try{
    prepare(ctx,{...o,size,align:'left',baseline:'alphabetic',spacing:0});
    const m=ctx.measureText(String(text));
    const ink=[-m.actualBoundingBoxLeft,-m.actualBoundingBoxAscent,
      m.actualBoundingBoxLeft+m.actualBoundingBoxRight,
      m.actualBoundingBoxAscent+m.actualBoundingBoxDescent];
    if(!ink.every(Number.isFinite))throw new Error('Actual glyph bounds unavailable');
    return {text:String(text),font:ctx.font,advance:m.width,ink,
      // The physical lower ink edge, not the centre of the em box.
      pivot:[ink[0]+ink[2]/2,ink[1]+ink[3]]};
  }finally{ctx.restore();}
}

export function layoutGlyphRun(ctx,items,{x=0,y=0,gap=0,align='left',...defaults}={}){
  if(!Array.isArray(items)||!items.length||![x,y,gap].every(Number.isFinite)||gap<0||!['left','center','right'].includes(align))throw new TypeError('Items, finite origin, nonnegative gap and alignment required');
  const ids=new Set();let cursor=0;
  const run=items.map(item=>{
    if(!item||typeof item.id!=='string'||!item.id||ids.has(item.id))throw new TypeError('Unique nonempty item IDs required');
    ids.add(item.id);
    const o={...defaults,...item},measured=measureGlyph(ctx,o.text,o);
    const sx=o.scaleX??1,sy=o.scaleY??1,angle=o.angle??0,pivot=o.pivot??measured.pivot;
    if(![sx,sy,angle,...(Array.isArray(pivot)?pivot:[])].every(Number.isFinite)||!Array.isArray(pivot)||pivot.length!==2)throw new TypeError('Finite scale, angle and xy pivot required');
    const c=Math.cos(angle),s=Math.sin(angle),linear=[c*sx,s*sx,-s*sy,c*sy];
    const [ix,iy,iw,ih]=measured.ink;
    // Spaces reserve advance; their zero-height ink contributes no painted area.
    const rect=iw>0&&ih>0?measured.ink:[0,0,measured.advance,0];
    const [rx,ry,rw,rh]=rect;
    const corners=[[rx,ry],[rx+rw,ry],[rx+rw,ry+rh],[rx,ry+rh]].map(([px,py])=>[
      linear[0]*(px-pivot[0])+linear[2]*(py-pivot[1]),
      linear[1]*(px-pivot[0])+linear[3]*(py-pivot[1])]);
    const minX=Math.min(...corners.map(p=>p[0])),maxX=Math.max(...corners.map(p=>p[0]));
    const px=cursor-minX;cursor+=maxX-minX+gap;
    return {id:item.id,...measured,pivot,linear,px,fill:o.fill,
      visible:iw>0&&ih>0&&Math.abs(sx*sy)>1e-10,corners};
  });
  const width=Math.max(0,cursor-gap),origin=x-(align==='center'?width/2:align==='right'?width:0);
  for(const g of run){
    const px=origin+g.px,[a,b,c,d]=g.linear,[ox,oy]=g.pivot;
    g.matrix=[a,b,c,d,px-a*ox-c*oy,y-b*ox-d*oy];
    g.polygon=g.corners.map(([cx,cy])=>[px+cx,y+cy]);
    delete g.corners;delete g.px;delete g.linear;
  }
  return {items:run,width,x:origin,y};
}

export function drawGlyphRun(ctx,run,{fill}={}){
  // Use the laid-out canvas-local coordinates and the caller's current transform.
  for(const g of run.items){
    ctx.save();try{
      ctx.transform(...g.matrix);ctx.font=g.font;ctx.textAlign='left';ctx.textBaseline='alphabetic';
      if('letterSpacing' in ctx)ctx.letterSpacing='0px';
      if(g.fill!==undefined||fill!==undefined)ctx.fillStyle=g.fill??fill;
      if(g.visible){
        ctx.fillText(g.text,0,0);
      }
    }finally{ctx.restore();}
  }
  return run;
}
