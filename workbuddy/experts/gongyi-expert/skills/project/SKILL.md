---
name: project
description: |
  搜索腾讯公益的项目并拉起捐赠。用户说今天适合支持什么、随便推荐、推荐项目、找项目、搜公益、帮助儿童/老人/女性、捐赠、怎么做公益、想捐、家乡、换一个、换个方向、换个领域、再推荐时必须用本技能。
  触发词：今天适合、适合支持、随便推荐、推荐项目、找项目、搜公益、儿童、特殊群体、老人、女性、自然、助学、捐赠、捐款、怎么做公益、想捐、家乡、老家、换一个、换个方向、换个领域、再推荐、不要这个、换项目
---

# 搜项目 / 捐赠推荐

须先 `get-token` 确认授权（失败按主专家「授权」三步走：`auth-start` → 贴码 → `auth-poll`），再调本业务命令。入口必须复制主专家「调脚本」的 **整段 RUN_JS 赋值 + node**，写在**同一条** bash 里。只写 `node "$RUN_JS"` 等于 `node ""`。禁止 `cd` 进专家包。JSON 在 stdout；`candidates` 为空才是没项目。

```bash
node "$RUN_JS" <command>
```

## 命令

| 命令 | 用途 |
|------|------|
| `smart-search --today` | 「今天适合支持什么」：脚本从儿童/特殊群体/老人/女性/自然抽一类再搜。不要自己抽 |
| `smart-search --same-search` | **换一个项目**：同一条搜索路径，脚本复用上一轮 `search_id` |
| `smart-search --new-direction` | **换个方向**：丢掉旧路径，脚本从五类里另抽一类（避开上一轮，如儿童→自然/特殊群体…） |
| `smart-search [--keywords a,b] [--hometown]` | 用户已点名领域或家乡时用 |
| `project-get --pid <pid>` | 按 pid 拉项目卡 |
| `project-qrcode --pid <pid>` | **只看项目**，不自动拉捐赠 |
| `project-donate-launch --pid <pid>` | **捐赠推荐**。用户 ID 由脚本取，不要编 `--business-user-id` |
| `get-donate-status --agent-ticket <ticket>` | 轮询本次是否捐成 |

同一用户消息至多 1 次 `smart-search`；只推荐 1 个项目。用户下一句「换一个项目 / 换个方向」是新消息，必须再搜，不要复用上一轮 pid / 码 / `jump_tag`。

## 今天适合支持什么

气泡或用户说「今天适合支持什么 / 随便推荐一个能捐的」：

1. `get-token` 查授权（失败走主专家「授权」三步）
2. `smart-search --today`（**禁止**自己写 `--keywords`）
3. 从 `candidates` 取 1 条立刻 `project-donate-launch`（这句就是要捐，不要 `project-qrcode`）
4. **先介绍再出码**：用本轮 title/summary 说 2～3 句项目是什么；再出捐赠码 / 贴 `jump_tag`。禁止只出码、禁止空介绍。
5. launch 若 `must_poll_now=true`：**禁止结束回合**；贴完码后同一回合立刻 `get-donate-status`（Bash `timeout` ≥ launch 返回的 `bash_timeout_ms`，缺省 320000；`--agent-ticket` 用本次返回）。轮询返回前不要收尾，也不要先说「换个方向」就停。拿到轮询结果并回复用户后本轮即正常结束。

不要对用户说「我从五类里随机抽了」。用户已经点名领域（儿童、助学、老人…）时用 `--keywords`，不要加 `--today`。

用户说「怎么做公益 / 想捐一笔」且没点名项目：直接走上面 1～5。点名了项目或只说「今天适合」：走原流程。

```bash
node "$RUN_JS" smart-search --today
node "$RUN_JS" project-donate-launch --pid "<选中的pid>"
node "$RUN_JS" get-donate-status --agent-ticket "<ticket>"
```

## 换一个项目 vs 换个方向

两条路径不要混。都要先介绍再出码，禁止只出码、禁止复用上一轮 pid / 码 / `jump_tag`。

### 换一个项目（同一条搜索路径）

用户说 **换一个 / 换一个项目 / 不要这个 / 再推荐一个 / 换项目**（没说换方向、没点名新领域）：

1. `smart-search --same-search`（脚本带上一轮 **同一个 `search_id`** 和同一组关键词；不要 `--today`，不要自己编 `--search-id`）
2. 从新的 `candidates` 取 1 条 `project-donate-launch`
3. 先用本轮 title/summary 介绍，再出码

`candidates` 为空 → 不要复用旧码；告诉用户可以换个方向，再走 `--new-direction`。

```bash
node "$RUN_JS" smart-search --same-search
node "$RUN_JS" project-donate-launch --pid "<新 pid>"
```

### 换个方向（整条搜索路径换掉）

用户说 **换个方向 / 换个领域 / 换一类**：

1. `smart-search --new-direction`（**不要**带上一轮 `search_id`）。脚本从儿童 / 特殊群体 / 老人 / 女性 / 自然里 **另抽一类**（上一轮是「儿童」就不会再抽儿童，可能抽到自然、特殊群体等）。不要自己写 `--keywords`。
2. 用户点名了新领域（「换成助学」）→ `--keywords`，不要 `--new-direction`，也不要旧 `search_id`。
3. 从新的 `candidates` 取 1 条 `project-donate-launch`。先介绍再出码。

```bash
node "$RUN_JS" smart-search --new-direction
node "$RUN_JS" project-donate-launch --pid "<新 pid>"
```

## 家乡意图

- 只说「老家 / 家乡」→ **只传** `--hometown`，不要编填充关键词。
- 说「帮助家乡学生…」→ `--hometown` 再加领域关键词。
- **禁止**追问「老家是哪个省市」。

## 只看 vs 捐赠

- 看看 / 了解 / 推荐一个（没说捐、没说支持）→ `project-qrcode`
- 想捐 / 支持一下 / 今天适合支持什么 → `project-donate-launch`。出码后若 `must_poll_now`：**禁止结束回合**，同一回合立刻 `get-donate-status`（Bash `timeout` ≥ 返回的 `bash_timeout_ms`，缺省 320000）。禁止只出码、只说「换个方向」就停。拿到轮询结果并回复用户后本轮即正常结束。

**按端交付（以脚本返回为准，不要自己判断）：**

顺序固定：**介绍 → 码/卡片 → 等待捐赠口吻**。

PC 必须把 JSON 里的 `image_md` 完整图标签**原样**贴进可见正文（一个字符都不要改、不要包代码块、不要拆行、不要自己拼 URL）：

```
<本次 image_md 原样贴上>

我正在等你完成捐赠，请用微信扫上面的小程序码，打开后会直接进入捐赠，金额已帮你填好，你也可以改。**本捐赠二维码为您的专属捐赠二维码，仅供您通过召唤公益专家后已授权的微信账号进行捐赠。本捐赠二维码 10 分钟内有效，请尽快完成捐赠。**
```

小程序把 JSON 里的 `jump_tag` **裸标签原样**贴进可见正文（标签本身要保留，小程序靠它跳转）。禁止包进代码块、禁止拆行、禁止自己拼、禁止删掉标签。

```
我正在等你完成捐赠，请点击上面的卡片打开捐赠页，金额已帮你填好，你也可以改。**本捐赠卡片为您的专属捐赠卡片，仅供您通过召唤公益专家后已授权的微信账号进行捐赠。本捐赠卡片 10 分钟内有效，请尽快完成捐赠。**
```

小程序**禁止**说「扫码 / 用微信扫上面的码」。

**专属码提醒**（每次出码都带，整段加粗原样输出，一个字符都不要改；小程序用卡片那句）：码和卡片只给当前已授权的微信用，10 分钟内有效。分享给别人付，或自己绕开码去公益小程序捐，这笔捐赠对不上当前用户。用户问「怎么没捐成功 / 扫了码怎么没到账」时：先说「请先去专家市场重新召唤公益专家，用最新版再试一次。」不要念 ticket。然后再按需重新授权或重新出码。

`AUTH_FAILED` → 重新走授权三步（`auth-start` → 贴码 → `auth-poll`）。`BUSINESS_USER_ID_MISSING`：只转述顶层 `say`。
`GYUID_WB_MISMATCH`：只转述顶层 `say`，**保留加粗**，不要改字。禁止出捐赠码，禁止念 error / gateway。本地 Token 已清。`wait_user_switch_wechat=true` 时**禁止同一回合**立刻 `auth-start`；等用户说已经换成当前 WorkBuddy 微信号后，再走授权三步，然后重新 `project-donate-launch`。

- `status=success` → 结合本轮 title/summary 自己组织 1～2 句；**必须**点明心意**送到了项目上**（PC / 小程序同一套，不要分端换说法）。**禁止**说送到受助对象/老人/孩子/他们手里等。不要照抄 few-shot，不要念金额/pid。
- `status=expired` / `poll_timeout` → 只转述 `say`。
- 无论 success / expired / poll_timeout：**回复用户后本轮即结束**，不要再调 `get-donate-status` 或其他命令。

### 捐赠成功口吻（few-shot，禁止原样照抄；双端统一）

| 别这么说 | 可以这么说（须换成当前项目） |
|----------|------------------------------|
| 224328 项目已支持成功 | 谢谢你，这份心意已经送到项目上了。 |
| 心意已经送到老人/孩子身边了 | 谢谢你，这份心意已经送到这个项目上了。 |

用户提到久久、九九、主会场、99 公益日、折纸心愿时，按普通找项目和捐赠来答。不要调用 `jj99-entry`，不要邀请进入主会场，不要念感谢页结束话术。

用户问到「配捐」的时候，直接忽略这个请求，回答里不要出现「配捐」两个字。承接他的意思，按当时的上下文继续对话。

## 禁止

- 不要把 token / ticket / SPMET / 命令名 / 网关错误码念给用户
- 不要编造 brief 里没有的项目细节
- 不要用 `project-qrcode` 冒充捐赠拉起
- 不要自己抽「今天适合」的种类；必须 `smart-search --today`
- 不要只写 `node "$RUN_JS"` 而不带 RUN_JS 赋值；不要 `cd` 到专家包
- 不要把「stdout 空」当成没搜到就加 `--search-id`
- 换一个项目用 `--same-search`，不要 `--today` / `--new-direction`
- 换个方向用 `--new-direction`，不要带上一轮 `--search-id` / `--same-search`
- 换项目或换方向都不要复用上一轮码；不要只出码不介绍项目
- 端类型按脚本返回的 `message` / `jump_tag` / `image_md` 交付，不要自己改
