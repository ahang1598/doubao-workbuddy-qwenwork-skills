# 端到端流程索引

版本 1.7.4。本文件只标示阶段、分支与规则入口，不维护命令、依赖清单或规则副本。Agent 维护职责与任务分流；详细操作由表中对应技能维护。

| 阶段 | 输入与推进方向 | 规则入口 |
|---|---|---|
| 0 能力探测 | 用户需求 → 相关能力清单 → 可继续的路径；缺少必需能力时进入规则 I 的选择分支 | [打印技能的准备与规则 I](skills/creality-printing/SKILL.md) |
| 0.5 先搜后建（可选） | 用户描述的模型 → 询问先搜现成还是直接设计 → 要搜则检索并多给候选（名称/图片/来源/许可）→ 选中后给出官方详情页链接、由用户在官方平台获取文件（完整交付）→ 复核几何通过后按阶段 4 验收；直接设计、无合适结果或用户不搜则进入阶段 1 | [模型检索技能](skills/model-search/SKILL.md) |
| 1 设计约定 | 用途、尺寸、公差、装配、材料和假设 → 参数表 / JSON；需要经验数值或出处时按需查询设计规则库 | [Agent 默认与设计约定](agents/creality-3d-modeling.md)、[设计规则库](skills/design-rules/SKILL.md) |
| 2 建模 | 约定与可用工具 → 模型与源码 | [建模技能的规则 A、C](skills/sdf-modeling/SKILL.md) |
| 3 校验 | 最终模型 → 校验报告；几何失败返回阶段 2，按验证门槛控制修复次数 | [建模技能的规则 B、验证门槛](skills/sdf-modeling/SKILL.md) |
| 4 候选预览与用户验收 | 几何通过的模型 → 预览与候选文件；需修改返回阶段 1，接受后进入阶段 5 | [建模技能的规则 D、F](skills/sdf-modeling/SKILL.md) |
| 5 基础交付 | 用户已接受模型 → 格式选择与基础交付包 | [建模技能的规则 F](skills/sdf-modeling/SKILL.md) |
| 6 可选上色 | 基础交付完成 → 是否上色及配色选择；不需要则直接跳到阶段 8，外部成品只要求上色也从这里进入 | [建模技能的规则 H](skills/sdf-modeling/SKILL.md) |
| 7 上色增量交付 | 上色后的模型与报告 → 彩色 3MF、预览与增量包 | [建模技能的上色脚本与产物](skills/sdf-modeling/SKILL.md) |
| 8 主动询问切片 | 模型交付/上色完成后 → 主动询问是否切片或打开 Creality Print → 用户要切片则二选一切片路径（A. Creality Print GUI / B. OrcaSlicer CLI）→ 选 B 且未装时按规则 I 询问是否代装 → 已切片输出或待办步骤 | [打印技能的规则 E、I](skills/creality-printing/SKILL.md) |
| 9 按需设备联动 | 已核对的切片输出与用户授权 → 上传、启动或监控 | [打印技能的规则 G](skills/creality-printing/SKILL.md) |

## 主线与分支一览

阶段按编号推进，下列分支决定跳转，具体条件与操作读表中对应规则入口，不在此复制：

- **入口分叉（0 → 0.5 → 1）**：能力探测先行；用户描述模型后先问“先搜现成还是直接设计”。要搜走 0.5，取件并复核通过后进入阶段 4 验收；不搜、无合适结果或用户跳过则进入阶段 1 设计约定。
- **设计约定内的两条旁路**：需要经验数值/出处时查设计规则库（规则 J，候选值）；需要工具/资源选型时查生态资源索引（备查，未验证）。两者都不改变主线，用户约束优先。
- **校验回路（3 → 2）**：几何失败返回建模，修复次数受验证门槛约束，不无限重试。
- **验收回路（4 → 1）**：用户要求修改则返回设计约定；接受后进入基础交付。
- **上色分叉（5 → 6 → 7 或 8）**：基础交付后询问上色；不上色直接到阶段 8，上色则走阶段 7 增量交付后到阶段 8。外部成品只要求上色的入口也在规则 H。
- **切片分叉（8）**：主动询问，A 走 Creality Print GUI，B 走 OrcaSlicer CLI；选 B 但缺软件时按规则 I 询问是否代装，拒绝则保持待办，不阻塞前面已完成的交付。
- **设备联动闸门（9）**：仅在切片输出已核对且用户明确授权后执行；上传与启动分开，未经授权不连接硬件。

## 规则归属

| 标识 | 唯一维护位置 |
|---|---|
| A 工具类别与降级条件 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| B SDF 直检与几何门槛 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| C 结构选型与支撑预警 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| D 每轮预览 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| E 切片主动询问与路径二选一 | [creality-printing](skills/creality-printing/SKILL.md) |
| F 用户验收、格式与基础交付 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| G 设备核验与授权操作 | [creality-printing](skills/creality-printing/SKILL.md) |
| H 上色与增量交付 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| I 能力缺口与安装选择 | [creality-printing](skills/creality-printing/SKILL.md) |
| J 设计规则库（候选经验值，非验收标准） | [design-rules](skills/design-rules/SKILL.md) |
| K 先搜后建、候选呈现与合规取件 | [model-search](skills/model-search/SKILL.md) |

规则引用应链接维护位置，不复制正文。公式、API 与设备历史观测分别放在技能引用的参考文件中，不替代当前环境的实际验证。
