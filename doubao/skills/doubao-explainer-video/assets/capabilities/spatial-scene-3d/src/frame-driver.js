/** The renderer consumes an absolute frame; it never advances by wall time. */
export function createFrameDriver({fps,frames,sampler,world,camera,render}){
  if(!Number.isFinite(fps)||fps<=0||!Number.isSafeInteger(frames)||frames<1)throw new Error('INVALID_VIDEO_TIMELINE');
  let lastFrame=null,lastPose=null;
  function renderFrame(frame){
    if(!Number.isSafeInteger(frame)||frame<0||frame>=frames)throw new Error(`INVALID_FRAME: expected 0..${frames-1}`);
    const timeSec=frame/fps,pose=sampler.sample(timeSec);
    world.update?.(timeSec);
    camera.position.set(...pose.position);camera.up.set(...pose.up);camera.fov=pose.fov;camera.lookAt(...pose.lookAt);camera.updateProjectionMatrix();camera.updateMatrixWorld();
    render(timeSec,frame);lastFrame=frame;lastPose=pose;
    return pose;
  }
  return {renderFrame,diagnostics:()=>({frame:lastFrame,timeSec:lastFrame===null?null:lastFrame/fps,camera:lastPose?structuredClone(lastPose):null,frameAccess:'random',simulation:sampler.diagnostics()})};
}
