(() => {
  const root = document.documentElement;
  const mediaQuery = globalThis.matchMedia("(prefers-color-scheme: dark)");
  const apply = Reflect.apply;
  const isArray = Array.isArray;
  const hasOwn = Object.hasOwn;
  const parentWindow = globalThis.parent;
  const stringify = JSON.stringify;
  const parse = JSON.parse;
  const encode = TextEncoder.prototype.encode.bind(new TextEncoder());
  const initialStateElement = document.getElementById(
    "codex-visualization-widget-state",
  );
  const initialGlobals = parse(initialStateElement?.textContent ?? "{}");
  initialStateElement?.remove();
  /** @type {Record<string, unknown> | null} */
  let state = initialGlobals.widgetState ?? null;
  const statePersistence = initialGlobals.statePersistence ?? "none";
  let nextStateRequestId = 0;
  /** @type {Map<number, { resolve: () => void; reject: (error: Error) => void; timeout: ReturnType<typeof globalThis.setTimeout>; serializedState: string }>} */
  const pendingStateWrites = new Map();
  const persistenceError = () =>
    Object.assign(
      new Error("The host could not persist the widget state update"),
      {
        code: -32000,
        data: { code: "widget_state_persistence_failed", retryable: false },
      },
    );
  /**
   * @param {object} prototype
   * @param {string} property
   */
  const getPrototypeGetter = (prototype, property) => {
    // oxlint-disable-next-line typescript/unbound-method -- invoked through captured Reflect.apply
    const getter = Object.getOwnPropertyDescriptor(prototype, property)?.get;
    if (getter == null) {
      throw new Error(`Missing ${property} getter`);
    }
    return getter;
  };
  const getMessageData = getPrototypeGetter(MessageEvent.prototype, "data");
  const getMessagePorts = getPrototypeGetter(MessageEvent.prototype, "ports");
  const getMessageSource = getPrototypeGetter(MessageEvent.prototype, "source");
  // oxlint-disable-next-line typescript/unbound-method -- captured before the untrusted fragment runs
  const addHostMessageListener = MessagePort.prototype.addEventListener;
  // oxlint-disable-next-line typescript/unbound-method -- captured before the untrusted fragment runs
  const postHostMessage = MessagePort.prototype.postMessage;
  // oxlint-disable-next-line typescript/unbound-method -- captured before the untrusted fragment runs
  const startHostPort = MessagePort.prototype.start;
  // oxlint-disable-next-line typescript/unbound-method -- captured before the untrusted fragment runs
  const stopMessagePropagation = Event.prototype.stopImmediatePropagation;
  /** @type {MessagePort | null} */
  let hostPort = null;
  const postToHost = (type, payload) => {
    if (hostPort != null) {
      apply(postHostMessage, hostPort, [{ type, ...payload }]);
    }
  };
  // The preview shell owns image writes. Match the Page host's one trusted
  // menu click, then pass only that PNG over a single-use reply port. Capture
  // the browser methods before the authored fragment can replace them.
  if (initialGlobals.copyCapability) {
    // oxlint-disable-next-line typescript/unbound-method -- called with captured Reflect.apply
    const path = Event.prototype.composedPath;
    // oxlint-disable-next-line typescript/unbound-method -- called with captured Reflect.apply
    const matches = Element.prototype.matches;
    const label = getPrototypeGetter(Node.prototype, "textContent");
    const phase = getPrototypeGetter(Event.prototype, "eventPhase");
    const now = performance.now.bind(performance);
    const send = parentWindow.postMessage.bind(parentWindow);
    const Channel = MessageChannel;
    let click;
    globalThis.addEventListener(
      "click",
      (event) => {
        if (!event.isTrusted) return;
        click = undefined;
        const nodes = apply(path, event, []);
        for (let i = 0; i < nodes.length; i++) {
          const node = nodes[i];
          if (
            node instanceof Element &&
            apply(matches, node, [
              '[role="menu"]:popover-open > button[role="menuitem"][data-dashboard-action="copyImage"]:enabled:not([aria-disabled="true"])',
            ]) &&
            apply(label, node, []) === "Copy as image"
          ) {
            click = { event, used: false, expires: now() + 5000 };
            return;
          }
        }
      },
      true,
    );
    globalThis.addEventListener(
      "visualization-copy-image",
      (event) => {
        const current = click;
        if (
          !current ||
          current.used ||
          !current.event.isTrusted ||
          !apply(phase, current.event, [])
        )
          return;
        current.used = true;
        const { port1, port2 } = new Channel();
        const receipt = new Promise((resolve, reject) => {
          const timer = globalThis.setTimeout(() => {
            port1.close();
            resolve(false);
          }, 5500);
          port1.onmessage = ({ data }) => {
            globalThis.clearTimeout(timer);
            port1.close();
            if (data !== true && current !== click)
              reject(new Error("Copy superseded"));
            else resolve(data === true ? undefined : false);
          };
        });
        // In WebKit only a window message sent during the click, before PNG
        // encoding or a MessagePort hop, carries the browser's user gesture.
        send(
          {
            type: "dashboard-copy-image",
            capability: initialGlobals.copyCapability,
          },
          "*",
          [port2],
        );
        event.detail.respondWith(receipt);
        Promise.resolve(event.detail.png).then(
          (png) =>
            port1.postMessage(
              current === click && now() <= current.expires ? png : null,
            ),
          () => port1.postMessage(null),
        );
      },
      true,
    );
  }
  const openExternal = ({ href }) => {
    if (globalThis.navigator.userActivation?.isActive === true) {
      postToHost("open-external", { href });
    }
  };
  const sendFollowUpMessage = ({ context, prompt, title }) => {
    if (globalThis.navigator.userActivation?.isActive === true) {
      postToHost("follow-up", { context, prompt, title });
    }
    return Promise.resolve();
  };
  /**
   * @param {Record<string, unknown> | ((previous: Record<string, unknown> | null) => Record<string, unknown>)} next
   * @returns {Promise<void>}
   */
  const setWidgetState = async (next) => {
    const nextState = typeof next === "function" ? next(state) : next;
    if (
      nextState == null ||
      typeof nextState !== "object" ||
      isArray(nextState)
    ) {
      throw new TypeError("Widget state must be a JSON object");
    }
    const inputState = stringify(
      nextState,
      (_key, /** @type {unknown} */ value) => {
        if (
          typeof value === "undefined" ||
          typeof value === "function" ||
          typeof value === "symbol" ||
          (typeof value === "number" && !Number.isFinite(value))
        ) {
          throw new TypeError("Widget state must be a JSON object");
        }
        return value;
      },
    );
    const parsedState = parse(inputState);
    if (
      parsedState == null ||
      typeof parsedState !== "object" ||
      isArray(parsedState)
    ) {
      throw new TypeError("Widget state must be a JSON object");
    }
    const storedState = {
      modelContent: null,
      privateContent: null,
      ...parsedState,
    };
    const serializedState = stringify(storedState);
    if (encode(serializedState).length > 16 * 1024) {
      throw new TypeError(
        "Widget state must be a JSON object of at most 16 KiB",
      );
    }
    if (
      hasOwn(storedState, "imageIds") &&
      (!isArray(storedState.imageIds) ||
        storedState.imageIds.some(
          (/** @type {unknown} */ id) => typeof id !== "string",
        ))
    ) {
      throw new TypeError("Widget state imageIds must be an array of strings");
    }
    if (storedState.imageIds?.length > 0) {
      throw Object.assign(
        new TypeError("Visualization state does not support image attachments"),
        { code: -32602, data: { code: "images_unsupported" } },
      );
    }
    state = storedState;
    globalThis.openai.widgetState = state;
    globalThis.dispatchEvent(
      new CustomEvent("openai:set_globals", {
        detail: { globals: { widgetState: state } },
      }),
    );
    if (statePersistence === "none") {
      throw persistenceError();
    }
    const id = ++nextStateRequestId;
    return new Promise((resolve, reject) => {
      const timeout = globalThis.setTimeout(() => {
        pendingStateWrites.delete(id);
        reject(persistenceError());
      }, 30_000);
      pendingStateWrites.set(id, { resolve, reject, timeout, serializedState });
      postToHost("widget-state-write", { id, state: serializedState });
    });
  };
  const bindingElement = document.getElementById("codex-visualization-bindings");
  const mockElement = document.getElementById("codex-connector-mocks");
  const fileElement = document.getElementById("codex-preview-files");
  const connectorGlobals = {};
  if (bindingElement != null || mockElement != null || fileElement != null) {
    const bindings = parse(bindingElement?.textContent ?? "{}");
    bindingElement?.remove();
    const values = new Map();
    for (const [name, binding] of Object.entries(bindings)) {
      if (binding.type === "json") values.set(name, structuredClone(binding.value));
    }
    const pending = [bindings];
    while (pending.length) {
      const object = pending.pop();
      Object.freeze(object);
      for (const child of Object.values(object)) {
        if (child !== null && typeof child === "object") pending.push(child);
      }
    }
    const updates = [];
    if (mockElement != null) {
      const mocks = Object.entries(parse(mockElement.textContent));
      mockElement.remove();
      for (const [name, value] of mocks) {
        values.set(name, value);
        updates.push({ name, revision: 1, state: "ready", value: { type: "json", value } });
      }
    }
    if (fileElement != null) {
      const files = parse(fileElement.textContent);
      fileElement.remove();
      const blobs = new Map();
      const urls = [];
      for (const [name, binding] of Object.entries(bindings)) {
        if (binding.type !== "file" || !hasOwn(files, binding.path)) continue;
        const file = files[binding.path];
        let blob = blobs.get(binding.path);
        if (blob == null) {
          const bytes = Uint8Array.fromBase64?.(file.base64) ??
            Uint8Array.from(atob(file.base64), (char) => char.charCodeAt(0));
          blob = new Blob([bytes], { type: file.mimeType });
          blobs.set(binding.path, blob);
        }
        const url = URL.createObjectURL(blob);
        urls.push(url);
        values.set(name, { name: file.name, blob, url });
        updates.push({ name, revision: 1, state: "ready", value: { type: "file", ...file } });
      }
      globalThis.addEventListener("pagehide", (event) => {
        // A persisted pagehide can restore this same document and its subscriptions.
        if (event.persisted) return;
        for (const url of urls) URL.revokeObjectURL(url);
        urls.length = 0;
      });
    }
    if (mockElement != null || fileElement != null) connectorGlobals.visualizationData = { updates };
    connectorGlobals.visualization = {
      get bindings() {
        return bindings;
      },
      /** @param {string} name @param {(value: unknown) => void} callback */
      onData(name, callback) {
        if (typeof callback !== "function") {
          throw new TypeError("onData requires a callback");
        }
        try {
          callback(values.get(name));
        } catch (error) {
          // oxlint-disable-next-line no-console -- Keep authored callback failures local.
          console.error("Live visualization data callback failed", error);
        }
        // A static preview delivers the current value once per subscription.
        return () => {};
      },
    };
  }
  const syncTheme = () => {
    const theme = mediaQuery.matches ? "dark" : "light";
    root.dataset.theme = theme;
    globalThis.openai = {
      ...globalThis.openai,
      ...connectorGlobals,
      openExternal,
      sendFollowUpMessage,
      setWidgetState,
      theme,
      visualizationStyleVariables: {},
      visualizationTheme: theme,
      widgetState: state,
      statePersistence,
      stateModelContext: "none",
    };
    globalThis.dispatchEvent(
      new CustomEvent("openai:set_globals", {
        detail: { globals: globalThis.openai },
      }),
    );
  };
  const sendHeight = () => {
    postToHost("height", {
      height: Math.ceil(
        Math.max(
          document.body.scrollHeight,
          document.body.getBoundingClientRect().height,
        ),
      ),
    });
  };

  globalThis.addEventListener(
    "message",
    (event) => {
      const data = apply(getMessageData, event, []);
      const ports = apply(getMessagePorts, event, []);
      const source = apply(getMessageSource, event, []);
      if (
        hostPort != null ||
        source !== parentWindow ||
        typeof data !== "object" ||
        data?.type !== "codex-visualization-initialize" ||
        !isArray(ports) ||
        ports.length !== 1
      ) {
        return;
      }
      apply(stopMessagePropagation, event, []);
      const nextHostPort = ports[0];
      try {
        apply(addHostMessageListener, nextHostPort, [
          "message",
          (event) => {
            const data = apply(getMessageData, event, []);
            if (typeof data === "object" && data?.type === "measure") {
              sendHeight();
            } else if (
              typeof data === "object" &&
              data?.type === "widget-state-result"
            ) {
              /** @type {unknown} */
              const id = data.id;
              if (typeof id !== "number") {
                return;
              }
              const pending = pendingStateWrites.get(id);
              if (pending != null) {
                pendingStateWrites.delete(id);
                globalThis.clearTimeout(pending.timeout);
                if (data.ok === true) {
                  pending.resolve();
                } else {
                  pending.reject(persistenceError());
                }
              }
            }
          },
        ]);
        apply(startHostPort, nextHostPort, []);
      } catch {
        return;
      }
      hostPort = nextHostPort;
      for (const [id, { serializedState }] of pendingStateWrites) {
        postToHost("widget-state-write", { id, state: serializedState });
      }
      sendHeight();
    },
    { capture: true },
  );
  document.currentScript?.remove();
  mediaQuery.addEventListener("change", syncTheme);
  globalThis.addEventListener("click", (event) => {
    if (event.defaultPrevented) {
      return;
    }
    let element = null;
    if (event.target instanceof globalThis.Element) {
      element = event.target;
    } else if (event.target instanceof globalThis.Node) {
      element = event.target.parentElement;
    }
    const link = element?.closest("a[href]");
    const href = link?.getAttribute("href");
    if (href == null) {
      return;
    }
    if (href.startsWith("#")) {
      let id;
      try {
        id = decodeURIComponent(href.slice(1));
      } catch {
        return;
      }
      const target = id.length === 0 ? root : document.getElementById(id);
      if (
        target == null ||
        globalThis.navigator.userActivation?.isActive !== true
      ) {
        return;
      }
      event.preventDefault();
      postToHost("scroll-to", {
        top: target.getBoundingClientRect().top + globalThis.scrollY,
      });
      return;
    }
    event.preventDefault();
    openExternal({ href });
  });
  new ResizeObserver(sendHeight).observe(document.body);
  syncTheme();
})();
