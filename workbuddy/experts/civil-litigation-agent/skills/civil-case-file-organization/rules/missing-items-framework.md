# 缺失项识别规则

本文档定义民事案件材料的缺失项识别规则，根据案件阶段和案件类型识别常见缺失材料。

---

## 核心原则

### 识别策略

1. **案件阶段优先**：根据案件当前阶段识别必需材料
2. **案件类型辅助**：根据案件类型识别特定材料
3. **必需程度分级**：区分必需、条件必需、推荐材料
4. **动态更新**：根据材料增减动态更新缺失项

---

## 一、按案件阶段识别

### 1.1 立案前准备

| 材料类型 | 必需程度 | 说明 | 识别依据 |
|----------|----------|------|----------|
| 起诉状 | 必需 | 原件，份数为当事人人数+1 | 文件名含"起诉状" |
| 当事人身份证明材料 | 必需 | 身份证复印件/营业执照 | 文件名含"身份证"、"营业执照" |
| 授权委托书 | 条件必需 | 委托代理人时需提供 | 案件信息中存在代理人 |
| 律师事务所函 | 条件必需 | 委托律师时需提供 | 案件信息中存在律师 |
| 律师执业证复印件 | 条件必需 | 委托律师时需提供 | 案件信息中存在律师 |
| 证据材料 | 必需 | 支持诉讼请求的证据 | 存在证据类材料 |
| 管辖依据材料 | 条件必需 | 合同约定管辖条款 | 案件涉及管辖争议 |
| 财产线索材料 | 条件必需 | 如需保全 | 用户明确要求保全 |

**识别逻辑**：

```python
def check_filing_stage_materials(file_list, case_info):
    """检查立案阶段材料完整性"""
    missing_items = []
    
    # 必需材料
    if not has_file_by_keyword(file_list, "起诉状"):
        missing_items.append({
            "material_type": "起诉状",
            "required_level": "必需",
            "reason": "立案必备文书"
        })
    
    if not has_file_by_keyword(file_list, ["身份证", "营业执照"]):
        missing_items.append({
            "material_type": "当事人身份证明材料",
            "required_level": "必需",
            "reason": "立案必备材料"
        })
    
    # 条件必需材料
    if case_info.get("has_agent") and not has_file_by_keyword(file_list, "授权委托书"):
        missing_items.append({
            "material_type": "授权委托书",
            "required_level": "条件必需",
            "reason": "委托代理人时需提供"
        })
    
    if case_info.get("has_lawyer"):
        if not has_file_by_keyword(file_list, "律师事务所函"):
            missing_items.append({
                "material_type": "律师事务所函",
                "required_level": "条件必需",
                "reason": "委托律师时需提供"
            })
        if not has_file_by_keyword(file_list, "律师执业证"):
            missing_items.append({
                "material_type": "律师执业证复印件",
                "required_level": "条件必需",
                "reason": "委托律师时需提供"
            })
    
    return missing_items
```

---

### 1.2 举证期内

| 材料类型 | 必需程度 | 说明 | 识别依据 |
|----------|----------|------|----------|
| 证据清单 | 必需 | 按法院要求格式 | 文件名含"证据清单"或"证据目录" |
| 证据目录 | 推荐 | 按证明目的分类 | 文件名含"证据目录" |
| 证据原件 | 必需 | 开庭时核对 | 存在证据类材料 |
| 补充证据 | 条件必需 | 如有新发现 | 举证期内新发现的证据 |

**识别逻辑**：

```python
def check_evidence_stage_materials(file_list, case_info):
    """检查举证阶段材料完整性"""
    missing_items = []
    
    # 必需材料
    if not has_file_by_keyword(file_list, ["证据清单", "证据目录"]):
        missing_items.append({
            "material_type": "证据清单",
            "required_level": "必需",
            "reason": "举证必备材料"
        })
    
    # 条件必需材料
    evidence_files = get_files_by_category(file_list, "证据材料类")
    if len(evidence_files) > 0:
        # 检查是否有证据原件核对清单
        if not has_file_by_keyword(file_list, "证据原件核对清单"):
            missing_items.append({
                "material_type": "证据原件核对清单",
                "required_level": "条件必需",
                "reason": "开庭时需核对证据原件"
            })
    
    return missing_items
```

---

### 1.3 庭前准备

| 材料类型 | 必需程度 | 说明 | 识别依据 |
|----------|----------|------|----------|
| 代理词 | 推荐 | 代理意见 | 文件名含"代理词" |
| 质证意见 | 推荐 | 针对对方证据 | 文件名含"质证意见" |
| 庭审提纲 | 推荐 | 发言要点 | 文件名含"庭审提纲" |
| 证人出庭申请书 | 条件必需 | 如有证人 | 案件涉及证人证言 |
| 鉴定申请书 | 条件必需 | 如需鉴定 | 案件涉及鉴定需求 |

**识别逻辑**：

```python
def check_pretrial_stage_materials(file_list, case_info):
    """检查庭前准备阶段材料完整性"""
    missing_items = []
    
    # 推荐材料
    if not has_file_by_keyword(file_list, "代理词"):
        missing_items.append({
            "material_type": "代理词",
            "required_level": "推荐",
            "reason": "有助于表达代理意见"
        })
    
    if not has_file_by_keyword(file_list, "质证意见"):
        missing_items.append({
            "material_type": "质证意见",
            "required_level": "推荐",
            "reason": "有助于质证对方证据"
        })
    
    # 条件必需材料
    if case_info.get("has_witness") and not has_file_by_keyword(file_list, "证人出庭申请书"):
        missing_items.append({
            "material_type": "证人出庭申请书",
            "required_level": "条件必需",
            "reason": "案件涉及证人证言"
        })
    
    if case_info.get("needs_appraisal") and not has_file_by_keyword(file_list, "鉴定申请书"):
        missing_items.append({
            "material_type": "鉴定申请书",
            "required_level": "条件必需",
            "reason": "案件涉及鉴定需求"
        })
    
    return missing_items
```

---

### 1.4 结案归档

| 材料类型 | 必需程度 | 说明 | 识别依据 |
|----------|----------|------|----------|
| 判决书/裁定书/调解书 | 必需 | 裁判文书 | 文件名含"判决书"、"裁定书"、"调解书" |
| 送达回证 | 必需 | 送达证明 | 文件名含"送达回证" |
| 执行申请书 | 条件必需 | 如需执行 | 判决生效需执行 |
| 上诉状 | 条件必需 | 如上诉 | 当事人决定上诉 |

**识别逻辑**：

```python
def check_closure_stage_materials(file_list, case_info):
    """检查结案归档阶段材料完整性"""
    missing_items = []
    
    # 必需材料
    if not has_file_by_keyword(file_list, ["判决书", "裁定书", "调解书"]):
        missing_items.append({
            "material_type": "判决书/裁定书/调解书",
            "required_level": "必需",
            "reason": "结案必备文书"
        })
    
    if not has_file_by_keyword(file_list, "送达回证"):
        missing_items.append({
            "material_type": "送达回证",
            "required_level": "必需",
            "reason": "送达证明"
        })
    
    # 条件必需材料
    if case_info.get("needs_enforcement") and not has_file_by_keyword(file_list, "执行申请书"):
        missing_items.append({
            "material_type": "执行申请书",
            "required_level": "条件必需",
            "reason": "判决生效需执行"
        })
    
    if case_info.get("will_appeal") and not has_file_by_keyword(file_list, "上诉状"):
        missing_items.append({
            "material_type": "上诉状",
            "required_level": "条件必需",
            "reason": "当事人决定上诉"
        })
    
    return missing_items
```

---

## 二、按案件类型识别

### 2.1 买卖合同纠纷

| 材料类型 | 必需程度 | 说明 |
|----------|----------|------|
| 合同原件/复印件 | 必需 | 买卖合同 |
| 付款凭证 | 必需 | 转账记录、收据 |
| 交货凭证 | 条件必需 | 送货单、签收单 |
| 质量异议材料 | 条件必需 | 如有质量争议 |

### 2.2 借款合同纠纷

| 材料类型 | 必需程度 | 说明 |
|----------|----------|------|
| 借条/借款合同 | 必需 | 借款关系证明 |
| 转账凭证 | 必需 | 借款交付证明 |
| 催款记录 | 推荐 | 催收证据 |
| 利息计算说明 | 推荐 | 利息计算依据 |

### 2.3 劳动争议

| 材料类型 | 必需程度 | 说明 |
|----------|----------|------|
| 劳动合同 | 必需 | 劳动关系证明 |
| 工资记录 | 必需 | 工资发放证明 |
| 社保缴纳记录 | 条件必需 | 社保关系证明 |
| 解除劳动关系证明 | 条件必需 | 解除劳动关系证明 |

### 2.4 建设工程合同纠纷

| 材料类型 | 必需程度 | 说明 |
|----------|----------|------|
| 建设工程施工合同 | 必需 | 合同关系证明 |
| 工程签证单 | 条件必需 | 工程变更证明 |
| 竣工验收报告 | 条件必需 | 竣工验收证明 |
| 工程结算书 | 条件必需 | 工程结算证明 |

### 2.5 租赁合同纠纷

| 材料类型 | 必需程度 | 说明 |
|----------|----------|------|
| 租赁合同 | 必需 | 租赁关系证明 |
| 租金支付凭证 | 必需 | 租金支付证明 |
| 房屋交接单 | 条件必需 | 房屋交接证明 |
| 维修记录 | 条件必需 | 维修证据 |

---

## 三、综合识别逻辑

### 3.1 主函数

```python
def identify_missing_items(file_list, case_info):
    """
    综合识别缺失材料
    
    Args:
        file_list: 已有文件列表
        case_info: 案件信息（阶段、类型、当事人等）
    
    Returns:
        {
            "missing_items": [...],
            "total_count": 总缺失数,
            "required_count": 必需缺失数,
            "conditional_count": 条件必需缺失数,
            "recommended_count": 推荐缺失数
        }
    """
    missing_items = []
    
    # 1. 按案件阶段识别
    stage = case_info.get("stage", "立案前")
    if stage == "立案前":
        missing_items.extend(check_filing_stage_materials(file_list, case_info))
    elif stage == "举证期":
        missing_items.extend(check_evidence_stage_materials(file_list, case_info))
    elif stage == "庭前准备":
        missing_items.extend(check_pretrial_stage_materials(file_list, case_info))
    elif stage == "结案归档":
        missing_items.extend(check_closure_stage_materials(file_list, case_info))
    
    # 2. 按案件类型识别
    case_type = case_info.get("case_type")
    if case_type:
        missing_items.extend(check_case_type_materials(file_list, case_type, case_info))
    
    # 3. 去重并统计
    missing_items = deduplicate_missing_items(missing_items)
    
    return {
        "missing_items": missing_items,
        "total_count": len(missing_items),
        "required_count": count_by_level(missing_items, "必需"),
        "conditional_count": count_by_level(missing_items, "条件必需"),
        "recommended_count": count_by_level(missing_items, "推荐")
    }
```

### 3.2 辅助函数

```python
def has_file_by_keyword(file_list, keywords):
    """检查是否存在包含关键词的文件"""
    if isinstance(keywords, str):
        keywords = [keywords]
    
    for file_info in file_list:
        file_name = file_info.get("file_name", "")
        for keyword in keywords:
            if keyword in file_name:
                return True
    return False

def get_files_by_category(file_list, category):
    """获取指定分类的文件列表"""
    return [f for f in file_list if f.get("category") == category]

def deduplicate_missing_items(missing_items):
    """去重缺失项"""
    seen = set()
    result = []
    for item in missing_items:
        key = item["material_type"]
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result

def count_by_level(missing_items, level):
    """统计指定必需程度的缺失项数量"""
    return len([item for item in missing_items if item["required_level"] == level])
```

---

## 四、输出格式

### 4.1 标准输出

```json
{
  "missing_items": [
    {
      "material_type": "授权委托书",
      "required_level": "条件必需",
      "reason": "委托代理人时需提供"
    },
    {
      "material_type": "律师事务所函",
      "required_level": "条件必需",
      "reason": "委托律师时需提供"
    }
  ],
  "total_count": 2,
  "required_count": 0,
  "conditional_count": 2,
  "recommended_count": 0,
  "stage": "立案前",
  "case_type": "借款合同纠纷"
}
```

### 4.2 用户提示格式

```text
缺失项提示：

【条件必需】
1. 授权委托书（委托代理人时需提供）
2. 律师事务所函（委托律师时需提供）

提示：请根据案件实际情况补充上述材料。
```

---

## 五、识别置信度

| 识别依据 | 置信度 | 说明 |
|---------|--------|------|
| 文件名完全匹配 | 95% | 文件名包含明确关键词 |
| 文件名部分匹配 | 80% | 文件名包含部分关键词 |
| 案件信息明确 | 90% | 案件阶段、类型信息明确 |
| 案件信息不完整 | 60% | 案件阶段、类型信息缺失 |

---

## 更新记录

| 版本 | 日期 | 更新内容 |
|------|------|----------|
| v2.0.0 | 2026-03-18 | 增强缺失项识别规则，添加案件阶段识别逻辑、案件类型识别、实现建议、置信度评估 |
