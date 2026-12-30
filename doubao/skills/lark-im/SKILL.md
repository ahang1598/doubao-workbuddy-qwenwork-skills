---
name: lark-im
version: 1.0.0
description: "飞书即时通讯：收发消息和管理群聊。发送和回复消息、搜索聊天记录、管理群聊成员（含用户、AE / Agent Employee 和应用机器人）、上传下载图片和文件、管理表情回复、发送应用内/短信/电话加急、发送交互卡片（Interactive Card）。当用户需要发消息、查看或搜索聊天记录、创建或读取消息分享链接快照、下载聊天中的文件、查看群成员、搜索群、创建群聊或话题群、管理标记数据、管理 Feed 置顶（添加/移除/查询置顶会话）、管理标签数据、发送交互卡片时使用。"
metadata:
  requires:
    bins: ["lark-cli"]
  cliHelp: "lark-cli im --help"
---

# im (v1)

## 核心概念

- **Message** 会话中的单条消息`message_id` (om_xxx)，支持 text, post, image, file, audio, video, sticker, interactive (卡片), share_chat, share_user, merge_forward 等。
- **Chat** 群聊或单聊(P2P) `chat_id` (oc_xxx)。
- **Thread** 消息下的回复串`thread_id` (om_xxx 或 omt_xxx)。
- **Reaction** 消息的表情回复。
- **Flag** 消息、话题或会话标记。
- **Feed Shortcut** 当前用户侧栏置顶会话。CHAT 的`feed_card_id`为 open_chat_id (`oc_xxx`)。
- **Feed Group** 会话列表标签`feed_group_id` (ofg_xxx)。成员是 Feed 卡片，以`feed_id` + `feed_type`标识。`normal`手动管理成员，`rule`按规则自动确定。

## 资源关系

```
Chat (oc_xxx)
├── Message (om_xxx)
│   ├── Thread (reply thread)
│   ├── Reaction (emoji)
│   └── Resource (image / file / video / audio)
└── Member (user)
```

## 权威经验

### 效率优先

在完整满足用户需求的前提下，优先采用最简单、最直接的方式。

**关注路径权限**：本文件所在 skill 目录为**只读权限**，需新建或落盘文件时（如执行 `im_messages_search.py`、`im_messages_to_text.py`）须切换到 `SystemPrompt` 中可写的 `Main project directory`，并用 skill 的实际绝对路径定位脚本；勿在只读 skill 目录创建输出。

### 相关技能

查询用户信息可读取`lark-contact` skill。创建、读取或编辑文件时，飞书文档读取`lark-doc` skill，Word 文档读取`word` skill，Sheets/Excel 读取`sheet` skill，PPT/Slides 读取`ppt` skill，HTML 文件读取`html` skill。其他格式读取对应的 skill。

### AppLink 与分享链接

当任务需要读取飞书链接指向的内容时，按 [AppLink 指引](references/lark-im-applinks.md) 识别并读取所需资源。`message_app_link`指向消息本身，正文链接可另有所指。

优先返回 CLI 链接。`chat_app_link`打开已加入的会话，`message_app_link`打开消息，`share_link`邀人入群。手动拼接已加入会话的链接用`https://<applink_host>/client/chat/open?openChatId=<oc_xxx>`，禁用`chatId=<oc_xxx>`或`lark://...chat_id=<oc_xxx>`。

### 消息输出

保存 JSON 时，命令成功才解析，失败报告 stderr 原始错误。stderr 与 JSON stdout 分离，解析前禁止截断。有`ok`时确认`ok == true`再读`data`。

程序解析时用管道将 stdout 直传解析器，或在原命令中重定向到文件。自动保存的`Bash_*.txt`可能是截断预览。

以下适用于`+chat-messages-list`/`+messages-mget`/`+messages-search`/`+threads-messages-list`。

- **发送者** CLI 把`sender_name`映射为`sender.name`，缺失用 ID，不查通讯录、不报错。无需通讯录权限或`application:bot.basic_info:read`。保留各语言`sender_i18n_names`和机器人可选的`open_bot_id`。系统消息无发送者名。
- **表情与编辑** 有表情时含`reactions`计数和明细，仅编辑过的消息含`update_time`，展开的`thread_replies`同理。无需另调`im.reactions.batch_query`。`--no-reactions`不返回表情。`im:message.reactions:read`、字段及缺失情况见[说明](references/lark-im-message-enrichment.md)。

`+chat-messages-list` 和 `+messages-mget` 的 JSON 输出含本次的 `messages` 和 `total`。各条含 `message_id`、`msg_type`、`create_time`、`sender` 和 `content`。JSON 保留完整正文，表格可能截断。富文本 `content` 为含附件标记的渲染文本。

### 消息资源与下载

- **手动下载** 下载单个附件或指定保存路径时，**必须先阅读[资源下载说明](references/lark-im-messages-resources-download.md)**，并同时传入与该附件匹配的 `--message-id`、`--file-key` 和 `--type`。
- **自动下载（默认关闭）** 在 `+chat-messages-list`、`+messages-mget` 或 `+threads-messages-list` 中加上 `--download-resources`，即可将符合条件的附件保存到 `./lark-im-resources/`，并在对应消息中返回 `resources` 数组。已知目标消息 ID 时，优先用 `+messages-mget --download-resources`。逐项检查 `error` 和 `local_path`。单个附件下载失败不会中断消息拉取。输出格式见[消息增强说明](references/lark-im-message-enrichment.md#resource-auto-download---download-resources-opt-in)。
- **特殊情况** 表情包无法下载。[文件夹](#文件夹与富文本附件)无法直接下载，自动下载会跳过其中的文件。先用 `lark-cli im files folder --recursive --file-key <folder_key> --srctype message --srcid <message_id>` 展开文件夹，再用 `+messages-resources-download` 按各文件的 key 逐个下载。

### 交互卡片

**发送、回复或更新`interactive`卡片 (`+messages-send`/`+messages-reply`/`messages.patch`) 前必须先读 [`references/card/lark-im-card-create.md`](references/card/lark-im-card-create.md) 并遵循其流程。** 发送或回复的`--msg-type interactive --content`、更新的`messages.patch --data`只能用流程生成的 JSON，严禁手写或复制。

### 语音消息

`--audio`发语音仅支持 Opus，如`.opus`、Ogg Opus (`.ogg`)。`mp3`、`wav`等非 Opus 音频先转`.opus`再用`--audio`，或用`--file`发原件。

### 发送文档内容

发飞书文档内容用 --doc-format im-markdown 读取，所得即 Markdown，用 --markdown 发送。任何转发均用 --markdown 原样发送，保留 type="user" 的 cite 标签。

### 标记类型

标记分两层。

- **消息层** `(ItemTypeDefault, FlagTypeMessage)`标记普通消息。
- **Feed 层** `(ItemTypeChat/ItemTypeThread/ItemTypeMsgThread, FlagTypeFeed)`标记会话或话题。

Feed 层对象类型
- **ItemTypeChat** (1) 会话，`item_id`为`oc_`会话 ID（`+flag-create` / `+flag-cancel`用`--chat-id`）。
- **ItemTypeThread** (4) 话题群中的话题。
- **ItemTypeMsgThread** (11) 普通群中的话题。

查指定项的标记状态用`+flag-batch-query`传`item_id` / `item_type` / `flag_type`三元组，不扫描`+flag-list`。

### Feed 置顶

- OpenAPI 仅开放 **CHAT**（`feed_card_id`为`oc_xxx`），文档、应用、订阅置顶仅内部可用。
- 创建、移除、列表**仅限用户身份**，用`user_access_token`签名。
- 创建或移除**每次最多 10 项**，列表每次一页，以不透明`page_token`翻页。

## Shortcuts（推荐优先使用）

Shortcut 是对常用操作的高级封装（`lark-cli im +<verb> [flags]`）。有 Shortcut 的操作优先使用。下表以用户身份为例，标记和标签命令仅支持用户身份。点击命令名查看参数和限制。

群管理、消息分享与转发、表情、话题、文件与图片、Pin 和标签等原生接口见 [API 资源](references/lark-im-api.md)。调用原生 API 前，必须先运行 `lark-cli schema im.<resource>.<method>` 查看 `--data` 和 `--params` 参数结构。

> **Pro 私有路由**：仅当上下文出现固定标注 `合并转发消息 ID: <copied_id>，共 <message_count> 条` 时提取 `copied_id`。同一上下文可按出现顺序收集 1～10 个 ID，并按[私有命令说明](references/lark-im-shared-message-mget.md)调用 `im +shared-message-mget --message-ids ...`；普通数字或 `om_` Message ID 不触发。裸调用默认读取消息快照、话题回复和表情回复；仅当用户明确要求不读取话题回复或表情回复时，分别增加 `--no-thread-replies` 或 `--no-reactions`。二进制资源在用户需要时增加 `--download-resources`，多个选项可组合使用。

|Shortcut|说明|
|---|---|
|[`+chat-create`](references/lark-im-chat.md#im-chat-create)|创建普通群或话题群，邀请成员|
|[`+chat-list`](references/lark-im-chat.md#im-chat-list)|列出已加入的群聊，使用 `--types=p2p,group` 包含单聊|
|[`+chat-members-list`](references/lark-im-chat.md#im-chat-members-list)|按成员类型列出群成员，检查 `truncations[]`|
|[`+chat-messages-list`](#im-chat-messages-list)|按会话和时间范围读取群聊或单聊消息|
|[`+chat-search`](references/lark-im-chat.md#im-chat-search)|按群名或成员搜索群，获取 `chat_id`|
|[`+chat-update`](references/lark-im-chat.md#im-chat-update)|更新群名或群描述|
|[`+messages-edit`](references/lark-im-messages-edit.md)|编辑自己发送的文本、富文本及其附件|
|[`+message-read-users`](references/lark-im-message-read-status.md)|查看一条消息的已读用户|
|[`+messages-mget`](#im-messages-mget)|按 ID 批量读取 1～50 条消息详情|
|[`+shared-message-mget`](references/lark-im-shared-message-mget.md)|读取合并转发快照，仅限上方 Pro 私有场景|
|[`+messages-read-status`](references/lark-im-message-read-status.md)|查询自己对 1～50 条消息的已读状态|
|[`+messages-reply`](references/lark-im-messages-send-reply.md#im-messages-reply)|回复消息，可在话题内回复|
|[`+messages-resources-download`](references/lark-im-messages-resources-download.md)|下载指定消息的图片或文件|
|[`+messages-search`](#im-messages-search)|搜索指定会话中的消息（统一通过 [`scripts/im_messages_search.py`](scripts/im_messages_search.py) 执行）|
|[`+messages-send`](references/lark-im-messages-send-reply.md#im-messages-send)|向群聊或个人发送消息|
|[`+threads-messages-list`](references/lark-im-threads-messages-list.md)|按话题或消息 ID 分页读取话题回复|
|[`+flag-create`](references/lark-im-flag.md#im-flag-create)|标记消息、会话或话题|
|[`+flag-cancel`](references/lark-im-flag.md#im-flag-cancel)|取消标记，未指定 `--flag-type` 时取消消息两层的有效标记|
|[`+flag-list`](references/lark-im-flag.md#im-flag-list)|按更新时间列出标记，`has_more=true` 表示未取完|
|[`+flag-batch-query`](references/lark-im-flag.md#im-flag-batch-query)|批量检查 1～50 项的标记状态|
|[`+feed-shortcut-create`](references/lark-im-feed-shortcut.md#im-feed-shortcut-create)|置顶会话，可指定列表头部或尾部|
|[`+feed-shortcut-remove`](references/lark-im-feed-shortcut.md#im-feed-shortcut-remove)|取消会话置顶，重复移除视为成功|
|[`+feed-shortcut-list`](references/lark-im-feed-shortcut.md#im-feed-shortcut-list)|分页查看置顶会话，`--no-detail` 跳过详情|
|[`+feed-group-list`](references/lark-im-feed-groups.md#feed-group-list)|列出当前用户的标签|
|[`+feed-group-list-item`](references/lark-im-feed-groups.md#feed-group-list-item)|分页列出指定标签中的会话|
|[`+feed-group-query-item`](references/lark-im-feed-groups.md#feed-group-query-item)|按 ID 查询标签中的指定会话|

### 读取指定消息的上下文

[`scripts/im_around.py`](scripts/im_around.py) 依赖`lark-cli`，自动选会话或话题，默认读已知`message_id`前后各最多 25 条。

Windows 上若无 `python3`，以下脚本可用 `py -3` 或 Python 3 完整路径。

```bash
python3 scripts/im_around.py --message-id om_xxx
python3 scripts/im_around.py --message-id om_xxx --before 10 --after 30
python3 scripts/im_around.py --message-id om_xxx --chat-id oc_xxx --anchor-time "2026-12-16T12:00:00+08:00"
```

- 已知会话和时间时，`--chat-id`配合`--anchor-time`或`--anchor-time-ms`跳过首次查询。
- `>>`标记目标。确认完整前检查 stderr 的`anchor_found=false`、`complete=false`、`truncated=true`或警告。完整话题用 [`+threads-messages-list`](references/lark-im-threads-messages-list.md) 分页读。
- 片段无`citations`。仅取目标、需全文或引用来源时用 [`+messages-mget`](#im-messages-mget) 按 ID 取。

### im +messages-search

命令自动查消息 ID (`POST /open-apis/im/v1/messages/search`)、批量取详情 (`GET /open-apis/im/v1/messages/mget`) 并补充会话信息。

#### 消息搜索

- **限定具体会话**时，在可写目录用绝对路径执行 [`scripts/im_messages_search.py`](scripts/im_messages_search.py) 并传 `--chat-id`；**禁止直接跑 `lark-cli im +messages-search` 或追加 `2>&1`/`head`/`tee`/重定向**。
  - **默认语义搜索**。查事实、建议、决策、讨论或进展时传 `--search-mode semantic`。`--query` 必须是完整、可独立理解的自然语言。查特定主题无需拉取全部历史再本地筛选。模式不明时直接用语义搜索，不追问。语义结果足够时无需另取原消息。
  - **仅当用户明确要求统计字词出现次数或列举出现次数时，才用关键词搜索**。`--query`传原文，省略`--search-mode`。
  - 同一任务禁止混用语义和关键词搜索；语义结果已足够（尤其 `has_more=false`）时直接作答，勿再补跑关键词或 `+chat-messages-list --page-all`。
  - **直接阅读脚本输出，禁止接管道（json.load/`jq`/`head`/`tee`）或重定向** 输出超长时脚本返回的是带中文提示的摘要而非纯 JSON，需用脚本做统计或解析时，直接读取提示中保存的 .json 原文件
- **未限定具体会话**时，即使精确匹配也用`doubao-enterprise-search`。仅限发送者、时间范围或“所有群聊”均属此类。

**尽量一次搜全，限制补查次数**：
先按检索目标确定调用次数：围绕同一主题、依赖相同上下文且可由同一批资料回答的多个内部子问题，应合并为一次调用；主题、对象或所需资料相互独立的问题，应分别调用。同一检索目标默认只调用一次，仅在以下情况可以或必须补查：

   - 后续查询明确依赖首次结果中的新实体、新线索或新材料；
   - 用户对该检索目标新增或澄清了查询要求；
   - 对于有限候选集，首次结果未覆盖全部必要候选对象，此时必须针对未覆盖对象补查，不得用“信息不足”或免责声明代替。
   - 首次结果为空或明显未覆盖用户问题，且能识别具体的 query 构造问题。有效修正包括补全遗漏上下文、修正实体或指代、移除错误限定，或将范围过大的目标拆分为可独立检索的子目标。

补查必须具有明确的有效变化，只包含缺失对象、新增要求、新线索或已识别问题的修正，不得重复已覆盖范围，也不得新增用户未表达的范围、维度或结论。不得仅替换同义词、调整关键词顺序，或在检索范围和意图未发生实质变化时重复调用；无法识别新的有效修正时，应停止重试。补查后仍无信息时，才能将对应对象标记为“未确认”。

|请求|模式|查询参数|
|---|---|---|
|群里有人建议过 SKILL.md 最好写多长吗？|语义搜索|`--search-mode semantic --query "群里对 SKILL.md 的合适篇幅有什么建议？"`|
|群里讨论 SKILL.md 时说的 7500 是篇幅建议还是截断上限？|语义搜索|`--search-mode semantic --query "讨论 SKILL.md 时提到的 7500 是建议篇幅还是截断上限？"`|
|统计这个群里“7500”这个字符串一共出现了几次。|关键词搜索|`--query "7500" --page-all`|
|列出这个群里“暂停灰度发布”原文每次出现时的上下文。|关键词搜索|`--query "暂停灰度发布" --page-all`|

```bash
# 限两个指定群、发送者和时间
python3 "/绝对路径/lark-im/scripts/im_messages_search.py" --chat-id oc_xxx,oc_yyy --search-mode semantic --query "项目审批通过后，团队最终确定的上线时间是什么时候？" --sender ou_xxx --start "2026-03-13T00:00:00+08:00" --end "2026-03-20T23:59:59+08:00" --format json
```

“找一下上周谁提过版本延期”未指定会话，用`doubao-enterprise-search`限上周。

#### 搜索参数

|参数|必填|说明|
|---|---|---|
|`--chat-id <ids>`|是|会话 ID，逗号分隔`oc_xxx,oc_yyy`|
|`--search-mode <mode>`|条件|默认`--search-mode semantic`，仅[统计或列举原文出现情况](#消息搜索)时省略|
|`--query <text>`|是|不能为空。语义搜索用完整、可独立理解的自然语言，关键词搜索用原词或短语|
|`--sender <ids>`|否|发送者 open_id，逗号分隔，如`ou_xxx`|
|`--include-attachment-type <type>`|否|筛选`file`/`image`/`video`/`link`|
|`--chat-type <type>`|否|`--chat-type group`未指明具体群，必传`--chat-id`|
|`--sender-type <type>`|否|发送者`user`/`bot`|
|`--exclude-sender-type <type>`|否|排除`user`/`bot`的消息|
|`--is-at-me`|否|只看提及`@me`的消息|
|`--at-chatter-ids <ids>`|否|被 @ 用户的 open_id，逗号分隔`ou_xxx,ou_yyy`，也匹配`@all`|
|`--start <time>`|否|起点须带本地时区偏移，如`2026-03-24T00:00:00+08:00`|
|`--end <time>`|否|终点须带本地时区偏移，如`2026-03-25T23:59:59+08:00`|
|`--page-size <n>`|否|每页 1-50 条，默认 20|
|`--page-token <token>`|否|起始游标，通常取上次返回值|
|`--page-all`|否|自动翻至末页，最多 40 页|
|`--page-limit <n>`|否|自动翻页上限为 1–40 页。单独设置即可启用自动翻页，与 `--page-all` 同用时以 `--page-limit` 为准|
|`--format <fmt>`|否|`json`(默认)/`pretty`/`table`/`ndjson`/`csv`|
|`--as <identity>`|否|身份`user`/`bot`|
|`--dry-run`|否|只打印请求，不执行|
|`--limit <n>`|否|落盘阈值（字符数，默认 `12000`）|
|`--output-dir <dir>`|否|落盘相对目录，默认 `im_messages_search_tmp`|

#### 搜索结果

[`scripts/im_messages_search.py`](scripts/im_messages_search.py) 在子进程调用 CLI 并分离 stdout/stderr：< 12000 字符直出 JSON；>= 12000 字符将原始 stdout 存至 `im_messages_search_tmp/*.json`，返回路径、简略消息（保留 `_citation`/`message_app_link`、`content`、`context_messages_count` 及分页）与结构示意，需全文再读原文件。

成功响应含 `ok: true` 和 `data.messages` 数组。各项含[公共字段](#消息输出)、[消息详情](#消息列表输出)和会话信息。

- 会话 ID 为`chat_id`，`chat_type`为`group`或`p2p`。
- `chat_name`为群名或单聊对方姓名。单聊`chat_partner`含对方`open_id`和`name`。
- 可含`context_messages`，`{"ref":"om_xxx"}`指本页已展开的消息。
- pretty 的`chat`列显示群名或单聊的`"p2p"`。

附件标记见[资源下载说明](references/lark-im-messages-resources-download.md)。搜索不下载附件。

答复使用、转述或总结本命令的结果时，保留`citations`中`<url>...</url>`内的原始 URL（超长摘要保留同值 `_citation.url`），紧跟对应陈述用`<RichMediaReference>["url"]</RichMediaReference>`引用。

#### 分页

- **按页读取** 默认先查一页（20 条）。若已满足用户要求，即使还有后续页也无需继续读取。
- **分批读取** 预计需要多页时，可单独用 `--page-limit`。建议每批最多 5 页或 100 条，以先达到者为准。默认每页 20 条时可用 `--page-limit 5`，每页 50 条时可用 `--page-size 50 --page-limit 2`。
  - 需要更大批次时，建议单次不超过 200 条。逐批判断是否需要下一批，累计读取 400 条时再评估一次。以上条数均为建议值，CLI 按页数限制自动翻页。
- **完整覆盖** 仅明确要求全量枚举/统计出现次数时才用 `--page-all`；探索式找观点禁用，优先单页或 `--page-limit`。

命令成功退出也可能只返回部分结果。从每次返回的 JSON 或落盘摘要中查看 `data.has_more`。

- `data.has_more=true` 表示有后续页。仍需更多时，将返回的 `data.page_token` 传给 `--page-token`，保持会话 ID、模式、查询、筛选条件和每页条数不变。
- 若返回 `meta.pagination.complete`，可据此判断是否翻完。`meta.pagination.next_token` 是续查游标。服务限制见 `data.notice`（如有）。
- `partial_error` 或 `missing_message_ids` 表示结果不全。若续查所需的游标缺失或重复，停止并说明缺口。

#### 总结与报告

- 主题总结即使引用原文也用语义搜索。
  - 简短总结在信息足够时即可停止，说明实际覆盖范围。
  - 完整的主题报告需覆盖指定范围内的所有结果。仍有后续页时，按[分页](#分页)规则用返回的游标续查。未能查全时说明限制。
- 指定群的完整周报用 [`+chat-messages-list`](#im-chat-messages-list) 按指定日期读取，检查分页是否完整。周报未给日期取本周一至今。按需本地筛选发送者。
- 按主题或话题分组，说明影响总结的信息缺口。
- 完整历史或消息总数用[消息列表](#im-chat-messages-list)分页读取。

#### 搜索错误

|现象|原因|处理|
|---|---|---|
|No literal match|可能无此词|不可用语义相关消息代替精确命中|
|Unknown flag `--search-mode`|此版 CLI 不支持语义搜索|说明限制，不得擅自省略参数或扩大范围|
|Permission denied|未授权搜索|请智能体平台授予`search:message`|

### im +chat-messages-list

`lark-cli im +chat-messages-list` 调用 `GET /open-apis/im/v1/messages` 读取群聊或单聊消息，按需自动解析 P2P 会话 ID。勿用占位会话 ID 重复读取。

- **默认优先使用 `--concise`**。阅读、筛选、提取待办或总结时，直接使用精简 Markdown，无需调用解析脚本。该格式不含 JSON 外层和 `citations`。
- **仅当需要引用来源、结构化字段或按行导出文本时**，省略 `--concise`，改用 `--format json`。
  - 拿到 JSON 后，如需将正文转成逐行文本供筛选或导出，优先使用 [`scripts/im_messages_to_text.py`](scripts/im_messages_to_text.py)，勿自行重写正文解析逻辑。
  - 答复使用、转述或总结本命令的结果时，保留`citations`中`<url>...</url>`内的原始 URL，紧跟对应陈述用`<RichMediaReference>["url"]</RichMediaReference>`引用。
- **限制 `--page-all`**：默认 10 页 × 50 条 = 500 条，**探索式找观点不要用**，仅保留给「完整周报 / 全量枚举」。找上下文优先 [`im_around.py`](#读取指定消息的上下文)（`--message-id`），或窄时间窗 + `--page-all --page-limit 2`。

#### 消息列表命令

```bash
# 群聊
lark-cli im +chat-messages-list --chat-id oc_xxx --concise

# 单聊，凭 open_id 自动解析 P2P 会话 ID
lark-cli im +chat-messages-list --user-id ou_xxx --concise

# ISO 8601 时间范围
lark-cli im +chat-messages-list --chat-id oc_xxx --start "2026-03-10T00:00:00+08:00" --end "2026-03-11T00:00:00+08:00" --concise

# 仅日期
lark-cli im +chat-messages-list --chat-id oc_xxx --start 2026-03-10 --end 2026-03-11 --concise

# 排序和页大小（≤50）
lark-cli im +chat-messages-list --chat-id oc_xxx --order asc --page-size 20 --concise

# 自动翻页，默认上限 10 页
lark-cli im +chat-messages-list --chat-id oc_xxx --page-all --concise

# 需要保留引用来源或结构化字段
lark-cli im +chat-messages-list --chat-id oc_xxx --format json
```

#### 消息列表参数

|参数|必填|说明|
|---|---|---|
|`--chat-id <id>`|二选一|指定 chat_id，如群聊`oc_xxx`|
|`--user-id <id>`|二选一|按`open_id`解析 P2P 会话|
|`--start <time>`|否|起点，ISO 8601 或日期|
|`--end <time>`|否|终点，ISO 8601 或日期|
|`--order <order>`|否|`asc`/`desc`，默认`desc`|
|`--page-size <n>`|否|每页默认 50，最多 50|
|`--page-token <token>`|否|起始游标，通常取上次返回值|
|`--page-all`|否|自动翻页（默认 10 页 = 500 条），仅限完整周报/全量枚举，探索式找观点勿用|
|`--page-limit <n>`|否|`--page-all`页数上限 1-1000，默认 10|
|`--concise`|否|不得与显式 `--format`（含 `--format json`）、启用的 `--json` 或非空 `--jq` 同用|

> `--chat-id`和`--user-id`必须二选一。

另见[`--no-reactions`](#消息输出)、[`--download-resources`](#消息资源与下载)。

`--order asc`或`--order desc`仅按创建时间排序，不支持`--sort sender`等其他字段。按发送者分组或排序须本地处理并说明。

#### 展开话题 (`thread_id`)

JSON 有`thread_id` (`omt_xxx`) 表示有话题回复，用 [`im +threads-messages-list`](references/lark-im-threads-messages-list.md) 查看。

```bash
lark-cli im +threads-messages-list --thread omt_xxx --concise
```

|需求|建议|
|---|---|
|上下文|按该 thread_id 用`im +threads-messages-list --order desc --page-size 10 --concise`看最近回复|
|完整讨论|`im +threads-messages-list --order asc --page-size 50 --concise`，按需翻页|
|仅概览|跳过话题展开|

#### 消息列表输出

读取 JSON 时，除[公共字段](#消息输出)外，逐条检查下列字段。

|字段|含义|
|---|---|
|`deleted`|必有，`true`表示已撤回|
|`updated`|发送后是否编辑|
|`mentions`|仅 @ 时有，数组元素`{id, key, name}`|
|`thread_id`|仅有话题回复时返回`omt_xxx`|

**按需将 JSON 转成逐行文本** 可直接复用已有的完整 JSON 或工具落盘文件，也可将 `--format json` 的 stdout 单独保存为 `messages.json`。

```bash
python3 scripts/im_messages_to_text.py messages.json -o today_msgs.txt
# 或直接读取完整的工具落盘文件，保留消息 ID 方便回查
python3 scripts/im_messages_to_text.py Bash_xxx.txt --with-id -o today_msgs.txt
```

脚本从文件或 stdin 读取完整 JSON，兼容首尾独立的 `Exit code 0`、`warning: citation meta report failed` 和 `warning: reactions_partial_failed` 行。告警本身可能含 JSON，勿从第一个 `{` 开始解析。勿传截断预览、精简 Markdown、表格或已转换的文本。默认按北京时间升序，`--include-replies` 包含内嵌回复，`--with-id` 显示消息 ID。完整性提示见 stderr，引用、附件和分页信息见原 JSON。

#### 分页 (`has_more` / `page_token`)

`im +chat-messages-list` 默认一页。JSON 中 `has_more=true` 时，可将 `page_token` 传给 `--page-token` 续取。

```bash
lark-cli im +chat-messages-list --chat-id oc_xxx --page-token "<PAGE_TOKEN>" --concise
```

`--page-all`用`--page-token`指定起点。若`meta.pagination.complete=false`，从`meta.pagination.next_token`续取或增大`--page-limit`。

可回退到通用 API。

```bash
lark-cli api GET /open-apis/im/v1/messages \
  --params 'container_id_type=chat&container_id=oc_xxx&page_size=50&page_token=<PAGE_TOKEN>'
```

#### 消息列表错误

|现象|原因|处理|
|---|---|---|
|`specify --chat-id <chat_id> or --user-id <open_id>`|`--chat-id`和`--user-id`均未传|二选一|
|`--chat-id and --user-id cannot be specified together`|同时传入|只传一个|
|`P2P chat not found for this user`|当前身份与`--user-id`指定用户无 p2p 会话|确认单聊关系|
|`--start: invalid time format`|格式错误|用 ISO 8601 或日期，如`2026-03-10`|
|Permission denied|缺读消息权限|确认应用已开通`im:message:readonly`和`im:chat:read`|

#### 按名称查找群聊

按群名查找且未知`chat_id`时，先用 [`+chat-search`](references/lark-im-chat.md#im-chat-search)。

```bash
# 按名查 chat_id 再列消息
lark-cli im +chat-search --query "<chat name keyword>" --format json
lark-cli im +chat-messages-list --chat-id "<chat_id>" --concise
```

**按名查群只用`+chat-search`，禁用`im chats search`或`+chat-list`。**

已知`chat_id`直接用，避免额外调用。

### im +messages-mget

批量取详情时`--message-ids`传 1–50 个逗号分隔的`om_`消息 ID，比逐条调用高效。

`lark-cli im +messages-mget`调用`GET /open-apis/im/v1/messages/mget`。

答复使用、转述或总结本命令的结果时，保留`citations`中`<url>...</url>`内的原始 URL，紧跟对应陈述用`<RichMediaReference>["url"]</RichMediaReference>`引用。

#### 批量查询示例

```bash
# 单条
lark-cli im +messages-mget --message-ids om_xxx

# 批量，逗号分隔
lark-cli im +messages-mget --message-ids "om_aaa,om_bbb,om_ccc"

# JSON
lark-cli im +messages-mget --message-ids "om_aaa,om_bbb" --format json

# 仅预览，不执行
lark-cli im +messages-mget --message-ids "om_aaa" --dry-run
```

如需每条消息一行，可将原始 JSON 保存为 `messages.json`，用 `python3 scripts/im_messages_to_text.py messages.json -o messages.txt` 转换。

见[公共字段和`--no-reactions`](#消息输出) 及 [`--download-resources`](#消息资源与下载)。

#### 文件夹与富文本附件

`folder`的`content`含目录 key。`mget`用`GET /files/:file_key/folder`在目录标签内展开一层。逐项下载见 [`+messages-resources-download`](references/lark-im-messages-resources-download.md)。

```
<folder key="file_v3_...g" name="assets" child_count="5">
  <file key="file_v3_...g" name="a.pdf"/>
  <folder key="file_v3_...g" name="sub" child_count="2"/>
</folder>
```

- 根目录`child_count`为 API 返回的直接子项总数。超过展示上限 10 项时带`has_more="true"`。
- 嵌套`<folder>`的`child_count`指自身子项数，提示深度，不再展开。
- 空目录显示`<folder key="..." name="..." child_count="0"/>`。

`post`顶层`files`数组中的附件渲染在`content`末尾，每项一行。

- `<file key="file_xxx" name="report.pdf"/>`有显示名，同独立`file`。
- `<file key="file_xxx"/>`无显示名，协议允许，因服务端回填而少见。
- `<folder key="file_xxx" name="assets"/>`目录附件 (`is_folder: true`)，有运行时和消息 ID 时在标签内展开一层，否则仅此单行。

独立文件、`post`顶层`files[]`附件和`<folder>...</folder>`内文件均调用`GET /messages/:id/resources/:file_key`。

#### 获取列表后查询详情

需要按 ID 读取详情时，可从已有列表的 JSON 中提取 `message_id`，再用 `+messages-mget` 批量获取。

```bash
# 需要从列表提取 message_id
lark-cli im +chat-messages-list --chat-id oc_xxx --format json

# 取指定消息详情
lark-cli im +messages-mget --message-ids "om_aaa,om_bbb"
```

#### 批量查询错误

|现象|原因|处理|
|---|---|---|
|`--message-ids requires at least one message ID`|缺消息 ID|至少传一个|
|`invalid message ID: must start with om_`|格式错误|须以`om_`开头|
|Permission denied|缺读消息权限|确认应用已开通`im:message:readonly`和`contact:user.base:readonly`|
|Empty result|消息不存在或不可见|核对 ID 和权限|
