(() => {
  const host = document.querySelector('[data-composition-id]');
  let config = host.querySelector('[data-hf-config]');
  if (!config) {
    // Direct browser opening uses same-origin project files. Native rendering
    // already inlines the configuration before its compile stage.
    const request = new XMLHttpRequest();
    request.open('GET', new URL('./props.html', document.baseURI), false);
    request.send();
    if (request.status !== 200) throw new Error('Cannot load props.html: HTTP ' + request.status);
    const parsed = new DOMParser().parseFromString(request.responseText, 'text/html');
    config = parsed.querySelector('template')?.content.querySelector('[data-hf-config]');
  }
  if (!config) throw new Error('Cannot find props.html configuration');
  const fields = {"title": ["data-title", "string"], "titleOffsetY": ["data-title-offset-y", "number"], "titleDurationMs": ["data-title-duration-ms", "integer"], "badgeDurationMs": ["data-badge-duration-ms", "integer"], "disclaimerDurationMs": ["data-disclaimer-duration-ms", "integer"], "duration": ["data-duration-ms", "integer"], "width": ["data-width", "integer"], "height": ["data-height", "integer"]};
  const props = {};
  for (const [key, [attribute, type]] of Object.entries(fields)) {
    const value = config.getAttribute(attribute);
    if (value === null) continue;
    if (type === 'integer' || type === 'number') {
      const numeric = Number(value);
      if (!value.trim() || !Number.isFinite(numeric) || (type === 'integer' && !Number.isInteger(numeric))) {
        throw new Error('Invalid number in ' + attribute);
      }
      props[key] = numeric;
    } else if (type === 'boolean') {
      if (!['true', 'false'].includes(value)) throw new Error('Invalid boolean in ' + attribute);
      props[key] = value === 'true';
    } else props[key] = value;
  }
  const artwork = document.getElementById('hf-original-artwork');
  if (artwork instanceof HTMLTemplateElement) host.append(artwork.content.cloneNode(true));
  else {
    host.append(...artwork.childNodes);
    artwork.remove();
  }
  if (config.parentElement === host) config.remove();
  window.MG_PROPS = props;
})();
