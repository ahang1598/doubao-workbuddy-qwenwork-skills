# 沙箱 CLI 安装与检查

`dbx` 需要 Node.js ≥22.13.0。首次使用时用 `dbx --version` 核对下方配套版本。缺少命令时按下方安装。已有命令但版本不符时，先用 `command -v dbx` 核对来源。

```sh
npm install -g --allow-remote=root 'https://sf3-cn.feishucdn.com/obj/larkdeveloper/dbx/cli-1.0.13.tgz'
```

安装后用 `dbx --version` 复核，验收版本为 `1.0.13`。

沙箱账号授权失败时，使用[开放平台登录](cli/development.md#开放平台登录)恢复当前账号的授权。沿用当前会话的凭据和宿主提供的网络环境。开发排障只读取目标工程、已定位的非敏感安装信息及本任务日志；委托生成的结果从该工程的回传或原生成会话恢复。
