// Application-bundle bridge: preserve occurrence times while the optional telemetry bundle loads.
export function loadMapTelemetry(config, asset) {
  if (window.mapCreateTelemetryDisabled || config.disabled || config.env !== 'production' ||
      ['dev', 'acceptance'].includes(window.mapCreateTelemetryMode)) return;
  const queue = [];
  let target, replay, stopped = false;
  const listeners = [];
  const call = (invoke, entry = { time: performance.now(), date: Date.now(), stage: document.documentElement.dataset.bootstrapPhase }) => {
    if (stopped) return;
    if (target) return replay(entry, () => invoke(target));
    if (queue.length < 128) queue.push({ entry, invoke });
    else document.documentElement.dataset.telemetryState = 'queue-full';
  };
  const proxy = {};
  for (const name of ['begin', 'ready', 'fail', 'retry', 'error', 'exception', 'operation', 'interaction', 'trusted'])
    proxy[name] = (...args) => call(api => api[name](...args));
  proxy.resource = kind => {
    let finish;
    call(api => { finish = api.resource(kind); });
    return (...args) => call(() => finish?.(...args));
  };
  const listen = (owner, type, handler) => {
    owner.addEventListener(type, handler, true);
    listeners.push(() => owner.removeEventListener(type, handler, true));
  };
  const cleanup = () => { for (const remove of listeners) remove(); listeners.length = 0; };
  const stop = () => {
    stopped = true;
    queue.length = 0;
    cleanup();
    document.documentElement.dataset.telemetryState = 'unavailable';
  };
  window.mapCreateTelemetry = proxy;
  window.mapCreateTelemetryBridge = {
    config,
    activate(api, run) {
      if (stopped || target) return;
      cleanup();
      target = api;
      replay = run;
      for (const { entry, invoke } of queue.splice(0)) run(entry, () => invoke(api));
    },
    stop,
  };
  listen(window, 'error', event => {
    if (!event.error) return;
    proxy.error('UNCAUGHT_JS_ERROR', false, event.error);
    proxy.exception(event.error, true);
  });
  listen(window, 'unhandledrejection', event => {
    proxy.error('UNHANDLED_REJECTION', false, event.reason);
    proxy.exception(event.reason, true);
  });
  for (const type of ['pointerdown', 'pointerup', 'click', 'keydown', 'wheel'])
    listen(document, type, event => {
      if (event.isTrusted) proxy.trusted(event.target?.closest?.('#content-map-ui') ? 'sidebar' : event.target?.closest?.('#map-controls') ? 'toolbar' : 'map');
    });
  const initial = window.mapCreateEntryTime;
  call(api => api.begin(1), initial);
  if (initial) {
    let finish;
    call(api => { finish = api.resource('bootstrap'); }, initial);
    call(() => finish?.());
  }
  const script = document.createElement('script');
  script.src = asset.url;
  script.integrity = asset.integrity;
  script.crossOrigin = 'anonymous';
  script.async = true;
  script.onerror = stop;
  document.head.append(script);
}
