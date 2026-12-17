# slides +xml-get

读取整份演示文稿或单页 XML，用于理解原稿、定位编辑对象和按需核对内容。

## 保存全文

```bash
lark-cli slides +xml-get \
  --presentation "$PID" \
  --output ./readback.xml \
  --json > ./readback-response.json \
  2> ./readback-error.json
```

`--output` 必须是 CWD 内相对路径。文档中的 `<CWD>` 只是当前位置说明，不是目录名或参数。确认响应 `ok: true` 后再读 XML，并记录 `data.xml_presentation_id`、`data.revision_id`、`data.path`。原稿与后续回读使用不同文件名，避免覆盖基线。整稿和单页读取默认不请求版式 lint 报告。

## 单页或管道

```bash
# 按 ID 保存单页
lark-cli slides +xml-get \
  --presentation "$PID" --slide-id "$SID" \
  --output ./slide.xml --json

# 直接输出 XML；不能与 --output / --jq 共用，配合 --no-lint 跳过服务端 lint
lark-cli slides +xml-get \
  --presentation "$PID" --slide-number 1 --no-lint --raw
```

`--slide-id`、`--slide-number`、`--remove-attr-id` 互斥且都是单值。多页应逐页调用，或读取全文后本地解析。用于编辑时不要传 `--remove-attr-id`，否则无法精确关联原元素。

单页 XML 可能不带 `xmlns` 和画布尺寸；需要使用要求 SML 命名空间的 `xml_inspect.py` 时，优先读取全文再提取目标页。

## 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `--presentation` | 是 | token、Slides URL 或 wiki URL |
| `--revision-id` | 否 | 默认 `-1`（最新）；正数仅支持全文读指定版本，单页报错 |
| `--output` | 否 | 保存纯 XML 的相对路径 |
| `--include-master` | 否 | 按需附带只读母版/版式 XML（`data.master_xml`），与 `--raw` 互斥 |
| `--lint` | 否 | 请求服务端版式 lint 报告，见响应的 `data.issues`；同时传入 `--no-lint` 或 `--raw` 时忽略 `--lint` |
| `--no-lint` | 否 | 显式跳过服务端版式 lint 检查，可配合 `--output` 或 `--raw` |
| `--raw` | 否 | XML 直接写 stdout |
| `--slide-id` | 否 | 按页面 ID 读单页 |
| `--slide-number` | 否 | 按 1-based 页码读单页 |
| `--remove-attr-id` | 否 | 仅只读展示时移除全文 ID |

不带 `--output` 时，全文 XML 在 `data.xml_presentation.content`，单页在 `data.slide.content`；带 `--output` 时纯 XML 在文件，响应提供 `content_saved`、`path`、`scope` 等元数据。`revision_id` 从响应读取，不从 XML 推断。

解析 XML 必须使用 XML 解析器，并从根元素读取实际命名空间；不要硬编码 namespace。

`--raw` 适合单页检查或管道输出。整稿回读使用 `--output` 落盘。
