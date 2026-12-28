# AI Skills & Experts Archive

归档本机各 AI 工具（Doubao、WorkBuddy、QwenWork、ChatGPT、XiaoyiWork）的 skills、experts 及插件市场内容，通过定时任务每日自动同步、提交并推送。

## 目录结构

```text
.
├── doubao/          # 豆包（skills）
├── workbuddy/       # WorkBuddy（skills / experts / connectors）
├── qwenwork/        # QwenWork（skills / experts / connectors）
├── chatgpt/         # ChatGPT Codex（system skills / plugins）
├── xiaoyiwork/      # 小艺工作台（skills / experts）
├── scripts/         # 同步脚本与计划任务注册
└── README-*.md      # 各平台索引（自动生成）
```

各平台目录内含：

- `SUMMARY.md` — 目录说明（AI 整理）与按用途分组的导航索引，原文在 `scripts/directory_notes/`
- `change-logs/` — 每次同步的变更记录
- `archive/deleted/` — 已删除内容归档

## 导航概览

每个条目的名称、所在文件夹和用途说明见各平台的「完整目录表」；按用途分类的导航和目录说明见各目录的 `SUMMARY.md`。下表由同步脚本自动刷新。

<!-- overview:start -->
| Platform | Directory | Entries | Main categories | Index |
| --- | --- | ---: | --- | --- |
| Doubao | `doubao/skills/` | 566 | 营销与电商 / 生活服务 / 硬件、制造与工程 / 视频与影像创作 / 编程开发 等 | [目录说明与分类导航](doubao/skills/SUMMARY.md) · [完整目录表](README-doubao.md#src-doubao-skills) |
| WorkBuddy | `workbuddy/experts/` | 309 | 工程技术 / 营销增长 / 金融投研 / 内容创意 / 学术科研 等 | [目录说明与分类导航](workbuddy/experts/SUMMARY.md) · [完整目录表](README-workbuddy.md#src-workbuddy-experts) |
| WorkBuddy | `workbuddy/official_experts/external_plugins/` | 149 | 斜杠命令集 / 语言与平台开发 / 专家智能体合集 / 代码质量与调试 / 自动化钩子 等 | [目录说明与分类导航](workbuddy/official_experts/external_plugins/SUMMARY.md) · [完整目录表](README-workbuddy.md#src-workbuddy-official_external) |
| WorkBuddy | `workbuddy/official_experts/plugins/` | 61 | 开发工作流 / 语言服务器 / 技能与插件管理 / 安全防护 / 界面与交互 等 | [目录说明与分类导航](workbuddy/official_experts/plugins/SUMMARY.md) · [完整目录表](README-workbuddy.md#src-workbuddy-official_plugins) |
| WorkBuddy | `workbuddy/cb_teams_experts/plugins/` | 30 | 金融投研 / 技术开发 / 文档与通用工具 / 财务与商业分析 / 营销与运营 等 | [目录说明与分类导航](workbuddy/cb_teams_experts/plugins/SUMMARY.md) · [完整目录表](README-workbuddy.md#src-workbuddy-cb_teams_experts) |
| WorkBuddy | `workbuddy/skills/` | 19 | 论文阅读与评审 / 研究追踪与调研 / 写作与表达 / 资讯与搜索 / 旅行与生活 等 | [目录说明与分类导航](workbuddy/skills/SUMMARY.md) · [完整目录表](README-workbuddy.md#src-workbuddy-skills) |
| WorkBuddy | `workbuddy/connectors/marketplace/` | 298 | 金融数据与投研 / 企业信息与征信 / 文档、笔记与识别 / 销售、CRM 与客服 / 跨境电商与选品 等 | [目录说明与分类导航](workbuddy/connectors/marketplace/SUMMARY.md) · [完整目录表](README-workbuddy.md#src-workbuddy-connectors_marketplace) |
| QwenWork | `qwenwork/experts/` | 20 | 法律服务 / 营销与内容 / 财税与咨询 / 金融投研 / 产品与设计 | [目录说明与分类导航](qwenwork/experts/SUMMARY.md) · [完整目录表](README-qwenwork.md#src-qwenwork-experts) |
| QwenWork | `qwenwork/skills/` | 177 | 法律服务 / 飞书套件 / 钉钉套件 / 市场营销 / 教育学习 等 | [目录说明与分类导航](qwenwork/skills/SUMMARY.md) · [完整目录表](README-qwenwork.md#src-qwenwork-skills) |
| QwenWork | `qwenwork/connectors/` | 75 | 电商零售 / 数据分析与数据库 / 设计创意 / 效率工具 / 市场营销 等 | [目录说明与分类导航](qwenwork/connectors/SUMMARY.md) · [完整目录表](README-qwenwork.md#src-qwenwork-connectors_registry) |
| ChatGPT | `chatgpt/skills/` | 7 | 开发辅助与文档 / Codex 配置 / 技能管理 | [目录说明与分类导航](chatgpt/skills/SUMMARY.md) · [完整目录表](README-chatgpt.md#src-chatgpt-skills) |
| ChatGPT | `chatgpt/plugins/` | 20 | 办公文档 / 网站与可视化 / 浏览器与桌面操作 / 开发工具 / 其他功能 等 | [目录说明与分类导航](chatgpt/plugins/SUMMARY.md) · [完整目录表](README-chatgpt.md#src-chatgpt-plugins) |
| XiaoyiWork | `xiaoyiwork/skills/` | 33 | 办公文档 / 研究调研 / 系统与云服务 / 技能与专家管理 / 音视频创作 等 | [目录说明与分类导航](xiaoyiwork/skills/SUMMARY.md) · [完整目录表](README-xiaoyiwork.md#src-xiaoyiwork-skills) |
| XiaoyiWork | `xiaoyiwork/experts/` | 6 | 研究与论文 / 文档与演示 / 软件研发 | [目录说明与分类导航](xiaoyiwork/experts/SUMMARY.md) · [完整目录表](README-xiaoyiwork.md#src-xiaoyiwork-experts) |
<!-- overview:end -->

## 最近同步（2026-12-24 手动执行）

> 本节由模型基于当日 change-logs 总结，不随定时任务自动更新；明细见各平台 `change-logs/` 目录。

| Platform | 本次变更 |
| --- | --- |
| Doubao | 新增约 290 个技能，[变更记录](doubao/change-logs/2026-12-24-214727.md) |
| WorkBuddy | 新增约 195 个专家团队，多个技能更新，[变更记录](workbuddy/change-logs/2026-12-24-222246.md) |
| XiaoyiWork | 新增专家「后端架构师」「论文速读助手」，多个技能更新，[变更记录](xiaoyiwork/change-logs/2026-12-24-212008.md) |
| ChatGPT | 4 个捆绑插件升级到新版本，[变更记录](chatgpt/change-logs/2026-12-24-212135.md) |
| QwenWork | 无源变更 |

### 目录说明

本次为 14 个同步目录各整理了一份 AI 说明（定位、分类、使用建议），同步时自动并入各目录的 `SUMMARY.md`，分类表同时决定「场景导航」的分组和平台 README 的 Category 列。原文在 `scripts/directory_notes/`；之后新增的条目会按关键词规则自动归类并标注，待下一次整理。

## 使用

手动同步单个平台：

```bash
python3 scripts/sync_platform.py --platform <doubao|workbuddy|qwenwork|chatgpt|xiaoyiwork>
```

常用选项：

- `--commit --push` — 同步后自动提交并推送
- `--dry-run` — 仅预览变更，不写入
- `--refresh-docs` — 强制刷新索引文档

同步脚本会更新平台数据、生成 `README-<platform>.md` 与各目录的 `SUMMARY.md`，并写入 `change-logs/` 变更记录。

## 自动同步

Windows 计划任务每天 18:00 在 WSL 中运行各平台同步（范围互不重叠）：

```powershell
# 注册/更新计划任务（默认 Ubuntu-22.04，每天 18:00）
powershell -File scripts/register-windows-task.ps1
```
