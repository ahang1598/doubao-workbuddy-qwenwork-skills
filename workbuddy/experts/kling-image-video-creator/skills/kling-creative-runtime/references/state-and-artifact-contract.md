# 状态与产物协议

## 工作流状态

```json
{
  "workflow_id": "",
  "workflow_type": "",
  "state_version": 1,
  "stage": "intake | facts | concept | script | assets | prompts | generation | review | assembly | delivery",
  "stage_status": "draft | awaiting_confirmation | confirmed | submitted | ready | blocked | invalidated | delivered",
  "locked_inputs": [],
  "artifacts": [],
  "confirmation_receipts": [],
  "submissions": [],
  "pending_actions": [],
  "blocked_reason": "",
  "allowed_next_actions": []
}
```

`state_version` 每次有效写回加一。下游只更新自己负责的字段，不能静默改写锁定输入。

## 产物登记

```json
{
  "artifact_id": "",
  "type": "brief | facts | script | storyboard | prompt | image | video | audio | subtitle | publishing_pack | assembly",
  "name": "",
  "status": "draft | pending | ready | failed | invalidated | accepted",
  "source_refs": [],
  "locked_attributes": [],
  "dependency_edges": [],
  "submission_key": "",
  "confirmation_receipt_id": "",
  "visual_review": "not_applicable | pending | passed | failed",
  "audio_review": "not_applicable | pending | passed | failed",
  "notes": ""
}
```

## 确认回执

```json
{
  "receipt_id": "",
  "target": "concept | script_and_shots | generation | retry | delivery",
  "target_version": 1,
  "user_action": "confirm | revise | cancel | retry",
  "source": "user_message | confirmation_ui",
  "notes": ""
}
```

模糊评价、沉默、工具提示和此前其他版本的确认不构成当前版本确认。

输入完整的简单任务可将用户明确生成请求登记为 `target=generation`、`source=user_message` 的回执，绑定当前版本、素材与单次任务范围，无需额外确认轮。复杂任务先确认方案、任务数、依赖与停止点；已有明确授权的固定清单不逐项重复确认。只要方案、明确要求先确认、新增计费步骤或重试仍遵循各自授权边界，旧回执不能扩大范围或授权重试。

## 提交记录

```json
{
  "submission_key": "workflow-id:artifact-id:version",
  "step_id": "workflow-id:shot-or-artifact:version",
  "tool": "",
  "task_id": "",
  "status": "not_submitted | submitted | ready | failed | unknown",
  "input_artifacts": [],
  "output_artifacts": [],
  "submitted_once": true,
  "retry_of": ""
}
```

同一个 `submission_key` 不得出现两条已提交记录。`step_id` 是稳定的逻辑步骤，对应本地台账的 `step`/`--step`；一次重试仍沿用原步骤，不能为绕过保护改步骤或新建项目。同一步存在未知、处理中或成功记录时不得再次提交；成功结果直接复用。重试创建新 key，并用 `retry_of` 指回该步骤最近一次失败记录，绑定本次新的用户重试回执。旧台账缺少 `step` 时以原 key 作为步骤标识恢复，不能重新占位。

## 阶段门

- `facts` 未完成：不得确认含事实或声明的正式脚本。
- 需要脚本的复杂任务中，`script` 未确认：不得提交对应高成本生成。简单任务按明确生成请求登记回执，不强制新增脚本确认阶段。
- 输入产物非 `ready/accepted`：不得供下游提交。
- 资源 `ready`：不自动等于 `visual_review=passed` 或 `audio_review=passed`。
- 必需视频、声音、字幕尚未真实装配：不得产生 `assembly=accepted`。
- 有 `pending_actions` 或 `blocked_reason`：不得标记 `delivered`。

## 恢复顺序

`工具/权限 → 输入素材 → 事实与锁定项 → 脚本/分镜 → Prompt → 单项生成 → 视觉/听觉验收 → 装配 → 导出`。只回退到最早失效层，保留其他已接受产物。
