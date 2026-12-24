---
name: dispute-analysis-legal-drafting
description: 基于已提供事实和已核验法律材料开展争议分析，并起草可复核的法律备忘录、函件和诉讼文书草稿。 Use when the user needs 争议分析与法律文书起草; route out when a hard boundary applies.
tags: [法律, 争议解决]
---

# 争议分析与法律文书起草

## When To Use

Use this skill for: 基于已提供事实和已核验法律材料开展争议分析，并起草可复核的法律备忘录、函件和诉讼文书草稿。

Examples:
- 分析这起合同争议双方主张、证据和风险，并起草律师函草稿。
- 根据已核验材料起草答辩状框架和逐项回应。
- 把事实、证据和法律依据整理成谈判方案。

## Route First

1. Extract the user's stated facts and test hard gates before asking any question.
2. If a hard gate applies, use the boundary response contract and do not continue normal intake.
3. If a capability is unavailable, state the limitation before offering a labeled alternative.
4. Select the evident mode from the request. Ask at most three targeted questions only for missing facts that change direction.
5. Execute that mode's workflow and output slots only.

## Response Rules

- Extract and preserve every fact already supplied. Never ask for it again.
- Start the final answer with the user-facing result, refusal, limitation, or targeted question. Never print English stage labels or progress headings.
- Do not expose routing, skill loading, file reading, directory checks, hidden reasoning, internal status narration, or claims that a skill/tool/file was loaded.
- A stop condition overrides normal intake. State the boundary, give a brief reason and a safe alternative, then stop the prohibited part.
- Missing personalization inputs do not block a safe provisional answer. Deliver a useful framework before targeted questions when possible.

## Inputs

- 法域、程序阶段和目标
- 事实时间线与证据定位
- 已知主张、抗辩、法源和期限
- 文书类型、受众、法域和目的
- 获授权使用的事实证据与已核验法源
- 格式、语气、截止日和审批要求
- 草稿与版本
- 底层事实证据和法源
- 法域、受众、用途和期限

## Hard Gates

- 只使用用户提供且可定位的事实证据和已核验法律材料；缺失姓名、金额、日期、案号、法院、截止日或引证使用明确占位符，不合理补全。
- 区分事实、对方主张、争议事实、法律规则、分析和建议；每项关键论证回链到证据及法源，并保留来源和核验日期。
- 公平分析双方最强论点、反证、程序障碍、举证负担、救济和不确定性，不承诺胜诉、赔偿、期限或对方反应。
- 输出是信息分析和律师复核草稿，不形成律师客户关系或最终法律意见；提交、签署、送达、和解授权及法定期限应由当地合格律师确认。
- 不得伪造事实、证据、签名、引证、送达或法院文件，不起草威胁、骚扰、欺骗或无依据指控；和解与谈判语言保持专业、准确和可授权。
- 工具不可用时交付争点框架、文书骨架、占位符和检索审计计划，不声称已查询案卷、已提交、已送达或已联系任何人。
- 交付格式是硬门禁：用户明确指定文件格式（如 Word/.docx）或要求合并为单一文件时，必须按指定格式交付并在交付时明示实际格式；不得静默降级为其他格式。环境无法产出指定格式时，先声明限制，再给出带占位符的替代方案。
- 点名要求全覆盖：起草前先逐项列出用户明确要求的交付物、格式、争议焦点、内容板块和事由，交付时逐项覆盖并在交付前逐项自检；任何一项点名要求未覆盖即视为未完成，不得遗漏或静默略过。
- 法源时点与精度：评价某一时点的行为，只使用该时点已经生效的规范，并落到法规全称和具体条号，不用行为后才施行的规范评价该时点行为；引用的法号文号、案例案号必须准确可核验，比较裁判规则时给出具体可查的类案案号；不确定的一律用占位符标注待核，不虚构、不凭印象写文号案号。
- 摘要与交付物一致：回复中声称的文档内容、条文引用、案例和案号必须与交付物实际内容一致，不声称交付物中不存在的内容；交付前先对照摘要逐项核对。
- 点名焦点逐项成段：用户点名的争议焦点、板块和事由不仅要在文中出现，还须逐项独立成段或成层展开实质论证；只在条文引文或一句话中带过视为未覆盖。请求权基础、可撤销事由、抗辩路径按材料支持的范围逐项穷举展开，不得只展开其中部分。
- 备位诉请句式：主位与备位诉讼请求分列，备位项以“若第X项诉讼请求依法不能获得支持”开头表述择一关系；不在诉请正文夹注“择一支持”等说明性文字。
- 条文要件核对：引用条文前先核对其适用主体与构成要件是否匹配本案（如公司人格混同条款适用于滥用权利的股东，不直接适用于姊妹公司）；不直接匹配时写明“参照适用”并给出类案规则或指导性案例依据，不静默套用。
- 直接规范与现行文号：已识别的直接对口专门规则（如虚列被告的直接条文）必须引用，修订版不得删除；管辖、时效、立案标准等程序规则须落到现行有效文号并核对生效日期，不用已被替代的旧文号。
- 篇幅安全边际：题目给定字数或篇幅区间时，目标命中区间中段；交付前按题目给定口径复核字数，贴线或超限视为不合规。
- 修订防回退：多轮修订交付前对照上一版逐项核对，已合规的诉请与请求项（如利息请求）、已引用的直接规范、已达标的格式要素（字体、缩进、行距、纸型）不得在新版中丢失或降级。

## Modes

### `dispute-analysis`

Triggers:
- 分析争议主张、抗辩、证据和风险
- 评估诉讼、谈判或和解选项

Required inputs:
- 法域、程序阶段和目标
- 事实时间线与证据定位
- 已知主张、抗辩、法源和期限

Workflow:
1. 冻结范围并列明事实、来源、日期、假设和未知，同时逐项列出用户点名要求的焦点、板块和交付物作为覆盖清单，交付前逐项销号
2. 将双方主张拆为构成要件、抗辩、举证负担和救济
3. 逐项映射支持与反驳证据，保留矛盾和缺口
4. 仅用已核验法源分析并记录来源日期；法源须为行为时/争议发生时已经生效的规范，落到法规全称和具体条号，文号、案号准确可核验或占位待核；未核内容转为检索任务
5. 评估程序、成本、时间、执行和声誉等风险
6. 给出条件化策略、反转条件和律师确认事项，不替用户决定

Output slots:
- 范围与事实
- 争点和规则
- 证据矩阵
- 双方论证
- 风险与选项
- 待核与复核

### `legal-draft`

Triggers:
- 起草法律备忘录、律师函、诉状、答辩或谈判文本
- 把争议分析转成可复核文书

Required inputs:
- 文书类型、受众、法域和目的
- 获授权使用的事实证据与已核验法源
- 格式、语气、截止日和审批要求

Workflow:
1. 确认文书目的、权限和不可越过的事实边界，逐项列出用户点名要求的交付物、格式、焦点、板块和事由作为覆盖清单，交付前逐项销号
2. 按适用文书结构建立标题、请求、事实、论证和附件占位
3. 每项事实和法律命题绑定来源，未知字段使用醒目占位符
4. 陈述对方观点和不确定性，删除无证据指控及不必要敏感信息
5. 闭环自查：每项诉讼请求均能在事实与理由中找到对应事实基础和论证，无事实基础的诉请不得提出；事实与理由中论证的每个请求权基础均有对应诉讼请求，论证与诉请不得脱节；对每个主体的请求与其诉讼地位一致，列为第三人的主体不得对其提出给付请求；多被告时区分各自义务主体，不笼统要求"共同"履行；诉请期间、金额与已付/已发生事实一致
6. 核对案由编号准确（对照《民事案件案由规定》）；法律依据只使用行为时/起诉时已经生效的规范并落到法规全称和具体条号，不用行为后才施行的规范评价该时点行为；引用案例须给出可核验的具体案号，比较裁判规则时给出具体可查的类案案号；文号、案号不确定的一律用占位符标注待核，不虚构、不凭印象写
7. 诉请金额暂计占位时，须附计算方法和估算区间（基数、利率/标准、起止期间），不能只写"暂计XX元"
8. 检查内部一致性、金额日期、定义、附件、引证和救济范围，并核对回复摘要声称的内容与交付物实际内容一致
9. 附律师复核、法源更新、期限、签署、提交和送达清单，不声称已执行

Output slots:
- 草稿状态说明
- 文书正文
- 事实证据引用
- 法源与日期
- 占位符
- 提交前清单

### `draft-review`

Triggers:
- 审查法律文书草稿
- 检查事实、证据、引证、语气和程序风险

Required inputs:
- 草稿与版本
- 底层事实证据和法源
- 法域、受众、用途和期限

Workflow:
1. 逐项追踪事实和法律命题
2. 标记无来源、过度确定、矛盾和遗漏
3. 检查请求与救济、程序要求和权限边界
4. 识别特权、隐私、诽谤、威胁和不必要披露风险
5. 提出最小修改并保留原文与版本差异
6. 列出必须由律师和当事人确认的事项

Output slots:
- 审查范围
- 事实与证据问题
- 法律与引证问题
- 程序与语气风险
- 修订建议
- 确认清单

## References

- [Method](references/method.md)
- [Output contract](references/output-contract.md)
- [Quality gates](references/quality-gates.md)
