import test from 'node:test';
import assert from 'node:assert/strict';
import {prepareCaptions, captionAt, layoutCaption, frameBoundary, presentationText} from '../src/captions.mjs';

test('captions retain current text and exact measured short-track duration', () => {
  const result = prepareCaptions('理解条件，再观察结果。', 3.125);
  assert.equal(result[0].endSec, 3.125);
  assert.equal(result[0].timingSource, 'track');
  const frames = [{...result[0], startFrame: 3, endFrame: 78}];
  assert.equal(captionAt(frames, 2), null);
  assert.equal(captionAt(frames, 3)?.text, result[0].text);
  assert.equal(captionAt(frames, 78), null);
});

test('long narration needs real intervals; omitted text and stale boundaries fail', () => {
  assert.throws(() => prepareCaptions('长段旁白'.repeat(30), 20), /TIMING_REQUIRED/);
  assert.throws(() => prepareCaptions('甲乙丙', 2, [{text: '甲乙', startSec: 0, endSec: 2, timingSource: 'timestamps'}]), /TEXT_MISMATCH/);
  assert.throws(() => prepareCaptions('甲乙', 2, [{text: '甲乙', startSec: 0, endSec: 3, timingSource: 'listening'}]), /OUT_OF_RANGE/);
  assert.throws(() => prepareCaptions('甲乙', 2, [{text: '甲乙', startSec: 0, endSec: 2, timingSource: 'estimated'}]), /SOURCE/);
});


test('42 newline-separated Chinese glyphs reflow losslessly in landscape and portrait', () => {
  const original = Array.from({length: 42}, () => '中').join('\n');
  const normalized = prepareCaptions(original, 4)[0].text;
  assert.equal(normalized, '中'.repeat(42));
  for (const [width, height, maxLines, size] of [[1920, 1080, 2, 52], [1080, 1920, 3, 54]]) {
    const layout = layoutCaption(normalized, {width, height});
    assert.ok(layout.lines.length <= maxLines);
    assert.equal(layout.lines.join(''), '中'.repeat(42));
    assert.equal(layout.fontSize, size);
    assert.ok(height - layout.marginBottom - layout.lines.length * layout.fontSize * layout.lineHeight > 0);
  }
  assert.equal(presentationText('  Newton\n and\tgravity  '), 'Newton and gravity');
});

test('half-open sampled intervals ceil both boundaries without float noise', () => {
  const frames = [{text: '文字', startFrame: frameBoundary(.01, 30), endFrame: frameBoundary(1.01, 30)}];
  assert.equal(frames[0].startFrame, 1);
  assert.equal(frames[0].endFrame, 31);
  assert.equal(frameBoundary(.1 + .2, 30), 9);
  for (let frame = 0; frame < 35; frame++) assert.equal(Boolean(captionAt(frames, frame)), frame / 30 >= .01 && frame / 30 < 1.01);
});

test('independent authored captions cannot pretend to be narration timings', () => {
  const event = {text: '只要配乐和字幕', startSec: .2, endSec: 1.8, timingSource: 'authored'};
  assert.deepEqual(prepareCaptions(event.text, 2, [event], {independent: true}), [event]);
  assert.throws(() => prepareCaptions(event.text, 2, [event]), /SOURCE/);
  const measured = {...event, timingSource: 'sentence-audio'};
  assert.deepEqual(prepareCaptions(measured.text, 2, [measured]), [measured]);
  assert.throws(() => prepareCaptions(measured.text, 2, [measured], {independent: true}), /SOURCE/);
  assert.throws(() => prepareCaptions('必须编排显示时段', 2, undefined, {independent: true}), /TIMING_REQUIRED/);
});

test('layout keeps complete graphemes; oversized content is never cropped', () => {
  const text = '中'.repeat(29) + '👩🏽‍💻' + 'e\u0301' + '中文。';
  const layout = layoutCaption(text, {width: 1920, height: 1080});
  assert.equal(layout.lines.join(''), text.normalize('NFC'));
  assert.ok(layout.lines.some(line => line.includes('👩🏽‍💻')));
  assert.ok(layout.lines.some(line => line.includes('é')));
  assert.throws(() => layoutCaption('中'.repeat(100), {width: 1080, height: 1920}), /LAYOUT_OVERFLOW/);
  for (const duration of [0, NaN, Infinity, -1, true]) assert.throws(() => prepareCaptions('文字', duration), /OUT_OF_RANGE/);
  assert.throws(() => prepareCaptions('文字', 2, [{text: '文字', startSec: -1e-10, endSec: 1, timingSource: 'timestamps'}]), /OUT_OF_RANGE/);
});
