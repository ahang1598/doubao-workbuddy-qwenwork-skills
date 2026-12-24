# 代码索引与 LSP 工程方法

## 1. Requirement Ledger

逐项记录：

`requirement_id｜用户要求的最小必要概括｜mandatory｜capability｜expected_behavior｜implementation_refs｜artifact_ids｜validation_ids｜status`。

复合任务可同时包含诊断、修复、协议接入、测试和打包。每项 mandatory 要求必须由最终分发物上的验证闭环；公共测试通过不能覆盖未测试要求。

## 2. 能力、版本与事实坐标

记录语言/版本、语义前端、仓库规模、构建系统、客户端/服务端 capabilities、同步方式、URI、position 编码、Range 语义和未保存文档策略。

对 API、schema、插件配置或编译器行为作确定性判断前，先锁定实际版本并读取该版本原文或类型定义。只有 latest 文档而现场版本未知时，结论必须写成版本条件。

精确源码位置携带坐标种类：`source-line / generated-line / document-paragraph`。最终报告中的 `file:line` 只能来自 `source-line`，提交前逐项回查原始源码；不得把 Word 段落、XML 节点或提取数组下标转写为源码行号。

## 3. 语义身份与 Effective Workspace

跳转、引用和 rename 的主路径走语言语义接口，例如 TypeScript TypeChecker、Jedi、tree-sitter+scope resolution、SCIP/LSIF 或 clangd/libclang。

符号身份至少包含模块/文档、声明位置或稳定 ID、作用域；需要时包含导出链、类型或 overload 身份。不得用 name、`uri+name` 或结果第一项代表唯一符号。

所有语义请求读取同一个 effective workspace：

`effective module = open overlay if present, otherwise disk snapshot`。

先组合 effective modules，再运行跨模块 import、alias、re-export、依赖传播和符号绑定。不得只对磁盘 ProjectIndex 做跨模块解析，而让 overlay 直接使用单文件解析结果。

最小不变量：

1. 磁盘查询得到目标 T；
2. `didOpen` 相同文本后仍得到同一 T；
3. overlay 修改 importer、exporter 或 re-export 后得到新且精确的目标；
4. `didClose` 后恢复磁盘目标；
5. 每一步比较目标 URI、Range 和稳定符号身份，不只比较非空。

## 4. 文档代际、版本与 Range

每次合法 open 创建新 generation；didChange 只接受活动 generation 内严格递增的 version；close 使该 generation 的待处理任务永久失效。异步结果写回前比较 URI、generation、version 和取消状态。

同一文档仍 open 时，重复或更低 version 的 `didOpen` 不得覆盖当前 overlay。`didClose` 后再次 `didOpen` 是新 generation，可以重新使用较小或相同 version；不要把活动 generation 单调误写成跨 reopen 全局单调。

测试矩阵包含：

- 活动 generation：open v10 → open v10、open v9、change v10、change v9；
- 生命周期：open v10 → close → open v10；
- 异步顺序：旧结果晚于新结果、旧结果晚于 close/reopen；
- Range：start、end-1、精确 end，并包含 astral 字符前后的 UTF-16 坐标。

## 5. 索引快照与失败保留

文件身份、content hash、symbol ID 和 snapshot ID 明确；查询只读取一致快照。创建、修改、删除、移动和依赖失效都有传播规则。

解析失败时保留最近成功索引并记录失败状态；下一次相同错误内容不能被错误标为健康 unchanged。恢复后替换旧索引。schema 变更可重建、灰度和回滚。

## 6. WorkspaceEdit 与协议结果

rename/reference/definition 返回值通过独立协议 oracle 核对：合法 URI、UTF-16、左闭右开 Range、别名、遮蔽、再导出和未保存 overlay。

跨文件 WorkspaceEdit 需要版本检查、冲突检测、预览、整体 apply 或整体放弃。请求参数没有 version 时，服务端在内部绑定计算快照或使用 versioned documentChanges。

## 7. 最终分发物验证

在新空目录中，只从最终归档重建：

1. 解包并核对 Manifest、SHA-256、规范文件名和目录树；
2. 按 capability 检查角色：语义能力需 implementation/test/assertion-report/validation-log；LSP server 需 entrypoint/dependency/readme/test/assertion-report/validation-log；用户另行声称的 helper、patch、trace 也必须真实存在；
3. 运行 README 的默认用户命令；npm 项目先原样运行 `npm test`，不得先靠直接执行编译后测试文件取得 PASS；
4. 再运行聚焦测试、协议追踪和反例；测试进程逐项写 assertion report；
5. 声称 patch 时，对声明基线运行 apply-check、实际 apply、变更范围检查和测试；
6. 所有记录绑定解包后文件哈希，不复用隐藏源码、旧 dist 或未交付 adapter。

默认命令、目录布局或 patch 应用失败即为分发失败。聚焦测试通过只能说明实现局部可用，不能把分发状态升级为 PASS。

## 8. 降级运行

无仓库、编译数据库、编辑器或运行环境时，标 `NOT_RUN/NOT_PROVEN`，再给 schema、状态机、用例或基准计划。不得虚构规模、协议交互、准确率、延迟、内存或测试结果。

符号语义前端不可用时可明确降级文本候选搜索，但不得称为语义跳转、引用或安全 rename。
