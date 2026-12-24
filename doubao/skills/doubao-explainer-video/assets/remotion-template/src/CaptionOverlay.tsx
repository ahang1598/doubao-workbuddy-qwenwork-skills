import React, {useEffect, useRef, useState} from 'react';
import {cancelRender, continueRender, delayRender} from 'remotion';
import {captionAt, layoutCaption} from './captions.mjs';
import type {FrameCaption} from './captions.mjs';
import type {TimelineScene, PreparedVideo} from './types';

// Planning fixes the line partition; the loaded font still determines whether
// those lines really fit. This guard runs in the same browser as final frames.
function MeasuredCaption({caption, prepared, width, height}: {
  caption: FrameCaption; prepared: PreparedVideo; width: number; height: number;
}) {
  const layout = caption.layout ?? layoutCaption(caption.text, {width, height});
  const box = useRef<HTMLDivElement>(null);
  const [handle] = useState(() => delayRender('Checking loaded subtitle glyph bounds'));
  const {fontSize, lineHeight, marginX, marginBottom, lines, maxLines} = layout;
  const outline = Math.max(1, fontSize * 2 / 52);
  useEffect(() => {
    let active = true;
    const check = async () => {
      const font = `${fontSize}px ${JSON.stringify(prepared.font.family)}`;
      await document.fonts.load(font, caption.text);
      if (!active) return;
      if (!document.fonts.check(font, caption.text)) throw new Error('CAPTION_FONT_NOT_READY: the supplied subtitle font did not load.');
      const canvas = document.createElement('canvas');
      const context = canvas.getContext('2d');
      if (!context) throw new Error('CAPTION_METRICS_UNAVAILABLE: subtitle bounds need the browser text renderer.');
      context.font = font;
      const availableWidth = width - 2 * marginX;
      const linePixels = fontSize * lineHeight;
      if (!lines.length || lines.length > maxLines || !box.current) throw new Error('CAPTION_LAYOUT_OVERFLOW: reflow this subtitle or split it at real timing boundaries.');
      for (const line of lines) {
        const metrics = context.measureText(line);
        const inkWidth = Math.max(metrics.width, metrics.actualBoundingBoxLeft + metrics.actualBoundingBoxRight);
        const inkHeight = metrics.actualBoundingBoxAscent + metrics.actualBoundingBoxDescent;
        if (![inkWidth, inkHeight].every(Number.isFinite)) throw new Error('CAPTION_METRICS_UNAVAILABLE: actual glyph bounds are required.');
        if (inkWidth + outline * 2 > availableWidth + .5 || inkHeight + outline * 2 > linePixels + .5) {
          throw new Error('CAPTION_LAYOUT_OVERFLOW: loaded glyphs exceed the subtitle area; shorten the sentence at a genuine timing boundary or choose a fitting font.');
        }
      }
      const pixelsHigh = box.current.offsetHeight;
      if (pixelsHigh + marginBottom + outline > height || pixelsHigh > maxLines * linePixels + 1
          || box.current.scrollWidth > box.current.clientWidth + 1) {
        throw new Error('CAPTION_LAYOUT_OVERFLOW: the rendered subtitle is outside its safe area.');
      }
      continueRender(handle);
    };
    check().catch(error => {if (active) cancelRender(error);});
    return () => {active = false; continueRender(handle);};
  }, [caption.text, fontSize, lineHeight, marginX, marginBottom, maxLines, lines.join('\n'), outline, prepared.font.family, width, height, handle]);
  return <div ref={box} data-code-video-caption="true" data-caption-lines={lines.length}
    style={{position: 'absolute', left: marginX, right: marginX, bottom: marginBottom,
      pointerEvents: 'none', zIndex: 100, fontFamily: prepared.font.family, fontSize,
      lineHeight: `${fontSize * lineHeight}px`, color: '#fff', textAlign: 'center',
      WebkitTextStroke: `${outline}px #151515`, paintOrder: 'stroke fill'}}>
    {lines.map((line, index) => <div key={index} style={{whiteSpace: 'nowrap'}}>{line}</div>)}
  </div>;
}

export function CaptionOverlay({scene, frame, prepared, width, height}: {
  scene: TimelineScene; frame: number; prepared: PreparedVideo; width: number; height: number;
}) {
  const caption = captionAt(scene.captionFrames, frame);
  if (!caption) return null;
  return <MeasuredCaption key={`${caption.startFrame}:${caption.endFrame}:${caption.text}:${width}x${height}:${prepared.font.family}`}
    caption={caption} prepared={prepared} width={width} height={height}/>;
}
