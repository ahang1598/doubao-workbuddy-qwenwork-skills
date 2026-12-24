# 依赖声明

> 版本：v2.2.0  
> 更新日期：2026-03-18  
> 适用范围：统一入口架构（case_folder_path / case_name / uploaded_files）

---

## 输入依赖

### 统一入口依赖

| 依赖名称 | 类型 | 必需 | 降级行为 |
|----------|------|------|----------|
| `entry_type` | 枚举 | 是 | 无法执行，返回错误码 E001 |
| `case_folder_path` | 路径 | 条件必需 | 当 `entry_type = case_folder_path` 时必需 |
| `case_name` | 字符串 | 条件必需 | 当 `entry_type = case_name` 时必需 |
| `uploaded_files` | 数组 | 条件必需 | 当 `entry_type = uploaded_files` 时必需 |

### 可选输入依赖

| 依赖名称 | 类型 | 必需 | 降级行为 |
|----------|------|------|----------|
| `case_stage` | 枚举 | 否 | 默认值：`一审` |
| `transfer_mode` | 枚举 | 否 | 默认值：`copy` |
| `output_mode` | 枚举 | 否 | 默认值：`to_new_case_folder` |
| `skip_ocr` | 布尔 | 否 | 默认值：`false` |
| `skip_derived_md` | 布尔 | 否 | 默认值：`false` |
| `custom_naming_rules` | 对象 | 否 | 使用标准命名规范 |

---

## 内部能力模块依赖

本技能内部复用 5 个能力模块，各模块有独立输入输出：

### 1. case_resolver（案件解析器）

| 依赖项 | 类型 | 说明 |
|--------|------|------|
| `entry_type` | 枚举 | 入口类型 |
| `case_folder_path` | 路径 | 案件目录路径（条件必需） |
| `case_name` | 字符串 | 案件名称（条件必需） |
| `uploaded_files` | 数组 | 上传文件列表（条件必需） |

**输出：**
- `resolve_status`：解析状态（resolved / ambiguous / unresolved / new_case_suggested）
- `resolved_case`：解析到的案件对象
- `candidate_cases`：候选案件列表
- `confidence`：匹配置信度

### 2. material_understander（材料理解器）

| 依赖项 | 类型 | 说明 |
|--------|------|------|
| `files` | 数组 | 待理解文件列表 |
| `resolved_case` | 对象 | 案件上下文 |
| `default_case_stage` | 枚举 | 默认审级 |

**输出：**
- `materials`：材料理解结果数组
- `understanding_warnings`：理解警告列表

### 3. organize_planner（整理计划器）

| 依赖项 | 类型 | 说明 |
|--------|------|------|
| `resolved_case` | 对象 | 案件上下文 |
| `materials` | 数组 | 材料理解结果 |
| `transfer_mode` | 枚举 | 归档模式 |
| `output_mode` | 枚举 | 输出模式 |

**输出：**
- `execution_plan`：执行计划对象
- `risk_flags`：风险标记列表
- `requires_confirmation`：是否需要确认

### 4. organize_executor（整理执行器）

| 依赖项 | 类型 | 说明 |
|--------|------|------|
| `execution_plan` | 对象 | 执行计划 |
| `confirmed` | 布尔 | 用户确认标志 |

**输出：**
- `transaction_id`：事务ID
- `archived_files`：归档文件列表
- `derived_files`：衍生文件列表
- `verification_result`：校验结果

### 5. audit_logger（审计日志器）

| 依赖项 | 类型 | 说明 |
|--------|------|------|
| `transaction_id` | 字符串 | 事务ID |
| `operation_type` | 枚举 | 操作类型 |
| `input_context` | 对象 | 输入上下文 |
| `output_result` | 对象 | 输出结果 |

**输出：**
- 日志记录写入成功/失败状态

---

## 外部数据依赖

| 依赖项 | 是否必需 | 说明 |
|--------|----------|------|
| OCR 引擎 | 否 | 图片/PDF 文本提取，缺失时跳过 OCR |
| 文本提取库 | 否 | docx/txt/xlsx 文本提取 |
| 法院卷宗管理规范 | 否 | 参考《人民法院诉讼档案管理办法》 |
| 律所归档规则 | 否 | 用户可自定义命名规则 |

---

## 规则文件依赖

| 依赖项 | 路径 | 说明 |
|--------|------|------|
| 分类框架 | `rules/classification-framework.md` | 五级分类体系 |
| 目录结构规范 | `rules/folder-structure.md` | 卷宗目录结构 |
| 命名规范 | `rules/naming-convention.md` | 材料命名规则 |
| 主文件/衍生文件规则 | `rules/derived-file-rules.md` | 主文件与衍生文件识别 |
| 上传入口规则 | `rules/upload-entry-rules.md` | 上传入口特殊规则 |
| 缺失项框架 | `rules/missing-items-framework.md` | 缺失材料识别规则 |

---

## 脚本依赖

| 脚本名称 | 路径 | 功能 |
|----------|------|------|
| `case_resolver.py` | `scripts/processors/` | 案件解析逻辑 |
| `material_understander.py` | `scripts/processors/` | 材料理解逻辑 |
| `organize_planner.py` | `scripts/processors/` | 整理计划生成 |
| `organize_executor.py` | `scripts/processors/` | 整理执行逻辑 |
| `audit_logger.py` | `scripts/processors/` | 审计日志记录 |
| `transaction_manager.py` | `scripts/infra/` | 事务管理器 |
| `file_operations.py` | `scripts/infra/` | 文件操作封装 |
| `duplicate_detector.py` | `scripts/infra/` | 重复检测 |

---

## 模板依赖

| 模板名称 | 路径 | 说明 |
|----------|------|------|
| 案件事实表模板 | `templates/case-fact-table.xlsx`（未随包提供，运行时由模型按 `rules/folder-structure.md` 生成到案件目录） | 案件事实表初始模板 |
| 材料更新日志模板 | `templates/material-update-log.xlsx`（未随包提供，运行时由 `scripts/processors/update_logger.py` 写入案件目录 `00-案件管理/02-材料更新日志.xlsx`） | 材料更新日志模板 |
| 衍生 md 模板 | `templates/derived-file.md` | 衍生文件内容模板 |

---

## 下游技能

| 技能 | 必需程度 | 说明 |
|------|----------|------|
| `multi-source-case-fact-integration` | 推荐 | 可基于本技能分类结果生成页码级坐标索引 |
| `civil-litigation-evidence-list-generation` | 推荐 | 可参考本技能分类结果进行证据策略筛选 |
| `case-fact-table-update`（本专家包未提供） | 推荐 | 可基于归档结果更新案件事实表 |

---

## 版本兼容性

| 项目 | 说明 |
|------|------|
| 最低平台版本 | 2.0.0 |
| 输入格式 | JSON |
| 输出格式 | JSON + Markdown |
| 事务模型 | preflight → stage → commit / rollback |
| 风险等级 | high |

---

## 版本历史

| 版本 | 日期 | 变更说明 |
|------|------|----------|
| v2.2.0 | 2026-03-18 | 统一入口架构、7 Phase 流程、内部能力模块化、事务模型 |
| v1.0 | 2025-12-01 | 初始版本 |
