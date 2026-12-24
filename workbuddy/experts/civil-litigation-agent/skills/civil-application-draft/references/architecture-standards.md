# 架构标准（architecture-standards.md）

## 目录

- [1. 法律依据四层化标准](#1-法律依据四层化标准)
- [2. 段落组件池标准](#2-段落组件池标准)
- [3. 免责声明标准模板](#3-免责声明标准模板)

---

## 1. 法律依据四层化标准

每个类型的 `legal_basis` 字段应按以下四层结构组织（后续迭代逐步升级 TypeSpec JSON）：

| 层级 | 字段名 | 说明 | 置信度默认 |
|------|--------|------|-----------|
| **L1 法律** | `primary_basis` | 全国人大及其常委会制定的法律条文 | high |
| **L2 司法解释** | `interpretation_basis` | 最高法院发布的司法解释条文 | high |
| **L3 程序性注意** | `procedural_notes` | 程序要点、期限要求、担保要求等 | medium |
| **L4 地方差异** | `local_variance_notes` | 各地法院实践差异、特殊格式要求等 | medium |

每条依据包含结构化追踪字段：

```json
{
  "article": "民诉法第109条",
  "content_summary": "先予执行的适用范围",
  "applicability_conditions": "权利义务关系明确、不先予执行将严重影响申请人的生活或生产经营",
  "confidence": "high",
  "requires_human_confirmation": false,
  "effective_date": "2024-01-01"
}
```

> **实施策略**：v1.5.0 定义标准框架，v2.0.0 起逐步迭代升级 TypeSpec JSON 中的 `legal_basis` 字段。

---

## 2. 段落组件池标准

所有22类申请书的正文由以下通用段落组件按需组装：

| 组件ID | 组件名称 | 说明 |
|--------|---------|------|
| `titleBlock` | 标题块 | 默认"申请书"，支持 `title_override` 覆盖（T9/T20/T21→"异议书"） |
| `partyBlock` | 当事人信息块 | 申请人/被申请人/代理人，格式按自然人/法人区分 |
| `caseContextBlock` | 案件上下文 | 案号/案由/法院 |
| `reliefBlock` | 请求事项 | 按 TypeSpec.relief_template 生成 |
| `proceduralBasisBlock` | 程序性依据 | 法律条文引用段（程序异议族必选） |
| `factReasoningBlock` | 事实和理由 | 按 TypeSpec.narrative_logic 组织 |
| `evidenceSupportBlock` | 证据支撑 | 证据清单+证明目的 |
| `closingBlock` | 此致落款 | 此致+法院+签名+日期 |
| `citationIndexBlock` | 法条索引 | 按 `[序号]` 标注的法条完整原文（申请书正文 Block 10，始终输出） |
| `attachmentBlock` | 附件清单 | 附件名称+份数（申请书正文 Block 11，证据支撑族/程序异议族条件输出） |
| `instructionBlock` | 【说明】部分 | 写入 使用指引 |
| `riskBlock` | 风险提示 | 写入 使用指引 |
| `disclaimerBlock` | 免责声明 | 写入 使用指引 |

### 按类型族的组件配置

> v2.3.0 起，instructionBlock/riskBlock/disclaimerBlock 写入 使用指引（律师内部参考，不提交法院）。新增 citationIndexBlock（法条索引）和 attachmentBlock（附件清单）写入 申请书正文 。

| 族 | 申请书正文 输出必选组件 | 申请书正文 条件组件 | 使用指引组件 |
|----|---------|---------|---------|
| 证据申请族 | titleBlock, partyBlock, caseContextBlock, reliefBlock, factReasoningBlock, citationIndexBlock, closingBlock | evidenceSupportBlock, attachmentBlock | instructionBlock, riskBlock, disclaimerBlock |
| 程序异议族 | titleBlock, partyBlock, caseContextBlock, reliefBlock, **proceduralBasisBlock**, factReasoningBlock, citationIndexBlock, closingBlock | evidenceSupportBlock, attachmentBlock | riskBlock, disclaimerBlock |
| 诉请调整族 | titleBlock, partyBlock, caseContextBlock, reliefBlock, factReasoningBlock, citationIndexBlock, closingBlock | evidenceSupportBlock, proceduralBasisBlock | instructionBlock, riskBlock, disclaimerBlock |
| 紧急救济族 | titleBlock, partyBlock, caseContextBlock, reliefBlock, factReasoningBlock, citationIndexBlock, closingBlock | evidenceSupportBlock, guaranteeBlock(T3诉前/T16), riskBlock, disclaimerBlock | instructionBlock, riskBlock, disclaimerBlock |
| 费用辅助族 | titleBlock, partyBlock, caseContextBlock, reliefBlock, factReasoningBlock, citationIndexBlock, closingBlock | evidenceSupportBlock | instructionBlock, riskBlock, disclaimerBlock |

> **实施策略**：v1.5.0 定义组件池标准 + 各族配置，v2.0.0 起逐步将 `components` 数组写入 TypeSpec JSON。

---

## 3. 免责声明标准模板（写入 使用指引）

以下免责声明写入 使用指引的免责声明部分，不写入 申请书正文 申请书正文。

```markdown
重要声明：
1. 本技能生成的申请书仅为草稿，不构成正式法律意见。
2. 生成的文书需在律师审核修改后方可提交法院使用。
3. 涉及重大法律决策的申请（如财产保全、撤诉、当事人变更），
   建议由专业律师审核后再行提交。
4. 各地法院可能有特殊格式要求，请以受理法院要求为准。
5. 本技能不替代专业律师判断，具体申请决策应由主办律师根据案件情况独立作出。
6. 引用的法律法规以最新有效版本为准，如有更新请自行核实。
```

---

*最后更新：v2.3.0 (2026-04-08)*
