# Common Misconceptions — CAN / M_CAN 假根因卡片

> **参考手册**:Bosch M_CAN User's Manual Rev X;SoC 对应 Reference Manual(如 STM32H7 FDCAN、Zephyr m_can 后端)
> **校对日期**:2026-10-14
> **校对人**:待领域 QA 签字
> **卡片格式**:"看起来像的根因 → 为什么不是 → 正确检查点"。

## 目录

- [C1:Bus-Off 入口把所有 TX 槽位统一错误回调](#c1bus-off-入口把所有-tx-槽位统一错误回调)
- [C2:用 TXBAR 识别仍 pending 帧](#c2用-txbar-识别仍-pending-帧)
- [C3:成功取消依赖 ET=11 事件](#c3成功取消依赖-et11-事件)

## C1:Bus-Off 入口把所有 TX 槽位统一错误回调

- **为什么不是**:Bus-Off 可能先于某些完成事件处理,直接错误回调会把已成功发出的帧误报为失败。
- **正确做法**:先消费完成事件 → 用 **TXBRP** 识别真正仍待发送的帧 → 发 TXBCR 取消 → 等 TXBCF → 清槽位 → 锁外通知回调。

## C2:用 TXBAR 识别仍 pending 帧

- **为什么不是**:TXBAR 是新增请求位,扫描完成后复位;读到 0 不代表没有 pending 帧。
- **正确做法**:用 **TXBRP** 判断持续 pending 状态;取消请求写 TXBCR,取消完成读 TXBCF,事件内容从消息 RAM 读取(TXEFA 只写索引)。

## C3:成功取消依赖 ET=11 事件

- **为什么不是**:通用 Bosch M_CAN 中 ET=11 为保留 / 实现相关;ET=10 表示"取消请求下仍成功发出"。
- **正确做法**:取消完成以 TXBCF + 自建状态表为准,不等 FIFO ET=11。
