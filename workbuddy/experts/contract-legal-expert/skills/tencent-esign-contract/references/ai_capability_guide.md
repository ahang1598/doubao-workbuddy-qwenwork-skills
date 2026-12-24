# AI 能力开通 / 记录 / 额度话术（4 项）

本文档为**智能起草、智能审查、智能对比、智能提取**的三种状态话术，由 SKILL.md 与各 AI 流程指南引用。四项能力**仅 PC 端**有独立页面入口，移动端沿用同一地址（无单独降级）。

> 三条模板为产品定稿文本，逐字输出；`{name}` / `{page_link}` / `{history_link}` / `{record}` / `{buy_link}` 由 `scripts/guide.py` 填充，**禁止手写**。
> 【常规 XXX 输出】指该能力正常运行时的标准输出（风险表格、差异表格、合同文件等），**不是**本文件的模板内容。

## 一、三态判定

### 0. 先判身份：只有 B 端查开通状态

| 身份 | 开通状态 |
|------|----------|
| **B 端**（`DescribeUserIdentity.IsCSide=false`） | 执行前**先查**对应 `Describe*ServiceStatus`，未开通则不发任务 |
| **C 端**（`IsCSide=true`） | **不查**，直接视为已开通，进入业务流程 |

- 四个接口：起草 `DescribeChatDraftServiceStatus`、审查 `DescribeRiskIdentificationServiceStatus`、对比 `DescribeContractDiffServiceStatus`、提取 `DescribeInformationExtractionServerInfo`。
- C 端不要调用这四个接口，**也不要输出「未开通，请先申请开通」话术**——个人版没有企业开通概念，输出会误导用户。
- 脚本通道（`kind=unknown`）没有身份 Tool：**审查 / 对比 / 提取**按 B 端处理（先查开通）；**智能起草例外**——脚本侧没有 `CreateChatDraft*` 系列，统一走 C 端接口 `CreateDraftContractByPromptsTask`，不查开通状态。
- 身份判定统一交给 `python3 scripts/guide.py identity --resp '<原始返回>'`：**该 Tool 可能直接返回裸 `true` / `false`，裸 `true` 就是 C 端**，不是「字段缺失」。
- **只有真正的失败**（调用报错、返回为空、`identity` 报错且重试无效）才按 B 端处理（与 SKILL.md 一致）。

### 1. 三态（仅 B 端适用 `not_opened`）

| 状态 | 判定依据 | 触发时机 |
|------|----------|----------|
| `not_opened` 未开通 | 同上四个接口返回未开通（审查/对比/起草 `OpenTime=-1`，提取 `OpenTime=0`） | **B 端**发起该能力时**先查**，未开通则不发任务；**C 端无此状态** |
| `opened` 已开通 | `OpenTime>0`；C 端恒为此状态 | 正常业务输出后追加 |
| `exhausted` 额度不足 | 接口返回 `FailedOperation.BalanceNotEnough` | **两端都适用**：B 端先调 `DescribeFlowAIBills` 出额度话术再给 `FeeWebUrl` 套餐购买页；C 端调 `DescribeAISkillBillInfo` 出额度话术再给 `ai-skill-buy` 份额页 |
| `buy` 主动购买 | 用户主动说「我要买 X 套餐」「X 套餐怎么买」（**未发生额度报错**） | **两端都给套餐购买页，不得断言「额度已消耗完毕」**：B 端给 `DescribeBillingWebUrl` **同 LinkType** 的 `TagForAIReview` / `TagForAIComparison` / `TagForAIExtraction` → `FeeWebUrl`（外加费用管理入口；`DescribeFlowAIBills` 返回空对象时同样给，只是不输出额度数字）；C 端给 `ai-skill-buy` 份额页 |

判定顺序：**B 端先查开通状态，再看额度；C 端跳过开通、直接看额度**。未开通时不要去创建任务（会失败，且可能计入额度）。

## 二、话术模板（脚本内 `AI_PATTERNS`，与本文件逐字一致）

```
您所在企业暂未开通{name}功能。您可进入{page_link}，申请开通本功能。
```

```
您还可前往{history_link}，查看{record}。
```

```
您当前的合同{name}额度已消耗完毕，您可前往{buy_link}，购买合同{name}套餐包。
```

```
您可前往{buy_link}，购买合同{name}套餐包。
```

**C 端（个人）没有 AI 套餐商品，买的是「Skill 份额」，用下面两条（`ai-skill-buy` 裸链接）**：

```
您当前的合同{name}额度已消耗完毕，您可前往{buy_link}，购买腾讯电子签 Skill 份额。
```

```
您可前往{buy_link}，购买腾讯电子签 Skill 份额。
```

> **B 端用前两条（套餐包 + `FeeWebUrl`，含费用管理入口）；C 端用后两条（Skill 份额 + `ai-skill-buy`）**，两端文案与落地页都不同，不得混用。`exhausted` / `exhausted_c` 只能用于「接口真的返回 `FailedOperation.BalanceNotEnough`」；用户主动说「我要买」用 `buy` / `buy_c`，不得套用 exhausted。

### 2. 入口类能力（记录 / 清单 / 字段库 / 字段模板）

以下能力**不走三态**（无需查开通、无需上传），调 Tool 拿 `WebUrl` 后**必须由脚本渲染**（`python3 scripts/guide.py entry <key> --url '<WebUrl>'`），输出 `_guide_md` 一句话，再附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。**B / C 端与 PC / 移动端表现完全一致**；但「提取记录 / 提取字段库 / 提取字段模板」三项**对 C 端不调 Tool**，改由 agent 自行完成（见「四之二」）。

| 场景 | 接口 | 必填入参 | `guide.py entry` key | 话术 |
|------|------|----------|----------------------|------|
| 审查要点清单 · 列表 | `DescribeContractReviewChecklistsWebUrl` | 无 | `checklist-list` | 您可前往{link}，查看和管理审查要点清单。 |
| 审查要点清单 · 新建 | `CreateContractReviewChecklistWebUrl` | 无 | `checklist-create` | 您可前往{link}，新建审查要点清单。 |
| 审查要点清单 · 详情 | `DescribeContractReviewChecklistWebUrl` | `Id` | `checklist-detail` | 您可前往{link}，查看该审查要点清单的详情。 |
| 提取记录 | `DescribeInformationExtractionWebUrl` | 无（可选 `TaskId` 定位单次结果） | `extract-record` | 您可前往{link}，查看您的提取记录。（**C 端不调**） |
| 提取字段库 | `DescribeInformationExtractionFieldLibraryWebUrl` | 无 | `extract-field-library` | 您可前往{link}，查看和管理提取字段库。（**C 端不调**） |
| 提取字段模板 · 列表 | `DescribeInformationExtractionFieldTemplateWebUrl` | 无 | `extract-field-template` | 您可前往{link}，查看和管理提取字段模板。（**C 端不调**） |
| 提取字段模板 · 配置 | `CreateInformationExtractionFieldTemplateWebUrl` | `TemplateId` | `extract-field-template-config` | 您可前往{link}，配置该提取字段模板。（**C 端不调**） |
| 合同起草记录 · 列表 | `DescribeChatDraftWebUrl` | 无（不传 `ConversationId`） | `chat-draft-list` | 您可前往{link}，查看您的合同起草记录。（**C 端不调**） |
| 合同起草 · 单会话 | `DescribeChatDraftWebUrl` | `ConversationId` | `chat-draft-session` | 您可前往{link}，查看该会话的合同内容。（**C 端不调**） |

- ⛔ **`WebUrl` 是 embed 长链接**（`https://embed…?embed=1&code=…&action=…`），**禁止裸贴**。拿到 `WebUrl` 后**必须执行** `python3 scripts/guide.py entry <key> --url '<WebUrl>'`，输出 `_guide_md` 一句话，再附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。
- ⛔ **禁止补充页面说明/使用建议**，也**禁止把多条链接拼成一段**；一次只给一个入口，各输出一句独立话术。
- **不要拼控制台路径、不要编造链接**。
- 页面打不开时说「该页面暂时无法打开，可稍后重试」，并给 `guide.py base workspace`（仅 B 端；C 端走通用对话）。**脚本已内置该兜底话术**：`--url` 为空时 `_missing_url=true` 且 `_guide_md` 就是兜底句，原样输出即可，**不得空回复**。
- 脚本通道（`kind=unknown`）没有对应 Tool 时，说明「该功能需在腾讯电子签控制台查看」，不要编造链接。
- **审查要点清单 ≠ 审查记录**：前者是「审查要点模板」，后者是历史任务列表（`DescribeContractReviewTaskListWebUrl`），入口不要混用。
- 「用某个清单审查合同」不走本表：在 `CreateBatchContractReviewTask` 里传 `ChecklistIds` + `EnableGeneralChecklist`。

## 三、各能力的页面与记录

| 能力 | `--state not_opened` 的页面 | `--state opened` 的记录页 | `--state exhausted` |
|------|------------------------------|----------------------------|----------------------|
| `chat_draft` 智能起草 | 智能起草页（`CreateChatDraftWebUrl`） | 智能起草页（`DescribeChatDraftWebUrl`）——「合同起草历史记录」 | 无独立话术，走 `billing_guide.md` 额度用完话术 |
| `review` 智能审查 | 智能审查页（`CreateContractReviewWebUrl`） | 审查记录页（`DescribeContractReviewTaskListWebUrl`） | `DescribeBillingWebUrl {LinkType:TagForAIReview}` |
| `compare` 智能对比 | 智能对比页（`CreateContractDiffTaskWebUrl`） | 对比记录页（`DescribeContractDiffTaskListWebUrl`） | `DescribeBillingWebUrl {LinkType:TagForAIComparison}` |
| `extraction` 智能提取 | 智能提取页（`CreateInformationExtractionWebUrl`）；**C 端不调 Tool，由 agent 自行提取** | 提取记录页（`DescribeInformationExtractionWebUrl`）；**C 端自行整理提取结果** | `DescribeBillingWebUrl {LinkType:TagForAIExtraction}` |

> 用户要「起草记录 / 会话列表」时：调 `DescribeChatDraftConversations` 后**必须执行** `mcp_bridge.py render draft-conversations`，原样输出 `_list_md` + `_links_output`（禁止自己拼会话表格）；只问入口时调 `DescribeChatDraftWebUrl`（不传 `ConversationId`）→ **必须执行** `guide.py entry chat-draft-list --url '<WebUrl>'`，输出 `_guide_md` 一句话，再附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。

> **C 端（个人）的页面入口**：`CreateContractReviewWebUrl` / `CreateContractDiffTaskWebUrl` 对 C 端同样可用——C 端虽然不查开通、不输出开通引导，但用户明确要「打开审查 / 对比页面」时可直接调用，拿到 `WebUrl` 后**必须执行** `guide.py page review|compare --url '<WebUrl>'`，输出 `_guide_md` 一句话并附**模板 B**（禁止裸贴）；服务端报错则说明暂不支持，**不要编造链接**。智能提取例外：C 端不调任何提取 MCP（见「四之二」）。

命令形态：

```bash
# 未开通
python3 scripts/guide.py ai review --state not_opened --url <Create*WebUrl 返回值>
# 已开通（追加在常规输出之后）
python3 scripts/guide.py ai review --state opened --history-url <Describe*ListWebUrl 返回值>
# 额度不足
python3 scripts/guide.py ai review --state exhausted --buy-url <购买页地址>
```

## 二之二、页面入口（只问「页面在哪」，不带文件）

用户只想**打开某个 AI 页面**（不带文件、不说「审查这份」）时走本节：调对应 Tool 取 `WebUrl`，用 `guide.py page <cap>` 渲染，**不进三态、不发起任务、不查开通**。

| 能力 | Tool | 命令 | 话术 |
|------|------|------|------|
| 智能起草 | `CreateChatDraftWebUrl` | `guide.py page chat_draft --url <WebUrl>` | 您可前往{link}，开始智能起草合同。 |
| 智能审查 | `CreateContractReviewWebUrl` | `guide.py page review --url <WebUrl>` | 您可前往{link}，上传合同开始智能审查。 |
| 智能对比 | `CreateContractDiffTaskWebUrl` | `guide.py page compare --url <WebUrl>` | 您可前往{link}，上传两份合同开始智能对比。 |
| 智能提取（**仅 B 端**） | `CreateInformationExtractionWebUrl` | `guide.py page extraction --url <WebUrl>` | 您可前往{link}，上传合同提取关键信息。 |

- **输出与结尾**：`_guide_md` 一句话输出后，按 `references/common_guide.md`「结尾模板」附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）；C 端提取引导句同样附模板 B。

- **C 端（个人）的提取例外**：不调任何提取 Tool、不查开通，直接输出引导话术：
  ```
  个人版无需进入提取页面，您把文件发给我，我直接为您提取关键信息。
  ```
- **取不到 `WebUrl`**（Tool 报错或字段缺失）时不编造链接，改为说明「该页面暂时无法打开，可稍后重试」，并给出对应业务引导。
- **与业务流程的分界**（重要）：
  - 只说「打开审查页 / 审查页面在哪 / 对比页在哪 / 起草页在哪」且**没有附文件** → 本节（只给入口）
  - 附了文件、或说「审查这份 / 对比这两份 / 帮我起草」→ 走业务流程（`review_guide` / `compare_guide` / `draft_guide`）
  - 说「审查记录 / 对比记录 / 起草记录」→ 走列表（第 1/2/4b 项），不是页面入口

## 四、套餐购买页（`DescribeBillingWebUrl`）

> **两端都能买，但落地页不同。**
> - **B 端（企业）**：先调 `DescribeFlowAIBills` 取额度，再调 `DescribeBillingWebUrl{TagForAIReview|TagForAIComparison|TagForAIExtraction}` 取 `FeeWebUrl`，执行 `guide.py ai <cap> --state exhausted|buy --identity b --bills '<bills>' --buy-url <FeeWebUrl>`；
> - **C 端（个人）**：调 `DescribeAISkillBillInfo` 取额度，执行 `guide.py ai <cap> --state exhausted|buy --identity c`，脚本自动给 `ai-skill-buy` 份额页。

审查 / 对比 / 提取的**套餐额度**耗尽或用户主动要买时，**B 端**调 `DescribeBillingWebUrl` 取**同 LinkType** 的购买页链接；**C 端不调该 Tool**，固定给 `ai-skill-buy` 份额页：

| 能力 | `LinkType` | 链接文案 |
|------|-----------|----------|
| 智能审查 | `TagForAIReview` | 智能审查套餐购买页 |
| 智能对比 | `TagForAIComparison` | 智能对比套餐购买页 |
| 智能提取 | `TagForAIExtraction` | 智能提取套餐购买页 |

返回 `FeeWebUrl`，作为 `--buy-url` 传给 `guide.py ai <cap> --state exhausted`：

```bash
# C 端（个人）：份额页固定 ai-skill-buy，不用传 --buy-url
python3 scripts/guide.py ai review --state exhausted --identity c
python3 scripts/guide.py ai review --state buy --identity c
# B 端（企业）：先查 DescribeFlowAIBills，再把返回与套餐页一起传入
python3 scripts/guide.py ai review --state buy --identity b \
    --bills '<DescribeFlowAIBills 返回>' --buy-url <FeeWebUrl> \
    --token-id '<TokenId>' --link-id '<LinkId>'
```

```
您当前的合同智能审查额度已消耗完毕，您可前往{link}，购买合同智能审查套餐包。
```

```
您当前的合同智能对比额度已消耗完毕，您可前往{link}，购买合同智能对比套餐包。
```

```
您当前的合同智能提取额度已消耗完毕，您可前往{link}，购买合同智能提取套餐包。
```

- `FeeWebUrl` 取不到时输出**无链接版**同句话术，**不要编造**、**不要退回** `billing_guide.md` 的份额额度话术 A/B（两者不是同一概念）。
- 起草没有套餐额度，命中 `BalanceNotEnough` 时走 `billing_guide.md` 话术 A（C 端 A-1 / B 端 A-2，B 端禁止 `ai-skill-buy`）。

## 四之二、C 端（个人）的智能提取：agent 自行提取

`IsCSide=true` 时，提取相关的四类请求**全部不调 MCP**，由 agent 自行完成：

| 用户意图 | C 端做法 |
|----------|----------|
| 提取合同信息 / 关键字段 | 直接读取用户提供的文件内容，自行识别并输出结构化字段，**不调 `CreateInformationExtractionWebUrl`** |
| 查看提取记录 | 说明「个人版暂不提供提取记录查询」，引导用户把要提取的文件发来 |
| 提取字段库 | 说明「个人版暂无字段库」，直接按常见合同要素自行提取 |
| 提取字段模板 | 同上，不做模板管理 |

- 不查开通状态、不上传、不编造页面链接。
- 输出仍按常规结构化格式（字段名 + 提取值 + 来源位置），不要声称来自云端服务。

## 五、组合规则

- **未开通**：只输出未开通话术，不输出常规结果、不输出「查看记录」句、不附加结尾模板（模板 A/B/C 都不加）。
- **已开通**：`【常规 XXX 输出】` → 空行 → 「您还可前往…」句；结尾模板仍按 SKILL.md「结尾模板」规则附加（审查 → 模板 A，其余 → 模板 B/C）。
- **额度不足**：只输出额度不足话术，**不输出** `Error.Message`、不输出常规结果、不附加结尾模板，立即停止流程。
- 三态互斥，一次回复只出现一种。
- 「已开通」的追句与「审查/对比列表」意图不同：列表意图直接给列表页话术（`review-list-url` / `compare-list-url` 或 `render review-list/compare-list`），不加本文件话术。
