# `design-cli design-workspace +update-batch`

用于用户触发的 IMAGE 入画布流程中批量修改指定顶层 IMAGE Item 的 path／brief，不自动整理其他图片或参考图。修改条件同 [update](update.md)，不能用来批量编辑图片内容。

```bash
design-cli design-workspace +update-batch --canvas-workspace-id "真实WorkspaceID" --input - < batch.xml
```

Windows 按 [stdin 模板](README.md#windows-执行约束)。`--input` 固定为 `-`。根为 `<batch>`，包含 `<items>` 与空 `<frames/>`；每项带真实 `item_id` 和 `type="IMAGE"`，同一 ID 在一批只出现一次。

```xml
<batch>
  <items>
    <item item_id="第一张真实ItemID" type="IMAGE" path="/deliverables/remix"/>
    <item item_id="第二张真实ItemID" type="IMAGE" path="/deliverables/remix"/>
  </items>
  <frames/>
</batch>
```

一批最多 50 个对象，input 最大 1MB；整批全成或全败，不截断。brief 仅在已核实被外部改图且旧描述失真时修正；不提交空值、图片内容、尺寸、标题、资产和来源。成功后逐项 get 核对，单次最多 10 个 ID。结果不明先在同一画布对账，失败处理见 [IMAGE 入画布协议](../references/canvas-delivery.md)。
