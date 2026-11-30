# im +flag-create

This skill maps to shortcut: `lark-cli im +flag-create`. Underlying API: `POST /open-apis/im/v1/flags`.

## Default Behavior

- **Message-layer flag** (default): `item_type=default, flag_type=message`
- **Feed-layer flag**: Use `--flag-type feed` — automatically detects chat type to determine `item_type`:
  - Topic-style chat (`chat_mode=topic`) → `item_type=thread`
  - Regular chat (`chat_mode=group`) → `item_type=msg_thread`
- **Chat flag**: Use `--chat-id` instead of `--message-id` to flag the whole chat: `item_type=chat, flag_type=feed`. It reads no message or chat data, and `--item-type` / `--flag-type` cannot be combined with it.

## Commands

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

## Parameters

| Parameter | Required | Description |
|------|------|------|
| `--message-id <om_xxx>` | One of `--message-id` / `--chat-id` | Message ID |
| `--chat-id <oc_xxx>` | One of `--message-id` / `--chat-id` | Chat ID; flags the chat itself |
| `--flag-type <name>` | No | Messages only: `message` (default) or `feed` |
| `--item-type <name>` | No | Messages only: override auto-detection: `default\|thread\|msg_thread` (rarely needed) |
| `--as user` | Required | Currently only supports user identity |

## Valid Combinations

The server only accepts these `(item_type, flag_type)` pairs:

- `(default, message)` — regular message flag
- `(chat, feed)` — the chat itself (`--chat-id`)
- `(thread, feed)` — feed flag in topic-style chat
- `(msg_thread, feed)` — feed flag in regular chat

## Permissions

- Required scope: `im:feed.flag:write`
- `im:message.group_msg:get_as_user`, `im:message.p2p_msg:get_as_user`, and `im:chat:read` are checked only when `--flag-type feed` is used without explicit `--item-type`, so the CLI can auto-detect chat type. `--chat-id` never needs them.
- If missing, CLI will prompt with agent platform grant `...`

## Note

- **`ok: true` is the confirmation**: the create API returns empty `data`, so do not re-check a successful create.
- **To check the state later** (for example, when the user asks), query the flag's triple with [`+flag-batch-query`](lark-im-flag-batch-query.md), whose triple table lists the `item_type` / `flag_type` values. Do not scan `+flag-list` for it: that can require full pagination. Reads are eventually consistent, so a query right after the create can still show the previous state.

```bash
# Check a chat flag; --enrich-chat=false skips the chat lookup and its scope
lark-cli im +flag-batch-query --as user --items '[{"item_id":"oc_xxx","item_type":"1","flag_type":"1"}]' --enrich-chat=false
```

## Finding Message ID Efficiently

If you have message content but not the message ID:

1. **Use `+messages-search`** to find the message by content, then extract `message_id` from the result
2. **Do NOT use `+flag-list`** to find the message — it requires full pagination and is very inefficient

```bash
# Search by message content to find message_id
lark-cli im +messages-search --as user --query "message content here" -q '.data.items[0].message_id'
```

## Finding Chat ID

To flag a whole chat, resolve its `oc_` ID first: search group chats by name with `+chat-search`, or list chats (including p2p with `--types p2p,group`) with `+chat-list`.

```bash
lark-cli im +chat-search --as user --query "group name" -q '.data.chats[0].chat_id'
```

Only chats you belong to can be flagged: a chat you have not joined fails with code `230002` (`feed flag user no permission`), and an ID that names no chat fails with code `232001` (`param is invalid`). Retrying the same ID does not help.
