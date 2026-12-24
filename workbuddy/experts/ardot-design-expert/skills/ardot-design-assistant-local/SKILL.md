---
name: ardot-design-assistant-local
description: |
  Ardot 画布设计助手（自包含）：在 .ardot 文件上创建 / 修改 UI 界面、页面、布局、组件，
  以及设计稿转前端代码、设计↔代码双向校对、设计稿质量走查、网站风格提取、幻灯片生成、图标套装制作与验收。
  当用户说 "设计一个页面 / 屏幕"、"画一个落地页"、"做个 dashboard"、"修改这个设计"、"生成风格指南 / 设计系统"、
  "设计稿转代码 / 出码"、"生成幻灯片 / 演示文稿"、"一比一还原 / 复刻设计稿"、"导出为网页"、
  "对齐真实代码 / 校对设计稿 / 和代码对比一下"、"评审设计稿 / 走查"，或英文
  "design a page / screen", "create a landing page", "build a UI", "modify the design",
  "design to code", "generate slides", "pixel-perfect reproduction", "align design to code",
  "design review", "critique" 时使用；说 "做一套图标 / 画图标 / 图标家族 / 线性图标" 或
  "icon set / icon family / linear icons" 时同样使用。
  Triggers 覆盖中英文口语化表达。所有画布操作必须经过 ardot MCP 工具。
  本 skill 自带全部规则与工作流，不依赖任何外部 skill，可在任意支持 MCP 的 IDE 中独立运行。
metadata:
  version: "1.8.21"
  author: Sinclair
  license: MIT
  upstream: "WorkBuddy built-in design skills 5.12.3（2026-12-09 复核，规则无实质更新）"
  portability: "自包含。已在多个支持 MCP 的 IDE 中验证；MCP 通道名以运行时探测为准，不写死。"
---

# Ardot Design Assistant

在 `.ardot` 文件上完成设计任务的标准工作流。所有画布操作必须走 ardot MCP 工具。

## 可移植性（先读）

本 skill **自包含**：全部规则、schema、工作流、类型指南都在 `references/` 里，不依赖任何外部技能。

- **其他 IDE**（Cursor / Claude Code / Cline 等）：Ardot MCP 需自行配置 → 连上走本文件全部流程，没连上走 Spec Mode（文末），并在同轮附「Ardot MCP 接入引导」。
- **WorkBuddy · 日常办公 / 代码开发模式**：Ardot MCP 可能未注入 → 按下面「通道与能力探测」判定，拿不到画布工具则进 Spec Mode。
- **宿主已注入 `ardot-design-core`** → 执行下面的**宿主注入加载门**。

> 三类环境的差异对照、各环境已知坑：`references/environment-matrix.md` §4。

### 宿主注入加载门（同源技能同时在场时必读）

宿主可能注入一套设计核心技能 + 领域技能，与本包部分 reference **内容重叠**。
两套同时进上下文会导致规则打架（模型看到"两套都说对"）并白烧 100KB+ 上下文。
宿主若提供只做家族分诊的路由技能，它与本文件「家族分诊」一节等价，**不需要读**。

1. **未注入**（其他 IDE / 其他模式）→ 按本文件「Reference Files」正常加载全部所需 reference。
2. **已注入** → **只读本包分叉部分**：重叠的用宿主版本，本包独有 / 更严格的照读——漏读会丢规则。
3. 重叠文件**冲突时一律以本包为准**（本包规则更严格，且已修正若干失效写法）。规则源新增内容不会自动进来；维护者按仓库内 `PROVENANCE.md` 合并（`bash tools/sync-check.sh` 检测漂移）。

> **跳过清单的两张明细表**（哪些可跳过 / 哪些必须读）见 `references/environment-matrix.md` §1。
> 宿主可能预置一些结论（指令块），见「宿主注入指令块」——**出现就服从，没出现也不影响本流程**。

---

## 通道与能力探测（第一步，必做）

**不要假设通道名。** 不同环境 / 版本下 Ardot 会以不同命名空间暴露工具（历史出现过
`mcp__ardot__*`、`mcp__ardot-design__*`、`mcp__ardot-remote__*`），且**文件开关类工具
（`create_design` / `open_design`）与画布操作类工具可能不在同一命名空间**。

1. 找出当前会话所有 `mcp__ardot*` 前缀的命名空间。
2. 探测画布通道：**只用 `fetch_editor_state({ fileUrl })`**。
   - 正常返回 → 该命名空间即**画布通道**，固定使用，不再更换。
   - 报 `does not exist` → **通道是通的**，是 fileId 不对：找用户要正确链接，换命名空间无用。
   - `NO_ADAPTER` / 工具不存在 → 换下一个命名空间重试。
   - ⛔ **不要用 `fetch_file_info` 当探针**（1.8.4 实测更正）：它对**不存在的文件也返回 `success`**，只把 URL 回显一遍。用它探测会把"通道不通 / 文件不存在"误判成"一切正常"，之后每一步都建在错前提上。它只适合读文件名与权限，且**必须传 `fileUrl`**——schema 里是 `required`。工具描述写的"当前活动文件"不等于"可无参调用"，以 schema 为准。
3. **文件开关通道单独判定**：`create_design` / `open_design` 未必在画布通道下。
   - 有 → 可代用户建 / 开文件（异步，调用后等待就绪，用 `fetch_file_info` 确认）。
   - 都没有 → **不要**尝试代开代建，引导用户在 Ardot 编辑器中手动打开 / 新建 `.ardot` 文件。
4. 全部命名空间不可用 → 进入 **Spec Mode**（见文末「环境不可用 → 规格交付」），产出规格文档并询问用户下一步，**同轮附「Ardot MCP 接入引导」**（见文末，不阻塞交付）；**仅当用户明确拒绝文档时才终止**。

> 历史坑（勿复现）：早期版本写死过"`mcp__ardot-design__*` 是主通道、`mcp__ardot__*` 常 `NO_ADAPTER`"。
> 在部分环境里**恰好相反**（`ardot-design` 指向已禁用的 `127.0.0.1:50501` 本地路由，而 `ardot` 才是活通道）。
> 故此处一律以探测为准。

### 能力探测清单（一次探完，先报结论再动手）

通道只是第一项。**另外三项也要在开工前探明**，否则会按"应该具备"去假设，然后失败在半路。

| # | 探测项 | 怎么探 | 探到 → | 探不到 → |
|---|---|---|---|---|
| 1 | 画布通道 | `fetch_editor_state({ fileUrl })`；**勿用 `fetch_file_info`**（它不校验存在性） | 正常做设计 | Spec Mode（见文末） |
| 2 | 宿主指令块 | 会话里是否出现 `<ardot_file_directive>` / `<ardot_image_gen>` / `<ardot_design_style>` | 服从注入 | 按 `design-mode-equivalents.md` 的等价规则自判 |
| 3 | 真图能力 | `ImageGen`（或 `miora_*`）是否存在 | 生图 → `register_assets` → PUT → `upload_images` | 降级 `G(node,"placeholder",...)` + 交付时给出建议 prompt |
| 4 | Miora 工具集 | `miora_*` + `connect_cloud_service` 是否注册 | 走 `references/miora/` 家族 | 停止该路线并告知；**只出图**时用 ImageGen 兜底 |

探完在对话里记一行，给用户看，也给自己对齐后续分支：

```
能力：画布 ✅ / 指令块 ❌ / ImageGen ✅ / Miora ❌
```

⛔ **能力按探测结果算，不按环境假设算。** 不要因为"这个环境应该有"就假设 Miora / 风格模板可用，
也不要因为"这个环境大概没有"就假设画布不可用——两头都实测过会翻车。

---

## 五处实测纠正（与部分文档 / 旧描述不一致，以本文件为准）

| # | 错误写法 | ✅ 正确 |
|---|---|---|
| 1 | `G(node, "stock", ...)` / `G(node, "ai", ...)` / "`G()` 支持两种模式" | `G()` **只接受 `"placeholder"`**（灰底 + 短标签占位块，prompt ≤20 字符，用户语言）。**没有 `stock`，也没有 `ai`**——schema 枚举服务端写死补不了。真图走**生图 → `register_assets` → PUT → `upload_images` 绑 fill** |
| 2 | `capture_screenshot({ screenShotDir })` | 当前 MCP **没有** `screenShotDir`，只有 `fileUrl` + `nodeIds`。截图返回可下载 URL，**下载并 Read 图片**才叫视觉验证；不要写到磁盘任何目录 |
| 3 | 一次 `batch_edit` 塞满整页 | 每批 ≤ 25 ops，按逻辑区块拆 |
| 4 | `text_to_image` / `edit_image` / "按 `ardot-poster` Step 5 出多尺寸母版" | 本通道**均不存在**（`ardot-poster` 上游无此 Step，**官方 `posters` §8.3 原文写的就是这条失效链路**）。多尺寸走 `ImageGen` 母版派生，步骤见 `references/poster-multisize-pipeline.md` |
| 5 | 照抄 `fetch_guidelines` 返回的正文 | 官方原文**仍带失效示例**（`G(hero,"ai",...)`、用 G 搜 Unsplash）。与本地 `guidelines-*.md` 冲突时**以本地工作副本为准**；官方原文只作 diff 基线（`tools/official/`，不随包分发） |

⛔ **不存在的工具，禁止调用**：`fetch_style_guide`、`fetch_style_guide_tags`、`scan_all_unique_properties`、`substitute_all_matching_properties`。
（要风格关键词灵感时读 `references/style-guide-tags.md`。）

> 每条的上游出处、完整实测表述：`references/environment-matrix.md` §3。

---

## 宿主注入指令块（宿主可能注入；**出现即服从**）

| 指令块 | 行为 |
|---|---|
| `<ardot_file_directive action="create">` | 首个画布动作**只发一次** `create_design`，然后继续；严禁二次调用"确认是否建成功" |
| `<ardot_file_directive action="open">` | **只发一次** `open_design(fileUrl/ID)`，然后继续 |
| `<ardot_file_directive action="ambiguous">` | 用户说"创建 / 做一个"但**没有设计意图**（如"建个 CNB issue"）→ **不建文件**，先问 |
| `<ardot_image_gen mode="ai">` | 走**真图**：生图 → `register_assets` → PUT → `upload_images` 绑 fill（成品 / 交付稿） |
| `<ardot_image_gen mode="placeholder">` | 一律 `G(node, "placeholder", "<短标签>")`（草稿 / 线框，不消耗生图预算） |
| `<ardot_design_style>` 风格模板 | 按注入说明拉模板 md 作视觉基底，**跳过** Step 4；用户另有明确风格约束时用用户约束覆盖冲突维度 |

> ⛔ **同一任务最多一次 `create_design` 或 `open_design`**，调用即视为已完成，之后等就绪再发其他 MCP 调用（不与读操作并发）。
> 取 fileId 用 `fetch_file_info`，不是再调一次 create / open。新建的空文件根 PageID 为 `0:1`，此时跳过 `fetch_editor_state`。

**没有注入时**（其他 IDE / 日常办公 / 代码开发模式）**不等于每步都要问用户**——三块的默认判定与"什么情况下才该问"的边界见 `references/design-mode-equivalents.md`（注入块的等价物：行为一致，结论由本 skill 自推）。

---

## Reference Files

按需加载（在 Workflow 对应 Step 里用 Read **显式**读取）：

### 核心规则

| File | When to load |
|------|--------------|
| `references/design-rules.md` | **画布操作总纲** — 编辑原则、坐标、flexbox、文本、颜色、图标 / SVG、表格、图片、效果、排障、生成后校验、⛔ Forbidden Patterns。组件 / 变量 / 共享样式 / 属性 schema 四题本文件只留指针，细则以对应专用 reference（`component-instance.md` / `design-variables.md` / `shared-styles.md` / `ardot-schema.md`）为唯一事实来源 |
| `references/style-guide.md` | 视觉风格哲学 — 排版 / 配色 / 布局 / 表面处理 / 方差等级 / 反 AI 套路 / Bento 网格 / 创意弹药库。**Spec Mode 必读**（写规格第 4/5/9 节及单轮续做 HTML 前，见 `spec-mode.md` §二.7），与评审侧 `design-review-workflow.md` §2 同源 |
| `references/style-guide-tags.md` | `search_style_guide` 的**英文关键词灵感库**（按轴分组）。选词前读它，别凭空编 |
| `references/style-lexicon.md` | **风格词典**：20 个风格的「中文名 → 英文检索词 → 三条硬特征 → 配色取向 → 适用产品」+ 产品类型反查 + L1–L4 分层 + **4 个高频风格的 token 兜底**（极简 / 杂志排版 / 液态玻璃 / 新粗野）。用户说不清要什么风格时，先用它收敛到一个 L2 主风格，再取英文词去检索 |
| `references/anti-ai-slop-checklist.md` | **去 AI 味观感判据**：换 App 测试 + 三大来源（无品牌风格 / 均匀填满 / 缺视觉检查）+ 五维度约束句式 + 参考拆解 10 组模板。走查已有稿（`design-review-workflow.md` §2）或无画布出规格（`spec-mode.md` 第 4/9 节）时加载 |
| `references/canvas-expression-limits.md` | **画布表达边界与 C2D 排查线索**：坐标基准 / 字形冒充图标 / 图片染色 / 细描边 / 文本截断 / 截图缓存。坐标与 flexbox 以 `design-rules.md` 为准；后三条能力限制标「案例报告、未实测」，**仅作排查线索**，不得当能力结论或验收依据 |
| `references/effects-guide.md` | 复合视觉效果配方：玻璃拟态 / 霓虹发光 / 金属 / 渐变描边 / 虹彩 / 新拟态。**动手画之前必读**（参数格式与常规预期不同） |
| `references/ardot-schema.md` | **属性 schema 唯一事实来源**：Node Types / Property Mixins / Node→Mixin 组合 / 属性默认值省略优化 |
| `references/design-mode-equivalents.md` | **无宿主指令块时的行为等价物**：`<ardot_file_directive>` / `<ardot_image_gen>` / `<ardot_design_style>` 三块的默认判定表、"何时才该问用户"的边界。**注入缺失时必读** |

### 专项能力

| File | When to load |
|------|--------------|
| `references/component-instance.md` | 组件 / 实例 / 变体：属性定义、绑定到节点、实例上改属性、嵌套实例覆盖文本、隐藏可选子节点。**改任何 INSTANCE / COMPONENT / COMPONENT_SET 之前必读** |
| `references/design-variables.md` | 变量绑定与解绑、`apply_variables`、节点 `variableModes`（主题 / 密度）切换 |
| `references/shared-styles.md` | 共享样式绑定 `textStyleId` / `fillStyleId` |
| `references/batch-edit-tool-usage.md` | **`batch_edit` 完整操作手册**（I/U/C/M/D/G 语法、常见错误属性、字号字重对齐枚举）。**每次用 `batch_edit` 都要读** |
| `references/apply-variables-tool-usage.md` | `apply_variables` 使用手册。每次用 `apply_variables` 都要读 |
| `references/icon-production.md` | **图标取源与验收判据**：源优先级 / 选中态四选一（形状·承载·重量·装饰）/ 描边→面性的唯一做法 / 尺寸与光学 / 三指标量化阈值 / 反模式。**画任何图标之前必读**（配套 `scripts/icon-audit.py`） |

### 工作流

| File | When to load |
|------|--------------|
| `references/ardot-workflow.md` | 端到端流程示例（新建 / 修改 / 全局换肤 / 建变量 / 表单）与详细操作语法 |
| `references/slides-workflow.md` | 幻灯片 / 演示文稿 — 标准 5 阶段流程 |
| `references/slides-agent-teams-workflow.md` | 幻灯片 — Agent Teams 协作流程（质量更高但更慢、更费 token；作为选项提供给用户） |
| `references/design-to-code-workflow.md` | 设计 → 前端代码（含 Phase 0 平台澄清、导出、映射、本地预览、双证据终验） |
| `references/extract-style-guide-from-web.md` | 网站 → 设计指南提取 |
| `references/code-review-workflow.md` | 设计↔代码**双向**校对：**模式 A** 代码→设计稿 还原度评审 + **模式 B** 设计稿→代码 反向对齐（双证据硬门） |
| `references/design-review-workflow.md` | 设计稿**本身**质量走查（6 维评分卡 + 硬指标计数 + WCAG 对比度 + 状态机）。**含 HTML 单页评审分支**（§0·5：无画布时用 CSS 声明 + spec token 与无头浏览器截图凑齐双证据，不靠裸眼查源码） |
| `references/redesign-protocol.md` | **改版 / 现代化 / 翻新存量稿**：三模式判定 → 动手前审计 → 保留红线 → 7 级现代化杠杆（一次一级）→ 样板确认 → 对账验收 |
| `references/multiscreen-flow-workflow.md` | **多屏产品流程设计**：需求 → 页面清单（Phase A）→ 流程状态屏（Phase B）→ 画布排布（Phase C）→ 衔接对账（Phase D）。含 §一·五 平台适配表（Web 后台 / 小程序 / App / 多页官网 / 桌面大屏）、角色列与规模档位。用户给的是「一整套页面 / 一个产品全流程」而非单页时必读 |
| `references/spec-mode.md` | **画布不可用时的规格交付**：9 节文档结构 + 收尾三问 + 质量门 + **§四·五 HTML 单页 H1–H5 交付验证门**（无 Ardot MCP 时必读；单轮续做 HTML 时必须走完 H1–H5 才能交付） |

### 类型指南

| File | 触发 |
|---|---|
| `references/guidelines-landing-page.md` | 落地页 / 营销页 |
| `references/guidelines-web-app.md` | Web App（默认） |
| `references/guidelines-mobile-app.md` | 移动端 / App |
| `references/guidelines-table.md` | 表格 / 数据密集 |
| `references/guidelines-slides.md` | 幻灯片 |
| `references/guidelines-poster.md` | **通用**海报 / 封面 / banner / 电商主图 / 展架（画布内可编辑交付物）。§0 硬约束 + §3 的 13 个 Layout Contract + §8 多尺寸一致性 |
| `references/poster-multisize-pipeline.md` | **海报多尺寸套图**（同一 brief 出 ≥2 尺寸）：中国主流投放尺寸表（公众号 2.35:1 / 小红书 3:4 / 朋友圈 1:1 / 电商 1:1 / 抖音 9:16）+ 小画布排版档位 + 母版派生 + 跨尺寸审计。**出第二张图之前必读**——每个尺寸独立生成会全盘漂移 |
| `references/guidelines-logo.md` | **Logo / 标识 / 品牌标志**落地（画布内可编辑稿）。⚠️ 非官方标准（官方 8 个 topic 无 logo），含"无布尔运算、禁止手写 path"等能力边界 |
| `references/livestream-poster/overview.md` | **直播海报**（生图底图 + 画布排版；含 3 条风格工作流 + 自适应尺寸 + 人物尺寸控制 + DSL 合成）。先读它再进`workflows/` |
| `references/guidelines-code.md` | 转代码（+ `references/guidelines-tailwind.md` 若用 Tailwind） |

> 官方 `fetch_guidelines` 的原文**仍带失效示例**（如 `G(hero, "ai", ...)`、用 G 搜 Unsplash），
> 所以**执行一律读上表的 `guidelines-*.md` 工作副本**，不要照抄工具返回的正文。
> 维护者可在仓库 `tools/official/` 查看官方原文快照做 diff——**该目录不随包分发**，故不在此索引。

### 生成媒体（Miora 家族）

>⛔ **先读环境护栏**：`references/miora/creative-core.md` 开头有「环境前置检查」。
> `miora_*` MCP 工具**是否可用取决于当前会话有没有注入这套工具，不按 IDE / 模式预设**——
> 探测不到就立即停止 Miora 路线并告知用户，**不要伪造产物**。Ardot 画布路线不受影响。

| File | 触发 |
|---|---|
| `references/miora/creative-core.md` | **Miora 底座，必先读**：意图识别、参数契约、费用边界、画布交付、质量门 |
| `references/miora/brand/overview.md` + `brand-logo.md` / `brand-mascot.md` / `brand-full-package.md` / `ip-materials.md` | Logo、吉祥物 / IP 角色、品牌VI 全案、IP 物料延展 |
| `references/miora/image/overview.md` + `ecommerce-detail.md` / `series-consistency.md` | 电商详情图、App 图标、插画、游戏原画、系列一致性 |
| `references/miora/video/overview.md` + `short-video.md` | 短视频、动效|

### 家族分诊（不确定交付形态时先问）

「海报 / 封面 / 图标 / banner」两个家族都能做，**按交付形态而非名词判断**：

| 想要什么 | 走哪 | 理由 |
|---|---|---|
| 还要能改的设计稿（活字、可重排、可出码） | **Ardot 家族** | 见上文「类型指南」 |
| 成品像素，直接发布不复改 | **Miora 家族** | 见上文「生成媒体」 |
| 视频 / 动效 | **Miora 家族**（永远） | Ardot 无视频能力 |
| 信号不明 | **问一句** | 猜错 = 白烧生成费或交付不可用文件 |

> `fetch_guidelines` 可用时与本地 `guidelines-*.md` 的取用顺序，见上方「五处实测纠正」第 5 条——**以本地工作副本为准**。

---

## Standard Workflow

> **checkpoint 约定**：每完成一个 Step，立即在对话里记一条「✅ 已完成 Step N」。
> 中途取消 / 中断时可直接从断点续跑，无需重做。

### Step -1: 意图分流（别对着问候探测 MCP）

| 用户说什么 | 怎么做 |
|---|---|
| 问候 / "你能做什么" / 功能咨询 | **正常回答，不探测通道、不建文件、不写规格**。一段话 + 2–3 个具体例子 |
| 设计任务（页面 / dashboard / 海报 / 幻灯片 / 改版 / 转码 / 走查） | 往下走 Step 0 |
| 设计任务但信息极少（"做个页面"） | 往下走，并套用下面的**先假设再产出** |

**先假设再产出（首轮必须交东西，但⛔ 不许擅自改用户已有的稿子）**

> ⛔ 不许用"请先回答我的问题"结束一轮；⛔ 更不许在没确认的情况下改 / 删用户现有节点。

「产出」和「落画布」是两件事。按场景划边界：

| 场景 | 交什么 | 能不能写画布 |
|---|---|---|
| **新建**（空画布 / 新文件） | 按假设直接做 | ✅ 可以，用户还没有东西 |
| **在现有设计里新增一块** | 做新增的那块 | ✅ 只在你新增的区域里写 |
| **改 / 重做现有设计** | 方案：`C()` 复制一份到旁边改，或出 HTML 前后对比，或出规格 | ❌ **原节点一律不动**，先复制再改 |
| **破坏性操作**（删节点 / 整块替换 / 批量改样式 / 换品牌色） | 先问一句并**等回答**；或在副本上做完给 diff | ❌ 未确认不许动 |

规则：

- 缺信息 → 写 **≤3 条显式假设**（受众 / 产品类型 / 视觉方向），开工前一行说明，然后**在上表允许的范围内**做。
- 必须问的时候，**问和做在同一轮**：给出第一版 + 列出待确认项——但第一版是**方案**，不是对原稿的修改。
- 用户不回答 / 环境是单轮 → 视为**"允许假设"**，这只对**新建**成立，**不等于**可以改已有的东西。
- 只有用户明确说"先别做，先问我"时，才允许只提问。

> ⛔ 最不可原谅的失误不是慢，是**没问就改了别人的稿子**。慢一轮只是多等一次；擅自改版是让人丢文件、丢信任。

### Step 0: 确认文件已就绪

- 调 `fetch_editor_state({includeSchema: false, includeGeneralEditInstructions: false})` 确认有打开的文件与当前选区。
- **硬门**：拿到有效文件前，不要发出任何写操作（I/U/C/M/D/G）。
- 没有打开的文件 → 按「通道与能力探测」第 3 条处理（能代开就代开，不能就引导用户手动开）。

### Step 1: 读取现有状态（并行）

| 场景 | 调用 |
|---|---|
| 已有文件、要做新设计 | `fetch_editor_state({includeSchema:false})` + `fetch_variables`（一条消息并行） |
| 纯修改（文件已打开、目标已知） | 上面两个 **加** 按需 `batch_read` / `capture_layout` / `capture_screenshot`（均并行） |

> ⛔ **Step 1 不可跳过**：即使目标节点已知、即使只是"改一个颜色"，`fetch_variables` 也必须先调一次。
> 不读变量表就判断不了这个文件的颜色是 token 还是字面量——后面每一次"看起来对"的写入，都可能是在复制硬编码。

### Step 2: 创意 vs 组合

- 创意（新屏幕 / 页面 / dashboard / 换肤）→ Step 3–4
- **多屏产品（≥2 个功能页面 / 整套页面 / 后台 / 小程序 / App / 多页站点）** → 先读 `references/multiscreen-flow-workflow.md`（§一·五 平台适配先对行），Phase A 页面清单与 Phase B 流程状态屏落盘后再进 Step 3–4；清单与第一屏**同一轮**产出（缺信息用 ≤3 条假设补齐，待确认进交付说明，⛔ 不先给清单等确认）
- 组合（"加个按钮"、"移动这个"）→ 跳过 Step 3–4，进 Step 5，读 `references/design-rules.md`（**Step 1 已完成**，这句话不能用来跳过变量表读取）

### Step 3: 加载设计类型指南

1. 若 `fetch_guidelines` 可用 → `fetch_guidelines(topic: <topic>)` 取官方规则。
2. 用 Read 读对应的本地补充手册（first-match）：

| 优先级 | 触发 | 手册 |
|---|---|---|
| 1 | slides, 幻灯片, 演示文稿 | `guidelines-slides.md` |
| 2 | mobile, app, 移动端 | `guidelines-mobile-app.md` |
| 3 | landing, 营销, 落地页 | `guidelines-landing-page.md` |
| 4 | poster, 海报, 封面, banner, 电商主图, 展架 | `guidelines-poster.md`（**单一尺寸**；要出 ≥2 个尺寸 / 平台时转 4.6） |
| 4.5 | 直播海报, 直播宣传图, 预告海报, livestream poster | `references/livestream-poster/overview.md`（先读，再按其工作流表进 `workflows/`） |
| 4.6 | 多尺寸, 多平台, 套图, 一套图, 竖版+横版, 公众号首图, 小红书封面, 朋友圈 | `references/poster-multisize-pipeline.md`（先定尺寸→契约映射，再生成第一张图；**含中国主流投放尺寸表 + 小画布排版档位**） |
| 5 | table, 表格 | `guidelines-table.md` |
| 6 | 转代码, 出码, 生成应用 | `references/guidelines-code.md`（+ `references/guidelines-tailwind.md`） |
| 6.5 | logo, 标识, 标志, 品牌图形, wordmark | `references/guidelines-logo.md`（⚠️ 自建标准；无布尔运算） |
| 7 | web app（默认） | `guidelines-web-app.md` |

> **含图标的任务**（不管上表命中哪一行）：另需 Read `references/icon-production.md`。
> 它是**横切规则**，不是类型手册——图标出现在任何类型的界面里，判据都一样。
> ⛔ 没有读它就开始画图标 = 凭记忆生成 path，本类返工的第一原因。

> ⛔ **用户指引优先**：用户给出的风格约束（自由文本、`DESIGN.md`、design tokens）与任何指南、
> 产品类型先验、或选中的风格模板冲突时，**一律听用户的**。模板和内置指南只填补未指定的空白。

> **图生 UI（照参考图还原界面）**：走同一套指南，但把用户提供的图当作**布局与视觉的唯一事实来源** ——
> 先忠实复刻结构、间距、字号层级与配色，再谈风格调整；不要借"优化"之名改掉原图的信息架构。

### Step 4: 获取视觉风格

**若用户已给出明确风格约束、或有 `<ardot_design_style>` 指令块 → 跳过本步。**
（两者都没有时，是否该问 / 该按什么默认走，见 `references/design-mode-equivalents.md` §三。）

1. Read `references/style-guide.md` 套用「反 AI 套路」定调。
2. Read `references/style-lexicon.md`：把用户的话（含"高级一点""像苹果"这类模糊说法）**归一到 1 个 L2 大风格**，
   取它的英文检索词；再用 `references/style-guide-tags.md` 补该方向的细分词。
   ⛔ 一次只选 **1 个 L2 主风格 + 最多 1 个 L3/L4 叠加项**，两个 L2 混搭 = 没风格。
3. `search_style_guide({ styleKeywords, colorKeywords, typographyKeywords, layoutKeywords, sceneKeywords, compositionKeywords })`（建议 `topK: 3`）。所有关键词**必须英文**；按 `summary` + `bestFor` 选，不唯 `score`。
4. `build_style_guide({ style, color, typography, layout, scene, composition })` 物化 tokens，**直接读返回值套用**，不要凭记忆编。
   - 主表只给方向、**不给数值**；hex / 圆角 / 阴影一律来自 `build_style_guide` 返回值或用户给定的 token。
   - **`build_style_guide` 不可用 / 返回空** → 用 `style-lexicon.md` §4 的 4 个 token 兜底
     （极简 / 杂志排版 / 液态玻璃 / 新粗野），并在交付说明标注「参数为估算，非官方 token 库」。
   - 兜底同样受设计系统门约束：文件有 COLOR 变量时**必须绑变量**，兜底值只用来判断该绑哪个语义角色。
5. **文字对比度（硬门）**：本步定下的文字色 / 占位色 / 标签色，落画布前按 `references/design-review-workflow.md` §3 的公式各算一次——正文 ≥ 4.5:1、大字（≥24px 或 ≥18.66px 且 bold）≥ 3:1；不达标直接改色值再往下走，别留到评审才发现（品牌色例外见该流程 §2 一.2）。

### Step 5–6: 空间 + 检视（并行）

一条消息并行发起（仅当无相互依赖）：
- **新顶层屏幕**：必须调 `locate_available_space({width, height})` 避免重叠；纯修改跳过。
- 检视调用（仅修改且 Step 1 未覆盖时）：`batch_read`（`readDepth: 3` 看组件结构）、
  `capture_layout({parentId, problemsOnly: true})`、`capture_screenshot({nodeIds: [...]})`。
- 跳过不适用的子调用。

### Step 7: 执行设计

**动手前必读 `references/effects-guide.md`**（含 DROP_SHADOW / BACKGROUND_BLUR / 渐变 / 新拟态的正确参数格式）。

- `batch_edit` 每批 ≤ 25 ops；构建顺序：结构 → 内容 → 样式 → 校验。
- 操作：I() 插入 / U() 更新 / C() 复制 / M() 移动 / D() 删除 / G() 图片。
- 每次用 `batch_edit` 都要读 `references/batch-edit-tool-usage.md`；用 `apply_variables` 读 `references/apply-variables-tool-usage.md`。
- 改实例 / 组件 / 变体前必读 `references/component-instance.md`。

**图片模式**：有 `<ardot_image_gen>` 指令块就按它走；**没有则按 `references/design-mode-equivalents.md` §二 的决策树自判**
（默认偏 placeholder；成品海报 / 唯一主角 / 用户要真图才走真图，且真图数 > 3 或估算 > 30 credits 先报预算）。
真图一律「生图工具出图 → `register_assets` → PUT 上传 → `upload_images` 绑定 fill」，**不要试图用 `G()` 生成真图**。
**同一 brief 要多个尺寸时**，不要每个尺寸独立生成——走 `references/poster-multisize-pipeline.md`（一张母版 + 图生图派生）。

> ⛔ **一个图像节点只允许一次生图 + 一次绑定，绝不重试。** 结果不满意、想"重新生成修一下"——都不行。
> 单节点严重失败时最多重试 1 次。其余一律用 `U()` 等非图片操作修版式 / 样式，别重发既烧预算又与上一个任务抢跑。

### Step 8: 校验

> **双证据硬门（全局纪律）**：任何「已对齐 / 已还原 / 无偏差」结论，必须同时基于
> ① **节点声明值**（`batch_read`）+ ② **实际渲染像素**。
> ① 要读**两遍**，差别只在 `resolveVariables`——别把两面当成同一件事：
> - **开** `resolveVariables: true` → 拿变量的**计算值**，用来和像素比对（这是双证据的声明侧）。
> - **不传** → 拿原始引用 `$412:14`，用来确认到底**绑没绑**（这是 token 侧）。
> 开着它读到的 hex 与字面量**完全同形**，因此永远不能用它判断绑定是否存在。
> **无视觉能力时，像素一律用 `capture_screenshot` 导出 + Pillow 程序化取色兜底**（Pillow 未安装时，交互场景先问用户能否安装；单轮 / 无法追问见下条）。
> **单轮 / 无法追问时的默认分支**：按固定三步走，⛔ 不引入"环境是否允许装依赖"这类要模型自己判的主观项，也不许卡在"等用户同意"上：
> **① 先探** `python -c "import PIL; print(PIL.__version__)"`。打印出版本号 → 直接用并跑本节的程序化取色。**判据**：只有报 `No module named 'PIL'` 才算"没装"；其它报错（解释器缺失 / 环境串了 / 编码问题）一律按"探不到"进第 ② 步，并把原文记进交付说明，⛔ 不许当成"已装"。
> **② 没探到 → 试装一次** `python -m pip install --quiet pillow`（只试一次，不加 `--user`，失败不重试、不换镜像）。
> **③ 装完再探一次**（同 ① 命令）：探到 → 回到 ① 正常跑取色；仍探不到 → 跳过取色，改人工比对，交付说明写「未做程序化像素验证（Pillow 不可用：<一句话原因>）」，标低置信度并继续交付。
> 只有走完 ①–③ 且落在 ③失败支 才允许写"未做程序化像素验证"；走 ① 或 ③成功支 的照实写「已程序化验证」。⛔ 不许在没探没跑时就声称已核对像素，也不许一律标低置信度。
> 禁止仅凭节点数据下结论——变量未生效、字体回退、父级 `clipsContent` / 透明度叠加，都会导致
> 「声明正常、渲染错误」。只采到单源须显式标注「低置信度、视觉未验证」。

分层校验（按本批改动挑最轻的一档，**不要每批都做全量双校验**）：

| 档 | 本批改了什么 | 校验方式 |
|---|---|---|
| T1 结构骨架 | 新 frame、布局模式、padding、层级 | 只 `capture_layout(problemsOnly: true)` |
| T2 内容填充 | 文本内容、实例属性 | **跳过**，并入下一批一起验 |
| T2b token 绑定 | 任何颜色 / 圆角 / 间距被写入或复制 | **只做结构读回**：`batch_read(properties: ["fills","strokes","cornerRadius"])`，**不传** `resolveVariables`；返回 `$...` 才算过，见到 hex 即返工。每个区块收尾跑一次，不必每批 |
| T3 视觉 / 样式 | `fill`、排版、效果、圆角、描边 | 只 `capture_screenshot` |
| T4 区块完成 | 一整个逻辑区块（hero / features / footer）做完 | `capture_screenshot` + `capture_layout` **各一次**；同批做**文本溢出检查**：固定高 / `maxLines` 导致的裁切、截断逐块改回（`hug_contents` 或加高，排障见 `design-rules.md`），⛔ 只看截图不查溢出不算校验 |
| T5 整页 | 所有区块合并 | 最后一次全页 `capture_screenshot` |

- 每个 `capture_screenshot` 都要 Read 返回的图片，**只拿到路径不算视觉验证**。
- 节点 > 2000px 高时分块截图，不要截整条。
- 连续两批都是 T2 / T3 → 只在末尾验一次。
- 收敛阈值：每区块**最多 2 次修复迭代**；忽略 ≤4px 间距噪声；区块符合规范后不再主观返工。

---

## Hard Rules（违反即返工）

- ⛔ **NO SUB-AGENTS（默认）**：不得 spawn / delegate 任何子智能体、Task、team member、后台 agent。
  **唯一例外**：用户在幻灯片任务中**明确点选**了「Agent Teams 协作流程」。
- 🔤 **输出语言**：未指定时，画布上所有文案默认使用用户提问的语言（嵌入的英文 / 外文原样保留，不翻译）。
  **确定语言后、发出第一个内容类 `batch_edit` 之前，必须向用户发一行公告**
  （如 `本次设计稿内容将使用中文生成` / `Generating the design content in English`）。每个设计任务都要发。
- 🎯 **目标节点优先**：用户指名 / 选中了具体节点，就只改那个节点；没指定才自行推断。
- 🛡 **改动既有稿先复制（硬门）**：用户没明确说"直接改这个"时，改动类任务先 `C()` 复制一份到旁边
  （命名 `Proposal / v1`）改副本，原节点保留。⛔ 未确认就 `U()` / `D()` 用户原有节点 = 返工事故。
  破坏性操作（整块替换、批量改样式、换品牌色）必须先问并等回答。
- ✍️ **文案标点与眉标（硬门）**：可见文案**禁装饰性 `——`**（全页 ≤1 处，标题 / 按钮内 **0** 处），
  也不许用 `—` / `-` 当分隔符；眉标每 **3 个 section ≤ 1 个**（Hero 算 1），section 编号标签（`01 / 02`）一并禁。
  **交付前数一遍，超了删，不许缩小冒充。** 规则细节：`style-guide.md` §9、`guidelines-landing-page.md` § Eyebrow Budget。
- 🎨 **设计系统门（硬门）**：发出任何 `I()` / `U()` **之前**必须先 `fetch_variables`。文件存在 **COLOR 变量集**
  且目标属性有语义对应 token 时，颜色 / 圆角 / 间距只能写 `$<variableId>` 或 `$:<SetName>:<VariableName>`
  （同一文件二选一，不混用，GUID 优先）；出现字面量 `#xxxxxx` 即返工。
  - 例外 1：`effects` 的阴影色不支持绑定，可保留字面量。
  - 例外 2：文件**没有**对应 token（例如只有 COLOR 集、没有 radius / spacing 集）→ 用最接近的 token，
    或写字面量并在交付说明里列出"哪几处没有 token"。**禁止为了合规臆造 variableId**。
- 📐 **`fetch_editor_state` 必须传 `includeSchema: false`**，避免巨型响应。
- ✍️ **三段式回复**：Opening · Progress · Closing，用 `---` 分隔。不要对用户说"阶段 1/2/3"这类内部措辞。
  **作用域**：仅用于有实际设计 / 评审 / 出码产物的回复。问候 / 能力咨询 / "你能做什么"这类**无产物短回复**走 Step -1 的一段话路径，不用三段式、不加 `---`——本条不覆盖 Step -1。
- 🖼 **截图是内部验证产物**：下载并 Read，不向用户暴露路径，不写入 `/tmp`、家目录、项目根目录。
- 🚧 **两族不混用（硬门）**：
  - **Ardot 任务**（交付 `.ardot` 设计稿）→ ⛔ 禁止调用 Miora 的**画布交付**工具 `miora_write_canvas` / `miora_open_canvas`，也不得把成品挪到 `.miora` 板子上。
    （唯一例外：`<ardot_image_gen mode="ai">` 允许用 miora 的 **text-to-image** 出图片源，再 `upload_images` 绑到画布节点。）
  - **Miora 任务**（交付纯像素图 / 视频）→ ⛔ 不得创建或修改 `.ardot` 画布节点；产物一律走 `.miora` 画布交付。
- 🔧 所有画布操作走 ardot MCP。

---

## Essential Constraints（硬约束）

完整规则与排障以 **`references/design-rules.md`** 为准，属性 schema 以 **`references/ardot-schema.md`** 为准；组件 / 变量 / 共享样式分别以 `component-instance.md` / `design-variables.md` / `shared-styles.md` 为准（`design-rules.md` 对应章节只留指针）。

| 维度 | ✅ 必须 | ❌ 禁止 |
|---|---|---|
| 文本可见性 | 文本节点始终设 `fill` | 不设 `fill` 导致文本不可见 |
| 颜色属性 | `fill` / `fills` / `strokes` | `textColor` / `backgroundColor` / `color` / `fillColor` |
| 圆角 | `cornerRadius` | `borderRadius` |
| 字重 | 数字字符串 `"400"` / `"700"` | `"bold"` / `"semibold"` 等词 |
| 对齐枚举 | 大写 `counterAxisAlignItems` / `primaryAxisAlignItems` | `alignItems` / `justifyContent` |
| 布局尺寸 | 设 `layout` 后显式给 `width`/`height`；动态用 `fill_container` / `hug_contents` | 假设 auto layout 自动给尺寸 |
| flex 子节点定位 | 需绝对定位时 `layoutPositioning: "ABSOLUTE"` | 在 flex 子节点上直接设 `x`/`y`（会被忽略） |
| 图片 | 无 image 节点类型；先插 frame，占位用 `G(node,"placeholder",...)`，真图走生图 → `upload_images` 绑 fill | 粘贴外部 URL / 用 image 节点 / 用 `G()` 生成真图 |
| 图标 | 先读 `references/icon-production.md`：取源 → 选中态信号 → 三指标量化；画布侧 frame 设 `layout:"none"` + 做成组件 + `I(type:"ref")` 插入 | 凭记忆写 path / 用 icon font / 只靠截图验收 |
| 图标（代码内联） | 改 `<path d>` 同样受 `icon-production.md` 约束：复制权威源或渲染后验证，不造几何 | 凭记忆手写 path 几何 / 未渲染就交付 |
| emoji | 文本节点只放纯文本；图标单独做 SVG frame | 用 emoji / Unicode 符号当图标 |
| 变量绑定 | 文件有对应 token 时必须绑：`$<variableId>`（如 `$357:1`）或 `$:<SetName>:<VariableName>`（如 `$:Semantic:bg-color`），同一文件二选一；写之前先 `fetch_variables` | `#xxxxxx` 字面量（`effects` 阴影色除外）/ `$primary-color` 这类写法 / 两种寻址混用 |
| 节点命名 | 每个新建 / 复制节点都有有意义的 `name` | 无名节点 |
| 语义分组 | 需一起移动/缩放/隐藏的语义单元（头像+文字、按钮+图标+文案、卡片+标题+正文）建一个容器 frame 并把部件插进去；按 `design-rules.md` §Semantic Grouping 的三条例外保持平铺 | 把语义单元拆成兄弟节点平铺在 section 下（头像文字挂到 top bar）|
| 多端一致性 | 同一产品做 Web + 移动端（或多尺寸）时，**先定一次**主指标（判据见 `spec-mode.md` §三.2）；各端自由改摆放（列数 / 折叠 / 下沉 / 断点重排 / 换承载形态），主次偏移要留一句理由 | 各端各自另立主指标（Web 主指标=异常待处理、移动端=在线车辆）/ 主次偏移说不出理由 |
| 批量提交 | 每批 `batch_edit` ≤ 25 ops，按逻辑区块拆 | 单批塞满整页 |
| 复制后代 | 用 C() 的 `descendants` 改复制出的后代 | 对复制出的后代直接 U()（ID 已变） |
| 校验参数 | `capture_screenshot` 传 `fileUrl` + `nodeIds`（单次 ≤ 10）；`capture_layout` 必带 `parentId` | 用不存在的 `screenShotDir` |
| 浮点颜色 | 保留 2 位小数 | 长浮点 |
| 尺寸 / 间距档位 | 间距与尺寸只用 4px 基准档位（4 / 8 / 12 / 16 / 24 / 32 / 40 / 48 / 64）；派生尺寸（弹窗高 / 徽标 / 图标 / 容器高）立 token 名或写明算式（内容尺寸 + padding），规格与 HTML 预览里每个 px 可追溯到 token 表或档位（口径见 `spec-mode.md` §二.8） | 档位外散值（2px / 3px 这类视觉微调、`margin-left: 2px`）；无出处的派生尺寸 |

---

## Specialized Workflows

> ⚠️ **硬门**：进入任一专用流程前**必须先 Read 对应 reference**，未读不得产出结论、不得动手。
> 输出须符合对应格式——`code-review` 必须含 **5 维还原度评分卡 + P0–P2 清单**，
> `design-review` 必须含 **6 维质量评分卡 + 硬指标计数（破折号 / 眉标 / 中文空话，要给数字）+ P0–P2 清单**——否则视为未完成。

| 任务 | 流程 |
|---|---|
| 幻灯片 / 演示文稿 | 默认 `references/slides-workflow.md`；用户追求更高质量时，先问一句是否走 `references/slides-agent-teams-workflow.md`（更慢更费 token）。强制规则在 `references/guidelines-slides.md`。⛔ **Phase 0.0 必须单独问一次 Research（`skip`/`light`/`deep`）**，不可跳过、不可与其它问题合并；Research ≠ skip 时先跑 0.2 再动画布 |
| 网站 → 风格指南提取 | `references/extract-style-guide-from-web.md` |
| 设计 → 前端代码 | `references/design-to-code-workflow.md` |
| 代码还原设计稿的还原度评审 | `references/code-review-workflow.md` 模式 A |
| 设计稿对齐真实代码（改设计贴代码） | `references/code-review-workflow.md` 模式 B |
| 设计稿质量评审 / **去 AI 味 / 一眼 AI / 设计不像人做的 / 参考图拆解成约束** | `references/design-review-workflow.md`；观感层（模板化 / 均匀填满 / 完成度）按该流程 §2「三点五」引 `references/anti-ai-slop-checklist.md`（换 App 测试 → 三大来源 → 五维度 → 参考拆解 10 组模板）。可与改版 / Spec Mode 叠加 |
| 代码复原成设计稿 / C2D / 老项目只剩代码 / 设计稿和线上不一致 | 先读 `references/design-rules.md`（坐标、flexbox）与 `references/ardot-schema.md`（属性 schema）；`references/canvas-expression-limits.md` 仅作**排查线索**——其中图片染色 / 细描边 / 文本截断三条标「案例报告、未实测」，不得当能力结论或验收依据 |
| **改版 / 现代化 / 翻新（已有设计稿）** | `references/redesign-protocol.md`。⛔ **先判三模式**（绿地 / 保留式 / 推翻式），判不出就问一句，别默认推翻；⛔ 未审计不许动手 |
| **多屏产品 / 完整流程（一个产品多页面：Web 后台 / 小程序 / App / 多页站点）** | `references/multiscreen-flow-workflow.md`。⛔ 先对 §一·五 平台适配，再出页面清单（Phase A）与流程状态屏（Phase B）落画布；基准屏先出、逐屏校验、交付前对账（Phase D） |
| **图标套装 / 图标家族 / 线性图标 / 面性图标** | 硬门：先 Read `references/icon-production.md`（取源优先级 → 选中态信号 → 三指标量化验收）。⛔ 不许凭记忆写 path，不许把描边膨胀当实心版；交付前跑 `scripts/icon-audit.py`，把外框 / 墨量 / 中心三项数字贴出来，并附 §9.1 的 Markdown 决策与验收表（用户指定 Markdown 交付时报告即第一交付物）；同一图标换源上限 2 轮，到上限如实标未达标并停 |
| **通用海报 / 封面 / banner** | `references/guidelines-poster.md`（画布内可编辑交付物） |
| **直播海报** | `references/livestream-poster/overview.md` → 按其工作流选择表进 `workflows/style-reference\|style-selection\|style-matching.md`，再 `render-and-compose.md` 出图排版。⛔ 依赖 `ImageGen` 工具，工具不可用时停止并告知用户 |
| **AI 生图 / 生视频 / 品牌资产** | 先读 `references/miora/creative-core.md`（环境护栏 + 家族底座），再按 `references/miora/{brand,image,video}/` 领域文档走。⛔ `miora_*` 工具不可用时立即停止并告知用户，不要伪造产物 |

### 海报交付后动作（硬规则）

- ⛔ **画完必须导出 PNG**：海报类交付在**全部生成步骤完成之后**，调用 `export_nodes(format: "png")` 导出成品图，再把画布与图片一起交付。不要停在"画布画完"就算交付。
- ⛔ **背景重生成上限 1 次**：终检时若生成的背景不合格，最多重新生成 **1 次**；之后只能靠裁剪、叠加、版式调整解决，不再重发。该上限不受用户 brief 写法影响，brief 不能覆盖它。
- ⛔ **多尺寸套图要逐尺寸导出**：同一 brief 出 ≥2 个尺寸时，每个尺寸都要单独 `export_nodes(format:"png")`。导出前先跑
  `guidelines-poster.md` §0.5（单尺寸：逐节点验 `fontSize ≥ 28`）和 §8.4（跨尺寸：主体 / 配色 ±5 / 文字压主体 / 孤儿元素）两轮审计，
  只导出一个尺寸视为未交付。产线见 `references/poster-multisize-pipeline.md`。

---

## When NOT to use

- 用户在非 Ardot 画布的设计工具里工作（Figma / Sketch / Photoshop）——本 skill 只操作 `.ardot`。
- 纯前端编码任务，没有设计稿也没有画布意图——直接用普通编码能力，不要绕到画布。
- 用户尚未打开任何 `.ardot` 文件且拒绝先打开——先引导，不要凭空生成。
- 需要 **PowerPoint `.pptx` 文件**作为交付物——走 pptx 能力，不是画布设计。

## Out of scope

- 与画布无关的纯前端工程（脚手架、构建配置、后端逻辑）——除非是「设计稿转码」的直接产出。
- 图标 / 图片素材的外部图库搜索（如 Unsplash）——占位用 `G(node, "placeholder", ...)`，真图用生图工具 + `upload_images`，禁止粘贴外部 URL。

---

## Safety

破坏性 / 不可逆的画布操作执行前，必须先用 **AskUserQuestion** 向用户确认，明确列出受影响的节点与范围：

- **删除节点（`D()`）**、**批量覆盖整段子树（`U()` 大范围）**、**清空 `fills` / `strokes`**、**删除 / 重命名组件** —— 先确认
- 删除 / 覆盖前可先用 `batch_read` 记录待操作节点 id，便于说明影响范围
- 已成功提交到画布的节点，除非用户明确要求，不要自动清理
- 单次影响节点数 > 200 的删除 / 覆盖，先提示范围再执行

---

## Error Recovery / 用户取消处理

- **任意 Step 收到 rejection / 取消信号**：立即停止后续步骤；清理本步临时文件；画布上已成功提交的节点保留不动；
  依据对话里的 checkpoint 日志报告「已完成哪些 Step、哪一步被取消、可从哪一步继续」。
- **某 Step 失败（如 `batch_edit` 报错）**：不要静默跳过。用 `capture_layout` / `batch_read` 定位，
  单批修复后重验；同一 section 修复迭代不超过 2 次，仍失败则记为已知限制并继续。
- **ardot MCP 异常或连接中断**：立即停止写操作，提示用户检查 Ardot MCP 连接，不要无意义重试写调用。

---

## 环境不可用 → 规格交付（Spec Mode）

画布通道探测全部失败时，**不要空手结束**。按 `references/spec-mode.md` 交付一份规格文档，并**同轮**附上下面的接入引导：

**Ardot MCP 接入引导（自检 / 安装 / 配置；⛔ 不许只用"请先安装"一句话打发）**

- **WorkBuddy**：Ardot 是「系统上下文连接器」，按会话注入，通常不出现在连接器面板。① 确认当前会话已连接 Ardot；② 已连但探不到工具 → **新开一个会话**再探（MCP 工具只在会话启动时注入）；③ 仍探不到 → 请平台管理员确认已为本会话启用 Ardot 连接。
- **Cursor / Claude Code / Cline 等支持 MCP 的 IDE**：① 打开该客户端的 MCP 设置（`mcpServers` 配置或 MCP 面板）；② 按 Ardot 客户端 / Ardot 官方接入文档给出的地址或启动命令添加 Ardot MCP 服务；③ 保存后**新开会话**（多数客户端只在启动时加载 MCP 工具）；④ 回来说一句"连上了"，重新探测后继续落画布。
- ⛔ 不编造包名 / 启动命令 / URL / 端口；不确定就如实说「具体地址以 Ardot 官方文档和你客户端的 MCP 设置页为准」，把填写动作交给用户。
- 引导**不阻塞本轮交付**：下面 1–4 步照常同轮执行。

1. 一句话说明现状（用户语言）：`未检测到 Ardot MCP，本次先交付规格文档（DESIGN-SPEC.md），不占用画布。`
2. 按 spec-mode 的固定 9 节写 `DESIGN-SPEC.md` 到用户工作目录（用户指定路径优先）；写第 4/5/9 节及单轮续做 HTML 前先读 `style-guide.md`（§二.7）。
3. 用 `AskUserQuestion` 给出三个选项：连接 MCP 后落画布 / 基于规格出 HTML 预览 / 先改规格（无该工具时用普通提问列 1/2/3）。
4. 单轮 / 用户不回答 → 直接按选项 2 出 HTML，**交付前走 §四·五 的 H1–H5 验证门**，写完不等于交付。

⛔ 禁止：声称已在画布完成、编造截图路径、用"请先安装"一句话打发用户。
⛔ 例外：用户明确拒绝文档（「我就要画布」「别写文档」）时，输出下面的连接器提示 + 上面的接入引导并停止。

> 🎨 要使用 Ardot 设计功能，请确认 **Ardot MCP** 服务已安装并连接。

> WorkBuddy 用户补充提示：Ardot 连接器是「系统上下文连接器」，按会话注入，通常不出现在连接器面板里。
> **能否拿到画布工具只取决于当前会话是否连上了 Ardot MCP，不要按环境预设**——实测同一环境下也会时有时无。
> 所以一律走上面的「通道与能力探测」，探不到再走 Spec Mode。
