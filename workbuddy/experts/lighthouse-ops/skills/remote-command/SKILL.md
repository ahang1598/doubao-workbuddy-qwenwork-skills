---
name: remote-command
description: |
  Lighthouse 远程命令。用于在实例上执行 Shell 命令做诊断、查看状态、安装软件和修改配置，
  正确判断执行结果（成功 / 失败 / 仍在运行），并处理超过约 60 秒的长任务。
  触发场景：用户提到"执行命令"、"远程命令"、"跑个命令"、"TAT"、"shell"、"诊断"、"排查"、
  "检查磁盘"、"查看进程"、"看日志"、"服务器卡"、"端口有没有监听"。
user-invocable: true
---

## 首次进入检查

本会话尚未尝试更新检查时，先读取[共用更新指引](../../updates/guide.md)，按指引完成一次检查后继续本任务。如果本会话已有“更新检查已尝试”标记则不重复检查；历史缺失无法确认、指引缺失或读取失败时保守跳过。用户主动检查更新、报告升级完成时也按该指引处理；主任务始终不被更新检查阻塞。

# 远程命令

通过 Lighthouse MCP 在实例上执行命令。以下行为均已在 Linux 实例上实测确认。

## 与 OrcaTerm 的选路边界

- 未指定连接方式的轻量云命令/诊断默认使用本 skill（Lighthouse TAT），不要求先创建 OrcaTerm 连接。
- 用户明确指定 OrcaTerm/收藏连接，或目标为 CVM、其他云、IDC、自建 Linux 机器时，使用 `orcaterm-connection`，不把 Lighthouse API 用于 CVM；工具清单中没有 `orcaterm_*` 时说明当前账号暂未开放该能力，不模拟调用。
- 用户要求可查询且可取消的长期后台任务时，优先 `orcaterm-connection`，先核实连接可用；本 skill 的长任务查询不等于具有取消能力。
- 一条变更只执行一次。超时/断网后先查询原任务或检查目标状态，未确认原执行状态时不得换路重放。TAT失败只有在已核实可用SSH连接、确认原操作状态并满足授权后才切换；不得静默切换用户指定的路径。
- 返回结果标明实际使用 Lighthouse TAT；不得混用两组工具的参数和任务ID。

## 工具与参数

| 工具 | 参数 | 用途 |
|------|------|------|
| `execute_command` | `Region`、`InstanceId`、`Command`、`SystemType`，**全部必填** | 执行一条命令 |
| `describe_command_tasks` | `Region`、`InvocationTaskId` | 查询长任务或失败任务的结果 |

- `InstanceId`：**一次一台**，从 `describe_instances` 获取；多台需逐台执行、逐台汇报
- `Command`：**最长 2048 字符**
- `SystemType`：`Linux` 或 `Windows`，按实例镜像判断。Windows 实例按 PowerShell 编写命令（未实测，结果以返回为准）
- 没有超时、工作目录、执行用户、批量执行、历史列表、取消任务等参数或工具，不要编造

## 执行环境（Linux 实测）

| 项 | 实际情况 | 写命令时注意 |
|----|---------|-------------|
| 用户 | `root` | 无法切换用户；需要以普通用户运行时用 `su - <用户> -c '...'` 或 `sudo -u` |
| 工作目录 | `/root` | 需要其他目录时在命令里 `cd /path && ...` |
| Shell | bash，**非登录、非交互** | 每次调用都是**全新 shell** |
| 状态保持 | `cd`、`export` **不会**带到下一次调用 | 需要的目录和环境变量写在同一条命令里 |
| `~/.bashrc` | 非交互时开头即退出（如 `[ -z "$PS1" ] && return`），**`source ~/.bashrc` 加载不到后面追加的内容** | nvm、conda 等需直接加载其初始化脚本，如 `. ~/.nvm/nvm.sh` |
| 错误输出 | 与正常输出合并返回 | 无法区分 stdout / stderr；需要时自行 `2>/dev/null` 或重定向到文件 |
| 并发 | 同一实例可同时执行多条命令 | 避免同时跑两个包管理器操作（apt / yum 会抢锁） |

## 判断执行结果（必须）

`execute_command` 有**三种**返回形态，按形态判断，不要只看调用是否成功：

| 返回形态 | 含义 | 处理 |
|---------|------|------|
| **纯文本** | 命令执行完毕且**退出码为 0** | 直接使用输出。**命令没有任何输出时，工具固定返回 `执行成功` 四个字**——这是工具的占位文案，不是命令输出，按"无输出"理解（如检测类命令表示"什么都没找到"） |
| **JSON**：`{"status":"FAILED","output":"…","exitCode":N,"invocationTaskId":"invt-…"}` | 命令执行完毕但**退出码非 0** | 读 `exitCode` 与 `output` 判断原因 |
| **文案**："当前任务是长时间运行任务……InvocationTaskId: invt-xxx" | 命令约 60 秒内未结束，**仍在服务器上继续运行** | 用 `describe_command_tasks` 轮询，见下节 |

要点：
- **工具调用成功 ≠ 命令成功**。命令失败时 MCP 工具调用本身不一定报错（外层 `isError` 可能为 false），必须按上表看返回内容。
<!-- platform:non-dsh:start -->
  通用 skill 场景下通过 `mcp_oauth_client.py call` 调用时，客户端已代为判定：执行失败输出 `ok=false`、
  `error.type=command_failed`、进程退出码 6；用 `describe_command_tasks` 查到 `FAILED` 时是"查询成功、任务失败"（`ok=true`，看 `command.status`）
<!-- platform:non-dsh:end -->
- **退出码非 0 不一定是故障**：`grep` 无匹配返回 1、`systemctl is-active` 服务未运行返回 3（服务不存在返回 4）、`diff` 有差异返回 1。
  按命令语义解读，诊断类命令可在末尾加 `; true` 或 `|| true` 避免被误判为失败
- 管道只反映最后一个命令的退出码（`curl … | bash` 下载失败也可能返回 0）。需要严格判断时用 `set -o pipefail;` 开头

## 长任务（超过约 60 秒）

实测：50 秒内完成的命令直接返回结果；超过约 60 秒转为后台继续执行（70 秒、240 秒的任务均完整成功，**不会被强制中断**）。

**方式一：已知会很久的任务——主动放到后台（推荐）**

适用于安装软件、下载文件、编译构建、申请证书。日志留在实例上，随时可查，不依赖任务 ID：

```bash
nohup bash -o pipefail -c '<命令>; echo "__EXIT__=$?"' > /tmp/task_<名称>.log 2>&1 &
```
```bash
tail -n 20 /tmp/task_<名称>.log; grep -q '__EXIT__' /tmp/task_<名称>.log && echo '[DONE]' || echo '[RUNNING]'
```

- `<命令>` 里不要出现单引号（会截断外层引号）；整条 ≤ 2048 字符
- `__EXIT__=0` 才算成功；`[RUNNING]` 时间隔 15~30 秒再查
- 完成后按需 `rm -f /tmp/task_<名称>.log`

**方式二：意外变成长任务——用任务 ID 轮询**

收到"长时间运行任务"文案时，用其中的 `InvocationTaskId` 调 `describe_command_tasks`，返回 `{"Status","ExitCode","Output"}`：

| Status | 处理 |
|--------|------|
| `RUNNING` | 仍在执行。**此时 `ExitCode` 显示为 0、`Output` 只是已产生的部分输出，都不可作为结论**，间隔 15~30 秒再查 |
| `SUCCESS` | 执行完毕，读 `Output` |
| `FAILED` | 执行完毕但失败，读 `ExitCode` 与 `Output` |
| 其他 | 如实转述状态，按未成功处理 |

⚠️ **不要因为返回了"长时间运行"就重新执行同一条命令**——原命令仍在跑，重复执行会导致安装、写文件等操作执行两次。

## 操作分级

远程命令整体按 🟡 管理：执行前说明要跑什么命令、会做什么。用户已明确要求查看或诊断某项时，只读命令可直接执行。

| 级别 | 示例 | 要求 |
|:----:|------|------|
| 🟡 只读诊断 | `uptime`、`df -h`、`free -m`、`ss -tlnp`、`ps`、`tail` 日志、`systemctl status` | 用户已明确要求时直接执行 |
| 🟡 变更 | 安装 / 卸载软件、修改配置文件、重启服务、改防火墙（`ufw`、`iptables`） | 展示完整命令，用户确认后执行；改配置前先备份 |
| 🔴 高危 | `rm -rf`、`dd`、`mkfs`、格式化或分区、`reboot` / `shutdown`、清空 iptables、改 sshd 配置或关闭 SSH、删除用户、`chmod -R` / `chown -R` 系统目录 | 必须二次确认，说明影响范围与不可逆性；改 SSH / 防火墙前提醒可能失去登录能力 |

## 写命令的规范

- 多步用 `&&` 连接，前一步失败即停止；一条命令只做一件事，便于判断结果
- 写入配置文件用 heredoc（`cat > /path <<'EOF' … EOF`），写入前先 `cp -a` 备份；内容超过长度限制时分多次追加，或请用户上传文件
- **控制输出量**：超过约 5MB 的输出会被截断，日志类用 `tail -n 200`、`journalctl -n 200 --no-pager`、`grep`，避免直接 `cat` 大文件
- **不在命令中写入密码、密钥、Token**：命令内容和输出会作为执行记录保留，可通过任务 ID 查回；需要密钥时请用户自行在服务器上配置

## 常用诊断命令

```bash
# 系统概览
uptime && df -h && free -m && top -bn1 | head -20
```
```bash
# 端口与网络
ss -tlnp && ip -br addr
```
```bash
# 服务状态（<服务> 替换为实际名称，未运行时退出码非 0 属正常）
systemctl status <服务> --no-pager -l | head -30; true
```
```bash
# 磁盘占用排查
df -h && du -xsh /var/log/* 2>/dev/null | sort -rh | head -10
```
```bash
# 内存占用最高的进程
ps aux --sort=-%mem | head -15
```
```bash
# 系统日志 / Nginx 日志
journalctl -n 100 --no-pager; tail -n 100 /var/log/nginx/error.log 2>/dev/null; true
```
```bash
# 外网与端口连通性（不依赖 telnet）
curl -sI --max-time 5 https://www.qq.com | head -1; timeout 5 bash -c '</dev/tcp/example.com/443' && echo port_open || echo port_closed
```

## 汇报规范

- 先给结论（正常 / 异常及原因），再给关键数据，不粘贴大段原始输出或 JSON
- 不向用户罗列任务 ID 等内部字段；长任务进行中如实说明"仍在执行，稍后查看结果"
- 多台实例分别汇报，标明每台的结果
