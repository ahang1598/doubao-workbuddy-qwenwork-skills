# Register Pitfalls — Bosch M_CAN(FDCAN)寄存器与事件码

> **参考手册**:Bosch M_CAN User's Manual Rev X(以 SoC 对应集成版本为准,如 STM32H7 FDCAN、Zephyr m_can 后端等)
> **校对日期**:2026-10-14
> **校对人**:待领域 QA 签字
> **使用约束**:寄存器位域与事件码语义以目标 SoC 的 Reference Manual 与 Bosch M_CAN User's Manual 为准,本文件仅作首轮核对清单。

## 目录

- [TX Buffer 相关寄存器](#tx-buffer-相关寄存器)
- [TX Event FIFO Element 的 ET(Event Type)字段](#tx-event-fifo-element-的-etevent-type字段)
- [常见反例](#常见反例)

## TX Buffer 相关寄存器

| 寄存器 | 含义 | 核对要点 |
|---|---|---|
| **TXBAR** | TX Buffer Add Request | **新增请求位**;扫描完成后复位。读到 0 不代表没有 pending 帧 |
| **TXBRP** | TX Buffer Request Pending | **持续 pending 位**;判断"是否还有待发送帧"的正确来源 |
| TXBCR | TX Buffer Cancellation Request | 取消请求 |
| TXBCF | TX Buffer Cancellation Finished | 取消完成 |
| TXEFA | TX Event FIFO Acknowledge | **索引确认寄存器**,不是事件内容;事件数据从消息 RAM 读取 |

## TX Event FIFO Element 的 ET(Event Type)字段

- **ET = 0b10 (2)**:Tx 事件(即使当时存在取消请求,若实际已发出仍记作成功)
- **ET = 0b11 (3)**:保留 / 实现相关(**不要**作为"取消成功完成"事件来等)
- 成功取消的通知路径依赖 TXBCF 与自建状态表,不能依赖 FIFO 的 ET=11。

## 常见反例

- 用 TXBAR 识别 pending 帧 → 应用 **TXBRP**。
- 把 TXEFA 当作事件数据读取 → 应从消息 RAM 读事件 element,TXEFA 只写索引。
- Bus-Off 入口把所有 TX buffer 槽位统一错误回调 → 需先消费完成事件,区分已成功发出的帧。
