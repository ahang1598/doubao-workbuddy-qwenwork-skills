export default {
  "slug": "alice-financial-copilot",
  "packageType": "expert",
  "alias": "afcop",
  "skillNameZh": "WindAlice万得金融专家",
  "tagPrefix": "ALICE_FINANCIAL_COPILOT",
  "features": {
    "needsUserInput": false,
    "promptPrefix": false,
    "downloadVia": "fetch",
    "chartHtml": true,
    "attachProbeFallback": false,
    "rescanAgentResult": false
  },
  "expert": "alice-financial-copilot",
  "help": {
    "headline": "<SLUG> — 调用万得 Alice Agent「<ZH>」，覆盖信用/资产配置/个股基金/宏观期货/量化/文档生成六大领域，用户原话直接透传给服务端",
    "promptExample": "帮我做一份宁德时代的信用分析报告",
    "etaText": "2-5 分钟",
    "noWaitRoundMin": 30,
    "noWaitTotalMin": 60,
    "examples": [
      "  Set-Location \"D:\\path\\to\\<SLUG>\"; node scripts/cli.mjs --prompt \"帮我分析宁德时代的信用资质\"",
      "  node \"D:\\path\\to\\<SLUG>\\scripts\\cli.mjs\" --prompt \"帮我分析宁德时代的信用资质\"",
      "  <SLUG> -p \"帮我制定一个稳健型投资者的 SAA 基准组合\"",
      "  <SLUG> -p \"对比分析这三只基金的风险收益特征\"",
      "  <SLUG> -p \"重新分析贵州茅台\" --new",
      "  <SLUG> -p \"帮我生成贵州茅台的一页纸投资报告\" --no-wait              # 沙箱：CLI 内部自旋直到完成",
      "  <SLUG> -p \"解读一下最新的 CPI 数据\" --no-wait --once     # 脚本：单次探针",
      "  <SLUG> -p \"螺纹钢最近机构观点偏多还是偏空？\" --detach           # 后台跑，立即返回，IDE 杀终端也不影响"
    ],
    "usageHeadline": "<SLUG> — 调用万得 Alice Agent「<ZH>」，覆盖信用/资产配置/个股基金/宏观期货/量化/文档生成六大领域，用户原话直接透传给服务端",
    "etaNote": "",
    "deliverNoun": "评级",
    "reportNoun": "主体报告"
  },
  "runtime": {
    "noWaitSsePhaseTimeoutSec": 600,
    "noWaitSseIdleTimeoutSec": 120,
    "staleTaskThresholdMin": 30,
    "probeAccelTiers": [
      {
        "afterSec": 480,
        "intervalSec": 15
      },
      {
        "afterSec": 180,
        "intervalSec": 30
      },
      {
        "afterSec": 0,
        "intervalSec": 60
      }
    ]
  },
  "version": "1.1.11",
  "description": "WindAlice Financial Expert - Wind's official financial AI expert, connecting Wind market quotes, all-asset data, financial statements, research reports and financial tools. It breaks requirements down intelligently, and can query data, watch markets, analyze stocks, bonds and funds, research gold and FX, build asset allocations, and deliver research reports, strategy backtests and financial modeling - results delivered directly; routes user queries verbatim to Wind Alice Financial Copilot (A2A SSE)"
};
