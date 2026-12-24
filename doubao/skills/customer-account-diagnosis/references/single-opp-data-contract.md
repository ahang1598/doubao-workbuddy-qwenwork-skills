# 单商机专项诊断 DATA 契约与生成步骤

> customer-account-diagnosis 技能参考文档。由 SKILL.md §16 按需引用：生成单商机诊断数据 `data.js` 时，按本文档契约填充。
> 对应模板：`assets/single-opportunity-diagnosis.template.html`（模板内置 `TEMPLATE_VERSION` 与完整性自检：缺失 `meta/summary/customer/oppDetail/bant/timeline/risks/actions/audit` 任一键时页面顶部显示红色「数据完整性警告」横幅，页脚显示「模板 vX」）。

## 1. DATA 数据契约

替换 `const DATA` 时按以下顶层键填充（缺省用 `[]` / `""` / `null`，不得删除键）：

| 键 | 类型 | 含义与生成规则 |
|---|---|---|
| `meta` | obj | `{title, sub, scopeLabel}` 报告标题、副标题（含来源 / 生成时间）、范围徽标 |
| `cards` | arr | 顶部 5 张卡片：`{label, value, sub, color?}`，`color` ∈ green/amber/red/blue；如阶段 / 金额 / 产品数 / 跟进数 / 计划数 |
| `summary` | obj | `{title, narrative, statusColor?, prioColor?, kvs:[{k, v, color?}]}` 执行摘要与状态卡 |
| `customer` | obj | `{title, items:[{k, v}], needs?, note?}` 客户画像键值对；`needs` 为可选字符串，渲染为蓝色「客户需求」卡片（模板已支持，仅当提供时显示，内容从需求洞察跟进提炼，可用 `\n` 分行） |
| `oppDetail` | obj | `{title, rows:[{name, spec, price, qty, subtotal}], total?, note?, warn?:{title, text}}` 商机产品明细与金额口径核对 |
| `bant` | obj | `{title, items:[{k, v, pct, note}], totalText?}` 四项各 25 分，`pct` 为进度条百分比 |
| `timeline` | obj | `{title, items:[{date, text}], warn?:{title, text}}` 跟进脉络，`text` 支持 `\n` 换行 |
| `risks` | obj | `{title?, confirmed:[...], verify:[...]}` 已确认事实 / 待核实事项 |
| `actions` | obj | `{title?, rows:[{p, action, target, script, judge, due}]}` 行动计划，`script` 为可复制话术 |
| `audit` | arr | 数据审计 `<li>` 文本列表（要求同 references/opp-data-contract.md §4） |

## 2. 生成规则

- 金额统一换算为"万"并在卡片 / 备注注明；币种 CNY。
- `oppDetail.rows` 必须来自氚云真实产品明细子表（经 `h3yun_get_bizobject` 内联取回，见 SKILL.md §16.1），每行 `{name, spec, price, qty, subtotal}` 对应子表一行的产品名称 / 规格型号 / 销售单价 / 销售数量 / 小计；**不得用「待报价/待定」占位**。`total` 与主表预计金额核对，一致则标注自洽，不一致则给出差异说明。
- `bant` 四项按证据打分（各 25 分），证据不足给低分并在 `note` 注明"待核实"；合计 100。
- `risks.confirmed` / `risks.verify` 遵循证据分级（见 references/diagnosis-rubric.md §1），不把缺失当负面事实。
- `actions.script` 必须含具体对象称呼、动作与下一步时间点，禁用"加强沟通"类泛化表达。
- 字符串值内的双引号转义为 `\"` 或改用中文引号「」，避免破坏 JS 对象导致页面空白。

## 3. 生成步骤（推荐 render.js 生成器）

1. 将真实诊断数据写成 `data.js`（以 `module.exports = { ... };` 结尾的对象字面量，保留第 1 节顶层键，字符串值内双引号转义为 `\"` 或改用中文引号「」）；
2. 执行 `node scripts/render.js assets/single-opportunity-diagnosis.template.html data.js outputs/single-opportunity-diagnosis-{客户名}-{商机名}-{YYYYMMDD-HHmm}.html` 生成 HTML（脚本整体替换模板 `const DATA` 块，样式/脚本原样保留）；
3. 校验：渲染后各区块非空、无「数据完整性警告」横幅。可用 Node 模拟渲染自检：
   `node -e "const fs=require('fs'),vm=require('vm');const s=fs.readFileSync(process.argv[1],'utf8');const sm=s.match(/<script>([\s\S]*?)<\/script>/);let cap='';const sb={document:{getElementById:()=>({_h:'',style:{},set innerHTML(v){cap=v;this._h=v},get innerHTML(){return cap},title:'',insertAdjacentHTML(){},appendChild(){}}),querySelector:()=>({_h:'',style:{},innerHTML:'',insertAdjacentHTML(){},appendChild(){}}),title:''},console};vm.runInNewContext(sm[1],sb);console.log('OK len',cap.length,'警告:',cap.includes('数据完整性警告'))" <文件>`
4. 报告页脚自动显示「模板 vX」，无需手工标注。

## 4. 单商机输出物覆盖范围

执行摘要（状态 / 优先级 / 最重要一步 / 风险总评）、客户画像、商机明细（产品明细表 + 金额口径核对 + 关键日期）、BANT 评估、跟进脉络时间线（含断点预警）、关键风险与数据矛盾（已确认事实 / 待核实事项）、行动计划（优先级 / 动作 / 对象 / 话术 / 成功判据 / 截止）、数据审计说明。
