// Several visual stages may share one continuous narration. Cue frames come
// from measured media, not a word-count estimate. This helper draws nothing.
export function resolveVisualPhase(scene, frame, phases) {
  const fail = (message) => {throw new Error(`INVALID_VISUAL_PHASE: ${message}`);};
  const total = scene?.durationInFrames;
  if (!Number.isSafeInteger(total) || total < 1 || !Number.isSafeInteger(frame) || frame < 0 || frame >= total) fail('Use a frame inside the prepared scene.');
  if (!Array.isArray(phases) || !phases.length) fail('Provide at least one visual phase.');
  const ids = new Set();
  const starts = phases.map((phase, index) => {
    if (!phase || typeof phase.id !== 'string' || !/^[a-z][a-z0-9_-]{0,63}$/.test(phase.id) || ids.has(phase.id)) fail('Phase IDs must be valid and unique.');
    ids.add(phase.id);
    if (index === 0) {
      if (phase.fromCue !== undefined) fail('The first phase starts at scene frame zero.');
      return 0;
    }
    if (typeof phase.fromCue !== 'string' || !Object.hasOwn(scene.cueFrames ?? {}, phase.fromCue)) fail(`Missing cue for phase ${phase.id}.`);
    const start = scene.cueFrames[phase.fromCue];
    if (!Number.isSafeInteger(start) || start < 1 || start >= total) fail(`Cue for ${phase.id} is outside the scene.`);
    return start;
  });
  for (let i = 1; i < starts.length; i++) if (starts[i] <= starts[i - 1]) fail('Phase cues must be strictly increasing.');
  let index = starts.length - 1;
  while (starts[index] > frame) index--;
  const from = starts[index];
  const durationInFrames = (starts[index + 1] ?? total) - from;
  return {phase: phases[index], index, from, frame: frame - from, durationInFrames, progress: durationInFrames === 1 ? 1 : (frame - from) / (durationInFrames - 1)};
}
