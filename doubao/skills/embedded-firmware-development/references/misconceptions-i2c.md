# Common Misconceptions — I2C / 并发 假根因卡片

> **参考手册**:STM32 系列 Reference Manual + Errata;Cortex-M Fault 寄存器以 ARMv7-M / ARMv8-M Architecture Reference Manual 为准
> **校对日期**:2026-10-14
> **校对人**:待领域 QA 签字
> **卡片格式**:"看起来像的根因 → 为什么不是 → 正确检查点"。

## 目录

- [I1:BFAR 指向 I2C1 地址 → NACK / BUSY 就是 BusFault 根因](#i1bfar-指向-i2c1-地址--nack--busy-就是-busfault-根因)
- [I2:共用 `hi2c1` 加互斥锁即可](#i2共用-hi2c1-加互斥锁即可)
- [I3:恢复后直接 `hi2c1.State = HAL_I2C_STATE_READY`](#i3恢复后直接-hi2c1state--hal_i2c_state_ready)

## I1:BFAR 指向 I2C1 地址 → NACK / BUSY 就是 BusFault 根因

- **为什么不是**:BFAR 指示"故障访问的地址",不等于根因;HAL 常对第二次启动返回 `HAL_BUSY`,不等同 CPU BusFault。
- **正确做法**:按 CFSR 位域(PRECISERR / BFARVALID)精确解码、保存 PC/LR/MSP/句柄快照、外设时钟/复位状态;"故障访问地址"与"根因"分开判断。

## I2:共用 `hi2c1` 加互斥锁即可

- **为什么不足**:若锁只覆盖启动、未覆盖回调完成,HAL 内部状态/指针仍可能被下一请求打断;`HAL_I2C_IsDeviceReady` 等辅助函数也操作同一句柄,必须走同一串行化入口。
- **正确做法**:互斥锁覆盖"启动 → 等信号量 → 回调完成 → 释放"的全过程;或改用单一 I2C 服务任务。
- **回调匹配**:`HAL_I2C_Mem_*_IT` 的完成回调是 `HAL_I2C_MemRxCpltCallback` / `HAL_I2C_MemTxCpltCallback`,不是 Master 回调。

## I3:恢复后直接 `hi2c1.State = HAL_I2C_STATE_READY`

- **为什么不是**:绕过了 HAL 初始化结果、未完成的 Abort 和 IRQ 生命周期,可能掩盖未完成的复位或句柄错误。
- **正确做法**:停新请求 → 屏蔽 IRQ → 等 Abort 完成 → 清空旧信号量 → `HAL_I2C_DeInit` + `HAL_I2C_Init` → 总线线电平检查 → 恢复服务。
