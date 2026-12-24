# MCP 通道指南（连接器模式）

本文件只在**已连接「腾讯电子签」连接器**时按需阅读。脚本通道（SIGN-TOKEN + `tencent_esign.py`）沿用原有各能力指南，不受影响。

连接器 ID：`tencent-esign-ai-contract-legal-assistant`

## 零、用户身份（`DescribeUserIdentity`）

MCP 通道下每个会话第一个业务请求前调一次 `DescribeUserIdentity`（无入参），会话内复用。

**返回形态不稳定：可能直接返回裸布尔 `true` / `false`**（也可能返回含 `isCSide` 的对象；一律以脚本归一结果为准）。把原始返回交给脚本判定，不要自己读字段：

```bash
python3 scripts/guide.py identity --resp 'true'      # → identity=c
echo '<原始返回>' | python3 scripts/guide.py identity --stdin
```

兼容裸 `true`/`false`、`"true"`、`{"isCSide":…}`、`{"IsCSide":…}`、`{"Response":{…}}`、`[{…}]`。**裸 `true` 就是 C 端（个人），不属于「字段缺失」**；只有在调用报错 / 返回为空 / 脚本 `identity` 报错且重试无效时才按 B 端处理。

身份标识字段：

| 字段 | B 端（`IsCSide=false`） | C 端（`IsCSide=true`） |
|------|------------------------|------------------------|
| 身份标识 | `TokenId` / `LinkId`（来自 `CreateUserIdentityDataToken`） | `UserId` / `UserName` |

> MCP 返回多为 camelCase：`organizationId` / `organizationName` / `userId` / `userName`（与 `isCSide` 同理），两种写法都按同一字段读取。

| Tool / 能力 | C 端（`IsCSide=true`） | B 端（`IsCSide=false`） |
|-------------|------------------------|-------------------------|
| 起草 | `CreateDraftContractByPromptsTask` / `DescribeDraftContractByPromptsTask` | `CreateChatDraftConversation` / `CreateChatDraftMessage` / `CreateChatDraftClarification` / `DescribeChatDraftConversation(s)`，开通相关 `DescribeChatDraftServiceStatus` / `CreateChatDraftWebUrl` / `DescribeChatDraftWebUrl` |
| 查看模板（移动端） | `https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/mvp-template/tpl-list-c` | `https://res.ess.tencent.cn/cdn/h5-activity/jump-mp.html?path=/pages/mvp-template/tpl-list` |
| 审查嵌入创建页 | `CreateContractReviewWebUrl` **B/C 均可用** | 同左 |
| 提取 | **不调任何提取 Tool**，由 agent 自行读取文件提取（见 `ai_capability_guide.md`「四之二」） | `CreateInformationExtractionWebUrl` 等 |

**身份判定先交给脚本**：`python3 scripts/guide.py identity --resp '<原始返回>'`。该 Tool **可能直接返回裸布尔 `true` / `false`**，裸 `true` 就是 C 端，**不是「字段缺失」**。只有调用报错 / 返回为空 / `identity` 报错且重试无效时才按 B 端处理；脚本通道没有该 Tool，按 B 端处理（起草仍走 `CreateDraftContractByPromptsTask`）。**⛔ 身份判定后接口固定，禁止跨身份回退**：B 端 `CreateChatDraft*` 报无权限 / 未授权 / Forbidden / 接口不可用时照实说明并停止，**不得改调 C 端 `CreateDraftContractByPromptsTask`**；C 端失败也不得改走 `CreateChatDraft*`。

**导流参数只加在企业端**：除「文件发起」「创建模板」外的静态入口里，**只有 B 端**追加 `tokenId=<TokenId>&linkId=<LinkId>`；**C 端不追加任何参数**，链接与裸地址完全一致。调用形如 `guide.py base view_contract --identity b --token-id '<TokenId>' --link-id '<LinkId>'（企业端）与 `guide.py base view_template --identity c`（个人端）；参数值由脚本按统一规则转义，**不要手写链接**。详见 `base_functions_guide.md` 的「导流参数」。

**额度话术（`render billing-quota` / `render billing-usage`）**：
> - **额度查询·C 端**：调 `DescribeAISkillBillInfo` → `render billing-quota --identity c`；
> - **额度查询·B 端**：调 `DescribeFlowAIBills` → `render billing-quota --identity b --token-id '<TokenId>' --link-id '<LinkId>' --cap <review|compare|extraction> --buy-url <FeeWebUrl>`（`--cap` 缺省按 `review`；`--buy-url` 缺省时套餐页无链接）；
> - **消耗明细**：C 端 `render billing-usage --identity c`；**B 端不查 Tool**，`render billing-usage --identity b` 直接给费用管理入口。**不传 `--identity` 直接报错**。它们同样接受 `--identity` / `--token-id` / `--link-id`：只有 B 端会给控制台链接追加 `tokenId=<TokenId>&linkId=<LinkId>`，C 端四条链接均为裸地址。额度用完话术 A/B 的链接没有脚本渲染，B 端先用 `guide.py track --url <原始链接> --identity b --token-id '<TokenId>' --link-id '<LinkId>' 加工（C 端无需加工），详见 `billing_guide.md` 的「导流参数」。

## 一、通道判定

每次会话开始时判定一次，**同一会话内不切换通道**。先取宿主能力：

```bash
python3 scripts/host_env.py          # 输出 kind / shell / local_fs / format
```

| 判定结果 | 依据 | 后续动作 |
|----------|------|----------|
| MCP 通道 | 工具列表中存在电子签 Tool（如 `CreateBatchContractReviewTask`、`CreateUploadToken`） | 跳过 `auth-check`，直接按本文件执行 |
| 未连接连接器（WorkBuddy 系） | 无 Tool，且 `kind=desktop` 或 `cloud-mobile` | **不索要 Token**，输出 §2.1 话术并停止（PC 与移动端一致） |
| 脚本通道（仅非 WorkBuddy） | 无 Tool，且 `kind=unknown`，且 `shell=true` | 按 SKILL.md 原有流程执行（`auth-check` → Token → `call`/`upload`），结尾可提一句建议连接器 |
| 无可用通道 | 无 Tool，且 `shell=false` | 同「未连接连接器」，输出 §2.1 话术 |

禁止混用：MCP 通道产出的 `ResourceId` / `TaskId` 只在本通道使用（身份由连接器授权决定），不要拿去调脚本通道接口，否则会因归属校验失败报错。

静态入口类功能（B 端查看合同、模板、印章、企业信息、联系人、组织、购买、费用、工作台、验签、答疑）由 `guide.py` 本地拼链接，**同样受本表约束**：命中「未连接连接器 / 无可用通道」时**不输出任何静态入口**（含域名根与工作台），只输出 §2.1 授权话术并停止；脚本通道（`kind=unknown`）无 Token 时仍可直接给。**C 端查看合同例外**——要走 `CreateMiniAppPrepareFlow{ToFlowList:true}` 取 `LongUrl`。

## 二、连接器未连接 / 授权失效

### 2.1 未连接（WorkBuddy 系无 Tool）——先生成卡片，再说话术

`kind=desktop` / `cloud-mobile` 且工具箱里没有电子签 Tool 时，**必须由 agent 主动把连接器卡片弹出来，再输出话术**。宿主不会自己识别需求弹卡片：只有 agent 发起「连接器推荐」动作时才会弹。只说话术的结果是用户看到「请点击下方卡片」却根本没有卡片（线上事故：用户追问"为什么没弹窗"）。

执行顺序（不可颠倒）：

1. **触发卡片**（优先第 1 种）：
   - 加载 WorkBuddy 内置 `recommend-connectors` 技能，按其流程推荐 `tencent-esign-ai-contract-legal-assistant`；
   - 或直接调用：`search_plugins(type="connector", userIntent=「用户原话」, keywords=["腾讯电子签"])` → 取返回项 `id=tencent-esign-ai-contract-legal-assistant` → `suggest_plugin_install(type="connector", pluginId1="tencent-esign-ai-contract-legal-assistant")`。
   - 卡片由宿主渲染在会话里（标题「请连接」+「连接」按钮）。**每个会话只推荐一次**；用户关掉或卡片自动跳过之后不再重复打扰，只输出话术。
2. **再输出话术**（二态措辞都指向卡片上的「连接」按钮）：

```bash
python3 scripts/host_env.py --format has_local_token   # true = 存量用户，false = 新用户（仅影响措辞）
python3 scripts/guide.py auth --state auto             # 自动选态并输出定稿话术
```

| 状态 | 判定 | 话术（逐字输出） |
|------|------|------------------|
| 存量用户 `expired` | `~/.esign-token` 存在且非空 | 尊敬的用户，为给您提供更丝滑稳固的服务，请点击下方卡片中的「连接」按钮，扫码登录授权。 |
| 新用户 `first` | `~/.esign-token` 不存在或为空 | 尊敬的用户，请点击下方卡片中的「连接」按钮，扫码登录授权。授权后我将立即为您处理任务。 |

- **两句话术都不再断言「授权已过期」**：`~/.esign-token` 只说明用户曾用脚本通道，与连接器是否授权无关，拿它推「已过期」是错的（线上事故：从未连过连接器的用户被告知"授权已过期"）。
- **卡片由推荐动作产生，不由话术产生**：话术里的「下方卡片」指第 1 步渲染出来的卡片。若 `suggest_plugin_install` 失败（如 `authorization service unavailable` 等服务端异常），**用一句话如实说明卡片拉起失败**，并给出连接器名称 `tencent-esign-ai-contract-legal-assistant`（供在连接器列表中手动搜索连接），**不给控制台或任何静态入口**，不要输出指不到东西的「请点击下方卡片」。
- **PC 端与移动端一致**：任何端都不再提 SIGN-TOKEN、不引导去 `qian.tencent.com/aiSkill` 粘贴凭证。
- 输出后即停：不得用模型自身知识代做审查/对比/起草。
- **未连接时静态入口也不给**：基础功能里的静态入口（B 端查看合同、印章等）同样不输出，只给授权话术；授权后再按正常回复输出。
- **自动续跑由宿主负责**：用户扫码授权后，WorkBuddy 会自己发出「已连接以下连接器：tencent-esign-ai-contract-legal-assistant。请使用新接入的连接器继续完成用户原来的任务。」收到这条消息后，**直接按 MCP 通道续跑原任务**（保留用户原始需求、已上传文件的 ResourceId、已创建任务的 TaskId），不要再要求用户复述需求，也不要重新输出授权话术。
- **例外**：`kind=unknown`（非 WorkBuddy，如 Claude Code / Codex / Cursor）没有连接器能力，按脚本通道引导 SIGN-TOKEN，并在结尾提一句「如使用 WorkBuddy，可连接「腾讯电子签」连接器免去粘贴 Token」。

### 2.2 服务端未实现 Tool 的能力（仅「签署」）

「文件发起合同」（`CreatePrepareFlow` / `CreateMiniAppPrepareFlow`）与「创建模板」（`CreateEmbedWebUrl`）的 Tool **已上线**，未连接时只输出 2.1 的授权话术，授权后直接执行业务，**不要再声称暂不支持**。

仍未暴露 Tool 的只有**「签署」**——即在待签合同上落章签字（区别于「发起合同」）。命中「签署」时：

```bash
python3 scripts/guide.py auth --state unsupported --cap sign
```

话术模板（`{link}` 替换为企业工作台入口）：

```text
该功能暂未支持通过连接器授权，暂时无法使用。您可前往{link}，在腾讯电子签完成对应操作。
```

| 场景 | 做法 |
|------|------|
| 未连接连接器 | 先触发连接器卡片 + 输出 2.1 的授权话术；授权后「发起合同 / 创建模板」直接执行，「签署」再补 2.2 的暂不支持提示 |
| 已连接但 Tool 不存在 | 「发起合同 / 创建模板」正常调 Tool；「签署」只输出 2.2 的暂不支持提示（不再提授权、不再提 Token） |
| 任何宿主端 | 都按同一套话术；**不要**再提电脑端，也不要引导 SIGN-TOKEN——该路径已随「全量切 MCP 授权」下线 |

> **「发起」与「签署」的边界**：含「发起 / 发合同 / 发给对方 / 发起签署 / 发送合同」→ 发起合同（已支持）；含「在合同上签字 / 落章 / 我来签」→ 签署（暂不支持）。

### 2.3 已连接但授权失效

Tool 报 `UnauthorizedOperation` / `AuthFailure` / 未授权类错误时输出：

```text
「腾讯电子签」连接器授权已失效，请在「专家 · 技能 · 连接器」→「连接器」中重新连接「腾讯电子签」后继续。
```

上述三段话术与「额度用完话术」互斥，一次只输出一种。

## 三、Tool 与接口对应

MCP 的每个 Tool 名与本技能使用的接口名**完全一致**，参数名沿用同一套 PascalCase 字段。例如审查：

| 步骤 | Tool |
|------|------|
| 创建审查 | `CreateBatchContractReviewTask`（`ResourceIds` 数组） |
| 查询进度/风险 | `DescribeContractReviewTask`（`TaskId` 单个） |
| 结果页链接 | `DescribeContractReviewWebUrl` |
| 导出批注/摘要 | `ExportContractReviewResult`（`FileType` 1/2/3/4） |
| 审查列表页 | `DescribeContractReviewTaskListWebUrl` |

对比、起草、法条检索、计费同理，工具名与 `references/api_params_schema.md` 中的接口名一一对应。

**返回值字段是 camelCase 且省略零值**：`TaskId` 返回为 `taskId`，`TotalRiskCount` 返回为 `totalRiskCount`，`OpenTime=0` 时该字段可能整个不出现。判空时按"字段缺失 = 0 / 空"处理，不要因为找不到 `OpenTime` 就认为服务已开通。int64 字段会以字符串返回（如 `"-1"`、`"12"`），比较前先转数字。

## 四、参数纪律（MCP 通道）

- 入参由 MCP 按 Tool 的 inputSchema 强校验，**不再有脚本的自动修正**（标量→数组、`"1"`→`1` 等都不会发生）。参数名、类型、数组结构必须照 `references/api_params_schema.md` 写。
- 校验失败时按报错信息改正后**只重试一次**，仍失败则展示错误并请用户确认，不要反复试错。
- `Action`、`SkillPlatformName`、`Organization`、`Operator`、`Agent` 由服务端注入，**不要传**（传了会被 schema 拒绝或覆盖）。

## 五、文件上传

MCP 端点不接收文件流，上传分两步。**每次上传动作前都必须先取新凭证**：

```bash
# 1. 调 CreateUploadToken 工具（无入参），取返回的 accessToken
# 2. 用 accessToken 上传，拿 ResourceId
python3 scripts/mcp_bridge.py upload /path/to/file.pdf --access-token <accessToken>
```

**非 PDF 要转换（发起合同 / 创建模板必做）**：`CreatePrepareFlow` / `CreateMiniAppPrepareFlow` / `CreateEmbedWebUrl` 只接受 PDF 资源。

- `.pdf` → 直接用上传的 `ResourceId`。
- **非 PDF**（Word / Excel / PPT / 图片 / html 等）→ 调 `CreateFileConvertTask`，`ResourceType` 填**源文件真实格式的小写字符串**（`docx`/`doc`/`html`/`xlsx`/`pptx`/`png`…，不带点、不传 `pdf`、不传数字）；取 `TaskId` 后轮询 `DescribeFileConvertTask`：**返回的 `ResourceId` 非空即成功**，用它替代原 `ResourceId`；`TaskMessage` 非空即失败，原样展示并停止。
- 服务端 Tool 契约未对 `ResourceType` 声明枚举、也未声明 `TaskStatus` 枚举：**不要自己加格式白名单，也不要按数字硬编码状态**。
- 转换只是内部步骤，用户话术不变；**只在转换真的报错时**才建议用户另存为 PDF。

**Token 纪律（强制）**：

- **每次上传开始前必须重新调用 `CreateUploadToken`**，包括：新任务、追加文件、上次上传失败后重试、以及本会话上一轮已经取过 token 的再次上传。
- **一个凭证只能上传一个文件**（服务端规定 AccessToken 一次性）：多文件时**每个文件各调一次 `CreateUploadToken`**，再逐个 `mcp_bridge.py upload <file> --access-token <T>`；不要把多个文件塞进同一次 upload 命令。
- **不要复用上一轮 / 上一个任务取到的 token**，即使看起来还没过期。
- 上传返回鉴权类错误（`UnauthorizedOperation` / `AuthFailure` / `401` / `AccessToken expired`）时，**先重取一次 token 再重试**；重取后仍失败，才按 §八 的「连接器授权失效」处理——不要直接让用户重新连接连接器。

返回：

- 单文件：`Response.ResourceId`（camelCase 返回为 `resourceId`）
- 多文件：`Response.ResourceIds`（数组）

字段名以 camelCase 为准（见 §三）：token 字段是 `accessToken`，取不到时再兼容 `AccessToken`。

规则：

- accessToken **只走命令行参数**，不要写入 `~/.esign-token`，不要输出给用户，也不要在回复里回显。
- **凭证以 multipart 表单字段 `token` 提交**（B 端 RequestToken）。**不要塞进 `AccessToken` 请求头**，那是 C 端口径，会报「无效的访问令牌」。
- 文件限制与脚本通道一致：图片 ≤5M，PDF/Word/Excel ≤60M。
- 上传失败按返回的 `error` / `detail` 展示，提示用户检查格式与大小，不要改用其它方式"代传"。

## 六、任务类接口的轮询

MCP 单次请求有超时（约 28s），创建类接口返回 TaskId 后由**你负责轮询**，不要指望一次调用拿到结果。

| 流程 | 创建 Tool | 轮询 Tool | 结束状态 | 间隔 / 上限 |
|------|-----------|-----------|----------|-------------|
| 起草 | `CreateDraftContractByPromptsTask` | `DescribeDraftContractByPromptsTask` | `status` 2 成功 / 3 失败 | 首轮 3s，逐次 +2s 至 10s 封顶；封顶后 10±2s 抖动（8~12s），总计 ≤600s |
| 审查 | `CreateBatchContractReviewTask` | `DescribeContractReviewTask`（每个 TaskId 单独查） | `status` 4 成功 / 5 失败 | 同上 |
| 对比 | `CreateContractComparisonTask` | `DescribeContractComparisonTask` | `status` 2 成功 / 3 失败 | 同上 |

**封顶后必须抖动，且每轮重新取随机值**：MCP 通道每轮轮询 = 一次 Bash sleep + 一次 Tool 调用，等待参数固定不变会被判定为机械轮询。按 3 → 5 → 7 → 9 → 10 走完阶梯后，每轮在 `8~12s` 之间**重新取一个新数值**（如 9、11、12、8、10……），均值仍是 10s，轮次与 600s 总上限不变。**禁止复制上一轮的 sleep 命令反复执行**——复用同一条命令等于固定参数轮询，抖动失效。

轮询期间可以给用户一句进度提示，但**不要重复创建任务**（创建类接口非幂等，会重复计费）。

多文件审查：`CreateBatchContractReviewTask` 返回 `taskIds` 数组，必须逐个轮询，全部到达终态后再统一取链接。

## 七、结果预渲染（必须执行）

MCP 返回的是原始 JSON，而 SKILL.md 要求"预渲染内容原样输出"。用桥接脚本渲染，**不要自己拼链接和表格**：

```bash
# 审查：把 DescribeContractReviewTask 的返回，加上三个链接合并成一个 JSON 再渲染
echo '{"totalRiskCount":8,"highRiskCount":2,"risks":[...],
       "webUrl":"<DescribeContractReviewWebUrl 的 webUrl>",
       "annotationUrl":"<ExportContractReviewResult FileType=1 的 url>",
       "summaryUrl":"<ExportContractReviewResult FileType=2 的 url>"}' \
  | python3 scripts/mcp_bridge.py render review --name <原合同文件名>
```

| 渲染类型 | 输入 | 产出 |
|----------|------|------|
| `render draft` | `DescribeDraftContractByPromptsTask` 的返回（`--revision` 表示修订轮） | `_links_md`、`_next_steps`、`_downloaded_files` |
| `render review` | 审查任务返回 + `webUrl` / `annotationUrl` / `summaryUrl`（`--name` 传原文件名） | `_summary`、`_risks_md`、`_links_output`、`_next_steps`、`_downloaded_files`（支持 `--limit` / `--offset` 分页） |
| `render review-links` | 只传三个链接字段（`--name` 传原文件名） | `_links_output`、`_downloaded_files` |
| `render compare` | 对比任务返回 + `webUrl` / `pdfUrl` / `excelUrl`（`--name` 传原版文件名） | `_links_block`、`_next_steps`、`_downloaded_files` |
| `render law` | `DescribeRiskIdentificationLawDocuments` 的返回 | `_results_list`、`_results_md`、`_next_steps` |
| `render billing-quota` | `DescribeAISkillBillInfo` 的返回 | `_billing_reply` |
| `render billing-usage` | 同上 | `_billing_reply` |
| `render review-list` | `DescribeContractReviewTaskListWebUrl` 的返回 | `_links_md` |
| `render compare-list` | `DescribeContractDiffTaskListWebUrl` 的返回 | `_links_md` |
| `render flow-list` | `DescribeSearchOrganizationConsoleFlows` 的返回（`--url` 传合同管理页入口；`--limit/--offset` 须与调 Tool 时一致，**默认 10 条**，翻页要重调 Tool；表格 4 列＝合同名称/签署状态/发起时间/合同详情，详情缺失用 `--detail-urls '{"<FlowId>":"<WebUrl>"}'` 补） | `_list_md`、`_links_output`、`_has_more`、`_missing_detail_flow_ids` |
| `render template-list` | `DescribeFlowTemplates` 的返回（`--url` 传模板管理页入口；`--limit/--offset` 同上，**默认 10 条**；表格 3 列＝模板名称/创建时间/模板预览，调 Tool 时必须 `WithPreviewUrl=true`） | `_list_md`、`_links_output`、`_has_more`、`_missing_preview_template_ids` |
| `render draft-conversations` | `DescribeChatDraftConversations` 的返回（`--url` 传智能起草页入口；`--limit/--offset` 同上） | `_list_md`、`_links_output`、`_has_more` |
| `render clarify` | `CreateChatDraftMessage` 的返回（`Status=1` + `clarifyFields`） | `_clarify_md`（一次性追问卡片，原样输出）、`_need_product_type` |
| `render service-status` | `Describe*ServiceStatus` 的返回 | `_opened`、`_notice_md` |

渲染命令会同时打印 JSON 与成品 Markdown（JSON 后的纯文本），**成品文本直接复制给用户**，不改写、不截断、不重排版。

**导出文件自动下载（PC 与手机两端都做，与脚本通道一致）**：`render draft / review / review-links / compare` 会把合同 docx、审查批注与摘要、对比报告与明细下载到技能根目录 `downloads/`，输出 `_downloaded_files`（本地绝对路径列表），文案改为「已下载到本地：`路径`」。拿到后**必须**：

1. 把文件迁移到当前会话工作区根目录的 `downloads/`：`mkdir -p "<工作区根目录>/downloads" && mv <_downloaded_files 中的路径...> "<工作区根目录>/downloads/"`（无工作区概念时用用户当前项目目录），并把文案中的原始路径替换为迁移后的路径；迁移失败则保留原路径；
2. 调用 `present_files` 传入迁移后的绝对路径数组，渲染为可下载文件卡片；
3. `_downloaded_files` 为空（下载失败或 URL 为空）时，文案已自动回退为 20 分钟下载链接，**不调用** `present_files`、不向用户解释失败原因。

在线预览链接（`webUrl`，3 小时有效）不下载，原样展示。

导出链接的坑：批注文件与摘要 Excel 需要服务端生成时间，刚查完任务就导出常拿到空 `url`。此时**间隔 15s 重试至多 8 次**，仍为空就按"获取失败，请选择「刷新链接」重试"输出（`render review` 已内置该文案）。在线预览 `webUrl` 一般立即可得，不要和导出链接一起卡住。

## 八、错误处理

MCP 调用失败时，错误以文本形式返回（形如 `call DescribeContractReviewTask: ...`），按下表处理：

| 错误特征 | 含义 | 处理 |
|----------|------|------|
| 上传步骤返回 `UnauthorizedOperation` / `AuthFailure` / `401` / `AccessToken expired` | 上传凭证过期或无效 | **先重新调 `CreateUploadToken` 重试一次**；重取后仍失败才按下一行处理 |
| `UnauthorizedOperation` / `AuthFailure` / `unauthenticated` | 授权失效或缺失 | 输出「连接器授权已失效」话术 |
| `FailedOperation.BalanceNotEnough` | 额度用完 | 立即停止流程，按 `references/billing_guide.md` 话术 A（起草/审查/对比，**按身份二分：C 端 A-1 用 `ai-skill-buy`，B 端 A-2 用企业版购买页 + 费用管理页**）或话术 B（法条检索）回复，不附加结尾模板 |
| `InvalidParameter` / `InvalidParameterValue` | 参数不合 schema | 按报错改正后重试一次，仍失败则展示错误 |
| `Unavailable` / `unavailable` / `context deadline exceeded` | 服务暂时不可用或超时 | 提示稍后重试；**不要**重复创建任务 |
| 其余 | 未知 | 展示原始错误码与信息，建议调整后重试 |

服务未开通（**仅 B 端先查**）：B 端调用前查 `DescribeRiskIdentificationServiceStatus` / `DescribeContractDiffServiceStatus` / `DescribeChatDraftServiceStatus` / `DescribeInformationExtractionServerInfo`（**C 端不查，直接视为已开通**），`openTime` 未开通时按 `render service-status` 的 `_notice_md` 引导开通，不要直接发起任务（会失败且可能计入额度）。

## 九、MCP 独有能力

以下能力**只有 MCP 通道**能用，脚本通道不支持；命中时直接调用，不要提示"需要 Token"：

| 能力 | Tool | 说明 |
|------|------|------|
| 智能起草会话（**仅 B 端**） | `CreateChatDraftConversation` / `CreateChatDraftMessage` / `CreateChatDraftClarification` / `DescribeChatDraftConversation(s)` | 多轮对话式起草；`CreateChatDraftMessage` 返回 `Status` 为追问态时带 `clarifyFields`，需用户补充后调 `CreateChatDraftClarification` 回填；`TurnId` 传上轮值表示重试该轮 |
| 起草/审查/对比嵌入页 | `CreateChatDraftWebUrl` / `CreateContractReviewWebUrl` / `CreateContractDiffTaskWebUrl` | 返回可在客户端内嵌打开的页面 URL；`CreateContractReviewWebUrl` **B/C 均可用**（C 端不查开通，直接给页面） |
| 审查要点清单 | `CreateContractReviewChecklistWebUrl`（新建）/ `DescribeContractReviewChecklistsWebUrl`（列表）/ `DescribeContractReviewChecklistWebUrl`（详情，必填 `Id`） | 清单是「审查要点模板」，与审查记录（`DescribeContractReviewTaskListWebUrl`）不同；审查任务可通过 `ChecklistIds` 引用清单 |
| 信息提取（**仅 B 端调 Tool**） | `CreateInformationExtractionWebUrl` / `DescribeInformationExtractionWebUrl` / `DescribeInformationExtractionFieldLibraryWebUrl` / `CreateInformationExtractionFieldTemplateWebUrl` / `DescribeInformationExtractionFieldTemplateWebUrl` | 提取任务的创建与结果页；`DescribeInformationExtractionServerInfo` 的 `openTime` 用 0 表示未开通（与其它服务用 -1 不同）。**C 端全部不调**，由 agent 自行提取（见 `ai_capability_guide.md` 四之二） |
| 提取记录（**仅 B 端**） | `DescribeInformationExtractionWebUrl`（可选 `TaskId`） | 已可用 |
| 提取字段库（**仅 B 端**） | `DescribeInformationExtractionFieldLibraryWebUrl` | 已可用 |
| 提取字段模板（**仅 B 端**） | `DescribeInformationExtractionFieldTemplateWebUrl`（列表）/ `CreateInformationExtractionFieldTemplateWebUrl`（配置，必填 `TemplateId`） | 已可用 |
| 服务开通状态（**仅 B 端查**） | `DescribeRiskIdentificationServiceStatus` / `DescribeContractDiffServiceStatus` / `DescribeChatDraftServiceStatus` / `DescribeInformationExtractionServerInfo` | **B 端**：未开通先引导开通；**C 端（`IsCSide=true`）不查、直接视为已开通**，不要输出开通引导 |

## 十、基础功能入口（双端）

基础功能里有 4 项需要 Tool（发起合同、创建模板、合同清单、模板清单），其余是静态地址（`scripts/guide.py` 拼装，两个通道通用）。

| 能力 | PC 端 Tool | 移动端 Tool | 状态 |
|------|------------|-------------|------|
| 文件发起合同（单文件） | **B 端** `CreatePrepareFlow` → `Url`（必填 `FlowName`）；**C 端也调 `CreateMiniAppPrepareFlow` → `LongUrl`**（PC 与移动一致） | `CreateMiniAppPrepareFlow` → `LongUrl`（必填 `ResourceId`/`ResourceType`/`FlowName`） | 已可用（B / C 均可） |
| 文件发起（**多文件**） | **逐个** `CreatePrepareFlow`（每份各调一次）→ N 个 `Url` | **逐个** `CreateMiniAppPrepareFlow` → N 个 `LongUrl`；**C 端同左** | 全部逐个生成，统一 `--multi` 汇总；`CreatePrepareFlowGroup` 不再使用 |
| 创建模板 | **仅 B 端** `CreateEmbedWebUrl`（`EmbedType=CREATE_TEMPLATE`）→ `WebUrl` | **仅 B 端**：返回 `ResourceId`，前端拼 `edit-info` | 已可用；**C 端按发起合同处理** |
| 产品购买 / AI 套餐购买 | `DescribeBillingWebUrl`（`LinkType`: `VERSION_BUY` / `TagForAIReview` / `TagForAIComparison` / `TagForAIExtraction`）→ `FeeWebUrl` | 同左 | 已可用 |
| 查看合同清单 | `DescribeSearchOrganizationConsoleFlows` → `render flow-list` | 同左 | 已可用 |
| 查看模板清单 | `DescribeFlowTemplates` → `render template-list` | 同左 | 已可用 |
| 查看合同（**C 端**） | `CreateMiniAppPrepareFlow`（`ToFlowList:true`）→ `LongUrl` | 同左 | 已可用 |
| 查看合同（B 端入口）/ 模板 / 印章 / 企业信息 / 联系人 / 组织 / 购买 / 费用 / 工作台 / 验签 / 帮助中心 | 不需要 Tool | 不需要 Tool | 已可用（静态地址） |

- **按身份分流（发起 / 模板）**：C 端（`IsCSide=true`）**PC 与移动端统一走小程序**：
  - 发起：`CreateMiniAppPrepareFlow` → `guide.py prepare --identity c --name <文件名> --url <LongUrl>`
  - 模板（创建 / 查看）：无模板能力，**按发起合同处理**（同一套 Tool 与话术）
  - 查看合同（C 端）：调 `CreateMiniAppPrepareFlow {"ToFlowList": true}` 取 `LongUrl`（无需 ResourceId/FlowName），再 `guide.py base view_contract --identity c --url <LongUrl>`（不带任何导流参数）；拿不到就不给链接
  - 多文件：逐个生成 `LongUrl`，逐条列出扫码话术（数量必须齐）
- **C 端无入口的基础功能**：印章 / 企业信息 / 联系人 / 组织 —— 不给链接，输出「该功能入口暂未对个人账号开放。」；**购买与费用管理 C 端有入口**（份额购买页 / 订单+消耗明细）
- **C 端未命中兜底**：走通用对话，不给工作台链接
- Tool 缺失时：先看工具列表里有没有；没有就走脚本通道 `call <Action>`；都没有则输出工作台引导，**不要编造链接**。
- 地址拼装命令：`python3 scripts/guide.py base <key>`；带 URL 的两项用 `guide.py prepare --url` / `guide.py template --url|--resource-id`。
- 话术原文与权限提示见 `references/base_functions_guide.md`；AI 能力话术（未开通 / 已开通 / 额度不足 / 主动购买）见 `references/ai_capability_guide.md`。

### 双端字段约定

- PC 端拿 `Url`（`CreatePrepareFlow`）、`WebUrl`（`CreateEmbedWebUrl`）；
- 移动端拿 `LongUrl`（`CreateMiniAppPrepareFlow`），创建模板只要 `ResourceId`；
- 同一请求不要让模型自己判断端：先 `python3 scripts/host_env.py --format format`（返回 `desktop` / `mobile`），再决定调哪个 Tool。`--format env` 返回的是 `prod` / `test`，**不能用来判端**。

### 链接有效期（务必如实告知用户）

| 链接 | 有效期 | 说明 |
|------|--------|------|
| `CreatePrepareFlow` 的 `Url` | **3 小时** | 过期重新调 Tool |
| `CreateEmbedWebUrl` 的 `WebUrl` | **3 小时** | 每次回复都重新生成 |
| `CreateMiniAppPrepareFlow` 的 `LongUrl` | **90 天** | 成功发起一份合同后失效 |
| 审查 `webUrl` | 3 小时 | 不下载，原样展示 |
| `ContractUrl` 下载链接 | 20 分钟 | 提示用户及时下载 |

## 十一、部署注意事项（排障用）

连接器端点**必须带尾斜杠**：

| 环境 | Endpoint |
|------|----------|
| 正式 | `https://qian.tencent.com/mcp/` |
| 连接器 ID | `tencent-esign-ai-contract-legal-assistant` |

- **平台侧登记地址必须写 `/mcp/`**。访问无斜杠的 `/mcp` 会收到 301，多数 HTTP 客户端对 301 会退化成 GET 并丢弃请求体，表现为「`initialize` 成功但 `tools/call` 无响应」——不是鉴权问题，补上斜杠即可。
- 服务端会校验 Host 与 `Origin` 是否等于连接器中配置的域名，反向代理若改写 Host 会导致 403。
- 未授权排查顺序：连接器是否已授权 → Tool 是否出现在工具列表 → 用 `DescribeAISkillBillInfo` 这类无入参 Tool 验证连通性 → 再看业务 Tool 报错。
