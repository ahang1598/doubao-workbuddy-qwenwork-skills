# 各类型特有字段定义（type-field-definitions.md）

> 本文件从 input-spec.md §4 拆分而来，包含 T1-T22 全部 22 类申请的 type_specific_fields 完整定义。

---

## 4.1 T1 证人出庭（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `witness_name` | string | 是 | 证人姓名 |
| `witness_contact` | string | 推荐 | 证人联系方式 |
| `witness_relation` | string | 推荐 | 证人与当事人关系 |
| `witness_id` | string | 可选 | 证人身份证号 |
| `witness_workplace` | string | 可选 | 证人工作单位及职务 |
| `witness_address` | string | 可选 | 证人住址 |
| `facts_to_prove` | string | 是 | 待证事实（具体明确） |
| `hearing_date` | string | 可选 | 已通知的开庭日期 |
| `evidence_deadline` | string | 推荐 | 举证期限届满日期 |

---

## 4.2 T2 撤诉（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `withdrawal_reason` | string | 是 | 撤诉原因说明 |
| `has_settlement` | boolean | 是否有和解协议 | 决定使用普通撤诉或和解撤诉模式 |
| `settlement_content` | string | 条件* | 和解协议主要内容（has_settlement=true 时必填） |
| `performance_status` | enum | 可选 | 未履行/部分履行/已履行 |
| `performance_deadline` | string | 可选 | 履行期限 |
| `claim_amount` | number | 推荐 | 诉讼标的金额（用于退费计算） |
| `paid_litigation_fee` | number | 推荐 | 已缴纳诉讼费 |
| `has_preservation` | boolean | 可选 | 是否存在保全措施 |

---

## 4.3 T3 财产保全（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `preservation_type` | enum | 推荐 | litigation(诉中)/pre-litigation(诉前)/renewal(续封) |
| `claim_amount` | number | 是 | 诉请金额/保全标的金额 |
| `property_clues` | array | 是 | 财产线索列表（详见下方结构） |
| `guarantee_info` | object | 推荐 | 担保信息 { type, amount } |
| `urgency_reason` | string | 推荐 | 紧急情况说明 |
| `defendant_status` | string | 可选 | 被申请人经营状况/财产变动情况 |

**property_clues 结构**：
```json
[{
  "type": "bank_account|real_estate|vehicle|equity|other",
  "detail": "具体信息",
  "estimated_value": number,
  "evidence_ref": "【材料XX-P页码】"
}]
```

---

## 4.4 T4 追加/变更当事人（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `application_subtype` | enum | 是 | 追加必要共同诉讼人/追加第三人/变更继承/变更法人变更/权利义务转移 |
| `party_to_add` | object | 是 | 被追加人/变更后当事人信息 |
| `reason_legal_basis` | string | 是 | 法律依据简述 |
| `reason_facts` | string | 是 | 事实依据 |
| `reason_necessity` | string | 是 | 必要性说明 |

**party_to_add 结构**：
```json
{
  "name": "姓名/名称",
  "type": "自然人|法人",
  "role": "原告|被告|第三人",
  "identity": "身份证号/统一社会信用代码（如适用）",
  "address": "住所地",
  "relationship_to_case": "与案件的利害关系说明"
}
```

---

## 4.5 T5 证据保全（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `preservation_stage` | enum | 是 | pre_litigation(诉前)/litigation(诉中) |
| `evidence_type` | enum | 是 | 书证/物证/电子数据/视听资料/现场状态/证人证言 |
| `evidence_description` | string | 是 | 具体证据描述 |
| `risk_of_loss` | string | 是 | 灭失风险说明（为何可能灭失或难以取得） |
| `evidence_location` | string | 推荐 | 证据所在地 |
| `current_status` | string | 可选 | 证据现状描述 |
| `opponent_behavior` | string | 可选 | 对方行为迹象（销毁/篡改等） |
| `time_urgency` | string | 推荐 | 时间紧迫性说明 |
| `guarantee_info` | object | 条件* | 担保信息（诉前保全必填） |
| `alternative_methods` | string | 可选 | 已尝试的其他取证方式及不足 |

---

## 4.6 T6 鉴定/评估（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `appraisal_type` | enum | 是 | 司法鉴定/评估 |
| `appraisal_object` | object | 是 | 鉴定对象 { object_description, object_type } |
| `appraisal_items` | array | 是 | 鉴定事项列表 |
| `existing_evidence` | array | 推荐 | 已有证据材料列表 |
| `appraisal_scope` | object | 可选 | 鉴定范围 { time, geography, content } |

**appraisal_items 结构**：
```json
[{
  "item_description": "鉴定事项描述",
  "purpose": "该鉴定事项要解决的案件争议焦点",
  "reason": "申请鉴定的理由和必要性"
}]
```

---

## 4.7 T7 变更/增加诉讼请求（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `amendment_type` | enum | 是 | amend(变更诉讼请求) / add(增加诉讼请求) |
| `original_claims` | array | 是 | 原诉请列表 [{claim, amount}] |
| `new_claims` | array | 是 | 新诉请列表 [{claim, amount, reason}] |
| `amendment_reason` | string | 是 | 变更/增加的事实和理由 |
| `filing_date` | string | 推荐 | 立案日期（用于判断程序阶段） |
| `hearing_date` | string | 推荐 | 开庭/法庭辩论日期（用于程序阶段校验） |
| `evidence_list` | array | 推荐 | 支持变更理由的新证据清单 |

**original_claims / new_claims 结构**：
```json
[{
  "claim": "诉请描述（如'支付货款100万元'）",
  "amount": "金额（可选，如'100万元'）"
}]
```

---

## 4.8 T8 律师调查令（type_specific_fields）

> **T8 角色特殊性**：agent_info 为核心申请人（律师），applicant_info 为委托人。T8 的 agent_info 必填且需额外提供 `lawyer_license_no`。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `lawyer_license_no` | string | 是 | 律师执业证号 |
| `accompany_person` | string | 否 | 随行调查人姓名及身份（实习律师/助理） |
| `investigation_targets` | array | 是 | 调查对象清单（详见下方结构） |
| `objective_reasons` | string | 是 | 申请调查令的客观原因（民诉法解释第94条三种情形） |
| `proving_purposes` | string | 是 | 调取证据拟证明的案件关键事实 |
| `litigation_stage` | enum | 是 | first_instance / second_instance / enforcement |
| `local_rules` | string | 推荐 | 适用省份（用于匹配地方调查令规定） |

**investigation_targets 结构**：
```json
[{
  "category": "bank|market_supervision|real_estate|social_security|vehicle|education|police|tencent|hospital|insurance|civil_affairs",
  "target_org": "调查对象机构全称",
  "target_person": "被调查主体名称",
  "id_number": "统一社会信用代码/身份证号码",
  "scope": "具体调取内容描述",
  "period": "起始日期 至 截止日期（如适用）"
}]
```

> 调查对象模板见 `templates/target-categories/investigation-targets.md`，覆盖 11 类常见调查对象。

---

## 4.9 T9 管辖权异议（type_specific_fields）

> **T9 角色特殊性**：`applicant_info` 填写的是**被告**（异议人），非传统申请人角色。`title_override: "异议书"` 将标题覆盖为"异议书"。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `objection_type` | enum | 是 | regional(地域管辖)/level(级别管辖)/exclusive(专属管辖)/agreement(协议管辖效力) |
| `proposed_court` | string | 是 | 建议移送的有管辖权法院全称 |
| `jurisdiction_basis` | enum | 是 | statutory(法定管辖)/agreed(协议管辖)/exclusive(专属管辖) |
| `objection_reasons` | string | 是 | 管辖异议的事实和理由 |
| `response_deadline` | string | 推荐 | 答辩期限届满日期（⚠️ 超期则硬拒绝） |
| `has_submitted_defense` | boolean | 推荐 | 是否已提交答辩状（已提交可能视为接受管辖） |

---

## 4.10 T10 回避（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `target_person` | string | 是 | 被申请回避人姓名 |
| `target_role` | string | 是 | 被申请回避人诉讼地位和身份（如审判员/书记员/鉴定人等） |
| `recusal_ground` | enum | 是 | relationship(关系回避)/interest(利害回避)/other_relation(其他关系)/misconduct(违纪回避) |
| `recusal_reasons` | string | 是 | 申请回避的具体事实说明 |
| `relation_details` | string | 条件* | 关系/利害的具体说明（relationship/interest/other_relation 时必填） |

---

## 4.11 T11 延长举证期限（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `current_deadline` | string | 是 | 原定举证期限届满日期 |
| `requested_extension_date` | string | 是 | 申请延长至的日期 |
| `extension_reasons` | string | 是 | 申请延长的具体理由 |
| `completed_evidence_status` | string | 推荐 | 已完成举证的情况说明 |
| `extension_reason_type` | enum | 推荐 | objective_obstacle(客观障碍)/awaiting_materials(等待证明材料)/expert_needed(需专家辅助) |

---

## 4.12 T12 申请法院调查收集证据（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `evidence_name` | string | 是 | 需要调查收集的证据名称及内容描述 |
| `evidence_holder` | string | 是 | 证据持有人/保存单位全称 |
| `objective_reason_category` | enum | 是 | government_saved(国家部门保存)/confidential(涉密/隐私)/other(其他客观原因) |
| `objective_reasons` | string | 是 | 因客观原因不能自行收集的具体说明 |
| `self_collection_attempt` | string | 推荐 | 已尝试自行收集但被拒绝的经过（如有） |
| `importance_to_case` | string | 推荐 | 该证据对案件事实认定的重要性说明 |

---

## 4.13 T13 书证提出命令（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `document_name` | string | 是 | 书证名称及内容概要 |
| `control_facts` | string | 是 | 书证在被申请人控制之下的事实依据 |
| `production_reasons` | string | 是 | 申请书证提出命令的理由（对案件的重要性） |
| `document_category` | enum | 推荐 | counterpart_made(对方制作)/counterpart_kept(对方保存)/other(其他相关书证) |

---

## 4.14 T14 返还鉴定费用（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `appraiser_name` | string | 是 | 鉴定人姓名 |
| `appraisal_fee_amount` | number | 是 | 已支付的鉴定费用金额 |
| `non_appearance_facts` | string | 是 | 鉴定人经法院通知拒不出庭的事实 |
| `court_notice_date` | string | 是 | 法院通知鉴定人出庭的日期 |
| `fee_payment_proof` | string | 推荐 | 鉴定费支付凭证信息 |

---

## 4.15 T15 有专门知识的人出庭（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `expert_name` | string | 是 | 有专门知识的人的姓名 |
| `expert_qualifications` | string | 是 | 专业资质信息（学历/职称/执业资格/工作单位） |
| `expert_purpose` | enum | 是 | appraisal_review(对鉴定意见质证)/professional_opinion(对专业问题提出意见) |
| `expert_purpose_detail` | string | 是 | 出庭就鉴定意见/专业问题提出意见的具体内容 |
| `related_appraisal` | string | 条件* | 涉及的鉴定意见概述（appraisal_review 时必填） |

---

## 4.16 T16 先予执行（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `execution_category` | enum | 是 | family_maintenance(追索生活费等)/labor_compensation(劳动报酬)/emergency(紧急) |
| `execution_content` | string | 是 | 先予执行的具体内容 |
| `guarantee_info` | object | 是 | 担保信息 { type, name, amount, description } |
| `obligation_clarity` | string | 推荐 | 权利义务关系明确的说明 |
| `respondent_ability` | string | 推荐 | 被申请人有履行能力的说明 |
| `emergency_type` | enum | 条件* | emergency 时必填：stop_infringement/stop_behavior/insurance/social_funds/urgent_funds |
| `emergency_detail` | string | 条件* | emergency 时必填：紧急情况的具体说明 |

---

## 4.17 T17 缓减免诉讼费（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `relief_type` | enum | 是 | delay(缓交)/reduce(减交)/exempt(免交) |
| `application_amount` | number | 是 | 申请缓/减/免的诉讼费金额 |
| `financial_difficulty_reason` | string | 是 | 经济困难原因说明 |
| `social_security_status` | string | 推荐 | 是否享受低保/社保等 |
| `family_income_info` | string | 推荐 | 家庭收入情况 |
| `hardship_proof_materials` | string | 推荐 | 已有的困难证明材料清单 |

---

## 4.18 T18 第三人参加诉讼（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `third_party_type` | enum | 是 | no_independent_right(无独立请求权) |
| `legal_interest_description` | string | 是 | 法律上的利害关系说明（案件处理结果如何影响申请人） |
| `involved_party` | string | 推荐 | 案件中与其有利害关系的当事人 |
| `legal_relation_detail` | string | 推荐 | 具体法律关系说明 |
| `litigation_stage` | enum | 推荐 | first_instance/second_instance |

---

## 4.19 T19 不公开审理（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `non_public_type` | enum | 是 | state_secret(国家秘密)/personal_privacy(个人隐私)/divorce(离婚)/commercial_secret(商业秘密) |
| `application_basis` | enum | 推荐 | statutory(法定不公开)/application(申请不公开) |
| `privacy_content` | string | 是 | 涉密/涉隐私/涉商业秘密的具体内容 |

---

## 4.20 T20 简易程序异议（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `objection_ground` | enum | 是 | defendant_missing/retrial/numerous_parties/retrial_procedure/public_interest/third_party_revocation/other |
| `objection_reasons` | string | 是 | 不应适用简易程序的具体理由 |

---

## 4.21 T21 小额诉讼程序异议（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `objection_reasons` | string | 是 | 不应适用小额诉讼程序的具体理由 |
| `case_complexity` | enum | 推荐 | fact_dispute/legal_dispute/evidence_complex/amount_dispute |
| `has_started_hearing` | boolean | 推荐 | 是否已开庭（⚠️ 已开庭则硬拒绝） |

---

## 4.22 T22 顺延期限（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `period_to_extend` | string | 是 | 需顺延的具体期限名称（上诉期限/答辩期限/举证期限等） |
| `requested_deadline` | string | 是 | 申请顺延至的具体日期（YYYY-MM-DD） |
| `obstacle_reason` | string | 是 | 耽误期限的不可抗拒事由或其他正当理由说明 |
| `obstacle_type` | enum | 推荐 | force_majeure(不可抗拒事由)/other_proper_reason(其他正当理由) |
| `obstacle_clearance_date` | string | 推荐 | 障碍消除日期（用于验证是否在10日内提出申请） |
| `obstacle_evidence` | string | 可选 | 证明不可抗拒事由或正当理由的材料清单 |

---

*最后更新：v2.3.0 (2026-04-08)*
