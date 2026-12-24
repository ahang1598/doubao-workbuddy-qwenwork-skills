# `design-cli design-workspace +update`

仅在用户触发的 IMAGE 入画布流程中，修改已核验顶层 IMAGE Item 的 `path` 或 `brief`。它不能修改图片、文字、颜色、尺寸、标题、资产或来源；用户要改图时使用图像工具，新结果仍先直接展示，用户再次触发才入画布。

- `path` 用于用户指定对象的目录迁移，必须以 `/` 开头。
- `brief` 仅在 `+get` 确认对象已被用户或外部流程改动、旧描述失真时修正。Agent 自己创建新版本、用途变化和目录整理不属于该情况。
- 不写属性表示保持，空串会清空；不要提交无意的空值。

```bash
design-cli design-workspace +update --canvas-workspace-id "真实WorkspaceID" --input - < item.xml
```

Windows 按 [stdin 模板](README.md#windows-执行约束)。根为 `<item>`，必须带真实 `item_id` 和 `type="IMAGE"`。只迁移目录的示例：

```xml
<item item_id="真实ItemID" type="IMAGE" path="/deliverables/remix"/>
```

只有满足 brief 修正条件时才追加 `brief="修正后的图片内容描述"`。不提交 size、asset、source_ids 或其他内容字段；服务端忽略不支持字段，不可据成功响应宣称它们已更新。

成功响应会回显完整对象；用 `+get` 核对只有预期元数据改变。退出码、业务码、结果不明对账与重试见 [公共约定](README.md)和 [IMAGE 入画布协议](../references/canvas-delivery.md)。
