# `design-cli design-workspace +workspace-create`

仅在 PC Web 用户点击上画布或明确要求将指定成图放入画布、且当前任务没有有效 Workspace ID 时使用。Mobile 不写入画布。图片生成阶段不创建 Workspace。

## 命令

```bash
design-cli design-workspace +workspace-create --title "同款图片"
```

`--title` 必填，空白视为缺失，退出码 2。该命令不带 `--canvas-workspace-id`；会话上下文由运行时提供，不自造会话 ID。

## 响应与初始化卡片

成功响应的 `xml_data` 含 Workspace 信息，示例：

```xml
<canvas_workspace>
  <canvas_workspace_id>cws_10001</canvas_workspace_id>
</canvas_workspace>
```

实际结构以当前返回为准，读取原始 `canvas_workspace_id`，不使用示例 ID。退出码 0 且业务 `code=0` 才算成功。

由主 Agent 调用 `present_files("真实WorkspaceID")` 展示初始化卡片，再创建用户指定的 IMAGE Item。初始化卡片不代表成图已入画布，每张图仍须 create、get 核对并展示 Item 卡片。CLI 参数只传原始 Workspace ID，不传查询字符串或包装文本。

已有当前任务唯一有效 ID 直接复用；存在多个无法判定归属的 ID 时澄清，不跨任务借用。`+get-workspace` 仅用于查询、恢复或排障。

## 超时与恢复

创建没有幂等：相同 title 重复调用会创建多张画布。超时且未取得 ID 时，仅用已验证的当前会话 [+get-workspace](get-workspace.md) 恢复；无法确认就停止重建并报告。已取得 ID 时后续写入在同一画布对账，不重新创建 Workspace。完整过程见 [IMAGE 入画布协议](../references/canvas-delivery.md)。
