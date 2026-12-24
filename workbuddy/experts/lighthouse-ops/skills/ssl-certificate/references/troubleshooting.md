# 证书申请与 HTTPS 常见故障

按"现象 → 原因 → 处理"排查。处理中涉及的修改（防火墙、解析、Nginx）均需用户确认。
**同一域名申请失败后先排查再重试**，不要循环重复申请（会触发 Let's Encrypt 频率限制，需等待较长时间才能恢复）。

## 申请阶段

| 现象（日志关键字） | 原因 | 处理 |
|------|------|------|
| `Timeout during connect` / `Connection refused` | 80 端口未放行、Nginx 未监听 80、未备案被拦截、解析未生效 | 回到前置检查：解析生效 → 防火墙 → `ss -tlnp \| grep :80` → 备案 |
| 仅 IPv6 地址验证失败（日志中出现 IPv6 地址） | 域名有 `AAAA` 记录，Let's Encrypt **会优先通过 IPv6 验证**；实例未放行 IPv6 或 Nginx 未 `listen [::]:80` | 三选一：Nginx 加 `listen [::]:80` 并在防火墙为 80/443 放行 IPv6（`::/0`）；或确认后删除该 `AAAA` 记录；或改为只在 IPv4 正常的域名上申请 |
| `unauthorized` / `Invalid response ... 404` | `server_name` 不含该域名，请求落到了默认站点；或已有强制跳转 / 鉴权拦截了 `/.well-known/acme-challenge/` | 修正 server 块；临时放行该路径后重试 |
| `DNS problem: NXDOMAIN` / 解析到其他 IP | 解析未生效、域名 `UNUSE_DNSPOD`、记录 `INCONSISTENT_WITH_DNSPOD` | 按 `domain-management` 的生效判定处理 |
| `too many certificates` / `rateLimited` | Let's Encrypt 频率限制 | 停止重试，告知用户稍后再试；检查是否已有可用证书可直接使用 |
| `certbot: command not found` / 包不存在 | 系统源无 certbot 或 nginx 插件 | 改用 acme.sh（同目录 `nginx-https.md` 第 3 节） |
| 安装 / 申请长时间无输出 | 网络慢、包管理器锁被占用 | 继续轮询日志；`ps aux \| grep -E 'apt\|yum\|certbot'` 查看进程；不要并发再起一个安装 |

## 配置阶段

| 现象 | 原因 | 处理 |
|------|------|------|
| `nginx -t` 失败 | 语法错误、证书路径错误、证书与私钥不匹配 | 用备份恢复；核对路径与哈希（同目录 `nginx-https.md` 第 2 节第 3 步） |
| 端口 443 被占用 | 其他程序或容器占用 | `ss -tlnp \| grep :443` 定位，确认后再处理 |
| 宝塔等面板站点配置被覆盖 | 面板会重写 Nginx 配置 | 改用面板自带的 SSL 功能，不手改面板生成的配置 |
| Docker 中的 Nginx 不生效 | 证书与配置在宿主机，未挂载进容器 | 把证书目录与配置挂载到容器，或在容器内配置 |

## 访问阶段

| 现象 | 原因 | 处理 |
|------|------|------|
| 浏览器提示"不安全" / 证书不受信任 | 未使用完整证书链；访问的域名不在证书 SAN 中 | 使用 fullchain；为该域名补签或改用正确域名访问 |
| 有锁但提示部分内容不安全 | 页面混合加载 `http://` 资源 | 把页面内资源改为 `https://` 或相对地址 |
| 跳转循环（`ERR_TOO_MANY_REDIRECTS`） | 后端应用也在做 HTTP→HTTPS 跳转，或前面还有 CDN 回源用 HTTP | 只保留一层跳转；后端读取 `X-Forwarded-Proto` 判断 |
| 证书到期后网站报错 | 自动续期未生效（定时任务缺失、续期时 80 不通） | `certbot renew --dry-run` 或 `acme.sh --cron` 排查；修复后手动续期 |
