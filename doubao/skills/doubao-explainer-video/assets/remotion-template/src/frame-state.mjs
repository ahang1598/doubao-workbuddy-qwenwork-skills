const clamp = (value) => Math.max(0, Math.min(1, value));
const ease = (value) => 1 - Math.pow(1 - clamp(value), 3);

// Scene fades use only explicit lead/tail buffers. Every content frame remains
// fully visible, including a one-frame scene or a cue on the last content frame.
export function sceneOpacity(frame, scene) {
  if (frame < 0 || frame >= scene.durationInFrames) return 0;
  if (frame < scene.leadFrames) return ease(frame / Math.max(1, scene.leadFrames));
  const contentEnd = scene.leadFrames + scene.contentFrames;
  if (frame >= contentEnd && scene.tailFrames > 0) {
    return clamp((scene.durationInFrames - 1 - frame) / scene.tailFrames);
  }
  return 1;
}

// End is exclusive. Compress animation to the remaining renderable content
// frames; a single available frame shows the completed state immediately.
export function contentProgress(frame, scene, requestedStart, preferredFrames) {
  const end = scene.leadFrames + scene.contentFrames;
  const start = Math.min(end - 1, Math.max(scene.leadFrames, Math.round(requestedStart)));
  if (frame < start) return 0;
  const available = end - start;
  if (available <= 1) return 1;
  const duration = Math.min(Math.max(1, preferredFrames), available - 1);
  return clamp((frame - start) / duration);
}

export function contentReveal(frame, scene, requestedStart, preferredFrames) {
  return ease(contentProgress(frame, scene, requestedStart, preferredFrames));
}
