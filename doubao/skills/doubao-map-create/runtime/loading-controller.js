window.mapCreateLoadAttempt = 1;
const mapCreateInitialApp = document.getElementById('map-app').cloneNode(true);
const mapCreateRetryButton = document.getElementById('map-loading-retry');
let mapCreateRetrying = false;

const mapCreateArmDeadline = () => {
  const attempt = window.mapCreateLoadAttempt;
  clearTimeout(window.mapCreateBootstrapDeadline);
  window.mapCreateBootstrapDeadline = setTimeout(function() {
    if (attempt === window.mapCreateLoadAttempt && document.documentElement.dataset.captureState === 'loading')
      void window.mapCreateFail('BOOTSTRAP_TIMEOUT', '地图加载超时，请重试', new Error('BOOTSTRAP_TIMEOUT'));
  }, 60000);
};
window.mapCreateFail = async function(code, message, error) {
  const root = document.documentElement;
  if (root.dataset.captureError) return;
  const attempt = window.mapCreateLoadAttempt;
  root.dataset.captureError = code;
  clearTimeout(window.mapCreateBootstrapDeadline);
  window.mapCreateAbortLoading?.(code);
  const mask = document.getElementById('map-loading');
  mask.hidden = false;
  mask.dataset.state = 'error';
  if (!mask.querySelector('.map-error-icon')) {
    const icon = document.createElement('div');
    icon.className = 'map-error-icon';
    icon.setAttribute('aria-hidden', 'true');
    icon.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"><path d="M12 7v6m0 4h.01"/><circle cx="12" cy="12" r="9"/></svg>';
    mask.querySelector('section').prepend(icon);
  }
  mask.setAttribute('role', 'alert');
  mask.setAttribute('aria-busy', 'false');
  const invalid = /RESOURCE_(MANIFEST|URL)_INVALID|RESOURCE_RELEASE_MISMATCH|HASH_MISMATCH|DATA_INVALID|GRAPH_BINDING_INVALID|RUNTIME_(START|CONTRACT_CHECK)_MISSING|RUNTIME_PACKAGE_MISMATCH|RUNTIME_REVISION_UNSUPPORTED|(?:CONTRACT|CAPABILITY).*?(?:INVALID|MISMATCH|MISSING|UNSUPPORTED)/.test(code);
  window.mapCreateTelemetry?.fail(code, !invalid, error);
  document.getElementById('map-loading-title').textContent = invalid ? '这张地图暂时无法打开' : '地图暂时无法加载';
  document.getElementById('map-loading-message').textContent = invalid
    ? '请让助手重新生成这张地图。'
    : code === 'MAP_SIZE_TIMEOUT'
      ? '预览区域暂不可用，请展开预览后重试。'
      : '请重试加载。若仍无法打开，可以将错误详情发给助手协助排查。';
  document.getElementById('map-loading-code').textContent = `${code}\n阶段：${root.dataset.bootstrapPhase || 'bootstrap'}`;
  document.getElementById('map-loading-detail').textContent = message;
  document.getElementById('map-loading-details').hidden = false;
  mapCreateRetryButton.hidden = invalid;
  mapCreateRetryButton.disabled = true;
  mapCreateRetryButton.textContent = '重新加载';
  try {
    window.mapCreateDispose?.();
  } catch {
    console.error('MAP_CLEANUP_FAILED');
  }
  if (attempt === window.mapCreateLoadAttempt) {
    document.documentElement.dataset.captureState = 'error';
    mapCreateRetryButton.disabled = false;
  }
};
mapCreateRetryButton.onclick = async () => {
  if (mapCreateRetrying || mapCreateRetryButton.hidden || mapCreateRetryButton.disabled) return;
  mapCreateRetrying = true;
  window.mapCreateTelemetry?.retry(document.documentElement.dataset.captureError);
  document.documentElement.dataset.captureState = 'loading';
  mapCreateRetryButton.disabled = true;
  mapCreateRetryButton.textContent = '正在重试…';
  const root = document.documentElement;
  const mask = document.getElementById('map-loading');
  mask.dataset.state = 'loading';
  mask.setAttribute('role', 'status');
  mask.setAttribute('aria-busy', 'true');
  document.getElementById('map-loading-title').textContent = '正在重新加载地图';
  document.getElementById('map-loading-message').textContent = '正在重新连接，请稍候。';
  document.getElementById('map-loading-details').open = false;
  clearTimeout(window.mapCreateBootstrapDeadline);
  window.mapCreateAbortLoading?.('RETRY_REQUESTED');
  await window.mapCreateBootstrapRun?.catch(() => {});
  window.mapCreateLoadAttempt += 1;
  window.mapCreateTelemetry?.begin(window.mapCreateLoadAttempt);
  mapCreateRetryButton.disabled = true;
  try {
    window.mapCreateDispose?.();
    window.mapCreateReleaseResources?.();
    document.getElementById('map-app').replaceWith(mapCreateInitialApp.cloneNode(true));
    window.mapCreateRuntime = undefined;
    window.mapCreateStarted = undefined;
    window.mapCreateState = undefined;
    window.mapCreateDispose = undefined;
    delete root.dataset.captureError;
    delete root.dataset.mapSizeState;
    document.documentElement.dataset.captureState = 'loading';
    root.dataset.bootstrapPhase = 'bootstrap';
    document.getElementById('map-loading-details').hidden = true;
    mapCreateArmDeadline();
    window.mapCreateBootstrapRun = window.mapCreateBootstrapStart();
  } catch (error) {
    delete root.dataset.captureError;
    await window.mapCreateFail('RETRY_FAILED', error.message, error);
  } finally {
    mapCreateRetrying = false;
  }
};
mapCreateArmDeadline();
