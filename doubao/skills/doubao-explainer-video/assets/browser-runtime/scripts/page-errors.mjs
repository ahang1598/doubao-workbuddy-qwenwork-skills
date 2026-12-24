// Observe failures before navigation, including top-level dependency errors.
export function watchPageErrors(page) {
  const errors = [];
  let rejectFailure;
  const failure = new Promise((_, reject) => {rejectFailure = reject;});
  failure.catch(() => {}); // Retain failures that occur between awaited operations.
  const fail = (message) => {
    const error = message instanceof Error ? message : new Error(String(message));
    errors.push(error.message);
    if (errors.length === 1) rejectFailure(error);
  };
  const listeners = {
    pageerror: (error) => fail(`[PAGE_ERROR] ${error.stack || error.message || error}`),
    console: (message) => {if (message.type() === 'error') fail(`[PAGE_CONSOLE_ERROR] ${message.text()}`);},
    requestfailed: (request) => fail(`[RESOURCE_FAILED] ${request.url()}: ${request.failure()?.errorText || 'Request failed'}`),
    response: (response) => {if (response.status() >= 400) fail(`[RESOURCE_HTTP_ERROR] HTTP ${response.status()}: ${response.url()}`);},
  };
  for (const [event, handler] of Object.entries(listeners)) page.on(event, handler);
  return {
    errors, fail,
    assertHealthy() {if (errors.length) throw new Error(errors.join('\n'));},
    async race(operation, label, timeoutMs = 30000) {
      let timer;
      try {
        return await Promise.race([operation, failure, new Promise((_, reject) => {
          timer = setTimeout(() => reject(new Error(`[RENDER_TIMEOUT] ${label} did not finish within ${timeoutMs}ms.${errors.length ? `\n${errors.join('\n')}` : ''}`)), timeoutMs);
        })]);
      } finally {clearTimeout(timer);}
    },
    stop() {for (const [event, handler] of Object.entries(listeners)) page.off(event, handler);},
  };
}
