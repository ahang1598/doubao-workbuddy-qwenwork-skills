# 腾讯电子签接口参考

> **本文件已停止维护**，内容以 `api_params_schema.md` 为准。

## 为什么合并

历史上本文件是脚本通道的接口手册（鉴权、上传、起草、审查、对比、法条、通用规则 7 节）。
随着脚本内置了接口参数注册表，同样的参数契约改由 `tencent_esign.py examples` 自动生成到
`api_params_schema.md`，两份文档开始各写各的，最终本文件落后了整整一批接口——
发起合同、创建模板、多文件发起、转 PDF、额度查询、身份判定等新接口它一个都没有。

为避免「照着过时的文档写参数」，现统一以 `api_params_schema.md` 为唯一接口事实源。

## 现在该看什么

| 需要什么 | 看哪里 |
|----------|--------|
| 某个接口的参数名 / 类型 / 是否必填 / 枚举 | `api_params_schema.md` |
| 可复制的调用示例、防参数幻觉 | `bash scripts/tencent_esign.py examples <Action>` |
| 常用错误的正确写法 | `api_params_schema.md` 的「常见错误写法」表 |
| 业务操作流程（发起 / 审查 / 对比 / 起草…） | 本技能 references 下对应的能力指南 |
| 双通道差异与 MCP Tool 清单 | 本技能 references 下的 MCP 通道指南（若已随包提供） |

## 仍然有效的通用规则

这几条不属于某个具体接口，仍然适用：

- **鉴权**：脚本通道用 SIGN-TOKEN（`auth-check` / `auth-save` / `auth-validate`），
  Token 统一从 `~/.esign-token` 文件读取（由 `auth-save` / `auth-validate` 写入），脚本不读取环境变量；MCP 通道由连接器授权，不碰 Token。
- **上传**：`upload <file...>` 返回 `ResourceId`；MCP 通道每次上传前重新调 `CreateUploadToken`，
  一个凭证只能传一个文件。
- **平台标识**：脚本通道调用起草 / 审查 / 对比 / 法条检索接口时，在 JSON 里传
  `"SkillPlatformName": "<你所在的平台名>"`（如 `claude code`、`codebuddy`、`workbuddy`）。
- **预渲染原样转发**：带 `_` 前缀的字段（`_links_md` / `_risks_md` / `_billing_reply` 等）
  必须原样输出，不改写、不截断。
