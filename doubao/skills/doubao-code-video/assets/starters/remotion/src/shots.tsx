import React from 'react';
import {ease} from '../shared/time/timing.js';
import {AbsoluteFill} from 'remotion';
import {CanvasShot, type CanvasMount} from './shots/CanvasShot';
// Components receive cfg/production/shot/events/frame from the existing Film.
// Consume planned objects, design and shot.staging; reuse event tracks, no browser create.
export const registry:Record<string,React.FC<any>>={main:Object.assign(({cfg,localFrame,shot}:any)=>
  <AbsoluteFill style={{background:cfg.theme?.bg||'#fff',color:cfg.theme?.ink||'#111',transform:`translateY(${ease(localFrame/(shot.endFrame-shot.startFrame))*cfg.height*.03}px)`,alignItems:'center',justifyContent:'center',fontSize:48}}>DRAFT — implement the shot event</AbsoluteFill>,{draft:true})};

// Runnable bridge example; opt in with shot.renderer="canvasExample".
// This mechanism demo remains a draft and does not supply a film's design.
const mountCanvasExample: CanvasMount = (canvas) => {
  const ctx = canvas.getContext('2d');
  if (!ctx) throw new Error('Canvas 2D is unavailable');
  return {
    renderAt: ({frame, fps, width, height}) => {
      ctx.clearRect(0, 0, width, height);
      ctx.fillStyle = '#f4f1e9';
      ctx.fillRect(0, 0, width, height);
      const phase = (frame / fps) * Math.PI * 2 / 3;
      ctx.fillStyle = '#243c40';
      ctx.beginPath();
      ctx.arc(width * (.5 + .25 * Math.sin(phase)), height * .5, height * .08, 0, Math.PI * 2);
      ctx.fill();
    },
    dispose: () => ctx.clearRect(0, 0, canvas.width, canvas.height),
  };
};
registry.canvasExample = Object.assign(({localFrame}: any) =>
  <CanvasShot mount={mountCanvasExample} frame={localFrame} />, {draft: true});
