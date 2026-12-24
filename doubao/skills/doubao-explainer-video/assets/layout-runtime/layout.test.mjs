import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {anchorBox, layoutText, drawCanvasLabel, assertLayoutFrame, LayoutError} from './layout.mjs';

class FakeContext {
  font = '12px initial'; textAlign = 'right'; textBaseline = 'top'; fillStyle = 'pink';
  stack = []; drawn = [];
  save() {this.stack.push({font: this.font, textAlign: this.textAlign, textBaseline: this.textBaseline, fillStyle: this.fillStyle});}
  restore() {assert.ok(this.stack.length); Object.assign(this, this.stack.pop());}
  measureText(text) {
    const size = parseFloat(this.font), width = Array.from(text).length * size;
    return {width, actualBoundingBoxLeft: size * .04, actualBoundingBoxRight: width + size * .02,
      actualBoundingBoxAscent: size * .72, actualBoundingBoxDescent: size * .24};
  }
  fillRect(...args) {this.drawn.push({kind: 'rect', args, fill: this.fillStyle});}
  fillText(text, x, y) {this.drawn.push({kind: 'text', text, x, y, baseline: this.textBaseline, align: this.textAlign});}
}
const opts = {rect: {x: 20, y: 40, width: 220, height: 88}, text: '高效分拣\n准确无误',
  fontFamily: 'sans-serif', fontSize: 28, padding: 10};
function inside(a, b) {
  assert.ok(b.x >= a.x - 1e-6 && b.y >= a.y - 1e-6);
  assert.ok(b.x + b.width <= a.x + a.width + 1e-6);
  assert.ok(b.y + b.height <= a.y + a.height + 1e-6);
}
function throwsCode(fn, code) {
  assert.throws(fn, error => error instanceof LayoutError && error.code === code && error.report.ok === false);
}

test('all anchors and aliases derive from the moving parent', () => {
  const p = {x: 100, y: 200, width: 300, height: 100}, s = {width: 80, height: 40};
  assert.deepEqual(anchorBox(p, s), {x: 210, y: 230, ...s});
  assert.deepEqual(anchorBox(p, s, {anchor: 'bottom-right', offsetX: -4}), {x: 316, y: 260, ...s});
  const aliases = {top: 'top-center', bottom: 'bottom-center', left: 'left-center', right: 'right-center'};
  for (const [short, full] of Object.entries(aliases)) assert.deepEqual(anchorBox(p, s, {anchor: short}), anchorBox(p, s, {anchor: full}));
  for (const anchor of ['center', 'top-left', 'top-center', 'top-right', 'left-center', 'right-center', 'bottom-left', 'bottom-center', 'bottom-right']) {
    const a = anchorBox(p, s, {anchor}), b = anchorBox({...p, x: p.x + 70, y: p.y - 25}, s, {anchor});
    assert.equal(b.x - a.x, 70); assert.equal(b.y - a.y, -25);
  }
});
test('two CJK lines use actual ink extents and alphabetic baselines', () => {
  const ctx = new FakeContext(), result = layoutText(ctx, opts);
  assert.equal(result.lines.length, 2); assert.equal(result.baseline, 'alphabetic');
  for (const line of result.lines) inside({x: 30, y: 50, width: 200, height: 68}, line.bounds);
  assert.equal(result.bounds.y + result.bounds.height / 2, 84);
  assert.equal(ctx.font, '12px initial'); assert.equal(ctx.textBaseline, 'top'); assert.equal(ctx.stack.length, 0);
});
test('parent movement translates every measured baseline without changing shape', () => {
  const ctx = new FakeContext(), a = layoutText(ctx, opts);
  const b = layoutText(ctx, {...opts, rect: {...opts.rect, x: 1020, y: -460}});
  a.lines.forEach((line, i) => {
    assert.equal(b.lines[i].x - line.x, 1000); assert.equal(b.lines[i].y - line.y, -500);
    assert.equal(b.lines[i].bounds.width, line.bounds.width);
  });
});
test('font changes recalculate the complete block; shrinking has an explicit floor', () => {
  const ctx = new FakeContext();
  const smaller = layoutText(ctx, {...opts, fontSize: 20});
  const larger = layoutText(ctx, opts);
  assert.ok(larger.bounds.height > smaller.bounds.height);
  assert.equal(larger.bounds.y + larger.bounds.height / 2, smaller.bounds.y + smaller.bounds.height / 2);
  throwsCode(() => layoutText(ctx, {...opts, fontSize: 64}), 'LAYOUT_TEXT_OVERFLOW');
  const shrunk = layoutText(ctx, {...opts, fontSize: 64, minFontSize: 20});
  assert.ok(shrunk.fontSize >= 20 && shrunk.fontSize < 64);
  throwsCode(() => layoutText(ctx, {...opts, rect: {...opts.rect, height: 30}, minFontSize: 20}), 'LAYOUT_TEXT_OVERFLOW');
});
test('long Unicode strings wrap without dropping graphemes or surrogate halves', () => {
  const ctx = new FakeContext(), text = '包裹ABC👩‍💻é一路前行没有空格LongToken';
  const result = layoutText(ctx, {...opts, text, fontSize: 14, rect: {x: 0, y: 0, width: 140, height: 240}});
  assert.equal(result.lines.map(l => l.text).join(''), text);
  assert.ok(result.lines.length > 1);
  assert.ok(result.lines.some(l => l.text.includes('👩‍💻')));
});
test('English wraps at words and does not split Studio when the whole word fits', () => {
  const ctx = new FakeContext(), text = 'Design review begins at 14:30 in Studio B.';
  const result = layoutText(ctx, {...opts, text, fontSize: 10, padding: 0,
    rect: {x: 0, y: 0, width: 136, height: 160}});
  assert.equal(result.lines.map(l => l.text).join(' ').replace(/\s+/g, ' '), text);
  for (const word of ['Design', 'review', 'begins', 'Studio'])
    assert.ok(result.lines.some(l => l.text.includes(word)), `${word} must remain whole`);
  assert.ok(result.lines.every(l => !/^\s|\s$/.test(l.text)));
  for (const line of result.lines) inside({x: 0, y: 0, width: 136, height: 160}, line.bounds);
});
test('oversized words and URLs fall back to graphemes without losing content', () => {
  const ctx = new FakeContext();
  for (const text of ['Supercalifragilisticexpialidocious', 'https://example.com/verylongpathname?ref=Studio1234567890']) {
    const result = layoutText(ctx, {...opts, text, fontSize: 10, padding: 0,
      rect: {x: 0, y: 0, width: 76, height: 260}});
    assert.equal(result.lines.map(l => l.text).join(''), text);
    assert.ok(result.lines.length > 1);
    for (const line of result.lines) inside({x: 0, y: 0, width: 76, height: 260}, line.bounds);
  }
});
test('mixed CJK and English retain words and keep closing punctuation attached', () => {
  const ctx = new FakeContext(), text = '请到Studio参加review，携带草图。完成后（提交稿件）！';
  const result = layoutText(ctx, {...opts, text, fontSize: 10, padding: 0,
    rect: {x: 0, y: 0, width: 86, height: 260}});
  assert.equal(result.lines.map(l => l.text).join(''), text);
  assert.ok(result.lines.some(l => l.text.includes('Studio')));
  assert.ok(result.lines.some(l => l.text.includes('review')));
  assert.ok(result.lines.every(l => !/^[，。！）]/u.test(l.text)));
  assert.ok(result.lines.every(l => !/（$/u.test(l.text)));
});
test('fallback segmentation preserves combining text, joined emoji and words', () => {
  const segmenter = Intl.Segmenter;
  try {
    Intl.Segmenter = undefined;
    const ctx = new FakeContext(), text = 'Studio👩‍💻é🇨🇳👍🏽文字';
    const result = layoutText(ctx, {...opts, text, fontSize: 10, padding: 0,
      rect: {x: 0, y: 0, width: 66, height: 260}});
    assert.equal(result.lines.map(l => l.text).join(''), text);
    for (const token of ['Studio', '👩‍💻', 'é', '🇨🇳', '👍🏽'])
      assert.ok(result.lines.some(l => l.text.includes(token)), `${token} must remain intact`);
  } finally {Intl.Segmenter = segmenter;}
});
test('drawing and nested measurement restore all saved canvas state, including failure', () => {
  const ctx = new FakeContext(); ctx.save(); ctx.fillStyle = 'outer';
  const result = drawCanvasLabel(ctx, {...opts, background: '#123', color: '#fff'});
  assert.deepEqual(ctx.drawn[0].args, [20, 40, 220, 88]);
  assert.equal(ctx.drawn.filter(d => d.kind === 'text').length, result.lines.length);
  assert.ok(ctx.drawn.filter(d => d.kind === 'text').every(d => d.baseline === 'alphabetic' && d.align === 'left'));
  assert.equal(ctx.fillStyle, 'outer'); assert.equal(ctx.stack.length, 1);
  throwsCode(() => drawCanvasLabel(ctx, {...opts, fontSize: 100}), 'LAYOUT_TEXT_OVERFLOW');
  assert.equal(ctx.stack.length, 1); ctx.restore(); assert.equal(ctx.fillStyle, 'pink');
});
test('ink overhang and negative bearing remain inside the label', () => {
  const ctx = new FakeContext();
  ctx.measureText = () => ({width: 40, actualBoundingBoxLeft: -3, actualBoundingBoxRight: 46,
    actualBoundingBoxAscent: 21, actualBoundingBoxDescent: 7});
  for (const align of ['left', 'center', 'right']) {
    const result = layoutText(ctx, {...opts, text: 'j', align});
    inside({x: 30, y: 50, width: 200, height: 68}, result.bounds);
    assert.equal(result.lines[0].bounds.x, result.lines[0].x + 3);
  }
});
test('signed vertical metrics use actual ink; missing metrics fail rather than guessing', () => {
  const ctx = new FakeContext();
  ctx.measureText = () => ({width: 40, actualBoundingBoxLeft: 0, actualBoundingBoxRight: 40,
    actualBoundingBoxAscent: -2, actualBoundingBoxDescent: 8});
  const result = layoutText(ctx, {...opts, text: '_'});
  assert.equal(result.bounds.height, 6);
  assert.equal(result.lines[0].bounds.y, result.lines[0].y + 2);
  ctx.measureText = () => ({width: 40});
  throwsCode(() => layoutText(ctx, opts), 'LAYOUT_METRICS_UNAVAILABLE');
  assert.equal(ctx.stack.length, 0);
});
const parent = {id: 'board', x: 10, y: 10, width: 180, height: 80};
const child = {id: 'text', x: 30, y: 20, width: 140, height: 60};
const base = {viewport: {width: 200, height: 100}, boxes: [parent, child], containments: [{child: 'text', parent: 'board', padding: 10}]};
test('frame coverage is declared only; deliberate layering is legal', () => {
  assert.deepEqual(assertLayoutFrame(base), {ok: true, checkedIds: ['board', 'text'], coverage: 'declared-only', errors: []});
  throwsCode(() => assertLayoutFrame({...base, separations: [{a: 'board', b: 'text'}]}), 'LAYOUT_OVERLAP');
});
test('bad dimensions, duplicates, unknown references and viewport overflow fail', () => {
  throwsCode(() => assertLayoutFrame(null), 'LAYOUT_INVALID_INPUT');
  throwsCode(() => assertLayoutFrame({...base, containments: [null]}), 'LAYOUT_INVALID_INPUT');
  for (const padding of [null, '5', [], false])
    throwsCode(() => assertLayoutFrame({...base, containments: [{child: 'text', parent: 'board', padding}]}), 'LAYOUT_INVALID_INPUT');
  for (const width of [NaN, Infinity, -1]) throwsCode(() => assertLayoutFrame({...base, boxes: [{...parent, width}]}), 'LAYOUT_INVALID_INPUT');
  throwsCode(() => assertLayoutFrame({...base, boxes: [parent, parent]}), 'LAYOUT_INVALID_INPUT');
  throwsCode(() => assertLayoutFrame({...base, containments: [{child: 'missing', parent: 'board'}]}), 'LAYOUT_INVALID_INPUT');
  throwsCode(() => assertLayoutFrame({...base, boxes: [parent, {...child, x: -2}]}), 'LAYOUT_OUTSIDE_VIEWPORT');
  throwsCode(() => assertLayoutFrame({...base, boxes: [parent, {...child, y: 35}]}), 'LAYOUT_CONTAINMENT');
});
test('legitimate entrance needs a reason; never bypasses parent containment', () => {
  const moving = {...parent, x: -30, allowOutside: true, reason: 'entrance at frame 2'};
  const attached = {...child, x: -10, allowOutside: true, reason: 'follows board entrance'};
  assert.equal(assertLayoutFrame({...base, boxes: [moving, attached]}).ok, true);
  throwsCode(() => assertLayoutFrame({...base, boxes: [{...moving, reason: ' '}, attached]}), 'LAYOUT_INVALID_INPUT');
  throwsCode(() => assertLayoutFrame({...base, boxes: [moving, {...attached, x: -25}]}), 'LAYOUT_CONTAINMENT');
  assert.equal(assertLayoutFrame({...base, boxes: [parent, {...child, x: -500, visible: false}]}).ok, true);
  assert.equal(assertLayoutFrame({...base, boxes: [{...parent, visible: false}, {...child, y: 35}]}).ok, true);
});
test('half-pixel geometry tolerance and failure reports are explicit', () => {
  assert.equal(assertLayoutFrame({viewport: base.viewport, boxes: [{...parent, x: -.4}]}).ok, true);
  assert.throws(() => assertLayoutFrame({...base, boxes: [parent, {...child, y: 35}]}), error => {
    assert.deepEqual(error.report.checkedIds, ['board', 'text']);
    assert.equal(error.report.coverage, 'declared-only'); assert.equal(error.report.errors[0].code, 'LAYOUT_CONTAINMENT');
    return true;
  });
});
test('anchors reject a detached child even while it is still contained', () => {
  const anchorFrame = {...base, anchors: [{child: 'text', parent: 'board', anchor: 'center'}]};
  assert.equal(assertLayoutFrame(anchorFrame).ok, true);
  const moved = {...parent, x: parent.x + 5};
  // Both old and new child positions still satisfy the panel containment.
  assert.equal(assertLayoutFrame({...base, boxes: [moved, child]}).ok, true);
  throwsCode(() => assertLayoutFrame({...anchorFrame, boxes: [moved, child]}), 'LAYOUT_ANCHOR_MISMATCH');
  assert.equal(assertLayoutFrame({...anchorFrame, boxes: [moved, {...child, x: child.x + 5}]}).ok, true);
  assert.equal(assertLayoutFrame({...anchorFrame, boxes: [moved, {...child, visible: false}]}).ok, true);
  throwsCode(() => assertLayoutFrame({...anchorFrame, boxes: [moved, {...child, allowOutside: true, reason: 'entrance'}]}), 'LAYOUT_ANCHOR_MISMATCH');
  for (const invalid of [{anchor: 'unknown'}, {offsetX: NaN}, {child: 'missing'}])
    throwsCode(() => assertLayoutFrame({...anchorFrame, boxes: [parent, {...child, visible: false}],
      anchors: [{child: 'text', parent: 'board', ...invalid}]}), 'LAYOUT_INVALID_INPUT');
});
test('optional real Canvas CJK glyph metrics fit and draw at changing sizes', {skip: !process.env.LAYOUT_NATIVE_CANVAS}, () => {
  const require = createRequire(import.meta.url);
  const {createCanvas, GlobalFonts} = require(process.env.LAYOUT_NATIVE_CANVAS);
  assert.ok(GlobalFonts.registerFromPath(process.env.LAYOUT_FONT, 'LayoutTestNoto'));
  const ctx = createCanvas(600, 300).getContext('2d');
  for (const fontSize of [20, 28, 36]) {
    const rect = {x: 50, y: 70, width: 260, height: 120};
    const result = drawCanvasLabel(ctx, {...opts, rect, fontFamily: 'LayoutTestNoto', fontSize, background: '#123'});
    for (const line of result.lines) inside({x: 60, y: 80, width: 240, height: 100}, line.bounds);
    assert.equal(result.lines.length, 2);
  }
  const notification = layoutText(ctx, {rect: {x: 0, y: 0, width: 358, height: 400},
    text: '团队日程提醒\nDesign review begins at 14:30 in Studio B.\n请提前检查演示文件，准备讨论交互细节与下一步计划。',
    fontFamily: 'LayoutTestNoto', fontSize: 22, lineHeight: 1.3, padding: 20, align: 'left'});
  assert.ok(notification.lines.some(l => l.text.includes('Studio')));
  assert.ok(notification.lines.some(l => l.text.includes('Design')));
  for (const line of notification.lines) inside({x: 20, y: 20, width: 318, height: 360}, line.bounds);
});
