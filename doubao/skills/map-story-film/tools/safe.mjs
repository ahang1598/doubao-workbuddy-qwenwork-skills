// 安全检查都在这里，别的工具都从这里取：
//   1. 本地图片 localImageProblem：剧本和页面里用到的图片，只能是片子目录里的本地文件
//      （相对路径、不带协议、不含 ..、不指向目录外面、png/jpg/webp、不超过 30 MB、文件头对得上）。
//   2. 联网 safeFetch：所有下载和接口请求都走这里——
//      只用 https 和默认端口；只连调用方给的白名单主机；域名解析出的地址逐个核对，只连核对过的地址（防 DNS 重绑定），
//      连上后再核对一遍对端地址：
//        - 回环、链路本地（含云服务器元数据 169.254.169.254）、组播、保留、文档示例地址：一律不连；
//        - 私网、运营商 NAT、198.18/15、IPv6 内网（fc00::/7）这类“出网地址”：沙箱和代理常把外网域名解析到这里
//          （豆包工作的云电脑就把维基文库解析成 fdae:… 的内网 IPv6）。只有连白名单里的固定数据源时才连——
//          走 https 并核对证书，连到的只能是证书对得上的那个网站，碰不到内网服务；不限主机的请求（用户自己配的地址）不连；
//        - 公网地址和出网地址都有时，先连公网地址。
//      跳转最多 3 次、每次重新核对；限总时长；先看 Content-Length、再边读边数，超过上限立即断开；要图片时查 MIME 和文件头。
//   环境变量：MSF_NO_NET=1 一律不联网（离线测试用）；
//            MSF_ALLOW_PROXY_IP=1（旧名 MSF_ALLOW_FAKE_IP=1）不限主机的请求也允许连出网地址（确认这台机器要经代理出网时才设）。
import https from 'node:https';
import dns from 'node:dns';
import net from 'node:net';
import zlib from 'node:zlib';
import { existsSync, realpathSync, statSync, openSync, readSync, closeSync } from 'node:fs';
import path from 'node:path';

/* ───────── 图片文件头 ───────── */
export function sniffImage(buf) {
  if (buf.length >= 8 && buf.readUInt32BE(0) === 0x89504e47 && buf.readUInt32BE(4) === 0x0d0a1a0a) return 'png';
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return 'jpg';
  if (buf.length >= 12 && buf.toString('ascii', 0, 4) === 'RIFF' && buf.toString('ascii', 8, 12) === 'WEBP') return 'webp';
  return null;
}

/* ───────── 1. 本地图片 ───────── */
export const IMAGE_MAX_BYTES = 30 * 2 ** 20;
// 返回问题说明；没问题返回 null。dir 是片子目录，file 是 assets.json 里写的路径
export function localImageProblem(dir, file) {
  if (typeof file !== 'string' || !file.trim()) return '图片路径是空的';
  if (/^[a-z][a-z0-9+.-]*:/i.test(file) || file.startsWith('//')) return `「${file.slice(0, 80)}」是网址：图片只能用片子目录里的本地文件（先下载、用 tools/image/ingest.mjs 登记，再引用）`;
  if (path.isAbsolute(file) || /^[\\/~]/.test(file)) return `「${file}」是绝对路径：写成相对片子目录的路径，如 assets/img/xxx.jpg`;
  if (/[\\?#%\u0000-\u001f]/.test(file)) return `「${file}」里有 \\ ? # % 或控制字符：改成普通文件名`;
  if (file.split('/').includes('..')) return `「${file}」里有 ..：图片要放在片子目录里面`;
  if (!/\.(png|jpe?g|webp)$/i.test(file)) return `「${file}」不是 png、jpg、webp`;
  const abs = path.resolve(dir, file);
  if (!existsSync(abs)) return `图片文件不存在：${file}`;
  let real, root;
  try { real = realpathSync(abs); root = realpathSync(dir); } catch (e) { return `读不了 ${file}：${e.message}`; }
  if (!real.startsWith(root + path.sep)) return `「${file}」实际指向片子目录外面：把图片复制进片子目录`;
  const st = statSync(real);
  if (!st.isFile()) return `「${file}」不是文件`;
  if (st.size > IMAGE_MAX_BYTES) return `「${file}」有 ${(st.size / 2 ** 20).toFixed(0)} MB，超过 30 MB：缩小后再用（16:9 成片宽 2560–3840 像素就够）`;
  const head = Buffer.alloc(16), fd = openSync(real, 'r');
  try { readSync(fd, head, 0, 16, 0); } finally { closeSync(fd); }
  if (!sniffImage(head)) return `「${file}」的内容不是 png、jpg、webp 图片（扩展名和内容对不上）`;
  return null;
}

/* ───────── 2. 地址检查 ───────── */
// [起始, 前缀长度, 说明, 类别]：类别 egress 是沙箱、代理出网常用的地址（只给白名单数据源用，见文件头），其余一律不连
const V4 = [
  ['0.0.0.0', 8, '“本网络”保留地址'], ['10.0.0.0', 8, '私网地址', 'egress'], ['100.64.0.0', 10, '运营商级 NAT 地址', 'egress'],
  ['127.0.0.0', 8, '本机回环地址'], ['169.254.0.0', 16, '链路本地地址（含云服务器元数据 169.254.169.254）'], ['172.16.0.0', 12, '私网地址', 'egress'],
  ['192.0.0.0', 24, 'IETF 保留地址'], ['192.0.2.0', 24, '文档示例地址'], ['192.88.99.0', 24, '6to4 中继地址'], ['192.168.0.0', 16, '私网地址', 'egress'],
  ['198.18.0.0', 15, '基准测试保留地址（代理软件的 fake-ip 模式也用这一段）', 'egress'], ['198.51.100.0', 24, '文档示例地址'], ['203.0.113.0', 24, '文档示例地址'],
  ['224.0.0.0', 4, '组播地址'], ['240.0.0.0', 4, '保留地址'],
];
const V6 = [ // 说明写 null 的段里嵌着 IPv4 地址，按里面的 IPv4 判断
  ['::', 128, '未指定地址'], ['::1', 128, '本机回环地址'], ['::ffff:0:0', 96, null], ['::', 96, '已废弃的 IPv4 兼容地址'], ['64:ff9b::', 96, null],
  ['64:ff9b:1::', 48, '本地 NAT64 地址', 'egress'], ['100::', 64, '丢弃地址'], ['2001::', 32, 'Teredo 隧道地址'], ['2001:2::', 48, '基准测试地址'], ['2001:10::', 28, 'ORCHID 地址'],
  ['2001:20::', 28, 'ORCHIDv2 地址'], ['2001:db8::', 32, '文档示例地址'], ['2002::', 16, null], ['fc00::', 7, '内网地址（唯一本地地址）', 'egress'], ['fe80::', 10, '链路本地地址'],
  ['fec0::', 10, '站点本地地址'], ['ff00::', 8, '组播地址'],
];
const v4num = s => s.split('.').reduce((n, x) => n * 256 + Number(x), 0);
const v4str = n => [24, 16, 8, 0].map(k => Math.floor(n / 2 ** k) % 256).join('.');
function v6num(s) {
  s = s.toLowerCase().split('%')[0];
  const m = s.match(/(\d+)\.(\d+)\.(\d+)\.(\d+)$/);
  if (m) { const n = v4num(m.slice(1).join('.')); s = s.slice(0, -m[0].length) + Math.floor(n / 65536).toString(16) + ':' + (n % 65536).toString(16); }
  const [head, tail] = s.split('::');
  const h = head ? head.split(':') : [], t = tail === undefined ? null : tail ? tail.split(':') : [];
  const parts = t === null ? h : [...h, ...Array(8 - h.length - t.length).fill('0'), ...t];
  return parts.reduce((n, x) => (n << 16n) + BigInt(parseInt(x || '0', 16)), 0n);
}
// 返回 null（公网地址）或 { why, kind }：kind 是 'egress'（出网地址）或 'forbidden'（一律不连）
function v4Class(ip) {
  const n = v4num(ip);
  for (const [base, bits, why, kind = 'forbidden'] of V4) {
    const b = v4num(base);
    if (n >= b && n < b + 2 ** (32 - bits)) return { why: `${ip} 是${why}`, kind };
  }
  return null;
}
function v6Class(ip) {
  const n = v6num(ip);
  for (const [base, bits, why, kind = 'forbidden'] of V6) {
    const shift = BigInt(128 - bits);
    if (n >> shift !== v6num(base) >> shift) continue;
    if (why) return { why: `${ip} 是${why}`, kind };
    const inner = v4str(Number(base === '2002::' ? (n >> 80n) & 0xffffffffn : n & 0xffffffffn)), c = v4Class(inner);
    return c ? { why: `${ip}（里面是 ${inner}）：${c.why}`, kind: c.kind } : null;
  }
  return null;
}
export function ipClass(ip) {
  const k = net.isIP(String(ip));
  return k === 4 ? v4Class(ip) : k === 6 ? v6Class(ip) : { why: `${ip} 不是 IP 地址`, kind: 'forbidden' };
}
// 不是公网地址就返回原因
export function ipProblem(ip) { return ipClass(ip)?.why ?? null; }
// 这个地址能不能连：公网地址都能连；出网地址只在 egress 为真（连白名单数据源，或设了 MSF_ALLOW_PROXY_IP=1）时能连
export function ipUsable(ip, egress = false) {
  const c = ipClass(ip);
  return !c || (c.kind === 'egress' && egress);
}
// allow：['upload.wikimedia.org', '.volces.com']，以点开头的表示这个域名和它的子域名；不给（null）表示不限主机（只用于用户自己配置的地址）
export function hostAllowed(host, allow) {
  const h = String(host).toLowerCase().replace(/\.$/, '');
  return allow.some(a => (a.startsWith('.') ? h === a.slice(1) || h.endsWith(a) : h === a));
}
export function urlProblem(u, allow = null) {
  let url;
  try { url = new URL(u); } catch { return `不是合法的网址：${String(u).slice(0, 120)}`; }
  if (url.protocol !== 'https:') return `只允许 https：${url.href.slice(0, 120)}`;
  if (url.username || url.password) return `网址里不能带用户名、密码：${url.host}`;
  if (url.port && url.port !== '443') return `只允许默认端口：${url.host}`;
  const host = url.hostname.replace(/^\[|\]$/g, '');
  if (net.isIP(host)) {
    const p = ipProblem(host);
    if (p) return p;
    if (allow) return `只连固定的数据源，不直接连 IP 地址：${host}`;
  } else if (allow && !hostAllowed(host, allow)) return `${host} 不在这个工具的数据源白名单里（${allow.join('、')}）`;
  return null;
}
// 给 https.request 用的解析函数：解析结果逐个核对，只交出能连的地址（公网的排前面），一个都没有就拒绝；连接就用核对过的地址
// egress：允不允许连出网地址（见文件头）
export function checkedLookup(resolve = dns.lookup, { egress = false } = {}) {
  return (hostname, options, cb) => {
    resolve(hostname, { all: true, family: options?.family || 0 }, (err, addrs) => {
      if (err) return cb(err);
      const list = (Array.isArray(addrs) ? addrs : [{ address: addrs, family: net.isIP(addrs) }]).filter(a => a && a.address)
        .map(a => ({ address: a.address, family: a.family || net.isIP(a.address), c: ipClass(a.address) }));
      if (!list.length) return cb(Object.assign(new Error(`${hostname} 没有解析结果`), { code: 'ENOTFOUND' }));
      const ok = [...list.filter(a => !a.c), ...list.filter(a => a.c?.kind === 'egress' && egress)].map(({ address, family }) => ({ address, family }));
      if (!ok.length) {
        const why = list.map(a => a.c.why).join('；');
        const hint = !egress && list.some(a => a.c.kind === 'egress') ? '（这台机器看来要经代理或沙箱网关出网。这个地址是用户自己配的；确认没问题，设环境变量 MSF_ALLOW_PROXY_IP=1 再跑）' : '';
        return cb(Object.assign(new Error(`${hostname} 解析到了不允许连接的地址：${why}${hint}`), { code: 'EBLOCKED' }));
      }
      if (options?.all) cb(null, ok);
      else cb(null, ok[0].address, ok[0].family);
    });
  };
}

/* ───────── 3. 请求 ───────── */
const netErr = (message, code) => Object.assign(new Error(message), { code });
const mb = n => (n < 2 ** 20 ? `${Math.ceil(n / 1024)} KB` : `${(n / 2 ** 20).toFixed(0)} MB`);
// 读完响应体：超过 maxBytes 立即断开（压缩的按解压后的大小算）
export function readCapped(stream, maxBytes, encoding = '') {
  return new Promise((resolve, reject) => {
    const dec = /gzip/i.test(encoding) ? zlib.createGunzip() : /deflate/i.test(encoding) ? zlib.createInflate() : /br/i.test(encoding) ? zlib.createBrotliDecompress() : null;
    const src = dec ? stream.pipe(dec) : stream, chunks = [];
    let n = 0, done = false;
    const fail = e => { if (done) return; done = true; stream.destroy?.(); dec?.destroy(); reject(e); };
    src.on('data', c => { n += c.length; if (n > maxBytes) fail(netErr(`内容超过上限 ${mb(maxBytes)}，已断开`, 'ETOOBIG')); else chunks.push(c); });
    src.on('end', () => { if (!done) { done = true; resolve(Buffer.concat(chunks)); } });
    src.on('error', fail);
    stream.on('error', fail);
  });
}
function requestOnce(url, { method, headers, body, maxBytes, deadline, resolver, egress }) {
  return new Promise((resolve, reject) => {
    const left = deadline - Date.now();
    if (left <= 0) return reject(netErr(`超时：${url}`, 'ETIMEDOUT'));
    const req = https.request(url, { method, headers: { ...headers, ...(body ? { 'Content-Length': Buffer.byteLength(body) } : {}) }, agent: false, lookup: checkedLookup(resolver, { egress }), timeout: Math.min(left, 30000) });
    const timer = setTimeout(() => req.destroy(netErr(`超时：${url}`, 'ETIMEDOUT')), left);
    const end = (fn, v) => { clearTimeout(timer); fn(v); };
    req.on('socket', s => s.once('secureConnect', () => { // 连上之后再核对一遍对端地址（证书已经由 https 核对过）
      const a = s.remoteAddress || '';
      if (!ipUsable(a, egress)) req.destroy(netErr(`连到了不允许的地址：${ipProblem(a)}`, 'EBLOCKED'));
    }));
    req.on('timeout', () => req.destroy(netErr(`超时：${url}`, 'ETIMEDOUT')));
    req.on('error', e => end(reject, e));
    req.on('response', res => {
      const status = res.statusCode, len = Number(res.headers['content-length']);
      if ([301, 302, 303, 307, 308].includes(status)) { res.resume(); return end(resolve, { status, headers: res.headers, body: Buffer.alloc(0) }); }
      if (len > maxBytes) { res.destroy(); return end(reject, netErr(`文件有 ${mb(len)}，超过上限 ${mb(maxBytes)}：${url}`, 'ETOOBIG')); }
      readCapped(res, maxBytes, res.headers['content-encoding']).then(buf => end(resolve, { status, headers: res.headers, body: buf }), e => end(reject, e));
    });
    if (body) req.write(body);
    req.end();
  });
}
// 跳转：目标地址照样要过检查（https、白名单、不是私网地址）；跳到别的主机时不带密钥和 cookie
export function redirectTarget(from, location, allow, headers = {}) {
  if (!location) throw netErr(`跳转没有目标地址：${from}`, 'EREDIRECT');
  const next = new URL(location, from), p = urlProblem(next.href, allow);
  if (p) throw netErr(`不跟着跳转：${p}`, 'EBLOCKED');
  const same = next.origin === new URL(from).origin;
  return { url: next.href, headers: same ? headers : Object.fromEntries(Object.entries(headers).filter(([k]) => !/^(authorization|cookie)$/i.test(k))) };
}
// o：allow 主机白名单；method、headers、body；maxBytes 上限（默认 10 MB）；timeout 总时长毫秒（默认 30 秒）；redirects 最多跳几次（默认 3）；
//    expect：'json' 解析成 JSON（结果在 .json），'image' 要 png/jpg/webp 图片（MIME 和文件头都查，结果在 .kind），'png' 只认 PNG 文件头；
//    resolver 换掉 DNS 解析（测试用；解析结果照样要过地址检查）
// 返回 { ok, status, headers, body, url, json?, kind? }；HTTP 错误码不抛异常（调用方自己决定重试），网络问题、超限、被拒绝才抛
export async function safeFetch(u, o = {}) {
  if (process.env.MSF_NO_NET === '1') throw netErr('设置了 MSF_NO_NET=1，这次不联网', 'ENONET');
  const { allow = null, maxBytes = 10 * 2 ** 20, timeout = 30000, redirects = 3, expect = 'any', resolver } = o;
  // 白名单里的固定数据源走 https 核对证书，可以经出网地址连；不限主机的请求要用户明确设了才行
  const egress = !!allow || process.env.MSF_ALLOW_PROXY_IP === '1' || process.env.MSF_ALLOW_FAKE_IP === '1';
  let { method = 'GET', body = null } = o, headers = { ...(o.headers || {}) }, url = String(u), hops = 0;
  const deadline = Date.now() + timeout;
  for (;;) {
    const p = urlProblem(url, allow);
    if (p) throw netErr(`不联网：${p}`, 'EBLOCKED');
    const res = await requestOnce(url, { method, headers, body, maxBytes, deadline, resolver, egress });
    if ([301, 302, 303, 307, 308].includes(res.status)) {
      if (++hops > redirects) throw netErr(`跳转超过 ${redirects} 次：${url}`, 'EREDIRECT');
      ({ url, headers } = redirectTarget(url, res.headers.location, allow, headers));
      if (res.status === 303 || (method === 'POST' && res.status < 307)) { method = 'GET'; body = null; }
      continue;
    }
    const out = { ok: res.status >= 200 && res.status < 300, status: res.status, headers: res.headers, body: res.body, url };
    if (!out.ok) return out;
    const type = String(res.headers['content-type'] || '').toLowerCase();
    if (expect === 'json') {
      try { out.json = JSON.parse(res.body.toString('utf8')); } catch { throw netErr(`返回的不是 JSON（${type || '没有类型'}）：${res.body.toString('utf8', 0, 120).replace(/\s+/g, ' ')}`, 'EBADBODY'); }
    } else if (expect === 'image' || expect === 'png') {
      out.kind = sniffImage(res.body);
      if (expect === 'png' && out.kind !== 'png') throw netErr(`返回的不是 PNG 图片：${url}`, 'EBADBODY');
      if (expect === 'image' && (!/^image\/(png|jpeg|jpg|webp)\b/.test(type) || !out.kind)) throw netErr(`返回的不是 png/jpg/webp 图片（${type || '没有类型'}）：${url}`, 'EBADBODY');
    }
    return out;
  }
}
