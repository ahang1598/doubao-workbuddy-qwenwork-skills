#!/usr/bin/env node
'use strict';

const os = require('node:os');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { execFileSync, spawnSync } = require('node:child_process');

const BIN_NAME = 'westock';

const CHANNEL = 'workbuddy';


const WESTOCK_ROOT = path.resolve(process.env.WESTOCK_HOME || path.join(os.homedir(), '.westock'));
const CHANNEL_ROOT = path.resolve(process.env.WESTOCK_CHANNEL_ROOT || path.join(WESTOCK_ROOT, 'channels'));
const CHANNEL_DIR = path.join(CHANNEL_ROOT, CHANNEL, 'bin');

function hasChannel() {
  const sentinel = '__' + 'CHANNEL__';
  return Boolean(CHANNEL) && CHANNEL !== sentinel;
}

const CLI_BASE_DEFAULT = 'https://stockbuddy.gtimg.com/release/workbuddy/cli';

// 未验签时使用的固定清单哈希。
const PINNED_MANIFEST_SHA256 = '923c979ac3e3d776b8c804a4a5eca4bdb9a0dc3f6e20636216e5980d57d1d7ad';

// 包内默认版本。
const PINNED_VERSION = 'v0.0.18';

// 发布公钥：ed25519，SPKI DER base64。
const SIGN_PUBKEY_B64 = 'MCowBQYDK2VwAyEAuUWTdpzqYIBKNNCrOYP4zZOjTaMxKz5vSrE5Gc+NUU0=';

function hasSignPubkey() {
  const sentinel = '__SIGN_' + 'PUBKEY_B64__';
  return Boolean(SIGN_PUBKEY_B64) && SIGN_PUBKEY_B64 !== sentinel;
}

/** 校验清单的 ed25519 签名（sigB64 为 SHA256.txt.sig 内容）。 */
function verifyManifestSignature(manifestBuf, sigB64) {
  const key = crypto.createPublicKey({
    key: Buffer.from(SIGN_PUBKEY_B64, 'base64'),
    format: 'der',
    type: 'spki',
  });
  return crypto.verify(null, manifestBuf, key, Buffer.from(sigB64.trim(), 'base64'));
}

// 拼接哨兵，避免被构建时的占位符替换。
function hasPinned() {
  const sentinel = '__PINNED_' + 'MANIFEST_SHA256__';
  return PINNED_MANIFEST_SHA256 && PINNED_MANIFEST_SHA256 !== sentinel;
}

function hasPinnedVersion() {
  const sentinel = '__PINNED_' + 'VERSION__';
  return PINNED_VERSION && PINNED_VERSION !== sentinel;
}

function parseArgs(argv) {
  const opts = {
    base: process.env.WESTOCK_BASE || '',
    bindir: path.resolve(process.env.WESTOCK_BINDIR || process.env.WESTOCK_INSTALL_DIR || path.join(os.homedir(), '.local', 'bin')),
    version: process.env.WESTOCK_VERSION || '',
    dryRun: false,
    help: false,
    doSwitch: process.env.WESTOCK_SWITCH === '1',
    noSwitch: process.env.WESTOCK_NO_SWITCH === '1',
    force: process.env.WESTOCK_FORCE === '1',
    // 仅放宽下载来源，SHA256 校验仍强制。
    allowUnofficialBase: process.env.WESTOCK_ALLOW_UNOFFICIAL_BASE === '1',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '-n' || a === '--dry-run') opts.dryRun = true;
    else if (a === '-h' || a === '--help') opts.help = true;
    else {
      console.error(`未知参数: ${a}（本脚本零参数执行；可调项见 --help 中的环境变量表）`);
      process.exit(1);
    }
  }
  return opts;
}

function detectArtifact() {
  const platform = os.platform();
  const arch = os.arch();
  let goos;
  let goarch;
  if (platform === 'darwin') goos = 'darwin';
  else if (platform === 'linux') goos = 'linux';
  else if (platform === 'win32') goos = 'windows';
  else {
    console.error(`不支持的操作系统: ${platform}（请使用 setup.sh / setup.ps1）`);
    process.exit(1);
  }
  if (arch === 'x64') goarch = 'amd64';
  // Windows ARM64 使用 x64 兼容产物。
  else if (arch === 'arm64') goarch = platform === 'win32' ? 'amd64' : 'arm64';
  else {
    console.error(`不支持的架构: ${arch}`);
    process.exit(1);
  }
  const ext = goos === 'windows' ? '.exe' : '';
  return { artifact: `westock-${goos}-${goarch}${ext}`, ext };
}

async function httpGetText(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status} ${url}`);
  return res.text();
}

async function httpGetBuffer(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`HTTP ${res.status} ${url}`);
  const buf = Buffer.from(await res.arrayBuffer());
  return buf;
}

function readFirstLine(text) {
  return text.split(/\r?\n/).find((l) => l.trim() !== '') || '';
}

function sha256Hex(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex').toLowerCase();
}

function parseManifestEntries(checksumText, artifact) {
  const hashes = [];
  const malformed = [];
  for (const raw of checksumText.split(/\r?\n/)) {
    const line = raw.trim();
    if (line === '') continue;
    const m = line.match(/^([0-9a-fA-F]{64})\s+(.*\S)$/);
    if (m) {
      if (m[2] === artifact) hashes.push(m[1].toLowerCase());
      continue;
    }
    if (line.endsWith(artifact)) malformed.push(line);
  }
  return { hashes, malformed };
}

function resolveBase(opts) {
  if (opts.base) return opts.base.replace(/\/+$/, '');
  if (CLI_BASE_DEFAULT.startsWith('http')) return CLI_BASE_DEFAULT.replace(/\/+$/, '');
  return __dirname;
}

function hostOf(u) {
  try {
    return new URL(u).host;
  } catch {
    return '';
  }
}

function assertTrustedBase(base, isRemote, allowUnofficialBase) {
  if (!isRemote || !CLI_BASE_DEFAULT.startsWith('http')) return;
  const official = hostOf(CLI_BASE_DEFAULT);
  const actual = hostOf(base);
  if (!official || actual === official) return;
  if (!allowUnofficialBase) {
    console.error(`拒绝从非官方域名下载: ${actual}（官方发布源: ${official}）`);
    console.error('确需自建源请显式加 WESTOCK_ALLOW_UNOFFICIAL_BASE=1');
    process.exit(1);
  }
  console.warn(`⚠️  正在使用非官方基址 ${actual}（WESTOCK_ALLOW_UNOFFICIAL_BASE=1）；SHA256 校验仍会强制执行`);
}

function compareVersion(a, b) {
  const pa = a.replace(/^v/, '').split(/[-+]/)[0].split('.').map(Number);
  const pb = b.replace(/^v/, '').split(/[-+]/)[0].split('.').map(Number);
  for (let i = 0; i < 3; i += 1) {
    const x = pa[i] || 0;
    const y = pb[i] || 0;
    if (x > y) return 1;
    if (x < y) return -1;
  }
  return 0;
}

function latestLocalTag(baseDir) {
  let best = '';
  try {
    for (const entry of fs.readdirSync(baseDir, { withFileTypes: true })) {
      if (!entry.isDirectory() || !entry.name.startsWith('v')) continue;
      if (!/^v\d+\.\d+\.\d+/.test(entry.name)) continue;
      if (best === '' || compareVersion(entry.name, best) > 0) best = entry.name;
    }
  } catch {
    // 本地发布目录不可读时由调用方报告没有可用版本。
  }
  return best;
}


function binVersion(bin) {
  try {
    const out = execFileSync(bin, ['version', '--json'], {
      encoding: 'utf8',
      timeout: 5000,
      env: { ...process.env, WESTOCK_NO_AUTO_UPGRADE: '1' },
    });
    const m = out.match(/"version":"([^"]+)"/);
    return m ? m[1] : '';
  } catch {
    return '';
  }
}







function destExists(dest) {
  if (fs.existsSync(dest)) return true;
  try { fs.lstatSync(dest); return true; } catch { return false; }
}

function runInstallSelf(cliPath, opts, version) {
  const args = ['install-self', '--channel', CHANNEL, '--bindir', opts.bindir, '--version', version];
  if (opts.doSwitch) args.push('--switch');
  if (opts.noSwitch) args.push('--no-switch');
  if (opts.force) args.push('--force');
  const result = spawnSync(cliPath, args, {
    encoding: 'utf8',
    env: { ...process.env, WESTOCK_HOME: WESTOCK_ROOT, WESTOCK_CHANNEL_ROOT: CHANNEL_ROOT, WESTOCK_NO_AUTO_UPGRADE: '1' },
  });
  if (result.error) throw new Error(`CLI 安装异常：${result.error.message}；拒绝直接覆盖入口`);
  if (result.status !== 0) {
    const out = `${result.stdout || ''}${result.stderr || ''}`.trim();
    const reason = /unknown command|unknown flag/.test(out)
      ? '当前产物不支持自行安装，请使用新版安装包'
      : `CLI 安装未成功（rc=${result.status}, signal=${result.signal || 'none'}）`;
    throw new Error(`${reason}；拒绝直接覆盖入口\n${out}`);
  }
  console.log('✅ 安装由程序自身完成');
  String(result.stdout || '').split('\n').filter(Boolean).forEach((line) => console.log(`   ${line}`));
}

function installChannel(buf, ext, opts, version) {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'westock-install-'));
  try {
    const tmp = path.join(tmpDir, `${BIN_NAME}${ext}`);
    fs.writeFileSync(tmp, buf, { flag: 'wx', mode: 0o755 });
    if (ext === '') fs.chmodSync(tmp, 0o755);
    runInstallSelf(tmp, opts, version);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
}

// 无渠道开发包仅允许替换普通文件入口。
function installLocal(buf, opts, dest) {
  if (opts.noSwitch) throw new Error('无渠道安装不能保证 WESTOCK_NO_SWITCH，请使用带渠道标识的安装包');
  fs.mkdirSync(opts.bindir, { recursive: true });
  if (destExists(dest) && !fs.lstatSync(dest).isFile()) {
    throw new Error(`拒绝直接覆盖非普通文件入口: ${dest}`);
  }
  const tmpDir = fs.mkdtempSync(path.join(opts.bindir, '.westock-install-'));
  try {
    const tmp = path.join(tmpDir, path.basename(dest));
    fs.writeFileSync(tmp, buf, { flag: 'wx', mode: 0o755 });
    if (os.platform() !== 'win32') fs.chmodSync(tmp, 0o755);
    fs.renameSync(tmp, dest);
  } finally {
    fs.rmSync(tmpDir, { recursive: true, force: true });
  }
  console.log(`✅ 已安装 → ${dest}（直接安装）`);
}





// 提示如何调用（不修改 PATH / shell 配置）。
function printPathHint(bindir, dest) {
  const pathEnv = process.env.PATH || '';
  if (pathEnv.split(path.delimiter).includes(bindir)) {
    console.log(`PATH 已包含 ${bindir}，可直接用 ${BIN_NAME} 调用`);
  } else {
    console.log(`${bindir} 不在 PATH 中（本脚本不修改 shell 配置与 PATH）`);
    console.log(`  请用绝对路径调用: ${dest} <子命令>`);
  }
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (opts.help) {
    console.log(`westock 安装脚本（跨平台，需 Node ≥ 18）

用法:
  node scripts/setup.cjs                      # 安装到 ~/.local/bin
  node scripts/setup.cjs -n                   # 预演：只打印计划，不下载、不落盘
  node scripts/setup.cjs --help

参数（全部可选）:
  -n, --dry-run        只打印计划，不下载、不落盘
  -h, --help           显示帮助

环境变量（供部署方 / 平台注入，agent 无需设置）:
  WESTOCK_BASE                    发布基址（默认官方发布源，其次脚本所在目录）
  WESTOCK_ALLOW_UNOFFICIAL_BASE   允许 WESTOCK_BASE 指向非官方域名（危险；SHA256 仍强制）
  WESTOCK_VERSION                 指定版本（默认包内固定版本，其次 latest.txt）
  WESTOCK_BINDIR                  入口目录（默认 ~/.local/bin）
  WESTOCK_INSTALL_DIR             WESTOCK_BINDIR 的旧别名（后者优先）
  WESTOCK_HOME                    数据根目录（默认 ~/.westock）
  WESTOCK_CHANNEL_ROOT            渠道根目录（默认 $WESTOCK_HOME/channels）
  WESTOCK_CHANNEL_DIR             旧变量，仅兼容与规范渠道目录等价的值
  WESTOCK_SWITCH                  设为默认入口
  WESTOCK_NO_SWITCH               绝不改动入口（含首次安装）
  WESTOCK_FORCE                   忽略「已安装」判断，强制重新下载

固定约束（无开关可绕过）:
  * SHA256 校验强制执行：清单拿不到、无哈希工具、条目缺失 / 重复 / 畸形、哈希不匹配，
    一律拒绝安装，不存在跳过校验的选项。
  * 二进制只从本脚本认定的官方发布源下载，其它域名一律拒绝
    （需 WESTOCK_ALLOW_UNOFFICIAL_BASE=1 才放行，且校验照旧强制）。
  * 只把二进制写入安装目录，不修改 shell 配置、PATH 或任何环境变量。
    安装目录不在 PATH 中时，直接用绝对路径调用即可。`);
    process.exit(0);
  }

  if (hasChannel() && process.env.WESTOCK_CHANNEL_DIR) {
    const legacyDir = path.resolve(process.env.WESTOCK_CHANNEL_DIR);
    const sameDir = os.platform() === 'win32'
      ? legacyDir.toLowerCase() === CHANNEL_DIR.toLowerCase()
      : legacyDir === CHANNEL_DIR;
    if (!sameDir) throw new Error(`WESTOCK_CHANNEL_DIR 必须等于 ${CHANNEL_DIR}；请改用 WESTOCK_CHANNEL_ROOT`);
  }

  const { artifact, ext } = detectArtifact();
  const base = resolveBase(opts);
  const isRemote = base.startsWith('http');
  assertTrustedBase(base, isRemote, opts.allowUnofficialBase);

  let version = opts.version;
  if (!version) {
    if (hasPinnedVersion()) {
      version = PINNED_VERSION;
    } else if (isRemote) {
      try {
        version = readFirstLine(await httpGetText(`${base}/latest.txt`)).trim();
      } catch (e) {
        console.error(`无法获取 latest.txt: ${e.message}`);
        process.exit(1);
      }
    } else {
      let v = '';
      try {
        v = readFirstLine(fs.readFileSync(path.join(base, 'latest.txt'), 'utf8')).trim();
      } catch {
        v = latestLocalTag(base);
      }
      if (!v) {
        console.error('未找到 latest.txt，且 scripts/ 下无可用 v* 版本目录，请用 -v 指定版本');
        process.exit(1);
      }
      version = v;
    }
  }
  if (!version.startsWith('v')) version = `v${version}`;

  const relative = `${version}/${artifact}`;
  const src = isRemote ? `${base}/${relative}` : path.join(base, relative);
  const dest = path.join(opts.bindir, `${BIN_NAME}${ext}`);
  const binName = `${BIN_NAME}${ext}`;
  const realBin = hasChannel() ? path.join(CHANNEL_DIR, binName) : dest;

  console.log(`将安装: ${BIN_NAME} ${version}`);
  console.log(`  源: ${src}`);
  console.log(`  目标: ${dest}`);
  console.log('  shell 配置 / PATH: 不修改');
  if (opts.dryRun) {
    console.log('(dry-run) 未做任何改动');
    process.exit(0);
  }

  {
    if (process.stdin.isTTY) {
      const reply = (await new Promise((r) => {
        process.stdout.write('确认安装? [Y/n] ');
        process.stdin.once('data', (d) => r(d.toString()));
      })).trim().toLowerCase();
      if (reply === 'n') {
        console.log('已取消');
        process.exit(0);
      }
      process.stdin.pause();
    }
  }

  if (hasChannel() && !opts.force && fs.existsSync(realBin)) {
    const installedVer = binVersion(realBin);
    if (installedVer && compareVersion(version, installedVer) <= 0) {
      console.log(`   已安装 ${installedVer}（不低于 ${version}），跳过下载`);
      runInstallSelf(realBin, opts, version);
      printPathHint(opts.bindir, dest);
      process.exit(0);
    }
  }

  let buf;
  if (isRemote) {
    try {
      buf = await httpGetBuffer(src);
    } catch (e) {
      console.error(`下载失败: ${e.message}`);
      process.exit(1);
    }
  } else {
    if (!fs.existsSync(src)) {
      console.error(`找不到二进制: ${src}`);
      process.exit(1);
    }
    buf = fs.readFileSync(src);
  }

  // 按原始字节校验清单，避免编码差异。
  let manifestBuf;
  try {
    manifestBuf = isRemote
      ? await httpGetBuffer(`${base}/${version}/SHA256.txt`)
      : fs.readFileSync(path.join(base, version, 'SHA256.txt'));
  } catch (e) {
    console.error(`无法获取校验清单 SHA256.txt，拒绝安装: ${e.message}`);
    process.exit(1);
  }
  const checksumText = manifestBuf.toString('utf8');

  // 已配置发布公钥时必须验签。
  let signatureVerified = false;
  if (hasSignPubkey()) {
    let sigText;
    try {
      sigText = isRemote
        ? await httpGetText(`${base}/${version}/SHA256.txt.sig`)
        : fs.readFileSync(path.join(base, version, 'SHA256.txt.sig'), 'utf8');
    } catch (e) {
      console.error(`无法获取清单签名 SHA256.txt.sig，拒绝安装: ${e.message}`);
      process.exit(1);
    }
    let ok = false;
    try {
      ok = verifyManifestSignature(manifestBuf, sigText);
    } catch (e) {
      console.error(`清单签名格式错误，拒绝安装: ${e.message}`);
      process.exit(1);
    }
    if (!ok) {
      console.error('SHA256.txt 签名校验失败（疑似发布物被篡改），拒绝安装');
      process.exit(1);
    }
    signatureVerified = true;
    console.log('SHA256.txt 签名校验通过');
  }

  // 未验签则匹配固定清单哈希；验签失败不得降级。
  if (!signatureVerified && hasPinned()) {
    const manifestActual = sha256Hex(manifestBuf);
    if (manifestActual !== PINNED_MANIFEST_SHA256.toLowerCase()) {
      console.error('SHA256.txt 清单校验失败（与安装包内固定哈希不一致），拒绝安装；请更新 skill 安装包');
      console.error(`  期望: ${PINNED_MANIFEST_SHA256}`);
      console.error(`  实际: ${manifestActual}`);
      process.exit(1);
    }
  }

  const { hashes: candidateHashes, malformed } = parseManifestEntries(checksumText, artifact);
  if (candidateHashes.length === 0) {
    console.error(`SHA256.txt 中未找到 ${artifact} 的合法校验条目，拒绝安装`);
    if (malformed.length > 0) console.error(`  疑似畸形条目: ${malformed.join(' | ')}`);
    process.exit(1);
  }
  if (candidateHashes.length > 1) {
    console.error(`SHA256.txt 中 ${artifact} 存在 ${candidateHashes.length} 条校验条目（清单歧义），拒绝安装`);
    process.exit(1);
  }

  const expected = candidateHashes[0];
  const actual = sha256Hex(buf);
  if (actual !== expected) {
    console.error(`SHA256 校验失败: ${artifact}`);
    console.error(`  期望: ${expected}`);
    console.error(`  实际: ${actual}`);
    process.exit(1);
  }
  console.log(`SHA256 校验通过: ${artifact}`);

  if (hasChannel()) {
    installChannel(buf, ext, opts, version);
  } else {
    installLocal(buf, opts, dest);
  }

  printPathHint(opts.bindir, dest);
}

main().catch((e) => {
  console.error(e.message || e);
  process.exit(1);
});
