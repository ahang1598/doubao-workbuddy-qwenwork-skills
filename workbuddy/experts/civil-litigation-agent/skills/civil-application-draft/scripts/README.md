# 脚本目录说明

本目录存放 civil-application-draft 的处理器脚本。

## 脚本清单（设计规格，待后续版本实现）

| 脚本名 | 来源技能 | 功能 | 调用Phase |
|--------|---------|------|----------|
| `validate_input.py` | preservation-app-draft | 统一输入验证器（字段完整性/格式/类型路由） | Phase 1 (必须) |
| `type_classifier.py` | party-change-draft | 申请子类型分类器（party-change 5种子类型） | Phase 2 (条件) |
| `risk_assessor.py` | preservation-app-draft | 保全必要性论证（四维度分析） | Phase 3-T3 |
| `property_assessor.py` | preservation-app-draft | 财产线索梳理评估（优先级排序+质量评分） | Phase 3-T3 |
| `guarantee_calc.py` | preservation-app-draft | 担保金额计算（诉前相当于请求数额/诉中不超过请求数额的30%） | Phase 3-T3 |
| `fee_calculator.py` | withdrawal-request-draft (新增) | 撤诉退费计算（减半规则） | Phase 3-T2 |
| `legal_matcher.py` | party-change-draft | 法律依据匹配（TypeSpec预置+自动补充） | Phase 4 (必须) |
| `document_assembler.py` | preservation-app-draft | 通用文书装配器（读skeleton→按TypeSpec组装） | Phase 5 (必须) |
| `impact_analyzer.py` | party-change-draft | 程序影响分析（结构/管辖/期限） | Phase 3-T4 |
| `risk_advisor.py` | party-change-draft + preservation-app-draft | 风险提示生成器（按TypeSpec.required_risks） | Phase 6 (必须) |

## 实现优先级

### P0 - v1.0 必须实现的脚本

这些脚本是7阶段管线正常运行的最低要求：

1. **validate_input.py** — 无此脚本则无法进行输入验证和类型路由
2. **document_assembler.py** — 无此脚本则无法生成申请书正文
3. **risk_advisor.py** — 无此脚本则无法生成风险提示
4. **legal_matcher.py** — 无此脚本则法律依据只能依赖 TypeSpec 预置

### P1 - v1.1 建议实现的脚本

5. **type_classifier.py** — T4 party-change 类型必需
6. **guarantee_calc.py** — T3 preservation 类型必需
7. **fee_calculator.py** — T2 withdrawal 类型推荐

### P2 - v1.2 可选实现

8. **risk_assessor.py** — T3 增强功能
9. **property_assessor.py** — T3 增强功能
10. **impact_analyzer.py** — T4 增强功能

## 接口规范

每个处理器脚本应遵循以下接口模式：

```python
def process(input_data: dict, typespec: dict) -> dict:
    """
    Args:
        input_data: 标准化后的用户输入数据
        typespec: 对应的 TypeSpec 配置对象
    
    Returns:
        dict: 处理结果，包含：
            - success: bool
            - data: 处理结果数据
            - warnings: list[str] (警告信息)
            - errors: list[str] (错误信息)
            - confidence: float (0-1, 处理结果置信度)
    """
```

> 注意：当前版本(v1.0)中，这些脚本的设计规格已定义在 SKILL.md 和 workflow-detail.md 中，
> Python 实现代码将在后续版本中补全。在脚本未实现前，管线通过 Agent 内联逻辑完成相应处理。
