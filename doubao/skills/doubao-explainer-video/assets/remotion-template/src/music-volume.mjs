const clamp = (value) => Math.max(0, Math.min(1, value));

// Uses the full playback timeline, not a frame counter that restarts each loop.
export function musicVolume(frame, music) {
  if (frame < 0 || frame >= music.playbackFrames) return 0;
  const enter = music.fadeInFrames ? clamp(frame / music.fadeInFrames) : 1;
  const exit = music.fadeOutFrames ? clamp((music.playbackFrames - 1 - frame) / music.fadeOutFrames) : 1;
  return music.volume * Math.min(enter, exit);
}
