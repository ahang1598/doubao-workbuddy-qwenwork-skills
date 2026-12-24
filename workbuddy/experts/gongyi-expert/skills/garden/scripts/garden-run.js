/**
 * 小红花花园：偏好 + garden-run 编排。
 * 花园顺序：harvest → donate（喂猫/换猫粮已从产品下线，粮食系统提供，没有这两个 op）。
 * 宠物公益线：GetGardenPetState 看当日缺什么 → 补喂食/清洁/互动
 * → 再查一次库存 → qualification_count>0 同轮 donate-meal。
 * --actions 可只跑其中几项（如只洗澡），此时不自动送餐。
 * 未传 --ops：默认摘花 + 兑鸡蛋。花园和宠物拆开，不要自动追加 pet-care。
 * 对用户 say：陪伴+治愈，短句带一点画面；数字留着，不要系统报结果腔。
 */
'use strict';

const S = require('../../../scripts/shared');
/** 定时任务自包含脚本模板（--emit-task-script），独立模块维护 */
const taskScript = require('./task-script');

/** 无偏好、无 --ops：摘花、兑换鸡蛋。donate-meal 不在默认里。 */
const GARDEN_OPS_DEFAULT = ['harvest', 'donate'];
/** 花园偏好只写这两项，避免和宠物公益线搅在一起 */
const GARDEN_PREFS_OPS = ['harvest', 'donate'];
/** 全部合法 ops；循环按此顺序 */
const GARDEN_OPS_ORDER = ['harvest', 'donate', 'pet-care', 'donate-meal'];
const GARDEN_OPS_VALID = new Set(GARDEN_OPS_ORDER);
const GARDEN_PREFS_VALID = new Set(GARDEN_PREFS_OPS);
/** 写操作来源：1 = AI 代办（花园 source / 宠物公益线 operator_type） */
const SOURCE_AI = 1;
/** 宠物公益线 OperatorType：AI 代为执行 */
const OPERATOR_TYPE_AI = 1;
/** 花花小铺兑换（donate）每轮最多 1 份，防止一次扣光多件商品的小红花 */
const DONATE_MAX_COUNT = 1;
/** 送出爱心餐每轮默认 1 份 */
const DONATE_MEAL_DEFAULT_COUNT = 1;
/** 宠物公益照顾三项；--actions 可只跑其中几项 */
const PET_CARE_ACTION_KEYS = ['feed', 'clean', 'accompany'];
const PET_CARE_ACTION_ALIAS = {
  feed: 'feed',
  clean: 'clean',
  accompany: 'accompany',
  wash: 'clean',
  bath: 'clean',
};

/** 照顾完成后附带：攒餐节奏口子（产品口径；勿写进 quickPrompt）。最快大约 14 天 */
function petMealHook(again) {
  return again
    ? '继续每天照顾，最快大约 14 天又能攒满一份，满了会自动送出。'
    : '最快大约 14 天攒满爱心餐就会自动送出。';
}

function hasPetMealHook(say) {
  return /(14|2)\s*天/.test(String(say || ''));
}

/** 在 say 末尾补钩子；已含天数口径则不重复 */
function withPetMealHook(say, again) {
  const s = String(say || '').trim();
  const hook = petMealHook(again);
  if (!s) return hook;
  if (hasPetMealHook(s)) return s;
  return s + hook;
}

/**
 * 解析 --actions。未传 = 三项都做。传了就必须是 feed/clean/accompany（可少项）。
 */
function parsePetCareActions(raw) {
  if (raw == null) {
    return { keys: PET_CARE_ACTION_KEYS.slice(), subset: false };
  }
  if (raw === true || String(raw).trim() === '') {
    return { error: 'INVALID_ACTIONS', message: '用法: --actions feed,clean,accompany（可只传其中几项）' };
  }
  const parts = String(raw)
    .split(/[,，\s]+/)
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
  const seen = {};
  const out = [];
  for (let i = 0; i < parts.length; i++) {
    const key = PET_CARE_ACTION_ALIAS[parts[i]];
    if (!key) {
      return { error: 'INVALID_ACTIONS', message: '合法 --actions: feed,clean,accompany' };
    }
    if (seen[key]) continue;
    seen[key] = true;
    out.push(key);
  }
  if (!out.length) {
    return { error: 'INVALID_ACTIONS', message: '合法 --actions: feed,clean,accompany' };
  }
  return { keys: out, subset: out.length < PET_CARE_ACTION_KEYS.length };
}

function prefsFile() {
  return S.path.join(S.CRED_DIR, 'garden_prefs.json');
}

function readGardenPrefs() {
  try {
    return JSON.parse(S.fs.readFileSync(prefsFile(), 'utf8'));
  } catch (_) {
    return null;
  }
}

function writeGardenPrefs(data) {
  S.ensureCredDir();
  S.fs.writeFileSync(prefsFile(), JSON.stringify(data, null, 2), { mode: 0o600 });
}

function parseOpsList(raw) {
  return String(raw || '')
    .split(/[,，\s]+/)
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
}

function normalizeOps(list, allowed) {
  const allow = allowed || GARDEN_OPS_VALID;
  const seen = {};
  const out = [];
  for (const o of list || []) {
    const op = String(o || '').trim().toLowerCase();
    if (!allow.has(op) || seen[op]) continue;
    seen[op] = true;
    out.push(op);
  }
  return out;
}

function resolveGardenOps(args) {
  if (args.ops != null && args.ops !== true && String(args.ops).trim() !== '') {
    const ops = normalizeOps(parseOpsList(args.ops));
    if (!ops.length) {
      return { error: 'INVALID_OPS', message: '合法 ops: harvest,donate,pet-care,donate-meal' };
    }
    return { ops: ops, source: 'cli' };
  }
  const prefs = readGardenPrefs();
  if (prefs && Array.isArray(prefs.ops)) {
    const ops = normalizeOps(prefs.ops, GARDEN_PREFS_VALID);
    if (ops.length) return { ops: ops, source: 'prefs' };
  }
  return { ops: GARDEN_OPS_DEFAULT.slice(), source: 'default' };
}

async function gardenRpc(service, rpc, body, headers) {
  const res = await S.httpJson('POST', S.gatewayUrl(service, rpc), body || {}, headers);
  return S.unwrapGateway(res);
}

/** 直捐商品大类，对齐 xhh_shop constant.ProductCategoryDirectDonation */
const PRODUCT_TYPE_DIRECT_DONATION = 'unit_donate';

function productCodeOf(item) {
  return String(S.pickField(item, ['product_code', 'productCode', 'ProductCode']) || '').trim();
}

function productNameOf(item) {
  return String(S.pickField(item, ['product_name', 'productName', 'ProductName']) || '').trim();
}

function productTypeOf(item) {
  return String(S.pickField(item, ['product_type', 'productType', 'ProductType']) || '').trim();
}

function isDirectDonationProduct(item) {
  return productTypeOf(item) === PRODUCT_TYPE_DIRECT_DONATION;
}

/** 对用户展示的商品大类，禁止说「直捐」 */
function productTypeLabel(type) {
  if (type === PRODUCT_TYPE_DIRECT_DONATION) return '公益兑换';
  if (type === 'skin') return '花园装扮';
  if (type === 'costume') return '套装';
  if (type === 'kindness_card') return '心意卡';
  if (type === 'koi_food') return '鱼食';
  return '其他';
}

function summarizeShopProduct(item) {
  const type = productTypeOf(item);
  const name = productNameOf(item) || '未命名商品';
  const price = Number(S.pickField(item, ['price', 'Price', 'xhh_price', 'xhhPrice']) || 0);
  const stockRaw = S.pickField(item, ['stock', 'Stock']);
  const stock = stockRaw == null || stockRaw === '' ? -1 : Number(stockRaw);
  const todayRedeemed = !!S.pickField(item, ['today_redeemed', 'todayRedeemed', 'TodayRedeemed']);
  let statusNote = '';
  let available = true;
  if (todayRedeemed) {
    available = false;
    statusNote = '今日已兑';
  } else if (stock === 0) {
    available = false;
    statusNote = '今日已兑完';
  }
  return {
    name: name,
    type: type,
    type_label: productTypeLabel(type),
    price: price,
    stock: stock,
    today_redeemed: todayRedeemed,
    available: available,
    status_note: statusNote,
    product_code: productCodeOf(item),
  };
}

function formatShopListSay(items, xhhBalance) {
  const donateItems = items.filter((p) => p.type === PRODUCT_TYPE_DIRECT_DONATION);
  const others = items.filter((p) => p.type !== PRODUCT_TYPE_DIRECT_DONATION);
  const lines = [];
  /** 查商品必须带小红花费；0 价按免费说，避免用户以为没标价 */
  function fmt(p, withType) {
    let s = '「' + p.name + '」';
    if (withType && p.type_label) s += '（' + p.type_label + '）';
    if (p.price > 0) s += '要' + p.price + '朵小红花';
    else s += '免费';
    if (p.status_note) s += '（' + p.status_note + '）';
    return s;
  }
  if (donateItems.length) {
    lines.push('能兑的公益商品：' + donateItems.map((p) => fmt(p, false)).join('、') + '。');
  } else {
    lines.push('花花小铺里这会儿没有可兑的公益商品呀。');
  }
  if (others.length) {
    lines.push('另外还有：' + others.map((p) => fmt(p, true)).join('、') + '。');
  }
  if (xhhBalance != null && !Number.isNaN(Number(xhhBalance))) {
    lines.push('你现在有' + Number(xhhBalance) + '朵小红花～');
  }
  return lines;
}

/**
 * 拉花花小铺上架列表（只读）。置顶商品排前面。
 */
async function fetchShopList(headers) {
  const res = await gardenRpc(S.shopRpcPrefix(), 'GetShopList', {}, headers);
  if (res.code !== 0) {
    return {
      error: S.isAuthFail(res.code, res.msg) ? 'AUTH_FAILED' : 'SHOP_LIST_FAILED',
      message: res.msg,
      gateway: res.raw,
    };
  }
  const raw = S.pickField(res.data, ['products', 'Products']) || [];
  const products = Array.isArray(raw) ? raw : [];
  products.sort((a, b) => {
    const ta = S.pickField(a, ['is_top', 'isTop', 'IsTop']) ? 1 : 0;
    const tb = S.pickField(b, ['is_top', 'isTop', 'IsTop']) ? 1 : 0;
    return tb - ta;
  });
  // 余额字段保留「缺失」语义：null = 列表没返回，兑换前的余额预检要放行，不能当 0 处理
  const bal = S.pickField(res.data, ['xhh_balance', 'xhhBalance', 'XhhBalance']);
  return {
    products: products,
    xhh_balance: bal == null ? null : Number(bal),
  };
}

/**
 * 从 GetShopList 解析当前上架的直捐类商品（对用户称兑换）。
 * product_code 以七彩石 product_list.product_id 为准，禁止用 proto 注释里的 EGG_DONATION 猜。
 * pinOverride 或 garden_donate_product_code 非空时只认这一份（须出现在列表里）。
 */
async function resolveDonateProducts(headers, pinOverride) {
  const listedRes = await fetchShopList(headers);
  if (listedRes.error) return listedRes;
  const listed = listedRes.products.filter(isDirectDonationProduct);
  const pin = String(pinOverride || S.CONFIG.garden_donate_product_code || '').trim();
  if (pin) {
    const hit = listed.find((p) => productCodeOf(p) === pin);
    if (!hit) {
      return {
        error: 'DONATE_PRODUCT_NOT_FOUND',
        message: '指定的兑换商品不在花花小铺上架列表中',
        product_code: pin,
      };
    }
    return { products: [hit], xhh_balance: listedRes.xhh_balance };
  }
  if (!listed.length) {
    return { error: 'NO_DIRECT_DONATION_PRODUCT', message: '花花小铺暂无可兑换的公益商品' };
  }
  // 多件直捐时优先鸡蛋（引导词「兑换鸡蛋捐出去」）
  const eggs = listed.filter(function (p) {
    return /鸡蛋/.test(productNameOf(p));
  });
  return { products: eggs.length ? eggs : listed, xhh_balance: listedRes.xhh_balance };
}

function landIsMature(land) {
  return landStatusCode(land) === 'mature';
}

/** 对齐 xhh_garden LandStatus：0空 1幼苗 2开花 3成熟 4枯萎 */
function landStatusCode(land) {
  const st = S.pickField(land, ['status', 'Status']);
  const n = Number(st);
  if (n === 0) return 'empty';
  if (n === 1) return 'seedling';
  if (n === 2) return 'bloom';
  if (n === 3) return 'mature';
  if (n === 4) return 'withered';
  const s = String(st || '').toUpperCase();
  if (s.includes('EMPTY')) return 'empty';
  if (s.includes('SEEDLING')) return 'seedling';
  if (s.includes('BLOOM')) return 'bloom';
  if (s.includes('WITHER')) return 'withered';
  if (s.includes('MATURE')) return 'mature';
  return 'unknown';
}

function summarizeLands(lands) {
  const counts = { empty: 0, seedling: 0, bloom: 0, mature: 0, withered: 0, unknown: 0 };
  const growingTimes = [];
  for (let i = 0; i < (lands || []).length; i++) {
    const land = lands[i];
    const code = landStatusCode(land);
    counts[code] = (counts[code] || 0) + 1;
    if (code === 'seedling' || code === 'bloom') {
      const mt = String(S.pickField(land, ['mature_time', 'matureTime', 'MatureTime']) || '').trim();
      if (mt) growingTimes.push(mt);
    }
  }
  growingTimes.sort();
  return {
    land_total: (lands || []).length,
    empty: counts.empty,
    growing: counts.seedling + counts.bloom,
    mature: counts.mature,
    withered: counts.withered,
    next_mature_time: growingTimes[0] || '',
  };
}

function flowerNameOf(land) {
  const fi = S.pickField(land, ['flower_info', 'flowerInfo', 'FlowerInfo']) || {};
  return String(S.pickField(fi, ['flower_name', 'flowerName', 'FlowerName']) || '').trim();
}

/** 宠物类型 → 名字（与小程序端 garden.js 的 nameMap 一致）；后端语义：active_pet_type 空串 = 默认猫 */
const PET_TYPE_NAMES = { CAT: '橘子', XIAOJIU: '小久' };

/** 物种：空类型与 CAT 都是猫，XIAOJIU 是企鹅。回复时用来和用户口头点名的宠物对一下，不要只看名字。 */
function petSpecies(pet) {
  const type = String((pet && pet.pet_type) || '').toUpperCase();
  if (type === 'XIAOJIU') return '企鹅';
  return '猫';
}

function petSnapshot(pet) {
  const type = String(S.pickField(pet, ['active_pet_type', 'activePetType', 'ActivePetType']) || '').toUpperCase();
  return {
    adopted: !!S.pickField(pet, ['adopted', 'Adopted']),
    can_adopt: !!S.pickField(pet, ['can_adopt', 'canAdopt', 'CanAdopt']),
    food_amount: Number(S.pickField(pet, ['food_amount', 'foodAmount', 'FoodAmount']) || 0),
    can_buy_food: !!S.pickField(pet, ['can_buy_food', 'canBuyFood', 'CanBuyFood']),
    fed_today: !!S.pickField(pet, ['fed_today', 'fedToday', 'FedToday']),
    hosting_on: !!S.pickField(pet, ['hosting_on', 'hostingOn', 'HostingOn']),
    pet_type: type,
    pet_name: PET_TYPE_NAMES[type] || '橘子',
  };
}

/** 对用户称呼：叫宠物的名字（橘子/小久）。未领养的场景没有宠物，不要叫名字。 */
function petCall(pet) {
  return (pet && pet.pet_name) || '橘子';
}

function stepResult(op, status, extra) {
  return Object.assign({ op: op, status: status }, extra || {});
}

function collectSay(steps) {
  const lines = [];
  for (let i = 0; i < (steps || []).length; i++) {
    const s = String((steps[i] && steps[i].say) || '').trim();
    if (s) lines.push(s);
  }
  return lines;
}

async function opHarvest(headers) {
  const st = await gardenRpc(S.gardenRpcPrefix(), 'GetGardenState', {}, headers);
  if (st.code !== 0) {
    return stepResult('harvest', 'fail', {
      error: S.isAuthFail(st.code, st.msg) ? 'AUTH_FAILED' : 'GET_GARDEN_STATE_FAILED',
      message: st.msg,
      say: '想去收花来着，这会儿花园没连上。',
      gateway: st.raw,
    });
  }
  const lands = S.pickField(st.data, ['lands', 'Lands']) || [];
  const landStats = summarizeLands(lands);
  const xhhTotal = Number(S.pickField(st.data, ['xhh_total', 'xhhTotal', 'XhhTotal']) || 0);
  const mature = lands.filter(landIsMature);
  if (!mature.length) {
    let say = '这会儿还没有熟透的花呀。';
    if (landStats.growing > 0 && landStats.next_mature_time) {
      say = '这会儿还没有熟透的花，有' + landStats.growing + '块地还在长，大概 ' + landStats.next_mature_time + ' 就好了。';
    } else if (landStats.growing > 0) {
      say = '这会儿还没有熟透的花，有' + landStats.growing + '块地还在慢慢长着。';
    }
    return stepResult('harvest', 'skip', {
      reason: 'no_mature',
      harvested: 0,
      xhh_gained: 0,
      xhh_total: xhhTotal,
      lands: landStats,
      say: say,
    });
  }
  let xhhGained = 0;
  const details = [];
  let failCount = 0;
  for (let i = 0; i < mature.length; i++) {
    const land = mature[i];
    const idx = Number(S.pickField(land, ['index', 'Index']));
    if (Number.isNaN(idx)) continue;
    const h = await gardenRpc(S.gardenRpcPrefix(), 'Harvest', { land_index: idx, source: SOURCE_AI }, headers);
    if (h.code !== 0) {
      failCount += 1;
      details.push({ land_index: idx, status: 'fail', message: h.msg, flower_name: flowerNameOf(land) });
      continue;
    }
    const gained = Number(S.pickField(h.data, ['xhh_gained', 'xhhGained', 'XhhGained']) || 0);
    xhhGained += gained;
    details.push({ land_index: idx, status: 'ok', xhh_gained: gained, flower_name: flowerNameOf(land) });
  }
  if (!details.length) {
    return stepResult('harvest', 'skip', {
      reason: 'no_valid_land',
      harvested: 0,
      xhh_gained: 0,
      lands: landStats,
      say: '这会儿还没有能收的花呀。',
    });
  }
  const okCount = details.filter((d) => d.status === 'ok').length;
  if (okCount === 0) {
    return stepResult('harvest', 'fail', {
      error: 'HARVEST_ALL_FAILED',
      message: '成熟地收花均失败',
      harvested: 0,
      xhh_gained: 0,
      details: details,
      lands: landStats,
      say: '花已经熟了，但这会儿没收下来。',
    });
  }
  // xhhTotal 是采摘前从 GetGardenState 读到的旧值；最新总数 = 旧值 + 本次实收，直接说给用户听
  const freshTotal = xhhTotal + xhhGained;
  let say = '收了' + okCount + '朵花，拿到' + xhhGained + '朵小红花，现在一共有' + freshTotal + '朵啦～';
  if (failCount)
    say = '收了' + okCount + '朵花，拿到' + xhhGained + '朵小红花，现在一共' + freshTotal + '朵，有几朵没收成。';
  return stepResult('harvest', failCount ? 'ok_partial' : 'ok', {
    harvested: okCount,
    xhh_gained: xhhGained,
    xhh_total: freshTotal,
    details: details,
    lands: landStats,
    say: say,
  });
}

async function opDonate(headers, pinCode) {
  const resolved = await resolveDonateProducts(headers, pinCode);
  if (resolved.error) {
    let say = '这会儿没兑成。';
    if (resolved.error === 'AUTH_FAILED') say = '授权好像过期了，兑换没做成。';
    else if (resolved.error === 'NO_DIRECT_DONATION_PRODUCT') say = '花花小铺里这会儿没有可兑的商品呀。';
    else if (resolved.error === 'DONATE_PRODUCT_NOT_FOUND') say = '这会儿找不到要兑的那件商品。';
    else if (resolved.error === 'SHOP_LIST_FAILED') say = '花花小铺这会儿没连上，兑换没做成。';
    return stepResult('donate', 'fail', {
      error: resolved.error,
      message: resolved.message,
      product_code: resolved.product_code || '',
      say: say,
      gateway: resolved.gateway,
    });
  }
  const results = [];
  const says = [];
  let redeemedCount = 0;
  // 兑换前验余额：不够就跳过这件，别打 RedeemDirectDonation 让后台报错。null = 列表没返回余额，放行不预检
  let balance = resolved.xhh_balance == null ? null : Number(resolved.xhh_balance);
  for (const item of resolved.products) {
    if (redeemedCount >= DONATE_MAX_COUNT) break;
    const productCode = productCodeOf(item);
    const productName = productNameOf(item) || '公益商品';
    const price = Number(S.pickField(item, ['price', 'Price']) || 0);
    const projectId = String(S.pickField(item, ['project_id', 'projectId', 'ProjectId']) || '').trim();
    if (S.pickField(item, ['today_redeemed', 'todayRedeemed', 'TodayRedeemed'])) {
      results.push({
        kind: 'direct_donation',
        status: 'skip',
        reason: 'today_redeemed',
        product_code: productCode,
        product_name: productName,
        price: price,
        project_id: projectId,
        silent: true,
      });
      continue;
    }
    const stock = S.pickField(item, ['stock', 'Stock']);
    if (stock != null && Number(stock) === 0) {
      results.push({
        kind: 'direct_donation',
        status: 'skip',
        reason: 'quota_exhausted',
        product_code: productCode,
        product_name: productName,
        price: price,
        remain_quota: 0,
        silent: true,
      });
      continue;
    }
    if (balance != null && price > 0 && balance < price) {
      results.push({
        kind: 'direct_donation',
        status: 'skip',
        reason: 'insufficient_balance',
        product_code: productCode,
        product_name: productName,
        price: price,
        xhh_balance: balance,
      });
      says.push('小红花还差几朵才够兑「' + productName + '」，先去收收花吧～');
      continue;
    }
    const redeem = await gardenRpc(
      S.shopRpcPrefix(),
      'RedeemDirectDonation',
      { product_code: productCode, source: SOURCE_AI },
      headers
    );
    // 每轮只兑 1 份：无论成功失败都计入，避免继续扣下一件
    redeemedCount += 1;
    if (redeem.code !== 0) {
      results.push({
        kind: 'direct_donation',
        status: 'fail',
        product_code: productCode,
        product_name: productName,
        price: price,
        message: redeem.msg,
        error: S.isAuthFail(redeem.code, redeem.msg) ? 'AUTH_FAILED' : 'DONATE_FAILED',
        gateway: redeem.raw,
      });
      says.push('「' + productName + '」这会儿没兑成。');
      continue;
    }
    const deducted = Number(S.pickField(redeem.data, ['xhh_deducted', 'xhhDeducted']) || price || 0);
    // 兑完同步本地余额：优先用响应里的最新值，没返回就按扣减推算，供下一件预检
    const leftAfter = S.pickField(redeem.data, ['xhh_balance', 'xhhBalance']);
    balance = leftAfter != null ? Number(leftAfter) : balance == null ? null : Math.max(0, balance - deducted);
    results.push({
      kind: 'direct_donation',
      status: 'ok',
      product_code: productCode,
      product_name: productName,
      price: price,
      project_id: projectId,
      quantity: DONATE_MAX_COUNT,
      xhh_deducted: deducted,
      xhh_balance: balance == null ? 0 : balance,
      remain_quota: S.pickField(redeem.data, ['remain_quota', 'remainQuota']),
    });
    says.push(/鸡蛋/.test(productName) ? '帮你把鸡蛋捐出去了～' : '帮你兑好了「' + productName + '」～');
  }
  const hasFail = results.some((r) => r.status === 'fail');
  const hasOk = results.some((r) => r.status === 'ok');
  const say = says.join('');
  if (hasFail && !hasOk) return stepResult('donate', 'fail', { results: results, say: say || '这会儿没兑成。' });
  if (!hasOk) return stepResult('donate', 'skip', { results: results, say: say || '今天没有可兑的商品啦。' });
  return stepResult('donate', hasFail ? 'ok_partial' : 'ok', { results: results, say: say });
}

function petStateOf(data) {
  const st = S.pickField(data, ['state', 'State']) || data || {};
  return {
    progress: Number(S.pickField(st, ['progress', 'Progress']) || 0),
    progress_percent: Number(S.pickField(st, ['progress_percent', 'progressPercent', 'ProgressPercent']) || 0),
    fed_today: !!S.pickField(st, ['fed_today', 'fedToday', 'FedToday']),
    cleaned_today: !!S.pickField(st, ['cleaned_today', 'cleanedToday', 'CleanedToday']),
    accompanied_today: !!S.pickField(st, ['accompanied_today', 'accompaniedToday', 'AccompaniedToday']),
    qualification_count: Number(
      S.pickField(st, ['qualification_count', 'qualificationCount', 'QualificationCount']) || 0
    ),
  };
}

/** 宠物公益线 RPC：前缀 garden_pet_service_agent，body 用 operator_type 不是 source */
async function petRpc(rpc, body, headers) {
  return gardenRpc(S.gardenPetRpcPrefix(), rpc, body || {}, headers);
}

/**
 * 补齐当日未完成的喂食 / 清洁 / 互动（AccompanyPet）。
 * wantedKeys 可只含其中几项：用户点名洗澡就只 CleanPet，不要顺带喂和互动。
 * 产品口说「互动」，不要对用户说陪伴。
 */
async function opPetCare(headers, wantedKeys) {
  const keys = wantedKeys && wantedKeys.length ? wantedKeys : PET_CARE_ACTION_KEYS.slice();
  const want = {};
  for (let i = 0; i < keys.length; i++) want[keys[i]] = true;
  const isSubset = keys.length < PET_CARE_ACTION_KEYS.length;
  // 公益线服务只记进度、没有宠物归属概念；有没有宠物由花园 GetPetState 的 adopted 说了算。
  // 未领养直接跳过：照顾/送餐 RPC 不拦无宠物用户，照打只会累积出脏进度
  const own = await gardenRpc(S.gardenRpcPrefix(), 'GetPetState', {}, headers);
  if (own.code !== 0) {
    const auth = S.isAuthFail(own.code, own.msg);
    return stepResult('pet-care', 'fail', {
      error: auth ? 'AUTH_FAILED' : 'GET_PET_STATE_FAILED',
      message: own.msg,
      say: auth ? '授权好像过期了，照顾没做成。' : '想去看看它来着，这会儿花园没连上，照顾先放一放。',
      gateway: own.raw,
    });
  }
  const ownPet = petSnapshot(S.pickField(own.data, ['pet_info', 'petInfo', 'PetInfo']) || {});
  if (!ownPet.adopted) {
    return stepResult('pet-care', 'skip', {
      reason: 'not_adopted',
      can_adopt: ownPet.can_adopt,
      say: ownPet.can_adopt
        ? '还没领养宠物呀，今天做过好事的话，可以去花园领一只～'
        : '还没领养宠物呀，先去做件好事再领。',
    });
  }
  const call = petCall(ownPet);
  const st = await petRpc('GetGardenPetState', {}, headers);
  if (st.code !== 0) {
    const auth = S.isAuthFail(st.code, st.msg);
    return stepResult('pet-care', 'fail', {
      error: auth ? 'AUTH_FAILED' : 'GET_GARDEN_PET_STATE_FAILED',
      message: st.msg,
      // 查状态失败不要提爱心餐/看不清，用户会以为在送餐
      say: auth
        ? '授权好像过期了，照顾没做成。'
        : '想去看看' + call + '来着，这会儿没接上，照顾先放一放。',
      gateway: st.raw,
    });
  }
  const state = petStateOf(st.data);
  const allActions = [
    {
      key: 'feed',
      done: state.fed_today,
      rpc: 'FeedPet',
      failSay: '这会儿没喂成。',
      okSay: '帮' + call + '喂了一口，肚子圆圆的。',
    },
    {
      key: 'clean',
      done: state.cleaned_today,
      rpc: 'CleanPet',
      failSay: '这会儿没梳洗成。',
      okSay: '帮' + call + '梳洗干净啦。',
    },
    {
      key: 'accompany',
      done: state.accompanied_today,
      rpc: 'AccompanyPet',
      failSay: '这会儿没互动成。',
      okSay: '陪' + call + '玩了一会儿～',
    },
  ];
  const actions = allActions.filter(function (a) {
    return want[a.key];
  });
  const results = [];
  const says = [];
  let mealCompleted = false;
  let didOk = false;
  let didFail = false;
  for (let i = 0; i < actions.length; i++) {
    const a = actions[i];
    if (a.done) {
      results.push({ kind: a.key, status: 'skip', reason: 'already_done' });
      continue;
    }
    const res = await petRpc(a.rpc, { operator_type: OPERATOR_TYPE_AI }, headers);
    if (res.code !== 0) {
      if (S.isAuthFail(res.code, res.msg)) {
        return stepResult('pet-care', 'fail', {
          error: 'AUTH_FAILED',
          message: res.msg,
          say: '授权好像过期了，照顾没做成。',
          gateway: res.raw,
          results: results,
        });
      }
      didFail = true;
      results.push({ kind: a.key, status: 'fail', message: res.msg, gateway: res.raw });
      says.push(a.failSay);
      continue;
    }
    const already = !!S.pickField(res.data, ['already_done', 'alreadyDone', 'AlreadyDone']);
    const completed = !!S.pickField(res.data, ['meal_completed', 'mealCompleted', 'MealCompleted']);
    if (already) {
      results.push({ kind: a.key, status: 'skip', reason: 'already_done' });
      continue;
    }
    didOk = true;
    if (completed) mealCompleted = true;
    results.push({
      kind: a.key,
      status: 'ok',
      meal_completed: completed,
      progress: Number(S.pickField(res.data, ['progress', 'Progress']) || 0),
    });
    says.push(a.okSay);
  }
  let percent = state.progress_percent;
  let qual = state.qualification_count;
  // 整段照顾才复查库存并可能送餐；只做洗澡等单项不必再查、也不自动送
  let stateRefreshed = false;
  if (!isSubset) {
    const st2 = await petRpc('GetGardenPetState', {}, headers);
    if (st2.code === 0) {
      const s2 = petStateOf(st2.data);
      percent = s2.progress_percent;
      qual = s2.qualification_count;
      stateRefreshed = true;
    }
  }
  let say = says.join('');
  if (!say) {
    if (isSubset && keys.length === 1) {
      if (keys[0] === 'clean') say = call + '今天已经梳洗过啦。';
      else if (keys[0] === 'feed') say = call + '今天已经喂过啦。';
      else say = call + '今天已经互动过啦。';
    } else if (isSubset) {
      say = call + '这几项今天已经做过啦。';
    } else {
      say = call + '今天已经照顾过啦，爱心餐进度' + percent + '%。';
    }
  } else if (!isSubset) {
    say += '爱心餐进度' + percent + '%。';
  }
  // 整段照顾完成一次状态后顺带提攒餐节奏；单项洗澡等不带。够送餐则留给送出成功那句。
  if (!isSubset && !(qual > 0) && !mealCompleted) {
    say = withPetMealHook(say, false);
  }
  let status = 'skip';
  if (didOk && didFail) status = 'ok_partial';
  else if (didOk) status = 'ok';
  else if (didFail) status = 'fail';
  return stepResult('pet-care', status, {
    results: results,
    progress_percent: percent,
    qualification_count: qual,
    meal_completed: mealCompleted,
    state_refreshed: stateRefreshed,
    pet_care_subset: isSubset,
    pet_care_actions: keys,
    pet_name: call,
    pet_type: ownPet.pet_type || 'CAT',
    pet_species: petSpecies(ownPet),
    say: say,
  });
}

/**
 * 送出爱心餐。库存为 0 记 skip，不算失败。
 * 产品口「送出爱心餐」≠ 花花小铺兑换 donate。
 * opts.skipFetch：本轮照顾后刚查过状态，直接用 opts.qualification_count，不再打 GetGardenPetState。
 * opts.quietSkip：库存为 0 时不说「还没攒够」（照顾那步已经报过进度）。
 */
async function opDonateMeal(headers, countWanted, opts) {
  opts = opts || {};
  const want = Math.max(1, Number(countWanted) || DONATE_MEAL_DEFAULT_COUNT);
  let qual;
  if (opts.skipFetch) {
    qual = Number(opts.qualification_count || 0);
  } else {
    const st = await petRpc('GetGardenPetState', {}, headers);
    if (st.code !== 0) {
      const auth = S.isAuthFail(st.code, st.msg);
      return stepResult('donate-meal', 'fail', {
        error: auth ? 'AUTH_FAILED' : 'GET_GARDEN_PET_STATE_FAILED',
        message: st.msg,
        say: auth
          ? '授权好像过期了，爱心餐没送成。'
          : '想帮你送一份爱心餐来着，这会儿没连上，稍后再试试～',
        gateway: st.raw,
      });
    }
    qual = petStateOf(st.data).qualification_count;
  }
  if (qual <= 0) {
    return stepResult('donate-meal', 'skip', {
      reason: 'no_qualification',
      qualification_count: 0,
      say: opts.quietSkip ? '' : withPetMealHook('爱心餐还没攒够呀，先继续照顾就能攒出来。', false),
    });
  }
  const results = [];
  const says = [];
  let sent = 0;
  const n = Math.min(want, qual);
  for (let i = 0; i < n; i++) {
    const res = await petRpc('DonateMeal', { operator_type: OPERATOR_TYPE_AI }, headers);
    if (res.code !== 0) {
      if (S.isAuthFail(res.code, res.msg)) {
        return stepResult('donate-meal', 'fail', {
          error: 'AUTH_FAILED',
          message: res.msg,
          say: '授权好像过期了，爱心餐没送成。',
          gateway: res.raw,
          results: results,
        });
      }
      // 100002 暂无可用资格：当 skip，不报失败
      const noQual = res.code === 100002 || /暂无可用资格/.test(String(res.msg || ''));
      if (noQual) {
        results.push({ status: 'skip', reason: 'no_qualification', message: res.msg });
        break;
      }
      results.push({ status: 'fail', message: res.msg, gateway: res.raw });
      says.push('这会儿没送成。');
      break;
    }
    sent += 1;
    qual = Math.max(0, qual - 1);
    results.push({
      status: 'ok',
      donate_id: String(S.pickField(res.data, ['donate_id', 'donateId', 'DonateId']) || ''),
      progress_after: Number(S.pickField(res.data, ['progress_after', 'progressAfter', 'ProgressAfter']) || 0),
    });
  }
  const hasFail = results.some((r) => r.status === 'fail');
  const hasOk = results.some((r) => r.status === 'ok');
  let say = says.join('');
  if (hasOk) {
    say = sent === 1 ? '帮你送出了一份爱心餐～' : '帮你送出了' + sent + '份爱心餐～';
    say += '现在还有' + qual + '份。';
    say = withPetMealHook(say, true);
  } else if (!say) {
    say = withPetMealHook('爱心餐还没攒够呀，先继续照顾就能攒出来。', false);
  }
  if (hasFail && !hasOk) return stepResult('donate-meal', 'fail', { results: results, say: say });
  if (!hasOk) return stepResult('donate-meal', 'skip', { results: results, qualification_count: qual, say: say });
  return stepResult('donate-meal', hasFail ? 'ok_partial' : 'ok', {
    results: results,
    sent: sent,
    qualification_count: qual,
    say: say,
  });
}

function register(commands) {
  commands['garden-prefs-get'] = function () {
    const prefs = readGardenPrefs();
    if (!prefs || !Array.isArray(prefs.ops) || !normalizeOps(prefs.ops, GARDEN_PREFS_VALID).length) {
      S.out({
        ok: true,
        package_id: S.PACKAGE_ID,
        source: 'default',
        ops: GARDEN_OPS_DEFAULT.slice(),
        message: '无本地偏好，默认摘花、兑换鸡蛋',
      });
      return;
    }
    S.out({
      ok: true,
      package_id: S.PACKAGE_ID,
      source: 'prefs',
      ops: normalizeOps(prefs.ops, GARDEN_PREFS_VALID),
      updated_at: prefs.updated_at || '',
      note: prefs.note || '',
    });
  };

  commands['garden-prefs-set'] = function (argv) {
    const { args } = S.parseArgs(argv || []);
    if (args.ops == null || args.ops === true || String(args.ops).trim() === '') {
      S.fail('INVALID_PARAM', { message: '用法: garden-prefs-set --ops harvest[,donate]' });
      return;
    }
    const ops = normalizeOps(parseOpsList(args.ops), GARDEN_PREFS_VALID);
    if (!ops.length) {
      S.fail('INVALID_OPS', { message: '偏好合法 ops: harvest,donate' });
      return;
    }
    const note = args.note === true ? '' : String(args.note || '').trim();
    const data = { ops: ops, updated_at: new Date().toISOString(), note: note };
    writeGardenPrefs(data);
    S.out({ ok: true, package_id: S.PACKAGE_ID, ops: ops, updated_at: data.updated_at, note: note });
  };

  commands['garden-prefs-clear'] = function () {
    try {
      S.fs.unlinkSync(prefsFile());
    } catch (_) {}
    S.out({
      ok: true,
      package_id: S.PACKAGE_ID,
      message: '已清除花园偏好，恢复默认摘花、兑换鸡蛋',
      ops: GARDEN_OPS_DEFAULT.slice(),
    });
  };

  /**
   * 只读查询花花小铺商品。用法: shop-list
   * say 必须带每件商品的小红花费；不对用户念 product_code。
   * 点名兑换时由 Agent 从 JSON 抄到 garden-run --product-code。
   */
  commands['shop-list'] = async function () {
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }
    const listedRes = await fetchShopList(headers);
    if (listedRes.error) {
      let say = '花花小铺这会儿没连上，商品先不看了。';
      if (listedRes.error === 'AUTH_FAILED') say = '授权好像过期了，商品列表没看成。';
      S.fail(listedRes.error, {
        message: listedRes.message,
        say: say,
        gateway: listedRes.gateway,
      });
      return;
    }
    const items = listedRes.products.map(summarizeShopProduct);
    S.out({
      ok: true,
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
      xhh_balance: listedRes.xhh_balance,
      products: items,
      say: formatShopListSay(items, listedRes.xhh_balance),
    });
  };

  /**
   * 花园编排：harvest → donate。
   * 未传 --ops：默认摘花 + 兑鸡蛋，不自动追加 pet-care。
   * 本轮含 pet-care：未传 --actions 则三项都补，复查库存够则同轮 donate-meal。
   * 传了 --actions（如 clean）只做那几项，不自动送餐。
 * 用法: garden-run [--ops harvest,donate,pet-care,donate-meal] [--actions feed,clean,accompany] [--product-code CODE] [--count N]
 * 定时任务脚本: garden-run --emit-task-script --ops pet-care|harvest,donate
 * 存量任务查重: task-check（直读本机任务库；兜底 --input <list输出.json>）
   */
  commands['garden-run'] = async function (argv) {
    const { args } = S.parseArgs(argv || []);
    // 生成定时任务自包含脚本：只读本地凭证，不打网关，无需 headers 检查在前
    if (args['emit-task-script']) {
      taskScript.emitTaskScript(args);
      return;
    }
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_TOKEN', { message: '缺少 Token，请先授权（auth-start + auth-poll）或 set-token' });
      return;
    }
    const resolved = resolveGardenOps(args);
    if (resolved.error) {
      S.fail(resolved.error, { message: resolved.message });
      return;
    }
    const pinCode = String(args['product-code'] || args.product_code || '').trim();
    const mealCount = args.count === true ? DONATE_MEAL_DEFAULT_COUNT : args.count;
    let ops = resolved.ops.slice();
    if (!S.petPhilanthropyEnabled()) {
      ops = ops.filter(function (op) {
        return op !== 'pet-care' && op !== 'donate-meal';
      });
    }
    let petCareKeys = PET_CARE_ACTION_KEYS.slice();
    if (ops.indexOf('pet-care') >= 0) {
      const parsedActions = parsePetCareActions(args.actions);
      if (parsedActions.error) {
        S.fail(parsedActions.error, { message: parsedActions.message });
        return;
      }
      petCareKeys = parsedActions.keys;
    }
    if (!ops.length) {
      S.out({
        ok: true,
        package_id: S.PACKAGE_ID,
        env: S.CONFIG.env,
        ops: [],
        ops_source: resolved.source,
        steps: [],
        say: ['这块我这边还接不上，想照顾宠物的话可以扫码进花园里点。'],
        agent_hint:
          '只转述 say，禁止再调 garden-run。对话里若尚未出过花园码：立刻 garden-entry；有 image_md 必须把完整图标签原样贴进可见正文（一个字符都不要改），口语转述 garden-entry 的 say。定时任务不要 garden-entry。',
        summary: { auth_failed: false, has_fail: false, all_skip: true, pet_philanthropy_enabled: false },
      });
      return;
    }
    const ctx = { donateMealOpts: null };
    const steps = [];
    const runners = {
      harvest: () => opHarvest(headers),
      donate: () => opDonate(headers, pinCode),
      'pet-care': () => opPetCare(headers, petCareKeys),
      'donate-meal': () => opDonateMeal(headers, mealCount, ctx.donateMealOpts),
    };
    for (let i = 0; i < GARDEN_OPS_ORDER.length; i++) {
      const op = GARDEN_OPS_ORDER[i];
      if (ops.indexOf(op) < 0) continue;
      if (!S.petPhilanthropyEnabled() && (op === 'pet-care' || op === 'donate-meal')) continue;
      if (typeof runners[op] !== 'function') continue;
      try {
        const step = await runners[op]();
        steps.push(step);
        if (step && step.error === 'AUTH_FAILED') break;
        // 照顾后再查过的库存交给 donate-meal：复查成功可 skipFetch，失败则让送餐自己再查
        if (op === 'pet-care' && step && step.error !== 'AUTH_FAILED') {
          ctx.donateMealOpts = {
            skipFetch: !!step.state_refreshed,
            qualification_count: Number(step.qualification_count || 0),
            quietSkip: true,
          };
          const qual = Number(step.qualification_count || 0);
          // 只做洗澡等单项时不要顺带送餐；整段照顾才自动送
          const shouldSend =
            !step.pet_care_subset && (qual > 0 || (!step.state_refreshed && step.meal_completed));
          if (shouldSend && ops.indexOf('donate-meal') < 0 && S.petPhilanthropyEnabled()) {
            if (!step.state_refreshed) ctx.donateMealOpts.skipFetch = false;
            ops.push('donate-meal');
          }
        }
      } catch (e) {
        steps.push(stepResult(op, 'fail', { error: 'EXCEPTION', message: String(e.message || e) }));
      }
    }
    const hasAuthFail = steps.some((s) => s.error === 'AUTH_FAILED');
    const hasFail = steps.some((s) => s.status === 'fail' || s.status === 'ok_partial');
    const allSkip = steps.length > 0 && steps.every((s) => s.status === 'skip');
    const say = collectSay(steps);
    S.out({
      ok: !hasAuthFail,
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
      ops: ops,
      ops_source: resolved.source,
      steps: steps,
      say: say,
      // 给 Agent 看：不要因 ops 与用户括号不一致再调。用户听不见这个字段。
      // 授权失败不要出花园码；成功后由 Agent 按本对话是否已出过码决定是否 garden-entry。
      agent_hint: hasAuthFail
        ? '只转述 say，禁止再调 garden-run。授权失败不要 garden-entry。'
        : '只转述 say，禁止再调 garden-run。对话里若尚未出过花园码：立刻 garden-entry；有 image_md 必须把完整图标签原样贴进可见正文（一个字符都不要改），口语转述 say，禁止只说码已附上。本对话已出过则不要再出，除非用户明确要再出。定时任务不要 garden-entry。',
      summary: {
        auth_failed: hasAuthFail,
        has_fail: hasFail,
        all_skip: allSkip,
      },
    });
    if (hasAuthFail) process.exitCode = 1;
  };

  /**
   * 存量定时任务查重判定：版本比对/场景提取/新 prompt 生成全在脚本内完成。
   * 用法: task-check（默认直读本机任务库 ~/.workbuddy/workbuddy.db，双端任务都在这）
   *       task-check --want pet-care,harvest（建任务前的合并计划；明确要减掉某项加 --exact）
   * 兜底: task-check --input <宿主list输出.json>（本地库不可用时，Agent list 后喂给脚本）
   */
  commands['task-check'] = function (argv) {
    const { args } = S.parseArgs(argv || []);
    taskScript.checkTasks(args);
  };

  /**
   * 打开花园入口：PC 出静态小程序码（config.garden_qrcode_url）；小程序端返回 path 供 WB 拉起。
   * 用法: garden-entry
   * 静态码未配时 PC 可降级调 GetQrcode（须 Token）。
   */
  commands['garden-entry'] = async function () {
    const page = String(S.CONFIG.garden_page || 'nav_pages/flower-garden/garden').trim();
    const params = String(S.CONFIG.garden_page_params || '').trim();
    const gardenPath = params ? page + '?' + params : page;
    const clientType = S.resolveClientType();
    const result = {
      ok: true,
      package_id: S.PACKAGE_ID,
      env: S.CONFIG.env,
      mp_env: S.defaultMpEnv(),
      clientType: clientType,
      page: page,
      qr_params: params,
      garden_path: gardenPath,
      mp_jump: {
        appid: S.CONFIG.gongyi_mp_appid,
        path: page,
        query: params,
      },
    };

    if (!S.isPcClient(clientType)) {
      const gardenAttrs = S.parseQueryAttrs(params);
      if (!gardenAttrs.et) gardenAttrs.et = S.CONFIG.detail_et || 'wbexpert';
      S.attachGongyiJump(result, page, gardenAttrs);
      result.type = 'launch';
      result.message = S.withTrustClientHint(
        result.jump_tag
          ? '贴 jump_tag，口语只说花园已经帮你打开。'
          : '对用户只说即将打开小红花花园。'
      );
      S.out(result);
      return;
    }

    // PC：优先全局静态码
    const staticUrl = String(S.CONFIG.garden_qrcode_url || '').trim();
    if (staticUrl) {
      result.type = 'image';
      result.imageUrl = staticUrl;
      result.qr_source = 'static';
      S.attachImageMd(result, '打开小红花花园');
      result.say = '想去的话可以扫码看看。';
      result.message = S.withTrustClientHint(
        '把 image_md 那串完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行），再转述 say。'
      );
      result.agent_hint_client = S.trustClientPrefix();
      S.out(result);
      return;
    }

    // 静态码未配：降级 GetQrcode（须 Token）
    const headers = S.tocAuthHeaders();
    if (!headers) {
      S.fail('NO_STATIC_QRCODE', {
        message:
          'config.garden_qrcode_url 为空且本地无 Token，无法出码。请配置静态码 URL，或先授权后再试 garden-entry',
        page: page,
        garden_path: gardenPath,
      });
      return;
    }
    try {
      const body = {
        page: page,
        params: params,
        appid: S.CONFIG.gongyi_mp_appid,
        env: S.defaultMpEnv(),
      };
      const res = await S.httpJson('POST', S.endpoint('get_qrcode'), body, headers);
      const data = res.json && (res.json.data != null ? res.json.data : res.json);
      const url = data && (data.url || data.Url);
      if (res.json && res.json.code != null && res.json.code !== 0) {
        S.fail('QRCODE_FAILED', {
          message: '花园出码失败',
          gateway: res.json,
          http_status: res.status,
          page: page,
        });
        return;
      }
      if (!url) {
        S.fail('QRCODE_EMPTY', { message: '花园出码未返回 url', gateway: res.json, page: page });
        return;
      }
      result.type = 'image';
      result.imageUrl = url;
      result.qr_source = 'get_qrcode';
      S.attachImageMd(result, '打开小红花花园');
      result.say = '想去的话可以扫码看看。';
      result.message = S.withTrustClientHint(
        '把 image_md 那串完整图标签原样贴进可见正文（一个字符都不要改、不要包代码块、不要拆行），再转述 say。'
      );
      result.agent_hint_client = S.trustClientPrefix();
      S.out(result);
    } catch (e) {
      S.fail('QRCODE_ERROR', { message: String(e.message || e), page: page });
    }
  };
}

module.exports = { register };
