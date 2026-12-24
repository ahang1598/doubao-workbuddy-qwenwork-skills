import {frame, easeOut, phase, hash, label, measure, grain, sectionTag, vignette} from './core.mjs';

function skyline(ctx, time) {
  const horizon = 781;
  for (let layer = 0; layer < 2; layer++) {
    ctx.save(); ctx.fillStyle = layer ? '#09091b' : '#1b1230';
    for (let i = 0; i < 27; i++) {
      const x = i * 80 - 40;
      if (x > 650 && x < 1235) continue;
      const w = 44 + hash(i * 4 + layer * 70) * 46;
      const h = 65 + hash(i * 17 + layer * 40) * 160;
      const y = horizon - h + layer * 36;
      ctx.fillRect(x, y, w, h);
      ctx.fillStyle = layer ? '#69377b' : '#704273';
      for (let row = 0; row < h / 17 - 1; row++) for (let col = 0; col < w / 13 - 1; col++) {
        if (hash(i * 405 + row * 49 + col) < 0.65) continue;
        ctx.globalAlpha = 0.35 + 0.15 * Math.sin(time * 2 + i + row);
        ctx.fillRect(x + 8 + col * 13, y + 12 + row * 17, 4, 5);
      }
      ctx.globalAlpha = 1; ctx.fillStyle = layer ? '#09091b' : '#1b1230';
    }
    ctx.restore();
  }
}

function sunset(ctx, time) {
  const x = 960, y = 817 - easeOut(phase(time, 0, 0.7)) * 15, r = 254;
  const halo = ctx.createRadialGradient(x, y - 60, 20, x, y - 60, 520);
  halo.addColorStop(0, 'rgba(239,52,173,.28)'); halo.addColorStop(0.5, 'rgba(171,27,125,.14)'); halo.addColorStop(1, 'rgba(130,17,130,0)');
  ctx.fillStyle = halo; ctx.fillRect(350, 255, 1220, 770);
  const g = ctx.createLinearGradient(0, y - r, 0, y + 30);
  g.addColorStop(0, '#ffdf86'); g.addColorStop(0.35, '#ffb566'); g.addColorStop(0.7, '#f66b8d'); g.addColorStop(1, '#e944bf');
  ctx.save(); ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.clip(); ctx.fillStyle = g;
  ctx.fillRect(x - r, y - r, r * 2, 96);
  for (let i = 0; i < 11; i++) {
    const yy = y - r + 104 + i * 18;
    ctx.fillRect(x - r, yy, r * 2, Math.max(5, 14 - i * 0.6));
  }
  ctx.restore();
}

function floorGrid(ctx, time) {
  const horizon = 781;
  const floor = ctx.createLinearGradient(0, horizon, 0, 1080);
  floor.addColorStop(0, '#19102d'); floor.addColorStop(0.5, '#160a24'); floor.addColorStop(1, '#190a21');
  ctx.fillStyle = floor; ctx.fillRect(0, horizon, 1920, 1080 - horizon);
  ctx.save(); ctx.strokeStyle = '#b2249b'; ctx.shadowColor = '#ed30cd'; ctx.shadowBlur = 8;
  for (let i = -12; i <= 12; i++) {
    ctx.globalAlpha = 0.45; ctx.lineWidth = Math.abs(i) % 3 === 0 ? 2.0 : 1.3;
    ctx.beginPath(); ctx.moveTo(960 + i * 13, horizon); ctx.lineTo(960 + i * 220, 1120); ctx.stroke();
  }
  for (let i = 0; i < 16; i++) {
    const z = (i / 16 + time * 0.13) % 1;
    const y = horizon + z * z * 360;
    ctx.globalAlpha = 0.16 + z * 0.66; ctx.lineWidth = 1 + z * 1.5;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1920, y); ctx.stroke();
  }
  ctx.globalAlpha = 0.95; ctx.strokeStyle = '#f14ebf'; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.moveTo(0, horizon); ctx.lineTo(1920, horizon); ctx.stroke();
  ctx.restore();
}

function chromeTitle(ctx, text, x, y, size, fontFamily, time, alpha) {
  const w = measure(ctx, text, size, fontFamily);
  const style = {fontFamily, size, weight: 900, align: 'center', stroke: 5, alpha};
  ctx.save();
  // Extruded shadow and luminous separation support the large letters, then a crisp front face.
  for (let i = 12; i > 0; i -= 2) label(ctx, text, x + i * 0.65, y + i * 1.2, {...style, color: i > 6 ? '#802d87' : '#2b5c77'});
  ctx.shadowColor = '#33efe0'; ctx.shadowBlur = 24;
  label(ctx, text, x - 3, y, {...style, stroke: 8, color: '#4ecfc4'});
  ctx.shadowBlur = 0;
  const chrome = ctx.createLinearGradient(0, y - size, 0, y + 10);
  chrome.addColorStop(0, '#c7fff1'); chrome.addColorStop(0.36, '#f0ffed');
  chrome.addColorStop(0.49, '#8cebe1'); chrome.addColorStop(0.52, '#223945');
  chrome.addColorStop(0.57, '#bffdf4'); chrome.addColorStop(0.8, '#e7fff1'); chrome.addColorStop(1, '#4a9ead');
  label(ctx, text, x, y, {...style, color: chrome, stroke: 3});
  // Deterministic, brief glitch pulses. Most frames retain the complete stable title.
  const glitch = time > 0.42 && ((time > 1.28 && time < 1.39) || (time > 2.37 && time < 2.44));
  if (glitch) {
    const sign = time < 2 ? 1 : -1;
    ctx.save(); ctx.beginPath(); ctx.rect(x - w / 2 - 40, y - size * 0.46, w + 80, 15); ctx.clip();
    label(ctx, text, x + sign * 19, y, {...style, color: '#ff51cb', stroke: 4});
    label(ctx, text, x - sign * 7, y + 2, {...style, color: '#92fff2', stroke: 3}); ctx.restore();
  }
  ctx.restore();
}

/** A complete retro title artwork: chrome type, striped sunset, skyline, moving perspective floor. */
export function drawNeonScene(ctx, options = {}) {
  frame(ctx, options, ({time, fontFamily}) => {
    const bg = ctx.createLinearGradient(0, 0, 0, 1080);
    bg.addColorStop(0, '#090d24'); bg.addColorStop(0.48, '#21103a'); bg.addColorStop(0.8, '#331448'); bg.addColorStop(1, '#190922');
    ctx.fillStyle = bg; ctx.fillRect(0, 0, 1920, 1080);
    for (let i = 0; i < 180; i++) {
      const x = hash(i + 590) * 1920, y = hash(i + 2190) * 750;
      ctx.globalAlpha = (0.2 + hash(i + 147) * 0.65) * (0.8 + 0.2 * Math.sin(time * 1.8 + i));
      ctx.fillStyle = i % 4 ? '#e7bfe9' : '#7becff';
      const size = hash(i + 18) < 0.95 ? 1.7 : 3; ctx.fillRect(x, y, size, size);
    }
    ctx.globalAlpha = 1;
    sunset(ctx, time); skyline(ctx, time); floorGrid(ctx, time);
    const enter = easeOut(phase(time, 0, 0.52));
    const title = options.title ?? 'NEON FLOW';
    const size = Math.min(236, 1550 / measure(ctx, title, 236, fontFamily) * 236);
    const titleY = 405 + (1 - enter) * 70;
    chromeTitle(ctx, title, 960, titleY, size, fontFamily, time, enter);
    label(ctx, options.subtitle ?? '让灵感，发光。', 960, 521 + (1 - enter) * 30, {fontFamily, size: 63, weight: 700, stroke: 1.4, color: '#ff8ad9', align: 'center', tracking: 9, alpha: enter});
    ctx.save(); ctx.globalAlpha = 0.45 * enter; ctx.strokeStyle = '#53e3dd'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(530, 563); ctx.lineTo(1390, 563); ctx.stroke(); ctx.restore();
    sectionTag(ctx, options.number ?? '02', options.eyebrow ?? '霓虹视觉 · 为灵感加一点电流', {fontFamily, accent: '#df69c8'});
    label(ctx, options.footer ?? 'IMAGINATION HAS NO LIMITS', 960, 1009, {fontFamily, size: 25, color: '#dd9ccf', tracking: 8, align: 'center'});
    // Fine analog scan texture, with opacity low enough to preserve small text.
    ctx.save(); ctx.fillStyle = '#060316'; ctx.globalAlpha = 0.08;
    for (let y = 0; y < 1080; y += 5) ctx.fillRect(0, y, 1920, 1);
    ctx.restore(); grain(ctx, '#fbe0ff', 2400, 0.045, 37); vignette(ctx, 0.43);
  });
}
