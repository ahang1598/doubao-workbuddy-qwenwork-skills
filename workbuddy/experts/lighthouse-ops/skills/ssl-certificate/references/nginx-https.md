# Nginx HTTPS 配置、自有证书部署与 acme.sh 回退

供 `ssl-certificate` 主流程按需查阅。所有命令通过 `execute_command` 在实例上执行（单条 ≤ 2048 字符）；
耗时操作套用 SKILL.md 中的后台执行模板。

## 1. Nginx HTTPS 模板

```nginx
server {
    listen 80;
    listen [::]:80;                       # 域名有 AAAA 记录时必须保留
    server_name example.com www.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    listen [::]:443 ssl;                  # 域名有 AAAA 记录时必须保留
    server_name example.com www.example.com;

    ssl_certificate     /etc/nginx/ssl/example.com.pem;   # fullchain（含中间证书）
    ssl_certificate_key /etc/nginx/ssl/example.com.key;
    ssl_protocols       TLSv1.2 TLSv1.3;
    ssl_session_timeout 10m;

    location / {
        proxy_pass http://127.0.0.1:3000;   # 静态站点改为：root /path; index index.html;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

要点：
- 一个站点一个 server 块，`server_name` 只写该站点的域名；同一实例托管多个站点时分别配置、分别申请证书
- 写入前先备份，写入后 `nginx -t`，通过才 `systemctl reload nginx`；不通过用备份恢复
- 配置文件放 `/etc/nginx/conf.d/<域名>.conf`（Debian 系也可能用 `sites-enabled`，以实际 `nginx.conf` 的 include 为准）
- `ssl_certificate` 必须是**完整证书链**（fullchain），只放站点证书会导致部分客户端报证书不受信任

## 2. 部署用户自有证书

对应主流程的方案一（用户已有证书）与方案二（腾讯云 SSL 证书控制台购买后部署）。

1. 用户下载 **Nginx 格式**：证书文件（`.crt` / `_bundle.crt` / `.pem`，应包含证书链）+ 私钥 `.key`。
   腾讯云购买的证书在 https://console.cloud.tencent.com/ssl 的证书列表中下载
2. **由用户自行上传**到实例，如 `/etc/nginx/ssl/`。可用实例登录页（`describe_instance_login_url` 获取链接）或 scp。
   不让用户把私钥内容粘贴到对话中，不代为生成、转发私钥
3. 校验文件与匹配关系：
   ```bash
   mkdir -p /etc/nginx/ssl && ls -l /etc/nginx/ssl/ && chmod 600 /etc/nginx/ssl/*.key
   openssl x509 -in /etc/nginx/ssl/example.com.pem -noout -subject -enddate -ext subjectAltName
   openssl x509 -in /etc/nginx/ssl/example.com.pem -noout -pubkey | openssl sha256
   openssl pkey -in /etc/nginx/ssl/example.com.key -pubout | openssl sha256
   ```
   - 证书 SAN 必须包含目标域名，且未过期
   - 后两条输出的哈希必须一致，否则证书与私钥不匹配，Nginx 会启动失败
4. 按第 1 节模板配置并重载
5. 自有证书**不会自动续期**：交付时明确告知到期日，到期前需用户重新下载上传

## 3. 免费证书的回退方案：acme.sh

仅用于主流程方案三（免费证书），certbot 无法安装（包管理器没有、版本过旧）时使用。证书颁发机构显式指定 Let's Encrypt。

**安装**（二选一，均放后台执行）：
```bash
# 官方脚本（境外 / 中国香港实例）
nohup bash -o pipefail -c 'curl -fsSL https://get.acme.sh | sh -s email=my@example.com; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
```
```bash
# 国内镜像（中国内地实例访问 GitHub 慢或失败时，acme.sh 官方提供的 Gitee 镜像）
nohup bash -o pipefail -c 'cd /tmp && rm -rf acme.sh && git clone https://gitee.com/neilpang/acme.sh.git && cd acme.sh && ./acme.sh --install -m my@example.com; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
```
邮箱可选：用户提供时用于到期提醒；不提供时去掉 `email=...` / `-m ...` 参数即可，不要自行编造邮箱。

**申请**（webroot 方式，`-w` 为该站点 Nginx 的实际 `root` 目录）：
```bash
nohup bash -o pipefail -c '~/.acme.sh/acme.sh --issue --server letsencrypt -d example.com -d www.example.com -w /usr/share/nginx/html; echo "__EXIT__=$?"' > /tmp/ssl_setup.log 2>&1 &
```

**安装证书到固定路径，并在续期后自动重载 Nginx**：
```bash
mkdir -p /etc/nginx/ssl && ~/.acme.sh/acme.sh --install-cert -d example.com --key-file /etc/nginx/ssl/example.com.key --fullchain-file /etc/nginx/ssl/example.com.pem --reloadcmd "systemctl reload nginx"
```

之后按第 1 节模板配置。acme.sh 安装时自动写入续期定时任务，可用 `crontab -l | grep acme` 确认。
