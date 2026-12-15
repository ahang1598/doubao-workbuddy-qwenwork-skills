import { isIP } from 'node:net';
import { addressIsBlocked } from './douyin-live.mjs';

const fail = (code, message = '直播来源暂不可用') => Object.assign(new Error(message), { code, retryable: code === 'HS_FETCH_FAILED' });

function webUrl(value) {
  if (typeof value !== 'string' || value.length > 8192 || /[\x00-\x20\\]/.test(value)) return null;
  try {
    const u = new URL(value);
    const host = u.hostname.replace(/^\[|\]$|\.$/g, '');
    if (!['http:', 'https:'].includes(u.protocol) || u.username || u.password || (u.port && !['80','443'].includes(u.port))
        || (!isIP(host) && (!host.includes('.') || /(?:^|\.)(localhost|local|internal)$/i.test(host)))
        || addressIsBlocked(host)) return null;
    return u;
  } catch { return null; }
}

export function validateHsLiveUrl(value) {
  const url = webUrl(value);
  if (!url || /\.flv$/i.test(url.pathname)) throw fail('INVALID_INPUT');
  return url.href;
}

export function streamCandidate(value, now = Date.now()) {
  if (typeof value !== 'string' || value.length > 8192 || /[\u0000-\u0020]/.test(value)) return null;
  let url;
  try { url = new URL(value); } catch { return null; }
  if (value.includes('\\') || !/^https?:\/\//i.test(value) || !['http:', 'https:'].includes(url.protocol) || url.username || url.password
    || !webUrl(value) || !/\.flv$/i.test(url.pathname)
    || url.searchParams.getAll('only_audio').includes('1')
    || url.hash || (url.port && !['80', '443'].includes(url.port))) return null;
  for (const expiry of url.searchParams.getAll('expire')) {
    if (!/^[0-9]+$/.test(expiry) || Number(expiry) < now / 1000 + 60) return null;
  }
  // 此接口可返回无签名流。
  return { url: value };
}

export async function fetchHs(url, { timeoutMs = 8000, platform = 'hs' } = {}) {
  const { default: https } = await import('node:https');
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await Promise.race([ (async () => {
      const target = new URL(url);
      if (target.protocol !== 'https:' || target.username || target.password || target.port
        || (platform !== 'bilibili' || !['live.bilibili.com', 'b23.tv', 'api.live.bilibili.com'].includes(target.hostname))) throw fail('INVALID_INPUT');
      return await new Promise((resolve, reject) => {
        const request = https.get(target, { agent: false, signal: controller.signal,
          headers: { 'User-Agent': 'Mozilla/5.0', Accept: 'application/json,text/html' },
        }, response => {
          const chunks = []; let size = 0;
          response.on('data', chunk => {
            size += chunk.length;
            if (size > 2 * 1024 * 1024) { response.destroy(); reject(fail('HS_PAGE_UNAVAILABLE')); }
            else chunks.push(chunk);
          });
          response.on('error', reject);
          response.on('end', () => resolve({ status: response.statusCode, location: response.headers.location,
            body: Buffer.concat(chunks).toString('utf8') }));
        });
        request.on('error', reject);
      });
    })(), new Promise((_, reject) => controller.signal.addEventListener('abort', () => reject(fail('HS_FETCH_FAILED')), { once: true })) ]);
  } catch (error) {
    if (error?.code === 'INVALID_INPUT') throw error;
    throw fail(error?.code === 'HS_PAGE_UNAVAILABLE' ? error.code : 'HS_FETCH_FAILED');
  } finally { clearTimeout(timer); }
}

function freshObservation(capturedAt, now) {
  return Number.isSafeInteger(capturedAt) && capturedAt <= now + 5000 && now - capturedAt <= 120000;
}

export function validateHsBrowserSource(page, source, now = Date.now()) {
  if (!source || !freshObservation(source.captured_at, now)) throw fail('INVALID_BROWSER_SOURCE');
  try {
    validateHsLiveUrl(source.page_url);
    if (validateHsLiveUrl(source.input_url ?? source.page_url) !== page) throw Error();
  } catch { throw fail('INVALID_BROWSER_SOURCE'); }
  if (source.status === 'not_live') return {status:'not_live', sourceType:'hs', sourceMethod:'browser'};
  const candidate = streamCandidate(source.stream_url, now);
  if (!candidate) throw fail('INVALID_BROWSER_SOURCE');
  const text = value => typeof value === 'string' ? value.trim().slice(0, 100) : '';
  const pageTitle = text(source.page_title);
  return { status: 'ready', sourceType: 'hs', sourceMethod: 'browser', streamUrl: candidate.url,
    roomName: text(source.room_title) || pageTitle, accountName: text(source.account_name) };
}

// Only select URLs actually observed on this page; never derive a CDN URL from a room ID.
export function observedStreamSources(observation, now = Date.now()) {
  const page = validateHsLiveUrl(observation?.page_url);
  if (!Array.isArray(observation?.media_urls)
    || observation.media_urls.length > 64) throw fail('INVALID_BROWSER_SOURCE');
  const input = validateHsLiveUrl(observation.input_url ?? page);
  if (observation.status === 'not_live') {
    if (!freshObservation(observation.captured_at, now)) throw fail('INVALID_BROWSER_SOURCE');
    throw Object.assign(fail('HS_NOT_LIVE'), {
      browser_source: { input_url: input, page_url: page, captured_at: observation.captured_at, status: 'not_live' },
    });
  }
  const sources = [];
  for (const url of new Set(observation.media_urls)) {
    if (!streamCandidate(url, now)) continue;
    const source = { input_url: input, page_url: page, captured_at: observation.captured_at, stream_url: url,
      page_title: typeof observation.page_title === 'string' ? observation.page_title.slice(0, 100) : '' };
    validateHsBrowserSource(input, source, now);
    sources.push(source);
  }
  if (sources.length !== 1) throw fail('HS_STREAM_UNAVAILABLE');
  return sources;
}

export async function resolveHsLive(value, { browserSource, probe, now = Date.now } = {}) {
  const page = validateHsLiveUrl(value);
  if (!browserSource) throw fail('HS_STREAM_UNAVAILABLE', '请在宿主浏览器打开原链接，观察当前播放器实际加载的 FLV，并将 browser_source 交回本次创建。');
  const result = validateHsBrowserSource(page, browserSource, now());
  if (result.status === 'ready') await probe(result.streamUrl);
  return result;
}
