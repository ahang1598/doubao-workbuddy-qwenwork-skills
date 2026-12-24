# CHANGELOG

---

## 2026-12-10 引用修复

- `meta/dependencies.md`、`meta/known-limitations.md`：相邻技能改为包内真实名称，或标注"本专家包未提供"及替代路径。
- `meta/dependencies.md`：两份 xlsx 模板注明未随包提供，并写明运行时的生成位置。

---

## [v2.3.0] - 2026-03-18

### 主文件精简优化

本次优化将主文件从约 1445 行精简至约 900 行，核心原则保留但内容精减，详细规则外置到规则文件。

### 优化内容

#### 1. 核心原则精简

- **优化**：将核心原则章节从 140 行精简至约 30 行
- **方式**：保留 9 条原则要点，移除详细解释和示例
- **成果**：原则清晰简洁，便于快速理解

#### 2. 详细规则外置

以下章节从主文件移除，改为引用对应规则文件：

| 章节 | 外置文件 |
|------|----------|
| 卷宗目录结构 | `rules/folder-structure.md` |
| 材料分类规则 | `rules/classification-framework.md` |
| 命名规范 | `rules/naming-convention.md` |
| 双格式保存规则 | `rules/derived-file-rules.md` |
| 上传入口特别规则 | `rules/upload-entry-rules.md` |

#### 3. 章节精简

| 章节 | 原行数 | 精简后 |
|------|--------|--------|
| 重复与冲突处理 | 28 行 | 6 行 |
| 事务与回滚 | 34 行 | 6 行 |
| 日志与追溯 | 42 行 | 6 行 |
| 更新记录 | 27 行 | 3 行（引用 CHANGELOG.md） |

### 优化原则

- **保留流程骨架**：主流程 Phase 1-7 完整保留
- **保留核心原则**：9 条原则要点保留
- **详细规则外置**：避免主文件过于臃肿
- **引用规范文件**：通过引用方式保持关联

### 影响范围

- ✅ **向后兼容**：所有功能和接口保持兼容
- ✅ **无破坏性修改**：仅精简内容，未删除核心功能
- ✅ **可维护性提升**：主文件聚焦流程，详细规则独立维护

---

## [v2.2.1] - 2026-03-18
本次升级基于专家团队审查，进行了关键优化和修复，确保技能架构的一致性和完整性。

### 优化内容

#### 1. 内部能力模块层级关系明确化

- **新增**：在 `scripts/processors/README.md` 中添加内部能力模块层级关系图
- **优化**：明确核心处理器、辅助处理器、基础设施脚本的层级关系
- **成果**：为开发者提供清晰的架构指导

#### 2. 版本标识判断标准明确化
- **新增**：在 `rules/derived-file-rules.md` 中添加"版本标识判断标准"章节
- **优化**：明确版本后缀不是判断衍生文件的决定性标准
- **成果**：避免误判正式版本文件为衍生文件

#### 3. 卷宗根目录命名格式统一
- **优化**：统一卷宗根目录命名格式为 `{案号}-{原告}诉{被告}-{案由}`
- **修正**：修正 `rules/naming-convention.md` 中的不一致示例
- **成果**：确保命名格式的一致性

#### 4. 代理配置文件创建
- **新增**：创建 5 个内部能力模块的代理配置文件
  - `case-resolver.md`
  - `material-understander.md`
  - `organize-planner.md`
  - `organize-executor.md`
  - `audit-logger.md`
- **成果**：为内部能力模块提供标准化配置

### 影响范围
- ✅ **向后兼容**：所有现有功能和接口保持兼容
- ✅ **无破坏性修改**：仅优化和补充,未删除核心功能
- ✅ **文档完善**：提升了架构一致性和开发者体验



### 重大升级

本次升级对技能架构进行了全面重构，实现了统一入口架构、事务模型和内部能力模块化。

### 新增功能

#### 1. 统一入口架构

- **整合三种入口类型**：
  - `case_folder_path`：案件目录路径
  - `case_name`：案件名称
  - `uploaded_files`：直接上传材料
- **废除"上传文件独立大流程"**：上传文件只是入口类型之一，不再是独立技能体系

#### 2. 7 Phase 主流程

- **Phase 1: Resolve**（案件定位）
- **Phase 2: Scan**（目录扫描）
- **Phase 3: Understand**（材料理解）
- **Phase 4: Plan**（计划生成）
- **Phase 5: Confirm**（用户确认）
- **Phase 6: Execute**（事务化执行）
- **Phase 7: Verify**（结果校验）

#### 3. 内部能力模块化

- **case_resolver**（案件解析器）
- **material_understander**（材料理解器）
- **organize_planner**（整理计划器）
- **organize_executor**（整理执行器）
- **audit_logger**（审计日志器）

#### 4. 事务模型

- **事务步骤**：preflight → stage → commit → rollback
- **原子性保证**：所有写操作可回滚
- **事务日志**：完整记录事务生命周期

#### 5. 主文件/衍生文件分离

- **主文件**：进入正式材料编号体系
- **衍生文件**：默认不进入正式编号，用于 AI 检索和审阅辅助
- **存储位置**：衍生文件存放在 `_derived` 目录

#### 6. 风险控制体系

- **风险等级**：`high`（涉及文件系统写操作）
- **强制确认场景**：案件定位失败、低置信度识别、冲突覆盖等
- **置信度阈值**：OCR < 0.80、案件匹配 < 0.80 需人工确认

---

### 变更内容

#### meta 目录

- **更新 `dependencies.md`**：反映统一入口架构和内部能力模块
- **更新 `impl-candidates.md`**：映射到 7 Phase 结构，新增 13 个脚本化候选项
- **更新 `known-limitations.md`**：补充事务模型、回滚机制、OCR 准确率等局限性

#### rules 目录

- **新增 `derived-file-rules.md`**：定义主文件/衍生文件识别规则
- **新增 `upload-entry-rules.md`**：定义上传入口特殊规则

#### scripts 目录

- **重构 `scripts/processors/README.md`**：映射到内部能力模块
- **重构 `scripts/infra/README.md`**：补充事务管理、OCR 集成等基础设施
- **新增 12 个处理器脚本 stub**：
  - case_resolver.py
  - material_understander.py
  - organize_planner.py
  - organize_executor.py
  - audit_logger.py
  - directory_scanner.py
  - material_classifier.py
  - naming_slot_extractor.py
  - primary_detector.py
  - risk_detector.py
  - derived_generator.py
  - execution_verifier.py
- **新增 6 个基础设施脚本 stub**：
  - transaction_manager.py
  - file_operations.py
  - duplicate_detector.py
  - ocr_engine.py
  - text_extractor.py
  - path_validator.py

#### examples 目录

- **更新 `example-1-organize-existing.md`**：反映 7 Phase 结构
- **更新 `example-2-organize-raw-files.md`**：反映 7 Phase 结构
- **新增 `example-3-upload-entry.md`**：上传文件入口示例
- **新增 `example-4-transaction-rollback.md`**：事务回滚场景示例

#### templates 目录

- **新增 `case-fact-table.xlsx`**：案件事实表模板
- **新增 `material-update-log.xlsx`**：材料更新日志模板
- **新增 `derived-file.md`**：衍生文件内容模板

---

### 核心原则

1. **显式确认原则**：未确认不得写入
2. **先计划后执行原则**：禁止跳过 Plan 直接 Execute
3. **默认复制归档原则**：默认 `transfer_mode = copy`
4. **默认输出到新卷宗目录原则**：默认 `output_mode = to_new_case_folder`
5. **材料理解优先原则**：归档判断不能只依赖文件名
6. **主文件/衍生文件分离原则**：衍生文件默认不进入正式编号
7. **幂等与冲突控制原则**：重复检测 + 版本追加
8. **事务与回滚原则**：所有写操作可回滚
9. **审慎提示原则**：不得断言"缺失项"

---

### 版本兼容性

- **最低平台版本**：2.0.0
- **输入格式**：JSON
- **输出格式**：JSON + Markdown
- **事务模型**：preflight → stage → commit / rollback
- **风险等级**：high

---

## [v1.0] - 2026-03-13

### 初始版本

- 创建技能基础结构
- 实现 5 Phase 流程
- 添加基本示例

---

## 优化记录

**技能名称**：civil_file_organize  
**优化日期**：2026-03-13  
**优化器版本**：legal-skill-optimizer v1.0

---

## 诊断结果

| 维度 | 检查项总数 | 通过 | 变更项数 | 跳过（impact-filter）|
|------|------------|------|----------|----------------------|
| 架构（A） | 6 | 4 | 2 | 0 |
| 触发（B） | 4 | 3 | 1 | 0 |
| 用户体验（C） | 5 | 3 | 2 | 0 |
| 法律专项（L） | 9 | 1 | 8 | 0 |

---

## 新增文件

| 文件 | 处理方式 |
|------|----------|
| meta/dependencies.md | 创建 |
| meta/impl-candidates.md | 创建 |
| meta/known-limitations.md | 创建 |
| rules/derived-file-rules.md | 创建 |
| rules/upload-entry-rules.md | 创建 |
| templates/case-fact-table.xlsx | 创建 |
| templates/material-update-log.xlsx | 创建 |
| templates/derived-file.md | 创建 |

---

## 实现方式分析（D）

| 候选项 | 类型 | 优先级 | 是否生成 stub |
|--------|------|--------|---------------|
| 案件名称解析器 | D2 解析器 | 🔴 高 | 是 |
| 材料分类规则匹配 | D3 规则匹配 | 🔴 高 | 是 |
| 命名槽位提取器 | D2 解析器 | 🔴 高 | 是 |
| 事务管理器 | D4 控制器 | 🔴 高 | 是 |
| OCR 引擎 | D1 提取器 | 🔴 高 | 是 |

---

## 质量检查

| 检查项 | 结果 |
|--------|------|
| skill.md 更新至 v2.2.0 | ✅ |
| 统一入口架构实现 | ✅ |
| 7 Phase 流程实现 | ✅ |
| 内部能力模块定义 | ✅ |
| 事务模型实现 | ✅ |
| 主文件/衍生文件分离 | ✅ |
| 风险控制体系完善 | ✅ |
| 脚本 stub 创建 | ✅ |
| 示例更新完成 | ✅ |
| 模板文件创建 | ✅ |
| CHANGELOG 更新 | ✅ |
