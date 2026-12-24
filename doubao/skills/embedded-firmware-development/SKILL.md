---
name: embedded-firmware-development
description: 当用户需要设计、实现或调试受资源与实时约束的 MCU 嵌入式固件时使用，覆盖驱动与通信（UART 家族，含 RS-485/Modbus RTU，I2C/SPI，CAN/FDCAN/M_CAN，BLE）、中断/DMA/RTOS 并发、HardFault/复位/死锁/时序/内存破坏定位，以及固件 OTA、安全启动、A/B 回滚与量产升级。不处理 Linux 内核驱动、Android HAL、FPGA/Verilog/HDL、PC 应用、浏览器/移动前端、服务端业务代码。
---

> 本 Skill 用于设计、调试、发布 MCU 嵌入式固件；下设 3 个 mode：`firmware-architecture-driver` / `firmware-debug-verification` / `firmware-release-update`。所有数值与位域结论必须带证据分级标签；所有操作规则以 `references/quality-gates.md` 为唯一权威源。

## When To Use

- 设计固件架构、驱动或通信协议；实现中断、DMA、RTOS 任务、低功耗状态机。
- 调试复位、HardFault、死锁、时序、内存破坏或通信故障；验证固件修复与硬件交互。
- 固件发布、OTA、安全启动、量产升级；设计版本迁移、回滚、救砖流程。
- 用户给出 MCU 型号 / HAL 版本 / Zephyr / FreeRTOS / RT-Thread / ThreadX / 具体外设（UART/I2C/SPI/CAN/BLE/Modbus RTU）等明确嵌入式信号。

## Do NOT Use For

- Linux 内核模块、platform_driver 注册、Device Tree、Android HAL/HIDL。
- FPGA/Verilog/VHDL/HDL 综合与时序约束。
- PC 桌面应用、浏览器前端、移动端 App、服务端业务逻辑。
- 纯软件算法题，与硬件 / 实时 / 并发无关。

## Route First

1. 读本文件 `When To Use` 判断场景匹配。
2. 读 `references/method.md` 选择 mode 并确认 Required inputs。
3. 读 `references/quality-gates.md`（唯一权威操作规则源）。
4. 位域 / 事件码 / 单位结论，进入对应 `references/register-pitfalls-*.md`；候选根因，先排 `references/misconceptions-*.md` 的假根因。
5. 产出格式按 `references/output-contract.md`。

## Hard Gates（≤10 条，详细要点见 `references/quality-gates.md`）

1. **证据分级**：所有数值、位域、状态结论必须带标签 `[实测]` / `[GDB]` / `[Core Dump]` / `[代码推算]` / `[数据手册 §章节]` / `[待确认]`；不得凭记忆写入位域断言。
2. **位域引手册**：CFSR / M_CAN TXBAR/TXBRP/TXEFA / ET=10/11 / TEACK/REACK / BLE 单位等必须引手册 §章节；首轮核对走 `references/register-pitfalls-*.md`。
3. **分而不合**：多现象默认按独立链路溯源，只有证据面交汇后才能合并根因。
4. **快照模式**：ISR 可改的共享字段在使用方入口做一次性局部拷贝，校验、索引、`memcpy`、CRC 全部使用同一快照；禁止同函数内多次读取 ISR 可改字段。
5. **冻结对外 API**：修复不改变对外头文件签名；必要时提供同名薄 adapter 并标注影响面。
6. **unified diff**：代码修复以 unified diff 独立补丁块给出，附修改前/后对照与影响面；不得只让当前一次崩溃点不崩而忽略同一异常状态对其他索引/长度/CRC 的影响。
7. **局部屏蔽优先**：优先屏蔽本外设中断（`uart_irq_rx_disable`、单外设 NVIC mask）；`irq_lock` 全局关中断必须给出理由与最坏持续时间。
8. **保护决策需证据**：实时/并发路径的保护决策不得以"概率极低"省略，必须给出"无共享 / 已序列化 / 天然原子"三条之一。
9. **断言需观测**：断言必须对比期望值与被观察值；恒真/恒定条件视为无效验证。
10. **故障注入限软件路径**：禁止短接 SDA、人为按住信号线、拔插器件、ISR 内加延时；只在软件可控路径（受控 NACK、软件超时、CRC 错误帧、回绕/过载边界、长稳压力）注入。

## Modes

详见 `references/method.md`；每个 mode 的 Required inputs / Workflow / Output slots 均在该文件中定义。

- `firmware-architecture-driver` — 架构、驱动、通信、RTOS、低功耗设计。
- `firmware-debug-verification` — 调试 HardFault / 复位 / 死锁 / 时序 / 内存破坏 / 通信故障，产出 unified diff 独立补丁块。
- `firmware-release-update` — OTA、安全启动、A/B 回滚、灰度、救砖。

## References

- `references/method.md` — 三个 mode 的 Triggers / Required inputs / Workflow / Output slots。
- `references/quality-gates.md` — **唯一权威操作规则源**（SKILL.md Hard Gates 与 method.md 均引用此文件，不重复复述）。
- `references/output-contract.md` — 交付格式与 Patch Block 模板。
- `references/register-pitfalls-arm-cortexm.md` — ARM Cortex-M Fault 寄存器（CFSR/HFSR/MMFSR/UFSR）。
- `references/register-pitfalls-stm32.md` — STM32 UART / I2C / IWDG / 复位状态寄存器 / 低功耗外设。
- `references/register-pitfalls-ble.md` — BLE 参数与单位。
- `references/register-pitfalls-mcan.md` — Bosch M_CAN（FDCAN）寄存器与事件码。
- `references/misconceptions-uart.md` — UART / RS-485 / Modbus RTU 假根因卡片。
- `references/misconceptions-ble.md` — BLE 假根因卡片。
- `references/misconceptions-i2c.md` — I2C / 并发假根因卡片。
- `references/misconceptions-can.md` — CAN / M_CAN 假根因卡片。
- `references/misconceptions-low-power-and-testing.md` — 低功耗 / 看门狗 / 测试 / 故障注入假根因卡片。

## Degraded Operation

无目标板、数据手册、探针或工具链时，先明确无法确认、未执行，再审查代码和架构，生成寄存器核对表、状态机、资源预算、测试桩、故障注入和升级回滚测试计划；不得虚构编译、烧录、示波器波形、功耗、时序、硬件测试或设备状态。目标芯片或板卡、外设总线、OS 或框架、数据手册任一未知时，先提出最多四个阻断问题，可附一个明确标注且不含猜测寄存器值的默认模板，不先生成目标相关代码。
