# 腾讯电子签 — 消耗与额度指南

本文档为额度查询、消耗明细相关操作指南（各技能共用同一份）。额度/消耗明细查询是所有技能都内置的基础能力；文中涉及「合同起草 / 审查 / 对比 / 法条检索」的额度用完话术，**只在当前技能实际执行该业务时使用**，不代表当前技能具备这些业务能力——技能范围以各自 SKILL.md 的「范围边界」为准。执行额度查询、消耗明细、额度用完话术时阅读本文档。

## 商务顾问引导话术（购买 / 费用 / 额度类专用）

> **适用范围**：**仅 B 端（企业）身份**，只在「产品购买 / 费用管理 / 消耗明细 / 查询或购买额度 / 查询或购买套餐」这 5 类功能追加；**C 端不追加商务顾问话术**。审查、对比、起草、提取、法条检索、查看合同等**其他能力一律不加**。

- **位置**：正文（含权限提示）之后、问卷链接（模板 C）**之前**。
- **只加一次**：一次回复输出多段额度话术时（B 端不传 `ServiceTag` 会出审查 / 对比 / 提取三段），只在**整个回复末尾**加一次，不要每段各加一遍。
- **脚本已自动附加（仅 B 端）**：B 端额度查询、消耗明细、额度用完、套餐购买、产品购买、费用管理的成品话术末尾已带这句话，**原样转发即可，不要再手动补**；C 端不输出商务顾问话术。额度用完话术若由模型手动拼接，同样拼在问卷链接之前（仅 B 端）。
- 话术原文：

> 如果你想了解更多产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～

## 按身份分流：额度查询 / 消耗明细

> ⛔ **两条路径不同，不要合并**：**额度查询** B 端调 `DescribeFlowAIBills`、C 端调 `DescribeAISkillBillInfo`，两端都出四场景话术；**消耗明细** B 端**不查 Tool**，直接给费用管理入口。

| 身份 | 做法 |
|------|------|
| **C 端**（`IsCSide=true`，个人） | 调 `DescribeAISkillBillInfo`，按四场景输出话术 |
| **B 端**（`IsCSide=false`，企业） | **额度查询**：调 `DescribeFlowAIBills`，按四场景输出话术（赠送额度 ← `AiReviewOpenBill.AvailableCount`，订单额度 ← `AiReviewOrgBill.AvailableCount`）；**消耗明细**：不查 Tool，给费用管理入口 |

### 额度查询 · B 端

先调 `DescribeFlowAIBills`，把返回用 `--resp` 交给脚本渲染四场景。**查多个能力必须分别调用**（返回对象名恒为 `AiReviewOpenBill` / `AiReviewOrgBill`，与 `ServiceTag` 无关，一次调用无法拆三能力）：

```bash
# PC 端
python3 scripts/tencent_esign.py billing-query quota --identity b --format desktop \
    --resp '<DescribeFlowAIBills 的返回>' \
    --token-id '<TokenId>' --link-id '<LinkId>' \
    --buy-review '<FeeWebUrl>'
# 移动端：--format mobile
```

- 份数**只能来自** `AiReviewOpenBill.AvailableCount` / `AiReviewOrgBill.AvailableCount`，禁止自己填数字。
- 套餐购买页取 `DescribeBillingWebUrl` 的 `FeeWebUrl`，按能力传给 `--buy-review` / `--buy-compare` / `--buy-extraction`。
- ⛔ **不传 `--resp` 会退回费用管理入口**——只输出一条「您可前往…查看订单和消耗明细。」，没有额度数字，属于错误输出。
- **要多个能力必须分别调用**：`DescribeFlowAIBills` 的返回对象名恒为 `AiReviewOpenBill` / `AiReviewOrgBill`，**与 `ServiceTag` 无关**，一次调用无法拆出三个能力。查审查+对比+提取时，必须以三个 `ServiceTag` 各调一次，再组装成 `{"review": 返回1, "compare": 返回2, "extraction": 返回3}` 用 `--resp` 传入。
- 只查一个能力时，用 `--cap review|compare|extraction` 标注该返回属于哪个能力；**不传 `--cap` 会默认按「智能审查」渲染**，能力标签会错。
- `AiActivity618Bill`（活动赠送）忽略。

### 消耗明细 · B 端

**不查任何额度 Tool**，直接给费用管理入口（**逐字输出**）：

```bash
# PC 端
python3 scripts/tencent_esign.py billing-query usage --identity b --format desktop \
    --token-id '<TokenId>' --link-id '<LinkId>'
# 移动端：--format mobile
```

```text
您可前往{link}查看订单和消耗明细。
```

| 宿主端 | `{link}` |
|--------|----------|
| PC | `[费用管理页](https://qian.tencent.com/console/count-mgr?tokenId=<TokenId>&linkId=<LinkId>)` |
| 移动端 | `[腾讯电子签首页](https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/home/home-index%3FtokenId%3D<TokenId>%26linkId%3D<LinkId>)` |

- 判身份先跑 `python3 scripts/guide.py identity --resp '<原始返回>'`，**不要把裸 `true` 当字段缺失**。
- 身份**未判定**（拿不到 `c` / `b`）时脚本会直接报错，**不要自己猜**，先补判身份。
- **AI 套餐（审查 / 对比 / 提取）两端都能买**：
  - B 端：先调 `DescribeFlowAIBills` 出额度话术，再调 `DescribeBillingWebUrl{TagForAI*}` 取 `FeeWebUrl` 作为套餐购买页；
  - C 端：调 `DescribeAISkillBillInfo` 出额度话术，购买落地是 `ai-skill-buy`（Skill 份额页，裸链接）。
- 「额度用完话术 A / B」按身份二分：C 端 A-1 用 `ai-skill-buy`，B 端 A-2 用企业版套餐购买页 + 费用管理页，**B 端禁止出现 `ai-skill-buy`**（详见文末「额度用完话术」A-1 / A-2）。

## 导流参数（仅企业端追加）

本文档中所有 `qian.tencent.com/console/...` 链接，**只有 B 端（企业）会追加导流参数**；C 端（个人）的链接保持干净，不带任何参数。

| 身份 | 追加参数 |
|------|----------|
| B 端（`IsCSide=false`） | `tokenId=<TokenId>&linkId=<LinkId>` |
| C 端（`IsCSide=true`） | **不追加任何参数**（含 `source` 也不加） |

- B 端 `tokenId` 与 `linkId` 成对出现：**先调 Tool `CreateUserIdentityDataToken`（无入参）同时取到两者**；取不到就整条链接不加任何参数（裸链接），不要编值、不要回退旧 `source=agent` 口径。
- **参数值一律 percent-encode**：`tokenId` / `linkId` 由服务端生成，通常是 ASCII ID；但拼装仍统一走编码逻辑，避免值里出现 `&` / `=` / 中文时破坏 query 结构。
- 脚本已自动追加（本文档给出的链接就是脚本默认输出，**不要手抄**）：

```bash
python3 scripts/tencent_esign.py billing-query quota --identity c
python3 scripts/tencent_esign.py billing-query usage --identity c
```

- 额度用完话术（话术 A / B）：没有脚本预渲染。**B 端**需要先用 `guide.py track` 加工链接再拼进话术；**C 端直接用裸链接，不做加工**：

```bash
# B 端：追加 tokenId=<TokenId>&linkId=<LinkId>
python3 scripts/guide.py track --url "https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy" \
    --identity b --token-id '<TokenId>' --link-id '<LinkId>'
# C 端：原样使用，不加任何参数
```

## 额度查询

**C 端**：调 `DescribeAISkillBillInfo`（脚本预渲染成品话术：**原样转发，禁止增删/概括/改写**）；**B 端**：调 `DescribeFlowAIBills`（不传 `ServiceTag` 查全部，只问单一能力时传对应 `TagForAI*`），再用 `--resp` 把返回传入渲染（`--buy-review` / `--buy-compare` / `--buy-extraction` 传对应套餐页）：

```bash
python3 scripts/tencent_esign.py billing-query quota --identity c
```

读取以下响应字段：`Response.RemainingFreeQuota`（剩余体验额度）、`Response.TotalAvailableCount`（剩余订单额度），按以下三种场景 + 兜底回复（命中一个即停）：

**场景① 用户只有体验额度**（`RemainingFreeQuota > 0` 且 `TotalAvailableCount ≤ 0`）：

> 您当前的体验额度为 **{RemainingFreeQuota} 份**，如您想要增购使用额度，您可点击购买[产品份额套餐页](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)进行产品购买。
>
> 您尚在免费体验额度内，如您的免费体验额度已耗尽，我们会进一步提醒您～

**场景② 用户只有付费的订单额度**（`RemainingFreeQuota ≤ 0` 且 `TotalAvailableCount > 0`）：

> 当前您的剩余可用份额为 **{TotalAvailableCount} 份**。您可[点击链接](https://qian.tencent.com/console/personal-order)，登录查看您的订单明细，并通过订单详情查看具体对应剩余份额。
>
> 如您想要增购使用额度，您可点击购买[产品份额套餐页](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)进行产品购买。

**场景③ 用户既有体验额度，也有付费额度**（`RemainingFreeQuota > 0` 且 `TotalAvailableCount > 0`）：

> 当前您的剩余可用份额为 **{TotalAvailableCount} 份**。您可[点击链接](https://qian.tencent.com/console/personal-order)，登录查看您的订单明细，并通过订单详情查看具体对应剩余份额。
>
> 同时，您还享有 **{RemainingFreeQuota} 份**的体验额度可使用，体验额度当月有效，不结转至下月。
>
> 如您想要增购使用额度，您可点击购买[产品份额套餐页](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)进行产品购买。

**兜底**（`RemainingFreeQuota ≤ 0` 且 `TotalAvailableCount ≤ 0`，体验与订单额度均无剩余）：按场景② 话术回复（剩余可用份额取 `TotalAvailableCount`，即 0）。

**模板 C（脚本已附加至文案末尾，原样转发勿重复，禁止再追加模板 A/B/C）**：🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！

**商务顾问话术**：仅 B 端输出（C 端不追加）。

**问卷链接后导流句**：C 端额度查询正文已含「产品份额套餐页」（`ai-skill-buy`）链接，按去重规则**不再**在模板 C 后追加导流句。

## 查看消耗明细

**C 端**：鉴权后调用；**B 端不查明细**，直接给费用管理入口（见本文档「按身份分流」）：

```bash
python3 scripts/tencent_esign.py billing-query usage --identity c
```

读取 `Response.RemainingFreeQuota`（剩余体验额度）与 `Response.TotalAvailableCount`（剩余订单额度），按以下场景回复（命中一个即停）：

**场景① 用户只有体验额度**（`TotalAvailableCount ≤ 0`，无付费份额）：

- 1）体验额度还没有消耗完（`RemainingFreeQuota > 0`）：

  > 您尚在免费体验额度内，如您的免费体验额度已耗尽，我们会进一步提醒您～

- 2）体验额度已经消耗完（`RemainingFreeQuota ≤ 0`）：

  > 您可就您购买的份额查询消耗。如您有购买的份额，您可[点击链接](https://qian.tencent.com/console/personal-skill-usage-detail)，登录查看您的消耗明细。

**场景② 用户既有体验额度，也有付费额度**（`TotalAvailableCount > 0`，有付费份额）：

- 1）体验额度还没有消耗完（`RemainingFreeQuota > 0`）：

  > 您的免费体验额度尚未消耗完毕，如您的免费体验额度已耗尽，针对您购买的份额，您可[点击链接](https://qian.tencent.com/console/personal-skill-usage-detail)，登录查看您的消耗明细。

- 2）体验额度已经消耗完（`RemainingFreeQuota ≤ 0`）：

  > 您可就您购买的份额查询消耗。如您有购买的份额，您可[点击链接](https://qian.tencent.com/console/personal-skill-usage-detail)，登录查看您的消耗明细。

**模板 C（脚本已附加至文案末尾，原样转发勿重复，禁止再追加模板 A/B/C）**：🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！

**商务顾问话术**：仅 B 端输出（C 端不追加）。

**问卷链接后导流句（C 端，脚本已附加在模板 C 之后）**：如您想了解如何购买腾讯电子签Skill份额，您可[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)查看，优惠多多，即买即用～

## 额度用完话术（`FailedOperation.BalanceNotEnough` 时使用）

> ⛔ **触发条件唯一**：只有**接口实际返回 `FailedOperation.BalanceNotEnough`** 时才可使用本节话术。用户用自然语言问「没额度了 / 额度用完了 / 额度不够 / 怎么买」属于**额度查询**，必须先按「按身份分流」判身份并执行 `billing-query quota`，**不得直接套用本节话术**。

**话术选择规则**：当前流程是起草/审查/对比 → 用话术 A；当前流程是法律法规检索 → 用话术 B；分批多次调用且已有部分任务成功 → 用「话术 A-部分完成」。

> 适用范围：本节是**份额额度**（Skill 份额 / 合同套餐包）用完的话术。B 端审查/对比/提取的**套餐额度**用完先走 `guide.py ai <cap> --state exhausted`（见 `ai_capability_guide.md`），两者互斥，一次只输出一种。
> 话术 A / B 末尾**已自带**问卷句，属于话术本身，**不再另附**结尾模板 A/B/C。

**话术 A — 合同起草/审查/对比**（按身份二分，不附加结尾模板）：

**A-1 · C 端（个人）** —— 购买「Skill 份额」，链接为 `ai-skill-buy`（**裸链接，不加任何参数**）：

> 😔 当前您的免费体验额度已耗尽，次月将为您更新体验额度。
>
> 👉 您可立即[点击链接](https://qian.tencent.com/console/ai-skill-buy?channel=AISkill_WorkBuddy)，购买腾讯电子签Skill 份额，继续享用合同起草、合同审查、合同对比等AI智能功能！优惠多多，即买即用～
>
> 🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！

**A-2 · B 端（企业）** —— 购买合同套餐包，落地是 `DescribeBillingWebUrl{TagForAI*}` 的 `FeeWebUrl`，并同时给出**费用管理入口**（查订单与消耗）：

| 占位符 | PC 端 | 移动端 |
|--------|-------|--------|
| `{buy}` 套餐购买页 | 调 `DescribeBillingWebUrl`，**与本能力同 LinkType**：审查 `TagForAIReview` / 对比 `TagForAIComparison` / 提取 `TagForAIExtraction` → `FeeWebUrl`，**原样使用**（3 小时有效） | `guide.py base buy --identity b --format mobile` → 小程序 `counting-index` |
| `{billing}` 费用管理入口 | `guide.py base billing --identity b --token-id '<TokenId>' --link-id '<LinkId>'` → `/console/count-mgr`（脚本自动追加 `tokenId&linkId`） | 同一条命令加 `--format mobile` → 回落企业工作台，话术自带「费用管理功能暂仅在电脑端提供」 |

> 😔 当前您的免费体验额度已耗尽，次月将为您更新体验额度。
>
> 👉 您可立即[点击链接]({buy})选购产品版本、合同份数以及增值服务，继续享用合同起草、合同审查、合同对比等AI智能功能～
>
> 📊 您也可前往[费用管理页]({billing})查看订单和消耗明细。
>
> 如果你想了解更多产品购买、产品额度、折扣、优惠的问题，可[点击链接](https://qian.tencent.com/semHome#/?channel=promotion_free_workbuddy_workbuddyAISKILL)，将有专属商务顾问为您提供服务～
>
> 🌹 欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，您的建议对我们非常宝贵！

- ⛔ **B 端禁止输出 `https://…/console/ai-skill-buy…`**：那是个人版份额购买页，企业账号打开没有对应商品；企业端一律给 `FeeWebUrl` 套餐购买页。
- `FeeWebUrl` 由 Tool 返回，**原样使用、不再追加任何参数**；只有 `count-mgr` 由脚本加工。
- `DescribeBillingWebUrl` 拿不到 `FeeWebUrl`（Tool 未连接 / 报错）时：**只输出费用管理那一句**，删掉购买句，**不要退回 `ai-skill-buy`**，也不要编造购买链接。
- ⛔ **`VERSION_BUY` 不属于 AI 套餐场景**：那是「产品购买（版本 / 合同份数 / 增值服务）」的入口（`SKILL.md` 第 17 项）。买审查 / 对比 / 提取额度一律用**同 LinkType** 的 `TagForAIReview` / `TagForAIComparison` / `TagForAIExtraction`。
- ⛔ **`DescribeFlowAIBills` 返回空对象 `{}` 时同样要给套餐购买页**：空账单只说明账上还没有记录，不代表用户不能买。此时**一个额度数字都不要输出**（禁止编造「0 份」），话术 = 套餐购买页（`TagForAI*`）+ 费用管理入口，两者缺一不可。

**话术 A-部分完成 — 分批多次调用中途额度用完**（不附加结尾模板）：

仅在审查 / 对比 / 起草**分多次调用**、前面批次已成功、后续某次返回 `FailedOperation.BalanceNotEnough` 时使用：

1. 先原样输出已完成任务的预渲染结果（已展示过的不重复输出）；
2. 再逐字输出下面这句（`{done}` / `{left}` 用实际份数替换，只替换数字）：

> 以上为已完成的 {done} 份结果，其余 {left} 份因额度已耗尽未能处理。

3. 紧接着按身份逐字输出话术 A（C 端 A-1 / B 端 A-2）全文。

**话术 B — 法律法规检索**（不附加结尾模板）：

> 您当前的体验额度已经消耗完毕，次月将为您更新体验额度。
>
> 您可进入 [腾讯电子签小程序](https://docs.qq.com/aio/p/sc1wugaw7yw48ep?p=yxpui2jlXlnxXrhtStYUI6)，了解更多有趣的产品功能～
>
> 也欢迎您通过 [问卷链接](https://wj.qq.com/s2/26467809/403a) 向我们提交反馈或意见，优质的反馈我们会额外赠送体验额度哟～🌹
