/** Geometry checks cover declared boxes only; they are not visual inspection. */
const EPS = .5;
const TEXT_EPS = 1e-6;
export class LayoutError extends Error {
  constructor(code, message, checkedIds = []) {
    super(`${code}: ${message}`);
    this.name = 'LayoutError'; this.code = code;
    this.report = {ok: false, coverage: 'declared-only', checkedIds,
      errors: [{code, message}]};
  }
}
function fail(code, message) {
  throw new LayoutError(code, message);
}
function number(value, name, positive = false) {
  if (!Number.isFinite(value) || (positive ? value <= 0 : false))
    fail('LAYOUT_INVALID_INPUT', `${name} must be a finite${positive ? ' positive' : ''} number`);
  return value;
}
function rectangle(rect, name = 'rect') {
  if (!rect || typeof rect !== 'object') fail('LAYOUT_INVALID_INPUT', `${name} is required`);
  for (const key of ['x', 'y', 'width', 'height']) number(rect[key], `${name}.${key}`);
  if (rect.width < 0 || rect.height < 0) fail('LAYOUT_INVALID_INPUT', `${name} dimensions cannot be negative`);
  number(rect.x + rect.width, `${name}.right`); number(rect.y + rect.height, `${name}.bottom`);
  return rect;
}
function paddingValues(padding = 0) {
  if (typeof padding !== 'number' && (!padding || typeof padding !== 'object' || Array.isArray(padding)))
    fail('LAYOUT_INVALID_INPUT', 'padding must be a number or a side-values object');
  const p = typeof padding === 'number'
    ? {top: padding, right: padding, bottom: padding, left: padding}
    : {top: 0, right: 0, bottom: 0, left: 0, ...padding};
  for (const key of ['top', 'right', 'bottom', 'left']) {
    number(p[key], `padding.${key}`);
    if (p[key] < 0) fail('LAYOUT_INVALID_INPUT', 'padding cannot be negative');
  }
  return p;
}
function inset(rect, padding) {
  const p = paddingValues(padding);
  return {x: rect.x + p.left, y: rect.y + p.top,
    width: rect.width - p.left - p.right, height: rect.height - p.top - p.bottom};
}
function contains(parent, child) {
  return child.x >= parent.x - EPS && child.y >= parent.y - EPS &&
    child.x + child.width <= parent.x + parent.width + EPS &&
    child.y + child.height <= parent.y + parent.height + EPS;
}

/** Anchor the child within the parent coordinate system, then apply offsets. */
export function anchorBox(parent, size, {anchor = 'center', offsetX = 0, offsetY = 0} = {}) {
  rectangle(parent, 'parent');
  rectangle({x: 0, y: 0, ...size}, 'size');
  number(offsetX, 'offsetX'); number(offsetY, 'offsetY');
  const positions = {
    'top-left': [0, 0], 'top-center': [.5, 0], 'top-right': [1, 0],
    'left-center': [0, .5], center: [.5, .5], 'right-center': [1, .5],
    'bottom-left': [0, 1], 'bottom-center': [.5, 1], 'bottom-right': [1, 1],
    top: [.5, 0], left: [0, .5], right: [1, .5], bottom: [.5, 1],
  };
  if (!Object.hasOwn(positions, anchor)) fail('LAYOUT_INVALID_INPUT', `unknown anchor ${anchor}`);
  const [ax, ay] = positions[anchor];
  return {x: parent.x + (parent.width - size.width) * ax + offsetX,
    y: parent.y + (parent.height - size.height) * ay + offsetY,
    width: size.width, height: size.height};
}

function graphemes(text) {
  // Intl.Segmenter preserves combining marks and emoji sequences, not just code points.
  if (typeof Intl.Segmenter === 'function')
    return [...new Intl.Segmenter(undefined, {granularity: 'grapheme'}).segment(text)].map(s => s.segment);
  // Fallback for older runtimes: retain marks, modifiers, ZWJ emoji and flag pairs.
  const parts = [];
  for (const point of Array.from(text)) {
    const previous = parts.at(-1);
    const joinsPrevious = /[\p{Mark}\p{Emoji_Modifier}\uFE0E\uFE0F]/u.test(point) || point === '\u200d' || previous?.endsWith('\u200d');
    const flagPair = /\p{Regional_Indicator}/u.test(point) && previous && /^\p{Regional_Indicator}$/u.test(previous);
    if (previous && (joinsPrevious || flagPair)) parts[parts.length - 1] += point;
    else parts.push(point);
  }
  return parts;
}
const CLOSE_PUNCTUATION = new Set(Array.from(',.;:!?%。，、；：！？…)]}）］｝〉》」』】〕”’'));
const OPEN_PUNCTUATION = new Set(Array.from('([{（［｛〈《「『【〔“‘'));
const isWhitespace = text => /^\s+$/u.test(text);
const isCjk = text => /[\p{Script=Han}\p{Script=Hiragana}\p{Script=Katakana}\p{Script=Hangul}]/u.test(text);
const isWord = text => !isCjk(text) && /^[\p{Letter}\p{Mark}\p{Number}_]/u.test(text);
function wrapTokens(paragraph) {
  // Keep Latin/alphabetic words intact. CJK permits a break between graphemes.
  // This Unicode fallback is deliberately independent of locale dictionaries.
  const glyphs = graphemes(paragraph), tokens = [];
  let word = '';
  const flush = () => {if (word) {tokens.push(word); word = '';}};
  for (let i = 0; i < glyphs.length; i++) {
    const glyph = glyphs[i];
    const apostrophe = (glyph === "'" || glyph === '’') && word && isWord(glyphs[i + 1] || '');
    const numberConnector = ['.', ',', ':', '/', '-'].includes(glyph) && /\p{Number}$/u.test(word) && /^\p{Number}/u.test(glyphs[i + 1] || '');
    if (isWord(glyph) || apostrophe || numberConnector) word += glyph;
    else {flush(); tokens.push(glyph);}
  }
  flush();
  // Bind closing punctuation to the preceding token and opening punctuation to
  // its successor. Very narrow containers can still force a grapheme fallback.
  const bound = [];
  for (const token of tokens) {
    if (CLOSE_PUNCTUATION.has(token) && bound.length && !isWhitespace(bound.at(-1))) bound[bound.length - 1] += token;
    else bound.push(token);
  }
  for (let i = bound.length - 2; i >= 0; i--) {
    if (OPEN_PUNCTUATION.has(bound[i]) && !isWhitespace(bound[i + 1])) {
      bound.splice(i, 2, bound[i] + bound[i + 1]);
    }
  }
  return bound;
}

function wrapParagraph(ctx, paragraph, fontSize, width) {
  const fits = text => metrics(ctx, text, fontSize).fitWidth <= width + TEXT_EPS;
  const lines = [];
  let line = '', space = '';
  for (const token of wrapTokens(paragraph)) {
    if (isWhitespace(token)) {if (line) space += token; continue;}
    if (fits(line + space + token)) {line += space + token; space = ''; continue;}
    // Break at the word boundary before considering character-level wrapping.
    if (line) {lines.push(line); line = '';}
    space = '';
    if (fits(token)) {line = token; continue;}
    // Only an individually oversized token may be split into graphemes.
    for (const glyph of graphemes(token)) {
      if (!fits(glyph)) return null;
      if (fits(line + glyph)) {line += glyph; continue;}
      if (CLOSE_PUNCTUATION.has(glyph)) {
        const pieces = graphemes(line), last = pieces.pop();
        // Move one preceding grapheme with punctuation when both fit, rather
        // than leave a comma/closing bracket alone at the next line's start.
        if (last && pieces.length && fits(last + glyph)) {
          lines.push(pieces.join('')); line = last + glyph; continue;
        }
      }
      lines.push(line); line = glyph;
    }
  }
  lines.push(line);
  return lines;
}
function metrics(ctx, text, fontSize) {
  const m = ctx.measureText(text || 'M');
  const advance = text ? m.width : 0;
  if (!Number.isFinite(advance) || advance < 0) fail('LAYOUT_INVALID_INPUT', 'measureText returned invalid width');
  for (const key of ['actualBoundingBoxLeft', 'actualBoundingBoxRight', 'actualBoundingBoxAscent', 'actualBoundingBoxDescent']) {
    if (!Number.isFinite(m[key])) fail('LAYOUT_METRICS_UNAVAILABLE', `measureText must provide finite ${key}; do not substitute estimated font metrics`);
  }
  const left = text ? m.actualBoundingBoxLeft : 0;
  const right = text ? m.actualBoundingBoxRight : 0;
  // Signed metrics are valid (e.g. a glyph entirely above/below the baseline).
  const ascent = m.actualBoundingBoxAscent, descent = m.actualBoundingBoxDescent;
  if (left + right < 0 || ascent + descent < 0)
    fail('LAYOUT_INVALID_INPUT', 'measureText returned inverted glyph bounds');
  const inkWidth = Math.max(0, left + right);
  return {advance, left, inkWidth, ascent, descent, fitWidth: Math.max(advance, inkWidth)};
}
function measureLayout(ctx, options, fontSize, inner) {
  ctx.font = `${fontSize}px ${options.fontFamily}`;
  ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
  const rawLines = [];
  for (const paragraph of options.text.replace(/\r\n?/g, '\n').split('\n')) {
    const paragraphLines = wrapParagraph(ctx, paragraph, fontSize, inner.width);
    if (!paragraphLines) return null;
    rawLines.push(...paragraphLines);
  }
  const measured = rawLines.map(text => ({text, ...metrics(ctx, text, fontSize)}));
  const baselineOffsets = [measured[0].ascent];
  for (let i = 1; i < measured.length; i++) {
    // Never overlap actual glyph extents, even with a tight requested line height.
    baselineOffsets.push(baselineOffsets[i - 1] + Math.max(fontSize * options.lineHeight,
      measured[i - 1].descent + measured[i].ascent));
  }
  const height = baselineOffsets.at(-1) + measured.at(-1).descent;
  if (height > inner.height + TEXT_EPS) return null;
  const top = inner.y + (inner.height - height) / 2;
  const lines = measured.map((m, i) => {
    const free = inner.width - m.inkWidth;
    const inkX = inner.x + (options.align === 'center' ? free / 2 : options.align === 'right' ? free : 0);
    const y = top + baselineOffsets[i];
    return {text: m.text, x: inkX + m.left, y,
      bounds: {x: inkX, y: y - m.ascent, width: m.inkWidth, height: m.ascent + m.descent}};
  });
  const x = Math.min(...lines.map(line => line.bounds.x));
  const right = Math.max(...lines.map(line => line.bounds.x + line.bounds.width));
  return {fontSize, font: ctx.font, baseline: 'alphabetic', lines,
    bounds: {x, y: top, width: right - x, height}};
}

/** Fit and center measured text. lineHeight is a font-size multiplier (default 1.25).
 * No shrink is performed unless minFontSize is explicitly provided. */
export function layoutText(ctx, {rect, text, fontFamily, fontSize, minFontSize = fontSize,
  lineHeight = 1.25, padding = 0, align = 'center'}) {
  rectangle(rect);
  if (typeof text !== 'string' || typeof fontFamily !== 'string' || !fontFamily.trim())
    fail('LAYOUT_INVALID_INPUT', 'text and a nonempty fontFamily are required');
  number(fontSize, 'fontSize', true); number(minFontSize, 'minFontSize', true);
  number(lineHeight, 'lineHeight', true);
  if (minFontSize > fontSize) fail('LAYOUT_INVALID_INPUT', 'minFontSize cannot exceed fontSize');
  if (!['left', 'center', 'right'].includes(align)) fail('LAYOUT_INVALID_INPUT', 'invalid text alignment');
  const inner = inset(rect, padding);
  if (inner.width <= 0 || inner.height <= 0) fail('LAYOUT_TEXT_OVERFLOW', 'padding leaves no text area');
  const options = {text, fontFamily, lineHeight, align};
  ctx.save();
  try {
    let result = measureLayout(ctx, options, fontSize, inner);
    if (result) return result;
    result = measureLayout(ctx, options, minFontSize, inner);
    if (!result) fail('LAYOUT_TEXT_OVERFLOW', `text does not fit at minimum ${minFontSize}px; enlarge its container or shorten it`);
    // Bounded fit search; retain only a measured passing candidate.
    let low = minFontSize, high = fontSize;
    for (let i = 0; i < 16 && high - low > .01; i++) {
      const candidate = (low + high) / 2;
      const fitted = measureLayout(ctx, options, candidate, inner);
      if (fitted) {low = candidate; result = fitted;} else high = candidate;
    }
    return result;
  } finally {ctx.restore();}
}

/** Draw background and text from the same rect; canvas state is fully restored. */
export function drawCanvasLabel(ctx, {background, color = '#ffffff', ...options}) {
  ctx.save();
  try {
    const result = layoutText(ctx, options);
    if (background !== undefined) {
      ctx.fillStyle = background;
      ctx.fillRect(options.rect.x, options.rect.y, options.rect.width, options.rect.height);
    }
    ctx.font = result.font; ctx.fillStyle = color;
    ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    for (const line of result.lines) ctx.fillText(line.text, line.x, line.y);
    return result;
  } finally {ctx.restore();}
}

/** Compare the actual draw list in READING order, not a separately copied string. */
export function assertTextContent(expected, rendered) {
  if (typeof expected !== 'string' || !Array.isArray(rendered) || !rendered.every(value => typeof value === 'string'))
    fail('LAYOUT_INVALID_INPUT', 'text audit requires source text and actual rendered strings');
  const normalize = value => value.normalize('NFC').replace(/\s+/gu, '');
  if (normalize(expected) !== normalize(rendered.join('')))
    fail('LAYOUT_TEXT_CONTENT_MISMATCH', 'rendered text is missing, changed, duplicated or in the wrong reading order');
  return true;
}

/** Vertical CJK layout uses actual glyph bounds; overflow is an error, never truncation. */
export function layoutVerticalText(ctx, {rect, text, fontFamily, fontSize, lineHeight = 1.25,
  columnGap = fontSize * .5, columnOrder = 'right-to-left', padding = 0}) {
  rectangle(rect);
  if (typeof text !== 'string' || !fontFamily?.trim() || !['right-to-left', 'left-to-right'].includes(columnOrder))
    fail('LAYOUT_INVALID_INPUT', 'invalid vertical text or column order');
  number(fontSize, 'fontSize', true); number(lineHeight, 'lineHeight', true);
  number(columnGap, 'columnGap');
  if (columnGap < 0) fail('LAYOUT_INVALID_INPUT', 'columnGap cannot be negative');
  const inner = inset(rect, padding);
  if (!text) return {font: `${fontSize}px ${fontFamily}`, columns: [], bounds: {...inner, width: 0, height: 0}};
  ctx.save();
  try {
    ctx.font = `${fontSize}px ${fontFamily}`; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    const columns = [];
    for (const paragraph of text.replace(/\r\n?/g, '\n').split('\n')) {
      let glyphs = [], top = 0;
      for (const glyph of graphemes(paragraph)) {
        const m = metrics(ctx, glyph, fontSize);
        const slot = Math.max(fontSize * lineHeight, m.ascent + m.descent);
        if (slot > inner.height + TEXT_EPS) fail('LAYOUT_TEXT_OVERFLOW', 'one vertical glyph exceeds its container');
        if (top + slot > inner.height + TEXT_EPS) {columns.push(glyphs); glyphs = []; top = 0;}
        glyphs.push({text: glyph, ...m, top, slot}); top += slot;
      }
      columns.push(glyphs);
    }
    const widths = columns.map(glyphs => Math.max(fontSize, ...glyphs.map(g => g.inkWidth)));
    const totalWidth = widths.reduce((a, b) => a + b, 0) + (columns.length - 1) * columnGap;
    if (totalWidth > inner.width + TEXT_EPS) fail('LAYOUT_TEXT_OVERFLOW', 'vertical columns exceed width; expand or split the scene');
    let cursor = columnOrder === 'right-to-left' ? inner.x + inner.width : inner.x;
    const placed = columns.map((glyphs, index) => {
      const left = columnOrder === 'right-to-left' ? cursor - widths[index] : cursor;
      cursor += (columnOrder === 'right-to-left' ? -1 : 1) * (widths[index] + columnGap);
      const rendered = glyphs.map(g => {
        const inkX = left + (widths[index] - g.inkWidth) / 2;
        const y = inner.y + g.top + (g.slot - g.ascent - g.descent) / 2 + g.ascent;
        return {text: g.text, x: inkX + g.left, y,
          bounds: {x: inkX, y: y - g.ascent, width: g.inkWidth, height: g.ascent + g.descent}};
      });
      return {text: glyphs.map(g => g.text).join(''), glyphs: rendered};
    });
    assertTextContent(text, placed.map(column => column.text));
    return {font: ctx.font, columns: placed, bounds: inner};
  } finally {ctx.restore();}
}

export function drawCanvasVerticalText(ctx, {color = '#ffffff', ...options}) {
  const result = layoutVerticalText(ctx, options);
  ctx.save();
  try {
    ctx.font = result.font; ctx.fillStyle = color; ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
    for (const column of result.columns) for (const glyph of column.glyphs) ctx.fillText(glyph.text, glyph.x, glyph.y);
  } finally {ctx.restore();}
  return result;
}

/** Check geometry supplied for ONE actual frame, not pixels or undeclared objects. */
export function assertLayoutFrame(frame) {
  const checkedIds = [];
  try {
  if (!frame || typeof frame !== 'object' || Array.isArray(frame)) fail('LAYOUT_INVALID_INPUT', 'frame must be an object');
  const {viewport, boxes, containments = [], separations = [], anchors = []} = frame;
  if (!viewport) fail('LAYOUT_INVALID_INPUT', 'viewport is required');
  number(viewport.width, 'viewport.width', true); number(viewport.height, 'viewport.height', true);
  if (!Array.isArray(boxes) || !Array.isArray(containments) || !Array.isArray(separations) || !Array.isArray(anchors))
    fail('LAYOUT_INVALID_INPUT', 'boxes, containments, separations and anchors must be arrays');
  const byId = new Map();
  const screen = {x: 0, y: 0, width: viewport.width, height: viewport.height};
  for (const box of boxes) {
    if ('expectedText' in box || 'renderedText' in box) assertTextContent(box.expectedText, box.renderedText);
    rectangle(box, `box ${box?.id ?? '?'}`);
    if (typeof box.id !== 'string' || !box.id.trim() || byId.has(box.id))
      fail('LAYOUT_INVALID_INPUT', 'each box needs a unique nonempty id');
    if (box.visible !== undefined && typeof box.visible !== 'boolean') fail('LAYOUT_INVALID_INPUT', 'visible must be boolean');
    if (box.allowOutside !== undefined && typeof box.allowOutside !== 'boolean') fail('LAYOUT_INVALID_INPUT', 'allowOutside must be boolean');
    if (box.allowOutside && (typeof box.reason !== 'string' || !box.reason.trim()))
      fail('LAYOUT_INVALID_INPUT', `${box.id}: allowOutside requires a reason`);
    byId.set(box.id, box);
    if (box.visible === false) continue;
    checkedIds.push(box.id);
    if (!box.allowOutside && !contains(screen, box)) fail('LAYOUT_OUTSIDE_VIEWPORT', `${box.id} exceeds viewport`);
  }
  const get = id => {
    if (!byId.has(id)) fail('LAYOUT_INVALID_INPUT', `unknown box ${id}`);
    return byId.get(id);
  };
  for (const constraint of containments) {
    if (!constraint || typeof constraint !== 'object') fail('LAYOUT_INVALID_INPUT', 'containment must be an object');
    const child = get(constraint.child), parent = get(constraint.parent);
    const inner = inset(parent, constraint.padding);
    if (child.visible === false || parent.visible === false) continue;
    // An intentional screen entrance is NOT permission to detach from its parent.
    if (inner.width < 0 || inner.height < 0 || !contains(inner, child))
      fail('LAYOUT_CONTAINMENT', `${child.id} exceeds ${parent.id} padded bounds`);
  }
  for (const pair of separations) {
    if (!pair || typeof pair !== 'object') fail('LAYOUT_INVALID_INPUT', 'separation must be an object');
    const a = get(pair.a), b = get(pair.b);
    if (a.visible === false || b.visible === false) continue;
    const overlapX = Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x);
    const overlapY = Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y);
    if (overlapX > EPS && overlapY > EPS) fail('LAYOUT_OVERLAP', `${a.id} overlaps ${b.id}`);
  }
  for (const constraint of anchors) {
    if (!constraint || typeof constraint !== 'object') fail('LAYOUT_INVALID_INPUT', 'anchor constraint must be an object');
    const child = get(constraint.child), parent = get(constraint.parent);
    const expected = anchorBox(parent, {width: child.width, height: child.height}, constraint);
    // Resolve IDs and validate options before excluding an invisible relationship.
    if (child.visible === false || parent.visible === false) continue;
    if (Math.abs(expected.x - child.x) > EPS || Math.abs(expected.y - child.y) > EPS)
      fail('LAYOUT_ANCHOR_MISMATCH', `${child.id} is not at its declared anchor in ${parent.id}; expected (${expected.x}, ${expected.y}), got (${child.x}, ${child.y})`);
  }
  return {ok: true, checkedIds, coverage: 'declared-only', errors: []};
  } catch (error) {
    if (error instanceof LayoutError) error.report.checkedIds = [...checkedIds];
    throw error;
  }
}
