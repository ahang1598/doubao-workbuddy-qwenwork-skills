import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {assertTextContent, layoutVerticalText, drawCanvasVerticalText} from './layout.mjs';

function context() {
  return {font: '', textAlign: '', textBaseline: '', save() {}, restore() {},
    measureText(text) {return {width: 20 * [...text].length, actualBoundingBoxLeft: 1,
      actualBoundingBoxRight: 19, actualBoundingBoxAscent: 16, actualBoundingBoxDescent: 4};}};
}

test('vertical columns preserve every glyph and the chosen reading direction', () => {
  const text = '甲乙丙丁戊\n一二三四五六';
  for (const order of ['right-to-left', 'left-to-right']) {
    const result = layoutVerticalText(context(), {rect: {x: 0, y: 0, width: 200, height: 110},
      text, fontFamily: 'Fixture', fontSize: 20, lineHeight: 1, columnOrder: order});
    assertTextContent(text, result.columns.map(column => column.text));
    assert.equal(result.columns.flatMap(column => column.glyphs).length, 11);
    const first = result.columns[0].glyphs[0].x;
    const second = result.columns[1].glyphs[0].x;
    assert.equal(first > second, order === 'right-to-left');
  }
});

test('missing last glyph, wrong reading order and insufficient space fail', () => {
  assert.throws(() => assertTextContent('完整文字', ['完整文']), /CONTENT_MISMATCH/);
  assert.throws(() => assertTextContent('甲乙', ['乙', '甲']), /CONTENT_MISMATCH/);
  assert.throws(() => layoutVerticalText(context(), {rect: {x: 0, y: 0, width: 20, height: 20},
    text: '任意长文字', fontFamily: 'Fixture', fontSize: 20}), /OVERFLOW/);
});

test('actual CJK font preserves the last glyph and ink bounds in both column orders',
  {skip: !process.env.LAYOUT_NATIVE_CANVAS}, () => {
    const require = createRequire(import.meta.url);
    const {createCanvas, GlobalFonts} = require(process.env.LAYOUT_NATIVE_CANVAS);
    assert.ok(GlobalFonts.registerFromPath(process.env.LAYOUT_FONT, 'VerticalTest'));
    const ctx = createCanvas(600, 600).getContext('2d');
    const rect = {x: 20, y: 20, width: 560, height: 560};
    for (const fontSize of [28, 48, 60]) for (const columnOrder of ['right-to-left', 'left-to-right']) {
      const text = '条件改变以后，结果为何发生变化。\n先比较前后状态，再检查适用边界。';
      const result = drawCanvasVerticalText(ctx, {rect, text, fontFamily: 'VerticalTest',
        fontSize, padding: 10, columnOrder});
      assertTextContent(text, result.columns.map(column => column.text));
      for (const column of result.columns) for (const glyph of column.glyphs) {
        assert.ok(glyph.bounds.x >= 30 && glyph.bounds.y >= 30);
        assert.ok(glyph.bounds.x + glyph.bounds.width <= 570.001);
        assert.ok(glyph.bounds.y + glyph.bounds.height <= 570.001);
      }
    }
  });
