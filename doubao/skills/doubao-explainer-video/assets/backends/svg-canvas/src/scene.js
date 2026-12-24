// Native Canvas background + editable SVG labels. No React or Remotion.
export async function setup({canvas, width, height, fps, frames}) {
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Canvas 2D is unavailable.');
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 640 360');
  Object.assign(svg.style, {position: 'absolute', inset: '0', width: '100%', height: '100%', pointerEvents: 'none'});
  svg.innerHTML = '<g font-family="sans-serif" fill="#eef5ff"><text x="36" y="48" font-size="24">A signal moves through a system</text><text x="36" y="77" font-size="13" fill="#9cabbd">Native SVG + Canvas · internal silent smoke</text><text id="stage-label" x="36" y="326" font-size="17"></text><text id="time-label" x="604" y="326" font-size="13" fill="#9cabbd" text-anchor="end"></text></g>';
  canvas.parentElement.append(svg);
  const label = svg.querySelector('#stage-label');
  const time = svg.querySelector('#time-label');
  const nodes = [{x: 112, name: 'Input'}, {x: 320, name: 'Process'}, {x: 528, name: 'Result'}];
  return {
    renderFrame(frame) {
      const progress = frames === 1 ? 1 : frame / (frames - 1);
      const x = 112 + 416 * progress;
      context.setTransform(width / 640, 0, 0, height / 360, 0, 0);
      context.fillStyle = '#0d1725'; context.fillRect(0, 0, 640, 360);
      context.strokeStyle = '#344156'; context.lineWidth = 3;
      context.beginPath(); context.moveTo(112, 190); context.lineTo(528, 190); context.stroke();
      context.strokeStyle = '#65dbc3'; context.lineWidth = 5;
      context.beginPath(); context.moveTo(112, 190); context.lineTo(x, 190); context.stroke();
      for (const node of nodes) {
        const active = x >= node.x;
        context.fillStyle = active ? '#65dbc3' : '#1d2b40';
        context.strokeStyle = active ? '#65dbc3' : '#6c7b90';
        context.beginPath(); context.arc(node.x, 190, 24, 0, Math.PI * 2); context.fill(); context.stroke();
        context.fillStyle = '#dce9fa'; context.font = '16px sans-serif'; context.textAlign = 'center';
        context.fillText(node.name, node.x, 247);
      }
      context.fillStyle = '#fff4b0'; context.beginPath(); context.arc(x, 190, 8, 0, Math.PI * 2); context.fill();
      label.textContent = progress < 0.5 ? 'The same signal approaches processing.' : progress < 1 ? 'Processing carries the signal toward a result.' : 'The result is reached.';
      time.textContent = `${(frame / fps).toFixed(2)} s · frame ${frame}`;
    },
    dispose() {svg.remove();},
  };
}
