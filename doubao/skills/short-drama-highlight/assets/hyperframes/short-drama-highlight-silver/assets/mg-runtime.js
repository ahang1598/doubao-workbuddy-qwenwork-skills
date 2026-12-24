// Shared MG runtime 1.1.0. Derived from shared/mg-runtime/1.0.0; platform-owned.
(() => {
  let schema, setup, buildTimeline, compositionId, context, timeline;
  let props, queue = Promise.resolve(), disposed = false, initialized = false;
  let revision = 0;
  const plainObject = value => value !== null && typeof value === 'object' && !Array.isArray(value);
  const copy = value => JSON.parse(JSON.stringify(value));

  function validate(overrides) {
    if (!plainObject(overrides)) throw new Error('Props must be an object');
    for (const key of Object.keys(overrides)) {
      if (!Object.hasOwn(schema.properties, key)) throw new Error(`Unknown prop: ${key}`);
    }
    const next = {};
    for (const [key, rule] of Object.entries(schema.properties)) {
      const value = Object.hasOwn(overrides, key) ? overrides[key] : rule.default;
      if ((rule.type === 'integer' ? !Number.isInteger(value) : typeof value !== rule.type) || (typeof value === 'number' && !Number.isFinite(value))) throw new Error(`Invalid type for ${key}`);
      if (rule.enum && !rule.enum.includes(value)) throw new Error(`Unsupported value for ${key}`);
      if (rule.minimum !== undefined && value < rule.minimum) throw new Error(`${key} is too small`);
      if (rule.maximum !== undefined && value > rule.maximum) throw new Error(`${key} is too large`);
      if (typeof value === 'string' && ([...value].length < (rule.minLength ?? 0) || [...value].length > (rule.maxLength ?? Infinity))) throw new Error(`${key} is too long`);
      if (rule.pattern && !new RegExp(rule.pattern).test(value)) throw new Error(`Invalid ${key}`);
      next[key] = value;
    }
    if (setup?.validate) setup.validate(next);
    return next;
  }

  async function prepare(next, at = 0) {
    if (setup.fonts) {
      for (const font of setup.fonts) {
        const element = document.querySelector(font.selector);
        if (!element) continue;
        const css = getComputedStyle(element);
        const family = typeof font.family === "function" ? font.family(next)
          : font.family ? `"${font.family}"` : css.fontFamily;
        const size = typeof font.size === "function" ? font.size(next)
          : font.size ? (typeof font.size === "number" ? `${font.size}px` : font.size) : css.fontSize;
        const sample = typeof font.text === 'function' ? font.text(next) : (next[font.text] || 'Aa中');
        try { await document.fonts.load(`${css.fontWeight} ${size} ${family}`, sample); } catch { /* handled by the readiness check below */ }
      }
    }
    await document.fonts.ready;
    if (setup.prepare) await setup.prepare(next, at);
  }

  async function rebuild(next, at, paused) {
    context?.revert();
    timeline = null;
    delete window.__timelines?.[compositionId];
    if (setup.apply) await setup.apply(next);
    // Capture all GSAP mutations synchronously so revert restores animation state on updates.
    context = gsap.context(() => {});
    context.add(() => {
      gsap.config({ force3D: false });
      const result = buildTimeline(next);
      if (!result?.timeline || typeof result.then === 'function') throw new Error('Timeline factory must return { timeline } synchronously');
      timeline = result.timeline;
    });
    timeline.pause().seek(Math.min(at, timeline.duration()), false);
    await setup.settle?.();
    if (!paused) timeline.play();
  }

  async function change(patch, options) {
    await window.__MG_READY__;
    if (disposed) throw new Error('Template has been disposed');
    if (!plainObject(patch) || !plainObject(options)) throw new Error('Props and options must be objects');
    for (const key of Object.keys(options)) if (!['replace', 'at'].includes(key)) throw new Error(`Unknown update option: ${key}`);
    if (options.replace !== undefined && typeof options.replace !== 'boolean') throw new Error('replace must be boolean');
    if (options.at !== undefined && (!Number.isFinite(options.at) || options.at < 0)) throw new Error('Invalid seek time');
    const next = validate(options.replace ? patch : { ...props, ...patch });
    // A failed preparation leaves the old composition and timeline intact.
    await prepare(next, options.at ?? timeline.time());
    if (disposed) throw new Error('Template has been disposed');
    const previous = props, at = options.at ?? timeline.time(), paused = timeline.paused();
    try { await rebuild(next, at, paused); }
    catch (error) {
      await setup.rollback?.();
      await rebuild(previous, at, paused);
      throw error;
    }
    setup.committed?.();
    props = next;
    revision++;
    window.__MG_RESOLVED_PROPS__ = Object.freeze(copy(props));
    return { props: copy(props), time: timeline.time(), revision };
  }

  window.MG = {
    async initialize(nextSetup, factory) {
      if (initialized) throw new Error('Template is already initialized');
      initialized = true;
      try {
        schema = structuredClone(window.__HF_RENDER_PARAMETERS__); setup = nextSetup || {}; buildTimeline = factory;
        compositionId = document.querySelector('[data-composition-id]').dataset.compositionId;
        window.__timelines = window.__timelines || {};
        props = validate(window.MG_PROPS ?? {});
        await prepare(props);
        if (disposed) throw new Error('Template has been disposed');
        await rebuild(props, 0, true);
        setup.committed?.();
        window.__MG_RESOLVED_PROPS__ = Object.freeze(copy(props));
        return { props: copy(props), revision };
      } catch (error) { window.__MG_ERROR__ = String(error.message || error); throw error; }
    },
    updateProps(patch, options = {}) {
      if (!plainObject(patch) || !plainObject(options)) return Promise.reject(new Error('Props and options must be objects'));
      const values = structuredClone(patch), settings = structuredClone(options);
      const operation = queue.then(() => change(values, settings));
      queue = operation.catch(() => {});
      return operation;
    },
    resetProps(options = {}) { return this.updateProps({}, { ...options, replace: true }); },
    getProps() { if (!props) throw new Error('Template is not ready'); return copy(props); },
    getTimeline() { if (!timeline || disposed) throw new Error('Template is not ready'); return timeline; },
    async seek(time) {
      await window.__MG_READY__;
      if (disposed || !Number.isFinite(time) || time < 0) throw new Error('Invalid local seek time');
      timeline.pause().seek(Math.min(time, timeline.duration()), false);
      await setup.settle?.();
      return { time: timeline.time() };
    },
    dispose() { disposed = true; setup?.dispose?.(); context?.revert(); timeline = null; delete window.__timelines?.[compositionId]; }
  };
})();
