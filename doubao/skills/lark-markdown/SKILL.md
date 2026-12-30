---
name: lark-markdown
version: 1.3.0
description: '飞书 Markdown：查看、创建、编辑和比较云空间 Markdown 文件及 docx-md 文档（/md/）。处理 file-type="docx-md" 的文档引用、重命名 Markdown 文档或比较远端版本与本地草稿时使用。纯本地 Markdown 文件操作不触发本 skill；文件搜索、权限、移动和删除走云空间能力。'
metadata:
  requires:
    bins: ["lark-cli"]
  cliHelp: "lark-cli markdown --help"
---

# markdown (v1)

## 快速决策

- 使用平台提供的当前用户身份（`--as user`）。
- `markdown +create` 或 `+overwrite` 返回权限错误时，检查当前用户的授权和目标资源的访问权限。按错误提示引导用户处理，避免重复提交。

- 用 `lark-cli markdown +create` 创建 Markdown，服务端决定创建旧 Drive 文件或 docx-md 文档。创建或覆盖 docx-md 时，`--file` 指定的文件须为 UTF-8 编码。
- 用户要**比较原生 `.md` 文件的历史版本差异**，或比较远端 Markdown 与本地草稿，使用 `lark-cli markdown +diff`
- 遇到 `<cite type="doc" file-type="docx-md" doc-id="..."/>` 时，保留已有链接。需要生成链接时使用路径 `/md/<doc-id>`。需要读取被引用文档时，将 `doc-id` 作为 `markdown +fetch` 的 `--file-token`。
- 读取或编辑已有资源时，先用 `lark-cli markdown +fetch --file-token "$TOKEN_OR_URL"`。根据 `data.resource_type` 选择写入命令，使用返回的 `data.file_token`，不要根据裸 token、Wiki 链接或文件名猜测类型。类型缺失或无法识别时，先确认类型再写入。
- docx-md 默认读取时，文档标题在 `data.title`，正文在 `data.content`。创建时用 `--name` 或本地文件名设置标题。覆盖时只传正文，原标题保持不变。正文里的 `# 一级标题` 和字面量 `<title>` 都要保留，不要手动拼接文档标题。
- 局部编辑时，`file`（旧 Drive 文件）使用 `+patch`，`docx_md`（新版 Markdown 文档）使用 `+update`。不要用全文覆盖模拟 docx-md 局部修改。
- docx-md 先用 `markdown +fetch` 核对正文、版本和 `data.reference_map.comments`。行内、多行和跨段替换优先用 `+update --command str_replace --doc-format markdown`，无需 Block ID。涉及局部评论或无法排除影响时，按[局部编辑与评论](references/lark-markdown-docx.md#局部编辑与评论)用 XML 读写并保留锚点。
- 写入 docx-md 时按[输入格式转义](references/lark-markdown-docx.md#输入格式与转义)。Markdown 中直接写 `<p>示例</p>` 会显示标签原文。XML 中只转义文本里的特殊字符。回写时保留已读取的转义，避免重复添加反斜杠。
- 写入 docx-md 前核对[正文白名单](references/lark-markdown-docx.md#docx-md-正文白名单)。Markdown 模式支持行内公式扩展，如 `$x=1$`。图表源码用围栏代码块，图片和附件用已有链接。使用 XML 时，用 HTML 风格的标签表达 Markdown 内容。
- docx-md 写入如返回不支持的 block 类型（包括图片），立即停止并向用户说明；不要切换到 `docs +update`、原生 block 接口或全文覆盖绕过校验，也不要报告写入成功。
- 全文覆盖用 `markdown +overwrite`。旧 Drive 文件读取 `data.version`，docx-md 检查 `data.result` 和警告，版本取 `data.document.revision_id`。不要因为没有 `data.version` 就重试覆盖。
- 要比较 docx-md 历史，先用 `markdown +history-list` 获取 `revision_id`；旧 Drive 文件使用 `drive +version-history` 的 `version`。不要将 docx 的 `history_version_id` 当成 `revision_id`。
- 用户要把本地 Markdown **导入成在线新版文档（docx）**，不要用本 skill，改用 [`lark-drive`](../lark-drive/SKILL.md) 的 `lark-cli drive +import --type docx`
- **重命名 docx-md（`/md/`）** 时，按[修改文档标题](references/lark-markdown-docx.md#修改文档标题)使用 `markdown +update`，保留原始 `/md/` 链接。即使更新失败也不要改用 `drive +update-title`。
- 仅旧 Drive Markdown 文件重命名使用 `drive +update-title --type file`。移动、删除、搜索、权限和评论操作交给 [`lark-drive`](../lark-drive/SKILL.md)。docx-md 的评论操作使用裸 token 和 `--type docx`，交付时保留原始 `/md/` 链接。
- `markdown +create` / `+overwrite` 命中 `missing scope`、`permission denied`、`not found`、`quota_exceeded`、`version limit` 时，默认停止重试并按报错 hint 处理；只有 `rate_limit`、`server_error` 或临时网络错误才做有限退避重试。
- `markdown +create` 的目标参数不要猜：Drive 文件夹用 `--folder-token`，Wiki 节点用 `--wiki-token`。如果用户给的是 URL，可以直接传完整 URL；CLI 会归一成 token。不要把 doc/sheet/wiki URL 放进 `--folder-token` 试错。

## 核心边界

- 本 skill 覆盖旧 Drive Markdown 文件和 docx-md；CLI 创建时按灰度选择类型，读取和编辑时按资源类型分流。
- `--name` 和本地 `--file` 文件名都必须显式带 `.md` 后缀；不满足时 shortcut 会直接报错
- `--content` 支持：
  - 直接传字符串
  - `@file` 从本地文件读取内容
  - `-` 从 stdin 读取内容
- 旧文件的 `markdown +patch` 是先完整下载、再本地替换、再整文件覆盖上传；docx-md 不支持 `+patch`，请用 `+update`。
- `markdown +patch` 不是服务端原子 patch；它是 CLI 侧编排出来的局部更新能力
- `markdown +patch` 当前只支持**单组** `--pattern` / `--content`
- `markdown +patch` 替换后的最终内容**不能为空**；CLI 会拒绝上传空文件，因为 Drive 不支持零字节 Markdown，且空文件通常是误操作
- `--file` 只接受本地 `.md` 文件路径

正则替换时要特别注意 `--pattern` 的转义：

```bash
# BAD: 未转义正则特殊字符，可能匹配到错误位置
lark-cli markdown +patch --file-token boxcnxxxx --regex --pattern "version (1.0)" --content "version (2.0)"

# GOOD: 显式转义括号和点号
lark-cli markdown +patch --file-token boxcnxxxx --regex --pattern "version \\(1\\.0\\)" --content "version (2.0)"
```

## Shortcuts（推荐优先使用）

Shortcut 是对常用操作的高级封装（`lark-cli markdown +<verb> [flags]`）。有 Shortcut 的操作优先使用。

| Shortcut | 说明 |
|----------|------|
| [`+create`](references/lark-markdown-create.md) | 根据灰度创建 Markdown 文件或 docx-md |
| [`+diff`](references/lark-markdown-diff.md) | Compare two remote Markdown versions, or compare remote Markdown against a local file |
| [`+fetch`](references/lark-markdown-fetch.md) | 读取 Markdown，docx-md 支持 XML 和 Markdown |
| [`+patch`](references/lark-markdown-patch.md) | Patch a Markdown file in Drive via fetch-local-replace-overwrite |
| [`+overwrite`](references/lark-markdown-overwrite.md) | 覆盖 Markdown 正文 |
| [`+update`](references/lark-markdown-docx.md) | 对 docx-md 按内容或 block 结构更新 |
| [`+history-list`](references/lark-markdown-docx.md) | 查询 docx-md 历史版本 |

## 参考

- [lark-drive](../lark-drive/SKILL.md) — Drive 文件管理、导入 docx、move/delete/search 等
