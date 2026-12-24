# `design-cli design-workspace +create`

仅在 PC Web 用户触发入画布后，把指定的已有成图创建为一个顶层 IMAGE Item。生成阶段不用本命令。多图可用 [+create-batch](create-batch.md)。

## 命令与输入

Bash：

```bash
design-cli design-workspace +create --canvas-workspace-id "真实WorkspaceID" --input - < item.xml
```

Windows 按 [stdin 模板](README.md#windows-执行约束)。`--input` 只接受 `-`；文件内容由 stdin 提供，不传文件路径或 `@文件`。

```xml
<item type="IMAGE" path="/deliverables/remix" title="作品短名" brief="这张成图的内容描述">
  <size width="1080" height="1440"/>
  <asset url="图像工具返回的真实持久短链"/>
</item>
```

根为 `<item>`，不携带 `item_id`。`type="IMAGE"`、`path`、`title`、`brief`、`size`、`asset` 必须填写；path 以 `/` 开头，尺寸为真实成图像素，title 为短名，brief 为内容描述。XML 属性正确转义。

CLI 不上传图片；已有持久短链直接复用，只有本地图片才用实际上传工具取得地址。单次 input 最大 1MB。CLI 不验证 XML 业务结构，参数或业务错误按 [公共约定](README.md)处理。

## source_ids：声明来源同时决定落位

图片确实由当前画布的已有对象派生时，在 `</item>` 前加入：

```xml
<source_ids><source_id>同一Workspace的真实来源ID</source_id></source_ids>
```

来源可以是已有 Item、Frame 或成员 ID；同批新对象不能作来源。多个来源可重复 `<source_id>`。没有来源时整个标签不写，不能伪造、跨画布或写空 ID。

填来源后新对象紧挨来源落位；不填则由服务端放到新的行。新版本填实际派生的旧图 ID，不照抄旧图的来源。来源只在创建时确定，update 不能改；任何来源解析失败都会导致创建失败。

## 回读与展示

从成功响应 `xml_data` 保存真实 item_id，再执行：

```bash
design-cli design-workspace +get --canvas-workspace-id "真实WorkspaceID" --item-ids "真实ItemID"
```

核对类型 IMAGE、目录、标题、描述、真实尺寸、资产地址及声明来源。只核对写入状态，不检查图片质量。主 Agent 随后以单值调用 `present_files("真实WorkspaceID?item_id=真实ItemID")`；两个 ID 必须属于同一画布。初始化 Workspace 卡片不替代图片 Item 卡片。

响应带 ID，不能复制回 create。写入结果不明先按 [IMAGE 入画布协议](../references/canvas-delivery.md)对账，不重复创建。
