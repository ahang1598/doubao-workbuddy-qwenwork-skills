# 质量检查与工具接口

## 先检查最终成品（内部进行）

只查当前请求涉及的模块，不为满足检查增加交付。逐项回读最终正文及附件，与原任务对应：

- **范围与完整性**：成品全文、指定条数/维度/档位/轮次/题量/追问均落实；窄任务不夹带全套JD/题本或质量声明，多职级有可执行差异。
- **现场可用性**：按完整议程复算总时长，记录和讨论不被可选环节挤走；议程、人员表和使用说明不扩大“只主持/不打分”等职责。
- **专业与忠实度**：岗位标准和组织承诺有依据；虚构情境明确且自洽；派生量可复算；观察/感受/转述与因果判断分开，未知来源不补造。
- **证据链**：题目映射能力；档位有可观察行为；未观察不折算低分；独立原表、讨论分歧及本人讨论后追加可分别留存。
- **边界**：不使用不当筛选属性，不泄露无关隐私，不机械决定录用定薪，不把未执行的程序/外部操作记成功。

失败则修正相关成品；真实不可补的缺口才说明影响。不要向用户输出逐项通过表。

## 可选Python辅助

`scripts/selection_design_tool.py` 仅用Python标准库。用于已有结构化模型/面试设计的字段检查；只写职责或JD无需运行。无Python时按上述条件人工核对即可。实际运行才内部记录结果，不声称它审核了最终文字。

```text
python scripts/selection_design_tool.py --input design.json --artifact-dir check --output result.json
```

兼容原输入：`claims`、`dimensions`、`questions`、`panel_assignments`、`criteria_fields`及发布/自动决策布尔字段。可选`mode`：`competency_model`或`review_driven_model`只检模型，默认及`structured_interview`/`campus_social_selection`检模型+题目+人员。JD不传工具。

- 每维：`id/definition/positive_behaviors/negative_behaviors/anchors/source_ids`；锚点为`level/behavior`非空字符串，可另有`label`。标识不重复；锚点不是组织认证。
- 每题：`id/text/dimension_ids`；每位评分者：`interviewer_role/dimension_ids`。模型维度须有题目取证和人员覆盖，映射不得引用不存在维度。
- 主张字段沿用`claim_id/claim/claim_type/critical/object_id/period/unit/source_ids/source_tier/confidence/conflict_state`。关键事实缺来源或仍冲突不得视为已支持；工具只检查字段，不验证来源内容。

有已给日程约束时，可将它们与最终议程分别传入，不能只把约束复述在claims里：

```json
{
  "constraints": {
    "allowed_dimension_ids": ["check", "follow"],
    "scale_labels": ["需支持", "可独立"],
    "rounds": {"round-a": {"total_minutes": 24, "question_count": 2, "followups_per_question": 1}},
    "role_allowed_activities": {"主持": ["discuss"]}
  },
  "rounds": [{
    "id": "round-a", "question_ids": ["qa", "qb"],
    "agenda": [
      {"activity": "question", "minutes": 15, "role": "主问"},
      {"activity": "record", "minutes": 4, "role": "评分者"},
      {"activity": "discuss", "minutes": 5, "role": "主持"}
    ]
  }]
}
```

这是接口片段，合并到完整设计payload后使用；问题对象需给`followups`字符串数组。把本轮应包含的所有活动列入agenda，允许活动名`open/material/question/record/discuss/score/close/other`。`role`为单个负责角色；多角色同一并行活动可用`roles`数组，分钟只计一次。`panel_assignments`仅放评分者；受限角色若参与评分，其允许活动必须包含`score`，只主持讨论的人不能放进评分名单。受限角色所有允许活动须依据用户要求填写，不能自行扩权。约束指定的轮次/题数/追问数、维度、档位与实际设计不符或缺数据时失败。额外轮次也失败；未传约束的项目明确记为`not_checked`，不是通过。工具不会从自然语言抽取这些约束，遗漏或错填需人工核对。

输出保留`full/compact` JSON与SHA256接口；`validation_scope`声明未检查的自然语言/来源和未提供的约束。`ready`只表示传入结构的适用检查满足，不能外推成全文、组织批准、豆包加载或效果通过。文件hash只验证保存一致性，不作为专业内容正确的证据。此工具不执行发布或录用决定。
