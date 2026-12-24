/**
 * 项目搜索 / 详情出码 / 捐赠拉起
 */
'use strict';

const crypto = require('crypto');
const S = require('../../../scripts/shared');

/** 「今天适合支持什么」脚本随机池，不要让模型自己抽 */
const TODAY_CATEGORIES = ['儿童', '特殊群体', '老人', '女性', '自然'];

/** 换方向时尽量避开上一轮品类；exclude 不在池里则仍全池随机 */
function pickTodayCategory(exclude) {
  const skip = String(exclude || '').trim();
  const pool = TODAY_CATEGORIES.filter((c) => c !== skip);
  const list = pool.length ? pool : TODAY_CATEGORIES;
  return list[crypto.randomInt(list.length)];
}

/** 上一轮 SmartSearch 路径，供「换一个项目」复用 search_id、「换方向」避开品类 */
function lastSearchPath() {
  return S.path.join(S.CRED_DIR, 'last_smart_search.json');
}

function loadLastSmartSearch() {
  try {
    const rec = JSON.parse(S.fs.readFileSync(lastSearchPath(), 'utf8'));
    return rec && typeof rec === 'object' ? rec : null;
  } catch (_) {
    return null;
  }
}

function saveLastSmartSearch(rec) {
  S.ensureCredDir();
  S.fs.writeFileSync(lastSearchPath(), JSON.stringify(rec, null, 2), { mode: 0o600 });
}

/** 上一轮若落在五类池里，换方向时把这类排除 */
function categoryToExclude(last) {
  if (!last) return '';
  const picked = String(last.picked_category || '').trim();
  if (picked && TODAY_CATEGORIES.indexOf(picked) >= 0) return picked;
  const kw0 = Array.isArray(last.keywords) ? String(last.keywords[0] || '').trim() : '';
  if (kw0 && TODAY_CATEGORIES.indexOf(kw0) >= 0) return kw0;
  return '';
}

/** --exclude-pid 可逗号分隔；换一个时滤掉上一轮项目 */
function parseExcludePids(args) {
  const raw = (args && (args['exclude-pid'] || args['exclude-pids'])) || '';
  return String(raw)
    .split(/[,，\s]+/)
    .map((s) => s.trim())
    .filter(Boolean);
}

function candidatePid(item) {
  return String((item && (item.pid || item.Pid)) || '').trim();
}

/** 出码 JSON 带上标题/摘要，避免模型只贴码不介绍项目 */
function pickBriefFromProject(data) {
  const card = data && (data.project || data);
  const title = String((card && (card.title || card.Title)) || '').trim();
  const summary = String(
    (card &&
      (card.ai_summary ||
        card.aiSummary ||
        card.summary ||
        card.Summary ||
        card.story ||
        card.Story)) ||
      ''
  ).trim();
  return { title: title, summary: summary };
}

async function fetchProjectBrief(pid) {
  const headers = S.tocAuthHeaders();
  if (!headers || !pid) return { title: '', summary: '' };
  try {
    const res = await S.httpJson('POST', S.endpoint('get_project_by_pid'), { pid: pid }, headers);
    const json = res.json || {};
    if (json.code != null && json.code !== 0) return { title: '', summary: '' };
    return pickBriefFromProject(json.data != null ? json.data : json);
  } catch (e) {
    return { title: '', summary: '' };
  }
}

function detailPagePath() {
  return S.CONFIG.detail_page || 'pages/detail/main';
}

function detailEt() {
  return S.CONFIG.detail_et || 'wbexpert';
}

function donateSpmet() {
  return S.CONFIG.donate_spmet || '2712.18116.18117';
}

function donateMoneyFen() {
  const n = Number(S.CONFIG.donate_money_fen);
  return n > 0 ? n : 100;
}

/** 会话接口 money_fen 优先；缺省才用包配置兜底 */
function pickSessionMoneyFen(data) {
  const raw = data && (data.money_fen != null ? data.money_fen : data.moneyFen);
  const n = Number(raw);
  if (n > 0) return Math.floor(n);
  return donateMoneyFen();
}

/** 给用户看的金额文案：100→1 元，1→1 分 */
function formatMoneyFen(fen) {
  const n = Number(fen);
  if (!(n > 0)) return '';
  if (n % 100 === 0) return n / 100 + ' 元';
  if (n === 1) return '1 分';
  return (n / 100).toFixed(2) + ' 元';
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * 捐赠轮询参数：命令行 > CreateDonateSession 缓存 > 本地 config.donate_poll。
 * --once 只查一次。
 */
function donatePollConfig(args) {
  const once = !!(args && (args.once === true || args.once === '1' || args.once === 1));
  const poll = S.resolveDonatePoll(args, null);
  return {
    once: once,
    interval: poll.interval,
    timeout: poll.timeout,
  };
}

/** 超时/过期给固定操作提示；成功不写死 say，由 Skill few-shot + 项目信息组织 */
function donateStatusSay(status, timedOut) {
  if (timedOut) return '这几分钟还没看到捐赠结果，你可以稍后再叫我看一眼。';
  if (status === 'expired') return '这次捐赠入口可能过期了，需要的话我再帮你出一次。';
  return '';
}

async function queryDonateStatus(headers, ticket) {
  const res = await S.httpJson(
    'POST',
    S.endpoint('get_donate_status'),
    { agent_ticket: ticket },
    headers
  );
  const json = res.json || {};
  if (json.code != null && json.code !== 0) {
    return {
      error: failAuthOr(json, 'DONATE_STATUS_FAILED'),
      gateway: json,
      http_status: res.status,
      message: String(json.msg || json.message || ''),
    };
  }
  const data = json.data != null ? json.data : json;
  return {
    status: String(data.status || data.Status || ''),
    amount: data.amount != null ? data.amount : data.Amount,
    gy_transcode: data.gy_transcode || data.gyTranscode || '',
    // 流水把 notify 写完后才为 true，只用来决定何时结束轮询
    notify_ready: data.growth_task_ready === true || data.growthTaskReady === true,
  };
}

/** 仅看项目：不带票、不自动拉起捐赠浮层 */
function browseParams(pid) {
  return 'pid=' + pid + '&et=' + detailEt();
}

/** 捐赠拉起：opaque ticket + spmet + action=pay 自动开浮层 + money=分（金额来自 CreateDonateSession） */
function donateParams(pid, ticket, moneyFen) {
  const fen = Number(moneyFen) > 0 ? Math.floor(Number(moneyFen)) : donateMoneyFen();
  return (
    'pid=' +
    pid +
    '&agent_ticket=' +
    encodeURIComponent(ticket) +
    '&spmet=' +
    donateSpmet() +
    '&action=pay&money=' +
    fen
  );
}

async function fetchProjectQrcode(pid, params) {
  const headers = S.tocAuthHeaders();
  if (!headers) {
    return { res: null, url: '', page: detailPagePath(), params: params || '', mp_env: S.defaultMpEnv(), no_token: true };
  }
  const page = detailPagePath();
  const qrParams = params || browseParams(pid);
  const body = {
    page: page,
    params: qrParams,
    appid: S.CONFIG.gongyi_mp_appid,
    env: S.defaultMpEnv(),
  };
  const res = await S.httpJson('POST', S.endpoint('get_qrcode'), body, headers);
  const data = res.json && (res.json.data != null ? res.json.data : res.json);
  const url = data && (data.url || data.Url);
  return { res: res, url: url, page: page, params: qrParams, mp_env: body.env };
}

function failAuthOr(json, fallback) {
  const msg = String((json && (json.msg || json.message)) || '');
  const code = json && json.code;
  return S.isAuthFail(code, msg) ? 'AUTH_FAILED' : fallback;
}

function register(commands) {
  /**
   * 仅看项目：PC 出详情页小程序码；小程序端返回可拉起 path。
   * 用法: project-qrcode --pid <pid>
   */
  commands['project-qrcode'] = async function (argv) {
    const { args } = S.parseArgs(argv || []);
    const pid = String(args.pid || '').trim();
    if (!pid) {
      S.fail('INVALID_PARAM', { message: '需要 --pid' });
      return;
    }
    await outputLaunch(pid, browseParams(pid), {
      browse_only: true,
      messagePc:
        '把 image_md 那串完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行）。先介绍 title/summary。不要复用授权图。',
      messageLaunch: '贴 jump_tag，先介绍 title/summary，再引导去看项目。',
    });
  };

  /**
   * 捐赠推荐：CreateDonateSession 后出带票 path（自动拉起捐赠浮层；预填金额以接口 money_fen 为准）。
   * 用法: project-donate-launch --pid <pid>
   * 用户 ID：小程序 ACC_USER_ID；PC 优先注入 session id，再匹配 sessions.cwd。不要让用户填。
   */
  commands['project-donate-launch'] = async function (argv) {
    const { args } = S.parseArgs(argv || []);
    const pid = String(args.pid || '').trim();
    if (!pid) {
      S.fail('INVALID_PARAM', { message: '需要 --pid' });
      return;
    }
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }
    const busiUserId = S.getBusinessUserId(args);
    if (!busiUserId) {
      // message 给排障；say 给用户。缺的是宿主注入，用户补不了，不要让用户填 ID。
      S.fail('BUSINESS_USER_ID_MISSING', {
        message: '缺少 WorkBuddy 用户 ID（小程序无 ACC_USER_ID，PC 未能从本地会话目录识别当前用户）',
        pid: pid,
        say: '找不到你的 WorkBuddy 用户 ID，捐赠页暂时打不开。',
      });
      return;
    }
    if (args['business-user-id'] || args.business_user_id) {
      S.setBusinessUserId(busiUserId);
    }

    let ticket = '';
    let moneyFen = donateMoneyFen();
    let donatePoll = S.localDonatePollDefaults();
    try {
      const res = await S.httpJson(
        'POST',
        S.endpoint('create_donate_session'),
        { pid: pid, channel: 'workbuddy', business_user_id: busiUserId },
        headers
      );
      const json = res.json || {};
      if (json.code != null && json.code !== 0) {
        if (S.isGyUidWbMismatch(json)) {
          // 旧 Token 绑的是别的 WB 用过的公益微信；不清掉会反复撞同一错误
          S.clearCachedToken();
          S.fail('GYUID_WB_MISMATCH', {
            gateway: json,
            http_status: res.status,
            pid: pid,
            need_reauth: true,
            wait_user_switch_wechat: true,
            message: String(json.msg || json.message || ''),
            say: '授权微信和你现在登录 WorkBuddy 的不是同一个。**请换成当前这个微信号，再跟我说一声，我带你重新授权。**',
          });
          return;
        }
        S.fail(failAuthOr(json, 'CREATE_SESSION_FAILED'), {
          gateway: json,
          http_status: res.status,
          message: String(json.msg || json.message || ''),
          pid: pid,
        });
        return;
      }
      const data = json.data != null ? json.data : json;
      ticket = String(data.agent_ticket || data.agentTicket || '').trim();
      if (!ticket) {
        S.fail('CREATE_SESSION_FAILED', { message: '未返回 agent_ticket', gateway: json, pid: pid });
        return;
      }
      moneyFen = pickSessionMoneyFen(data);
      // 七彩石捐赠轮询时长（与 expire_at / 票 Redis TTL 无关）
      const pollPair = S.pickPollPairFromData(data);
      if (pollPair.timeout_ms || pollPair.interval_ms) {
        S.writeCachedPollConfig({ donate: pollPair });
      }
      const resolved = S.resolveDonatePoll({}, pollPair);
      donatePoll = { timeout_ms: resolved.timeout, interval_ms: resolved.interval };
    } catch (e) {
      S.fail('CREATE_SESSION_ERROR', { message: String(e.message || e), pid: pid });
      return;
    }

    const amountText = formatMoneyFen(moneyFen);
    const bashMs = S.bashTimeoutHint(donatePoll.timeout_ms);
    const pollHint =
      'must_poll_now=true：同一回合立刻 get-donate-status（Bash timeout≥' +
      bashMs +
      '，--agent-ticket 用本次 agent_ticket）。轮询返回前禁止结束回合、禁止只说换个方向就停；拿到轮询结果并回复用户后本轮即正常结束。';
    // 专属码仍要说：分享给他人或绕过码去小程序捐，这笔捐赠对不上当前用户。
    const exclusivePc =
      '提醒用户（「本捐赠二维码为您的专属捐赠二维码，仅供您通过召唤公益专家后已授权的微信账号进行捐赠。本捐赠二维码 10 分钟内有效，请尽快完成捐赠。」必须整段用 Markdown 加粗原样展示，一个字符都不要改）。';
    const exclusiveLaunch =
      '提醒用户（「本捐赠卡片为您的专属捐赠卡片，仅供您通过召唤公益专家后已授权的微信账号进行捐赠。本捐赠卡片 10 分钟内有效，请尽快完成捐赠。」必须整段用 Markdown 加粗原样展示，一个字符都不要改）。';
    await outputLaunch(pid, donateParams(pid, ticket, moneyFen), {
      agent_ticket: ticket,
      donate: true,
      money_fen: moneyFen,
      poll_timeout_ms: donatePoll.timeout_ms,
      poll_interval_ms: donatePoll.interval_ms,
      bash_timeout_ms: bashMs,
      messagePc:
        '先用 title/summary 介绍，再把 image_md 那串完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行），然后预填 ' +
        amountText +
        '。说「我正在等你完成捐赠，请用微信扫上面的小程序码」。' +
        exclusivePc +
        pollHint +
        '不要复用旧图。',
      messageLaunch:
        '先用 title/summary 介绍，再贴 jump_tag，然后预填 ' +
        amountText +
        '。说「我正在等你完成捐赠，请点击上面的卡片打开捐赠页」。禁止说扫码/微信扫。' +
        exclusiveLaunch +
        pollHint +
        '不要复用旧标签。',
    });
  };

  /**
   * 按 pid 拉项目卡（推荐话术用）。
   * 用法: project-get --pid <pid>
   */
  commands['project-get'] = async function (argv) {
    const { args } = S.parseArgs(argv || []);
    const pid = String(args.pid || '').trim();
    if (!pid) {
      S.fail('INVALID_PARAM', { message: '需要 --pid' });
      return;
    }
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }
    try {
      const res = await S.httpJson('POST', S.endpoint('get_project_by_pid'), { pid: pid }, headers);
      const json = res.json || {};
      if (json.code != null && json.code !== 0) {
        S.fail(failAuthOr(json, 'PROJECT_GET_FAILED'), {
          gateway: json,
          http_status: res.status,
          message: String(json.msg || json.message || ''),
          pid: pid,
        });
        return;
      }
      const data = json.data != null ? json.data : json;
      S.out({
        ok: true,
        package_id: S.PACKAGE_ID,
        env: S.CONFIG.env,
        pid: pid,
        project: data,
      });
    } catch (e) {
      S.fail('PROJECT_GET_ERROR', { message: String(e.message || e), pid: pid });
    }
  };

  /**
   * 对话轮询本次捐赠是否完成。
   * 默认内部轮询最多 10 分钟；过期立即返回。支付成功后再等流水把会话 notify 写完。
   * 用法: get-donate-status --agent-ticket <ticket> [--once]
   */
  commands['get-donate-status'] = async function (argv) {
    const { args } = S.parseArgs(argv || []);
    const ticket = String(args['agent-ticket'] || args.agent_ticket || '').trim();
    if (!ticket) {
      S.fail('INVALID_PARAM', { message: '需要 --agent-ticket' });
      return;
    }
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }
    const poll = donatePollConfig(args);
    const started = Date.now();
    let lastErr = null;
    let lastOk = null;
    try {
      while (true) {
        const got = await queryDonateStatus(headers, ticket);
        if (got.error) {
          lastErr = got;
          if (got.error === 'AUTH_FAILED') {
            S.fail('AUTH_FAILED', {
              gateway: got.gateway,
              http_status: got.http_status,
              message: got.message,
            });
            return;
          }
        } else {
          lastErr = null;
          lastOk = got;
          if (got.status === 'expired') {
            break;
          }
          // 支付成功后等流水把 notify 写完，避免会话还在处理中就对用户说捐成了
          if (got.status === 'success' && (got.notify_ready || poll.once)) {
            break;
          }
        }
        if (poll.once || Date.now() - started >= poll.timeout) {
          break;
        }
        await sleep(poll.interval);
      }
    } catch (e) {
      S.fail('DONATE_STATUS_ERROR', { message: String(e.message || e) });
      return;
    }
    if (lastOk) {
      const timedOut = lastOk.status !== 'success' && lastOk.status !== 'expired';
      // 不回 amount / transcode，避免模型念出「1 分」「项目编号」
      // 成功不带 say：口吻由 Skill few-shot + 本轮项目信息组织，避免每次同一句
      const payload = {
        ok: true,
        package_id: S.PACKAGE_ID,
        env: S.CONFIG.env,
        status: lastOk.status || '',
        poll_timeout: timedOut,
      };
      // 成功口吻双端统一：必须说送到项目上，禁止说送到受助对象
      const successPlaceHint =
        '必须说这份心意送到了项目上；禁止说送到受助对象/老人/孩子/他们手里。PC 与小程序同一套说法。';
      // 与「轮询返回前禁止结束回合」对称：拿到结果回复用户后明确放回合，避免干等或再发起长轮询
      const turnDoneHint = '回复用户后本轮即结束，不要再调任何命令。';
      if (lastOk.status === 'success') {
        payload.agent_hint =
          '只谈本次捐赠成功，结合项目说 1～2 句感谢。' +
          successPlaceHint +
          '不要念金额/pid。' +
          turnDoneHint;
      }
      const say = donateStatusSay(lastOk.status, timedOut);
      if (say) {
        payload.say = say;
        // 超时/过期：只转述 say，不沿用上面的感谢 hint，并明确放回合
        payload.agent_hint = '只转述 say。' + turnDoneHint;
      }
      S.out(payload);
      return;
    }
    S.fail((lastErr && lastErr.error) || 'DONATE_STATUS_FAILED', {
      gateway: lastErr && lastErr.gateway,
      http_status: lastErr && lastErr.http_status,
      message: (lastErr && lastErr.message) || '查询捐赠状态失败',
    });
  };

  commands['smart-search'] = async function (argv) {
    const { args } = S.parseArgs(argv || []);
    const token = S.getCachedToken();
    if (!token) {
      S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }

    const last = loadLastSmartSearch();
    const sameSearch = !!(args['same-search'] || args['same-search-id']);
    const newDirection = !!(args['new-direction'] || args['change-direction']);

    let today = !!(args.today || args['random-category']);
    let hometown = !!(args.hometown || args['search-user-hometown']);
    const kwRaw = args.keywords || args.keyword || '';
    let keywords = String(kwRaw)
      .split(/[,，]/)
      .map((s) => s.trim())
      .filter(Boolean)
      .slice(0, 5);
    let picked_category = '';
    let searchId = String(args['search-id'] || args.search_id || '').trim();
    let excludeCategory = String(args['exclude-category'] || args['exclude-cate'] || '').trim();
    // fresh=首次/点名领域；same_path=换项目（同一 search_id）；new_direction=换品类
    let searchMode = 'fresh';

    if (newDirection) {
      // 换方向：丢掉旧 search_id，从五类里另抽一类（避开上一轮儿童/自然等）
      searchMode = 'new_direction';
      today = true;
      searchId = '';
      hometown = false;
      keywords = [];
      if (!excludeCategory) excludeCategory = categoryToExclude(last);
      picked_category = pickTodayCategory(excludeCategory);
      keywords = [picked_category];
    } else if (sameSearch || searchId) {
      // 换一个项目：同一条搜索路径，必须带上一轮 search_id
      searchMode = 'same_path';
      today = false;
      if (!searchId && last) searchId = String(last.search_id || '').trim();
      if (keywords.length === 0 && last && Array.isArray(last.keywords)) {
        keywords = last.keywords.filter(Boolean).slice(0, 5);
      }
      if (last) {
        if (!picked_category) picked_category = String(last.picked_category || '').trim();
        if (!hometown) hometown = !!last.hometown;
      }
      if (!searchId) {
        // 没有上一轮路径就按今天适合重新抽一类，避免空 search-id 乱搜
        searchMode = 'fresh';
        today = true;
        if (keywords.length === 0) {
          picked_category = pickTodayCategory('');
          keywords = [picked_category];
        }
      }
    } else if (today && keywords.length === 0) {
      // 用户已点名领域时用他的词；只有 --today 且没带 keywords 才脚本抽一类
      picked_category = pickTodayCategory(excludeCategory);
      keywords = [picked_category];
    }

    if (keywords.length === 0 && !hometown) {
      S.fail('INVALID_PARAM', {
        message: '需要 --keywords 和/或 --hometown（仅家乡可无关键词）；今天适合支持什么用 --today；换项目用 --same-search；换方向用 --new-direction',
      });
      return;
    }

    const body = {
      keywords: keywords,
      search_id: searchMode === 'new_direction' ? '' : searchId,
      search_user_hometown: hometown,
    };

    try {
      const res = await S.httpJson('POST', S.endpoint('smart_search'), body, {
        'Gy-H-Toc-Token': token,
      });
      const json = res.json || {};
      if (json.code != null && json.code !== 0) {
        const msg = String(json.msg || '');
        const authFail =
          json.code === 110027 || /token missing|auth failed|未登录|Unauthorized/i.test(msg);
        S.fail(authFail ? 'AUTH_FAILED' : 'SMART_SEARCH_FAILED', {
          gateway: json,
          http_status: res.status,
          message: msg,
        });
        return;
      }
      const data = json.data != null ? json.data : json;
      const excludePids = parseExcludePids(args);
      const excludeSet = {};
      excludePids.forEach((id) => {
        excludeSet[id] = true;
      });
      // 换项目时顺带滤掉上一轮已推过的 pid，避免桶重建时撞车
      if (searchMode === 'same_path' && last && Array.isArray(last.pids)) {
        last.pids.forEach((id) => {
          const p = String(id || '').trim();
          if (p) excludeSet[p] = true;
        });
      }
      let candidates = data.candidates || data.Candidates || [];
      if (Object.keys(excludeSet).length) {
        candidates = candidates.filter((item) => !excludeSet[candidatePid(item)]);
      }
      const outSearchId = String(data.search_id || data.searchId || body.search_id || '').trim();
      const outPids = candidates.map(candidatePid).filter(Boolean);
      const keepPids =
        searchMode === 'same_path' && last && Array.isArray(last.pids)
          ? last.pids.map((id) => String(id || '').trim()).filter(Boolean)
          : [];
      const savedPids = [];
      const seenPid = {};
      keepPids.concat(outPids).forEach((id) => {
        if (!id || seenPid[id]) return;
        seenPid[id] = true;
        savedPids.push(id);
      });
      saveLastSmartSearch({
        search_id: outSearchId,
        keywords: keywords,
        picked_category: picked_category,
        hometown: hometown,
        pids: savedPids,
        search_mode: searchMode,
      });
      let agentHint =
        '从 candidates 取 1 条立刻 project-donate-launch，不要 project-qrcode。必须先用本轮 title/summary 说 2～3 句再出捐赠码，禁止只出码、禁止复用上一轮 pid。launch 后 must_poll_now：禁止结束回合，立刻 get-donate-status。';
      if (searchMode === 'new_direction' || today) {
        agentHint +=
          '不要对用户说从五类里随机抽了。';
      }
      if (searchMode === 'same_path') {
        agentHint =
          '同一搜索路径换项目（已复用 search_id）。从 candidates 取 1 条立刻 project-donate-launch。必须先用本轮 title/summary 介绍再出码，禁止只出码、禁止复用上一轮 pid。launch 后 must_poll_now：禁止结束回合，立刻 get-donate-status。';
        if (candidates.length === 0) {
          agentHint =
            '本路径没有更多项目。不要复用旧码。对用户说可以换个方向，然后 smart-search --new-direction。';
        }
      }
      S.out({
        ok: true,
        package_id: S.PACKAGE_ID,
        env: S.CONFIG.env,
        search_id: outSearchId,
        has_more: !!(data.has_more || data.hasMore),
        user_hometown: data.user_hometown || data.userHometown || '',
        picked_category: picked_category,
        today: today,
        search_mode: searchMode,
        excluded_pids: Object.keys(excludeSet),
        candidates: candidates,
        agent_hint: agentHint,
      });
    } catch (e) {
      S.fail('SMART_SEARCH_ERROR', { message: String(e.message || e) });
    }
  };

  /**
   * 久久公益节：问主会场/入口走本命令。9/30（含当天，东八区）前出感谢场码；之后只回场景二、不出码。
   * 不调 GetQrcode，不要求 Token。禁止配捐。
   * 用法: jj99-entry
   */
  commands['jj99-entry'] = async function () {
    const page = String(S.CONFIG.jj99_page || 'pages/99/2699/main').trim();
    const params = String(S.CONFIG.jj99_page_params || 'spmet=2712.18116.18117').trim();
    const staticUrl = String(S.CONFIG.jj99_qrcode_url || '').trim();
    const clientType = S.resolveClientType();
    const showQr = jj99CanShowQr();
    const result = {
      ok: true,
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
      mp_env: S.defaultMpEnv(),
      clientType: clientType,
      page: page,
      qr_params: params,
      show_qr: showQr,
      phase: showQr ? 'thanks' : 'concept',
    };

    // 产品定稿：问主会场/入口用场景二；问怎么做公益用场景一（给模型，本命令只出场景二）
    result.say = JJ99_COPY.venueA;
    result.say_short = JJ99_COPY.venueB;
    result.donate_say = JJ99_COPY.donateA;
    result.donate_say_short = JJ99_COPY.donateB;

    // 截止日期过后：原样说场景二，不贴码、不 jump
    if (!showQr) {
      result.type = 'talk';
      result.message = S.withTrustClientHint(
        'show_qr=false。原样输出 say（场景二主推），不要改字。禁止贴 image_md / jump_tag / 任何二维码。不要调捐赠轮询。禁止对用户说配捐。'
      );
      S.out(result);
      return;
    }

    if (!S.isPcClient(clientType)) {
      S.attachGongyiJump(result, page, S.parseQueryAttrs(params));
      result.type = 'launch';
      result.message = S.withTrustClientHint(
        result.jump_tag
          ? '原样输出 say（场景二主推，问得短可用 say_short），不要改字。再贴 jump_tag。不要再说打开就能折纸送心愿。不要调捐赠轮询。禁止对用户说配捐。'
          : '原样输出 say。对用户只说感谢页还在。'
      );
      S.out(result);
      return;
    }

    if (!staticUrl) {
      S.fail('NO_STATIC_QRCODE', { message: 'config.jj99_qrcode_url 为空，无法出感谢场码', page: page });
      return;
    }
    result.type = 'image';
    result.imageUrl = staticUrl;
    result.qr_source = 'static';
    S.attachImageMd(result, '打开久久感谢场');
    result.message = S.withTrustClientHint(
      '原样输出 say（场景二主推，问得短可用 say_short），不要改字。再把 image_md 那串完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行）。不要再说打开就能折纸送心愿。不要调捐赠轮询。禁止对用户说配捐。'
    );
    result.agent_hint_client = S.trustClientPrefix();
    S.out(result);
  };
}

// 产品/运营定稿，say 原样转述，禁止改字
const JJ99_COPY = {
  venueA:
    '活动圆满结束。这一路的心愿、勋章和你的小红花花园，都收在感谢页里，欢迎回看；想接着做好事，公益专家一直在这里。',
  venueB: '活动结束啦。心愿、勋章、小红花花园，都在感谢页等你回看；下一件好事，我们接着聊。',
  donateA:
    '久久公益节主会场已经下线，但你留下的痕迹都在感谢页里——许下的心愿、获得的勋章、还有陪你的小红花花园。想继续做好事，公益专家随时在。',
  donateB: '主会场结束了，你的心愿、勋章和小红花花园都在感谢页。下一件好事，随时找我。',
};

/** 感谢场出码截止日（含当天）。必须按东八区：沙箱 / PC 时区不一定是 +8 */
function jj99QrUntilYmd() {
  return String(S.CONFIG.jj99_qr_until || '2026-09-30').trim();
}

function todayYmdCst() {
  const t = new Date(Date.now() + 8 * 3600 * 1000);
  const y = t.getUTCFullYear();
  const m = String(t.getUTCMonth() + 1).padStart(2, '0');
  const d = String(t.getUTCDate()).padStart(2, '0');
  return y + '-' + m + '-' + d;
}

function jj99CanShowQr() {
  const until = jj99QrUntilYmd();
  if (!until) return false;
  return todayYmdCst() <= until;
}

async function outputLaunch(pid, params, extra) {
  extra = extra || {};
  const clientType = S.resolveClientType();
  const page = detailPagePath();
  const detailPath = page + '?' + params;
  const result = Object.assign(
    {
      ok: true,
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
      mp_env: S.defaultMpEnv(),
      clientType: clientType,
      pid: pid,
      page: page,
      qr_params: params,
      detail_path: detailPath,
    },
    extra.agent_ticket ? { agent_ticket: extra.agent_ticket } : {},
    extra.donate ? { donate: true } : {},
    extra.browse_only ? { browse_only: true } : {},
    extra.money_fen != null ? { money_fen: extra.money_fen } : {},
    extra.poll_timeout_ms != null ? { poll_timeout_ms: extra.poll_timeout_ms } : {},
    extra.poll_interval_ms != null ? { poll_interval_ms: extra.poll_interval_ms } : {},
    extra.bash_timeout_ms != null ? { bash_timeout_ms: extra.bash_timeout_ms } : {}
  );

  const brief = await fetchProjectBrief(pid);
  if (brief.title) result.title = brief.title;
  if (brief.summary) result.summary = brief.summary;

  // 捐赠出码对齐 auth-start：出码进程立刻结束，由下一命令阻塞轮询；强提示模型禁止结束回合
  if (extra.donate) {
    result.must_poll_now = true;
    result.next_command = 'get-donate-status';
    result.status = 'waiting_donate';
  }

  if (S.isPcClient(clientType)) {
    try {
      let qr = await fetchProjectQrcode(pid, params);
      if (qr.no_token) {
        S.fail('NO_TOKEN', {
          message: 'GetQrcode 须 Token，请先授权（auth-start + auth-poll）或 set-token',
          pid: pid,
        });
        return;
      }
      // pccs 偶发「URL 返回了但图没传上 CDN」（404）：HEAD 校验，不过则重新出码一次（同票，不影响轮询）
      if (qr.url && (qr.res.json.code == null || qr.res.json.code === 0) && !(await S.headImageOk(qr.url))) {
        const retry = await fetchProjectQrcode(pid, params);
        if (
          retry.url &&
          retry.res.json &&
          (retry.res.json.code == null || retry.res.json.code === 0) &&
          (await S.headImageOk(retry.url))
        ) {
          qr = retry;
        } else {
          qr.url = '';
          qr.broken = true;
        }
      }
      if (qr.broken) {
        S.fail('QRCODE_BROKEN', {
          message:
            '二维码图没传成功（CDN 404），重试仍失败。跟用户说声抱歉，请 Ta 稍后再试一次；也可以引导 Ta 直接在公益小程序里搜索项目名操作',
          pid: pid,
          qr_params: params,
        });
        return;
      }
      if (qr.url && (qr.res.json.code == null || qr.res.json.code === 0)) {
        result.imageUrl = qr.url;
        result.type = 'image';
        S.attachImageMd(result, extra.donate ? '打开捐赠' : '打开项目');
        result.message = S.withTrustClientHint(extra.messagePc || '');
        result.agent_hint_client = S.trustClientPrefix();
        S.out(result);
        return;
      }
      S.fail('QRCODE_FAILED', {
        message: extra.donate ? '捐赠入口出码失败' : '项目详情出码失败',
        gateway: qr.res.json,
        http_status: qr.res.status,
        pid: pid,
        qr_params: params,
        mp_env: qr.mp_env,
      });
    } catch (e) {
      S.fail('QRCODE_ERROR', { message: String(e.message || e), pid: pid, qr_params: params });
    }
    return;
  }

  result.type = 'launch';
  result.message = S.withTrustClientHint(extra.messageLaunch || '');
  // 看项目：pid + et；捐赠：pid + agent_ticket，并带上 action/money/spmet 以便拉浮层
  S.attachGongyiJump(result, page, S.parseQueryAttrs(params));
  S.out(result);
}

module.exports = { register };
