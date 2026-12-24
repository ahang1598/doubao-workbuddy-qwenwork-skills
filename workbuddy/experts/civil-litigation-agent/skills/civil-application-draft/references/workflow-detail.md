# 工作流详述（workflow-detail.md）

## 目录

- [1. Phase 1: 输入验证与路由](#1-phase-1-输入验证与路由)
- [2. Phase 2: 要素抽取与一致性检查](#2-phase-2-要素抽取与一致性检查)
- [3. Phase 3: 差异化处理（TypeSpec驱动）](#3-phase-3-差异化处理typespec驱动)
- [4. Phase 4: 法律依据匹配](#4-phase-4-法律依据匹配)
- [5. Phase 5: 文书组装](#5-phase-5-文书组装)
- [6. Phase 6: 合规校验与风险提示](#6-phase-6-合规校验与风险提示)
- [7. Phase 7: 输出交付](#7-phase-7-输出交付)
- [8. 完整执行流程图](#8-完整执行流程图)

---

> **脚本调用说明**：下文各 Phase 的"脚本调用: `xxx.py`"是设计规格标记，对应脚本在包内未实现。执行时不得查找或调用这些文件，由模型按各 Phase 的规则、检查项与输出要求内联完成（见 `scripts/README.md`）。

## 1. Phase 1: 输入验证与路由

**风险等级**: L1
**脚本调用**: `validate_input.py`
**输入**: 原始用户输入
**输出**: 验证通过的用户输入 + TypeSpec 配置对象 + 降级标记

### 1.1 执行步骤

```
Step 1.1: 接收原始输入
Step 1.2: 验证 application_type 枚举值
         └── 无效 → 拒绝，返回支持列表
Step 1.3: 加载对应的 TypeSpec 配置文件
         ├── type-witness.json (T1)
         ├── type-withdrawal.json (T2)
         ├── type-preservation.json (T3)
         ├── type-party-change.json (T4)
         ├── type-evidence.json (T5)
         ├── type-appraisal.json (T6)
         ├── type-claim-amend.json (T7)
         ├── type-investigation-order.json (T8)
         ├── type-jurisdiction-objection.json (T9)
         ├── type-recusal.json (T10)
         ├── type-evidence-deadline-extension.json (T11)
         ├── type-court-evidence-collection.json (T12)
         ├── type-documentary-production.json (T13)
         ├── type-appraisal-fee-refund.json (T14)
         ├── type-expert-assistant.json (T15)
         ├── type-preliminary-execution.json (T16)
         ├── type-litigation-fee-relief.json (T17)
         ├── type-third-party-intervention.json (T18)
         ├── type-closed-hearing.json (T19)
         ├── type-summary-procedure-objection.json (T20)
         ├── type-small-claims-objection.json (T21)
         └── type-period-extension.json (T22)
Step 1.4: 按 TypeSpec.required_fields 验证必需字段
Step 1.5: 按 input-spec.md §5 执行通用验证规则 (V1-V7)
Step 1.6: 判断降级级别
         ├── 轻量缺失 → 降级级L1 → 继续
         ├── 中度缺失 → 降级级L2 → 继续（带占位符）
         ├── 重度缺失 → 降级级L3 → SOFT_DEGRADED 模式
         └── 关键缺失 → 拒绝 → 要求补充
Step 1.7: 输出验证结果 + 标准化输入对象
```

### 1.2 降级策略详情

| 降级级别 | 判定条件 | 输出模式 | 占位符密度 |
|----------|---------|----------|-----------|
| L0（完整） | 所有必要+推荐字段齐全 | NORMAL | 0% |
| L1（轻度） | 缺少推荐字段（case_number, agent_info 等） | NORMAL + 占位符 | < 10% |
| L2（中度） | 缺少部分必要细节字段 | NORMAL + 大量占位符 | 10%-30% |
| L3（重度） | 缺少 type_specific_fields 关键项 | SOFT_DEGRADED (C) | > 30% |

### 1.3 SOFT_DEGRADED 最小骨架

当触发 L3 降级时，保证以下最小输出（仅 Core 正文）：

```
申请书

申请人：{name}，……（尽可能填充已知信息）。

**请求事项：**

{按 TypeSpec.relief_template 生成，未知变量用 ______ 填充}

**事实和理由：**

{如果 facts_summary 存在则填充，否则写"（待补充申请理由）"}

此致

{court_name}人民法院

申请人(签名)：__________
____年__月__日
```

---

## 2. Phase 2: 要素抽取与一致性检查

**风险等级**: L1
**脚本调用**: `type_classifier.py`（party-change 类型必须调用，其他类型可选）
**输入**: Phase 1 标准化后的输入
**输出**: 标准化要素对象 + 一致性校验报告

### 2.1 执行步骤

```
Step 2.1: 当事人信息标准化
         ├── 统一为 natural_person / legal_entity 两种内部表示
         └── 补充推导字段（如从出生日期推算年龄）

Step 2.2: 时间线提取与校验
         ├── 提取所有日期型字段
         └── 检查时间逻辑一致性（如撤诉日期不能早于起诉日期）

Step 2.3: 子类型识别（按 application_type 分流）
         │
         ├── T4 (party_change):
         │   └── 调用 type_classifier.py
         │       → 匹配 application_subtype 到5种子类型
         │       → 返回子类型特定规则
         │
         ├── T2 (withdrawal):
         │   └── 内联判断：has_settlement ? 和解撤诉 : 普通撤诉
         │
         ├── T3 (preservation):
         │   └── 内联判断：preservation_type → 诉中/诉前/续封/诉讼行为保全/诉前行为保全/解除保全/变更保全标的物
         │
         └── T5 (evidence):
             └── 内联判断：preservation_stage → 诉前/诉中

         ├── T7 (claim_amend):
         │   └── 内联判断：amendment_type → 变更/增加
         │   └── **硬拒绝检查**：
         │       ├── hearing_date 存在且已过法庭辩论？
         │       │   → 是 → 触发 hard_reject_conditions，拒绝生成
         │       │   → 否 → 继续，但标注程序阶段风险
         │
         └── T8 (investigation_order):
             └── 内联判断：litigation_stage → 一审/二审/执行
             └── 称谓映射：一审(原告/被告) / 二审(上诉人/被上诉人) / 执行(申请执行人/被执行人)

         ├── T9 (jurisdiction_objection):
         │   └── 内联判断：objection_type → 地域/级别/专属/协议管辖
         │   └── **硬拒绝检查**：
         │       ├── response_deadline 已过答辩期间？
         │       │   → 是 → 触发 hard_reject_conditions，拒绝生成
         │       │   → 否 → 继续生成
         │
         ├── T10 (recusal):
         │   └── 内联判断：recusal_ground → 四类法定回避情形
         │
         ├── T11 (evidence_deadline_extension):
         │   └── **硬拒绝检查**：
         │       ├── current_deadline 已过举证期限？
         │       │   → 是 → 触发 hard_reject_conditions，拒绝生成
         │       │   → 否 → 继续生成
         │
         ├── T12 (court_evidence_collection):
         │   └── 内联判断：objective_reason_category → 三类客观原因
         │
         ├── T13 (documentary_production):
         │   └── 内联判断：document_category → 三类书证
         │
         ├── T14 (appraisal_fee_refund):
         │   └── **硬拒绝检查**：
         │       ├── 鉴定人已出庭或鉴定意见未被排除？
         │       │   → 是 → 触发 hard_reject_conditions，拒绝生成
         │       │   → 否 → 继续生成
         │
         └── T15 (expert_assistant):
             └── 内联判断：expert_purpose → 鉴定意见质证/专业问题

         ├── T16 (preliminary_execution):
         │   └── 内联判断：execution_category → 3类法定适用范围
         │   └── **硬拒绝检查**：
         │       ├── obligation_clarity 不明确？
         │       │   → 是 → 触发 hard_reject_conditions，降级为骨架
         │       │   → 否 → 继续生成
         │
         ├── T17 (litigation_fee_relief):
         │   └── 内联判断：relief_type → 缓交/减交/免交
         │   └── **硬拒绝检查**：
         │       ├── applicant.type="法人" AND relief_type="exempt"？
         │       │   → 是 → 触发 hard_reject_conditions，免交仅限自然人
         │       │   → 否 → 继续生成
         │
         ├── T18 (third_party_intervention):
         │   └── 内联判断：third_party_type → 无独立请求权第三人
         │
         ├── T19 (closed_hearing):
         │   └── 内联判断：non_public_type → 4类法定不公开情形
         │
         ├── T20 (summary_procedure_objection):
         │   └── 内联判断：objection_ground → 7类不适用情形
         │
         └── T21 (small_claims_objection):
             └── **硬拒绝检查**：
                 ├── has_started_hearing = true？
                 │   → 是 → 触发 hard_reject_conditions，已开庭不可异议
                 │   → 否 → 继续生成

         └── T22 (period_extension):
             └── 内联判断：obstacle_type → 不可抗拒事由/其他正当理由
             └── **时效检查**：
                 ├── obstacle_clearance_date 存在且距申请日超过10日？
                 │   → 是 → 标注⚠️超期风险（非硬拒绝，法院仍可裁量）
                 │   → 否 → 继续生成

Step 2.4: 金额一致性校验（适用于 T2, T3, T7）
         ├── T7: new_claims 总金额 vs original_claims 的变化幅度
         ├── T2: claim_amount vs paid_litigation_fee 的合理性
         └── T3: claim_amount vs property_clues 总价值的比例

Step 2.5: 输出标准化要素对象
```

### 2.2 一致性校验规则

| 校验项 | 规则 | 异常处理 |
|--------|------|----------|
| 日期顺序 | 起诉日期 ≤ 当前日期；申请日期 ≥ 起诉日期 | 标注异常，继续执行 |
| 金额合理性 | 保全金额 ≤ 1.5 × 诉请金额（T3） | 标记超额保全风险 |
| 当事人角色一致性 | 申请人 ≠ 被申请人（同一人不能同时双方） | 拒绝处理 |
| 子类型与字段匹配 | party-change 子类型所需的特有字段是否存在 | 缺失则提示补充 |

---

## 3. Phase 3: 差异化处理（TypeSpec驱动）

**风险等级**: **按 TypeSpec.risk_level 确定**（L2 或 L3）
**脚本调用**: 按 TypeSpec.script_calls 动态加载
**输入**: Phase 2 标准化要素
**输出**: 类型差异化处理结果（事实组织、计算结果、分析结论等）

### 3.1 各类型处理流程

#### T1 证人出庭（risk_level: L2）

```
Step 3.1.1: 组织证人信息块
            → 姓名、关系、联系方式、工作单位等

Step 3.1.2: 构建待证事实描述
            → 将 facts_to_prove 组织成具体、明确的陈述

Step 3.1.3: 评估出庭必要性说明
            → 证人与案件的关联性
            → 证人直接感知事实的能力
            → 出庭接受质证的必要性
```

**输出产物**: witness_block（证人信息块）+ necessity_statement（必要性说明）

#### T2 撤诉（risk_level: L2）

```
Step 3.2.1: 撤诉类型判定
            ├── has_settlement = true → 和解撤诉模式
            └── has_settlement = false → 普通撤诉模式

Step 3.2.2: [和解撤诉] 和解内容整理
            → settlement_content 概要
            → performance_status 分析
            → 执行保障建议生成

Step 3.2.3: [SCRIPT] 退费计算
            → 调用 fee_calculator（如有 claim_amount 数据）
            → 计算：应退金额 = 已缴 - 原应缴×50%

Step 3.2.4: 再诉风险评估
            ├── 和解撤诉+已履行 → 高风险
            ├── 和解撤诉+未履行 → 中风险
            └── 普通撤诉 → 低风险（视时效而定）
```

**输出产物**: withdrawal_type + settlement_summary(可选) + fee_calculation(可选) + re_filing_risk_assessment

#### T3 财产保全（risk_level: **L3**）

```
Step 3.3.1: 保全类型路由
            ├── preservation_type = "litigation" → 诉中财产保全路径
            ├── preservation_type = "pre-litigation" → 诉前财产保全路径
            ├── preservation_type = "renewal" → 续封路径
            ├── preservation_type = "conduct_litigation" → 诉讼行为保全路径
            ├── preservation_type = "conduct_pre" → 诉前行为保全路径
            ├── preservation_type = "lift" → 解除保全路径
            └── preservation_type = "change_target" → 变更保全标的物路径

Step 3.3.2: [SCRIPT] 保全必要性论证
            → 调用 risk_assessor.py
            → 四维度分析：权利基础 / 胜诉可能 / 执行风险 / 紧迫性
            → 输出 necessity_arguments

Step 3.3.3: [SCRIPT] 财产线索梳理与评估
            → 调用 property_assessor.py
            → 按优先级排序：银行存款 > 不动产 > 车辆 > 股权 > ...
            → 评分：具体性 / 可执行性 / 价值匹配度 / 证据支持度
            → 输出 property_clue_table

Step 3.3.4: [内联] 担保方案设计（guarantee_calc.py 为设计规格，未实现前由模型内联计算）
            ├── 诉前：担保额 = 请求保全数额 × 100%（情况特殊的，法院可酌情处理）
            ├── 诉中：担保额 ≤ 请求保全数额 × 30%（上限而非下限；保全财产系争议标的的，≤ 争议标的价值 × 30%）
            └── 依据：《财产保全规定》第5条；法院责令提供担保而不提供的，裁定驳回申请
            → 输出 guarantee_plan（多方案对比）
```

**输出产物**: necessity_arguments + property_clue_table + guarantee_plan + urgency_narrative

> **L3 高风险标注原因**：财产保全涉及实体权利处分（冻结他人财产），且申请错误可能导致赔偿责任。Phase 3 的必要性论证和财产线索评估直接影响申请成败和经济后果。

#### T4 追加/变更当事人（risk_level: **L3**）

```
Step 3.4.1: [SCRIPT] 子类型分类
            → 调用 type_classifier.py（已在 Phase 2 预调用）
            ├── 追加必要共同诉讼人 → 民诉法第135条
            ├── 追加第三人 → 民诉法第59条
            ├── 变更当事人（继承）→ 民诉法解释第73条
            ├── 变更当事人（法人变更）→ 民诉法解释第74条
            └── 变更当事人（权利义务转移）→ 民诉法解释第74条

Step 3.4.2: 构建追加/变更理由
            → 法律关系的关联性
            → 事实依据
            → 法律依据引用
            → 追加/变更的必要性

Step 3.4.3: [SCRIPT] 程序影响分析
            → 调用 impact_analyzer.py
            ├── 诉讼结构影响（人数变化、举证责任变化）
            ├── 管辖影响（是否改变管辖）
            └── 程序期限影响（举证期、答辩期、审限）
            → 输出 impact_analysis_report (JSON)
```

**输出产物**: subtype_classification + change_reasoning + impact_analysis_report

> **L3 高风险标注原因**：追加/变更当事人直接影响诉讼结构和审理走向，可能改变管辖、延长审理周期、增加诉讼成本，且必须在法庭辩论终结前提出。

#### T5 证据保全（risk_level: L2）

```
Step 3.5.1: 保全阶段路由
            ├── preservation_stage = "pre_litigation" → 诉前路径
            └── preservation_stage = "litigation" → 诉中路径

Step 3.5.2: 证据灭失风险评估
            ├── 灭失原因归类：
            │   ├── 证据性质易变（电子数据、生鲜物品等）
            │   ├── 对方行为迹象（威胁销毁、正在删除等）
            │   └── 时间紧迫（保存期满、即将拆迁等）
            └── 风险等级评定：极高/高/中/低

Step 3.5.3: 保全方式选择建议
            ├── 书证 → 查封/复印/拍照
            ├── 物证 → 查封/拍照/录像
            ├── 电子数据 → 电子取证/公证
            ├── 网页内容 → 公证保全/录屏
            └── 现场状态 → 勘验/拍照/录像

Step 3.5.4: 紧迫性与必要性论证
            → 为什么不能等待到正式开庭时再举证
            → 如不立即保全会造成什么难以弥补的损害
            → （诉前）为什么不能先起诉再申请
```

**输出产物**: risk_assessment + preservation_method_recommendation + urgency_argument

#### T6 鉴定/评估（risk_level: L2）

```
Step 3.6.1: 鉴定类型识别
            ├── appraisal_type = "司法鉴定" → 鉴定程序规则
            └── appraisal_type = "评估" → 评估程序规则

Step 3.6.2: 鉴定事项与争点映射
            → 遍历 appraisal_items
            → 每个 item 建立：鉴定事项 ↔ 争议焦点的对应关系
            → 标注解决该争议为何需要专业技术

Step 3.6.3: 鉴定范围界定
            ├── 时间范围（鉴定的基准时间点）
            ├── 空间范围（鉴定的地理/物理范围）
            └── 内容范围（鉴定的技术参数边界）

Step 3.6.4: 材料清单生成
            → 分类：已有材料 / 需补充材料 / 基础材料 / 专业材料
            → 标注每种材料的获取方式和状态
```

**输出产物**: item_dispute_mapping + scope_definition + material_checklist

#### T7 变更/增加诉讼请求（risk_level: L2）

````
Step 3.7.1: [HARD REJECT] 程序阶段校验
            ├── hearing_date 存在且已过法庭辩论？
            │   → 是 → **硬拒绝**，输出拒绝理由+替代方案
            │   └── 否 → 继续处理
            └── hearing_date 不存在？→ 标注⚠️程序阶段未确认，继续生成

Step 3.7.2: 变更类型路由
            ├── amendment_type = "amend" → 变更诉请模式（relief_template_amend）
            └── amendment_type = "add" → 增加诉请模式（relief_template_add）

Step 3.7.3: [内联] 诉请对比分析
            → 遍历 original_claims vs new_claims
            → 识别：金额变化 / 项目变化 / 内容变化
            → 输出 claim_comparison_table（对比表）

Step 3.7.4: [内联] 程序影响分析（5维度）
            ├── 受理范围：新标的额是否超出级别管辖？
            ├── 举证责任：新增诉请需哪些举证要点？
            ├── 举证期限：是否需要申请延长？
            ├── 诉讼费用：补交金额计算（可调用 fee_calculator）
            └── 答辩期限：被告可能要求重新答辩
            → 输出 impact_analysis_report

Step 3.7.5: 变更理由组织
            → 按 narrative_logic 组织事实和理由段落
            → 原诉请列明 → 新诉请列明 → 变更理由 → 法律依据
````

**输出产物**: claim_comparison_table + impact_analysis_report + amendment_narrative

> **特殊机制说明**：
> - T7 无独立处理器脚本，诉请对比和程序影响分析在推理流程中内联完成（与原 skill.md 设计一致）
> - 硬拒绝条件映射到 TypeSpec `hard_reject_conditions` 字段
> - 费用影响计算复用 T2 的 `fee_calculator`（如有标的额变化数据）

#### T8 律师调查令（risk_level: L2）

````
Step 3.8.1: 诉讼阶段识别与称谓映射
            ├── litigation_stage = "first_instance" → 原告/被告
            ├── litigation_stage = "second_instance" → 上诉人/被上诉人
            └── litigation_stage = "enforcement" → 申请执行人/被执行人

Step 3.8.2: [内联] 调查对象类别匹配
            → 遍历 investigation_targets
            → 按 category 匹配 11 类调查对象模板
            → 从 templates/target-categories/investigation-targets.md 加载对应模板
            → 填充具体信息（机构名称、身份证号/信用代码、时间范围等）
            → 输出 investigation_items_list（编号列表）

Step 3.8.3: [内联] 客观原因分类论证
            → 将 objective_reasons 映射到民诉法解释第94条三种情形：
            │   ├── （1）证据由国家有关部门保存，当事人无权查阅调取
            │   ├── （2）涉及国家秘密、商业秘密或个人隐私
            │   └── （3）其他客观原因
            → 标注适用情形（可多选）
            → 输出 objective_reason_analysis

Step 3.8.4: [内联] 证明目的组织
            → 将 proving_purposes 组织为具体陈述
            → 关联案件争议焦点
            → 输出 proving_purpose_statement

Step 3.8.5: 地方规定匹配（如有 local_rules）
            → 按 local_rules（省份）提示适用的地方调查令规定
            → 输出 local_rules_reference（置信度 medium）
````

**输出产物**: investigation_items_list + objective_reason_analysis + proving_purpose_statement + role_mapping

> **T8 特殊机制说明**：
> - 无独立处理器脚本，调查对象匹配和客观原因论证在推理流程中内联完成
> - 11 类调查对象模板为核心差异化资产，存储在 `templates/target-categories/investigation-targets.md`
> - `applicant_role_override: "agent_as_applicant"` 标注律师为申请人而非代理人
> - 诉讼阶段称谓自动适配（一审/二审/执行阶段当事人称谓不同）

---

## 4. Phase 4: 法律依据匹配

**风险等级**: L2
**脚本调用**: `legal_matcher.py`
**输入**: Phase 3 差异化处理结果 + TypeSpec.legal_basis
**输出**: citations_candidates（候选条款清单）

### 4.1 执行步骤

```
Step 4.1: 从 TypeSpec.legal_basis 加载预设依据
           → 这些依据置信度为 high

Step 4.2: [SCRIPT] 自动匹配补充依据
           → 调用 legal_matcher.py
           → 根据 application_type + 子类型 + 关键词匹配
           → 匹配到的依据置信度为 medium

Step 4.3: 依据去重和排序
           → 去除重复条款
           → 按 relevance_score 降序排列

Step 4.4: 置信度标注和适用前提注释
           → 每条依据标注 confidence (high/medium/low)
           → 添加 applicability_note

Step 4.5: 生成 citations_candidates 数组
           → 写入 JSON 元数据
```

### 4.2 匹配策略

| 策略 | 说明 | 置信度 |
|------|------|--------|
| **TypeSpec 预置** | 在 TypeSpec.legal_basis 中预先编写的核心依据 | high |
| **关键词正向匹配** | 按类型+子类型关键词检索法规库 | medium |
| **上下文推断** | 根据案件特征推断可能的适用条款 | low |

### 4.3 重要机制：待确认开关

> **核心原则**：没有用户（律师）确认的依据不进入最终定稿正文的法条引用区域，仅出现在：
> 1. JSON 元数据的 `citations_candidates` 中
> 2. 【说明】部分的参考依据区
> 3. 标注 `[待律师确认]` 标记

---

## 5. Phase 5: 文书组装

**风险等级**: L2
**脚本调用**: `document_assembler.py`
**输入**: Phase 1-4 全部输出 + universal-skeleton.md 模板
**输出**: 申请书正文（Markdown）

### 5.1 执行步骤

```
Step 5.1: 读取 universal-skeleton.md 统一骨架模板
Step 5.2: 读取 TypeSpec.section_order 确定段落顺序
Step 5.3: 按段落顺序逐块填充
           │
           ├── Block 1: 标题 → 固定为"申请书"
           ├── Block 2: 申请人信息 → 从 applicant_info 填充
           ├── Block 3: 代理人信息 → 从 agent_info 填充（如有）
           ├── Block 4: 被申请人信息 → 从 opposing_party_info 填充（如有）
           ├── Block 5: 请求事项 → 按 TypeSpec.relief_template + relief_items 生成
           ├── Block 6: 事实和理由 → 按 TypeSpec.narrative_logic + Phase 3 结果组织
           └── Block 7: 此致落款 → 固定格式

Step 5.4: 占位符替换
           → 将所有 ______ 或 [待补充] 标记保留（不编造）

Step 5.5: 格式检查
           → 确认仅使用**加粗**标记段落标题
           → 确认不含表格/emoji/分隔线等格式
```

### 5.2 变量填充规则

| 变量 | 来源 | 缺失处理 |
|------|------|----------|
| `{court_name}` | 输入 court_name | 必填，缺失则拒绝 |
| `{case_number}` | 输入 case_number | 缺失 → `(××××)……号` |
| `{applicant_info}` | 输入 applicant_info | 尽可能填充，缺字段用占位符 |
| `{date}` | 当前日期或用户指定 | 缺失 → `××××年××月××日` |
| `{type_specific_*}` | Phase 3 输出 | 按 TypeSpec 定义 |

---

## 6. Phase 6: 合规校验与风险提示

**风险等级**: L2
**脚本调用**: `risk_advisor.py`
**输入**: Phase 5 生成的完整草稿
**输出**: 校验通过/降级的申请书正文（风险提示为内部校验，不写入输出）

### 6.1 执行步骤

```
Step 6.1: 格式校验
           ├── 标题是否为"申请书"（或 title_override 值）
           ├── 当事人信息格式是否符合法院标准
           ├── 请求事项是否具体可执行
           ├── 此致落款是否完整
           └── 正文格式合规（仅允许**加粗**，无表格/emoji/分隔线等）

Step 6.2: 程序要点匹配校验
           ├── 举证期限检查（T1/T5/T6）
           ├── 30日起诉期限检查（T3诉前/T5诉前）
           ├── 法庭辩论终结前限制（T4）
           ├── 一审宣判前限制（T2）
           ├── 担保要求检查（T3诉前/T5诉前/T3诉前行为保全）
           ├── 变更保全标的物条件检查（T3 change_target）
           ├── 解除保全法定情形检查（T3 lift）
           ├── 法庭辩论结束前限制 + 硬拒绝条件（T7）
           ├── 举证期限检查（T8）
           └── 调查令有效期 + 调查范围合理性（T8）

Step 6.3: 风险提示（写入 O2 使用指引）
           → 按 TypeSpec.required_risks 逐项检查
           → 如触发 hard_reject，拒绝生成并返回理由
           → 如触发 downgrade_to_skeleton，降级为最小骨架

Step 6.4: 缺口校验
           → 检查所有仍为占位符的字段
           → 确认关键必填字段非空
```

### 6.2 校验 checklist

| # | 校验项 | 通过标准 | 不通过处理 |
|---|--------|---------|-----------|
| F1 | 标题正确 | 为"申请书"（或 title_override 值） | 修正 |
| F2 | 申请人信息完整 | name + 至少一个联系标识 | 标注缺失 |
| F3 | 请求事项可执行 | 包含具体对象/金额/范围 | 提示修改 |
| F4 | 法院名称完整 | 非空且看起来像法院全称 | 提示补充 |
| F5 | 日期存在 | 有日期行（可为占位符） | 补充 |
| F6 | 无编造内容 | 所有不确定处均有占位符 | 修正编造内容 |
| F7 | 格式合规 | 仅含**加粗**，无表格/emoji/分隔线等 | 修正格式 |

---

## 7. Phase 7: 输出交付

**风险等级**: L1
**脚本调用**: 无（内联输出）
**输入**: Phase 6 校验后的申请书正文
**输出**: 申请书正文（Markdown）

### 7.1 交付物

```
┌─────────────────────────────────────┐
│ O1 申请书正文 (Markdown)             │
│                                     │
│ ├─ Block 1-9: 完整草稿              │
│ ├─ Block 10: 法条索引               │
│ ├─ Block 11: 附件清单（条件输出）    │
│ ├─ 仅含**加粗**格式标记             │
│ └─ 不含条件性提示                   │
├─────────────────────────────────────┤
│ ---（物理分隔线）---                │
├─────────────────────────────────────┤
│ O2 使用指引 (Markdown)              │
│                                     │
│ ├─ 风险提示                         │
│ ├─ 需准备材料                       │
│ ├─ 填写说明                         │
│ └─ 免责声明                         │
└─────────────────────────────────────┘
```

### 7.2 格式要求

- 申请书正文 仅使用 `**加粗**` 标记段落标题（`**请求事项：**`、`**事实和理由：**`）
- 申请书正文 不使用表格、分隔线、emoji、代码块、列表符号、链接等 Markdown 格式
- 申请书正文 不包含条件性提示（`（如有）` 等）
- 申请书正文 占位符统一为 `______`（6个下划线）
- 申请书正文 此致后换行，法院名称独占一行
- 使用指引 允许使用完整 Markdown 格式（表格、列表等）
- 申请书正文 与 使用指引 之间用 `---` 分隔线分隔

---

## 8. 完整执行流程图

```
开始
  │
  ▼
[Phase 1] 输入验证与路由 ◄── validate_input.py
  │ 验证字段 / 加载TypeSpec / 降级判定
  │ ✗ 关键缺失 → 拒绝
  ✓ 通过
  ▼
[Phase 2] 要素抽取与一致 ◄── type_classifier.py (T4必须)
  │ 标准化当事人 / 时间线校验 / 子类型识别
  ✓ 通过
  ▼
[Phase 3] 差异化处理 ◄── TypeSpec驱动 + 类型专用脚本
│ 按T1~T22分别执行差异化逻辑
│ T3/T4 标注 L3 高风险
│ T7/T9/T11/T14 含硬拒绝条件检查
│ T8 agent_info 升级为申请人角色
│ T9 title_override="异议书", defendant_as_applicant
  ✓ 完成
  ▼
[Phase 4] 法律依据匹配 ◄── legal_matcher.py
  │ TypeSpec预置(high) + 自动匹配(medium)
  ✓ 完成
  ▼
[Phase 5] 文书组装 ◄── document_assembler.py
  │ 读skeleton → 按section_order填充 → 生成纯正文
  ✓ 完成
  ▼
[Phase 6] 合规校验与风险 ◄── risk_advisor.py
  │ 格式校验 / 程序检查 / 内部风险校验
  │ 校验结果不写入输出，仅控制是否通过/降级
  ✓ 完成
  ▼
[Phase 7] 输出交付
  │ 输出纯 Markdown 正文（Block 1-9）
  │ 仅含**加粗**格式，不含附随内容
  ▼
结束 → 输出申请书正文
```
