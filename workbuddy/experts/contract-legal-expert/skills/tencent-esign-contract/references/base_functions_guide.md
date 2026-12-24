# 基础功能引导（双端 14 项）

本文档为电子签**基础功能**的导航与话术指南，由 SKILL.md 路由表引用。AI 能力（起草/审查/对比/提取）的开通与额度话术见 `ai_capability_guide.md`。

> **话术为产品定稿文本，逐字输出，禁止改写、增删、加 emoji 或加编号。** 唯一可变部分是 `{link}` 位置（替换为 Markdown 超链接）。
> 所有 URL 由 `scripts/guide.py` 拼装，**禁止手写域名**。

## 一、先判定宿主端与环境

```bash
python3 scripts/guide.py list      # 同时输出宿主探测结果与全部可用链接
```

判定口径（详见 `scripts/host_env.py`）：任一命中即 **PC 端**，否则有平台标识即 **移动端**。

| 判定字段 | 命中值 |
|----------|--------|
| `CLIENT_INFO_PLUGIN_NAME` | `workbuddy-desktop` |
| `CODEBUDDY_HOST` | `workbuddy-desktop` |
| `WORKBUDDY_IS_PACKAGED` | `1` / `true` / `yes` |
| `WORKBUDDY_APP_PATH` | 非空 |

- **PC 端**：`https://qian.tencent.com{path}`
- **移动端**：`https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path={path}`
- 探测不到（`kind=unknown`）时按 **PC 端** 处理，并在回复中附一句「如您当前在手机端，可告知我改用移动端入口」。
- 环境由 `ESIGN_ENV` 或 `scripts/config.json` 的 `baseUrl` 判定，`guide.py` 自动处理；文中域名为**当前环境形态**，无需手工切换。

### 导流参数（仅企业端静态链接追加）

**只有 B 端（企业）的静态链接追加导流参数；C 端（个人）的链接保持完全干净，不加任何参数。**

| 身份 | 追加参数 | 字段来源 |
|------|----------|----------|
| B 端（`IsCSide=false`） | `tokenId=<TokenId>&linkId=<LinkId>` | `TokenId` / `LinkId`（来自 `CreateUserIdentityDataToken`） |
| C 端（`IsCSide=true`） | **不追加任何参数**（含 `source` 也不加） | — |

- C 端链接必须与裸地址完全一致，例如 `https://qian.tencent.com/console/template-mgr`，不能出现 `?tokenId=<TokenId>&linkId=<LinkId>`、`userId`、`userName`。
- B 端 `tokenId` 与 `linkId` 成对出现：**先调 Tool `CreateUserIdentityDataToken`（无入参）同时取到两者**；取不到就整条链接不加任何参数（裸链接），不要编值、不要回退旧 `source=agent` 口径。
- **例外（四个维度都不加参数）**：`verify_sign`（合同验签）、`company_register`（企业注册）、`help_center`（帮助中心）是公开页，**PC/移动 × B/C 一律不带任何导流参数**，链接与裸地址完全一致。
- **PC 端**：接在路径后面（无 `?` 用 `?`，已有 `?` 用 `&`），每个值独立 percent-encode。
- **移动端**：接在 `path` **内部**（即小程序页自己的 query），再由外层整体百分号编码；C 端没有内层 query，`path` 就是纯路径。
- **参数值一律 percent-encode**：`tokenId` / `linkId` 由服务端生成（通常为 ASCII ID），拼装仍统一走编码逻辑，避免值中含 `&` / `=` / 中文时破坏 query 结构；移动端外层 `path` 内同样不出现未转义字符。
- 示例：

```text
PC  · B：https://qian.tencent.com/console/org-mgr/organization?tokenId=<TokenId>&linkId=<LinkId>
PC  · C：https://qian.tencent.com/console/org-mgr/organization
移动 · B：https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/stuff-management/stuff-list%3FtokenId%3D<TokenId>%26linkId%3D<LinkId>
移动 · C：https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/stuff-management/stuff-list
```

- **不要手工拼**：一律由 `guide.py` 生成。两条 MCP 来源的能力（`prepare_flow` / `create_template`）地址由服务端返回，**两端都**不追加这些参数。

## 二、话术与链接总表

统一命令形态：

```bash
python3 scripts/guide.py base <key> [--format desktop|mobile] [--identity b|c] \
    [--token-id '<TokenId>' --link-id '<LinkId>'

# B 端：带 tokenId / linkId 导流参数
python3 scripts/guide.py base org_mgr --identity b --token-id '<TokenId>' --link-id '<LinkId>'
# C 端：只给身份，不带任何标识参数（链接保持干净）
python3 scripts/guide.py base view_template --identity c
```

`--format` / `--env` 省略时自动探测；`--identity` 取自 `DescribeUserIdentity`（`isCSide` 为 `true` → `c`，否则 `b`），`--token-id` / `--link-id` 取自 Tool `CreateUserIdentityDataToken`（无入参，每个链接单独调一次）。`--identity` 决定「查看模板」的移动端地址：B 端 `/pages/mvp-template/tpl-list`、C 端 `/pages/mvp-template/tpl-list-c`。**导流参数只给 B 端加**（`tokenId=<TokenId>&linkId=<LinkId>`），C 端不加任何参数，传了 `--user-id` / `--user-name` 也会被忽略。

| # | key | 功能 | PC 端地址 | 移动端地址 |
|---|-----|------|-----------|------------|
| 1 | `prepare_flow` | 文件发起合同 | **MCP `CreatePrepareFlow`（必填 `FlowName`）→ `Url`** | **MCP `CreateMiniAppPrepareFlow`→ `LongUrl`**；**C 端两端都走这条** |
| 2 | `create_template` | 创建模板 | **MCP `CreateEmbedWebUrl`（`EmbedType=CREATE_TEMPLATE`）→ `WebUrl`** | 上传拿 `ResourceId`，拼小程序创建页（`path` 整体 percent-encode）；**C 端按发起合同处理** |
| 3 | `view_contract` | 查看合同 | `/console/contract-mgr` | B 端 `/pages/home/home-list`；**C 端调 `CreateMiniAppPrepareFlow{ToFlowList:true}`→`LongUrl`** |
| 4 | `view_template` | 查看模板 | `/console/template-mgr` | B 端 `/pages/mvp-template/tpl-list`；**C 端 `tpl-list-c`** |
| 5 | `seal_mgr` | 印章管理 | `/console/seal-mgr` | `/pages/seal-management/seal-list` ；**C 端无入口** |
| 6 | `company_info` | 查看企业信息 | `/console/company-settings/company-center` | `/pages/home/home-index` ；**C 端无入口** |
| 7 | `contact_mgr` | 联系人管理 | `/console/contact-mgr/organization` | `/pages/extra/contact-list` ；**C 端无入口** |
| 8 | `org_mgr` | 组织管理 | `/console/org-mgr/organization` | `/pages/stuff-management/stuff-list` ；**C 端无入口** |
| 9 | `buy` | 产品购买 | **MCP `DescribeBillingWebUrl {VERSION_BUY}` → `FeeWebUrl`** | 小程序 `counting-index`；**C 端跳产品份额套餐页** |
| 10 | `billing` | 费用管理 | `/console/count-mgr` | 回落企业工作台；**C 端给订单明细 + 消耗明细** |
| 11 | `workspace` | 其他需求（**未命中兜底**） | `/console/workspace-home` | `/pages/home/home-index`；**C 端走通用对话，不给链接** |
| 12 | `verify_sign` | 合同验签 | `/verifySign` | `/verifySign`（与 PC 相同）；**移动端同 PC 链接**；**四个维度都不加导流参数** |
| 13 | `help_center` | 问题答疑 | `/document/helpCenter/` | `/document/helpCenter/`（与 PC 相同）；**移动端同 PC 链接**；**四个维度都不加导流参数** |
| 14 | `company_register` | 企业注册 | `/console/company-register` | `/pages/enterprise/register/choose-auth`；**移动端同 PC 链接**；**四个维度都不加导流参数** |

## 三、话术原文

> 以下 §6 查看企业信息 / §7 联系人管理 / §8 组织管理 / §11 其他非上述基础功能的需求 / §12 合同验签 / §13 问题答疑 / §14 企业注册 为单句定稿话术：输出该句后按 `references/common_guide.md`「结尾模板」附**模板 B**（问卷链接 → B/C 端导流句 → 妥善保管提醒，B/C 导流句按身份二选一）；停机/兜底话术不附模板。

### 1 文件发起合同

先上传拿 `ResourceId`；**非 PDF 一律先转 PDF**（`CreateFileConvertTask` → 轮询 `DescribeFileConvertTask`，用转换后的 `ResourceId`；转换接口支持任意非 PDF 格式，不要让用户自己转），再调 Tool 拿地址，最后渲染话术：

```bash
# B 端 · PC：CreatePrepareFlow {FlowName, ResourceId, ResourceType:2} → 取 Url（3 小时有效）
# B 端 · 移动：CreateMiniAppPrepareFlow {ResourceId, ResourceType:2, FlowName} → 取 LongUrl（90 天）
python3 scripts/guide.py prepare --url <Url|LongUrl>
# C 端（个人）：PC 与移动端统一调 CreateMiniAppPrepareFlow → LongUrl，话术需带合同文件名
python3 scripts/guide.py prepare --identity c --name '张三-劳动合同' --url <LongUrl>
```

> **C 端（个人）走小程序签署链接**：PC 端也调 `CreateMiniAppPrepareFlow`，
> 拿到 `LongUrl` 后按扫码话术输出，**不给控制台链接、不加企业权限提示**。

入参要点：`FlowName` 必填（取文件名去扩展名），`ResourceType` 文件传 `2`，可选签署人/抄送人**只在用户明确要求时传**。
**多文件（≥2）分流：不分端、不分身份，一律逐个文件各调一次接口**（不调 `CreatePrepareFlowGroup`）：

| 场景 | 做法 | 话术命令 |
|------|------|----------|
| **PC + B 端** | 每份各调一次 `CreatePrepareFlow`（`FlowName` 必填），拿 N 个 `Url` | `guide.py prepare --multi --count N --url <U1> --url <U2> …` |
| **移动 + B 端** | 每份各调一次 `CreateMiniAppPrepareFlow`，拿 N 个 `LongUrl` | `guide.py prepare --multi --count N --url <U1> --url <U2> …` |
| **PC + C / 移动 + C** | 每份各调一次 `CreateMiniAppPrepareFlow`，拿 N 个 `LongUrl`，逐条列出扫码话术 | `guide.py prepare --multi --count N --name <名> --url <U1> --url <U2> …` |

逐个链接话术（`--multi`）：

```
已为您拉起 {count} 份合同文件的发起流程，请分别前往以下链接查看并继续：
{links}
```

B 端单文件话术（`guide.py prepare --url <Url|LongUrl>`）：

```
已为您拉起当前合同文件的发起流程，您可前往{link}查看并继续后续流程。
```

> 单文件仍走原单文件话术，**不要**为单个文件套用多文件汇总话术。

**按身份分流**（`DescribeUserIdentity.IsCSide`）：

| 身份 | 做法 |
|------|------|
| B 端（`false`） | PC 调 `CreatePrepareFlow` 取 `Url`；移动端调 `CreateMiniAppPrepareFlow` 取 `LongUrl` |
| C 端（`true`） | **PC 与移动端都调 `CreateMiniAppPrepareFlow`** 取 `LongUrl`；不调 `CreatePrepareFlow` / `CreatePrepareFlowGroup`，不给控制台地址 |

C 端话术（`guide.py prepare --identity c --name <文件名> --url <LongUrl>` 自动输出，**不带权限提示**）：

```
已为您生成「{name}」的发起签署链接，您可{link}，扫码进入腾讯电子签，查看合同并继续进行丝滑的合同发起和签署流程～😊
```

C 端多文件（`--multi --identity c`，**逐份生成，不要让用户先选一份**）：

```
已为您生成 {count} 份合同文件的发起签署链接，请分别点击查看并继续：
1. 「<文件名1>」：已为您生成发起签署链接，您可[点击链接](<LongUrl1>)，扫码进入腾讯电子签，查看合同并继续签署流程～😊
2. 「<文件名2>」：…
```

- **`--group` 已下线**：任何身份传 `--group` 都直接报错（退出码 2），多文件一律用 `--multi` 逐个传 `--url`（PC-B 与移动-B、C 端同一口径）。
- **链接不齐不得当成功**：少一份或空链接都会让命令返回非 0，话术降级为「已为您生成 K 份（共 N 份，M 份暂未生成）…其余 M 份请稍后重试」；全部缺失时只输出「签署链接生成失败（共 N 份），请稍后重试。」，**不给任何链接**。
- 该话术**不追加** `PERM_FULL` 权限提示（个人版无企业管理员概念）。

### 2 创建模板

```bash
# PC 端：CreateEmbedWebUrl {EmbedType:"CREATE_TEMPLATE", BusinessId:<文件 ResourceId>} → WebUrl（3 小时有效）
python3 scripts/guide.py template --url <WebUrl>
# 移动端：先上传拿 ResourceId，再拼小程序创建页
python3 scripts/guide.py template --resource-id <ResourceId>
```

`BusinessId` 只对 PDF 生效：**任何非 PDF 文件都先转 PDF**（`CreateFileConvertTask` → `DescribeFileConvertTask`），再用转换后的 `ResourceId` 作 `BusinessId`。

**C 端（个人）无模板能力，按发起合同处理**：`IsCSide=true` 时，创建模板的请求走「文件发起合同」的 C 端流程——上传 → 调 `CreateMiniAppPrepareFlow` → 输出发起签署扫码话术，**不调 `CreateEmbedWebUrl`、不拼模板创建页**：

```bash
python3 scripts/guide.py template --identity c --name '<文件名>' --url <LongUrl>
```

```
已为您生成「{name}」的发起签署链接，您可{link}，扫码进入腾讯电子签，查看合同并继续进行丝滑的合同发起和签署流程～😊
```

> 这是**当前 C 端的既定行为**，不是「C 端能做模板」。如果后续 C 端要正式支持模板，需另立需求。

```
收到，模板文件已为您上传至当前企业的创建页。您可前往{link}查看并继续创建。
```

+ `PERM_FULL`

> 移动端拼出的地址里 `path` 是**整体 percent-encode** 的：`https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=%2Fpages%2Fmvp-template%2Fedit-info%3FresourceId%3Dxxx%26mode%3Dcreate%26tplFile%3D%26forChoose%3Dfalse`，其中 `resourceId` 来自本次上传。**不要手写未编码的 `path=...?a=1&b=2`**——外层解析会把 `&` 当成参数分隔符，小程序的 `mode=create` 等内层参数会全部丢失。

### 3 查看合同

**B 端**：静态入口（PC `/console/contract-mgr`、移动 `pages/home/home-list`）+ 导流参数。

**C 端（个人）**：PC 与移动端都调 `CreateMiniAppPrepareFlow` 并传 **`ToFlowList: true`**，取返回的 `LongUrl`（该模式下**不用传** `ResourceId` / `ResourceType` / `FlowName`）：

```bash
# 1) 个人端查看合同：只传 ToFlowList
# CreateMiniAppPrepareFlow {"ToFlowList": true} → 取 LongUrl
# 2) 再把 LongUrl 交给 guide.py 渲染话术
python3 scripts/guide.py base view_contract --identity c --url '<LongUrl>'
```

```
您可{link}，扫码进入腾讯电子签，查看您历史发起签署的全部合同～
```

- 拿不到 `LongUrl` 时脚本返回 `_missing_url=true` 且不给链接，**不要退回静态列表页、不要编造地址**，让调用方重试。



**入口话术**（只问"在哪看"时用）：

```
您可前往{link}查看和管理您的合同。
```

+ `PERM_FULL`

**清单模式**（"有哪些合同""列一下我的合同"）：**三步，一步不能少**——① 调 `DescribeSearchOrganizationConsoleFlows`（`{"Offset":0,"Limit":10}`，**默认 10 条**）；② **必须执行** `mcp_bridge.py render flow-list --url <入口链接> --limit 10`；③ 原样输出 `_list_md`（固定 4 列：合同名称 / 签署状态 / 发起时间 / 合同详情；签署状态由 `ShowStatus` 映射中文，未收录的值原样展示）+ `_links_output`。合同详情列缺失时按 `_missing_detail_flow_ids` 逐条调 `CreateEmbedWebUrl`（`EmbedType=PREVIEW_FLOW_DETAIL`、`BusinessId=<FlowId>`）后以 `--detail-urls` 重渲染；取不到就展示 `-`，不要编造链接。

> ⛔ 禁止跳过 ② 自己拼表格：Tool 只返回 `flows` 原始数组，自己拼会丢「共 N 份 / 展示第 X–Y 条」「还有更多，回复查看更多」这类分页提示，状态码也不会翻译，入口话术更不是定稿文本。

### 4 查看模板

**B 端**：静态入口（PC `/console/template-mgr`、移动 `mvp-template/tpl-list`）+ 导流参数。

**C 端（个人）**：PC 与移动端都跳小程序 **`tpl-list-c`**（个人版模板列表，**不带任何导流参数**）：

```bash
python3 scripts/guide.py base view_template --identity c
```

```
您可前往{link}查看和管理您的合同模板。
```



**入口话术**：

```
您可前往{link}查看和管理您的合同模板。
```

+ `PERM_FULL`

**清单模式**（"有哪些模板""列一下模板"）：**三步，一步不能少**——① 调 `DescribeFlowTemplates`（`{"Offset":0,"Limit":10,"ContentType":1,"WithPreviewUrl":true}`，**默认 10 条，必须带 `WithPreviewUrl=true`**）；② **必须执行** `mcp_bridge.py render template-list --url <入口链接> --limit 10`；③ 原样输出 `_list_md`（固定 3 列：模板名称 / 创建时间 / 模板预览）+ `_links_output`。模板预览列取 `PreviewUrl`，取不到就展示 `-`，不要编造链接。

> ⛔ 禁止跳过 ② 自己拼表格：会丢分页提示与定稿入口话术。

### 5 印章管理

```
您可前往{link}创建或管理印章。
```

+ `PERM_FULL`

**C 端（个人）**：没有该入口，输出「该功能入口暂未对个人账号开放。」并停止，不给任何链接。


### 6 查看企业信息

```
您可前往{link}查看企业信息。
```

+ `PERM_NONE`

**C 端（个人）**：没有该入口，输出「该功能入口暂未对个人账号开放。」并停止，不给任何链接。


### 7 联系人管理

```
您可前往{link}查看和管理联系人。
```

+ `PERM_NONE`

**C 端（个人）**：没有该入口，输出「该功能入口暂未对个人账号开放。」并停止，不给任何链接。


### 8 组织管理

```
您可前往{link}查看组织架构和成员。
```

+ `PERM_NONE`

**C 端（个人）**：没有该入口，输出「该功能入口暂未对个人账号开放。」并停止，不给任何链接。


### 9 产品购买

> **末尾固定追加商务顾问话术（仅 B 端）**（`guide.py base buy` 已自动附加，原样转发勿重复；C 端不追加）：
>
> 如果你想了解更多产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～

**B 端 · PC**：调 `DescribeBillingWebUrl {LinkType: VERSION_BUY}` 取 `FeeWebUrl`（嵌入页）

```bash
python3 scripts/guide.py base buy --url <FeeWebUrl>
```

```
您可前往{link}选购产品版本、合同份数以及增值服务。
```

+ `PERM_NONE`

**B 端 · 移动端**：小程序购买页（静态，`/pages/counting/counting-index`）

```bash
python3 scripts/guide.py base buy --format mobile
```

**C 端（个人）**：产品份额套餐页（静态，**不带任何导流参数**）

```bash
python3 scripts/guide.py base buy --identity c
```

```
您可前往{link}选购产品份额套餐。
```

### 10 费用管理

> **末尾固定追加商务顾问话术（仅 B 端）**（`guide.py base billing` 已自动附加，原样转发勿重复；C 端不追加）：
>
> 如果你想了解更多产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～

```
您可前往{link}查看订单和消耗明细。
```

+ `PERM_SHORT`

移动端不提供该页面，改用：

```
费用管理功能暂仅在电脑端提供，您可前往{link}，或使用电脑端登录腾讯电子签查看订单和消耗明细。
```

+ `PERM_SHORT`，`{link}` 指向**企业工作台**移动端地址

> **AI 套餐（审查 / 对比 / 提取）额度耗尽或用户要买套餐时**（**仅 B 端**在末尾追加商务顾问话术，`guide.py ai` 已自动附加；C 端不追加）：B 端先调 `DescribeFlowAIBills` 出额度话术、再给 `FeeWebUrl` 套餐购买页；C 端调 `DescribeAISkillBillInfo` 后给 `ai-skill-buy` 份额页。两端都应同时给出本节费用管理入口，便于核对订单与消耗。

**C 端（个人）**：给订单明细 + 消耗明细两条链接（静态，**不带任何导流参数**）

```bash
python3 scripts/guide.py base billing --identity c
```

```
您可前往{link1}查看订单明细，或前往{link2}查看消耗明细。
```

### 11 其他非上述基础功能的需求

**触发条件**：用户需求**不属于**本节 §1–§14 的任何一项、也**不属于** AI 能力（起草 / 审查 / 对比 / 提取 / 法条检索 / 额度查询 / 消耗明细 / 审查列表 / 对比列表）时，一律走这里。

```bash
python3 scripts/guide.py base workspace
```

```
您可前往{link}，根据产品页面及导航栏的指引，查找对应功能。
```

+ `PERM_NONE`

**C 端（个人）**：**走通用对话**——不调 `guide.py base workspace`、不给工作台链接、不编任何地址。

| 维度 | 链接 |
|------|------|
| PC · B 端 | `https://qian.tencent.com/console/workspace-home` |
| PC · C 端 | 同上 |
| 移动 · B 端 | `https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/home/home-index` |
| 移动 · C 端 | 同上 |

- **B 端**两种宿主端话术与地址完全一致；**C 端不适用本节**（走通用对话）。
- **只输出这段定稿话术（其后附模板 B 固定结尾）**：不追加功能说明、不追加追问、不补充使用建议。
- **禁止**：用模型自身知识描述产品能力；**禁止**输出本技能未登记的链接（`docs.qq.com`、官网深链等）。拿不到确定入口时就只给工作台。

> 与 §13「问题答疑」的区别：问**怎么用 / 教程 / 客服 / 常见问题** → §13（`help_center`）；问**某个具体功能在哪、或要做一件本技能没覆盖的事** → 本节（`workspace`）。

### 12 合同验签

```
您可前往{link}，上传已签署完成的合同文件，验证签名状态。
```

+ `PERM_NONE`

> 四个维度（PC/移动 × B/C）都**不加**导流参数。

### 13 问题答疑

```
您可前往{link}，查看常见问题与产品使用指引。
```

+ `PERM_NONE`

> 四个维度（PC/移动 × B/C）都**不加**导流参数。

### 14 企业注册

**固定话术（逐字输出，不得增删；其后按「结尾模板」附模板 B）**：

```
您可前往{link}，注册您的企业账号，解锁企业版能力。
```

+ `PERM_NONE`

> 四个维度（PC/移动 × B/C）都**不加**导流参数。

**补充指引（按需，动态获取，不写死）**：

固定话术之后可以补 3–5 条注册/认证要点，但要**每次现查**：

- 具备联网/检索能力时 → 读取腾讯电子签产品文档 `https://qian.tencent.com/document/91155`（企业认证），把流程概括成要点后再输出；
- 没有联网能力、或文档读取失败 → **只输出固定话术**，末尾补一句「具体流程与所需材料以页面指引为准」，**不要凭记忆编造步骤或材料清单**。

**意图边界**：用户问「怎么注册 / 怎么拥有企业账号 / 企业认证怎么办」→ 本项；用户问「我们公司叫什么 / 看已认证的企业信息」→ 第 6 项 `company_info`。

## 四、MCP Tool 现状

| 能力 | MCP Tool | 状态 |
|------|----------|------|
| 文件发起合同（单文件 · PC） | `CreatePrepareFlow` | 已可用（`FlowName` 必填，链接 3 小时）；**C 端改调 `CreateMiniAppPrepareFlow` → `LongUrl`** |
| 文件发起合同（单文件 · 移动端） | `CreateMiniAppPrepareFlow` | 已可用（发起模式下 `ResourceId`/`ResourceType`/`FlowName` 必填，`ToFlowList=true` 查看合同模式无需传；链接 90 天）；**C 端同左** |
| 文件发起合同（**多文件**） | 逐个 `CreatePrepareFlow`（PC-B）/ `CreateMiniAppPrepareFlow`（移动-B、C 端） | 已可用（N 份各调一次，N 个链接 + `--multi` 汇总；`CreatePrepareFlowGroup` 不再使用）；**C 端（PC/移动）都逐个生成 `LongUrl`** |
| 创建模板（PC） | `CreateEmbedWebUrl`（`EmbedType=CREATE_TEMPLATE`） | 已可用（链接 3 小时有效）；**C 端不调本接口，按发起合同处理**（`CreateMiniAppPrepareFlow` → `LongUrl`） |
| 创建模板（移动端） | 无需 Tool | 上传后自行拼地址（`guide.py template --resource-id`）；**C 端按发起合同处理** |
| 查看合同清单 | `DescribeSearchOrganizationConsoleFlows` | 已可用（`render flow-list`） |
| 查看模板清单 | `DescribeFlowTemplates` | 已可用（`render template-list`） |
| 3-14 项（除上述） | 无需 Tool | 静态地址，`guide.py` 直接拼装 |

Tool 缺失时的降级顺序：

1. 已连接 MCP 且 Tool 存在 → 调 Tool；
2. **未连接 MCP（WorkBuddy 的 `kind=desktop` / `cloud-mobile`）→ 按「运行通道」触发连接器卡片并输出定稿授权话术，然后停止，不得退回脚本通道、不得索要 SIGN-TOKEN**；
3. `kind=unknown`（非 WorkBuddy）且 Tool 缺失 → 脚本通道 `call <Action>`（需 SIGN-TOKEN）；
4. 两者都不可用 → `guide.py base workspace` 输出工作台引导，并说明「该功能当前无法直接拉起，可在工作台内手动操作」。

> ⛔ 该降级只覆盖「Tool 不存在 / 未连接」，**不覆盖接口已调用但返回无权限（未授权 / Forbidden）的情况**：此时按 §五 的权限提示片段如实说明并停止，**禁止因为无权限就改调身份或能力不同的另一个接口**（典型错误：B 端智能起草报无权限 → 改调 C 端 `CreateDraftContractByPromptsTask`）。

## 五、权限提示固定片段

| 代号 | 文本 | 适用 |
|------|------|------|
| `PERM_FULL` | 如相关页面展示您暂无相关操作权限，您可根据产品页面的指引，联系企业管理员或内有权限的人员为您授权，经授权后您可重新执行对应操作。 | 1/2/3/4/5 |
| `PERM_SHORT` | 如相关页面展示您暂无相关操作权限，您可根据产品页面的指引，联系企业管理员或内有权限的人员为您授权。 | 10 |
| `PERM_NONE` | 无 | 6/7/8/9/11/12/13 |

`PERM_FULL` 与 `PERM_SHORT` 独立成段（前面空一行），不与其他内容挤在同一段。

**⛔ 权限类报错只做提示，不换接口**：B 端 `CreateChatDraft*` 报无权限时不得改调 C 端 `CreateDraftContractByPromptsTask`，C 端失败也不得改走 `CreateChatDraft*`——两套接口身份体系、计费口径、产物形态都不同，混用会导致合同归属错误。

## 六、执行纪律

1. **只输出话术，不解释能力**：用户问「在哪看合同」时直接给第 3 条话术，不要先介绍产品。
2. **一个意图只给一个入口**：命中哪条就只输出哪条，不要一次性列出全部 14 个入口。
3. **不要追问身份**：身份以 `DescribeUserIdentity.IsCSide` 为准；拿不到时用 B 端地址（企业版覆盖更多场景）。
4. **不要重复贴链接**：话术里的链接就是唯一入口，不要再附第二条。
5. **基础功能不消耗额度**，不需要 `auth-check` 之外的前置步骤；脚本通道下若无 Token，直接给静态链接话术（链接本身不依赖 Token）；**WorkBuddy 未连接连接器时不输出静态入口**，只给授权话术。
6. 用户要求「操作截图」或「页面里怎么看」时，话术之后可追加一句操作路径说明，但不得改写话术本身。
