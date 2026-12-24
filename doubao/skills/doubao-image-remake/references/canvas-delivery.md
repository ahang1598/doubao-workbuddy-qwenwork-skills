# 用户触发后的 IMAGE 入画布

仅适用于 PC Web 用户点击上画布或明确要求将指定成图放入画布。生成阶段不执行本文件；Mobile 仅直接展示图片。用户要求的竖版画幅不等于移动端宿主。

本协议只搬运已交付图片，不重新设计、不重新生图、不生成其他对象类型。制作方式和图像工具输入由 [主入口](../SKILL.md#3-图像工具使用)决定。

## 1. 确定范围并绑定画布

只处理用户点名的成图，不带入其他候选、参考图或旧版本。同一图片已入当前画布时复用已有 Item，不重复创建。

核验实际 `design-cli`、认证与 `present_files`。已有当前任务唯一有效 Workspace ID 直接复用；多个 ID 无法判定归属时澄清，不借用其他任务。没有 ID 时按 [workspace-create](../cli/workspace-create.md) 创建，读取原始 ID，由主 Agent 调用 `present_files("真实WorkspaceID")` 展示初始化卡片，再写入图片。`+get-workspace` 只用于查询、恢复或排障。

## 2. 取得图片资产地址

`<asset url>` 直接复用图像工具返回的原始持久短链；已有可用短链不重复下载、复制或上传。只有产物仅存为本地图片时，才用当前实际可用的上传工具取得持久地址；CLI 本身不上传文件。无法取得地址时保留已展示图片，说明未入画布，不更换交付类型。

记录每张成图的真实像素宽高，不拿 Prompt 中期望的尺寸冒充输出尺寸。

## 3. 创建 IMAGE Item

每张图片一个顶层 IMAGE Item。将 XML 以 UTF-8 通过 stdin 送入；`--input` 固定为 `-`，不能传文件名。下面是 Bash 示例，Windows 按 [CLI Reference](../cli/README.md#windows-执行约束)使用 Python stdin 模板。

```xml
<item type="IMAGE" path="/deliverables/同款任务目录" title="作品短名" brief="这张成图的内容描述">
  <size width="1080" height="1440"/>
  <asset url="图像工具返回的真实持久地址"/>
</item>
```

```bash
design-cli design-workspace +create --canvas-workspace-id "真实WorkspaceID" --input - < item.xml
```

替换示例值；`path` 以 `/` 开头，同一次任务归入同一目录；`title` 为短名，`brief` 为内容描述，不填成一样。XML 属性正确转义 `&` 与引号。创建请求不带旧 `item_id`。

参考或上一版确实来自同一画布时，在 `</item>` 前声明真实来源：

```xml
<source_ids><source_id>同一Workspace的真实来源ID</source_id></source_ids>
```

只记录本次实际派生来源；无来源省略整个标签，不编造、不跨画布。多图可用 [+create-batch](../cli/create-batch.md)，每张仍独立 IMAGE Item；批内对象不互相引用。

## 4. 回读并展示

使用创建返回的真实 Item ID：

```bash
design-cli design-workspace +get --canvas-workspace-id "真实WorkspaceID" --item-ids "创建返回的ItemID"
```

退出码 0 且业务 `code=0` 才算调用成功。从 `<get_result>` 的 `<items>` 提取对象，逐项核对同一 Workspace 中的 ID、类型 IMAGE、目录、标题、描述、真实尺寸、资产地址与声明来源；不做成图质量检查。

核对通过后，主 Agent 为每张图分别调用：

```text
present_files("真实WorkspaceID?item_id=当前ItemID")
```

单值传入，键名为 `item_id`，问号两侧无空格。初始化卡片不替代各张成图的 Item 卡片。部署不支持 IMAGE Item 卡片时，如实说明图片已写入及所在目录，不反复重试或用其他对象类型冒充。

## 5. 版本与元数据

用户要求改图时先用图像工具产生新图片并直接展示；用户再次触发入画布后才创建新的 IMAGE Item，`source_ids` 记录实际派生的旧对象，不覆盖旧图。

只有用户指定的对象需要迁移目录时才用 [+update](../cli/update.md) 或 [+update-batch](../cli/update-batch.md) 改 `path`，并回读确认。`brief` 仅在确认对象已被用户或外部流程修改、且原描述失真时修正；不因措辞优化或目录整理重写。内容、尺寸、标题、资产地址和来源都不能用 update 修改。

## 6. 失败与对账

- 参数错误先纠正；业务失败保留真实响应，不凭泛化错误猜协议。
- 创建 Workspace 超时且无 ID 时按 workspace-create 的恢复规则处理，无法确认就停止重建。
- 已知 Workspace 的写入超时或结果不明，先在同一 Workspace 用 `+tree`／`+ls`／`+get` 对账，确认未成功且原因已修正后才重试；无法确认就停止写入。
- 同一对象同一步骤最多重试一次；保留已有图片，说明未入画布的部分，不重新生成、上传已有资产或重复创建已成功对象。
