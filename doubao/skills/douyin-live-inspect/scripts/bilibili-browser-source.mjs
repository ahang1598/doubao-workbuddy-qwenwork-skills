import { bilibiliObservedSources, validateBilibiliBrowserSource } from '../runtime/bilibili-live.mjs';
import { prepareBrowserSource } from './hs-browser-source.mjs';

await prepareBrowserSource({
  observedSources: bilibiliObservedSources,
  validateSource: validateBilibiliBrowserSource,
  sourceType: 'bilibili',
  unavailableCode: 'BILI_STREAM_UNAVAILABLE',
});
