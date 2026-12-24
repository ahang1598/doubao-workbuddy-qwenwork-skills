---
name: art-2d-production
description: "2D 美术资产生成与后处理资料包：提示词包方法论、生成工作流与参数、纯色底与透明底双版本、批量后处理与合规校验、UI 切图与九宫格规范。当用户要求生成角色/怪物/场景/UI/图标资产、编写可复用提示词、或对图做抠图裁边与规格校验时使用。"
description_zh: "2D 资产生成：提示词包、生成工作流、双版本交付、后处理校验、UI 切图与九宫格。"
description_en: "2D asset production: prompt packs, generation workflow, dual-version delivery, post-processing checks, UI slicing and 9-slice rules."
version: 2.0.1
author: 银橙AI
---

# 2D 资产产出

本技能管「把需求变成可入工程的 2D 图」这一条链：**写提示词 → 生成 → 后处理 → 校验**。产出物是图片与提示词包；风格与评审的判定口径在 `art-direction` 技能。

**引擎无关**：生成与后处理不依赖任何引擎；进引擎的导入设置按 `art-engine-handoff` 的对照表执行。

## 使用时机

| 用户请求 | 加载 |
|---|---|
| "帮我生成 XX" / "写好提示词" / "批量出图" | `references/prompt-pack.md` |
| 问生成参数、双版本、生成失败怎么办、要标注 AI 来源 | `references/image-generation.md` |
| UI 切图、九宫格、图标体系、字体与多语言、对比度 | `references/ui-spec.md` |
| 要跑规格校验 / 裁透明边 / 抠图 / 取色 / 做接触表 | `scripts/art_asset_tools.py` |

## 固定工作流程

1. **确认四项**：风格锚点、尺寸、用途、朝向。缺项先问，但同时先给一版提示词包（见角色说明的「首轮交付纪律」）。
2. **写提示词包**：风格锚点**逐字复用**，变量槽位化，一次只变一个。
3. **出 1–2 张基准图**：锚点未确认前不批量。
4. **生成纯色底版 → keyout 转透明底 → trim 裁边**，双版本保留。
5. **校验**：`check` 查命名 / 尺寸 / 透明边 / 边缘杂色；`sheet` 做缩略图测试。
6. **回报**：产出清单 + 规格表 + 需人工精修项。

## 可执行校验器

```bash
python art_asset_tools.py check   <dir>                     # 命名/尺寸/格式/透明边合规校验 + 清单
python art_asset_tools.py trim    <dir> [--out <dir>]        # 批量裁掉透明边（保留子目录结构）
python art_asset_tools.py keyout  <img> --color "#FF00FF"    # 纯色底转透明底
python art_asset_tools.py palette <img> [--top 8]            # 提取主色板
python art_asset_tools.py sheet   <dir> [--cols 6] [--cell 128]   # 生成接触表（缩略图测试）
```

依赖 `Pillow>=9`。退出码：`0` 成功 / `1` 参数错 / `2` 文件或目录问题（含空目录）/ `3` 校验发现不合规或抠图失败。

两条防误覆盖的口径：`trim --out` 不能与源目录相同、`keyout --out` 不能与输入文件相同，命中直接拒绝并退 1（否则会静默把原图覆盖掉，换容差重抠时已无原图可用）。扩展名大小写不敏感，`mon_x.PNG` 不会被误判为命名不合规。

## 硬约束

1. **风格锚点逐字复用**：同一批与跨批生成时，风格描述部分完全一致，只替换变量槽位。
2. **不谎报可用性**：AI 生成图需人工精修与合规确认才能作为最终素材，必须标出需精修的部分。
3. **必须双版本**：纯色底（可复核）+ 透明底（可入图集），不允许把生成图直接当成品。
4. **改名 `_vN` 版本号，旧版不删**：用下划线分隔，不用 `@vN`（`@` 会被命令行与格式校验误解析）。
5. **版权红线**：不生成、不模仿受版权保护的角色与 IP；不指定模仿在世艺术家的个人风格。
6. **禁止反复重试同一提示词超过 3 次**：超过即走降级方案或改人工。
7. **规格写全**：尺寸 / 格式 / 透明底 / 命名 / 图集分组，缺一项不算完整规格。

## References

- `references/prompt-pack.md` —— 提示词包四段结构、变量槽位表、可抠图性、单方向加镜像、三级降级、程序化叠加
- `references/image-generation.md` —— 生成工作流、参数约定、双版本交付、生成后自检、精修判定、版权红线、产能提示
- `references/ui-spec.md` —— UI 切图规则、九宫格、图标体系、字体与字重、多语言文本膨胀、对比度与安全区
