// Inspect declared primary scene-color targets; lower-resolution shadow/bloom
// intermediates are legitimate and are never inferred to be primary by size.
export function createRenderTargetAudit(width, height) {
  const renderers = new Map(), primary = new Map();
  function inspect(target, name = 'scene-color') {
    const w = target?.width, h = target?.height;
    if (!(Number.isFinite(w) && Number.isFinite(h) && w > 0 && h > 0)) throw new Error(`[EMPTY_RENDER_TARGET] ${name} has no usable pixel dimensions.`);
    if (w < width || h < height) throw new Error(`[UPSCALED_RENDER_TARGET] Primary target ${name} is ${w}×${h}; output is ${width}×${height}. Allocate the primary scene/composer target at output size; enlarging the final canvas cannot recover its detail.`);
    return {name, width: w, height: h};
  }
  function watchPrimaryRenderTarget(target, {name = 'scene-color'} = {}) {
    inspect(target, name); primary.set(target, name); return target;
  }
  function trackRenderer(renderer) {
    if (renderers.has(renderer)) return renderer;
    if (!renderer || typeof renderer.setRenderTarget !== 'function' || typeof renderer.getRenderTarget !== 'function') throw new Error('[INVALID_RENDERER] trackRenderer requires setRenderTarget/getRenderTarget.');
    const original = renderer.setRenderTarget;
    renderer.setRenderTarget = function (target, ...args) {
      if (primary.has(target)) inspect(target, primary.get(target));
      return original.call(this, target, ...args);
    };
    renderers.set(renderer, original); return renderer;
  }
  function assertHealthy() {for (const [target, name] of primary) inspect(target, name);}
  let diagnosticTargets = [];
  function inspectDiagnostics(diagnostics) {
    const values = diagnostics?.primaryRenderTargets;
    if (values === undefined) {diagnosticTargets = []; return;}
    if (!Array.isArray(values)) throw new Error('[INVALID_PRIMARY_TARGETS] diagnostics.primaryRenderTargets must be an array of {name,width,height} measured from the current targets.');
    diagnosticTargets = values.map((target, i) => inspect(target, target?.name || `primary-${i}`));
  }
  return {trackRenderer, watchPrimaryRenderTarget, assertHealthy, inspectDiagnostics,
    evidence: () => ({status: primary.size || diagnosticTargets.length ? 'passed' : 'not-declared', trackedRenderers: renderers.size, targets: [...primary].map(([target, name]) => inspect(target, name)), diagnosticTargets, checksPerFrame: true, scope: 'declared-primary-scene-color-targets'}),
    restore() {for (const [renderer, original] of renderers) renderer.setRenderTarget = original; renderers.clear();},
  };
}
