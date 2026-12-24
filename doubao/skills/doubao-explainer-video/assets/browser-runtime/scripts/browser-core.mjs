import {inspectCanvasResolution, inspectViewport} from './canvas-quality.mjs';
import {createRenderTargetAudit} from './render-target-quality.mjs';
import {createCanvasBlitAudit, OBSERVED_2D_METHODS} from './canvas-blit-audit.mjs';

const describe = (error) => error?.stack || error?.message || String(error);

export function installBrowserRuntime(win) {
  const doc = win.document;
  // Three's raster intermediates must stay sharp; p5/SVG brush stamps can
  // intentionally scale. Native text layers retain the check on every route.
  const auditAllCanvasBlits = win.__codeVideoConfig?.requestedBackend === 'three';
  const contextTypes = new Set(), contexts = new Set(), watchedCanvases = new Set();
  const canvasContexts = new Map();
  const loadedOptionalModules = new Set(), optionalCache = new Map();
  let phase = 'setup', sceneDiagnostics = null, rasterResolution = null, captureViewport = null, fontEvidence = null;
  let preparation, targetAudit;
  const ownedFonts = new Set(), textLayers = new Set(), patched2d = new Set();
  const blitAudit = createCanvasBlitAudit({isProtectedCanvas: canvas => canvas === doc.getElementById('canvas')});
  const report = (error) => {if (!win.__codeVideoError) win.__codeVideoError = describe(error);};
  const onError = (event) => report(event.error || event.message);
  const onRejection = (event) => report(event.reason);
  win.addEventListener('error', onError); win.addEventListener('unhandledrejection', onRejection);
  const onContextLost = () => {if (phase !== 'cleanup') report(new Error('[WEBGL_CONTEXT_LOST] A scene canvas lost its graphics context.'));};
  const restorations = [];
  for (const type of ['HTMLCanvasElement', 'OffscreenCanvas']) {
    const prototype = win[type]?.prototype;
    if (!prototype?.getContext) continue;
    const original = prototype.getContext;
    prototype.getContext = function (kind, ...args) {
      const context = original.call(this, kind, ...args);
      if (context) {
        contextTypes.add(String(kind)); contexts.add(context);
        if (!canvasContexts.has(this)) canvasContexts.set(this, new Set());
        canvasContexts.get(this).add(context);
        blitAudit.observeContext(this, kind);
        if (kind === '2d' && (auditAllCanvasBlits || this.dataset?.codeVideoTextLayer === 'true') && typeof context.drawImage === 'function' && !patched2d.has(context)) {
          for (const method of OBSERVED_2D_METHODS) {
            const originalMethod = context[method];
            if (typeof originalMethod !== 'function') continue;
            context[method] = function (...args) {
              if (method === 'drawImage') blitAudit.inspect(this, args[0], args.slice(1));
              const result = originalMethod.apply(this, args);
              blitAudit.recordOperation(this, method, args, result);
              return result;
            };
            restorations.push(() => {context[method] = originalMethod;});
          }
          patched2d.add(context);
        }
        if (!watchedCanvases.has(this) && this.addEventListener) {
          watchedCanvases.add(this); this.addEventListener('webglcontextlost', onContextLost);
        }
      }
      return context;
    };
    restorations.push(() => {prototype.getContext = original;});
  }
  function assertHealthy() {
    for (const context of contexts) if (typeof context.isContextLost === 'function' && context.isContextLost()) report(new Error('[CANVAS_CONTEXT_LOST] A scene graphics context is lost.'));
    if (win.__codeVideoError) throw new Error(win.__codeVideoError);
    targetAudit?.assertHealthy();
  }
  async function loadFont(family, url, descriptors = {}) {
    if (typeof family !== 'string' || !family.trim() || typeof url !== 'string' || !/^\/(?:assets|build)\//.test(url)) throw new Error('[INVALID_FONT_SOURCE] fonts.load requires a font family and a local /assets/ or /build/ URL.');
    if (!win.FontFace || !doc.fonts?.load) throw new Error('[FONT_API_UNAVAILABLE] The browser must support FontFace and document.fonts.load.');
    const face = new win.FontFace(family, `url(${JSON.stringify(url)})`, descriptors);
    try {
      await face.load(); doc.fonts.add(face); ownedFonts.add(face);
      const loaded = await doc.fonts.load(`32px ${JSON.stringify(family)}`, '中文字体清晰 ABC 0123');
      if (face.status !== 'loaded' || !loaded.includes(face)) throw new Error('The requested font did not become available.');
      await doc.fonts.ready; assertHealthy(); return face;
    } catch (error) {throw new Error(`[FONT_LOAD_FAILED] ${family}: ${describe(error)}`);}
  }
  async function prepare() {
    preparation ??= (async () => {
      const url = '/assets/fonts/NotoSansSC-Regular.otf';
      await loadFont('CodeVideo', url);
      fontEvidence = {family: 'CodeVideo', url, status: 'loaded', loadedBeforeSetup: true};
    })();
    await preparation;
  }
  async function resourcesReady() {
    await doc.fonts.ready;
    await Promise.all(Array.from(doc.images).filter((image) => image.currentSrc || image.getAttribute('src')).map(async (image) => {
      await image.decode();
      if (!image.naturalWidth) throw new Error(`Image failed to load: ${image.currentSrc || image.src}`);
    }));
  }
  function assertRasterResolution() {
    const canvases = [];
    for (const canvas of doc.querySelectorAll('canvas')) {
      // A hidden/unused root canvas is legitimate for SVG-only scenes.
      if (!canvasContexts.has(canvas)) continue;
      const checked = inspectCanvasResolution(win, canvas, canvasContexts.get(canvas));
      if (checked) canvases.push(checked);
    }
    rasterResolution = {status: 'passed', canvases, scope: 'visible-canvas-and-webgl-buffer', checksPerFrame: true};
  }
  function assertCapture() {
    const config = win.__codeVideoConfig;
    captureViewport = inspectViewport(win, doc.getElementById('stage'), config);
    for (const layer of textLayers) {
      for (let node = layer.canvas; node; node = node.parentElement) {
        const style = win.getComputedStyle(node);
        if (style.filter && style.filter !== 'none') throw new Error('[TEXT_LAYER_FILTERED] The native 2D text layer must not pass through CSS blur or other image filters.');
      }
    }
    assertHealthy(); assertRasterResolution();
  }
  const evidence = () => ({loadedOptionalModules: [...loadedOptionalModules].sort(), contextTypes: [...contextTypes].sort(), diagnostics: sceneDiagnostics, rasterResolution, viewport: captureViewport, fonts: fontEvidence, renderTargets: targetAudit?.evidence() ?? null, canvasBlits: {...blitAudit.evidence(), scope: auditAllCanvasBlits ? 'observed-2d-canvas-to-canvas-blits' : 'native-text-layer-blits'},
    textLayers: [...textLayers].map(layer => ({id: layer.canvas.id, width: layer.canvas.width, height: layer.canvas.height, source: 'native-2d-overlay'}))});
  function restore() {
    for (const undo of restorations) undo();
    for (const canvas of watchedCanvases) canvas.removeEventListener('webglcontextlost', onContextLost);
    targetAudit?.restore();
    blitAudit.restore();
    for (const layer of textLayers) layer.canvas.remove();
    textLayers.clear();
    for (const font of ownedFonts) doc.fonts.delete(font);
    ownedFonts.clear();
    win.removeEventListener('error', onError); win.removeEventListener('unhandledrejection', onRejection);
  }
  async function start(setup, optionalModules) {
    if (typeof setup !== 'function') throw new Error('src/scene.js must export setup().');
    await prepare(); // Also protects callers that use start() directly rather than browser-entry.
    const config = win.__codeVideoConfig;
    const stage = doc.getElementById('stage');
    if (!stage) throw new Error('[STAGE_MISSING] The fixed capture stage is missing.');
    const canvas = doc.getElementById('canvas'); canvas.width = config.width; canvas.height = config.height;
    const viewport = Object.freeze({width: config.width, height: config.height, cssWidth: config.width, cssHeight: config.height, pixelWidth: config.width, pixelHeight: config.height, pixelRatio: 1});
    targetAudit = createRenderTargetAudit(config.width, config.height);
    const createTextLayer = ({id = `code-video-text-${textLayers.size + 1}`, zIndex = 100} = {}) => {
      const element = doc.createElement('canvas'); element.id = id;
      element.width = config.width; element.height = config.height;
      Object.assign(element.style, {position: 'absolute', left: '0px', top: '0px', width: `${config.width}px`, height: `${config.height}px`, pointerEvents: 'none', zIndex: String(zIndex)});
      element.dataset.codeVideoTextLayer = 'true'; stage.appendChild(element);
      const context = element.getContext('2d');
      if (!context) throw new Error('[TEXT_LAYER_UNAVAILABLE] Could not create a native 2D text layer.');
      context.font = '32px "CodeVideo"';
      const layer = {canvas: element, context, width: config.width, height: config.height,
        clear() {context.save(); context.resetTransform(); context.clearRect(0, 0, config.width, config.height); context.restore();},
        dispose() {element.remove(); textLayers.delete(layer);},
      };
      textLayers.add(layer); return layer;
    };
    const loadOptional = async (name) => {
      if (!optionalModules || !Object.hasOwn(optionalModules, name) || typeof optionalModules[name] !== 'function') throw new Error(`Optional module ${JSON.stringify(name)} is not registered. Install the selected package and add its loader to src/optional-modules.js.`);
      if (!optionalCache.has(name)) optionalCache.set(name, Promise.resolve().then(() => optionalModules[name]()).then((module) => {loadedOptionalModules.add(name); return module;}));
      return optionalCache.get(name);
    };
    assertCapture();
    const renderer = await setup({canvas, ...config, stage, viewport, fontFamily: 'CodeVideo', fonts: Object.freeze({...fontEvidence, load: loadFont}), createTextLayer,
      quality: {trackRenderer: targetAudit.trackRenderer, watchPrimaryRenderTarget: targetAudit.watchPrimaryRenderTarget, allowLowResolutionEffect: blitAudit.allowLowResolutionEffect}, loadOptional});
    if (!renderer || typeof renderer.renderFrame !== 'function') throw new Error('setup() must return {renderFrame(frame), dispose?, diagnostics?}.');
    if (renderer.diagnostics !== undefined && typeof renderer.diagnostics !== 'function') throw new Error('Optional diagnostics must be a function returning JSON data or throwing an error.');
    await resourcesReady(); assertCapture();
    win.__codeVideoRenderFrame = async (frame) => {
      if (!Number.isSafeInteger(frame) || frame < 0 || frame >= config.frames) throw new Error(`Frame ${frame} is outside [0, ${config.frames}).`);
      phase = 'rendering'; assertHealthy();
      await renderer.renderFrame(frame); await resourcesReady();
      await new Promise((resolve) => win.requestAnimationFrame(() => win.requestAnimationFrame(resolve)));
      assertHealthy();
      if (renderer.diagnostics) {
        const value = await renderer.diagnostics();
        sceneDiagnostics = value === undefined ? null : JSON.parse(JSON.stringify(value, (_key, item) => {
          if (typeof item === 'function' || typeof item === 'symbol' || typeof item === 'bigint' || (typeof item === 'number' && !Number.isFinite(item))) throw new Error('diagnostics() must return finite JSON data.');
          return item;
        }));
      }
      targetAudit.inspectDiagnostics(sceneDiagnostics);
      assertCapture();
    };
    win.__codeVideoValidateCapture = assertCapture;
    win.__codeVideoGetEvidence = () => {assertCapture(); return evidence();};
    win.__codeVideoDispose = async () => {phase = 'cleanup'; try {await renderer.dispose?.();} finally {restore();}};
    win.__codeVideoReady = true;
  }
  return {prepare, start, report, assertHealthy, evidence, restore};
}
