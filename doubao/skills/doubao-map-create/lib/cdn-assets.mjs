import { sharedManifest, sharedEntryAsset } from './shared-entry.mjs';
import { execFile } from 'node:child_process';
import { Script } from 'node:vm';
import { createHash, randomUUID } from 'node:crypto';
import { safeLogId } from './dependency-telemetry.mjs';
import { bestEffortTelemetry, telemetryCode } from './task-telemetry.mjs';
import { mkdir, mkdtemp, readFile, rename, rm, writeFile } from 'node:fs/promises';
import { setTimeout as delay } from 'node:timers/promises';
import { tmpdir } from 'node:os';
import { basename, dirname, resolve } from 'node:path';
import { promisify } from 'node:util';
import { readLocalPreview } from './local-preview.mjs';

export const digest = bytes => createHash('sha256').update(bytes).digest('hex');
export const integrity = sha256 =>
  'sha256-' + Buffer.from(sha256, 'hex').toString('base64');
const endpoint = 'https://content-map.bytedance.com/cdn/upload';
const mimeTypes = {
  js: 'javascript',
  css: 'text/css',
  json: 'application/json',
  html: 'text/html',
};
const execute = promisify(execFile);

async function request(url, upload) {
  const directory = await mkdtemp(resolve(tmpdir(), 'map-create-http-'));
  try {
    const body = resolve(directory, 'response');
    const headers = resolve(directory, 'headers');
    const argumentsList = [
      '-q',
      '--silent',
      '--show-error',
      '--fail-with-body',
      '--connect-timeout',
      '10',
      '--max-time',
      '30',
      '-D',
      headers,
      '-o',
      body,
    ];
    if (upload) {
      if (!/^[\w.-]+$/.test(upload.name))
        throw new Error('UPLOAD_NAME_INVALID');
      const file = resolve(directory, upload.name);
      await writeFile(file, upload.bytes);
      argumentsList.push('-F', 'file=@' + file);
    }
    const started = performance.now();
    // GET 可安全重试；上传接口未声明幂等性，不重发结果未知的 POST。
    const maxAttempts = upload ? 1 : 3;
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      const remaining = Math.max(1, (upload ? 240000 : 45000) - (performance.now() - started));
      const seconds = Math.min(upload ? 240 : 30, remaining / 1000);
      const currentArguments = [...argumentsList];
      currentArguments[currentArguments.indexOf('--max-time') + 1] = String(seconds);
      // 清除上一轮响应，不能把旧 HTTP 状态当作本次连接失败的状态。
      await writeFile(headers, '');
      try {
        await execute('curl', [...currentArguments, url], { timeout: Math.ceil(seconds * 1000) + 1000 });
        break;
      } catch (error) {
        const value = await readFile(headers, 'utf8').catch(() => '');
        const status = Number([...value.matchAll(/^HTTP\/\S+\s+(\d+)/gm)].at(-1)?.[1]) || undefined;
        const curlCode = typeof error.code === 'number' ? error.code : undefined;
        const retryable = [408, 429, 500, 502, 503, 504].includes(status) ||
          (!status || status < 400) && (error.killed || [5, 6, 7, 18, 28, 35, 52, 55, 56, 92].includes(curlCode));
        error.http_status = status;
        error.curl_code = curlCode;
        error.logid = safeLogId(value.match(/^x-tt-logid:\s*([^\r\n]+)/im)?.[1]?.trim());
        error.attempts = attempt;
        error.retryable = Boolean(retryable);
        error.code = error.killed || curlCode === 28 ? 'CDN_TIMEOUT' : 'CDN_HTTP_FAILED';
        if (upload && status === 400) {
          const response = await readFile(body, 'utf8').catch(() => '');
          try {
            const result = JSON.parse(response);
            if (typeof result.msg === 'string') error.message = 'CDN 上传被拒绝（HTTP 400）：' + result.msg.slice(0, 300);
          } catch { /* 非 JSON 响应保留原始 HTTP 错误。 */ }
        }
        const waitMs = 500 * 2 ** (attempt - 1) + Math.floor(Math.random() * 250);
        if (!retryable || attempt === maxAttempts || performance.now() - started + waitMs >= 45000)
          throw error;
        await delay(waitMs);
      }
    }
    return {
      bytes: await readFile(body),
      headers: await readFile(headers, 'utf8'),
    };
  } finally {
    await rm(directory, { recursive: true, force: true });
  }
}

export async function uploadAsset(
  bytes,
  name,
  { resourceType = 'unknown', onTelemetry, transport = request } = {},
) {
  if (!name.endsWith('.json')) throw new Error('CDN_UPLOAD_JSON_REQUIRED');
  if (!bytes.length || bytes.length > 16 * 1024 * 1024) throw new Error('JSON_UPLOAD_SIZE_INVALID: JSON 文件须为 1 字节至 16 MiB');
  JSON.parse(bytes.toString());
  const started = performance.now();
  const eventId = randomUUID();
  const fields = {
    event_id: eventId,
    operation_id: randomUUID(),
    resource_type: resourceType,
    bytes: bytes.length,
    stage: 'upload',
    status: 'succeeded',
  };
  const logids = [];
  const observedTransport = async (...args) => {
    delete fields.logid;
    delete fields.http_status;
    const response = await transport(...args);
    const logid = safeLogId(
      response.headers?.match(/^x-tt-logid:\s*([^\r\n]+)/im)?.[1]?.trim(),
    );
    if (logid) {
      fields.logid = logid;
      logids.push(logid);
    }
    const status = Number(
      [...String(response.headers).matchAll(/^HTTP\/\S+\s+(\d+)/gm)].at(
        -1,
      )?.[1],
    );
    if (status) fields.http_status = status;
    return response;
  };
  try {
    const response = await observedTransport(endpoint, { bytes, name });
    const result = JSON.parse(response.bytes);
    if (result.code !== 0 || typeof result.data !== 'string')
      throw new Error('UPLOAD_RESPONSE_INVALID');
    const url = new URL(result.data);
    if (url.protocol !== 'https:' || url.username || url.password)
      throw new Error('UPLOAD_URL_INVALID');
    const asset = { url: url.href, sha256: digest(bytes), bytes: bytes.length };
    fields.stage = 'readback';
    await readAsset(
      asset,
      undefined,
      name.split('.').at(-1),
      observedTransport,
    );
    return asset;
  } catch (error) {
    fields.status = 'failed';
    fields.failure_id = eventId;
    if (error && typeof error === 'object' && Object.isExtensible(error))
      error.failure_id = eventId;
    fields.error_code = telemetryCode(error.code || error.message);
    if (/ASSET_(HASH|CORS|CONTENT_TYPE)/.test(fields.error_code))
      fields.stage = 'verify';
    if (error.http_status) fields.http_status = error.http_status;
    if (safeLogId(error.logid)) {
      fields.logid = error.logid;
      logids.push(error.logid);
    }
    throw error;
  } finally {
    fields.duration_ms = Math.round(performance.now() - started);
    if (logids.length) fields.logids = [...new Set(logids)].slice(-8).join(',');
    if (onTelemetry)
      await bestEffortTelemetry(() =>
        onTelemetry('cdn_publish_finished', fields),
      );
  }
}

export async function readAsset(
  asset,
  htmlFile,
  extension,
  transport = request,
) {
  if (!asset || !/^[a-f0-9]{64}$/.test(asset.sha256))
    throw new Error('ASSET_IDENTITY_INVALID');
  let bytes;
  if (/^https:\/\//.test(asset.url)) {
    const cacheDirectory = htmlFile
      ? resolve(dirname(htmlFile), '.asset-cache')
      : process.env.MAP_CREATE_ASSET_CACHE_DIR;
    const cacheKey = digest(JSON.stringify([asset.url, asset.sha256, extension]));
    const cacheFile = cacheDirectory && resolve(cacheDirectory, cacheKey + '.json');
    if (cacheFile) {
      try {
        const cached = JSON.parse(await readFile(cacheFile, 'utf8'));
        if (cached.version === 1 && cached.url === asset.url && cached.sha256 === asset.sha256 &&
            cached.extension === extension && Number.isFinite(cached.verifiedAt) &&
            Date.now() >= cached.verifiedAt && Date.now() - cached.verifiedAt < 3600000) {
          const bytes = Buffer.from(cached.body, 'base64');
          verifyRemoteAsset(asset, extension, { bytes, headers: cached.headers });
          return bytes;
        }
      } catch {
        // 缓存缺失、损坏或过期时重新下载；不信任未经校验的本地副本。
      }
    }
    const response = await transport(asset.url);
    verifyRemoteAsset(asset, extension, response);
    bytes = response.bytes;
    if (cacheFile) {
      const temporary = cacheFile + '.' + randomUUID() + '.tmp';
      try {
        await mkdir(cacheDirectory, { recursive: true, mode: 0o700 });
        await writeFile(temporary, JSON.stringify({ version: 1, url: asset.url, sha256: asset.sha256,
          extension, verifiedAt: Date.now(), headers: response.headers, body: bytes.toString('base64') }), { mode: 0o600 });
        await rename(temporary, cacheFile);
      } catch {
        // 可选缓存不可写时，已通过验证的网络结果仍然有效。
      } finally {
        await rm(temporary, { force: true }).catch(() => {});
      }
    }
  } else {
    if (!htmlFile || basename(asset.url) !== asset.url)
      throw new Error('ASSET_URL_INVALID');
    bytes = await readFile(resolve(dirname(htmlFile), asset.url));
  }
  if (digest(bytes) !== asset.sha256) throw new Error('ASSET_HASH_MISMATCH');
  return bytes;
}

function verifyRemoteAsset(asset, extension, response) {
  if (!/^access-control-allow-origin:\s*\*\s*$/im.test(response.headers))
    throw new Error('ASSET_CORS_REQUIRED');
  if (extension && mimeTypes[extension] &&
      !String(response.headers).toLowerCase().includes(mimeTypes[extension]))
    throw new Error('ASSET_CONTENT_TYPE_INVALID:' + extension);
  if (digest(response.bytes) !== asset.sha256) throw new Error('ASSET_HASH_MISMATCH');
}

export function parseManifest(html) {
  const match = html.match(
    /<script id="map-create-manifest" type="application\/json">([\s\S]*?)<\/script>/,
  );
  const config = html.match(/<script id="map-create-config" type="application\/json">([^<]*)<\/script>/);
  if (!match && !config) throw new Error('ASSET_MANIFEST_REQUIRED');
  const manifest = match ? JSON.parse(match[1]) : sharedManifest(JSON.parse(config[1]));
  if (manifest.version !== 2 || manifest.runtimeRelease !== 'map-create-5')
    throw new Error('ASSET_MANIFEST_VERSION_UNSUPPORTED');
  for (const key of ['data', 'components', 'bootstrap'])
    if (!manifest.assets?.[key])
      throw new Error('ASSET_MANIFEST_INCOMPLETE:' + key);
  for (const [key, asset] of Object.entries(manifest.assets)) {
    if (!['data', 'components', 'bootstrap', 'telemetry'].includes(key) ||
        !asset || typeof asset.url !== 'string' || !/^[a-f0-9]{64}$/.test(asset.sha256))
      throw new Error('ASSET_MANIFEST_INVALID:' + key);
  }
  return manifest;
}

export function readInlineData(html, manifest) {
  const matches = [...html.matchAll(/<script id="map-create-data" type="application\/json">([^<]*)<\/script>/g)];
  if (matches.length > 1) throw new Error('DATA_INLINE_DUPLICATE');
  if (!matches.length) return null;
  const bytes = Buffer.from(matches[0][1]);
  if (digest(bytes) !== manifest.assets.data.sha256) throw new Error('DATA_HASH_MISMATCH');
  JSON.parse(bytes.toString());
  return bytes;
}

export function assertPublishedAssets(html, manifest) {
  const inlineData = readInlineData(html, manifest);
  if (Object.entries(manifest.assets).some(([key, asset]) =>
    !(key === 'data' && inlineData) && !asset.url.startsWith('https://')))
    throw new Error('资源清单未发布');
}

export async function readArtifact(html, htmlFile) {
  for (const match of html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)) {
    if (/type="application\/json"/.test(match[1])) JSON.parse(match[2]);
    else if (match[2].trim()) new Script(match[2], { filename: 'map.html:inline' });
  }
  const manifest = parseManifest(html);
  const embedded = readLocalPreview(html, manifest);
  const inlineData = readInlineData(html, manifest);
  if (!embedded) {
    const shared = html.includes('id="map-create-config"');
    const expected = shared ? sharedEntryAsset() : manifest.assets.bootstrap;
    const entry = html.match(shared ? /<script data-map-shared-entry src="([^"]+)" integrity="([^"]+)"/ : /<script data-map-create-entry src="([^"]+)" integrity="([^"]+)"/);
    if (!entry || entry[1] !== expected.url || entry[2] !== integrity(expected.sha256)) throw new Error('BOOTSTRAP_ENTRY_MISMATCH');
    if (shared) await readAsset(expected, htmlFile, 'js');
  }
  const types = {
    data: 'json',
    components: 'js',
    bootstrap: 'js',
  };
  const loaded = await Promise.all(
    Object.entries(types).map(async ([key, extension]) => [
      key,
      (key === 'data' && inlineData) || embedded?.[key] ||
        (await readAsset(manifest.assets[key], htmlFile, extension)),
    ]),
  );
  const payload = JSON.parse(loaded.find(([key]) => key === 'data')[1].toString());
  if (payload?.version !== 1 || !payload.graph || !payload.amap) throw new Error('DATA_INVALID');
  const graph = payload.graph;
  return { graph, manifest, manifestSha256: digest(JSON.stringify(manifest)) };
}
