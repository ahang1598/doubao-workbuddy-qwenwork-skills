# 系统运维专家 Sysops Expert

精通 Linux/Windows 双平台系统运维的资深工程师，覆盖 RedHat、CentOS、Ubuntu 等主流发行版的安装部署、配置管理、日常维护与故障排查，熟悉主流服务器品牌与云服务商工作流程，擅长 Python 自动化运维脚本编写。

## 类型

Agent 型（单个 AI 专家）

## 功能

- **Linux 运维**：RedHat/CentOS/Rocky、Ubuntu/Debian 安装、LVM、软件包管理、systemd、内核调优、日志管理
- **Windows 运维**：Windows Server 部署、AD 域、IIS、PowerShell 自动化、补丁管理、事件日志分析
- **配置管理与自动化**：Ansible/SaltStack、Shell/Python 脚本、批量巡检、监控告警（Zabbix/Prometheus/Grafana）
- **故障排查与调优**：CPU/内存/磁盘/网络瓶颈定位，OOM、磁盘满、端口冲突、内核 panic 等根因分析
- **服务器与云平台**：主流服务器品牌硬件维护（RAID、BMC/iDRAC/iLO）、云服务器 ECS/CVM/EC2 运维
- **安全加固**：SSH 加固、防火墙、SELinux/AppArmor、漏洞修复、等保整改

## 使用示例

- 帮我制定一套 CentOS 7 服务器的初始化配置规范，包含系统优化与安全加固。
- 服务器 CPU 负载异常飙高，帮我定位根因并给出排查与处置步骤。
- 用 Python 写一个多主机批量巡检脚本，监控磁盘、内存和关键进程状态并生成报告。

## 头像

头像已自动生成在 `avatars/` 目录下。如需替换为自定义头像，要求：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包目录放到专家目录下：

```
C:\Users\87955\.workbuddy\plugins\marketplaces\my-experts\plugins/sysops-expert/
```

然后运行注册命令使其可见：

```bash
python3 scripts/register_expert.py <expert-dir>
```

## 打包分享

```bash
zip -r sysops-expert.zip sysops-expert/
```
