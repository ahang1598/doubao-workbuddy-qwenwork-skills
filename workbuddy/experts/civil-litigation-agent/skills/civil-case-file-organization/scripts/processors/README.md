# 处理器脚本

> 版本：v2.2.0  
> 更新日期：2026-03-18  
> 对应内部能力模块：case_resolver / material_understander / organize_planner / organize_executor / audit_logger

---

## 内部能力模块层级关系

本技能包含 5 个核心内部能力模块，每个模块可包含多个处理器脚本：

```
┌─────────────────────────────────────────────────────────────┐
│                     内部能力模块架构                           │
└─────────────────────────────────────────────────────────────┘

├── case_resolver（案件解析器）
│   └── case_resolver.py — 核心解析逻辑
│       • 解析 case_folder_path：路径校验、目录识别
│       • 解析 case_name：案号提取、目录匹配
│       • 解析 uploaded_files：内容提取、案件反推
│
├── material_understander（材料理解器）
│   ├── material_understander.py — 核心理解逻辑（主控）
│   ├── material_classifier.py — 材料类型分类（关键词+规则）
│   ├── naming_slot_extractor.py — 命名槽位提取（文件名+内容）
│   └── primary_detector.py — 主文件/衍生文件识别
│
├── organize_planner（整理计划器）
│   ├── organize_planner.py — 计划生成逻辑（主控）
│   └── risk_detector.py — 风险检测（冲突、权限、置信度）
│
├── organize_executor（整理执行器）
│   ├── organize_executor.py — 事务化执行逻辑（主控）
│   ├── derived_generator.py — 衍生文件生成（OCR、md）
│   └── [依赖 infra/transaction_manager.py]
│
└── audit_logger（审计日志器）
    └── audit_logger.py — 日志记录逻辑
        • 材料更新日志
        • 操作日志
        • 事务日志
        • 回滚日志

┌─────────────────────────────────────────────────────────────┐
│                     辅助处理器                                │
└─────────────────────────────────────────────────────────────┘

├── directory_scanner.py — 为 Phase 2: Scan 提供扫描服务
│   • 目录结构扫描
│   • 文件列表生成
│   • 重复检测
│
└── execution_verifier.py — 为 Phase 7: Verify 提供校验服务
    • 文件到位检查
    • 命名规范检查
    • 日志更新检查
```

**层级关系说明**：

1. **核心处理器**：对应主文件中的 5 个内部能力模块，负责核心业务逻辑
2. **辅助处理器**：为特定 Phase 提供专门服务，可被多个核心处理器调用
3. **基础设施脚本**：位于 `scripts/infra/`，提供文件操作、事务管理等基础能力

---

## 脚本列表

### 核心处理器（对应内部能力模块）

| 脚本名称 | 所属模块 | 功能 | 优先级 | 状态 |
|----------|----------|------|--------|------|
| `case_resolver.py` | case_resolver | 案件解析（案号/当事人/案由提取，案件目录匹配） | 🔴 高 | Stub |
| `material_understander.py` | material_understander | 材料理解（类型分类、命名槽位提取、主文件/衍生文件识别） | 🔴 高 | Stub |
| `organize_planner.py` | organize_planner | 整理计划生成（目标路径规划、冲突检测、风险提示） | 🔴 高 | Stub |
| `organize_executor.py` | organize_executor | 整理执行（preflight/stage/commit/rollback） | 🔴 高 | Stub |
| `audit_logger.py` | audit_logger | 审计日志（材料更新日志、操作日志、事务日志） | 🔴 高 | Stub |

### 辅助处理器

| 脚本名称 | 功能 | 优先级 | 状态 |
|----------|------|--------|------|
| `directory_scanner.py` | 目录结构扫描、文件列表生成、重复检测 | 🔴 高 | Stub |
| `material_classifier.py` | 材料类型分类（关键词匹配 + 规则引擎） | 🔴 高 | Stub |
| `naming_slot_extractor.py` | 命名槽位提取（从文件名/内容提取规范命名要素） | 🔴 高 | Stub |
| `primary_detector.py` | 主文件/衍生文件识别 | 🟡 中 | Stub |
| `risk_detector.py` | 风险检测（文件冲突、路径不可写、低置信度等） | 🟡 中 | Stub |
| `derived_generator.py` | 衍生文件生成（OCR 文本、md 检索副本） | 🟡 中 | Stub |
| `execution_verifier.py` | 执行结果校验（文件到位、命名规范、日志更新） | 🔴 高 | Stub |

---

## 脚本接口规范

### 1. case_resolver.py

**功能**：解析用户输入，定位案件目录或生成候选列表

**输入**：
```json
{
  "entry_type": "case_folder_path | case_name | uploaded_files",
  "case_folder_path": null,
  "case_name": null,
  "uploaded_files": [],
  "workspace_path": "/workspace/cases"
}
```

**输出**：
```json
{
  "resolve_status": "resolved | ambiguous | unresolved | new_case_suggested",
  "resolved_case": {
    "case_id": "（2024）京01民初123号",
    "case_name": "（2024）京01民初123号-张三诉李四-借款合同纠纷",
    "case_folder": "/workspace/cases/（2024）京01民初123号-张三诉李四-借款合同纠纷"
  },
  "candidate_cases": [],
  "confidence": 0.92
}
```

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 1.1、1.2

---

### 2. material_understander.py

**功能**：理解材料语义、命名槽位和归档位置

**输入**：
```json
{
  "files": [
    {
      "filename": "转账记录.jpg",
      "path": "/workspace/uploads/转账记录.jpg",
      "size": 234567,
      "type": "jpg",
      "extracted_text": "..."
    }
  ],
  "resolved_case": {...},
  "default_case_stage": "一审"
}
```

**输出**：
```json
{
  "materials": [
    {
      "source_file": "转账记录.jpg",
      "material_type": "证据材料类",
      "case_stage": "一审",
      "party_role": "原告",
      "title": "转账记录",
      "date": null,
      "is_primary": true,
      "derived_from": null,
      "target_slot": {
        "stage_dir": "10-一审",
        "category_dir": "30-证据材料",
        "subdir": "31-原告证据"
      },
      "naming_slots": {
        "prefix_type": "证据编号",
        "party": "原告",
        "core_name": "转账记录"
      },
      "confidence": 0.83
    }
  ],
  "understanding_warnings": []
}
```

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 3.1、3.2、3.3

---

### 3. organize_planner.py

**功能**：生成完整、可审查、可确认的执行计划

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
    "output_mode": "to_new_case_folder",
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

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 4.1、4.2

---

### 4. organize_executor.py

**功能**：事务化执行文件系统写操作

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
  "archived_files": [
    "/workspace/cases/.../证据03-原告-转账记录.jpg"
  ],
  "derived_files": [
    "/workspace/cases/.../_derived/证据03-原告-转账记录.extracted.md"
  ],
  "verification_result": {...}
}
```

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 6.1、6.2、6.3、7.1

---

### 5. audit_logger.py

**功能**：记录操作日志、事务日志、材料更新日志

**输入**：
```json
{
  "transaction_id": "tx_20260318_001",
  "operation_type": "archive_files",
  "input_context": {...},
  "output_result": {...}
}
```

**输出**：
```json
{
  "log_id": "log_20260318_001",
  "logged_at": "2026-03-18T10:30:00Z",
  "status": "success"
}
```

---

## 辅助处理器详细规范

### directory_scanner.py

**功能**：扫描目录结构、文件列表、重复检测

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 2.1

### material_classifier.py

**功能**：材料类型分类（关键词匹配 + 规则引擎）

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 3.1

### naming_slot_extractor.py

**功能**：命名槽位提取

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 3.2

### primary_detector.py

**功能**：主文件/衍生文件识别

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 3.3

### risk_detector.py

**功能**：风险检测

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 4.2

### derived_generator.py

**功能**：衍生文件生成

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 6.3

### execution_verifier.py

**功能**：执行结果校验

**详细规范**：参见 `meta/impl-candidates.md` → 候选项 7.1

---

## 实现优先级

### 第一阶段：核心流程（高优先级）

1. ✅ `case_resolver.py` — 案件解析
2. ✅ `directory_scanner.py` — 目录扫描
3. ✅ `material_classifier.py` — 材料分类
4. ✅ `naming_slot_extractor.py` — 命名槽位提取
5. ✅ `organize_planner.py` — 计划生成
6. ✅ `organize_executor.py` — 执行逻辑
7. ✅ `execution_verifier.py` — 结果校验
8. ✅ `audit_logger.py` — 审计日志

### 第二阶段：增强功能（中优先级）

9. ✅ `primary_detector.py` — 主文件/衍生文件识别
10. ✅ `risk_detector.py` — 风险检测
11. ✅ `derived_generator.py` — 衍生文件生成

---

## 依赖关系

### 外部依赖

| 依赖项 | 说明 |
|--------|------|
| `scripts/infra/transaction_manager.py` | 事务管理器 |
| `scripts/infra/file_operations.py` | 文件操作封装 |
| `scripts/infra/duplicate_detector.py` | 重复检测 |
| `rules/classification-framework.md` | 分类规则 |
| `rules/naming-convention.md` | 命名规范 |
| `rules/derived-file-rules.md` | 主文件/衍生文件规则 |

### 内部依赖

```
case_resolver.py
    ↓
directory_scanner.py → material_understander.py (material_classifier.py + naming_slot_extractor.py + primary_detector.py)
    ↓
organize_planner.py (risk_detector.py)
    ↓
organize_executor.py (transaction_manager.py + file_operations.py + derived_generator.py)
    ↓
execution_verifier.py
    ↓
audit_logger.py
```

---

## 测试建议

### 单元测试

- 每个处理器编写独立的单元测试
- 测试输入输出格式是否符合规范
- 测试边界条件（空输入、异常输入）

### 集成测试

- 测试完整流程：Resolve → Scan → Understand → Plan → Execute → Verify
- 测试事务回滚场景
- 测试并发场景

---

## 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|----------|
| v2.2.0 | 2026-03-18 | 重构处理器脚本列表，映射到内部能力模块 |
| v1.0 | 2025-12-01 | 初始版本 |
