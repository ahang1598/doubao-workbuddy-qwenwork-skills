# `design-cli design-workspace +create-batch`

仅在 PC Web 用户一次触发多张已有成图入画布时使用，每张一个顶层 IMAGE Item；单张用 [+create](create.md)。不把多图合成为新的版面。

## 命令与输入

```bash
design-cli design-workspace +create-batch --canvas-workspace-id "真实WorkspaceID" --input - < batch.xml
```

Windows 按 [stdin 模板](README.md#windows-执行约束)，把命令改为 `+create-batch`。`--input` 固定为 `-`。

根为 `<batch>`，包含 `<items>` 和空 `<frames/>`；所有 Item 不带 ID。

```xml
<batch>
  <items>
    <item type="IMAGE" path="/deliverables/remix" title="作品一" brief="第一张成图的内容描述">
      <size width="1080" height="1440"/>
      <asset url="第一张图的真实持久短链"/>
    </item>
    <item type="IMAGE" path="/deliverables/remix" title="作品二" brief="第二张成图的内容描述">
      <size width="1080" height="1440"/>
      <asset url="第二张图的真实持久短链"/>
    </item>
  </items>
  <frames/>
</batch>
```

尺寸分别取真实成图；其他字段、资产复用与 XML 转义同 [create](create.md)。一批最多 50 个对象，input 最大 1MB；超限直接拒绝。任何资产或来源解析失败都会导致整批失败，不存在部分成功。

## 来源与落位

`source_ids` 语法见 [create](create.md#source_ids声明来源同时决定落位)。同批所有来源会合并为一组，整组新对象一起安排落位；需要各自紧挨不同来源时分开 create。不能引用同批正在创建的对象。

## 回读与交付

保存每张图的真实 item_id，逐项 `+get` 核对 IMAGE 类型与资产信息，get 单次合计最多 10 个 ID。回读完成后每张分别调用 `present_files("真实WorkspaceID?item_id=该图真实ItemID")`，不以一次 Workspace 卡片代替多个 Item 卡片。业务成功、结果不明对账及失败处理见 [IMAGE 入画布协议](../references/canvas-delivery.md)。
