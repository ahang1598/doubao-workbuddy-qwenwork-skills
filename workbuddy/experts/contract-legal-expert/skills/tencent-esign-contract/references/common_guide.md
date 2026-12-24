# 腾讯电子签 — 公共操作指南

本文档为各子 Skill（合同起草 / 合同审查 / 合同发起签署 / 法条法规检索）共享的公共操作指南，由对应 SKILL.md 引用。执行业务前先阅读本文档中的相关章节。

## 鉴权

**MCP 通道**：跳过本节，不做 `auth-check`、不索要 Token。连接器授权失效时按 `references/mcp_channel.md` §2.3 输出固定话术后停止。

**未连接连接器**（无 Tool 且 `kind=desktop` / `cloud-mobile`）：不进入本节，按本地 token 是否存在输出授权话术（先触发卡片，再按 `has_local_token` 选存量/新用户措辞，见 `references/mcp_channel.md` §2.1）。**一律不提 SIGN-TOKEN、不给授权 URL**；连接器卡片须先由 agent 主动触发（`search_plugins` → `suggest_plugin_install`），宿主不会自己弹。授权完成后 WorkBuddy 会通知「已连接…请使用新接入的连接器继续完成用户原来的任务」，此时直接按 MCP 通道续跑原任务。

**非 WorkBuddy 平台**（`kind=unknown`）：本节照常执行，用 SIGN-TOKEN。

脚本通道步骤（仅 `kind=unknown` 时执行）：除「产品引导」外，业务操作前必须鉴权：

```bash
python3 scripts/tencent_esign.py auth-check
```

- `"success": true` → 继续
- `"success": false` → 引导：「请前往 **https://qian.tencent.com/aiSkill** 获取 SIGN-TOKEN，然后粘贴给我。」

收到 Token 后：

```bash
python3 scripts/tencent_esign.py auth-validate <token>
```

验证通过后继续原业务流程。

**错误处理**（脚本通道取 `resp["Response"]["Error"]["Code"]`；MCP 通道错误以文本返回，按错误特征匹配同一张表）：

| 错误码                                  | 处理                                                                                                                                                               |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `UnauthorizedOperation` / `AuthFailure` | 脚本通道：Token 过期，引导重新获取；MCP 通道：输出「连接器授权已失效」话术                                                                                         |
| `FailedOperation.BalanceNotEnough`      | **立即停止当前流程**，不输出 `Error.Message`，不附加结尾模板。审查/对比/提取先走 `guide.py ai <cap> --state exhausted`（套餐额度）；起草或无法区分额度类型时用 `references/billing_guide.md` 话术 A，法律法规检索用话术 B |
| `InvalidParameter` / `InvalidParameterValue` | 按报错改正后**只重试一次**，仍失败则展示错误（MCP 通道无自动修正）                                                                                            |
| 服务未开通 | **仅 B 端**：先查对应的 `Describe*ServiceStatus`，再 `guide.py ai <cap> --state not_opened --url <Create*WebUrl>`，**不发起任务**；**C 端不查开通状态**（视为已开通，直接执行），详见 `references/ai_capability_guide.md` |
| 其他                                    | 展示 `Error.Code` + `Error.Message`，建议调整后重试                                                                                                                |

**额度用完话术选择规则**：审查/对比/提取的「套餐额度」→ `guide.py ai --state exhausted`；份额额度（起草、法条检索）→ 话术 A / 话术 B。三类话术互斥，一次只输出一种。

---
## 文件上传

**先判通道**（与 SKILL.md 的通道判定一致，同一能力内不切换）：

```bash
# MCP 通道：每次上传前都要重新取凭证
#   1. 调 CreateUploadToken 工具（无入参），取返回的 accessToken
#   2. 用 accessToken 上传
python3 scripts/mcp_bridge.py upload /path/to/file.pdf --access-token <accessToken>

# 脚本通道（仅 kind=unknown）：用 SIGN-TOKEN，无需 CreateUploadToken
python3 scripts/tencent_esign.py upload /path/to/file.pdf
```

返回 `Response.ResourceId`（多文件返回 `ResourceIds` 数组）。

- **MCP 通道每次上传动作开始前都必须重新调 `CreateUploadToken`**（新任务 / 追加文件 / 失败重试 / 上一轮取过的）；**一个凭证只能上传一个文件**，多文件逐个取凭证、逐个上传，不要复用
- 上传报鉴权类错误（`UnauthorizedOperation` / `AuthFailure` / 401）→ **先重取 token 重试一次**，仍失败才提示连接器授权失效
- accessToken 只走命令行参数，不落盘、不展示给用户
- 用户给出路径 → `ls` 确认存在
- 只给文件名 → 在当前目录、Desktop、Downloads 查找
- 上传失败 → 展示错误，引导检查格式和大小
- 文件限制：上传接口本身图片 ≤5M、PDF/Word/Excel ≤60M；**合同审查（`CreateBatchContractReviewTask`）另限 PDF/Word、每份 ≤10M、最多 5 份**，审查场景按 10M 提示用户

## 文件下载与迁移

脚本会将导出文件（起草合同、审查批注/摘要、对比报告/明细）自动下载到**技能目录**的 `downloads/` 下，JSON 输出中的 `_downloaded_files` 字段为本地绝对路径列表（下载失败时该字段缺失，回退为展示原下载链接）。

**向用户输出路径前，必须先把文件迁移到当前会话工作区（公租空间）根目录的 `downloads/` 子目录**：

```bash
mkdir -p "<工作区根目录>/downloads" && mv "<_downloaded_files 中的路径>" "<工作区根目录>/downloads/"
```

迁移规则：

- 「工作区根目录」= 当前 agent 会话的工作区路径（公租空间，如 `/Users/xxx/WorkBuddy/2026-08-21-16-35-31`）；无工作区概念的环境则使用用户当前项目目录
- 多个文件可合并为一条 `mv` 命令（多个源文件 + 目标目录）
- 迁移成功后，向用户展示的**必须是迁移后的最终路径**——将预渲染文案（`_links_md` / `_links_block` / `_links_output`）中的原始路径替换为最终路径，其余文案原样保留不做改写
- 迁移失败（如权限问题）时保留原始路径展示，并提示用户到原路径查看

**🪟 文件卡片渲染（必须调用 `present_files`）**：WorkBuddy 客户端对本地文件交付走 **`present_files`** 工具做专属卡片渲染（图标、文件名、大小、可点击下载等均由客户端 UI 负责）。**凡是交付本地文件（迁移后的最终路径，或迁移失败回退使用的技能目录原始路径），均须调用 `present_files` 把这些路径交给客户端渲染**：

- **调用时机**：在交付内容里出现本地文件路径之前（典型场景：起草输出的合同 docx、审查输出的批注文件与摘要 Excel、对比输出的批注报告 PDF 与差异明细 Excel 等）
- **调用方式**：传入本会话上下文里的本地文件**绝对路径数组**（即 `_downloaded_files` 迁移到工作区 `downloads/` 后的最终路径列表；迁移失败回退时则用技能目录 `downloads/` 下的原始路径列表）；客户端据此把每个文件渲染成可点击下载卡片
- **与纯文本路径的关系**：调用 `present_files` 仍按原规则在交付内容里给出路径提示作为兜底描述——但**主展示由 `present_files` 渲染的卡片承担**，纯文本仅作伴随
- **严禁**漏调 `present_files`（漏调会退化为路径只在文本里出现、不渲染卡片，导致用户看不到可下载文件入口）；仅在 `_downloaded_files` 缺失、回退为原下载链接展示时不做调用（此时没有本地文件，回退链接由 Markdown 链接承接）
- **失败静默延伸**：若客户端 `present_files` 调用失败（如工具不可用、路径异常），静默回退为原 Markdown 路径交付，不向用户解释失败原因

---
## 文件卡片渲染（必须调用 `present_files`）

WorkBuddy 客户端对本地文件交付走 **`present_files`** 工具做专属卡片渲染（图标、文件名、大小、可点击下载等均由客户端 UI 负责）。**凡是交付本地文件（迁移后的最终路径，或迁移失败回退使用的技能目录原始路径），均须调用 `present_files` 把这些路径交给客户端渲染**：

- **调用时机**：在交付内容里出现本地文件路径之前（典型场景：起草输出的合同 docx、审查输出的批注文件与摘要 Excel、对比输出的批注报告 PDF 与差异明细 Excel 等）。
- **调用方式**：传入本会话上下文里的本地文件**绝对路径数组**（即 `_downloaded_files` 迁移到工作区 `downloads/` 后的最终路径列表；迁移失败回退时则用技能目录 `downloads/` 下的原始路径列表）；客户端据此把每个文件渲染成可点击下载卡片。
- **与纯文本路径的关系**：调用 `present_files` 仍按原规则在交付内容里给出路径提示作为兜底描述——但**主展示由 `present_files` 渲染的卡片承担**，纯文本仅作伴随。
- **严禁**漏调 `present_files`（漏调会退化为路径只在文本里出现、不渲染卡片，导致用户看不到可下载文件入口）；仅在 `_downloaded_files` 缺失、回退为原下载链接展示时不做调用（此时没有本地文件，回退链接由 Markdown 链接承接）。
- **失败静默延伸**：若客户端 `present_files` 调用失败（如工具不可用、路径异常），静默回退为原 Markdown 路径交付，不向用户解释失败原因。

## 产品引导

**引导 A — 反馈与客服**

触发词：不好用、客服、要优化、反馈、找产品、找客服、咋联系、怎么联系、投诉、建议、吐槽

> 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，也可以 [点击链接](https://docs.qq.com/aio/p/sc2arxplhxe7plm?p=GTmV0MZTYu0JVB3sf704mj)加入我们的用户体验群，一起脑暴一起玩～🌹

（引导 A 含问卷链接，不附加结尾模板）

**引导 B — 了解腾讯电子签**

触发词：腾讯电子签、电子签、电子合同、电子签产品、电子签是什么

> 您可 [点击链接](https://docs.qq.com/aio/p/sc1wugaw7yw48ep?p=yxpui2jlXlnxXrhtStYUI6)，扫码进入腾讯电子签，了解更多有趣的产品功能～🌹

## 结尾模板

**仅在流程最终回复时附加**，中间引导轮（如追问文件路径、追问缺失信息等）不附加。

| 场景                  | 输出顺序                                                 |
| --------------------- | -------------------------------------------------------- |
| 起草成功              | `_links_md` → `_next_steps` → 模板B                      |
| 审查成功              | 风险表格 → `_links_output` → `_next_steps` → 模板A       |
| 对比成功              | 概览 → `_links_block` → 差异表格 → `_next_steps` → 模板B |
| 法条检索成功          | 结果列表 → `_next_steps` → 模板C                         |
| 审查/对比列表 | `_links_md` → 模板B（兜底句不附模板） |
| 入口类（清单 / 提取记录 / 字段库 / 字段模板 / 起草记录 / 起草会话，guide.py entry；含 C 端替代提示句） | `_guide_md` → 模板B（兜底句不附模板） |
| AI 页面入口（guide.py page；含 C 端提取引导句） | `_guide_md` → 模板B（兜底句不附模板） |
| 基础单句静态入口（企业信息 / 联系人 / 组织 / 企业注册 / 帮助中心 / 验签 / 工作台） | `_guide_md` → 模板B（C 端无入口/停机提示不附模板） |
| 签署/查看             | 链接文案 → 模板B                                         |
| 消耗/引导/错误        | 固定文案 → 模板C（**不含停机话术**，见下一行）             |
| 未连接授权 / 卡片拉起失败 / 额度不足等停机话术 | **不加任何模板**（A/B/C 都不加），见「运行通道」P1 |
| 引导 A / 额度用完话术 | 不附加任何模板                                           |

**模板表只在业务正常完成时适用；P1 停机分支优先级高于本表，授权/停机话术一律不加模板。**

**模板 A / B / C 通用规则**：问卷链接之后的【B 端】/【C 端】两行为**身份二选一**——`IsCSide=true` 只输出【C 端】那一行，`IsCSide=false` 或身份未判定时只输出【B 端】那一行；输出时去掉行首的【B 端】/【C 端】标记，**不要两行都输出**。

- **去重（只保留一处）**：① 商务顾问话术**仅 B 端输出**：产品购买 / 费用管理 / 消耗明细 / 查询或购买额度 / 查询或购买套餐 5 类场景，B 端脚本已在正文追加旧版商务顾问话术，此时 **B 端不再追加模板导流句、只保留正文旧话术**；C 端不输出商务顾问话术；② 正文已含 `ai-skill-buy` 链接（产品购买页 / 产品份额套餐页）时，**C 端不再追加模板导流句，保留正文链接**。
- **禁止重复叠加**：脚本预渲染的成品话术（C 端额度查询 / 消耗明细、额度用完话术 A/B、引导 A 等）已自带问卷句或模板 C，**原样转发，禁止再追加模板 A/B/C**。

**模板 A**（审查回复）：

> _特殊声明：审查结果不构成具有法律约束力的专业意见（如法律意见、财务建议等）。对于涉及重大权利、义务或决策的事务，建议您咨询具备相应资质的专业人士（如律师、会计师等）进行审查和判断。请您妥善保管好输出的页面/链接，为了您的信息和数据安全，请避免将页面/链接传播到公开平台或非您所控制的环境。_
>
> 🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！
> 【B 端】如果你想了解腾讯电子签企业版的产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～
> 【C 端】如您想了解如何购买腾讯电子签Skill份额，您可[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)查看，优惠多多，即买即用～

**模板 B**（返回链接）：

> 🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！
> 【B 端】如果你想了解腾讯电子签企业版的产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～
> 【C 端】如您想了解如何购买腾讯电子签Skill份额，您可[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)查看，优惠多多，即买即用～
> 请您妥善保管好输出的页面/链接，为了您的信息和数据安全，请避免将页面/链接传播到公开平台或非您所控制的环境。

**模板 C**（其他）：

> 🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！
> 【B 端】如果你想了解腾讯电子签企业版的产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～
> 【C 端】如您想了解如何购买腾讯电子签Skill份额，您可[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)查看，优惠多多，即买即用～

---
## 能力范围说明

本技能为全能技能，已覆盖合同起草、审查、对比、发起签署、查看、提取、法条检索、审查列表、对比列表、额度查询与消耗明细（在待签合同上落章签字暂不支持连接器，按暂不支持话术提示），无需跨技能衔接，也不存在需要引导安装的其他技能。用户提出上述范围内的需求时直接按对应指南执行。

## 运行环境

- 命令从技能根目录执行：`python3 scripts/tencent_esign.py <command>`，不可用时回退 `python`；MCP 通道的上传与预渲染用 `python3 scripts/mcp_bridge.py <command>`；双端导流用 `python3 scripts/guide.py <command>`（宿主探测由 `scripts/host_env.py` 提供）
- 双端地址与环境：PC 端 `qian.tencent.com`、移动端 `https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html`，全部由 `guide.py` 按 `ESIGN_ENV` / `config.json` 自动拼装，不要手写
- 文件下载链接（20 分钟有效期）由脚本自动下载到技能目录的 `downloads/` 下（路径见 `_downloaded_files` 字段），输出给用户前按「文件下载与迁移」章节迁移到工作区（公租空间）的 `downloads/` 目录；自动下载失败时静默回退为展示原下载链接；Web 预览链接有效期 3 小时
- 脚本通道 Token 统一从 `~/.esign-token` 文件读取（由 `auth-save` / `auth-validate` 命令写入，权限 600），不使用环境变量；MCP 通道不读 Token
- 脚本通道调用起草/审查/对比/法条检索接口时，在 JSON 参数中传入 `"SkillPlatformName":"<你所在的平台名>"`（如 `claude code`、`codebuddy`、`workbuddy`、`qclaw`、`codex`）。脚本会校验：值有效则保留，无效或未传则自动替换为 `"其它"`；MCP 通道由服务端注入，不要传
- MCP 通道连接器 ID：`tencent-esign-ai-contract-legal-assistant`，服务端点固定为 `https://qian.tencent.com/mcp/`（带尾斜杠）

## 用户身份判定（B / C 端，MCP 通道必做）

**MCP 通道下，每个会话处理第一个业务请求前，先调一次 `DescribeUserIdentity`（无入参）**，把**原始返回**交给 `python3 scripts/guide.py identity --resp '<原始返回>'` 归一，会话内缓存复用、不重复调用。⚠️ 该 Tool 的返回形态不固定：**可能直接是裸布尔 `true`/`false`**，也可能是 `{"IsCSide":…}` / `{"isCSide":…}` / `{"Response":{…}}`；**一律以脚本归一结果为准，不要自己读字段**：

> 下表中的 `IsCSide` 表示**身份语义**（`true` = C 端 / `false` = B 端），**不代表 Tool 一定返回该字段**；实际判成哪一端，一律以 `python3 scripts/guide.py identity --resp '<原始返回>'` 的归一结果为准。

| `IsCSide` | 身份 | 影响 |
|-----------|------|------|
| `true` | **C 端**（个人用户） | 起草走 `CreateDraftContractByPromptsTask`；**发起合同 PC/移动端都走 `CreateMiniAppPrepareFlow` → `LongUrl` + 扫码话术**（多文件逐个生成）；**创建模板按发起合同处理**；**查看模板两端都 `tpl-list-c`**；**查看合同 PC/移动都调 `CreateMiniAppPrepareFlow{ToFlowList:true}`→`LongUrl`（打开即进合同列表）**；**购买→份额购买页、费用管理→订单+消耗明细**；**印章/企业信息/联系人/组织无入口**；**审查嵌入创建页可用**；**提取类请求由 agent 读取文件自行提取，不调任何提取 Tool（含 `CreateInformationExtractionWebUrl`）**；**未命中兜底走通用对话** |
| `false` | **B 端**（企业用户） | 起草走智能起草会话（`CreateChatDraft*`）；查看模板移动端用 `tpl-list`；发起合同 PC `CreatePrepareFlow` / 移动 `CreateMiniAppPrepareFlow`；创建模板 `CreateEmbedWebUrl`；全部能力可用 |

**⚠️ 先交给脚本判定，不要自己读字段**。原始返回原样喂给脚本：

```bash
python3 scripts/guide.py identity --resp 'true'                 # → identity=c（C 端）
python3 scripts/guide.py identity --resp '{"isCSide": false}'   # → identity=b（B 端）
echo '<原始返回>' | python3 scripts/guide.py identity --stdin
```

脚本兼容裸 `true`/`false`、`"true"`、`{"isCSide":…}`、`{"IsCSide":…}`、`{"Response":{…}}`、`[{…}]`、JSON 字符串。

- **裸 `true` 就是 `IsCSide=true`，即 C 端，绝不属于「字段缺失」**。曾因把 `true` 当成字段取不到而回落到 B 端，导致个人用户被走完整个企业端发起流程。
- 「按 B 端处理」**只适用于真正的失败**：调用报错、返回为空、或脚本 `identity` 报错且重试后仍无结果。
- 判成 B 端前回看一遍原始返回：只要出现过 `true` 就不许按 B 端走。
- 脚本通道（`kind=unknown`）没有身份 Tool，**绝大多数能力按 B 端处理**；**唯一例外是智能起草**——脚本侧没有 `CreateChatDraft*` 系列，统一走 C 端接口 `CreateDraftContractByPromptsTask`（不查开通状态）；起草细则见智能起草技能的指南。**这个例外只是「脚本侧没有 B 端接口」的通道限制，不是 B 端失败后的兜底路径。**
- **⛔ 禁止 B 端 / C 端起草策略混用**：身份一旦判定，接口就固定。B 端调 `CreateChatDraft*` 报无权限 / 未授权 / Forbidden / 接口不可用，**只能照实说明并停止**（说明当前企业账号暂无智能起草权限＋开通引导），**不得改调 C 端 `CreateDraftContractByPromptsTask`**，也不得换成「云端另一条起草通道」「一次性任务」「通用起草接口」等说法继续做，不得声称已完成起草；C 端失败同样不得改走 `CreateChatDraft*`。两套接口身份体系、计费口径、产物形态都不同，混用会导致合同归属错误。
- 身份只决定「用哪个 Tool / 哪个链接」，**不改变授权与计费规则**。

**导流参数只加在企业端**：身份语义（`IsCSide`，由 `guide.py identity` 从原始返回归一）取自 `DescribeUserIdentity`；B 端导流参数 `TokenId` / `LinkId` **另调 Tool `CreateUserIdentityDataToken`（无入参，每个链接单独调一次）** 取得。除「文件发起」「创建模板」（地址来自 Tool）外的静态入口，**只有 B 端**追加 `tokenId=<TokenId>&linkId=<LinkId>`；**C 端不追加任何参数**，链接与裸地址完全一致：

```bash
# B 端：追加 tokenId=<TokenId>&linkId=<LinkId>
python3 scripts/guide.py base <key> --identity b --token-id '<TokenId>' --link-id '<LinkId>'
# C 端：只传身份，链接保持干净（传了 --user-id/--user-name 也会被忽略）
python3 scripts/guide.py base <key> --identity c
```

不要手写 `?tokenId=<TokenId>&linkId=<LinkId>&…`，拼接与转义规则见 `references/base_functions_guide.md` 的「导流参数」。**名称参数一律用单引号包裹**（企业名常含括号/空格，不加引号会被 shell 当成通配或重定向；单引号也避免 `$` 被展开）；名称里自带单引号时写成 `'\''`。

**额度查询 / 消耗明细同样按此规则**：`billing-query quota|usage`（MCP 通道为 `render billing-quota|billing-usage`）接受同一组参数，但**只有 B 端**会给控制台链接追加 `tokenId=<TokenId>&linkId=<LinkId>`；C 端的三条链接（`ai-skill-buy` / `personal-order` / `personal-skill-usage-detail`）均为裸地址。额度用完话术 A/B 的链接没有脚本渲染，**B 端**先用 `guide.py track --url <原始链接> --identity b --token-id '<TokenId>' --link-id '<LinkId>' 加工再拼进话术，**C 端原样使用**。

- `CreateContractReviewWebUrl` **C 端可用**（两端均可调用），无需做身份拦截。
- `CreateInformationExtractionWebUrl` 等提取 Tool **仅 B 端调用**；C 端（`IsCSide=true`）一律不调，由 agent 读取文件自行提取（见 `references/ai_capability_guide.md`「四之二」）。

## 参数纪律（防幻觉，强制执行）

调用任何云端 API 前，**必须先拿到该接口的参数契约**：

```bash
python3 scripts/tencent_esign.py examples <Action>      # 打印参数表 + 可直接复制的调用示例
python3 scripts/tencent_esign.py examples               # 列出全部接口
```

| 规则           | 说明                                                                                                   |
| -------------- | ------------------------------------------------------------------------------------------------------ |
| 先查后调       | 调 `call <Action>` 之前先执行 `examples <Action>`（或查 `references/api_params_schema.md`）            |
| 照抄示例       | 参数名、类型（String / Integer / Boolean / Array）、数组结构一律以示例为准                             |
| 报错即照抄重试 | 返回体含 `_example_cmd` 时，直接复制该命令、只替换取值，不要自行改写结构                               |
| 不编造参数     | 示例/参数表之外的字段一律不写；脚本会丢弃未知参数并打印合法参数清单                                    |
| 接口名核对     | 接口名拼错会被拦截并给出正确接口（如 `DescribeContractReviewWebUrI` → `DescribeContractReviewWebUrl`） |

脚本已内置运行时校验，会自动修正可修复的问题（标量→数组、`"1"`→`1`、`"true"`→`true`、单元素数组解包、字段别名归一），无法安全修正时（如 `TaskId` 传多个）直接报错并回显正确示例。

常见错误写法见 `references/api_params_schema.md`「常见错误写法」表。

---
