import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { Script } from 'node:vm';
const read = name => readFileSync(new URL('../' + name, import.meta.url), 'utf8');
const lock = name => JSON.parse(read(name));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const sri = hash => 'sha256-' + Buffer.from(hash, 'hex').toString('base64');
const scriptJson = value => JSON.stringify(value).replaceAll('<', '\\u003c').replaceAll('\u2028', '\\u2028').replaceAll('\u2029', '\\u2029');
const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

export function sharedAssets() {
  return {
    components: lock('vendor.lock.json').runtimeAssets.contentMapKit,
    bootstrap: lock('assets/application.lock.json'),
    telemetry: lock('assets/telemetry.lock.json'),
  };
}
export function sharedManifest(config) {
  return { version: 2, runtimeRelease: 'map-create-5', assets: { ...sharedAssets(), data: config.data }, ...(config.telemetry ? { telemetry: config.telemetry } : {}) };
}
export function sharedEntryBundle() {
  const source = read('runtime/shared-entry.template').replace('__SHARED_ASSETS__', () => JSON.stringify(sharedAssets()));
  new Script(source);
  return source;
}
export function sharedEntryAsset() {
  const asset = lock('assets/shared-entry.lock.json');
  if (sha(sharedEntryBundle()) !== asset.sha256) throw new Error('SHARED_ENTRY_BUNDLE_STALE');
  if (!/^https:\/\//.test(asset.url)) throw new Error('SHARED_ENTRY_URL_INVALID');
  return asset;
}
export function compactDataEntry(config, { title = '地图', height = 720, heightMode = 'auto' } = {}) {
  const url = new URL(config.data.url);
  if (url.protocol !== 'https:' || url.username || url.password || !/^[a-f0-9]{64}$/.test(config.data.sha256)) throw new Error('DATA_CONFIG_INVALID');
  if (!Number.isFinite(height) || height < 320 || height > 4096 || !['auto', 'fixed', 'viewport'].includes(heightMode)) throw new Error('HEIGHT_CONFIG_INVALID');
  const asset = sharedEntryAsset();
  const loading = read('runtime/compact-loading-shell.template');
  const css = read('runtime/compact-loading.css');
  const fail = "window.mapEntryFail=()=>{clearTimeout(window.mapEntryTimer);document.documentElement.dataset.captureState='error';document.documentElement.dataset.captureError='SHARED_ENTRY_LOAD_FAILED';document.getElementById('map-loading-title').textContent='地图暂时无法加载';document.getElementById('map-loading-message').textContent='CDN资源加载失败，请重新打开'};window.mapEntryTimer=setTimeout(mapEntryFail,20000)";
  return '<!doctype html><html lang="zh-CN" data-capture-state="loading" style="height:' + (heightMode === 'viewport' ? '100vh' : height + 'px') + '"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>' + escape(title) + '</title><style>' + css + '</style></head><body>' + loading + '<script>' + fail + '</script><script id="map-create-config" type="application/json">' + scriptJson({ ...config, height, heightMode }) + '</script><script data-map-shared-entry src="' + escape(asset.url) + '" integrity="' + sri(asset.sha256) + '" crossorigin="anonymous" async onerror="mapEntryFail()"></script></body></html>\n';
}
