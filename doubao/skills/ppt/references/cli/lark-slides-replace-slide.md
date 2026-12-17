# slides +replace-slide

对指定页做块级替换或插入，不改 `slide_id` 和页序。适合局部编辑；整页改版用 [`+update-slide`](lark-slides-update-slide.md)。

Shortcut 会自动：

- 解析 token、Slides URL 或 wiki URL；
- 为 `block_replace.replacement` 根元素注入正确 `id`；
- 为缺少内容的 `<shape>` 注入 `<content/>`。

## 命令

```bash
# 大 JSON 推荐走 CWD 内文件
lark-cli slides +replace-slide --no-lint \
  --presentation "$PID" --slide-id "$SID" \
  --parts "@./parts.json"
```

`parts.json`：

```json
[
  {
    "action": "block_replace",
    "block_id": "bUn",
    "replacement": "<shape type=\"text\" topLeftX=\"80\" topLeftY=\"80\" width=\"800\" height=\"120\"><content textType=\"title\"><p>新标题</p></content></shape>"
  },
  {
    "action": "block_insert",
    "insertion": "<img src=\"file_token\" topLeftX=\"700\" topLeftY=\"400\" width=\"180\" height=\"100\"/>"
  }
]
```

`--parts -` 可从 stdin 读取；写入前可追加 `--dry-run`。

## 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `--presentation` | 是 | token、Slides URL 或 wiki URL |
| `--slide-id` | 是 | 目标页 ID |
| `--parts` | 是 | 1–200 条 JSON 数组；支持 `@file` / stdin `-` |
| `--revision-id` | 否 | 默认最新；不存在的版本返回 `3350002` |
| `--tid` | 否 | 多人长事务才用，一般留空 |
| `--no-lint` | 否 | 本 Skill 页面写入默认传 |
| `--dry-run` | 否 | 只预览请求 |

仅支持两种 action：

| action | 必填字段 | 语义 |
|---|---|---|
| `block_replace` | `block_id`, `replacement` | 整块替换；ID 从最新单页 XML 获取 |
| `block_insert` | `insertion` | 插入新块；可用 `insert_before_block_id` 指定位置，省略则页末 |

两种 action 可混用且整批原子执行；任一 part 失败，整批不生效。

## 边界

- 片段根元素必须是合法 SML 块，如 `shape`、`line`、`polyline`、`img`、`icon`、`table`、`td`、`chart`。完整定义见 [`slides_xml_schema_index.md`](../xml/slides_xml_schema_index.md)。
- `<img src>` 只能使用 `+media-upload` 返回的 `file_token`，不能写外链。
- `<td>` 只能替换；整表替换会重建内部 td ID。
- `str_replace` 不支持；属性级修改也要提交完整块。
- 树状图提交 atomized 输出拆出的可编辑块，不提交 `<embed>`、`<slide>` 或 `<data>`。
- `<polyline>` 必须有 `<border>`；不要写 `points`，它不在写入 schema 中，服务端会报 `sxsd_unsupported_attr`，读回时也会被规整丢弃。
- `<chart>` 至少包含 `<chartPlotArea>`、`<chartData>`、`<dim1>` / `<dim2>` 和 `<chartField>`。
- `<video>` / `<audio>` 不是 SML 2.0 可写根元素；读回看到的 `<undefined type="video|audio">` 只是导出占位，不能再写入。

编辑前用 `+xml-get --slide-id "$SID"` 取得最新 `block_id`。成功时检查 `ok: true`，记录 `data.revision_id`；成功附带的 `issues` 不触发修复。

失败时用 `failed_part_index` / `failed_reason` 定位 part。`3350001` 时重新回读确认 block ID 与 XML；`4000153` 表示整批未生效。按 [error-handling.md](../workflow/error-handling.md) 处理，不自动重试或进入 lint 清零循环。

## XML 语法速查

[查看 XML 语法速查](../xml/xml-schema-quick-ref.md)
