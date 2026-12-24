import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import './fonts';
import raw from './generated/timeline.json';
import {customRenderers} from './generated/custom-renderers';
import {PreparedVideo, TimelineScene} from './types';
import {resolveTheme} from './theme';
import {SceneFrame} from './SceneFrame';
import {musicVolume} from './music-volume.mjs';
import {CaptionOverlay} from './CaptionOverlay';

export const prepared = raw as unknown as PreparedVideo;

function Scene({scene}: {scene: TimelineScene}) {
  const frame = useCurrentFrame();
  const {width, height} = useVideoConfig();
  return <AbsoluteFill>
    {scene.audioFile ? <Sequence from={scene.leadFrames} durationInFrames={scene.contentFrames}><Audio src={staticFile(scene.audioFile)}/></Sequence> : null}
    <SceneFrame scene={scene} frame={frame} prepared={prepared} width={width} height={height} customRenderers={customRenderers}/>
    <CaptionOverlay scene={scene} frame={frame} prepared={prepared} width={width} height={height}/>
  </AbsoluteFill>;
}

export function Video() {
  return <AbsoluteFill style={{backgroundColor: prepared.design?.direction === 'custom' ? 'transparent' : resolveTheme(prepared.design).background}}>
    {prepared.music ? <Sequence durationInFrames={prepared.music.playbackFrames} name="Music"><Audio src={staticFile(prepared.music.file)} loop={prepared.music.loop} loopVolumeCurveBehavior="extend" volume={(frame) => musicVolume(frame, prepared.music!)}/></Sequence> : null}
    {prepared.scenes.map((scene) => <Sequence key={scene.id} from={scene.startFrame} durationInFrames={scene.durationInFrames} name={scene.title}><Scene scene={scene}/></Sequence>)}
  </AbsoluteFill>;
}
