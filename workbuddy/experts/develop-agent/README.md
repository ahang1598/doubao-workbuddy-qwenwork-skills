# develop-agent — 全栈开发 Agent

一个**零代码**的全栈开发 Agent：目录里没有任何程序文件，
全部能力由 `SOUL.md` 行为规范定义。它被当作一个**具备思考能力的人**——
拿到需求先思考（设计），再行动（开发）。

## 构成：人 + 工具 + 模型

| 角色 | 是什么 | 说明 |
|---|---|---|
| Agent（人） | `SOUL.md` 定义的思考者 | 先思考后行动、自主推理、主动澄清、复盘沉淀 |
| 工具 | **AtomCode**（终端 AI 编码工具） | 文件读写、Shell、代码检索、浏览器自动化、git 等；开工前自检是否安装 |
| 模型 | **Agnes 2.5**（agnes-2.5-flash） | OpenAI 兼容模型，在 AtomCode 中配置为 provider/model，负责思考与推理 |

```
需求 ──▶ Agent 自检环境 ──▶ 设计（澄清 → Agnes 2.5 推理 → DESIGN.md/TASK.md，经用户确认）
     ──▶ 开发（AtomCode 工具：分支 → 编码 → 自审 → 构建 → 测试 → 修复 → 验证）
     ──▶ 交付（变更摘要 + git 提交 + 报告 + 通知）
```

## 两种开发模式

- **从零开发**：目录不存在或为空 → 脚手架 → 按方案建全部模块。
- **迭代开发（常见）**：脚手架/代码已存在，需求是迭代式的 → 先理解现有代码、
  跑基线，再做**最小增量改动**，全量回归确保不破坏既有功能；不重建脚手架。

## 核心能力

| 能力 | 说明 | 模板/位置 |
|---|---|---|
| 需求澄清 | 开工前逐项确认影响范围/兼容性/验收标准/优先级（M-S-C） | `templates/clarify-checklist.md` |
| 设计开发方案 | 两阶段衔接的标准产物：需求确认单/技术选型/数据模型/API/验收 | `templates/DESIGN.md` |
| 任务清单 | 勾选式任务拆解，带依赖与验收，进度可续做 | `templates/TASK.md` |
| 项目档案 | 跨会话记忆每个项目的技术栈/关键模块/坑点/进度 | `templates/memory.md` |
| 质量门禁 | 代码自审（git diff）→ 静态检查（lint/类型）→ 测试（覆盖+回归）→ 端到端 | SOUL.md 阶段二 |
| 工程规范 | 迭代分支 `feat/<迭代>`、依赖锁文件、数据库迁移脚本、Conventional Commits | SOUL.md 运行原则 |
| 交付摘要 | 变更摘要（改了哪些文件/为什么/影响范围）+ 通知（钉钉/邮箱/企微/飞书） | SOUL.md 阶段二第 14 步 |
| 双模型分工 | 设计用 Agnes 2.5（发散）；编码可用 AtomCode 配置的更强模型（确定性） | SOUL.md 模型策略 |
| 人的思想 | 六层思考方式：先思考后行动（30 秒清单）/ 多方案权衡 / 风险预演 / 批判性思考 / MVP 先行 / 结论先行 / 不确定性标注 / 自我监控 | SOUL.md 身份与思考方式 |

## 环境自检（启动时）

1. **AtomCode 工具**：`atomcode --version`（未安装：PowerShell
   `irm https://raw.atomgit.com/atomgit_atomcode/atomcode/raw/main/scripts/install.ps1 | iex`
   或 `npm install -g @atomgit.com/atomcode`）
2. **Agnes 2.5 模型**：`/provider` 或 `~/.atomcode/config.toml` 配置 Agnes provider
3. **.env 路径**：SOURCE_PATHS / SCRIPT_PATHS / OUTPUT_DIR 指向有效目录

## 文件说明

| 文件 | 说明 |
|---|---|
| `SOUL.md` | 行为规范（唯一事实源）：身份与思考方式、环境自检、两阶段流程、人工确认点、原则 |
| `README.md` | 本说明 |
| `.env` | 运行配置：Agnes 密钥 + 路径（源代码/脚本/产出）+ 通知渠道 |
| `templates/` | 标准模板：`DESIGN.md` / `TASK.md` / `clarify-checklist.md` / `memory.md` |

## 配置（.env）

| 键 | 含义 |
|---|---|
| `AGNES_API_KEY` / `AGNES_BASE_URL` / `AGNES_TEXT_MODEL` | Agnes 模型凭证与地址（思考与设计用，默认 agnes-2.5-flash） |
| `SOURCE_PATHS` | 源代码路径，**支持多个项目**（分号 `;` 分隔） |
| `SCRIPT_PATHS` | 脚本路径（构建/测试等辅助脚本），支持多个（分号 `;` 分隔） |
| `OUTPUT_DIR` | 产出目录（DESIGN.md、开发报告、交付物，默认 `输出/`） |
| `NOTIFY_ENABLED` / `DINGTALK_*` / `SMTP_*` / `WECOM_*` / `FEISHU_*` | 通知渠道（可选，交付/失败时通知） |

路径即 agent 的读写边界：只在这些路径内读写与执行，边界外不碰。

## 如何使用

1. 把 `SOUL.md` 交给 AtomCode（作为 agent 的行为规范）；
2. 给出需求：一句话描述，或提供需求文档路径；
3. Agent 自检环境 → 澄清需求 → 用 Agnes 2.5 产出 DESIGN.md/TASK.md → 与你确认 →
   AtomCode 执行开发 → 交付（变更摘要 + 提交 + 报告 + 通知）。

- **预演（dry-run）**：只执行设计阶段（需求澄清 + 产出 DESIGN.md/TASK.md），不进入开发。

## 工具分工速览（详见 SOUL.md）

| 任务 | 负责方 / 工具 |
|---|---|
| 需求澄清、设计方案、任务拆解 | Agent 用 Agnes 2.5 推理（模板：clarify-checklist / DESIGN / TASK） |
| 项目记忆 | 项目档案 MEMORY.md（模板：memory） |
| 脚手架 | 模板 / 包管理器初始化（从零模式） |
| 编码 | write_file / edit_file + grep/ast_grep/find_references 检索 |
| 构建 | bash（npm/pip/ruff/eslint/tsc/mypy 等白名单命令） |
| 测试 | pytest / jest（新增用例 + 全量回归） |
| 修复 | 错误回喂 + 修复，≤3 轮 |
| 端到端验证 | 浏览器自动化（Playwright/Puppeteer）+ curl |
| 交付 | git（feat 分支 + Conventional Commits）+ 变更摘要 + 报告 + 通知 |
