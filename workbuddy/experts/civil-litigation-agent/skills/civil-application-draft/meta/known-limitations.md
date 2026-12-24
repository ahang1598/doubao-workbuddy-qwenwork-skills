# 已知局限性（known-limitations.md）

## 脚本实现状态

当前版本中，10 个处理器脚本均为设计规格，尚未有实际 Python 实现：

| 优先级 | 脚本 | 状态 | 影响 |
|--------|------|------|------|
| P0 | `validate_input.py` | 设计规格 | 输入验证通过 Agent 内联逻辑完成 |
| P0 | `document_assembler.py` | 设计规格 | 文书组装通过 Agent 内联逻辑完成 |
| P0 | `risk_advisor.py` | 设计规格 | 风险提示通过 Agent 内联逻辑完成 |
| P0 | `legal_matcher.py` | 设计规格 | 法律匹配仅依赖 TypeSpec 预置 |
| P1 | `type_classifier.py` | 设计规格 | T4 子类型分类通过 Agent 内联完成 |
| P1 | `guarantee_calc.py` | 设计规格 | T3 担保计算通过 Agent 内联完成 |
| P1 | `fee_calculator.py` | 设计规格 | T2 退费计算通过 Agent 内联完成 |
| P2 | `risk_assessor.py` | 设计规格 | T3 保全必要性论证通过内联完成 |
| P2 | `property_assessor.py` | 设计规格 | T3 财产线索评估通过内联完成 |
| P2 | `impact_analyzer.py` | 设计规格 | T4 程序影响分析通过内联完成 |

## TypeSpec JSON 局限

1. **legal_basis 未升级四层化结构**：当前 21 个 TypeSpec JSON 的 `legal_basis` 字段仍为扁平结构，未按 v1.5.0 定义的四层化标准（primary_basis / interpretation_basis / procedural_notes / local_variance_notes）升级。
2. **未包含 components 字段**：当前 TypeSpec JSON 未包含 `components` 数组，段落组件池标准仅定义在 SKILL.md 中。

## 示例覆盖局限

- 原 `examples/` 目录（含标准/边界示例及 expected-output）已移除，不再随包提供；如需示例基于用户输入即时生成。

## 类型覆盖局限

- **不含强制执行申请书**（及执行异议、追加被执行人等执行程序文书）：T1–T22 均为审理程序中的申请书。收到此类请求时按"类型不在范围内"处理并说明，不得硬套 T16 先予执行申请书；需要扩展时新增独立类型并先核验执行编现行条号。

## 输入模型局限

- 不支持批量生成（一次只能处理一个申请书类型）
- 不支持多申请人/多被申请人的复杂联合申请场景
- 程序上下文（procedural_context）依赖用户提供，无法自动推断当前程序阶段

## 法律依据局限

- 法条编号基于 2023 修正版民诉法 + 2022 修正版民诉法解释，如法规修订需手动更新
- 地方差异（local_variance_notes）覆盖有限，仅 T8（律师调查令）有较多地方规定

## 版本

最后更新：v2.3.0 (2026-04-08)
