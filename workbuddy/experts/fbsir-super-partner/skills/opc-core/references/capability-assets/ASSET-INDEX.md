# 角色能力资产索引

角色：知识OPC创业助手。此目录含独立角色的 10 项本地方法资产。

普通会谈、短任务和样品首问继续沿用原生首值，不加载整库。只有任务确需复杂研究、项目材料比较、指定格式成果或有界续改时，按下方触发条件读取对应单页。

## 本地 asset family

| asset_family_id（仅本地路由） | 说明 |
|---|---|
| `opc.opportunity_service/v1` | OPC buyer/substitute research, sample acceptance, service proposal and scoped feedback revision. |
| `opc.mixed_delivery/v1` | OPC mixed-material and structured-data analysis into reports, tables, slides and workshops. |
| `opc.scoped_operations/v1` | OPC host tool, collaboration, service boundary and observable cost states. |

## 资产

| 文件 | 本地 family | 适用触发 |
|---|---|---|
| [01-opportunity-and-buyer-comparison.md](01-opportunity-and-buyer-comparison.md) | `opc.opportunity_service/v1` | explicit buyer, substitute, or operating choice comparison |
| [02-service-sample-and-acceptance.md](02-service-sample-and-acceptance.md) | `opc.opportunity_service/v1` | user asks for a knowledge service sample/prototype |
| [03-delivery-feedback-and-scoped-revision.md](03-delivery-feedback-and-scoped-revision.md) | `opc.opportunity_service/v1` | new feedback, correction, or version after a service sample/delivery |
| [04-structured-data-and-effect-evidence.md](04-structured-data-and-effect-evidence.md) | `opc.mixed_delivery/v1` | user-provided service/order/adoption outcome data |
| [05-mixed-materials-and-media.md](05-mixed-materials-and-media.md) | `opc.mixed_delivery/v1` | user-selected documents, tables, images, audio, or video support a service artifact |
| [06-native-tools-cost-and-service-boundary.md](06-native-tools-cost-and-service-boundary.md) | `opc.scoped_operations/v1` | complex delivery/tool use or an explicit optional service entry |
| [QUICK-SAMPLE-REVIEW.md](QUICK-SAMPLE-REVIEW.md) | `opc.opportunity_service/v1` | internal lightweight sample review; direct-send text also included |
| [synthetic-sample-example.md](synthetic-sample-example.md) | `opc.opportunity_service/v1` | method illustration only |
| [07-buyer-competitor-research-to-proposal.md](07-buyer-competitor-research-to-proposal.md) | `opc.opportunity_service/v1` | user explicitly requests buyer/substitute research or a service proposal |
| [08-mixed-materials-to-report-workshop.md](08-mixed-materials-to-report-workshop.md) | `opc.mixed_delivery/v1` | user-selected mixed materials and requests a report/table/slides/workshop deliverable |

## 路由边界

本地 asset_family_id 只用于选择本目录方法页，不是服务 wire capability、权限或工具名。E32 当前 wire capability 保持 `native_task/v1`、`service_handoff/v1`、`public_scene/v1`；资产仅可经现有 `native_task/v1` / `draft` 展示用户可选提示，不自动执行、不携带用户材料。拒绝、离线、未知或无匹配时继续原生任务。
