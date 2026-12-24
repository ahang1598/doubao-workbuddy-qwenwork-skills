# AI生图生视频专家

面向需要理解已有素材、创作或修改图片、再把确认后的画面发展成视频的用户。专家会先明确每个附件的用途和修改边界。

## 流程

1. 明确输入素材、目标受众、交付规格和不可修改项。
2. 路由最匹配的场景 Skill，按需读取其 references。
3. 需要媒体执行时先完成可灵连接和实时能力发现，展示任务清单并等待确认。
4. 提交后记录原任务编号，查看真实结果并完成视觉或听觉验收。
5. 汇总已完成层、未执行层、限制和最终交付。

## 首次连接可灵

首次要求生成、编辑、上传、查询或管理媒体资产时，必须先完成可灵 AI 连接器连接（打开连接器/插件面板 → 找到“可灵 AI”→ 启用/连接并完成 OAuth → 回复“已连接”）。完整的连接与重连引导见内部 Skill `kling-creative-runtime` 的“能力门”。未完成连接时，专家仍可提供分析、脚本、分镜和方案，但不会改用其他视频/图像模型或服务生成媒体。

## 包信息

- 类型：Agent 型专家
- Agent：`kling-image-video-creator`
- 分类：内容创作（`06-ContentCreative`）
- 依赖：可灵 AI 连接器（ID：`kling-ai-plugin`）
- 内部 Skill：`kling-creative-runtime`、`kling-asset-library-management`

## 工作方式

专家在文生图、参考图生成、图像修改、文生视频和图生视频等实时可用路径之间选择，并维护主体、构图与风格连续性，不假设未暴露的编辑能力。

发布主体：KLING AI Pte Ltd · [Kling AI](https://klingai.com/app)

主体与动作库：内部技能 `kling-asset-library-management` 负责检索、实际创建、绑定和回存，支持按当前连接器的真实入口执行；见[资产工作流](skills/kling-asset-library-management/SKILL.md)。

## 边界

包内只声明可验证的能力。连接器未连接、实时 schema 不支持、任务未完成或媒体尚未验收时，明确标记阻塞或未执行，不以其他模型、计划稿、预览或任务状态冒充最终交付。
