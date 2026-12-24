---
name: 民事诉讼案情可视化
name_en: civil-litigation-visualization
description: 将案件事实或法律关系转化为Mermaid图表或结构化表格。触发：画案情时间轴/法律关系图/诉讼流程图/可视化图表/生成攻防对比表/梳理案件案情。不触发：分析证据三性——调用证据分析技能；写答辩状——调用文书生成技能。
---

<!-- Copyright © 深圳市法大大网络科技有限公司 版权所有 | Author: 法大大法律AI产品线 -->

> 命令执行统一使用 Bash 工具（Windows 为 Git Bash）；仅 Bash 工具不可用或执行失败时才改用 PowerShell 工具重试。

## 模块1：法律合规与风险声明

本技能为**L1 辅助参考级**可视化工具，输出仅供参考，不构成法律意见、事实认定或诉讼策略决策。证据强度标注仅基于形式特征，不替代律师对证据实质效力的专业判断。

适用：中华人民共和国民商事诉讼领域。谨慎适用：刑事案件、知识产权案件。不适用：域外法律场景。

---

## 模块2：快速开始

**一句话定位**：发给我材料，我帮你选最合适的图表类型并生成可渲染代码。

**最小示例**：`2023年1月签约，2月付款，4月乙方延期交付，6月协商未果，7月发律师函，9月起诉。`

**预期输出**：图表类型 + Mermaid代码（会话窗口渲染）+ HTML文件（可打印/PDF）。

> **v2.5.0 注意**：HTML 文件输出中 `timeline` 类型使用 C09 时间轴 HTML 组件，不入 `<div class="mermaid">`。Mermaid 代码仅为会话窗口预览用。v2.5.0 起采用纯内联样式铁律（遵循 `references/html-format-spec.md` §1.1 + §1.2），禁止 HARD_BLOCK 集中 CSS 和元素级 CSS class。

---

## 模块3：核心参数与法律约束

### 3.1 输入参数

| 参数 | 必填 | 说明 |
|------|------|------|
| `content` | 是 | 待可视化的事实材料 |
| `goal` | 否 | 可视化的法律目的（如"突出履约延误"） |
| `preferred_chart` | 否 | auto / timeline / relation / evidence / flow / dispute / matrix / data_table，默认 auto |
| `audience` | 否 | 法官 / 客户 / 内部团队 / 领导汇报 / 通用，默认通用 |
| `style` | 否 | 正式 / 商务 / 法律 / 极简 / 科技 / 演示，默认正式 |
| `detail_level` | 否 | 简略 / 标准 / 详细，默认标准 |
| `output_format` | 否 | html / mermaid / markdown / json，默认 html（双轨输出） |

> 完整输入规格参见 `references/input-spec.md`

### 3.2 图表类型与法律场景映射

| 类型 | 核心法律场景 | HTML输出（v2.5.0） |
|------|------------|---------|
| timeline | 履约过程、案件发展 | C09 时间轴组件 |
| relation | 交易结构、股权控制 | C17组件（≤5节点）/ Mermaid（>5节点） |
| evidence | 证明链、证据梳理 | C15/C16组件 / Mermaid（分支>3） |
| flow | 审批程序、诉讼流程 | C13 流程图组件 |
| dispute | 争议焦点、关键转折 | Mermaid（保留） |
| matrix | 攻防策略、质证预案 | C12 风险矩阵组件 |
| data_table | 金额拆解、损失构成 | C01 基础表格组件 |

> 诉讼阶段×图表推荐表详见 `references/input-spec.md` §3.4

### 3.3 工作流概览

7+1 Phase 管线（详细步骤参见 `references/workflow-detail.md`）：

| Phase | 名称 | SCRIPT CALL | 核心产出 |
|-------|------|------------|---------|
| 1 | 信息接收与预处理 | — | 参数集合 + 格式标记 |
| 2 | 信息提取与结构化 | information_extractor | 8维度结构化信息 |
| 3 | 图表类型判断 | chart_selector | 类型 + 选择理由 |
| 4 | 图表内容编排 | chart_designer | 编排方案 |
| 5 | 图表代码生成 | mermaid_generator | Mermaid代码/Markdown表格 |
| 5.1 | HTML 模板填充 `[内联样式铁律]` | — | 填充 9 个 SLOT + 内联样式合规校验 |
| 6 | 断点矛盾分析 | gap_analyzer | 断点+矛盾列表（含输出黑名单过滤）|
| 7 | 输出组装与合规自检 | — | 完整标准化输出（含 18 项模板合规自检）|

---

## 模块4：输出格式与质量标准

### 4.1 标准输出结构（双轨输出）

默认 `output_format=html` 时，输出双轨：
- **轨道1：会话窗口输出**（即问即见）——图表类型 + 选择理由 + 标题 + 摘要 + Mermaid代码/Markdown表格 + 断点分析 + 优化建议
- **轨道2：HTML 文件输出**（可独立预览/打印）——完整HTML文件，含工具栏/标题/图表/分析/源码折叠区

> 完整输出结构模板参见 `references/output-spec.md`

### 4.2 法律准确性验证标准

| 检查项 | 标准 |
|--------|------|
| 事实忠实 | 不编造关键事实，无法确认用中性表达 |
| 证据标注 | 证据强度仅基于形式特征，不评价实质效力 |
| 时间精度 | 精确/近似/模糊/期间/未知五级标注清晰 |
| 法条引用 | 不引用具体法条编号（本技能非法条检索工具） |
| 计算校验 | data_table 各项之和等于总计 |

### 4.3 质量标准与HTML硬约束

> 常见质量问题与纠正表（15项）详见 `references/output-spec.md` §4.3
> 跨渲染器兼容性规则详见 `rules/mermaid-style-rules.md` §7
> **HTML 输出硬约束（强制执行契约）** 详见 `references/html-format-spec.md` §4.5——包含内容黑名单系统（8类禁止输出）、纯内联样式铁律、暖纸墨色壳层色板、打印适配等。违反任一条将导致 Phase 7 阻断输出。

---

## 模块5：常见问题

> 常见问题（Q1-Q5：证据强度地区差异/图表提交法院/批量一致性/模糊时间处理/风险等级理解）详见 `references/output-spec.md` §6

---

## 降级与约束

### SOFT_DEGRADED 最小骨架

> 本节按 SOFT_DEGRADED 最小骨架 C+D+G 组织（本技能不再引用外部 `base/governance` 路径）

当资源或信息受限时，技能降级为最小骨架运行：
- **C) 待补充事实清单**：时间信息/证据材料/主体关系
- **D) 治理与禁区**：不生成确定性结论/不替代律师判断
- **G) 下一步行动**：补充具体日期/提供证据材料/明确主体关系

> 降级三表完整定义参见 `references/workflow-detail.md` §8

### 硬约束

- 不编造关键事实或法律结论
- 不将长段原文直接复制进图节点（单节点≤20字）
- 不输出混乱嵌套的Mermaid结构
- 不替代律师的专业法律判断
- 不省略L1辅助参考声明

---

## 规格索引

| 目录 | 文件 | 内容 |
|------|------|------|
| `references/` | `input-spec.md` | 输入参数定义、触发机制、证据坐标格式 |
| | `output-spec.md` | 输出结构定义、7种图表模板、质量标准 |
| | `workflow-detail.md` | 7 Phase工作流详细说明、降级骨架 |
| | `legal-references.md` | 证据强度分级框架、法规索引 |
| | `html-format-spec.md` | **v2.5.0** 纯内联样式铁律/SLOT/黑名单/壳层色板 |
| `rules/` | `chart-selection-rules.md` | 图表选型决策规则 |
| | `mermaid-style-rules.md` | Mermaid代码风格规范、配色规范 |
| | `evidence-strength-framework.md` | 证据强度三级分级框架 |
| | `template-enforcement-rules.md` | 模板执行强制规则 |
| `assets/` | `html-template.html` | **v2.5.0** 纯内联样式HTML模板骨架 |
| `templates/` | `chart-templates.md` | Mermaid 图表模板（A-G，轨3 与兜底路径） |
| | `components/README.md` | **v2.5.0** 组件路由与校验标记总表 |
| | `components/c09-timeline.md` | 时间轴组件（轨1） |
| | `components/c13-flow-chart.md` | 流程图组件（轨1） |
| | `components/c12-risk-matrix.md` | 风险矩阵组件（轨1） |
| | `components/c01-basic-table.md` | 基础表格组件（轨1） |
| | `components/c17-subject-relation.md` | 主体关系图组件（轨2，≤5 节点） |
| | `components/c15-evidence-chain.md` | 证据链图组件（轨2，线性） |
| | `components/c16-fact-evidence-map.md` | 事实-证据映射组件（轨2，结构化） |
| `scripts/` | `mermaid-color-validator.py` | Mermaid色值校验器 |
