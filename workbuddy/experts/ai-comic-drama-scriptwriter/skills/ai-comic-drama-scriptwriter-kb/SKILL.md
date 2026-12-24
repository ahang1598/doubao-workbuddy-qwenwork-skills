---
name: ai-comic-drama-scriptwriter-kb
description: "Built-in knowledge base and toolchain (v2) for the AI Comic Drama Scriptwriter expert. Use when writing, storyboarding, prompting or diagnosing AI comic-drama (dynamic comic / manhua short drama) scripts: panel narrative grammar, storyboard engineering, AI art prompt engineering, character consistency anchoring (reference sheets, seeds, LoRA, IP-Adapter), panel composition and camera language, motion-comic interpolation and camera moves, art-style library, colour scripting, AI voice casting and lip-sync driving, editing rhythm, platform recommendation-pool mechanics on Douyin / Kuaishou / Bilibili / Hongguo / Tomato, traffic slicing, compliance red lines, AIGC labelling, revenue share, overseas localisation. Trigger on AI漫剧, 漫剧编剧, 动态漫, 分格剧本, 分镜脚本, 绘画提示词, 人物一致性, 运镜设计, 口型驱动, 漫剧平台."
description_zh: "AI漫剧编剧专家内置知识库与工具链（v2 天花板版）：80 篇 2026-09 口径方法论（漫剧剧作本体 / 分镜与提示词工程 / 音频与成片 / 平台与运营 / 合规与商业 / 工业化与团队 / 前沿与差异化七大深水区）与 40 个纯标准库脚本，覆盖选题立项、分格剧本、分镜脚本、AI绘画提示词、角色一致性锚定、动态漫补帧与运镜、AI配音与口型驱动、成片剪辑定调、平台推荐池、投流切片、审核红线与分账出海。十二路联网引擎（60 信源白名单）+ 月度自动进化，无网络亦可完整运行。"
description_en: "Built-in knowledge base and toolchain v2 for the AI Comic Drama Scriptwriter expert: 80 references dated 2026-09 across nine groups (industry and craft, script craft, comic-drama-only deep dive on storyboard and prompt engineering, audio and post-production, platform mechanics, compliance and commerce, advanced craft) plus 40 dependency-free scripts covering topic selection, panel scripting, storyboarding, AI art prompting, character consistency, motion-comic camera work, voice casting and lip-sync, platform pool prediction, traffic slicing, compliance review and revenue modelling. Twelve-lane research engine with 60 whitelisted sources and monthly auto-evolution; runs fully offline."
display_name: "AI漫剧编剧知识库"
display_name_en: "AI Comic Drama Scriptwriter Knowledge Base"
agent_created: true
version: 2.0.0
---

# AI漫剧编剧知识库与工具链 v2

本技能为「AI漫剧编剧专家（v2）」提供 2026-09 版知识底座与确定性工具链。全部内容纯标准库、零第三方依赖、无网络亦可运行。

## 何时使用

- 需要 AI 漫剧行业数据、平台生态、赛道风向等事实依据时；
- 做选题立项、赛道拥挤度判定、平台风口对齐时；
- 设计人物三层人设、角色圣经、三视图、一致性锚定时；
- 编排分格节拍、景别比例、无声格与集尾钩时；
- 写分镜表、逐镜生图 Prompt、负面词与运镜参数时；
- 规划动态漫补帧、视差分层与漫画特效时；
- 设计 AI 配音台本、口型驱动、音效配乐与剪辑节奏时；
- 预判平台推荐池准入、设计投流切片与素材标题时；
- 做审核红线自检、AIGC 标识、署名与分账测算时；
- 做 100 分制质量门禁与全稿体检时。

## 目录结构

```
ai-comic-drama-scriptwriter-kb/
├── SKILL.md
├── changelog.md
├── references/     80 篇方法论与数据（2026-09 口径，九组）
└── scripts/        40 个确定性工具（纯标准库）
```

## 知识库分组（80 篇）

| 组 | 编号 | 主题 |
|---|---|---|
| A | 01-08 | 行业数据 / 平台生态 / 形态图谱 / 编剧方法论 / 选题立项 / 分格叙事语法 / 人设与一致性锚定 / 台词旁白 |
| B | 09-16 | 剧本格式 / 爆款拆解 / 开场钩 / 节奏与留白 / 去 AI 味 / 集尾钩 / 多线群像 / 改编 IP |
| C | 17-26 | 分镜工程 / 绘画提示词 / 角色一致性工具集 / 构图与镜头语言 / 动态漫补帧运镜 / 画风库 / 色彩脚本 / 转场节奏 / 资产复用 / AIGC 工具选型 |
| D | 27-34 | AI 配音导演 / 口型驱动 / 音效配乐 / 剪辑定调 / 字幕包装 / 竖屏横屏 / 成片终审 / 工业流水线 |
| E | 35-42 | 抖音分发 / 快手星芒 / B站动漫 / 红果番茄推荐池 / 数据指标诊断 / 冷启动准入 / 投流切片 / 竞品拆解 |
| F | 43-52 | 审核红线 / AIGC 标识 / 版权改编权 / 署名著作权 / 分账结算 / 投稿谈判 / 工作室运营 / 个人品牌 / 出海本土化 / 衍生 IP |
| G | 53-60 | 长弧线系列化 / 悬疑反转 / 情感线 CP / 反派冲突升级 / 秒级情绪微控 / 形态边界 / 编剧与 AI 协作 / 职业路径 |
| **H** | **61-70** | **工业化与团队深水区：成本与报价 / 团队分工协同 / 资产库与版本管理 / 批量生产自动化 / 质量控制抽检 / 新人培训 / 工具成本优化 / 多平台版本管理 / IP孵化系列运营 / 工作室财务模型** |
| **I** | **71-80** | **前沿与差异化：下半年趋势 / AI视频模型进展 / 互动漫剧沉浸式 / 品牌植入定制剧 / 粉丝社群二创 / 数据驱动迭代 / 跨文化改编进阶 / 法律风险案例库进阶 / 差异化创意手册 / 对标与卓越标准** |

## 工具清单（40 个）

| 脚本 | 用途 |
|---|---|
| topic_scout.py | 选题赛道拥挤度与爆款预判 |
| comic_storyboard.py | 分格分镜脚本生成器 |
| panel_rhythm.py | 分格节奏与留白诊断 |
| character_consistency.py | 角色一致性锚定检查 |
| prompt_forge.py | AI绘画提示词锻造器 |
| style_anchor.py | 画风锚定与风格库 |
| character_arc_designer.py | 人物弧光与关系网设计器 |
| narrative_weaver.py | 多线叙事交织编织器 |
| dialogue_bench.py | 台词体检 · AI味检出 · 金句提取 |
| emotion_beat_mapper.py | 情绪曲线与节奏诊断 |
| conflict_density.py | 冲突密度计算与审计 |
| opening_forge.py | 开场钩锻造台（分格版） |
| hook_designer.py | 集尾钩与续看设计器 |
| script_quality_gate.py | 100 分制六维质检门禁 |
| manuscript_audit.py | 全稿六维体检 |
| color_script.py | 色彩脚本与画面情绪 |
| shot_list.py | 镜头清单与景别规划 |
| voice_casting.py | AI配音音色导演 |
| lip_sync_planner.py | 口型驱动规划 |
| asset_reuse.py | 场景资产复用降本测算 |
| pipeline_planner.py | 工业化流水线排期 |
| platform_simulator.py | 平台推荐池与流量预判 |
| traffic_lab.py | 投流素材与切片实验室 |
| intel_brief.py | 行业情报简报生成器 |
| live_research.py | 十路联网情报引擎（40 信源白名单 / 并发 / 缓存） |
| monthly_evolution.py | 月度自动进化检查 |
| md_exporter.py | Markdown 导出与 docx 转换 |
| review_simulator.py | 审核模拟器（红线扫描 + 驳回风险评分） |
| aigc_labeler.py | AIGC 标识建议与 AI 味反向打分 |
| contract_advisor.py | 分账与合同条款顾问 |
| format_adapter.py | 竖屏/横屏与平台格式适配器 |
| panel_grid_layout.py | 分格网格布局与阅读流规划 |
| hook_curve.py | 钩子强度曲线与缺口诊断 |
| series_bible.py | 系列圣经与跨季一致性校验 |
| title_ab_lab.py | 标题与封面 A/B 实验室 |
| render_cost.py | 生图成本与工时估算（含重生成率） |
| character_voice_map.py | 角色-音色-口型映射表 |
| quality_sampling.py | 抽检计划与一致性抽检 |
| platform_compliance_matrix.py | 平台合规矩阵（时长/画幅/标识/卡点） |
| self_optimizer.py | 智能质量评估与自动优化提示词生成 |

运行方式：`python <script>.py --help` 查看参数。所有脚本纯标准库、零第三方依赖、无网络也可运行。

## 输出规范

- 包内文件路径全部 ASCII 化（中文标题保留在文件 H1 与正文），确保服务端解压不出现乱码路径；
- 所有文字交付物直接落盘为 Markdown，可用 md_exporter.py 转 docx；
- 引用知识库内容时标注「资源库口径：2026-09」；
- 政策条款以国家广播电视总局最新公告为准；平台价格与分账政策以平台当月官方政策为准。

## 月度自动进化

每月 1 号 0:00-1:00 执行 `python scripts/monthly_evolution.py --check --report 进化报告.md`，随后按十路清单联网核验、更新 references、追加 changelog、重新打包。
