import {useLayoutEffect, useRef, useState} from 'react';
import {loadFont} from '@remotion/fonts';
import {Audio} from '@remotion/media';
import {AbsoluteFill, Easing, Img, interpolate, Sequence, staticFile, useCurrentFrame, delayRender, continueRender, cancelRender} from 'remotion';
import type {HistoryComicProps, Namecard as NamecardProps, Shot, BgmTrack} from './types';

void loadFont({family: 'Noto Sans CJK SC', url: staticFile('fonts/NotoSansCJKsc-Bold.otf'), weight: '700', display: 'block'});
const mediaSource = (value: string): string => /^https?:\/\//u.test(value) ? value : staticFile(value.replace(/^public[\\/]/u, '').replace(/\\/gu, '/'));
const VisualLayer: React.FC<{shot: Shot; index: number; total: number; transitionFrames: number}> = ({shot, index, total, transitionFrames}) => {
  const frame = useCurrentFrame();
  const fadeIn = index === 0 || transitionFrames === 0 ? 1 : interpolate(frame, [0, transitionFrames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.22, 1, 0.36, 1)});
  const fadeOut = index === total - 1 || transitionFrames === 0 ? 1 : interpolate(frame, [shot.durationInFrames, shot.durationInFrames + transitionFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.bezier(0.4, 0, 0.2, 1)});
  return <AbsoluteFill style={{opacity: fadeIn * fadeOut, backgroundColor: '#16110d'}}><Img src={mediaSource(shot.image)} style={{width: '100%', height: '100%', objectFit: 'cover'}} /></AbsoluteFill>;
};
const Subtitle: React.FC<{text: string; style: HistoryComicProps['subtitleStyle']; mask: boolean}> = ({text, style, mask}) => {
  const ref = useRef<HTMLSpanElement>(null);
  const [handle] = useState(() => delayRender('Validate subtitle font and rendered width'));
  useLayoutEffect(() => {
    let active = true;
    document.fonts.load(`700 ${style.fontSize}px "${style.fontFamily}"`).then(() => {
      if (!active) return;
      if (!document.fonts.check(`700 ${style.fontSize}px "${style.fontFamily}"`)) throw new Error('Bundled subtitle font failed to load');
      const width = ref.current?.getBoundingClientRect().width ?? Infinity;
      if (width + 2 * style.strokeWidth > style.maxWidth) throw new Error(`Rendered subtitle exceeds ${style.maxWidth}px; re-confirm content after splitting narration`);
      continueRender(handle);
    }).catch(cancelRender);
    return () => {active = false; continueRender(handle);};
  }, [text, style, handle]);
  return <div style={{position: 'absolute', left: style.safeMarginX, right: style.safeMarginX, bottom: style.bottom, color: mask ? '#FFFFFF' : style.color, fontFamily: style.fontFamily, fontWeight: style.fontWeight, fontSize: style.fontSize, lineHeight: style.lineHeight, letterSpacing: style.letterSpacing, textAlign: 'center', whiteSpace: 'nowrap', WebkitTextStroke: `${style.strokeWidth}px ${mask ? '#FFFFFF' : style.strokeColor}`, paintOrder: 'stroke fill'}}><span ref={ref} style={{display: 'inline-block'}}>{text}</span></div>;
};
const Namecard: React.FC<{card: NamecardProps}> = ({card}) => {
  const frame = useCurrentFrame();
  const endHold = card.fadeInFrames + card.holdFrames;
  const total = endHold + card.fadeOutFrames;
  const inOpacity = card.fadeInFrames === 0 ? 1 : interpolate(frame, [0, card.fadeInFrames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const outOpacity = card.fadeOutFrames === 0 ? 1 : interpolate(frame, [endHold, total], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return <div style={{position: 'absolute', left: card.x, top: card.y, width: 50, height: 10 + card.name.length * 36, padding: '5px 0', boxSizing: 'border-box', boxShadow: 'inset 0 0 0 3px #3a2618', backgroundColor: '#ead8ad', color: '#2b1d14', fontFamily: 'Noto Sans CJK SC', fontWeight: 700, fontSize: 36, display: 'flex', flexDirection: 'column', alignItems: 'center', opacity: inOpacity * outOpacity}}>{Array.from(card.name).map((character, index) => <span key={index} style={{height: 36, lineHeight: '36px', flexShrink: 0, textAlign: 'center'}}>{character}</span>)}</div>;
};
const ShotOverlay: React.FC<{shot: Shot; subtitleStyle: HistoryComicProps['subtitleStyle']; auditMode: HistoryComicProps['auditMode']}> = ({shot, subtitleStyle, auditMode}) => (
  <AbsoluteFill>
    {auditMode !== 'background' && shot.speechMode === 'narration' && shot.subtitle ? <Subtitle text={shot.subtitle.text} style={subtitleStyle} mask={auditMode === 'subtitle-mask'} /> : null}
    {auditMode === 'normal' && shot.narrationAudio ? <Audio src={mediaSource(shot.narrationAudio)} /> : null}
    {auditMode === 'normal' ? shot.namecards.map(card => <Sequence key={card.characterId} from={card.delayFrames} durationInFrames={card.fadeInFrames + card.holdFrames + card.fadeOutFrames} layout="absolute-fill"><Namecard card={card} /></Sequence>) : null}
  </AbsoluteFill>
);
const BgmLayer: React.FC<{track: BgmTrack; totalFrames: number}> = ({track, totalFrames}) => {
  const fadeInFrames = Math.max(0, track.fadeInFrames);
  const fadeOutFrames = Math.max(0, track.fadeOutFrames);
  const volumeAt = (frame: number): number => {
    // Remotion probes the volume callback with a non-finite frame while media loads.
    if (!Number.isFinite(frame)) return track.volume;
    const fadeInGain = fadeInFrames > 0
      ? interpolate(frame, [0, fadeInFrames], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
      : 1;
    const fadeOutStart = Math.max(0, totalFrames - fadeOutFrames);
    const fadeOutGain = fadeOutFrames > 0
      ? interpolate(frame, [fadeOutStart, totalFrames], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
      : 1;
    return track.volume * Math.min(fadeInGain, fadeOutGain);
  };
  return <Sequence from={0} durationInFrames={totalFrames} layout="none">
    <Audio src={mediaSource(track.src)} loop={track.loop} volume={volumeAt} />
  </Sequence>;
};
export const HistoryComicVideo: React.FC<HistoryComicProps> = props => {
  const transitionFrames = props.timing.transitionFrames ?? 18;
  const auditMode = props.auditMode ?? 'normal';
  if (props.shots.some(shot => !['narration', 'silent'].includes(shot.speechMode) || 'dialogues' in shot || 'dialogueBubbles' in shot)) throw new Error('Unsupported dialogue fields/mode; only narration-first storyboards are accepted');
  return <AbsoluteFill style={{backgroundColor: auditMode === 'subtitle-mask' ? '#000000' : '#16110d'}}>
    {auditMode !== 'subtitle-mask' ? props.shots.map((shot, index) => <Sequence key={`visual-${shot.id}`} from={shot.from} durationInFrames={shot.durationInFrames + (index === props.shots.length - 1 ? 0 : transitionFrames)} layout="absolute-fill"><VisualLayer shot={shot} index={index} total={props.shots.length} transitionFrames={transitionFrames} /></Sequence>) : null}
    {props.shots.map(shot => <Sequence key={`overlay-${shot.id}`} from={shot.from} durationInFrames={shot.durationInFrames} layout="absolute-fill"><ShotOverlay shot={shot} subtitleStyle={props.subtitleStyle} auditMode={auditMode} /></Sequence>)}
    {auditMode === 'normal' && props.bgm ? <BgmLayer track={props.bgm} totalFrames={props.composition.durationInFrames} /> : null}
  </AbsoluteFill>;
};
