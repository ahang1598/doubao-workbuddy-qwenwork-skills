---
title: "MCP 法律检索能力探测合同与参考能力档案"
summary: "MCP 能力探测规则、三家主要 MCP 的参考能力档案与供案例检索流程消费的能力映射"
read_when:
  - 识别法律数据库 MCP 并执行能力探测时
  - 选择规范或案例检索 MCP 时
  - 判断摘要与裁判文书原文边界时
  - 检索能力漂移、失败或需要切换信息源时
  - 需要了解北大法宝、华宇元典、威科先行的案例信息能力时
---

# MCP 法律检索能力探测合同与参考能力档案

本文件是本 Skill 的 MCP 需求形成、最小真实探测、覆盖门禁和调用投影的唯一权威参考，并记录已连接 MCP 的参考能力档案。探测只读，只服务于当前研究问题：不设默认数据库清单、品牌优先级或固定探测次数；工具名称、description、连接状态和 schema 只能形成候选，不能代替真实返回。

## 第一部分：通用能力探测合同

### 1.1 能力档案的使用方式

- 第二部分的能力档案是调用参考，不是硬性工具调用顺序；任何档案记录不构成对具体案件来源选择的强制。
- 对已记录在档案中的 MCP，Agent 先读取已知能力档案，再决定本次调用。
- 正式任务中只需以一次最小真实调用确认工具可用、关键字段未漂移；该确认调用复用当前研究问题的真实检索需求，不单独构造探测请求。
- 只有出现能力缺失、字段漂移、授权异常（如额度耗尽、权限失效）或返回内容不足时，才扩大探测范围。
- 当前实际工具 schema 和真实返回始终优先于本档案记录；以实际返回为准并记录差异。
- 未实际验证的能力必须保持"未验证"，不得依据官方文档或字段命名推断升级为已验证；"未验证"不等于"不可用"。
- 单次探测的样本案例字段缺失不得推广为数据库永久能力缺失，字段填充情况随案件而异时应如实记录差异范围。

### 1.2 按需形成能力需求

`required_capabilities` 只列正式研究当前实际需要的能力，而非预先穷举 MCP 的所有功能。能力按"可取得的内容"定义，不按 MCP 是否名为"搜索"或"详情"定义。常见能力及真实成功结果如下：

| capability | 成功结果 |
|---|---|
| `norm_search` | 可识别的真实规范候选记录 |
| `norm_detail` | 可核验的规范身份、版本和条文原文 |
| `case_search` | 取得可识别、可再次定位的真实候选案例 |
| `case_scoring_material` | 取得法律关系、争议焦点、关键事实、裁判规则及程序结果材料 |
| `case_reasoning` | 取得连续、可定位的法院说理原文 |

`case_scoring_material` 的标准信息槽固定为：

```text
legal_relationship
dispute_issue
material_facts
rule_material
procedure_and_result
```

前五个信息槽用于完成评分；`case_reasoning` 用于证据准入和引文。二者可由同一工具一次返回，也可由同库或已授权的不同来源组合提供。`case_scoring_material` 必须为当前案例提供可追溯的法律关系、争议焦点、关键事实、裁判规则及程序结果材料；摘要及案件信息可以直接作为评分依据，验证按实际内容形态判断，不因材料被称为“摘要”而一律视为不足。`case_reasoning` 仅在真实返回连续、可定位的法院说理时验证：当定位以数据库／判决／裁判等受控二手来源类型，经"结果、检索、整理、制作、材料、所载、中的"等连接词加摘要、要旨、介绍、概括、概述或转述标示时，或直接以这些类别（可附内容、部分、文字、节选）作为定位类型时，都不是法院说理原文。原文章节定位中对裁判内容的介绍、概括或概述不因此失效。字段名为"摘要""完整内容"或"本院认为"本身不构成证据属性判断，以实际内容形态为准。

案号精确定位、地域、法院、案由、程序或日期筛选继续作为调用路径或 `search_features`，不增加必备能力名称。`search_features` 仅在确认问题具有真实地域、法院或其他范围值，且工具确实暴露相应能力时记录。全国性问题不为形式完整而探测范围能力；未暴露的能力只作为查询线索和人工核验限制，不填入 `search_features`。

**检索参数、返回字段与材料性质的区别。** 检索参数只表示关键词在哪个字段或范围内匹配，不代表返回只包含该字段（如华宇元典 `fxgc` 检索参数不代表只返回 fxgc 内容）；返回包只表示本次携带的内容范围，不表示其中每项都须读取或通读（如详情整包返回不意味着全文均须阅读）；材料性质（法院文书或数据库整理）决定内容能否作为法院说理原文使用。三者均以实际返回和内容形态为准，不凭字段名推定。

### 1.3 最小真实调用

确认卡前的调用只用于能力探测，按以下步骤执行：

1. 读取本档案和当前实际工具 schema，从本轮任务形成 `required_capabilities`，执行调用最小化：选择单次真实返回可覆盖最多需求的最小调用组合。
2. 用初步 Q 的真实检索需求执行一次最小搜索；空结果最多以一个更宽但相关的术语重试一次。搜索返回真实记录后，后续调用复用该记录的真实标识，不得编造 ID。
3. 搜索未能同时验证评分材料和法院说理时，仅用其返回的一份真实记录执行一次补充调用。
4. 同一次调用覆盖多项能力时，在同一条 `probes[]` 的 `verified_capabilities` 合并记录；只有搜索与材料补足必须分别调用，或不同来源共同覆盖时，才增加调用记录。
5. 每条记录只保留真实工具、实际参数、标准结果槽映射和实际限制。探测不批量获取全文，不形成候选评分或正式证据。

确认卡前的探测只形成 `question-analysis.json.mcp_capability_probe`：不进行五维评分，不形成正式候选、不分配 `case_id`，不写入 `case-candidates.jsonl`，不写入 `case-research.jsonl`。

详情、材料或说理能力的 `result_map` 必须保留真实的内容字段或记录定位字段；返回字段不足或对象错配时，不得标为已验证；`case_reasoning` 只有摘要时同样不得标为已验证。工具不可用、额度不足或无权限时，在档案中将相应能力记为"依据文档、未实际验证"，不伪造调用结果；换源需求按 1.5 处理。

### 1.4 过程文件与覆盖门禁

将本轮真实结果写入 `question-analysis.json.mcp_capability_probe`：

```json
{
  "mcp_capability_probe": {
    "required_capabilities": [
      "norm_search",
      "norm_detail",
      "case_search",
      "case_scoring_material",
      "case_reasoning"
    ],
    "coverage_status": "covered",
    "probes": [
      {
        "tool": "本轮实际 MCP 工具",
        "arguments": {"query": "实际方向性术语"},
        "verified_capabilities": [
          "norm_search",
          "norm_detail",
          "case_search",
          "case_scoring_material",
          "case_reasoning"
        ],
        "result_map": {
          "record_id": "实际标识字段",
          "original_text": "实际规范原文字段",
          "case_identity": "案名/案号/法院/日期字段",
          "legal_relationship": "当事人/诉请/答辩字段",
          "dispute_issue": "争议焦点或法院实际处理问题字段",
          "material_facts": "查明或认定事实字段",
          "rule_material": "裁判规则与连接理由字段",
          "procedure_and_result": "审级/程序/裁判结果字段",
          "case_reasoning": "连续法院说理字段",
          "source_url": "实际 URL 字段"
        },
        "limitations": []
      }
    ],
    "search_features": []
  }
}
```

`probes[]` 每项的字段精确为 `tool`、`arguments`、`verified_capabilities`、`result_map`、`limitations`；`search_features[]` 每项的字段精确为 `feature`、`question_ids`、`tool`、`arguments`、`result_map`、`limitations`，且 `question_ids` 只能引用已确认 Q。两类记录均不接受未定义扩展字段。`probes[]` 表示内容取得能力，`search_features[]` 表示范围筛选能力；同一真实调用可同时为两者提供证据，但不复制业务结论。

仅将字段齐全且 `tool`、`verified_capabilities`、`result_map` 非空的 `probes[]` 记录纳入能力并集。以该并集计算 `coverage_status`：能力并集覆盖全部 `required_capabilities` 时为 `covered`，否则为 `blocked`；两者必须一致。一个 MCP 或多个已授权 MCP 均可构成 `covered`。`blocked` 或存在能力缺口都是正式研究硬停止；确认卡只展示覆盖结论和真实限制，不展示字段名或调用细节。

MCP 探测结果只保存于 `question-analysis.json`，不重复写入 `retrieval-log.jsonl`。

### 1.5 投影、失败与切换

`question-analysis.json.mcp_capability_probe` 是本任务能力和调用方式的唯一事实源。主 Skill 调度规范或案例参考文档时，从 `probes[]` 和 `search_features[]` 投影本次调用需要的五元组：

```text
capability
tool
arguments
result_map
limitations
```

调度输入可临时命名为 `verified_source_capabilities`、`verified_search_features`，但不得在 `question-analysis.json` 重复持久化这些字段；正式调用只使用这份投影。问题分析参考文档只生产初步 Q、范围和检索词，不生产或猜测 MCP 绑定；案例参考文档只消费主 Skill 投影的已验证路径，不根据 MCP 品牌、字段名或历史样本猜测调用。

若真实调用无法覆盖所需能力，确认卡说明缺口及其影响并硬停止。用户连接、指定 MCP 或提供可核验原文后，重新执行本轮最小探测。正式调用出现字段漂移、错误原文、版本不符或对象错配时，停用该投影，记录限制，必要时取得信息源切换确认后重新探测；始终以实际 schema 和返回为准。

## 第二部分：MCP 参考能力档案

证据状态取值：`实测`（原始探测样本、调用记录与逐次返回细节见 `docs/MCP案例评分信息能力探测.md`，本档案不复制取证历史）、`官方文档`（含工具 schema 自述）、`文档与实测不一致`、`未验证`。同一行可并列多项。

### 2.1 华宇元典（yuandian-mcp）

| 阶段 | 工具 | 主要参数 | 实际或文档字段 | 内容属性 | 可提供的信息 | 传递标识 | 限制 | 证据状态 |
|---|---|---|---|---|---|---|---|---|
| 语义检索 | `yuandian_case_vector_search` | query（自然语言）；rewrite_flag；wenshu_filter（案件类别/案由/文书种类/法院/层级/省/市/结案日期/审判程序/权威案例）；return_num（默认45） | extra.wenshu[]：scid、ah、title、jbdw、jaDate、jand、spcx、cj、ajlb、wszl、ay、anyou、type、db、url、content、score、para_name、authority | content 为数据库整理"总结"（para_name="总结"，第三人称转述），非裁判文书原文；schema 自述"整理后的完整案例内容（不等同于原始裁判文书逐字全文）" | 案例简介卡（案号/名称/法院/日期/案由/程序/层级/权威性）＋观点方向粗判 | scid（=详情接口 id）或 ah | 无返回字段定向；默认45条 token 成本高 | 实测；schema 自述 |
| 关键词检索 | `yuandian_rh_ptal_search`（普通）/ `yuandian_rh_qwal_search`（权威） | ah、title、ay、jbdw、xzqh_p/c、wszl、ajlb、ja_start/end、qw（全文）、fxgc（分析过程）、yyft（援引法条）；search_mode；top_k（默认10最大50）；qwal 侧另有 source | data.lst[]：id、ah、title、jbdw、cprq、spcx、cj、ajlb、wszl、ay、type、url、score、content、llm_content、match_highlight | content 不稳定（官方自述"命中高亮片段或摘要/分析过程片段"）；match_highlight 为关键词命中上下文回显（命中文书内容时含法院文书片段，ah 检索时为空）；qwal 侧 content 优先裁判要旨/摘要 | 结构化过滤召回＋命中片段预筛 | id 或 ah → 详情接口 | 无返回字段定向；content 形态不可预期 | 官方文档；实测 |
| 基于一审案号发现二审 | `yuandian_rh_ptal_search` | qw=一审案号＋限定词（如"不服……上诉"）；top_k 建议 50（默认 10 两样本均漏召回） | 同关键词检索行；命中项含 spcx（一审/二审案件）、cj（层级）、match_highlight（二审命中处回显"不服……（一审案号）民事判决，向本院提起上诉"） | 同关键词检索行 | 以一审案号作全文关键词，可召回正文引用该案号的二审文书；结果侧按 spcx=二审案件 过滤 | id/ah → 详情接口 | qw 为数字子串模糊匹配，案号数字相近案件形成噪声，噪声量级与目标排位随样本波动大（两实测样本：34 命中 32 噪声、目标二审排位第 25/34；13 命中 12 噪声、排位第 11/13）；默认 top_k=10 两样本均漏召回，top_k=20 在大噪声样本下仍漏（目标排位 25）；qw 加"不服……上诉"限定词可降噪但不消除（34→25 命中、排位 25→14；13→8 命中、排位 11→6），降噪后仍可能超出 top_k=10；无审判程序服务端过滤参数，只能在结果侧过滤 | 实测 |
| 案号精确定位 | `yuandian_rh_case_details` | ah（案号）或 id；type=ptal/qwal | data[]（≤10条） | 见"评分材料"行 | 单一案件文书整包 | id（跨调用稳定） | 案号在多库多版本时可能返回多条 | 实测 |
| 评分材料（`case_scoring_material`） | `yuandian_rh_case_details` | id 或 ah | 普通案例：content（判决书全文，法院抬头至书记员署名）、dsr（当事人段）、ssjl（诉讼记录段）、ajjbqk（案件基本情况段）、ajjbqk_zk/zj/bh/bssl（指控/证据/辩护/本审审理段）、cmss（查明事实段，按文书结构存在）、fxgc（分析过程段）、pjjg（判决结果段）、ww、zyjd（争议焦点）、yyft、judge、lawyer、ajlx、spcx、wszl、ay、url 等；权威案例：section[]（关键词/裁判要点/相关法条/基本案情/裁判结果/裁判理由）＋content＋元数据 | content、fxgc、dsr、ssjl、ajjbqk 系列、cmss、pjjg、ww 为法院文书；zyjd 为数据库加工（编号列表形态，非判决书原文表述） | 五个标准信息槽：legal_relationship（dsr＋ajjbqk_zk/bh）、dispute_issue（zyjd）、material_facts（ajjbqk＋ajjbqk_bssl＋cmss 如有）、rule_material 与连接理由（fxgc）、procedure_and_result（spcx/ajlx＋pjjg） | id（实测 scid=id 跨接口一致） | 无字段选择参数，整包返回；cmss 等字段存在性因文书结构而异（二审案查明事实并入 ajjbqk） | 实测；官方文档 |
| 法院说理（`case_reasoning`） | `yuandian_rh_case_details` | 同上 | fxgc 字段 | 法院连续原文，实测完整未截断；可定位（"fxgc 字段/本院认为段"）；详情 content 为整份文书，其中仅经内容确认属于"本院认为"的部分可作为法院说理原文，不把全文任意内容视为法院说理 | `reasoning_unit`/`body_quote` 的原文来源 | id＋url | 无截断控制的文档承诺，依赖实际返回完整性 | 实测 |
| 结构化筛选 | `case_vector_search.wenshu_filter` / `rh_ptal_search`、`rh_qwal_search` 各过滤参数 | 见上两行 | — | — | 范围过滤能力 | — | 过滤组合未逐一实测 | 官方文档（schema）；未逐一实测 |

文档与实测差异记录：官方接口文档 4.2.1 字段表将争议焦点列为 `ayjd`，但官方响应示例与实测均为 `zyjd`；以实际返回 `zyjd` 为准，消费时按 zyjd 取值并允许两字段名兼容探测。

### 2.2 北大法宝（pkulaw）

| 阶段 | 工具 | 主要参数 | 实际或文档字段 | 内容属性 | 可提供的信息 | 传递标识 | 限制 | 证据状态 |
|---|---|---|---|---|---|---|---|---|
| 语义检索 | `mcp-case-search-service.search_case` | text（自然语言）；case_type、doc_type、courthouse_name、courthouse_province、decision_date_start/end；size（1–20，默认10） | gid、title、case_number、case_type、doc_type、courthouse_name、decision_date、cause_of_action、ascertain、identified、referee_result、url、case_grade | ascertain（本院查明）/identified（本院认为）/referee_result（裁判结果）为法院文书 | 案例简介卡＋查明事实（一审案件含完整"本院经审理认定事实如下"，含诉请答辩质证）＋裁判理由＋结果＋终局状态（referee_result 内文） | gid（实测与 anhao_recognition 跨工具同值）；url | 案号塞入 text 被分词乱召回（实测）；size≤20 | 实测 |
| 关键词检索 | `mcp-case.get_case_list` | title 或 fulltext（至少一个）；court、caseGrade、caseClassName、documentAttr、startLastInstanceDate/endLastInstanceDate | Data[]（固定前20条）29字段：Title、CaseFlag、Category、CaseGrade、Court、LastInstanceDate、CaseClassName、TrialStep、DocumentAttr、Judge、JudgeDic、AgentDic、CriminalPunish、TrialAfter、PlaintiffClaims、DefenseViewpoint、ControversialFocus、Ascertain、Identified、RefereeBasis、RefereeResult、Accusation、CaseGist、Core、Criminal、SourceNote、GuidingCaseDoc、IssueDate、Url | TrialAfter/Ascertain/Identified/RefereeBasis/RefereeResult 为法院文书；CriminalPunish 为数据库分类标签；PlaintiffClaims/DefenseViewpoint/ControversialFocus 按案件填充情况而异（部分案件为空，不得推广为永久缺失） | 简介卡＋审理经过＋诉请/答辩/争议焦点（有值时）＋裁判理由＋结果 | CaseFlag（案号）＋Url | 单次约8万字符，上下文成本极高；无分页；无案号过滤参数 | 实测 |
| 基于一审案号发现二审 | `mcp-case.get_case_list` | fulltext=一审案号；可与 caseClassName（如"民事二审"）组合 | 同关键词检索行；二审命中项 TrialAfter 含"不服北京市海淀区人民法院(2020)京0108民初14083号民事判决，向本院提起上诉" | 同关键词检索行 | 以一审案号作正文关键词，一审与其对应二审同时返回（两实测样本 Total=2 与 Total=3，后者含 1 条跨年份同号噪声——同案号不同年案件，噪声极少但非零）；叠加 caseClassName=民事二审 后仅返回二审（Total=1），可直接锁定 | CaseFlag（二审案号）＋Url | 单次返回约8万字符量级，上下文成本高；无分页；fulltext 存在跨年份数字子串噪声（实测复测样本出现 1 条） | 实测 |
| 案号精确定位 | `case_number_recognition.anhao_recognition` | text（含案号的法律文本） | text、start/end、gid、caseFlag（标准化案号，全角括号转半角）、court、title、url、lastInstanceDate | 元数据＋pkulaw.com/pfnl/ 原文链接，不含裁判内容 | 稳定案例身份＋原文溯源链接（人工核验路径） | gid；url | 仅识别与标准化，不返回裁判内容 | 实测 |
| 评分材料（`case_scoring_material`） | 无独立详情工具 | — | 现有工具（search_case、get_case_list、anhao_recognition、law_recognition、search_article/get_article、add-doc-link.get_linked_content）中无案例详情或全文工具 | — | 评分材料只能从搜索结果内置的 ascertain/identified/referee_result 及 get_case_list 各字段获得 | — | ascertain 按审级差异：一审案件含完整查明事实；二审案件仅"本院对一审法院查明的事实予以确认"，查明事实与诉请答辩无法从该来源补足 | 实测（工具清单为实际暴露 schema） |
| 法院说理（`case_reasoning`） | `search_case` / `get_case_list` 返回的 identified | — | identified 字段 | 法院连续原文（实测完整） | 裁判理由原文；quote_locator 可用"identified 字段" | gid＋url | 长度受返回裁剪约束未见文档说明 | 实测 |
| 结构化筛选 | `search_case`、`get_case_list` 各过滤参数 | 见上 | — | — | 案件类型/文书类型/法院/省份/日期/参照级别过滤 | — | 无案由、审级、审判程序参数 | 官方文档（schema）；实测（未逐项组合过滤） |

### 2.3 威科先行（wk-workbuddy）

案例套餐额度曾耗尽（`search_case`、`search_case_keyword` 均返回 `quota_exhausted`），全部能力仅依据官方文档，未实际验证。2026-09-02 连接状态显示已恢复（connected），但当日两轮探测（不同会话）中两工具均未在工具列表实际暴露，无法执行确认调用——连接状态与工具暴露不一致。工具实际暴露后按 1.1 以一次最小调用确认。

| 阶段 | 工具 | 主要参数 | 实际或文档字段 | 内容属性 | 可提供的信息 | 传递标识 | 限制 | 证据状态 |
|---|---|---|---|---|---|---|---|---|
| 语义检索 | `search_case` | question（自然语言）；output_format(text/json) | 文档 items[]：title、documentNumber、courtText、judgmentDate、causeOfActionText、caseFactSummary、courtOpinion、judgedResultDatabase、url、semanticHighlight（语义命中附加字段可能追加） | 文档自述"长文本可能被截断，来源链接可用于查看完整内容"；caseFactSummary/judgedResultDatabase 按命名与文档定位为数据库整理；courtOpinion 是否法院连续原文、是否截断均无法判断 | （文档）简介卡＋案情摘要＋本院认为＋裁判结果＋来源链接 | documentNumber（案号）；无详情接口可传递 | 无过滤参数（仅 question）；截断风险；无字段定向 | 官方文档；未验证（额度耗尽） |
| 关键词检索 | `search_case_keyword` | query（空格分隔关键词，可含案号）；start_date/end_date（YYYY.MM.DD 或 *）；output_format | 文档载明输出结构与 search_case 相同 | 同上，无法判断 | （文档）关键词/案号定位＋同上字段 | documentNumber | 仅日期范围过滤；案号作为 query 的精确性未验证 | 官方文档；未验证（额度耗尽） |
| 案号精确定位 | `search_case_keyword`（query=案号） | 文档示例支持 | 同上 | 未验证 | 未验证 | 未验证 | 案号混入空格分词的精确性未验证 | 官方文档（示例）；未验证 |
| 评分材料（`case_scoring_material`） | 无独立工具 | — | 文档未载明详情接口 | — | （文档）搜索结果即内置 caseFactSummary＋courtOpinion＋judgedResultDatabase，无后续补充取得路径 | — | 信息取得止步于搜索结果单层 | 官方文档；未验证 |
| 法院说理（`case_reasoning`） | `courtOpinion` 字段（搜索结果内） | — | 同上 | 文档标注"本院认为"，但内容属性（法院连续原文/数据库摘要/是否截断）未验证，字段名本身不构成证据属性 | （文档）法院说理参考 | url（来源链接，文档称可查完整内容） | 文档自述可能截断 | 官方文档；未验证 |
| 结构化筛选 | 不支持（仅日期范围） | — | — | — | 无案由/法院/审级/文书类型过滤 | — | 需结构化筛选时须换用其他 MCP | 官方文档 |

### 2.4 其他已连接来源（简记）

企查查（qcc-legal）、同花顺（fazhi-law）的实测记录见 `docs/MCP案例评分信息能力探测.md`，本档案不复制取证历史。企查查关键词检索摘要含"本院认为≤1500字＋裁判结果"（数据库拼接的法院文书片段），详情"裁判文书完整内容"实为部分章节；同花顺 `case_browser` 支持案号精确取得全文（plaintext）。两家均不作为本档案重点，正式使用前按第一部分 1.1 执行一次最小确认调用。

## 第三部分：供案例检索流程消费的能力映射

本部分只说明各 MCP 可以通过什么路径取得案例检索流程所需的信息，不规定具体案件必须使用哪一家 MCP，不执行评分，不设数据库优先级或固定调用次数。

### 3.1 能力路径对照

| 能力 | 华宇元典 | 北大法宝 | 威科先行 |
|---|---|---|---|
| `case_search` | 语义（case_vector_search）＋关键词（rh_ptal/qwal_search），过滤维度最全 | 语义（search_case）＋关键词（get_case_list） | 语义（search_case）＋关键词（search_case_keyword）（文档） |
| 案号精确定位（调用路径） | ah/id → rh_case_details（实测） | anhao_recognition（身份＋URL，实测） | 案号作 query（文档示例，未验证） |
| `case_scoring_material` | 搜索返回的简介卡与总结即可用于评分；按实际缺口以详情补足（整包覆盖全部要素，实测） | 无详情工具；搜索结果内置（一审样本完整、二审样本缺查明事实与诉请答辩，实测；是否补足由当前 Q 的评价需要决定） | 无详情工具；搜索结果内置（文档，未验证） |
| `case_reasoning` | fxgc；详情 content 中确认属于"本院认为"的部分（实测 fxgc 连续完整） | identified（实测连续完整）＋url 溯源 | courtOpinion（未验证；文档自述可能截断，url 兜底） |

### 3.2 各消费项的取得路径

- **案例简介卡**（案号、名称、法院、日期、案由、文书类型、程序）：华宇语义/关键词检索直接返回；北大法宝 search_case/get_case_list 直接返回；威科按文档于搜索结果返回。三家均可。
- **稳定案例身份**：案号是唯一跨库稳定标识——统一样本（2021）京01民终4509号在北大法宝与华宇元典均成功定位（实测），威科未验证。库内 id：华宇 id（=scid）跨接口跨调用稳定；北大法宝 gid 跨工具稳定但无消费接口（只出不进）；企查查 id 跨调用变化（实测）。长期档案与跨库换源一律以案号为持久标识，库内 id 只作当次取回凭证。
- **评分材料（五个标准信息槽）**：摘要、案件信息与已返回的裁判片段足以支持当前 Q 评分时即可直接使用，额外取得由实际缺口决定。华宇元典搜索返回的简介卡与总结可用于评分，详情整包覆盖全部要素（available，实测）；北大法宝分审级——一审样本可从搜索结果取得查明事实与诉请答辩，二审样本该两项缺失（partial，实测；样本事实，不推导为同类案件均须补取）；威科按文档搜索结果单层供给（unverified）。企查查、同花顺见 2.4。
- **连续法院说理原文**：华宇 fxgc（或详情 content 中经内容确认属于“本院认为”的部分）；北大法宝 identified；两家实测均为法院连续原文。威科 courtOpinion 未验证，文档自述长文本可能截断。数据库摘要（华宇“总结”、编辑要旨、模型概括）不作为说理原文来源。
- **程序和裁判状态**：华宇 spcx/ajlx＋pjjg（含“本判决为终审判决”表述）；北大法宝 TrialStep/referee_result（含终局表述）；两家均可提供程序线索。是否阻断报告准入，仍按案例参考文档的 `admissible|blocked` 规则结合本轮关联程序材料判断。威科无程序字段（文档仅 judgmentDate）。
- **来源定位**：华宇 url（ydzk.chineselaw.com 详情页）；北大法宝 url（pkulaw.com/pfnl 原文页，anhao_recognition 亦可直接取得）；威科 url（文档称可查完整内容）。URL 用于重新定位，不单独决定报告准入。
- **基于一审案号发现二审**：场景为已持有当事人＋一审案号（如 MCP 返回的案件摘要/基本信息卡），探测该案件是否存在对应二审；原理是二审文书正文含"不服……（一审案号）民事判决，向本院提起上诉"，故以一审案号作正文检索可发现二审。北大法宝 `get_case_list(fulltext=一审案号)` 同返一审与二审、噪声极少（复测出现 1 条跨年份同号案件），叠加 caseClassName=民事二审 可直接锁定二审（实测，该场景首选路径）；华宇 `rh_ptal_search(qw=一审案号)` 可召回二审但数字子串噪声重且目标排位随样本波动（第 6～25 位），需 qw 加限定词、top_k=50 并在结果侧按 spcx=二审案件 过滤（实测）；企查查 keyword=一审案号 只命中一审本身（两样本复现），需改用当事人＋案由组合词后按审级过滤（实测）；威科按文档 query 可含案号（未验证）。未命中不等于无二审：文书未公开、库未收录或检索词形态差异均会导致漏检，结论应表述为"未发现对应二审"。

### 3.3 对"候选入队→分批评分→按需补足材料"工作流的支持

- 华宇元典支持完整闭环：搜索出简介卡与总结 → 按实际缺口以详情补足评分要素 → 说理原文就位；详情整包返回无字段定向，补足成本为一次整包调用。
- 北大法宝支持"搜索即材料"的单层模式：搜索结果内置材料足以支持评分时即可就地使用；二审样本的查明事实与诉请答辩缺口属样本事实，是否补足由当前 Q 的评价需要决定（按需以案号经 anhao_recognition 定位原文或换源补足）；适合作为身份核验与溯源来源。
- 威科先行设计上为单层供给（搜索结果直接含说理），但全部能力未验证；额度恢复后按 1.1 以一次最小调用确认。
- 换源补足以案号为钥匙：跨库重新定位同一案例时，先以案号精确定位（华宇详情 ah、北大法宝 anhao_recognition），再取缺失要素，不依赖原库 id。
