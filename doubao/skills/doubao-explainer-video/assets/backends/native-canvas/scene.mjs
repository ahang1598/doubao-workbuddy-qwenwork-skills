// Editable, deterministic drawing function: the frame index is the only clock.
// The runner registers the bundled font as CodeVideo before invoking this.
export function drawFrame(ctx, {width, height, frame, frames}) {
  const sx = width / 640;
  const sy = height / 360;
  const progress = frames === 1 ? 1 : frame / (frames - 1);
  ctx.save();
  ctx.scale(sx, sy);
  ctx.fillStyle = '#f5f2ea';
  ctx.fillRect(0, 0, 640, 360);
  ctx.fillStyle = '#182b40';
  ctx.font = '28px CodeVideo';
  ctx.fillText('用帧号驱动画面', 40, 60);
  ctx.font = '15px CodeVideo';
  ctx.fillStyle = '#526170';
  ctx.fillText('同一个帧号，得到同一个画面', 40, 92);
  ctx.strokeStyle = '#bdc5cb';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(64, 125);
  ctx.lineTo(64, 272);
  ctx.lineTo(580, 272);
  ctx.stroke();
  const point = (t) => ({x: 64 + 516 * t, y: 260 - 118 * (1 - Math.exp(-4 * t))});
  ctx.strokeStyle = '#177b94';
  ctx.lineWidth = 5;
  ctx.lineCap = 'round';
  ctx.beginPath();
  const first = point(0);
  ctx.moveTo(first.x, first.y);
  const samples = Math.max(1, Math.ceil(180 * progress));
  for (let i = 1; i <= samples; i++) {
    const p = point(progress * i / samples);
    ctx.lineTo(p.x, p.y);
  }
  ctx.stroke();
  const current = point(progress);
  ctx.fillStyle = '#d58425';
  ctx.beginPath();
  ctx.arc(current.x, current.y, 8, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = '#526170';
  ctx.font = '15px CodeVideo';
  ctx.fillText('时间', 548, 300);
  ctx.fillText('内部无声演示 · 示意曲线', 40, 336);
  ctx.textAlign = 'right';
  ctx.fillText(`${frame + 1} / ${frames}`, 600, 336);
  ctx.restore();
}
