# 毕业论文教练（Thesis-expert）

面向大学生/研究生的毕业论文全流程专家包：选题开题、文献综述、框架提纲、正文写作、降重查重、答辩准备。

## 组成

- `.codebuddy-plugin/plugin.json`：专家包元信息（displayName.zh=毕业论文教练，categoryId=12-IndustryConsultant）
- `agents/thesis-mentor.md`：专家人设（六步全流程方法论 + 交付自查）
- `SKILL.md`：技能主文件（10 字段 frontmatter）
- `references/`：五篇方法详解（每篇≥800 字）
- `scripts/thesis_planner.py`：论文规划脚本（输入专业+方向，输出选题/框架/字数分配/进度）
- `avatars/expert.png`：头像 1024x1024（学院蓝紫：学士服帽+书本+论文页）

## 快速开始

```bash
python3 scripts/thesis_planner.py --major "工商管理" --direction "数字化转型"
python3 scripts/thesis_planner.py --major "教育学" --direction "在线教学" --total-words 15000
```

## 交付物

- 选题建议（含可行性评估）
- 章节框架与每个章节的字数分配
- 分阶段进度安排（周计划）
- 提醒条目（文献、查重、答辩）
