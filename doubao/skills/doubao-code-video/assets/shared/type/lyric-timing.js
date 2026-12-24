// Absolute-time lyric states. Timing evidence and visual layout belong to the project.
export function compileLyric(row) {
  const finite = Number.isFinite;
  if (!row || typeof row.id !== 'string' || !row.id || !['word', 'phrase'].includes(row.timing) ||
      !finite(row.start) || !finite(row.end) || row.start < 0 || row.end <= row.start ||
      !Array.isArray(row.words) || !row.words.length) {
    throw new TypeError('A word- or phrase-timed line with id and a valid display window is required');
  }
  let previousEnd = row.start;
  const ids = new Set();
  const units = row.words.map((w, i) => {
    const id = w.id ?? `${row.id}:${i}`;
    if (typeof id !== 'string' || !id || ids.has(id) || typeof w.text !== 'string' ||
        !w.text.length || !finite(w.start) || !finite(w.end) ||
        w.start < previousEnd || w.end <= w.start || w.end > row.end) {
      throw new RangeError('Invalid, overlapping or out-of-window vocal unit');
    }
    previousEnd = w.end;
    ids.add(id);
    return {id, text:w.text, start:w.start, end:w.end};
  });
  const from = row.start, to = row.end;
  return t => {
    if (!finite(t)) throw new TypeError('Finite render time required');
    return {
      visible:t >= from && t < to,
      units:units.map(u => ({...u,
        phase:t < u.start ? 'upcoming' : t < u.end ? 'current' : 'sung',
        progress:Math.max(0, Math.min(1, (t-u.start)/(u.end-u.start))),
        age:t-u.start
      }))
    };
  };
}
