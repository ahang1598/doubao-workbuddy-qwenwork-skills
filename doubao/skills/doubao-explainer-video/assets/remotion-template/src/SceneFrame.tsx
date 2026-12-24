import React from 'react';
import type {Composition, PreparedVideo, TimelineScene} from './types';
import type {CustomRendererMap} from './custom-types';
import {resolveTheme, ResolvedTheme} from './theme';
import {SvgText} from './SvgText';
import {Bounds, Visual} from './Visual';
import {sceneOpacity} from './frame-state.mjs';

export type SceneFrameProps = {scene: TimelineScene; frame: number; prepared: PreparedVideo; width?: number; height?: number; customRenderers?: CustomRendererMap};

export function defaultComposition(scene: TimelineScene): Composition {
  if (scene.visual.kind === 'custom') throw new Error('[CUSTOM_LAYOUT_OWNED_BY_RENDERER] A custom frame does not use a preset composition.');
  if (scene.visual.kind === 'text') return 'poster';
  if (scene.visual.kind === 'diagram') return 'center';
  if (scene.visual.kind === 'curve') return 'split';
  return 'stack';
}

function Background({theme: t, background, id}: {theme: ResolvedTheme; background: 'solid' | 'paper' | 'grid' | 'shapes'; id: string}) {
  return <g>
    <rect width={1920} height={1080} fill={t.background}/>
    {background === 'paper' ? <g>
      <path d="M0 25 H1920 M0 1055 H1920" stroke={t.line} strokeWidth={1}/>
      <path d="M1860 0 V1080" stroke={t.line} strokeWidth={1} opacity={0.4}/>
      <rect x={1510} y={0} width={245} height={1080} fill={t.accentAlt} opacity={0.08}/>
      <path d="M1720 0 L1920 190 V0Z" fill={t.surface} opacity={0.75}/>
    </g> : null}
    {background === 'grid' ? <g>
      <defs><pattern id={`${id}-grid`} width={40} height={40} patternUnits="userSpaceOnUse"><path d="M40 0H0V40" fill="none" stroke={t.line} strokeWidth={0.8}/></pattern><pattern id={`${id}-grid-major`} width={200} height={200} patternUnits="userSpaceOnUse"><path d="M200 0H0V200" fill="none" stroke={t.line} strokeWidth={1.8}/></pattern></defs>
      <rect width={1920} height={1080} fill={`url(#${id}-grid)`} opacity={0.46}/><rect width={1920} height={1080} fill={`url(#${id}-grid-major)`} opacity={0.48}/>
      {[[44, 44], [1876, 44], [44, 1036], [1876, 1036]].map(([x, y], i) => <path key={i} d={`M${x - 12} ${y}H${x + 12} M${x} ${y - 12}V${y + 12}`} stroke={t.accent} opacity={0.55} fill="none"/>)}
    </g> : null}
    {background === 'shapes' ? <g>
      <path d="M-60 210 C150 55 342 78 346 234 C350 390 92 405 -60 317Z" fill={t.accentAlt} opacity={0.6}/>
      <circle cx={1865} cy={981} r={228} fill={t.accent} opacity={0.13}/>
      <path d="M1510 -40 L1740 -20 L1650 155 Z" fill={t.accentAlt} opacity={0.56}/>
      <path d="M56 934 l24 -35 26 35 26 -35 26 35" stroke={t.accent} strokeWidth={6} fill="none"/>
      <g transform="translate(1834 400) rotate(18)"><path d="M-35 0H35 M0 -35V35" stroke={t.ink} strokeWidth={9}/></g>
    </g> : null}
  </g>;
}

const backgroundByDirection = {editorial: 'paper', blueprint: 'grid', cutout: 'shapes', minimal: 'solid'} as const;

// This is the actual video frame renderer. The browser-free preview imports the
// same component; it does not maintain a second approximate design mockup.
export function SceneFrame({scene, frame, prepared, width = prepared.video.width, height = prepared.video.height, customRenderers}: SceneFrameProps) {
  const visual = scene.visual;
  if (visual.kind === 'custom') {
    const Renderer = customRenderers && Object.prototype.hasOwnProperty.call(customRenderers, visual.renderer) ? customRenderers[visual.renderer] : undefined;
    if (!Renderer) {
      throw new Error(`[UNREGISTERED_CUSTOM_RENDERER] Scene ${scene.id} requires renderer ${JSON.stringify(visual.renderer)}. Register and generate this component before rendering; there is no preset fallback.`);
    }
    // No SVG container, theme, title, footer, opacity or transform is imposed.
    // SVG renderers remain usable in browser-free previews; HTML renderers need
    // a compatible HTML preview/runtime and are never replaced with a preset.
    return <Renderer scene={scene} frame={frame} prepared={prepared} width={width} height={height} data={visual.props}/>;
  }
  const design = prepared.design;
  if (design?.direction === 'custom') {
    throw new Error(`[CUSTOM_DESIGN_REQUIRES_CUSTOM_RENDERER] Scene ${scene.id} uses ${visual.kind} in a custom design. Supply its task-owned renderer instead of a preset visual.`);
  }
  const theme = resolveTheme(design);
  const composition = scene.composition ?? defaultComposition(scene);
  const serial = String(scene.index + 1).padStart(2, '0');
  const page = `${serial} / ${String(scene.totalScenes).padStart(2, '0')}`;
  const id = `scene-${scene.index}`;
  let visualBounds: Bounds;
  let titleBounds: Bounds;
  let titleSize: number;
  let titleAlign: 'start' | 'middle' = 'start';
  if (composition === 'split') {
    titleBounds = {x: 115, y: 256, width: 545, height: 490};
    titleSize = 80;
    visualBounds = {x: 790, y: 178, width: 1000, height: 680};
  } else if (composition === 'poster') {
    titleBounds = {x: 215, y: 134, width: 1490, height: 118};
    titleSize = 52;
    titleAlign = 'middle';
    visualBounds = {x: 225, y: 291, width: 1470, height: 620};
  } else if (composition === 'center') {
    titleBounds = {x: 240, y: 116, width: 1440, height: 142};
    titleSize = 61;
    titleAlign = 'middle';
    visualBounds = {x: 160, y: 305, width: 1600, height: 585};
  } else {
    titleBounds = {x: 122, y: 102, width: 1510, height: 170};
    titleSize = 69;
    visualBounds = {x: 125, y: 322, width: 1670, height: 600};
  }
  const eyebrowX = composition === 'split' ? 117 : 124;
  return <svg xmlns="http://www.w3.org/2000/svg" width={width} height={height} viewBox="0 0 1920 1080" preserveAspectRatio="xMidYMid meet" style={{display: 'block', background: theme.background, fontFamily: prepared.font.family, fontWeight: 400}} role="img" aria-label={scene.title} data-direction={theme.direction} data-composition={composition} data-motion={scene.motion ?? 'build'}>
    <Background theme={theme} background={design?.background ?? backgroundByDirection[theme.direction]} id={id}/>
    <g opacity={sceneOpacity(frame, scene)}>
      {composition === 'split' ? <g>
        <SvgText text={serial} x={109} y={111} width={240} height={115} size={87} fill={theme.accent}/>
        <path d="M714 176V890" stroke={theme.line} strokeWidth={theme.direction === 'cutout' ? 3 : 1.5} strokeDasharray={theme.direction === 'blueprint' ? '8 9' : undefined}/>
        <SvgText text={prepared.title} x={eyebrowX} y={52} width={545} height={55} size={21} minSize={12} fill={theme.secondary}/>
      </g> : composition === 'poster' ? <g>
        <path d="M760 94H1160" stroke={theme.accent} strokeWidth={theme.direction === 'editorial' ? 5 : 2}/>
        <SvgText text={page} x={1725} y={55} width={92} height={34} size={19} fill={theme.secondary} align="end"/>
      </g> : composition === 'center' ? <g>
        <SvgText text={prepared.title} x={124} y={55} width={1450} height={48} size={21} minSize={15} fill={theme.secondary}/>
        <SvgText text={page} x={1694} y={55} width={102} height={36} size={21} fill={theme.secondary} align="end"/>
      </g> : <g>
        <SvgText text={prepared.title} x={124} y={52} width={1330} height={40} size={21} minSize={14} fill={theme.secondary}/>
        <SvgText text={serial} x={1640} y={112} width={155} height={115} size={92} fill={theme.accent} align="end"/>
        {theme.direction === 'editorial' ? <path d="M123 289 H1794" stroke={theme.ink} strokeWidth={2}/> : null}
      </g>}
      <SvgText text={scene.title} {...titleBounds} size={titleSize} minSize={30} fill={theme.ink} align={titleAlign} lineHeight={1.35}/>
      <Visual scene={scene} frame={frame} fps={prepared.video.fps} bounds={visualBounds} theme={theme} composition={composition}/>
      <SvgText text={prepared.footer} x={composition === 'poster' ? 300 : 124} y={996} width={composition === 'poster' ? 1320 : composition === 'split' ? 1490 : 1560} height={54} size={20} minSize={16} fill={theme.secondary} align={composition === 'poster' ? 'middle' : 'start'}/>
      {composition === 'split' ? <SvgText text={page} x={1655} y={993} width={141} height={36} size={21} fill={theme.secondary} align="end"/> : null}
    </g>
  </svg>;
}
