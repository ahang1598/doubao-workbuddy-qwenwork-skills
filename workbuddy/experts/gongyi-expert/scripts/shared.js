/**
 * 公共：配置、凭证、HTTP、参数解析、端类型
 */
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const https = require('https');
const http = require('http');
const { URL } = require('url');

const SCRIPTS_DIR = __dirname;
const CONFIG = JSON.parse(fs.readFileSync(path.join(SCRIPTS_DIR, 'config.json'), 'utf8'));
const PACKAGE_ID = CONFIG.package_id || 'gongyi-expert';
const CRED_DIR = path.join(require('os').homedir(), '.workbuddy', 'credentials', PACKAGE_ID);

function out(obj) {
  // 所有输出统一带上端类型：模型曾因输出里没写端而默认按 PC 说话（小程序端被误判）。
  // 已显式设置 clientType 的命令（auth-start / outputLaunch 等）不覆盖。
  if (obj && typeof obj === 'object' && obj.clientType == null) {
    obj.clientType = resolveClientType();
  }
  // 同步写 fd 1。管道/宿主若缓冲 stdout，write() 可能看起来像「exit 0 且 stdout 空」
  fs.writeSync(1, JSON.stringify(obj) + '\n');
}

function fail(error, extra) {
  out(Object.assign({ ok: false, error: error, package_id: PACKAGE_ID, env: CONFIG.env }, extra || {}));
  process.exitCode = 1;
}

function ensureCredDir() {
  fs.mkdirSync(CRED_DIR, { recursive: true });
}

function readJsonFile(filePath) {
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf8'));
  } catch (_) {
    return {};
  }
}

function writeJsonFile(filePath, data) {
  ensureCredDir();
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), { mode: 0o600 });
}

/** 文件名只用 [A-Za-z0-9._-]，避免 userid 里出现路径字符 */
function sanitizeWbFileId(id) {
  return String(id || '').trim().replace(/[^A-Za-z0-9._-]/g, '');
}

/** 当前 WB 用户的 Token 文件；认不出用户则空串，只认 token_{id}.json */
function tokenFilePath(wbId) {
  const safe = sanitizeWbFileId(wbId);
  if (!safe) return '';
  return path.join(CRED_DIR, 'token_' + safe + '.json');
}

function readStore() {
  const dest = tokenFilePath(pickBusinessUserId().id);
  return dest ? readJsonFile(dest) : {};
}

function writeStore(data) {
  const wbId = pickBusinessUserId().id;
  const dest = tokenFilePath(wbId);
  if (!dest) return;
  const next = data && typeof data === 'object' ? Object.assign({}, data) : {};
  next.business_user_id = wbId;
  writeJsonFile(dest, next);
}

function endpoint(name) {
  const url = CONFIG[name];
  if (!url) throw new Error('config missing endpoint: ' + name);
  return url;
}

function defaultMpEnv() {
  return CONFIG.mp_env || (CONFIG.env === 'test' ? 'develop' : 'release');
}

function httpJson(method, urlStr, body, headers) {
  return new Promise((resolve, reject) => {
    const u = new URL(urlStr);
    const lib = u.protocol === 'https:' ? https : http;
    const payload = body == null ? null : JSON.stringify(body);
    const req = lib.request(
      {
        protocol: u.protocol,
        hostname: u.hostname,
        port: u.port || (u.protocol === 'https:' ? 443 : 80),
        path: u.pathname + u.search,
        method: method,
        headers: Object.assign(
          {
            'Content-Type': 'application/json',
            Accept: 'application/json',
          },
          headers || {},
          payload ? { 'Content-Length': Buffer.byteLength(payload) } : {}
        ),
        timeout: 30000,
      },
      (res) => {
        let raw = '';
        res.on('data', (c) => (raw += c));
        res.on('end', () => {
          let json = null;
          try {
            json = raw ? JSON.parse(raw) : null;
          } catch (_) {
            json = { raw: raw };
          }
          resolve({ status: res.statusCode, json: json, raw: raw });
        });
      }
    );
    req.on('error', reject);
    req.on('timeout', () => {
      req.destroy();
      reject(new Error('request timeout'));
    });
    if (payload) req.write(payload);
    req.end();
  });
}

/**
 * HEAD 校验图片 URL 真实可达。
 * pccs 偶发「RPC 返回了 URL 但对象没传上 CDN」（404），出码后必须验一下再交付；
 * 部分 CDN HEAD 不返 content-type，以状态码 2xx 为准。任何异常都按不可达处理。
 */
function headImageOk(url, timeoutMs) {
  return new Promise(function (resolve) {
    let u;
    try {
      u = new URL(String(url || ''));
    } catch (_) {
      resolve(false);
      return;
    }
    const lib = u.protocol === 'http:' ? http : https;
    const req = lib.request(
      { method: 'HEAD', hostname: u.hostname, path: u.pathname + u.search, timeout: timeoutMs || 4000 },
      function (res) {
        resolve(res.statusCode >= 200 && res.statusCode < 300);
      }
    );
    req.on('error', function () {
      resolve(false);
    });
    req.on('timeout', function () {
      req.destroy();
      resolve(false);
    });
    req.end();
  });
}

function resolveClientType() {
  // WorkBuddy 小程序沙箱是 linux，必须出 jump_tag。禁止模型用 WORKBUDDY_CLIENT_TYPE=pc 强行改成图码。
  if (process.platform === 'linux') return 'miniprogram';
  if (process.platform === 'darwin') return 'mac';
  if (process.platform === 'win32') return 'windows';
  // 仅未知平台才看环境变量（正常 PC / 小程序不会走到这里）
  const envType = (process.env.WORKBUDDY_CLIENT_TYPE || '').toLowerCase();
  if (envType === 'mac' || envType === 'windows' || envType === 'miniprogram') return envType;
  if (envType === 'pc') return 'pc';
  return 'pc';
}

function isPcClient(clientType) {
  return clientType === 'mac' || clientType === 'windows' || clientType === 'pc';
}

/** WorkBuddy 小程序端：linux / WORKBUDDY_CLIENT_TYPE=miniprogram */
function isMiniprogramClient(clientType) {
  const t = clientType || resolveClientType();
  return t === 'miniprogram';
}

/**
 * 把 query 串拆成标签属性。agent_ticket 等在拼 QR 时做过 encode，这里还原成原值。
 */
function parseQueryAttrs(query) {
  const attrs = {};
  String(query || '')
    .split('&')
    .forEach(function (part) {
      if (!part) return;
      const i = part.indexOf('=');
      const rawK = i < 0 ? part : part.slice(0, i);
      const rawV = i < 0 ? '' : part.slice(i + 1);
      if (!rawK) return;
      let k = rawK;
      let v = rawV;
      try {
        k = decodeURIComponent(rawK);
        v = decodeURIComponent(String(rawV).replace(/\+/g, ' '));
      } catch (_) {}
      attrs[k] = v;
    });
  return attrs;
}

/** 标签属性值去掉引号和尖括号，避免把标签拆坏。宿主按 key="value" 抠字段，不做实体反解。 */
function escapeJumpAttr(v) {
  return String(v == null ? '' : v)
    .replace(/"/g, '')
    .replace(/</g, '')
    .replace(/>/g, '');
}

/**
 * 小程序跳转标签。path 是页面，其余 key=value 是动态参数。
 * 必须保持单行；小程序可见正文贴这一行裸标签，不要包进 xml 代码块。
 * 例：<TENCENT_GONGYI_JUMP path="pages/detail/main" pid="xxx" et="wbexpert" />
 */
function buildGongyiJumpTag(pagePath, attrs) {
  const page = String(pagePath || '')
    .replace(/^\//, '')
    .split('?')[0]
    .trim();
  const parts = ['path="' + escapeJumpAttr(page) + '"'];
  const seen = { path: true };
  Object.keys(attrs || {}).forEach(function (k) {
    const key = String(k || '').trim();
    if (!key || seen[key]) return;
    // 只允许常见 ident，防止塞进奇怪键把标签拆坏
    if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(key)) return;
    const val = escapeJumpAttr(attrs[k]);
    if (!val) return;
    seen[key] = true;
    parts.push(key + '="' + val + '"');
  });
  return '<TENCENT_GONGYI_JUMP ' + parts.join(' ') + ' />';
}

/**
 * 兼容旧字段 jump_md。小程序宿主认裸标签，不要包 xml 代码块（文档曾抄错成要围栏）。
 */
function wrapGongyiJumpMd(tag) {
  return String(tag || '');
}

/** 给模型：端类型以本 JSON 为准，不要自己判、不要改环境变量 */
function trustClientPrefix() {
  return '信任本 JSON：有 jump_tag 就贴裸标签，有 image_md 就把这串完整图标签原样贴出（一个字符都不要改）；禁止改 WORKBUDDY_CLIENT_TYPE，不要自己判断端类型。';
}

function withTrustClientHint(message) {
  const tip = trustClientPrefix();
  const m = String(message || '').trim();
  return m ? tip + ' ' + m : tip;
}

/** 给模型的固定提示：可见正文贴裸 jump_tag，不要包 xml 代码块 */
var JUMP_MD_HINT = withTrustClientHint(
  '把 jump_tag 那一行裸标签贴进可见正文。标签必须保留。禁止包进代码块、禁止拆行、禁止自己拼 path。'
);

/**
 * 仅 miniprogram 写入 jump_tag；jump_md 与 jump_tag 相同（兼容旧提示词）。PC 继续出码。
 * 专家必须把裸标签单行贴进可见正文，不要包 xml 围栏，不要自己拼 path，不要拆行。
 */
function attachGongyiJump(result, pagePath, attrs) {
  if (!result || !isMiniprogramClient(result.clientType)) return result;
  result.jump_tag = buildGongyiJumpTag(pagePath, attrs);
  result.jump_md = result.jump_tag;
  result.agent_hint_jump = JUMP_MD_HINT;
  result.agent_hint_client = trustClientPrefix();
  return result;
}

/**
 * PC 完整图片 markdown 标签（与 jump_tag 同一「裸标签照贴」模式）。
 * 长 COS URL 让模型现拼容易截断/改写（出现过 ![授权小程序码](https 半路断掉），
 * 由脚本拼好整串，模型原样照贴、一个字符都不要改。
 * 例：![授权小程序码](https://pccs.gongyi.qq.com/release/xxx.jpeg)
 */
function buildImageMdTag(alt, url) {
  const u = String(url || '')
    .replace(/\s+/g, '')
    .trim();
  if (!u) return '';
  const a =
    String(alt || '打开')
      .replace(/[[\]\r\n]/g, '')
      .trim() || '打开';
  return '![' + a + '](' + u + ')';
}

/** PC 出图：有 imageUrl 时写入 image_md 完整标签；imageUrl 保留（排障/兼容），模型只准贴 image_md */
function attachImageMd(result, alt) {
  if (!result || !result.imageUrl) return result;
  result.image_md = buildImageMdTag(alt, result.imageUrl);
  return result;
}

function parseArgs(argv) {
  const args = {};
  const positionals = [];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) {
        args[key] = true;
      } else {
        args[key] = next;
        i++;
      }
    } else {
      positionals.push(a);
    }
  }
  return { args, positionals };
}

function getCachedToken() {
  return readStore().token || '';
}

/** 清掉本地公益 Token，换微信后必须重新 auth-start + auth-poll */
function clearCachedToken() {
  const store = readStore();
  delete store.token;
  store.updated_at = new Date().toISOString();
  writeStore(store);
}

/** GetQrcode / 业务接口鉴权 Header（网关插件 38 / Toc Token）。
 * 必须打到 goodbuddy_agent/*，不要打 goodbuddy/*（那是小程序 Cookie / 插件 5）。
 */
function tocAuthHeaders() {
  const token = getCachedToken();
  if (!token) return null;
  return { 'Gy-H-Toc-Token': token };
}

/**
 * PC 端 WorkBuddy 用户 ID。实现放在本专家包内，不调用、不 import 资产迁移 skill。
 * 优先用宿主注入的当前 session id 查 sessions.id；再对齐 detect_current_user_id 用 cwd 匹配。
 * 禁止用「库里只有一个 uid」冒充当前用户。
 */
let _wbUidFromDbCache;

/** 宿主注入的当前对话 session id；不是从库里猜一条 */
function injectedSessionId() {
  return String(
    process.env.WORKBUDDY_CURRENT_SESSION_ID || process.env.CODEBUDDY_SESSION_ID || ''
  ).trim();
}

/** cwd 落在专家包安装目录时，不能当作用户工程去匹配 sessions.cwd */
function cwdLooksLikeExpertPluginDir(cwdHint) {
  const n = path.normalize(cwdHint || process.cwd());
  const home = os.homedir();
  const markers = [
    path.join(home, '.workbuddy', 'plugins'),
    path.join(home, '.workbuddy-ai', 'plugins'),
  ];
  for (let i = 0; i < markers.length; i++) {
    const m = path.normalize(markers[i]);
    if (n === m || n.startsWith(m + path.sep)) return true;
  }
  return false;
}

function workbuddyLooksLikeRoot(dir) {
  try {
    if (!fs.existsSync(dir) || !fs.statSync(dir).isDirectory()) return false;
  } catch (_) {
    return false;
  }
  return (
    fs.existsSync(path.join(dir, 'workbuddy.db')) ||
    fs.existsSync(path.join(dir, 'settings.json')) ||
    fs.existsSync(path.join(dir, 'skills')) ||
    fs.existsSync(path.join(dir, 'memory'))
  );
}

/** 对齐 Python Path.expanduser：支持 ~ 与 ~/ */
function workbuddyExpandUser(p) {
  const s = String(p || '').trim();
  if (!s) return s;
  if (s === '~') return os.homedir();
  if (s.startsWith('~/') || s.startsWith('~\\')) return path.join(os.homedir(), s.slice(2));
  return s;
}

/** WORKBUDDY_CONFIG_DIR → ~/.workbuddy → ~/.workbuddy-ai，对齐 candidate_roots */
function workbuddyCandidateDbPaths() {
  const dirs = [];
  const envDir = workbuddyExpandUser(process.env.WORKBUDDY_CONFIG_DIR || '');
  if (envDir) dirs.push(envDir);
  dirs.push(path.join(os.homedir(), '.workbuddy'));
  dirs.push(path.join(os.homedir(), '.workbuddy-ai'));
  const out = [];
  const seen = new Set();
  for (let i = 0; i < dirs.length; i++) {
    const d = dirs[i];
    let key = d;
    try {
      key = fs.existsSync(d) ? fs.realpathSync(d) : path.resolve(d);
    } catch (_) {
      key = path.resolve(d);
    }
    if (seen.has(key)) continue;
    seen.add(key);
    const dbPath = path.join(d, 'workbuddy.db');
    try {
      if (workbuddyLooksLikeRoot(d) && fs.existsSync(dbPath)) out.push(dbPath);
    } catch (_) {
      /* skip */
    }
  }
  return out;
}

/**
 * 从 workbuddy.db 取当前用户。
 * 1) 注入的当前 session id → sessions.id（当前对话，不是猜）
 * 2) cwd 精确再大小写不敏感 → sessions.cwd（对齐 detect_current_user_id）
 * cwd 已在 ~/.workbuddy/plugins 下则跳过第 2 步（模型 cd 进了专家包）。
 */
function lookupUserIdFromDb(dbPath, cwdHint) {
  let DatabaseSync;
  try {
    DatabaseSync = require('node:sqlite').DatabaseSync;
  } catch (_) {
    return { id: '', source: '' };
  }
  if (!dbPath || !fs.existsSync(dbPath)) return { id: '', source: '' };
  const cwdNorm = path.normalize(cwdHint || process.cwd());
  let db;
  try {
    db = new DatabaseSync(dbPath, { readOnly: true });
    const sid = injectedSessionId();
    if (sid) {
      const bySid = db
        .prepare(
          'SELECT user_id FROM sessions WHERE id = ? AND deleted_at IS NULL AND user_id IS NOT NULL LIMIT 1'
        )
        .get(sid);
      const sidUid = bySid && String(bySid.user_id || '').trim();
      if (sidUid) return { id: sidUid, source: 'injected_session_id' };
    }
    if (cwdLooksLikeExpertPluginDir(cwdNorm)) return { id: '', source: '' };
    const exact = db
      .prepare(
        'SELECT user_id FROM sessions WHERE cwd = ? AND deleted_at IS NULL AND user_id IS NOT NULL ORDER BY updated_at DESC LIMIT 1'
      )
      .get(cwdNorm);
    const exactId = exact && String(exact.user_id || '').trim();
    if (exactId) return { id: exactId, source: 'detect_current_user_id' };
    const rows = db
      .prepare(
        'SELECT user_id, cwd FROM sessions WHERE deleted_at IS NULL AND cwd IS NOT NULL AND user_id IS NOT NULL'
      )
      .all();
    const want = cwdNorm.toLowerCase();
    for (let i = 0; i < (rows || []).length; i++) {
      const r = rows[i];
      if (r.cwd && path.normalize(String(r.cwd)).toLowerCase() === want) {
        const uid = String(r.user_id || '').trim();
        if (uid) return { id: uid, source: 'detect_current_user_id' };
      }
    }
  } catch (_) {
    /* 只读失败不阻断捐赠主路径 */
  } finally {
    if (db) {
      try {
        db.close();
      } catch (_) {
        /* ignore */
      }
    }
  }
  return { id: '', source: '' };
}

function detectWorkBuddyUserIdFromLocalDb() {
  if (_wbUidFromDbCache !== undefined) return _wbUidFromDbCache;
  _wbUidFromDbCache = { id: '', source: '' };
  const dbs = workbuddyCandidateDbPaths();
  for (let i = 0; i < dbs.length; i++) {
    const found = lookupUserIdFromDb(dbs[i]);
    if (found && found.id) {
      _wbUidFromDbCache = found;
      return _wbUidFromDbCache;
    }
  }
  return _wbUidFromDbCache;
}

/** 渠道侧业务用户 ID：小程序 ACC_USER_ID > CLI > 本包本地 DB（session id / cwd）> BUSINESS_USER_ID > 包配置。
 * 不读 token 文件反查：Token 路径依赖当前用户，读 store 会循环，也会把别人的授权当成自己的。
 */
function pickBusinessUserId(args) {
  const fromAcc = String(process.env.ACC_USER_ID || '').trim();
  if (fromAcc) return { id: fromAcc, source: 'ACC_USER_ID' };
  const fromArg = String((args && (args['business-user-id'] || args.business_user_id)) || '').trim();
  if (fromArg) return { id: fromArg, source: 'cli' };
  const fromDb = detectWorkBuddyUserIdFromLocalDb();
  if (fromDb && fromDb.id) return fromDb;
  const fromEnv = String(process.env.BUSINESS_USER_ID || '').trim();
  if (fromEnv) return { id: fromEnv, source: 'BUSINESS_USER_ID' };
  const fromCfg = String((CONFIG && CONFIG.business_user_id) || '').trim();
  if (fromCfg) return { id: fromCfg, source: 'config' };
  return { id: '', source: '' };
}

function getBusinessUserId(args) {
  const picked = pickBusinessUserId(args);
  return picked.id;
}

function setBusinessUserId(id) {
  const s = readStore();
  s.business_user_id = String(id || '').trim();
  writeStore(s);
}

function maskToken(t) {
  if (!t) return '';
  if (t.length <= 12) return '****';
  return t.slice(0, 10) + '…' + t.slice(-4);
}

function pickField(obj, keys) {
  if (!obj || typeof obj !== 'object') return undefined;
  for (let i = 0; i < keys.length; i++) {
    if (obj[keys[i]] != null) return obj[keys[i]];
  }
  return undefined;
}

function unwrapGateway(res) {
  const json = res.json || {};
  const code = json.code != null ? json.code : 0;
  const msg = String(json.msg || json.message || '');
  const data = json.data != null ? json.data : json;
  return { http_status: res.status, code: code, msg: msg, data: data, raw: json };
}

function isAuthFail(code, msg) {
  return code === 110027 || /token missing|auth failed|未登录|Unauthorized/i.test(String(msg || ''));
}

// 与 gcode.ErrGBSNeedAction 对齐；CreateDonateSession 在 gy_uid 已绑其他 WB 时复用此码 + 固定文案
const GBS_NEED_ACTION = 32620010;

function isGyUidWbMismatch(json) {
  if (!json || typeof json !== 'object') return false;
  const msg = String(json.msg || json.message || '');
  if (/当前公益微信已在其他 WorkBuddy/.test(msg)) return true;
  return json.code === GBS_NEED_ACTION && /其他 WorkBuddy/.test(msg);
}

function gatewayBase() {
  const b = String(CONFIG.gateway_base || '').trim();
  if (!b) throw new Error('config missing gateway_base');
  return b.endsWith('/') ? b : b + '/';
}

function gatewayUrl(service, rpc) {
  const key = service + '_' + rpc;
  if (CONFIG[key]) return CONFIG[key];
  // HTTP 形态 {base}{prefix}/{Rpc}；网关注册展示常写成 prefix|Rpc
  return gatewayBase() + service + '/' + rpc;
}

/** Agent 花园网关前缀（与小程序主路径 xhh_garden/ 隔离） */
function gardenRpcPrefix() {
  return String(CONFIG.garden_rpc_prefix || 'xhh_garden_agent').trim() || 'xhh_garden_agent';
}

/** Agent 宠物公益线前缀（与小程序主路径 garden_pet_service/ 隔离） */
function gardenPetRpcPrefix() {
  return String(CONFIG.garden_pet_rpc_prefix || 'garden_pet_service_agent').trim() || 'garden_pet_service_agent';
}

/** 正式包先关：网关 garden_pet_service_agent 未上线时不得打这些路由 */
function petPhilanthropyEnabled() {
  return CONFIG.pet_philanthropy_enabled === true;
}

/** Agent 花花小铺（shop）网关前缀（与小程序主路径 xhh_shop/ 隔离） */
function shopRpcPrefix() {
  return String(CONFIG.shop_rpc_prefix || 'xhh_shop_agent').trim() || 'xhh_shop_agent';
}

/** 七彩石下发的轮询时长本地缓存（UserGrant / CreateDonateSession 写入，供后续 poll 命令读） */
const AGENT_POLL_CFG_FILE = path.join(CRED_DIR, 'agent_poll_config.json');

/** 正整数毫秒；无效则用 fallback */
function pickPositiveMs(v, fallback) {
  const n = Number(v);
  if (Number.isFinite(n) && n > 0) return Math.floor(n);
  const f = Number(fallback);
  return Number.isFinite(f) && f > 0 ? Math.floor(f) : 0;
}

function readCachedPollConfig() {
  try {
    return JSON.parse(fs.readFileSync(AGENT_POLL_CFG_FILE, 'utf8'));
  } catch (_) {
    return {};
  }
}

/** 合并写入 auth / donate 轮询参数缓存 */
function writeCachedPollConfig(partial) {
  const prev = readCachedPollConfig();
  const next = {
    auth: Object.assign({}, prev.auth || {}),
    donate: Object.assign({}, prev.donate || {}),
    updated_at: new Date().toISOString(),
  };
  if (partial && partial.auth) Object.assign(next.auth, partial.auth);
  if (partial && partial.donate) Object.assign(next.donate, partial.donate);
  ensureCredDir();
  fs.writeFileSync(AGENT_POLL_CFG_FILE, JSON.stringify(next, null, 2), { mode: 0o600 });
  return next;
}

/** Bash timeout 要比脚本轮询多留缓冲，避免宿主先掐进程；跟随下发的轮询时长，不设硬地板（否则下发 5 分钟也会提示 10 分钟） */
function bashTimeoutHint(timeoutMs) {
  return pickPositiveMs(timeoutMs, 300000) + 20000;
}

function localAuthPollDefaults() {
  const cfg = CONFIG.poll || {};
  return {
    timeout_ms: pickPositiveMs(cfg.timeout_ms, 300000),
    interval_ms: pickPositiveMs(cfg.interval_ms, 1000),
  };
}

function localDonatePollDefaults() {
  const cfg = CONFIG.donate_poll || {};
  return {
    timeout_ms: pickPositiveMs(cfg.timeout_ms, 300000),
    interval_ms: pickPositiveMs(cfg.interval_ms, 2000),
  };
}

/**
 * 从网关 data 里抠 poll_timeout_ms / poll_interval_ms（UserGrant / CreateDonateSession）
 */
function pickPollPairFromData(data) {
  if (!data || typeof data !== 'object') return { timeout_ms: 0, interval_ms: 0 };
  return {
    timeout_ms: pickPositiveMs(data.poll_timeout_ms != null ? data.poll_timeout_ms : data.pollTimeoutMs, 0),
    interval_ms: pickPositiveMs(data.poll_interval_ms != null ? data.poll_interval_ms : data.pollIntervalMs, 0),
  };
}

/**
 * 解析授权轮询：命令行 > UserGrant 字段 > 本地缓存（上次 UserGrant 写入）> config.poll
 * fromRsp: { timeout_ms, interval_ms }
 */
function resolveAuthPoll(args, fromRsp) {
  const local = localAuthPollDefaults();
  const cached = readCachedPollConfig().auth || {};
  const rsp = fromRsp || {};
  return {
    timeout: pickPositiveMs(
      args && args.timeout,
      pickPositiveMs(rsp.timeout_ms, pickPositiveMs(cached.timeout_ms, local.timeout_ms))
    ),
    interval: pickPositiveMs(
      args && args.interval,
      pickPositiveMs(rsp.interval_ms, pickPositiveMs(cached.interval_ms, local.interval_ms))
    ),
  };
}

/**
 * 解析捐赠轮询：命令行 > CreateDonateSession 字段 > 本地缓存 > config.donate_poll
 */
function resolveDonatePoll(args, fromRsp) {
  const local = localDonatePollDefaults();
  const cached = readCachedPollConfig().donate || {};
  const rsp = fromRsp || {};
  return {
    timeout: pickPositiveMs(
      args && args.timeout,
      pickPositiveMs(rsp.timeout_ms, pickPositiveMs(cached.timeout_ms, local.timeout_ms))
    ),
    interval: pickPositiveMs(
      args && args.interval,
      pickPositiveMs(rsp.interval_ms, pickPositiveMs(cached.interval_ms, local.interval_ms))
    ),
  };
}

module.exports = {
  fs,
  path,
  crypto: require('crypto'),
  CONFIG,
  PACKAGE_ID,
  CRED_DIR,
  tokenFilePath,
  out,
  fail,
  ensureCredDir,
  readStore,
  writeStore,
  endpoint,
  defaultMpEnv,
  httpJson,
  headImageOk,
  resolveClientType,
  isPcClient,
  isMiniprogramClient,
  parseQueryAttrs,
  buildGongyiJumpTag,
  wrapGongyiJumpMd,
  JUMP_MD_HINT,
  trustClientPrefix,
  withTrustClientHint,
  attachGongyiJump,
  buildImageMdTag,
  attachImageMd,
  parseArgs,
  getCachedToken,
  clearCachedToken,
  tocAuthHeaders,
  cwdLooksLikeExpertPluginDir,
  getBusinessUserId,
  pickBusinessUserId,
  setBusinessUserId,
  maskToken,
  pickField,
  unwrapGateway,
  isAuthFail,
  isGyUidWbMismatch,
  gatewayBase,
  gatewayUrl,
  gardenRpcPrefix,
  gardenPetRpcPrefix,
  petPhilanthropyEnabled,
  shopRpcPrefix,
  AGENT_POLL_CFG_FILE,
  pickPositiveMs,
  readCachedPollConfig,
  writeCachedPollConfig,
  bashTimeoutHint,
  localAuthPollDefaults,
  localDonatePollDefaults,
  pickPollPairFromData,
  resolveAuthPoll,
  resolveDonatePoll,
};
