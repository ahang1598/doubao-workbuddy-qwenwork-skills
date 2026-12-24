# slides +media-upload

把本地图片上传到指定演示文稿，返回可写入 `<img src="...">` 的 `file_token`。

## 命令

```bash
TOKEN=$(lark-cli slides +media-upload \
  --file ./pic.png \
  --presentation "$PID" \
  --jq '.data.file_token')
```

`--presentation` 接受 token、Slides URL 或 wiki URL。`--file` 必须是 CWD 内相对路径，不能用绝对路径或 `../`；支持 png、jpeg、gif、bmp、tiff、webp，单图不超过 20 MB。追加 `--dry-run` 可预览而不上传。

成功输出是 `{"ok":true,"data":{...}}`，token 路径是 `.data.file_token`，不是顶层字段。不要把 stderr 合入命令替换，否则进度信息可能污染 token。

## 使用

新页：

```xml
<img src="file_token" topLeftX="100" topLeftY="100" width="320" height="180"/>
```

把单页 XML 保存后用 `+add-slide`。已有页加图则用 `+replace-slide` 的 `block_insert`。图片宽高比例应与原图一致，并避开已有元素。

给新文稿加图仍统一走 `+create` 空文稿 → `+media-upload` → `+add-slide`。`+create --slides` 的 `@path` 虽可自动上传，但不是默认路径。

给已有页加图前先读现有元素 bbox，选择空白区域；空间不足时先用 `block_replace` 移动或缩小原元素。`<img>` 的 width:height 不匹配原图会导致裁剪。

不要直接调用媒体 API 猜 `parent_type`；本 shortcut 固定使用 Slides 所需的 `slide_file`。常见失败：

- `1061004`：无编辑权限；
- `1061044`：presentation token 错误或资源不是 Slides；
- `403`：缺媒体上传权限，wiki URL 还需读取节点权限。
