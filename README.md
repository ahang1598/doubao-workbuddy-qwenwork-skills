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

## 平台索引

| Platform | Directory | Index |
| --- | --- | --- |
| Doubao | `doubao/` | [README-doubao.md](README-doubao.md) |
| WorkBuddy | `workbuddy/` | [README-workbuddy.md](README-workbuddy.md) |
| QwenWork | `qwenwork/` | [README-qwenwork.md](README-qwenwork.md) |
| ChatGPT | `chatgpt/` | [README-chatgpt.md](README-chatgpt.md) |
| XiaoyiWork | `xiaoyiwork/` | [README-xiaoyiwork.md](README-xiaoyiwork.md) |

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
