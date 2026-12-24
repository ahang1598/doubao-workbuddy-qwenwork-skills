# 数据、命令与验收契约

所有 JSON 用 UTF-8。内部文件位于 `<run>/_work/`。Python `load/save` 与 `model_hash` 在 scripts 中可导入。字符索引是 Python Unicode 字符偏移，区间左闭右开，不能按字节、UTF-16 或去空格后的文字计算。

## 源稿与两轮修改

`source.json` 包含 schema、原件路径与 SHA-256、模式以及 paragraphs。每个段落有 id、index、text、role、editable 等元数据。该文件不可修改；表达稿和防御稿由脚本产生，不直接编辑。

每轮清单示例（仅示意结构，位置、文本与哈希必须来自实际稿件）：

```json
{
  "stage": "expression",
  "base_sha256": "实际输入稿 paragraphs 的哈希",
  "edits": [
    {
      "id": "E001",
      "paragraph_id": "p000003",
      "start": 0,
      "end": 20,
      "old": "指定区间的精确原文",
      "new": "改后文字",
      "type": "冗余铺垫",
      "reason": "说明为何可删减及保留了哪些信息"
    }
  ]
}
```

第二轮 stage 是 `defensive`，以 expression.json 为基准，修改 ID 用不同编号。通过 `model_hash(load(path))` 获取哈希。两轮清单修改分别相对各轮输入，不能复用过期偏移。空清单也需按顺序执行。

数字、引用、单位、方向与名称线索变化默认拒绝。若用户要求可能改变这些内容，先向用户展示具体原文、拟议改文和可能影响；只有用户明确确认该项具体改文属于事实更正，并提供或确认事实依据，才可通过 `author_corrections` 逐项授权。每条记录必须含 `edit_id`、`paragraph_id`、与该编辑完全一致的 `before`/`after`、`author_confirmed: true`、用户确认内容 `confirmation` 和更正依据 `fact_basis`。脚本仅放行与这些记录精确对应的令牌差异；同一段落或清单中的其他差异仍须单独授权或拒绝。一般性的“同意润色”或“写得更强”不构成授权。该记录不是语义正确的自动证明，仍须完成全文事实与语义复核。

```json
{
  "author_corrections": [
    {
      "edit_id": "E007",
      "paragraph_id": "p000012",
      "before": "原文中的数值 12",
      "after": "作者确认后的数值 14",
      "author_confirmed": true,
      "confirmation": "用户明确确认该处应为 14",
      "fact_basis": "用户确认表 2 的原始分析值为 14"
    }
  ]
}
```

仅“not/no/未/无”这类否定词因多余非主张免责声明删改时，可填写 `negation_reviews`；这不允许改变事实方向或重要科学否定。键为段落 ID，值含 `classification`（DEFENSIVE/MIXED）、`before`/`after`（该轮精确整段）、`reason`、`preserved_scope`、`issue_id`。模型必须对照证据确认其只是防御措辞并在审计问题中记录同一 issue_id。最终仍须语义验收，不可把此记录当作自动证明。

回填前脚本从基线重放两轮清单；修改目标 JSON、保护标记、段落顺序或历史都不能绕过检查。重新润色应从 source.json 重建两轮稿，使用新运行目录回填，禁止覆盖已有 final.docx。

## 表达评估 assessment.json

`dimensions` 必须含 `boilerplate`、`redundancy`、`naturalness`、`defensive`。每个维度含 before 和 after，各含：

- `level`：0—3；未完成为字符串 pending，交付前不能 pending。
- `reason`：判定依据，零级也要说明。
- `evidence`：证据数组。每条 `{paragraph_id, quote, reason}`；quote 必须在对应版本该段落出现。非零等级至少一条。

`issues` 为确认问题和保留限定清单，每项：

```json
{
  "id": "D001",
  "dimension": "defensive",
  "origin": "original",
  "actionable": true,
  "status": "resolved",
  "before_evidence": [{"paragraph_id": "p000003", "quote": "精确原文片段", "reason": "问题依据"}],
  "after_evidence": [{"paragraph_id": "p000003", "quote": "精确成品片段", "reason": "处理后依据"}],
  "verification": "实际阅读成品确认已解决，并说明必要信息如何保留"
}
```

origin：original/after。status：resolved/remaining/author_review/necessary/new；必要限定和待作者项 actionable=false。每个问题只计一次；保留限定也需 before/after 证据。新问题不能留 new 状态交付；解决后保留 origin=after 的记录，不能删记录美化完成率。原稿问题完成率只统计 origin=original 且 actionable=true 的项目。

## 逻辑审查 logic_review.json

顶层 `checked_dimensions` 为 `["L1","L2","L3","L4"]`；`before_summary` 和 `after_summary` 分别描述实际审查范围与结果。

`before_lead_reviews` 与 `after_lead_reviews` 逐条覆盖对应逻辑线索，每项 `{id, verdict, reason}`。verdict 为 confirmed/reasonable_difference/author_review。确认或待作者判断的线索还必须列入 issues，并用 `issue_ids` 数组关联问题编号；合理差异无需关联。原稿和成品同一线索须正确对应，不因局部 ID 恰好相同而当成同一问题。

`issues` 每项含 id、type（L1—L4）、origin（original/introduced）、status（remaining/resolved/author_review/introduced_fixed）、reason、before_evidence、after_evidence。证据结构同上。待确认和仍存在的问题必须有成品位置；已解决项说明为什么；润色新错误只能在已修复后交付。

## 结构复核 structure_review.json

包含 `executed: false`、`conclusion`、`suggestions`。无需调整也解释结构为何合适。

每条建议含 id、evidence（成品原文依据）、problem、proposal、impact、author_action。逐条说明当前问题、如何调整、对论证的影响，以及作者需补证据/确认的事项。报告统一声明仅建议，未执行。

## 成品验收 acceptance.json

实际读取成品、逐一核对全部改动并查看全部渲染页后填写：

```json
{
  "output_sha256": "当前 final.docx 的 SHA-256",
  "semantic_status": "PASS",
  "caveat_review": "科学范围、不确定性、局限及不利结果保留的具体复核结论",
  "paragraph_reviews": [
    {"paragraph_id": "p000003", "status": "PASS", "evidence": "该段实体—指标—数值—条件—方向和限定条件的实际核对依据"}
  ],
  "visual_review": {
    "status": "PASS",
    "renderer": "Microsoft Word",
    "method": "打印布局中逐页检查并保存页面截图",
    "page_count": 1,
    "notes": "成品全页版面检查结论",
    "pages": [
      {"path": "本页截图的绝对路径", "sha256": "截图哈希", "status": "PASS", "notes": "本页实际检查结果"}
    ]
  }
}
```

paragraph_reviews 必须恰好覆盖所有净改动段落；没有净改动时为空。pages 必须覆盖成品全部页面，优先使用 Microsoft Word 打印布局截图；不能拿无关图片或复制同一页凑数。记录实际查看器及检查方式。哈希门禁只能防止过期，不能证明模型真的看过页面；执行者必须诚实记录。视觉无法完成则停止交付，不填写虚假 PASS。

## 最终命令

```text
python scripts/workflow.py refresh <run>
python scripts/reassemble.py <run>/_work/source.json <run>/_work/defensive.json <run>/final.docx --verification <run>/_work/verification.json
python scripts/workflow.py finalize <run>
```

第二步后必须实际读取并渲染验收，再执行 finalize。交付就绪以当前 `_work/delivery.json` 和文件哈希为准，不以磁盘上存在 final.docx 或控制台旧 PASS 为准。
