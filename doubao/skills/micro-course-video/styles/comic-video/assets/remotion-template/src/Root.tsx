import {CalculateMetadataFunction, Composition} from 'remotion';
import {HistoryComicVideo} from './Video';
import type {HistoryComicProps} from './types';

const defaultProps: HistoryComicProps = {
  schema: 'HISTORY_COMIC_REMOTION_PROPS', title: 'History Comic',
  composition: {width: 1920, height: 1080, fps: 30, durationInFrames: 30},
  timing: {transitionFrames: 18},
  subtitleStyle: {
    fontFamily: 'Noto Sans CJK SC', fontWeight: 700, fontSize: 42, lineHeight: 1.2,
    letterSpacing: 4, color: '#FFFFFF', strokeColor: '#000000', strokeWidth: 5,
    bottom: 85, safeMarginX: 120, maxWidth: 1680,
  },
  shots: [],
};
const calculateMetadata: CalculateMetadataFunction<HistoryComicProps> = ({props}) => ({
  durationInFrames: Math.max(1, props.composition.durationInFrames),
  fps: props.composition.fps, width: props.composition.width, height: props.composition.height,
});
export const Root: React.FC = () => (
  <Composition id="HistoryComic" component={HistoryComicVideo}
    durationInFrames={defaultProps.composition.durationInFrames}
    fps={defaultProps.composition.fps} width={defaultProps.composition.width}
    height={defaultProps.composition.height} defaultProps={defaultProps}
    calculateMetadata={calculateMetadata} />
);
