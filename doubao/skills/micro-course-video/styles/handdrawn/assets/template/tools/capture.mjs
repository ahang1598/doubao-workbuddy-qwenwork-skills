#!/usr/bin/env node
/**
 * CDP 逐帧确定性录制（无第三方依赖）。支持：
 *   STILLS=1.0,3.5,...   只渲染指定时间点的静帧（检查版式用）
 *   LIMIT_FRAMES=n       只渲染前 n 帧
 *   FPS / DURATION       自定义（默认 25 / 28.8）
 */
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const WIDTH = 1280, HEIGHT = 720;
const FPS = parseInt(process.env.FPS || "25", 10);
const DURATION_ENV = process.env.DURATION ? parseFloat(process.env.DURATION) : null;
let TOTAL = 0;
const LIMIT = parseInt(process.env.LIMIT_FRAMES || "0", 10);
const STILLS = process.env.STILLS ? process.env.STILLS.split(",").map(Number) : null;
const PORT = process.env.CDP_PORT || "9333";
const BIN = process.env.CHROME_BIN || "chromium";
const FRAME_DIR = resolve(ROOT, "frames");
mkdirSync(FRAME_DIR, { recursive: true });

const browser = spawn(BIN, [
  "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
  "--force-color-profile=srgb", `--remote-debugging-port=${PORT}`,
  `--user-data-dir=/tmp/chromium-capture-${PORT}`,
  "--no-first-run", "--no-default-browser-check", "about:blank",
], { stdio: ["ignore", "ignore", "pipe"] });
browser.on("exit", (c) => { if (c !== 0 && c !== null) console.error("chromium exited", c); });
process.on("SIGINT", () => { browser.kill(); process.exit(1); });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function getTarget(){
  for (let i = 0; i < 60; i++){
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json();
      const page = list.find((t) => t.type === "page");
      if (page?.webSocketDebuggerUrl) return page;
    } catch {}
    await sleep(200);
  }
  throw new Error("CDP endpoint not ready");
}

const target = await getTarget();
const ws = new WebSocket(target.webSocketDebuggerUrl);
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });

let msgId = 0; const pending = new Map();
ws.addEventListener("message", (ev) => {
  const msg = JSON.parse(ev.data);
  if (msg.id && pending.has(msg.id)){
    const { resolve: res, reject: rej } = pending.get(msg.id);
    pending.delete(msg.id);
    msg.error ? rej(new Error(JSON.stringify(msg.error))) : res(msg.result);
  }
});
const cdp = (method, params = {}) => {
  const id = ++msgId;
  return new Promise((res, rej) => { pending.set(id, { resolve: res, reject: rej }); ws.send(JSON.stringify({ id, method, params })); });
};

await cdp("Page.enable");
await cdp("Runtime.enable");
await cdp("Emulation.setDeviceMetricsOverride", { width: WIDTH, height: HEIGHT, deviceScaleFactor: 1, mobile: false });
await cdp("Emulation.setDefaultBackgroundColorOverride", { color: { r: 183, g: 198, b: 217, a: 1 } });

const loaded = new Promise((res) => {
  const h = (ev) => { const m = JSON.parse(ev.data); if (m.method === "Page.loadEventFired"){ ws.removeEventListener("message", h); res(); } };
  ws.addEventListener("message", h);
});
await cdp("Page.navigate", { url: pathToFileURL(resolve(ROOT, "index.html")).href + "#t=0" });
await loaded;

// 等字体加载完成
for (let i = 0; i < 60; i++){
  const r = await cdp("Runtime.evaluate", { expression: "window.__ready === true", returnByValue: true });
  if (r.result.value) break;
  await sleep(150);
}
const probe = await cdp("Runtime.evaluate", { expression: "JSON.stringify({dur: window.__duration, w: innerWidth, h: innerHeight, ready: window.__ready})", returnByValue: true });
const info = JSON.parse(probe.result.value);
const DURATION = DURATION_ENV || info.dur;
TOTAL = Math.round(DURATION * FPS);
console.log(`probe: ${JSON.stringify(info)} duration=${DURATION}s total=${TOTAL} frames`);

async function shot(name, t){
  await cdp("Runtime.evaluate", { expression: `window.__seek(${t})` });
  const s = await cdp("Page.captureScreenshot", { format: "png" });
  writeFileSync(resolve(FRAME_DIR, name), Buffer.from(s.data, "base64"));
}

if (STILLS){
  for (const t of STILLS) await shot(`still_${String(t).replace(".", "_")}.png`, t);
  console.log("stills done");
} else {
  const count = LIMIT > 0 ? Math.min(LIMIT, TOTAL) : TOTAL;
  const t0 = Date.now();
  for (let n = 0; n < count; n++){
    await shot(`frame_${String(n + 1).padStart(5, "0")}.png`, n / FPS);
    if ((n + 1) % 100 === 0 || n + 1 === count){
      const el = (Date.now() - t0)/1000;
      console.log(`frames ${n + 1}/${count} elapsed=${el.toFixed(1)}s eta=${(el*(count-n-1)/(n+1)).toFixed(0)}s`);
    }
  }
}
ws.close(); browser.kill(); console.log("done");
process.exit(0);
