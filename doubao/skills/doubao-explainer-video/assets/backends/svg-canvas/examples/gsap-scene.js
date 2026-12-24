// GSAP controls numeric state; native Canvas draws that state at an explicit time.
export async function setup({canvas, width, height, fps, frames, loadOptional}) {
  const loaded = await loadOptional('gsap');
  const gsap = loaded.gsap ?? loaded.default?.gsap ?? loaded.default;
  if (typeof gsap?.timeline !== 'function') throw new Error('[GSAP_API_MISMATCH] The selected GSAP module must export gsap.timeline().');
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Canvas 2D is unavailable.');
  const state = {progress: 0, radius: 16};
  const duration = Math.max(1, frames - 1) / fps;
  const timeline = gsap.timeline({paused: true});
  timeline.to(state, {progress: 1, duration, ease: 'power2.inOut'}, 0);
  timeline.to(state, {radius: 30, duration: duration * 0.5, ease: 'sine.inOut'}, 0);
  timeline.to(state, {radius: 16, duration: duration * 0.5, ease: 'sine.inOut'}, duration * 0.5);
  return {
    renderFrame(frame) {
      // Absolute seeking also restores earlier states after later frames.
      timeline.totalTime(frames === 1 ? duration : frame / fps, true);
      context.setTransform(width / 640, 0, 0, height / 360, 0, 0);
      context.fillStyle = '#141f2c'; context.fillRect(0, 0, 640, 360);
      context.fillStyle = '#edf3ff'; context.font = '24px sans-serif';
      context.fillText('A transfer eases into its result', 36, 48);
      context.fillStyle = '#9cabbd'; context.font = '13px sans-serif';
      context.fillText('Paused GSAP timeline + native Canvas', 36, 77);
      context.strokeStyle = '#384b63'; context.lineWidth = 4;
      context.beginPath(); context.moveTo(90, 200); context.lineTo(550, 200); context.stroke();
      const x = 90 + state.progress * 460;
      context.strokeStyle = '#65dbc3'; context.beginPath(); context.moveTo(90, 200); context.lineTo(x, 200); context.stroke();
      context.fillStyle = '#65dbc3'; context.beginPath(); context.arc(x, 200, state.radius, 0, Math.PI * 2); context.fill();
      context.fillStyle = '#dce9fa'; context.font = '15px sans-serif';
      context.fillText(`frame ${frame} · ${(state.progress * 100).toFixed(1)}%`, 36, 326);
    },
    diagnostics() {return {engine: 'gsap', timelineTime: timeline.totalTime(), progress: state.progress};},
    dispose() {timeline.kill();},
  };
}
