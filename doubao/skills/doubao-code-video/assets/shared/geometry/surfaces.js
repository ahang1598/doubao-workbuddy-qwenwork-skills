// Shared implementations; each region preserves its original lexical scope.


// region bound-page
const part_0 = (() => {

// Arc-length-preserving cross sections for a bound sheet. Absolute progress, no simulation.
function boundPageSections(progress,{width=4.2,depth=5.8,segments=80,bend=.8}={}){
 if(!Number.isFinite(progress)||progress<0||progress>1)throw new RangeError('progress must be in [0,1]');
 if(!(Number.isFinite(width)&&Number.isFinite(depth)&&width>0&&depth>0&&Number.isInteger(segments)&&segments>=4&&bend>=0&&bend<=1))throw new RangeError('invalid sheet dimensions or bend');
 const p=progress,angle=u=>Math.PI*p-bend*Math.sin(Math.PI*p)*Math.sin(Math.PI*u);
 const sections=[];let x=0,y=0;
 for(let i=0;i<=segments;i++){
  if(i){const t=angle((i-.5)/segments);x+=width/segments*Math.cos(t);y+=width/segments*Math.sin(t);}
  const a=angle(i/segments);sections.push({x,y,nx:-Math.sin(a),ny:Math.cos(a),u:i/segments});
 }
 return sections;
}
function createBoundPage(THREE,{width=4.2,depth=5.8,segments=80,thickness=.018,bend=.8,front,back,edge}={}){
 if(!(Number.isFinite(thickness)&&thickness>0))throw new RangeError('positive paper thickness required');
 const geometry=new THREE.BufferGeometry(),verts=[],uv=[],indices=[],groups=[];
 const put=(x,y,z,u,v)=>{verts.push(x,y,z);uv.push(u,v);return verts.length/3-1;};
 const top=[],bottom=[];
 for(const face of [top,bottom])for(let i=0;i<=segments;i++){
  const u=i/segments;face.push([put(0,0,-depth/2,face===top?u:1-u,1),put(0,0,depth/2,face===top?u:1-u,0)]);
 }
 const add=(a,b,c,d,flip=false)=>{if(flip)indices.push(a,c,b,a,d,c);else indices.push(a,b,c,a,c,d);};
 for(const [face,mat,flip] of [[top,0,true],[bottom,1,false]]){
  const start=indices.length;
  for(let i=0;i<segments;i++)add(face[i][0],face[i+1][0],face[i+1][1],face[i][1],flip);
  groups.push([start,indices.length-start,mat]);
 }
 // Separate side vertices retain hard paper edges, not smoothed front/back normals.
 const edgeStart=verts.length/3,edgeSources=[];
 for(let i=0;i<=segments;i++)for(const z of [-depth/2,depth/2])for(const sign of [1,-1]){put(0,0,z,0,0);edgeSources.push({i,z,sign});}
 const start=indices.length;
 for(let i=0;i<segments;i++)for(let side=0;side<2;side++){
  const a=edgeStart+i*4+side*2,b=a+4;add(a,b,b+1,a+1,side===1);
 }
 for(const i of [0,segments]){const a=edgeStart+i*4;add(a,a+1,a+3,a+2,i===0);}
 groups.push([start,indices.length-start,2]);
 geometry.setAttribute('position',new THREE.Float32BufferAttribute(verts,3));geometry.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));geometry.setIndex(indices);
 for(const g of groups)geometry.addGroup(...g);
 const mesh=new THREE.Mesh(geometry,[front,back,edge]);mesh.castShadow=true;mesh.receiveShadow=true;mesh.frustumCulled=false;
 function update(progress){
  const s=boundPageSections(progress,{width,depth,segments,bend}),pos=geometry.attributes.position;
  for(const [face,sign] of [[top,1],[bottom,-1]])for(let i=0;i<=segments;i++)for(let j=0;j<2;j++){
   const a=s[i];pos.setXYZ(face[i][j],a.x+a.nx*thickness*.5*sign,a.y+a.ny*thickness*.5*sign,(j-.5)*depth);
  }
  edgeSources.forEach(({i,z,sign},j)=>{const a=s[i];pos.setXYZ(edgeStart+j,a.x+a.nx*thickness*.5*sign,a.y+a.ny*thickness*.5*sign,z);});
  pos.needsUpdate=true;geometry.computeVertexNormals();geometry.computeBoundingSphere();return s;
 }
 update(0);return {mesh,update,dispose(){geometry.dispose();}};
}
return {boundPageSections,createBoundPage};
})();
// endregion

// region ribbon-field
const part_1 = (() => {

// One printed plane becomes separate strips around a knot, then returns to the same UVs.
function createRibbonField(THREE,{count=12,segments=192,width=9.4,height=4.7}={}){
 if(!Number.isInteger(count)||count<1||!Number.isInteger(segments)||segments<4||!(Number.isFinite(width)&&Number.isFinite(height)&&width>0&&height>0))throw new RangeError('invalid ribbon dimensions');
 const v0=new THREE.Vector3(),v1=new THREE.Vector3(),tangent=new THREE.Vector3(),normal=new THREE.Vector3(),binormal=new THREE.Vector3();
 const smooth=(a,b,x)=>{const p=Math.max(0,Math.min(1,(x-a)/(b-a)));return p*p*(3-2*p);};
 const mix=(a,b,p)=>a+(b-a)*p;
 function center(u,time,out){const a=(u*.96+.02)*Math.PI*2;out.set(.95*(2+Math.cos(3*a))*Math.cos(2*a),.95*(2+Math.cos(3*a))*Math.sin(2*a),.95*Math.sin(3*a));out.x+=.07*Math.sin(time*.6)*Math.sin(Math.PI*u);return out;}
 function update(geometries,frame,fps=30){
  if(geometries.length!==count||!Number.isFinite(frame)||!(Number.isFinite(fps)&&fps>0))throw new RangeError('wrong geometry count or time');
  const open=smooth(17,93,frame),close=smooth(222,309,frame),amount=open*(1-close),time=frame/fps;
  for(let i=0;i<count;i++){
   const geo=geometries[i],pos=geo.attributes.position,delay=i*1.3;
   if(pos.count!==(segments+1)*3)throw new RangeError('expected PlaneGeometry with two cross rows');
   const local=smooth(17+delay,93+delay,frame)*(1-smooth(222+delay*.35,309,frame));
   for(let j=0;j<pos.count;j++){
    const col=j%(segments+1),row=Math.floor(j/(segments+1)),u=col/segments,cross=(.5-(i+row/2)/count)*height;
    center(u,time,v0);center(Math.min(1,u+.0001),time,v1);
    if(u===1){center(u-.0001,time,v1);tangent.subVectors(v0,v1);}else tangent.subVectors(v1,v0);
    tangent.normalize();normal.set(-tangent.y,tangent.x,0).normalize();binormal.crossVectors(tangent,normal).normalize();
    const twist=.55*Math.sin(u*Math.PI*2+time*.33)*amount,spread=cross*.27+.13*Math.sin(i*.8+time*.5)*Math.sin(Math.PI*local);
    const nx=normal.x*Math.cos(twist)+binormal.x*Math.sin(twist),ny=normal.y*Math.cos(twist)+binormal.y*Math.sin(twist),nz=normal.z*Math.cos(twist)+binormal.z*Math.sin(twist);
    pos.setXYZ(j,mix((u-.5)*width,v0.x+nx*spread,local),mix(cross,v0.y+ny*spread,local),mix(0,v0.z+nz*spread,local)+.05*Math.sin(u*11+i*.5+time)*Math.sin(Math.PI*local));
   }
   pos.needsUpdate=true;geo.computeVertexNormals();
  }
  return {amount,open,close,time};
 }
 return {update};
}
return {createRibbonField};
})();
// endregion

export const boundPageSections = part_0.boundPageSections;
export const createBoundPage = part_0.createBoundPage;
export const createRibbonField = part_1.createRibbonField;
