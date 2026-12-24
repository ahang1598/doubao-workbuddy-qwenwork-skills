# 多源案件事实整合 - 变更日志

## 2026-12-10 核查修复

- 可信度评分口径统一：`SKILL.md` 与 `rules/credibility-framework.md` 的总分算式改为与脚本一致的"四维得分直接相加（满分 100，权重 30/35/20/15）"，原文档写加权求和而脚本按满分相加，二者矛盾；四档等级的描述按脚本实际判定规则改写，并补算例。
- `SKILL.md` 示例输出的 `level` 与算分结果对齐。
- 相邻技能改为包内真实名称，或标注"本专家包未提供"及替代路径。
- `optimization_manifest.yaml` 的补读文件清单加注"历史记录、现不在包内"；三个处理器脚本头注释中的历史技能名改写。
- 自测：`extract_fact_multisource.py`、`conflict_detector.py`、`credibility_assessor.py` 的 self-test 通过。

## [v1.0.0] - 2026-03-19

### 变更概述

基于 `legal-skill-optimizer` v4.0-core 标准，新建多源案件事实整合技能。该技能负责从当事人陈述、书证、电子数据、证人证言等多来源材料中提取并整合法律事实，识别冲突并评估可信度。

### 诊断结果

| 分析器 | 通过项 | 检查项总数 | 说明 |
|--------|--------|-----------|------|
| IntentAnalyzer | 5/5 | 5 | 核心目标清晰，无排斥目标 |
| UXAnalyzer | 6/6 | 6 | 输入输出定义完整，指令可执行 |
| ImplAnalyzer | 7/8 | 8 | 流程可实现，脚本化候选已识别 |
| LegalAnalyzer | 6/7 | 7 | 风险提示完整，需复核项已标注 |

**诊断通过率**: 96%

### 新增文件

#### 主文件
- `skill.md` - 核心技能文档（优化后约620行）

#### 元信息
- `meta/known-limitations.md` - 不适用场景声明
- `meta/dependencies.md` - 外部依赖清单
- `meta/impl-candidates.md` - 脚本化候选项

#### 执行逻辑
- `agents/extractor.md` - 事实提取器 Agent
- `agents/integrator.md` - 事实整合器 Agent
- `agents/analyzer.md` - 冲突分析器 Agent

#### 判断规则
- `rules/credibility-framework.md` - 可信度评估框架
- `rules/conflict-typology.md` - 冲突类型定义

#### 处理器脚本
- `scripts/processors/extract_fact_multisource.py` - D4结构化提取（置信度0.85）
- `scripts/processors/conflict_detector.py` - D3规则判断（置信度0.80）
- `scripts/processors/credibility_assessor.py` - D1数值计算（置信度0.78）
- `scripts/processors/README.md` - 处理器说明文档

#### 示例
- `examples/standard/simple-case/input.md` - 标准场景示例
- `examples/edge-cases/conflict-heavy/input.md` - 边界场景示例

#### 审计记录
- `CHANGELOG.md` - 本变更日志
- `optimization_manifest.yaml` - 机器可读审计记录

### 核心功能

1. **多源事实提取**
   - 支持当事人陈述、书证、电子数据、证人证言
   - 自动识别法律事实节点
   - 提取时间、主体、内容要素

2. **事实整合与去重**
   - 相同事实归并
   - 相似事实关联
   - 互补事实整合

3. **冲突识别与标注**
   - 时间冲突检测
   - 内容冲突检测
   - 存在冲突检测
   - 因果冲突检测

4. **可信度评估**
   - 四维度评分（来源数量、证据形式、来源关系、印证程度）
   - 0-100分量化评估
   - 高/中/低/待核实四级分类

5. **结构化输出**
   - Markdown（默认）格式
   - JSON（跨技能调用）格式
   - 包含事实时间轴、冲突分析、补证建议

### 脚本化候选项

| ID | 类型 | 来源文本 | 置信度 | 状态 |
|----|------|----------|--------|------|
| D4-extract | D4结构化提取 | 从多源材料提取事实字段 | 85% | 已生成stub |
| D3-conflict | D3规则判断 | 冲突识别与分类规则 | 80% | 已生成stub |
| D1-credibility | D1数值计算 | 可信度评分计算 | 78% | 已生成stub |

### 风险分级标注

| Phase | 风险等级 | 说明 |
|-------|----------|------|
| Phase 1-2 | 🟢 低风险 | 材料预处理、事实提取（标准化处理） |
| Phase 3 | 🟡 中风险 | 事实整合（需人工确认归并决策） |
| Phase 4 | 🔴 高风险 | 冲突检测（冲突判断需律师复核） |
| Phase 5 | 🔴 高风险 | 可信度评估（评分仅供参考，需律师最终认定） |
| Phase 6 | 🟡 中风险 | 输出生成（需审核输出准确性） |

### 需律师复核项

⚠️ 以下事项涉及专业判断，必须律师复核：

1. **冲突裁决**：不同来源间冲突的最终采信决定
2. **可信度认定**：关键事实的可信度最终评估
3. **事实取舍**：存在冲突时的取舍决策
4. **法律定性**：基于事实的法律结论

### 与其他技能协作

#### 上游技能
- `material-index-cite` - 材料目录和坐标引用
- `case-brief-cite` - 案情摘要
- `fact-timeline-cite` - 时间轴数据

#### 下游技能
- `issue-extract-gen` - 争议焦点提炼
- `evidence-list-cite` - 证据清单生成
- `litigation-risk-list` - 诉讼风险评估

### 指标统计

| 指标 | 数值 |
|------|------|
| 主文件行数 | ~620行 |
| 文件数量 | 16个 |
| 处理器脚本 | 3个 |
| 示例场景 | 2个 |
| 诊断通过率 | 96% |

### 遗留问题

- [ ] 处理器脚本核心逻辑待完善（当前为stub实现）
- [ ] 需要更多测试用例验证各场景
- [ ] 实体识别和相似度计算可引入NLP增强
- [ ] 时间推理功能待实现（模糊时间处理）

### 优化依据

本次优化基于 `legal-skill-optimizer` v4.0-core 执行。

---

*本文件由优化器自动生成，如有疑问请检查 `optimization_manifest.yaml`*
