---
name: photoshop-editing
display_name: Photoshop 修图
display_name_en: Photoshop Editing
description: "用自然语言驱动 Photoshop 完成抠图、调色、滤镜、加文字、改尺寸等修图操作；自学习记住每个用户常用方案并优先采用、教学式讲解专业术语，可秒答快捷键与技巧。触发词：P图、修图、抠图、去背景、调色、磨皮、锐化、加文字、证件照、水印、批量、记住我、怎么弄、Photoshop"
description_zh: "驱动 Photoshop 修图并教学式讲解术语，自学习把成功方案优先采用、越用越聪明越用越顺手"
description_en: "Drive Photoshop for retouching with step-by-step teaching; self-learns which solutions each user really uses and ranks successful ones first"
category: image-editing
version: 1.2.0
author: 胡积领
agent_created: true
---

# Photoshop 修图技能

当用户提出与图片处理相关的需求时，按本技能流程驱动本机 Photoshop 完成操作，并秒答快捷键与技巧。

## 触发场景

用户出现以下意图时触发本技能：

- 抠图、去背景、换背景、透明 PNG
- 调色、提亮、压暗、去黄、变鲜艳、变黑白
- 模糊、磨皮、锐化、加噪点、背景虚化
- 加文字、加水印、改文字内容
- 改尺寸、改画布、裁剪、旋转、翻转
- 证件照换底色、批量加水印、批量改尺寸（高频一键场景）
- 询问快捷键、操作步骤、修图技巧
- 用户表达偏好习惯（"以后导出都放桌面/都用JPG/记住我证件照要红底"）
- 新手想学（"怎么弄""我不懂""教教我""这个术语是什么意思"）→ 教学式讲解+术语解释
- 想让我记住某个更好用的方法（"以后都先用这个办法"）

## 前置依赖

本技能依赖 `photoshop-mcp` 连接器（驱动本机 Adobe Photoshop）。执行任何 P 图操作前，先确认该连接器已连接；未连接时引导用户到连接器管理页启用，详见 @references/setup-guide.md。

## 工作流程

1. **查记忆**：先调 `ps_prefs_get` 读取用户已存偏好（导出格式/目录/证件照底色/水印等），能直接套用就套用。
2. **查最优解**：调 `ps_learn_top("需求归类")` 拿按高频度+成功率排序的方案，优先采用推荐方案（成功方案最先被采用）。
3. 确认 `photoshop-mcp` 连接器已连接；`ps_get_info` 了解当前文档状态。
4. **执行 + 教学**：按最优方案调 `ps_*` 工具逐步操作；新手同步讲解步骤与专业术语，讲过的术语调 `ps_learn_term` 记录。
5. **存记忆**：完成任务后用 `ps_learn_record(需求, 是否成功, 方案)` 上报形成正反馈（成功方案下次排前）；把能体现用户习惯的偏好用 `ps_prefs_set` 记下。
6. 用 `ps_export` 导出成果，把文件路径告诉用户，说明改了什么。
7. **主动推荐**：若存在确定可行的更好方案（更省事/更专业），顺手提出一句（不啰嗦、不强推）。

完整工具清单与参数见 @references/tools-guide.md。

## 降级策略

- 文字图层不可用 → 改用选区填充，或告知用户换正版 Photoshop。
- AI 抠图不可用 → 用 `ps_select_rect` 加 `ps_select_invert` 手动抠图。
- 色彩平衡不可用 → 用 `ps_adjust_hue_saturation` 校正偏色。
- 未连接连接器 → 只做知识库问答（`kb_search`），不执行 P 图。

## 注意事项

- 覆盖保存（`ps_save`）、删除图层、拼合全图等不可逆操作，先向用户确认。
- 每步返回结果如实告知，绝不虚构处理结果。
- 图片路径请用户提供，或基于用户已上传的文件路径处理。
