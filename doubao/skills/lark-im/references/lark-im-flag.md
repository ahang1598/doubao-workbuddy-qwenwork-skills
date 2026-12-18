# Flag

## im +flag-create

This skill maps to shortcut: `lark-cli im +flag-create`. Underlying API: `POST /open-apis/im/v1/flags`.

### Default Behavior

- **Message-layer flag** (default): `item_type=default, flag_type=message`
- **Feed-layer flag**: Use `--flag-type feed` — automatically detects chat type to determine `item_type`:
  - Topic-style chat (`chat_mode=topic`) → `item_type=thread`
  - Regular chat (`chat_mode=group`) → `item_type=msg_thread`
- **Chat flag**: Use `--chat-id` instead of `--message-id` to flag the whole chat: `item_type=chat, flag_type=feed`. It reads no message or chat data, and `--item-type` / `--flag-type` cannot be combined with it.

### Commands

```bash
# Flag a message (default: message-layer)
lark-cli im +flag-create --as user --message-id om_xxx

# Flag a whole chat (group or p2p) by its chat ID
lark-cli im +flag-create --as user --chat-id oc_xxx

# Create feed-layer flag (auto-detects chat type)
lark-cli im +flag-create --as user --message-id om_xxx --flag-type feed

# Explicit item-type override (rarely needed)
lark-cli im +flag-create --as user --message-id om_xxx --item-type thread --flag-type feed

# Preview request (dry-run, doesn't send)
lark-cli im +flag-create --as user --message-id om_xxx --dry-run
```

### Parameters

| Parameter | Required | Description |
|------|------|------|
| `--message-id <om_xxx>` | One of `--message-id` / `--chat-id` | Message ID |
| `--chat-id <oc_xxx>` | One of `--message-id` / `--chat-id` | Chat ID; flags the chat itself |
| `--flag-type <name>` | No | Messages only: `message` (default) or `feed` |
| `--item-type <name>` | No | Messages only: override auto-detection: `default\|thread\|msg_thread` (rarely needed) |
| `--as user` | Required | Currently only supports user identity |

### Valid Combinations

The server only accepts these `(item_type, flag_type)` pairs:

- `(default, message)` — regular message flag
- `(chat, feed)` — the chat itself (`--chat-id`)
- `(thread, feed)` — feed flag in topic-style chat
- `(msg_thread, feed)` — feed flag in regular chat

### Permissions

- Required scope: `im:feed.flag:write`
- `im:message.group_msg:get_as_user`, `im:message.p2p_msg:get_as_user`, and `im:chat:read` are checked only when `--flag-type feed` is used without explicit `--item-type`, so the CLI can auto-detect chat type. `--chat-id` never needs them.
- If missing, CLI will prompt with agent platform grant `...`

### Note

- **`ok: true` is the confirmation**: the create API returns empty `data`, so do not re-check a successful create.
- **To check the state later** (for example, when the user asks), query the flag's triple with [`+flag-batch-query`](#im-flag-batch-query), whose triple table lists the `item_type` / `flag_type` values. Do not scan `+flag-list` for it: that can require full pagination. Reads are eventually consistent, so a query right after the create can still show the previous state.

```bash
# Check a chat flag; --enrich-chat=false skips the chat lookup and its scope
lark-cli im +flag-batch-query --as user --items '[{"item_id":"oc_xxx","item_type":"1","flag_type":"1"}]' --enrich-chat=false
```

### Finding Message ID Efficiently

If you have message content but not the message ID:

1. **Use `+messages-search`** to find the message by content, then extract `message_id` from the result
2. **Do NOT use `+flag-list`** to find the message — it requires full pagination and is very inefficient

```bash
# Search by message content to find message_id
lark-cli im +messages-search --as user --query "message content here" -q '.data.items[0].message_id'
```

### Finding Chat ID

To flag a whole chat, resolve its `oc_` ID first: search group chats by name with `+chat-search`, or list chats (including p2p with `--types p2p,group`) with `+chat-list`.

```bash
lark-cli im +chat-search --as user --query "group name" -q '.data.chats[0].chat_id'
```

Only chats you belong to can be flagged: a chat you have not joined fails with code `230002` (`feed flag user no permission`), and an ID that names no chat fails with code `232001` (`param is invalid`). Retrying the same ID does not help.

## im +flag-cancel

This skill maps to shortcut: `lark-cli im +flag-cancel`. Underlying API: `POST /open-apis/im/v1/flags/cancel`.

### Default Cancel Behavior (Important)

A message can have flags on both layers simultaneously:
- Message layer: `(default, message)`
- Feed layer, on the message's thread: `(thread, feed)` in a topic-style chat (`chat_mode=topic`) or `(msg_thread, feed)` in a regular chat

**When no `--flag-type` is specified, the shortcut cancels every flag on the message**:
1. It looks up both feed-layer triples with `flags/batch_query`. If the lookup fails, the command fails and nothing is canceled.
2. It cancels the message-layer flag. This succeeds whether or not the message has one.
3. It cancels each feed-layer flag the lookup reports active, one call per flag. With none active, no feed-layer cancel is sent and `results` holds only the message-layer entry.

Only active feed-layer flags are canceled because the server rejects a feed-layer cancel when the user has no such feed item, as for a plain message, a reply, or a thread they are not in.

The lookup is eventually consistent, so a feed-layer flag created moments earlier may not be found yet. Run the cancel again shortly, or name that flag with `--item-type thread|msg_thread --flag-type feed`.

**Chat flags** have a single layer: `--chat-id` cancels only the `(chat, feed)` flag on that chat, with no lookup. It does not touch flags on the chat's messages.

### Commands

```bash
# Cancel every flag on the message (recommended default)
lark-cli im +flag-cancel --as user --message-id om_xxx

# Cancel the flag on a whole chat
lark-cli im +flag-cancel --as user --chat-id oc_xxx

# Only cancel message layer
lark-cli im +flag-cancel --as user --message-id om_xxx --flag-type message

# Only cancel feed layer (need to specify item-type)
lark-cli im +flag-cancel --as user --message-id om_xxx --item-type thread --flag-type feed

# Preview request
lark-cli im +flag-cancel --as user --message-id om_xxx --dry-run
```

### Parameters

| Parameter | Required | Description |
|------|------|------|
| `--message-id <om_xxx>` | One of `--message-id` / `--chat-id` | Message ID |
| `--chat-id <oc_xxx>` | One of `--message-id` / `--chat-id` | Chat ID; cancels the chat's own flag |
| `--flag-type <name>` | No | Messages only: `message` or `feed`; **when omitted, cancels the message layer and each active feed-layer flag** |
| `--item-type <name>` | No | Messages only: `default\|thread\|msg_thread`; required when `--flag-type feed` |
| `--as user` | Required | Currently only supports user identity |

### Idempotency

Canceling a flag that does not exist succeeds as long as the user can access the target: the message layer of a message, a chat they are in, or a thread they are in. The server rejects other targets with `feed flag user no permission` (for example, a chat they are not in), and a `--chat-id` that names no chat with code `232001` (`param is invalid`). The default cancel sends a feed-layer cancel only for a flag its lookup found active, so repeating it stays safe.

### Permissions

- Required scope: `im:feed.flag:write`
- `im:feed.flag:read` is checked only by the default cancel of a message, which looks up its feed-layer flags first. Without it, the command fails before canceling anything. `--chat-id` and cancels with an explicit `--item-type` / `--flag-type` never need it.

### Note

- **`ok: true` is the confirmation**: every cancel the command sent succeeded, so do not re-check it. On `ok: false`, each failed entry in `results[]` carries its `error` and, when available, a recovery `hint`.
- **To check the state later** (for example, when the user asks), query the triple with [`+flag-batch-query`](#im-flag-batch-query): a removed flag is in `delete_flag_items`, or in `not_found_flag_items` if it never existed. Do not scan `+flag-list` for it: that can require full pagination. Reads are eventually consistent, so a query right after the cancel can still show the previous state.

### Finding Message ID Efficiently

If you have message content but not the message ID:

1. **Use `+messages-search`** to find the message by content, then extract `message_id` from the result
2. **Do NOT use `+flag-list`** to find the message — it requires full pagination and is very inefficient

```bash
# Search by message content to find message_id
lark-cli im +messages-search --as user --query "message content here" -q '.data.items[0].message_id'
```

## im +flag-list

This skill maps to shortcut: `lark-cli im +flag-list`. Underlying API: `GET /open-apis/im/v1/flags`.

To learn whether particular chats, messages, or threads are flagged, use [`+flag-batch-query`](#im-flag-batch-query) instead of scanning the list.

### Sorting Rules (Important)

The API returns data sorted by `update_time` in **ascending order**, meaning **oldest first, newest last**. When `has_more=true`, continue pagination until `has_more=false`; only then is the last item in the merged result authoritative as the newest flag. If pagination stops while `has_more=true`, the last item is only the newest observed flag.

`--page-all` enables automatic pagination but is still capped by `--page-limit`. When `--page-token` is also supplied, it sets the starting cursor and pagination continues from there. The default cap is 20 pages; **20 is not the hard maximum**. Set `--page-limit` between 1 and 1000 when a larger scan is required. A response with `has_more=true` is incomplete, even when `flag_items` is empty; increase the limit or resume from the returned `page_token` before reporting an authoritative latest item or count.

`--start-time` / `--end-time` limit the list to flags whose `update_time` falls in `[start, end)` (Unix milliseconds); either bound can be given alone. Every page of `--page-all` uses the same window, and a `page_token` only continues the window it came from, so resume with the same `--start-time` / `--end-time`.

### Commands

```bash
# Fetch first page (default page-size=50)
lark-cli im +flag-list --as user

# Manual pagination with custom page size
lark-cli im +flag-list --as user --page-size 30 --page-token <page_token>

# Auto-paginate, capped at the default 20 pages
lark-cli im +flag-list --as user --page-all

# Auto-paginate + get the latest flag
lark-cli im +flag-list --as user --page-all -q '.data.flag_items[-1]'

# Auto-paginate + get only item_id list
lark-cli im +flag-list --as user --page-all -q '.data.flag_items[].item_id'

# Disable auto-enrichment of message content (enabled by default)
lark-cli im +flag-list --as user --page-all --enrich-feed-thread=false

# Only flags whose update_time falls in a window (Unix milliseconds, [start, end))
lark-cli im +flag-list --as user --page-all --start-time 1767196800000 --end-time 1767283200000

# Skip chat info enrichment (enabled by default; avoids the im:chat:read scope)
lark-cli im +flag-list --as user --enrich-chat=false

# Use the largest supported page limit for a broader scan
lark-cli im +flag-list --as user --page-all --page-limit 1000
```

### Parameters

| Parameter | Default | Description |
|------|------|------|
| `--page-size <n>` | 50 | Range 1-50 (server max is 50) |
| `--page-token <token>` | empty | Starting cursor from a previous response; an empty cursor still selects the first page |
| `--page-all` | false | Auto-paginate and merge results, capped by `--page-limit` |
| `--page-limit <n>` | 20 | Max pages in `--page-all` mode; configurable range 1-1000 (20 is only the default) |
| `--start-time <ms>` | empty | Inclusive lower bound on `update_time`, Unix milliseconds |
| `--end-time <ms>` | empty | Exclusive upper bound on `update_time`, Unix milliseconds; must be greater than `--start-time` |
| `--enrich-chat` | true | Auto-enrich active chat entries with the chat object (calls `im.chats.batch_query`) |
| `--enrich-feed-thread` | true | Auto-enrich feed-layer thread entries with message content (calls `im.messages.mget`) |
| `--as user` | Required | Currently only supports user identity |

### Response Structure

The response has `data` as the main body, with fields described below:

| Field | Type | Description |
|------|------|------|
| `flag_items` | array | List of currently existing (not canceled) flags, sorted by `update_time` ascending |
| `delete_flag_items` | array | List of previously canceled flags, sorted by `update_time` ascending |
| `messages` | array | Message content inlined by the server for `(default, message)` type flags |
| `has_more` | boolean | Whether there's a next page |
| `page_token` | string | Pagination token for the next page |

Note: `(thread, feed)` / `(msg_thread, feed)` entries are automatically enriched via `mget` by the shortcut, and written to the corresponding entry's `message` field.

Chat flags are `(chat, feed)` entries: `item_type="1"`, `flag_type="1"`, and `item_id` is the chat's `oc_` ID. The shortcut attaches the full chat object from `im.chats.batch_query`, passed through verbatim, to each active chat entry as `chat`: `chat_id`, `chat_mode` (`group` / `p2p` / `topic`), `name`, `avatar`, `description`, `external`, `tenant_key`, plus type-specific fields (`owner_id*` for groups, `p2p_target_*` for p2p). P2p chats have an empty `name`; resolve the partner from `p2p_target_id` when a title is needed. A chat the caller can no longer read keeps its entry without `chat`, and a warning goes to stderr. If the lookup fails or `im:chat:read` is missing, every flag is still returned unchanged.

### Limitations

- **Auto-pagination is bounded**: `--page-all` fetches at most 20 pages by default. If the response still has `has_more=true`, the result is incomplete; increase `--page-limit` up to 1000 or resume with `page_token`. Never interpret `flag_items: []` as an authoritative zero while more pages remain. Historical `delete_flag_items` may occupy early pages and push active flags to later pages.
- **delete_flag_items are not enriched**: Message content and chat info are only fetched for active flags (`flag_items`), not canceled flags (`delete_flag_items`). If you need message content for a canceled flag, query the message separately using `+messages-mget --message-ids <item_id>`.

### Response Example (Sanitized)

```json
{
  "data": {
    "delete_flag_items": [
      {
        "create_time": "xxx",
        "flag_type": "xxx",
        "item_id": "xxx",
        "item_type": "xxx",
        "update_time": "xxx"
      }
    ],
    "flag_items": [
      {
        "create_time": "xxx",
        "flag_type": "xxx",
        "item_id": "xxx",
        "item_type": "xxx",
        "update_time": "xxx"
      },
      {
        "chat": {
          "avatar": "https://...",
          "chat_id": "oc_xxx",
          "chat_mode": "group",
          "description": "",
          "external": false,
          "name": "xxx",
          "owner_id": "ou_xxx",
          "owner_id_type": "open_id",
          "tenant_key": "xxx"
        },
        "create_time": "xxx",
        "flag_type": "1",
        "item_id": "oc_xxx",
        "item_type": "1",
        "update_time": "xxx"
      },
      {
        "chat": {
          "avatar": "",
          "chat_id": "oc_yyy",
          "chat_mode": "p2p",
          "description": "",
          "external": false,
          "name": "",
          "p2p_target_id": "ou_yyy",
          "p2p_target_type": "user",
          "tenant_key": "xxx"
        },
        "create_time": "xxx",
        "flag_type": "1",
        "item_id": "oc_yyy",
        "item_type": "1",
        "update_time": "xxx"
      }
    ],
    "has_more": false,
    "messages": [],
    "page_token": "xxx"
  }
}
```

### Permissions

- Base scope: `im:feed.flag:read`
- Additional scope only when `--enrich-chat=true` finds active chat entries: `im:chat:read`
- Additional scopes only when `--enrich-feed-thread=true` needs to fetch missing message content: `im:message.group_msg:get_as_user`, `im:message.p2p_msg:get_as_user`

## im +flag-batch-query

This skill maps to shortcut: `lark-cli im +flag-batch-query`. Underlying API: `POST /open-apis/im/v1/flags/batch_query`.

Use it to learn whether particular chats, messages, or threads are flagged, instead of scanning [`+flag-list`](#im-flag-list).

### Commands

```bash
# Check one chat and one message bookmark
lark-cli im +flag-batch-query --as user --items '[{"item_id":"oc_xxx","item_type":"1","flag_type":"1"},{"item_id":"om_xxx","item_type":"0","flag_type":"2"}]'

# Read the triples from a file
lark-cli im +flag-batch-query --as user --items @items.json

# Skip chat info enrichment (enabled by default; avoids the im:chat:read scope)
lark-cli im +flag-batch-query --as user --items '[{"item_id":"oc_xxx","item_type":"1","flag_type":"1"}]' --enrich-chat=false
```

### Parameters

| Parameter | Default | Description |
|------|------|------|
| `--items <json>` | Required | JSON array of 1-50 `item_id` / `item_type` / `flag_type` triples with string values; also accepts `@file` or `-` (stdin) |
| `--enrich-chat` | true | Auto-enrich active chat entries with the chat object (calls `im.chats.batch_query`) |
| `--format` | json | Only `json` is accepted; select fields with `--jq` |
| `--as user` | Required | Currently only supports user identity |

Each triple uses the flag's own values:

| Flag | `item_id` | `item_type` | `flag_type` |
|------|------|------|------|
| Chat | `oc_` chat ID | `"1"` | `"1"` |
| Message (message layer) | `om_` message ID | `"0"` | `"2"` |
| Thread in a topic-style chat (feed layer) | `om_` message ID | `"4"` | `"1"` |
| Thread in a regular chat (feed layer) | `om_` message ID | `"11"` | `"1"` |

A triple outside these shapes, or an `item_id` with the wrong prefix, is rejected before any request. Duplicate triples are sent as given; the server dedupes them.

### Response Structure

| Field | Type | Description |
|------|------|------|
| `flag_items` | array | Active flags among the queried triples |
| `delete_flag_items` | array | Canceled flags among the queried triples |
| `not_found_flag_items` | array | Queried triples with no flag record; this does not distinguish a missing object from one the caller cannot access |
| `messages` | array | Content of active message-layer flags as stored by the server; chat and thread flags return metadata only |

Like `+flag-list`, the shortcut attaches the full chat object from `im.chats.batch_query`, passed through verbatim, to each active chat entry as `chat`: `chat_id`, `chat_mode` (`group` / `p2p` / `topic`), `name`, `avatar`, `description`, `external`, `tenant_key`, plus type-specific fields (`owner_id*` for groups, `p2p_target_*` for p2p). P2p chats have an empty `name`; resolve the partner from `p2p_target_id` when a title is needed. Canceled and not-found entries and `messages` stay as the server returned them, and unlike `+flag-list`, thread entries get no `message`; fetch the message with `+messages-mget` when its content is needed. A chat the caller can no longer read keeps its entry without `chat`, and a warning goes to stderr. If the lookup fails or `im:chat:read` is missing, every flag is still returned unchanged.

Reads are eventually consistent: a flag created or canceled moments ago can still show its previous state.

### Response Example (Sanitized)

For `--items` with two chats (`oc_xxx`, `oc_yyy`), both flagged, and one message (`om_xxx`) that has no flag:

```json
{
  "data": {
    "flag_items": [
      {
        "chat": {
          "avatar": "https://...",
          "chat_id": "oc_xxx",
          "chat_mode": "group",
          "description": "",
          "external": false,
          "name": "xxx",
          "owner_id": "ou_xxx",
          "owner_id_type": "open_id",
          "tenant_key": "xxx"
        },
        "create_time": "xxx",
        "flag_type": "1",
        "item_id": "oc_xxx",
        "item_type": "1",
        "update_time": "xxx"
      },
      {
        "chat": {
          "avatar": "",
          "chat_id": "oc_yyy",
          "chat_mode": "p2p",
          "description": "",
          "external": false,
          "name": "",
          "p2p_target_id": "ou_yyy",
          "p2p_target_type": "user",
          "tenant_key": "xxx"
        },
        "create_time": "xxx",
        "flag_type": "1",
        "item_id": "oc_yyy",
        "item_type": "1",
        "update_time": "xxx"
      }
    ],
    "delete_flag_items": [],
    "not_found_flag_items": [
      {
        "flag_type": "2",
        "item_id": "om_xxx",
        "item_type": "0"
      }
    ],
    "messages": []
  }
}
```

### Permissions

- Base scope: `im:feed.flag:read`
- Additional scope only when `--enrich-chat=true` finds active chat entries: `im:chat:read`
