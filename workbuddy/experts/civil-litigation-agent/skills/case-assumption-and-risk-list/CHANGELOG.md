---
skill-name: assumption_risk_list
optimizer-version: legal-skill-optimizer
optimized-at: 2026-03-13
impact-filter: all
original-intent: 在咨询初期信息不完整时，系统化识别案件中的关键假设和不确定性因素
intent-confidence: high
intent-notes: 无歧义
---

# 变更日志

## 文件清单（输入）

| 文件路径 | 状态 | 角色 |
|----------|------|------|
| skill.md | ✅ 已读取 | 主文件 |

## 结构补齐记录

| 路径 | 原状态 | 输出状态 | 说明 |
|------|--------|----------|------|
| skill.md | 存在 | 已优化 | 主文件内容优化 |
| agents/ | 缺失 | 已创建 | 结构补齐（空目录） |
| rules/ | 缺失 | 已创建 | 结构补齐 |
| rules/risk-framework.md | 缺失 | 已创建 | 新增风险分级标准 |
| rules/assumption-categories.md | 缺失 | 已创建 | 新增假设分类体系 |
| rules/jurisdiction-rules/ | 缺失 | 已创建 | 结构补齐 |
| rules/jurisdiction-rules/mainland-china.md | 缺失 | 已创建 | 新增管辖规则 |
| templates/ | 缺失 | 已创建 | 结构补齐（空目录） |
| references/ | 缺失 | 已创建 | 结构补齐（空目录） |
| assets/ | 存在 | 原样保留 | 原有目录保留 |
| scripts/ | 存在 | 原样保留 | 原有目录保留 |
| scripts/infra/ | 缺失 | 已创建 | 结构补齐（空目录） |
| scripts/processors/ | 缺失 | 已创建 | 结构补齐（空目录） |
| examples/standard/ | 缺失 | 已创建 | 结构补齐 |
| examples/standard/loan-dispute/ | 缺失 | 已创建 | 新增标准示例 |
| examples/edge-cases/ | 缺失 | 已创建 | 结构补齐（空目录） |
| examples/regression/ | 缺失 | 已创建 | 结构补齐（空目录） |
| tests/ | 缺失 | 已创建 | 结构补齐（空目录） |
| meta/known-limitations.md | 缺失 | 已创建 | 新增局限声明 |
| meta/dependencies.md | 缺失 | 已创建 | 新增依赖声明 |
| meta/impl-candidates.md | 缺失 | 已创建 | D分析器输出 |
| CHANGELOG.md | 缺失 | 已创建 | 本次优化记录 |

## 变更统计

| 维度 | 检查项总数 | 通过 | 变更项数 | 跳过（impact-filter）|
|------|------------|------|----------|----------------------|
| 架构（A） | 6 | 4 | 2 | 0 |
| 触发（B） | 4 | 4 | 0 | 0 |
| 用户体验（C） | 5 | 3 | 2 | 0 |
| 法律专项（L） | 9 | 0 | 9 | 0 |

## 信息依赖确认状态

| 依赖类型 | 依赖名称 | 确认状态 | 说明 |
|----------|----------|----------|------|
| 权威依据 | 《中华人民共和国民法典》 | ✅已确认 | 现行有效，2021年1月1日起施行 |
| 权威依据 | 《中华人民共和国民事诉讼法》 | ✅已确认 | 2023年修正，现行有效 |
| 权威依据 | 《最高人民法院关于民事诉讼证据的若干规定》 | ✅已确认 | 2019年修正，现行有效 |
| 外部数据 | 无 | - | 本技能不依赖外部实时数据 |

## 变更明细

### skill.md

| 位置 | 检查项 | 影响 | 变更类型 | 原内容摘要 | 修改说明 |
|------|--------|------|----------|------------|----------|
| frontmatter | L1 | 高 | 新增 | 无管辖范围声明 | 新增 `jurisdiction: 中国大陆（不含港澳台）` |
| frontmatter | L8 | 中 | 新增 | 无优化日期 | 新增 `optimized-at: 2026-03-13` |
| 依赖声明章节 | A4 | 高 | 新增 | 无依赖声明 | 新增完整依赖声明表格，包含降级行为 |
| 处理流程章节 | A1 | 高 | 修改 | 流程描述抽象 | 新增完整处理流程（Phase 1-5），包含动作-输出-判断-降级格式 |
| 处理流程章节 | A2 | 高 | 新增 | 无异常路径 | 每个步骤增加判断和降级行为 |
| 不适用场景章节 | L7 | 高 | 修改 | 有声明但无独立文件 | 新增引用 known-limitations.md 的链接 |
| 输出规范章节 | C2 | 中 | 新增 | 无降级说明 | 输出包含降级行为说明 |

### 新增文件

| 文件 | 检查项 | 说明 |
|------|--------|------|
| meta/known-limitations.md | L7 | 不适用场景声明 |
| meta/dependencies.md | A4/L9 | 外部依赖清单 |
| meta/impl-candidates.md | D | 分析器D输出 |
| rules/risk-framework.md | L3 | 风险分级标准 |
| rules/assumption-categories.md | A3 | 假设分类体系独立文件 |
| rules/jurisdiction-rules/mainland-china.md | L1/L2/L6 | 管辖规则 |
| examples/standard/loan-dispute/ | C5 | 标准场景示例 |

## 示例资产明细

| 目录 | 示例名称 | 处理决策 | 教学目的 |
|------|----------|----------|----------|
| standard/ | loan-dispute | 新增 | 标准场景下假设分析的完整输入输出格式 |

示例总数：原始 0 个 → 输出 1 个 ✅

## 实现方式分析（分析器 D）

| 候选项总数 | 高优先级 | 中优先级 | 低优先级 | 生成 stub 数 | 改写文件数 |
|------------|----------|----------|----------|-------------|-----------|
| 3 | 0 | 2 | 1 | 0 | 0 |

### 未处理的候选项

| 候选项 | 原因 |
|--------|------|
| Phase 1.1 案情摘要解析（D2 结构化提取） | 需语义理解，提示词实现可接受 |
| Phase 2.2 风险等级评估（D3 规则匹配） | 规则待细化，暂不脚本化 |
| Phase 3.2 优先级排序（D5 批量循环） | 优先级低，排序逻辑简单 |

**决策**：本次优化未生成脚本 stub 文件，原因详见 `meta/impl-candidates.md`。

## 分析器来源

| 分析器 | 来源 |
|--------|------|
| 架构（A1–A6） | 内置规则 |
| 触发（B1–B4） | 内置规则 |
| 用户体验（C1–C5） | 内置规则 |
| 法律专项（L1–L9） | 内置规则 |

## 输出完整性校验

| 校验项 | 结果 |
|--------|------|
| 原包所有文件均出现在输出包中 | ✅ 1/1 |
| 主文件命名为 `skill.md` | ✅ |
| `agents/` 目录存在 | ✅ 结构补齐 |
| `rules/` 目录存在 | ✅ 结构补齐 |
| `templates/` 目录存在 | ✅ 结构补齐 |
| `references/` 目录存在 | ✅ 结构补齐 |
| `assets/` 目录存在 | ✅ 原样保留 |
| `scripts/infra/` 目录存在 | ✅ 结构补齐 |
| `scripts/processors/` 目录存在 | ✅ 结构补齐 |
| `examples/standard/` 目录存在 | ✅ 结构补齐 |
| `examples/edge-cases/` 目录存在 | ✅ 结构补齐 |
| `examples/regression/` 目录存在 | ✅ 结构补齐 |
| `tests/` 目录存在 | ✅ 结构补齐 |
| `meta/` 目录存在 | ✅ 结构补齐 |
| `CHANGELOG.md` 已生成 | ✅ |
| 示例总数 ≥ 原始总数 | ✅ 1 ≥ 0 |

## 2026-12-10 引用修复

- 技能名 `assumption-risk-list` 统一为目录名 `case-assumption-and-risk-list`（`SKILL.md` 相邻技能表、`meta/dependencies.md`、`meta/known-limitations.md`、`rules/assumption-categories.md`）。
- `lead-eval-civil`、`case-brief-cite` 标注"本专家包未提供"。
- `tests/test-plan.md`：写明测试用例尚未编写，补充前以测试策略为准。
