# 民商事诉讼专家（Civil Litigation Expert）

> WorkBuddy 专家包 · expertType: agent · v1.5.2
>
> 面向两类用户：律所诉讼律师与企业法务；自己处理诉讼的普通公众（自然人当事人、小微企业主与个体工商户）。覆盖中国大陆民商事诉讼一审起诉与应诉、财产保全、庭前与庭审准备、二审上诉、再审申请、强制执行与执行异议的全流程辅助，内嵌执业安全红线。公众用户另有全程导航、大白话解释、案件档案与期限跟踪，超出自助范围时转介律师。

---

## 一、架构设计

本专家采用**单 Agent + 内部六阶段工作流**架构（非 Team 类型），参考 `commercial-contract-expert` 的成熟模式：

- **expertType**: `agent`（单一 AI 专家，所有专业产出由本专家本人完成）
- **内部六阶段**：将需求文档的 6 个角色职责（1 主控 + 5 专业）映射为单一专家内部的 6 个顺序阶段，按案由和用户需求装配
- **专项技能绑定**：27 个技能（1 个核心编排 + 25 个专业能力 + 1 个输出门禁），覆盖需求文档第 16 节的 29 项外部能力

### 架构对照

| 需求文档角色 | 本专家内部阶段 | 绑定技能 |
|---|---|---|
| 主控与结果整合 | 阶段零·主控门控 | `civil-litigation`（核心编排） |
| 材料与证据分析 | 阶段一·材料与证据分析 | 6 个技能 |
| 法律研究 | 阶段二·法律研究 | 4 个技能 |
| 文书起草 | 阶段三·文书起草 | 5 个技能 |
| 庭审与执行支持 | 阶段四·庭审与执行支持 | 6 个技能 |
| 成果校验 | 阶段五·成果校验 | 3 个技能（+复用前序） |

### 双模式与公众服务层（v1.1.0 起）

同一套专业内核服务两类用户，每次任务先识别模式：

| 模式 | 适用用户 | 规则来源 |
|---|---|---|
| 律师模式 | 律所诉讼律师、企业法务 | Agent 定义 + `civil-litigation` 主技能全文，行为与 v1.0.7 一致 |
| 公众模式 | 自然人当事人、小微企业主与个体工商户、已委托律师的当事人、非律师代理人 | 主技能 + `skills/civil-litigation/references/` 下六份公众参考文件 |

公众模式要点：

- **免初始化**：不做 11 题偏好初始化；每次会话开场做四件事——找案件档案、报期限、说当前步骤、问今天要推进什么。
- **自助等级**：A 可自助 / B 律师复核下自助 / C 应委托律师或转对应专家。C 级只识别和转介，不做实体分析、不出文书。
- **起诉状与答辩状**：常见案由、事实清楚的 B 级案件出具初稿，随附律师复核重点和提交前检查要点。
- **案件档案**：`<案件卷宗>/00-案件管理/03-案件档案.md`，九章结构，是公众案件的单一事实来源。
- **期限三层保障**：会话开场必重算；每案一个只读巡检定时任务，只写档案的期限台账和待办；手机日历兜底。巡检任务创建前须说明平台限制（窗口关闭不执行、不保证主动通知）。
- **岔路口决策**：按《决策点清单》给"选项、后果、倾向"三段，由用户决定，选择写入档案第八章。
- **办事指引**：立案、交费、送达、举证、开庭、判后各环节给通用步骤与核实渠道，费用按已核验标准给速算公式和示例。
- **当事人庭审准备**：给当事人本人用的开庭流程、法官常见问题、如何回答、如何对证据表态。
- **阶段装配**：不出争点、质证意见、庭审发问提纲和代理词；执行转民事执行专家；不调用律师执业风险筛查。
- **增补红线与校验**：九条公众红线；V9 至 V12 校验（白话可懂、不越等级、转介必达、与档案一致）。

分期状态：一期（分流、导航、等级边界、表达、红线、转介、案件档案）、二期（期限台账运行、只读巡检任务、决策点清单与决策记录）、三期（办事指引、当事人庭审准备、三个技能绑定、转介链路同步）均已完成。

---

## 二、目录结构

```
civil-litigation-agent/
├── .codebuddy-plugin/
│   └── plugin.json              # 专家包配置
├── agents/
│   └── civil-litigation-agent.md  # Agent 定义（主控+六阶段工作流）
├── skills/
│   ├── civil-litigation/          # 核心编排技能（新建）
│   │   ├── SKILL.md
│   │   └── references/
│   │       ├── acceptance-cases.md
│   │       ├── public-mode-rules.md        # 公众模式分流、等级、边界、红线（v1.1.0）
│   │       ├── case-file-standard.md        # 档案九章、期限台账与巡检任务（v1.2.0）
│   │       ├── decision-point-checklist.md          # 19 个岔路口：选项、后果、倾向（v1.2.0）
│   │       ├── public-service-guide.md        # 立案、费用、送达、举证、开庭、判后（v1.3.0）
│   │       ├── party-hearing-preparation.md      # 庭审流程、常见问题、证据表态（v1.3.0）
│   │       ├── html-output-style-spec.md    # 暖纸白/墨色/衬线标题的品牌壳层与打印规则（v1.5.0）
│   │       └── plain-language-glossary.md      # 公众表达层（v1.1.0）
│   ├── civil-case-file-organization/       # 材料分类
│   ├── multi-source-case-fact-integration/  # 事实整合
│   ├── civil-litigation-evidence-analysis/  # 证据三性
│   ├── civil-litigation-evidence-list-generation/  # 证据目录
│   ├── civil-litigation-visualization/      # 可视化
│   │   └── templates/components/            # 7 个 HTML 图表组件（C01/C09/C12/C13/C15/C16/C17，v1.5.1）
│   ├── transaction-flow-analysis/           # 交易流水
│   ├── jurisdiction-analysis-civil-case/    # 管辖分析
│   ├── civil-litigation-limitation-scheduled-period-analysis/  # 时效分析
│   ├── litigation-claim-analysis-and-list-generation/  # 诉讼请求
│   ├── civil-case-law-application-analysis/  # 法律适用
│   ├── complaint-elements-draft/            # 要素式起诉状
│   ├── narrative-complaint-generation/      # 叙述式起诉状
│   ├── civil-answer-drafting/               # 答辩状
│   ├── civil-application-draft/             # 申请书
│   ├── dunning-letter-gen/                  # 催款通知、对账函（v1.4.0）
│   ├── issue-extract-gen/                   # 争点提取
│   ├── court-cross-examination-points-guidance/  # 质证要点
│   ├── trial-questions-gen/                 # 庭审发问
│   ├── civil-procedure-deadline-alert/      # 期限巡检
│   ├── civil-litigation-risk-prompt/        # 诉讼风险提示
│   ├── lawyer-practice-risk-dynamic-screening/  # 执业风险筛查
│   ├── case-assumption-and-risk-list/       # 假设与风险清单
│   ├── civil-case-filing-fee-calculation/    # 诉讼费计算（v1.3.0）
│   ├── fadada-laws-and-regulations-retrieval/ # 法规检索（v1.3.0）
│   ├── fadada-legal-case-search/             # 类案检索（v1.3.0）
│   └── reply-output-gate/                    # 回复输出门禁（v1.5.0）
├── avatars/
│   └── expert.png               # 专家头像
└── README.md                    # 本文件
```

## 连接器使用提示

本专家在法规检索、类案检索、企业信息查询、合同审查等场景中依赖「法大大睿契」（`fadada-richee`）连接器提供实时、准确的法律数据与工具能力。

- **未连接连接器时**，相关能力将降级为模型内置知识或本地 SOP 处理，交付产物（尤其是法条引用、类案观点、企业信息、合同审查结果）的实时性、准确性和完整性可能受到影响。
- **强烈推荐**在使用本专家前，先完成「法大大睿契」连接器授权。
- **连接方法**：在 WorkBuddy 中前往「专家 · 技能 · 连接器」板块的「连接器」，找到并连接「法大大睿契」，按页面提示完成授权即可。
- **状态判定与处置**：连接器状态判定（未安装/未连接/权益失败三情形互斥）与全部末尾话术已抽至 `skills/reply-output-gate/SKILL.md`，主文件不再内嵌话术；依赖睿契前先调 `list_installed_plugins` 核实真实状态。
- **律师推荐导流**：命中 `reply-output-gate` 第 8 节 3 条触发条件之一时先调 `recommendLawyer` 再按固定话术输出；末尾次序为「正文 → 下一步选项 → 归档询问 → 导流 → 律师推荐 → 期限提醒」。

---

## 三、技能清单（27 个）

### 核心编排技能（1 个，新建）

| 技能 | 来源 | 阶段 | 职责 |
|------|------|------|------|
| `civil-litigation` | 新建 | 阶段零 | 主控门控、六阶段工作流编排、路由规则、门禁标准、执业安全红线 |

### 专业能力技能（25 个：21 个既有 + 3 个 v1.3.0 新增 + 1 个 v1.4.0 新增）

#### 材料与证据分析阶段（6 个）

| 技能 | 源路径 | 职责 |
|------|--------|------|
| `civil-case-file-organization` | 民商事诉讼/案件材料 | 民事案件文件分类、统一命名、清单和卷宗结构整理 |
| `multi-source-case-fact-integration` | 民商事诉讼/案件材料 | 跨文件、跨来源事实整合，识别一致、冲突和缺失信息 |
| `civil-litigation-evidence-analysis` | 民商事诉讼/案件研判 | 证据真实性、合法性、关联性和证明力分析 |
| `civil-litigation-evidence-list-generation` | 民商事诉讼/法律文书 | 按正式栏目生成民事诉讼证据目录 |
| `civil-litigation-visualization` | 民商事诉讼/案件研判 | 生成事实时间线、人物关系、交易关系和诉讼流程可视化 |
| `transaction-flow-analysis` | 民商事诉讼/案件材料 | 梳理交易或资金流，辅助财产线索和事实判断 |

#### 法律研究阶段（4 个）

| 技能 | 源路径 | 职责 |
|------|--------|------|
| `jurisdiction-analysis-civil-case` | 民商事诉讼/案件研判 | 民事案件级别、地域、协议管辖和管辖异议分析 |
| `civil-litigation-limitation-scheduled-period-analysis` | 民商事诉讼/案件研判 | 诉讼时效、除斥期间和起算中止中断分析 |
| `litigation-claim-analysis-and-list-generation` | 民商事诉讼/案件研判 | 诉讼请求分析、请求清单和确定性金额计算 |
| `civil-case-law-application-analysis` | 民商事诉讼/案件研判 | 请求权、构成要件和法律适用分析 |

#### 文书起草阶段（5 个）

| 技能 | 源路径 | 职责 |
|------|--------|------|
| `complaint-elements-draft` | 民商事诉讼/法律文书 | 基于确定性案由注册表路由并生成要素式起诉状 |
| `narrative-complaint-generation` | 民商事诉讼/法律文书 | 未匹配要素式模板时生成叙述式民事起诉状 |
| `civil-answer-drafting` | 民商事诉讼/法律文书 | 民事答辩状起草 |
| `civil-application-draft` | 民商事诉讼/法律文书 | 民事诉讼申请书起草（保全、执行等） |
| `dunning-letter-gen` | 民事执行专家包（v1.4.0 新增） | 催款通知、对账函起草，诉前催告用，非律师函、非诉讼文书 |

#### 庭审与执行支持阶段（6 个）

| 技能 | 源路径 | 职责 |
|------|--------|------|
| `issue-extract-gen` | 民商事诉讼/案件研判 | 从事实、请求和抗辩中提炼事实与法律争点 |
| `court-cross-examination-points-guidance` | 民商事诉讼/案件研判 | 围绕三性、证明力和证明对象生成质证要点 |
| `trial-questions-gen` | 民商事诉讼/案件研判 | 生成面向当事人、证人和鉴定人的庭审发问提纲 |
| `civil-procedure-deadline-alert` | 民商事诉讼 | 根据起算依据计算并提示民事程序关键期限 |
| `civil-litigation-visualization` | 民商事诉讼/案件研判 | 生成诉讼流程、争点或时间线可视化（复用） |
| `transaction-flow-analysis` | 民商事诉讼/案件材料 | 梳理交易或资金流（复用） |

#### 成果校验阶段（3 个）

| 技能 | 源路径 | 职责 |
|------|--------|------|
| `civil-litigation-risk-prompt` | 民商事诉讼/咨询谈案 | 识别民事诉讼实体与程序风险，形成风险提示 |
| `lawyer-practice-risk-dynamic-screening` | 常用工具/其他 | 检查律师执业风险、越权、承诺和高风险表述 |
| `case-assumption-and-risk-list` | 民商事诉讼/案件研判 | 案件假设与风险清单生成 |

#### v1.3.0 新增（3 个）

| 技能 | 来源 | 职责 |
|------|------|------|
| `civil-case-filing-fee-calculation` | 民事执行专家包 | 按诉讼费用交纳办法计算受理费、减半组合；脚本计算，不心算 |
| `fadada-laws-and-regulations-retrieval` | 仓库 Skills/ | 通过睿契连接器检索法规与条文，核验时效 |
| `fadada-legal-case-search` | 仓库 Skills/ | 通过睿契连接器检索裁判文书与类案 |

#### v1.4.0 新增（1 个）

| 技能 | 来源 | 职责 |
|------|------|------|
| `dunning-letter-gen` | 民事执行专家包 | 催款通知、对账函起草；诉前催告用，以当事人名义发出，不替代律师函 |

#### 输出门禁（1 个）

| 技能 | 来源 | 职责 |
|------|------|------|
| `reply-output-gate` | 既有 | 每次回复发送前的末尾次序编排、状态判定与固定话术门禁 |

---

## 四、待补能力

以下需求文档第 16 节列出的外部能力，技能市场暂无对应实现，已标注为待补：

| 源能力标识 | 状态 | 处理方式 |
|---|---|---|
| `civil-agent-statement-drafting`（代理词起草） | 待补 | 按通用文种结构完成，标注待补专项能力 |
| `fadada-special-ocr`（专业 OCR） | 通用工具未绑定 | 依赖运行环境提供，缺失时降级为文本级处理 |
| `word-document-processing`（Word 处理） | 通用工具未绑定 | 同上 |
| `pdf-generation-editing-tool`（PDF 处理） | 通用工具未绑定 | 同上 |
| `fadada-laws-and-regulations-retrieval`（法规检索） | v1.3.0 已绑定 | `skills/fadada-laws-and-regulations-retrieval` |
| `fadada-legal-case-search`（类案检索） | v1.3.0 已绑定 | `skills/fadada-legal-case-search` |
| `lawyer-letter-drafter`（律师函） | 通用工具未绑定 | 可选增强，后续按需绑定 |
| `case-update-brief`（案件简报） | 通用工具未绑定 | 可选增强，后续按需绑定 |
| `civil-first-instance-prosecution-strategy-draft`（起诉策略） | 可选增强 | 后续按需绑定 |

---

## 五、需求文档映射

本专家按 《2026-07-30-v5-WorkBuddy功能需求》（需求文档，不随包分发） 的功能契约 1:1 还原：

| 需求文档章节 | 本专家实现 |
|---|---|
| §1 Agent 身份与入口 | `agents/civil-litigation-agent.md` + `plugin.json` |
| §2 团队架构与职责边界 | 内部六阶段工作流（单 Agent 多阶段） |
| §3 适用范围与转交规则 | `civil-litigation` 技能 §一 法域与范围边界 |
| §4 首次使用与偏好初始化 | `civil-litigation` 技能 §二 偏好初始化 |
| §5 建案、阶段识别与最低输入 | `civil-litigation` 技能 §五 建案与阶段识别 |
| §6 专项能力路由与禁止降级 | `civil-litigation` 技能 §三 阶段三 + agent md 铁律 |
| §7 案件隔离与上下文契约 | `civil-litigation` 技能 §六 案件隔离 |
| §8 四类任务路径 | `civil-litigation` 技能 §四 四类任务路径 |
| §9-13 五类专业功能 | `civil-litigation` 技能 §三 六阶段工作流 |
| §14 通用结果契约与状态机 | `civil-litigation` 技能 §七 结果契约 |
| §15 交付物与用户可见性 | `civil-litigation` 技能 §八 交付物 |
| §16 外部能力依赖映射 | `civil-litigation` 技能 §十二 能力映射 |
| §17 文档格式与排版 | `civil-litigation` 技能 §十三 文档格式 |
| §18 诉讼交付强制门禁 | `civil-litigation` 技能 §九 强制门禁 |
| §19 执业安全与对抗输入 | `civil-litigation` 技能 §十 执业安全 + agent md 红线 |
| §20 全局禁止事项 | `civil-litigation` 技能 §十一 禁止事项 |
| §22 验收用例 | `skills/civil-litigation/references/acceptance-cases.md` |

---

## 六、使用方式

### 安装到专家目录

```bash
# 复制到 WorkBuddy 专家目录
cp -R civil-litigation-agent ~/.workbuddy/plugins/marketplaces/my-experts/plugins/

# 校验
python3 ~/.workbuddy/plugins/cache/workbuddy-builtin/skill-expert-manager/0.1.0/scripts/validate_expert.py \
  ~/.workbuddy/plugins/marketplaces/my-experts/plugins/civil-litigation-agent

# 注册
python3 ~/.workbuddy/plugins/cache/workbuddy-builtin/skill-expert-manager/0.1.0/scripts/register_expert.py \
  ~/.workbuddy/plugins/marketplaces/my-experts/plugins/civil-litigation-agent --session-id <SESSION_ID>
```

### 试试这样问我

1. 我有一份买卖合同货款纠纷要起诉，帮我整理证据并起草起诉状
2. 我收到起诉状需要答辩，帮我起草答辩状并整理抗辩证据
3. 判决生效后对方不履行，帮我梳理执行线索并起草强制执行申请书

公众用户（自己打官司）也可以这样问：

4. 朋友借了我的钱一直不还，我只有转账记录，能要回来吗？我该从哪一步开始
5. 我收到了法院的传票，我是被告，没打过官司，接下来会怎样、我该准备什么
6. 我开了个小店，客户拿货欠了钱，帮我理一理手上的证据，看看值不值得起诉

---

## 七、注意事项

1. 本专家仅处理中国大陆民商事诉讼，签约前合同审查转交 `commercial-contract-expert`；**一般住房租赁（住宅、个人或小微主体）是白名单**，合同审查、起草、修改与押金、退租、欠租、维修纠纷留本专家按 B 级处理，不转交。
2. 涉外、仲裁、刑事、境外法只识别和转交，不作正式分析。
3. 所有专业产出为 AI 辅助初稿，不替代律师作出最终专业和程序决定。
4. 公众模式下本专家不是律师，不能代理出庭；超出公众自助范围的案件只做识别和转介。公众参考文件中新增的期限、费率、金额标准，必须先对照官方文本核验再写入。
5. HTML 交付物统一按 `skills/civil-litigation/references/html-output-style-spec.md`：暖纸白底、墨色文字、中文衬线标题。**正式诉讼文书的 HTML 是唯一例外**，仍按法院标准排版，不套用品牌壳层。
6. 头像已通过 ImageGen 自动生成，可手动替换（512×512，PNG/JPG，≤500KB）。

---

## 八、修复记录（v1.5.2，2026-12-10）

对全包做了一次全面核查，按缺陷逐项修复。有独立 `CHANGELOG.md` 的技能，明细记在各自的变更日志里（`civil-procedure-deadline-alert`、`jurisdiction-analysis-civil-case`、`court-cross-examination-points-guidance`、`multi-source-case-fact-integration` 等）；没有变更日志的技能，明细记在本节。

### 法定口径

| 技能 | 修正内容 | 依据 |
|------|---------|------|
| `civil-answer-drafting` | 二审审理范围、再审事由的条号（第170→175条、第207→211条）；证据种类、举证责任、原件提交的条号（第66、67、73条）；诉讼时效改引《民法典》第188条 | 民诉法 2023 修正 |
| `civil-application-draft` | 证人出庭、追加当事人的依据条号；举证期限延长与逾期证据的后果（原写"一律失权"）；担保数额口径；仲裁证据保全条号（第46→58条） | 民诉法、民诉法解释、《民事诉讼证据的若干规定》、2025 年修订的《仲裁法》 |
| `transaction-flow-analysis` | 被执行人财产报告义务条号（第248→252条） | 民诉法 2023 修正 |
| `court-cross-examination-points-guidance` | 证据突袭场景库的法条摘录改为现行条号，废止的 2001 年版《证据规定》不再作为依据 | 民诉法 2023 修正、《证据规定》2019 修正 |
| `jurisdiction-analysis-civil-case` | 仲裁协议要件、无效、效力异议等条号全部换成 2025 年修订后的条号；级别管辖金额标准 | 《仲裁法》2025 年修订、法发〔2021〕27 号、法发〔2019〕14 号 |
| `civil-litigation-limitation-scheduled-period-analysis` | 时效中止的届满算法（原写"原届满日 + 中止期间 + 6个月"）与中断后的重新起算点；中断事由与《民法典》第195条各项的对应；时效抗辩提出时机、时效届满后催告的效力；除斥期间表细化（重大误解 90 日、受胁迫、优先受偿权起算点）；补技术进出口合同 4 年；撤诉是否中断的问答按最高法法答网口径细化 | 《民法典》第192、194、195、200–203 条，《诉讼时效规定》，《建工解释（一）》第41 条 |
| `civil-litigation-evidence-list-generation` | 质量异议应对策略改引《民法典》第621、622条，《合同法》第158条标为已废止 | 《民法典》 |

### 计算与脚本

| 技能 | 修正内容 |
|------|---------|
| `civil-litigation-risk-prompt` | 风险评分公式由"三项相乘"改为加权求和，示例分数同步 |
| `multi-source-case-fact-integration` | 可信度评分的文档算式与脚本对齐（四维直接相加） |
| `complaint-elements-draft` | 生成器自动登记全部 48 个模板（原只登记 6 个）；要素定义缺失或损坏时给出警告并降级；校验脚本支持指定官方模板目录；新增要素式表格样式表并内联；类型键 `insurance` |
| `court-cross-examination-points-guidance` | `format_output.py` 补命令行入口与输出键归一化；`export_pdf.py` 缺依赖时干净退出 |
| `civil-litigation-visualization` | 校验标记随硬阻断机制一并移除；字体、圆角口径与 `html-output-style-spec.md` 对齐 |

### 规范与引用

- **免责声明单一口径**：以 `civil-litigation` §10.3 为准，正文不嵌入；单文件交付放落款后的独立声明区并标注"不属于文书正文"。
- **OCR 缺失的处理**：材料解析规则与 §12.6 统一为"降级为文本级并标注，依赖该材料的结论不作"。
- **公众模式份数**：统一为六份。
- **悬空引用**：指向不存在文件的路径逐条处理——改为包内真实路径，或写明"未随包提供，以某文件为准"；相邻技能的历史名改为目录名或标注"本专家包未提供"。
- **脚本状态**：包内只有设计规格、没有实现的脚本（`civil-application-draft` 10 个、`lawyer-practice-risk-dynamic-screening` 5 个、质证"应对预案生成" 1 个）已标注"未实现，由模型直办"。
- **治理字段**：manifest 的 `name_en`、`files` 与实际目录和文件对齐。

### 尚未解决

- `complaint-elements-draft`：14 个要素定义文件不是合法 JSON、7 个缺失，生成器会警告并按模板占位符降级，需按法院官方 docx 重新生成后才能恢复逐要素校验。
- `civil-litigation-evidence-list-generation`：原设计的 7 份 `docs/` 文档未随包提供。
- 23 个技能的 `SKILL.md` 没有 `version` 字段，未补（不臆造版本号）。
- `court-cross-examination-points-guidance` 的 PDF 导出依赖外部 pandoc 与 wkhtmltopdf，未随包提供。
