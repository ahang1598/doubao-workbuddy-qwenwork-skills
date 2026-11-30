# im +flag-cancel

This skill maps to shortcut: `lark-cli im +flag-cancel`. Underlying API: `POST /open-apis/im/v1/flags/cancel`.

## Default Cancel Behavior (Important)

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

## Commands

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

## Parameters

| Parameter | Required | Description |
|------|------|------|
| `--message-id <om_xxx>` | One of `--message-id` / `--chat-id` | Message ID |
| `--chat-id <oc_xxx>` | One of `--message-id` / `--chat-id` | Chat ID; cancels the chat's own flag |
| `--flag-type <name>` | No | Messages only: `message` or `feed`; **when omitted, cancels the message layer and each active feed-layer flag** |
| `--item-type <name>` | No | Messages only: `default\|thread\|msg_thread`; required when `--flag-type feed` |
| `--as user` | Required | Currently only supports user identity |

## Idempotency

Canceling a flag that does not exist succeeds as long as the user can access the target: the message layer of a message, a chat they are in, or a thread they are in. The server rejects other targets with `feed flag user no permission` (for example, a chat they are not in), and a `--chat-id` that names no chat with code `232001` (`param is invalid`). The default cancel sends a feed-layer cancel only for a flag its lookup found active, so repeating it stays safe.

## Permissions

- Required scope: `im:feed.flag:write`
- `im:feed.flag:read` is checked only by the default cancel of a message, which looks up its feed-layer flags first. Without it, the command fails before canceling anything. `--chat-id` and cancels with an explicit `--item-type` / `--flag-type` never need it.

## Note

- **`ok: true` is the confirmation**: every cancel the command sent succeeded, so do not re-check it. On `ok: false`, each failed entry in `results[]` carries its `error` and, when available, a recovery `hint`.
- **To check the state later** (for example, when the user asks), query the triple with [`+flag-batch-query`](lark-im-flag-batch-query.md): a removed flag is in `delete_flag_items`, or in `not_found_flag_items` if it never existed. Do not scan `+flag-list` for it: that can require full pagination. Reads are eventually consistent, so a query right after the cancel can still show the previous state.

## Finding Message ID Efficiently

If you have message content but not the message ID:

1. **Use `+messages-search`** to find the message by content, then extract `message_id` from the result
2. **Do NOT use `+flag-list`** to find the message — it requires full pagination and is very inefficient

```bash
# Search by message content to find message_id
lark-cli im +messages-search --as user --query "message content here" -q '.data.items[0].message_id'
```
