(() => {
  if (document.currentScript?.dataset.mapCreateCancelled === 'true') return;
  if (window.mapCreateBootstrapStart) return;
  window.mapCreateBootstrapStart = async () => {
    const root = document.documentElement;
    if (root.dataset.captureError) return;
    window.mapCreateGraph = undefined;
    const attempt = window.mapCreateLoadAttempt;
    const mask = document.getElementById('map-loading');
    const controller = new AbortController();
    const assertActive = () => {
      if (controller.signal.aborted) throw controller.signal.reason;
      if (attempt !== window.mapCreateLoadAttempt) throw new Error('LOAD_SUPERSEDED');
    };
    window.mapCreateAbortLoading = code => controller.abort(new Error(code));
    const deadline = setTimeout(
      () =>
        controller.abort(
          new Error(
            root.dataset.mapSizeState === 'waiting'
              ? 'MAP_SIZE_TIMEOUT'
              : 'RESOURCE_TIMEOUT',
          ),
        ),
      45000,
    );
    const pending = new Set();
    const resources = new Set();
    const localAssets = document.getElementById('map-create-local-assets');
    let embedded = null;
    const localUrls = [];
    window.mapCreateReleaseResources = () => {
      controller.abort(new Error('RETRY_REQUESTED'));
      for (const node of resources) {
        node.dataset.mapCreateCancelled = 'true';
        node.remove();
      }
      resources.clear();
      for (const url of localUrls.splice(0)) URL.revokeObjectURL(url);
    };
    const assetUrl = (asset, kind) => {
      if (!embedded?.[kind]) return asset.url;
      const bytes = Uint8Array.from(atob(embedded[kind]), value =>
        value.charCodeAt(0),
      );
      const url = URL.createObjectURL(
        new Blob([bytes], {
          type:
            kind === 'data'
                ? 'application/json'
                : 'text/javascript',
        }),
      );
      localUrls.push(url);
      return url;
    };
    const integrity = hash =>
      'sha256-' +
      btoa(
        hash
          .match(/../g)
          .map(value => String.fromCharCode(parseInt(value, 16)))
          .join(''),
      );
    const waitToRetry = ms => new Promise((resolve, reject) => {
      if (controller.signal.aborted) return reject(controller.signal.reason);
      const abort = () => {
        clearTimeout(timer);
        reject(controller.signal.reason);
      };
      const timer = setTimeout(() => {
        controller.signal.removeEventListener('abort', abort);
        resolve();
      }, ms);
      controller.signal.addEventListener('abort', abort, { once: true });
    });
    const retry = async (operation, canRetry) => {
      for (let count = 0; ; count++) {
        assertActive();
        try {
          return await operation();
        } catch (error) {
          if (count >= 2 || controller.signal.aborted || !canRetry(error)) throw error;
          await waitToRetry(500 * 2 ** count);
        }
      }
    };
    const loadOnce = (asset, kind) =>
      new Promise((resolve, reject) => {
        const report = window.mapCreateTelemetry?.resource(kind);
        if (controller.signal.aborted) {
          report?.(controller.signal.reason, { cancelled: true });
          reject(controller.signal.reason);
          return;
        }
        const node = document.createElement('script');
        pending.add(node);
        resources.add(node);
        node.dataset.mapCreateAttempt = String(attempt);
        node.src = assetUrl(asset, kind);
        node.async = true;
        node.integrity = integrity(asset.sha256);
        node.crossOrigin = 'anonymous';
        const cleanup = () => {
          pending.delete(node);
          controller.signal.removeEventListener('abort', abort);
          node.onload = null;
          node.onerror = null;
        };
        const abort = () => {
          report?.(controller.signal.reason, { cancelled: true });
          cleanup();
          node.dataset.mapCreateCancelled = 'true';
          node.remove();
          reject(controller.signal.reason);
        };
        node.onload = () => {
          report?.();
          cleanup();
          resolve();
        };
        node.onerror = () => {
          cleanup();
          resources.delete(node);
          node.remove();
          const error = new Error('RESOURCE_LOAD_FAILED:' + kind);
          report?.(error);
          reject(error);
        };
        controller.signal.addEventListener('abort', abort, { once: true });
        document.head.append(node);
      });
    // 每次仍使用相同 URL、版本与 SRI；自动恢复临时加载错误，不替换资源。
    const load = (asset, kind) => retry(() => loadOnce(asset, kind),
      error => error.message === 'RESOURCE_LOAD_FAILED:' + kind);
    const waitForSize = () =>
      new Promise((resolve, reject) => {
        if (controller.signal.aborted) {
          reject(controller.signal.reason);
          return;
        }
        const map = document.getElementById('map');
        let observer;
        let frameId;
        const cleanup = () => {
          observer?.disconnect();
          cancelAnimationFrame(frameId);
          controller.signal.removeEventListener('abort', abort);
        };
        const abort = () => {
          cleanup();
          reject(controller.signal.reason);
        };
        const measure = () => {
          const bounds = map.getBoundingClientRect();
          if (bounds.width > 0 && bounds.height > 0) {
            root.dataset.mapSizeState = 'ready';
            cleanup();
            resolve();
          } else {
            root.dataset.mapSizeState = 'waiting';
          }
        };
        observer = new ResizeObserver(() => {
          cancelAnimationFrame(frameId);
          frameId = requestAnimationFrame(measure);
        });
        controller.signal.addEventListener('abort', abort, { once: true });
        observer.observe(map);
        measure();
      });
    window.mapCreateWaitForSize = waitForSize;
    try {
      let manifest;
      try {
        embedded = localAssets ? JSON.parse(localAssets.textContent) : null;
        manifest = JSON.parse(document.getElementById('map-create-manifest').textContent);
      } catch {
        throw new Error('RESOURCE_MANIFEST_INVALID:json');
      }
      if (manifest?.version !== 2 || manifest.runtimeRelease !== 'map-create-5')
        throw new Error('RESOURCE_RELEASE_MISMATCH');
      const inlineNodes = document.querySelectorAll('script#map-create-data');
      if (inlineNodes.length > 1) throw new Error('DATA_INLINE_DUPLICATE');
      const inlineData = inlineNodes[0];
      if (inlineData && inlineData.type !== 'application/json') throw new Error('DATA_INVALID');
      for (const kind of ['data', 'components', 'bootstrap']) {
        const asset = manifest.assets?.[kind];
        if (!asset || !/^[a-f0-9]{64}$/.test(asset.sha256 || '') || typeof asset.url !== 'string')
          throw new Error('RESOURCE_MANIFEST_INVALID:' + kind);
        if (kind === 'data' && inlineData) continue;
        let pathname;
        try {
          pathname = new URL(asset.url, location.href).pathname;
        } catch {
          throw new Error('RESOURCE_URL_INVALID:' + kind);
        }
        const extension = kind === 'data' ? '.json' : '.js';
        if (!pathname.endsWith(extension))
          throw new Error('RESOURCE_URL_INVALID:' + kind);
      }
      root.dataset.bootstrapPhase = 'resources';
      const reportData = window.mapCreateTelemetry?.resource('data');
      let dataStatus;
      const [data] = await Promise.all([
        retry(async () => {
          let bytes;
          if (inlineData) {
            bytes = new TextEncoder().encode(inlineData.textContent);
          } else {
            const response = await fetch(assetUrl(manifest.assets.data, 'data'), {
              signal: controller.signal,
            });
            dataStatus = response.status;
            if (!response.ok) throw Object.assign(new Error('DATA_HTTP_' + response.status), { httpStatus: response.status });
            bytes = await response.arrayBuffer();
          }
          const hash = await mapCreateSha256(bytes);
          if (hash !== manifest.assets.data.sha256)
            throw new Error('DATA_HASH_MISMATCH');
          try {
            return JSON.parse(new TextDecoder().decode(bytes));
          } catch {
            throw new Error('DATA_INVALID');
          }
        }, error => error instanceof TypeError || [408, 429, 500, 502, 503, 504].includes(error.httpStatus)).then(data => {
          reportData?.(null, { httpStatus: dataStatus });
          return data;
        }).catch(error => {
          reportData?.(error, {
            httpStatus: dataStatus,
            cancelled: controller.signal.aborted,
          });
          throw error;
        }),
        load(manifest.assets.components, 'components'),
      ]);
      assertActive();
      if (data?.version !== 1 || !data.graph || !data.amap)
        throw new Error('DATA_INVALID');
      window.mapCreateGraph = data.graph;
      window.mapCreateAMapConfig = data.amap;
      document.getElementById('title').textContent = data.graph.title || '';
      const sources = document.getElementById('sources');
      sources.replaceChildren(document.createTextNode('来源：'));
      for (const [index, source] of (data.graph.sources || []).entries()) {
        if (index) sources.append(document.createTextNode(' · '));
        const label = source.title || source.id;
        let url;
        try { url = new URL(source.url); } catch { /* Plain source label. */ }
        if (url && ['http:', 'https:'].includes(url.protocol)) {
          const link = document.createElement('a');
          link.textContent = label; link.href = url.href;
          link.target = '_blank'; link.rel = 'noreferrer'; sources.append(link);
        } else sources.append(document.createTextNode(label));
      }
      if (!data.graph.sources?.length) sources.append(document.createTextNode('用户输入与地图配置'));
      root.dataset.bootstrapPhase = 'container-size';
      await waitForSize();
      assertActive();
      root.dataset.bootstrapPhase = 'runtime';
      window.mapCreateRunRuntime();
      assertActive();
      if (!window.mapCreateStarted) throw new Error('RUNTIME_START_MISSING');
      await Promise.race([
        window.mapCreateStarted.then(async () => {
          assertActive();
          await waitForSize();
          // Production startup confirms mounting, not layout convergence.
          assertActive();
        }),
        new Promise((resolve, reject) =>
          controller.signal.addEventListener(
            'abort',
            () => reject(controller.signal.reason),
            { once: true },
          ),
        ),
      ]);
      assertActive();
      if (root.dataset.captureError) throw new Error(root.dataset.captureError);
      if (!window.mapCreateRuntime?.map || !window.mapCreateRuntime?.layer)
        throw new Error('RUNTIME_START_MISSING');
      const bounds = document.getElementById('map').getBoundingClientRect();
      if (!bounds.width || !bounds.height) throw new Error('NO_MAP_SIZE');
      mask.hidden = true;
      root.dataset.bootstrapPhase = 'ready';
      document.documentElement.dataset.captureState = 'ready';
      window.mapCreateTelemetry?.ready();
      clearTimeout(window.mapCreateBootstrapDeadline);
    } catch (error) {
      controller.abort(error);
      for (const node of pending) node.remove();
      if (attempt !== window.mapCreateLoadAttempt) return;
      await window.mapCreateFail(
        error.code || error.message || 'RESOURCE_LOAD_FAILED',
        error.message === 'MAP_SIZE_TIMEOUT'
          ? '地图容器尺寸暂不可用（MAP_SIZE_TIMEOUT）。请展开预览或调整窗口大小后重新加载。'
          : /^RESOURCE_(MANIFEST|URL)_INVALID/.test(error.message)
            ? `地图资源信息无效（${error.message}）。请让助手重新生成这张地图。`
            : `地图初始化失败（${error.message || 'RESOURCE_LOAD_FAILED'}；阶段：${root.dataset.bootstrapPhase || 'manifest'}）。请保留此错误码。可能涉及资源访问、完整性校验或宿主加载时序，尚不能确定为网络问题。`,
        error,
      );
    } finally {
      clearTimeout(deadline);
      for (const url of localUrls.splice(0)) URL.revokeObjectURL(url);
      if (attempt === window.mapCreateLoadAttempt) {
        delete window.mapCreateAbortLoading;
        delete window.mapCreateWaitForSize;
      }
    }
  };
  window.mapCreateBootstrapRun = window.mapCreateBootstrapStart();
})();
