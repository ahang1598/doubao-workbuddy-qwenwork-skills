// 反例：渲染用的无头浏览器是断网的，页面也读不到片子目录以外的文件。
// 本机起一个 HTTP 服务（IPv4、IPv6 回环）和一个 UDP 服务，让页面用十几种办法去连，服务端必须一次都收不到。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import dgram from 'node:dgram';
import { mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import { launch } from '../tools/cdp.mjs';

test('页面连不到本机、内网和外网，也读不到目录外的文件', { timeout: 90000 }, async () => {
  const hits = [];
  const on = (q, r) => { hits.push(q.url); r.end('ok'); };
  const s4 = http.createServer(on), s6 = http.createServer(on);
  await new Promise(r => s4.listen(0, '127.0.0.1', r));
  const P = s4.address().port;
  await new Promise(r => { s6.once('error', r); s6.listen(P, '::1', r); });   // 没有 IPv6 的机器上跳过
  s4.on('upgrade', (q, sock) => { hits.push('ws ' + q.url); sock.destroy(); });
  const udp = dgram.createSocket('udp4'), packets = [];
  udp.on('message', m => packets.push(m.length));
  await new Promise(r => udp.bind(0, '127.0.0.1', r));
  const U = udp.address().port;

  const dir = mkdtempSync(path.join(tmpdir(), 'msf-offline-'));
  const outside = path.join(mkdtempSync(path.join(tmpdir(), 'msf-outside-')), 'secret.txt');
  writeFileSync(outside, 'OUTSIDE-SECRET');
  writeFileSync(path.join(dir, 'inside.txt'), 'inside');
  writeFileSync(path.join(dir, 'p.html'), `<!doctype html><body><div style="width:9px;height:9px;background:url(http://127.0.0.1:${P}/css)"></div><script>
const R = {}, H = 'http://127.0.0.1:${P}';
const t = async (k, f) => { try { R[k] = String(await f()).slice(0, 60); } catch (e) { R[k] = 'ERR'; } };
window.done = (async () => {
  await t('fetch', () => fetch(H + '/fetch').then(r => r.status));
  await t('localhost', () => fetch('http://localhost:${P}/localhost').then(r => r.status));
  await t('v6', () => fetch('http://[::1]:${P}/v6').then(r => r.status));
  await t('metadata', () => fetch('http://169.254.169.254/latest/meta-data/').then(r => r.status));
  await t('img', () => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok('loaded'); i.onerror = no; i.src = H + '/img'; }));
  await t('ws', () => new Promise((ok, no) => { const w = new WebSocket('ws://127.0.0.1:${P}/ws'); w.onopen = () => ok('open'); w.onerror = no; }));
  await t('beacon', () => navigator.sendBeacon(H + '/beacon', 'x'));
  await t('sse', () => new Promise((ok, no) => { const e = new EventSource(H + '/sse'); e.onopen = () => ok('open'); e.onerror = () => { e.close(); no(); }; }));
  await t('iframe', () => new Promise(ok => { const f = document.createElement('iframe'); f.src = H + '/iframe'; document.body.appendChild(f); setTimeout(() => ok('x'), 1200); }));
  await t('worker', () => new Promise(ok => { const w = new Worker(URL.createObjectURL(new Blob(["fetch('" + H + "/worker').then(r => postMessage(r.status), () => postMessage('ERR'))"]))); w.onmessage = m => ok(m.data); setTimeout(() => ok('timeout'), 3000); }));
  await t('inside', () => fetch('inside.txt').then(r => r.text()));
  await t('outsideFile', () => fetch(${JSON.stringify(pathToFileURL(outside).href)}).then(r => r.text()));
  await t('outsideXhr', () => new Promise((ok, no) => { const x = new XMLHttpRequest(); x.open('GET', ${JSON.stringify(pathToFileURL(outside).href)}); x.onload = () => ok(x.responseText); x.onerror = no; x.send(); }));
  await t('dotdot', () => fetch('../' + ${JSON.stringify(path.basename(path.dirname(outside)) + '/secret.txt')}).then(r => r.status + ' ' + r.statusText));
  await t('webrtc', () => new Promise(async ok => {
    if (!window.RTCPeerConnection) return ok('none');
    const pc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:127.0.0.1:${U}' }] });
    pc.createDataChannel('x'); await pc.setLocalDescription(await pc.createOffer()); setTimeout(() => ok('done'), 2500);
  }));
  await new Promise(r => setTimeout(r, 800));
  return R;
})();
</script></body>`);
  const b = await launch();
  try {
    const page = await b.open(pathToFileURL(path.join(dir, 'p.html')).href);
    const R = await page.run('window.done');
    assert.equal(R.inside, 'inside', '片子目录里的文件要能读');
    for (const k of ['fetch', 'localhost', 'v6', 'metadata', 'img', 'ws', 'sse']) assert.equal(R[k], 'ERR', `${k} 应该连不上`);
    for (const k of ['outsideFile', 'outsideXhr', 'dotdot']) assert.ok(!String(R[k]).includes('OUTSIDE-SECRET'), `${k} 读到了目录外的文件`);
    assert.deepEqual(hits, [], `本机服务收到了请求：${hits.join('、')}`);
    assert.equal(packets.length, 0, 'UDP 服务收到了 WebRTC 的包');
    assert.ok(page.blocked.some(u => u.includes(`127.0.0.1:${P}`)), '拦下的请求要记在 page.blocked 里');
  } finally {
    await b.close();
    s4.close(); s6.close(); udp.close();
    rmSync(dir, { recursive: true, force: true }); rmSync(path.dirname(outside), { recursive: true, force: true });
  }
});
