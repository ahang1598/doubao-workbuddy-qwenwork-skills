# xiaoyiwork/skills 目录说明

整理日期：2026-12-24

## 定位

小艺工作台（XiaoyiWork）当前已安装的技能，同步自本机 workspace/skills 目录。名称以 `xiaoyi-*-win` 结尾的是小艺 Windows 端技能，覆盖文档、多媒体生成、云空间与鸿蒙智家等原生能力；其余为社区或个人安装的通用技能，偏学术检索、写作和资讯。

## 分类

| 分类 | 说明 | 条目 |
| --- | --- | --- |
| 办公文档 | Word、PDF、PPT、表格的生成与编辑，格式转换、转 Markdown，以及给生成文件加 AIGC 标识 | `aigc-marker-win`, `markitdown-win`, `xiaoyi-doc-convert-win`, `xiaoyi-docx-win`, `xiaoyi-pdf-win`, `xiaoyi-ppt-win`, `xiaoyi-xlsx-win` |
| 研究调研 | 深度研究与报告、学术文献检索、arXiv 论文搜索与阅读、顶会论文每日追踪 | `aminer-data-search`, `arxiv-search`, `global-biblio-base`, `read-arxiv-paper`, `su-lan-paper-daily-skill`, `xiaoyi-deep-research-win`, `xiaoyi-report-win` |
| 音视频创作 | 文生图、视频生成、音乐歌曲生成和多图一键成片 | `minimax-music-gen-win`, `seedance-video-gen-win`, `seedream-image-gen-win`, `xiaoyi-vlog-gen-win` |
| 系统与云服务 | 华为云空间云盘、鸿蒙智家、运动健康数据、邮箱收发，以及读取工作台页签内容 | `cloud-drive-win`, `dock-workbench-win`, `imap-smtp-email-win`, `xiaoyi-HarmonyOSSmartHome-skill-win`, `xiaoyi-health-cli-index` |
| 技能与专家管理 | 查找安装技能、创建技能、制作专家包，以及把行为规则固化为小艺的长期习惯 | `expert-manager-win`, `find-skills-win`, `skill-creator-win`, `xiaoyi-self-evolution-win` |
| 写作与资讯 | 按选题写文章、写作灵感构思，以及 AI 行业资讯查询 | `aihot`, `article-writer`, `nini-writing-inspiration` |
| 联网搜索与图像 | 联网搜索、图片素材搜索下载、图像内容识别与理解 | `xiaoyi-image-search-win`, `xiaoyi-image-understanding-win`, `xiaoyi-web-search-win` |

## 条目备注

| 条目 | 备注 |
| --- | --- |
| `aihot` | 本目录收录的是早期版本快照，仍指向已退役的 aihot.virxact.com 的 `/api/public` 接口（现返回 404）。请改用 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md)。 |

## 使用建议

- 做文档类任务优先看「办公文档」：docx、pdf、ppt、xlsx 四个技能各管一种格式，跨格式转换用 `xiaoyi-doc-convert-win`。
- 生成图片、视频、音乐、vlog 分别对应「音视频创作」里的四个技能，按想要的产物类型选择。
- 需要联网查资料时，网页搜索用 `xiaoyi-web-search-win`，找配图用 `xiaoyi-image-search-win`，理解已有图片用 `xiaoyi-image-understanding-win`。
- 想扩充能力时用 `find-skills-win` 查找安装新技能，用 `skill-creator-win` 和 `expert-manager-win` 自己制作技能或专家包。
- 查 AI 资讯不要用本目录的 `aihot`：它是早期版本快照，接口已退役，请按 [AIHOT 现行 Skill](https://aihot.news/aihot-skill/README.md) 安装新版。
