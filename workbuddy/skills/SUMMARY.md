# WorkBuddy / Skills 功能导航

本文件由 `scripts/sync_platform.py --platform workbuddy` 自动生成，是 `workbuddy/skills/` 下条目的使用导航。平台总索引见 [README-workbuddy.md](../../README-workbuddy.md)。

## 概览

- 目录：`workbuddy/skills/`
- 来源：`/mnt/c/Users/15805/.workbuddy/skills`
- 条目数：19
- 文件数：264
- 最近同步：2026-12-29 18:00:03 +0800

## 目录说明

> 由 AI 整理（2026-12-24），原文见 [`scripts/directory_notes/workbuddy/skills.md`](../../scripts/directory_notes/workbuddy/skills.md)，每次同步时自动并入本文件；未列入分类表的条目按关键词规则自动归类，并在导航中标注「自动」。

### 定位

WorkBuddy 的用户级技能，同步自本机 .workbuddy/skills。内容偏个人效率与学术：论文阅读与评审、arXiv 追踪、深度研究，以及公众号写作、资讯聚合和少量生活类技能。

### 使用建议

- 读论文按深度选：「论文阅读与评审」里从速读、精读问答到审稿、rebuttal 各有对应技能；追踪领域最新进展、梳理研究脉络用「研究追踪与调研」。
- 写公众号长文用 `khazix-writer` 或 `wechat-article-pro`，想去掉 AI 腔再过一遍 `humanizer`。
- 需要联网检索时用 `tencent-yuanbao-standard-search`。
- 查 AI 资讯不要用本目录的 `aihot__skillhub`：它是早期版本快照，接口已退役，请按 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md) 安装新版。

## 场景导航（按用途）

### 论文阅读与评审

从速读、精读问答到以审稿人身份评审、以作者身份写 rebuttal

- **arxiv-reader** — 利用python，指定某个arxiv_id/url， 基于 LLM Agent 对这篇arxiv论文进行分类与深度阅读，直接print打印阅读笔记
- **paper-quick-reader** — AI 论文速读 Skill：三档深度（裸读 / 引导 / 精读）+ 页码级 Provenance 防幻觉 + 多篇对比。 触发词：论文速读、读这篇论文、抓核心观点、论文对比、多篇对比、与我研究方向的关联、 第几页提到 X、这篇论文的数据集怎么构造的、论文精读、 paper summary、summarize this paper、compare these papers、literature skim、extract method...
- **paper-reader** — 基于论文文本的通用读论文助手。用户提供论文文本（文件路径或直接粘贴），解答各类读论文需求——总结、精读、内容问答、概念解释、批判性分析等，并将结果以 Markdown 写入当前工作目录。触发词：读论文、论文总结、精读这篇论文、帮我分析这篇论文、这篇论文讲了什么、论文问答、论文笔记。输入为纯文本/Markdown 论文内容；不做论文检索下载、不做扫描件 OCR、不做论文写作降重。
- **paper-rebuttal** — 以论文作者身份完成学术审稿 rebuttal 全流程。当用户提供审稿意见（reviewer comments / reviews / meta-review）和论文文件（PDF/LaTeX/DOCX/Markdown），需要分析审稿意见、判断是否需要修改论文、修改论文并撰写给审稿人的逐条回复（rebuttal / response letter / author response）时使用。触发词包括：rebuttal、审稿意见回复...
- **paper-reviewer** — 专业学术论文审稿 skill。以领域专家视角对学术论文（本地 PDF、arXiv ID/URL、粘贴文本）进行系统评审，自动识别论文学科与贡献类型并切换对应领域专家标准，输出顶会 OpenReview 风格（NeurIPS/ICLR/ICML）的标准 review 意见：Summary、Strengths、Weaknesses、Questions to Authors、Overall Score (1-10)、Confidence...

### 研究追踪与调研

arXiv 每日精选与追踪、结构化深度研究，以及研究领域谱系图

- **arxiv-daily-digest** — arXiv 每日精选自动化流水线（可复用技能，不含任何本机/个人隐私信息）。从 arXiv 指定类别抓取最近一天公示的新提交，按用户给定的 topic 关键词筛选，质量代理混合排序取前 N，提取作者排名（一作/共一/通讯）、单位与联系方式，生成中文 HTML 报告。报告样式为可覆盖的默认浅色模板；是否发布到 Cloudflare Pages 由用户决定（可选）。当用户要求“抓取 arXiv 最新论文”、“arxiv 每日精选/日报...
- **arxiv-watcher** — Search and summarize papers from ArXiv. Use when the user asks for the latest research, specific topics on ArXiv, or a daily summary of AI papers.
- **deep-research** — Structured deep research workflow with human-in-the-loop control. Use /research to generate research outline, /research-deep for parallel web search across items, /research-report to compile markdown reports. Supports...
- **research-lineage-map** — 绘制研究领域或技术主题的谱系脉络与历史演进图，可视化思想的演化路径，展示早期工作中的技术难题如何被后续研究逐步解决。当用户想了解某个主题的发展轨迹、某个模型或技术的"家族树"（family tree）、某条研究线索在多年间的演进路线、技术迭代脉络、论文/模型谱系，或询问"X 是如何一步步发展来的""X 解决了前人的什么问题""梳理 X 的发展历史"时触发。产出为嵌入 Mermaid 图表的 Markdown 文件（演进图 + 节点...

### 写作与表达

公众号长文写作、去除 AI 写作痕迹，以及提示词工程

- **humanizer** — Remove signs of AI-generated writing from text. Use when editing or reviewing text to make it sound more natural and human-written. Detects and fixes patterns including: inflated symbolism, promotional language, super...
- **khazix-writer** — 数字生命卡兹克（Khazix）的公众号长文写作skill。当用户需要撰写公众号文章、写稿子、续写文章、根据素材产出长文时使用。触发词包括但不限于：写文章、写稿子、帮我写、续写、扩写、公众号文章、长文、出稿、按我的风格写。即使用户只是说"帮我把这个写成文章"或"用我的风格写一下"，只要上下文涉及内容创作和公众号输出，都应该触发。也适用于用户丢过来一个PDF、brief、新闻链接、语音转文字或任何素材说"帮我写篇文章"的场景。不要用于...
- **prompt-engineering-expert** — Advanced expert in prompt engineering, custom instructions design, and prompt optimization for AI agents
- **wechat-article-pro** — 微信公众号文章发布专业版。功能：1)联网搜索热点信息 2)AI生成微信公众号封面图 3)撰写3000-5000字深度文章 4)使用公众号AI配图功能自动生成并上传封面 5)参考刘润公众号风格写作 6)自动排版 7)不加话题标签。亦支持基于用户给定的稿件或链接改写

### 资讯与搜索

AI 行业资讯、SkillHub 每日推荐，以及腾讯云联网搜索

- **aihot** — AI HOT (aihot.virxact.com) 中文 AI 资讯查询 Skill。当用户想知道"今天 AI 圈有什么"、"AI 日报"、"AI HOT"、"AI 资讯"、"AI 热点"、"最近 AI"、"OpenAI/Anthropic/Google 最近发布了什么"、"AI hot today"、"AI news today"、"看一下 AI 行业动态"、"今天有什么大模型发布"、"昨天 AI 圈"、"看下精选条目"、"A... ⚠️ 本目录收录的是早期版本快照，仍指向已退役的 aihot.virxact.com 的 `/api/public` 接口（现返回 404）。请改用 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md)。
- **skillhub-daily** — 'SkillHub 每日推荐 - 扫描 skillhub.cn 全站 Top100 + 7 大分类各 Top20（共 240 个 Skill），
- **tencent-yuanbao-standard-search** — Search the web using Tencent Yuanbao Search (WSA). Prioritize using it when you need to retrieve network information.

### 视频创作

用代码逐帧绘制并合成无旁白知识短片

- **vibe-knowledge-film** — 抖音「Vibe知识大赏」式的无旁白知识短片：2–5 分钟、16:9、没有人声，观众读底部一行字幕，同时看屏上把这句话演出来。 核心是讲解设计：给每个概念找一个外行认得的形象，画得像它本身（不用点、线、圈代替），句子里说到什么屏上就是什么、动词真的发生； 提问、命名、结论不硬配图。全片由代码逐帧画出（Canvas + seek(t) + Playwright + ffmpeg）。 内含四条参考片的逐句拆解、六种画法、找形象的方法、分...

### 旅行与生活

携程旅行问询与预订，以及把婚礼主持稿做成可打印手卡

- **ctrip-wendao** — 当用户发起任意旅行相关问询时，包含但不限于：预订酒店、机票查询、火车票查询、景点推荐、寻找当地特色玩乐、目的地查询、行程规划、美食住宿攻略、签证、查询旅游攻略、获取旅行建议等场景，自动触发此技能。当用户需要操作携程时使用此skill。
- **wedding-handcard-creator** — 根据婚礼主持稿生成可直接打印的主持人手卡。输出 A5 竖版拼版（每张 A5 纸上下各一张小卡，对半裁开即得 12 张手卡），支持 HTML 和 PDF 两种格式，正面为台词+动作提示+页号，背面为红金囍字封面。适用于：用户要求制作婚礼主持手卡、把主持稿转成可打印卡片、生成司仪手卡/提词卡、设计婚礼手卡封面、输出 PDF，或已有主持稿需要配套现场手持卡片的场景。

## 完整目录表

| 名称 | 目录 | 类型 | 关键词 | 文件数 | 说明 |
| --- | --- | --- | --- | ---: | --- |
| aihot | [`workbuddy/skills/aihot__skillhub`](../../workbuddy/skills/aihot__skillhub/) | 资讯与搜索 | aihot | 3 | AI HOT (aihot.virxact.com) 中文 AI 资讯查询 Skill。当用户想知道"今天 AI 圈有什么"、"AI 日报"、"AI HOT"、"AI 资讯"、"AI 热点"、"最近 AI"、"OpenAI/Anthropic/Google 最近发布了什么"、"AI hot today"、"AI news today"、"看一下 AI 行业动态"、"今天有什么大模型发布"、"昨天 AI 圈"、"看下精选条目"、"A... ⚠️ 本目录收录的是早期版本快照，仍指向已退役的 aihot.virxact.com 的 `/api/public` 接口（现返回 404）。请改用 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md)。 |
| arxiv-daily-digest | [`workbuddy/skills/arxiv-daily-digest`](../../workbuddy/skills/arxiv-daily-digest/) | 研究追踪与调研 | arxiv-daily-digest | 16 | arXiv 每日精选自动化流水线（可复用技能，不含任何本机/个人隐私信息）。从 arXiv 指定类别抓取最近一天公示的新提交，按用户给定的 topic 关键词筛选，质量代理混合排序取前 N，提取作者排名（一作/共一/通讯）、单位与联系方式，生成中文 HTML 报告。报告样式为可覆盖的默认浅色模板；是否发布到 Cloudflare Pages 由用户决定（可选）。当用户要求“抓取 arXiv 最新论文”、“arxiv 每日精选/日报... |
| arxiv-reader | [`workbuddy/skills/arxiv-reader`](../../workbuddy/skills/arxiv-reader/) | 论文阅读与评审 | arxiv-reader | 42 | 利用python，指定某个arxiv_id/url， 基于 LLM Agent 对这篇arxiv论文进行分类与深度阅读，直接print打印阅读笔记 |
| arxiv-watcher | [`workbuddy/skills/arxiv-watcher`](../../workbuddy/skills/arxiv-watcher/) | 研究追踪与调研 | arxiv-watcher | 4 | Search and summarize papers from ArXiv. Use when the user asks for the latest research, specific topics on ArXiv, or a daily summary of AI papers. |
| ctrip-wendao | [`workbuddy/skills/ctrip-wendao`](../../workbuddy/skills/ctrip-wendao/) | 旅行与生活 | ctrip-wendao | 5 | 当用户发起任意旅行相关问询时，包含但不限于：预订酒店、机票查询、火车票查询、景点推荐、寻找当地特色玩乐、目的地查询、行程规划、美食住宿攻略、签证、查询旅游攻略、获取旅行建议等场景，自动触发此技能。当用户需要操作携程时使用此skill。 |
| deep-research | [`workbuddy/skills/deep-research`](../../workbuddy/skills/deep-research/) | 研究追踪与调研 | deep-research | 21 | Structured deep research workflow with human-in-the-loop control. Use /research to generate research outline, /research-deep for parallel web search across items, /research-report to compile markdown reports. Supports... |
| humanizer | [`workbuddy/skills/humanizer`](../../workbuddy/skills/humanizer/) | 写作与表达 | humanizer | 3 | Remove signs of AI-generated writing from text. Use when editing or reviewing text to make it sound more natural and human-written. Detects and fixes patterns including: inflated symbolism, promotional language, super... |
| khazix-writer | [`workbuddy/skills/khazix-writer`](../../workbuddy/skills/khazix-writer/) | 写作与表达 | khazix-writer | 4 | 数字生命卡兹克（Khazix）的公众号长文写作skill。当用户需要撰写公众号文章、写稿子、续写文章、根据素材产出长文时使用。触发词包括但不限于：写文章、写稿子、帮我写、续写、扩写、公众号文章、长文、出稿、按我的风格写。即使用户只是说"帮我把这个写成文章"或"用我的风格写一下"，只要上下文涉及内容创作和公众号输出，都应该触发。也适用于用户丢过来一个PDF、brief、新闻链接、语音转文字或任何素材说"帮我写篇文章"的场景。不要用于... |
| paper-quick-reader | [`workbuddy/skills/paper-quick-reader`](../../workbuddy/skills/paper-quick-reader/) | 论文阅读与评审 | paper-quick-reader | 31 | AI 论文速读 Skill：三档深度（裸读 / 引导 / 精读）+ 页码级 Provenance 防幻觉 + 多篇对比。 触发词：论文速读、读这篇论文、抓核心观点、论文对比、多篇对比、与我研究方向的关联、 第几页提到 X、这篇论文的数据集怎么构造的、论文精读、 paper summary、summarize this paper、compare these papers、literature skim、extract method... |
| paper-reader | [`workbuddy/skills/paper-reader`](../../workbuddy/skills/paper-reader/) | 论文阅读与评审 | paper-reader | 1 | 基于论文文本的通用读论文助手。用户提供论文文本（文件路径或直接粘贴），解答各类读论文需求——总结、精读、内容问答、概念解释、批判性分析等，并将结果以 Markdown 写入当前工作目录。触发词：读论文、论文总结、精读这篇论文、帮我分析这篇论文、这篇论文讲了什么、论文问答、论文笔记。输入为纯文本/Markdown 论文内容；不做论文检索下载、不做扫描件 OCR、不做论文写作降重。 |
| paper-rebuttal | [`workbuddy/skills/paper-rebuttal`](../../workbuddy/skills/paper-rebuttal/) | 论文阅读与评审 | paper-rebuttal | 4 | 以论文作者身份完成学术审稿 rebuttal 全流程。当用户提供审稿意见（reviewer comments / reviews / meta-review）和论文文件（PDF/LaTeX/DOCX/Markdown），需要分析审稿意见、判断是否需要修改论文、修改论文并撰写给审稿人的逐条回复（rebuttal / response letter / author response）时使用。触发词包括：rebuttal、审稿意见回复... |
| paper-reviewer | [`workbuddy/skills/paper-reviewer`](../../workbuddy/skills/paper-reviewer/) | 论文阅读与评审 | paper-reviewer | 3 | 专业学术论文审稿 skill。以领域专家视角对学术论文（本地 PDF、arXiv ID/URL、粘贴文本）进行系统评审，自动识别论文学科与贡献类型并切换对应领域专家标准，输出顶会 OpenReview 风格（NeurIPS/ICLR/ICML）的标准 review 意见：Summary、Strengths、Weaknesses、Questions to Authors、Overall Score (1-10)、Confidence... |
| prompt-engineering-expert | [`workbuddy/skills/prompt-engineering-expert`](../../workbuddy/skills/prompt-engineering-expert/) | 写作与表达 | prompt-engineering-expert | 13 | Advanced expert in prompt engineering, custom instructions design, and prompt optimization for AI agents |
| research-lineage-map | [`workbuddy/skills/research-lineage-map`](../../workbuddy/skills/research-lineage-map/) | 研究追踪与调研 | research-lineage-map | 4 | 绘制研究领域或技术主题的谱系脉络与历史演进图，可视化思想的演化路径，展示早期工作中的技术难题如何被后续研究逐步解决。当用户想了解某个主题的发展轨迹、某个模型或技术的"家族树"（family tree）、某条研究线索在多年间的演进路线、技术迭代脉络、论文/模型谱系，或询问"X 是如何一步步发展来的""X 解决了前人的什么问题""梳理 X 的发展历史"时触发。产出为嵌入 Mermaid 图表的 Markdown 文件（演进图 + 节点... |
| skillhub-daily | [`workbuddy/skills/skillhub-daily`](../../workbuddy/skills/skillhub-daily/) | 资讯与搜索 | skillhub-daily | 13 | 'SkillHub 每日推荐 - 扫描 skillhub.cn 全站 Top100 + 7 大分类各 Top20（共 240 个 Skill）， |
| tencent-yuanbao-standard-search | [`workbuddy/skills/tencent-yuanbao-standard-search`](../../workbuddy/skills/tencent-yuanbao-standard-search/) | 资讯与搜索 | tencent-yuanbao-standard-search | 5 | Search the web using Tencent Yuanbao Search (WSA). Prioritize using it when you need to retrieve network information. |
| vibe-knowledge-film | [`workbuddy/skills/vibe-knowledge-film`](../../workbuddy/skills/vibe-knowledge-film/) | 视频创作 | vibe-knowledge-film | 85 | 抖音「Vibe知识大赏」式的无旁白知识短片：2–5 分钟、16:9、没有人声，观众读底部一行字幕，同时看屏上把这句话演出来。 核心是讲解设计：给每个概念找一个外行认得的形象，画得像它本身（不用点、线、圈代替），句子里说到什么屏上就是什么、动词真的发生； 提问、命名、结论不硬配图。全片由代码逐帧画出（Canvas + seek(t) + Playwright + ffmpeg）。 内含四条参考片的逐句拆解、六种画法、找形象的方法、分... |
| wechat-article-pro | [`workbuddy/skills/wechat-article-pro`](../../workbuddy/skills/wechat-article-pro/) | 写作与表达 | wechat-article-pro | 2 | 微信公众号文章发布专业版。功能：1)联网搜索热点信息 2)AI生成微信公众号封面图 3)撰写3000-5000字深度文章 4)使用公众号AI配图功能自动生成并上传封面 5)参考刘润公众号风格写作 6)自动排版 7)不加话题标签。亦支持基于用户给定的稿件或链接改写 |
| wedding-handcard-creator | [`workbuddy/skills/wedding-handcard-creator`](../../workbuddy/skills/wedding-handcard-creator/) | 旅行与生活 | wedding-handcard-creator | 5 | 根据婚礼主持稿生成可直接打印的主持人手卡。输出 A5 竖版拼版（每张 A5 纸上下各一张小卡，对半裁开即得 12 张手卡），支持 HTML 和 PDF 两种格式，正面为台词+动作提示+页号，背面为红金囍字封面。适用于：用户要求制作婚礼主持手卡、把主持稿转成可打印卡片、生成司仪手卡/提词卡、设计婚礼手卡封面、输出 PDF，或已有主持稿需要配套现场手持卡片的场景。 |
