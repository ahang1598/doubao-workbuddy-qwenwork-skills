# workbuddy/skills 目录说明

整理日期：2026-12-24

## 定位

WorkBuddy 的用户级技能，同步自本机 .workbuddy/skills。内容偏个人效率与学术：论文阅读与评审、arXiv 追踪、深度研究，以及公众号写作、资讯聚合和少量生活类技能。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 论文阅读与评审 | 从速读、精读问答到以审稿人身份评审、以作者身份写 rebuttal | `arxiv-reader`, `paper-quick-reader`, `paper-reader`, `paper-rebuttal`, `paper-reviewer` |
| 研究追踪与调研 | arXiv 每日精选与追踪、结构化深度研究，以及研究领域谱系图 | `arxiv-daily-digest`, `arxiv-watcher`, `deep-research`, `research-lineage-map` |
| 写作与表达 | 公众号长文写作、去除 AI 写作痕迹，以及提示词工程 | `humanizer`, `khazix-writer`, `prompt-engineering-expert`, `wechat-article-pro` |
| 资讯与搜索 | AI 行业资讯、SkillHub 每日推荐，以及腾讯云联网搜索 | `aihot`, `skillhub-daily`, `tencent-yuanbao-standard-search` |
| 视频创作 | 用代码逐帧绘制并合成无旁白知识短片 | `vibe-knowledge-film` |
| 旅行与生活 | 携程旅行问询与预订，以及把婚礼主持稿做成可打印手卡 | `ctrip-wendao`, `wedding-handcard-creator` |

## 条目备注

| 条目 | 备注 |
| --- | --- |
| `aihot__skillhub` | 本目录收录的是早期版本快照，仍指向已退役的 aihot.virxact.com 的 `/api/public` 接口（现返回 404）。请改用 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md)。 |

## 使用建议

- 读论文按深度选：「论文阅读与评审」里从速读、精读问答到审稿、rebuttal 各有对应技能；追踪领域最新进展、梳理研究脉络用「研究追踪与调研」。
- 写公众号长文用 `khazix-writer` 或 `wechat-article-pro`，想去掉 AI 腔再过一遍 `humanizer`。
- 需要联网检索时用 `tencent-yuanbao-standard-search`。
- 查 AI 资讯不要用本目录的 `aihot__skillhub`：它是早期版本快照，接口已退役，请按 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md) 安装新版。
