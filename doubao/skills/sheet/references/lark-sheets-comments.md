# 当前单元格评论线程

用 `sheets +comments-list` 按子表和单元格审阅当前评论线程。它不是单元格备注读取器；备注使用 `+cells-get`，整篇评论及内嵌多维表格评论卡片使用 `drive +list-comments`，不能据此声称取得网格单元格锚点。

```bash
lark-cli sheets +comments-list --spreadsheet-token '<spreadsheet_token>'
lark-cli sheets +comments-list --url '<spreadsheet_or_wiki_url>' --sheet-name 'Budget' --solved-status false
lark-cli sheets +comments-list --spreadsheet-token '<spreadsheet_token>' --solved-status all
lark-cli sheets +comments-list --spreadsheet-token '<spreadsheet_token>' --sheet-name 'Budget' --cell A2
```

仅支持在线电子表格，需要 `sheets:spreadsheet:read` 和 `docs:document.comment:read`；Wiki 链接还需 `wiki:node:read`，且节点须指向电子表格。不支持本地文件或本地 Office token。

## 选择与排序

- 显式 `--sheet-id` 或 `--sheet-name` 优先于 URL 的 `sheet` 查询参数，二者互斥；显式空值非法。无显式选择器时，URL 的 `sheet` 参数选择一张子表；三者均未提供才读取全部普通网格子表。
- `--sheet-name` 精确匹配原始名称，保留首尾空格；`Budget` 与 `Budget ` 是不同名称。找不到或无法唯一匹配时失败，不改成读整簿。
- 可选 `--cell A2` 只读该当前单元格的线程，须通过显式选择器或 URL 的 `sheet` 参数指定一张子表。不支持区域、绝对引用或子表前缀；小写列字母转换成大写。同格多条线程分别返回，无匹配时成功返回空数组。
- 省略 `--solved-status` 等价于 `false`，只返回未解决评论，与 `drive +list-comments` 一致。`true` 只读已解决，`all` 包含两种状态；状态以评论卡片为准，不依赖可能滞后的锚点状态。
- 按当前子表顺序、数字行、数字列、评论 ID 排序；A2 在 A10 前，Z2 在 AA2 前。隐藏和筛选不可见的单元格仍包含，已删除行、列和子表的评论锚点不返回。
- 显式选择内嵌多维表格或其他非网格子表时失败；未选择子表的整簿读取只覆盖普通网格子表。

## 输出与完整性

默认 JSON 成功信封的 `data` 包含 `spreadsheet_token`、可选 `revision`、`count`、`complete` 和 `items`。每项包含 `comment_id`、`sheet_id`、`sheet_name`、`sheet_index`、1 起始的 `row`/`column`、A1 地址 `cell`、`is_solved`，以及原样评论卡片 `comment`。

`--format csv`、`table` 或 `ndjson` 把 `items` 渲染成记录，不带 JSON 成功信封，嵌套卡片仍保留。`--jq` 过滤普通信封，不能与非 JSON 格式组合；空记录使用 CLI 的统一格式约定。

存活评论随插删行列或移动更新到当前位置。命令不根据引用文字猜位置，不把卡片缺失推断为锚点删除，也不提供已删除锚点的历史。

`complete: true` 表示所选当前锚点及其卡片完整读取，不代表长线程的全部回复已翻页。`comment.has_more`/`page_token` 表示仍有回复时，用 `drive +list-replies` 继续。坐标描述锚点读取版本，状态来自随后读取的卡片，两者不是原子快照。

## 失败处理

任意读取错误均整体失败，不输出部分成功结果。卡片在读取期间消失或缺少解决状态时，刷新后重试，不把它归类为已删除锚点。超出读取容量时可按子表分次读取；单张子表仍超限时，应报告能力上限。

若服务不支持当前锚点或返回前置条件失败，直接汇报错误；不得改用 `drive +list-comments` 并宣称单元格级完整读取。权限失败按实际错误中的缺失权限处理，不把失败转成空评论结果。

===== 全文完（共 39 行）=====
