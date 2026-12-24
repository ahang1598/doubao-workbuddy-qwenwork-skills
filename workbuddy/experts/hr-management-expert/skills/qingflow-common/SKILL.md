---
name: qingflow-common
description: Explain shared Qingflow concepts, choose the CLI or MCP surface, and route resource work or page-link delivery to the relevant domain Skill.
---

# Qingflow Common Concepts

Treat CLI and MCP as two invocation surfaces for the same Qingflow public contract. Choose the surface that is installed in the current runtime, then keep the same business workflow and declaration shape unless that operation is explicitly surface-specific.

## Choose A Surface

| Available runtime | Use | Best fit |
| --- | --- | --- |
| Terminal, script, CI, or a local file workflow | Qingflow CLI | Repeatable commands and JSON files |
| Agent has `qingflow-mcp` tools | Qingflow MCP | Records, tasks, packages, forms, views, workflows, portals, and builder configuration |

Do not require both surfaces. If only one is installed, complete the workflow on that surface. Do not expose a CLI-only command as an MCP tool, or vice versa.

## Shared Concepts

- **AppForm** is the versioned declarative definition for an application form: app metadata, fields, sections, layout, settings, and field configuration. The same JSON declaration is used by CLI and Qingflow MCP.
- **Data** 是既有应用中的普通业务数据。查询、单条读取和直接增删改默认使用视图无关的 data 入口，并以当次 schema、字段能力和访问范围为准。
- **Record** 用于详情页专项上下文、完整日志、导入、代码块，以及用户明确指定的 record 命令；普通应用数据与记录附件下载使用 data。
- **Task** is a workflow work item. Prefer task operations for approval, transfer, rollback, and assignee actions.
- **Builder resource** is package, app, view, chart, portal, navigation, or workflow configuration. It is separate from record data.
- **Schema version** is part of the public contract. Pin it for one AppForm or workflow operation and do not combine values from different versions.

## Invocation Mapping

| Business operation | CLI | MCP |
| --- | --- | --- |
| Form schema/read/apply/delete | `qingflow --json builder app-form ...` / `builder app delete` | `app_form_schema`, `app_form_get`, `app_form_apply`, `app_delete` |
| AppForm static validation | `qingflow --json builder app-form validate --file ...` | Performed inside `app_form_apply`; no separate tool |
| 普通应用数据查询与直接增删改 | `qingflow --json data ...` | Qingflow MCP `data_query/get/insert/update/delete` |
| 记录附件下载 | `qingflow --json data get --download-attachments` | `data_get(download_attachments=true)` |
| 日志、详情页专项上下文、导入、代码块或用户指定的 record 命令 | `qingflow --json record ...` / `import ...` | Qingflow MCP 对应 record/import 专项工具 |
| 待办与流程动作 | `qingflow --json task ...` | Qingflow MCP task tools |
| 免登录打开网页或指定业务页面 | `qingflow --json auth login-link [--redirect-path PATH]` | `get_login_link` |
| Package, view, portal, chart, workflow | `qingflow --json builder ...` | Qingflow MCP configuration tools |

The operation names and payload schemas are defined by the public surface. Use the current Schema or tool input schema as the source of truth, not another command's shape or a backend payload.

用户需要下载或读取附件时，先用 data 定位记录，保持相同身份与工作区，对同一 `app_key`、`record_id` 调用 CLI `data get --download-attachments` 或 MCP `data_get(download_attachments=true)`，保留 schema，使用 `file_assets.items[].local_path`。附件图片与视频同样适用；新入口只下载原文件，不做文本提取。以 `access_status=downloaded` 和非空本地路径判断成功，部分失败看 `file_assets.warnings`。无需 view_id 或 record_get，也不要为下载而读取认证配置、打印 token 或用 Python/curl 直接请求远端 URL。

## Package Boundaries

- `@qingflow-tech/qingflow-cli` packages CLI execution guidance and CLI-supported workflows.
- `@qingflow-tech/qingflow-mcp` packages every MCP Skill and exposes one unified MCP service. Record operations and system configuration are task routes in this service, not package or server choices.

Each package includes this common Skill. The CLI package installs its CLI guidance; the MCP package installs every MCP domain Skill. The source of every packaged Skill is `qingflow-support/mcp-server/skills/`.

## Deliver Qingflow Page Links

- After creating, changing, or installing resources, finish with the result and a clickable entry for each requested primary result. Use confirmed stable `uri` values, deduplicate them, and link only confirmed successes. Do not auto-issue links for data-only answers, intermediate reads, failed or deleted resources, or when the user declines links.
- When browser login is unknown, issue one fresh link per displayed destination near delivery through the installed surface. Never guess, replace, open, or consume a destination unless authorized. If issuance fails, keep the business result and offer the stable URI as requiring login when available. Follow the CLI Skill or MCP tool description for signing details.

## Route Next

Use the installed package's relevant domain Skill. In the unified MCP package, select the Skill by the requested work, not by an assumed user or builder server role. Do not link to or invoke a domain Skill that the current package did not install.
