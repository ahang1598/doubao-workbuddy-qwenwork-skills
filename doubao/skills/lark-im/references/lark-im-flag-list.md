# im +flag-list

This skill maps to shortcut: `lark-cli im +flag-list`. Underlying API: `GET /open-apis/im/v1/flags`.

To learn whether particular chats, messages, or threads are flagged, use [`+flag-batch-query`](lark-im-flag-batch-query.md) instead of scanning the list.

## Sorting Rules (Important)

The API returns data sorted by `update_time` in **ascending order**, meaning **oldest first, newest last**. When `has_more=true`, continue pagination until `has_more=false`; only then is the last item in the merged result authoritative as the newest flag. If pagination stops while `has_more=true`, the last item is only the newest observed flag.

`--page-all` enables automatic pagination but is still capped by `--page-limit`. When `--page-token` is also supplied, it sets the starting cursor and pagination continues from there. The default cap is 20 pages; **20 is not the hard maximum**. Set `--page-limit` between 1 and 1000 when a larger scan is required. A response with `has_more=true` is incomplete, even when `flag_items` is empty; increase the limit or resume from the returned `page_token` before reporting an authoritative latest item or count.

`--start-time` / `--end-time` limit the list to flags whose `update_time` falls in `[start, end)` (Unix milliseconds); either bound can be given alone. Every page of `--page-all` uses the same window, and a `page_token` only continues the window it came from, so resume with the same `--start-time` / `--end-time`.

## Commands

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

## Parameters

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

## Response Structure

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

## Limitations

- **Auto-pagination is bounded**: `--page-all` fetches at most 20 pages by default. If the response still has `has_more=true`, the result is incomplete; increase `--page-limit` up to 1000 or resume with `page_token`. Never interpret `flag_items: []` as an authoritative zero while more pages remain. Historical `delete_flag_items` may occupy early pages and push active flags to later pages.
- **delete_flag_items are not enriched**: Message content and chat info are only fetched for active flags (`flag_items`), not canceled flags (`delete_flag_items`). If you need message content for a canceled flag, query the message separately using `+messages-mget --message-ids <item_id>`.

## Response Example (Sanitized)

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

## Permissions

- Base scope: `im:feed.flag:read`
- Additional scope only when `--enrich-chat=true` finds active chat entries: `im:chat:read`
- Additional scopes only when `--enrich-feed-thread=true` needs to fetch missing message content: `im:message.group_msg:get_as_user`, `im:message.p2p_msg:get_as_user`
