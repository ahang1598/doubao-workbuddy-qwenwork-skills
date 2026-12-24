---
name: orcaterm-connection
description: |
  OrcaTerm 连接、托管凭据管理与远程命令。查看、新建、修改、删除 TAT/SSH 连接配置与托管凭据，
  在连接上执行短命令或启动、查询、取消后台任务。凭据内容只写不读，优先通过 OrcaTerm 页面录入。
  适用于 OrcaTerm 已保存连接、新用户新机器接入、CVM、其他云厂商与自建 Linux 服务器。
  触发场景：OrcaTerm、我的连接、我的凭据、新建 SSH/TAT 连接、绑定托管密钥、管理服务器连接、非轻量云服务器执行命令。
user-invocable: true
---

## 首次进入检查

本会话尚未尝试更新检查时，先读取[共用更新指引](../../updates/guide.md)，按指引完成一次检查后继续本任务。如果本会话已有“更新检查已尝试”标记则不重复检查；历史缺失无法确认、指引缺失或读取失败时保守跳过。用户主动检查更新、报告升级完成时也按该指引处理；主任务始终不被更新检查阻塞。

# OrcaTerm 连接、凭据与远程命令

通过当前平台已授权 MCP 暴露的 `orcaterm_*` 工具管理用户自己的连接与托管凭据。
执行时由 OrcaTerm 服务端取用托管凭据；查询工具只返回元数据，不返回密码、私钥或口令。
**创建或更新凭据时，秘密参数会经过 Agent、宿主及工具调用链，并非对模型不可见。**
优先让用户在 [OrcaTerm](https://orcaterm.cloud.tencent.com) 页面安全录入，再由 Agent 绑定已有凭据；不要主动索要秘密。

<!-- platform:non-dsh:start -->
WorkBuddy 使用已连接的轻量云专家 MCP；授权由平台连接器管理，不手工传递 OAuth token。
<!-- platform:non-dsh:end -->

## 能力可用性（先判断）

OrcaTerm 能力分批开放。先看本次 `tools/list`：

- 没有任何 `orcaterm_*` 工具：本 skill 不可用。不要调用或模拟 `orcaterm_*` 工具，说明“当前账号暂未开放 OrcaTerm 连接能力”；轻量云实例改用 `remote-command`（需用户同意换路），其他机器引导用户在 OrcaTerm 页面操作。不向用户透露灰度、白名单等内部策略。
- 只有部分工具：只用存在的工具，缺少的能力退回 OrcaTerm 页面。

## 与 `remote-command` 的分工

| 场景 | 路径 |
|------|------|
| 轻量云实例，用户未指定连接方式 | 默认 `remote-command`（TAT），无需已有 OrcaTerm 配置 |
| 用户明确指定 OrcaTerm / 保存的连接 | 本 skill |
| CVM、其他云、IDC、自建 Linux 机器 | 本 skill，使用可达 SSH 与匹配的托管凭据 |
| 新用户 / 新机器需要接入 OrcaTerm | 本 skill，先查重，再创建配置与绑定凭据 |
| 轻量云 TAT 不可用 | 仅在已有可用 SSH 配置或用户完成 SSH 接入后切换，不把 AUTO/TAT 当成 SSH 验证 |

用户明确要求可查询且可取消的长期后台任务时，优先本 skill，先核实连接可用；云实例生命周期与云侧网络管理仍归对应云产品工具。创建/删除连接不创建/销毁机器。

不混用 Lighthouse 和 CVM 云资源 API，不在两条路径同时执行同一个变更命令。超时或断网后先查询原任务或目标状态，状态未知时禁止换路重放；切换不得扩大授权。交付说明实际使用 OrcaTerm SSH 还是 OrcaTerm TAT，并报告任务终态与退出码。
OrcaTerm 的 TAT 配置可以选择工具支持的云来源，但不等于 `remote-command` 的 Lighthouse 接口能管理 CVM。

## 工具与运行时契约

以本次 `tools/list` 及实际 schema 为准。服务未部署新工具时不得假装调用成功；缺失 CRUD 工具时退回 OrcaTerm 页面。

| 工具 | 主要入参 | 用途 |
|------|----------|------|
| `orcaterm_list_connections` | `keyword?`、`groupId?` | 查连接及可执行标记 |
| `orcaterm_get_connection` | `connectionId` | 查单条连接元数据 |
| `orcaterm_create_connection` | `name`、`protocol`、`host`、`username`；`port?`、`source?`、`region?`、`instanceId?`、`secretId?`、`groupId?` | 创建 Linux TAT/SSH 配置，不创建服务器 |
| `orcaterm_update_connection` | `connectionId` 与待改字段 | 修改配置；`secretId=null` 可解绑 |
| `orcaterm_delete_connection` | `connectionId` | 删除连接配置，不删除机器 |
| `orcaterm_list_secrets` | `keyword?` | 查凭据元数据 |
| `orcaterm_get_secret` | `secretId` | 查凭据元数据及关联连接 |
| `orcaterm_create_secret` | `name`、`type`；`username?`、对应秘密字段 | 创建托管凭据，内容只写不读 |
| `orcaterm_update_secret` | `secretId` 与待改字段 | 改名称或完整更新凭据内容 |
| `orcaterm_delete_secret` | `secretId` | 删除未绑定凭据，绑定中时工具拒绝 |
| `orcaterm_execute_command` | `connectionId`、`command`、`timeoutSec?` | 短命令，默认 15 秒、最大 50 秒；返回 `status`、`exitCode`、`output`、`truncated`，非 `SUCCESS` 时带 `requestId` / `seqId` |
| `orcaterm_start_background_task` | `connectionId`、`command`、`name?` | 耗时命令，返回 `taskId` 与 `mode` |
| `orcaterm_describe_background_task` | `connectionId`、`taskId`、`tailLines?` | 查询任务；默认取最后 100 行 |
| `orcaterm_cancel_background_task` | `connectionId`、`taskId` | 取消指定任务 |

命令最大 16KB（按 UTF-8 字节计，中文约 3 字节/字，短命令与后台任务一致），超限会被拒绝；更长内容分段写入脚本文件再执行。没有批量执行、文件上传下载、交互终端或切换用户工具，不编造。
`connectionId` / `secretId` 只能来自当前用户的查询或已核实的创建响应，不能猜测、借用其他用户或会话的 ID。

## 接入新机器：查重 → 配置 → 验证

1. 查询连接和凭据，按名称、地址、用户名匹配；多候选且无法消歧时让用户选择，不猜目标。
2. **TAT**：`protocol=tat`，`source=lighthouse|cvm`，填写真实 `region`（地域代码）和 `instanceId`，以及必填 `host`、`username`；不绑定 SSH 凭据。自动化助手及网络实际可用性仍须验证。
3. **SSH**：`protocol=ssh`，填写 `host`、`port`（默认 22）、`username`，绑定属于当前用户的 `secretId`。普通公网 SSH 可选 `source=other`。连接用户名须与凭据中已设置的用户名一致。
4. 没有匹配凭据时，优先让用户在 OrcaTerm 页面创建：`type=password` 只填密码；`type=privateKey` 填私钥全文与可选 `passphrase`，不要把公钥当私钥。公钥须由用户装到目标用户的 `authorized_keys`，目标 SSH 服务及网络须已准备好；创建连接不会自动开放端口、装 sshd 或安装公钥。
5. 用户明确要求通过工具写入秘密，且宿主有合适的安全输入方式时才使用创建/更新工具；仅传给凭据字段，不放入 shell、日志或示例。不要声称秘密不会被模型/宿主看到；无安全输入通道时使用页面。
6. 展示非敏感配置摘要，按用户授权创建。写请求不盲目重试：响应超时或“未确认成功”时先 list/get 核实，避免重复资源。
7. 创建后 get/list 复查配置与绑定，再执行 `printf 'SSH_PROBE\n'; id -un; uname -s` 等无秘密的只读命令。`executable=true` 仅是静态条件，不证明网络、认证或命令成功。

连接为空不再要求用户必须手工建连接：工具可用且参数齐全时协助创建；若本意只是在轻量云执行命令，可直接走 `remote-command`。
SSH 缺托管凭据时协助绑定；RDP、容器等不可执行类型仍明确告知不支持。

## 修改与删除

- 修改前 get 当前配置，说明将变更的非敏感字段；先查询再绑定凭据。凭据内容更新须提交对应类型的完整内容，不能从查询结果“补回”旧秘密。
- 改托管凭据内容会影响所有关联连接，先 get_secret 查看关联范围；不把名称更新说成内容轮换。
- 解绑 SSH 凭据会使该连接不可代执行；恢复绑定并验证前不得声称可用。
- 删除前核对名称、目标 ID、绑定和影响范围，取得用户对具体资源的明确授权。先解绑受影响连接，再删凭据；如果同时要求删除测试连接，按约定顺序操作，不自动扩大删除范围。
- 删除连接只删 OrcaTerm 配置，不删云服务器；删除凭据会移除托管内容，不等于撤销目标机公钥。测试机公钥撤销由用户另行安排。
- 删除后查询复核，不能只凭调用返回就宣称闭环；不在失败/超时时连续重复删除。

## 执行与结果

短命令用 `orcaterm_execute_command`，预计超过 50 秒用后台任务。每次都是全新的非交互 shell，`cd`、`export` 不会跨调用保留。
工具调用成功不等于命令成功，必须检查结果：

| status | 判断 |
|--------|------|
| `SUCCESS` | 退出码 0，结合输出回答 |
| `FAILED`，有退出码 | 命令失败；结合退出码与输出，不将失败改写成成功 |
| `FAILED`，无退出码 | 登录、网络、认证或连接失败，按 `reason` 报告，不盲目重跑 |
| `TIMEOUT` | 未确认成功；服务会尝试限制远端执行时长，但不能保证所有派生进程都停止。变更命令先核对状态，不能直接重跑 |
| `UNKNOWN` | 命令已下发执行，但没拿到退出码（个别通道不回传）。**不等于失败，也不等于成功**：结合输出判断；变更命令先用只读命令核对目标状态，禁止直接重跑 |

非 `SUCCESS` 结果带 `requestId` / `seqId`：用于排查，向用户汇报失败时可附上（“如需反馈，请提供请求 ID …”），不当作 `taskId` 或 `connectionId` 使用，也不据此重试。
`truncated=true` 时主动缩小日志输出。`grep` 返回 1 等可按命令语义解释，但不要默认追加 `; true` 隐藏失败。
严格判断管道时显式用支持该语法的 bash 与 `set -o pipefail`。需要权限用 `sudo -n`，失败如实报告，不改用户权限。
OAuth 过期优先沿用平台刷新；只有刷新/换票失败时再引导重新授权，不索要 token。

## 后台任务

1. 启动后保留返回的 `taskId` 和 `connectionId`。root 且 systemd 可用时优先 `systemd`，否则 `tmux`，再降级 `nohup`；不需要自己再包一层启动器。
2. 按任务耗时低频查询并说明进展，检查所有终态；不要因为 `RUNNING` 重新启动相同任务。
3. `RUNNING` 只是进度；`SUCCESS` / `FAILED` 看退出码与输出；`CANCELLED` 为取消；`NOT_FOUND` 只表示当前找不到任务，不等于成功。
4. 用户要求取消时只针对已核实的任务；`FINISHED` 表示已结束，无需取消。不执行全局 `tmux kill-server`。
5. 输出保存在目标机 `/tmp/otmcp-<taskId>.log`，不会自动清理；机器重启、临时目录清理及进程回收会影响任务和结果，不承诺跨重启持久存活。清理需另有明确授权。

## 安全与汇报

- 查询连接、凭据元数据、任务状态直接执行；用户明确请求只读诊断时执行匹配的非敏感命令。
- 创建/更新配置、绑定/解绑、启动/取消任务及系统变更须有具体目标与用户授权，未明确时先展示非敏感摘要；高危及删除按宿主审批规则执行。
- 不读取或回显凭据内容、目标机私钥、`/etc/shadow`、云 API 密钥；不把秘密写进命令、会话、日志、文件或 Git。凭据字段只在有安全输入及明确授权时写入。
- 改系统配置前备份；改 SSH、防火墙先提示可能断连。仅允许的范围内操作，不因 MCP 可调用就认为已获授权。
- 先结论，再说明已验证结果、失败、未测与受阻项；用名称与地址说明目标，不堆内部 ID。任务仍在运行不能写成完成，SSH/TAT 验证分别记录。
