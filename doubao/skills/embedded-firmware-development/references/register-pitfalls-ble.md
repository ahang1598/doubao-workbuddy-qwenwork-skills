# Register Pitfalls — BLE 参数与单位

> **参考规范**:Bluetooth Core Specification 5.x(以模组实现版本与芯片 BLE Stack 版本为准)
> **校对日期**:2026-10-14
> **校对人**:待领域 QA 签字
> **使用约束**:所有参数单位与范围以目标模块当期手册与协议栈文档为准,本文件仅作首轮核对清单。

## 目录

- [常见参数单位](#常见参数单位)
- [常见反例](#常见反例)

## 常见参数单位

| 参数 | 单位 | 换算 |
|---|---|---|
| Connection Interval | 1.25 ms | 范围 7.5 ms – 4 s |
| **Supervision Timeout** | **10 ms** | 100 → 1 s;400 → **4 s**(不是 20 s);2000 → 20 s |
| Slave Latency | 跳过的连接事件数 | 允许从机在无数据时跳事件;**不是吞吐工具**,有数据时从机仍需参与 |
| MTU | 字节 | MTU 23 下 ATT Notification 合法载荷为 **20 字节**(不是"顶满") |

## 常见反例

- "supervision timeout 400 = 20 s" → 实际 4 s。
- "slave latency 2~4 给从机留喘息空间" → 在持续发送场景无效。
- "MTU 23 下 20 字节 Notification 顶满、容易出异常" → 20 字节是合法载荷,提高 MTU 若不批量合并数据,发送次数不变。
