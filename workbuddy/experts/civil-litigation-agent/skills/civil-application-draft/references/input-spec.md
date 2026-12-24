# 输入规格（input-spec.md）

## 目录

- [1. 统一输入模型](#1-统一输入模型)
- [2. 通用字段定义](#2-通用字段定义)
- [3. 当事人信息规范](#3-当事人信息规范)
- [4. 各类型特有字段](#4-各类型特有字段)
- [5. 输入验证规则](#5-输入验证规则)
- [6. 降级策略](#6-降级策略)
- [7. 用户交互格式](#7-用户交互格式)

> **注意**：§4 各类型特有字段（T1-T22 共 22 个子节）已拆分到独立文档 [type-field-definitions.md](type-field-definitions.md)，本文件保留索引引用。

---

## 1. 统一输入模型

所有22类申请共享以下统一输入结构：

```json
{
  "application_type": "枚举值",
  "court_name": "string",
  "case_number": "string (可选)",
  "case_type": "string",
  "applicant_info": { ... },
  "agent_info": { ... (可选) },
  "opposing_party_info": { ... (可选) },
  "facts_summary": "string",
  "relief_items": ["string"],
  "evidence_list": [{ ... }],
  "type_specific_fields": { ... }
}
```

---

## 2. 通用字段定义

### 2.1 application_type（申请类型，**必填**）

| 值 | 类型ID | 中文名称 | 说明 |
|----|--------|---------|------|
| `witness` | T1 | 证人出庭申请书 | 申请通知证人出庭作证 |
| `withdrawal` | T2 | 撤诉申请书 | 申请撤回起诉 |
| `preservation` | T3 | 保全申请书（财产/行为保全/解除保全/变更保全标的物） | 申请财产保全、行为保全、解除保全或变更保全标的物 |
| `party_change` | T4 | 追加/变更当事人申请书 | 申请追加或变更当事人 |
| `evidence` | T5 | 证据保全申请书 | 申请证据保全 |
| `appraisal` | T6 | 鉴定/评估申请书 | 申请司法鉴定或评估 |
| `claim_amend` | T7 | 变更/增加诉讼请求申请书 | 变更或增加诉讼请求 |
| `investigation_order` | T8 | 律师调查令申请书 | 律师因客观原因申请法院开具调查令调取第三方证据 |
| `jurisdiction_objection` | T9 | 管辖权异议申请书（异议书） | 被告对受诉法院管辖权提出异议 |
| `recusal` | T10 | 回避申请书 | 申请审判人员或其他诉讼参与人回避 |
| `evidence_deadline_extension` | T11 | 延长举证期限申请书 | 因客观原因申请延长举证期限 |
| `court_evidence_collection` | T12 | 申请法院调查收集证据 | 因客观原因不能自行收集证据，申请法院调查 |
| `documentary_production` | T13 | 书证提出命令申请书 | 申请责令对方当事人提交其控制的书证 |
| `appraisal_fee_refund` | T14 | 返还鉴定费用申请书 | 鉴定人拒不出庭作证，申请返还鉴定费 |
| `expert_assistant` | T15 | 有专门知识的人出庭申请书 | 申请通知专家辅助人就专业问题提出意见 |
| `preliminary_execution` | T16 | 先予执行申请书 | 追索生活/劳动费用或情况紧急需先予执行 |
| `litigation_fee_relief` | T17 | 缓减免诉讼费申请书 | 交纳诉讼费确有困难 |
| `third_party_intervention` | T18 | 第三人参加诉讼申请书 | 案件处理结果与其有法律利害关系 |
| `closed_hearing` | T19 | 不公开审理申请书 | 涉及离婚或商业秘密需不公开审理 |
| `summary_procedure_objection` | T20 | 简易程序异议书 | 认为不应适用简易程序 |
| `small_claims_objection` | T21 | 小额诉讼程序异议书 | 对适用小额诉讼程序有异议 |
| `period_extension` | T22 | 顺延期限申请书 | 因不可抗拒事由耽误期限 |

> 验证规则：必须为上述22个枚举值之一，否则拒绝处理。

### 2.2 court_name（受理法院名称，**必填**）

- 类型：string
- 示例："北京市朝阳区人民法院"
- 验证：非空，长度 ≥ 4

### 2.3 case_number（案号，**推荐**）

- 类型：string
- 格式建议：(YYYY)法院代码+民初/民终+序号
- 示例："(2026)京0105民初12345号"
- 缺失处理：标注 `(××××)……号` 占位符

### 2.4 case_type（案由，**必填**）

- 类型：string
- 示例："买卖合同纠纷"、"劳动合同纠纷"

### 2.5 facts_summary（案件基本事实摘要，**必填**）

- 类型：string
- 要求：简洁陈述与该申请相关的基本事实
- 长度建议：50~500字

### 2.6 relief_items（请求事项条目，**必填**）

- 类型：array of string
- 要求：每项为一条具体的、可执行的请求
- 数量建议：1~5条

### 2.7 evidence_list（证据清单，**推荐**）

```json
[
  {
    "name": "证据名称",
    "purpose": "证明目的",
    "source_ref": "材料坐标引用（可选）",
    "is_original": true
  }
]
```

### 2.8 procedural_context（程序上下文，**条件必填**）

> **v1.5.0 新增**。程序上下文字段支撑程序型申请的关键判断，按类型标记必填/推荐/可选。

```json
{
  "procedural_context": {
    "procedural_stage": "pre_filing | post_filing | pre_hearing | during_hearing | post_debate | pre_judgment",
    "evidence_deadline": "举证期限届满日期（YYYY-MM-DD）",
    "defense_deadline": "答辩期限届满日期（YYYY-MM-DD）",
    "objection_deadline": "异议提出期限届满日期（YYYY-MM-DD）",
    "hearing_status": "是否已开庭（true/false）",
    "debate_status": "法庭辩论是否已开始/结束（true/false）",
    "has_submitted_defense": "是否已提交答辩状（true/false）",
    "litigation_fee_status": "unpaid | partial | paid | relief_applied",
    "preservation_exists": "是否存在保全措施（true/false）",
    "appraisal_exists": "是否存在鉴定程序（true/false）",
    "jurisdiction_facts": {
      "defendant_domicile": "被告住所地",
      "performance_place": "合同履行地",
      "agreement_clause": "协议管辖条款（如有）"
    }
  }
}
```

#### 按类型的字段必填性标记

| 类型 | 必填字段 | 推荐字段 | 说明 |
|------|---------|---------|------|
| T9 | `objection_deadline`, `has_submitted_defense` | `procedural_stage` | 超答辩期间则硬拒绝 |
| T10 | — | `procedural_stage`, `hearing_status` | 程序开始后回避受限 |
| T11 | `evidence_deadline` | `procedural_stage` | 超举证期限则硬拒绝 |
| T16 | — | `hearing_status`, `litigation_fee_status`, `procedural_stage` | 权利义务明确性需程序信息辅助 |
| T17 | — | `litigation_fee_status` | 已缴费状态影响缓减免理由 |
| T20 | `hearing_status` | `procedural_stage` | 已开庭则异议受限 |
| T21 | `hearing_status` | `procedural_stage` | 已开庭则硬拒绝 |
| T1 | — | `evidence_deadline` | 逾期出庭申请风险提示 |
| T2 | — | `procedural_stage`, `preservation_exists` | 和解撤诉需关注保全处理 |
| T7 | — | `debate_status`, `hearing_status` | 法庭辩论结束后硬拒绝 |
| 其他 | 全部可选 | — | 不影响核心生成逻辑 |

---

## 3. 当事人信息规范

### 3.1 applicant_info（申请人信息，**必填**）

#### 自然人格式

```json
{
  "name": "姓名",
  "type": "自然人",
  "gender": "男|女",
  "birth_date": "××××年××月××日",
  "ethnicity": "民族",
  "workplace": "工作单位和职务或者职业",
  "address": "住址",
  "contact": "联系方式（电话）"
}
```

#### 法人/组织格式

```json
{
  "name": "名称",
  "type": "法人",
  "address": "住所",
  "legal_rep": {
    "name": "法定代表人/主要负责人姓名",
    "title": "职务",
    "contact": "联系方式"
  }
}
```

> **验证规则**：name 和 type 必填。type="自然人"时 gender/birth_date/address 推荐填写；type="法人"时 address/legal_rep.name 推荐填写。

### 3.2 agent_info（委托诉讼代理人信息，可选）

```json
{
  "name": "代理人姓名",
  "firm": "律师事务所名称",
  "contact": "联系方式"
}
```

### 3.3 opposing_party_info（对方当事人信息，按类型要求）

- T2（撤诉）：**必需**（被申请人/被告）
- T3（财产保全）：**必需**（被申请人）
- T4（追加变更当事人）：**必需**（现有当事人）
- T5（证据保全）：**必需**（被申请人）
- T1（证人出庭）：不需要对方当事人
- T6（鉴定评估）：推荐提供
- T7（变更增加诉讼请求）：**必需**（被申请人/被告）
- T9（管辖权异议）：不需要（异议人是被告，直接用 applicant_info）
- T12（法院调查收集证据）：推荐提供（对方当事人信息有助于论证）
- T13（书证提出命令）：**必需**（被申请人是书证持有人/对方当事人）
- T14（返还鉴定费用）：**必需**（被申请人是鉴定人）

---

## 4. 各类型特有字段

### 4.1 T1 证人出庭（type_specific_fields）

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

### 4.2 T2 撤诉（type_specific_fields）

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

### 4.3 T3 财产保全（type_specific_fields）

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

### 4.4 T4 追加/变更当事人（type_specific_fields）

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

### 4.5 T5 证据保全（type_specific_fields）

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

### 4.6 T6 鉴定/评估（type_specific_fields）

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

### 4.7 T7 变更/增加诉讼请求（type_specific_fields）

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

### 4.8 T8 律师调查令（type_specific_fields）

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

### 4.9 T9 管辖权异议（type_specific_fields）

> **T9 角色特殊性**：`applicant_info` 填写的是**被告**（异议人），非传统申请人角色。`title_override: "异议书"` 将标题覆盖为"异议书"。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `objection_type` | enum | 是 | regional(地域管辖)/level(级别管辖)/exclusive(专属管辖)/agreement(协议管辖效力) |
| `proposed_court` | string | 是 | 建议移送的有管辖权法院全称 |
| `jurisdiction_basis` | enum | 是 | statutory(法定管辖)/agreed(协议管辖)/exclusive(专属管辖) |
| `objection_reasons` | string | 是 | 管辖异议的事实和理由 |
| `response_deadline` | string | 推荐 | 答辩期限届满日期（⚠️ 超期则硬拒绝） |
| `has_submitted_defense` | boolean | 推荐 | 是否已提交答辩状（已提交可能视为接受管辖） |

### 4.10 T10 回避（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `target_person` | string | 是 | 被申请回避人姓名 |
| `target_role` | string | 是 | 被申请回避人诉讼地位和身份（如审判员/书记员/鉴定人等） |
| `recusal_ground` | enum | 是 | relationship(关系回避)/interest(利害回避)/other_relation(其他关系)/misconduct(违纪回避) |
| `recusal_reasons` | string | 是 | 申请回避的具体事实说明 |
| `relation_details` | string | 条件* | 关系/利害的具体说明（relationship/interest/other_relation 时必填） |

### 4.11 T11 延长举证期限（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `current_deadline` | string | 是 | 原定举证期限届满日期 |
| `requested_extension_date` | string | 是 | 申请延长至的日期 |
| `extension_reasons` | string | 是 | 申请延长的具体理由 |
| `completed_evidence_status` | string | 推荐 | 已完成举证的情况说明 |
| `extension_reason_type` | enum | 推荐 | objective_obstacle(客观障碍)/awaiting_materials(等待证明材料)/expert_needed(需专家辅助) |

### 4.12 T12 申请法院调查收集证据（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `evidence_name` | string | 是 | 需要调查收集的证据名称及内容描述 |
| `evidence_holder` | string | 是 | 证据持有人/保存单位全称 |
| `objective_reason_category` | enum | 是 | government_saved(国家部门保存)/confidential(涉密/隐私)/other(其他客观原因) |
| `objective_reasons` | string | 是 | 因客观原因不能自行收集的具体说明 |
| `self_collection_attempt` | string | 推荐 | 已尝试自行收集但被拒绝的经过（如有） |
| `importance_to_case` | string | 推荐 | 该证据对案件事实认定的重要性说明 |

### 4.13 T13 书证提出命令（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `document_name` | string | 是 | 书证名称及内容概要 |
| `control_facts` | string | 是 | 书证在被申请人控制之下的事实依据 |
| `production_reasons` | string | 是 | 申请书证提出命令的理由（对案件的重要性） |
| `document_category` | enum | 推荐 | counterpart_made(对方制作)/counterpart_kept(对方保存)/other(其他相关书证) |

### 4.14 T14 返还鉴定费用（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `appraiser_name` | string | 是 | 鉴定人姓名 |
| `appraisal_fee_amount` | number | 是 | 已支付的鉴定费用金额 |
| `non_appearance_facts` | string | 是 | 鉴定人经法院通知拒不出庭的事实 |
| `court_notice_date` | string | 是 | 法院通知鉴定人出庭的日期 |
| `fee_payment_proof` | string | 推荐 | 鉴定费支付凭证信息 |

### 4.15 T15 有专门知识的人出庭（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `expert_name` | string | 是 | 有专门知识的人的姓名 |
| `expert_qualifications` | string | 是 | 专业资质信息（学历/职称/执业资格/工作单位） |
| `expert_purpose` | enum | 是 | appraisal_review(对鉴定意见质证)/professional_opinion(对专业问题提出意见) |
| `expert_purpose_detail` | string | 是 | 出庭就鉴定意见/专业问题提出意见的具体内容 |
| `related_appraisal` | string | 条件* | 涉及的鉴定意见概述（appraisal_review 时必填） |

### 4.16 T16 先予执行（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `execution_category` | enum | 是 | family_maintenance(追索生活费等)/labor_compensation(劳动报酬)/emergency(紧急) |
| `execution_content` | string | 是 | 先予执行的具体内容 |
| `guarantee_info` | object | 是 | 担保信息 { type, name, amount, description } |
| `obligation_clarity` | string | 推荐 | 权利义务关系明确的说明 |
| `respondent_ability` | string | 推荐 | 被申请人有履行能力的说明 |
| `emergency_type` | enum | 条件* | emergency 时必填：stop_infringement/stop_behavior/insurance/social_funds/urgent_funds |
| `emergency_detail` | string | 条件* | emergency 时必填：紧急情况的具体说明 |

### 4.17 T17 缓减免诉讼费（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `relief_type` | enum | 是 | delay(缓交)/reduce(减交)/exempt(免交) |
| `application_amount` | number | 是 | 申请缓/减/免的诉讼费金额 |
| `financial_difficulty_reason` | string | 是 | 经济困难原因说明 |
| `social_security_status` | string | 推荐 | 是否享受低保/社保等 |
| `family_income_info` | string | 推荐 | 家庭收入情况 |
| `hardship_proof_materials` | string | 推荐 | 已有的困难证明材料清单 |

### 4.18 T18 第三人参加诉讼（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `third_party_type` | enum | 是 | no_independent_right(无独立请求权) |
| `legal_interest_description` | string | 是 | 法律上的利害关系说明（案件处理结果如何影响申请人） |
| `involved_party` | string | 推荐 | 案件中与其有利害关系的当事人 |
| `legal_relation_detail` | string | 推荐 | 具体法律关系说明 |
| `litigation_stage` | enum | 推荐 | first_instance/second_instance |

### 4.19 T19 不公开审理（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `non_public_type` | enum | 是 | state_secret(国家秘密)/personal_privacy(个人隐私)/divorce(离婚)/commercial_secret(商业秘密) |
| `application_basis` | enum | 推荐 | statutory(法定不公开)/application(申请不公开) |
| `privacy_content` | string | 是 | 涉密/涉隐私/涉商业秘密的具体内容 |

### 4.20 T20 简易程序异议（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `objection_ground` | enum | 是 | defendant_missing/retrial/numerous_parties/retrial_procedure/public_interest/third_party_revocation/other |
| `objection_reasons` | string | 是 | 不应适用简易程序的具体理由 |

### 4.21 T21 小额诉讼程序异议（type_specific_fields）

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `objection_reasons` | string | 是 | 不应适用小额诉讼程序的具体理由 |
| `case_complexity` | enum | 推荐 | fact_dispute/legal_dispute/evidence_complex/amount_dispute |
| `has_started_hearing` | boolean | 推荐 | 是否已开庭（⚠️ 已开庭则硬拒绝） |

---

## 5. 输入验证规则

### 5.1 必须通过的检查

| # | 检查项 | 规则 | 失败处理 |
|---|--------|------|----------|
| V1 | application_type 枚举校验 | 必须是 T1-T21 之一（见§2.1完整列表） | 拒绝并提示支持列表 |
| V2 | court_name 非空 | 长度 ≥ 4 | 提示补充 |
| V3 | case_type 非空 | 长度 ≥ 2 | 提示补充 |
| V4 | applicant_info.name 非空 | 至少有名称 | 提示补充 |
| V5 | facts_summary 非空 | 长度 ≥ 10 | 提示补充基本事实 |
| V6 | relief_items 非空 | 至少1条 | 提示补充请求事项 |
| V7 | 类型特有字段完整性 | 按 TypeSpec.required_fields 检查 | 缺失字段逐一提示 |

### 5.2 推荐通过但可降级的检查

| # | 检查项 | 规则 | 降级方式 |
|---|--------|------|----------|
| R1 | case_number 格式 | 建议包含年份+法院代码+案号类型 | 使用占位符 `(××××)……号` |
| R2 | 联系方式有效性 | 应包含有效电话号码 | 标注 `联系方式：待补充` |
| R3 | 当事人地址完整性 | 自然人需住址，法人需住所 | 标注 `住/住所：待补充` |
| R4 | 时间逻辑一致性 | 各日期之间无矛盾 | 标注矛盾项并提示 |

---

## 6. 降级策略

### 通用降级表

| 缺失层级 | 缺失内容 | 降级行为 | 输出质量 |
|----------|---------|----------|----------|
| **轻量缺失** | case_number, agent_info, contact | 占位符标注，正常生成其余部分 | ★★★★☆ |
| **中度缺失** | 当事人部分详细信息, evidence_list | 占位符 + 待补充清单，核心段落可用 | ★★★☆☆ |
| **重度缺失** | relief_items 不完整, type_specific_fields 关键项 | SOFT_DEGRADED 最小骨架(C+D+G)，大量占位符 | ★★☆☆☆ |
| **关键缺失** | application_type, court_name, applicant_info.name | 拒绝生成，提示必须补充 | — |

### 各类型特殊降级规则

| 类型 | 特殊降级场景 | 降级行为 |
|------|-------------|----------|
| T1 | 举证期限已届满 | 正常生成 + 🔴 高风险提示 |
| T2 | 无和解信息但有 has_settlement=true | 切换为普通撤诉模式 + 提示 |
| T3 | property_clues 为空 | 生成框架 + ❌ 无法列出具体财产线索 |
| T4 | application_subtype 未指定 | 提示选择子类型，默认用"追加当事人" |
| T5 | preservation_stage=pre_litigation 但缺少 guarantee | 提示诉前保全必须担保 |
| T6 | appraisal_items 为空 | 提示至少需要一个鉴定事项 |
| T7 | amendment_type 未指定 | 提示选择变更或增加，默认用"变更诉讼请求" |
| T7 | original_claims 或 new_claims 为空 | 提示必须提供原诉请和新诉请 |
| T7 | 程序阶段接近/已过法庭辩论 | 🔴 高风险提示：可能不被准许，硬拒绝条件检查 |

---

## 7. 用户交互格式

### 信息不足时的追问清单

当检测到缺失信息时，按以下结构追问：

```
请补充以下信息（标记 □ 为必填，○ 为推荐）：

【基础信息】
□ 受理法院全称
□ 案由
○ 案号

【申请人信息】（{根据applicant_info.type显示对应格式}）
□ 姓名/名称
○ 详细身份信息（见下方）
○ 联系方式

【申请类型专属信息】（{根据application_type动态展示}）
{从 TypeSpec.missing_items_prompts 加载}

【程序信息】（如有适用）
○ 相关期限（举证期限/起诉期限等）
```
