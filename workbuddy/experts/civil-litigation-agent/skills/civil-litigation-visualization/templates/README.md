# 模板文件目录

本目录存放诉讼可视化技能的图表模板。

## 模板列表

| 文件 | 说明 |
|------|------|
| [chart-templates.md](./chart-templates.md) | 7种图表类型的 Mermaid 模板库（5种 Mermaid + 2种 Markdown 表格），用于会话预览与轨3/兜底路径 |
| [components/README.md](./components/README.md) | **HTML 输出组件库（轨1/轨2）**：C01 表格 / C09 时间轴 / C12 风险矩阵 / C13 流程图 / C15 证据链 / C16 事实-证据映射 / C17 主体关系图，含路由与校验标记 |

> **轨道说明**：HTML 文件输出中，timeline/flow/matrix/data_table 必须使用 `components/` 下的组件（轨1），relation≤5 与 evidence 优先使用组件（轨2），dispute 与复杂分支才用 `chart-templates.md` 的 Mermaid 模板（轨3）。

## 使用说明

模板中 `{...}` 为占位符，使用时替换为实际内容：
- `{标题}` → 图表标题
- `{主体A}` → 实际主体名称
- `{事件1}` → 实际事件描述
- `{证据1}` → 实际证据名称

## 图表类型速查

| 类型 | Mermaid语法 | 适用场景 |
|------|------------|----------|
| 时间轴图 | `timeline` | 事件演进、履约过程 |
| 主体关系图 | `flowchart LR` | 主体关系、交易结构 |
| 证据关联图 | `flowchart TB` | 证据梳理、证明链 |
| 流程图 | `flowchart TD` | 处理程序、审批路径 |
| 争议链路图 | `flowchart LR` | 争议焦点、攻防展示 |
| 攻防矩阵图 | Markdown 表格 | 庭前攻防策略、质证预案 |
| 数据结构化表 | Markdown 表格 | 金额拆解、资金流水、损失构成 |
