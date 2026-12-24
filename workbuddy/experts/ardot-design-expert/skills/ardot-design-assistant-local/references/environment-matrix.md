# 环境适配明细 / Environment Matrix

`SKILL.md` 里「可移植性」「宿主注入加载门」「五处实测纠正」「宿主注入指令块」四节的**明细**都在这里。
入口只留判定句——**判定在 SKILL.md，细节在本文件**，避免每次任务都全量读一遍环境说明。

**本文件只在以下情况才需要读**：宿主注入了 `ardot-design-core`（要查跳过清单）、宿主注入了 `<ardot_*>` 指令块（要查行为）、或怀疑某条写法是失效遗留（要查实测纠正）。

---

## §1 宿主注入跳过清单（`ardot-design-core` 同时在场时）

宿主可能注入一套设计核心技能 + 领域技能，与本包部分 reference **内容重叠**（另有若干仅差本地化路径改写）。
两套同时进上下文会导致规则打架（模型看到"两套都说对"）并白烧 100KB+ 上下文。
宿主还可能提供只做家族分诊的路由技能——它与 `SKILL.md`「家族分诊」一节等价，**不需要读**。

**判定顺序**：

1. 检查是否已注入 `ardot-design-core`（宿主指令块或已加载技能列表中出现它）。
2. **未注入**（其他 IDE / 其他模式）→ 按 `SKILL.md`「Reference Files」正常加载全部所需 reference。
3. **已注入** → 按下面两张表执行：左列跳过（用宿主版本），右列仍须读本包。

| 可跳过（内容重叠，用宿主版本即可） | 仍须读本包（本包独有 / 更严格，**跳过会丢规则**） |
|---|---|
| `ardot-schema.md` · `effects-guide.md` · `apply-variables-tool-usage.md` · `guidelines-web-app.md` · `guidelines-mobile-app.md` · `guidelines-table.md` · `guidelines-slides.md` · `guidelines-code.md` · `guidelines-tailwind.md` · `extract-style-guide-from-web.md` · `references/miora/**` | **`design-rules.md`**（本地扩充 40KB + wrap 网格 + 空区/阻断性缺陷规则）· **`design-variables.md`**（Bind Before Build + 读回口径）· **`style-guide.md`**（字体回退）· **`component-instance.md`** · **`shared-styles.md`** · **`batch-edit-tool-usage.md`**（`G()` placeholder-only）· **`ardot-workflow.md`** · **`slides-workflow.md`**（Research 门）· **`design-to-code-workflow.md`** · **`guidelines-landing-page.md`**（Section Selection 硬门）· **`guidelines-poster.md`**（1.6.4 起为分叉：§8 多尺寸 + §8.3 ImageGen 改写，宿主那份仍是失效的 `text_to_image` 链路）· **`design-mode-equivalents.md`** · **`poster-multisize-pipeline.md`** · **`guidelines-logo.md`** · **`design-review-workflow.md`** · **`code-review-workflow.md`** · **`slides-agent-teams-workflow.md`** · **`style-guide-tags.md`** |

> ⚠️ 重叠文件**冲突时一律以本包为准**——本包规则更严格，且已修正若干失效写法。
> 规则源的新增内容不会自动进来；维护者按仓库内的 `PROVENANCE.md` 合并（`bash tools/sync-check.sh` 检测漂移）。

---

## §2 宿主注入指令块（宿主可能注入；**出现即服从**）

| 指令块 | 行为 |
|---|---|
| `<ardot_file_directive action="create">` | 首个画布动作**只发一次** `create_design`，然后继续。严禁二次调用"确认是否建成功" |
| `<ardot_file_directive action="open">` | **只发一次** `open_design(fileUrl/ID)`，然后继续 |
| `<ardot_file_directive action="ambiguous">` | 用户用了"创建 / 做一个"但**没有设计意图**（如"建个 CNB issue"）。**不要**建文件，先问用户确认 |
| `<ardot_image_gen mode="ai">` | 本任务图片走**真图**：`ImageGen` / `mcp-miora` 出图 → `register_assets` → PUT 上传 → `upload_images` 绑定 fill（成品 / 交付稿） |
| `<ardot_image_gen mode="placeholder">` | 本任务所有图片用 `G(node, "placeholder", "<短标签>")`（草稿 / 线框，不消耗生图预算） |
| `<ardot_design_style>` 风格模板 | 按注入说明拉取模板 md 作为视觉基底，**跳过** Step 4（`search_style_guide` / `build_style_guide`）；用户另有明确风格约束时，用用户约束覆盖冲突维度 |

> ⛔ **同一个任务最多一次 `create_design` 或 `open_design`。** 调用即视为已创建 / 已打开。
> 文件异步加载：调用后**等待**就绪再发其他 MCP 调用，不要与读操作并发。
> 确认文件 / 取 fileId 用 `fetch_file_info`，不是再调一次 create / open。
> 新建的空文件根 PageID 为 `0:1`，此时跳过 `fetch_editor_state`（无内容可读）。

**没有注入时**（其他 IDE / 日常办公 / 代码开发模式）**不等于每步都要问用户**：
三个块的默认判定、以及"什么情况下才该问"的边界，见 `references/design-mode-equivalents.md`。
该文件是注入块的等价物——行为一致，只是结论由本 skill 自己推。

---

## §3 五处实测纠正（与部分文档 / 旧描述不一致，以本文件为准）

| # | 错误写法 | ✅ 正确 |
|---|---|---|
| 1 | `G(node, "stock", ...)` / `G(node, "ai", ...)` / "`G()` 支持 `"ai"` 与 `"placeholder"` 两种模式" | `G()` **只接受 `"placeholder"`**（灰底 + 短标签占位块，prompt 写 **≤20 字符短标签**，用用户语言），**没有 `stock`，也没有 `ai`**。`batch_edit` 的 MCP schema 里 `type` 的枚举**只有 `"placeholder"` 这一个值**，服务端写死，补不了。真实图片走**生图 → 上传 → 绑定 fill** 三步：`ImageGen` 或 `mcp-miora` 出图 → `register_assets` 取 `uploadUrl` → HTTP PUT 上传 → `upload_images([{nodeId, filePath: downloadUrl}])` |
| 2 | `capture_screenshot({ screenShotDir: "..." })` | 当前 MCP **没有** `screenShotDir` 参数，只有 `fileUrl` + `nodeIds`。截图由工具返回可下载 URL，**下载并 Read 图片**才叫视觉验证；不要把截图写到磁盘任何目录 |
| 3 | 一次 `batch_edit` 塞满整页 | 每批 ≤ 25 ops，按逻辑区块拆 |
| 4 | `text_to_image(...)` / `edit_image(...)`，或"按 `ardot-poster` SKILL Step 5 出多尺寸母版" | **这两条链路都跑不通**：`text_to_image` / `edit_image` 在本通道**不是可调用工具**；`ardot-poster` SKILL 的「Step 5」**在任何环境都不存在**（上游 `skill-ardot-poster` 插件里没有这个 Step）。**官方 `posters` 规范 §8.3 原文写的就是这条失效链路**，照抄必然失败。多尺寸真图改走 `ImageGen`：一张母版 → 每尺寸 `ImageGen({image1: 母版, ...})` 派生 → `register_assets` → PUT → `upload_images`。可执行步骤见 `references/poster-multisize-pipeline.md` |
| 5 | 直接把 `fetch_guidelines` 返回的正文当执行稿照抄 | 官方原文**仍带失效示例**（如 `landing-page` 里的 `G(hero, "ai", ...)`、用 G 搜 Unsplash 图库）。`fetch_guidelines` 与本地 `guidelines-*.md` 冲突时**以本地工作副本为准**（工作副本已把失效段替换为可执行链路）。官方原文只作 diff 基线（快照在仓库 `tools/official/`，不随包分发） |

**ardot MCP 中不存在、禁止调用的工具**：`fetch_style_guide`、`fetch_style_guide_tags`、
`scan_all_unique_properties`、`substitute_all_matching_properties`。
（需要风格关键词灵感时，读本地 `references/style-guide-tags.md`，不要用不存在的工具。）

---

## §4 可移植性环境对照

本 skill **自包含**：全部规则、schema、工作流、类型指南都在 `references/` 里，不依赖任何外部技能。

| 运行环境 | 差异 | 本 skill 的行为 |
|---|---|---|
| **其他 IDE**（Cursor / Claude Code / Cline 等） | 无内置技能、无指令块；Ardot MCP 需自行连接 | 连上走 `SKILL.md` 全部流程；没连上走 Spec Mode |
| **WorkBuddy · 日常办公 / 代码开发模式** | Ardot MCP 可能未注入 | 按 `SKILL.md`「通道与能力探测」判定；拿不到画布工具则进入 **Spec Mode** |
| **宿主已注入同源设计技能** | 会额外提供一套设计规则与领域指南 | 按上方 §1 跳过清单：只读本包独有 / 更严格的部分 |

> 宿主可能预置一些结论（指令块），见 §2——**出现就服从，没出现也不影响主流程**。
