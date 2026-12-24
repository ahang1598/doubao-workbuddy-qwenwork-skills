// Minimal native subtitle layers. Same global seconds and supplied font files as picture.
import {needsWordGap} from './typography.js';
import {fitCaption} from './caption-layout.js';

const enabled=cfg=>cfg.captions!==false&&cfg.captions?.enabled!==false;
const rowsAt=(timeline,cfg,t)=>enabled(cfg)?(timeline.captions||[]).filter(r=>r.start<=t&&t<r.end):[];
function runs(row,o,t){
  if((o.mode==='word'||o.mode===undefined)&&row.words?.length){
    return row.words.map((word,i)=>({text:(i&&needsWordGap(row.words[i-1].text,word.text)?' ':'')+word.text,
      active:word.start<=t&&t<word.end}));
  }
  return [{text:row.text,active:false}];
}
function styleFor(cfg,TYPE){
  const o=cfg.captions||{},s=Math.min(cfg.width/1920,cfg.height/1080),base=o.fontSize??32*s;
  return {...o,fontFamily:o.fontFamily||TYPE.FAMILY.ui,fontSize:base,minFontSize:o.minFontSize??Math.min(base,20*s),
    maxLines:o.maxLines??2,lineHeight:o.lineHeight??1.35,maxWidth:Math.min(cfg.width,o.maxWidth??cfg.width*.88),
    bottom:o.bottom??cfg.height*.075,gap:8*s,color:o.color??cfg.theme?.ink??'#111',
    activeColor:o.activeColor??cfg.theme?.accent??o.color??cfg.theme?.ink??'#111',
    background:o.background??cfg.theme?.captionBg??'rgba(255,255,255,.92)'};
}
function rowLayout(row,o,t){
  const parts=runs(row,o,t),text=parts.map(r=>r.text).join('');
  return {row,parts,text,fit:fitCaption(text,o.fontFamily,o.fontSize,o.minFontSize,o.maxWidth,o.lineHeight,o.maxLines)};
}

export function createHtmlCaptions({frame,cfg,timeline,TYPE}){
  const layer=document.createElement('div'),o=styleFor(cfg,TYPE);
  layer.dataset.captionLayer='html';
  Object.assign(layer.style,{position:'absolute',zIndex:'100',pointerEvents:'none',left:'0',right:'0',
    bottom:o.bottom+'px',display:'flex',flexDirection:'column',alignItems:'center',gap:o.gap+'px'});
  frame.appendChild(layer);let previous='';
  return {draw(t){
    const layouts=rowsAt(timeline,cfg,t).map(row=>rowLayout(row,o,t));
    const key=JSON.stringify(layouts);if(key===previous)return;previous=key;
    layer.replaceChildren(...layouts.map(({parts,fit})=>{
      const line=document.createElement('div');line.dataset.captionFit=fit.fits?'fit':'overflow';
      Object.assign(line.style,{width:'max-content',maxWidth:o.maxWidth+'px',boxSizing:'border-box',
        fontFamily:o.fontFamily,fontSize:fit.fontSize+'px',fontWeight:'400',fontStyle:'normal',fontSynthesis:'none',
        lineHeight:String(o.lineHeight),whiteSpace:'pre-wrap',overflowWrap:'anywhere',textAlign:'center',
        padding:'.25em .4em',color:o.color,background:o.background});
      for(const part of parts){const span=document.createElement('span');span.textContent=part.text;span.style.color=part.active?o.activeColor:o.color;line.appendChild(span);}
      return line;
    }));
  },dispose(){layer.remove();}};
}

// Wrap intact graphemes, preferring a preceding whitespace break for Latin words.
// Keep all lines if minFontSize cannot meet maxLines; no clipping or new timestamps.
function wrap(parts,ctx,width){
  const tokens=parts.flatMap(part=>[...new Intl.Segmenter(undefined,{granularity:'grapheme'}).segment(part.text)]
    .map(g=>({text:g.segment,active:part.active})));
  const lines=[];let line=[];
  const string=items=>items.map(x=>x.text).join('');
  for(const token of tokens){
    if(token.text==='\n'){lines.push(line);line=[];continue;}
    line.push(token);
    if(line.length>1&&ctx.measureText(string(line)).width>width){
      let split=-1;for(let i=line.length-2;i>0;i--)if(/\s/u.test(line[i].text)){split=i+1;break;}
      if(split<0)split=line.length-1;
      lines.push(line.slice(0,split));line=line.slice(split);
    }
  }
  lines.push(line);return lines;
}

export function createThreeCaptions({THREE,cfg,timeline,TYPE}){
  if(!enabled(cfg)||!(timeline.captions||[]).length)return {draw(){},dispose(){}};
  const o=styleFor(cfg,TYPE),canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
  canvas.width=canvas.height=1;
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
  texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.generateMipmaps=false;
  const scene=new THREE.Scene(),camera=new THREE.OrthographicCamera(0,cfg.width,cfg.height,0,.1,10);
  const geometry=new THREE.PlaneGeometry(1,1),material=new THREE.MeshBasicMaterial({map:texture,transparent:true,depthTest:false,depthWrite:false,toneMapped:false});
  const mesh=new THREE.Mesh(geometry,material);mesh.frustumCulled=false;scene.add(mesh);mesh.visible=false;
  let previous='';
  return {draw(t,renderer){
    if(!renderer?.isWebGLRenderer)throw new Error('Three captions require create() to return context.renderer (the picture WebGLRenderer)');
    const layouts=rowsAt(timeline,cfg,t).map(row=>rowLayout(row,o,t));
    mesh.visible=layouts.length>0;
    const key=JSON.stringify(layouts);
    if(mesh.visible&&key!==previous){
      const rows=layouts.map(layout=>{
        const size=layout.fit.fontSize;ctx.font=`400 ${size}px ${o.fontFamily}`;
        const lines=wrap(layout.parts,ctx,Math.max(1,o.maxWidth-size*.8));
        const width=Math.max(...lines.map(line=>ctx.measureText(line.map(x=>x.text).join('')).width),1)+size*.8;
        return {...layout,size,lines,width,height:lines.length*size*o.lineHeight+size*.5};
      });
      canvas.width=Math.max(1,Math.ceil(Math.max(...rows.map(r=>r.width))));
      canvas.height=Math.max(1,Math.ceil(rows.reduce((h,r)=>h+r.height,0)+o.gap*(rows.length-1)));
      ctx.clearRect(0,0,canvas.width,canvas.height);let top=0;
      for(const row of rows){
        ctx.fillStyle=o.background;ctx.fillRect((canvas.width-row.width)/2,top,row.width,row.height);
        ctx.font=`400 ${row.size}px ${o.fontFamily}`;ctx.textBaseline='top';
        row.lines.forEach((line,i)=>{
          const full=line.map(x=>x.text).join(''),left=(canvas.width-ctx.measureText(full).width)/2;
          let prefix='';
          for(const token of line){ctx.fillStyle=token.active?o.activeColor:o.color;
            ctx.fillText(token.text,left+ctx.measureText(prefix).width,top+row.size*.25+i*row.size*o.lineHeight);prefix+=token.text;}
        });
        top+=row.height+o.gap;
      }
      texture.needsUpdate=true;mesh.scale.set(canvas.width,canvas.height,1);
      mesh.position.set(cfg.width/2,o.bottom+canvas.height/2,-1);
    }
    previous=key;
    if(mesh.visible){
      const autoClear=renderer.autoClear;renderer.autoClear=false;
      try{renderer.clearDepth();renderer.render(scene,camera);}finally{renderer.autoClear=autoClear;}
    }
  },dispose(){texture.dispose();material.dispose();geometry.dispose();}};
}
