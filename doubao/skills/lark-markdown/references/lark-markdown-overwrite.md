# markdown +overwrite

覆盖 Markdown 全文。docx-md 会替换正文 block，旧 block ID 和评论锚点不保证保留；局部编辑应使用 `+update`。docx-md 的覆盖不支持 `--name`，重命名请用 [`markdown +update` 修改文档标题](lark-markdown-docx.md#修改文档标题)。

覆盖 docx-md 时只传正文，保留原文档标题。使用 Markdown 读取结果回写时，直接编辑 `data.content`，不要把 `data.title` 拼回正文。保留正文原有的一级标题和字面量 `<title>`。

## 命令

```bash
# 用行内内容覆盖
lark-cli markdown +overwrite \
  --file-token boxcnxxxx \
  --content '# Updated'

# 用本地 .md 文件覆盖
lark-cli markdown +overwrite \
  --file-token boxcnxxxx \
  --file ./README.md

# 仅旧 Drive 文件支持覆盖内容时指定新文件名
lark-cli markdown +overwrite \
  --file-token boxcnxxxx \
  --name NEW-README.md \
  --content '# Updated'

# 用 --content 从本地文件读取
lark-cli markdown +overwrite \
  --file-token boxcnxxxx \
  --content @./README.md

# 用 stdin 覆盖
printf '# Updated\n' | \
  lark-cli markdown +overwrite \
    --file-token boxcnxxxx \
    --content -

# 预览底层请求
lark-cli markdown +overwrite \
  --file-token boxcnxxxx \
  --content '# Updated' \
  --dry-run
```

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--file-token` | 是 | 目标 Markdown 文件 token |
| `--name` | 否 | 仅旧 Drive 文件支持，指定覆盖后的文件名，必须带 `.md` 后缀 |
| `--content` | 条件必填 | 新 Markdown 内容；与 `--file` 互斥；支持直接传字符串、`@file`、`-`（stdin） |
| `--file` | 条件必填 | 本地 `.md` 文件路径；与 `--content` 互斥 |

## 关键约束

- `--content` 与 `--file` 必须二选一
- 仅旧 Drive 文件按以下规则命名。优先使用 `--name`，省略时 `--content` 保留远端原文件名，`--file` 使用本地文件名。
- `--file` 指向的本地文件名必须带 `.md` 后缀

## 返回值

按 [`+fetch`](lark-markdown-fetch.md) 返回的 `data.resource_type` 区分版本字段。

- `docx_md` 的覆盖结果看 `data.result` 和警告，新版本在 `data.document.revision_id`。读取时的 `data.revision_id` 位于另一层。部分成功或结果不明确时先回读确认，不要因缺少 `data.version` 重复覆盖。
- `file` 覆盖成功后返回 `data.version`。

docx-md 的覆盖结果示例

```json
{
  "ok": true,
  "identity": "user",
  "data": {
    "file_token": "docx_token",
    "result": "success",
    "document": { "revision_id": 8 },
    "size_bytes": 9
  }
}
```

旧 Drive 文件的覆盖结果示例

```json
{
  "ok": true,
  "identity": "user",
  "data": {
    "file_token": "boxcnxxxx",
    "file_name": "README.md",
    "version": "7633658129540910621",
    "size_bytes": 2048
  }
}
```

其中：

- `version` 是覆盖写入后的新版本号
- `size_bytes` 是本次覆盖后的内容大小

## 参考

- [lark-markdown](../SKILL.md) — Markdown 域总览
