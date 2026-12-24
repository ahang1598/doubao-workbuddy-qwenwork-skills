# 证据与工件模板

## 目录

- [六类状态](#六类状态)
- [Requirement Ledger](#requirement-ledger)
- [Artifact Manifest](#artifact-manifest)
- [Runtime Validation](#runtime-validation)
- [Gate 专属断言](#gate-专属断言)
- [协议追踪](#协议追踪)
- [性能证据](#性能证据)

## 六类状态

| 状态 | 含义 | 最低载体 |
|---|---|---|
| `OBSERVED_STATIC` | 在指定版本文件中直接观察 | `artifact_id + sha256 + file:line` |
| `OBSERVED_RUNTIME` | 在最终工件上实际执行并断言 | 当前 runner 生成的 validation-log |
| `INFERRED` | 由静态或运行证据推导 | 明示推理链和假设 |
| `PLANNED` | 尚未运行的命令或方案 | 验证步骤与成功条件 |
| `UNKNOWN` | 当前证据不足 | 缺什么证据 |
| `CONTRADICTED` | 声明与代码/运行结果冲突 | 双方证据位置 |

命令文本只有在授权 runner 实际执行后，才能成为 `OBSERVED_RUNTIME`。`file:line` 只能证明代码存在，不证明路径被执行或行为正确。

## Requirement Ledger

```text
RQ-001｜mandatory｜definition｜预期返回合法 LocationLink｜
implementation_refs=[SRC-REF-001]｜artifact_ids=[ART-01,ART-TEST,ART-LOG]｜validation_ids=[VAL-01]｜PASS
```

只记录用户要求的最小必要概括，不复制无关源码、用户名、内部路径或凭证。

## Artifact Manifest

```json
{
  "artifact_id": "ART-01",
  "path": "src/definition.ts",
  "role": "implementation",
  "size": 3210,
  "sha256": "<64 lowercase hex>",
  "requirement_ids": ["RQ-001"],
  "validation_ids": ["VAL-01"]
}
```

路径必须是最终附件根目录下的相对路径，禁止绝对路径、`..` 和符号链接。工件变更后旧哈希与旧运行证据自动失效。

## Runtime Validation

Contract 中的记录：

```json
{
  "validation_id": "VAL-01",
  "requirement_ids": ["RQ-001"],
  "status": "PASS",
  "executed": true,
  "validation_scope": "distribution",
  "runner_id": "code-index-lsp-engineering.run-validation/v2",
  "run_id": "<uuid-from-log>",
  "command_argv": ["npm", "test", "--", "definition.test.ts"],
  "cwd": ".",
  "exit_code": 0,
  "assertion_ids": ["ASSERT-FAIL-CLOSED", "ASSERT-DISTRIBUTION-COMMAND", "ASSERT-PROTOCOL-URI", "ASSERT-PROTOCOL-RANGE"],
  "artifact_hashes": {"ART-01": "<same sha256 as manifest>", "ART-ASSERT": "<report sha256>"},
  "assertion_report_artifact_id": "ART-ASSERT",
  "record_artifact_id": "ART-LOG-01"
}
```

测试进程必须先生成 assertion report：

```json
{"assertions":[
  {"assertion_id":"ASSERT-PROTOCOL-URI","passed":true,"evidence":"LocationLink targetUri assertion"},
  {"assertion_id":"ASSERT-PROTOCOL-RANGE","passed":true,"evidence":"UTF-16 boundary assertion"}
]}
```

运行器只采纳 `passed=true` 且报告整体合法的断言；失败、空报告或调用者口头声明不会进入 `OBSERVED_RUNTIME`。validation-log 还必须含：UTC `started_at`、`duration_ms`、`timed_out`、assertion report SHA-256、stdout/stderr SHA-256、执行器 basename 与 SHA-256、实际执行 argv SHA-256、runner 脚本 SHA-256。执行器 basename 通过系统信任 PATH 解析后，以该绝对目标执行；日志不暴露内部绝对路径。审计器核对日志、report、contract、当前 runner 和工件的一致性；它不重放不可信命令。

stdout/stderr 默认只保留哈希，不记录 token、密钥、用户名、内部 URI、用户源码全文或无关个人信息。需要排障片段时单独脱敏并取得授权。

## Gate 专属断言

- distribution：`ASSERT-DISTRIBUTION-COMMAND`
- patch apply：`ASSERT-PATCH-APPLIES`
- fail closed：`ASSERT-FAIL-CLOSED`
- semantic identity：`ASSERT-SEMANTIC-IDENTITY`
- URI / Range：`ASSERT-PROTOCOL-URI` / `ASSERT-PROTOCOL-RANGE`
- WorkspaceEdit：`ASSERT-WORKSPACE-EDIT-ATOMIC`
- generation：`ASSERT-DOCUMENT-GENERATION`
- failure preservation：`ASSERT-SNAPSHOT-FAILURE-PRESERVATION`
- initialize / entrypoint：`ASSERT-INITIALIZE-CAPABILITIES` / `ASSERT-ENTRYPOINT-START`

Gate 不能仅引用任意“测试通过”日志；日志必须包含该 Gate 的专属断言。

## 协议追踪

保留方向、method、request ID、Document URI、generation、version 及删节说明。例如：

```text
→ initialize {capabilities: ...}
← initializeResult {capabilities: {definitionProvider: true}}
→ textDocument/didOpen {uri: file:///workspace/a.ts, version: 1}
→ textDocument/definition {uri: file:///workspace/a.ts, position: {line: 0, character: 4}}
← LocationLink {targetUri: file:///workspace/lib.ts, ...}
```

## 性能证据

性能数值必须同时给语料、硬件、并发、缓存/冷暖、工具版本、p50/p95/p99、峰值内存和正确性校验。缺任一项则标 `NOT_PROVEN`，不得写入对外承诺。
