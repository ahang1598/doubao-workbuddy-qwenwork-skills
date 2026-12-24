import {drawQuestionCard} from './packaging.mjs';
import {drawHanddrawnStory} from './handdrawn.mjs';
import {drawNeonScene} from './neon.mjs';

export const SAMPLE_TIMELINE = Object.freeze([
  {id: 'question-handdrawn', start: 0, duration: 1},
  {id: 'handdrawn-story', start: 1, duration: 3},
  {id: 'question-neon', start: 4, duration: 1},
  {id: 'neon-flow', start: 5, duration: 3},
]);

/** Eight-second visual test. Hard cuts + optional 0.12s flash preserve the reference's rhythm. */
export function drawPromoSample(ctx, options = {}) {
  const time = Math.max(0, Math.min(8 - 1e-9, options.time ?? 0));
  if (time < 1) drawQuestionCard(ctx, {...options, time, keyword: '手绘', number: '01', caption: '把想法，画成一段好故事。'});
  else if (time < 4) drawHanddrawnStory(ctx, {...options, time: time - 1});
  else if (time < 5) drawQuestionCard(ctx, {...options, time: time - 4, keyword: '潮流', number: '02', accent: '#ff86d4', caption: '让字、光和节奏，一起发电。'});
  else drawNeonScene(ctx, {...options, time: time - 5});
  const sinceEntry = time >= 5 ? time - 5 : time >= 1 && time < 4 ? time - 1 : Infinity;
  if (options.entryFlash !== false && sinceEntry < 0.12) {
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    ctx.globalAlpha = 0.93 * Math.pow(1 - sinceEntry / 0.12, 2);
    ctx.fillStyle = '#fffdf7';
    ctx.fillRect(0, 0, options.width ?? ctx.canvas.width, options.height ?? ctx.canvas.height);
    ctx.restore();
  }
}

/** Drop-in native-canvas route entry. */
export function drawFrame(ctx, config) {
  drawPromoSample(ctx, {...config, time: config.frame / config.fps, fontFamily: 'CodeVideo'});
}
