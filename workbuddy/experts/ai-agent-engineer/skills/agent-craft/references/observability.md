# 可观测性设计

> 没有埋点的 Agent 出问题只能靠猜。有了埋点，你至少知道该骂哪个节点。

## 一、trace_id 贯穿规则

1. **入口生成**：请求进入时生成 `trace_id`（UUID4 或 W3C traceparent），全链路透传
2. **跨服务透传**：HTTP 调用通过 header 传递（`traceparent` / `X-Trace-Id`）；异步任务写入消息体
3. **日志必带**：每一条日志都要带 `trace_id` + `span_id`，否则等于没日志
4. **返回给用户**：在响应头或响应体中回传 `trace_id`，用户报问题时能直接给你

```python
import uuid
import structlog

trace_id = str(uuid.uuid4())
log = structlog.get_logger().bind(trace_id=trace_id)
log.info("agent_run_start", extra={"task": task[:100]})
```

## 二、Span 命名与层级

命名规范：`<组件>.<动作>`，全小写 + 点分。

```
agent.run                        根 span，整个任务
├── guard.input_validate         输入校验
├── router.classify              路由分类
├── llm.chat                     LLM 调用（含 model / tokens / cost）
│   └── llm.stream_first_token   首 token 延迟
├── tool.search_orders           工具调用（含工具名 / 入参摘要 / 状态）
├── retrieval.search             检索（含 top_k / 命中数）
├── memory.compress              上下文压缩
└── guard.output_validate        输出校验
```

**必埋 span 清单：**

| span | 必埋字段 | 为什么必须 |
|---|---|---|
| `agent.run` | `trace_id`, `task_type`, `steps`, `status`, `total_cost`, `latency_ms` | 全局视角，算成功率与 P95 |
| `llm.chat` | `model`, `prompt_tokens`, `completion_tokens`, `cost`, `latency_ms`, `finish_reason`, `retry_count` | 成本与延迟的大头 |
| `tool.*` | `tool_name`, `param_digest`(脱敏), `status`, `latency_ms`, `error_type` | 算工具调用成功率 |
| `retrieval.search` | `top_k`, `hit_count`, `latency_ms`, `rerank_used` | 定位召回问题 |
| `guard.*` | `rule`, `passed`, `reason` | 定位拦截逻辑是否误杀 |

## 三、脱敏规则（硬约束 C6）

**禁止进入日志与 trace 的内容：**

| 类型 | 处理 |
|---|---|
| API Key / Token / 密码 | 完全禁止记录；配置读取只记变量名 |
| 手机号 | `138****8000` |
| 身份证 / 银行卡 | 只记后 4 位或完全打码 |
| 邮箱 | `a***@domain.com` |
| 地址 / 姓名 | 按需脱敏，日志中记长度或哈希 |
| 工具完整入参 | 只记**参数名 + 类型 + 长度/摘要**，值不落库（除非白名单） |
| Prompt 全文 | 默认只记模板 ID + 变量摘要；需要全文排查时开启采样（如 1%）并单独存储加密 |

```python
import hashlib
import re


def mask_phone(p: str | None) -> str | None:
    if not p:
        return None
    return re.sub(r"(\d{3})\d{4}(\d{4})", r"\1****\2", p)


def digest(value: str) -> str:
    """入参只留指纹，既能对账又不泄露内容。"""
    return hashlib.sha256(value.encode()).hexdigest()[:12]
```

## 四、四大关键指标

| 指标 | 计算方式 | 告警建议 |
|---|---|---|
| **任务成功率** | 达成目标且无需人工的 run 数 / 总 run 数 | 低于基线 5 个百分点告警 |
| **P95 延迟** | `agent.run` 的 `latency_ms` 分位数 | 超过 SLA（如 5s）告警 |
| **单次成本** | `sum(llm.cost) + 工具调用成本` 的均值与 P95 | 超过预算上限告警 |
| **工具调用失败率** | 失败 tool span 数 / 总 tool span 数 | 单工具失败率 > 10% 告警 |

**辅助指标**（强烈建议一并埋）：

- 平均步数（步数突增往往意味着模型在打转）
- 降级触发次数（每次降级都是一次体验损失）
- 人工接管率（这是 Agent 真实能力的最诚实指标）
- 重复动作率（同一工具同参数调用 ≥ 2 次的比例，检测死循环）

## 五、样例 trace（Phase 4 交付物）

```json
{
  "trace_id": "7f3a1c2e-9b44-4d81-a0f7-2c8e5b1d6a90",
  "root_span": "agent.run",
  "status": "ok",
  "latency_ms": 4120,
  "total_cost_cny": 0.0312,
  "steps": 3,
  "spans": [
    {"span": "guard.input_validate", "passed": true, "latency_ms": 3},
    {"span": "router.classify", "label": "refund", "confidence": 0.91, "latency_ms": 640},
    {"span": "tool.search_orders", "status": "ok", "latency_ms": 220,
     "param_digest": "phone=9f2c1a;limit=5"},
    {"span": "llm.chat", "model": "gpt-4o-mini", "prompt_tokens": 1280,
     "completion_tokens": 210, "cost_cny": 0.0031, "latency_ms": 1980, "finish_reason": "stop"},
    {"span": "guard.output_validate", "passed": true, "latency_ms": 5}
  ]
}
```

## 六、实施建议

- **优先用 OpenTelemetry**，不要自研 trace（`opentelemetry-sdk` + 对应 exporter）
- **采样策略**：低流量全采；高流量按 10% 采样，但**错误与降级路径 100% 全采**
- **日志与 trace 打通**：日志中输出 `trace_id`，可从 trace 反查日志
- **Prompt 版本进 span**：`prompt_version` 字段必埋，否则改了 prompt 出问题你连回滚目标都没有
