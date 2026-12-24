---
name: art-3d-production
description: "3D 资产规格与评审资料包：面数预算与拓扑、UV 与贴图密度、单位朝向原点和缩放、LOD 与碰撞代理、PBR 贴图通道与色彩空间、通道打包、烘焙与导出、模型与材质评审维度。当用户要做 3D 模型、PBR 贴图、LOD 或验收 3D 外包交付时使用。"
description_zh: "3D 资产：面数与拓扑、UV 与贴图密度、单位朝向、LOD 与碰撞、PBR 通道与烘焙、评审维度。"
description_en: "3D assets: budgets and topology, UV and texel density, units and axes, LOD and collision, PBR channels and baking, review criteria."
version: 2.0.1
author: 银橙AI
---

# 3D 资产规格

本技能管 3D 侧的**规格与验收**：模型能不能进引擎、贴图对不对、预算够不够。产出物是规格表与评审结论；不涉及绑定与动画制作细节（动画接口见 `art-animation-vfx`），引擎导入设置见 `art-engine-handoff`。

**引擎无关**：面数、UV、贴图密度、PBR 通道这些规格与引擎无关；差异只在导入器的单位、朝向与压缩设置上。

## 使用时机

| 用户请求 | 加载 |
|---|---|
| "面数给多少" / "拓扑怎么走" / "UV 怎么展" | `references/model-spec.md` |
| "单位 / 朝向 / 原点怎么定" / "LOD 做几级" / "碰撞体怎么给" | `references/model-spec.md` |
| "PBR 贴图怎么出" / "通道怎么打包" / "法线反了" | `references/texture-pbr.md` |
| "贴图分辨率给多大" / "材质参数怎么取" / "烘焙怎么交" | `references/texture-pbr.md` |

## 固定工作流程

1. **先算预算**：按目标平台与同屏数量定总面数与总显存（用 `art-engine-handoff` 的预算脚本），再分配到单件资产。
2. **定规格**：面数、LOD、UV 利用率、贴图分辨率与密度、单位与轴向。
3. **出资产**：白模定比例 → 拓扑与 UV → 烘焙 → 材质 → 导出。
4. **评审核对**：按本技能两张表的评审维度逐项打勾，不通过不进引擎。
5. **交接**：交付清单 + 导入设置按 `art-engine-handoff` 执行。

## 硬约束

1. **预算先行**：先给面数与显存数字，再定单件规格；不允许"先做再看跑不跑得动"。
2. **单位与轴向必须写进规格**：单位（1 单位 = 1 米）、上方向（Y-up / Z-up）、前向轴、原点位置、是否应用变换，五项缺一不可。
3. **禁止拿渲染网格当碰撞体**：碰撞与遮挡体单独交付。
4. **色彩空间不能错**：基础色与自发光为 sRGB，其余为线性；交付表逐张标注。
5. **贴图密度全项目统一**：同档 texel density，避免同一场景清晰度割裂。
6. **法线格式写死一种**：OpenGL 或 DirectX，与目标引擎一致。
7. **高模不导出**：高模只用于烘焙，交付只交低模与烘焙贴图。
8. **不承诺"生成即可商用"**：AI 生成的贴图与概念图需人工精修与合规确认。

## References

- `references/model-spec.md` —— 面数预算档位、拓扑与法线、UV 规则、单位朝向原点、LOD 与碰撞代理、命名、评审与事故预防
- `references/texture-pbr.md` —— PBR 通道与色彩空间、通道打包、分辨率与贴图密度、法线格式、材质参数区间、烘焙导出、评审与事故预防
