# 安装

本技能依赖 `westock` CLI。首次使用先安装。已安装则先检查版本号，落后时重新执行安装脚本原地升级。

```bash
# 安装脚本已随技能包提供，可先审阅 scripts/ 目录下的文件再执行
# macOS / Linux
bash scripts/setup.sh

# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1

# 跨平台（Node ≥ 18）
node scripts/setup.cjs
```

安装判断交给脚本：直接执行 `bash scripts/setup.sh`，无需先手动检查 `westock` 是否存在（脚本幂等，已安装同版本会跳过下载）。安装后执行 `westock --help` 验证。

安装脚本不修改 PATH 和 shell 配置。若安装目录（默认 `~/.local/bin`）不在 `PATH` 中，按脚本输出的绝对路径调用（如 `~/.local/westock`），或由用户自行把该目录加入 `PATH`。不要依赖 `source` shell profile，不要 `export PATH`、猜路径或 `find /` 找二进制；反复重装仍失败则如实告知。

升级：已安装时先执行 `westock version --json` 查看当前版本。若落后于本技能包版本，重新执行上面的安装脚本即可原地升级。

安装脚本自动完成发布签名与 SHA256 校验，无需手动验证。若校验失败，按提示更新 skill 安装包后重试，不要绕过校验手动下载二进制。

## 鉴权

安装后首次执行数据命令，若返回 `AUTH_REQUIRED:<url>`，说明需要先完成专属 APIKey 授权；这属于正常流程，不是安装失败。此时按 `references/auth.md`（需要授权时随包提供）引导用户完成授权：

1. 将链接展示给用户，提示用系统浏览器打开，5 分钟内完成授权；
2. 执行 `westock auth fetch --wait 300` 等待结果，输出 `TOKEN_READY` 即授权完成；`ERROR:*` 按 auth.md 的错误说明处理；
3. 授权凭证保存在本机，同一用户下共享，无需重复授权。
