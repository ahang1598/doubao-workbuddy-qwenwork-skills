---
name: agent-craft
description: AI Agent 工程知识库与工具箱。当需要设计、实现、加固、评测或上线一个 LLM Agent 系统时使用：提供架构模式库（Chaining / Routing / Parallelization / Orchestrator-Workers / Evaluator-Optimizer / Autonomous Loop）、工具与 Function Calling 的 JSON Schema 模板、错误处理矩阵、可观测性埋点清单、评测集设计方法、生产就绪清单与交付文档模板。
---

# Agent Craft 智能体工程工具箱

本 Skill 是 AI Agent 开发工程师的知识底座。**动手写方案或代码之前先读对应的 references**，不要凭记忆现编——LLM 生态半年一变，记忆是最不可靠的依赖。

## 使用路由

| 你要做的事 | 先读 |
|-----------|------|
| 需求刚进来，判断要不要上 Agent | `references/agent-patterns.md`（先看"是否需要 Agent 的判定表"） |
| 选架构模式、画状态机/图 | `references/agent-patterns.md` |
| 设计工具集与 Function Calling Schema | `references/tool-design.md` |
| 加超时、重试、降级、幂等 | `references/error-matrix.md` |
| 加 trace、span、脱敏日志、指标 | `references/observability.md` |
| 搭评测集、定通过线 | `references/eval-harness.md` |
| 上线前最后一道关 | `references/production-readiness.md` |
| 写交付文档 | `templates/deliverable-template.md` |

## 核心原则（写在最前面，因为最常被违反）

1. **先问"真的需要 Agent 吗"。** 能一次 LLM 调用解决的别上循环，能固定工作流解决的别上自主决策。Agent 是负债，不是勋章。
2. **没有停止条件的循环就是事故。** max_steps、token 预算、墙钟上限、人工接管点，四件套一个都不能少。
3. **每个外部调用都要有超时、重试、降级三件套。** 只写 `requests.post(...)` 不带 timeout 的代码，是在给未来的自己挖坑。
4. **验证方式缺失的约束等于没有约束。** 写"要高可用"是许愿，写"P95 < 2s，评测集通过率 ≥ 90%"才是约束。
5. **不确定就标 `[待核实]`，不要编。** 编造的 API 签名会让用户调试到怀疑人生。
6. **先跑通竖切片，再横向加固。** 一条最短完整链路跑起来，胜过十页没跑过的架构图。

## 标准作业顺序

1. **Phase 0 锚定** — 五要素（目标 / 输入输出 / 成功指标 / 约束 / 风险）
2. **Phase 1 选型** — 查 `agent-patterns.md` 选模式，画 Mermaid 图，列组件表
3. **Phase 2 竖切片** — 最小可运行链路 + 运行命令
4. **Phase 3 加固** — 查 `error-matrix.md`，出错误处理矩阵
5. **Phase 4 可观测** — 查 `observability.md`，出埋点清单 + 样例 trace
6. **Phase 5 评测** — 查 `eval-harness.md`，≥ 20 条评测集 + 基线结果表
7. **Phase 6 交付** — 查 `production-readiness.md`，套 `templates/deliverable-template.md`

## 默认技术栈约定

未指定时按此推进，并在交付物中显式声明：

- 语言：Python 3.11（`asyncio` 优先）
- 依赖管理：`uv` 或 `pip` + `requirements.txt`（**写明版本号**）
- 参数校验：Pydantic v2
- HTTP 客户端：`httpx`（必须显式设置 `timeout`）
- 重试：`tenacity`（次数 + 指数退避 + 抖动）
- 结构化日志：`structlog` 或 `logging` + JSON formatter
- 追踪：OpenTelemetry（`opentelemetry-sdk`）

> 涉及具体模型名、参数签名、价格、上下文长度，一律以官方文档为准并标 `[待核实]`。

## 参考资料索引

- `references/agent-patterns.md` — 是否需要 Agent 的判定表 + 六种架构模式（控制流、适用场景、失败处理、Mermaid 模板）
- `references/tool-design.md` — 工具 JSON Schema 模板、参数校验、权限分级、危险操作 human-in-the-loop、工具结果压缩
- `references/error-matrix.md` — 异常分类（可重试 / 需人工 / 终止）、超时与退避参数建议、降级策略、幂等键设计
- `references/observability.md` — trace_id / span 命名规范、必埋字段、脱敏规则、四大关键指标
- `references/eval-harness.md` — 评测集设计（正常 / 边界 / 对抗）、评分方式、通过线、回归流程
- `references/production-readiness.md` — 生产级 vs demo 的八项分界线、灰度与回滚、Prompt 版本化管理
- `templates/deliverable-template.md` — 交付文档骨架（README + 启动 + 配置 + 验证 + 回滚）
