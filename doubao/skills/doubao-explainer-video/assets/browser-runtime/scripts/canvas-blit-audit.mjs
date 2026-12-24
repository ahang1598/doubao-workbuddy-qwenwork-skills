import {describeCanvasBlit, inspectCanvasBlit} from './canvas-quality.mjs';

export const OBSERVED_2D_METHODS = ['createLinearGradient', 'createRadialGradient', 'fillRect', 'strokeRect', 'fill', 'stroke', 'fillText', 'strokeText', 'drawImage', 'putImageData', 'drawFocusIfNeeded', 'clip'];
const KINDS = new Set(['gradient', 'soft-glow', 'blurred-shadow']);

function wholeCanvasRectangle(context, args) {
  const [x, y, width, height] = args, m = context.getTransform();
  if (![x, y, width, height, m.a, m.b, m.c, m.d, m.e ?? 0, m.f ?? 0].every(Number.isFinite) || Math.abs(m.b) > 1e-8 || Math.abs(m.c) > 1e-8) return false;
  const xs = [x * m.a + (m.e ?? 0), (x + width) * m.a + (m.e ?? 0)];
  const ys = [y * m.d + (m.f ?? 0), (y + height) * m.d + (m.f ?? 0)];
  return Math.min(...xs) <= .01 && Math.max(...xs) >= context.canvas.width - .01 && Math.min(...ys) <= .01 && Math.max(...ys) >= context.canvas.height - .01;
}

function isBlurred(context) {
  // shadowBlur alone does not qualify: the source shape can still have a sharp edge.
  const match = /^\s*blur\(\s*(\d+(?:\.\d+)?)px\s*\)\s*$/.exec(context.filter ?? '');
  return Boolean(match && Number(match[1]) >= 2);
}

/** Explicit auxiliary-effect exception, separate from native primary/text checks.
 * Provenance is conservative: use a fresh dedicated 2D canvas, not a recycled image buffer.
 */
export function createCanvasBlitAudit({isProtectedCanvas = () => false} = {}) {
  const states = new WeakMap(), gradients = new WeakSet(), effects = new Map();
  let inspectedBlits = 0, upscaledPixelArtBlits = 0;
  function state(canvas) {
    if (!states.has(canvas)) states.set(canvas, {contexts: new Set(), blockers: new Set(), lowFrequencyPaints: 0});
    return states.get(canvas);
  }
  function observeContext(canvas, kind) {
    state(canvas).contexts.add(String(kind));
  }
  function recordOperation(context, method, args, result) {
    const s = state(context.canvas);
    if (method === 'createLinearGradient' || method === 'createRadialGradient') {
      if (result && typeof result === 'object') gradients.add(result);
      return;
    }
    if (method === 'fillText' || method === 'strokeText') {s.blockers.add('text'); return;}
    if (method === 'drawImage') {s.blockers.add('raster-content'); return;}
    if (method === 'putImageData') {s.blockers.add('pixel-data'); return;}
    if (method === 'drawFocusIfNeeded') {s.blockers.add('sharp-ui-content'); return;}
    if (method === 'clip') {s.blockers.add('clipped-geometry'); return;}
    const style = method.startsWith('stroke') || method === 'stroke' ? context.strokeStyle : context.fillStyle;
    const knownPaint = typeof style === 'string' || (style && typeof style === 'object' && gradients.has(style));
    if (!knownPaint) {s.blockers.add('unknown-paint-or-pattern'); return;}
    if (isBlurred(context) || (method === 'fillRect' && wholeCanvasRectangle(context, args))) s.lowFrequencyPaints++;
    else s.blockers.add('unblurred-geometry');
  }
  function checkSource(canvas, declaration, requirePaint) {
    if (isProtectedCanvas(canvas) || canvas?.dataset?.codeVideoTextLayer === 'true') throw new Error('[PROTECTED_EFFECT_SOURCE] The primary canvas and text layers cannot be registered as low-resolution effects.');
    if (!canvas || typeof canvas.getContext !== 'function' || !(canvas.width > 0 && canvas.height > 0)) throw new Error('[INVALID_EFFECT_SOURCE] Use a dedicated, nonempty 2D canvas or OffscreenCanvas.');
    if (canvas.isConnected === true || canvas.parentElement) throw new Error('[VISIBLE_EFFECT_SOURCE] Low-resolution effect exceptions are only for detached auxiliary buffers. Visible canvases still require native resolution.');
    const s = states.get(canvas);
    if (s && [...s.contexts].some(kind => kind !== '2d')) throw new Error('[INVALID_EFFECT_CONTENT] WebGL and other scene-rendering contexts cannot be passed off as low-frequency 2D effects.');
    if (s?.blockers.size) throw new Error(`[INVALID_EFFECT_CONTENT] ${declaration.name} contains ${[...s.blockers].join(', ')}. Text, images, pixel data and sharp scene geometry must remain native-sized. Use a fresh dedicated gradient/blurred-primitive buffer.`);
    if (requirePaint && (!s?.contexts.has('2d') || !s.lowFrequencyPaints)) throw new Error('[UNVERIFIED_EFFECT_CONTENT] No supported low-frequency 2D paint was observed. Use a full-buffer gradient/solid fill, or primitive fill/stroke with a pure blur() filter of at least 2 source pixels.');
  }
  function allowLowResolutionEffect(canvas, {kind, reason, name = canvas?.id || `effect-${effects.size + 1}`} = {}) {
    if (!KINDS.has(kind) || typeof reason !== 'string' || !reason.trim() || typeof name !== 'string' || !name.trim()) throw new Error('[INVALID_EFFECT_DECLARATION] Declare kind gradient, soft-glow or blurred-shadow, a nonempty reason, and an optional nonempty name. This exception is auxiliary-only.');
    const declaration = {kind, reason: reason.trim(), name: name.trim(), upscaledBlits: 0, lastBlit: null};
    checkSource(canvas, declaration, false);
    effects.set(canvas, declaration);
    return canvas;
  }
  function inspect(context, source, args) {
    const blit = describeCanvasBlit(context, source, args);
    if (!blit) return;
    inspectedBlits++;
    if (!blit.upscaled || blit.pixelArt) {
      if (blit.upscaled && blit.pixelArt) upscaledPixelArtBlits++;
      return inspectCanvasBlit(context, source, args);
    }
    const declaration = effects.get(source);
    if (!declaration) return inspectCanvasBlit(context, source, args);
    checkSource(source, declaration, true);
    declaration.upscaledBlits++;
    declaration.lastBlit = blit;
    return {...blit, exception: {kind: declaration.kind, reason: declaration.reason, name: declaration.name}};
  }
  return {observeContext, recordOperation, allowLowResolutionEffect, inspect,
    evidence() {
      return {status: 'passed', scope: 'observed-2d-canvas-to-canvas-blits', checksPerDraw: true, inspectedBlits, upscaledPixelArtBlits,
        effectExceptions: [...effects].map(([canvas, item]) => ({...item, sourceWidth: canvas.width, sourceHeight: canvas.height,
          contextTypes: [...(states.get(canvas)?.contexts ?? [])], scope: 'dedicated-detached-low-frequency-auxiliary-effect'}))};
    },
    restore() {effects.clear();},
  };
}
