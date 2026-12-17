# slides +create

创建一个新的飞书幻灯片演示文稿。

## 创建经验

- **标准做法：统一两步创建**——先用 `+create`（不带 `--slide` / `--slides`）建**空白幻灯片**，再用 [`+add-slide`](lark-slides-add-slide.md) 逐页添加，每次只提交一个 `<slide>`。
- 禁止：从完整 `<presentation>` XML 解析、拆分、重序列化后再生成提交 payload；提交源直接就是单页 `<slide>` XML。
- `--slides` 一步加页仍受支持，但**不再作为默认路径**：复杂 XML 直接塞命令行时，中文、引号、特殊字符容易发生 shell 转义或截断，统一走两步更稳。
- 若页面包含树状图，正式 Slides 必须先用 `make_relation_atomized(..., strict_no_embed=True)` 或 CLI `--atomized` 生成可编辑元素，并让 `<shape>` / `<line>` / `<shape type="custom">` / 文本框位于目标页 `<data>` 中；不要把树状图作为 `<embed>` 或图片占位符。

## 命令

```bash
lark-cli slides +create --title "项目汇报"
```

成功后从外层响应的 `data` 记录：

- `xml_presentation_id`：后续读写使用；
- `url`：`present_files` 交付使用；
- `revision_id`：当前版本。

不带页面参数时只创建 **0 页空文稿**，不会附带默认页。空文稿创建成功不代表页面已写入。返回不完整或状态不明时先只读确认，不要重复创建。

## 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `--title` | 否 | 默认 `Untitled` |
| `--slide` | 否 | 单页 XML，可重复，最多 10 页 |
| `--slides` | 否 | 单页 XML 字符串数组，最多 10 页；支持 `@file` / stdin `-` |
| `--no-lint` | 否 | 创建时同时写页才使用；本 Skill 页面写入默认传 |
| `--dry-run` | 否 | 只预览请求 |

`--slide` 与 `--slides` 互斥。带页面创建时，CLI 仍是先建空文稿再逐页添加；中途失败会保留文稿和已成功页面，不要重建整份。

`--slides` 中 `<img src="@./pic.png">` 会自动上传图片并替换为 `file_token`。路径按 CWD 解析，必须位于 CWD 内，单图不超过 20 MB；但新建任务仍优先显式 `+media-upload` 后逐页 `+add-slide`。

图片经验：

- 非 `@` 的 `<img src>` 只能写 `+media-upload` 返回的 `file_token`。禁止写 http(s) 外链；Slides 不代理外链图片，通常会显示破图。网图先下载到 CWD，再上传。
- CLI 会在调用接口前检查所有 `@` 文件是否存在、是否为普通文件及大小；预检失败不会创建空文稿或留下半成品。
- 同一路径在一次 `--slides` 调用内会去重，但两步创建仍是默认流程。

## 后续

```bash
PID=$(lark-cli slides +create --title "项目汇报" --jq '.data.xml_presentation_id')
lark-cli slides +add-slide --no-lint \
  --presentation "$PID" --slide "@./page-01.xml"
```

页面失败按 [error-handling.md](../workflow/error-handling.md) 处理。`4000153` 表示该页未写入，不进入 lint 清零循环。不要擅自转移 owner。

## XML 语法速查

[查看 XML 语法速查](../xml/xml-schema-quick-ref.md)
