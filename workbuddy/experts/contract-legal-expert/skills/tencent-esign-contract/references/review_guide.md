# 合同审查 — 详细操作指南

本文档为合同审查的详细操作指南，由 SKILL.md 引用。执行审查流程时阅读本文档。

## 阶段 0：开通状态（仅 B 端）

**先判身份**（`DescribeUserIdentity.IsCSide`）：

| 身份 | 做法 |
|------|------|
| **B 端**（`false`） | 调 `DescribeRiskIdentificationServiceStatus`：`OpenTime` 缺失 / `-1` / `0` 均视为未开通 → 按 `python3 scripts/guide.py ai review --state not_opened --url <CreateContractReviewWebUrl>` 输出开通话术后**停止**，不发起任务 |
| **C 端**（`true`） | **跳过本节**，直接视为已开通，进入阶段 1；不调 `DescribeRiskIdentificationServiceStatus`、不输出开通引导 |

> C 端没有企业「开通服务」概念，输出开通引导会误导用户。

---

## 阶段 1：引导上传

**识别输入类型**，然后按对应方式处理：

- **具体文件路径**：直接进入文件验证流程。
- **目录路径**（如 `test-file/review/`、`~/contracts/`）：`ls <目录>` 列出文件，筛选 `.pdf`、`.docx`、`.doc`，向用户确认「找到以下 N 份文件，确认吗？」后上传。路径名本身（包含 `review`、`contract` 等英文词）不影响意图判断，关键是用户要求「审查/检查」这些文件。
- **未提供路径**：引导「请提供合同文件路径（PDF/Word，最多 5 份，每份 ≤10M），也可提供目录路径。」

**不支持的格式**：如果扩展名不在 `.pdf`、`.docx`、`.doc` 内，告知用户转换为 PDF 或 Word 后再提供，**不要尝试自行转换**。

审查尺度（默认不问，除非用户主动提及）：`0` 严格（默认）、`1` 中立、`2` 宽松。

**先判通道**：MCP 通道上传前**必须**先调 `CreateUploadToken` 取新 `accessToken`，再 `mcp_bridge.py upload`（见 `references/mcp_channel.md` §五），创建任务也改用同名 Tool；下文 `tencent_esign.py call` 命令**仅用于脚本通道**（`kind=unknown`）。

上传文件后创建任务：

```bash
python3 scripts/tencent_esign.py call CreateBatchContractReviewTask '{"ResourceIds":["<id1>","<id2>"],"PolicyType":0}'
```

返回 `TaskIds` 数组，每个文件对应一个 TaskId，取出完整数组备用。

> **注意**：`TaskIds` 数组只在 `review-batch` 整体传入（内部会逐条轮询、逐个取链接）；`wait-review`、`review-progress-url`、`DescribeContractReviewWebUrl` 等单任务接口只接受**一个** TaskId 字符串，不要把数组传进去。

## 阶段 2：等待所有文件审查完成

**轮询必须使用 `review-batch` 一次性处理全部任务**，不要用 `wait-review` 逐个轮询（会导致后续任务结果丢失）。`review-batch` 只返回风险计数与链接；全部完成后，再在阶段 3.1 对每个成功任务执行 `wait-review <task_id>` 取风险详情（此时任务已完成，`wait-review` 立即返回，不会重复轮询）：

```bash
python3 scripts/tencent_esign.py review-batch '["yD1xxx","yD2xxx"]' '["合同A.pdf","合同B.docx"]'
```

第二个参数为文件名列表（与 TaskIds 顺序一一对应），用于在结果中显示友好的文件名而非 TaskId。文件名从上传步骤获取（即用户提供的原始文件名）。

审查通常需要 1-3 分钟，长文档可能更久。如果用户希望查看进度，对**每个** task_id 单独调用一次：

```bash
python3 scripts/tencent_esign.py review-progress-url yD1xxx
```

`review-progress-url` 一次只接受**一个** TaskId，不能传 `TaskIds` 数组（传多个会直接报错，脚本不会自行取第一个，避免把 A 文件的链接当成 B 文件的返回）。

## 阶段 3：展示所有文件的审查结果

> **来源标识（硬约束）**：本节表头与「审查尺度」字段**只适用于云端审查任务**。输出前必须确认本次有云端 `task_id`、数据来自云端接口返回。**没有云端任务时（未连接连接器、接口失败、或 agent 自行阅读文件），禁止输出本节表头、禁止使用审查尺度字段、禁止把本地分析写成审查结论**；只能按「运行通道」输出授权话术或如实说明失败。

`review-batch` 返回结构（`failed: true` 的任务不影响其他文件）：

```json
{
  "results": [
    {
      "task_id": "yD1xxx",
      "failed": false,
      "total_risk_count": 5,
      "high_risk_count": 2,
      "_links_block": "📊 [在线查看...]\n📝 [下载批注...]\n📋 [下载摘要...]"
    },
    {
      "task_id": "yD2xxx",
      "failed": true,
      "error": "审查失败原因"
    }
  ],
  "_links_output": "（所有文件链接拼好的完整块）"
}
```

审查完成后必须依次输出以下 3 部分，缺一不可（尤其是风险详情——这是用户最关心的核心内容）：

### 3.1 逐文件获取并展示风险详情（必须输出）

对每个 `failed == false` 的文件依次执行：

```bash
python3 scripts/tencent_esign.py wait-review <task_id>
```

`wait-review` 输出分为两部分：
1. **第一行 JSON**：含 `_has_more`、`_total` 等元数据（用于判断是否有更多）
2. **后续纯文本**：已预渲染好的概览 + Markdown 风险表格（含翻页提示）

**展示规则**：

1. 输出「文件 {序号}（{文件名}）：」作为标题
2. 按以下格式展示风险详情：

   - **概览**：「共发现 **{TotalRiskCount}** 项风险，其中高风险 **{HighRiskCount}** 项。」
   - **风险列表**（对 `Response.Risks` 数组按等级排序：高风险 → 中风险 → 低风险 → 提示）：

     | 序号 | 风险名称 | 等级 | 原文 | 描述 | 修改建议 |
     |------|----------|------|------|------|----------|

     每行对应 `Risks` 数组中的一个 dict 元素，字段映射：`risk["RiskName"]` → 风险名称、`risk["RiskLevel"]` → 等级、`risk["Content"]` → 原文、`risk["RiskDescription"]` → 描述、`risk["RiskAdvice"]` → 修改建议

3. **折叠规则**：风险项**超过 10 条**时，先展示高风险项（排序后第一批），**其余折叠**，并**主动追问用户**是否需要查看完整列表；用户确认后使用 `--offset` 翻页展示其余。

> 说明：以上概览与表格由 `wait-review` 预渲染输出（含排序、截断、翻页提示），模型只需将返回的纯文本部分**原样输出**。

**用户要求查看更多**时，使用 `--offset` 翻页：

```bash
python3 scripts/tencent_esign.py wait-review <task_id> --offset 10
```

原样输出 JSON 后面的纯文本部分。

### 3.2 所有文件的链接

**输出前先迁移文件**：若返回结果含 `_downloaded_files`（批注文件 / 摘要 Excel 已由脚本自动下载到技能目录 `downloads/`），按 `references/common_guide.md`「文件下载与迁移」移动到当前工作区的 `downloads/` 子目录，并把 `_links_output` 中的原始路径替换为迁移后的最终路径；`_downloaded_files` 缺失时跳过迁移。

**🪟 必须在交付文本输出前调用 `present_files`**：`_downloaded_files` 非空时（迁移成功用最终路径，迁移失败回退技能目录原始路径），调用一次 `present_files`，传入所有批注文件与摘要 Excel 的绝对路径数组，由客户端渲染为可下载卡片（详见 `common_guide.md`「文件卡片渲染」）；`_downloaded_files` 缺失（回退为下载链接）时不调用；调用失败静默回退为 Markdown 路径交付，不向用户解释。

把顶层 `_links_output` 字段**原样输出**（路径按上述规则替换）。每个成功文件固定 3 行（①在线查看、②带批注文件、③摘要 Excel）。

若某行显示「获取失败」，告知用户选择刷新链接重试。

### 3.3 结尾引导

所有文件展示完毕后，原样输出 `review-batch` 返回的 `_next_steps` 字段值。

刷新链接：重新执行 `review-batch '<原来的 task_ids JSON 数组>' '<文件名列表>'`，把 `_links_output` 原样输出。

查看审查记录：执行 `review-list-url`，原样输出返回的 `_links_md`，再附模板 B。

## 阶段 4：获取审查列表（用户主动查询）

用户主动输入「审查列表」「审查记录」「审查历史」时，无需先执行审查流程。

**三步，一步不能少**：

1. 鉴权后执行取链接命令：

```bash
python3 scripts/tencent_esign.py review-list-url
```

2. 命令已内置渲染，返回 `_links_md` 字段；
3. **输出 `_links_md` 这一句 + 模板 B**（问卷链接 → B/C 端导流句 → 妥善保管提醒，见 `references/common_guide.md`「结尾模板」；正文链接文字固定为「点击链接」）：

```
您可立即[点击链接](<WebUrl>)，进入腾讯电子签，查看您的合同审查历史记录🌹
```

**⛔ 三个禁止**（实测出现过走偏）：

| 禁止行为 | 表现 | 为什么错 |
|---|---|---|
| 跳过命令、直接给 Tool/接口返回的裸 URL | 输出 `https://embed.qian.tencent.com/ai-contract-review?embed=1&code=…&embedType=CONTRACT_REVIEW&…` 这类长链接 | 用户看到一串参数，不知道是什么；话术也不是产品定稿文本 |
| 改写话术 | 把「您可立即点击链接，进入腾讯电子签…」改成自己的说法 | 话术为产品定稿，逐字输出 |
| 补充页面说明或建议 | 加「这个页面按时间列出…」「几点说明」「需要我帮你…吗」 | 列表意图只要入口，页面有什么功能不由我们解释 |

> 判断标准：正文**只有一句话 + 一个链接**，其后仅附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。多出来的其他说明、要点、追问都属于越界。

---

## 阶段 4b：审查要点清单（用户主动查询）

用户问「审查要点」「审查清单」「清单列表」「有哪些审查要点」「审查要点管理」时走本节，**不需要先上传文件**。

**MCP 通道 —— 必须三步，一步不能少**：

1. 调对应 Tool 取 `WebUrl`；
2. **执行** `guide.py entry <key> --url '<WebUrl>'`；
3. **输出 `_guide_md` 一句话 → 再附模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。

| 意图 | Tool | `guide.py entry` key |
|------|------|----------------------|
| 清单列表 | `DescribeContractReviewChecklistsWebUrl` | `checklist-list` |
| 新建清单 | `CreateContractReviewChecklistWebUrl` | `checklist-create` |
| 清单详情（必填 `Id`） | `DescribeContractReviewChecklistWebUrl` | `checklist-detail` |

```bash
echo '<Tool 返回>' | python3 scripts/guide.py entry checklist-list --url '<WebUrl>'
```

- ⛔ **禁止把 `WebUrl` 裸贴出来**：它形如 `https://embed.qian.tencent.com/ai-contract-review?embed=1&code=…&channel=TENCENTCLOUD&embedType=CONTRACT_REVIEW&action=…`，又长又容易被截断，必须由脚本包装成 `[审查要点清单列表页](…)`。
- ⛔ **禁止补充页面说明**：不要写「说明：审查要点清单是「审查要点模板」…」「配置好清单后可在审查任务里关联清单 ID」这类解释，也不要追加使用建议。
- ⛔ **禁止把两条链接拼成一段**：一次只给一个入口；用户同时要两个入口时，各输出一句独立话术，不要合并。
- 页面打不开时，改用 `guide.py base workspace` 给企业工作台入口（仅 B 端），**不要编造控制台里的具体路径**。
- 脚本通道（`kind=unknown`）没有该 Tool，说明「清单管理请在企业控制台查看」并给 `guide.py base workspace`。
- 可选入参 `Option.disableCreateChecklist=true` 可隐藏页面上的「新建清单」入口——仅在用户明确说「只想看已有清单，不要新建入口」时传，否则不传。

**相关能力边界**：

| 用户意图 | 走哪里 |
|---|---|
| 「有哪些审查要点 / 清单列表」 | 本节：`DescribeContractReviewChecklistsWebUrl` → 列表页 |
| 「新建一个审查要点清单」 | `CreateContractReviewChecklistWebUrl` → 新建页 |
| 「看看某个清单的内容」（有清单 ID） | `DescribeContractReviewChecklistWebUrl`（必填 `Id`）→ 清单详情页 |
| 「用这个清单审查合同」 | 在 `CreateBatchContractReviewTask` 里传 `ChecklistIds` + `EnableGeneralChecklist`（见 `api_params_schema.md`） |
| 「审查记录 / 审查历史」 | 阶段 4：`DescribeContractReviewTaskListWebUrl`，**不是**清单页 |
| 嵌入页打不开 | `guide.py base workspace` 给企业工作台入口 |

> 清单（checklist）是「审查要点模板」，与「审查记录」是两回事，不要混用入口。

---

## 阶段 5：重新审查（可选）

引导补充审查方向，将要求写入 `Comment` 字段：

```bash
python3 scripts/tencent_esign.py call CreateBatchContractReviewTask '{"ResourceIds":["<同一批文件的id>"],"PolicyType":0,"Comment":"用户补充的审查要求"}'
```

取新返回的完整 `TaskIds` 数组，重新执行 `review-batch` 进入阶段 2→3 流程。

## 阶段 6：按建议重新起草（可选）

整合风险建议为起草需求，追问「还有其他补充吗？没有请回复「立即起草」」，确认后进入合同起草流程。

---

## 多次批次审查 · 余额不足处理

多次调用 `CreateBatchContractReviewTask`（如分批审查多份合同）时，若后续某次调用返回 `FailedOperation.BalanceNotEnough`：

- 已完成任务的预渲染结果：**尚未展示的按脚本输出原样带出，已展示过的不重复输出**
- **立即停止**后续调用，不展示接口 `Error.Code`/`Error.Message`
- 按 `references/billing_guide.md`「话术 A-部分完成」输出**固定话术**（逐字复制，禁止改写）
