# slides +delete-slide

按 `slide_id` 删除单页。局部修改用 [`+replace-slide`](lark-slides-replace-slide.md)，不要删页重建。

## 命令

```bash
# 不确定目标时先回读；删除前可先追加 --dry-run
lark-cli slides +delete-slide \
  --presentation "$PID" \
  --slide-id "$SID"
```

## 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `--presentation` | 是 | token、Slides URL 或 wiki URL |
| `--slide-id` | 是 | 单个页面 ID；不支持页码、列表或逗号分隔 |
| `--revision-id` | 否 | 默认最新；不是严格并发锁 |
| `--dry-run` | 否 | 只预览请求 |

`slide_id` 不能从内容推导。优先使用 `+create` / `+add-slide` 的返回值；遗失时用：

```bash
lark-cli slides +xml-get \
  --presentation "$PID" --output ./readback.xml --json
```

确认响应中的真实页面 ID 后再删。删错页的代价高于多跑一次回读；涉及用户原稿且仅凭 XML 难定位时，用 `+screenshot` 查看目标页。成功时检查 `ok: true`，并确认 `data.deleted`、`data.slide_id` 和 `data.revision_id`。

删除后需要恢复时：`+history-list` 找 `history_version_id` → `+history-revert` → `+history-revert-status`，详见 [lark-slides-history.md](lark-slides-history.md)。不要把 `revision_id` 直接当回滚 ID。

`3350001` 通常表示页面 ID 错误或已删除；先回读确认。权限失败时检查 Slides 编辑权限，wiki 还需读取节点权限。
