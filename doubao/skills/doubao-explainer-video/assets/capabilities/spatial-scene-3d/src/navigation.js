/** Floor-plane navigation, independent of DOM, renderer, and scene theme.
 * World units are metres; yaw 0 faces -Z, positive yaw turns toward +X.
 */
export const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
export const angleDelta=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a));
const finite=(v,label)=>{if(typeof v!=='number'||!Number.isFinite(v))throw new Error(`INVALID_NAVIGATION: ${label} must be finite`);};
export function validateBounds(bounds){
  if(!bounds||typeof bounds!=='object')throw new Error('INVALID_NAVIGATION: bounds are required');
  for(const key of ['minX','maxX','minZ','maxZ'])finite(bounds[key],`bounds.${key}`);
  if(bounds.maxX<=bounds.minX||bounds.maxZ<=bounds.minZ)throw new Error('INVALID_NAVIGATION: bounds must enclose a nonempty rectangle');
  return {...bounds};
}
export function createNavigator({bounds,colliders=[],points=[],spawn,radius=.25,gridStep=.35,speed=1.02,dwellSec=3.3}={}){
  bounds=validateBounds(bounds);finite(radius,'radius');finite(gridStep,'gridStep');finite(speed,'speed');finite(dwellSec,'dwellSec');
  if(radius<=0||gridStep<=0||speed<=0||dwellSec<0||radius*2>=Math.min(bounds.maxX-bounds.minX,bounds.maxZ-bounds.minZ))throw new Error('INVALID_NAVIGATION: invalid radius, step, speed or dwell');
  if(!Array.isArray(colliders)||!Array.isArray(points))throw new Error('INVALID_NAVIGATION: colliders and points must be arrays');
  colliders=colliders.map((b,i)=>{validateBounds(b);return {...b};});
  const canStand=(x,z)=>{
    if(!Number.isFinite(x)||!Number.isFinite(z)||x<bounds.minX+radius||x>bounds.maxX-radius||z<bounds.minZ+radius||z>bounds.maxZ-radius)return false;
    return !colliders.some(b=>(x-clamp(x,b.minX,b.maxX))**2+(z-clamp(z,b.minZ,b.maxZ))**2<radius*radius-1e-8);
  };
  const segmentFree=(a,b)=>{const n=Math.max(1,Math.ceil(Math.hypot(b.x-a.x,b.z-a.z)/Math.min(.075,radius*.4)));for(let i=0;i<=n;i++)if(!canStand(a.x+(b.x-a.x)*i/n,a.z+(b.z-a.z)*i/n))return false;return true;};
  const ids=new Set();
  points=points.map((p,i)=>{
    if(!p||typeof p.id!=='string'||!p.id||ids.has(p.id))throw new Error('INVALID_NAVIGATION: viewpoints need unique IDs');
    ids.add(p.id);finite(p.x,'point.x');finite(p.z,'point.z');if(p.yaw!==undefined)finite(p.yaw,'point.yaw');
    if(!canStand(p.x,p.z))throw new Error(`INVALID_NAVIGATION: viewpoint ${p.id} intersects a collider or boundary`);
    return {...p,label:p.label||p.id};
  });
  spawn={...(spawn||points[0])};finite(spawn.x,'spawn.x');finite(spawn.z,'spawn.z');
  if(!canStand(spawn.x,spawn.z))throw new Error('INVALID_NAVIGATION: spawn intersects a collider or boundary');
  if(spawn.yaw!==undefined)finite(spawn.yaw,'spawn.yaw');
  if(spawn.pitch!==undefined)finite(spawn.pitch,'spawn.pitch');
  const state={x:spawn.x,z:spawn.z,yaw:spawn.yaw??0,pitch:spawn.pitch??-.055,velocityX:0,velocityZ:0,tour:false,tourIndex:0,path:[],pathIndex:0,dwell:0,collisionCount:0,movedDistance:0,currentPoint:spawn.id??points[0]?.id??null,routeFailures:0,lastError:null,completedStops:0};
  function nearestFree(point){if(canStand(point.x,point.z))return {...point};for(let d=.1;d<3;d+=.1)for(let i=0;i<32;i++){const a=i*Math.PI/16,p={x:point.x+Math.cos(a)*d,z:point.z+Math.sin(a)*d};if(canStand(p.x,p.z))return {...point,...p};}return null;}
  function move(dx,dz){
    finite(dx,'move.dx');finite(dz,'move.dz');const n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/Math.min(.075,radius*.4))),start={x:state.x,z:state.z};
    for(let i=0;i<n;i++){const x=state.x+dx/n,z=state.z+dz/n;if(canStand(x,z)){state.x=x;state.z=z;continue;}if(canStand(x,state.z))state.x=x;else if(Math.abs(dx)>1e-5)state.collisionCount++;if(canStand(state.x,z))state.z=z;else if(Math.abs(dz)>1e-5)state.collisionCount++;}
    const d=Math.hypot(state.x-start.x,state.z-start.z);state.movedDistance+=d;return d;
  }
  function route(start,goal){
    if(!canStand(start.x,start.z)||!canStand(goal.x,goal.z))return null;
    if(segmentFree(start,goal))return [{x:goal.x,z:goal.z}];
    const nx=Math.ceil((bounds.maxX-bounds.minX)/gridStep)+1,nz=Math.ceil((bounds.maxZ-bounds.minZ)/gridStep)+1;
    if(nx*nz>200000)throw new Error('NAVIGATION_GRID_TOO_LARGE: increase gridStep for this world');
    const pos=k=>({x:bounds.minX+k%nx*gridStep,z:bounds.minZ+Math.floor(k/nx)*gridStep});
    const free=new Set();for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){const k=j*nx+i,p=pos(k);if(canStand(p.x,p.z))free.add(k);}
    const nearest=p=>{let best=-1,distance=Infinity;for(const k of free){const q=pos(k),d=Math.hypot(q.x-p.x,q.z-p.z);if(d<distance&&segmentFree(p,q)){best=k;distance=d;}}return best;};
    const first=nearest(start),last=nearest(goal);if(first<0||last<0)return null;
    const costs=new Map([[first,0]]),from=new Map(),closed=new Set(),open=[first];
    const h=k=>{const p=pos(k),q=pos(last);return Math.hypot(p.x-q.x,p.z-q.z);};let found=false;
    while(open.length){open.sort((a,b)=>costs.get(a)+h(a)-costs.get(b)-h(b));const current=open.shift();if(current===last){found=true;break;}if(closed.has(current))continue;closed.add(current);const ix=current%nx,iz=Math.floor(current/nx),p=pos(current);
      for(let dz=-1;dz<=1;dz++)for(let dx=-1;dx<=1;dx++){if((!dx&&!dz)||ix+dx<0||ix+dx>=nx||iz+dz<0||iz+dz>=nz)continue;const next=(iz+dz)*nx+ix+dx;if(!free.has(next)||closed.has(next)||!segmentFree(p,pos(next)))continue;const cost=costs.get(current)+gridStep*Math.hypot(dx,dz);if(cost<(costs.get(next)??Infinity)){costs.set(next,cost);from.set(next,current);open.push(next);}}
    }
    if(!found)return null;const nodes=[];let k=last;while(k!==first){nodes.unshift(pos(k));k=from.get(k);}nodes.unshift(pos(first));nodes.push({x:goal.x,z:goal.z});
    const result=[];let anchor={...start},index=0;while(index<nodes.length){let farthest=index;for(let i=index+1;i<nodes.length;i++){if(!segmentFree(anchor,nodes[i]))break;farthest=i;}result.push(nodes[farthest]);anchor=nodes[farthest];index=farthest+1;}return result;
  }
  function setTour(enabled){state.tour=Boolean(enabled&&points.length);state.velocityX=state.velocityZ=0;state.path=[];state.pathIndex=0;state.dwell=0;state.lastError=null;if(state.tour){let n=0;for(let i=1;i<points.length;i++)if(Math.hypot(points[i].x-state.x,points[i].z-state.z)<Math.hypot(points[n].x-state.x,points[n].z-state.z))n=i;state.tourIndex=(n+1)%points.length;}return state.tour;}
  function failRoute(){state.routeFailures++;setTour(false);state.lastError='NAVIGATION_ROUTE_UNREACHABLE';}
  function tickTour(dt){
    finite(dt,'dt');if(dt<0||dt>.25)throw new Error('INVALID_NAVIGATION: step dt must be between 0 and .25 seconds');if(!state.tour)return;
    if(state.dwell>0){state.dwell-=dt;const p=points[(state.tourIndex-1+points.length)%points.length];state.yaw+=angleDelta(state.yaw,p.yaw??state.yaw)*Math.min(1,dt*1.7);state.pitch+=(-.055-state.pitch)*Math.min(1,dt*2);return;}
    if(!state.path.length){const target=points[state.tourIndex];state.path=route(state,target)||[];state.pathIndex=0;state.tourIndex=(state.tourIndex+1)%points.length;if(!state.path.length){failRoute();return;}}
    const p=state.path[state.pathIndex],dx=p.x-state.x,dz=p.z-state.z,d=Math.hypot(dx,dz);
    if(d<.065){if(canStand(p.x,p.z)&&segmentFree(state,p)){state.x=p.x;state.z=p.z;state.movedDistance+=d;}else{const r=route(state,state.path.at(-1));if(!r){failRoute();return;}state.path=r;state.pathIndex=0;return;}state.pathIndex++;if(state.pathIndex>=state.path.length){state.path=[];state.dwell=dwellSec;state.currentPoint=points[(state.tourIndex-1+points.length)%points.length].id;state.completedStops++;}return;}
    state.yaw+=angleDelta(state.yaw,Math.atan2(dx,-dz))*Math.min(1,dt*2.1);state.pitch+=(-.045-state.pitch)*Math.min(1,dt*2);const travel=Math.min(d,dt*speed);move(dx/d*travel,dz/d*travel);
  }
  function teleport(point){if(!canStand(point.x,point.z))throw new Error('INVALID_NAVIGATION: destination is blocked');setTour(false);Object.assign(state,{x:point.x,z:point.z,yaw:point.yaw??state.yaw,pitch:point.pitch??-.055,currentPoint:point.id??null});}
  function routeChecks(){return points.map((p,i)=>{const q=points[(i+1)%points.length],r=route(p,q);let a=p;const clear=!!r&&r.every(b=>{const ok=segmentFree(a,b);a=b;return ok;});return {from:p.id,to:q.id,reachable:!!r,segmentsVerified:clear,nodes:r?.length??0};});}
  return {state,bounds,colliders,points,spawn,canStand,segmentFree,nearestFree,move,route,setTour,tickTour,teleport,routeChecks};
}
