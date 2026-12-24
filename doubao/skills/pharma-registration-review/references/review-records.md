# 统一审核台账

证据台账、审核记录和修改复查是同一套内部工作记录，用于模型审核、复核及组织成果；用户要求交付这些记录文件时才作为附件提供。要求“记录调整项”或“说明理由”不等于要求一份独立台账，呈现位置按[交付与复核](delivery.md)处理。正式报告从中组织所需内容，不能因运行检查脚本而额外交付台账。沿用文献子Skill的[来源索引](atomic-skills/medical-evidence-extract/references/source-index-contract.md)，补充检查项、发现和修改复查，跨阶段不重编号。简单任务在现有对照表保留必要信息即可。

## 来源与依据

`sources`记录附件和实际取得的原文：`id`、`identity`（文件名/真实链接）、`version`、`role`（original/supplementary/output）、`read_status`（read/partial/failed/not_attempted）、`read_scope`。补充资料另编号，以related_source_id关联原版本，不修改原附件身份。哈希仅实际计算后填写；indexed只是提取，核对相关内容后才登记read。

定位用实际章节、表/图/脚注、PDF物理页及可得印刷页、Excel工作表与单元格、JSON精确字段路径。DOCX XML段落号不能冒充渲染页码；版本变化后重核位置。

`evidence`按具体要求/断言记录：`id`、`source_id`、`locator`、`quote`（实际原文）、`requirement`、`verification_status`（checked/not_checked/conflict）、`applicability`（applicable/unresolved/not_applicable）。需要时加object_id、剂型/规格/批次、原始值/单位和条件，保留表列归属，不跨对象拼接。网页找到不等于原文已读；内容、效力、适用性分别核，必要时拆成多条记录。

字段状态沿用extracted/not_reported/not_read/read_failed/not_verified，空值、0、false和未报告分别处理。范例、占位、拟议实验分别标记example/placeholder/proposed，不能支持本品已完成事实。

Skill说明及历史反馈不是当前法规原文。内部技术基准也可支持一致性问题，但不因此升级为法定义务。

## 问题与覆盖

`findings`一项一个ID：`kind`（defect/query/recommendation/format）、`source_id`、`locator`、`quote`、`description`、`evidence_ids`、`action`、`closure_status`（open/closed）。defect须有已核实且适用的依据，可按约定给A/B/C内部等级；其他类别不混进缺陷数。关联发现以ID连接，不重复计数同一缺陷。

待核实项写缺什么、为什么影响判断、查询渠道和关闭条件。闭环要回查当前文件和关联位置，不能只写已修改；复核人仅填真实完成者。

`coverage`记录本轮维度及状态：checked_clear/issues_found/partial/not_reviewed/not_applicable。部分读取时不写该维度已查无缺陷。`summary.readiness`可为ready/needs_changes/limited，仅表示本轮内部预审。

## V2：逐项检查、看图及修改复查

新任务使用`schema_version: 2`；V1仍可读取。`task.checklist_ids`声明本轮选定的逐项检查，`task.verification_ids`声明交付前必须完成的复查。按[任务清单](task-checklists.md)选择，不把所有分支强加给每项任务。

- `checklist`：id、requirement、status（同coverage）、evidence_ids、finding_ids、note。已查无问题也要有原文依据；issues_found关联实际发现；partial说明已读范围和缺口；not_applicable写理由。检查范围从任务及适用要求取得，不能只列已经找到的问题。
- `visuals`：按[页面图像核验](visual-review.md)保留原件、页码、区域、图片及真实读取状态。依赖图像的发现加visual_basis_required和visual_ids；只生成图片而未查看不能确认缺陷。
- `findings`可加change_status（proposed/applied/verified）、verification_ids、closure_criteria及reviewer。只有回读输出并检查通过后才能标verified或closed。关闭状态/复核人按任务展示，不强迫初审报告多交一套追踪表。
- `verifications`：id、finding_id（如有关联）、artifact_source_id、locator、check、status（passed/failed/not_checked）、observed、method。实际输出登记为role=output；复查要记录看到的结果，不只写“已改”。覆盖改动、表号/章节引用、汇总去重、单位换算、双语说明与成稿、标记/修订/批注和受影响页面。

V2的evidence与findings均保留quote；sources保留role和version（未知如实写未知）。需分级统计时为defect记录内部等级；其他任务可不分级。重复发现合并或关联后再计数。ready不得与未完成检查、开放问题或失败复查同时存在。

报告是此台账的按需呈现：通用字段为原文位置、原文、问题、依据/对照、修改方向。结构和附加字段服从用户任务；原件批注模式不强制另交报告，表格字段不代表法定格式。

## 机器检查输入示例

此例只是结构说明，不是产品或法规事实。实际来源和定位必须从本轮资料取得。

```json
{
  "task": {"mode": "review"},
  "sources": [
    {"id": "S1", "identity": "技术要求V2.docx", "version": "V2", "read_status": "read", "read_scope": "2.1"},
    {"id": "S2", "identity": "说明书V3.docx", "version": "V3", "read_status": "read", "read_scope": "性能章节"}
  ],
  "evidence": [
    {"id": "E1", "source_id": "S1", "locator": "2.1", "requirement": "同一指标基准限度及单位已核对", "verification_status": "checked", "applicability": "applicable"}
  ],
  "findings": [
    {"id": "F1", "kind": "defect", "source_id": "S2", "locator": "性能章节", "quote": "实际原文摘句", "description": "同条件同单位指标与基准不一致", "evidence_ids": ["E1"], "severity": "B", "action": "核准基准并同步指标", "closure_status": "open"}
  ],
  "coverage": [{"dimension": "指定指标一致性", "status": "issues_found"}],
  "summary": {"readiness": "needs_changes", "defect_counts": {"A": 0, "B": 1, "C": 0}}
}
```

`check_review.py`检查结构、引用、状态和计数，不能验证填写的read/checked是否真实，也不判定技术或法规正确，必须回查原文。
