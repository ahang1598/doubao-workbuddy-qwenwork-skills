# 合同起草 — 详细操作指南

本文档为合同起草的详细操作指南，由 SKILL.md 引用。执行起草流程时阅读本文档。

## 核心原则：智能推断 + 立即生成 + 不暴露敏感信息

合同起草引擎根据合同类型和结构描述生成完整合同，主体名称全部使用占位符（甲方：**\_**、乙方：**\_**），用户下载后自行填写。

**你的职责是**：从用户输入中判断合同类型 → 根据类型推断默认的签署方结构（几方、各方角色）→ 将类型+结构+用户提供的业务细节整理为高质量 Requirement → 调用 API 生成。

**行为准则**：

- 合同类型可判断 → 立即推断签署方结构 → 写入 Requirement → 调用 API
- **例外（B 端专属）**：B 端走智能起草会话，引擎可能返回追问（`Status=1`）；此时必须停下来把追问转给用户确认，**不得代为确认**——详见「按身份分流」的 B 端章节。本节「不追问」只约束模型自己发起的追问。
- 合同类型不可判断 → 仅追问类型（一句话），不追问其他任何信息
- 用户主动提供的任何信息（主体名称、金额、期限、标的等）→ 全部写入 Requirement
- 用户没说的信息 → 不追问，云端引擎用占位符补全

**敏感信息处理规则（禁止主动追问，但用户自己说了就写入）**：

- 公司名称、企业名称 → 禁止追问；用户主动提供则写入 Requirement
- 个人姓名 → 禁止追问；用户主动提供则写入 Requirement
- 金额、合同总价、单价、薪资、租金、违约金、押金等 → 禁止追问；用户主动提供则写入 Requirement
- 身份证号、手机号、地址、银行账号、生日等 → 禁止追问；用户主动提供则写入 Requirement

**简单来说**：你唯一能主动问的只有合同类型。其他所有信息——用户说了就用，没说就不问。

**为什么这样做**：聊天场景中收集和传输真实主体名称存在隐私泄露风险。云端 API 会在合同文档中为主体名称预留签署占位符，用户在签署环节填入真实信息即可。

---

**⛔ 调用前必做，无例外**：先查该接口的参数契约，再照抄示例写参数。

```bash
python3 scripts/tencent_esign.py examples CreateDraftContractByPromptsTask
```

即使是「类型明确、无需追问、直接生成」的路径，这一步也不能跳过——它防的是
参数幻觉（字段名/类型/数组结构），与是否追问用户无关。跳过直接调接口属于违规执行。

## 阶段 1：判断类型 → 推断结构 → 生成

```
用户消息能否判断出合同类型？
  ├─ 能 → 推断签署方结构 → 进入阶段 2（不追问任何信息）
  └─ 不能 → 一句话追问类型，收到后推断结构 → 进入阶段 2
```

**根据合同类型推断默认签署方结构**（写入 Requirement 以保证生成质量）：

| 合同类型      | 默认签署方 | Requirement 中的角色描述                           |
| ------------- | ---------- | -------------------------------------------------- |
| 房屋租赁      | 2方        | 出租方（甲方）、承租方（乙方）                     |
| 劳动合同      | 2方        | 用人单位（甲方）、劳动者（乙方）                   |
| 买卖/采购     | 2方        | 卖方/供应商（甲方）、买方/采购方（乙方）           |
| 服务合同      | 2方        | 服务提供方（甲方）、委托方（乙方）                 |
| 保密协议(NDA) | 2方        | 披露方（甲方）、接收方（乙方）                     |
| 合伙协议      | 多方       | 合伙人甲方、合伙人乙方（及更多）                   |
| 担保合同      | 3方        | 债权人（甲方）、债务人（乙方）、担保人（丙方）     |
| 居间/中介     | 3方        | 委托方（甲方）、中介方（乙方）、交易对手方（丙方） |

**直接生成的示例**：

| 用户输入                                  | 推断过程               | Requirement 写法                                                                                                    |
| ----------------------------------------- | ---------------------- | ------------------------------------------------------------------------------------------------------------------- |
| 起草一份租房合同                          | 房屋租赁→出租方+承租方 | 「起草一份房屋租赁合同，签署方为出租方（甲方）和承租方（乙方）」                                                    |
| 帮我写份劳动合同                          | 劳动→用人单位+劳动者   | 「起草一份劳动合同，签署方为用人单位（甲方）和劳动者（乙方）」                                                      |
| 采购合同，办公电脑200台，含售后与违约条款 | 采购→供应商+采购方     | 「起草一份采购合同，签署方为供应商（甲方）和采购方（乙方）。标的：办公电脑200台。需包含售后服务条款和违约责任条款」 |
| 服务合同，金额80万，工期6个月             | 服务→服务方+委托方     | 「起草一份服务合同，签署方为服务提供方（甲方）和委托方（乙方）。金额80万元，工期6个月」（用户说了金额就写入）       |

注意：用户主动提供的所有信息（包括金额、公司名等）都写入 Requirement。区别在于**禁止主动追问**这些信息。

---

## 按身份分流（先做，再进入下面的阶段）

> ⛔ **身份与接口强绑定，禁止跨身份回退（优先级高于本文其它任何流程）**
>
> - **B 端（`IsCSide=false`）只用 `CreateChatDraft*`；C 端（`IsCSide=true`）只用 `CreateDraftContractByPromptsTask`。**
> - **B 端调 `CreateChatDraft*` 报无权限 / 未授权 / Forbidden / 接口不可用时，照实说明并停止**：话术为「当前企业账号暂无智能起草权限，请联系企业管理员开通或授权」（权限提示复用 `base_functions_guide.md` §五 的 `PERM_FULL`）＋开通引导（`DescribeChatDraftServiceStatus` 判未开通时走 `CreateChatDraftWebUrl` 开通页；取不到链接就输出无链接版）。**禁止改调 C 端 `CreateDraftContractByPromptsTask`**，禁止换成「云端另一条起草通道」「通用起草接口」「改为一次性任务」等说法继续执行，禁止声称已完成起草。
> - **反向同样禁止**：C 端接口报错就照实说明报错信息，不得改走 `CreateChatDraft*`。
> - 两套接口的身份体系、计费口径、产物形态都不同：C 端产物是一次性任务的结果文件，**不落企业会话**，企业侧会话列表 / 记录里查不到；混用会造成合同归属错误。
> - 下文若出现「拿不到身份 Tool 时按 C 端接口起草」的例外，**只是该运行环境没有 B 端起草接口可用**，**仅在完全拿不到身份 Tool 时成立**；一旦判定出身份，一律以身份为准，不适用该例外。

**MCP 通道**：先按 SKILL.md「用户身份判定」拿到 `IsCSide`，再选接口：

| 身份 | 创建 / 对话 | 查询 | 列表 | 开通状态 / 页面 |
|------|-------------|------|------|------------------|
| **C 端**（`IsCSide=true`） | `CreateDraftContractByPromptsTask` | `DescribeDraftContractByPromptsTask`（轮询到 `Status` 2/3） | 无 | **不查开通状态**，直接视为已开通；不要调 `DescribeChatDraftServiceStatus` / `CreateChatDraftWebUrl` |
| **B 端**（`IsCSide=false`） | `CreateChatDraftConversation` → `CreateChatDraftMessage`；追问时 `CreateChatDraftClarification` | `DescribeChatDraftConversation`（单个会话消息记录） | `DescribeChatDraftConversations` | `DescribeChatDraftServiceStatus`；未开通调 `CreateChatDraftWebUrl` → `guide.py ai chat_draft --state not_opened --url`，记录页调 `DescribeChatDraftWebUrl` → **必须执行** `guide.py entry chat-draft-list --url '<WebUrl>'`，输出 `_guide_md` → 附模板 B |

**脚本通道**（`kind=unknown`）：没有身份 Tool，统一走下面的 C 端流程（`tencent_esign.py call CreateDraftContractByPromptsTask`）。

### C 端：一次性起草任务

即本文「阶段 1 → 阶段 4」的流程：整理 `Requirement` → `CreateDraftContractByPromptsTask` 取 `TaskId` → 轮询 `DescribeDraftContractByPromptsTask` → `mcp_bridge.py render draft` 原样输出。

### B 端：智能起草会话

1. **查开通**：调 `DescribeChatDraftServiceStatus`，`OpenTime` 缺失 / `-1` / `0` 均视为未开通：
   - 未开通 → 调 `CreateChatDraftWebUrl` 取 `WebUrl`，按 `python3 scripts/guide.py ai chat_draft --state not_opened --url <WebUrl>` 输出开通话术后**停止**，不要改走 C 端接口。
   - `CreateChatDraftWebUrl` 本身也会校验开通状态，未开通时可能报错——报错则输出无链接版开通话术（不传 `--url`），不要编造链接。
2. **建会话**：`CreateChatDraftConversation`（无入参）取 `ConversationId`；同一份合同的后续修改**复用同一会话**，不要每轮新建。
3. **发消息**：`CreateChatDraftMessage`，`Parts` 按用户输入顺序混排，**嵌套字段小写**：
   ```json
   {"ConversationId":"<id>","Parts":[{"type":1,"value":"<整理后的起草要求>"}]}
   ```
   附件（参考模板 / 规定文件）先按「文件上传」取 `ResourceId`，再以 `{"type":3,"value":"<ResourceId>"}` 放进 `Parts`。
4. **处理追问（Status=1，必须停下来问用户）**

   `CreateChatDraftMessage` 返回 `Status=1`（追问态）且带 `ClarifyFields` 时，**这一轮到此为止**，必须把追问转给用户、等用户回答，再调 `CreateChatDraftClarification`。

   **⛔ 三条硬约束**：

   - **禁止自动确认**。引擎返回的 `Values` 是「识别结果」，不是「用户确认结果」。哪怕它看起来和用户原话一致，也必须让用户看到并确认——不确认就提交视为代替用户做决定。
   - **内容形式（`CLARIFY_PRODUCT_TYPE`）必须由用户二选一**，引擎给的值只是倾向，不能当默认值直接提交。未选不能提交。
   - 骨架原则「只要类型明确就直接生成、不追问」只约束**模型自己发起的追问**；引擎追问是产品既定环节，**必须如实转达**，不适用该原则。

   **渲染追问**（不要自己排版，用桥接脚本）：

   ```bash
   echo '<CreateChatDraftMessage 的返回>' | python3 scripts/mcp_bridge.py render clarify
   ```

   `_clarify_md` 即为可原样输出的追问卡片（合同类型只展示、内容形式单选出 a/b、完整合同才问标的/金额/期限、签署方列出代称与名称）。输出后**停止**，等用户回复。

   **字段语义与回填规则**（对齐 web 端 `AiClarifyCard`）：

   | Field（枚举） | 序号 | 展示形态 | 回填规则 |
   |---|---|---|---|
   | `CLARIFY_CONTRACT_TYPE` | 0 | 仅展示识别结果，**不问** | 命中候选项回传标签原文；未命中回传识别原文 |
   | `CLARIFY_PRODUCT_TYPE` | 1 | **必选**：`a 通用模板` / `b 完整合同` | 后端枚举只有两个值：**`template`** 和 **`full`**（注意是 `full`，不是 `complete`） |
   | `CLARIFY_SIGNATORIES` | 2 | 选填，代称 + 名称，默认甲/乙两方 | `Values` 置空 `[]`，由 `signCompanies:[{"key":"甲方","value":"XX公司"}]` 承载；`signStructure` **只在 Field=2 时下发**（1=同向多方 默认 / 2=异向多方 / 3=网状多方） |
   | `CLARIFY_SUBJECT_MATTER` | 3 | 仅「完整合同」需要 | 用户填写值；留空传 `Values: []` |
   | `CLARIFY_CONTRACT_AMOUNT` | 4 | 仅「完整合同」需要 | 同上 |
   | `CLARIFY_START_TIME` / `CLARIFY_END_TIME` | 5 / 6 | 仅「完整合同」需要，起止日期 | **秒级 Unix 时间戳字符串**（如 `"1760428800"`），不是 `YYYY-MM-DD` |
   | `CLARIFY_FORMAT_TEMPLATE` / `CLARIFY_CONTENT_SPEC` / `CLARIFY_ATTACHMENT` | 7 / 8 / 9 | 附件类 | 有 `ResourceId` 时用 `attachment:{"resourceId":...}` 回传，无则跳过 |

   **提交格式**（`ClarifyFields` 顶层 PascalCase，嵌套小写，与服务端 proto 一致）：

   ```json
   {"ConversationId":"<id>","TurnId":"<上轮 TurnId>","ClarifyFields":[
     {"field":"CLARIFY_PRODUCT_TYPE","values":["full"]},
     {"field":"CLARIFY_SIGNATORIES","values":[],
      "signCompanies":[{"key":"甲方","value":"深圳XX科技"},{"key":"乙方","value":"张三"}],
      "signStructure":1},
     {"field":"CLARIFY_SUBJECT_MATTER","values":["宠物服务"]},
     {"field":"CLARIFY_CONTRACT_AMOUNT","values":["50000"]}
   ]}
   ```

   - `field` 用**枚举名**（`CLARIFY_*`）；服务端也接受对应数字 0–9，但同一请求里统一用一种。
   - 用户只回答了部分项：**只回填已答项**，其余留空传 `[]`（等同「无偏好」），不要替用户补默认值。
   - 回填后可能再次返回 `Status=1` 继续追问：重复本步，**不要合并成一次提交**。
   - 返回 `Status=2` 即进入生成，按第 5 步取结果。
5. **查结果**：调 `DescribeChatDraftConversation`（`ConversationId`）读取最新消息记录，把生成的合同内容 / 文件原样交付；需要页面查看时调 `DescribeChatDraftWebUrl`（传 `ConversationId` 定位到该会话）→ **必须执行** `guide.py entry chat-draft-session --url '<WebUrl>'`，输出 `_guide_md` 一句话，再附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。

   > ⛔ `DescribeChatDraftWebUrl` 返回的是 `https://embed…?code=…` 长链接，**禁止裸贴**，也**禁止自己拼「您可前往…」句式**：话术与页面名由脚本统一渲染。
6. **重试某一轮**：`CreateChatDraftMessage` 传上轮 `TurnId`（此时 `Parts` 被忽略），不要新建会话。
7. **起草记录**：用户要历史会话时，**三步一步不能少**——① 调 `DescribeChatDraftConversations`；② **必须执行** `mcp_bridge.py render draft-conversations`；③ 原样输出 `_list_md` + `_links_output`。

   > ⛔ 禁止跳过 ② 自己拼会话列表：会丢分页提示与定稿入口话术。

## 阶段 2：整理 Requirement 并调用 API

**Requirement 编写规则**：

1. 开头明确合同类型和签署方角色结构（从阶段 1 推断得到）
2. 用户主动提供的所有信息全部写入（主体名称、金额、期限、标的、特殊条款要求等）
3. 用户未提及的信息不编造、不追问（云端按合同类型自动补全）
4. 长度 5-1000 字，超出时压缩精简

```bash
python3 scripts/tencent_esign.py call CreateDraftContractByPromptsTask '{"Requirement":"需求描述","ContractLanguage":"zh"}'
```

可选参数：`ReferenceTemplateId`（参考模板ID）、`RequirementFileIds`（规定文件ID列表，最多3个）

---

## 阶段 3：等待并展示结果

```bash
python3 scripts/tencent_esign.py wait-draft <TaskId>
```

`wait-draft` 返回 JSON 包含两个关键字段：`_links_md`（合同已自动下载到 `downloads/` 目录的本地路径提示；自动下载未成功时回退为下载链接）和 `_next_steps`（跟进操作菜单）。

**输出前先迁移文件**：若返回 JSON 含 `_downloaded_files` 字段，将其中文件移动到当前工作区（公租空间）根目录的 `downloads/` 子目录（`mkdir -p "<工作区>/downloads" && mv "<原路径>" "<工作区>/downloads/"`），输出 `_links_md` 时把原始路径替换为迁移后的最终路径（详见 common_guide「文件下载与迁移」）。`_downloaded_files` 缺失时跳过迁移，直接按下方规则输出。

**🪟 必须在交付文本输出前调用 `present_files`**：起草本地文件交付场景下（`wait-draft` 返回的 `_downloaded_files` 非空，且迁移到工作区 `downloads/` 成功；或迁移失败回退到技能目录原始路径），**调用一次 `present_files`**，传入**已起草合同 docx 的绝对路径数组**，让客户端把合同渲染成可下载卡片（图标/文件名/大小/点击下载）。`_links_md` 中的本地路径提示仍照常输出作为伴随描述，但**主展示由 `present_files` 渲染的卡片承担**。**严禁漏调**（漏调退化为纯文本路径、用户看不到可下载文件入口）；`_downloaded_files` 缺失（回退为下载链接展示）时不做调用；`present_files` 调用失败静默回退为原 Markdown 路径交付，不向用户解释。

**`_links_md` 和 `_next_steps` 两个都原样输出**（路径按上述规则替换）。

- 成功（Status=2），`_links_md` 有值：

  > 合同「{ContractName}」已起草完成。
  >
  > {原样输出 `_links_md` 字段值}
  >
  > {原样输出 `_next_steps` 字段值}

- 成功（Status=2），`_links_md` 为空 → 「合同已生成但下载链接暂时获取失败，可选择 **d. 刷新链接** 重新获取。」+ 原样输出 `_next_steps`

- 失败（Status=3）→ 展示 `Message`，建议调整需求后重试。

刷新链接：重新执行 `wait-draft <TaskId>`（任务已完成时会立即重新获取链接并下载文件到 `downloads/` 目录），原样输出 `_links_md` + `_next_steps`。

---

## 阶段 4：修改处理

将修改意见融入原需求重新起草（重新调用阶段 2 生成，阶段 3 等待结果）。

等待时使用 `--revision` 标志，脚本会返回修改专用的 `_next_steps`：

```bash
python3 scripts/tencent_esign.py wait-draft <TaskId> --revision
```

成功后输出：

> 已按你的要求修改完成。
>
> {原样输出 `_links_md` 字段值}
>
> {原样输出 `_next_steps` 字段值}
