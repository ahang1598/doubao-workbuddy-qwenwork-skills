
# drive +search（云空间/云盘/云存储搜索：扁平 flag，面向自然语言场景）

基于 Search v2 接口 `POST /open-apis/search/v2/knowledge_qa/doc_search`，支持以**用户身份或应用身份**统一搜索云空间（云盘/云存储）对象。

核心特性：

- 把常用过滤条件全部**扁平化为独立 flag**（`--edited-since`、`--created-by-me`、`--owned-by-me`、`--doc-types`、`--folder-tokens` 等），不再要求用户或 AI 手写嵌套 `--filter` JSON
- 支持创建、编辑、访问、评论、发送、投屏六类文档行为；编辑/访问仅支持本人，创建时间未指定创建者时默认本人，评论/发送/投屏按用户意图指定人员
- `--created-by-me` 表示“我最初创建的”，等价于 `--creator-ids <当前用户>`；`--owned-by-me` 表示“我 owner 的”，等价于 `--owner-ids <当前用户>`

> **资源发现入口统一**：`drive +search` 同样返回 `SHEET` / `Base` / `FOLDER` 等全部云空间（云盘/云存储）对象，不只是文档 / Wiki。用户说"找一个表格"、"找报表"、"最近打开的表格"时，也从这里开始；定位后再切到对应业务 skill（如 `sheet`）做对象内部操作。

> **身份边界**：`--owned-by-me` / `--created-by-me` 自动使用当前登录用户。需要筛选其他人时使用显式 `--owner-ids` / `--creator-ids`；编辑/访问仍只支持本人，创建时间未指定创建者时默认本人。

## 命令

明确标题、关键词或仅按条件筛选时，优先使用 `keyword`；依赖含义描述内容时，可考虑 `semantic`。结合用户意图和实际任务情况选择搜索模式，结果不足以完成任务时，可保持筛选条件、切换模式补搜。

> **关键约束：搜索关键词必须通过 `--query` 传递。**
> 正确：`lark-cli drive +search --query "方案"`
> 错误：`lark-cli drive +search 方案`
> `+search` 不接受位置参数；keyword 模式下空 `--query` 或省略 `--query` 表示纯靠 filter 浏览（合法）。
>
> **`--query` 最长 30 个字符**：按字符数（Unicode 码点）算，中文每字算 1 个，与 ASCII 同口径；超过 30 会报错，不会自动截断。长 query 先压缩成核心实体、主题词或简短含义。
>
> **按完整标题定位：** 在 keyword 模式使用 `--search-field title`；标题不超过 30 个字符时直接查询，超长标题使用不超过限制的稳定片段召回，再按返回标题严格匹配。使用相同 query 和过滤条件按 `page_token` 检查，最多 3 页；仅在完整指定范围（含各窗口）均为 `READY`、分页结束且恰好一个严格匹配时继续写操作，否则请用户缩小范围或补充信息。`drive files list` 只用于枚举已知文件夹的直接子项。
>
> **列表型请求不要硬塞关键词**：如果用户只是要求"我这月创建的所有文档"、"最近半年我编辑过的文档"、"按类型分类统计"这类范围浏览 / 汇总请求，且没有给出标题片段或业务关键词，应使用 `--query ""` 搭配 `--created-by-me`、`--owned-by-me`、`--created-*`、`--edited-*`、`--doc-types` 等过滤条件。不要把"查找"、"所有文档"、"最近更新过"、"按类型分类统计"这类动作词或统计意图放进 `--query`，否则会把本来应靠 filter 命中的结果过度收窄。
>
> **标题词 + 正文词联合搜索（keyword）**：如果用户同时给出标题关键词和正文关键词，并要求同一资源同时满足两项条件，优先执行一条普通联合搜索：`lark-cli drive +search --query "标题词 正文词"`，并在同一条命令中叠加用户指定的 `--folder-tokens`、`--doc-types` 等过滤条件。不要把这种联合搜索拆成“标题搜索 + 正文搜索”后自行拼交集；也不要把 `--search-field title` 或 `intitle:` 用作主候选路径。只有用户明确只查标题时，才使用 `--search-field title` 或 `intitle:`。
>
> 用户要求最终返回 N 条时，N 是输出上限，不等于 `--page-size N`。默认带摘要，关闭摘要传 `--no-summary`。逐页根据 `title` 和 `summary_highlighted` 保留同时满足两项条件的候选；有效候选不足 N 且 `has_more=true` 时，保持同一 query 和过滤条件，使用 `--page-token` 继续，最多检查 3 页。摘要不足以判断正文条件时，只对标题已匹配的候选串行读取正文，确认一个再处理下一个，找到 N 条后停止；不要并发拉取正文。检查 3 页后仍不足时，返回已确认结果并建议用户调整标题词、正文词或搜索范围，不要无界扫描。

未找到目标时，检查是否添加了用户未要求的筛选条件，优先放宽自行添加的限制，并简化搜索词后重试；保留用户明确指定的条件。

### 类型与范围选择

用户泛指“文档”且未明确限定类型时，默认省略 `--doc-types`，不要自行推断类型。用户明确限定电子表格、docx 等类型时，再传对应值。

`wiki/folder/catalog/shortcut` 不能与创建、编辑、访问、评论、发送、投屏行为条件组合；混在其他类型中也会导致整次请求报错。指定创建者、评论者、发送者/接收者、投屏者或群聊，也可能启用行为，不是只有带时间才受限。`--owner-ids` 和 `--search-field comment` 本身不启用行为。

`/wiki/...` 链接不代表底层资源类型是 wiki。限定某个知识空间使用 `--space-ids`，可以再叠加支持的行为条件。用户明确要求上述不支持的类型与行为组合时，说明限制，请用户选择可接受的范围，不静默删掉类型条件。

不带行为时，这四类仍可做关键词搜索。显式包含任意一种时选择 `keyword`；改用 `semantic` 不会绕过限制，当前后端仍将整次请求走关键词检索。

### 摘要选择

只需列出标题、链接、类型、时间，或按这些字段分组统计时，使用 `--no-summary`；需要根据文档内容判断相关性、筛选正文条件或回答内容问题时，保留摘要（默认开启，不传 `--no-summary`）。依据任务是否需要内容判断来选择，不依据 query 是否为空或 keyword/semantic 模式来选择。

关闭摘要只减少返回文本，不改变检索范围和候选集合。缺少 `summary_highlighted` 不表示文档正文为空；不要为了补齐列表而逐条读取正文。确需内容判断时开启摘要，摘要不足再按现有规则读取必要候选的正文。

### 自然语言 → 命令映射速查

| 用户说 | 命令 |
|---|---|
| 标题含某词且正文含某词，限定文件夹内最多 N 个结果（N 为最终输出上限；按上文规则分页筛选，勿作为 `--page-size`） | `lark-cli drive +search --query "标题词 正文词" --folder-tokens <FOLDER_TOKEN>` |
| 我这月创建的所有文档，按类型分类统计 | `lark-cli drive +search --query "" --created-by-me --created-since "<YYYY-MM-DD>" --created-until "<YYYY-MM-DD>" --no-summary` |
| 最近半年我编辑过的文档，看看哪些最近更新过 | `lark-cli drive +search --query "" --edited-since 6m --no-summary`，按返回窗口提示继续，结合返回更新时间判断 |
| 过去 8 个月我打开过的文档 | `lark-cli drive +search --query "" --opened-since 8m --no-summary`，按返回提示继续分页和查询更早窗口 |
| 最近两个月我编辑过的文档 | `lark-cli drive +search --query "" --edited-since 2m --no-summary` |
| 最近一个月我编辑过的文档 | `lark-cli drive +search --query "" --edited-since 1m --no-summary` |
| 最近一个月我编辑过 且 我评论过的 | 当前后端不支持多行为组合；说明限制，保留用户指定条件，不静默改成单个行为 |
| 最近一周我打开过的表格 | `lark-cli drive +search --query "" --opened-since 7d --doc-types sheet --no-summary` |
| 我 owner 的所有文档（owner 语义，非"我最初创建"） | `lark-cli drive +search --query "" --owned-by-me --no-summary` |
| 我最初创建、后来转给王五 owner 的文档 | `lark-cli drive +search --query "" --created-by-me --owner-ids ou_wangwu --no-summary` |
| 我 owner、上个月创建的文档（owner 与创建者独立，不限创建者） | `lark-cli drive +search --query "" --owned-by-me --created-since <LAST_MONTH_START> --created-until <THIS_MONTH_START> --creator-ids all --no-summary` |
| 我 owner、2026 年 3 月创建的文档（精确日历月；同上，owner + 创建时间窗两个维度） | `lark-cli drive +search --query "" --owned-by-me --created-since 2026-03-01 --created-until 2026-04-01 --creator-ids all --no-summary` |
| 关键词"预算"，最近一周我打开过 | `lark-cli drive +search --query 预算 --opened-since 7d --no-summary` |
| 某个 wiki space 下、我 owner 且 30-60 天前创建的 | `lark-cli drive +search --query "" --owned-by-me --space-ids space_xxx --created-since 2m --created-until 1m --creator-ids all --no-summary` |
| 张三 owner / 负责的文档（注意是 owner 语义，不是张三最初创建的）| `lark-cli drive +search --query "" --owner-ids ou_zhangsan --no-summary` |
| 我最近 3 个月评论过的 docx | `lark-cli drive +search --query "" --commented-since <THREE_MONTHS_AGO> --commented-until <NOW> --commented-by-me --doc-types docx --no-summary` |
| 查询 xx 密级的文档 | 先按照 [`lark-drive-secure-label.md`](lark-drive-secure-label.md) 查找对应的密级 ID，再执行 `lark-cli drive +search --query "" --secure-label-ids <SECURE_LABEL_ID> --as user` |
| 最近创建的文档（省略创建者，CLI 默认本人并给 hint） | `lark-cli drive +search --created-since 7d --no-summary` |
| 最近一周指定人员创建 / 不限创建者的文档 | `lark-cli drive +search --created-since 7d --creator-ids <OPEN_ID> --no-summary` / `lark-cli drive +search --created-since 7d --creator-ids all --no-summary` |
| 某知识空间内，2026 年 6 月我编辑过的文档 | `lark-cli drive +search --query "" --space-ids <SPACE_ID> --edited-since 2026-06-01T00:00:00+08:00 --edited-until 2026-07-01T00:00:00+08:00 --no-summary` |
| 标题含“预算”，只返回标题和链接 | `lark-cli drive +search --query "预算" --search-field title --no-summary` |

示例中的 `<...>` 为运行时替换的真实 ID 或日期；三个月范围使用同一当前时刻、同一时区计算三自然月起点和终点，月末按有效日历日期处理，不直接传入占位符。


### 更多示例

```bash
# 纯关键词搜索
lark-cli drive +search --query "季度总结"

# keyword 模式支持服务端 query 高级语法
lark-cli drive +search --query 'intitle:方案'
lark-cli drive +search --query '"季度 总结"'
lark-cli drive +search --query '方案 OR 草稿'
lark-cli drive +search --query '方案 -草稿'

# 只搜某个文件夹下的文档
lark-cli drive +search --query 方案 --folder-tokens fld_123456

# 在某个知识空间内搜索文档
lark-cli drive +search --query 研发规范 --space-ids space_1234567890fedcba

# 指定群内最近一周发送过的文档
lark-cli drive +search --query 方案 --chat-ids oc_1234567890abcdef --sent-since 7d

# 只搜标题 / 只搜评论
lark-cli drive +search --query 周报 --search-field title
lark-cli drive +search --query 延期原因 --search-field comment

# 按含义找内容
lark-cli drive +search --query "请求失败后如何避免重复执行" --search-mode semantic

# 某人最近一周发给我的文档
lark-cli drive +search --sender-ids <SENDER_OPEN_ID> --receiver-ids <CURRENT_USER_OPEN_ID> --sent-since 7d

# 最近一周投屏过的文档；只查本人时再加 --presenter-ids <CURRENT_USER_OPEN_ID>
lark-cli drive +search --cast-since 7d

# 人类可读格式
lark-cli drive +search --query OKR --format pretty

# 翻页（--format json 先拿 page_token）
lark-cli drive +search --query 方案 --format json
lark-cli drive +search --query 方案 --page-token '<PAGE_TOKEN>'
```

### 密级 / 安全标签搜索

用户希望搜索 `xx` 密级的文档时，先阅读 [`lark-drive-secure-label.md`](lark-drive-secure-label.md) 了解如何查找对应的密级 ID，再将该 ID 通过 `--secure-label-ids` 传给 `drive +search --as user`。无法确定唯一的密级 ID 时，向用户提供可见密级列表并请其确认，不要发起搜索。`xx` 是密级条件，不是搜索关键词，不要放进 `--query`。

多个用户指定的密级都唯一解析后，可按原顺序把 ID 以逗号连接后一次传入。搜索翻页时原样保留 `--secure-label-ids` 和其他 filters，只替换 `--page-token`。

`--secure-label-ids` 按密级筛选；与 `--folder-tokens` 组合时只搜索该 Drive 文件夹，与 `--space-ids` 组合时只搜索该 Wiki 空间。

### 列表 / 统计型请求的执行步骤

对"所有文档"、"按类型分类统计"、"最近更新过"这类请求，不要只跑一次搜索后直接回答。标准流程：

1. 先把自然语言拆成过滤条件：原始创建者（`--created-by-me` / `--creator-ids`）、所有权（`--owned-by-me` / `--owner-ids`）、时间维度（`--created-*` / `--edited-*` / `--opened-*` / `--commented-*` / `--sent-*` / `--cast-*`）、类型（`--doc-types`）、空间或文件夹范围。用户未限定类型时不自行枚举；知识空间用 `--space-ids`，不要写成 wiki 类型。
2. 没有真实业务关键词时保持 `--query ""`；不要把"所有文档"、"统计"、"最近更新"放进 query。纯列表使用 `--no-summary`；如果还需根据内容筛选，保持摘要开启。
3. 检查返回结果的 `doc_type` / `result_meta.doc_types`、创建/编辑时间和 URL/token 是否与过滤目标一致；明显不符合的结果不要计入答案。
4. 用户要求"所有 / 全量 / 统计"时按 `has_more` 翻页并累积去重；不要只用第一页推断总量。`meta.count` 仅为当前页条数，统计要以实际去重后的结果为准。
5. 汇总时按真实返回字段分组，例如按 `doc_type` 统计 DOCX、SHEET、BITABLE、WIKI、FILE 等，不要凭标题猜类型。

### 内容检索型请求的 query 扩展

此类任务保留摘要（不传 `--no-summary`），用于判断候选内容；摘要不足时再按需读取正文。

选择 keyword 模式回答原因、结论、方案、对比等内容问题时，`--query` 应保留业务关键词，但不要只用整句原问。先用核心实体 + 主题词搜索，再按结果调整：

- "东南亚服务器成本为何较其他区域贵" → 先搜 `"东南亚 服务器 成本"`，如果召回不足，再搜 `"服务器 成本 区域"`、`"非洲 欧洲 服务器 成本"`、`"机房 成本 费用"` 等同主题扩展词。
- "某项目发布会重点" → 先搜项目名 + "发布会" + "重点/功能/一览"，再按标题和摘要判断是否需要只搜标题或扩大到正文。

每轮扩展都要保留非污染、可解释的 evidence（URL/token/标题/摘要）；不能因为某个扩展词搜到高相似标题就跳过证据核验。
扩展 query 时，优先保留用户已经指定的空间、文件夹、群聊、人员、时间和类型等 filter；确需放宽检索范围时，先向用户说明原因并征得确认。

## 参数

### 核心

| 参数 | 必填 | 说明 |
|---|---|---|
| `--query <text>` | 否 | keyword 的搜索关键词或 semantic 的简短含义描述；keyword 支持高级语法（`intitle:`、`""`、`OR`、`-`）和空 query 纯 filter 浏览。**长度上限 30 个字符（按 Unicode 码点算，中文每字算 1 个，与 ASCII 同口径）；超过 30 服务端直接报 `99992402 field validation failed`，不会截断** |
| `--search-mode keyword\|semantic` | 否 | 默认 `keyword`；模式选择见上文 |
| `--page-size <n>` | 否 | 每页数量，默认 15，最大 20。超过 20 自动 clamp；非正数（≤0）回落 15；**非数字值直接返回 validation 错误** |
| `--page-token <token>` | 否 | 上一次响应里的 `page_token`，用于翻页 |
| `--no-summary` | 否 | 默认带摘要；传入时 JSON 省略 summary_highlighted、pretty 不展示摘要。只列标题/链接/属性时关闭；需判断内容相关性时开启，不改变搜索条件 |
| `--format` | 否 | `json`（默认）/ `pretty` |

### 身份维度

> **语义说明（重要）**：owner（文档归属人 / 负责人）与原始创建者是两个独立维度；其他行为的人员不复用 owner 或创建者。

| 参数 | 说明 |
|---|---|
| `--owned-by-me` | 一键“我 owner 的”（**不是**“我最初创建的”），等价于 `--owner-ids <当前用户>`；与 `--owner-ids` 互斥 |
| `--owner-ids ou_x,ou_y` | 显式 owner 列表，逗号分隔，按 owner 匹配；与 `--owned-by-me` 互斥 |
| `--created-by-me` | 一键“我最初创建的”，等价于 `--creator-ids <当前用户>`；与 `--creator-ids` 互斥 |
| `--creator-ids ou_x,ou_y` / `all` | 原始创建者列表；带创建时间但省略创建者时默认本人并返回 hint；`all` 取消创建者限制；与 `--created-by-me` 互斥 |
| `--commenter-ids ou_x,ou_y` | 评论者列表；不默认补人，省略时包含本人评论或评论中 @ 本人的文档。“我评论过”可使用 `--commented-by-me`，指定其他评论者时传该列表 |
| `--commented-by-me` | 评论者快捷方式；映射当前登录用户，与 `--commenter-ids` 互斥；仍需按评论行为传时间 |
| `--sender-ids ou_x,ou_y` | 发送者列表；省略时不额外限制，不自动补本人 |
| `--receiver-ids ou_x,ou_y` | 接收者列表；与发送者独立指定，省略时不额外限制 |
| `--presenter-ids ou_x,ou_y` | 投屏者列表；不默认补人，“我投屏过”需显式传本人 ID |

`all` 仅用于原始创建者，不能与 ID 混用；其他人员不限定时省略参数，不传 `all`、`null`、`[]` 或空字符串。仅传 `all` 而无创建时间时不会启用创建行为；不限定人员仍受行为可见性和文档权限约束。

### 时间维度（每个维度一对 since/until）

| 参数 | 说明 |
|---|---|
| `--edited-since` / `--edited-until` | 编辑行为，固定本人 |
| `--commented-since` / `--commented-until` | 评论行为，需要时间 |
| `--opened-since` / `--opened-until` | 访问行为，固定本人 |
| `--created-since` / `--created-until` | 创建时间；未指定创建者时默认本人 |
| `--sent-since` / `--sent-until` | 发送行为时间 |
| `--cast-since` / `--cast-until` | 投屏行为时间 |

编辑、访问只通过对应时间参数启用，不提供人员参数。用户要求他人编辑或访问的文档时说明能力限制，不替换成他人创建。

### 作用域

| 参数 | 说明 |
|---|---|
| `--doc-types docx,sheet` | 逗号分隔。允许值：`doc,sheet,bitable,mindnote,file,wiki,docx,folder,catalog,slides,shortcut`；组合限制见[类型与范围选择](#类型与范围选择) |
| `--secure-label-ids 7441...,7442...` | 只接受 `+secure-label-list` 返回的数字 ID；可与文件夹或知识空间范围组合 |
| `--folder-tokens fld_a,fld_b` | 文件夹范围；**与 `--space-ids` 互斥** |
| `--space-ids sp_x` | 知识空间范围，不代表 wiki 类型；**与 `--folder-tokens` 互斥** |
| `--chat-ids oc_x` | 逗号分隔，最多 20 个；仅限定发送群聊，不自动补发送者或接收者 |

### 其他

| 参数 | 说明 |
|---|---|
| `--search-field default\|title\|comment` | keyword 搜索范围，省略时不额外指定；comment 仅搜索评论文本，不启用评论行为或单独要求行为时间 |

## 时间值格式

所有 `--*-since` / `--*-until` 共用：

| 输入 | 含义 |
|---|---|
| `7d` / `30d` | N 天前的当前时刻 |
| `1m` | 30 天前（固定 30 天，**不是**日历月）|
| `3m` / `6m` | 90 / 180 天前 |
| `1y` | 365 天前 |
| `2026-04-01` | 本地时区 00:00:00 |
| `2026-04-01 10:00:00` / `2026-04-01T10:00:00` | 本地时区具体时刻 |
| `2026-04-01T10:00:00+08:00` | RFC3339 带时区 |
| `1743523200`（≥ 10 位纯数字）| Unix 秒直接透传 |

> `m` 表示固定 30 天，不支持 minute；`y` 表示固定 365 天。

`6m`、`180d` 表示时间点；只传起点时截止到当前时间，超过 90 天的范围由 CLI 按下文自动拆窗。

只传 `since` 时截止到当前时间；只传 `until` 时需补起点。

## 小时聚合（编辑 / 评论）

编辑和评论按整点聚合，亚小时输入会向整点对齐：

```text
since: floor 到整点   16:23:45 → 16:00:00
until: ceil  到整点   16:23:45 → 17:00:00
```

发生对齐时，stderr 会输出 notice，说明原时间与实际查询时间，例如：

```text
edited time range aligned to hour granularity: 2026-04-22T16:23:00Z - 2026-04-22T16:28:00Z -> 2026-04-22T16:00:00Z - 2026-04-22T17:00:00Z
```

## 时间范围拆分与分页

最老窗口可能不足 90 天，仍按提示给出的起止时间查询。

单个行为的长时间范围由 CLI 自动拆窗，本次仅查询最近窗口的一页。单次最多生成 24 个 90 天窗口（小时对齐后的有效跨度不超过 2160 天）；超限在本地报错，不执行部分查询，需要缩小范围后重试。需要覆盖完整范围时，按照返回提示先完成当前窗口分页，再依次查询剩余窗口；当前窗口为空不代表整个范围没有结果。

翻页时原样使用提示中的绝对起止时间，保持 query、模式、人员、属性及 `--page-size` 不变。切换窗口时移除 `--page-token`；改变模式、query 或其他筛选条件时也清空旧 token。只有 `READY` 且 `has_more=false` 才表示当前窗口查完；`BUILDING` 继续遵循返回 notice。

仅需找到明确目标时可以停止；需要唯一定位时仍遵守上文的完整指定范围唯一性规则，未查完整范围时不应声称已查全。单轮仍遵守原有 3/5 页上限，切窗不重置页数；达到上限时说明实际覆盖范围，后续从未查完的窗口继续。

多个行为同时需要拆窗时，说明错误提示中的限制，保留用户明确指定的筛选条件；拆窗不能绕过后端对行为组合的限制。

例如用户要“过去 8 个月我打开过的文档”：

```bash
lark-cli drive +search --query "" --opened-since 8m --no-summary
```

按返回提示继续分页和查询更早窗口。CLI 按校验及小时对齐后的有效跨度判断是否超过 90 天，再从最近往前按固定 90 天拆分；编辑/评论先做小时对齐。90 天是 CLI 的拆窗粒度，后端三自然月限制保持不变，显式 91/92 天的三自然月范围也会拆成两窗。

## 输出

- `--format json`（默认）：结果位于 `data.results`，分页使用 `data.has_more` / `data.page_token`，默认创建者与拆窗提示位于 `data.hint`，服务端提示位于 `data.notice`（非空时）；实际存在的创建/更新时间补 `create_time_iso` / `update_time_iso`
- `--format pretty`：逐条展示完整标题、类型、归属人、创建/更新时间、链接；摘要默认展示，`--no-summary` 时省略；空字段省略，保留提示与分页说明
- 开启摘要时，`summary_highlighted` 在 JSON/pretty 中均最多 500 个 Unicode 字符（按原始字符串计数，含末尾 `...`）；超过时保留前最多 497 字符和 `...`，避免切开高亮标签。摘要不足以判断时读取正文，不能把摘要当作全文。
- 关闭摘要时，JSON 省略 `summary_highlighted`、pretty 不展示摘要；保留标题、链接、元信息、分页、citation 和 hint/notice。字段省略不表示正文为空，纯列表无需为此读取正文。
- `title_highlighted` / `summary_highlighted` 可能包含 `<h>` / `<hb>` 高亮标签，客户端对比前需先剥离

> **注意**：返回体不提供 `total`，`meta.count` 仅为当前页条数。需要精确统计的场景，按实际 `results` 做去重和累加，不用相关性 Top N 推断全量。结合返回 hint/notice 简要说明实际搜索条件。

## 引用要求

凡在最终回复中使用、改写或总结工具返回的信息，须保留工具结果 `citations` 字段中 `<url>...</url>` 内的原始 URL，并紧随对应表述以 `<RichMediaReference>["url"]</RichMediaReference>` 格式标注。

## 决策规则

- **身份快捷方式**：用户说“我创建的 / 我新建的 / 我最初创建的”文档，用 `--created-by-me`；用户说“我的 / 我负责的 / 我 owner 的”文档，用 `--owned-by-me`。`--owned-by-me` 是 owner 语义：转交出去的不算、转交给我的算。
- **时间维度选择**：
  - "我编辑的"、"我修改的" → `--edited-since` / `--edited-until`
  - "我评论的"、"我回复过的" → `--commented-since` / `--commented-until`，优先使用 `--commented-by-me`；需要指定其他评论者时使用 `--commenter-ids`
  - "我看过的"、"我打开过的"、"最近看过的" → `--opened-since` / `--opened-until`
  - "创建于"、"新建的" → `--created-since` / `--created-until`；省略创建者默认本人，不限创建者加 `--creator-ids all`。“我拥有、上个月创建”也需加 `all`，避免额外限定本人创建
  - "发给我的"、"某群里发过的" → `--sent-since` / `--sent-until`，按意图指定发送者、接收者或群聊
  - "投屏过的" → `--cast-since` / `--cast-until`；"我投屏过的"再显式加 `--presenter-ids` 本人 ID
- **作用域选择**：
  - "某个文件夹下" → `--folder-tokens`（doc-only）
  - "某个 wiki 空间下" → `--space-ids`（wiki-only）
  - 两者不能同时使用，混用会报错
- **密级 / 安全标签**：先按 [密级标签参考](lark-drive-secure-label.md) 解析当前 user 可见标签；唯一匹配后传 `--secure-label-ids`，否则停下让用户确认。
- **身份 flag 互斥**：`--owned-by-me` 和 `--owner-ids` 不要同时传；`--created-by-me` 和 `--creator-ids` 不要同时传。owner 维度与原始创建者维度可以组合，例如“我创建后转给王五 owner”用 `--created-by-me --owner-ids ou_wangwu`。
- **实体补全**：
  - 用户说"某个群里"，先用 `lark-im` 查 `chat_id`
  - 用户指定 owner、创建者、评论者、发送者、接收者或投屏者时，先解析对应 open_id，再按语义填人员参数；非本人可用 `lark-contact` 查询，不将人名直接传入
- **查询语义下推（keyword）**：`--query` 支持的服务端高级语法（`intitle:`、`""`、`OR`、`-`）优先使用，不要先模糊搜再在客户端二次过滤。
- **query 填写边界**：keyword 填标题片段、业务名词、项目名、会议名或文件内容关键词；semantic 用简短描述表达所找内容的含义。仅描述动作、时间范围、所有权、统计方式的词不算关键词，保持 `--query ""` 并依赖 filters。
- **证据核验**：列表/统计类答案必须来自搜索结果中的实际 URL/token 和类型/时间字段；内容问答必须能指出使用了哪些非污染候选。没有可验证候选时先扩大 query 或翻页，不要直接编总结。
- **时间表达**：
  - 单次请求的模糊相对时间（"过去 30 天"、"最近一周"）→ `--*-since 30d` / `--*-since 7d`；"最近半年"等较长范围由 CLI 拆窗，按返回的绝对时间继续；未拆窗的查询需要翻页时，在第一页前固定绝对起止时间
  - **日历表达**（"上个月"、"上周"、"本月"、"前年"、"今年 3 月"等明确日历单位）→ **必须算出绝对 `YYYY-MM-DD` 边界**（如"上个月" = 上一个日历月的 1 号 → 当月 1 号），**不要近似成 `1m`/`2m`**：CLI 里 `m` 是固定 30 天、`y` 固定 365 天，跟日历差 0-3 天，月末月初尤其容易偏出去
  - 文档中的 `"<YYYY-MM-DD>"` 是运行时占位符：执行命令前按当前日期计算并替换。例如"本月"应替换为本月第一天和下月第一天，不要把示例生成时的月份硬编码进答案
  - 绝对日期 → 直接 `YYYY-MM-DD` 或 RFC3339
- **分页策略**：当前结果不足以完成用户任务且 `has_more=true` 时，继续翻页；已找到明确目标或足够的有效候选时可以停止。标题词 + 正文词联合搜索尚未找到足够的有效 Top N 候选时，按上文规则最多检查 3 页。其他场景单轮翻页上限 5 页。
- **原始返回**：用户要求"原始数据"、"接口返回"时用 `--format json`，不额外做客户端精确过滤或摘要重写；JSON 摘要同样受上述 500 字符限制。

## 权限

| 操作 | 所需 scope |
|---|---|
| 搜索云空间（云盘/云存储）对象（文档 / Wiki / 表格等资源发现） | `search:docs:read` |

## 常见错误

| code | 含义 | 处理 |
|---|---|---|
| `10002` 且消息为 `activity is not supported for wiki, folder, catalog or shortcut` | 类型与行为不兼容 | 按[类型与范围选择](#类型与范围选择)检查是否把文档/知识空间误写为 wiki 类型；用户明确限定类型时不擅自删除。相同参数重试或切 semantic 无法解决 |
| `99992351` | `--owner-ids` / `--creator-ids` / `--commenter-ids` / `--sender-ids` / `--receiver-ids` / `--presenter-ids` 里有 open_id 超出**应用的通讯录可见范围**，服务端拒绝识别 | 让管理员在开发者后台把这些用户加进应用的"通讯录可见性"授权里；用户明确指定的人员不能悄悄删去；如需放宽条件，先征得确认。这和 `search:docs:read` scope 不是一回事 —— 是"应用能看见哪些人"而不是"应用能调用哪个接口" |
