---
name: 民事案件材料卷宗化整理
name_en: civil-case-file-organization
description: 当需对民事案件材料执行卷宗化整理时使用。支持目录路径、案件名称或直接上传三种入口，扫描材料并生成整理计划，用户确认后执行归档。需明确确认才写入。
---

# 民事案件材料卷宗化整理

> 命令执行统一使用 Bash 工具（Windows 为 Git Bash）；仅 Bash 工具不可用或执行失败时才改用 PowerShell 工具重试。

## 使命

面向民事案件场景，对案件目录、案件名称或新上传材料进行统一解析和卷宗化整理，在不跳过风险控制的前提下，实现：

- 案件定位
- 材料识别与理解
- 归档计划生成
- 用户确认后执行建卷 / 复制归档 / 规范命名 / 日志维护
- 全流程事务化、可回滚、可追溯

本技能是执行型技能，不是纯建议型技能；但任何文件系统写操作必须在用户明确确认后执行。

---

## 执行定位

本技能统一覆盖以下三类用户入口：

### 入口 1：案件目录路径

用户直接给出一个待整理的案件目录路径。

**适用于：**

- 已有案件目录，但内部材料命名混乱
- 目录结构未卷宗化
- 需要统一命名、归类、补齐日志

### 入口 2：案件名称

用户给出案件名称、案号、或案件简称，由系统解析并定位唯一案件目录。

**适用于：**

- 用户知道案件名，但不想手工找路径
- 系统中已有多个案件目录，需要先定位后整理

### 入口 3：直接上传材料

用户上传 PDF、图片、Word、Excel 等案件材料，由系统先识别材料内容并反推案件归属，再生成归档计划。

**适用于：**

- 律师刚收到新材料，需要归档到已有卷宗
- 初次收到材料，需要新建卷宗
- 批量上传新证据、新文书或程序材料
---

## 核心原则

1. **显式确认原则** - 未获用户明确确认前不得执行任何文件系统写操作（创建目录、复制/移动/重命名文件、生成衍生文件、更新日志等）。有效确认语句："执行整理"、"保存到卷宗"、"确认归档"。默认不把"继续"、"可以"等模糊表达视为有效确认。

2. **先计划后执行原则** - 主流程必须遵循 `Resolve → Scan → Understand → Plan → Confirm → Execute → Verify`，禁止跳过 Plan 直接 Execute。

3. **默认复制归档原则** - 默认 `transfer_mode = copy`，源文件保留原位置，仅在目标卷宗完成规范化。仅用户明确要求时才允许 `move`。

4. **默认输出到新卷宗原则** - 默认 `output_mode = to_new_case_folder`，保留原目录不被破坏。`in_place` 为高风险模式，必须重点确认。

5. **材料理解优先原则** - 归档判断必须基于内容理解（OCR、元数据、目录上下文、同批次关系），不能只依赖文件名。识别不足时采用保守命名和分类。

6. **主文件/衍生文件分离原则** - 主文件进入正式材料编号体系；衍生文件（OCR文本、md副本等）默认不进入正式编号，仅用于检索和AI读取。

7. **幂等与冲突控制原则** - 重复检测采用 `sha256`，重复处理策略 `skip_or_version_append`。

8. **事务与回滚原则** - 所有写操作遵循 `preflight → stage → commit / rollback` 模型，任一步失败必须触发回滚。

9. **审慎提示原则** - 不得断言"缺失项"，仅输出"常见补充材料提示"。

---

## 适用场景

- 对现有案件目录进行卷宗化整理
- 根据案件名称定位并整理案件材料
- 归档用户新上传的案件材料
- 初次建卷
- 追加归档新证据、新文书、新程序材料
- 生成 AI 可检索的衍生 md 副本
- 维护案件材料更新日志
- 批量整理同一案件的一组材料

## 不适用场景

- 刑事案件材料整理
- 行政案件材料整理
- 单纯法律分析，不涉及归档
- 单纯证据能力、证明力、法律效力判断
- 用户明确要求不保存、不归档
- 需要替代人工作出最终法律判断的场景

---

## 必须人工确认的情形

出现以下任一情形时，必须暂停并请求用户确认：

- 案件无法唯一定位
- 存在多个候选案件且差距不足以自动决定
- OCR 识别置信度过低
- 材料类型无法可靠识别
- 材料所属审级无法可靠识别
- 目标路径不可写
- 存在重名冲突或覆盖风险
- 检测到疑似重复材料但版本策略不明确
- 用户要求 `move`
- 用户要求 `in_place`
- 用户要求覆盖已有文件
- 当前批次中存在高风险异常文件
- 识别结果与已有卷宗上下文明显冲突

**默认阈值建议：**

- OCR 置信度 < 0.80 → 必须人工确认
- 案件匹配置信度 < 0.80 → 必须人工确认
- 多候选案件分差 < 0.10 → 必须人工确认

以上阈值为默认策略，可由部署侧配置。

---

## 输入

### 统一输入结构

```json
{
  "entry_type": "case_folder_path | case_name | uploaded_files",
  "case_folder_path": null,
  "case_name": null,
  "uploaded_files": [],
  "case_stage": "一审",
  "transfer_mode": "copy",
  "output_mode": "to_new_case_folder",
  "skip_ocr": false,
  "skip_derived_md": false,
  "custom_naming_rules": null
}
```

### 各入口要求

#### 1. case_folder_path

**必填字段：**

```json
{
  "entry_type": "case_folder_path",
  "case_folder_path": "/workspace/cases/某案件目录"
}
```

**系统行为：**

- 直接校验路径合法性和可读性
- 判断是否为案件目录或待整理目录
- 将该目录作为主要扫描对象

#### 2. case_name

**必填字段：**

```json
{
  "entry_type": "case_name",
  "case_name": "（2024）京01民初123号-张三诉李四-借款合同纠纷"
}
```

**系统行为：**

- 按案号、案件简称、当事人组合、案由进行解析
- 尝试定位唯一案件目录
- 若不存在唯一目录，可生成"新建卷宗计划"或候选列表

#### 3. uploaded_files

**必填字段：**

```json
{
  "entry_type": "uploaded_files",
  "uploaded_files": [
    {
      "filename": "转账记录.jpg",
      "path": "/workspace/uploads/转账记录.jpg",
      "size": 234567,
      "type": "jpg"
    }
  ]
}
```

**系统行为：**

- 仅针对本轮上传批次建立分析上下文
- 先提取材料内容与案件线索
- 再尝试关联已有卷宗或建议新建卷宗

### 可选输入

- `case_stage`：默认 `一审`
- `transfer_mode`：默认 `copy`
- `output_mode`：默认 `to_new_case_folder`
- `skip_ocr`
- `skip_derived_md`
- `custom_naming_rules`
---

## 输出

本技能输出必须区分计划态与执行态。

### 计划态输出

当尚未获得用户确认时，输出状态必须为：

- `planned`
- 或 `awaiting_confirmation`

**推荐结构：**

```json
{
  "status": "awaiting_confirmation",
  "entry_type": "uploaded_files",
  "resolve_result": {
    "resolve_status": "resolved",
    "resolved_case": {
      "case_id": "（2024）京01民初123号",
      "case_name": "（2024）京01民初123号-张三诉李四-借款合同纠纷"
    },
    "candidate_cases": [],
    "confidence": 0.92
  },
  "understanding_summary": {
    "material_count": 1,
    "primary_material_count": 1,
    "derived_material_count": 0
  },
  "execution_plan": {
    "case_action": "attach_to_existing_case",
    "target_case_folder": "/workspace/cases/（2024）京01民初123号-张三诉李四-借款合同纠纷",
    "transfer_mode": "copy",
    "output_mode": "to_new_case_folder",
    "items": [
      {
        "source": "/workspace/uploads/转账记录.jpg",
        "target_primary": "/workspace/cases/.../10-一审/30-证据材料/31-原告证据/证据03-原告-转账记录.jpg",
        "target_derived": "/workspace/cases/.../_derived/证据03-原告-转账记录.extracted.md",
        "is_primary": true
      }
    ]
  },
  "risk_flags": [],
  "common_missing_material_hints": [],
  "requires_confirmation": true
}
```

### 执行态输出

在用户明确确认后，输出状态可以为：

- `executed`
- `failed`
- `cancelled`

**推荐结构：**

```json
{
  "status": "executed",
  "transaction_id": "tx_20260318_001",
  "case_id": "（2024）京01民初123号",
  "case_folder": "/workspace/cases/（2024）京01民初123号-张三诉李四-借款合同纠纷",
  "archive_mode": "copy",
  "results": {
    "primary_files": [
      "/workspace/cases/.../证据03-原告-转账记录.jpg"
    ],
    "derived_files": [
      "/workspace/cases/.../_derived/证据03-原告-转账记录.extracted.md"
    ],
    "logs_updated": [
      "/workspace/cases/.../00-案件管理/02-材料更新日志.xlsx"
    ]
  },
  "warnings": [],
  "errors": []
}
```

### 取消态输出

```json
{
  "status": "cancelled",
  "reason": "user_declined_execution"
}
```
---

## 主流程

### Phase 1：Resolve

#### 目标

把用户输入解析成：

- 唯一案件上下文
- 或候选案件集合
- 或"建议新建卷宗"的结果

#### 处理规则

**当 `entry_type = case_folder_path`**

- 校验路径存在
- 校验路径可读
- 判断目录是否为案件目录或待整理目录
- 绑定为当前案件上下文

**当 `entry_type = case_name`**

- 解析案号、当事人、案由等关键词
- 在工作区中检索匹配案件目录
- 若唯一命中，则直接绑定
- 若多候选，则输出候选案件并等待确认
- 若未命中，则允许进入"拟新建案件"态

**当 `entry_type = uploaded_files`**

- 从文件名、文件内容、OCR 文本中提取案件线索
- 识别：
  - 案号
  - 原告
  - 被告
  - 第三人（如有）
  - 案由
  - 材料日期
- 尝试匹配已有案件目录
- 若无法可靠匹配，输出：
  - `candidate_cases`
  - 或 `new_case_suggested`

#### 输出字段

```json
{
  "resolve_status": "resolved | ambiguous | unresolved | new_case_suggested",
  "resolved_case": {},
  "candidate_cases": [],
  "confidence": 0.0
}
```

---

### Phase 2：Scan

#### 目标

扫描目录结构、上传文件或案件上下文，不进行写操作。

#### 扫描内容

- 文件列表
- 文件类型
- 文件大小
- 可读性
- 目录结构形态
- 已有卷宗基础文件
- 已有材料更新日志
- 已有案件事实表
- 疑似重复材料

#### 按入口分流

**case_folder_path**

- 扫描目标目录中的全部材料
- 识别已有目录结构是否规范
- 识别是否已存在标准案件管理目录

**case_name**

- 若已解析到目录，则扫描该目录
- 若未解析到目录，仅建立后续建卷上下文

**uploaded_files**

- 扫描当前上传批次
- 建立 `upload_batch_id`
- 识别批量内是否存在重复或衍生关系

#### 输出

```json
{
  "scan_summary": {
    "file_count": 12,
    "readable_count": 12,
    "unsupported_files": [],
    "suspected_duplicates": []
  },
  "source_shape": "existing_case_folder | uploaded_batch | new_case_init"
}
```

---

### Phase 3：Understand

#### 目标

理解材料语义、命名槽位和归档位置，而不是只看文件名。

#### 需要识别的内容

- 材料类别
- 材料标题
- 材料日期
- 提交方 / 主体
- 所属审级
- 主文件 / 衍生文件关系
- 同批次文件关系
- 规范命名槽位
- 目标目录建议

#### 内容提取策略

**文本类**

- `docx` / `doc` / `txt` / `md`：直接提取文本

**表格类**

- `xlsx`：提取单元格文本与关键表头

**图片类**

- `jpg` / `jpeg` / `png`：OCR

**PDF**

- 可提取文本时直接解析
- 不可提取时 OCR

#### 默认审级策略

若无法从材料中准确判断，默认：

```
case_stage = 一审
```

但应在计划中注明该判断属于默认推定。

#### 主文件 / 衍生文件识别规则

**主文件**

具有正式证据或程序意义、需要正式编号归档的材料，例如：

- 起诉状
- 答辩状
- 证据原件扫描件
- 立案材料
- 传票
- 裁判文书
- 庭审笔录
- 委托手续

**衍生文件**

由主文件生成或附属于主文件的辅助文件，例如：

- OCR 提取文本
- `extracted txt`
- `md` 检索副本
- 同一主文件的机器抽取摘要

#### 理解不足时的保守策略

如果无法准确判断材料类型或命名槽位：

- 优先使用较中性的类别
- 可落入 `98-待分类`
- 文件命名避免伪精确
- 在计划中显式提示待确认点

#### 输出示例

```json
{
  "materials": [
    {
      "source_file": "转账记录.jpg",
      "material_type": "证据材料",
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

---

### Phase 4：Plan

#### 目标

在写操作前生成完整、可审查、可确认的执行计划。

#### 本阶段禁止事项

- 禁止创建目录
- 禁止复制 / 移动文件
- 禁止重命名落盘
- 禁止生成 md
- 禁止更新日志

#### 计划中必须包含

- 目标案件处理方式
  - 关联已有卷宗
  - 新建卷宗
  - 暂不保存
- 目标卷宗路径
- 目标归档目录
- 规范化文件名
- 是否生成衍生 md
- 主文件 / 衍生文件关系
- 冲突检测结果
- 重复检测结果
- 风险提示
- 用户需要确认的事项

#### 用户交互建议格式

```text
已生成整理计划：

1. 案件：关联到（2024）京01民初123号-张三诉李四-借款合同纠纷
2. 目录：10-一审/30-证据材料/31-原告证据
3. 文件名：证据03-原告-转账记录.jpg
4. 衍生文件：_derived/证据03-原告-转账记录.extracted.md
5. 风险提示：无

请选择：
- 执行整理
- 保存到卷宗
- 确认归档
- 不保存到卷宗
```

---

### Phase 5：Confirm

#### 目标

等待用户明确授权。

#### 有效确认语句

- "执行整理"
- "保存到卷宗"
- "确认归档"

#### 若用户未确认

流程必须停留在计划态，不得推进到执行态。

---

### Phase 6：Execute

#### 目标

在用户明确确认后，按计划执行文件系统写操作。

#### 执行前置：Preflight

必须校验：

- 目标路径是否合法
- 路径是否可写
- 文件是否存在
- 文件名是否冲突
- `staging` 目录是否可写
- `backup` 目录是否可写
- 日志文件是否可更新
- 必要依赖是否可用

#### 执行内容

- 如需建卷，则创建标准卷宗目录
- 如需补齐基础文件，则创建基础模板
- 按计划复制或移动主文件
- 生成规范命名
- 生成衍生 md / extracted 文本
- 更新材料更新日志
- 写入事务日志
- 清理 staging 临时文件

#### 默认执行策略

- 默认 `copy`
- 默认 `to_new_case_folder`
- 默认生成衍生 md
- 默认衍生 md 不纳入正式材料编号体系

#### 冲突处理策略

**完全重复**

- 默认跳过并记录日志

**同名不同内容**

- 默认 `version_append`

**目标文件已存在且要求覆盖**

- 必须再次人工确认

---

### Phase 7：Verify

#### 目标

校验执行结果，并形成闭环。

#### 校验项

- 主文件是否已到位
- 衍生 md 是否生成成功
- 文件名是否符合规范
- 日志是否更新成功
- 事务是否完整关闭
- 是否残留 staging 文件
- 是否触发过回滚
- 若回滚，是否完全成功

#### 输出

- `verification_result`
- `rollback_status`
- `warnings`
- `errors`
---

## 卷宗目录结构

详细规则见 [folder-structure.md](./rules/folder-structure.md)。

核心结构：`00-案件管理` / `10-一审` / `20-二审` / `30-再审` / `40-执行` / `98-待分类`。

---

## 材料分类规则

详细分类体系见 [classification-framework.md](./rules/classification-framework.md)。

五级分类：诉讼文书类 / 证据材料类 / 程序文书类 / 沟通记录类 / 其他类。

---

## 命名规范

详细规范见 [naming-convention.md](./rules/naming-convention.md)。

证据材料：`证据XX-提交方-证据名称.ext`（如：`证据03-原告-转账记录.jpg`）
普通文书：`YYYYMMDD-材料类别-主体标识-核心内容.ext`

---

## 双格式保存规则

详细规则见 [derived-file-rules.md](./rules/derived-file-rules.md)。

主文件保留原扩展名、规范化命名、进入正式卷宗；衍生md用于AI检索，默认不进入正式编号体系。

---

## 上传入口特别规则

详细规则见 [upload-entry-rules.md](./rules/upload-entry-rules.md)。

核心要点：仅分析当前上传批次、建立批次上下文、优先关联已有卷宗、识别同源材料关系。

---

## 重复与冲突处理

重复检测优先级：SHA-256哈希 > 文件名+大小+修改时间 > 文本相似度（辅助）。
处理策略：完全重复跳过并记录日志；内容相近或同名不同内容追加版本号；用户要求覆盖需再次确认。

---

## 事务与回滚

一次"执行整理"构成一个事务。步骤：创建事务ID → preflight → staging → 执行 → 校验 → 提交 → 更新日志 → 清理staging。
任一步失败触发回滚，回滚失败时输出未完成项目和人工处理步骤。

---

## 日志与追溯

每次执行记录：输入来源、entry_type、事务ID、识别结果、执行动作、状态、错误信息、操作时间。
日志路径：`00-案件管理/02-材料更新日志.xlsx`、`operation-log.json`、`transactions/tx_xxx.json`。
---

## 内部能力模块

本技能面向用户是一个完整技能；内部复用能力模块。

### 1. case_resolver

**负责：**

- 解析 `case_folder_path`
- 解析 `case_name`
- 从 `uploaded_files` 中反推案件信息
- 生成唯一案件上下文或候选案件列表

**输入：**

```json
{
  "entry_type": "uploaded_files",
  "case_folder_path": null,
  "case_name": null,
  "uploaded_files": []
}
```

**输出：**

```json
{
  "resolve_status": "resolved | ambiguous | unresolved | new_case_suggested",
  "resolved_case": {},
  "candidate_cases": [],
  "confidence": 0.0
}
```

### 2. material_understander

**负责：**

- 文本提取
- OCR
- 材料类型判断
- 命名槽位提取
- 审级判断
- 主文件 / 衍生文件识别

**输入：**

```json
{
  "files": [],
  "resolved_case": {},
  "default_case_stage": "一审"
}
```

**输出：**

```json
{
  "materials": [],
  "understanding_warnings": []
}
```

### 3. organize_planner

**负责：**

- 目标路径规划
- 规范命名规划
- 冲突检测
- 重复检测
- 风险提示
- 计划态输出

**输入：**

```json
{
  "resolved_case": {},
  "materials": [],
  "transfer_mode": "copy",
  "output_mode": "to_new_case_folder"
}
```

**输出：**

```json
{
  "execution_plan": {},
  "risk_flags": [],
  "requires_confirmation": true
}
```

### 4. organize_executor

**负责：**

- preflight
- stage
- commit
- rollback
- verify

**输入：**

```json
{
  "execution_plan": {},
  "confirmed": true
}
```

**输出：**

```json
{
  "transaction_id": "tx_xxx",
  "archived_files": [],
  "derived_files": [],
  "verification_result": {}
}
```

### 5. audit_logger

**负责：**

- 材料更新日志
- 操作日志
- 事务日志
- 回滚日志
---

## 错误码

| 错误码 | 含义 | 处理建议 |
|--------|------|----------|
| E001 | 输入为空或入口类型不合法 | 检查 entry_type 与必填字段 |
| E002 | 路径不存在 | 检查案件目录路径 |
| E003 | 文件不存在 | 检查上传是否成功 |
| E004 | 文件类型不支持 | 转换为支持格式后重试 |
| E005 | 文件过大 | 拆分或压缩后重试 |
| E101 | OCR 失败 | 更换清晰版本或手动补录 |
| E102 | 文本提取失败 | 检查文件可读性 |
| E103 | 案件信息提取失败 | 手动输入案件名称或案号 |
| E201 | 案件无法唯一定位 | 人工选择卷宗或新建卷宗 |
| E202 | 多个候选案件冲突 | 人工确认目标案件 |
| E203 | 材料类型识别不可靠 | 人工确认材料类别 |
| E204 | 审级识别不可靠 | 人工确认审级 |
| E301 | 目标路径不可写 | 检查权限或磁盘状态 |
| E302 | 创建目录失败 | 检查路径合法性 |
| E303 | 文件复制失败 | 检查源文件状态和权限 |
| E304 | 文件移动失败 | 检查权限并考虑改用 copy |
| E305 | 衍生 md 生成失败 | 检查解析或 OCR 依赖 |
| E306 | 日志更新失败 | 检查日志文件占用或损坏 |
| E401 | 事务提交失败 | 查看操作日志并重试 |
| E402 | 回滚失败 | 按人工干预清单处理 |
| E403 | 校验失败 | 检查目标目录与事务记录 |
| E999 | 未知异常 | 输出上下文并人工排查 |

---

## 风险控制总结

### 风险等级

`high`

### 风险来源

- 涉及文件系统写操作
- 涉及 OCR 和文本提取误差
- 涉及案件定位误判
- 涉及材料分类误判
- 涉及目录和命名规范执行
- 涉及日志写入与事务回滚

### 风控要求

- 未确认不得写入
- 不得跳过 Plan 直接 Execute
- 低置信度必须人工确认
- 冲突与覆盖必须人工确认
- 所有写操作必须可回滚
- 所有操作必须有日志
- 衍生文件不得默认视为正式材料
- 无法唯一定位案件时不得强行归档

---

## 更新记录

详见 [CHANGELOG.md](./CHANGELOG.md)

## 风险等级
high

## 版本记录
- v2.3.0

## 执行策略
- mode: execution
- write_policy: explicit_confirmation_required
- allow_implicit_detection: true
- allow_implicit_write: false
- implicit_detection_scope: current_session_uploaded_files_only
- supported_entry_types: case_folder_path, case_name, uploaded_files
- default_output_mode: to_new_case_folder
- default_transfer_mode: copy
- default_case_stage: 一审
- default_generate_derived_md: true
- idempotency: enabled
- duplicate_detection: sha256
- duplicate_policy: skip_or_version_append
- derived_file_policy: keep_linked_to_primary=true, enter_formal_index_by_default=false, default_storage=sibling_or_derived_subdir
- required_sequence: resolve → scan → understand → plan → confirm → execute → verify
- forbidden_behaviors: skip_plan_and_execute_directly, write_without_user_confirmation, overwrite_without_explicit_confirmation, fabricate_case_match, fabricate_material_classification, treat_derived_files_as_primary_by_default, infer_missing_materials_as_facts

## 脚本与依赖
- staging_dir: .staging/civil-case-file-organization
- backup_dir: .backup/civil-case-file-organization

## 标签
民事案件文件上传助手
