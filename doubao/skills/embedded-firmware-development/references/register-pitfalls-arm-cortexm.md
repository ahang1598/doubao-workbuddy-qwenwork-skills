# Register Pitfalls — ARM Cortex-M Fault 寄存器

> **参考手册**:ARMv7-M Architecture Reference Manual / ARMv8-M Architecture Reference Manual(以目标芯片当期手册与勘误为准)
> **校对日期**:2026-10-14
> **校对人**:待领域 QA 签字
> **使用约束**:所有位编号与语义以目标芯片当期数据手册与勘误为准,本文件仅作首轮核对清单,不替代手册。

## 目录

- [CFSR(Configurable Fault Status Register, 0xE000ED28)](#cfsrconfigurable-fault-status-register-0xe000ed28)
- [HFSR(HardFault Status Register, 0xE000ED2C)](#hfsrhardfault-status-register-0xe000ed2c)
- [MMFSR / UFSR](#mmfsr--ufsr)

## CFSR(Configurable Fault Status Register, 0xE000ED28)

CFSR = UFSR(16-31) | BFSR(8-15) | MMFSR(0-7)。

**BFSR(bits 8-15)**:

| Bit | 位名 | 含义 |
|---|---|---|
| 7 (bit 15) | **BFARVALID** | BFAR 寄存器内容有效 |
| 6 (bit 14) | LSPERR | 懒惰状态保存错误 |
| 5 (bit 13) | STKERR | 入栈错误 |
| 4 (bit 12) | UNSTKERR | 出栈错误 |
| 3 (bit 11) | IMPRECISERR | 不精确总线错误 |
| **2 (bit 10)** | **PRECISERR** | **精确总线错误**(0x00000400) |
| 1 (bit 9) | IBUSERR | 取指总线错误 |

**常见反例**:
- 把 bit 9 当成 BFARVALID、bit 15 当成 PRECISERR → 错位。
- `CFSR = 0x00008200` 的解码:bit 15 BFARVALID = 1、bit 9 IBUSERR = 1、bit 1 DACCVIOL = 1;若现场只给 BusFault,重点看 PRECISERR / IMPRECISERR / BFARVALID 三位。

## HFSR(HardFault Status Register, 0xE000ED2C)

- bit 30 **FORCED**(0x40000000):Fault 被升级为 HardFault,必须进一步读 CFSR 定位真正来源。
- bit 1 VECTTBL:取向量表时错误。

## MMFSR / UFSR

按手册核对 MMARVALID、MSTKERR、DIVBYZERO、UNALIGNED 等位编号,不同系列文档略有差异。
