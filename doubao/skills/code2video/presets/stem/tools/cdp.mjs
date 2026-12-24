// 无依赖的 Chrome DevTools 协议客户端：启动无头 Chromium，在页面里执行 JS。需要 Node 22+（全局 WebSocket）。
// 浏览器查找顺序：环境变量 CHROME_PATH → Playwright 缓存里的 headless shell / Chromium（版本号最大的）→ 系统装的 Chrome、Chromium、Edge → PATH 里的同名命令。
// 安全：页面只画本机生成的内容，用不着网络，所以浏览器是断网的（见 launch）；页面能读的文件只限它所在的目录（见 open）。
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync, existsSync, readdirSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { createServer } from 'node:net';
import { fileURLToPath } from 'node:url';
import { tmpdir, homedir, platform } from 'node:os';
import path from 'node:path';

function playwrightCandidates() {
  const h = homedir();
  const roots = [process.env.PLAYWRIGHT_BROWSERS_PATH, path.join(h, 'Library/Caches/ms-playwright'), path.join(h, '.cache/ms-playwright'),
    process.env.LOCALAPPDATA && path.join(process.env.LOCALAPPDATA, 'ms-playwright')].filter(p => p && existsSync(p));
  const rels = {
    shell: ['chrome-headless-shell-mac-arm64/chrome-headless-shell', 'chrome-headless-shell-mac-x64/chrome-headless-shell',
      'chrome-headless-shell-linux64/chrome-headless-shell', 'chrome-headless-shell-win64/chrome-headless-shell.exe'],
    full: ['chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
      'chrome-mac-x64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing', 'chrome-mac/Chromium.app/Contents/MacOS/Chromium',
      'chrome-linux64/chrome', 'chrome-linux/chrome', 'chrome-win64/chrome.exe', 'chrome-win/chrome.exe'],
  };
  const out = [];
  for (const kind of ['shell', 'full']) { // headless shell 优先：启动快、没有多余进程
    for (const root of roots) {
      const re = kind === 'shell' ? /^chromium_headless_shell-(\d+)$/ : /^chromium-(\d+)$/;
      const dirs = readdirSync(root).filter(d => re.test(d)).sort((a, b) => Number(b.match(re)[1]) - Number(a.match(re)[1]));
      for (const d of dirs) for (const rel of rels[kind]) out.push(path.join(root, d, rel));
    }
  }
  return out;
}
const SYSTEM = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Chromium.app/Contents/MacOS/Chromium',
  '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
  '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/snap/bin/chromium',
  '/usr/local/bin/chromium', '/usr/local/bin/chromium-browser', '/usr/local/bin/google-chrome', '/usr/local/bin/google-chrome-stable', '/opt/google/chrome/chrome',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
];

// PATH 里的 chromium、google-chrome（云电脑等 Linux 环境常装在 /usr/local/bin 或别的目录）
function pathCandidates() {
  if (platform() === 'win32') return [];
  const names = ['chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable', 'chrome'];
  return (process.env.PATH || '').split(':').filter(Boolean).flatMap(d => names.map(n => path.join(d, n)));
}

export function chromePath() {
  const p = [process.env.CHROME_PATH, ...playwrightCandidates(), ...SYSTEM, ...pathCandidates()].filter(Boolean).find(c => existsSync(c));
  if (!p) {
    throw new Error('找不到 Chromium 或 Chrome。可以设置环境变量 CHROME_PATH 指向浏览器程序，\n'
      + '或者（征得用户同意后）运行 npx playwright install chromium-headless-shell 下载一个（约 100 MB）。');
  }
  return p;
}

// 片子里有没有 3D 镜头：story.mjs 只在有 three 幕时把 three3d.js 写进 film.html
export const uses3d = film => { try { return readFileSync(film, 'utf8').includes('engine/three3d.js'); } catch { return false; } };

// 页面用的假网址：片子目录里的文件都从这里“伺服”（open 里拦下请求、由本进程读文件回给页面），不经过网络
const ORIGIN = 'https://film.invalid';
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.txt': 'text/plain; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp',
  '.svg': 'image/svg+xml', '.otf': 'font/otf', '.ttf': 'font/ttf', '.woff': 'font/woff', '.woff2': 'font/woff2', '.wav': 'audio/wav' };

// webgl：片子里有 3D 镜头（three.js）时打开。无头浏览器关了显卡（--disable-gpu）就建不起 WebGL，这时改用软件模拟显卡 SwiftShader：
// 不依赖本机显卡，同一帧两次渲染逐字节一致。2D 画布固定走 CPU 光栅化（core.js 的 willReadFrequently），不受这个开关影响
export async function launch({ width = 1920, height = 1080, tmpRoot = tmpdir(), webgl = false } = {}) {
  const exe = chromePath();
  const profile = mkdtempSync(path.join(tmpRoot, 'chrome-'));
  // 断网：所有 http(s) 请求都交给一个只会挂断的本机代理（回环地址也不例外），域名和 IP 一律解析失败，WebRTC 不许直接走 UDP，后台联网关掉。
  // 这样页面里写错的网址、custom.js 里的请求都连不出去，也连不到本机和内网的服务。
  const sink = createServer(s => s.destroy());
  await new Promise((res, rej) => { sink.once('error', rej); sink.listen(0, '127.0.0.1', res); });
  sink.unref();
  const proc = spawn(exe, [
    ...(/headless.shell/i.test(exe) ? [] : ['--headless=new']),
    '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--disable-gpu',
    ...(webgl ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : []),
    '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--mute-audio',
    `--window-size=${width},${height}`, '--force-device-scale-factor=1',
    '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
    `--proxy-server=http://127.0.0.1:${sink.address().port}`, '--proxy-bypass-list=<-loopback>', '--host-resolver-rules=MAP * ~NOTFOUND',
    '--force-webrtc-ip-handling-policy=disable_non_proxied_udp', '--webrtc-ip-handling-policy=disable_non_proxied_udp',
    '--disable-background-networking', '--disable-component-update', '--disable-domain-reliability', '--disable-sync', '--no-pings',
    // Linux 容器（云电脑、Docker）里没有 Chrome 沙箱要的用户命名空间，/dev/shm 也常常很小。关掉沙箱的风险由上面的断网和 open 的目录限制兜住：
    // 页面连不了网，也读不到片子目录以外的文件
    ...(platform() === 'linux' ? ['--no-sandbox', '--disable-dev-shm-usage'] : []),
    'about:blank',
  ], { stdio: ['ignore', 'ignore', 'pipe'] });
  proc.on('exit', () => sink.close());

  const wsUrl = await new Promise((resolve, reject) => {
    let buf = '';
    const timer = setTimeout(() => reject(new Error('Chromium did not start:\n' + buf)), 30000);
    proc.stderr.on('data', d => {
      buf += d.toString();
      const m = buf.match(/DevTools listening on (ws:\/\/\S+)/);
      if (m) { clearTimeout(timer); resolve(m[1]); }
    });
    proc.on('exit', code => { clearTimeout(timer); reject(new Error(`Chromium exited (${code}):\n${buf}`)); });
  });

  const ws = new WebSocket(wsUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let seq = 0;
  const pending = new Map();
  const listeners = new Set();
  ws.onclose = () => { // 连接断开时把还在等的请求都结束掉，避免进程挂起
    for (const { reject } of pending.values()) reject(new Error('CDP connection closed'));
    pending.clear();
  };
  ws.onmessage = ev => {
    const msg = JSON.parse(typeof ev.data === 'string' ? ev.data : ev.data.toString());
    if (msg.id && pending.has(msg.id)) {
      const { resolve, reject } = pending.get(msg.id);
      pending.delete(msg.id);
      msg.error ? reject(new Error(JSON.stringify(msg.error))) : resolve(msg.result);
    } else if (msg.method) {
      for (const l of listeners) l(msg);
    }
  };
  const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, { resolve, reject });
    ws.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
  });
  const once = (method, sessionId) => new Promise(resolve => {
    const l = msg => {
      if (msg.method === method && (!sessionId || msg.sessionId === sessionId)) { listeners.delete(l); resolve(msg.params); }
    };
    listeners.add(l);
  });

  return {
    exe,
    // 打开本机的页面（file:// 网址）。页面能读的只有它所在目录里的文件：别的文件、别的网址一律拦下，记在 page.blocked 里
    async open(url) {
      const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
      const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
      const s = (m, p) => send(m, p, sessionId);
      const local = url.startsWith('file:') ? fileURLToPath(url) : null, root = local ? realpathSync(path.dirname(local)) : null;
      const blocked = [];
      listeners.add(msg => { // 每个请求都先停在这里：片子目录里的文件由这里读出来回给页面，其余的都拒绝
        if (msg.sessionId !== sessionId || msg.method !== 'Fetch.requestPaused') return;
        const { requestId, request } = msg.params, f = root && fileFor(root, request.url);
        if (f) s('Fetch.fulfillRequest', { requestId, responseCode: 200, responseHeaders: [{ name: 'Content-Type', value: MIME[path.extname(f).toLowerCase()] || 'application/octet-stream' }, { name: 'Cache-Control', value: 'no-store' }],
          body: readFileSync(f).toString('base64') }).catch(() => {});
        else if (f === null && request.url.startsWith(ORIGIN + '/')) s('Fetch.fulfillRequest', { requestId, responseCode: 404, responseHeaders: [{ name: 'Content-Type', value: 'text/plain' }], body: '' }).catch(() => {});
        else { blocked.push(request.url.slice(0, 160)); s('Fetch.failRequest', { requestId, errorReason: 'BlockedByClient' }).catch(() => {}); }
      });
      await s('Fetch.enable', { patterns: [{ urlPattern: '*', requestStage: 'Request' }] });
      await s('Page.enable');
      await s('Runtime.enable');
      await s('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
      const errors = [];
      listeners.add(msg => { // 页面脚本出错时记下来，run 失败时一起报，方便定位
        if (msg.sessionId === sessionId && msg.method === 'Runtime.exceptionThrown') {
          const d = msg.params.exceptionDetails;
          errors.push(`${d.exception?.description || d.text}${d.url ? ` (${path.basename(d.url)}:${d.lineNumber + 1})` : ''}`);
        }
      });
      const loaded = once('Page.loadEventFired', sessionId);
      const u = local ? new URL(url) : null;
      await s('Page.navigate', { url: local ? `${ORIGIN}/${encodeURIComponent(path.basename(local))}${u.search}${u.hash}` : url });
      await loaded;
      return {
        errors, blocked,
        async run(expression) { // 在页面里执行一段本工具写好的表达式（不执行外部输入），返回结果
          const r = await s('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
          if (r.exceptionDetails) {
            const msg = r.exceptionDetails.exception?.description || r.exceptionDetails.text;
            const more = [...(errors.length ? [`页面脚本错误：\n  ${errors.join('\n  ')}`] : []), ...(blocked.length ? [`页面要访问片子目录以外的地址，已拦下：\n  ${blocked.slice(0, 5).join('\n  ')}`] : [])];
            throw new Error([msg, ...more].join('\n'));
          }
          return r.result.value;
        },
        onConsole(cb) {
          listeners.add(msg => {
            if (msg.method === 'Runtime.consoleAPICalled' && msg.sessionId === sessionId) {
              cb(msg.params.args.map(a => a.value ?? a.description).join(' '));
            }
          });
        },
      };
    },
    async close() {
      // Chromium 关闭时可能直接断开连接、不回复，所以最多等 1 秒
      await Promise.race([send('Browser.close').catch(() => {}), new Promise(r => setTimeout(r, 1000))]);
      try { ws.close(); } catch {}
      proc.kill('SIGKILL');
      sink.close();
      try { rmSync(profile, { recursive: true, force: true }); } catch {}
    },
  };
}

// 假网址 → 目录里的文件：不在目录里（含符号链接指出去的）返回 false，目录里没有这个文件返回 null
function fileFor(root, u) {
  let url, rel;
  try { url = new URL(u); rel = decodeURIComponent(url.pathname); } catch { return false; }
  if (url.origin !== ORIGIN) return false;
  const abs = path.resolve(root, '.' + rel);
  if (!abs.startsWith(root + path.sep)) return false;
  if (!existsSync(abs)) return null;
  try { const real = realpathSync(abs); return real.startsWith(root + path.sep) && statSync(real).isFile() ? real : false; } catch { return false; }
}
