# 实现候选项

> 版本：v2.2.0  
> 更新日期：2026-03-18  
> 适用范围：统一入口架构、7 Phase 流程、内部能力模块

---

## 诊断结果总结

本技能识别出 **13 个脚本化候选项**，按优先级和 Phase 结构组织：

| Phase | 候选项数量 | 高优先级 | 中优先级 | 低优先级 |
|-------|-----------|---------|---------|---------|
| Phase 1: Resolve | 2 | 1 | 1 | 0 |
| Phase 2: Scan | 2 | 1 | 1 | 0 |
| Phase 3: Understand | 3 | 2 | 1 | 0 |
| Phase 4: Plan | 2 | 1 | 1 | 0 |
| Phase 5: Confirm | 0 | 0 | 0 | 0 |
| Phase 6: Execute | 3 | 2 | 1 | 0 |
| Phase 7: Verify | 1 | 1 | 0 | 0 |

**总计：高优先级 8 项，中优先级 5 项，低优先级 0 项**

---

## Phase 1: Resolve（案件定位）

### 候选项 1.1：案件名称解析器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D2 - 解析器 |
| 优先级 | 🔴 高 |
| 所属模块 | `case_resolver` |
| 来源位置 | skill.md → Phase 1: Resolve |

#### 接口规范

**输入**：
```json
{
  "entry_type": "case_name",
  "case_name": "（2024）京01民初123号-张三诉李四-借款合同纠纷",
  "workspace_path": "/workspace/cases"
}
```

**输出**：
```json
{
  "resolve_status": "resolved | ambiguous | unresolved",
  "parsed_info": {
    "case_number": "（2024）京01民初123号",
    "plaintiff": "张三",
    "defendant": "李四",
    "cause": "借款合同纠纷",
    "court": "北京市第一中级人民法院"
  },
  "matched_folders": [
    {
      "path": "/workspace/cases/（2024）京01民初123号-张三诉李四-借款合同纠纷",
      "confidence": 0.95
    }
  ],
  "confidence": 0.95
}
```

#### 原提示词片段

```
解析案号、当事人、案由等关键词
在工作区中检索匹配案件目录
若唯一命中，则直接绑定
```

#### 建议实现方式

**推荐**：Python 脚本 `case_resolver.py`

**核心逻辑**：
1. 正则表达式解析案号、当事人、案由
2. 文件系统检索匹配目录
3. 相似度计算与排序
4. 返回候选列表

**置信度计算规则**：
- 案号精确匹配：+0.4
- 当事人匹配：+0.3
- 案由匹配：+0.2
- 路径相似度：+0.1

#### 降级说明

脚本不可用时，使用 LLM 自然语言理解进行解析，但解析准确率可能下降 15-20%。

---

### 候选项 1.2：上传文件案件反推器（中优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D2 - 解析器 |
| 优先级 | 🟡 中 |
| 所属模块 | `case_resolver` |
| 来源位置 | skill.md → Phase 1: Resolve |

#### 接口规范

**输入**：
```json
{
  "entry_type": "uploaded_files",
  "uploaded_files": [
    {
      "filename": "转账记录.jpg",
      "path": "/workspace/uploads/转账记录.jpg",
      "size": 234567,
      "type": "jpg",
      "extracted_text": "..."
    }
  ],
  "workspace_path": "/workspace/cases"
}
```

**输出**：
```json
{
  "resolve_status": "resolved | ambiguous | new_case_suggested",
  "extracted_case_info": {
    "case_number": null,
    "plaintiff": "张三",
    "defendant": "李四",
    "cause": "借款合同纠纷"
  },
  "matched_cases": [],
  "confidence": 0.72
}
```

#### 建议实现方式

**推荐**：集成到 `case_resolver.py` 作为子模块

**核心逻辑**：
1. 从文件名提取案件线索
2. 从 OCR 文本提取案号、当事人
3. 匹配已有案件目录
4. 返回候选列表或建议新建

#### 降级说明

脚本不可用时，使用 LLM 理解文件内容并反推案件，但可能需要多轮交互确认。

---

## Phase 2: Scan（目录扫描）

### 候选项 2.1：目录结构扫描器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D1 - 提取器 |
| 优先级 | 🔴 高 |
| 所属模块 | `material_understander` |
| 来源位置 | skill.md → Phase 2: Scan |

#### 接口规范

**输入**：
```json
{
  "scan_path": "/workspace/cases/某案件目录",
  "scan_type": "case_folder_path | uploaded_files"
}
```

**输出**：
```json
{
  "scan_summary": {
    "file_count": 12,
    "readable_count": 12,
    "unsupported_files": [],
    "suspected_duplicates": [
      {
        "file1": "证据03-原告-转账记录.jpg",
        "file2": "转账记录.jpg",
        "similarity": 0.98
      }
    ]
  },
  "files": [
    {
      "filename": "起诉状.pdf",
      "path": "/workspace/cases/某案件目录/起诉状.pdf",
      "size": 123456,
      "type": "pdf",
      "modified_time": "2026-03-15T10:30:00Z"
    }
  ],
  "source_shape": "existing_case_folder | uploaded_batch | new_case_init"
}
```

#### 建议实现方式

**推荐**：Python 脚本 `directory_scanner.py`

**核心逻辑**：
1. 递归扫描目录树
2. 识别文件类型与编码
3. 计算文件哈希（SHA-256）
4. 检测重复文件
5. 返回扫描结果

#### 降级说明

脚本不可用时，使用系统命令 `find` / `ls` + 文本解析，但可能遗漏编码问题或权限问题。

---

### 候选项 2.2：重复文件检测器（中优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D1 - 提取器 |
| 优先级 | 🟡 中 |
| 所属模块 | `material_understander` |
| 来源位置 | skill.md → Phase 2: Scan |

#### 接口规范

**输入**：
```json
{
  "files": [
    {"path": "...", "size": 123456, "sha256": "abc123..."}
  ],
  "existing_files": [
    {"path": "...", "size": 123456, "sha256": "abc123..."}
  ]
}
```

**输出**：
```json
{
  "duplicates": [
    {
      "source_file": "转账记录.jpg",
      "existing_file": "证据03-原告-转账记录.jpg",
      "duplicate_type": "exact",
      "confidence": 1.0
    }
  ],
  "similar_files": [
    {
      "source_file": "起诉状-v2.pdf",
      "existing_file": "起诉状.pdf",
      "duplicate_type": "similar",
      "confidence": 0.85
    }
  ]
}
```

#### 建议实现方式

**推荐**：独立脚本 `duplicate_detector.py`

**核心逻辑**：
1. SHA-256 哈希比对（完全重复）
2. 文件名相似度计算（部分重复）
3. 文件大小 + 修改时间比对
4. 返回重复检测结果

#### 降级说明

脚本不可用时，使用 LLM 比对文件名和内容，但性能较差，适合小批量场景。

---

## Phase 3: Understand（材料理解）

### 候选项 3.1：材料类型分类器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D3 - 规则匹配 |
| 优先级 | 🔴 高 |
| 所属模块 | `material_understander` |
| 来源位置 | skill.md → Phase 3: Understand |

#### 接口规范

**输入**：
```json
{
  "filename": "起诉状.pdf",
  "extracted_text": "原告张三...",
  "file_type": "pdf",
  "case_context": {
    "case_stage": "一审"
  }
}
```

**输出**：
```json
{
  "material_type": "诉讼文书类",
  "material_subtype": "起诉状",
  "party_role": "原告",
  "case_stage": "一审",
  "confidence": 0.92,
  "keywords_matched": ["起诉状", "原告", "诉讼请求"]
}
```

#### 建议实现方式

**推荐**：规则引擎脚本 `material_classifier.py`

**核心逻辑**：
1. 关键词匹配（起诉状、答辩状、证据、传票等）
2. 优先级规则排序
3. 置信度计算
4. 返回分类结果

**规则文件依赖**：
- `rules/classification-framework.md`

#### 降级说明

脚本不可用时，使用 LLM 分类，准确率可接受但延迟较高。

---

### 候选项 3.2：命名槽位提取器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D2 - 解析器 |
| 优先级 | 🔴 高 |
| 所属模块 | `material_understander` |
| 来源位置 | skill.md → Phase 3: Understand |

#### 接口规范

**输入**：
```json
{
  "filename": "转账记录.jpg",
  "extracted_text": "2026年3月15日 张三向李四转账5万元",
  "material_type": "证据材料类",
  "party_role": "原告"
}
```

**输出**：
```json
{
  "naming_slots": {
    "prefix_type": "证据编号",
    "party": "原告",
    "core_name": "转账记录",
    "date": "20260315"
  },
  "target_slot": {
    "stage_dir": "10-一审",
    "category_dir": "30-证据材料",
    "subdir": "31-原告证据"
  },
  "confidence": 0.85
}
```

#### 建议实现方式

**推荐**：Python 脚本 `naming_slot_extractor.py`

**核心逻辑**：
1. 从文件名提取核心信息
2. 从 OCR 文本补充日期、当事人
3. 映射到目标目录槽位
4. 生成规范化命名

#### 降级说明

脚本不可用时，使用 LLM 提取，但可能导致命名不一致。

---

### 候选项 3.3：主文件/衍生文件识别器（中优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D3 - 规则匹配 |
| 优先级 | 🟡 中 |
| 所属模块 | `material_understander` |
| 来源位置 | skill.md → Phase 3: Understand |

#### 接口规范

**输入**：
```json
{
  "filename": "起诉状_extracted.txt",
  "file_type": "txt",
  "related_files": [
    {"filename": "起诉状.pdf", "type": "pdf"}
  ]
}
```

**输出**：
```json
{
  "is_primary": false,
  "primary_file": "起诉状.pdf",
  "derived_type": "extracted_text",
  "confidence": 0.95
}
```

#### 建议实现方式

**推荐**：规则引擎脚本 `primary_detector.py`

**核心逻辑**：
1. 文件扩展名优先级（pdf > docx > txt > md）
2. 文件名模式匹配（extracted, _derived 等）
3. 同源文件关联
4. 返回主文件/衍生文件标识

**规则文件依赖**：
- `rules/derived-file-rules.md`

#### 降级说明

脚本不可用时，使用 LLM 判断，但可能误判。

---

## Phase 4: Plan（计划生成）

### 候选项 4.1：执行计划生成器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D2 - 解析器 |
| 优先级 | 🔴 高 |
| 所属模块 | `organize_planner` |
| 来源位置 | skill.md → Phase 4: Plan |

#### 接口规范

**输入**：
```json
{
  "resolved_case": {...},
  "materials": [...],
  "transfer_mode": "copy",
  "output_mode": "to_new_case_folder"
}
```

**输出**：
```json
{
  "execution_plan": {
    "case_action": "attach_to_existing_case",
    "target_case_folder": "/workspace/cases/（2024）京01民初123号",
    "transfer_mode": "copy",
    "items": [
      {
        "source": "/workspace/uploads/转账记录.jpg",
        "target_primary": "/workspace/cases/.../证据03-原告-转账记录.jpg",
        "target_derived": "/workspace/cases/.../_derived/证据03-原告-转账记录.extracted.md",
        "is_primary": true
      }
    ]
  },
  "risk_flags": [],
  "requires_confirmation": true
}
```

#### 建议实现方式

**推荐**：Python 脚本 `organize_planner.py`

**核心逻辑**：
1. 整合案件上下文与材料理解结果
2. 计算目标路径
3. 检测冲突与风险
4. 生成完整执行计划

#### 降级说明

脚本不可用时，使用 LLM 生成计划，但可能遗漏边界条件。

---

### 候选项 4.2：风险检测器（中优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D3 - 规则匹配 |
| 优先级 | 🟡 中 |
| 所属模块 | `organize_planner` |
| 来源位置 | skill.md → Phase 4: Plan |

#### 接口规范

**输入**：
```json
{
  "execution_plan": {...},
  "existing_files": [...]
}
```

**输出**：
```json
{
  "risk_flags": [
    {
      "type": "file_conflict",
      "level": "high",
      "description": "目标文件已存在：证据03-原告-转账记录.jpg",
      "suggested_action": "人工确认覆盖策略"
    }
  ],
  "confidence": 0.88
}
```

#### 建议实现方式

**推荐**：规则引擎脚本 `risk_detector.py`

**核心逻辑**：
1. 检测文件名冲突
2. 检测路径不可写
3. 检测低置信度识别
4. 返回风险标记

#### 降级说明

脚本不可用时，使用 LLM 检测，但可能遗漏部分风险场景。

---

## Phase 6: Execute（事务化执行）

### 候选项 6.1：事务管理器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D4 - 控制器 |
| 优先级 | 🔴 高 |
| 所属模块 | `organize_executor` |
| 来源位置 | skill.md → Phase 6: Execute |

#### 接口规范

**输入**：
```json
{
  "execution_plan": {...},
  "confirmed": true,
  "staging_dir": ".staging/civil-case-file-organization",
  "backup_dir": ".backup/civil-case-file-organization"
}
```

**输出**：
```json
{
  "transaction_id": "tx_20260318_001",
  "status": "committed | rolled_back | failed",
  "staged_files": [...],
  "committed_files": [...],
  "rollback_status": null
}
```

#### 建议实现方式

**推荐**：Python 脚本 `transaction_manager.py`

**核心逻辑**：
1. 创建事务 ID
2. 执行 preflight 检查
3. 写入 staging
4. 校验完整性
5. 提交到正式目录
6. 失败时回滚

#### 降级说明

脚本不可用时，使用 LLM 直接执行文件操作，但无法保证原子性和回滚能力。

---

### 候选项 6.2：文件操作封装器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D1 - 提取器 |
| 优先级 | 🔴 高 |
| 所属模块 | `organize_executor` |
| 来源位置 | skill.md → Phase 6: Execute |

#### 接口规范

**输入**：
```json
{
  "operation": "copy | move | rename | delete",
  "source": "/workspace/uploads/转账记录.jpg",
  "target": "/workspace/cases/.../证据03-原告-转账记录.jpg",
  "overwrite": false
}
```

**输出**：
```json
{
  "success": true,
  "result_path": "/workspace/cases/.../证据03-原告-转账记录.jpg",
  "bytes_copied": 234567,
  "error": null
}
```

#### 建议实现方式

**推荐**：Python 脚本 `file_operations.py`

**核心逻辑**：
1. 封装 shutil / os 文件操作
2. 异常处理与重试
3. 权限检查
4. 进度跟踪

#### 降级说明

脚本不可用时，使用系统命令 `cp` / `mv`，但跨平台兼容性较差。

---

### 候选项 6.3：衍生文件生成器（中优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D1 - 提取器 |
| 优先级 | 🟡 中 |
| 所属模块 | `organize_executor` |
| 来源位置 | skill.md → Phase 6: Execute |

#### 接口规范

**输入**：
```json
{
  "primary_file": "/workspace/cases/.../证据03-原告-转账记录.jpg",
  "extracted_text": "...",
  "material_info": {...}
}
```

**输出**：
```json
{
  "derived_file": "/workspace/cases/.../_derived/证据03-原告-转账记录.extracted.md",
  "format": "markdown",
  "sections": ["文件元信息", "提取文本", "AI提取信息"]
}
```

#### 建议实现方式

**推荐**：Python 脚本 `derived_generator.py`

**核心逻辑**：
1. 加载模板 `templates/derived-file.md`
2. 填充文件元信息
3. 写入提取文本
4. 生成 AI 提取信息

#### 降级说明

脚本不可用时，使用 LLM 生成衍生 md，但格式可能不一致。

---

## Phase 7: Verify（结果校验）

### 候选项 7.1：执行结果校验器（高优先级）

| 属性 | 值 |
|------|-----|
| 类型 | D4 - 控制器 |
| 优先级 | 🔴 高 |
| 所属模块 | `organize_executor` |
| 来源位置 | skill.md → Phase 7: Verify |

#### 接口规范

**输入**：
```json
{
  "transaction_id": "tx_20260318_001",
  "execution_plan": {...},
  "archived_files": [...]
}
```

**输出**：
```json
{
  "verification_result": "success | partial_success | failed",
  "checked_items": [
    {
      "item": "主文件到位",
      "status": "success",
      "details": "证据03-原告-转账记录.jpg 已复制到目标目录"
    }
  ],
  "warnings": [],
  "errors": []
}
```

#### 建议实现方式

**推荐**：Python 脚本 `execution_verifier.py`

**核心逻辑**：
1. 校验主文件是否到位
2. 校验衍生文件是否生成
3. 校验文件名是否规范
4. 校验日志是否更新
5. 返回校验结果

#### 降级说明

脚本不可用时，使用 LLM 逐项校验，但效率较低。

---

## 实现优先级建议

### 第一阶段：核心流程（高优先级）

1. `case_resolver.py` — 案件解析
2. `directory_scanner.py` — 目录扫描
3. `material_classifier.py` — 材料分类
4. `naming_slot_extractor.py` — 命名槽位提取
5. `organize_planner.py` — 计划生成
6. `transaction_manager.py` — 事务管理
7. `file_operations.py` — 文件操作
8. `execution_verifier.py` — 结果校验

### 第二阶段：增强功能（中优先级）

9. `duplicate_detector.py` — 重复检测
10. `primary_detector.py` — 主文件/衍生文件识别
11. `risk_detector.py` — 风险检测
12. `derived_generator.py` — 衍生文件生成

---

## 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|----------|
| v2.2.0 | 2026-03-18 | 映射到 7 Phase 结构，补充内部能力模块候选项 |
| v1.0 | 2025-12-01 | 初始版本 |
