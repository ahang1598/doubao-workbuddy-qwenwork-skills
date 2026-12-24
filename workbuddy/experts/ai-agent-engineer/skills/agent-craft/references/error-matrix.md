# 错误处理矩阵

> Agent 的健壮性不体现在"正常时多流畅"，而体现在"异常时会不会崩给你看"。

## 一、异常分类：三类，处理方式完全不同

| 类别 | 定义 | 典型例子 | 处理 | 是否重试 |
|---|---|---|---|---|
| **可重试（retryable）** | 临时性、幂等的失败 | 网络超时、429 限流、5xx、连接重置 | 指数退避 + 抖动重试，超限后降级 | ✅ |
| **需人工（needs_human）** | 系统无法自行决策 | 参数缺失且无法推断、权限不足、业务规则冲突、多次重试仍失败 | 暂停 + 打包上下文 + 转人工队列 | ❌ |
| **终止（fatal）** | 继续下去没有意义 | 输入校验失败、凭据缺失、触发安全红线、超出预算 | 立即终止 + 返回明确原因 | ❌ |

**分类错误是最常见的翻车点**：把 401 当可重试会打爆鉴权；把 429 当终止会浪费一次成功的机会。

## 二、超时与重试参数建议

| 调用类型 | 建议超时 | 重试次数 | 退避策略 | 说明 |
|---|---|---|---|---|
| LLM 生成（短输出） | 30s | 2 | 指数退避 + 抖动，初始 1s，上限 10s | 流式输出按首个 token 计时 |
| LLM 生成（长输出） | 120s | 1 | 同上 | 长输出重试成本高，少重试 |
| 向量检索 | 5s | 2 | 指数退避，初始 0.5s | 检索失败可降级为不检索 |
| 内部 HTTP API | 5s | 3 | 指数退避 + 抖动 | 内部服务一般较快 |
| 外部第三方 API | 10s | 2 | 指数退避 + 抖动 | 第三方不可控，超时放宽 |
| 数据库查询 | 3s | 1 | 固定 0.5s | 慢查询重试通常是帮倒忙 |

**通用规则：**
- 超时必须写成**显式数值**，禁止依赖客户端默认值（默认值往往是没有超时）
- 退避必须加**抖动（jitter）**，否则重试会产生同步风暴
- 只对**幂等**操作重试；非幂等操作必须先有幂等键
- 总重试时间要有墙钟上限（如 30s），超过即转降级或人工

```python
import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential_jitter


def _is_retryable(e: Exception) -> bool:
    """只对『幂等 + 临时性』失败重试。4xx（除 429）是客户端问题，重试毫无意义。"""
    if isinstance(e, httpx.HTTPStatusError):
        return e.response.status_code >= 500 or e.response.status_code == 429
    return isinstance(e, (httpx.TimeoutException, httpx.ConnectError))


@retry(
    retry=retry_if_exception(_is_retryable),
    stop=stop_after_attempt(3),
    wait=wait_exponential_jitter(initial=1, max=10),
    reraise=True,
)
def call_external(url: str, payload: dict) -> dict:
    resp = httpx.post(url, json=payload, timeout=5.0)  # timeout 必须显式写
    resp.raise_for_status()
    return resp.json()
```

> 注：`retry_if_exception` / `wait_exponential_jitter` 属 tenacity 稳定 API，但参数名随版本有变化 `[待核实: pip show tenacity 后查官方文档]`。核心意图不变：**只重试幂等的临时性失败，退避必须带抖动**。

## 三、降级路径设计（每个外部依赖都要有）

| 依赖 | 降级方案 |
|---|---|
| LLM 主模型 | 切备用模型 → 切小模型 → 返回缓存/模板答案 → 转人工 |
| 向量检索 | 降 top_k → 关闭重排 → 不检索直接生成（并标注"未使用知识库"）→ 转人工 |
| 工具 / API | 重试 → 返回"服务不可用"让模型换路径 → 告知用户稍后重试 |
| 记忆存储 | 降级为单轮无记忆模式（并明确告知用户上下文可能丢失） |
| 评测服务 | 跳过评测但打标"未评测"，不得静默跳过 |

**降级的可观测要求**：每次降级必须打一条 warn 日志 + 指标 +1，否则线上降级了你都不知道。

## 四、幂等键设计

对任何**非幂等**操作（创建订单、发消息、扣款、写生产库）必做：

1. 生成幂等键：`idempotency_key = hash(f"{user_id}:{tool_name}:{sorted(params)}:{time_bucket}")`
   - `time_bucket` 用于限定去重窗口（如 5 分钟），避免永久阻断合理重试
2. 执行前先查幂等表：命中则直接返回上次结果，不重复执行
3. 执行成功后写入结果
4. 并发场景用分布式锁或数据库唯一索引兜底

## 五、错误分类矩阵模板（Phase 3 交付物）

| 节点 | 失败场景 | 异常类型 | 分类 | 处理方式 | 降级路径 | 是否告警 |
|---|---|---|---|---|---|---|
| 分类器 | LLM 超时 | Timeout | 可重试 | 重试 2 次 | 路由到"无法归类"→ 转人工 | 是 |
| 分类器 | 输出非法 JSON | ParseError | 可重试 | 带格式提示重试 1 次 | 转人工 | 否（限流内） |
| 检索 | 检索服务 5xx | HTTPError | 可重试 | 重试 2 次 | 不检索直接生成 + 标注 | 是 |
| 工具执行 | 参数缺失 | ValidationError | 需人工 | — | 转人工队列 | 否 |
| 工具执行 | 权限不足 | AuthzError | 终止 | 返回拒绝原因 | — | 是 |
| 循环控制 | 超出 max_steps | BudgetExceeded | 终止 | 返回当前最佳结果 + 未完成说明 | — | 是 |
| 全局 | 超出成本预算 | BudgetExceeded | 终止 | 立即停止所有 LLM 调用 | 返回已有结果 | 是 |

## 六、输入校验（在最外层做，别让脏数据进链路）

- 长度上限（超长输入直接拒，别硬塞进上下文）
- 字符过滤（控制字符、超长重复串）
- 注入检测（见 `eval-harness.md` 的对抗用例）
- 必填字段校验（缺失直接走"需人工"，不要让模型猜）
- 类型与取值域校验（用 Pydantic，在进入 Agent 之前拦住）
