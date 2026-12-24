---
name: ssl-certificate
description: |
  Lighthouse HTTPS / SSL 证书配置。用于部署用户自有证书、引导到腾讯云 SSL 证书控制台购买证书、
  或在实例上申请免费证书（Let's Encrypt）；配置 Nginx HTTPS 与 HTTP 跳转、巡检证书到期与续期、排查证书问题。
  触发场景：用户提到"证书"、"SSL"、"HTTPS"、"小绿锁"、"上传证书"、"已有证书"、"购买证书"、"Let's Encrypt"、
  "免费证书"、"证书过期"、"证书续期"、"开启 https"、"网站不安全"、"证书申请失败"、"证书巡检"、"ERR_CERT"。
user-invocable: true
---

## 首次进入检查

本会话尚未尝试更新检查时，先读取[共用更新指引](../../updates/guide.md)，按指引完成一次检查后继续本任务。如果本会话已有“更新检查已尝试”标记则不重复检查；历史缺失无法确认、指引缺失或读取失败时保守跳过。用户主动检查更新、报告升级完成时也按该指引处理；主任务始终不被更新检查阻塞。

# HTTPS / SSL 证书

为解析到 Lighthouse 实例的域名开启 HTTPS。域名与解析见 `domain-management`。

## 能力边界（先读）

- **Lighthouse MCP 没有证书管理接口**：不能在腾讯云 SSL 证书控制台购买、申请、验证、查询、下载证书，也不能一键部署控制台证书。
  购买与下载由用户在控制台完成，本 skill 负责引导，并在用户上传证书后完成部署。
- 实例内的操作全部通过远程命令（`execute_command`）完成：配置用户上传的证书，或用 ACME 客户端申请免费证书，再配置 Nginx。
- **泛域名证书**（`*.example.com`）：免费方案需要 DNS 验证和 DNS 服务商 API 密钥，违反"不索要密钥"规则，本 skill 不做；
  需要泛域名时引导用户到腾讯云 SSL 证书控制台购买，或使用其已有的泛域名证书。
- 仅支持 Linux 实例。
- MCP 未连接时无法执行任何实例内操作：如实说明并引导完成连接器授权；仍可先介绍三种证书来源和前置条件，不声称已检查或已配置。

## 证书来源选择（必须先做）

三种来源按以下优先级引导：**用户已有证书优先使用；没有时三种方案同时列出，由用户选择**。

| 优先级 | 方案 | 费用 | 证书类型 | 有效期与续期 | 需要用户做什么 | 适合 |
|:---:|------|------|---------|------------|--------------|------|
| 1 | **使用用户已有证书** | 已支付或已获取 | 以证书本身为准 | 以证书为准，**不会自动续期**，到期前需重新获取并上传 | 下载 Nginx 格式证书并上传到服务器 | 已在腾讯云或其他机构购买 / 申请过证书 |
| 2 | **到腾讯云 SSL 证书控制台购买**<br>https://console.cloud.tencent.com/ssl | 付费，以页面价格为准 | 可选多种品牌与类型，支持泛域名、OV / EV 等（以控制台在售产品为准） | 按所购产品；到期前需在控制台续费 / 重新签发并重新部署 | 在控制台下单、完成域名验证、下载后上传 | 正式业务、需要泛域名、需要企业 / 组织验证 |
| 3 | **免费证书（Let's Encrypt）自动申请** | 免费 | 域名验证（DV），可含多个域名，**不含泛域名** | 90 天，**自动续期** | 基本无需操作，确认后由我在服务器上完成 | 个人站点、测试环境、想快速开启 HTTPS |

### 引导规则

1. **先确认是否已有证书**：用户提到已有证书，或前置检查发现服务器上已有证书文件 / 有效证书时，**直接走方案一**，不再推荐其他方案。
   已有证书过期或不覆盖目标域名时，如实说明，再把三种方案列给用户选择。
2. **没有证书时三种方案一起列出**：按上表顺序展示，说明各自费用、有效期、续期方式和需要用户做的事，由用户选择。
   - 不得省略或刻意弱化免费方案，也不得夸大任一方案；如实说明免费证书的限制（90 天、DV、无泛域名、依赖 80 端口和备案）
   - 用户未选择前，不安装软件、不申请证书、不改 Nginx
3. **用户已明确选择时直接执行**：如用户直接说"用免费证书""帮我申请 Let's Encrypt"，直接走方案三；说"我去买一个"，走方案二。
4. 不评价价格、不推荐具体证书品牌或型号；购买细节以控制台页面为准。

列给用户时可参考（按实际情况调整，用运维语言，不罗列内部接口）：

> 你的域名还没有可用的证书，有三种方式开启 HTTPS：
> 1. **已有证书**：如果你在别处买过或申请过，下载 Nginx 格式上传到服务器，我来帮你配置。
> 2. **在腾讯云购买**：在 [SSL 证书控制台](https://console.cloud.tencent.com/ssl) 选购，支持泛域名和企业级证书；到期需续费并重新部署。
> 3. **免费证书**：我直接在服务器上申请 Let's Encrypt 证书并配置，有效期 90 天、自动续期，不支持泛域名，需要 80 端口可访问（中国内地实例还需域名已备案）。
>
> 你想用哪一种？

## 支持的操作

| 操作 | 风险 | 说明 |
|------|:----:|------|
| 前置检查 | 🟢 | 已有证书、解析、IPv6、防火墙、备案、Web 服务 |
| 证书巡检 | 🟢 | 线上证书到期时间、续期是否就绪 |
| 部署用户自有证书 | 🟡 | 用户上传证书文件后配置 Nginx（方案一） |
| 引导购买证书 | 🟢 | 提供控制台入口与购买后的部署步骤，不代为下单（方案二） |
| 申请免费证书并配置 HTTPS | 🟡 | Let's Encrypt，90 天，自动续期（方案三，certbot，回退 acme.sh） |
| HTTP 跳转 HTTPS | 🟡 | 80 → 443 |
| 续期演练 / 手动续期 | 🟡 | 仅免费证书 |

修改 Nginx、安装软件、调整防火墙前需用户确认。

## 远程命令约束（重要）

参数、结果判定、长任务处理的完整规则见 `remote-command`，本 skill 用到的要点：

- `execute_command` 需要 `Region`、`InstanceId`（从 `describe_instances` 获取）、`SystemType=Linux`；单条命令**最长 2048 字符**
- 约 60 秒内完成的命令直接返回结果；更久的会转为后台继续执行，返回"长时间运行任务"提示和任务 ID——**此时不要重复执行**同一命令
- 每次调用都是全新 shell：`cd`、环境变量不会带到下一次调用
- **调用成功 ≠ 命令成功**：命令失败时返回含 `status: FAILED`、`exitCode` 的 JSON；检查类命令失败不能当作"检查通过"
- 安装软件、申请证书耗时较长，统一用**后台执行 + 完成标记**：

```bash
# 启动（<命令> 替换为实际命令，其中不要出现单引号；整段 ≤ 2048 字符）
nohup bash -o pipefail -c '<命令>; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
```
```bash
# 轮询（间隔 15~30 秒重复执行，直到出现 __EXIT__）
tail -n 20 /tmp/ssl_setup.log; grep -q '__EXIT__' /tmp/ssl_setup.log && echo '[DONE]' || echo '[RUNNING]'
```

`__EXIT__=0` 才算成功；非 0 时按日志对照 `references/troubleshooting.md` 处理。不要在上一个任务未结束时再启动同类任务（包管理器会抢锁）。

## 前置检查

"适用"列标明该项对哪些方案必需；检查 1 决定走哪个方案，应最先执行。

| # | 检查项 | 适用 | 方式 | 不通过时 |
|---|--------|:----:|------|---------|
| 1 | **已有证书** | 全部 | `ls -l /etc/nginx/ssl/ 2>/dev/null; grep -rhoE 'ssl_certificate +[^;]+' /etc/nginx/ 2>/dev/null \| sort -u; certbot certificates 2>/dev/null; ls ~/.acme.sh 2>/dev/null; true` | 发现覆盖目标域名、未过期的证书 → 走方案一，或仅检查配置与续期；免费证书剩余 > 30 天时不重复申请。返回仅为 `执行成功` 表示**服务器上没有任何证书** |
| 2 | 域名解析已生效并指向本实例 | 全部 | 按 `domain-management` 的**生效判定**；实例上 `getent ahostsv4 <域名>` 对比公网 IP | 先处理解析；未生效的域名不放进本次配置 |
| 3 | 中国内地地域已完成 ICP 备案 | 全部 | 依据实例地域，询问用户 | 未备案时网站访问可能被拦截，免费证书验证也会失败；先备案，或使用中国香港 / 境外地域实例 |
| 4 | 防火墙 443（方案三还需 80） | 全部 | `describe_firewall_rules` | 默认通常已放行 IPv4；缺失时转 `firewall-management` |
| 5 | Web 服务 | 全部 | `nginx -v; ss -tlnp \| grep -E ':80 \|:443 '` | 未装 Nginx 按 `application-deployment` 安装；80 / 443 被其他程序占用时先确认 |
| 6 | 面板 / 容器 | 全部 | `ls -d /www/server/panel 2>/dev/null; docker ps 2>/dev/null; true` | 宝塔等面板用其自带 SSL 功能；容器化 Nginx 在容器内配置，避免配置被覆盖 |
| 7 | 域名是否有 `AAAA`（IPv6）记录 | 全部 | 解析记录的类型 | 有 `AAAA` 时 Nginx 需 `listen [::]:443`（方案三还需 `[::]:80`），防火墙为对应端口放行 IPv6（`::/0`）；**Let's Encrypt 会优先走 IPv6 验证**，不满足会导致方案三失败 |
| 8 | 实例可访问 Let's Encrypt | 方案三 | `curl -sI https://acme-v02.api.letsencrypt.org/directory \| head -1` | 不通时如实说明，不反复重试，可改选方案一或二 |

## 方案一：部署用户自有证书（已有证书时优先）

适用于用户已有的证书，包括在腾讯云 SSL 证书控制台或其他机构购买 / 申请的证书。完整命令见 `references/nginx-https.md` 第 2 节。

1. **获取证书文件**：用户从证书来源处下载 **Nginx 格式**（证书文件含证书链，加私钥 `.key`）。
   在腾讯云购买的证书，到 [SSL 证书控制台](https://console.cloud.tencent.com/ssl) 的证书列表中下载
2. **用户自行上传**到实例（如 `/etc/nginx/ssl/`）：可用实例登录页（`describe_instance_login_url` 获取链接）或 scp。
   **不让用户把私钥粘贴到对话中**，也不代为生成、转发私钥
3. **校验**：证书包含目标域名、未过期、与私钥匹配，私钥权限 `600`；不匹配或不覆盖目标域名时如实告知，不强行配置
4. **备份并配置 Nginx**（确认后执行）：按 `references/nginx-https.md` 第 1 节模板，`nginx -t` 通过后重载
5. **验证**：`curl -sI https://<域名> | head -1`，并做一次证书巡检确认线上证书为新证书
6. **交付时明确告知到期日**：自有证书不会自动续期，到期前需重新获取并上传

## 方案二：引导到腾讯云 SSL 证书控制台购买

本专家**不代为下单、支付或申请**，只提供入口和后续部署：

1. 引导用户打开 **https://console.cloud.tencent.com/ssl** 选购证书；品牌、类型、价格、有效期以页面为准，不替用户做选择
2. 按控制台指引提交申请并完成**域名验证**。验证常需在域名解析中添加指定记录（如 TXT），
   本专家的解析管理只能创建指向实例的记录，**无法添加验证记录**，需用户按控制台提示在 DNSPod 等解析服务中操作
3. 证书签发后，用户在控制台下载 **Nginx 格式**并上传到实例
4. 用户告知已上传后，按**方案一**第 3 步起完成校验、配置与验证
5. 购买期间如需先让网站可用，可告知用户也可先用方案三临时开启 HTTPS，正式证书到位后再替换；是否这样做由用户决定

## 方案三：申请免费证书（Let's Encrypt，自动）

私钥在实例上生成，**全程不经过对话**。一个站点申请一张证书，`-d` 只包含该站点、且已通过检查 2 的域名。

1. **备份配置**（确认后执行）
   ```bash
   cp -a /etc/nginx /etc/nginx.bak.$(date +%Y%m%d%H%M%S) && nginx -t
   ```
2. **确认 server 块**：存在监听 80、`server_name` 包含目标域名的配置（有 `AAAA` 时还需 `listen [::]:80`），模板见 `references/nginx-https.md`
3. **安装 certbot**（后台，套用上方模板）
   ```bash
   # Ubuntu / Debian
   nohup bash -o pipefail -c 'apt-get update && apt-get install -y certbot python3-certbot-nginx; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
   ```
   ```bash
   # CentOS / OpenCloudOS / TencentOS
   nohup bash -o pipefail -c 'yum install -y certbot python3-certbot-nginx; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
   ```
   完成后 `certbot --version` 验证。包不存在或安装失败 → 改用 acme.sh（`references/nginx-https.md` 第 3 节）
4. **申请并自动配置 HTTPS**（后台）
   ```bash
   nohup bash -o pipefail -c 'certbot --nginx -d example.com -d www.example.com --non-interactive --agree-tos --register-unsafely-without-email --redirect; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
   ```
   - 用户提供邮箱时用 `-m <邮箱>` 替换 `--register-unsafely-without-email`，可收到到期提醒；不编造邮箱
   - `--redirect` 同时配置 HTTP → HTTPS 跳转；用户不要跳转时去掉
5. **验证**
   ```bash
   nginx -t && certbot certificates && curl -sI https://example.com | head -1
   ```
6. **确认自动续期**
   ```bash
   (systemctl list-timers 2>/dev/null | grep -i certbot || crontab -l 2>/dev/null | grep -i certbot) && certbot renew --dry-run
   ```

申请失败时按 `references/troubleshooting.md` 排查，不要循环重试；排查后仍无法申请，可建议用户改用方案一或方案二。

## 证书巡检（🟢 只读）

用户问"证书还有多久过期 / 续期正常吗"时，在实例上检查线上实际生效的证书：

```bash
for d in example.com www.example.com; do r=$(echo | timeout 10 openssl s_client -servername "$d" -connect "$d:443" 2>/dev/null | openssl x509 -noout -issuer -enddate 2>/dev/null | tr '\n' ' '); echo "$d ${r:-N/A（未获取到证书）}"; done
```

`issuer` 用于区分来源（含 `Let's Encrypt` 为免费证书，其他为自有或购买证书）；`notAfter` 为 GMT 时间，换算为用户本地时区（东八区 +8 小时）后按下表汇总，**先列有问题的**：

| 健康度 | 判定 | 建议 |
|:------:|------|------|
| 🔴 | 已过期 / 剩余 < 7 天 / 无法获取证书 | 免费证书立即排查续期；自有或购买证书提醒用户尽快续费并重新上传 |
| 🟡 | 剩余 7 ~ 30 天 | 免费证书应已进入自动续期窗口，检查续期任务与 `--dry-run`；自有或购买证书提醒用户提前续费 |
| 🟢 | 剩余 > 30 天（免费证书还需续期任务存在） | 无需处理 |

## 交付

说明：已开启 HTTPS 的域名、证书来源（自有 / 腾讯云购买 / 免费）、到期日期（本地时区）、是否自动续期、是否已配置 HTTP 跳转。
自有和购买的证书要提醒到期需手动续费并重新部署。验证未通过前不说"已完成"；用运维语言描述，不粘贴大段日志。

## 注意事项

- 修改 Nginx 前必须备份，重载前必须 `nginx -t`；失败用备份恢复
- 不向用户索要、不在对话中展示任何 DNS API 密钥、云 API 密钥或证书私钥
- 不擅自删除旧证书文件或其他站点的配置；替换证书时保留旧文件直到新证书验证通过
- 免费证书申请失败先排查再重试，避免触发频率限制
- 首次配置完成后建议创建快照（`snapshot-management`），便于回滚

## 参考资料

- `references/nginx-https.md` — Nginx HTTPS 模板（含 IPv6）、自有证书部署与校验、acme.sh 回退（含国内镜像）
- `references/troubleshooting.md` — 申请 / 配置 / 访问三阶段的常见故障与处理
