# 工具与 Function Calling 设计

> 工具是 Agent 改变外部世界的唯一手段。设计得好，Agent 好用又安全；设计得烂，Agent 就是个随机调用 API 的猴子。

## 一、工具设计五原则

1. **一个工具一件事**。多合一工具会让模型困惑，也会让权限无法细分。
2. **工具名即文档**。用 `search_orders` 而不是 `do_query_v2`。动词开头，宾语清晰。
3. **参数最小化**。能推导的别让模型传（如 `user_id` 从会话上下文注入，不让模型填）。
4. **描述写"何时用"，不写"怎么用"**。模型需要判断的是调用时机。
5. **危险工具单独隔离**。删除、转账、发消息、改生产数据 → 单独定义 + 强制 human-in-the-loop。

## 二、工具 JSON Schema 模板

```json
{
  "name": "search_orders",
  "description": "按用户手机号或订单号查询订单列表。仅在用户提供了手机号或订单号时使用；无法获取任一标识时不要调用，改向用户追问。",
  "parameters": {
    "type": "object",
    "properties": {
      "phone": {
        "type": "string",
        "description": "用户手机号，11 位中国大陆号码。与 order_id 二选一。",
        "pattern": "^1[3-9]\\d{9}$"
      },
      "order_id": {
        "type": "string",
        "description": "订单号。与 phone 二选一。"
      },
      "limit": {
        "type": "integer",
        "description": "返回条数，1-20。",
        "minimum": 1,
        "maximum": 20,
        "default": 5
      }
    },
    "required": [],
    "additionalProperties": false
  }
}
```

**Schema 编写要点：**

- 每个参数都要有 `description`，这是模型理解用法的唯一来源
- 能用 `enum` / `pattern` / `minimum` / `maximum` 约束的，全部写上，双重保险
- 必填参数放 `required`；二选一的参数都放可选，在 description 里说明互斥关系
- 一律 `additionalProperties: false`，防止模型自由发挥
- 提供 `default` 值，减少模型需要决策的参数数量

> 各模型平台的 tool/function schema 字段名与结构存在差异（如 `parameters` vs `input_schema`），以所用平台官方文档为准 `[待核实: 查阅对应平台 Function Calling 文档]`。

## 三、权限分级与危险操作

| 级别 | 工具类型 | 执行策略 |
|---|---|---|
| L0 只读 | 查询、检索、计算 | 直接执行 |
| L1 可撤销写 | 创建草稿、写临时文件 | 直接执行 + 审计日志 |
| L2 不可逆写 | 删除、转账、发外部消息、改生产数据 | **human-in-the-loop 二次确认** |
| L3 禁止 | 执行任意 shell、读写凭据、访问内网 | 不提供该工具 |

**L2 工具的实现要求：**

1. 工具本身只生成"待确认动作"（含完整参数预览），不直接执行
2. 由外部确认流程（人工 / 审批服务）确认后才真正执行
3. 确认与执行之间要有幂等键，防止重复提交
4. `risk_level = high` 时，L2 工具需双人确认

## 四、工具调用的实现骨架

> 要点：显式 timeout、结构化失败（不抛异常到上层）、脱敏日志、结果截断。

```python
import httpx
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

log = structlog.get_logger()

MAX_RESULT_CHARS = 4000  # 防止巨型结果撑爆上下文


def _truncate(text: str, limit: int = MAX_RESULT_CHARS) -> str:
    # 截断比报错好：报错会让整个 Agent 链路崩掉
    if len(text) <= limit:
        return text
    return text[:limit] + f"...[truncated {len(text) - limit} chars]"


@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(initial=1, max=10))
def _post_with_retry(url: str, payload: dict, timeout: float = 5.0) -> dict:
    resp = httpx.post(url, json=payload, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def search_orders(phone: str | None = None, order_id: str | None = None, limit: int = 5) -> dict:
    """查询订单。失败时返回结构化错误而非抛异常，保证 Agent 可降级继续。"""
    if not phone and not order_id:
        return {"ok": False, "error": "missing_identifier", "message": "需要提供手机号或订单号"}

    try:
        data = _post_with_retry(
            f"{settings.ORDER_API}/search",
            {"phone": _mask_phone(phone), "order_id": order_id, "limit": limit},
            timeout=5.0,
        )
    except Exception as e:  # 超时 / HTTP 错误 / 解析错误统一收敛
        log.warning("tool_search_orders_failed", extra={"err": type(e).__name__})
        return {"ok": False, "error": "unavailable", "message": "订单服务暂时不可用"}

    orders = data.get("orders", [])
    # 脱敏后再进入日志与上下文，PII 不得原样落到 trace 里
    log.info("tool_search_orders_ok", extra={"count": len(orders)})
    return {"ok": True, "orders": orders, "raw": _truncate(str(orders))}
```

## 五、工具结果处理

| 问题 | 处理 |
|---|---|
| 结果过大撑爆上下文 | 截断 + 保留结构化摘要 + 告知模型"已截断" |
| 结果为空 | 明确返回 `{"ok": True, "results": []}`，不要返回错误（空是合法答案） |
| 工具超时 | 重试 1-2 次后返回 `unavailable`，让模型选择其他路径或告知用户 |
| 参数校验失败 | 返回具体哪个参数不合法 + 正确格式示例，让模型自我修正 |
| 工具被重复调用 | 用幂等键去重；在 prompt 中记录"已尝试过的调用" |

## 六、工具集规模控制

- **单个 Agent 建议 ≤ 10 个工具**。工具越多，选择准确率越低。
- 超过 10 个时：按场景分组，用 Routing 先分到子 Agent，每个子 Agent 只持有相关工具。
- 定期清理：日志中 30 天零调用的工具，直接下掉。
