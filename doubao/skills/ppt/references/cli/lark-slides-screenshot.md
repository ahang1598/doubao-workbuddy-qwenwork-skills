# slides +screenshot

保存页面截图，用于理解原稿、附件或模板，以及用户明确要求的预览。仅在用户明确要求 XML 预览时使用 `--content`；已有页面必须用 `--presentation` 加页面定位参数。页面写入后的默认自检不调用本命令。CLI 在本地写图片，stdout 只返回路径等元信息，避免把 Base64 打给模型。

## 已有页面

```bash
lark-cli slides +screenshot \
  --presentation "$PID" \
  --slide-id "$SID" \
  --output-dir ./screenshots/
```

多页可重复传或用逗号分隔 `--slide-id`，单次最多 10 页，超过时分批串行。用户只给页码时可临时用 `--slide-number`，取得真实 `slide_id` 后后续按 ID 关联。

## 本地 XML 预览

```bash
lark-cli slides +screenshot \
  --content "@./slide.xml" \
  --output-name preview \
  --output-dir ./screenshots/
```

`--content` 只接受单个 `<slide>`，并与 `--presentation`、`--slide-id`、`--slide-number` 互斥；也支持 stdin `-`。

## 参数要点

- `--presentation`：token、Slides URL 或 wiki URL；不会默认截图全部页面。
- `--slide-id` / `--slide-number`：已有页面模式二选一。
- `--output-dir`：使用 CWD 内相对目录；始终显式传入。文档中的 `<CWD>` 只是当前位置说明，不是目录名或命令参数。
- `--output-name`：仅 `--content` 模式使用。

成功后读取 `data.screenshots[].path`，用图像查看工具打开。若因用户只给页码而使用 `--slide-number`，立即从响应或回读中取得 `slide_id`，后续改按 ID 关联。文件重名时 CLI 自动加后缀。未取得图片不得声称看过视觉效果；频率限制时停止扩大发送，短暂退避后分批重试。
