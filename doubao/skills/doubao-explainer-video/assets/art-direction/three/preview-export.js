/** Local, user-clicked PNG export. No upload, DOM screenshot library, or new dependency. */
export function wirePreviewUI(preview, {canvas, initialTime = 0, autoplay = false, fps = 30}) {
  const pngButton = document.querySelector('[data-download-png]');
  const status = document.querySelector('[data-export-status]');
  const output = document.createElement('canvas'); output.width = 1280; output.height = 720;
  const context = output.getContext('2d', {alpha: false});
  let busy = false, currentTime = initialTime, playStart = performance.now(), playTime = initialTime;
  let handle, disposed = false;
  const setTime = preview.setTime.bind(preview), renderFrame = preview.renderFrame.bind(preview);
  preview.setTime = t => { currentTime = t; setTime(t); };
  preview.renderFrame = frame => preview.setTime(frame / fps);
  preview.setTime(initialTime);
  const tick = now => {
    if (!busy && autoplay) preview.setTime(playTime + (now - playStart) / 1000);
    if (!disposed) handle = requestAnimationFrame(tick);
  };
  if (autoplay) handle = requestAnimationFrame(tick);
  const setBusy = value => { busy = value; if (pngButton) pngButton.disabled = value; };
  const say = text => { if (status) status.textContent = text; };
  setBusy(false); say('交互视觉示范 · 可下载当前画面PNG');
  const paint = () => {
    // Copy immediately after the synchronous WebGL render, before its drawing buffer
    // may be cleared. The toolbar is never painted into the 1280×720 output.
    preview.render(); context.drawImage(canvas, 0, 0, output.width, output.height);
    paintTypography(context);
  };
  const resume = time => {
    preview.setTime(time); playTime = time; playStart = performance.now(); setBusy(false);
  };
  const downloadPNG = async () => {
    if (busy) return;
    setBusy(true); say('正在合成当前画面PNG…'); const savedTime = currentTime;
    try {
      await document.fonts.ready; paint();
      const blob = await new Promise((resolve, reject) => output.toBlob(value => value ? resolve(value) : reject(new Error('PNG 编码失败')), 'image/png'));
      download(blob, `pleat-frame-t${savedTime.toFixed(2)}.png`);
      say('PNG 已下载 · 1280 × 720，含完整中文排版');
    } catch (error) { console.error(error); say(`PNG 导出失败：${error.message}`); }
    finally { if (!disposed) resume(savedTime); }
  };
  pngButton?.addEventListener('click', downloadPNG);
  return () => {
    disposed = true; cancelAnimationFrame(handle);
    pngButton?.removeEventListener('click', downloadPNG);
    preview.setTime = setTime; preview.renderFrame = renderFrame;
  };
}

function download(blob, name) {
  const url = URL.createObjectURL(blob), link = document.createElement('a');
  link.href = url; link.download = name; link.hidden = true;
  document.body.append(link); link.click(); link.remove();
  // Keep the object URL alive until the browser has started the local download.
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

/** Repaint this small editorial layout using its actual local CSS coordinates. */
function paintTypography(ctx) {
  const frame = document.querySelector('.frame').getBoundingClientRect();
  const scale = frame.width / 1280;
  const box = element => {
    const rect = element.getBoundingClientRect();
    return {x: (rect.left - frame.left) / scale, y: (rect.top - frame.top) / scale,
      width: rect.width / scale, height: rect.height / scale};
  };
  for (const selector of ['.brand-text', '.edition', '.title', '.desc', '.signature b', '.signature span', '.caption']) {
    const element = document.querySelector(selector), style = getComputedStyle(element), rect = box(element);
    const lines = element.innerText.split('\n');
    ctx.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    ctx.fillStyle = style.color; ctx.textBaseline = 'alphabetic'; ctx.textAlign = 'left';
    const spacing = style.letterSpacing === 'normal' ? 0 : parseFloat(style.letterSpacing);
    const hasSpacing = 'letterSpacing' in ctx;
    if (hasSpacing) ctx.letterSpacing = `${spacing}px`;
    const metrics = ctx.measureText(lines[0] || 'M');
    const size = parseFloat(style.fontSize), ascent = metrics.fontBoundingBoxAscent ?? size * 0.8;
    const descent = metrics.fontBoundingBoxDescent ?? size * 0.2;
    const lineHeight = parseFloat(style.lineHeight) || rect.height / lines.length;
    const baseline = rect.y + (lineHeight - ascent - descent) / 2 + ascent;
    lines.forEach((line, index) => {
      const y = baseline + index * lineHeight;
      if (hasSpacing || spacing === 0) ctx.fillText(line, rect.x, y);
      else {
        let x = rect.x;
        for (const character of line) { ctx.fillText(character, x, y); x += ctx.measureText(character).width + spacing; }
      }
    });
  }
  const dot = box(document.querySelector('.dot'));
  ctx.fillStyle = getComputedStyle(document.querySelector('.dot')).backgroundColor;
  ctx.beginPath(); ctx.arc(dot.x + dot.width / 2, dot.y + dot.height / 2, dot.width / 2, 0, Math.PI * 2); ctx.fill();
  const rule = box(document.querySelector('.rule'));
  ctx.fillStyle = getComputedStyle(document.querySelector('.rule')).backgroundColor;
  ctx.fillRect(rule.x, rule.y, rule.width, rule.height);
}
