# API Resources

```bash
lark-cli schema im.<resource>.<method>   # 调用 API 前必须先查看参数结构
lark-cli im <resource> <method> [flags] # 调用 API
```

> **重要**：使用原生 API 时，必须先运行 `schema` 查看 `--data` / `--params` 参数结构，不要猜测字段格式。

## chats

  - `get` — 获取群信息。Identity: supports `user` only; the caller must be in the target chat to get full details, and must belong to the same tenant for internal chats.
  - `link` — 获取群分享链接。Identity: supports `user` only; the caller must be in the target chat, must be an owner or admin when chat sharing is restricted to owners/admins, and must belong to the same tenant for internal chats.
  - `update` — 更新群信息。Identity: supports `user` only.

## chat.members

  - `create` — 将用户、AE 或应用机器人拉入已有群。调用方使用当前用户身份；目标为用户或 AE 时使用 `member_id_type=open_id`，目标为应用机器人时使用 `member_id_type=app_id`。调用方必须已在群内，并满足群成员管理权限。

## chat.user_setting

  - `batch_query` — 批量查询当前用户在群内的个人偏好设置 (e.g. `is_muted` mutes normal messages, `is_mute_at_all` mutes @all messages); up to 10 chats per request. Identity: `user` only (`user_access_token`); the caller must be in each target chat.
  - `batch_update` — 批量更新当前用户在群内的个人偏好设置 (e.g. `is_muted` mutes normal messages, `is_mute_at_all` mutes @all messages); up to 10 chats per request. Identity: `user` only (`user_access_token`); the caller must be in each target chat.

## chat.nickname

  - `get` — 获取自己的群昵称。Get your own nickname in the chat (self-only). Identity: `user` only (`user_access_token`); returns an empty string when no nickname is set.
  - `update` — 设置自己的群昵称。Set or update your own nickname in the chat (self-only). Identity: `user` only (`user_access_token`); `nickname` must be a non-empty string (max 300 bytes). Use DELETE to clear it.
  - `delete` — 清空自己的群昵称。Clear your own nickname in the chat (self-only). Identity: `user` only (`user_access_token`).

## chat.join_requests

  - `list` — 列出群的待审批入群申请（仅群主/管理员，user_access_token）。List pending join requests for a chat. Identity: `user` only (`user_access_token`); the caller must be the chat owner or an admin. Paginated (`page_size` 1-100); stop on `has_more == false` — `page_token` is returned even on the last page, so paging while it is present never terminates.
  - `handle` — 批量审批入群申请（approve/reject，仅群主/管理员，user_access_token）。Approve or reject pending join requests in bulk (1-50 items, processed in order). Identity: `user` only (`user_access_token`); the caller must be the chat owner or an admin. `results[]` mirrors `items[]` in count and order — check each `result` (`success` / `failed` / `already_handled`); exit 0 does not mean every item succeeded.

## chat.managers

  - `add_managers` — 指定群管理员。Identity: supports `user` only; only the group owner can add managers; max 10 managers per chat (20 for super-large chats), and at most 50 users per request.
  - `delete_managers` — 删除群管理员。Identity: supports `user` only; only the group owner can remove managers; max 50 users or 50 users per request.

## chat.moderation

  - `get` — 获取群成员发言权限。Identity: supports `user` only; the caller must be in the target chat and belong to the same tenant.

## message_links

  - `create` — Create a user-requested sharing snapshot, not a navigation link. Verify the selected messages' chat/thread source before creating.[Must-read](lark-im-applinks.md#create-a-message-sharing-link)
  - `query` — Query message sharing-link content. Read the copied snapshot using the full message link URL; do not infer chronology from array position; check chat_info.is_authorized separately.[Must-read](lark-im-applinks.md#read-message-link-content)

## resources

  - `download` — Download message sharing-link resources. Download one sharing-link resource with srctype=messagelink and the URL token as srcid; use --output to save the binary response. User identity requires one of im:message, im:message:readonly, or im:message.history:readonly.[Must-read](lark-im-applinks.md#download-message-link-resources)

## messages

  - `read_status` — 批量查询当前用户对消息的已读状态。Identity: `user` only (`user_access_token`); accepts up to 50 message IDs and returns readable items plus invalid message IDs.[Must-read](lark-im-message-read-status.md)
  - `forward` — 转发消息。Identity: supports `user` only.
  - `patch` — 更新已发送的消息卡片。Update an interactive message card sent by the app. This CLI runs the API with user identity; the message must have been sent within the last 14 days, and `content` must be a JSON-serialized string no larger than 30 KB.[Must-read](card/lark-im-card-create.md)

## reactions

  - `batch_query` — 批量获取消息表情。Identity: supports `user` only.[Must-read](lark-im-reactions.md)
  - `create` — 添加消息表情回复。Identity: supports `user` only; the caller must be in the conversation that contains the message.[Must-read](lark-im-reactions.md)
  - `delete` — 删除消息表情回复。Identity: supports `user` only; the caller must be in the conversation that contains the message, and can only delete reactions added by itself.[Must-read](lark-im-reactions.md)
  - `list` — 获取消息表情回复。Identity: supports `user` only; the caller must be in the conversation that contains the message.[Must-read](lark-im-reactions.md)

## threads

  - `forward` — 转发话题。Identity: supports `user` only.

## images

  - `create` — 上传图片。Identity: supports `user` only; user identity requires `im:resource` scope on the UAT.

## files

  - `create` — 上传文件。Identity: supports `user` only; user identity requires `im:resource` scope on the UAT.

## pins

  - `create` — Pin 消息。Identity: supports `user` only.
  - `delete` — 移除 Pin 消息。Identity: supports `user` only.
  - `list` — 获取群内 Pin 消息。Identity: supports `user` only.

## feed.groups

  - `batch_add_item` — Batch add feed cards to a feed group. Identity: `user` only (`user_access_token`).[Must-read](lark-im-feed-groups.md)
  - `batch_query` — Batch query feed groups. Identity: `user` only (`user_access_token`).[Must-read](lark-im-feed-groups.md)
  - `batch_remove_item` — Batch remove feed cards from a feed group. Identity: `user` only (`user_access_token`).[Must-read](lark-im-feed-groups.md)
  - `create` — Create a feed group. Identity: `user` only (`user_access_token`).[Must-read](lark-im-feed-groups.md)
  - `delete` — Delete a feed group. Identity: `user` only (`user_access_token`).[Must-read](lark-im-feed-groups.md)
  - `update` — Update a feed group. Identity: `user` only (`user_access_token`).[Must-read](lark-im-feed-groups.md)
