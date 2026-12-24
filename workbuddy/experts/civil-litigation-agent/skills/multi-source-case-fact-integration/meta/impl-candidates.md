# 多源案件事实整合 - 脚本化候选项

本文件记录技能中识别出的脚本化机会和对应的处理器实现计划。

---

## 已识别脚本化候选

### 1. D4 - 结构化提取处理器

**候选ID**：D4-extract-fact-multisource

| 属性 | 值 |
|------|-----|
| **类型** | D4 结构化提取 |
| **置信度** | 0.85 |
| **优先级** | 高 |
| **状态** | 已生成 stub |

**来源依据**：
- 技能核心功能涉及从多源材料提取事实字段
- 需要解析文本、识别法律事实节点
- 需提取时间、主体、内容等结构化要素

**实现文件**：`scripts/processors/extract_fact_multisource.py`

**核心功能**：
- 材料类型识别（陈述/书证/电子数据/证言）
- 法律事实节点提取
- 时间信息规范化
- 主体识别与关联

**输入接口**：
```python
def extract_facts(materials: List[Material], case_type: str) -> List[FactNode]:
    """
    从多源材料中提取事实节点
    
    Args:
        materials: 材料列表，每项包含内容和来源标识
        case_type: 案件类型
    
    Returns:
        事实节点列表
    """
```

---

### 2. D3 - 冲突检测处理器

**候选ID**：D3-conflict-detector

| 属性 | 值 |
|------|-----|
| **类型** | D3 规则判断 |
| **置信度** | 0.80 |
| **优先级** | 高 |
| **状态** | 已生成 stub |

**来源依据**：
- 需要识别时间冲突、内容冲突、存在冲突
- 涉及条件判断规则（如果A与B矛盾，则标记冲突）
- 需要分类冲突类型和严重程度

**实现文件**：`scripts/processors/conflict_detector.py`

**核心功能**：
- 时间冲突检测（同一事件不同时间描述）
- 内容冲突检测（同一事件不同内容描述）
- 存在冲突检测（一方主张存在 vs 另一方否认）
- 冲突严重程度评估

**输入接口**：
```python
def detect_conflicts(fact_nodes: List[FactNode]) -> List[Conflict]:
    """
    检测事实节点间的冲突
    
    Args:
        fact_nodes: 事实节点列表
    
    Returns:
        冲突列表
    """
```

---

### 3. D1 - 可信度评估处理器

**候选ID**：D1-credibility-assessor

| 属性 | 值 |
|------|-----|
| **类型** | D1 数值计算 |
| **置信度** | 0.78 |
| **优先级** | 中 |
| **状态** | 已生成 stub |

**来源依据**：
- 需要基于多维度计算可信度评分
- 涉及数值计算（0-100分制）
- 需要加权算法综合各维度得分

**实现文件**：`scripts/processors/credibility_assessor.py`

**核心功能**：
- 来源数量评分（单方/双方/多方）
- 证据形式评分（原件/复印件/电子数据/陈述）
- 来源关系评分（中立/利害关系）
- 印证程度评分（独立印证/孤证/矛盾）
- 综合可信度计算

**输入接口**：
```python
def assess_credibility(fact_node: FactNode, 
                       sources: List[Source],
                       evidence: List[Evidence]) -> CredibilityScore:
    """
    评估事实节点的可信度
    
    Args:
        fact_node: 事实节点
        sources: 来源列表
        evidence: 证据列表
    
    Returns:
        可信度评分对象
    """
```

---

## 未来扩展候选

### 潜在候选：文本相似度计算

**类型**：D4 结构化提取增强

**描述**：用于识别相似事实进行归并整合

**可行性**：待评估

**依赖**：可能需要外部库（如 sklearn、sentence-transformers）

---

### 潜在候选：时间推理引擎

**类型**：D2 日期推算

**描述**：处理模糊时间（如"大约3月"）、推算时间间隔

**可行性**：低优先级

**依赖**：dateparser 库

---

## 实现优先级

| 优先级 | 候选 | 原因 |
|--------|------|------|
| P0 | extract_fact_multisource | 核心功能，高频调用 |
| P0 | conflict_detector | 核心功能，高频调用 |
| P1 | credibility_assessor | 辅助功能，可后期优化 |
| P2 | 文本相似度 | 增强功能，当前手动实现也可接受 |
| P2 | 时间推理 | 增强功能，当前规则处理也可接受 |

---

## 版本信息

- **文档版本**：v1.0.0
- **对应技能版本**：v1.0.0
- **更新日期**：2026-03-19
