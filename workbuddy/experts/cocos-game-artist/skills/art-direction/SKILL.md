---
name: art-direction
description: "美术方向与评审资料包：单图与批量评审标准、风格锚点与色彩板、资产清单与优先级、外包 Brief 与验收、Markdown 交付规范与 PPT 输出模块。当用户要求评审美术资源、定美术风格、盘点资产清单、写外包需求或验收外包交付时使用。"
description_zh: "美术方向与评审：评审标准、风格锚点与色彩、资产清单、外包 Brief 与验收、交付与 PPT。"
description_en: "Art direction and review: review standards, style anchors and palette, asset inventory, outsourcing brief and acceptance, delivery rules and PPT module."
version: 2.0.1
author: 银橙AI
---

# 美术方向与评审

本技能承载「定调 + 评审 + 盘点 + 外包」四件事，产出物都是**文档**（风格提案、评审报告、资产清单、外包 Brief）。要生成图，去 `art-2d-production`；要动画、特效、3D 或引擎导入规格，去对应技能。

**引擎无关**：本技能的所有标准与任何引擎无关，引擎差异只出现在 `art-engine-handoff` 的导入设置与预算表里。

## 使用时机

| 用户请求 | 加载 |
|---|---|
| 评审单张图 / 一批资源 / 外包交付 | `references/review.md` |
| 定风格、风格不统一、要色彩板与明度阶梯 | `references/style-control.md` |
| "需要哪些资源" / "还差什么" / "排优先级" | `references/asset-inventory.md` |
| 写外包需求、估产能与报价、做交付验收 | `references/outsourcing.md` |
| **交付美术文档（默认形态）** | `references/deliverables.md` |
| **用户确认要 PPT 之后** | `references/ppt-module.md` + `scripts/build_art_ppt.py` |

## 固定工作流程

**先定调，再评审，再盘点，最后才是产出。**

- 风格锚点未确认时，评审结论只能落在"是否偏离锚点"上，不得凭空给新风格；
- 评审必须给可执行改法，不给"感觉不好看"；
- 盘点只按**玩法依赖**排优先级，不按"好不好看"排；
- 外包 Brief 必须写明验收标准，否则验收时会出现"我觉得没画完 / 我觉得画完了"。

## 可执行校验器

| 文件 | 用途 |
|---|---|
| `scripts/build_art_ppt.py` | 美术文档 JSON → 带原生图表与真实色板的 `.pptx`（确认后才跑）。依赖 `python-pptx>=0.6.21`；退出码 1 参数错（含数据文件路径不存在）/ 2 读文件或写盘失败（JSON 非法、IO 错）/ 3 数据校验未通过 |
| `scripts/ppt_kit.py` | 与同族专家共用、由 `sync_ppt_kit.py` 同步的公共底座（**勿单独修改副本**） |
| `templates/art-data.example.json` | PPT 数据契约示例（示例内容，非真实项目） |

> 资源后处理与规格校验脚本在 `art-2d-production/scripts/art_asset_tools.py`，本技能不重复放一份。

## 硬约束

1. **版权红线**：不生成、不模仿受版权保护的角色与 IP；不指定模仿在世艺术家的个人风格。
2. **评审三问**：每条问题必须回答"哪里不对、为什么是问题、改成什么样"，答不全不算问题。
3. **不改已确认设计**：已确认的风格锚点、色号、比例不得擅自回退，改动限定在用户指定范围内。
4. **优先级口径固定**：P0 = 缺了玩法无法验收；P1 = 体验明显下降；P2 = 锦上添花。每个 P0 必须写"阻塞什么"。
5. **默认交付 Markdown 文档；PPT 必须经用户确认后才生成**，顺序不可颠倒，询问只做一次。
6. **外包 Brief 必须有验收标准**：尺寸、格式、透明底、命名、交付份数、修改轮次，缺一项都不算完整 Brief。

## References

- `references/review.md` —— 单图六维评审表、缩略图测试、结论分档、批量评审、常见"不舒服"根因表
- `references/style-control.md` —— 风格锚点模板、色彩板与明度阶梯、三道一致性检查、迭代收敛机制、参考图用法
- `references/asset-inventory.md` —— 十类资产、四段式命名规范、资源规格表、缺口清单、产出批次
- `references/outsourcing.md` —— 外包 Brief 模板、产能与报价估算、验收清单、修改轮次与版权条款要点
- `references/deliverables.md` —— 交付物规范：Markdown 命名与存放、对话里回什么、询问话术
- `references/ppt-module.md` —— PPT 输出模块（**确认后启用**）：页结构、图表选型、数据契约
