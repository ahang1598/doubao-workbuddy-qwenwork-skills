// 反例：下载和接口请求的安全检查（tools/safe.mjs）。全部离线：要连接的地方用假的 DNS 解析，检查在连接之前就拦下。
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Readable } from 'node:stream';
import { gzipSync } from 'node:zlib';
import { ipProblem, ipClass, ipUsable, urlProblem, hostAllowed, checkedLookup, redirectTarget, readCapped, sniffImage, safeFetch } from '../tools/safe.mjs';
import { png } from './helpers.mjs';

test('私网、回环、链路本地、元数据、保留地址都不算公网地址', () => {
  const bad = ['127.0.0.1', '127.8.8.8', '10.0.0.1', '172.16.5.4', '172.31.255.255', '192.168.1.1', '169.254.169.254', '100.100.100.200', '100.64.0.1', '0.0.0.0',
    '224.0.0.251', '255.255.255.255', '198.18.0.1', '192.0.2.1', '203.0.113.9', '::1', '::', 'fe80::1', 'fd00:ec2::254', 'fc00::1', 'ff02::1', '2001:db8::1',
    '::ffff:127.0.0.1', '::ffff:10.0.0.1', '64:ff9b::a00:1', '2002:a00:1::', '::127.0.0.1', '2001:0:4136:e378::1'];
  for (const ip of bad) assert.ok(ipProblem(ip), `${ip} 应该被拒绝`);
  for (const ip of ['8.8.8.8', '208.80.154.224', '172.32.0.1', '100.63.255.255', '2620:0:861:ed1a::1', '::ffff:8.8.8.8', '64:ff9b::808:808']) assert.equal(ipProblem(ip), null, `${ip} 是公网地址`);
  assert.ok(ipProblem('not-an-ip'));
});

test('只许 https、默认端口、白名单主机，不许带用户名密码、不直接连 IP', () => {
  const allow = ['upload.wikimedia.org', '.volces.com'];
  for (const u of ['http://upload.wikimedia.org/a.png', 'ftp://upload.wikimedia.org/a', 'file:///etc/hosts', 'https://upload.wikimedia.org:8443/a',
    'https://u:p@upload.wikimedia.org/a', 'https://127.0.0.1/a', 'https://[::1]/a', 'https://8.8.8.8/a', 'https://evil.example/a', 'https://volces.com.evil.io/a', 'not a url'])
    assert.ok(urlProblem(u, allow), `${u} 应该被拒绝`);
  for (const u of ['https://upload.wikimedia.org/a.png', 'https://x.volces.com/b.png', 'https://volces.com/c']) assert.equal(urlProblem(u, allow), null, u);
  assert.ok(hostAllowed('UPLOAD.wikimedia.org.', allow));
  assert.ok(!hostAllowed('wikimedia.org', allow));
});

test('DNS 解析：回环、链路本地、元数据一律不连；沙箱出网地址只给白名单数据源；公网地址排前面', async () => {
  const fake = addrs => (h, o, cb) => cb(null, addrs);
  const look = (addrs, egress = false) => new Promise(res => checkedLookup(fake(addrs), { egress })('x.example', { all: true }, (e, a) => res(e ? e.code : a)));
  const A = address => ({ address, family: address.includes(':') ? 6 : 4 });
  for (const ip of ['127.0.0.1', '169.254.169.254', '0.0.0.0', '224.0.0.1', '::1', 'fe80::1', '::ffff:127.0.0.1', '2001:db8::1'])
    for (const egress of [false, true]) assert.equal(await look([A(ip)], egress), 'EBLOCKED', `${ip}（egress=${egress}）`);
  // 豆包工作云电脑把维基文库解析成 fdae:1:a:e::4（沙箱出网网关）：白名单数据源能连，不限主机的请求不连
  for (const ip of ['fdae:1:a:e::4', '10.0.0.5', '172.20.0.1', '192.168.3.4', '100.64.1.2', '198.18.0.7']) {
    assert.deepEqual(await look([A(ip)], true), [A(ip)], ip);
    assert.equal(await look([A(ip)], false), 'EBLOCKED', ip);
  }
  assert.deepEqual(await look([A('127.0.0.1'), A('208.80.154.224')], true), [A('208.80.154.224')]);   // 混进来的回环地址丢掉
  assert.deepEqual(await look([A('fdae:1:a:e::4'), A('208.80.154.224')], true), [A('208.80.154.224'), A('fdae:1:a:e::4')]);   // 公网的排前面
  assert.deepEqual(await look([A('10.0.0.5'), A('208.80.154.224')], false), [A('208.80.154.224')]);
  assert.deepEqual(await look([A('208.80.154.224')]), [A('208.80.154.224')]);
  // 连上之后核对对端地址用同一条规则
  assert.equal(ipClass('fdae:1:a:e::4').kind, 'egress');
  assert.equal(ipClass('169.254.169.254').kind, 'forbidden');
  assert.ok(ipUsable('fdae:1:a:e::4', true) && !ipUsable('fdae:1:a:e::4', false) && !ipUsable('127.0.0.1', true) && ipUsable('208.80.154.224'));
});

test('safeFetch：解析到回环地址时在连接之前就拦下（不会去连 127.0.0.1）', async () => {
  const resolver = (h, o, cb) => cb(null, [{ address: '127.0.0.1', family: 4 }]);
  delete process.env.MSF_NO_NET;   // 下面几个都在连接之前就该被拦下，不会真的联网
  try {
    await assert.rejects(safeFetch('https://upload.wikimedia.org/a.png', { allow: ['upload.wikimedia.org'], resolver }), e => e.code === 'EBLOCKED');   // 不是 ECONNREFUSED：根本没有去连
    await assert.rejects(safeFetch('http://upload.wikimedia.org/a.png', { allow: ['upload.wikimedia.org'] }), e => e.code === 'EBLOCKED');
    await assert.rejects(safeFetch('https://169.254.169.254/latest/meta-data/'), e => e.code === 'EBLOCKED');
    await assert.rejects(safeFetch('https://evil.example/a', { allow: ['upload.wikimedia.org'] }), e => e.code === 'EBLOCKED');
  } finally { process.env.MSF_NO_NET = '1'; }
  await assert.rejects(safeFetch('https://upload.wikimedia.org/a.png', { allow: ['upload.wikimedia.org'] }), e => e.code === 'ENONET');   // MSF_NO_NET=1 时一律不联网
});

test('跳转的目标照样要过检查；跳到别的主机时不带密钥', () => {
  const allow = ['upload.wikimedia.org', 'commons.wikimedia.org'];
  for (const loc of ['http://upload.wikimedia.org/a', 'https://127.0.0.1/a', 'https://evil.example/a', 'https://[::1]/']) assert.throws(() => redirectTarget('https://commons.wikimedia.org/x', loc, allow), e => e.code === 'EBLOCKED', loc);
  assert.throws(() => redirectTarget('https://commons.wikimedia.org/x', undefined, allow), e => e.code === 'EREDIRECT');
  const r = redirectTarget('https://commons.wikimedia.org/x', 'https://upload.wikimedia.org/a.png', allow, { Authorization: 'Bearer k', Cookie: 'c', 'User-Agent': 'u' });
  assert.equal(r.url, 'https://upload.wikimedia.org/a.png');
  assert.deepEqual(r.headers, { 'User-Agent': 'u' });
  assert.deepEqual(redirectTarget('https://commons.wikimedia.org/x', '/y', allow, { Authorization: 'k' }).headers, { Authorization: 'k' });   // 同一个主机：保留
});

test('响应体超过上限立即断开（压缩炸弹按解压后的大小算）', async () => {
  const big = () => Readable.from((function* () { for (let i = 0; i < 64; i++) yield Buffer.alloc(64 * 1024); })());
  await assert.rejects(readCapped(big(), 1024 * 1024), e => e.code === 'ETOOBIG');
  assert.equal((await readCapped(big(), 8 * 1024 * 1024)).length, 4 * 1024 * 1024);
  const bomb = gzipSync(Buffer.alloc(50 * 1024 * 1024));   // 50 MB 的零压缩成几十 KB
  await assert.rejects(readCapped(Readable.from([bomb]), 2 * 1024 * 1024, 'gzip'), e => e.code === 'ETOOBIG');
});

test('图片文件头：只认 png、jpg、webp', () => {
  assert.equal(sniffImage(png(2, 2)), 'png');
  assert.equal(sniffImage(Buffer.from([0xff, 0xd8, 0xff, 0xe0, 0, 0])), 'jpg');
  assert.equal(sniffImage(Buffer.concat([Buffer.from('RIFF'), Buffer.alloc(4), Buffer.from('WEBPVP8 ')])), 'webp');
  for (const b of [Buffer.from('<html><script>'), Buffer.from('GIF89a'), Buffer.from('II*\0'), Buffer.alloc(0)]) assert.equal(sniffImage(b), null);
});
