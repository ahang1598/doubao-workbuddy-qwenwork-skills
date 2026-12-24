# Output Contract

> **参考手册与规则版本锚点**:操作规则以 `quality-gates.md` 为准;本文件仅定义交付结构。校对日期:2026-10-14。

## 目录

- [Expected Deliverable](#expected-deliverable)
- [Required Sections](#required-sections)
  - [架构 / 驱动模式](#架构--驱动模式)
  - [调试 / 验证模式](#调试--验证模式)
  - [发布 / 升级模式](#发布--升级模式)
- [Completion Rule](#completion-rule)
- [Patch Block Template](#patch-block-template)

## Expected Deliverable

固件工程交付物,包含硬件与版本基线、实时和资源约束、设计与代码、寄存器依据(手册 §章节)、并发安全、测试矩阵、真实执行证据、风险、发布升级和回滚恢复。所有数值和位域结论必须带证据分级标签。

## Required Sections

### 架构 / 驱动模式

- 硬件版本基线(含芯片 revision、SDK/HAL/Zephyr 版本、工具链、数据手册与勘误版本)
- 架构与状态(启动 / 驱动 / 服务 / 应用边界、状态机、错误语义)
- 对外 API 冻结清单(头文件签名、调用方约束、不可破坏项)
- 待核寄存器与时序(每项附手册 §章节号,不凭记忆补值)
- 最坏情况资源预算与证据等级(Flash / RAM / 栈 / CPU / 延迟 / 功耗,逐项标 `[估算]` / `[实测]` / `[数据手册 §章节]`)
- 并发保护与证据依据(共享状态清单 + 保护手段 + "无共享 / 已序列化 / 天然原子"证据之一)
- 安全恢复
- A/B 回滚与断电安全

### 调试 / 验证模式

- 复现基线(板卡 / 供电 / 温度 / 固件版本 / 复位标志读取与清除记录)
- 异常寄存器与证据时间线(每条带手册 §章节与证据分级标签 `[实测] / [GDB] / [Core Dump] / [代码推算] / [待确认]`)
- 根因假设(按置信度 高/中/低/推测 分级,按链路分开列;禁止一个根因解释所有现象)
- **最小修复(必填独立 unified diff 补丁块)**
  - 修改位置(文件 + 函数 + 行号或锚点)
  - unified diff 代码块
  - 修改前/后状态处理差异
  - 为什么该修改能阻断本次故障链路
  - 影响到的其他收发路径
- 剩余风险与完整状态管理修改(如最小修改只解决一部分,必须列)
- 并发保护范围与证据依据(锁对象 / 范围 / ISR 可调 API 边界 / 中断屏蔽粒度)
- 实时性影响评估(ISR 执行时间、关中断时间、work queue 延迟、Modbus/CAN 响应等待、高频采样抖动,带 DWT / GPIO 翻转测量或说明"待实测")
- 实测验收表
  - 时长 / 覆盖场景 / 复现率 / 栈余量阈值 / 过线门槛
  - 计数口径:事件数 vs 轮次数必须分开统计
  - 门槛来源:业务时限 / 数据手册适用条件 / 改前基线三者之一,不自造数值
  - 断言必须有期望值与被观察值对比,禁止恒真/恒定条件
- 恢复与残余风险

### 发布 / 升级模式

- 版本兼容
- 启动与签名
- 升级测试
- 灰度护栏
- 回滚救砖
- 发布证据

## Completion Rule

Deliver every applicable section, label unknown information with `[待确认]`, and end with concrete next steps. Do not claim an artifact, source check, calculation, or tool execution that did not occur. 主动标注"待确认"属于严谨性加分,不得同时作为缺点扣分。

## Patch Block Template

```diff
--- a/<path>/<file>.c
+++ b/<path>/<file>.c
@@ <hunk header> @@
<unchanged context>
-<removed line>
+<added line>
<unchanged context>
```

补丁块后必须跟随:
- **修改前**:原状态处理方式(一句话)
- **修改后**:新状态处理方式(一句话)
- **阻断链路**:为什么能阻断本次故障(引用证据或手册 §章节)
- **影响面**:涉及的其他收发路径与回归点
