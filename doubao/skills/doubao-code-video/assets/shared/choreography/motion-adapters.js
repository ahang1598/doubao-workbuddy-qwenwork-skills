// Parameterized project adaptations. Original motion demo files remain untouched.
// Render the returned geometry with the project's real objects, palette and text.
const clamp=x=>Math.max(0,Math.min(1,x)),mix=(a,b,t)=>a+(b-a)*t;
function bezier(x1,y1,x2,y2){
  const at=(u,a,b)=>3*(1-u)**2*u*a+3*(1-u)*u*u*b+u**3;
  return x=>{if(x<=0)return 0;if(x>=1)return 1;let lo=0,hi=1;for(let i=0;i<30;i++){const u=(lo+hi)/2;if(at(u,x1,x2)<x)lo=u;else hi=u;}return at((lo+hi)/2,y1,y2);};
}
const smooth=bezier(.65,0,.35,1),out=bezier(.22,1,.36,1),snappy=bezier(.16,1,.3,1),irisEase=bezier(.62,0,.32,1);
const ramp=(f,s,d,e=smooth)=>e(clamp((f-s)/d));
const point=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite);
function interval(startFrame,durationFrames){if(!Number.isFinite(startFrame)||!Number.isFinite(durationFrames)||durationFrames<=0)throw Error('Need finite startFrame and positive durationFrames');}

/** radial-wave distance stagger + two-stage pulse; arbitrary object identities. */
export function compileRadialWave({points,origin,startFrame=0,durationFrames=81}={}){
  interval(startFrame,durationFrames);
  if(!point(origin)||!Array.isArray(points)||!points.length||points.some(p=>!point([p.x,p.y]))||new Set(points.map(p=>p.id)).size!==points.length)throw Error('Need unique points and finite origin');
  const distances=points.map(p=>Math.hypot(p.x-origin[0],p.y-origin[1])),max=Math.max(...distances,1);
  return frame=>points.map((p,i)=>{
    const t=clamp((frame-startFrame)/durationFrames),dist=distances[i]/max;
    const w1=ramp(t,dist*.35,.18,x=>1-(1-x)**3),w2=ramp(t,.62+(1-dist)*.25,.15,x=>x),pulse=Math.sin(w2*Math.PI);
    return {...p,scale:w1*(1+.5*Math.sin(w1*Math.PI))+pulse*.8,opacity:.25+w1*.5+pulse*.25};
  });
}

/** before-after-slider-scrub: anticipation / fling / settle / hold / return. */
export function compileComparisonSweep({startFrame=0,durationFrames=123,from=.08,anticipation=.065,overshoot=.76,hold=.70,to=.40,rect}={}){
  interval(startFrame,durationFrames);
  if(!rect||![rect.x,rect.y,rect.width,rect.height].every(Number.isFinite)||rect.width<=0||rect.height<=0||![from,anticipation,overshoot,hold,to].every(v=>v>=0&&v<=1))throw Error('Need a positive comparison rect and normalized positions');
  return frame=>{
    const f=(frame-startFrame)/durationFrames*123;
    const value=f<14?mix(from,anticipation,ramp(f,10,4)):f<26?mix(anticipation,overshoot,ramp(f,14,12,out)):f<38?mix(overshoot,hold,ramp(f,26,12)):f<56?hold:mix(hold,to,ramp(f,56,48));
    const x=rect.x+rect.width*value;
    return {value,x,rect,first:{x:rect.x,y:rect.y,width:x-rect.x,height:rect.height},second:{x,y:rect.y,width:rect.x+rect.width-x,height:rect.height}};
  };
}

/** circle-match-iris: the outgoing ring and incoming reveal share one anchor. */
export function compileMatchIris({anchor,viewport,startFrame=0,durationFrames=84,discRadius=36,ringRadius=300,ringWidth=44}={}){
  interval(startFrame,durationFrames);
  if(!point(anchor)||!viewport||![viewport.width,viewport.height,discRadius,ringRadius,ringWidth].every(v=>Number.isFinite(v)&&v>0))throw Error('Need a finite anchor, viewport and positive radii');
  const cover=Math.max(...[[0,0],[viewport.width,0],[0,viewport.height],[viewport.width,viewport.height]].map(p=>Math.hypot(p[0]-anchor[0],p[1]-anchor[1])))+2;
  return frame=>{
    const f=(frame-startFrame)/durationFrames*84;
    const radius=mix(discRadius*.9,ringRadius,ramp(f,47,28,snappy));
    const width=mix(discRadius*1.8,ringWidth,ramp(f,47,22,snappy));
    return {anchor,radius,width,clipRadius:Math.max(0,radius+width/2+10+cover*ramp(f,54,30,irisEase)),complete:f>=84};
  };
}

/** diagram-cascade: rounded orthogonal edge + a head moving by true path length. */
export function roundedCascadeEdge(from,to,{radius=22}={}){
  if(!point(from)||!point(to)||to[1]<from[1]||!Number.isFinite(radius)||radius<0)throw Error('Use finite downward endpoints and a nonnegative radius');
  const [x1,y1]=from,[x2,y2]=to,dy=y2-y1,dx=x2-x1;
  if(Math.abs(dx)<1e-8||dy<1e-8||radius===0){
    const mid=(y1+y2)/2,points=[[x1,y1],[x1,mid],[x2,mid],[x2,y2]],length=dy+Math.abs(dx);
    return {d:`M${x1} ${y1} L${x1} ${mid} L${x2} ${mid} L${x2} ${y2}`,length,at:u=>{let distance=clamp(u)*length;for(let i=1;i<points.length;i++){const a=points[i-1],b=points[i],n=Math.hypot(b[0]-a[0],b[1]-a[1]);if(n>0&&distance<=n)return {x:mix(a[0],b[0],distance/n),y:mix(a[1],b[1],distance/n)};distance-=n;}return {x:x2,y:y2};}};
  }
  const mid=(y1+y2)/2,dir=Math.sign(dx),r=Math.min(radius,Math.abs(dx)/2,dy/2),a=Math.PI*r/2,s1=mid-r-y1,h=Math.abs(dx)-2*r,s3=y2-mid-r,length=s1+a+h+a+s3;
  const d=`M${x1} ${y1} L${x1} ${mid-r} A${r} ${r} 0 0 ${dir>0?0:1} ${x1+dir*r} ${mid} L${x2-dir*r} ${mid} A${r} ${r} 0 0 ${dir>0?1:0} ${x2} ${mid+r} L${x2} ${y2}`;
  const at=u=>{let v=clamp(u)*length;if(v<=s1)return{x:x1,y:y1+v};v-=s1;if(v<=a){const t=v/r;return{x:x1+dir*r*(1-Math.cos(t)),y:mid-r+r*Math.sin(t)}}v-=a;if(v<=h)return{x:x1+dir*(r+v),y:mid};v-=h;if(v<=a){const t=v/r;return{x:x2-dir*r+dir*r*Math.sin(t),y:mid+r-r*Math.cos(t)}}v-=a;return{x:x2,y:mid+r+Math.min(v,s3)};};
  return {d,length,at};
}

export function compileDiagramCascade({nodes,startFrame=0,nodeFrames=12,edgeFrames=20,gap=8,radius=22}={}){
  interval(startFrame,nodeFrames);interval(startFrame,edgeFrames);
  if(!Number.isFinite(gap)||gap<0||!Array.isArray(nodes)||!nodes.length||new Set(nodes.map(n=>n.id)).size!==nodes.length)throw Error('Need unique nodes and a nonnegative gap');
  const all=new Map(nodes.map(n=>[n.id,n])),compiled=new Map();
  const build=(id,stack=new Set())=>{
    if(stack.has(id))throw Error('Cyclic diagram');if(compiled.has(id))return compiled.get(id);
    const n=all.get(id);if(!n||![n.x,n.y,n.width,n.height].every(Number.isFinite)||n.width<=0||n.height<=0)throw Error('Need existing nodes and positive geometry');
    let nodeStart=startFrame,edge=null,edgeStart=null;
    if(n.parent!==undefined&&n.parent!==null){const p=build(n.parent,new Set([...stack,id]));edgeStart=p.nodeStart+nodeFrames;edge=roundedCascadeEdge([p.node.x,p.node.y+p.node.height/2+gap],[n.x,n.y-n.height/2-gap],{radius});nodeStart=edgeStart+edgeFrames;}
    const value={node:n,nodeStart,edge,edgeStart};compiled.set(id,value);return value;
  };
  nodes.forEach(n=>build(n.id));
  return frame=>nodes.map(n=>{
    const c=compiled.get(n.id),progress=out(clamp((frame-c.nodeStart)/nodeFrames));
    const ep=c.edge?out(clamp((frame-c.edgeStart)/edgeFrames)):0;
    return {...n,progress,startFrame:c.nodeStart,edge:c.edge?{d:c.edge.d,length:c.edge.length,progress:ep,head:c.edge.at(ep)}:null};
  });
}
