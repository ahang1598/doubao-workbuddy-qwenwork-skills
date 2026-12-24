import {frame, clamp, phase, easeOut, smooth, hash, mix, label, grain, roughLine, cubicPoints, sectionTag} from './core.mjs';

const INK = '#29322d';

function wash(ctx, cx, cy, rx, ry, color, seed) {
  ctx.save(); ctx.fillStyle = color;
  for (let layer = 0; layer < 3; layer++) {
    ctx.globalAlpha = layer === 0 ? 0.42 : 0.12;
    ctx.beginPath();
    for (let i = 0; i <= 64; i++) {
      const a = i / 64 * Math.PI * 2;
      const wobble = 1 + 0.025 * Math.sin(a * 5 + seed) + 0.013 * Math.cos(a * 9 + seed * 4);
      const x = cx + Math.cos(a) * (rx + layer * 8) * wobble;
      const y = cy + Math.sin(a) * (ry + layer * 5) * wobble;
      if (!i) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.closePath(); ctx.fill();
  }
  ctx.restore();
}

function paper(ctx) {
  ctx.fillStyle = '#f5f3e9'; ctx.fillRect(0, 0, 1920, 1080);
  const light = ctx.createRadialGradient(880, 420, 50, 880, 420, 1240);
  light.addColorStop(0, '#fffdf5'); light.addColorStop(0.7, '#f7f4e9'); light.addColorStop(1, '#e5e1d5');
  ctx.fillStyle = light; ctx.fillRect(0, 0, 1920, 1080);
  grain(ctx, '#574f3c', 4200, 0.06, 8);
  ctx.save(); ctx.globalAlpha = 0.035; ctx.strokeStyle = '#6b685a'; ctx.lineWidth = 1;
  for (let i = 0; i < 23; i++) {ctx.beginPath(); ctx.moveTo(0, i * 47 + 3); ctx.lineTo(1920, i * 47 + 1); ctx.stroke();}
  ctx.restore();
}

function sketchSequence(ctx, paths, progress, color = INK, width = 8) {
  let endpoint = null;
  paths.forEach((points, i) => {
    const part = clamp(progress * paths.length - i);
    const p = roughLine(ctx, points, {progress: part, color, width, seed: i + 35});
    if (p && part > 0) endpoint = p;
  });
  return endpoint;
}

function laptop(ctx, progress) {
  const outer = [[285, 357], [697, 361], [707, 652], [279, 650], [285, 357]];
  const inner = [[311, 385], [672, 387], [677, 619], [306, 617], [311, 385]];
  const base = [[275, 674], [718, 675], [753, 720], [244, 717], [275, 674]];
  ctx.save();
  const fill = smooth(phase(progress, 0.12, 0.35));
  ctx.globalAlpha = fill;
  ctx.fillStyle = '#d8e5f6'; ctx.beginPath(); outer.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#f2f4e7'; ctx.beginPath(); inner.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#c3d6e8'; ctx.beginPath(); base.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.fill();
  ctx.restore();
  let endpoint = sketchSequence(ctx, [outer, inner, base, [[254, 731], [747, 735]], [[432, 676], [561, 677], [575, 689], [420, 688]]], phase(progress, 0, 0.63));
  const code = phase(progress, 0.63, 0.3);
  const brackets = [[[415, 444], [359, 498], [417, 549]], [[584, 444], [636, 498], [582, 551]], [[532, 424], [474, 573]]];
  const codeTip = sketchSequence(ctx, brackets, code, '#4c86bd', 13);
  if (code > 0) endpoint = codeTip;
  if (progress > 0.92) {
    ctx.save(); ctx.globalAlpha = phase(progress, 0.92, 0.08) * 0.6;
    roughLine(ctx, [[334, 596], [427, 596]], {color: '#e9906a', width: 5});
    const accentTip = roughLine(ctx, [[446, 596], [493, 596]], {color: '#82a68c', width: 5, progress: phase(progress, 0.93, 0.07)});
    if (accentTip) endpoint = accentTip; ctx.restore();
  }
  return endpoint;
}

function clapper(ctx, progress, time) {
  const body = [[1190, 458], [1628, 457], [1634, 724], [1184, 719], [1190, 458]];
  const fill = smooth(phase(progress, 0.1, 0.3));
  ctx.save(); ctx.globalAlpha = fill; ctx.fillStyle = '#e0efcf';
  ctx.beginPath(); body.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.fill(); ctx.restore();
  let endpoint = sketchSequence(ctx, [body, [[1208, 479], [1608, 479]], [[1208, 698], [1609, 703]]], phase(progress, 0, 0.6));
  // A real hinged lid closes once after drawing; it keeps its hinge on the body.
  let angle = -0.14;
  if (time >= 1.7 && time < 1.95) angle = -0.14 - 0.14 * smooth(phase(time, 1.7, 0.25));
  else if (time >= 1.95 && time < 2.2) angle = -0.28 * (1 - easeOut(phase(time, 1.95, 0.25)));
  else if (time >= 2.2 && time < 2.4) angle = 0;
  else if (time >= 2.4 && time < 2.7) angle = -0.14 * smooth(phase(time, 2.4, 0.3));
  ctx.save(); ctx.translate(1190, 458); ctx.rotate(angle);
  ctx.globalAlpha *= smooth(phase(progress, 0.15, 0.4));
  ctx.fillStyle = '#edf3df'; ctx.fillRect(0, -66, 440, 66);
  ctx.save(); ctx.beginPath(); ctx.rect(3, -61, 434, 58); ctx.clip();
  for (let i = 0; i < 5; i++) {
    const x = 35 + i * 89;
    ctx.fillStyle = i % 2 ? '#d2e7bd' : '#4b594a';
    ctx.beginPath(); ctx.moveTo(x, -61); ctx.lineTo(x + 39, -61); ctx.lineTo(x + 76, -4); ctx.lineTo(x + 38, -4); ctx.closePath(); ctx.fill();
  }
  ctx.restore();
  roughLine(ctx, [[0, 0], [0, -65], [438, -64], [440, 0], [0, 0]], {color: INK, width: 8});
  ctx.restore();
  const playProgress = phase(progress, 0.57, 0.35);
  const play = [[1357, 526], [1499, 592], [1352, 660], [1357, 526]];
  ctx.save(); ctx.globalAlpha = smooth(playProgress) * 0.18; ctx.fillStyle = '#42945b';
  ctx.beginPath(); play.forEach((p, i) => i ? ctx.lineTo(...p) : ctx.moveTo(...p)); ctx.closePath(); ctx.fill(); ctx.restore();
  const tip = sketchSequence(ctx, [play], playProgress, '#3e935a', 11);
  if (playProgress > 0 && playProgress < 1) endpoint = tip;
  return endpoint;
}

function pen(ctx, x, y, alpha = 1) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(-0.55); ctx.globalAlpha *= alpha;
  ctx.shadowColor = 'rgba(39,39,25,.18)'; ctx.shadowBlur = 14; ctx.shadowOffsetX = 10; ctx.shadowOffsetY = 10;
  ctx.fillStyle = '#d5b082'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-22, -69); ctx.lineTo(21, -69); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#27302e'; ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-6, -20); ctx.lineTo(6, -20); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#ef7959'; ctx.fillRect(-22, -190, 43, 126);
  ctx.fillStyle = '#303838'; ctx.fillRect(-22, -276, 43, 91);
  ctx.fillStyle = '#4b5652'; ctx.fillRect(-18, -278, 10, 92);
  ctx.fillStyle = '#ffb38c'; ctx.fillRect(-15, -190, 7, 118);
  ctx.shadowBlur = 0; ctx.shadowOffsetX = 0; ctx.shadowOffsetY = 0;
  ctx.strokeStyle = '#28302e'; ctx.lineWidth = 3;
  ctx.strokeRect(-22, -276, 43, 211); ctx.restore();
}

function sparkle(ctx, x, y, scale, color) {
  roughLine(ctx, [[x, y - 19 * scale], [x, y + 19 * scale]], {color, width: 4});
  roughLine(ctx, [[x - 19 * scale, y], [x + 19 * scale, y]], {color, width: 4});
  roughLine(ctx, [[x - 10 * scale, y - 10 * scale], [x + 10 * scale, y + 10 * scale]], {color, width: 2});
}

/** Three-second completed hand-drawn example: laptop → arrow → clapper, followed by a clap. */
export function drawHanddrawnStory(ctx, options = {}) {
  frame(ctx, options, ({time, fontFamily}) => {
    paper(ctx);
    sectionTag(ctx, options.number ?? '01', options.eyebrow ?? '手绘叙事 · 把过程讲清楚', {fontFamily, dark: true, accent: '#df7755'});
    label(ctx, options.headline ?? '几行代码，一段好故事。', 960, 247, {fontFamily, size: 86, weight: 700, stroke: 1.5, color: INK, align: 'center'});
    const underline = cubicPoints([736, 273], [936, 259], [1180, 276], [1416, 264]);
    roughLine(ctx, underline, {color: '#e39570', width: 5, progress: easeOut(phase(time, 0, 0.65))});
    wash(ctx, 495, 554, 330, 280, '#b3d2f8', 9);
    wash(ctx, 1416, 555, 334, 284, '#b4e0b9', 8);
    // Subtle pigment hatching sits under the black outline, never instead of an icon.
    ctx.save(); ctx.globalAlpha = 0.08;
    for (let i = 0; i < 28; i++) {
      const y = 329 + i * 16;
      const width = 470 * Math.sqrt(Math.max(0, 1 - Math.pow((y - 552) / 250, 2)));
      roughLine(ctx, [[495 - width / 2, y], [495 + width / 2, y + 4]], {color: '#5679a4', width: 1.5, seed: i});
    }
    ctx.restore();
    const lp = phase(time, 0.03, 0.64);
    const laptopTip = laptop(ctx, lp);
    const arrowPoints = cubicPoints([808, 527], [901, 458], [1026, 466], [1100, 524]);
    const arrowProgress = smooth(phase(time, 0.66, 0.4));
    const arrowTip = roughLine(ctx, arrowPoints, {progress: arrowProgress, width: 9});
    if (arrowProgress > 0.96) roughLine(ctx, [[1066, 484], [1105, 528], [1050, 546]], {width: 9});
    ctx.save(); ctx.translate(955, 437); ctx.rotate(-0.025);
    label(ctx, options.arrowLabel ?? '让创意发生', 0, 0, {fontFamily, size: 31, color: '#687165', align: 'center', alpha: arrowProgress}); ctx.restore();
    const cp = easeOut(phase(time, 1.02, 0.87));
    const clapperTip = clapper(ctx, cp, time);
    const textProgress = smooth(phase(time, 0.46, 0.38));
    ctx.save(); ctx.translate(494, 867); ctx.rotate(-0.035);
    label(ctx, options.fromLabel ?? '代码', 0, 0, {fontFamily, size: 78, weight: 500, stroke: 1.1, color: INK, align: 'center', alpha: textProgress}); ctx.restore();
    ctx.save(); ctx.translate(1410, 867); ctx.rotate(0.025);
    label(ctx, options.toLabel ?? '视频', 0, 0, {fontFamily, size: 78, weight: 500, stroke: 1.1, color: INK, align: 'center', alpha: smooth(phase(time, 1.52, 0.36))}); ctx.restore();
    const finish = smooth(phase(time, 1.68, 0.35));
    ctx.save(); ctx.globalAlpha = finish;
    sparkle(ctx, 1717, 347, 1 + Math.sin(time * 4) * 0.08, '#c69351');
    sparkle(ctx, 1110, 757, 0.55, '#df8362');
    roughLine(ctx, cubicPoints([365, 898], [439, 909], [536, 914], [628, 899]), {color: '#d77555', width: 4});
    roughLine(ctx, cubicPoints([1282, 899], [1361, 912], [1488, 909], [1550, 895]), {color: '#6c9b76', width: 4});
    ctx.restore();
    label(ctx, options.footer ?? '把抽象的想法，变成看得懂的画面。', 960, 996, {fontFamily, size: 29, color: '#7d8074', align: 'center', alpha: smooth(phase(time, 1.92, 0.35))});
    let tip = time < 0.66 ? laptopTip : time < 1.02 ? arrowTip : clapperTip;
    if (tip && time < 2.15) {
      const fly = phase(time, 1.86, 0.29);
      pen(ctx, tip[0] + fly * 160, tip[1] - fly * 110, 1 - smooth(fly));
    }
  });
}
