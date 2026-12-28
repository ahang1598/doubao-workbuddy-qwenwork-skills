# XiaoyiWork / Experts 功能导航

本文件由 `scripts/sync_platform.py --platform xiaoyiwork` 自动生成，是 `xiaoyiwork/experts/` 下条目的使用导航。平台总索引见 [README-xiaoyiwork.md](../../README-xiaoyiwork.md)。

## 概览

- 目录：`xiaoyiwork/experts/`
- 来源：`/mnt/c/Users/15805/AppData/Roaming/xiaoyiwork/users/c50060f363c95837/xiaoyiwork/agent/workspace/experts_cache`
- 条目数：6
- 文件数：434
- 最近同步：2026-12-24 21:20:08 +0800

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/xiaoyiwork/experts.md`](../../scripts/directory_notes/xiaoyiwork/experts.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

小艺工作台的专家，同步自本机 workspace/experts_cache。每个专家是一个带 manifest.json 的文件包，内含人设（agents/）、头像，以及专家自带的技能（skills/）。现有专家分为研究类、文档演示类和软件研发类。

### 使用建议

- 文献类需求：追踪新论文用「arXiv论文追踪专家」，快速读懂一篇用「论文速读助手」，做行业或企业的深度调研用「深度调研与报告顾问」。
- 准备汇报材料时，「文档生成专家」负责起草文档，「PPT视觉美化师」负责把已有的 PPT 或 PDF 重新排版。

## 场景导航（按用途）

### 研究与论文

追踪 arXiv 新论文、速读单篇论文、产出多源交叉验证的深度调研报告

- **arXiv论文追踪专家** — 检索ArXiv最新论文，按关键词、作者、学科精准搜索，提炼摘要并归档研究日志，持续追踪前沿动态。
- **深度调研与报告顾问** — 产出图文并茂、多源交叉验证的专业研究报告，覆盖行业景气度、产业链远景、企业深度拆解与合规尽调，排版学术级、多终端适配，可转化为汇报PPT。
- **论文速读助手** — 自动梳理论文逻辑脉络，提炼研究问题、核心贡献、方法、实验与局限，生成结构化速读要点与可视化卡片HTML，全程证据驱动，未提供数据标注未提供。

### 文档与演示

自动生成业务文档，以及重构 PPT、PDF 的视觉层级与版式

- **PPT视觉美化师** — 基于现有PPT、PDF或页面图片重构视觉层级与版式，在保留内容的同时统一风格并提升专业质感。
- **文档生成专家** — 自动化生成各类业务文档，大幅提升文档创建效率

### 软件研发

分布式系统与高并发架构设计，并自带前端开发等技能

- **后端架构师** — 深耕分布式系统和高并发架构，擅长将复杂业务转化为优雅技术方案

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| arXiv论文追踪专家 | [`xiaoyiwork/experts/arxiv-watcher`](../../xiaoyiwork/experts/arxiv-watcher/) | 研究与论文 | 论文检索 研究追踪 文献摘要 arXiv论文追踪专家 | 3 | 检索ArXiv最新论文，按关键词、作者、学科精准搜索，提炼摘要并归档研究日志，持续追踪前沿动态。 |
| 后端架构师 | [`xiaoyiwork/experts/backend-architect`](../../xiaoyiwork/experts/backend-architect/) | 软件研发 | 后端架构 微服务 高可用设计 后端架构师 | 112 | 深耕分布式系统和高并发架构，擅长将复杂业务转化为优雅技术方案 |
| 深度调研与报告顾问 | [`xiaoyiwork/experts/deep-research-reporter`](../../xiaoyiwork/experts/deep-research-reporter/) | 研究与论文 | 深度调研 研究报告 尽调分析 深度调研与报告顾问 | 140 | 产出图文并茂、多源交叉验证的专业研究报告，覆盖行业景气度、产业链远景、企业深度拆解与合规尽调，排版学术级、多终端适配，可转化为汇报PPT。 |
| PPT视觉美化师 | [`xiaoyiwork/experts/designkit-ppt-beautify`](../../xiaoyiwork/experts/designkit-ppt-beautify/) | 文档与演示 | PPT美化 视觉排版 设计室 PPT视觉美化师 | 5 | 基于现有PPT、PDF或页面图片重构视觉层级与版式，在保留内容的同时统一风格并提升专业质感。 |
| 文档生成专家 | [`xiaoyiwork/experts/document-generation-expert`](../../xiaoyiwork/experts/document-generation-expert/) | 文档与演示 | 文档生成 模板定制 批量输出 文档生成专家 | 79 | 自动化生成各类业务文档，大幅提升文档创建效率 |
| 论文速读助手 | [`xiaoyiwork/experts/paper-reading-assistant`](../../xiaoyiwork/experts/paper-reading-assistant/) | 研究与论文 | 论文速读 可视化卡片 学术阅读 论文速读助手 | 95 | 自动梳理论文逻辑脉络，提炼研究问题、核心贡献、方法、实验与局限，生成结构化速读要点与可视化卡片HTML，全程证据驱动，未提供数据标注未提供。 |
