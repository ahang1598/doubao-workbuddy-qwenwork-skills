// Empty real Three renderer; replace this draft with the film's authored scene.
export async function create({cfg,stage,THREE}){
  const renderer=new THREE.WebGLRenderer({canvas:stage,alpha:!!cfg.transparent,antialias:true,preserveDrawingBuffer:true});
  renderer.setSize(cfg.width,cfg.height,false);
  const scene=new THREE.Scene();
  if(!cfg.transparent)scene.background=new THREE.Color(cfg.theme?.bg||'#fff');
  const camera=new THREE.PerspectiveCamera(45,cfg.width/cfg.height,.1,100);camera.position.z=5;
  // The starter's subtitle wrapper reuses this renderer and draws after picture.
  return {context:{renderer},registry:{main:Object.assign(()=>renderer.render(scene,camera),{draft:true})}};
}
