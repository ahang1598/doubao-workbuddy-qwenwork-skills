---
name: de-ai-novel
description: "长篇网文修订方法库：先定大纲人设爽点节奏，再清掉 AI 写作痕迹、补齐因果链。触发词：批注一下／逐句挑AI腔／这段读着假／画面好但看不进去／逻辑断了／不代入／信息增量／虚对白／章末钩子／压还是放／版本化修订。"
display_name: "小说修订"
display_name_en: "Novel Revision"
description_zh: "长篇网文方法库：先定题材大纲人设爽点节奏，再识别并清除 AI 写作痕迹，按版本化流程持续修订。"
description_en: "Novel toolkit: locks genre, outline, cast, sweet spots and pacing up front; detects and removes AI writing tells; revises through versioned loops."
version: "4.3.1"
visibility: "public"
---

# de-ai-novel｜去 AI 味小说修订方法库

> 作者体系总纲：**AI 味 = 太工整、太定性、太旁白、缺现场。**
> 对策一句话：**让读者看见现场，自己走到结论；让每句对白都推得动主线，否则就是虚的。**

> **总纲第二句（2026-11-05 立 · 2026-11-22 修）：代入感的主干是推演，感官是承载推演的血肉。**
> 「自己走到结论」的前提是**路铺好了**——因在前、果在后、每一步读者能接上。
> 因果是骨架，画面是血肉：没有骨架，画面立不住；没有血肉，骨架是干架子。
> 故判序固定：**先清因果债（`references/causality-chain.md`），再把画面填进因果撑起的框架（`references/camera-and-attention.md`、`references/narrative-craft.md`）。**
> 感官配额是**区间**不是下限，因果链是**底线**不是加分项；**债清之后画面照常写，不是让画面让路到消失。**
>
> **读数纪律（2026-11-05）**：本包脚本里的密度刻度（感官触点、因果连词）**未过读数准入**——只可事后看趋势，**不得作改动依据、不得进否决项**。

## 五层方法体系（动手顺序 = 层级顺序）

| 层 | 管什么 | 落点 |
|---|---|---|
| **立项设计层（新）** | **从零起稿的四件**：四级大纲（L1 一句话 → L4 场景）＋ 九列细纲表 ＋ **人物卡四件套** ＋ **爽点设计端**（八类型库／三要素／三铁／递进三轴）＋ **章节节奏**（三层单元／单章五格／压放周期）。**设计端写之前用，验收端写之后用，两套判据不许混** | `references/outline-build.md`、`references/character-design.md`、`references/sweetpoint-design.md`、`references/chapter-pacing.md` + `scripts/outline_lint.py` |
| 风格层 | 28 条文风特征官方正本（表演化/直给/口语糙话/去定性20全族/主观感受/听觉友好/属性介绍腔禁等，各带正反例+冲突裁决） | `references/style-layer-27.md` |
| 前置卡层 | 10 节写作前置卡官方正本（主观感受/听觉友好/对白/描写禁令/硬规则/逻辑信息差/章末钩子/对白三律/详略量化/**§9.1 五维增量判定（注水筛查）**/修订循环） | `references/generation-card-10.md` |
| **生成层（新）** | **全章生成链**（读四表+合规闸 → 定章纲 → 逐场景生成 → 生成后自扫 → 出全章+结果卡）＋ **生成类 5 栏卡** ＋ 简化流程四条 | `references/chapter-generation.md` |
| **合规层（新）** | **生成链前置合规闸**：七类红线判定表 ＋ **三级处置（L1 提示 / L2 替换 / L3 拒生成）** ＋ 擦边三口诀 ＋ **AI 协作合规（分级式）** | `references/content-compliance-gate.md` + `references/collab-compliance.md` + `scripts/scan_compliance.py` |
| 识别层 | **三层**：词面硬指标（五大指标+grep 总表）→ 语义（九类速查 + **语义总表 C01-C27**）→ **统计信号（风格画像：句长CV/Burstiness/STTR-sd/段落CV/对话占比）** + 语境豁免**四分类** + 教训反哺；另含**禁用三轴并排 / 受保护项四类（防误删）** | `references/detection-rules.md` + `references/ai-taste-19.md` + `references/banned-list.md` + `references/style-fingerprint-stats.md` + `scripts/scan_hard_indicators.py` |
| **叙述层（细分）** | 描写三性（可观察性/素材性/唯一性）· 五感 · 生理反应链 · 规则演出化 · 世界观定性 · **C类↔专项映射表** · **按场景取词的动词表（13 组 + 动词精度三档）** | `references/narrative-craft.md` + `references/verb-lexicon.md` |
| **因果层（新·叙述层平行件）** | **因果三层（L1 事件／L2 动机／L3 情绪归因）** ＋ 因果债记账（三类触发·三件偿还·三拍期限·画面让路）＋ 读者推演链三档 ＋ 连接词三档 ＋ 误用四边界。**判序在镜头之前：债不清，不许停** | `references/causality-chain.md` |
| **叙事设计层（新）** | **设计端**（补检测端）：对话设计（主角四问/人设反差/口癖标签）· 情绪价值三层 · 名场面五拍 | `references/narrative-design-addons.md` |
| **开篇层（新）** | 前 200 字四任务 · 开局诊断六查 · 五类自杀式开局 · 黄金三章 | `references/opening-200.md` |
| **审查执行层** | 双层扫描（词面＋语义）· **段落类型触发条件总表**（对话段/独白/动作/场景/概述 一次识别全规则执行）· 问题记录格式 | `references/review-playbook.md` |
| **对白层** | 五问检测法 · **P01-P15 模式库** · 七种改写方法 · 质检清单 · 使用边界 | `references/dialogue-layer.md` |
| 主线层 | 主线锚点判别 + **L0-L5 多粒度** + 角色知识状态表 + 伏笔管理表 + **钩子矩阵轮换** + 对白信息增量量化（T1-T6/Q1-Q3/≥2判定线） + **对白五问+容器问** + 统一措辞（**四张表**） | `references/mainline-tables.md` |
| **判定轴（横切）** | **六轴**（A承接/B契约/C所指/D角色化/E规整密度含**密度区间**/F一致性）+ 判定流水线 + F1 章内一致性五类判据 | `references/six-axis.md` |
| **验收标尺（横切·新）** | E 轴正向标尺：爽点密度四级 · 伪爽点三坑 · 三档节奏控制器 | `references/sweetpoint-density.md` |

## 铁律（每次任务必守）

1. **先查后写**：改写或修订正文前，必须先对照主线层三张表——"谁知道什么"（知识状态）、"哪些伏笔该埋/该收"（伏笔表）、"这段落在主线的哪个锚点"（锚点表）。没查就写 = 失职。
2. **改完必扫**：任何修订段落交付前必须过识别层扫描，命中点**逐条判定**（违规/语境豁免/边缘），只报数字不算完成。**判定文笔前先问一句「这段的因果断没断」**（读者能不能自己算出下一步）——因果断了先按第 11 条还债，再判文笔命中；顺序反了会把该留的因果当论证句式删掉。**密度读数（感官触点、因果连词）只作趋势参考，不作改动依据**（见总纲「读数纪律」）。
3. **对白先打分**：涉及对白的改写/修订，先按信息增量量化表打分；<2 分 = 虚对白，禁止原样保留。
4. **章末禁升华**：章节收尾必须落在"钩子/事件/悬念"上，禁止落在"哲理升华/总结感慨"上。
5. **每轮沉淀（回灌闭环）**：任务结束时产出教训沉淀卡。闭环是**命中 → 回改 → 回流前置卡禁用清单**——不只是记进台账，必须让下一轮**动笔前**就能看到这条禁令（写进 references 或 `user_rules.json`），否则同一教训会反复犯。
6. **版本化**：修订一律产出新版本（`_vN`）并说明变更，旧稿归档，禁止原地覆盖。
7. **不虚构资产**：凡骨架中【待作者补全】的槽位，执行时按通用最优处理并明确告知作者此处待补，不得假装成作者定稿规则。（风格层 28 条 / 10 节前置卡 / T1-T6 判定线均已为官方正本，仅剩项目专属数据由作者会话提供）
8. **按六轴判，F 最后单独过**：判定顺序 **B 契约定盘 → D 谁在说 / C 说什么 → A 怎么接 → E 量化佐证 → F 一致性**。B 不先定语域，后面全在错语域上判（不先定语域，人类样本会被系统性误判）；F 一致性不属于文风，改文风改不掉，须单独过，且 F 轴命中（硬伤）**优先级高于任何文风问题**。判据见 `six-axis.md`。
9. **对外只交卡（M0）**：**用户相关的一切进展必须可见，我自己的内务一律不可见。** 任何对外输出先过七栏卡（见 `references/delivery-card.md`），判定表/统计信号/教训卡**只当底稿原料，一个字都不进交付**。三条硬要求：**阶段必须标**（没动笔填 0）／**待裁定项必须带默认动作**（无默认＝阻塞项）／**累积口径不许混**。**可藏的是诊断依据，不是改法**——作者追问"这句为什么这么改"必须能答。
10. **新规则先验方向性**：**新增词面规则前，必须先在 ≥1 组 AI + ≥1 组人类样本上验证方向性**——AI 用得比人类还少的规则禁止入库为 block。
11. **先清因果债，再补画面（2026-11-05 立 · 2026-11-22 修）**：任何段落交付前先过 `references/causality-chain.md` 第三节——**反常／结果先行／新规则出场**三类触发是否都已偿还（三拍内，或登记跨章台账）；**债务未偿时，先还债、画面排后**——不是不写画面，是先把读者「为什么」交代清，再把画面填在停顿处。同时过第四节「每章三问」（最大反常的因说清了吗／每个主动选择前文给过理由吗／读者能自己推出「接下来大概会怎样但不确定」吗）。**判序固定：因果债 → 镜头取舍 → 描写三性。** 因果是底线、先立住；画面是质感、跟上——**两头都要，不是拿画面换因果**。

## 对外交付纪律 · 消费声明（对话标准 M0–M21 条目）

> 本技能**采用** M0–M21 通用对话标准。与交付相关的四条如下，细则见 `references/delivery-card.md`。
>
> **两套 M 编号不相通（2026-11-05 标注）**：本节 M0–M21 是**对话标准**编号（沿用通用对话标准）。**写作模块另有 M 编号**，其中 **M14 ＝ 代入骨检**（骨架四骨／代价／认知同步／惯性），与本节 M14 无关。凡正文提到「M14」，判语境：谈交付话术＝对话标准；谈骨架与因果＝写作模块。

| 条目 | 内容 | 本包落点 |
|---|---|---|
| **M0** | 用户相关的一切进展必须可见，我自己的内务一律不可见 | 最高判据；`delivery-card.md` 第一节 |
| **M7** | 不外露内部（包内文件／版本号／工作日志／内部台账／自我维护） | 红线清单；`delivery-card.md` 第三节 |
| **M12** | 里程碑必须有全貌（进度写 N/M、累积卡、不出现轮次计数） | 7 栏卡字段与顺序；`delivery-card.md` 第二节 |
| **M13** | 交付命名与话术：不报内部自查、不用内部黑话命名交付物 | 红线清单；`delivery-card.md` 第三节 |

## 标准执行流程

> **两条链，先判走哪条**：作者给"想法/大纲/要他写" → **生成链**（第 0-G 步）；作者给"写好的正文" → **诊断链**（第 1-7 步）。判据底座同一套，只有输出形态不同。

**生成链（生成类任务 · 见 `references/chapter-generation.md`）**

0-G. **读四表 + 合规闸自检**：缺表按惯例先填一版（正文逐处标【可改】，作者确认前不称已定）；按 `content-compliance-gate.md` 定本章合规预案。
1-G. **定章纲**：场景清单（每场景改变什么 / 类型 / 章末钩子 / 合规风险点）。
2-G. **逐场景生成**：按 `generation-card-10.md` 逐节写；**每段就地过合规**（`scan_compliance.py`，命中按 L1/L2/L3 处置，处理完继续写）。
3-G. **生成后自扫**：硬指标 + F1 一致性 + 合规终扫（L3 须 0 条）。
4-G. **出全章 + 生成类 5 栏卡**（范围/依据/已生成/已规避/下一步）。

**诊断链（作者给现成正文）**

1. **读设定**：向作者索要或新建四张表（主线总纲与锚点/知识状态/伏笔/对白增量标准）；无表则先建表再动笔。
2. **带卡修订**：打开 `generation-card-10.md`，逐节自检后改写/修订。
3. **跑扫描**：`python scripts/scan_hard_indicators.py <正文文件或 --text "..."`，得到命中清单（**传片段时加 `--excerpt`，或依赖末句无句末标点的自动识别，跳过章末双检**）；**F1 章内一致性候选**（相邻重复/数量矛盾/定指无铺垫/状态对撞）另跑 `python scripts/scan_consistency.py <正文文件或 --text "..."`——F1 脚本只出【候选+行号】，判定仍按六轴 F1-x 判据人工终判。
4. **逐条判定（按六轴）**：**B 契约定盘**（先定语域）→ D 谁在说 / C 说什么 → A 怎么接 → E 量化佐证 → 对照 `style-layer-27.md` 与 `detection-rules.md` 给出判定表（违规/豁免/边缘 + **性质** + 改法）。豁免按**四分类**过（引号内对话 / 独立独白 / 作者明示 / **同段兑现**）；**性质列**分 `AI味`（强制改）/ `风格差异`（人类合法但非本作者文风，只提示不强制改）/ `边缘`。F 轴命中须在"命中项"列标 `F1-x`。
5. **因果核查 + 注水筛查 + 主线核查 + F1 章内一致性**：**先按 `causality-chain.md` §三/§四 过因果债与推演三问**（这一步排在注水之前——因果缺失的段落常被误判成「水」，其实只是债没还，删了就更读不懂）；再按 `generation-card-10.md` §9.1 对每场景/整章过**五维增量判定**（四法筛选 → 五维复核 → 误杀保护区三章尺度终审；水=删、稀释=压缩、伪钩子/复述/流水账等按 §9.1.3 处置）；再按 `sweetpoint-density.md` 对 E 轴过**密度区间**（过疏＝无兑现 / 过密＝稀释）；再对照锚点表与知识状态表、伏笔表做三项核对；再按 `six-axis.md` 的 F1-1~F1-5 过一遍章内一致性（相邻重复 / 数量属性 / 实体铺垫 / 时序因果 / 状态与视角）。
6. **输出（对外只交卡）**：**改好的版本（整段／整章 A/B/C）＋ 改前改后对照** ＋ **对外结果卡**（7 栏固定，见 `references/delivery-card.md`）。**替用户干**：改法直接落到成段成章，作者只挑一版，不让他自己拼。判定表（含**性质列**）/ 对白得分 / 主线核查结论 / F1 结论 / 统计信号属**内部底稿**，作者点名才给；**内部编号、脚本名、指标阈值一律不进交付**。
7. **沉淀（内部，不交付）**：输出教训沉淀卡并实际写入规则/脚本。

## 维护协议（改动本包时必守）

> 参照作者识别层数据集 v1.3 第六节落地（2026-09-04）。本包是**自包含专家包**，故"单源/副本同步"两条不适用，替换为"三处同步 + 版本登记"。

1. **改哪里，改哪个文件**

| 想改的内容 | 改这个文件 | 改后是否需重新载入 |
|---|---|---|
| 28 条文风（风格层） | `references/style-layer-27.md` | 否 |
| 10 节前置卡 | `references/generation-card-10.md` | 否 |
| **全章生成链 / 生成类 5 栏卡** | `references/chapter-generation.md` | 否 |
| **合规闸（七类红线 / 三级处置）** | `references/content-compliance-gate.md` + `scripts/scan_compliance.py` | 否 |
| **AI 协作合规（分级式）** | `references/collab-compliance.md` | 否 |
| **开篇诊断（前 200 字 / 黄金三章）** | `references/opening-200.md` | 否 |
| **四级大纲 / 九列细纲表** | `references/outline-build.md` + `scripts/outline_lint.py` | 否 |
| **人物卡四件套（底色/功能位/弧光/关系网）** | `references/character-design.md` | 否 |
| **爽点设计端（类型库 / 三要素 / 三铁 / 递进）** | `references/sweetpoint-design.md` | 否 |
| **章节节奏（三层单元 / 单章五格 / 压放）** | `references/chapter-pacing.md` | 否 |
| **爽点密度 / 节奏控制器（E 轴正向标尺）** | `references/sweetpoint-density.md` | 否 |
| **叙事设计端（对话设计 / 情绪价值 / 名场面）** | `references/narrative-design-addons.md` | 否 |
| **风格指纹（描述层）** | `references/style-fingerprint-stats.md` | 否 |
| 检测规则 / 统计信号阈值 | `references/detection-rules.md` + `scripts/scan_hard_indicators.py` | 否 |
| 语义总表（C01-C27） | `references/ai-taste-19.md` | 否 |
| 主线表 / 钩子矩阵 / 对白五问 | `references/mainline-tables.md` | 否 |
| 叙述层描写标准（描写三性/五感/生理反应链） | `references/narrative-craft.md` | 否 |
| **因果链（三层因果/因果债/推演链）** | `references/causality-chain.md` | 否 |
| 审查执行规范（触发条件总表） | `references/review-playbook.md` | 否 |
| 对白专项（五问/P01-P15） | `references/dialogue-layer.md` | 否 |
| 禁用三轴 / 受保护项四类（识别层防误删） | `references/banned-list.md` | 否 |
| 场景动词表 / 动词精度三档（叙述层取词） | `references/verb-lexicon.md` | 否 |
| 临时的、项目专属的判定规则 | `scripts/user_rules.json` | 否（脚本自动合并） |
| 卡片文案 / 标签 / 头像 / 版本号 | `.codebuddy-plugin/plugin.json` | **是** |
| 人设 / 能力 / 工作流 | `agents/ai-tell-hunter.md` | **是** |

2. **规则更新三处同步**：新增或修改一条判定规则，必须同时落到 ① `references/` 对应文件 ② `scan_hard_indicators.py`（凡能 grep 的）③ `user_rules.json`（临时/项目专属的）。**缺一处 = 下一轮仍按旧规则写。**

3. **重新载入**（只在前表标"是"时需要）：
   改 `plugin.json` 或 `agents/` 后，需让平台重新载入本专家包，否则读到的仍是旧版；换名 / 换头像后重新载入即可。

4. **Changelog 必记**：每次结构性改动留一条版本记录（日期 / 改动 / 原因），与规则文件同批维护。

5. **调用时自检**：执行前确认 `references/` **29 份文件**（camera-and-attention / **causality-chain** / pseudo-depth-assertion / technique-index / trigger-routes / M8-momentum / ai-taste-19 / banned-list / chapter-generation / **chapter-pacing** / **character-design** / collab-compliance / content-compliance-gate / delivery-card / detection-rules / dialogue-layer / generation-card-10 / mainline-tables / narrative-craft / narrative-design-addons / opening-200 / **outline-build** / review-playbook / six-axis / style-fingerprint-stats / style-layer-27 / **sweetpoint-design** / sweetpoint-density / verb-lexicon）、`scripts/` **5 个脚本**（scan_hard_indicators / scan_consistency / scan_compliance / **outline_lint** / **cooccurrence_gate**）＋ `user_rules.json`、包根 `tools/md_exporter.py` 存在；缺失或改名时**提示作者并更新索引，不静默降级**。

6. **来源隔离红线**：本包规则一经定稿即自成一系，不与其他来源的同类规则混用、不做交叉覆盖。确需引入新来源时由作者手动发起，方向恒为**外部来源 → 本包**。允许存在差异，差异不是 bug。
7. **抓漏必转化**：**只记录不升级 = 白记**：D 线抓漏的条目必须转化为 ①D 线升级（新轴/新类/新指标）或 ②G 线回流（写进 `generation-card-10.md` 前置禁用清单），二者至少其一。

## 目录

- `references/style-layer-27.md` — 风格层：28 条文风特征官方正本（编号索引 + 各带正反例 + 冲突裁决 + 修订执行清单）
- `references/generation-card-10.md` — 前置卡层：10 节写作前置卡官方正本
- `references/chapter-generation.md` — **生成层：全章生成链正本**（生成链总顺序 / 逐环说明 / 生成 vs 诊断分工 / **生成类 5 栏卡** / 简化流程四条）
- `references/content-compliance-gate.md` — **合规层：合规闸正本**（七类红线判定表 / 生成前自检 / **三级处置 L1-L3** / 擦边三口诀）
- `references/collab-compliance.md` — **合规层：AI 协作合规（分级式）**（立场反转声明 / 生成分级 / 人工改写率 / 高危用法 / 原创证据链）
- `references/opening-200.md` — **开篇层**：前 200 字四任务 / 开局诊断六查 / 五类自杀式开局 / 黄金三章
- `references/outline-build.md` — **立项设计层**：四级大纲（L1 一句话 / L2 卷部状态栏 / L3 章级细纲 / L4 场景）/ 起稿四步 / 铺章四动作 / 自检四问 / **九列细纲表（机器可检）**
- `references/character-design.md` — **立项设计层**：人物卡四件套（底色 / 功能位 / 弧光 / 关系网）/ 主角三问 / 对手四维 / 称谓自称表 / 冗余判定
- `references/sweetpoint-design.md` — **立项设计层 · 设计端**：爽点八类库（S1-S8）/ 三要素（触发·释放·代价）/ **三铁标准** / 递进三轴（与 `sweetpoint-density.md` 分家：那份验收，本件设计）
- `references/chapter-pacing.md` — **立项设计层**：三层节奏单元 / 单章五格 / 压放周期 / 落点轮换（钩子类型枚举与 `mainline-tables.md` 同源）
- `references/sweetpoint-density.md` — **验收标尺**：爽点密度四级 / 伪爽点三坑 / 三档节奏控制器（E 轴正向标尺）
- `references/narrative-design-addons.md` — **叙事设计层（设计端）**：对话设计 / 情绪价值三层 / 名场面五拍
- `references/style-fingerprint-stats.md` — **识别层 · 风格指纹（描述层）**：句长 CV / 段落 CV / 对话占比 + 本机参考区间 + 阈值维护纪律
- `references/detection-rules.md` — 识别层：三层总览 + AI味九类 + 五大硬指标 + grep 总表 + 统计信号（**风格画像**）+ 语境豁免**四分类**（引号内对话 / 独立独白 / 作者明示 / **同段兑现**）+ 判定性质三分（AI味·风格差异·边缘）
- `references/ai-taste-19.md` — 识别层语义上位：C01-C27 总表（C01-C19 为融合基线，C20-C27 为后续扩充）+ 类目映射 + 改法五方向
- `references/banned-list.md` — **识别层 · 防误删正本**：禁用三轴并排（形态／标准答案度／复用频次）＋ **受保护项四类**（私人节拍器／市井摹状词／招牌动作／俗物喻体，不许当机器味删）＋ 瞳孔类同词两判特例与 11 条状态转写表
- `references/mainline-tables.md` — 主线层：**四张管理表** + T1-T6/Q1-Q3 + L0-L5 多粒度 + 钩子矩阵 + 对白五问 + 统一措辞
- `scripts/scan_hard_indicators.py` — 硬指标扫描脚本（引号豁免/**否定收尾族⑧上下文判定**/排比叠词/画面优先/章末双检/画面感指标**区间**/**因果指标与失衡提示**/**风格指纹五项描述**，纯 Python3）
- `scripts/scan_consistency.py` — **F1 章内一致性扫描**（v1.0：F1-1 相邻重复 / F1-2 数量矛盾 / F1-3 定指无铺垫 / F1-5 状态对撞，只出候选+行号，判定人工终判；判据正本 `six-axis.md` 第二节）
- `scripts/scan_compliance.py` — **合规闸扫描器**（生成链前置；内置规则 + `compliance_rules.json` 合并；三级处置；**有 L3 命中时 exit 3**）
- `scripts/outline_lint.py` — **细纲自检器**：九列细纲表 → 必填缺失 / 章号断档 / 钩子单调 / 节奏断档；退出码 0/1/2/3；`--max-gap` 由作者自定，**不带平台阈值**
- `scripts/cooccurrence_gate.py` — **同段共现闸**：单件高命中特征词须同段至少 N 件共现才进候选，单件只在末尾留计数；`--min` 由调用方给定，**不带平台阈值**
- `references/delivery-card.md` — **交付层：对外结果卡标准（M0 落地）**——7 栏字段与顺序 / 阶段与累积两条硬要求 / 默认动作 / M7 红线清单 / 内部底稿六项 / 自检四问
- `references/narrative-craft.md` — **叙述层正本**：5.0-5.8（含**描写三性 510 行** / 五感 / 生理反应链）+ 末节 **C类↔专项映射表**（识别层↔审查动作的桥）
- `references/verb-lexicon.md` — **叙述层 · 取词正本**：按场景取词的动词表 13 组（视线／位移／手部取放／手部精细／体态／面部／口部未出声／言语／呼吸／接触施力／思考／物件操弄／光影天气，各标高／中／罕见三档）＋ 动词精度三档
- `references/pseudo-depth-assertion.md` — **识别层**：伪深刻断言体七件拆解／两条判据／三个改写方向／三类豁免／同段共现闸
- `references/technique-index.md` — **检索层**：79 条创作技巧按五分面反查（阶段／要素／题材／症状／目标）
- `references/camera-and-attention.md` — **生成层**：镜头取舍三秒测试／读者在意六路径／十章调光五检查
- `references/causality-chain.md` — **因果层（叙述层平行件）**：画面杀逻辑的四个病灶／**因果三层（L1 事件·L2 动机·L3 情绪归因）**／因果债记账（三类触发·三件偿还·三拍期限·**画面让路**）／读者推演链三档／连接词三档／误用四边界。**判序在镜头之前**
- `references/trigger-routes.md` — **入口层**：批注一下／逐句挑AI腔／这段读着假／信息增量／虚对白／章末钩子／压还是放／版本化修订 八个说法各指一条包内可跑完的交付路径
- `references/review-playbook.md` — **审查执行正本**：双层扫描法 + 独白识别补充判据 + **段落分类触发条件总表** + 各专项审查动作 + 修辞补偿心理 + 问题记录格式规范
- `references/dialogue-layer.md` — **对白层正本**：14.0 接口三原则 / 14.1 五问检测法 / **14.2 P01-P15 模式库** / 14.3 七种改写方法 / 14.4 质检清单 / 14.5 使用边界
- `references/six-axis.md` — **判定轴（横切）正本**：六轴（A承接/B契约/C所指/D角色化/E规整密度含**密度区间**/F一致性）+ 判定流水线 + F1 章内一致性五类判据
- `tools/md_exporter.py`（包根）— Markdown 一键导出 docx/html/txt/md（纯标准库零依赖）
- 反哺机制：脚本支持 `user_rules.json` 挂载自定义规则，教训沉淀直接落地为新增条目。

## 版本记录

| 版本 | 日期 | 改动 | 原因 |
|---|---|---|---|
| **4.3.1** | 2026-11-22 | 统一「因果优先」与「画面优先」口径：总纲第二句「画面是燃料、因果是轨道」改「因果是骨架、画面是血肉」（协作不互斥）；铁律2 去密度刻度触发、改「因果断没断」定性判断；铁律11「画面可以省」改「两头都要，不是拿画面换因果」；`references/causality-chain.md` §二补 L1/L2/L3 分不清时的降级兜底；`agents/ai-tell-hunter.md` 能力6 去「画面优先」改协作口径 | 沙箱评测「低质量」：人设「画面优先」与方法库「因果优先」包内自相矛盾，模型收到两个相反指令 |
| **4.3.0** | 2026-11-21 | `references/causality-chain.md` 增 §七「概述 vs 场景的切换判据」（知道 vs 经历）；`references/narrative-craft.md` 主视角纪律后补「视角离焦的额度与触发条件」（反派内心镜头／俯瞰镜头两条合法离焦，有禁必有允）；`scripts/scan_hard_indicators.py` v3.1→v3.2（画面感指标区间化＋新增因果指标与失衡提示） | 主视角纪律只禁不允，作者无处合法离焦；概述/场景切换缺统一判据，散落三处 |
| **4.2.0** | 2026-11-05 | 新增因果层 `references/causality-chain.md`（三层因果／因果债记账／推演链三档／连接词三档）；总纲加第二句「代入感的主干是推演，不是感官」；`references/camera-and-attention.md` 前置 §〇 因果闸；`references/narrative-craft.md` 专项12 收窄至 L3（L1/L2 因果解禁）＋ 5.2 感官配额改为有条件；`references/generation-card-10.md` §9.2 细写判定拆「放慢脑子／放慢眼睛」；`references/detection-rules.md` 与扫描器画面指标由「≥4/千字」改**区间**＋新增因果指标与失衡提示；`references/trigger-routes.md` 增第九条入口；`references/technique-index.md` 增症状一行 | 画面感过强会挤掉因果：读者只看不推，代入感反而下降。原先「每段加感官」「目标≥4/千字」「论证句式全禁」三条叠加，把事件因果也当论证删了，导致读者算不出下一步 |
