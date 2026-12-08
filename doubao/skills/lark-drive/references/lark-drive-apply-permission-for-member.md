# drive +apply-permission-for-member（代其他成员申请文档权限）


本 skill 对应 shortcut：`lark-cli drive +apply-permission-for-member`。

代其他成员向云文档 **Owner** 发起 `view` 或 `edit` 权限申请，由 Owner 决定是否通过。申请人是当前登录用户，目标成员由 `--member-type` 和 `--member-id` 指定。

给自己申请用 [`+apply-permission`](lark-drive-apply-permission.md)；直接添加协作者用 [`+member-add`](lark-drive-member-add.md)。

> [!CAUTION]
> 这是**写入操作** —— 会给 Owner 发推送通知，不要批量或自动化调用。可以先用 `--dry-run` 预览。

## 身份要求

- **仅支持 `user` 身份**（使用 `user_access_token`），shortcut 已在 `AuthTypes` 中强制限定为 `user`。
- 所需 scope：`docs:permission.member:ask_owner`。

## 命令

```bash
# 通过 URL 申请（type 自动从 URL 推断）
lark-cli drive +apply-permission-for-member \
  --token "https://example.larksuite.com/docx/doxcnxxxxxxxxx" \
  --member-type openid --member-id "ou_example" \
  --perm view \
  --remark "安全评估：需查看需求文档内容" --as user

# 通过 bare token + 显式 --type
lark-cli drive +apply-permission-for-member \
  --token "doxcnxxxxxxxxx" --type docx \
  --member-type userid --member-id "user_example" \
  --perm edit --as user
```

示例中的文档 URL、token 和成员 ID 均为占位符，使用时需替换为实际值。

## 参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `--token` | 是 | 目标文档 token 或完整 URL（`/docx/`、`/sheets/`、`/base/`、`/bitable/`、`/file/`、`/wiki/`、`/doc/`、`/mindnote/`、`/slides/`、`/page/` 路径里的 token 会被自动提取） |
| `--type` | 否 | 目标类型，可选值 `doc` / `sheet` / `file` / `wiki` / `bitable` / `docx` / `mindnote` / `slides` / `apps` / `miaoda_apps`。传 URL 时自动推断；如显式传入，必须与 URL 路径类型一致。bare token 必须显式传。不支持文件夹 |
| `--member-type` | 是 | 目标成员 ID 类型：`openid` / `unionid` / `userid` / `email` |
| `--member-id` | 是 | 单个目标成员的 ID 或邮箱，与 `--member-type` 对应。`userid` 使用开放平台 user_id；`openid` 使用当前应用下的 open_id；`email` 使用对应租户内可查询到的用户邮箱 |
| `--perm` | 是 | 申请的权限，仅支持 `view` 或 `edit`（**不支持 `full_access`**） |
| `--remark` | 否 | 备注，会显示在权限申请卡片上 |
| `--dry-run` | 否 | 仅打印请求内容，不实际发送 |

## 输出

API 成功时返回空 `data`（仅 `code: 0, msg: "success"`），对应 CLI 输出：

```json
{
  "ok": true,
  "identity": "user",
  "data": {}
}
```

提交成功不代表目标成员已获得权限。等待 Owner 审批后，可用 [`+member-list`](lark-drive-member-list.md) 或目标成员的实际访问确认权限。

## 频率限制

- **应用级**：每应用每租户每分钟最多 10 次。
- **用户级**：同一用户对**同一篇文档**一天不超过 5 次。

## 常见错误

| 错误码 | 含义 | 处理方式 |
|---|---|---|
| `1063001` | 参数无效，如文档类型不支持或成员 ID 无法识别 | 核对文档 token、类型、成员 ID 和权限值；每次只能指定一个成员 |
| `1063002` | 无操作权限 | 确认申请人可访问文档，并检查文档分享限制；必要时联系 Owner |
| `1063003` | 当前操作不允许 | 检查文档和目标成员的当前状态，按错误提示调整申请 |
| `1063004` | 用户所在组织无分享权限 | 联系 Owner 或管理员确认分享权限及组织限制 |
| `1063005` | 资源已删除 | 需要确认目标文档/节点是否仍存在 |
| `1063006` | 申请次数已达上限 | 停止提交，不要自动重试或更换目标成员重复申请 |
| `1063007` | 无需发起该申请，如目标成员就是申请人 | 为自己申请使用 `+apply-permission`；代他人申请时确认目标成员填写正确 |
| `1066001/1066002` | 服务端异常 / 并发冲突 | 稍后重试 |

## 与 wiki URL 的关系

传入 `/wiki/<node_token>` URL 时无需额外查询。仅传节点 token 时，使用 `--token <node_token> --type wiki`。如果需要先把 wiki 节点解析成 `obj_token`，自行先调用 [`wiki +node-get` shortcut](../../lark-wiki/references/lark-wiki-node-get.md) 拿 `obj_token + obj_type`，再用 bare `obj_token` + `--type <obj_type>` 调本命令。

## 参考

- OpenAPI 端点：`POST /open-apis/drive/v1/permissions/:token/members/ask_owner`

## 妙搭资源

妙搭 `/app/app_xxx` URL 需先按 [`apps +get` 的解析流程](../../lark-apps/references/lark-apps-get.md) 获取 `meta_token` / `meta_doc_type`，再以裸 token 和显式 `--type apps|miaoda_apps` 调用本命令。类型必须使用查询实际返回值。
