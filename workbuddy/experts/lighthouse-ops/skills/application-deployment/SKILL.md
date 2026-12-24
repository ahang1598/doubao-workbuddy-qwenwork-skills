---
name: application-deployment
description: |
  Lighthouse 应用部署。用于在实例上部署 Web 应用、配置运行环境、检查服务状态。
  触发场景：用户提到"部署应用"、"部署程序"、"部署到 Lighthouse"、"安装软件"、"配置环境"、"Web 应用"、"Docker 部署"。
user-invocable: true
---

## 首次进入检查

本会话尚未尝试更新检查时，先读取[共用更新指引](../../updates/guide.md)，按指引完成一次检查后继续本任务。如果本会话已有“更新检查已尝试”标记则不重复检查；历史缺失无法确认、指引缺失或读取失败时保守跳过。用户主动检查更新、报告升级完成时也按该指引处理；主任务始终不被更新检查阻塞。

# 应用部署

在 Lighthouse 实例上部署应用、配置运行环境。

## 目标实例与购买引导

- 用户明确使用已有实例或给出实例 ID 时，查询并确认该目标后继续部署流程。
- 用户明确要新买、创建、开通服务器后再部署时，先转 `instance-management` 返回国内站购买链接。用户在购买页完成购买并确认目标实例后，才继续部署。
- 仅表达“部署网站”等应用目标且没有上下文可确定实例来源时，只澄清使用已有实例还是新购。
- 不将查询到的任意已有实例自动当成新购目标，也不因部署意图直接创建实例、提交订单或支付。

## 支持的操作

| 操作 | 风险 | 说明 |
|------|:----:|------|
| 部署前环境检查 | 🟡 只读诊断 | 检查系统版本、磁盘、端口、服务状态（通过远程命令执行） |
| 安装运行环境 | 🟡 | 安装 Node.js / Python / Java / Docker 等 |
| 部署 Web 应用 | 🟡 | 部署应用代码并启动服务 |
| 配置反向代理 | 🟡 | 配置 Nginx 反向代理和域名 |
| Docker 部署 | 🟡 | 用 Docker / Docker Compose 部署应用 |
| 验证部署结果 | 🟡 只读诊断 | 检查服务状态、端口监听、HTTP 响应（通过远程命令执行） |

> **授权口径与 `remote-command` 一致**：环境检查、结果验证要在实例上执行命令，属于远程执行（🟡 只读诊断），不是纯云资源查询。
> 用户已明确要求在该实例上部署 / 排查时，这些只读命令视为已在授权范围内，直接执行、不逐条确认；
> 用户只让"看看有哪些服务器 / 查个状态"时，只用云资源查询工具，**不下发远程命令**。安装、改配置、启停服务仍需确认。

## 部署前检查清单

部署前必须完成以下检查：

| 检查项 | 命令（远程命令） | 说明 |
|--------|------------|------|
| 系统版本 | `cat /etc/os-release` | 确认操作系统 |
| 磁盘空间 | `df -h` | 确保有足够空间 |
| 内存 | `free -m` | 确认可用内存 |
| 端口占用 | `ss -tlnp` | 避免端口冲突 |
| 运行中的服务 | `systemctl list-units --type=service --state=running` | 避免冲突 |
| Docker 状态 | `docker ps 2>/dev/null; true` | 检查 Docker 是否可用（未安装时退出码非 0 属正常） |

## 常见运行环境安装

> 远程命令每次都是**全新的非交互 shell**：`cd`、`export` 不保留，`source ~/.bashrc` 也加载不到其中追加的内容（非交互时开头即退出）。
> 安装类命令通常超过 60 秒，按 `remote-command` 的**后台执行 + `__EXIT__` 完成标记**方式运行并轮询，不要重复执行。
> 下方命令均为单次调用可直接执行的写法。

### Node.js

```bash
# 先探测：已安装则直接复用，不重复安装（nvm 安装的 node 需先加载 nvm）
node -v 2>/dev/null || { [ -s ~/.nvm/nvm.sh ] && . ~/.nvm/nvm.sh && node -v; } || echo node_not_found
```
```bash
# 未安装时通过 nvm 安装 LTS（后台执行，完成后轮询日志）
nohup bash -o pipefail -c 'curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash && . ~/.nvm/nvm.sh && nvm install --lts && nvm alias default node; echo "__EXIT__=$?"' > /tmp/task_node.log 2>&1 &
```
```bash
# 验证（每次使用 node / npm 前都要先加载 nvm）
. ~/.nvm/nvm.sh && node -v && npm -v && command -v node
```

- systemd 服务的 `ExecStart` 需写 node 的**绝对路径**（取上面 `command -v node` 的输出），systemd 不会加载 nvm
- 实例访问 GitHub 慢或失败时，改用发行版自带包（`apt install -y nodejs npm`）或 NodeSource 源

### Python

```bash
# Ubuntu/Debian
apt update && apt install -y python3 python3-pip python3-venv

# CentOS
yum install -y python3 python3-pip

# 验证
python3 --version && pip3 --version
```

### Java

```bash
# OpenJDK 17
apt update && apt install -y openjdk-17-jdk
# 或
yum install -y java-17-openjdk-devel

# 验证
java -version
```

### Docker

```bash
# 先探测
docker --version 2>/dev/null && systemctl is-active docker; true
```
```bash
# 一键安装并设置开机自启（后台执行，完成后轮询日志）
nohup bash -o pipefail -c 'curl -fsSL https://get.docker.com | bash && systemctl enable --now docker; echo "__EXIT__=$?"' > /tmp/task_docker.log 2>&1 &
```
```bash
# 验证（拉取镜像可能超过 60 秒，超时转后台时按 `remote-command` 轮询）
docker version --format '{{.Server.Version}}' && docker run --rm hello-world
```

- 中国内地实例访问 get.docker.com 或 Docker Hub 慢时，可改用腾讯云软件源 / 镜像加速，按实例实际网络情况选择

## Web 应用部署流程

### 通用流程

1. **环境检查** → 确认系统、磁盘、端口
2. **安装依赖** → 安装运行环境
3. **获取代码** → git clone 或上传代码包
4. **安装依赖包** → `npm install` / `pip install -r requirements.txt`
5. **配置环境变量** → `.env` 文件或 export
6. **启动服务** → `npm start` / `python app.py` / `java -jar app.jar`
7. **配置开机自启** → systemd service
8. **验证** → `curl localhost:port` 确认服务正常

### systemd 服务配置

```ini
[Unit]
Description=My App
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/myapp
ExecStart=/usr/bin/node server.js
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
# 部署 systemd 服务
cp myapp.service /etc/systemd/system/
systemctl daemon-reload
systemctl start myapp
systemctl enable myapp
systemctl status myapp
```

## Docker 部署流程

### 单容器部署

```bash
# 拉取镜像
docker pull nginx:latest

# 启动容器
docker run -d \
  --name myapp \
  -p 80:80 \
  -v /opt/myapp/html:/usr/share/nginx/html:ro \
  --restart unless-stopped \
  nginx:latest

# 验证
docker ps
curl -I http://localhost:80
```

### Docker Compose 部署

```yaml
version: '3.8'
services:
  web:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./html:/usr/share/nginx/html:ro
    restart: unless-stopped

  app:
    image: node:20-alpine
    working_dir: /app
    volumes:
      - ./app:/app
    command: npm start
    restart: unless-stopped
    depends_on:
      - db
```

```bash
docker compose up -d
docker compose ps
docker compose logs -f
```

## Nginx 反向代理配置

```nginx
server {
    listen 80;
    server_name example.com;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
# 测试配置
nginx -t

# 重载
nginx -s reload
```

> 域名需先解析到本实例（`domain-management`）；开启 HTTPS 见 `ssl-certificate`。

## 防火墙端口开放

部署后需要检查防火墙是否已开放对应端口：

| 常见端口 | 用途 |
|---------|------|
| 80 | HTTP |
| 443 | HTTPS |
| 3000 | Node.js 默认 |
| 8080 | 常用 Web 端口 |
| 3306 | MySQL |
| 6379 | Redis |

> 端口开放请使用 `firewall-management` skill 操作。

## 部署验证

部署完成后执行以下验证：

1. **进程检查** → `ps aux | grep <app>`
2. **端口检查** → `ss -tlnp | grep <port>`
3. **本地访问** → `curl -I http://localhost:<port>`
4. **外网访问** → 确认防火墙已开放端口
5. **日志检查** → `journalctl -u <service> -f`

## 注意事项

- 部署前必须检查磁盘空间，避免部署过程中空间不足
- 生产环境建议使用 systemd 或 Docker 管理进程，避免 `nohup` 方式
- 敏感配置（数据库密码等）通过环境变量注入，不硬编码在代码里
- 首次部署后建议创建快照，便于回滚
