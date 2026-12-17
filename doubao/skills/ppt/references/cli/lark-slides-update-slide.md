# slides +update-slide

用完整 `<slide>` XML 原地覆盖一页，保留 `slide_id` 和页序。`--content` 是最终状态：原页存在但未写入的新 XML 元素、样式或备注都会被删除。

只改一个块优先用 [`+replace-slide`](lark-slides-replace-slide.md)；整页改版才用本命令。

## 命令

```bash
lark-cli slides +update-slide --no-lint \
  --presentation "$PID" \
  --slide-id "$SID" \
  --content "@./page.xml"
```

`--content -` 可从 stdin 读取；复杂 XML 不要内联。写入前可追加 `--dry-run`。

## 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `--presentation` | 是 | token、Slides URL 或 wiki URL |
| `--slide-id` | 是 | 目标页 ID |
| `--content` | 是 | 单个完整 `<slide>`；支持字面量、`@file`、stdin `-` |
| `--revision-id` | 否 | 默认 `-1`；指定旧版本会以旧快照重建，不是乐观锁 |
| `--tid` | 否 | 关联任务/事务，一般留空；不是并发前置条件 |
| `--no-lint` | 否 | 本 Skill 页面写入默认传 |
| `--dry-run` | 否 | 只预览请求 |

`@file` 必须是 CWD 内相对路径。`--content` 的别名有 `--xml`、`--slide-xml`、`--slide-content`、`--content-xml`。

若整页包含树状图，主体必须是 `make_relation_atomized(..., strict_no_embed=True)` 或 CLI `--atomized` 输出的可编辑 shape / line / custom shape / 文本框；不得用 `<embed>` 替代，否则整页覆盖会把树状图固化成不可编辑插图。

## 读改写

```bash
lark-cli slides +xml-get \
  --presentation "$PID" --slide-id "$SID" \
  --output ./page-source.xml --json

# 复制为 page.xml 后编辑，保留原元素 id；新增元素不写 id。
lark-cli slides +update-slide --no-lint \
  --presentation "$PID" --slide-id "$SID" --content "@./page.xml"
```

首次读取不要传 `--remove-attr-id`，否则写回会重建全部元素 ID，导致评论和 block 链接失效，而且页面视觉上可能完全一样，不会显式报错。

保留首次编辑前的原稿基线；写入前的最新回读另存，不能覆盖原稿。若要求“读取后页面变化就停止”，再次回读并比较；有变化时基于最新版重新合并。当前 shortcut 不提供严格 CAS。

## 校验与结果

- 根必须是单个 `<slide>`；根 ID 与 `--slide-id` 不一致会拒绝，缺失时自动补齐。
- 不支持 `<sml:slide>` 前缀；使用 `<slide xmlns="...">`。
- `<slide>` 后还有第二个根或多余文本会拒绝，避免服务端静默丢内容；XML 预校验失败时不会发请求。
- `<slide/>` 空页虽然能解析，但服务端会按 `blank_slide` 拒绝，本 Skill 不提交空页。
- 原元素带原 ID 可更新；无 ID 元素会新增；遗漏元素会删除；遗漏 `<note>` 会清空备注。
- 成功时检查 `ok: true`，记录 `data.slide_id`、`data.revision_id`；成功附带的 `issues` 不触发修复。
- `3350001`：检查页面 ID、缺少 `<content/>` 的 shape、不支持的元素和超出 960×540 的坐标；`3350002`：版本不存在；`4000153`：页面维持原状。按 [error-handling.md](../workflow/error-handling.md) 处理，不自动重试或进入 lint 清零循环。

## XML 语法速查

[查看 XML 语法速查](../xml/xml-schema-quick-ref.md)
