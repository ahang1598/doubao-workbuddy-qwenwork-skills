# Drive 评论内容格式（--content）

> 本文是写入类评论命令（`+add-comment` / `+add-reply` / `+update-reply`）共享的 `--content` 内容格式说明，由这三个命令的 ref 引用。

`drive +add-comment`、`drive +add-reply`、`drive +update-reply` 的 `--content` 使用同一套 `reply_elements` JSON 数组格式。本文集中说明 schema、元素类型、转义和长度限制，各命令 ref 只保留最常见的纯文本例子。

## Schema

`--content` 是一个 JSON 数组字符串，至少一个元素。每个元素按 `type` 用对应字段承载值：

| type | 字段 | 值 |
|---|---|---|
| `text` | `text` | 普通文本正文 |
| `mention_user` | `mention_user` | 被 @ 用户的 open_id |
| `link` | `link` | 飞书云文档链接（docx/doc/sheet/bitable/wiki 等云文档 URL；对应 wire `docs_link`） |

最常见就是单个纯文本元素：

```bash
--content '[{"type":"text","text":"评论正文"}]'
```

组合多种元素：

```bash
--content '[
  {"type":"text","text":"请 "},
  {"type":"mention_user","mention_user":"ou_xxx"},
  {"type":"text","text":" 看下 "},
  {"type":"link","link":"https://your-tenant.feishu.cn/docx/<TOKEN>"}
]'
```

- `type=text` 的 `text` 不能为空；未知 `type` 会被拒绝，只允许 `text` / `mention_user` / `link`。
- 为省事，`mention_user` / `link` 的值也可以直接放在 `text` 字段（如 `{"type":"mention_user","text":"ou_xxx"}`），CLI 会识别；推荐用上表的专属字段，语义更清晰。
- `link` 是**飞书云文档链接**（wire 类型就叫 `docs_link`），不是任意网页链接。回复类命令（`+add-reply` / `+update-reply`）会校验，传外部 URL 被服务端拒绝（`1069302`），只接受飞书云文档 URL；`+add-comment` 对外部 URL 较宽松（能写入），但外部链接未必按云文档链接渲染，仍建议只放云文档 URL。


## mention_user 与阅读权限

新增评论或回复时，只为需要直接参与的被 @ 人补阅读权限，使其能收到通知。按完整语境逐人判断：

| 用户意图 | 授权选择 |
|---|---|
| “@小王 看下这个问题” | 需要小王直接处理，将其 open_id 填入 `--check-and-grant-view-to` |
| “这个可以找 @小王 了解下” | 让作者去找小王，保留 @，不主动授权 |
| 无法判断被 @ 人是否需要参与 | 先问用户是否允许补阅读权限；同意后再带参数 |

姓名先唯一解析为 open_id；重名时澄清。正文 mention 与授权名单使用同一 ID：

```bash
lark-cli drive +add-comment \
  --doc "https://example.larksuite.com/docx/<DOC_TOKEN>" \
  --content '[{"type":"mention_user","mention_user":"ou_wang"},{"type":"text","text":" 看下这个问题"}]' \
  --check-and-grant-view-to "ou_wang" --as user

# 间接提及：只回复，不主动授权
lark-cli drive +add-reply \
  --url "https://example.larksuite.com/docx/<DOC_TOKEN>" --comment-id "<COMMENT_ID>" \
  --content '[{"type":"text","text":"这个可以找 "},{"type":"mention_user","mention_user":"ou_wang"},{"type":"text","text":" 了解下"}]'
```

- `--check-and-grant-view-to` 仅用于 `+add-comment`、`+add-reply`，不用于更新已有回复。
- 只处理名单与本条实际 @ 人的交集；例如 @ 了用户 1、2，参数填写 2、3，只处理 2，跳过 3。独立授权其他人用 `drive +member-add`。
- 授权名单不需要传入当前请求身份的 open_id。名单包含当前请求身份的 open_id 时会自动忽略该身份，不做后续鉴权、授权，并在 `skipped` 中返回 `reason: "current_identity"`。
- 传入授权参数即表示允许补阅读权限；已有阅读权限跳过，仅为无权限的人补 `view`。普通文档授权整篇，Wiki 只授权当前页面。
- 启用参数后，`data.authorization` 返回 `granted`、`skipped`、`failed`；失败项带阶段、错误信息及上游错误码（若有）。授权失败不阻断评论，评论已成功时不要为补权限重复发送。
- 评论失败时查看 `error.authorization` 中已发生的授权；发送结果不明确时，先核对评论是否存在再决定重试。

### 授权结果示例

下面示例省略其他评论字段：评论发送成功，一人授权成功，当前请求者被跳过，另一人的授权回执未确认。

```json
{
  "ok": true,
  "identity": "bot",
  "data": {
    "comment_id": "comment_1",
    "authorization": {
      "granted": ["ou_user2"],
      "skipped": [{"member_id": "ou_bot1", "reason": "current_identity"}],
      "failed": [{
        "member_id": "ou_bot3",
        "stage": "grant",
        "message": "grant response did not confirm this member; permission may already have changed"
      }]
    }
  }
}
```

`skipped.reason` 还可能是 `not_mentioned`（本条未 @）或 `already_has_view`（已有阅读权限）。`failed.stage` 为 `auth` 或 `grant`；上游提供错误码时返回 `code`，否则省略。未传授权参数时不返回 `authorization`；评论失败时该结果位于 `error.authorization`。

## 长度限制

- 所有 `type=text` 元素的字符（rune）总和上限 10000，按原始输入的字符数计（中英文、符号一视同仁，不是字节数、也不是转义后的长度）。
- 这是对**总额**的限制：把一段长文本拆成多个 text 元素不能绕过，它们共用同一个 10000 字符预算。
- `mention_user` / `link` 不计入该长度。
- 超限时 shortcut 在发送前拒绝并指出累计超长的元素；服务端对超限返回不透明的 `[1069302]`，所以这是预检。

## 参考

- [lark-drive-add-comment](lark-drive-add-comment.md) -- 添加评论
- [lark-drive-add-reply](lark-drive-add-reply.md) -- 回复评论
- [lark-drive-update-reply](lark-drive-update-reply.md) -- 更新回复
