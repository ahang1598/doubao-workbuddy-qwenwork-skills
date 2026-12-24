export type Namecard = {
  characterId: string; name: string; x: number; y: number;
  delayFrames: number; holdFrames: number; fadeInFrames: number; fadeOutFrames: number;
};
export type BgmTrack = {
  bgmId: string; name: string; src: string;
  volume: number; loop: boolean; fadeInFrames: number; fadeOutFrames: number;
};
export type Shot = {
  id: string; from: number; durationInFrames: number; image: string;
  speechMode: 'narration' | 'silent';
  subtitle: {text: string; layout?: {bbox: number[]; line_count: number; estimated: boolean}} | null;
  narration: string; narrationAudio: string | null; namecards: Namecard[];
};
export type HistoryComicProps = {
  schema: 'HISTORY_COMIC_REMOTION_PROPS'; title: string;
  composition: {width: number; height: number; fps: number; durationInFrames: number};
  timing: {transitionFrames: number};
  auditMode?: 'normal' | 'subtitle-mask' | 'background';
  bgm?: BgmTrack | null;
  subtitleStyle: {
    fontFamily: string; fontWeight: number; fontSize: number; lineHeight: number;
    letterSpacing: number; color: string; strokeColor: string; strokeWidth: number;
    bottom: number; safeMarginX: number; maxWidth: number;
  };
  shots: Shot[];
};
