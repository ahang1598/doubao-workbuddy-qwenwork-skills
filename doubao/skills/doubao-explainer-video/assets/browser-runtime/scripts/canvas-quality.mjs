// These checks inspect actual render targets, not the eventual encoded MP4 size.
// Low-resolution textures and offscreen postprocessing also require visual review.
export function inspectCanvasResolution(win, canvas, contexts = []) {
  const rect = canvas.getBoundingClientRect();
  const style = win.getComputedStyle(canvas);
  if (!(rect.width > 0 && rect.height > 0) || style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') return null;
  let matrix = win.DOMMatrixReadOnly ? new win.DOMMatrixReadOnly() : null;
  let zoom = 1;
  for (let node = canvas; node; node = node.parentElement) {
    const current = win.getComputedStyle(node);
    if (current.display === 'none' || current.visibility === 'hidden' || current.opacity === '0') return null;
    const factor = Number.parseFloat(current.zoom);
    if (Number.isFinite(factor) && factor > 0) zoom *= factor;
    if (matrix && current.transform && current.transform !== 'none') matrix = new win.DOMMatrixReadOnly(current.transform).multiply(matrix);
  }
  const number = (key) => Number.parseFloat(style[key]) || 0;
  let width = Number.parseFloat(style.width), height = Number.parseFloat(style.height);
  if (style.boxSizing === 'border-box') {
    width -= number('paddingLeft') + number('paddingRight') + number('borderLeftWidth') + number('borderRightWidth');
    height -= number('paddingTop') + number('paddingBottom') + number('borderTopWidth') + number('borderBottomWidth');
  }
  // Axis lengths include CSS scale without mistaking rotation's bounding box for upscaling.
  const scaleX = matrix ? Math.hypot(matrix.m11, matrix.m12, matrix.m13) : 1;
  const scaleY = matrix ? Math.hypot(matrix.m21, matrix.m22, matrix.m23) : 1;
  width = Number.isFinite(width) ? width * scaleX * zoom : rect.width;
  height = Number.isFinite(height) ? height * scaleY * zoom : rect.height;
  const pixelRatio = win.devicePixelRatio || 1;
  const targetWidth = Math.max(1, Math.ceil(width * pixelRatio - 0.01)), targetHeight = Math.max(1, Math.ceil(height * pixelRatio - 0.01));
  const pixelArt = canvas.dataset.codeVideoPixelArt === 'true' && style.imageRendering === 'pixelated';
  const sources = [{kind: 'canvas', width: canvas.width, height: canvas.height}];
  for (const context of contexts) if (typeof context.drawingBufferWidth === 'number' && typeof context.drawingBufferHeight === 'number') {
    sources.push({kind: 'webgl-drawing-buffer', width: context.drawingBufferWidth, height: context.drawingBufferHeight});
  }
  for (const source of sources) {
    if (!(source.width > 0 && source.height > 0)) throw new Error(`[EMPTY_RASTER_SOURCE] ${canvas.id || 'canvas'} has an empty ${source.kind}.`);
    if (!pixelArt && (source.width < targetWidth || source.height < targetHeight)) throw new Error(`[UPSCALED_RASTER_SOURCE] ${canvas.id || 'canvas'} ${source.kind} is ${source.width}×${source.height}, but is displayed at ${targetWidth}×${targetHeight}. Allocate the canvas and WebGL drawing buffer at the target pixel size. Intentional pixel art requires data-code-video-pixel-art="true" and image-rendering:pixelated.`);
  }
  return {id: canvas.id || null, displayedWidth: targetWidth, displayedHeight: targetHeight, cssWidth: width, cssHeight: height, pixelRatio, sources, pixelArt};
}

export function inspectViewport(win, stage, config) {
  const rect = stage.getBoundingClientRect();
  if (win.innerWidth !== config.width || win.innerHeight !== config.height || win.devicePixelRatio !== 1) throw new Error(`[VIEWPORT_MISMATCH] Capture requires ${config.width}×${config.height} CSS pixels at DPR 1; received ${win.innerWidth}×${win.innerHeight} at DPR ${win.devicePixelRatio}.`);
  if (Math.abs(rect.left) > .01 || Math.abs(rect.top) > .01 || Math.abs(rect.width - config.width) > .01 || Math.abs(rect.height - config.height) > .01) throw new Error('[STAGE_GEOMETRY_CHANGED] #stage must remain at (0,0), with the exact output width/height. Transform scene elements inside it, not the capture stage.');
  for (let node = stage; node; node = node.parentElement) {
    const style = win.getComputedStyle(node);
    if ((style.transform && style.transform !== 'none') || (style.filter && style.filter !== 'none') || (style.zoom && Number.parseFloat(style.zoom) !== 1)) throw new Error('[STAGE_RESAMPLED] Do not transform, zoom or filter the stage/body: it resamples the complete frame and text overlay.');
  }
  return {width: config.width, height: config.height, cssWidth: rect.width, cssHeight: rect.height, pixelRatio: 1, source: 'fixed-page-viewport', origin: {x: 0, y: 0}};
}

export function describeCanvasBlit(context, source, args) {
  if (!source || typeof source.getContext !== 'function' || !Number.isFinite(source.width) || !Number.isFinite(source.height)) return null;
  const [sw, sh, dw, dh] = args.length === 8 ? [args[2], args[3], args[6], args[7]] : args.length === 4 ? [source.width, source.height, args[2], args[3]] : [source.width, source.height, source.width, source.height];
  const m = context.getTransform(), width = Math.abs(dw) * Math.hypot(m.a, m.b), height = Math.abs(dh) * Math.hypot(m.c, m.d);
  return {sourceWidth: source.width, sourceHeight: source.height, cropWidth: Math.abs(sw), cropHeight: Math.abs(sh), destinationWidth: width, destinationHeight: height,
    upscaled: Math.abs(sw) + .01 < width || Math.abs(sh) + .01 < height,
    pixelArt: source.dataset?.codeVideoPixelArt === 'true' && context.imageSmoothingEnabled === false};
}

export function inspectCanvasBlit(context, source, args) {
  const result = describeCanvasBlit(context, source, args);
  if (result?.upscaled && !result.pixelArt) throw new Error(`[UPSCALED_CANVAS_BLIT] drawImage expands a ${result.cropWidth}×${result.cropHeight} canvas region to ${result.destinationWidth.toFixed(2)}×${result.destinationHeight.toFixed(2)} backing pixels. Draw the intermediate canvas at its final pixel density. A dedicated low-frequency auxiliary effect can be explicitly registered with quality.allowLowResolutionEffect; primary images and text cannot use that exception.`);
  return result;
}
