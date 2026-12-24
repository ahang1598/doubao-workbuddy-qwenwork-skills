# Design CLI：素材读取与 IMAGE 入画布

本目录是图片做同款场景的命令子集。生成与编辑均使用图像工具；CLI 仅用于读取素材，以及用户触发后的 IMAGE 入画布和相应元数据管理。不要从通用 CLI 的其他能力推导额外生产路线。

用户素材资产用 `design-cli design-asset +get --asset-ids <资产ID>` 解析，见 [素材资产详情](design-asset-get.md)，不需要画布 ID。当前画布素材按需从 `+tree`、`+ls` 定位，再按真实 ID 用 `+get` 读取。取得原图后按 [主入口工具决策表](../SKILL.md#3-图像工具使用)判断是仅反推还是实际传图。

## 画布使用边界

生成前后不主动建画布或写画布，不调用 `present_files`。仅 PC Web 用户点击上画布或明确要求放入指定成图后，执行 [IMAGE 入画布协议](../references/canvas-delivery.md)；Mobile 仅直接展示图片。读取用户指定的现有画布素材不等于授权写入。

已有当前任务唯一有效 Workspace ID 直接复用；没有时才创建并展示初始化卡片。`+get-workspace` 仅用于查询、恢复或排障。多图各自创建 IMAGE Item，并分别回读与展示 Item 卡片。

## 命令一览

命令属于 `design-workspace` domain，命令名中的 `+` 不可省略。陌生命令先查实际 `--help`；本目录不新增 CLI 参数。

| 命令 | 作用 | 说明 |
|---|---|---|
| `+get-workspace` | 查询当前会话是否已有画布 | [参考](get-workspace.md) |
| `+workspace-create` | 用户触发后创建画布 | [参考](workspace-create.md) |
| `+tree` | 查询目录骨架 | [参考](tree.md) |
| `+ls` | 展开一层目录和摘要 | [参考](ls.md) |
| `+get` | 读取明确 ID 的对象 | [参考](get.md) |
| `+create` | 创建一个 IMAGE Item | [参考](create.md) |
| `+create-batch` | 原子创建多个 IMAGE Item | [参考](create-batch.md) |
| `+update` | 修改指定顶层 IMAGE 的 path／brief | [参考](update.md) |
| `+update-batch` | 批量修改指定顶层 IMAGE 的 path／brief | [参考](update-batch.md) |

## Windows 执行约束

先确认实际 Shell；Bash 的续行与重定向不用于 PowerShell，不要求安装 Bash。四个写命令的 `--input` 只接受 `-`，通过 stdin 传 UTF-8 XML，不传文件路径或 `@文件`。

```python
from pathlib import Path
import subprocess
result = subprocess.run(
    ["design-cli", "design-workspace", "+create",
     "--canvas-workspace-id", "真实WorkspaceID", "--input", "-"],
    input=Path("item.xml").read_bytes(),
)
raise SystemExit(result.returncode)
```

这段脚本只传输已有图片的 Item 描述，不制作视觉内容。

## 公共参数

| 参数 | 适用命令 | 约束 |
|---|---|---|
| `--title` | `+workspace-create` | 非空画布标题 |
| `--canvas-workspace-id` | 除查询／创建 Workspace 外的七个命令 | 当前任务原始 ID，不带查询字符串 |
| `--path` | `+tree`、`+ls` | 非空时以 `/` 开头，默认 `/` |
| `--item-ids`／`--frame-ids` | `+get` | 逗号分隔或重复传入，至少一项，合计最多 10 个；Frame 只读素材时使用 |
| `--input` | 四个写命令 | 固定 `-`；stdin 非空 |

`+get-workspace`、`+workspace-create` 从运行时会话上下文查询或创建，不带 `--canvas-workspace-id`。不要读取或输出认证环境变量，也不自行构造 HTTP 请求。

## XML 约定

本 Skill 写入只使用顶层 IMAGE Item。已有其他类型对象可以按用户指定只读获取素材，但不能据此创建非图片版面。目录由对象的 `path` 自动形成；不需要创建目录实体。

```xml
<item type="IMAGE" path="/deliverables/remix" title="作品短名" brief="图片内容描述">
  <size width="1080" height="1440"/>
  <asset url="图像工具返回的真实持久短链"/>
</item>
```

`type`、`path`、`title`、`brief` 用属性，`size`、`asset`、`source_ids` 用子元素。尺寸取真实成图；`title` 为短名，`brief` 为内容描述。XML 属性转义 `&` 与引号。

### source_ids：声明来源同时决定落位

来源仅填同一画布已存在的真实 Item／Frame／成员 ID，不引用同批新对象；没有来源时不写空标签。新版本填实际派生的旧对象，不照抄旧对象自己的来源。来源只能在 create 时设置，update 不能改。

```xml
<source_ids><source_id>真实来源ID</source_id></source_ids>
```

服务端按来源安排落位；多个来源、批量落位与失败约束见 [create](create.md#source_ids声明来源同时决定落位) 及 [create-batch](create-batch.md)。实际运行时不识别应有来源标签时保留错误并停止依赖步骤，不静默删来源。

## 写入、资产与返回

| 命令 | 根节点 | 对象 ID |
|---|---|---|
| `+create` | `<item>` | 不带 ID |
| `+create-batch` | `<batch><items>…</items><frames/></batch>` | 全部不带 ID，frames 为空 |
| `+update` | `<item>` | 必须带真实 item_id |
| `+update-batch` | `<batch><items>…</items><frames/></batch>` | 全部带真实 item_id |

CLI 不上传文件；工具已有持久短链直接复用，仅有本地图片时才用实际上传能力取得短链。CLI 将 stdin XML 转发，不替 Agent 校验业务结构；不能把响应当作下一次创建请求。

响应通常为 `{"code":0,"msg":"ok","xml_data":"…"}`。退出码 0 且业务 code=0 才算调用成功；参数错误退出码 2，业务／HTTP 错误退出码 1。不要靠错误文案猜协议。create 返回带 ID 的对象；get 返回 `<get_result>`，从 `<items>` 提取目标。

单次写 input 最大 1MB；单批最多 50 个对象。批量全成或全败，超限拒绝而不截断。结果不明先在同一画布只读对账，不能重复提交；具体流程见 [IMAGE 入画布协议](../references/canvas-delivery.md)。
