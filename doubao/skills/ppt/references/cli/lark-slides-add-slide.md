# slides +add-slide

向已有演示文稿添加一页。默认追加到末尾；传 `--before-slide-id` 时插到目标页之前。

## 命令

```bash
# 推荐：XML 文件位于 CWD 内
lark-cli slides +add-slide --no-lint \
  --presentation "$PID" \
  --slide "@./page-03.xml"

# 插页
lark-cli slides +add-slide --no-lint \
  --presentation "$PID" \
  --slide "@./cover.xml" \
  --before-slide-id "$SID"
```

`--slide -` 可从 stdin 读取。复杂 XML 优先 `@file`，避免中文、引号和长参数在 shell 中被转义或截断。

## 参数与语义

| 参数 | 必填 | 说明 |
|---|---|---|
| `--presentation` | 是 | `xml_presentation_id`、Slides URL 或 wiki URL |
| `--slide` | 是 | 单个完整 `<slide>...</slide>`；支持字面量、`@file`、stdin `-` |
| `--before-slide-id` | 否 | 插到该页之前；省略则追加 |
| `--revision-id` | 否 | 默认最新；不是严格并发锁 |
| `--no-lint` | 否 | 本 Skill 页面写入默认传 |
| `--dry-run` | 否 | 只预览请求 |

`@file` 必须是 CWD 内相对路径。XML 中 `<img src="@./pic.png">` 可自动上传本地图片；图片路径按**命令执行时的 CWD**解析，不按 XML 文件目录解析。单次调用内会去重，多页复用图片时先 `+media-upload` 一次并写入 `file_token`，避免重复上传。

本地图片会在调用任何接口前完成存在性、普通文件和 20 MB 上限检查；预检失败不会留下只上传图片或只写半页的中间状态。

成功时检查 `ok: true`，记录 `data.slide_id` 和 `data.revision_id`。成功附带的 `issues` 不触发修复。状态不明时先 `+xml-get` 确认，避免重复加页。

## 失败处理

- 根必须是单个 `<slide>`，不能传 `<presentation>` 或多页。
- `3350001`：检查 XML/转义及 `--before-slide-id`；优先改用 `@file`。
- `4000153`：页面未写入，按 [error-handling.md](../workflow/error-handling.md) 处理；不要自动重试或进入 lint 清零循环。
- 权限失败：检查 Slides 编辑权限；wiki 还需读取节点权限，自动图片上传还需媒体上传权限。

## XML 语法速查

[查看 XML 语法速查](../xml/xml-schema-quick-ref.md)
