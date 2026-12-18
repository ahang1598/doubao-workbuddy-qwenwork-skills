# im +flag-batch-query

This skill maps to shortcut: `lark-cli im +flag-batch-query`. Underlying API: `POST /open-apis/im/v1/flags/batch_query`.

Use it to learn whether particular chats, messages, or threads are flagged, instead of scanning [`+flag-list`](lark-im-flag-list.md).

## Commands

```bash
# Check one chat and one message bookmark
lark-cli im +flag-batch-query --as user --items '[{"item_id":"oc_xxx","item_type":"1","flag_type":"1"},{"item_id":"om_xxx","item_type":"0","flag_type":"2"}]'

# Read the triples from a file
lark-cli im +flag-batch-query --as user --items @items.json

# Skip chat info enrichment (enabled by default; avoids the im:chat:read scope)
lark-cli im +flag-batch-query --as user --items '[{"item_id":"oc_xxx","item_type":"1","flag_type":"1"}]' --enrich-chat=false
```

## Parameters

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

## Response Structure

| Field | Type | Description |
|------|------|------|
| `flag_items` | array | Active flags among the queried triples |
| `delete_flag_items` | array | Canceled flags among the queried triples |
| `not_found_flag_items` | array | Queried triples with no flag record; this does not distinguish a missing object from one the caller cannot access |
| `messages` | array | Content of active message-layer flags as stored by the server; chat and thread flags return metadata only |

Like `+flag-list`, the shortcut attaches the full chat object from `im.chats.batch_query`, passed through verbatim, to each active chat entry as `chat`: `chat_id`, `chat_mode` (`group` / `p2p` / `topic`), `name`, `avatar`, `description`, `external`, `tenant_key`, plus type-specific fields (`owner_id*` for groups, `p2p_target_*` for p2p). P2p chats have an empty `name`; resolve the partner from `p2p_target_id` when a title is needed. Canceled and not-found entries and `messages` stay as the server returned them, and unlike `+flag-list`, thread entries get no `message`; fetch the message with `+messages-mget` when its content is needed. A chat the caller can no longer read keeps its entry without `chat`, and a warning goes to stderr. If the lookup fails or `im:chat:read` is missing, every flag is still returned unchanged.

Reads are eventually consistent: a flag created or canceled moments ago can still show its previous state.

## Response Example (Sanitized)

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

## Permissions

- Base scope: `im:feed.flag:read`
- Additional scope only when `--enrich-chat=true` finds active chat entries: `im:chat:read`
