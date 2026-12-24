/** Bounded, lossless caption layout. Budgets are not loaded-font measurements. */
const plain = text => text.normalize('NFC').replace(/\s+/gu, '');
const closing = new Set([...'，。！？；：、）》】」』”’…,.!?;:%)]}']);
const opening = new Set([...'（《【「『“‘([{']);
const wide = character => {
  const cp = character.codePointAt(0);
  return (cp >= 0x2E80 && cp <= 0xA4CF) || (cp >= 0xAC00 && cp <= 0xD7A3)
    || (cp >= 0xF900 && cp <= 0xFAFF) || (cp >= 0xFE30 && cp <= 0xFE6F)
    || (cp >= 0xFF01 && cp <= 0xFF60) || (cp >= 0x20000 && cp <= 0x323AF);
};
export function presentationText(text) {
  const characters = [...text.normalize('NFC').replace(/\s+/gu, ' ').trim()];
  return characters.filter((c, i) => c !== ' ' || !(i > 0 && i + 1 < characters.length
    && wide(characters[i - 1]) && wide(characters[i + 1]))).join('');
}
export function prepareCaptions(text, duration, captions, {independent = false} = {}) {
  if (typeof text !== 'string' || !plain(text)) throw new Error('INVALID_CAPTIONS: provide complete nonempty text.');
  if (!Number.isFinite(duration) || duration <= 0) throw new Error('CAPTION_TIME_OUT_OF_RANGE: positive finite duration required.');
  if (captions == null) {
    if (independent) throw new Error('CAPTION_TIMING_REQUIRED: author explicit video-time intervals.');
    if ([...plain(text)].length > 42) throw new Error('CAPTION_TIMING_REQUIRED: generate measured sentence audio or import real intervals.');
    captions = [{text, startSec: 0, endSec: duration, timingSource: 'track'}];
  }
  if (!Array.isArray(captions) || !captions.length) throw new Error('INVALID_CAPTIONS: provide nonempty intervals.');
  let previous = 0;
  const result = [];
  for (const item of captions) {
    if (!item || Object.keys(item).sort().join(',') !== 'endSec,startSec,text,timingSource'
      || typeof item.text !== 'string' || !plain(item.text)) throw new Error('INVALID_CAPTIONS: unsupported or missing caption fields.');
    if ([...plain(item.text)].length > 42) throw new Error('CAPTION_TOO_LONG: split rather than crop.');
    if (!Number.isFinite(item.startSec) || !Number.isFinite(item.endSec)
      || item.startSec < 0 || item.startSec < previous - 1e-9 || !(item.startSec < item.endSec && item.endSec <= duration + 1e-9))
      throw new Error('CAPTION_TIME_OUT_OF_RANGE: captions must be inside the track and nonoverlapping.');
    const allowed = independent ? ['authored', 'listening', 'timestamps'] : ['listening', 'timestamps', 'track', 'sentence-audio'];
    if (!allowed.includes(item.timingSource)) throw new Error('INVALID_CAPTION_SOURCE');
    if (item.timingSource === 'track' && (captions.length !== 1 || item.startSec !== 0 || Math.abs(item.endSec - duration) > 1e-9))
      throw new Error('INVALID_CAPTION_SOURCE: track timing covers only a complete short track.');
    previous = item.endSec;
    result.push({...item, text: presentationText(item.text)});
  }
  if (plain(result.map(item => item.text).join('')) !== plain(text)) throw new Error('CAPTION_TEXT_MISMATCH: preserve all current text in order.');
  return result;
}
export function frameBoundary(seconds, fps) {
  if (!Number.isFinite(seconds) || seconds < 0 || !Number.isFinite(fps) || fps <= 0)
    throw new Error('CAPTION_TIME_OUT_OF_RANGE: finite nonnegative seconds and positive fps required.');
  const value = seconds * fps;
  return Math.ceil(value - Math.min(1e-7, 1e-9 * Math.max(1, Math.abs(value))));
}
const segmenter = new Intl.Segmenter('und', {granularity: 'grapheme'});
const units = cluster => cluster === ' ' ? .35 : [...cluster].some(c => c.codePointAt(0) >= 0x1F000) ? 2 : 1;
export function layoutCaption(text, video) {
  if (typeof text !== 'string' || !plain(text)) throw new Error('INVALID_CAPTIONS: nonempty layout text required.');
  const {width, height} = video;
  if (![width, height].every(n => Number.isFinite(n) && n > 0)) throw new Error('INVALID_CAPTION_LAYOUT: positive finite dimensions required.');
  const portrait = height > width;
  const scale = portrait || width === height ? width / 1080 : Math.min(width / 1920, height / 1080);
  const fontSize = Math.max(12, (portrait ? 54 : 52) * scale);
  const marginX = width * .05, marginBottom = height * .06;
  const maxLines = portrait ? 3 : 2;
  // One em is reserved for outline, font overhang and renderer rounding.
  const capacity = (width - 2 * marginX - fontSize) / fontSize;
  const content = presentationText(text);
  let clusters = [...segmenter.segment(content)].map(item => item.segment);
  const lines = [];
  while (clusters.length) {
    let consumed = 0, budget = 0;
    while (consumed < clusters.length && budget + units(clusters[consumed]) <= capacity + 1e-9) {
      budget += units(clusters[consumed]);
      consumed++;
    }
    if (!consumed) throw new Error('CAPTION_LAYOUT_OVERFLOW: enlarge area or split at a real timing boundary.');
    if (consumed < clusters.length) {
      const spaces = Array.from({length: consumed}, (_, i) => i + 1).filter(i => clusters[i - 1] === ' ');
      if (spaces.length && spaces.at(-1) >= consumed / 2) consumed = spaces.at(-1);
      while (consumed > 1 && (closing.has([...clusters[consumed]][0]) || opening.has([...clusters[consumed - 1]].at(-1)))) consumed--;
    }
    const line = clusters.slice(0, consumed).join('').trim();
    if (line) lines.push(line);
    clusters = clusters.slice(consumed);
    while (clusters[0] === ' ') clusters.shift();
  }
  if (lines.length > maxLines || lines.length * fontSize * 1.35 > height - 2 * marginBottom)
    throw new Error('CAPTION_LAYOUT_OVERFLOW: split at measured sentence boundaries; never crop or shrink indefinitely.');
  if (plain(lines.join('')) !== plain(content)) throw new Error('CAPTION_TEXT_MISMATCH: layout changed visible text.');
  return {text: content, lines, fontSize, lineHeight: 1.35, marginX, marginBottom, maxLines};
}
export function captionAt(captions, frame) {
  return captions?.find(item => frame >= item.startFrame && frame < item.endFrame) ?? null;
}
