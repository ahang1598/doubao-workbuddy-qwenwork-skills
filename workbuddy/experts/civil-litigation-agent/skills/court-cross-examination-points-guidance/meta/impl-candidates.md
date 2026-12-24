# 实现方式候选项

本文档由 legal-skill-optimizer D分析器自动生成，列出 skill.md 执行流程中适合脚本化的逻辑片段。

## 候选项统计

| 优先级 | 数量 | 说明 |
|--------|------|------|
| 🔴 高 | 3 | 计算类、提取类 |
| 🟡 中 | 2 | 规则匹配类 |
| 🟢 低 | 1 | 批量循环类 |

---

## 高优先级候选项

### #D1: 输入验证与解析

**来源**：skill.md Step 1

**识别原因**：结构化提取（D2）

**描述**：验证输入数据格式，检查必填字段，评估数据质量

**建议实现**：extractor_template.py

**生成脚本**：`scripts/processors/validate_cross_points_input.py`

**接口定义**：
```python
def validate(input_data: Dict) -> Dict:
    """
    验证输入数据
    
    Args:
        input_data: 原始输入数据
        
    Returns:
        验证结果字典，包含 is_valid, errors, warnings, quality_score
    """
```

---

### #D2: 对方证据三性分析

**来源**：skill.md Step 3

**识别原因**：规则匹配（D3）

**描述**：对对方每项证据进行真实性、合法性、关联性分析，评估证明力

**建议实现**：rule_engine_template.py

**生成脚本**：`scripts/processors/analyze_opponent_evidence.py`

**接口定义**：
```python
def analyze(opponent_evidence: List[Dict]) -> List[Dict]:
    """
    分析对方证据
    
    Args:
        opponent_evidence: 对方证据清单
        
    Returns:
        质证要点列表，包含三性分析结果、证明力评估、攻击策略
    """
```

---

### #D3: 证据突袭风险计算

**来源**：skill.md Step 5

**识别原因**：数值计算（D1）

**描述**：基于多项指标计算证据突袭风险分数，判定风险等级

**建议实现**：calculator_template.py

**生成脚本**：`scripts/processors/predict_evidence_surprise.py`

**接口定义**：
```python
def predict(
    opponent_evidence: List[Dict],
    disputed_issues: List[str],
    case_type: str
) -> Dict:
    """
    预判证据突袭风险
    
    Args:
        opponent_evidence: 对方证据清单
        disputed_issues: 争议焦点列表
        case_type: 案件类型
        
    Returns:
        风险评估结果，包含 risk_level, risk_score, anticipated_scenarios
    """
```

---

## 中优先级候选项

### #D4: 己方证据弱点识别

**来源**：skill.md Step 4

**识别原因**：规则匹配（D3）

**描述**：识别己方证据可能存在的弱点，预测对方攻击方向

**建议实现**：rule_engine_template.py

**生成脚本**：`scripts/processors/analyze_self_evidence_weaknesses.py`

---

### #D5: 应对预案生成

**来源**：skill.md Step 6

**识别原因**：规则匹配（D3）

**描述**：基于预判的突袭场景生成应对预案，包括程序性和实体性策略

**建议实现**：rule_engine_template.py

**规划脚本**：`generate_surprise_response_plan.py`（包内未提供，不得调用；未实现前由模型按 SKILL.md 应对策略规则直办）

**状态**：已规划，待实现

---

## 低优先级候选项

### #D6: 输出格式化

**来源**：skill.md Step 8

**识别原因**：批量循环（D5）

**描述**：将分析结果格式化为Markdown或JSON输出

**建议实现**：使用现有脚本 format_output.py

**状态**：复用已有脚本

---

## 降级说明

以下逻辑保持提示词实现（不适合脚本化）：

1. **质证策略决策**：涉及复杂的法律判断和庭审经验，需人工决策
2. **程序权利选择**：涉及具体程序策略选择，需根据庭审情况灵活调整
3. **法官心证预测**：超出技术能力边界，明确禁止

---

## 脚本依赖关系

```
validate_cross_points_input
    ↓
analyze_opponent_evidence → format_cross_points_output
    ↓                           ↓
analyze_self_evidence_weaknesses → export_pdf
    ↓
predict_evidence_surprise
    ↓
generate_surprise_response_plan
```

---

## 实施建议

1. **阶段1**：部署输入验证和对方证据分析脚本（高优先级）
2. **阶段2**：部署证据突袭预判和己方弱点分析脚本（高/中优先级）
3. **阶段3**：完善应对预案生成脚本（中优先级）
4. **阶段4**：集成测试和优化

---

*生成时间：2026-03-14*
*生成工具：legal-skill-optimizer v2.1*
