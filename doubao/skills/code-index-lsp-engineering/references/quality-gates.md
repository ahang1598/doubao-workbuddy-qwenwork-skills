# 质量门与反例

## 硬门：失败即不得标 PASS

### Requirement / Version Fact Gate

- 每项 mandatory 要求有 RQ-ID、实现位置、工件、验证和状态。
- 版本敏感 API/schema 结论绑定现场版本与该版本原文；版本未知时保留兼容分支。
- 精确 `file:line` 从原始源码逐项回查；文档段落或提取序号不冒充源码行号。

### Semantic Identity / Effective Workspace Gate

- 符号身份包含模块/文档、声明位置或稳定 ID、作用域。
- 磁盘与所有 overlay 先合成 effective workspace，再解析 alias/re-export/依赖。
- 交叉覆盖磁盘、相同文本 overlay、修改 importer、修改 exporter/re-export、close 恢复；每次比较精确目标身份。
- 测试 mutation 必须改变语义或解析输入；`replace(x, x)`、仅结果非空或数量大于零不构成语义断言。

### Document Generation Gate

- 异步任务绑定 generation 与 version。
- 活动文档上的重复/倒退 didOpen 与 didChange 不得覆盖当前状态。
- close 后以相同 version 重开是新 generation；不得误改成跨 reopen 全局单调。
- 测试迟到结果、取消、版本倒退、close/reopen 同版本。

### Protocol Gate

- initialize 声明与 handler 实际一致；有真实 JSON-RPC/stdio 入口。
- URI 合法；position 使用 UTF-16；Range 左闭右开。
- 直接断言 token start、end-1 和精确 end 不命中前一 token，并包含 astral 字符。
- WorkspaceEdit 有版本绑定、预览、冲突检查和整体 apply/放弃。

### Snapshot & Failure Gate

- 文件/content hash、symbol ID、snapshot ID 明确；查询读一致快照。
- 解析失败保留最近成功结果并持续暴露失败，不被 unchanged 掩盖。
- 删除/移动清理完整；schema 可重建和回滚。

### Artifact / Distribution Gate

- 最终包包含 capability 所需的 version-evidence、实现、测试、assertion-report 和 validation-log；LSP server 另含入口、依赖和 README。
- 声称 patch 时交付原始 patch、基线身份和 apply-check 证据；正文 diff 或 Markdown 链接化路径不算 patch。
- 完整归档保留规范目录和文件名；平台打平附件时不能靠人工重排后算 PASS。
- 从空目录解包，先运行 README/包管理器默认命令；npm 项目必须无选择器运行 `npm test`。
- `package (1).json`、平铺源码或依赖未交付的旧 dist 不能静默修复后算 PASS。

### Verification Gate

- 只在授权和隔离工作区内用 runner 无 shell 执行。
- 测试进程生成 assertion report；Gate 断言来自实际 `passed=true` 项。
- distribution、focused 和 patch-check 分开；focused 不能替代 distribution。
- 子进程非零立即失败；不吞错误、不无条件打印 PASS/OK。

### Security & Data Gate

- 只处理用户有权提供或已授权访问的仓库与构建信息。
- 不可信仓库默认不执行 build script、codegen、plugin 或源文件指令。
- 不绕过权限、风控、审计和分支保护；日志不落 token、密钥或源码全文。
- 临时工件只放当前工作区；Manifest 拒绝绝对路径、`..`、符号链接和根目录外文件。

## 最低反例集

- 同作用域/不同作用域同名、跨模块同名、alias、遮蔽和任意长度再导出；
- 活动 didOpen v10 后重复 v10、倒退 v9；close 后重开 v10；
- 相同内容 overlay 下跨模块 alias definition 与磁盘目标完全一致；
- 修改 exporter/importer/re-export 后，overlay 目标随 effective workspace 更新；
- 非法 URI、UTF-16 astral 字符和 Range 右边界；
- 解析失败时旧索引保留、持续失败和恢复；
- 原始 patch 对声明基线 apply-check 成功且无未交付 adapter；
- 从最终归档根目录运行 README 默认命令；npm 项目运行无选择器 `npm test`；
- initialize 后客户端能发现并调用实际能力。

## 非阻塞改进项

- 正文是否简洁、是否方便维护者复现。
- 是否有冷/暖、并发和资源基准；未测数值不得承诺。
- 是否保持 README、Manifest、报告和代码一致。
