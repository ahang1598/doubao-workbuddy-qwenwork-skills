// 本技能的意图/检索 hint 逻辑。artifactGuard.js（core）只提供外壳，
// 这里的四个导出决定它在**本技能**上怎么认主体。
// 逐技能一份、互不共享——见方案 §1.7：专家包整份继承别的技能的意图逻辑正是缺陷来源。
import { normalizePromptForGuard, compareNormalizedPrompts } from "./promptMatch.js";

/** 过短的通用词，不作为 download/ 文件名匹配 hint。 */
export const genericHints = [
  "分析",
  "请对",
  "主体",
  "信用",
  "资质",
  "风险",
  "报告",
  "系统",
  "公司",
  "集团",
  "股份",
  "有限",
  "企业",
  "建设",
  "发展",
  "投资",
  "控股",
  "房地产",
  "行业",
  "财务",
  "健康度",
  "现金流",
  "违约",
  "概率",
  "提示",
  "重点关注",
  "主体信用",
  "信用分析",
  "信用资质",
  "系统分析",
  "做系统",
];
/** 公共中文片段的取词正则（core 用它切 prompt）。 */
export const subjectSegmentPattern = /[\u4e00-\u9fff]{3,16}/g;
/** artifact-guard 警告文案里"或 XX 猜报告"的那个名词。 */
export const subjectNoun = "公司名";
/**
 * 领域专属的 hint 抽取：证券代码 / 期货合约 / 宏观指标 / 市场名 / 日期等，
 * 由本技能自行决定往 hints 里放什么。core 在切中文片段**之前**调用它。
 * @param {string} normalized 已过 normalizePromptForGuard 的 prompt
 * @param {Set<string>} hints  就地写入
 */
export function collectDomainHints(normalized, hints) {
  for (const m of normalized.matchAll(/\d{6}(?:\.(?:SZ|SH|BJ))?/gi)) {
    const raw = m[0].toUpperCase();
    hints.add(raw);
    hints.add(raw.slice(0, 6));
  }
}
// ---- 以下由 duplicateGuard.js 拆出（方案 §9.7）：本技能的主体识别与 replay 比对 ----

/** 信用分析 replay 预检用的通用词（不作为主体 token）。 */
const REPLAY_SUBJECT_STOPWORDS = new Set([
  "分析",
  "信用",
  "报告",
  "资质",
  "风险",
  "公司",
  "集团",
  "股份",
  "有限",
  "信用报告",
  "分析报告",
  "信用分析报告",
  "给我一份",
  "给我做一份",
  "帮我做一份",
  "帮我分析",
  "分析一下",
  "的",
  "了",
  "做",
  "给",
  "帮",
  "看",
  "出",
  "一份",
  "下",
  "重点",
  "关注",
]);

/**
 * 从 prompt 提取可用于 replay 判定的主体 token（公司名片段 / 证券代码）。
 * @param {string} text normalized prompt
 * @returns {Set<string>}
 */
function extractReplaySubjectTokens(text) {
  const tokens = new Set();
  for (const m of String(text).matchAll(/\d{6}(?:\.(?:SZ|SH|BJ))?/gi)) {
    tokens.add(m[0].toUpperCase());
    tokens.add(m[0].slice(0, 6));
  }
  for (const m of String(text).matchAll(/[\u4e00-\u9fff]{4,16}/g)) {
    const seg = m[0];
    if (REPLAY_SUBJECT_STOPWORDS.has(seg)) continue;
    tokens.add(seg);
    if (seg.length >= 5) {
      for (let i = 0; i <= seg.length - 4; i++) {
        const sub = seg.slice(i, i + 4);
        if (!REPLAY_SUBJECT_STOPWORDS.has(sub)) tokens.add(sub);
      }
    }
  }
  return tokens;
}

// 2026-08-28 修复（方案 §1.7）：本函数原为 alice-credit-analysis 的整份复制，
// 要求 prompt 字面含「信用」二字才激活主体匹配。但本包是覆盖股票 / 债券 / 基金 /
// 宏观 / 商品 / 资产配置的**总入口**，绝大多数提问不含「信用」——闸门永不打开，
// 主体匹配等于没有，artifactGuard 因此漏发「勿误读其它任务报告」的警告。
//
// 改为**领域无关**：只要 prompt 里存在可作主体的中文段或证券代码就参与主体匹配。
// 放宽的代价只是多打几条「勿读」提示（artifactGuard 的输出全是警告，不是可读路径），
// 漏警告才是真风险。
function hasSubjectMatchIntent(text) {
  const t = String(text);
  return /[\u4e00-\u9fff]{2,}/.test(t) || /\d{6}(?:\.(?:SZ|SH|BJ))?/i.test(t);
}

function isLikelyCompanyCoreName(name) {
  if (!name || name.length < 2) return false;
  if (/^[和与及]/.test(name)) return false;
  if (/和|与|及/.test(name)) return false;
  if (/^(财务|资质|健康|风险|现金流|分析|对比|报告)/.test(name)) return false;
  return true;
}

/**
 * 从信用分析 prompt 提取稳定的主体键（跨措辞 submit 锁 / 调度续接用）。
 * 返回 null 表示无法可靠提取（如对比多家公司 A/B）。
 *
 * @param {string} prompt
 * @returns {string|null}
 */
export function computeSubjectKey(prompt) {
  const normalized = normalizePromptForGuard(prompt);
  if (!normalized || !hasSubjectMatchIntent(normalized)) return null;

  // 对比多家主体的 prompt 不做主体锁（如「对比万科和保利」）
  if (/对比|比较|二者|两家|两者/.test(normalized)) return null;
  if (/(?:对比|比较).{0,24}[\u4e00-\u9fff]{2,8}和[\u4e00-\u9fff]{2,8}/.test(normalized)) return null;

  const codes = new Set();
  for (const m of normalized.matchAll(/\d{6}(?:\.(?:SZ|SH|BJ))?/gi)) {
    codes.add(m[0].slice(0, 6).toUpperCase());
  }

  const coreNames = new Set();
  for (const m of normalized.matchAll(/[\u4e00-\u9fff]{4,16}/g)) {
    const stripped = stripStopwordBorders(m[0]);
    if (stripped && isLikelyCompanyCoreName(stripped) && !REPLAY_SUBJECT_STOPWORDS.has(stripped)) {
      coreNames.add(stripped);
    }
  }

  if (codes.size === 0 && coreNames.size === 0) return null;

  const nameList = [...coreNames].sort((a, b) => b.length - a.length);
  const independentNames = nameList.filter(
    (n, i) => !nameList.some((other, j) => i !== j && (n.includes(other) || other.includes(n))),
  );
  if (independentNames.length >= 2) return null;

  // 优先用公司名（含证券代码的 prompt 通常也能 strip 出公司名）
  if (nameList.length >= 1) return `name:${nameList[0]}`;
  if (codes.size === 1) return `code:${[...codes][0]}`;
  if (codes.size >= 1) return `code:${[...codes][0]}`;
  return null;
}

/**
 * 只提取正则完整匹配的主体段（公司名连续中文段 / 证券代码），不含滑窗子串。
 * 同时，对较长段去掉前缀/后缀的停用词后提取核心主体名（如「给我一份泰山石油的信用报告」→「泰山石油」）。
 * 用于 comparePromptsForReplay 的 subject 匹配，避免 4 字滑窗片段跨不同主体误匹配。
 * @param {string} text normalized prompt
 * @returns {Set<string>}
 */
function extractReplaySubjectFullSegments(text) {
  const tokens = new Set();
  for (const m of String(text).matchAll(/\d{6}(?:\.(?:SZ|SH|BJ))?/gi)) {
    tokens.add(m[0].toUpperCase());
  }
  for (const m of String(text).matchAll(/[\u4e00-\u9fff]{4,16}/g)) {
    const seg = m[0];
    if (!REPLAY_SUBJECT_STOPWORDS.has(seg)) {
      tokens.add(seg);
    }
    // Strip leading/trailing stopword runs to extract the core subject name.
    // E.g. "给我一份泰山石油的信用报告" → "泰山石油"
    const stripped = stripStopwordBorders(seg);
    if (stripped && stripped.length >= 2 && !REPLAY_SUBJECT_STOPWORDS.has(stripped)) {
      tokens.add(stripped);
    }
  }
  return tokens;
}

/**
 * 去掉中文段首尾的停用词边界，提取核心主体名。
 * 例如：「给我一份泰山石油的信用报告」→「泰山石油」
 * @param {string} seg
 * @returns {string|null}
 */
function stripStopwordBorders(seg) {
  // Build a sorted list of stopwords by length (longest first) for greedy matching
  let remaining = seg;
  // Strip leading stopwords
  let changed = true;
  while (changed && remaining.length >= 2) {
    changed = false;
    for (const sw of SORTED_STOPWORDS_BY_LEN) {
      if (remaining.startsWith(sw)) {
        remaining = remaining.slice(sw.length);
        changed = true;
        break;
      }
    }
  }
  // Strip trailing stopwords
  changed = true;
  while (changed && remaining.length >= 2) {
    changed = false;
    for (const sw of SORTED_STOPWORDS_BY_LEN) {
      if (remaining.endsWith(sw)) {
        remaining = remaining.slice(0, remaining.length - sw.length);
        changed = true;
        break;
      }
    }
  }
  return remaining.length >= 2 ? remaining : null;
}

/** REPLAY_SUBJECT_STOPWORDS 按长度降序排列，用于贪心去前缀/后缀。 */
const SORTED_STOPWORDS_BY_LEN = [...REPLAY_SUBJECT_STOPWORDS].sort(
  (a, b) => b.length - a.length,
);

/**
 * completed 任务 replay 预检用的相似度（比 running 防护略宽，捕获「信用报告」vs「信用分析报告」等措辞差异）。
 *
 * @param {string} a normalized prompt
 * @param {string} b normalized prompt
 * @returns {{kind: string, score: number}}
 */
export function comparePromptsForReplay(a, b) {
  const direct = compareNormalizedPrompts(a, b);
  if (direct.kind !== "none") return direct;

  if (!hasSubjectMatchIntent(a) || !hasSubjectMatchIntent(b)) {
    return { kind: "none", score: direct.score };
  }

  // Only match on full subject segments (from the regex match, not sliding-window subs).
  // Sliding-window 4-char subs like "件的信用" easily appear across different prompts
  // and cause false positives (e.g. "江苏中威软件" vs "ST海华" both contain "的信用").
  // Also, a.includes(token) is a self-reference tautology (token was extracted from a),
  // so it must not be used — it caused every pair of credit-analysis prompts to match.
  const fullSegsA = extractReplaySubjectFullSegments(a);
  const fullSegsB = extractReplaySubjectFullSegments(b);
  for (const seg of fullSegsA) {
    if (seg.length < 3) continue;
    if (fullSegsB.has(seg) || b.includes(seg)) {
      return { kind: "subject", score: 0.85 };
    }
  }
  for (const seg of fullSegsB) {
    if (seg.length < 3) continue;
    if (fullSegsA.has(seg) || a.includes(seg)) {
      return { kind: "subject", score: 0.85 };
    }
  }
  return { kind: "none", score: direct.score };
}

/** 本技能不需要「补充输入」提示（features.needsUserInput=false），给个恒 false 的实现供 core 静态导入。 */
export function detectNeedsUserInput() {
  return { needsInput: false, reason: null };
}
