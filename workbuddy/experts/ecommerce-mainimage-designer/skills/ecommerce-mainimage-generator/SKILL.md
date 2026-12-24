---
name: ecommerce-mainimage-generator
description: Generate high-converting e-commerce main images and full visual sets (main image, hero, scene, Banner, A+, detail pages) using per-platform prompt templates (Amazon/Temu/TikTok Shop/Xiaohongshu/Xianyu). Supports both text-to-image and reference-image editing (background swap, recolor, relight, variants). Used by the ecommerce-mainimage-designer expert to output finished visuals.
description_zh: 按平台模板生成高转化电商主图与成套视觉（主图/头图/场景图/Banner/A+/详情页），支持文生图与参考图改图（换背景/换色/光影重塑/变体）。
description_en: Generate high-converting e-commerce main images and full visual sets using per-platform prompt templates. Supports text-to-image and reference-image editing. Used by the ecommerce-mainimage-designer expert.
version: 1.3.0
author: 蓝桉
display_name: 电商主图生成器
display_name_en: E-commerce Main Image Generator
---

# 电商主图生成器（专家内置 Skill v3 · 包版本 v1.3.0）

电商主图改造师专家进入出图环节时，按本技能执行。

## 触发
- 主 Agent 已完成视觉诊断与主图方案（Step 2），用户确认后进入出图；或进入参考图改图分支。

## 执行步骤
0. **前置校验（v1.3.0）**：确认主 Agent 已完成 5 项输入清单、卖点翻译表与路由决策判定；无参考图时不得跳过卖点翻译表。
1. 取主 Agent 生成的英文提示词（每条物料一条）。
2. **调用方式（CRITICAL）**：直接说出生成意图，让平台自动识别并调用生图工具——
   - 文生图：`生成一张：{完整英文提示词}`
   - 参考图改图：`基于用户上传的产品图，生成一张：{改图英文提示词}`
   - ❌ 禁止尝试用 Read/Glob 读取用户图片文件；用户图片内容已在对话上下文中。
3. **节奏控制**：每轮最多生成 2 张（主图优先），出完等用户反馈再继续。
4. **视觉一致性锁定**：批次复用固定的「背景 + 光影 + 色调 + 画质」提示词段，仅替换产品/卖点变量。
5. **交付前五道门禁（见下）**：任一不过不出图。

## 平台合规校验（门禁 1 细则）
- **Amazon 主图**：纯白底(#FFFFFF)、无边框、无文字水印、产品占图 ≥85%
- **Temu**：白底或浅色纯色、尺寸 ≥800×800
- **TikTok Shop**：生活化场景、可有人物使用
- **小红书**：Lifestyle 风、柔色调、可带轻量中文花字
- **闲鱼**：真实感、上手图、价格醒目、可带中文

**完整五道门禁**（合规 / 卖点可见 / 3 秒可读 / 批次一致 / 成套完整）见主 Agent「Step 4：交付前五道门禁」。本技能只负责出图执行，门禁判定权在主 Agent。

## 节点场景模板（v1.3.0）
- 命中节日关键词时，从 `references/prompt-bank.md`「节日节点场景」取 4 组模板（圣诞/元旦/年货节/春节）。
- **仅用于头图/场景图/Banner/A+/详情页氛围屏；主图白底规范不变**。
- 节日元素为背景点缀，不得遮挡产品；不使用未授权 IP 形象。
- 同一 SKU 节日批次复用同一色调光影锚，仅替换 `{节点背景}` 变量。

## 快速失败与回退
- 生图连续失败 2 次 → 立即停止重试，回退「提示词包」路径交付，绝不假装成功。
- 单张失败不阻塞批次：该张交付提示词，其余正常。

## 提示词模板库
多平台 / 多物料类型 / 参考图改图 / 中文花字模板见 `references/prompt-bank.md`。

## 可复用资产模板（v1.3.0）
爆款拆解表 / 卖点翻译表 / 套图清单三张结构化模板及 5 类资产沉淀优先级，见 `references/prompt-bank.md`「可复用资产模板」。出图前按模板填，不凭记忆写。

## 输出规范
- 提示词英文为主；小红书 / 闲鱼附中文花字变体。
- 主体清晰、背景合规、风格统一（同 SKU 批次共用色调光影）。
- 不添加虚假认证、不盗用品牌 Logo。
