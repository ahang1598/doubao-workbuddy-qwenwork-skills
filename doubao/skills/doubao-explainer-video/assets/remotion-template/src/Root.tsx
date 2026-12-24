import React from 'react';
import {Composition} from 'remotion';
import {Video, prepared} from './Video';

export function Root() {
  return <Composition id="CodeVideo" component={Video} width={prepared.video.width} height={prepared.video.height} fps={prepared.video.fps} durationInFrames={prepared.durationInFrames}/>;
}
