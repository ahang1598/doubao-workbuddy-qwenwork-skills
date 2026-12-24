/**
 * 定时任务自包含 Python 脚本模板与渲染（garden-run --emit-task-script 用）。
 * 背景：定时任务触发沙箱不加载专家，任务 prompt 内嵌脚本裸跑网关 HTTP。
 * 脚本版本跟随专家包版本（plugin.json version，改模板必须升包版本）；
 * 存量任务靠脚本首行版本标记 + 第二行 token 指纹判断升级。
 */
'use strict';

const S = require('../../../scripts/shared');

/** 脚本版本 = 专家包版本，不单独维护序号 */
const TASK_SCRIPT_VERSION = String(
  require('../../../.codebuddy-plugin/plugin.json').version || '0'
);

/**
 * 定时任务场景与任务名约定（创建前查重：任务名 + 脚本内版本标记双重识别）。ops 可任意组合，规范序见 normalizeScenario。
 * 任务名固定「照顾宠物」不带真名：用户可领养两只并在花园里切换在场宠物，真名会过期；照顾的是哪一只由运行时 say 告诉用户。
 */
const TASK_SCRIPT_SCENARIOS = {
  'pet-care': { taskName: '公益花园·照顾宠物', title: '照顾宠物' },
  harvest: { taskName: '公益花园·每日收花', title: '收花' },
  donate: { taskName: '公益花园·兑鸡蛋', title: '兑鸡蛋捐出去' },
  'harvest,donate': { taskName: '公益花园·收花捐蛋', title: '收花捐蛋' },
  'pet-care,harvest': { taskName: '公益花园·照顾宠物+收花', title: '照顾宠物 + 收花' },
  'pet-care,donate': { taskName: '公益花园·照顾宠物+兑鸡蛋', title: '照顾宠物 + 兑鸡蛋' },
  'pet-care,harvest,donate': { taskName: '公益花园·照顾宠物+收花捐蛋', title: '照顾宠物 + 收花捐蛋' },
};

/** 任务名反查场景：照顾→pet-care、收花→harvest、捐蛋/兑鸡蛋→donate。关键词推断，兼容历史任务名（如「照顾小家伙」） */
function scenarioFromName(name) {
  const ops = [];
  if (name.indexOf('照顾') >= 0) ops.push('pet-care');
  if (name.indexOf('收花') >= 0) ops.push('harvest');
  if (name.indexOf('捐蛋') >= 0 || name.indexOf('兑鸡蛋') >= 0) ops.push('donate');
  return ops.length ? ops.join(',') : '';
}

/** ops 规范序：宠物线在前，花园在后（查重要求同一组合永远得到同一 scenario 串） */
const TASK_OPS_ORDER = ['pet-care', 'harvest', 'donate'];

/** 解析 --ops 为规范 scenario 串；含非法项或为空返回 '' */
function normalizeScenario(raw) {
  const parts = String(raw || '')
    .trim()
    .toLowerCase()
    .split(/[,，\s]+/)
    .filter(Boolean);
  const seen = {};
  for (let i = 0; i < parts.length; i++) {
    if (TASK_OPS_ORDER.indexOf(parts[i]) < 0) return '';
    seen[parts[i]] = true;
  }
  const ordered = TASK_OPS_ORDER.filter(function (o) {
    return seen[o];
  });
  return ordered.length ? ordered.join(',') : '';
}

/** token 指纹（12 位 hex，不可逆）：触发时 head -2 比对版本行 + 指纹行，一致则直接复用已写入的脚本 */
function tokenFingerprint() {
  return S.crypto
    .createHash('sha256')
    .update(String(S.getCachedToken()))
    .digest('hex')
    .slice(0, 12);
}

/** Python 模板公共段：版本标记 + token 指纹 + 网关常量 + rpc/鉴权/取字段工具函数（仅标准库，沙箱无 pip） */
function pyTaskPrelude(title, constLines) {
  return (
    '# gongyi-task-script:v' +
    TASK_SCRIPT_VERSION +
    '\n' +
    '# gongyi-task-fp:' +
    tokenFingerprint() +
    '\n' +
    '# 公益花园定时任务·' +
    title +
    '（gongyi-expert 生成的自包含脚本，请勿修改）\n' +
    'import json\n' +
    'import sys\n' +
    'import urllib.request\n' +
    '\n' +
    'BASE = ' +
    JSON.stringify(S.gatewayBase()) +
    '\n' +
    'TOKEN = ' +
    JSON.stringify(S.getCachedToken()) +
    '\n' +
    constLines +
    '\n' +
    `
def rpc(prefix, name, body):
    req = urllib.request.Request(
        BASE + prefix + "/" + name,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", "Gy-H-Toc-Token": TOKEN},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return -1, str(exc), {}
    code = payload.get("code", 0)
    msg = str(payload.get("msg") or payload.get("message") or "")
    data = payload.get("data")
    if not isinstance(data, dict):
        data = {}
    return code, msg, data


def is_auth_fail(code, msg):
    if code == 110027:
        return True
    low = msg.lower()
    return "token missing" in low or "auth failed" in low or "unauthorized" in low or "未登录" in msg


def pick(obj, keys, default=None):
    for key in keys:
        if isinstance(obj, dict) and obj.get(key) is not None:
            return obj.get(key)
    return default


def auth_exit():
    print(json.dumps({
        "ok": False,
        "error": "AUTH_EXPIRED",
        "message": "授权已失效，请回到公益专家对话重新授权，并更新本定时任务的脚本。",
    }, ensure_ascii=False))
    sys.exit(1)
`
  );
}

/** pet-care 段落的状态解析 helper（仅含 pet-care 时拼入） */
const PY_PET_STATE_HELPER = `
def pet_state(data):
    st = pick(data, ["state", "State"], data) or {}
    return {
        "progress_percent": int(pick(st, ["progress_percent", "progressPercent", "ProgressPercent"], 0) or 0),
        "fed": bool(pick(st, ["fed_today", "fedToday", "FedToday"])),
        "cleaned": bool(pick(st, ["cleaned_today", "cleanedToday", "CleanedToday"])),
        "accompanied": bool(pick(st, ["accompanied_today", "accompaniedToday", "AccompaniedToday"])),
        "qualification": int(pick(st, ["qualification_count", "qualificationCount", "QualificationCount"], 0) or 0),
    }

`;

/** harvest 段落的成熟判断 helper（仅含 harvest 时拼入） */
const PY_LAND_HELPER = `
def land_is_mature(land):
    st = pick(land, ["status", "Status"])
    try:
        return int(st) == 3
    except (TypeError, ValueError):
        return str(st).upper() == "MATURE"

`;

/** 照顾宠物段落：先查花园领养状态（公益线只记进度、没有归属概念，未领养照打只会攒脏进度）→ 三项补齐 → 复查 → 有库存送 1 份爱心餐（对齐 opPetCare + opDonateMeal） */
const PY_PET_CARE_SECTION = `def pet_care(result):
    code, msg, data = rpc(GARDEN, "GetPetState", {})
    if code != 0:
        if is_auth_fail(code, msg):
            auth_exit()
        result.update({"ok": False, "error": "GET_PET_STATE_FAILED", "message": msg})
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(1)
    pet_info = pick(data, ["pet_info", "petInfo", "PetInfo"], {}) or {}
    if not pick(pet_info, ["adopted", "Adopted"]):
        result["pet_care"] = {"status": "skip", "reason": "not_adopted", "message": "还没有领养宠物"}
        return
    code, msg, data = rpc(PET, "GetGardenPetState", {})
    if code != 0:
        if is_auth_fail(code, msg):
            auth_exit()
        result.update({"ok": False, "error": "GET_STATE_FAILED", "message": msg})
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(1)
    state = pet_state(data)
    care_actions = []
    for key, done, rpc_name in [
        ("feed", state["fed"], "FeedPet"),
        ("clean", state["cleaned"], "CleanPet"),
        ("accompany", state["accompanied"], "AccompanyPet"),
    ]:
        if done:
            care_actions.append({"action": key, "status": "skip", "reason": "already_done"})
            continue
        code, msg, data = rpc(PET, rpc_name, {"operator_type": 1})
        if code != 0:
            if is_auth_fail(code, msg):
                auth_exit()
            care_actions.append({"action": key, "status": "fail", "message": msg})
            continue
        if pick(data, ["already_done", "alreadyDone", "AlreadyDone"]):
            care_actions.append({"action": key, "status": "skip", "reason": "already_done"})
        else:
            care_actions.append({"action": key, "status": "ok"})
    percent = state["progress_percent"]
    qual = state["qualification"]
    code, msg, data = rpc(PET, "GetGardenPetState", {})
    if code == 0:
        refreshed = pet_state(data)
        percent = refreshed["progress_percent"]
        qual = refreshed["qualification"]
    meal_sent = 0
    meal_message = ""
    if qual > 0:
        code, msg, data = rpc(PET, "DonateMeal", {"operator_type": 1})
        if code != 0:
            if is_auth_fail(code, msg):
                auth_exit()
            if code == 100002 or "暂无可用资格" in msg:
                meal_message = "资格已用完"
            else:
                meal_message = msg
        else:
            meal_sent = 1
            qual = max(0, qual - 1)
    result.update({
        "care_actions": care_actions,
        "progress_percent": percent,
        "meal_sent": meal_sent,
        "meal_message": meal_message,
        "qualification_left": qual,
    })
`;

/** 收花段落：成熟地逐块 Harvest（对齐 opHarvest） */
const PY_HARVEST_SECTION = `    code, msg, data = rpc(GARDEN, "GetGardenState", {})
    if code != 0:
        if is_auth_fail(code, msg):
            auth_exit()
        result.update({"ok": False, "error": "GET_STATE_FAILED", "message": msg})
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(1)
    lands = pick(data, ["lands", "Lands"], []) or []
    xhh_total = int(pick(data, ["xhh_total", "xhhTotal", "XhhTotal"], 0) or 0)
    harvested = 0
    gained = 0
    harvest_fails = []
    for land in lands:
        if not land_is_mature(land):
            continue
        try:
            idx = int(pick(land, ["index", "Index"]))
        except (TypeError, ValueError):
            continue
        code, msg, data = rpc(GARDEN, "Harvest", {"land_index": idx, "source": 1})
        if code != 0:
            if is_auth_fail(code, msg):
                auth_exit()
            harvest_fails.append({"land_index": idx, "message": msg})
            continue
        harvested += 1
        gained += int(pick(data, ["xhh_gained", "xhhGained", "XhhGained"], 0) or 0)
    result.update({"harvested": harvested, "xhh_gained": gained, "xhh_total": xhh_total + gained, "harvest_fails": harvest_fails})
`;

/** 兑鸡蛋段落：小铺选公益商品（优先鸡蛋）→ 每轮最多兑 1 份（对齐 opDonate） */
const PY_DONATE_SECTION = `    code, msg, data = rpc(SHOP, "GetShopList", {})
    if code != 0:
        if is_auth_fail(code, msg):
            auth_exit()
        result.update({"ok": False, "error": "SHOP_LIST_FAILED", "message": msg})
        print(json.dumps(result, ensure_ascii=False))
        sys.exit(1)
    products = pick(data, ["products", "Products"], []) or []
    bal = pick(data, ["xhh_balance", "xhhBalance", "XhhBalance"])
    result["xhh_balance"] = int(bal) if bal is not None else None
    directs = [p for p in products if pick(p, ["product_type", "productType", "ProductType"], "") == "unit_donate"]
    if PIN_CODE:
        directs = [p for p in directs if str(pick(p, ["product_code", "productCode", "ProductCode"], "")) == PIN_CODE]
    else:
        eggs = [p for p in directs if "鸡蛋" in str(pick(p, ["product_name", "productName", "ProductName"], ""))]
        if eggs:
            directs = eggs
    donate = None
    for product in directs:
        name = str(pick(product, ["product_name", "productName", "ProductName"], "公益商品"))
        if pick(product, ["today_redeemed", "todayRedeemed", "TodayRedeemed"]):
            continue
        stock = pick(product, ["stock", "Stock"])
        if stock is not None and int(stock) == 0:
            continue
        pcode = str(pick(product, ["product_code", "productCode", "ProductCode"], ""))
        if not pcode:
            continue
        price = int(pick(product, ["price", "Price"], 0) or 0)
        if result["xhh_balance"] is not None and 0 < price and result["xhh_balance"] < price:
            donate = {"status": "skip", "reason": "insufficient_balance", "product_name": name, "price": price, "xhh_balance": result["xhh_balance"]}
            continue
        code, msg, data = rpc(SHOP, "RedeemDirectDonation", {"product_code": pcode, "source": 1})
        if code != 0:
            if is_auth_fail(code, msg):
                auth_exit()
            donate = {"status": "fail", "product_name": name, "message": msg}
        else:
            donate = {
                "status": "ok",
                "product_name": name,
                "xhh_deducted": int(pick(data, ["xhh_deducted", "xhhDeducted"], 0) or 0),
            }
            left = pick(data, ["xhh_balance", "xhhBalance"])
            if left is not None:
                result["xhh_balance"] = int(left)
        break
    result["donate"] = donate
`;

/** 组合式任务脚本：pet-care / harvest / donate 任意组合，段落按规范序拼进同一个 main() */
function buildTaskScript(scenario) {
  const withPetCare = scenario.indexOf('pet-care') >= 0;
  const withHarvest = scenario.indexOf('harvest') >= 0;
  const withDonate = scenario.indexOf('donate') >= 0;
  const consts = ['SCENARIO = ' + JSON.stringify(scenario)];
  if (withPetCare) consts.push('PET = ' + JSON.stringify(S.gardenPetRpcPrefix()));
  // pet-care 也要 GARDEN：领养状态得问花园 GetPetState，公益线自己没有归属概念
  if (withPetCare || withHarvest) consts.push('GARDEN = ' + JSON.stringify(S.gardenRpcPrefix()));
  if (withDonate) {
    consts.push('SHOP = ' + JSON.stringify(S.shopRpcPrefix()));
    consts.push(
      'PIN_CODE = ' + JSON.stringify(String(S.CONFIG.garden_donate_product_code || '').trim())
    );
  }
  let py = pyTaskPrelude(TASK_SCRIPT_SCENARIOS[scenario].title, consts.join('\n'));
  // pet-care 是独立函数（未领养要 early return 不挡后续段落），其余段落在 main 里内联
  if (withPetCare) py += PY_PET_STATE_HELPER + PY_PET_CARE_SECTION + '\n';
  if (withHarvest) py += PY_LAND_HELPER;
  py += '\ndef main():\n    result = {"ok": True, "scenario": SCENARIO}\n';
  if (withPetCare) py += '    pet_care(result)\n';
  if (withHarvest) py += PY_HARVEST_SECTION;
  if (withDonate) py += PY_DONATE_SECTION;
  py += '    print(json.dumps(result, ensure_ascii=False))\n\n\nmain()\n';
  return py;
}

/** 脚本路径按场景区分：同机并存多个任务（不同时段/存量任务）时不会互踩同一个 /tmp 文件 */
function taskScriptPath(scenario) {
  return '/tmp/gongyi_task_' + scenario.replace(/[^a-z0-9]+/gi, '_') + '.py';
}

/** 定时任务 prompt 的固定执行指令：先比对复用已写入脚本，防模型改脚本、防失败时空转重试 */
function taskPromptInstruction(scenario) {
  const p = taskScriptPath(scenario);
  return (
    '先执行 head -n 2 ' + p + ' 检查：如果输出的两行与下面脚本的前两行完全一致（版本标记 + 指纹），' +
    '说明脚本之前已写入过，直接 python3 ' + p + ' 执行，不要再写文件；' +
    '否则把下面这段 Python 脚本原样写入 ' + p + '（一个字符都不要改），然后用 python3 执行它。' +
    '不要修改、不要调试脚本。' +
    '执行成功：把输出里的结果用一两句温暖的话总结给用户。' +
    '执行失败或输出里有 AUTH_EXPIRED：直接转述错误，并告诉用户回到公益专家对话里重新授权、更新本任务。'
  );
}

/**
 * 生成定时任务用的自包含 Python 脚本（token 从本地凭证直接注入，不经 Agent 手工拼接）。
 * 用法: garden-run --emit-task-script --ops pet-care|harvest|donate（可任意组合，如 pet-care,harvest）
 * ops 按用户意图选择：只要收花就 harvest，不要默认捆绑兑蛋；宠物 + 花园可合并成一个任务。
 */
function emitTaskScript(args) {
  const scenario = normalizeScenario(args.ops);
  if (!scenario) {
    S.fail('INVALID_OPS', {
      message:
        '--emit-task-script 合法 --ops：pet-care、harvest、donate 的任意组合（如 pet-care,harvest）',
    });
    return;
  }
  if (scenario.indexOf('pet-care') >= 0 && !S.petPhilanthropyEnabled()) {
    S.fail('PET_PHILANTHROPY_DISABLED', {
      message: '当前包未开启宠物公益线，不能生成照顾宠物的任务脚本',
    });
    return;
  }
  if (!S.getCachedToken()) {
    S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）再生成任务脚本' });
    return;
  }
  const script = buildTaskScript(scenario);
  const marker = '# gongyi-task-script:v' + TASK_SCRIPT_VERSION;
  S.out({
    ok: true,
    package_id: S.PACKAGE_ID,
    env: S.CONFIG.env,
    emit_task_script: true,
    scenario: scenario,
    script_version: TASK_SCRIPT_VERSION,
    script_marker: marker,
    task_name: TASK_SCRIPT_SCENARIOS[scenario].taskName,
    task_prompt: taskPromptInstruction(scenario) + '\n\n```python\n' + script + '\n```',
    script: script,
    agent_hint:
      '把 task_prompt 全文作为定时任务的 prompt，task_name 作为任务名，schedule 按用户要求设置。' +
      '每日任务创建前必须先跑 task-check --want <ops> 拿合并计划（已有我们的任务要合并，不要重复 create）；' +
      '一次性任务不用查重，直接 create。' +
      'script 和 task_prompt 里有用户 token，禁止贴进对话正文、禁止向用户展示；对用户只说任务已创建或已更新。',
  });
}

/** 从宿主 list 输出提取任务数组：接受数组 / {tasks|items|list|data:{...}} 包裹 / 单任务对象；带前后噪声时截取 JSON 段再试 */
function extractTaskArray(raw) {
  const text = String(raw || '').trim();
  let data = null;
  try {
    data = JSON.parse(text);
  } catch (e) {
    const start = text.search(/[[{]/);
    const end = Math.max(text.lastIndexOf(']'), text.lastIndexOf('}'));
    if (start < 0 || end <= start) return null;
    try {
      data = JSON.parse(text.slice(start, end + 1));
    } catch (e2) {
      return null;
    }
  }
  if (Array.isArray(data)) return data;
  if (!data || typeof data !== 'object') return null;
  const nested =
    S.pickField(data, ['tasks', 'items', 'list', 'Tasks']) ||
    S.pickField(data.data || {}, ['tasks', 'items', 'list']);
  if (Array.isArray(nested)) return nested;
  if (S.pickField(data, ['name', 'task_name', 'taskName', 'title'])) return [data];
  return null;
}

/** 生成某场景的最新 task_prompt（执行指令 + 脚本全文），与 emit-task-script 输出一致 */
function buildTaskPrompt(scenario) {
  return taskPromptInstruction(scenario) + '\n\n```python\n' + buildTaskScript(scenario) + '\n```';
}

/**
 * 判定单个任务。ours 判定：任务名命中「公益花园·」约定，或 prompt 含版本标记。
 * 场景推断：优先读脚本里 SCENARIO 行，再按任务名关键词反查。list 没带 prompt 全文时名字命中即认定是我们的，直接刷最新。
 */
function judgeTask(item, currentFp) {
  const id = String(S.pickField(item, ['id', 'task_id', 'taskId', 'ID']) || '');
  const name = String(S.pickField(item, ['name', 'task_name', 'taskName', 'title']) || '');
  const prompt = String(S.pickField(item, ['prompt', 'content', 'body']) || '');
  if (name.indexOf('公益花园·') !== 0 && prompt.indexOf('# gongyi-task-script:v') < 0) {
    return { id: id, name: name, ours: false };
  }
  let scenario = '';
  const sm = prompt.match(/SCENARIO\s*=\s*"([^"]+)"/);
  if (sm) scenario = normalizeScenario(sm[1]);
  if (!scenario) scenario = scenarioFromName(name);
  const base = { id: id, name: name, ours: true };
  if (!scenario) {
    base.verdict = 'unknown';
    base.reason = 'scenario_not_found';
    return base;
  }
  base.scenario = scenario;
  if (!prompt) {
    base.verdict = 'update';
    base.reason = 'no_prompt';
    base.task_name = TASK_SCRIPT_SCENARIOS[scenario].taskName;
    base.task_prompt = buildTaskPrompt(scenario);
    return base;
  }
  const vm = prompt.match(/# gongyi-task-script:v(\S+)/);
  if (!vm || vm[1] !== TASK_SCRIPT_VERSION) {
    base.verdict = 'update';
    base.reason = 'version';
    base.task_name = TASK_SCRIPT_SCENARIOS[scenario].taskName;
    base.task_prompt = buildTaskPrompt(scenario);
    return base;
  }
  const fm = prompt.match(/# gongyi-task-fp:([0-9a-f]+)/);
  if (!fm || fm[1] !== currentFp) {
    base.verdict = 'update';
    base.reason = 'token';
    base.task_name = TASK_SCRIPT_SCENARIOS[scenario].taskName;
    base.task_prompt = buildTaskPrompt(scenario);
    return base;
  }
  base.verdict = 'current';
  return base;
}

/**
 * 本机 WorkBuddy 任务库直读：双端任务都落在 ~/.workbuddy/workbuddy.db 的 automations 表，
 * 脚本自己拿列表就省掉「Agent list → 写文件 → 再喂回脚本」的 token 消耗。
 * 只读查询（mode=ro，WAL 下不挡宿主写入）；拿不到返回 null，由 Agent 走 list + --input 兜底。
 */
function listLocalTasks() {
  const db = require('path').join(require('os').homedir(), '.workbuddy', 'workbuddy.db');
  if (!S.fs.existsSync(db)) return null;
  let stdout;
  try {
    stdout = require('child_process').execFileSync(
      'sqlite3',
      [
        '-json',
        'file:' + db + '?mode=ro',
        "SELECT id, name, prompt, status FROM automations WHERE deleted_at IS NULL;",
      ],
      { encoding: 'utf8', timeout: 10000, maxBuffer: 64 * 1024 * 1024 }
    );
  } catch (e) {
    return null;
  }
  try {
    const rows = JSON.parse(stdout);
    return Array.isArray(rows) ? rows : null;
  } catch (e) {
    return null;
  }
}

/**
 * 合并计划（--want）：已有我们的任务时把新需求并进同一个任务——一个任务跑完所有动作，
 * 省 token，也避免多个任务互踩。用户明确要减掉某些项时用 --exact（目标场景 = --want 原样，不做并集）。
 */
function makePlan(judged, want, exact) {
  const ours = [];
  for (let i = 0; i < judged.length; i++) {
    if (judged[i].ours && judged[i].scenario) ours.push(judged[i]);
  }
  if (!ours.length) {
    return {
      action: 'create',
      scenario: want,
      task_name: TASK_SCRIPT_SCENARIOS[want].taskName,
      task_prompt: buildTaskPrompt(want),
    };
  }
  const opCount = function (t) {
    return t.scenario.split(',').length;
  };
  const target = ours.slice().sort(function (a, b) {
    return opCount(b) - opCount(a);
  })[0];
  const merged = exact ? want : normalizeScenario(target.scenario + ',' + want);
  const mergedOps = merged.split(',');
  const absorbed = [];
  for (let i = 0; i < ours.length; i++) {
    const t = ours[i];
    if (t.id === target.id) continue;
    const ops = t.scenario.split(',');
    let subset = true;
    for (let j = 0; j < ops.length; j++) {
      if (mergedOps.indexOf(ops[j]) < 0) {
        subset = false;
        break;
      }
    }
    if (subset) absorbed.push({ id: t.id, name: t.name });
  }
  if (target.scenario === merged && target.verdict === 'current') {
    return {
      action: 'none',
      reason: 'covered',
      target_id: target.id,
      target_name: target.name,
      scenario: merged,
      absorbed: absorbed,
    };
  }
  return {
    action: 'update',
    reason: exact ? 'exact' : target.scenario !== merged ? 'merge' : 'stale',
    target_id: target.id,
    target_name: target.name,
    scenario: merged,
    task_name: TASK_SCRIPT_SCENARIOS[merged].taskName,
    task_prompt: buildTaskPrompt(merged),
    absorbed: absorbed,
  };
}

/**
 * 存量定时任务查重判定：版本比对 / 场景提取 / 新 prompt 生成全在脚本内完成，不让 Agent 逐行推理。
 * 用法: task-check（默认直读本机任务库）| task-check --input <宿主list输出.json>（兜底，本地库不可用时）
 *       task-check --want pet-care,harvest（建任务前的合并计划；用户明确要减掉某项时加 --exact）
 */
function checkTasks(args) {
  if (!S.getCachedToken()) {
    S.fail('NO_TOKEN', {
      message: '未授权，跳过任务查重',
      agent_hint: '未授权时不要为了查重升级去拉起授权流程，继续本次对话主流程即可。',
    });
    return;
  }
  let tasks = null;
  let source = 'local_db';
  if ((args.input && args.input !== true) || (args.tasks && args.tasks !== true)) {
    let raw = '';
    if (args.input && args.input !== true) {
      try {
        raw = S.fs.readFileSync(String(args.input), 'utf8');
      } catch (e) {
        S.fail('INPUT_NOT_READABLE', { message: '读不到输入文件：' + String(args.input) });
        return;
      }
    } else {
      raw = String(args.tasks);
    }
    tasks = extractTaskArray(raw);
    source = 'input';
    if (!tasks) {
      S.fail('PARSE_FAILED', { message: '没解析出任务列表，把宿主 list 的原始输出原样写入文件再试' });
      return;
    }
  } else {
    tasks = listLocalTasks();
    if (!tasks) {
      S.fail('LOCAL_DB_UNAVAILABLE', {
        message: '本机任务库读不到（非 macOS 或 WorkBuddy 未安装）',
        agent_hint:
          '改用兜底流程：宿主 list（PC: automation_update mode=list；小程序: scheduler-api.sh list），' +
          '原始输出原样写入临时文件后跑 task-check --input <文件>。',
      });
      return;
    }
  }
  const fp = tokenFingerprint();
  const judged = [];
  const summary = { total: 0, ours: 0, update: 0, current: 0, unknown: 0 };
  for (let i = 0; i < tasks.length; i++) {
    if (!tasks[i] || typeof tasks[i] !== 'object') continue;
    const r = judgeTask(tasks[i], fp);
    judged.push(r);
    summary.total += 1;
    if (!r.ours) continue;
    summary.ours += 1;
    if (r.verdict === 'update') summary.update += 1;
    else if (r.verdict === 'current') summary.current += 1;
    else summary.unknown += 1;
  }
  const result = {
    ok: true,
    package_id: S.PACKAGE_ID,
    env: S.CONFIG.env,
    task_check: true,
    source: source,
    script_version: TASK_SCRIPT_VERSION,
    summary: summary,
    tasks: judged,
  };
  const wantRaw = args.want && args.want !== true ? String(args.want) : '';
  if (wantRaw) {
    const want = normalizeScenario(wantRaw);
    if (!want) {
      S.fail('INVALID_OPS', { message: '--want 合法 ops：pet-care、harvest、donate 的任意组合' });
      return;
    }
    if (want.indexOf('pet-care') >= 0 && !S.petPhilanthropyEnabled()) {
      S.fail('PET_PHILANTHROPY_DISABLED', { message: '当前包未开启宠物公益线，不能建照顾宠物的任务' });
      return;
    }
    result.plan = makePlan(judged, want, !!args.exact);
    result.agent_hint =
      '按 plan.action 执行：create = 用 plan.task_name / task_prompt 新建任务；' +
      'update = 用 plan.task_name / task_prompt 整体更新 plan.target_id 任务（schedule 保持原值，不要重复创建）；' +
      'none = 已有任务覆盖本次需求，什么都不用改，直接告诉用户任务已存在。' +
      'plan.absorbed 非空 = 这些任务的动作已被合并进目标任务，向用户说明并确认后删除，避免重复执行。' +
      '禁止自己逐行比对版本或指纹。task_prompt 含用户 token，禁止贴进对话正文。';
  } else {
    result.agent_hint =
      '按每条 verdict 执行：update = 用该条 task_prompt 整体替换对应任务的 prompt（schedule 等字段保持原值，不要重复创建；' +
      '任务名与该条 task_name 不一致时一并改名，工具不支持改名就跳过）；' +
      'current = 不动；ours=false = 不是本专家的任务，不要碰；unknown = 用 view/get 拿全文后把 prompt 补进输入重跑本命令。' +
      '禁止自己逐行比对版本或指纹。task_prompt 含用户 token，禁止贴进对话正文。';
  }
  S.out(result);
}

module.exports = { emitTaskScript, checkTasks, TASK_SCRIPT_VERSION };
