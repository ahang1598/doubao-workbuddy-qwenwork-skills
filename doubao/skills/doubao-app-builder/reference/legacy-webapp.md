# 历史本地前端工程维护指引（遗留）

> ⚠️ **本目录是受限遗留能力，不是新需求开发链路。** 只有主 `SKILL.md` 的「历史本地工程维护硬门控」已通过时，才允许读取本文及本目录下的细节文档。

## 二次确认

进入具体操作前，必须再次确认以下任一证据成立：

1. 当前工程根目录有真实的 `spark.json`，`stack` 为 `react-standard-webapp` / `custom-webapp`，且其中的 `app.id` 能对应到用户要求维护的**已存在应用**；或
2. `lark-cli apps +get --app-id <app_id> -q '.data.app.app_type'` 明确返回 `FRONTEND` / `frontend`。

无法确认时停止使用本目录，回到主链路：有 `app_id` 的云端应用优先交给 `app_builder_agent`；没有 `app_id` 时请用户提供应用链接或原工程。

## 允许的操作

- 修改、修复、调试已核验的历史本地前端工程；
- 对同一 `app.id` 执行迭代构建、本地预览、自检和重新发布；
- 本地工程丢失时，先通过 [`app-manage.md`](app-manage.md) 的 `apps +export` 导出已有源码，再恢复维护；
- 处理该历史应用的访问权限、协作者和源码导出。

## 明确禁止

- 禁止新建本地前端工程、初始化本地工程模板，或把任何新增应用需求导向历史本地工程；新增需求统一由 `app_builder_agent` 创建为 `fullstack`；
- 禁止在目标 `app_id`、`spark.json.app.id`、dev server 自描述应用之间不一致时强行 `--no-verify` 发布；
- 禁止把本目录中的本地 dev server、`+deploy`、`spark.json` 流程用于 `app_builder_agent` 沙箱产物。

如果历史工程源码缺失，优先通过 `apps +export` 导出已有源码；无法确认对应已存在应用时，停止使用本目录并回到主链路，不得改用新建本地工程的方式顶替。

## 文档索引

| 文档 | 用途 |
|---|---|
| [`legacy-webapp/webapp-develop.md`](legacy-webapp/webapp-develop.md) | 历史本地工程结构、工作流、编码与本地交付规则 |
| [`legacy-webapp/publish.md`](legacy-webapp/publish.md) | 历史 `spark.json`、构建协议、`+deploy`、发布状态与线上地址规则 |
| [`legacy-webapp/stack/react-standard-webapp.md`](legacy-webapp/stack/react-standard-webapp.md) | 官方 `react-standard-webapp` 模板的目录、组件、门禁与路径前缀约定 |
| [`legacy-webapp/steering/frontend-design.md`](legacy-webapp/steering/frontend-design.md) | 历史工程视觉设计方法 |
| [`legacy-webapp/steering/data-viz.md`](legacy-webapp/steering/data-viz.md) | 历史工程数据看板 / BI / KPI / 报表设计方法 |
| [`legacy-webapp/steering/charts.md`](legacy-webapp/steering/charts.md) | 历史工程图表选型与视觉规则 |
| [`legacy-webapp/steering/hi-fi-design.md`](legacy-webapp/steering/hi-fi-design.md) | 高保真设计参考 |
| [`legacy-webapp/steering/interactive-prototype.md`](legacy-webapp/steering/interactive-prototype.md) | 交互原型参考 |
| [`legacy-webapp/steering/mini-game.md`](legacy-webapp/steering/mini-game.md) | 小游戏类历史工程参考 |
| [`legacy-webapp/steering/slide-deck.md`](legacy-webapp/steering/slide-deck.md) | 幻灯片 / Deck 类历史工程参考 |
| [`legacy-webapp/steering/three-js.md`](legacy-webapp/steering/three-js.md) | Three.js / 3D 类历史工程参考 |
| [`legacy-webapp/steering/visual-report.md`](legacy-webapp/steering/visual-report.md) | 可视化报告类历史工程参考 |
| [`app-manage.md`](app-manage.md) | 所有已发布应用通用的信息查询、权限管理与源码导出 |

## 冲突处理

本目录文档与主 `SKILL.md` 的新策略冲突时，一律以主 `SKILL.md` 为准：**新增应用只走 `app_builder_agent` 且固定 `fullstack`；本目录只服务已核验的历史本地前端工程维护。**
