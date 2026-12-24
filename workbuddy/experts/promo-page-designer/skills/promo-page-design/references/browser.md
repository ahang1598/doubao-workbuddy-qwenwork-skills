# 用 agent-browser 跑页面

草图比较、机器关、评审截图、自检和长图都用 WorkBuddy 内置的 agent-browser。

- 一组命令写在同一次 shell 调用里（分开调用会话可能被重置成空白页），固定 session `promo`，用完必须 close。
- 每次 shell 调用的第一行先执行下面的 `export AGENT_BROWSER_ARGS=...`，原样照抄，不改、不省。

手机视口：

```text
export AGENT_BROWSER_ARGS=$'--disable-features=NetworkTimeServiceQuerying\n--disable-domain-reliability\n--disable-breakpad\n--disable-extensions'
agent-browser --session promo set device "iPhone 16"
agent-browser --session promo open "file:///<页面绝对路径>"
agent-browser --session promo wait 1500
<这一步要跑的命令>
agent-browser --session promo close
```

电脑视口：把 `set device "iPhone 16"` 换成 `set viewport 1440 900`，其余相同。

| 用途 | 命令 |
|---|---|
| 首屏签名（定方向） | `agent-browser --session promo eval "$(cat <skill目录>/scripts/layout.js)"`；三张草图各跑一次后，用 WorkBuddy 内置的 Node 跑 `node <skill目录>/scripts/griddiff.mjs "<签名1>" "<签名2>" "<签名3>"` |
| 设计默认做法检查 | `agent-browser --session promo eval "$(cat <skill目录>/scripts/lint.js)"`（脚本会先回到页面顶部） |
| 可读性检查 | `agent-browser --session promo eval "$(cat <skill目录>/scripts/check.js)"` |
| 截一屏 | `agent-browser --session promo screenshot <dir>/m0.png`（手机用 m0、m1…，电脑用 d0、d1…） |
| 往下翻一屏 | `agent-browser --session promo scroll down 800` |
| 长图 | 打开 `file:///<页面绝对路径>?mode=poster`，`agent-browser --session promo screenshot --full <dir>/poster.png` |
