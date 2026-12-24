# 法律规范研究

本文件是 `legal-research-skill` 的参考文档。由主 Skill 在规范研究阶段完整读取后执行，不单独接收用户请求，也不直接撰写最终报告。

## 一、边界与输入

本模块回答两个问题：

1. 哪些规范可能调整已经确认的研究问题，检索到的准确原文是什么？
2. 这些规范在相关法域、地域和时间范围内是否有效、适用并可作为结论依据？

输入字段：

```text
question_id
confirmed_question
jurisdiction
region
temporal_scope
claim_or_norm_path
known_citations
verified_source_capabilities
  - capability=norm_search|norm_detail
  - tool
  - arguments
  - result_map
  - limitations(非空时)
verified_search_features
  - feature=norm_region_filter
  - tool
  - arguments
  - result_map
  - limitations(非空时)
```

主 Skill 从 `mcp_capability_probe.probes[].verified_capabilities` 和 `search_features[]` 生成上述临时投影，二者不回写 `question-analysis.json`。正式检索只使用主 Skill 确认并锁定的完整投影。规范候选检索按 `norm_search` 绑定调用，规范详情按 `norm_detail` 绑定调用。范围值没有实际能力记录时作为查询线索并逐条人工核对。缺少基础绑定或结果不符合映射时，记录限制并返回主 Skill。

## 二、规范候选检索

基础绑定失败时交回主 Skill 进行信息源切换确认；范围能力未记录时按查询线索和人工核验处理。

### 2.1 区分三个顺序

- **效力位阶**：用于判断规范效力和解决冲突。
- **检索顺序**：用于找到直接调整问题的规范及其配套规则。
- **报告排列**：用于按规范权威性和分析相关性呈现已核验规范。

司法解释记录其制定机关、法律依据、适用领域及与被解释法律的关系；案例进入案例研究模块。

### 2.2 检索路径

对每个 `question_id` 按需执行：

1. 从调整该问题的法律、法典分则或特别法开始体系检索。
2. 检索直接相关的司法解释、行政法规和实施规则。
3. 主体、行业或地域需要时检索部门规章、地方性法规、地方政府规章和规范性文件；特定地域规范必须按已验证的 `norm_region_filter` 执行原生筛选或确定性后过滤，不得仅凭查询字符串中的地名宣称范围完整。
4. 使用法律名称、条号、制定机关、专业术语、同义词和历史名称进行关键词检索。
5. 使用条文引用关系、法条到案例、案例回溯法条等方式补充关联规范。
6. 记录无结果、重复、版本不符和低位阶材料等路径。

检索得到的记录先标记为 `candidate`。候选阶段保留原文和来源身份，不直接确认其效力。

### 2.3 候选规范记录

```text
norm_id
question_id
legal_name
article
norm_type
promulgating_body
source_tool
source_record_id
source_url
retrieval_query
raw_text
record_state=candidate
verification_status=待核验
notes
```

### 2.4 检索结果去重

同一条文经多条检索路径命中时，先合并后再建立候选记录：以来源记录 ID 为优先键；来源记录 ID 不一致或缺失时，以“法律名称 + 条号 + 来源记录所指版本”复核合并。保留全部检索路径和来源身份作为核验线索，但同一条文只保留一份候选原文，不因路径重复形成多个候选记录。

## 三、真实性、效力与范围核验

### 3.1 规范身份标准化

识别规范的完整名称、条款、规范类型、制定机关、文号、公布日期、施行日期、所引版本、适用主体、地域和事项。

规范完整名称含嵌套书名号时，外层用双书名号 `《…》`，内层一律降为单书名号 `〈…〉`，例如 `《最高人民法院关于适用〈中华人民共和国民法典〉合同编通则若干问题的解释》`；该完整名称连同必要版本信息和条款写入证据表 `quote_locator`，形成可独立识别的完整规范定位。`source_name` 只记录数据库、官方网站、MCP 或其他内部来源身份；它不得参与合成规范定位，也不得进入最终报告。

写入证据台账时，已核验记录的 `norm_type` 对应证据行 `type`，只使用证据政策列明的规范类别，例如“法律”“行政法规”“部门规章”“地方性法规”或“司法解释”。不使用 `law`、`norm/law`、“法条原文”等资料形态表述；原文、效力与版本分别由其他字段记录。

### 3.2 核验顺序

1. 核对原文真实性、完整性和制定机关。
2. 核对公布、生效、修订、失效、废止和过期日期。
3. 核对引用条款本身是否发生修改，以及是否存在替代或衔接条款。
4. 核对相关行为或研究时点对应的新旧版本。
5. 核对地域、主体及事项范围。
6. 核对一般规则、特别规则、例外、但书和法律效果。
7. 核对上下位规范、新旧规范、一般与特别规定之间的关系。
8. 记录核验信息源、时间和仍存在的限制。

核验所需信息不足时使用 `待核验`，并保留缺口，不以模型记忆补足。

同一 `norm_id` 在一轮研究中只读取并保存一份原文。精确重试或跨库交叉核验时，优先比对制定机关、效力状态、版本日期和来源身份等元数据；仅在原文不完整、版本无法确认或两库文本不一致时，才调取第二份全文进行比对。

### 3.3 效力状态

统一使用：

```text
现行有效
尚未生效
已修订
部分失效
已废止
已过期
待核验
```

`已修订` 需要标明引用的是历史版本还是当前版本；`部分失效` 需要标明失效的条款或范围；`已过期` 用于期限届满的规范性文件。

### 3.4 规范冲突

先判断两个规范是否调整同一主体、同一事项、同一地域和同一时间。构成实际冲突时依次记录：

- 制定机关及规范类型；
- 上位法与下位法关系；
- 同一机关制定时的一般规定与特别规定、新规定与旧规定；
- 授权范围、地域范围和适用对象；
- 依法需要裁决、审查或解释的冲突处理程序。

地方性法规与部门规章等规范之间的关系根据制定机关、授权依据和《立法法》规定具体判断，形成冲突矩阵，不写成固定线性位阶。

## 四、规范结构化与 P 节点

核验通过后，将规范拆分为：

```text
规范命题
适用主体
适用对象
适用条件
构成要件
一般规则
特别规则
例外或但书
法律效果
时间与地域范围
与其他规范的关系
```

每个 P 节点采用：

```text
provision_node_id
question_id
norm_id
target_element_or_issue
verified_rule_proposition
conditions
elements
exceptions
legal_effect
temporal_scope
territorial_scope
evidence_id
```

纯法律问题中的 P 节点还应记录待解释用语、可能文义、关联条文、规范目的和必要的历史沿革；这些解释材料经证据准入后再进入主 Skill 的解释型 P-F-C 链。

## 五、已核验规范记录

```text
norm_id
question_id
legal_name
article
norm_type
promulgating_body
document_number
promulgation_date
effective_date
amendment_date
expiry_or_repeal_date
status
applicable_version
temporal_scope
territorial_scope
personal_scope
subject_matter_scope
superseded_by
conflict_notes
verification_source
verified_at
raw_text
record_state=verified
citation_advice
provision_nodes
notes
```

准入建议：

- `现行有效` 且适用范围明确：可支持现行法结论。
- `尚未生效`：用于说明未来规则，并明确生效日期。
- `已修订`、`部分失效`、`已废止`、`已过期`：用于适用历史版本或说明沿革，明确相关时间范围。
- `待核验`：保留在线索或缺口记录中。

## 六、输出与质量要求

- 在正式检索基础已经形成后，正式规范检索开始前创建 `evidence-ledger.md` 骨架。规范研究按 `question_id` 组织；每个 Q 的候选检索、原文读取、版本与适用范围核验完成后，将该 Q 的规范证据、`provision_nodes` 和研究缺口写入台账。根据材料数量、复杂程度和上下文负担，可在当前 Q 内分批写入已完成核验、记录要素齐备的规范证据，不必等整个 Q 研究结束；最迟在当前 Q 的规范研究完成时，写入该 Q 已核验的规范证据、对应规范节点和研究缺口，再进入下一 Q。不得积攒多个 Q 的已完成成果后统一写入。
- 一个 Q 的规范研究在以下条件同时满足时收尾：该 Q 已有可适用的已核验规范，或已记录具体规范缺口；重要司法解释、特别规则、例外和相关历史版本已经检查。
- 规范与其他证据表按单条已核验规范建立唯一 `evidence_id`；同一版本的同一法条服务多个 Q 时复用该 `evidence_id`，并在 `supports_question` 和各 Q 的 `provision_nodes` 中记录具体用途。
- 每个正式法律命题映射到一条已核验规范及其适用范围。
- 原文、检索摘要和规范分析分别保存。
- 已核验规范写入证据台账后，后续起草和校验以 `evidence_id` 定点取用相关证据行，不整表读回规范原文。
- 来源身份至少包括工具、记录 ID 或 URL 和检索式；来源身份只保留在过程文件中，不得自动进入最终报告。
- 法律规定章节只接收"规范标题 + 同行效力状态 + 条文原文"：标题格式为 `**《规范名称》第X条**　{{NORM_STATUS:<evidence_id>}} {{NORM_ANCHOR:<evidence_id>}}`，效力状态由增强脚本从证据行 `verification_status` 注入受控值；不写"规定原文"，不显示来源标签、制定机关、发布机关或数据库名称。
- 证据表 `quote_locator` 必须是完整规范定位，含正式规范名称、必要版本信息和条款（如 `《中华人民共和国劳动法》（2018年修正）第七十九条`），并作为报告唯一可见的规范定位来源。`source_name` 只保存内部来源身份，不参与渲染；纯条款定位必须在准入阶段修正，不得依赖 `source_name` 或 `citations.article` 补全。
- 解释、冲突处理和 P 节点进入证据台账及基本结论的论证过程。
