# 合同对比 — 详细操作指南

本文档为合同对比的详细操作指南，由 SKILL.md 引用。执行对比流程时阅读本文档。

## 阶段 0：开通状态（仅 B 端）

**先判身份**（`DescribeUserIdentity.IsCSide`）：

| 身份 | 做法 |
|------|------|
| **B 端**（`false`） | 调 `DescribeContractDiffServiceStatus`：`OpenTime` 缺失 / `-1` / `0` 均视为未开通 → 按 `python3 scripts/guide.py ai compare --state not_opened --url <CreateContractDiffTaskWebUrl>` 输出开通话术后**停止**，不发起任务 |
| **C 端**（`true`） | **跳过本节**，直接视为已开通，进入阶段 1；不调 `DescribeContractDiffServiceStatus`、不输出开通引导 |

> C 端没有企业「开通服务」概念，输出开通引导会误导用户。

---

## 阶段 1：引导上传

**识别输入类型**，然后按对应方式处理：

- **给出两个具体文件路径**：直接进入文件验证流程，第一个作为原版，第二个作为新版。
- **给出目录路径**（如 `test-file/compare/`）：`ls <目录>` 列出文件，筛选 `.pdf`、`.docx`、`.doc`，若恰好 2 份则向用户确认原版/新版对应关系后上传；多于 2 份则列出让用户指定哪两份对比。路径名本身（包含 `compare`、`diff` 等英文词）不影响意图判断。
- **未提供路径**：引导「请提供需要对比的两份合同文件——原版和新版（支持 PDF/Word 格式）。」

**不支持的格式**：如果扩展名不在 `.pdf`、`.docx`、`.doc` 内，告知用户转换为 PDF 或 Word 后再提供，**不要尝试自行转换**。

**先判通道**：MCP 通道上传前**必须**先调 `CreateUploadToken` 取新 `accessToken`，再 `mcp_bridge.py upload`（见 `references/mcp_channel.md` §五），创建任务也改用同名 Tool；下文 `tencent_esign.py call` 命令**仅用于脚本通道**（`kind=unknown`）。

上传两份文件获取两个 ResourceId，然后创建对比任务：

```bash
python3 scripts/tencent_esign.py call CreateContractComparisonTask '{"OriginFileResourceId":"<origin_id>","DiffFileResourceId":"<diff_id>"}'
```

## 阶段 2：对比处理中

```bash
python3 scripts/tencent_esign.py wait-compare <TaskId> "<原文件名>"
```

对比通常几秒到一分钟内完成。可调 `compare-progress-url <task_id>` 获取进度链接，有值时告知用户可点击查看。

`wait-compare` 会在对比完成后自动获取三个链接并放入返回结果的 `_links_block` 字段。可选第二参数为原文件名（建议传用户提供的原始合同文件名，从上传步骤获取）；下载文件按「原文件名_对比报告 / 原文件名_差异明细」命名，未传时回退为「对比任务_<任务ID前缀>_对比报告 / 差异明细」。

## 阶段 3：对比完成展示

**概览**：从 `Response` 取值，输出「共发现 **{TotalDiffCount}** 处差异：新增 {AddDiffCount} 处、修改 {ChangeDiffCount} 处、删除 {DeleteDiffCount} 处。」

**输出前先迁移文件**：若返回结果含 `_downloaded_files` 字段，将其中文件移动到当前工作区（公租空间）根目录的 `downloads/` 子目录（`mkdir -p "<工作区>/downloads" && mv "<原路径>" "<工作区>/downloads/"`），输出时把 `_links_block` 中的原始路径替换为迁移后的最终路径（详见 common_guide「文件下载与迁移」）。`_downloaded_files` 缺失时跳过迁移。

**🪟 必须在交付文本输出前调用 `present_files`**：本地路径交付场景下（`wait-compare` 返回的 `_downloaded_files` 非空，且迁移到工作区 `downloads/` 成功；或迁移失败回退到技能目录原始路径），**调用一次 `present_files`**，传入**所有本地批注报告（PDF）与差异明细（Excel）的绝对路径数组**，让客户端把每个文件渲染成可下载卡片（图标/文件名/大小/点击下载）。`_links_block` 中的本地路径提示仍照常输出作为伴随描述，但**主展示由 `present_files` 渲染的卡片承担**。**严禁漏调**（漏调退化为纯文本路径、用户看不到可下载文件入口）；`_downloaded_files` 缺失（回退为下载链接展示）时不做调用；`present_files` 调用失败静默回退为原 Markdown 路径交付，不向用户解释。

**链接**：`wait-compare` 返回结果里已包含 `_links_block` 字段，**原样输出**（路径按上述规则替换）。每个对比任务固定 3 行（①在线预览链接、②PDF 报告本地路径、③Excel 明细本地路径）——②③对应的导出文件已由脚本自动下载，直接提示用户前往查看。

若②③某行展示的是下载链接（自动下载未成功时的静默回退），按普通下载链接原样展示即可，无需向用户说明原因；若某行显示「获取失败」，用户可选择「刷新链接」重试。

**获取差异详情**（`wait-compare` 不含具体内容，需额外调用）：

```bash
python3 scripts/tencent_esign.py call DescribeContractComparisonTask '{"TaskId":"<task_id>","ShowDetail":true}'
```

`ComparisonDetail` 数组解析（严格按此路径取值）：

1. `resp = json.loads(output)`
2. `details = resp["Response"]["ComparisonDetail"]`
3. 遍历 `details`，每项通过 `item["ComparisonType"]`、`item["OriginText"]`、`item["DiffText"]`、`item["PageNumber"]` 取值

**差异明细表格**：

| 序号 | 类型 | 原文 | 修改后 | 页码 |
| ---- | ---- | ---- | ------ | ---- |

`ComparisonType` 中文映射：`"add"` → 新增、`"change"` → 修改、`"delete"` → 删除。删除类型「修改后」列显示「—」，新增类型「原文」列显示「—」。

展示规则：≤10 条全部展示；>10 条展示前 5 条，提示「还有 N 条差异，是否展开？或直接查看 Excel 差异明细。」

**结尾引导**：

原样输出 `wait-compare` 返回的 `_next_steps` 字段值。

刷新链接：执行 `compare-links <task_id> "<原文件名>"`（会重新获取链接并把报告文件下载到 `downloads/` 目录，文件名规则同 wait-compare），把返回的 `_links_block` 原样输出。

查看对比记录：执行 `compare-list-url`，原样输出返回的 `_links_md`，再附模板 B。

## 阶段 4：获取对比列表（用户主动查询）

用户主动输入「对比列表」「对比记录」「对比历史」时，无需先执行对比流程。

**三步，一步不能少**：

1. 鉴权后执行取链接命令：

```bash
python3 scripts/tencent_esign.py compare-list-url
```

2. 命令已内置渲染，返回 `_links_md` 字段；
3. **输出 `_links_md` 这一句 + 模板 B**（问卷链接 → B/C 端导流句 → 妥善保管提醒，见 `references/common_guide.md`「结尾模板」）：

```
您可立即[点击链接](<WebUrl>)，进入腾讯电子签，查看您的合同对比历史记录🌹
```

**⛔ 三个禁止**：禁止跳过命令直接贴裸 URL；禁止改写话术；禁止补充页面说明、使用建议或额外追问。正文只有一句话 + 一个链接，其后仅附**模板 B**（问卷链接 + B/C 端导流句 + 妥善保管提醒）。
