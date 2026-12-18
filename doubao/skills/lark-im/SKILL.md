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

## Core Concepts

- **Message**: A single message in a chat, identified by `message_id` (om_xxx). Supports types: text, post, image, file, audio, video, sticker, interactive (card), share_chat, share_user, merge_forward, etc.
- **Chat**: A group chat or P2P conversation, identified by `chat_id` (oc_xxx).
- **Thread**: A reply thread under a message, identified by `thread_id` (om_xxx or omt_xxx).
- **Reaction**: An emoji reaction on a message.
- **Flag**: A bookmark on a message, thread, or chat.
- **Feed Shortcut**: A chat pinned to the current user's feed sidebar, identified by `feed_card_id` (an `oc_xxx` open_chat_id for CHAT type).
- **Feed Group**: A tag that groups feed cards in the feed list, identified by `feed_group_id` (ofg_xxx). Members are feed cards, each identified by `feed_id` + `feed_type`. Two types: `normal` (members managed explicitly) and `rule` (members auto-derived from rules).

## Resource Relationships

```
Chat (oc_xxx)
├── Message (om_xxx)
│   ├── Thread (reply thread)
│   ├── Reaction (emoji)
│   └── Resource (image / file / video / audio)
└── Member (user)
```

## Important Notes

### AppLink and Share Links

Messages may contain navigation links, shared message snapshots, or links to other resources. When reading or summarizing messages, read linked content needed for the task rather than treating the link label as its contents. A message's own `message_app_link` opens that message; links embedded in its content may reference additional material. Follow [AppLink identification and reading](references/lark-im-applinks.md) to identify the resource and choose the reading workflow.

When returning links, prefer CLI-returned values: use `chat_app_link` to open joined conversations, `message_app_link` to open messages, and `share_link` to invite others to groups. If manually building a joined-conversation AppLink, use `https://<applink_host>/client/chat/open?openChatId=<oc_xxx>`, never `chatId=<oc_xxx>` or `lark://...chat_id=<oc_xxx>`.

### Message Output

Check the exit status or `ok == true` before reading `data`, keep stderr separate from JSON stdout, and do not truncate JSON before parsing. On failure, preserve the original error.

The following rules apply to `+chat-messages-list`, `+messages-mget`, `+messages-search` and `+threads-messages-list`.

- **Sender names.** The CLI exposes `sender_name` as `sender.name` and falls back to the sender ID without a contact lookup or error. No contact scope or `application:bot.basic_info:read` is needed for name resolution. The CLI keeps `sender_i18n_names` for all locales and optional `open_bot_id` for bot senders. System messages have no sender name.
- **Reactions and edits.** Messages with reactions include `reactions` (counts and details). Only edited messages include `update_time`. Expanded `thread_replies` use the same enrichment. No separate `im.reactions.batch_query` call is needed. Pass `--no-reactions` to opt out. See [message enrichment](references/lark-im-message-enrichment.md) for `im:message.reactions:read`, output fields and missing data.

`+chat-messages-list` and `+messages-mget` return `messages` and `total` for the current result. Each message includes `message_id`, `msg_type`, `create_time`, `sender` and `content`. Use `--format json` for full content. Table output may truncate it. For rich-text posts, `content` is rendered text, including attachment markers.

### Searching Messages

When searching historical messages by topic or content (keywords, semantic recall, conclusions, etc.), first load and follow the `doubao-enterprise-search` skill (Enterprise Knowledge), whether or not the search is restricted to a specific chat, and even when a group name or `chat_id` is already known. Do not start with repeated `+messages-search` calls; use it only as a fallback when `doubao-enterprise-search` fails to find the requested information, because `+messages-search` only supports keyword search while `doubao-enterprise-search` can do semantic retrieval. Direct `lark-cli im` commands remain appropriate for reading a known `message_id` or thread, the latest messages, complete enumeration or exact counts, attachments, and message writes.

### Citation Requirements

Whenever the final response uses, paraphrases, or summarizes information returned by a tool, preserve the original URL from the tool result’s `citations` field (inside `<url>...</url>`) and cite it immediately after the corresponding statement using `<RichMediaReference>["url"]</RichMediaReference>`.

Use default JSON when citations are required. For compact Markdown, check `--help` for `--concise`. It omits the JSON envelope and `citations`. Do not combine it with an explicit `--format`, an enabled `--json`, or a non-empty `--jq`.

### Resource Rendering

- **Manual download.** For one attachment or a custom path, you **MUST** read [resource download](#im-messages-resources-download) first.
- **Auto-download.** `+chat-messages-list`, `+messages-mget` and `+threads-messages-list` accept `--download-resources`. By default, no binaries are downloaded and no `resources` array is returned. Prefer `+messages-mget --download-resources` for selected known messages. Eligible images, files, audio, video and media (including embedded post images and media) are saved to `./lark-im-resources/`. Each entry contains `message_id`, `key`, `type`, `local_path` and `size_bytes` on success. Check each [`resources[]` entry](references/lark-im-message-enrichment.md#resource-auto-download---download-resources-opt-in) for `error` and `local_path`. A failed attachment does not abort the pull.

Use the resource key in the rendered `content` with the matching `--type`.

| Resource | Marker in content | `--type` |
|---|---|---|
| Image | `[Image: img_xxx]` or `![Image](img_xxx)` in a post | `image` |
| File | `<file key="file_xxx" .../>` | `file` |
| Audio | `<audio key="file_xxx" duration="Xs"/>` | `file` |
| Video | `<video key="file_xxx" .../>` | `file` |
| Folder | `<folder key="file_xxx" ...>…</folder>` | Download each child file separately with `file` |
| Sticker | `[Sticker]` | Not downloadable |

Folders expand one level. Automatic downloads skip folder children. See [folder and post attachments](#folder-and-post-attachments) for examples.

### Card Messages (Interactive)

**Before sending, replying with, or updating any `interactive` card (`+messages-send` / `+messages-reply` / `messages.patch`), you MUST read [`references/card/lark-im-card-create.md`](references/card/lark-im-card-create.md) and follow its workflow.** The card JSON passed to `--msg-type interactive --content` (send/reply) or `messages.patch --data` (update) must be the output of that workflow — never hand-write or copy a card payload.

### Audio Messages

`--audio` sends a voice message and supports only Opus audio files, for example `.opus` files or Ogg Opus (`.ogg`) files. For `mp3`, `wav`, or other non-Opus audio, either convert to `.opus` first and keep using `--audio`, or send the original file as an attachment with `--file`.

### Sending Doc Content as a Message

When sending content fetched from a Lark doc as a message, fetch the doc with --doc-format im-markdown, then send it as a message using the --markdown format. The fetched content is already in markdown; in any content-forwarding scenario, keep the fetched original text and send it in the --markdown format. Note: if the doc contains a cite tag with type="user", keep it as-is and do not strip the tag.

### Flag Types

Flags support two layers:

- **Message-layer flag**: `(ItemTypeDefault, FlagTypeMessage)` — regular message bookmark
- **Feed-layer flag**: `(ItemTypeChat/ItemTypeThread/ItemTypeMsgThread, FlagTypeFeed)` — chat or thread as feed-layer bookmark

Item types for feed-layer flags:
- **ItemTypeChat** (1) = the chat itself; `item_id` is its `oc_` chat ID (`--chat-id` on `+flag-create` / `+flag-cancel`)
- **ItemTypeThread** (4) = thread in a topic-style chat
- **ItemTypeMsgThread** (11) = thread in a regular chat

To check whether specific items are flagged, use `+flag-batch-query` with their `item_id` / `item_type` / `flag_type` triples rather than scanning `+flag-list`.

### Feed Shortcut

- Only **CHAT-type** (`feed_card_id` is `oc_xxx`) is exposed via OpenAPI; doc/app/subscription shortcuts exist internally but are not yet whitelisted.
- All three operations (create/remove/list) are **user-identity only** — they sign with `user_access_token`.
- Batch size is **10 per call** for create/remove; list is a one-page wrapper with opaque `page_token` pagination.

## Shortcuts（推荐优先使用）

Shortcut 是对常用操作的高级封装（`lark-cli im +<verb> [flags]`）。有 Shortcut 的操作优先使用。下表以用户身份为例，标记和标签命令仅支持用户身份。点击命令名查看参数和限制。

群管理、消息分享与转发、表情、话题、文件与图片、Pin 和标签等原生接口见 [API Resources](references/lark-im-api.md)。调用原生 API 前，必须先运行 `lark-cli schema im.<resource>.<method>` 查看 `--data` 和 `--params` 参数结构。

> **Pro 私有路由**：仅当上下文出现固定标注 `合并转发消息 ID: <copied_id>，共 <message_count> 条` 时提取 `copied_id`。同一上下文可按出现顺序收集 1～10 个 ID，并按[私有命令说明](references/lark-im-shared-message-mget.md)调用 `im +shared-message-mget --message-ids ...`；普通数字或 `om_` Message ID 不触发。裸调用默认读取消息快照、话题回复和 reaction；仅当用户明确要求不读取话题回复或 reaction 时，分别增加 `--no-thread-replies` 或 `--no-reactions`。二进制资源在用户需要时增加 `--download-resources`，多个选项可组合使用。

| Shortcut | 说明 |
|----------|------|
| [`+chat-create`](references/lark-im-chat.md#im-chat-create) | 创建普通群或话题群，邀请成员 |
| [`+chat-list`](references/lark-im-chat.md#im-chat-list) | 列出已加入的群聊，使用 `--types=p2p,group` 包含单聊 |
| [`+chat-members-list`](references/lark-im-chat.md#im-chat-members-list) | 按成员类型列出群成员，检查 `truncations[]` |
| [`+chat-messages-list`](#im-chat-messages-list) | 按会话和时间范围读取群聊或单聊消息 |
| [`+chat-search`](references/lark-im-chat.md#im-chat-search) | 按群名或成员搜索群，获取 `chat_id` |
| [`+chat-update`](references/lark-im-chat.md#im-chat-update) | 更新群名或群描述 |
| [`+messages-edit`](references/lark-im-messages-edit.md) | 编辑自己发送的文本、富文本及其附件 |
| [`+message-read-users`](references/lark-im-message-read-status.md) | 查看一条消息的已读用户 |
| [`+messages-mget`](#im-messages-mget) | 按 ID 批量读取 1～50 条消息详情 |
| [`+shared-message-mget`](references/lark-im-shared-message-mget.md) | 读取合并转发快照，仅限上方 Pro 私有场景 |
| [`+messages-read-status`](references/lark-im-message-read-status.md) | 查询自己对 1～50 条消息的已读状态 |
| [`+messages-reply`](references/lark-im-messages-send-reply.md#im-messages-reply) | 回复消息，可在话题内回复 |
| [`+messages-resources-download`](#im-messages-resources-download) | 下载指定消息的图片或文件 |
| [`+messages-search`](references/lark-im-messages-search.md) | 搜索消息优先使用 `doubao-enterprise-search` 技能；该技能无法使用或检索不到所需信息时，可用本指令按关键词、发送者、时间等条件搜索（见 [Searching Messages](#searching-messages)） |
| [`+messages-send`](references/lark-im-messages-send-reply.md#im-messages-send) | 向群聊或个人发送消息 |
| [`+threads-messages-list`](references/lark-im-threads-messages-list.md) | 按话题或消息 ID 分页读取话题回复 |
| [`+flag-create`](references/lark-im-flag.md#im-flag-create) | 标记消息、会话或话题 |
| [`+flag-cancel`](references/lark-im-flag.md#im-flag-cancel) | 取消标记，未指定 `--flag-type` 时取消消息两层的有效标记 |
| [`+flag-list`](references/lark-im-flag.md#im-flag-list) | 按更新时间列出标记，`has_more=true` 表示未取完 |
| [`+flag-batch-query`](references/lark-im-flag.md#im-flag-batch-query) | 批量检查 1～50 项的标记状态 |
| [`+feed-shortcut-create`](references/lark-im-feed-shortcut.md#im-feed-shortcut-create) | 置顶会话，可指定列表头部或尾部 |
| [`+feed-shortcut-remove`](references/lark-im-feed-shortcut.md#im-feed-shortcut-remove) | 取消会话置顶，重复移除视为成功 |
| [`+feed-shortcut-list`](references/lark-im-feed-shortcut.md#im-feed-shortcut-list) | 分页查看置顶会话，`--no-detail` 跳过详情 |
| [`+feed-group-list`](references/lark-im-feed-groups.md#feed-group-list) | 列出当前用户的标签 |
| [`+feed-group-list-item`](references/lark-im-feed-groups.md#feed-group-list-item) | 分页列出指定标签中的会话 |
| [`+feed-group-query-item`](references/lark-im-feed-groups.md#feed-group-query-item) | 按 ID 查询标签中的指定会话 |

### Plain-text message lists

For a long list, do not parse a truncated tool preview. If you only need to read the conversation, use the compact output documented in [Message Output](#message-output) and the [`+chat-messages-list`](#im-chat-messages-list) examples; do not repeat the same read command here with a placeholder chat ID.

To convert full JSON into one line per message, first fetch it with `--format json` from [`+chat-messages-list`](#im-chat-messages-list), `+messages-mget`, or `+threads-messages-list` (follow pagination in the command reference), redirect **stdout only** to a `.json` file, then run the formatter:

```bash
python3 scripts/im_messages_to_text.py messages.json -o today_msgs.txt
```

Examples use `python3`. On Windows without the `python3` alias, use `py -3` or the full Python 3 path for this and every later `scripts/*.py` command.

The same JSON can instead be piped into the script on stdin. Keep stderr and the exit status separate from stdout; never write `Exit code`, logs, or a rendered/table view into the JSON file.

The formatter accepts only raw CLI JSON (a `.json` file or stdin). Do not pass its own `.txt` output, a rendered/table view, or an auto-saved transcript prefixed with `Exit code`. If the saved file is not valid JSON, re-run the read command with a clean stdout redirect instead of repeatedly cleaning, decoding or tail-reading the bad file. The script prints one line per message in ascending Beijing time; add `--include-replies` for embedded thread replies or `--with-id` for source lookup. Keep the JSON for `citations`, attachments and pagination, and check stderr for incomplete results.

### Get Messages Around a Specific Message

Use [`scripts/im_around.py`](scripts/im_around.py) to read up to 25 messages before and after a known `message_id` by default. The script automatically selects the chat or thread. Requires `lark-cli`.

```bash
python3 scripts/im_around.py --message-id om_xxx
python3 scripts/im_around.py --message-id om_xxx --before 10 --after 30
python3 scripts/im_around.py --message-id om_xxx --chat-id oc_xxx --anchor-time "2026-12-16T12:00:00+08:00"
```

- When the chat and message time are known, pass `--chat-id` with `--anchor-time` or `--anchor-time-ms` to skip the initial lookup.
- `>>` marks the target. Check stderr for `anchor_found=false`, `complete=false`, `truncated=true` or warnings before treating results as complete. For a full thread, use [`+threads-messages-list`](references/lark-im-threads-messages-list.md) with pagination.
- The script prints text snippets without `citations`. For the target alone, full content or citation sources, fetch the relevant IDs with [`+messages-mget`](#im-messages-mget).

### im +chat-messages-list

Fetch the message list for a conversation. Supports both group chats and direct messages.

This skill maps to the shortcut: `lark-cli im +chat-messages-list` (internally calls `GET /open-apis/im/v1/messages`, and automatically resolves the p2p chat_id when needed).

#### Chat message commands

```bash
# Get group chat messages (json output by default)
lark-cli im +chat-messages-list --chat-id oc_xxx

# Get direct messages with a user (pass open_id and resolve p2p chat_id automatically)
lark-cli im +chat-messages-list --user-id ou_xxx

# Read message context as compact Markdown
lark-cli im +chat-messages-list --chat-id oc_xxx --concise

# Specify a time range (ISO 8601)
lark-cli im +chat-messages-list --chat-id oc_xxx --start "2026-03-10T00:00:00+08:00" --end "2026-03-11T00:00:00+08:00"

# Specify a time range (date only)
lark-cli im +chat-messages-list --chat-id oc_xxx --start 2026-03-10 --end 2026-03-11

# Control sort order and page size (max 50)
lark-cli im +chat-messages-list --chat-id oc_xxx --order asc --page-size 20

# Fetch multiple pages automatically, up to 10 pages by default
lark-cli im +chat-messages-list --chat-id oc_xxx --page-all

# JSON output
lark-cli im +chat-messages-list --chat-id oc_xxx --format json
```

#### Chat message parameters

| Parameter | Required | Description |
|------|------|------|
| `--chat-id <id>` | One of two | Specify the conversation by its chat_id directly (e.g., group chat `oc_xxx`) |
| `--user-id <id>` | One of two | Resolve the P2P chat from the user’s `open_id` |
| `--start <time>` | No | Start time (ISO 8601 or date only) |
| `--end <time>` | No | End time (ISO 8601 or date only) |
| `--order <order>` | No | Sort order: `asc` / `desc` (default `desc`) |
| `--page-size <n>` | No | Page size (default 50, max 50) |
| `--page-token <token>` | No | Starting cursor, normally returned by a previous response |
| `--page-all` | No | Automatically fetch and merge subsequent pages; capped by `--page-limit` |
| `--page-limit <n>` | No | Maximum pages fetched by `--page-all` (default 10, range 1-1000) |

> Rule: `--chat-id` and `--user-id` are mutually exclusive. You must provide exactly one of them.

Use [message output options](#message-output) for `--no-reactions`, [compact output](#citation-requirements) for `--concise`, and [resource downloads](#resource-rendering) for `--download-resources`.

Use `--order asc` or `--order desc` to sort by creation time. The command rejects `--sort sender` and sorting by other fields. If asked to group or sort by sender, do so locally and disclose that step.

#### Thread Expansion (`thread_id`)

In JSON output, a message may contain a `thread_id` (`omt_xxx`) field, which means the message has replies in a thread. Use [`im +threads-messages-list`](references/lark-im-threads-messages-list.md) to inspect replies in that thread:

```bash
lark-cli im +threads-messages-list --thread omt_xxx
```

| Scenario | Recommendation |
|------|------|
| You need context | Call `im +threads-messages-list --order desc --page-size 10` for the discovered thread_id to inspect recent replies |
| The user asks for the "full discussion" | Use `im +threads-messages-list --order asc --page-size 50`, then paginate if needed |
| You only need an overview | Skip thread expansion |

#### Chat message output

In addition to the [shared message fields](#message-output), check these fields on each message.

| Field | Description |
|------|------|
| `deleted` | Whether the message has been recalled (always present, `true` = recalled) |
| `updated` | Whether the message has been edited after sending |
| `mentions` | Array of @mentions in the message; each item contains `{id, key, name}`. Present only when the message contains @mentions |
| `thread_id` | Thread ID (`omt_xxx`) if the message has replies in a thread. Present only when replies exist |

#### Pagination (`has_more` / `page_token`)

By default, `im +chat-messages-list` fetches one page. It returns `has_more` and `page_token` when more data is available. Use `--page-token` to continue:

```bash
lark-cli im +chat-messages-list --chat-id oc_xxx --page-token <PAGE_TOKEN>
```

With `--page-all`, `--page-token` sets the starting cursor. If `meta.pagination.complete=false`, resume from `meta.pagination.next_token` or raise `--page-limit`.

You can also fall back to the generic API:

```bash
lark-cli api GET /open-apis/im/v1/messages \
  --params 'container_id_type=chat&container_id=oc_xxx&page_size=50&page_token=<PAGE_TOKEN>'
```

#### Chat message errors

| Symptom | Root Cause | Solution |
|---------|---------|---------|
| `specify --chat-id <chat_id> or --user-id <open_id>` | Neither `--chat-id` nor `--user-id` was provided | You must provide exactly one |
| `--chat-id and --user-id cannot be specified together` | Both parameters were provided | Use only one |
| `P2P chat not found for this user` | `--user-id` was used but no p2p chat exists for the current identity and that user | Confirm the target direct-message relationship exists for the current identity |
| `--start: invalid time format` | Invalid time format | Use ISO 8601 or date-only format such as `2026-03-10` |
| Permission denied | Message read permissions are missing | Ensure the app has `im:message:readonly` and `im:chat:read` enabled |

#### Resolving a chat name

When the user refers to a chat by name and you don't have the `chat_id`, use [`+chat-search`](references/lark-im-chat.md#im-chat-search) first.

```bash
# Find chat_id by name, then list messages
lark-cli im +chat-search --query "<chat name keyword>" --format json
lark-cli im +chat-messages-list --chat-id <chat_id>
```

**Do not use `im chats search` or `+chat-list` — always use the `+chat-search` shortcut.**

If the `chat_id` is already known, use it directly to avoid extra API calls.

### im +messages-mget

Fetch message details in batch. Pass 1–50 comma-separated `om_` message IDs to `--message-ids`. Fetching multiple IDs in one request is more efficient than calling the API repeatedly.

This skill maps to the shortcut: `lark-cli im +messages-mget` (internally calls `GET /open-apis/im/v1/messages/mget`).

#### Batch lookup examples

```bash
# Fetch a single message
lark-cli im +messages-mget --message-ids om_xxx

# Fetch multiple messages in batch (comma-separated)
lark-cli im +messages-mget --message-ids "om_aaa,om_bbb,om_ccc"

# JSON output
lark-cli im +messages-mget --message-ids "om_aaa,om_bbb" --format json

# Preview the request without executing it
lark-cli im +messages-mget --message-ids "om_aaa" --dry-run
```

See [message output](#message-output) for shared fields and `--no-reactions`, and [resource rendering](#resource-rendering) for `--download-resources`.

#### Folder and post attachments

For `folder` messages, `content` carries a folder key; `mget` expands the folder one level (`GET /files/:file_key/folder`), rendering first-level children inside the folder tag. For individual downloads, see [`+messages-resources-download`](#im-messages-resources-download).

```
<folder key="file_v3_...g" name="assets" child_count="5">
  <file key="file_v3_...g" name="a.pdf"/>
  <folder key="file_v3_...g" name="sub" child_count="2"/>
</folder>
```

- `child_count` on the root folder is the total first-level item count reported by the API; when a folder has more first-level children than the render cap (10), the tag carries `has_more="true"`.
- `child_count` on a nested `<folder>` child is that child's own child count (a depth hint; nested folders are not expanded further).
- A genuinely empty folder renders as `<folder key="..." name="..." child_count="0"/>`.

For `post` messages, the attachment zone (top-level `files` array) is rendered as trailing lines in `content`, one per attachment:

- `<file key="file_xxx" name="report.pdf"/>` — a file with a display name (same tag style as a standalone `file` message)
- `<file key="file_xxx"/>` — a file with an empty display name (the server always backfills names, so this branch is rare but valid on the wire)
- `<folder key="file_xxx" name="assets"/>` — a folder attachment (`is_folder: true`). Like folder messages, the attachment is expanded one level (children rendered inside the tag) when runtime + message id are available; otherwise it degrades to this single-line tag.

#### Fetch details after listing messages

First get message IDs via `+chat-messages-list`, then fetch full content via `+messages-mget`:

```bash
# Get the message list
lark-cli im +chat-messages-list --chat-id oc_xxx --format json

# Fetch specific message details
lark-cli im +messages-mget --message-ids "om_aaa,om_bbb"
```

#### Batch lookup errors

| Symptom | Root Cause | Solution |
|---------|---------|---------|
| `--message-ids requires at least one message ID` | No message ID was provided | Provide at least one message ID |
| `invalid message ID: must start with om_` | Invalid message ID format | Message IDs must start with `om_` |
| Permission denied | Message read permission is missing | Ensure the app has `im:message:readonly` and `contact:user.base:readonly` enabled |
| Empty result | Message IDs do not exist or are not accessible | Verify the IDs and access permissions |

### im +messages-resources-download

Download an image or file attached to a message.

#### Match the resource before calling

- Pass all three required arguments together: `--message-id`, `--file-key`, `--type`. Take the ID and key from the same returned message. Match [resource markers](#resource-rendering) to the type, or use `image_key` from raw image content when available. Rendered `content` is not necessarily JSON.
- Reuse the saved complete response when display truncation hides the key. Otherwise read only the selected message with `+messages-mget`. Do not probe with a keyless download command or re-fetch the entire chat to recover one key.
- For forwarded resources, use the top-level `merge_forward` container’s `message_id`. With `--download-resources`, the same ID is also reported as `resources[].message_id`. Online document and slide links belong to their respective skills.
- For a folder, expand it with `lark-cli im files folder --recursive --file-key <folder_key> --srctype message --srcid <message_id>` first, then download individual files by their own keys. A folder itself cannot be downloaded.

The command fetches `GET /messages/:id/resources/:file_key` for standalone files, top-level `post` attachments in `files[]`, and files inside `<folder>...</folder>`.

#### Download commands

```bash
# Download an image (save to the current directory)
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image

# Download a file
lark-cli im +messages-resources-download --message-id om_xxx --file-key file_v3_xxx --type file

# Specify the output path
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image --output ./photo.png

# Preview the request without executing it
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image --dry-run
```

#### Download parameters

| Parameter | Required | Description |
|------|------|------|
| `--message-id <id>` | Yes | Message ID (`om_xxx` format) |
| `--file-key <key>` | Yes | Resource key (`img_xxx` or `file_xxx`) |
| `--type <type>` | Yes | Resource type: `image` or `file` |
| `--output <path>` | No | Output path, relative or absolute, that must resolve inside the built-in allowed roots (the working directory, `/tmp`, `~/files`); system and credential directories stay refused. When omitted, the command uses the attachment name when available and otherwise falls back to the resource key |
| `--dry-run` | No | Print the request only, do not execute it |

#### Download output

After [checking the exit status](#message-output), read `data.saved_path` (local path) and `data.size_bytes` (saved byte count).

#### Extract and download an image from a message

```bash
# Read one selected message, or reuse its saved complete response.
lark-cli im +messages-mget --message-ids om_xxx --format json
# From that SAME message: standalone images render as [Image: img_v3_xxx].
# Images embedded in a rich-text post render as ![Image](img_v3_xxx).

# Supply message ID, image key and type together.
lark-cli im +messages-resources-download --message-id om_xxx --file-key img_v3_xxx --type image --output ./photo.png --format json
```

After success, use `data.saved_path` to inspect the image; downloading does not mean its content was read.

#### Download errors

| Symptom | Root Cause | Solution |
|---------|---------|---------|
| Missing required flag / invalid argument | The command is incomplete or malformed | Read the full validation error and correct the named parameter; do not retry unchanged or invent other commands |
| Resource does not match the message | `file_key` and `message_id` came from different messages | Recheck the matched tuple in the saved response; for forwarded resources, check the top-level container before fetching the selected message again |
| Attachment unavailable | The message or resource is deleted, hidden, restricted, or inaccessible to the caller | Do not retry unchanged; report the exact CLI error |
| Retryable network error | The transfer did not complete | Only within the remaining task budget, make a bounded retry using the same matched IDs, type and output path; stop on validation or permission errors |
