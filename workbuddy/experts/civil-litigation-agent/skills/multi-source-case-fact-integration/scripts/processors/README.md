# 多源案件事实整合 - 处理器脚本

本目录包含 civil-fact-multisource 技能的处理器脚本实现。

---

## 处理器列表

### 1. extract_fact_multisource.py

**类型**: D4 结构化提取  
**置信度**: 0.85  
**优先级**: P0

**功能**:
- 从多来源材料中提取法律事实节点
- 识别材料类型（陈述/书证/电子数据/证言）
- 提取时间、主体、内容等要素
- 建立来源追溯链

**输入**:
```python
{
    "materials": [
        {
            "id": "材料ID",
            "type": "STATEMENT/DOCUMENT/ELECTRONIC/TESTIMONY",
            "source": "来源标识",
            "content": "材料内容",
            "party": "所属方（可选）"
        }
    ],
    "case_type": "案件类型"
}
```

**输出**:
```python
{
    "fact_nodes": [...],      # 事实节点列表
    "total_materials": 5,     # 材料总数
    "extracted_facts": 12,    # 提取事实数
    "extraction_log": [...]   # 提取日志
}
```

**调用时机**: Phase 2 事实提取阶段

---

### 2. conflict_detector.py

**类型**: D3 规则判断  
**置信度**: 0.80  
**优先级**: P0

**功能**:
- 检测事实节点间的各类冲突
- 识别时间冲突、内容冲突、存在冲突
- 评估冲突严重程度
- 提供裁决建议

**输入**:
```python
{
    "fact_nodes": [
        {
            "id": "事实ID",
            "event": "事件描述",
            "timestamp": "时间",
            "entities": ["涉及主体"],
            "source_refs": ["来源引用"]
        }
    ]
}
```

**输出**:
```python
{
    "conflicts": [
        {
            "id": "冲突ID",
            "type": "time_conflict/content_conflict/...",
            "severity": "high/medium/low",
            "description": "冲突描述",
            "involved_facts": ["涉及事实ID"],
            "versions": [...],
            "resolution_hint": "裁决建议",
            "requires_review": true
        }
    ],
    "total_facts": 12,
    "conflict_count": 3
}
```

**调用时机**: Phase 4 冲突检测阶段

---

### 3. credibility_assessor.py

**类型**: D1 数值计算  
**置信度**: 0.78  
**优先级**: P1

**功能**:
- 基于多维度计算可信度评分
- 评估来源数量、证据形式、来源关系、印证程度
- 应用调整因子
- 输出可信度等级

**输入**:
```python
{
    "fact_id": "事实ID",
    "sources": [
        {
            "id": "来源ID",
            "type": "multi_party/dual_party/single_party_third/single_party",
            "relation": "neutral_official/neutral_third/...",
            "party": "所属方"
        }
    ],
    "evidence": [
        {
            "id": "证据ID",
            "form": "original_document/copy/witness/...",
            "material_id": "材料ID",
            "is_original": true/false
        }
    ],
    "has_conflict": true/false,
    # 可选：显式调整因子，键见 rules/credibility-framework.md「调整因子」
    "adjustment_flags": {
        "admission": true/false,          # 显式给出时优先于按 opposing_party 自动识别
        "estoppel": true, "plausible": true,
        "self_contradiction": true, "implausible": true,
        "conflict": true, "witness_evasion": true
    }
}
```

**评分口径**：总分 = 来源数量分 + 证据形式分 + 来源关系分 + 印证程度分（满分 30/35/20/15，合计 100），再应用调整因子。`sources.type` 与实际来源情况不一致时以脚本按 `party`/`relation` 的判定为准。

**输出**:
```python
{
    "fact_id": "事实ID",
    "credibility": {
        "score": 92,           # 总分 (0-100)
        "level": "high",       # 等级
        "dimension_scores": {  # 各维度得分
            "source_count": 25,
            "evidence_form": 35,
            "source_relation": 12,
            "corroboration": 10
        },
        "adjustment_factors": ["对方自认(+10)"],
        "assessment_notes": ["多方确认: 2方", "证据: 1项，其中原件1项"]
    }
}
```

**调用时机**: Phase 5 可信度评估阶段

---

## 使用方式

### 直接导入调用

```python
from extract_fact_multisource import extract_facts
from conflict_detector import detect_conflicts
from credibility_assessor import assess_credibility

# 提取事实
facts_result = extract_facts(materials, case_type)

# 检测冲突
conflicts_result = detect_conflicts(facts_result["fact_nodes"])

# 评估可信度
credibility_result = assess_credibility(fact_data)
```

### 命令行测试

```bash
# 测试事实提取
python extract_fact_multisource.py

# 测试冲突检测
python conflict_detector.py

# 测试可信度评估
python credibility_assessor.py
```

---

## 依赖要求

- Python 3.8+
- 标准库（无外部依赖）
- 可选增强：`dateparser`, `pydantic`

---

## 实现状态

| 处理器 | 状态 | 完成度 | 备注 |
|--------|------|--------|------|
| extract_fact_multisource | ✅ stub | 70% | 关键词规则提取；自测通过（2026-12-10 修正材料类型解析） |
| conflict_detector | ✅ stub | 75% | 核心逻辑待完善 |
| credibility_assessor | ✅ stub | 80% | 规则打分，自测 5 用例通过（2026-12-10 修正总分公式）；非法律认定 |

---

## 待实现功能

1. **extract_fact_multisource.py**
   - [ ] 更精确的实体识别（NLP）
   - [ ] 时间推理（模糊时间处理）
   - [ ] 事实相似度计算（文本嵌入）

2. **conflict_detector.py**
   - [ ] 因果关系推理
   - [ ] 证据冲突检测增强
   - [ ] 冲突链分析

3. **credibility_assessor.py**
   - [ ] 机器学习模型支持
   - [ ] 历史案例学习
   - [ ] 领域特定规则

---

## 版本信息

- **文档版本**: v1.0.1
- **对应技能版本**: v1.0.1
- **更新日期**: 2026-12-10
