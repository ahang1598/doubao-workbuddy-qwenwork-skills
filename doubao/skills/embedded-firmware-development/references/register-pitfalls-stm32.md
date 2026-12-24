# Register Pitfalls — STM32 UART / I2C / IWDG / 复位 / 低功耗

> **参考手册**:STM32 F0/F3/F4/G0/G4/H7/L4/U5 系列 Reference Manual + Errata(以目标芯片当期手册为准)
> **校对日期**:2026-10-14
> **校对人**:待领域 QA 签字
> **使用约束**:所有位域语义以目标芯片当期手册与勘误为准,本文件仅作首轮核对清单,不替代手册。

## 目录

- [STM32 UART / USART](#stm32-uart--usart)
- [STM32G0 复位状态寄存器](#stm32g0-复位状态寄存器)
- [STM32G4 I2C(HAL)](#stm32g4-i2chal)
- [STM32G0 IWDG(HAL)](#stm32g0-iwdghal)
- [STM32 低功耗 + 外设](#stm32-低功耗--外设)
- [其他 HAL 易错](#其他-hal-易错)

## STM32 UART / USART

| 状态位 | 含义 | 常见误用 |
|---|---|---|
| **TEACK** | 发送器已就绪(Transmitter Enable Acknowledge) | 用在发送端 |
| **REACK** | 接收器已就绪(Receiver Enable Acknowledge) | 用在接收端;不要混用 |
| TC | 传输完成 | 进 STOP 前应等 TC |
| TXE / TXFNF | 发送数据寄存器空 | **不是可清标志**,不能通过 `__HAL_UART_CLEAR_FLAG` 清除 |
| ORE / FE / NE / PE | 接收错误 | 多为接收侧,不作为发送失败的首选观察项 |

**反例**:
- 首帧丢后等待 `REACK` → 应等 `TEACK`。
- 用 `__HAL_UART_CLEAR_FLAG(..., UART_FLAG_TXE)` → 寄存器语义错误。

## STM32G0 复位状态寄存器

- STM32G0 常用:**`RCC->CSR`** 读取复位标志位(IWDGRSTF、SFTRSTF、BORRSTF、PWRRSTF 等)。
- STM32H7 系列使用 `RCC->RSR`,不要跨系列混用。
- 跨复位保存数据:使用 **RTC 备份寄存器 / 保留 RAM(`.noinit`)/ 备份 SRAM**,**禁止使用 `RCC->BDCR`**(BDCR 是备份域控制寄存器,不是通用数据存储)。

## STM32G4 I2C(HAL)

- `HAL_I2C_Mem_Read_IT` / `HAL_I2C_Mem_Write_IT` 的完成回调是 **`HAL_I2C_MemRxCpltCallback`** / **`HAL_I2C_MemTxCpltCallback`**,不是 `HAL_I2C_MasterRxCpltCallback` / `HAL_I2C_MasterTxCpltCallback`。
- `HAL_I2C_Master_Abort_IT(hi2c, DevAddress)` 需要**两个参数**,仅传 `&hi2c1` 原样无法编译。
- 恢复流程不应直接强写 `hi2c1.State = HAL_I2C_STATE_READY`,应等 Abort 完成、停新请求、屏蔽 IRQ、清空旧信号量,再 `HAL_I2C_Init`。
- `TIMEOUTR` 字段位宽与时基由 I2C 内核时钟和预分频决定,不等于简单的 `20000 << 0 = 20 ms`。

## STM32G0 IWDG(HAL)

- `IWDG_InitTypeDef` 字段通常只有 `Prescaler`、`Reload`、`Window`,**没有 `Timeout` 成员**(不同 HAL 版本以头文件为准)。
- IWDG 在 STOP 下是否继续运行取决于 **option byte(IWGEN/IWDG_STOP 位)** 与调试冻结设置,不能笼统说"全系列都继续运行"。

## STM32 低功耗 + 外设

- 进 STOP 前先 **等 TC**,再处理 `HAL_UART_DeInit` / GPIO 转 analog。
- 唤醒后先恢复 **系统时钟(HSE/PLL)**,再 USART `MX_USART2_UART_Init`;STOPWUCK 决定唤醒时钟源。
- 唤醒后首帧丢失:优先核对 BRR、内核时钟源、TX 空闲电平、TEACK;不要在正式帧前发送 `0xFF` 探测字节污染协议。
- 用 `.noinit` RAM 跨复位保存数据需配置链接段与启动代码,不保证所有工程默认可用。

## 其他 HAL 易错

- `HAL_Delay_us` **不是** STM32 HAL 通用 API,不能直接调用;需要用 DWT CYCCNT 或 TIM 自行实现。
- `HAL_UART_IRQHandler` 内已处理 IDLE/错误/完成,若自行先处理 IDLE/错误再调用 `HAL_UART_IRQHandler` 会造成状态机重复处理;选 ReceiveToIdle 或 IRQ 一种路径即可。
- 中断内 `printf` 到 USB CDC 或半主机在 HardFault 现场不可靠;崩溃现场应写 `.noinit` RAM / 备份 SRAM / 预留 Flash,复位后由普通任务输出。
