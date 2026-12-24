/**
 * 授权 / Token / 通用出码
 */
'use strict';

const S = require('./shared');

function register(commands) {
  commands['get-token'] = function () {
    const picked = S.pickBusinessUserId();
    if (!picked.id) {
      S.fail('BUSINESS_USER_ID_MISSING', {
        message: '缺少 WorkBuddy 用户 ID，无法读取按用户隔离的 Token',
        say: '找不到你的 WorkBuddy 用户 ID，暂时没法确认授权。',
      });
      return;
    }
    const token = S.getCachedToken();
    if (!token) {
      S.out({
        ok: false,
        error: 'NO_TOKEN',
        message: '本地无 Token，请先授权或 set-token',
        package_id: S.PACKAGE_ID,
      });
      return;
    }
    S.out({
      ok: true,
      token: token,
      token_masked: S.maskToken(token),
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
    });
  };

  commands['set-token'] = function (argv) {
    const { positionals } = S.parseArgs(argv || []);
    const token = (positionals[0] || '').trim();
    if (!token) {
      S.fail('INVALID_PARAM', { message: '用法: set-token <token>' });
      return;
    }
    if (!S.pickBusinessUserId().id) {
      S.fail('BUSINESS_USER_ID_MISSING', {
        message: '缺少 WorkBuddy 用户 ID，无法写入 token_{id}.json',
        say: '找不到你的 WorkBuddy 用户 ID，暂时没法保存授权。',
      });
      return;
    }
    const store = S.readStore();
    store.token = token;
    store.updated_at = new Date().toISOString();
    S.writeStore(store);
    S.out({ ok: true, token_masked: S.maskToken(token), package_id: S.PACKAGE_ID, env: S.CONFIG.env });
  };

  commands['clear-token'] = function () {
    const store = S.readStore();
    delete store.token;
    store.updated_at = new Date().toISOString();
    S.writeStore(store);
    S.out({ ok: true, message: '已清除本地 Token', package_id: S.PACKAGE_ID });
  };

  commands['generate-poll-ticket'] = function () {
    const ticket = S.crypto.randomBytes(16).toString('hex');
    const store = S.readStore();
    store.poll_ticket = ticket;
    store.poll_ticket_at = new Date().toISOString();
    S.writeStore(store);
    S.out({ ok: true, poll_ticket: ticket, package_id: S.PACKAGE_ID });
  };

  commands['get-qrcode'] = async function (argv) {
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_TOKEN', { message: 'GetQrcode 须 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }
    const { args } = S.parseArgs(argv || []);
    const page = args.page || '';
    const params = args.params || '';
    if (!page) {
      S.fail('INVALID_PARAM', { message: '需要 --page' });
      return;
    }
    const body = {
      page: page,
      params: params,
      appid: args.appid || S.CONFIG.gongyi_mp_appid,
      env: args.env || S.defaultMpEnv(),
    };
    try {
      const res = await S.httpJson('POST', S.endpoint('get_qrcode'), body, headers);
      const data = res.json && (res.json.data != null ? res.json.data : res.json);
      const url = data && (data.url || data.Url);
      if (res.json && res.json.code != null && res.json.code !== 0) {
        S.fail('QRCODE_FAILED', { gateway: res.json, http_status: res.status, mp_env: body.env });
        return;
      }
      if (!url) {
        S.fail('QRCODE_EMPTY', { gateway: res.json, http_status: res.status, mp_env: body.env });
        return;
      }
      S.out({
        ok: true,
        type: 'image',
        imageUrl: url,
        image_md: S.buildImageMdTag('打开', url),
        mp_env: body.env,
        package_id: S.PACKAGE_ID,
      });
    } catch (e) {
      S.fail('QRCODE_ERROR', { message: String(e.message || e) });
    }
  };

  /** UserGrant 出码；成功返回 { ok:true, ... }，失败返回 { ok:false, error, extra } */
  async function doAuthStart() {
    if (!S.pickBusinessUserId().id) {
      return {
        ok: false,
        error: 'BUSINESS_USER_ID_MISSING',
        extra: {
          message: '缺少 WorkBuddy 用户 ID，无法写入 token_{id}.json',
          say: '找不到你的 WorkBuddy 用户 ID，暂时没法开始授权。',
        },
      };
    }
    const clientType = S.resolveClientType();
    const openAppid = String(process.env.WORKBUDDY_OPEN_APPID || S.CONFIG.workbuddy_open_appid || '').trim();
    if (!openAppid) {
      return {
        ok: false,
        error: 'MISSING_OPEN_APPID',
        extra: {
          message:
            'config.workbuddy_open_appid（或环境变量 WORKBUDDY_OPEN_APPID）为空。UserGrant 须带 WorkBuddy open appid',
        },
      };
    }

    const mpEnv = S.defaultMpEnv();
    const result = {
      ok: true,
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
      mp_env: mpEnv,
      label: S.CONFIG.label || S.CONFIG.env,
      clientType: clientType,
      gongyi_mp_appid: S.CONFIG.gongyi_mp_appid,
      workbuddy_open_appid: openAppid,
      need_open_appid: false,
    };

    const isPc = S.isPcClient(clientType);
    try {
      // PC 出码图偶发「URL 返回了但图没传上 CDN」（404）：HEAD 校验，不可达则换票重试一次
      let data = null;
      let url = '';
      let ticket = '';
      let authPath = '';
      let qrBroken = false;
      const maxAttempt = isPc ? 2 : 1;
      for (let attempt = 1; attempt <= maxAttempt; attempt++) {
        const res = await S.httpJson('POST', S.endpoint('user_grant'), { appid: openAppid }, {});
        data = res.json && (res.json.data != null ? res.json.data : res.json);
        url = (data && (data.url || data.Url)) || '';
        ticket = (data && (data.poll_ticket || data.pollTicket || data.PollTicket)) || '';
        authPath = (data && (data.auth_path || data.authPath || data.AuthPath)) || '';

        if (!ticket || (res.json && res.json.code != null && res.json.code !== 0)) {
          return {
            ok: false,
            error: 'USER_GRANT_FAILED',
            extra: {
              message: 'UserGrant 失败，请确认网关已注册 UserGrant 为不鉴权',
              gateway: res.json,
              http_status: res.status,
            },
          };
        }
        if (!isPc || !url) {
          qrBroken = false;
          break;
        }
        qrBroken = !(await S.headImageOk(url));
        if (!qrBroken) break;
      }

      // 七彩石下发的授权轮询时长（与票 Redis TTL 无关）；写入缓存供 auth-poll 使用
      const pollPair = S.pickPollPairFromData(data);
      if (pollPair.timeout_ms || pollPair.interval_ms) {
        S.writeCachedPollConfig({ auth: pollPair });
      }
      const authPoll = S.resolveAuthPoll({}, pollPair);
      result.poll_timeout_ms = authPoll.timeout;
      result.poll_interval_ms = authPoll.interval;
      result.bash_timeout_ms = S.bashTimeoutHint(authPoll.timeout);

      const store = S.readStore();
      store.poll_ticket = ticket;
      store.poll_ticket_at = new Date().toISOString();
      S.writeStore(store);

      result.poll_ticket = ticket;
      const pagePath = S.CONFIG.auth_page || 'pages/auths_open_token_page/main';
      const qrParams = 'poll_ticket=' + ticket + '&appid=' + openAppid;
      result.auth_path = authPath || pagePath + '?' + qrParams;
      result.qr_params = qrParams;
      result.mp_jump = {
        appid: S.CONFIG.gongyi_mp_appid,
        path: pagePath,
        query: qrParams,
      };
      // 小程序端：脚本吐裸 TENCENT_GONGYI_JUMP，专家单行贴进可见正文，不要包 xml 围栏
      S.attachGongyiJump(result, pagePath, { poll_ticket: ticket, appid: openAppid });

      if (isPc) {
        if (!url || qrBroken) {
          return {
            ok: false,
            error: 'QRCODE_BROKEN',
            extra: {
              message:
                '授权二维码图没传成功（CDN 404），重试仍失败。跟用户说声抱歉，请 Ta 稍后再试一次；也可以引导 Ta 直接在公益小程序里操作',
              poll_ticket: ticket,
            },
          };
        }
        result.imageUrl = url;
        result.type = 'image';
        S.attachImageMd(result, '授权小程序码');
      } else {
        result.type = 'launch';
      }
      return result;
    } catch (e) {
      return { ok: false, error: 'USER_GRANT_ERROR', extra: { message: String(e.message || e) } };
    }
  }

  /**
   * 阻塞轮询 TocPollToken。
   * 对话里必须在 auth-start 出码并已把图发给用户之后再调；本函数不再负责出码。
   */
  async function doAuthPoll(argv, opts) {
    const { args } = S.parseArgs(argv || []);
    const store = S.readStore();
    const ticket = args.ticket || store.poll_ticket;
    if (!ticket) {
      // 模型有时会把 auth-poll 当「查登录」直接调：显式引导回 auth-start
      // 注意：emitFail 只透传 extra，next_command 必须放在 extra 里
      return {
        ok: false,
        error: 'NO_TICKET',
        extra: {
          next_command: 'auth-start',
          message:
            '无 poll_ticket，本回合还没出过授权码。禁止用 auth-poll 检查登录（查登录用 get-token）。要授权：立刻 auth-start 出码',
        },
      };
    }

    // 命令行 > UserGrant 写入的缓存 > 本地 config.poll
    const poll = S.resolveAuthPoll(args, null);
    const interval = poll.interval;
    const timeout = poll.timeout;

    // 票龄超过轮询时长（与 treatExpiredAsPending 同一宽限）：票已死，
    // 直接 fail 引导重新出码，避免对着死票空轮询整个 timeout
    const ticketAt = store.poll_ticket_at ? Date.parse(store.poll_ticket_at) : NaN;
    if (ticket === store.poll_ticket && !Number.isNaN(ticketAt) && Date.now() - ticketAt > timeout + 5000) {
      return {
        ok: false,
        error: 'TICKET_STALE',
        extra: {
          next_command: 'auth-start',
          message: 'poll_ticket 已超过轮询时长，禁止继续 auth-poll。立刻 auth-start 重新出码',
        },
      };
    }
    const started = Date.now();
    let attempt = 0;
    const quiet = !!(opts && opts.quiet);

    function logProgress(msg) {
      if (quiet) return;
      try {
        process.stderr.write('[auth-poll] ' + msg + '\n');
      } catch (_) {}
    }

    function treatExpiredAsPending() {
      const at = store.poll_ticket_at ? Date.parse(store.poll_ticket_at) : NaN;
      if (Number.isNaN(at)) return true;
      return Date.now() - at < timeout + 5000;
    }

    async function pollOnce() {
      const res = await S.httpJson('POST', S.endpoint('toc_poll_token'), { poll_ticket: ticket }, {});
      const body = res.json || {};
      const data = body.data != null ? body.data : body;
      const status = data.status || data.Status;
      const token = data.token || data.Token;
      if (status === 'ready' && token) {
        return { kind: 'ready', token: token, body: body };
      }
      if (status === 'expired') {
        return { kind: 'expired', body: body };
      }
      if (status === 'pending') {
        return { kind: 'pending', body: body };
      }
      if (body.code != null && body.code !== 0) {
        return { kind: 'soft_error', body: body, http_status: res.status };
      }
      return { kind: 'pending', body: body };
    }

    logProgress(
      'start ticket=' + ticket.slice(0, 8) + '... interval_ms=' + interval + ' timeout_ms=' + timeout
    );

    try {
      while (Date.now() - started < timeout) {
        attempt += 1;
        let r;
        try {
          r = await pollOnce();
        } catch (e) {
          logProgress('attempt=' + attempt + ' network_error=' + String(e.message || e) + ' → retry');
          await new Promise((resolve) => setTimeout(resolve, interval));
          continue;
        }

        if (r.kind === 'ready') {
          if (!S.pickBusinessUserId().id) {
            return {
              ok: false,
              error: 'BUSINESS_USER_ID_MISSING',
              extra: {
                message: '授权成功但缺少 WorkBuddy 用户 ID，未写入 token_{id}.json',
                say: '找不到你的 WorkBuddy 用户 ID，授权没法保存。',
              },
            };
          }
          store.token = r.token;
          store.updated_at = new Date().toISOString();
          S.writeStore(store);
          logProgress('ready after ' + attempt + ' attempts');
          return {
            ok: true,
            status: 'ready',
            token: r.token,
            token_masked: S.maskToken(r.token),
            attempts: attempt,
            elapsed_ms: Date.now() - started,
            package_id: S.PACKAGE_ID,
            env: S.CONFIG.env,
          };
        }

        if (r.kind === 'expired' && !treatExpiredAsPending()) {
          return {
            ok: false,
            error: 'TICKET_EXPIRED',
            extra: {
              next_command: 'auth-start',
              message: 'poll_ticket 已过期，请重新 auth-start',
              attempts: attempt,
            },
          };
        }

        logProgress(
          'attempt=' +
            attempt +
            ' status=' +
            (r.kind === 'expired' ? 'pending(pre-bind)' : r.kind) +
            ' elapsed_ms=' +
            (Date.now() - started)
        );
        await new Promise((resolve) => setTimeout(resolve, interval));
      }
      return {
        ok: false,
        error: 'POLL_TIMEOUT',
        extra: {
          message: '等待授权超时（' + timeout + 'ms），请确认已扫码并在小程序内同意授权后重试',
          attempts: attempt,
          poll_ticket: ticket,
        },
      };
    } catch (e) {
      return {
        ok: false,
        error: 'POLL_EXCEPTION',
        extra: { message: String(e.message || e), attempts: attempt },
      };
    }
  }

  function emitFail(r) {
    S.fail(r.error, r.extra || {});
  }

  /**
   * 出码成功后立刻结束进程。WorkBuddy 只在命令结束后才渲染工具输出，
   * 执行中只显示「正在执行命令」——所以绝不能在本进程里接着阻塞 poll。
   */
  function finishAuthStart(r) {
    if (!r.ok) {
      emitFail(r);
      return;
    }
    r.must_poll_now = true;
    r.next_command = 'auth-poll';
    r.status = 'waiting_scan';
    const bashMs = r.bash_timeout_ms || S.bashTimeoutHint(r.poll_timeout_ms);
    const pollHint = '立刻 auth-poll（Bash timeout≥' + bashMs + '）。禁止结束回合。';
    if (S.isMiniprogramClient(r.clientType) && r.jump_tag) {
      r.message = S.withTrustClientHint(
        '把 jump_tag 裸标签贴进可见正文，说「我正在等你授权完成，请点击上面的卡片，在腾讯公益里点同意」。禁止说扫码/微信扫。' +
          pollHint
      );
    } else {
      r.message = S.withTrustClientHint(
        '把 image_md 那串完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行），说「我正在等你授权完成，请用微信扫上面的小程序码，在公益小程序里点同意」，' +
          pollHint
      );
    }
    r.agent_hint_client = S.trustClientPrefix();
    S.out(r);
  }

  commands['auth-start'] = async function () {
    finishAuthStart(await doAuthStart());
  };

  commands['auth-poll'] = async function (argv) {
    const r = await doAuthPoll(argv);
    if (!r.ok) {
      emitFail(r);
      return;
    }
    S.out(r);
  };
}

module.exports = { register };
