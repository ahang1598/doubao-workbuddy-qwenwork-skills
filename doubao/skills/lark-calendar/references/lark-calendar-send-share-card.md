# calendar +send-share-card

向一个指定用户或群聊发送日程分享卡片。

## 命令

```bash
# 分享给用户
lark-cli calendar +send-share-card \
  --calendar-id <calendar_id> \
  --event-id <event_id> \
  --target-id ou_xxx

# 分享给群聊
lark-cli calendar +send-share-card \
  --calendar-id <calendar_id> \
  --event-id <event_id> \
  --target-id oc_xxx
```

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--calendar-id <id>` | **是** | 日程所在日历 ID；当前用户须对该日历有 OWNER 或 WRITER 权限 |
| `--event-id <id>` | **是** | 要分享的日程或实例 ID |
| `--target-id <id>` | **是** | 单个接收目标：用户 open_id（`ou_`）或群聊 chat_id（`oc_`） |

当前仅支持一个目标。不要传逗号分隔列表，也不要把用户 app_id、手机号、邮箱或群名称直接传给 `--target-id`。

## 行为

- 成功返回 `message_id`，表示分享卡片消息已创建；不表示接收者已读或已加入日程。
- 该命令只发送卡片，不添加参与人，也不修改日程 ACL。

## 何时不用

- 需要复制分享链接、粘贴到文档或自行编排消息内容：使用 `calendar events share_info` 获取分享链接。
- 已拿到分享 token，目标是让当前用户加入日程：使用 [`+join-event`](lark-calendar-join-event.md)。
- 目标是发送视频会议入口：先读取日程详情获取会议链接，不要把日程分享卡片当作会议链接。
