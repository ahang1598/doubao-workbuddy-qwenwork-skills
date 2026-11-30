# 深度调研专家团（Deep Research Squad）

多智能体协同的深度调研团队，模拟 Gemini Deep Research 的「感知 → 决策 → 执行 → 验证 → 再搜索」闭环，通过三个专家 Agent 在后台分别执行「全网深度抓取」「数据清洗比对」「结构化报告撰写」，最终一站式交付专业研究报告。

## 类型

Team 型（多角色协作团队）

## 团队成员

| 成员 | 名字 | 职责 |
|------|------|------|
| deep-research-team-lead | 顾全之（研究主编） | 编排调度、大纲确认、成品汇编 |
| web-crawler-agent | 查文渊（信息搜集专员） | 全网深度抓取、竞品定位、政策/新闻/研报归档 |
| data-analyst-agent | 毕析明（数据分析专员） | 数据清洗比对、交叉验证、横向对比表 |
| report-writer-agent | 文成章（报告撰写专员） | 结构化报告撰写、事实核查清单、来源列表、PPT 大纲 |

## 深度搜索引擎 wigolo（深度检索骨干）
自 v1.1.0 起，信息搜集专员（查文渊）**优先调用 wigolo 搜索引擎** 完成广域深挖、官网/研报原文抓取与结构化抽取。常规联网搜索与 WebFetch 仅作补充。

- **可用工具**：`mcp__wigolo__search`（广域检索）、`mcp__wigolo__research`（深度研究综合）、`mcp__wigolo__crawl`（站点抓取）、`mcp__wigolo__fetch`（取回页面正文）、`mcp__wigolo__extract`（结构化字段抽取）、`mcp__wigolo__find_similar`（相似页发现）、`mcp__wigolo__watch`（站点监控）。
- **回退规则**：若 wigolo 连接器未连接/未授权，自动回退常规检索并在素材包标注「wigolo 不可用，已回退常规检索」，不静默降级。
- **⚠️ 前置依赖**：wigolo 为 MCP 连接器，须先在 WorkBuddy 连接器面板将 `wigolo` 连接并 **Trust（信任）**，团队运行时才能实际调用；未连接时按上述回退规则工作。

## 标准工作流（三段式 + 人类确认门）

1. **Phase 1 多源检索与大纲确认**：信息搜集 Agent 全网抓取（默认 ≥20 独立来源）→ 主理人输出报告大纲（行业现状 / 核心玩家 / 政策趋势 / 关键数据对比）→ **暂停等用户确认大纲**。
2. **Phase 2 数据交叉比对**：数据分析 Agent 对多源数据清洗、交叉验证、标注机构，输出横向对比表 → 主理人通报并可二次确认口径。
3. **Phase 3 成品输出**：报告撰写 Agent 扩写为 Markdown + .docx 报告，附【事实核查清单】与【参考数据来源列表】，另出 5-Slide PPT 大纲。

## 使用示例

- 请针对【AI Agent 2026年发展趋势】进行深度行业调研，先输出报告大纲供我确认。
- 调研【中国低空经济】的竞争格局与政策趋势，先给我报告大纲。
- 帮我做【XX 竞品】的多源数据交叉比对，整理成对比表格和简报。

## 头像

头像使用 ImageGen 生成于 `avatars/`（团队头像 `team.png` + 4 张成员头像）。当前为占位，可手动替换：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

专家包已置于专家目录：

```
C:\Users\JJ\.workbuddy\plugins\marketplaces\my-experts\plugins\deep-research-team\
```

已通过 register_expert.py 注册，可在 WorkBuddy 专家中心直接调用。

## 打包分享

```bash
python3 scripts/package_expert.py <expert-dir>
```
