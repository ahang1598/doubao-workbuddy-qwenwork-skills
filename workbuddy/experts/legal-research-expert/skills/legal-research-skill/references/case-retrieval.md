# 案例检索

本文件是 `legal-research-skill` 的参考文档，由主 Skill 在案例研究阶段按已确认的 `question_id` 完整读取。本模块完成案例的召回、可复核评价、法院说理保存和覆盖判断，交付结构化案例研究结果及可供选择的案例；**不决定案例是否实际进入报告**。主 Skill 随后在证据选择与 P-F-C 组织阶段选择案例、写入案例正文使用表并组织报告。

开始前，完整读取本文件的两份 JSONL 记录结构。它们是 Agent 可读的唯一字段说明；机器字段和跨字段约束以 `scripts/case_research_contract.py` 为准。

```text
模块目标与产物
  → 输入与能力边界
  → 检索路径
  → 候选召回与评分队列
  → 评分材料补足
  → 案例实质分析
  → 法院说理保存
  → 覆盖与收尾
  → 交回主 Skill
```

## 一、模块目标与产物

**目标。** 针对每个已确认的 Q，找到并评价能够验证、限制、反驳或区分当前法律命题的真实裁判文书；研究顺序原则上候选先落盘、再判断材料是否充分并评分。案例的相关性、观点方向、可参考性、裁判状态和法院说理原文属于研究结果，不等于最终报告用途。

**输入。** 已确认问题、规范研究和本任务已验证能力（详见第二节）。

**判断标准。** 只研究可识别、可重新取得、属于已确认范围的裁判；评分可以依据摘要及案件信息，也可以与裁判片段或其他已授权来源的材料结合，但不得依据案由标题、裁判结果或模型推测凭空打分；法院说理必须来自裁判文书原文。

**动作。** 为每个 `question_id` 依次完成本流程；同一裁判服务多个 Q 时复用同一 `case_id`，但为各 Q 分别形成 C＋Q 记录、评分、方向、可参考性和说理判断。

**写入。** 候选先写 `case-candidates.jsonl`；完成实质分析后增量写 `case-research.jsonl`；每个 Q 收尾时写 `retrieval-log.jsonl` 的最终覆盖记录。

**进入下一阶段的条件。** 已取得当前 Q 的确认输入，且能够使用至少一个已验证的案例检索路径；否则交回主 Skill 处理研究范围或能力门禁。

## 二、输入与能力边界

**输入。** 主 Skill 从当前 `research_questions[]`、`question-analysis.json`、已核验规范研究结果和 `mcp_capability_probe` 提取当前 Q 的最小投影：

```text
question_id
confirmed_question
legal_relationship
dispute_issue
material_facts_or_object
known_norms
target_causes_of_action
case_research_intensity=basic|standard|enhanced
region_or_court_scope
temporal_scope
direction_keywords
case_queries
verified_source_capabilities
  - capability=case_search|case_scoring_material|case_reasoning
  - tool
  - arguments
  - result_map
  - limitations
verified_search_features
  - feature=case_region_filter|case_court_filter
  - tool
  - arguments
  - result_map
  - limitations
```

**判断标准。** 本模块只消费上游已确认的 Q、法律关系、规范路径、范围、强度、`direction_keywords`、`case_queries`、`known_norms` 和已验证能力，不重新拆解法律问题。`case_scoring_material` 必须能提供可追溯的法律关系、争议焦点、关键事实、裁判规则及程序结果材料；`case_reasoning` 必须能返回连续、可定位的法院说理原文。

**动作。** 将上游方向转化为可执行的查询、关键词、法条倒查、种子案例和必要的范围条件。范围筛选能力未记录时，将真实范围值写入查询线索，并逐条核对返回的地域、法院与文书范围。出现绑定缺失、对象错配、原文不可达，或召回结果显示必须改变 Q、法律关系或研究范围时，交回主 Skill 重新确认；切换来源前先验证新工具。

**写入。** 上游投影仅供本次调用，不回写 `question-analysis.json`；能力限制在最终 `retrieval-log.jsonl` 的 `limitations` 如实记录。

**进入下一阶段的条件。** 已确认查询方向及其范围条件，并至少有可用 `case_search` 路径；否则停止本模块并交回主 Skill。

## 三、检索路径

**输入。** 当前 Q 的法律概念、法律关系、争点、决定性事实、`known_norms`、案由、`direction_keywords`、`case_queries`、地域或法院范围、时间范围，以及已验证工具的真实参数和限制。

**判断标准。** 检索路径应覆盖支持与反向方向、核心规范路径和必要事实边界；案由、关键词、标题和裁判结果只用于发现线索。工具固定返回 Top-N 或不支持分页时，不虚构分页，而用语义不同的路径补足覆盖。

**动作。** 逐个 `question_id` 组合查询；已知案号或高信号种子案例时执行精确检索及种子扩展。指导性案例、人民法院案例库、典型案例和高层级法院来源可作为独立补充路径，再与一般来源合并。检索调用本身不写逐路径日志，也不为补日志字段重放检索。

**写入。** 本阶段不写逐调用记录；候选通过基础资格后才写 `case-candidates.jsonl`。`retrieval-log.jsonl` 只在当前 Q 收尾时保存一条最终覆盖记录。

**进入下一阶段的条件。** 已得到可识别的候选或已确认本路径无候选；有候选时进入第四节，无候选时换用语义不同的已授权路径。

## 四、候选召回与评分队列

**输入。** 各检索路径的返回结果、当前 Q 的范围及候选可见身份材料。

**判断标准。** 先按案号、法院、裁判日期和来源去重；同一裁判出现在多个来源时，以可取得完整说理的裁判文书为主记录，典型案例摘要仅作线索和补充身份来源。基础资格只排除无法识别或重新取得（无稳定案号或可取回路径）、程序或文书范围明显不符、重复、法律关系或研究范围明显偏离的结果；存疑但可能改变结论者继续入队。

通过基础资格的候选按 `priority|normal|reserve` 排队。实体相关性和观点覆盖价值是主依据；在实体相关前提下，再考虑指导性或典型案例属性、人民法院案例库、法院层级、地域、裁判时间和一审／二审／再审链条完整性。队列顺位只表示进入正式五维评分的相对先后，不是分数、`similarity_group` 或可参考性等级。候选阶段回答哪些案件值得研究、先处理谁、已知缺口是什么。`priority_basis` 压缩记录可见法律关系、争点、关键事实、可能观点或覆盖价值，根据召回时可见的相关点和覆盖价值形成，不从正式分数反填，也不以固定模板替代案件依据；摘要及案件信息可以直接作为五维评分依据，不限于候选筛选和排队。

**动作。** 每轮召回完成去重、基础资格筛选和优先级判断后，将入队候选独立写入 `case-candidates.jsonl` 并确认成功，再从当前 Q 的已落盘候选中组成评分组，进入材料补足与正式评分。候选记录必须在对应案例评分前存在；即使材料已充分仍须完成候选检查点，不得先生成评分再同时补写两个文件；候选与评分可以紧接执行，无需用户确认。脚本保留候选文件与同键候选的基本关联校验。第一批无入队候选时不创建空 JSONL，继续使用其他检索路径；任务最终无候选时，在覆盖记录的 `limitations` 说明真实原因。

**写入。** 通过基础资格的每个 `(case_id, question_id)` 立即写入 `case-candidates.jsonl`，包含候选身份、取回路径、队列顺位和已知缺失材料；不写裁判文书长文、整段搜索摘要、五维分数、说理或报告用途。

**进入下一阶段的条件。** 已确认本批入队候选均已落盘，才可从当前 Q 的已落盘候选中组成评分组；未入队候选不得进入评分。

**评分组。** 候选落盘后，先从当前 Q 中选定本组候选，再开始评分。组大小根据问题复杂程度、案例数量、材料篇幅及是否需要补取材料决定：材料充分且适合一次处理时可整 Q 一组；需要额外补取材料时每组最多 5 个案例，也可单案成组。组内数量按独立裁判计算，不按 MCP 调用次数计数；评分组不跨 Q。

**执行循环。** 选定本组候选 → 逐案判断材料、按需补足、评分和处理说理 → 本组记录落盘 → 如需继续评分，返回选定下一组；否则进入覆盖判断。

### 候选队列记录（`case-candidates.jsonl`）

下列为唯一 Agent 可读的候选记录结构；机器校验以 `scripts/case_research_contract.py` 的 `load_case_candidates()` 为准，其他文档不复制第二份字段表。

```json case-candidate-record
{
  "schema_version": "1.0",
  "case_id": "C1",
  "question_id": "Q1",
  "identity_hint": {
    "case_name": "甲公司与李某劳动争议案",
    "case_number": "（2024）京01民终1234号",
    "court": "北京市第一中级人民法院",
    "decision_date": "2024-06-18"
  },
  "source_refs": [
    {
      "tool": "verified_case_search",
      "record_id": "case-search-2024-001234",
      "url": null
    }
  ],
  "scoring_priority": "priority",
  "priority_basis": "可见材料显示当事人关系、争点和关键事实均与 Q1 直接对应，应优先进入正式评分。",
  "missing_materials": ["material_facts", "case_reasoning"]
}
```

- 每行唯一键为 `(case_id, question_id)`；同一裁判跨 Q 复用同一 `case_id`。`case_id` 是裁判身份编号，不表示已评分或已准入；报告序号继续由 `report_case_index` 独立管理。
- `identity_hint` 只保存去重与重新定位所需的最小身份；候选写入前至少具有可核对的案号。
- `source_refs` 只保存可再次取回材料的工具、记录标识和 URL，可在跨库补足时定点更新，不复制 MCP 返回长文。
- `scoring_priority` 只表示评分顺序（`priority|normal|reserve`）。
- `missing_materials` 只允许 `legal_relationship|dispute_issue|material_facts|rule_material|procedure_and_result|case_reasoning`；空数组只表示当前返回已覆盖已知材料槽，不自动表示案例已得分。
- 是否已评分由同一 `(case_id, question_id)` 是否存在于 `case-research.jsonl` 派生，不另加 `status`、`scored` 或 `case_group` 字段。

## 五、评分材料补足

**输入。** 已落盘候选、其 `source_refs` 和 `missing_materials`、当前 Q 的评价基准，以及已验证的 `case_scoring_material` / `case_reasoning` 能力。

**判断标准。** 对当前评分组内的候选逐案判断：结合当前问题和已取得材料判断是否足以完成五维评分：摘要、案件信息及裁判文书片段等素材均可以作为评分依据，五个标准信息槽（`legal_relationship`、`dispute_issue`、`material_facts`、`rule_material`、`procedure_and_result`）是实质判断角度，不要求 MCP 返回同名字段或固定材料形态。资料不足时按实际可用能力补足材料，可以调用详情工具，也可以复用当前搜索中的完整内容或已取得材料。正式评分所需材料必须足以复核法律关系、争议焦点、关键事实、适用规则、程序与裁判结果。某维度确实不存在时，可以依据已核验材料选择“无”锚点；“未取得材料”不等于“本案未处理该维度”。

**动作。** 固定顺序为：选择当前评分组候选 → 复用当前 Query 已取得且可核验材料 → 检查缺失槽 → 仅从裁判文书“本院认为”、事实查明部分或其他可靠材料定点补足 → 核验稳定身份。身份信息只能来自裁判文书内容或可核验来源，不得以搜索摘要或模型推测占位。

**写入。** 每次定点补足后，局部更新当前 C＋Q 候选行：将实际补足工具加入 `source_refs`，并从 `missing_materials` 删除已由实际返回补齐的槽；不整份重写候选 JSONL，也不为通过校验把未取得材料写成完整。本阶段尚不写 `case-research.jsonl`。

**进入下一阶段的条件。** 五个评分槽中每个实际得分维度都有可复核材料，且身份可核验时进入第六节；身份核验以重新定位所需的最小锚点（案号）为限，被筛除的记录不要求补齐附属身份。否则继续定点补足、保留真实缺失，或将能力/范围限制交回主 Skill。

## 六、案例实质分析

**输入。** 当前评分组中材料充分、身份已核验的 C＋Q，以及当前 Q 的法律关系、请求权或规范路径、争议焦点、决定性事实、所需裁判规则、程序和时空范围。

**判断标准。** 评分衡量裁判相对当前 Q 的研究相关性，与胜诉概率、证据效力和先例约束力分属不同判断。每个评分维度先写一句基于可复核材料的比较依据，再选择高、中、低或无的固定锚点：高为核心结构直接对应；中为同一路径但有须披露的实质差异；低为仅主题或相邻问题相关；无为原文未处理该维度。

| 维度 | 判断重点 | 高 | 中 | 低 | 无 |
|---|---|---:|---:|---:|---:|
| 法律关系一致性 | 当事人地位、权利义务结构、请求权或规范路径，以及差异是否改变适用规范 | 30 | 20 | 10 | 0 |
| 争议焦点对应性 | 法院实际处理的问题是否对应当前命题的要件、前提、例外或法律效果 | 25 | 17 | 8 | 0 |
| 关键事实相似性 | 决定法律效果的构成要件事实与实质差异 | 25 | 17 | 8 | 0 |
| 裁判规则可迁移性 | 法院规则、适用条件与例外能否验证、限制或反驳当前命题 | 15 | 10 | 5 | 0 |
| 程序相关性 | 程序、举证、审级与裁判状态对规则使用的影响 | 5 | 3 | 1 | 0 |

前三维任一低于中档（法律关系 < 20、争议焦点 < 17、关键事实 < 17）即为 `excluded`；其余按总分为 `A-high`（至少 80）、`B-medium`（60—79）或 `C-low`（低于 60）。`A-high` 的前三维不要求全部满分，`similarity_group` 仅可取上述四值。

固定评价顺序适用于进入报告选择范围的记录。已筛除（`C-low`、`excluded`）且当前材料仅足以完成五维评分的记录，未取得的 `position`、`status_check` 字段直接写 `null`，不为填写这些字段补查材料；未取得可参考性信息时保留 `report_use` 对象，写为 `{"reference_value": null, "reference_basis": null}`；已取得的信息继续如实保存。

```text
五维相关性评分
  → 观点方向分类
  → 可参考性评价
  → 裁判状态风险核验
  → 说理保存判断
  → 写入 case-research.jsonl
```

`position` 相对当前 `question_id` 的具体法律命题判断：法院说理认可命题为 `supporting`；否定命题、提出足以改变结论的例外、限制条件或替代路径为 `adverse`。支持与反向案例使用相同评分和完整性门槛；原文依据和必要条件性说明写入 `evaluation.score_basis`，不增加 JSONL 字段。

`reference_value=high|medium|general` 与五维分数分开记录：相关性回答是否相关及规则能否迁移；可参考性回答通过相关性门槛后，案例能以何种强度验证、限制、反驳或区分论证。法院层级、地域、案例性质和发布时间不能补救低相关性，但影响相关案例的参考顺序和使用限制。评价时考虑已核验案例性质、法院层级及与目标法院关系、地域相似性、裁判时间和法律版本、裁判状态、说理完整明确程度，以及程序与证据结构。

- `high`：案例性质、法院层级或目标法院关系、法律版本、裁判状态和说理质量使其适合作为主要参考，且无实质限制。
- `medium`：可用于具体论证节点，但有须披露的层级、地域、时间、程序、事实或规范版本限制。
- `general`：仅提供背景、检索线索或弱比较，不能独立承担主要论证。

`reference_basis` 用自然语言同时写明主要参考依据和实质限制，不按限制数量机械分级，也不复制 `evaluation.score_basis`。排序时先过相关性和证据完整性门槛，再分别保留支持与反向案例；同一方向、同一相关性层级内再按可参考性排序。`C-low`、`excluded` 和未评分候选留在可选择范围外；具有明确补充价值且 `reference_value=high|medium` 的 `B-medium` 可供主 Skill 后续考虑为限制性补充案例。

`status_check` 是客观的二元风险判断，仅取 `admissible` 或 `blocked`，不表示裁判已生效或终局。身份及真实审级如实写入 `identity.procedure`。对一审裁判，以案号、核心当事人、案由检索已取得的二审、再审或撤销材料：明确存在未审结上诉／二审程序，或原裁判已被二审改判、撤销、发回重审、再审或第三人撤销之诉改变、撤销时记为 `blocked`；其他情形为 `admissible`。取得维持一审的二审裁判时，优先以二审裁判作为参考；一审仍可保留研究材料，但不得写作终审或已生效。`reference_basis` 简要记录实际取得的程序材料及限制。

**动作。** 对当前 C＋Q 依固定顺序完成五维评分、`position`、`reference_value`、`reference_basis` 与 `status_check`；不在评分阶段预先决定案例是否进入报告。已筛除记录的未取得字段按上述规则写 `null`，不驱动补查。

**写入。** 组内逐案完成评分和相应说理处理后，将本组记录增量写入 `case-research.jsonl`，确认落盘后再处理下一评分组或进入当前 Q 的覆盖判断。同案跨 Q 时复用案件身份和已取得材料、分别评价各 Q，随所属 Q 的评分组写入，当前 Q 的结果不等待其他 Q 完成。搜索摘要、基础资格排除和未评分候选不写入该文件。后续校准只定点替换原 C＋Q 行，保持唯一键一条记录；沿用本文 JSONL 结构，以显式字段名构造当前评分组记录，如使用辅助函数采用命名参数，避免以长位置参数传递身份、评分、说理与定位。

**进入下一阶段的条件。** 当前 C＋Q 已完成评分即可进入第七节；进入报告选择范围的记录还须完成方向、可参考性与状态核验，已筛除记录的未取得字段允许为 `null`。完成一个评分组并写入研究结果文件后，再处理下一评分组或转入下一 Q。

### 正式研究记录（`case-research.jsonl`）

下列为一条已取得材料、已完成当前 Q 评价的完整记录形态。写入时必须以本轮实际读取并核验的材料逐项替换，不得将推测或占位值写入记录；依据摘要及案件信息评分时，`case_summary`、`score_basis` 和 `source` 如实反映实际材料来源，无需为填写记录重新调用详情工具。已筛除（`C-low`、`excluded`）且不进入报告的记录，未取得的附属身份、`position`、`status_check` 字段允许为 `null`；未取得可参考性信息时保留 `report_use` 对象并写为 `{"reference_value": null, "reference_basis": null}`；已取得的信息继续如实保存；`reasoning` 始终为对象，即使不保存说理也保留三个字段；无可核验 URL 时 `source.url` 写 `null`。

```json case-research-record
{
  "schema_version": "5.0",
  "case_id": "C1",
  "question_id": "Q1",
  "identity": {
    "case_name": "甲公司与李某劳动争议案",
    "case_number": "（2024）京01民终1234号",
    "court": "北京市第一中级人民法院",
    "decision_date": "2024-06-18",
    "procedure": "二审",
    "case_type": "民事判决书"
  },
  "source": {
    "tool": "verified_case_reasoning",
    "record_id": "case-detail-2024-001234",
    "url": null
  },
  "case_summary": "法院在劳动争议二审中审查用人单位解除劳动合同的事实依据、程序履行及其与劳动者主张之间的对应关系。",
  "evaluation": {
    "legal_relationship_score": 30,
    "dispute_issue_score": 25,
    "material_fact_score": 25,
    "rule_transferability_score": 15,
    "procedural_relevance_score": 5,
    "total_score": 100,
    "similarity_group": "A-high",
    "score_basis": "本案法律关系、解除争点、关键事实和审级均与当前 Q 的已确认研究范围直接对应。",
    "material_distinctions": ["劳动合同约定的具体解除条件与当前事实材料仍需逐项比对。"]
  },
  "position": "supporting",
  "status_check": "admissible",
  "reasoning": {
    "reasoning_unit": "本院认为，用人单位主张解除劳动合同，应当就解除事由及已履行相应程序承担举证责任；不能证明的，应承担不利后果。",
    "quote_locator": "本院认为第2段",
    "quote_complete": true
  },
  "report_use": {
    "reference_value": "high",
    "reference_basis": "法院说理原文完整、与当前 Q 高度相关且裁判状态已由官方详情核验。"
  }
}
```

字段来源必须可复核：`question_id` 来自已确认的 `research_questions[]`；有完整说理的记录，`source.tool` 是本轮已验证且实际取得法院说理原文的 `case_reasoning` 工具，无说理的评分记录 `source` 如实记录本次实际使用的评分材料来源（可以是搜索返回）；`identity`、`case_summary` 和 `reasoning` 来自实际取得的材料或可核验来源；`evaluation`、`position` 与 `report_use.reference_value/reference_basis` 基于当前 Q 和已取得的可复核材料形成；`status_check` 基于本轮取得的关联程序材料形成。

## 七、法院说理保存

**输入。** 已完成第六节评价的当前 C＋Q、当前已取得的裁判材料，以及其中可定位的“本院认为”连续法院说理原文。

**判断标准。** `reasoning_unit` 是从同一处连续裁判说理中截取、足以理解法院如何由规则和关键事实得出结论的最小范围。原则上覆盖法院采用的规则、认定的关键事实、规则与事实的连接理由和结论；这些是完整性要素，不是固定字段或句数要求。连续相邻自然段可一并保存以维持论证连续性；不同位置段落不得拼接。直接选取当前材料中的连续法院说理原文，不自行添加省略号或拼接不相邻内容；原文自带省略号照实保留。数据库摘要、编辑要旨、案例介绍、搜索摘要、模型概括和文章转述均不是法院说理原文。

**动作。**

- `A-high`：评分完成后，趁当前材料仍在上下文中，立即选取最小充分、连续的法院说理原文，填入当前 C＋Q 记录的 `reasoning_unit`、非空 `quote_locator` 和 `quote_complete=true`，按第六节要求落盘，不等待报告选择。
- `B-medium`：先保存评分、`position`、`reference_value`、`reference_basis` 和状态；默认保留空说理（`reasoning_unit=null`、`quote_locator=null`、`quote_complete=false`）。当前材料已包含可用连续法院说理原文时，可就地保存最小充分连续说理，不要求等到报告选择；主 Skill 在证据选择与 P-F-C 组织阶段实际选中该 C＋Q 作为限制性或补充案例而尚未保存说理的，再定点重读材料并补齐，同时披露关键差异与参考限制。
- `C-low` 与 `excluded`：保留评分依据和实质差异供复核，但始终保持空说理；不保存任何可注入报告的法院说理。

无法从当前材料得到充分、连续、可定位的法院说理原文时，记录真实限制，不以拼接、概括、调分或虚构原文补足。需要保存说理而当前没有法院说理原文时，再取得所需原文；当前 Query 已返回足够连续说理的直接复用，不要求再调用一个名为“详情”的接口。读取原文、选取说理时发现实际法律关系、争点、事实或裁判规则与评分依据不符的，定点回改同一 C＋Q 的分数、方向及分组，必要时剔除该案（保留真实研究结果、退出报告选择，不删除记录来掩盖改判），并同步调整或撤销台账中该案例的已选用途。

**写入。** `reasoning_unit`、`quote_locator`、`quote_complete` 仅写入同一 C＋Q 的 `case-research.jsonl` 记录。`reasoning_unit` 是尾部原文证据；主 Skill 只有在实际选择案例时，才从相同 C＋Q 的 `reasoning_unit` 选取连续 `body_quote` 写入 `evidence-ledger.md`。`body_quote` 通常短于 `reasoning_unit`，不可再分的短单元可相同；`case_summary` 与 `evaluation.score_basis` 均不能替代法院说理原文。

**进入下一阶段的条件。** 当前评分组每个 C＋Q 已按其 `similarity_group` 完成相应说理处理并写入 `case-research.jsonl`，再处理下一评分组或进入覆盖判断。`A-high` 没有合格连续说理时不得作为可选报告案例；被选择的 B-medium 未补齐同等说理时不得进入正文。

## 八、覆盖与收尾

**输入。** 当前 Q 的候选队列、所有已写入的 C＋Q 研究记录、已执行检索路径、当前强度和真实能力/范围限制。

| 强度 | 计划完成正式评分量 |
|---|---:|
| 精简（`basic`） | 5 至 9 个 |
| 标准（`standard`） | 7 至 12 个 |
| 深度（`enhanced`） | 10 至 15 个 |

**判断标准。** 逐个 Q 检查正式评分数、合格 `A-high`、`supporting`、`adverse`、高可参考性来源、核心命题、必要限制、反向情形、关键规范路径和同案由覆盖。每个问题优先形成一个证据完整的 `A-high` 作为论证质量基线。数量下限不能替代实质覆盖；全部已读案例都是 `supporting` 时，应根据实际出现的例外、抗辩、替代路径和法院用语做一次针对性补检。没有准入标准的反向案例时，记录覆盖缺口，低相关案例继续留在可选择范围外。

**动作。**

1. 正式评分达到强度下限时，转入实质覆盖判断。
2. 未达到下限且仍有 `priority` 候选时，根据当前实质覆盖、已知线索价值和真实限制决定是否继续按队列组成新的评分组补足并评分；脚本不再以未评分 `priority` 候选阻止逐 Q 收尾。
3. 即使达到下限，只要支持／反向观点、关键规范路径或同案由仍有指向性缺口，继续以语义不同的检索路径补检。
4. 常规检索后没有 `A-high` 时，针对最高分候选的真实评分缺口补检；已授权路径饱和后仍无 `A-high`，记录最高分、评分缺口、已尝试路径与覆盖限制。
5. 只有候选耗尽、来源能力受限或授权范围限制时，才允许在低于下限时停止；上下文压缩或任务中断后，必须从已落盘候选和评分记录继续。

`saturation=yes` 的前提是：当前可见候选和已执行路径已使核心命题、必要限制和反向情形获得实质覆盖，且不存在可能改变结论的未读高信号候选。存在指向性缺口才增加检索路径，不为证明饱和而机械重放或增加路径。

**写入。** 当前 Q 收尾时向 `retrieval-log.jsonl` 追加唯一一条最终覆盖记录，精确写入 `question_id`、`saturation`、`limitations`，不保存调用轨迹或重复统计；正式评分数和可选择资格由校验器从 `case-research.jsonl` 即时派生。低于下限时，`limitations` 必须写明允许停止的具体原因。

```bash
python3 "<skill_root>/scripts/build_coverage_check.py" \
  --working-dir <working目录> --question <Qn> \
  --saturation <yes|limited> --limitations "<真实限制；无则留空>"

python3 "<skill_root>/scripts/validate_working_files.py" \
  --phase question-complete --question <Qn> <working目录>
```

**进入下一阶段的条件。** 当前 Q 必须通过 `question-complete`；未通过时定点修复该 Q，不得以其他 Q 记录补齐。需要切换未授权信息源、扩大研究范围或必需能力被阻断时交回主 Skill 硬停止。任务最终没有任何评分记录时，只有在 `limitations` 已说明真实原因后才创建零记录 `case-research.jsonl`。

## 九、交回主 Skill

**输入。** 每 Q 已完成的 `case-research.jsonl`、最终覆盖记录、可选择案例、未解决限制及能力边界。

**判断标准。** 交付的是研究结果和可供选择的案例，不是最终报告用途决定。主 Skill 在证据选择与 P-F-C 组织阶段，根据规范命题、支持与反向观点覆盖、相关性、`reference_value`、`status_check` 和论证节点，选择实际进入报告的 C＋Q；先排除 `status_check=blocked`，相关程度接近时再比较 `reference_value`。被选择的 B-medium 必须先按第七节补齐最小充分说理。已完成评分、保存合格最小充分说理且适用于当前问题的案例应尽量纳入报告，充分利用已取得的研究成果。

**动作。** 向主 Skill 交代每 Q 的候选与评分完成情况、`A-high`、可考虑的 `B-medium`、支持/反向覆盖、裁判状态、已有连续说理，以及检索饱和、法院越界、裁判状态或证据不足限制。主 Skill 选择后，从同 C＋Q 的 `reasoning_unit` 选择连续 `body_quote`，写入 `evidence-ledger.md` 的案例正文使用表，并将案例对各论证节点的验证、限制、反驳或区分作用写入 P-F-C 和案例编号映射。

**写入。** 本模块不写最终案例正文使用表、P-F-C、案例编号映射或报告正文；这些均由主 Skill 的证据组织和报告起草阶段写入。`case-research.jsonl` 继续唯一保存评分、状态、可参考性和尾部完整说理。

**完成条件。** 所有 Q 已通过覆盖校验，或已将真实的范围/能力阻断交回主 Skill；此时本模块结束。
