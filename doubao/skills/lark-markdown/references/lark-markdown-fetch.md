# markdown +fetch

默认读取 Markdown。读取 docx-md 时自动请求评论。保存到本地时仅写入正文，元数据留在 JSON 响应中。旧 Drive 文件仅支持 Markdown 正文。

## 命令

```bash
# 直接返回 Markdown 文本
lark-cli markdown +fetch --file-token boxcnxxxx

# docx-md 需要核对局部评论锚点或取得 Block ID 时读取 XML
lark-cli markdown +fetch --file-token "$TOKEN" --doc-format xml

# 保存到本地
lark-cli markdown +fetch \
  --file-token boxcnxxxx \
  --output ./README.md

# 传目录时，使用远端文件名保存到该目录下
lark-cli markdown +fetch \
  --file-token boxcnxxxx \
  --output ./downloads/

# 覆盖已存在文件
lark-cli markdown +fetch \
  --file-token boxcnxxxx \
  --output ./README.md \
  --overwrite

# 预览底层请求
lark-cli markdown +fetch \
  --file-token boxcnxxxx \
  --output ./README.md \
  --dry-run
```

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--file-token` | 是 | 目标 token 或链接，支持 `/md/`、`/wiki/` 链接及 `docx-md` 引用中的 `doc-id` |
| `--doc-format` | 否 | 默认 `markdown`，docx-md 需要查看局部评论锚点时用 `xml` |
| `--output` | 否 | 本地保存路径。传目录时使用 `file_name` 保存。省略时在 JSON 中返回 `content` |
| `--overwrite` | 否 | 覆盖已存在的本地输出文件；仅在传入 `--output` 时生效 |

## 返回值

无论直接读取还是保存到本地，JSON 都会返回 `data.resource_type` 和解析后的 `data.file_token`。局部编辑时，`file` 用 [`+patch`](lark-markdown-patch.md)，`docx_md` 用 [`+update`](lark-markdown-docx.md)。Wiki 链接使用解析后的目标 token。

docx-md 按服务端返回保留 `data.revision_id`、`data.tips` 和 `data.reference_map`。可见评论位于 `data.reference_map.comments`。需要定位局部评论或获取 Block ID 时，按[局部编辑与评论](lark-markdown-docx.md#局部编辑与评论)读取 XML。

docx-md 默认按 Markdown 读取。`data.title` 单独返回文档标题，`data.content` 仅含正文。指定 `--output` 时只保存正文，JSON 保留标题。XML 模式仍在正文结构中保留文档级 `<title>`。

以下示例为 docx-md 默认读取结果。

```json
{
  "ok": true,
  "identity": "user",
  "data": {
    "resource_type": "docx_md",
    "file_token": "TOKEN",
    "file_name": "TOKEN.md",
    "title": "README.md",
    "content": "# Hello",
    "size_bytes": 7
  }
}
```

传入 `--output`：

```json
{
  "ok": true,
  "identity": "user",
  "data": {
    "resource_type": "docx_md",
    "file_token": "TOKEN",
    "file_name": "TOKEN.md",
    "title": "README.md",
    "saved_path": "/abs/path/README.md",
    "size_bytes": 7
  }
}
```

## 参考

- [lark-markdown](../SKILL.md) — Markdown 域总览
