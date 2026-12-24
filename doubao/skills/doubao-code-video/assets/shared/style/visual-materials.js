// CC0-1.0 · Original reusable marks/materials extracted from code-drawn style studies.
// Canvas 2D context; logical coordinates; fixed seeds. No subject, scene, timing or motion defaults.
// trace(ctx) builds a closed object path. The caller supplies actual objects, colors and dimensions.
const random=(s=1)=>()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296};
function traceShape(ctx,trace){ctx.beginPath();trace(ctx)}
export function paperGrain(ctx,{x=0,y=0,width,height,color='#263c35',seed=7,density=.02,alpha=.12}){
 const r=random(seed);ctx.save();ctx.globalAlpha*=alpha;ctx.fillStyle=color;
 for(let i=0;i<width*height*density;i++)ctx.fillRect(x+r()*width,y+r()*height,.3+r()*1.5,.3+r()*1.2);ctx.restore();
}
export function printPlate(ctx,trace,color,{offsetX=0,offsetY=0,opacity=.85,overprint=true}={}){
 ctx.save();ctx.translate(offsetX,offsetY);ctx.globalAlpha*=opacity;if(overprint)ctx.globalCompositeOperation='multiply';traceShape(ctx,trace);ctx.fillStyle=color;ctx.fill();ctx.restore();
}
// Same pigment accumulation formula used by the original watercolor study; cache the returned canvas.
// Clip/stretch into the film's real shapes, rather than carrying over the study's example arrangement.
export function pigmentWash(makeCanvas,color,{width=660,height=320,seed=27}={}){
 const a=makeCanvas(width,height),c=a.getContext('2d'),im=c.createImageData(width,height),r=random(seed),co=[1,3,5].map(i=>parseInt(color.slice(i,i+2),16));
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const xx=x/width*660,yy=y/height*320,u=(xx-330)/285,v=(yy-160)/123,angle=Math.atan2(v,u),d=1+.047*Math.sin(angle*7+seed)+.023*Math.sin(angle*17)-Math.hypot(u,v),i=(y*width+x)*4,n=r();
  let alpha=0;if(d>-.014){const edgeInk=Math.exp(-Math.abs(d)*67)*.4,stain=.22+.12*Math.sin(xx*.033+Math.sin(yy*.019)*4)+.1*Math.sin(yy*.074+xx*.017);alpha=Math.min(.94,(stain+edgeInk+(n>.81?.21:0))*(d<0?.35:1))}
  for(let k=0;k<3;k++)im.data[i+k]=co[k]*(1-(n>.92?.22:0));im.data[i+3]=alpha*255;
 }c.putImageData(im,0,0);return a;
}
export function bristleStroke(ctx,points,{width=20,color='#26332d',seed=65,count=100,opacity=.7}={}){
 if(points.length<2)return;const r=random(seed);ctx.save();ctx.strokeStyle=color;ctx.lineCap='round';ctx.lineJoin='round';
 for(let j=0;j<count;j++){if(r()<.13)continue;const off=(count>1?j/(count-1)-.5:0)*width;ctx.beginPath();
  points.forEach(([x,y],i)=>{const a=points[Math.max(0,i-1)],b=points[Math.min(points.length-1,i+1)],dx=b[0]-a[0],dy=b[1]-a[1],n=Math.hypot(dx,dy)||1,xx=x-dy/n*off,yy=y+dx/n*off;i?ctx.lineTo(xx,yy):ctx.moveTo(xx,yy)});
  ctx.lineWidth=.2+r()*width/count*1.4;ctx.globalAlpha=opacity*(.2+r()*.7);ctx.stroke();
 }ctx.restore();
}
export function carveField(ctx,trace,{x=0,y=0,width,height,color='#f1e8cd',spacing=4,amplitude=4,seed=34}={}){
 const r=random(seed);ctx.save();traceShape(ctx,trace);ctx.clip();ctx.strokeStyle=color;
 for(let j=-2;j<height/spacing+2;j++){ctx.beginPath();for(let xx=0;xx<=width;xx+=4){const yy=y+j*spacing+Math.sin(xx*.017+j*.13)*amplitude+Math.sin(xx*.06+j)*.8;xx?ctx.lineTo(x+xx,yy):ctx.moveTo(x,yy)}ctx.lineWidth=.35+r()*.8;ctx.stroke()}ctx.restore();
}
// shade(x,y) is supplied by the actual object's lighting/shape; values in [0,1] set ink density.
export function engraveField(ctx,trace,{x=0,y=0,width,height,color='#26332d',spacing=3.5,shade=()=>.65}={}){
 ctx.save();traceShape(ctx,trace);ctx.clip();ctx.strokeStyle=color;ctx.lineWidth=.45;
 for(let layer=0;layer<3;layer++)for(let yy=-width;yy<height+width;yy+=spacing){let active=false;ctx.beginPath();
  for(let xx=0;xx<=width;xx+=2){const py=yy+xx*[.15,-.7,.8][layer],px=x+xx,qy=y+py,ink=shade(px,qy)>(layer===0?0:layer===1?.35:.68);if(ink&&active)ctx.lineTo(px,qy);else if(ink)ctx.moveTo(px,qy);active=ink}ctx.stroke();
 }ctx.restore();
}
export function tornContour(points,{seed=29,step=5,roughness=3}={}){
 const r=random(seed),out=[];points.forEach((a,i)=>{const b=points[(i+1)%points.length],dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy)||1,n=Math.max(1,Math.ceil(length/step));for(let j=0;j<n;j++){const u=j/n,k=(r()-.5)*roughness;out.push([a[0]+dx*u-dy/length*k,a[1]+dy*u+dx/length*k])}});return out;
}
// Background must be the actual layer behind the panel, at the same logical pixel dimensions.
export function frostedPanel(ctx,background,{x,y,width,height,radius=20,blur=13,tint='#ffffff22',edge='#f0f5ff88'}={}){
 ctx.save();ctx.shadowColor='#080c2855';ctx.shadowBlur=18;ctx.shadowOffsetY=10;ctx.beginPath();ctx.roundRect(x,y,width,height,radius);ctx.fillStyle=tint;ctx.fill();ctx.shadowColor='transparent';ctx.clip();ctx.filter=`blur(${blur}px)`;ctx.drawImage(background,0,0);ctx.filter='none';ctx.fillStyle=tint;ctx.fillRect(x,y,width,height);ctx.strokeStyle=edge;ctx.lineWidth=1.2;ctx.stroke();ctx.restore();
}
export function isoPrism(ctx,{origin=[0,0],x=0,y=0,z=0,width=1,depth=1,height=1,unit=36,top='#b9c8a0',left='#6a957b',right='#365e57'}={}){
 const project=(a,b,h)=>[origin[0]+(a-b)*unit,origin[1]+(a+b)*unit*.5-h*unit*.86],a=project(x,y,z+height),b=project(x+width,y,z+height),c=project(x+width,y+depth,z+height),d=project(x,y+depth,z+height),bb=project(x+width,y,z),cc=project(x+width,y+depth,z),dd=project(x,y+depth,z);
 for(const[pts,col]of[[[d,c,cc,dd],left],[[b,c,cc,bb],right],[[a,b,c,d],top]]){ctx.beginPath();pts.forEach(([xx,yy],i)=>i?ctx.lineTo(xx,yy):ctx.moveTo(xx,yy));ctx.closePath();ctx.fillStyle=col;ctx.fill()}
}

// The arbitrary-shape watercolor material used by the revised static study.
// trace(ctx) builds the film object's closed path; cache the resulting layer.
export function pigmentShape(makeCanvas,trace,{color='#3179ac',width=960,height=480,opacity=.6,seed=7}={}){
 const a=makeCanvas(width,height),c=a.getContext('2d');traceShape(c,trace);c.fillStyle=color;c.fill();
 const im=c.getImageData(0,0,width,height),src=new Uint8ClampedArray(im.data),r=random(seed),rgb=[1,3,5].map(i=>parseInt(color.slice(i,i+2),16));
 const hash=(x,y)=>{const z=Math.sin(x*127.1+y*311.7)*43758.5453;return z-Math.floor(z)};
 const noise=(x,y)=>{const xx=Math.floor(x),yy=Math.floor(y),u=x-xx,v=y-yy,s=u*u*(3-2*u),t=v*v*(3-2*v);return (hash(xx,yy)*(1-s)+hash(xx+1,yy)*s)*(1-t)+(hash(xx,yy+1)*(1-s)+hash(xx+1,yy+1)*s)*t};
 for(let y=0;y<height;y++)for(let x=0;x<width;x++){
  const i=(y*width+x)*4;if(!src[i+3])continue;
  const n=.6*noise(x*.037+seed,y*.037)+.4*noise(x*.11,y*.11+seed);
  const edge=x>2&&x<width-3&&y>2&&y<height-3?Math.min(src[i-8+3],src[i+8+3],src[i-width*8+3],src[i+width*8+3])/255:1;
  const gran=r();let alpha=(.19+n*.69+(1-edge)*.35)*opacity;if(gran>.985)alpha*=.4;
  for(let k=0;k<3;k++)im.data[i+k]=rgb[k]*(.88+gran*.14);im.data[i+3]=Math.min(255,alpha*src[i+3]);
 }c.putImageData(im,0,0);return a;
}
// Curved, tapered impasto mark used by the revised study; render at final output scale.
export function paletteKnife(ctx,{x,y,length=28,width=5,angle=0,color='#1789a1',relief=true}={}){
 ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.shadowColor=relief?'#2a183766':'#0000';ctx.shadowBlur=.6;ctx.shadowOffsetY=relief?1.3:0;
 ctx.beginPath();ctx.moveTo(-length*.5,0);ctx.bezierCurveTo(-length*.25,-width*.65,length*.17,-width*.42,length*.52,-width*.12);ctx.lineTo(length*.38,width*.36);ctx.bezierCurveTo(length*.15,width*.6,-length*.2,width*.32,-length*.5,0);ctx.fillStyle=color;ctx.fill();ctx.shadowColor='transparent';
 for(let k=0;k<3;k++){ctx.beginPath();ctx.moveTo(-length*.35,k*width*.11);ctx.bezierCurveTo(-length*.1,-width*.3+k*width*.1,length*.21,-width*.23+k*width*.11,length*.39,-width*.12+k*width*.1);ctx.strokeStyle=k?'#27305b22':'#fff4cf77';ctx.lineWidth=k?.35:.7;ctx.stroke()}ctx.restore();
}
