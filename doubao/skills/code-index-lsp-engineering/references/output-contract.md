# 输出与交付契约

## 目录

- [1. 准出结论](#1-准出结论)
- [2. 正文结构](#2-正文结构)
- [3. 三类验证](#3-三类验证)
- [4. Capability 映射](#4-capability-映射)
- [5. 合同字段](#5-合同字段)
- [6. 完成规则](#6-完成规则)

## 1. 准出结论

```text
整体状态：PASS / PARTIAL / FAIL / BLOCKED
核心要求：通过 M / 总数 N
最终工件：归档、SHA-256、入口/patch 基线
运行验证：distribution / focused / patch-check
关键缺口：RQ-... / GATE-...
```

## 2. 正文结构

1. 范围、语言/工具/schema 版本与坐标口径；
2. Requirement Ledger；
3. effective workspace、语义身份、generation/version、快照；
4. 协议与安全；
5. 最终归档/patch、默认命令、assertion report 和运行证据；
6. 未证实点、降级和回滚。

补丁或工程文件必须真实存在，不把正文代码块冒充附件。

## 3. 三类验证

### `distribution`

从新空目录解包最终归档，在归档根运行用户默认命令。npm 项目必须原样运行：

```bash
npm test
```

不能带测试选择器，不能用直接执行 `dist/test/x.js` 代替。通过时 assertion report 包含 `ASSERT-DISTRIBUTION-COMMAND`。

### `focused`

仅在 distribution 通过后，运行语义交叉、协议边界、竞态或回归用例。focused 通过不能单独把整体升级为 PASS。

### `patch-check`

使用交付且哈希绑定的 helper，在声明的干净基线执行 apply-check、实际 apply、变更范围检查和测试。通过时包含 `ASSERT-PATCH-APPLIES`，且 validation 的 artifact hashes 覆盖 patch。

## 4. Capability 映射

### Gate

- `definition/references` → `semantic_identity`, `protocol_uri`, `protocol_range`；
- `rename` → 上述三项 + `workspace_edit_atomicity`；
- `diagnostics` → `document_generation`, `protocol_range`；
- `indexing` → `snapshot_failure_preservation`；
- `lsp-server` → `initialize_capabilities`, `executable_entrypoint`, `document_generation`, `protocol_range`；
- 所有任务 → `artifact_integrity`, `fail_closed_verification`, `distribution_reproducibility`；
- 存在 patch 角色 → `patch_applicability`。

### 最低工件角色

- 语义能力：`implementation + test + assertion-report + version-evidence + validation-log`；
- LSP server：`entrypoint + dependency + readme + test + assertion-report + version-evidence + validation-log`；
- `version-evidence` 记录 component、observed_version、版本原文/类型定义来源和 coordinate_kind；没有它不能通过 `version_pinned_facts`。
- 声称 patch：额外 `patch` 及 patch-check helper/记录。

## 5. 合同字段

Validation 在 v5.0 字段基础上增加：

```json
{
  "validation_id":"VAL-01",
  "validation_scope":"distribution",
  "runner_id":"code-index-lsp-engineering.run-validation/v2",
  "cwd":".",
  "command_argv":["npm","test"],
  "assertion_ids":["ASSERT-FAIL-CLOSED","ASSERT-DISTRIBUTION-COMMAND"],
  "distribution_command_source_artifact_id":"ART-PKG",
  "assertion_report_artifact_id":"ART-ASSERT",
  "record_artifact_id":"ART-LOG"
}
```

Runner 示例：

```bash
python3 scripts/run_validation.py \
  --validation-id VAL-01 \
  --validation-scope distribution \
  --artifact-root FINAL_ROOT --cwd . \
  --command-json '["npm","test"]' \
  --assertion-report-relative reports/assertions.json \
  --assertion-report-artifact-id ART-ASSERT \
  --artifact-map-json '{"ART-IMPL":"src/indexer.ts","ART-TEST":"tests/indexer.test.ts"}' \
  --output-relative logs/VAL-01.json \
  --i-authorize-project-code-execution
```

## 6. 完成规则

- 合同至少有一项 Requirement；所有 mandatory RQ 和适用 Gate 为 `PASS`。
- 整体 PASS 必须有 artifact-root `.` 上可信的 distribution validation。
- 测试进程生成 assertion report；runner 只采纳实际 `passed=true` 项。
- RQ、Artifact、Validation 双向可追踪；非日志工件被关联 validation 的当前哈希覆盖。
- distribution validation 用 `distribution_command_source_artifact_id` 指向归档内 dependency/readme；npm 项目指向包含 test script 的 package manifest。
- 存在 patch 时，必须有 patch-check validation，覆盖 patch 哈希和 `ASSERT-PATCH-APPLIES`。
- 默认命令、归档布局或 patch 应用失败时，整体不得标 PASS。
- 未运行命令标 `NOT_RUN/PLANNED`；README、报告和代码冲突时标 `CONTRADICTED`。
