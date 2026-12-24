# 法律研究证据政策

本文件规定研究证据如何进入五份过程文件、P-F-C 论证和最终报告。它只说明当前运行所需的证据归属、准入、台账结构和消费方式；字段校验、案例评分、能力探测和错误定位分别以对应的脚本或参考文档合同为准。`case-candidates.jsonl` 与 `case-research.jsonl` 的 Agent 可读结构只在 `references/case-retrieval.md`；机器校验唯一以 `scripts/case_research_contract.py` 为准，本文件不复制第二份 JSON 结构。

## 一、证据归属与读取边界

正式法条和案例检索使用主 Skill 已确认并锁定的信息源。信息源能力和范围特性以 `references/mcp-capability-profiles.md` 为唯一能力合同；`question-analysis.json.mcp_capability_probe` 保存本轮探测结果。只有已验证的基础能力绑定和范围绑定进入正式检索。

`required_capabilities`、`coverage_status`、`probes[]` 和 `search_features[]` 的字段合同由 MCP 能力探测合同定义。主 Skill 仅在调度时从这些结果投影临时绑定；能力探测结果、字段映射和范围执行方式不在本文件重复展开。确认卡前的能力探测只形成 `question-analysis.json.mcp_capability_probe`，不形成正式候选、不进行五维评分，不写入 `case-candidates.jsonl` 或 `case-research.jsonl`。

五份过程文件的职责如下：

| 文件 | 当前职责 | 主要消费者 |
|---|---|---|
| `question-analysis.json` | 保存问题分型、研究范围、Q 集合、预检索结果和能力探测结果。 | 主 Skill、问题分析和规范／案例参考文档。 |
| `case-candidates.jsonl` | 保存候选身份、取回路径、评分队列顺位和缺失材料槽；不保存裁判文书长文、五维分数或评价结论。 | 评分组、覆盖检查和执行审计。 |
| `retrieval-log.jsonl` | 以三个字段保存每个 Q 一条最终覆盖记录，不保存逐调用检索轨迹。 | 覆盖复核和任务审计。 |
| `case-research.jsonl` | 保存案例身份、C＋Q 正式评分、观点方向、可参考性、裁判状态和尾部说理。 | 案例准入、报告增强和参考案例章节。 |
| `evidence-ledger.md` | 保存规范证据、正文案例用句、P-F-C、编号映射和缺口限制。 | P-F-C 论证、报告起草、规范脚注和正文案例引用。 |

五份文件各自承担一份事实记录。候选身份、取回路径和评分队列以 `case-candidates.jsonl` 为准；案例身份、评分和尾部说理以 `case-research.jsonl` 为准；规范原文、效力和规范命题以 `evidence-ledger.md` 为准；覆盖记录不重复保存详情、评分统计或 MCP 调用轨迹，也不证明 MCP 调用的执行时序。摘要及案件信息可以直接作为五维评分依据；法院说理原文必须取自正式裁判文书“本院认为”部分。

## 核心字段组责任表

以下表是核心字段组生产、唯一事实源和消费边界的唯一责任表；其他运行合同只引用相应过程文件，不重复定义这些字段组的归属。

| 核心字段组 | 生产者 | 唯一事实源 | 消费者 |
|---|---|---|---|
| 问题强度、目标案由 | 问题分析与确认卡 | `question-analysis.json` | 确认卡、案例召回与正式评价。 |
| 能力、工具绑定 | MCP 探测 | `question-analysis.json.mcp_capability_probe` | 主 Skill 调度，以及规范／案例参考文档的临时投影。 |
| 候选身份、取回路径、评分队列 | 案例召回与基础资格筛选 | `case-candidates.jsonl` | 评分组、覆盖检查和执行审计。 |
| 案例身份、评分、说理、可参考性 | 案例材料补足与正式评分 | `case-research.jsonl` | 案例准入、排序、`CASE_QUOTE` 与参考案例章节。 |
| 规范证据、正文用句、P-F-C | 规范研究与证据组织 | `evidence-ledger.md` | 规范引用、`CASE_REF`、P-F-C 论证与报告起草。 |
| 最终引用锚点 | 增强脚本 | 最终 Markdown | 用户审阅、lint 与导出。 |

`retrieval-log.jsonl` 由 `build_coverage_check.py` 为每个 Q 追加一条最终覆盖记录，每行只允许 `question_id`、`saturation`、`limitations` 三个字段。`saturation` 只允许 `yes|limited`；正式评分低于确认强度下限时，`limitations` 必须非空并具体说明候选耗尽、来源能力或授权范围限制。正式评分和准入统计由 `case-research.jsonl` 即时派生，不写回覆盖记录。

## 二、证据准入

### 2.1 规范证据

进入台账的规范证据具有准确原文、可追溯来源、规范身份、版本和效力信息，并说明时间、地域、主体、事项范围及影响适用的冲突、过渡或例外。`quote_locator` 使用完整的规范名称、必要版本信息和条款，作为规范在报告中的定位来源。

正式规范证据的 `type` 只填写规范类别，不混入“原文”“现行有效”等资料形态或效力表述。正式规范类别为：`法律`、`行政法规`、`地方性法规`、`自治条例`、`单行条例`、`经济特区法规`、`部门规章`、`地方政府规章`、`司法解释`、`其他规范性文件`。其中，“部门规章”是法律位阶分类；效力状态单独写入 `verification_status`。只有这些类别且 `admissible=yes` 的证据，才可进入 P-F-C `evidence_ids`、规范引用映射和 `NORM_NOTE` 脚注；技术资料和权威解释资料仍按其自身类别保存为 `limited|no`，不进入上述正式消费链。

规范状态使用：

```text
现行有效
尚未生效
已修订
部分失效
已废止
已过期
待核验
```

规范研究完成核验后，方可进入 P 节点和正式报告。历史、未来或范围受限的规范按其明确用途使用。

### 2.2 案例证据

案例身份、来源、评分、裁判状态、可参考性和尾部最小充分说理单元写入 `case-research.jsonl`。`reasoning_unit` 是当前 C＋Q 所需的规则、关键事实、连接理由和结论组成的连续法院原话。通过基础资格筛选的候选先进入 `case-candidates.jsonl`；再从当前 Q 的已落盘候选中组成评分组，组内逐案判断材料充分性并评分：搜索摘要及案件信息可以直接作为评分依据；材料充分后，依次形成身份、当前 Q 五维评分、观点方向、可参考性和裁判状态；说理保存时点按案例检索参考文档执行。相同案例跨 Q 时复用案件身份和已取得材料、分别评价各 Q，随所属 Q 的评分组写入；完成一组即增量写入 `case-research.jsonl`。

具备报告资格的 C＋Q（A-high 完整说理，或 `reference_value=high|medium` 且完整说理的 B-medium）：其 `source.tool` 必须逐字匹配 `question-analysis.json.mcp_capability_probe.probes[]` 中已验证 `case_reasoning` 的实际工具；切换来源时，替换后的工具也必须先完成同一能力验证。无说理的评分记录不触发这项报告准入交叉核验，其 `source` 如实记录实际使用的评分材料来源。进入报告案例的 `quote_locator` 不得以“数据库摘要”“判决摘要”“裁判要旨”“文章概括”“编辑概述”等二手来源类型＋内容类别标示，也不得直接以摘要／要旨／介绍／概括／概述／转述作为定位类型；这些不能证明 `reasoning_unit` 是法院说理原文。原文章节定位中的叙述性“介绍”“概括”或“概述”正常使用；“本院认为”“裁判理由”“判决书第X页”等可定位法院说理原文的表述也正常使用。

`evidence-ledger.md` 的“案例正文使用”表保存同一 C＋Q 的 `body_quote` 和 `target_proposition`。`body_quote` 从该 C＋Q 的 `reasoning_unit` 中选取连续的正文关键句；正文用句和尾部说理分别由 `CASE_REF` 与 `CASE_QUOTE` 消费。正文使用 `body_quote`，尾部使用完整 `reasoning_unit`。

`status_check` 只表达报告准入风险：明确存在未审结上诉／二审，或原裁判已被改判、撤销、发回重审、再审或第三人撤销之诉改变、撤销时为 `blocked`；其他情形为 `admissible`。它不表示一审裁判已生效或终局，真实一审／二审身份仍以 `identity.procedure` 记录；已取得维持一审的二审裁判时优先引用二审裁判。

### 2.3 其他权威资料

立法说明、官方答复、制定机关释义等权威解释资料记录发布机关、文件身份、日期、原文和用途，用于引导解释论证和定位正式法源。当前没有独立、确定性的权威资料引用映射；因此这类资料保持 `admissible=limited|no`，不进入 P-F-C `evidence_ids`。正式结论只使用现有报告链能够消费的证据。专业文章、学术评论、一般网络资料和未经核验的用户材料用于问题理解和原始来源线索，完成独立核验后再按对应证据类型准入。

国家标准等技术资料使用 `type=authority`、`admissible=limited|no` 和 `E1`、`E2` 等 `evidence_id`，作为技术或解释参考，不进入 P-F-C `evidence_ids`；其具体适用范围按技术标准参考文档合同处理。

### 2.4 准入状态

证据台账使用以下状态：

```text
yes      可进入指定问题和章节
limited  仅用于明确的历史、未来或限制性命题
no       排除
```

`no` 或 `limited` 证据保留相应原因。起草时只使用与当前命题和章节匹配的准入证据。

`待核验` 只用于 `admissible=no|limited` 的候选或缺口记录，不得进入 P-F-C、规范引用映射或最终报告。全量校验和正式报告至少需要一条可准入的规范引用映射；完全没有可核验规范时，不得伪造引用，应停止正式报告增强并向用户说明研究边界。

### 2.5 P-F-C 消费闭环

全量校验以同一 C＋Q 和 evidence_id 双向检查准入与报告消费：

- `case_support` 或 `evidence_ids` 中的案例必须有同 Q 的 `case-research.jsonl` 记录、满足 `is_report_eligible=true`，并有同 C＋Q 的“案例正文使用”行；
- `case-research.jsonl` 只保存客观研究资格，不表达是否已被选用；案例是否实际进入报告，由“案例正文使用”、P-F-C 和案例编号映射共同表达，不从 JSONL 反向强制台账写入；
- 只有当前 Q 不存在满足 `is_report_eligible` 的 C＋Q、没有案例正文使用或案例编号映射、`evidence_ids` 不含案例 ID，且唯一最终覆盖记录的 `limitations` 已具体说明候选耗尽、无准入案例或检索边界时，`case_support` 才可以为空。
- P-F-C `evidence_ids` 中的非案例证据必须存在于“规范与其他证据”表，具有 `admissible=yes`、声明支持当前 Q，并具有正式引用映射。

案例编号映射只提供报告排序和默认展示 Q，不能代替上述实际消费记录。

过程文件中的来源标签用于说明证据性质：

`[法条原文·现行有效]`、`[法条原文·尚未生效]`、`[法条原文·已修订]`、`[法条原文·部分失效]`、`[法条原文·已废止]`、`[司法解释原文·现行有效]`、`[指导性案例·应当参照]`、`[人民法院案例库·参考]`、`[典型案例·参考]`、`[案例原文]`、`[权威解释资料]`、`[辅助信源·检索线索]`、`[用户提供·待核验]`。这些标签保留在过程材料中，数据库或 MCP 名称属于来源元数据，不代表证据效力。

## 三、证据台账的创建与更新

用户确认后，用每个已确认 Q 的正式规范与案例检索式创建 `evidence-ledger.md` 骨架。骨架必须有已确认 Q 的编号和问题行、每个 Q 的 P-F-C 行，以及“规范与其他证据”“案例正文使用”和两类引用映射的标题／表头。尚无研究结果时，规范和案例表可以只有表头，P-F-C 行可以保持论证列为空，案例编号映射与规范引用映射可以是空的 `cases:`／`citations:`，也可写作显式空列表 `cases: []`／`citations: []`，两种写法等价；使用显式空列表时不得再出现记录，需要写入记录时改回空根键写法。“缺口与限制”建议写明待完成检索，说明由自然语言书写，不要求固定句式，也不作为研究前提门禁。这是合法空状态，不得预填规范、案例、正文引文或最终论证内容。已有结果足够时直接复用，只对缺口补足。固定顺序是：`research-ready` → 完成全部确认 Q 的规范检索和台账写入 → 完整读取 `references/case-retrieval.md` 与 JSONL 结构 → 案例检索；`research-ready` 只校验问题分析和台账骨架，已有 `case-research.jsonl` 才附带校验其历史记录。

规范研究按 Q 组织。每个 Q 的规范候选检索、原文读取、版本和适用范围核验完成后，立即更新台账：

1. 将每条已核验规范写入“规范与其他证据”表，分配唯一 `evidence_id`；
2. 在当前 Q 的 `provision_nodes` 中记录规范命题并绑定该 `evidence_id`；
3. 将版本、效力、地域或适用范围问题记录到“缺口与限制”；
4. 同一版本的同一法条服务多个 Q 时复用一个 `evidence_id`，在 `supports_question` 和各 Q 的 `provision_nodes` 中分别说明用途。

Q 是规范研究和台账写入的批次；Q 内的构成要件、例外和解释问题作为 P-F-C 节点展开。同一版本的同一法条保持唯一 `evidence_id`，服务多个 Q 时在各 Q 内分别记录用途。案例材料、评分和尾部说理按 `references/case-retrieval.md` 写入 `case-research.jsonl`；案例正文用句和完整 P-F-C 在论证阶段写入或补全台账。

首次真实落盘发生在候选检查点：每轮召回完成去重和基础资格筛选后，立即将入队候选写入 `case-candidates.jsonl`。`case-research.jsonl` 的首次写入发生在当前 Q 首个评分组完成材料补足、身份、当前 Q 五维评分、观点方向、可参考性和裁判状态之后；A-high 或后续被选择的 B-medium 按 `references/case-retrieval.md` 规定保存说理。评分按当前 Q 的评分组组织，完成一组即增量写入，确认落盘后再处理下一评分组或进入当前 Q 的覆盖判断；相同案例服务多个 Q 时复用身份和已取得材料、分别评价，随所属 Q 的评分组写入。发生上下文压缩或任务中断后，从已落盘的候选和评分记录继续。搜索摘要、基础资格排除和未评分候选不写入 `case-research.jsonl`。任务最终没有任何评分记录时，只能在案例研究收尾并写明 `limitations` 后创建零记录 `case-research.jsonl`；任务确无入队候选和正式评分时，允许候选文件缺省并由覆盖记录如实说明。

## 四、证据台账结构与字段含义

### 4.1 研究问题

一行一个已确认的 Q，保存其确认文本和报告目标章节。

### 4.2 规范与其他证据

一行一个 `evidence_id`，保存非案例证据的原文、定位、效力、准入状态和服务范围。案例身份、评分、可参考性和尾部说理保存在 JSONL。

### 4.3 案例正文使用

一行一个唯一的 `(case_id, question_id)`，保存正文关键原话及其服务的法律命题。

### 4.4 P-F-C 映射

一行一个 Q，字段含义为：

- `target_proposition`：当前 Q 要回答的目标法律命题；
- `provision_nodes`：规范命题及其 `evidence_id`；
- `fact_or_object_nodes`：事实、事实材料或待解释对象；
- `subsumption_nodes`：规范与事实或对象之间的连接理由；
- `intermediate_conclusions`：各论证节点形成的中间结论；
- `case_support`：案例对具体节点的验证、限制或反驳及其案例证据 ID；
- `final_conclusion`：对该 Q 的最终回答；
- `evidence_ids`：该 Q 实际使用的全部准入证据。

台账标题、区块和表头与 `skill/scripts/ledger_contract.py` 保持一致：

## 证据准入台账

### 研究问题

| question_id | confirmed_question | target_section |
|---|---|---|

### 规范与其他证据

| evidence_id | type | source_name | source_record_id | source_url | original_text_or_quote | quote_locator | verification_status | admissible | supports_question | target_section | exclusion_reason |
|---|---|---|---|---|---|---|---|---|---|---|---|

> 填写提醒：正式规范的 `type` 只填法律位阶，例如“法律”“行政法规”“部门规章”“司法解释”；`verification_status` 单独记录效力状态。会进入 `NORM_NOTE` 脚注的证据须有完整原文、完整 `quote_locator`、`admissible=yes` 及对应 `citations` 映射。

### 案例正文使用

| case_id | question_id | body_quote | target_proposition |
|---|---|---|---|

> `body_quote` 将由 `CASE_REF` 确定性注入正文，必须是同一 C＋Q 的连续法院原话；不填写摘要、转述或模型概括。

### P-F-C 映射

| question_id | target_proposition | provision_nodes | fact_or_object_nodes | subsumption_nodes | intermediate_conclusions | case_support | final_conclusion | evidence_ids |
|---|---|---|---|---|---|---|---|---|

> `evidence_ids` 只列当前 Q 实际使用的准入证据。多个 ID 用英文逗号分隔，例如 `N1, N2, C3`。一个 Q 有多个论证节点时，各列用“节点1、节点2……”保持规范、事实、涵摄、结论与案例作用的对应关系。

### 缺口与限制

- <未解决问题、失败路径、不可用信息源或排除材料>

## 案例编号映射

```yaml
cases:
  - case_id: <case_id>
    report_case_index: <数字>
    primary_question_id: <单个主要 question_id>
```

案例身份、案号、法院、报告标签和锚点由 JSONL 身份索引及 `report_case_index` 确定性取得或派生。一个案例服务多个 Q 时，各 C＋Q 的正文使用在“案例正文使用”表分别记录。

## 规范引用映射

```yaml
citations:
  - evidence_id: <evidence_id>
    question_id: <question_id>
    target_proposition: <正文规范命题>
    article: <条款>
```

增强脚本按 `evidence_id` 从“规范与其他证据”表读取 `admissible=yes` 的 `original_text_or_quote`；规范引用映射只保存用途，不保存原文副本。

研究前的空骨架沿用同一区块与表头结构，差异只在内容为空：P-F-C 行保留 Q 编号、论证列为空，两个映射块保持空态，“缺口与限制”建议写明待完成检索。空映射的两种等价写法（使用显式空列表时不得再出现记录）：

```yaml
cases:
```

```yaml
citations:
```

## 五、报告中的证据消费

基本结论使用已准入且由案例正文使用、P-F-C 与案例编号映射共同选择的规范和案例法院观点完成 P-F-C 论证。权威解释资料可保存在台账中引导解释和定位法源，但没有确定性引用映射时不进入 `evidence_ids`。每个进入报告的案例在对应 Q 中承担验证、限制、反驳或类案比较作用；JSONL 只提供客观研究资格，不表达实际选择。已完成评分、保存合格最小充分说理且适用于当前问题的案例应尽量纳入报告；同一命题下可分别援引、并列比较或合并论述，合并时保留各案例的身份和实质作用。

正文中的 `{{CASE_REF:<case_id>@<question_id>}}` 从 Markdown 案例正文使用表注入 `body_quote`；参考案例中的 `{{CASE_QUOTE:<case_id>}}` 从 JSONL 按 C＋Q 注入完整 `reasoning_unit`。正文对法条的概括、归纳或体系解释使用 `{{NORM_NOTE:<evidence_id>}}`，由规范证据行生成脚注。最终 Markdown 不得残留任何 CASE／NORM 控制标记。标记的完整格式以 `references/report-citation-contract.md` 为准。

最终报告只呈现与命题直接相关的规范标题、效力状态、条文原文、案例身份和法院说理原文；来源工具、记录 ID、URL 和内部来源标签保留在过程文件。

## 六、写作前的最小确认

1. 每个确认 Q 已有可适用的规范证据，或在缺口与限制中说明研究边界。
2. 每条准入规范具有来源、完整定位和效力记录。
3. 每个最终结论可以沿 P-F-C 节点回溯到已准入证据。
4. 辅助检索线索与正式证据保持区分。
