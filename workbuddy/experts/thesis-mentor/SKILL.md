---
name: thesis_mentor_skill
display_name: 毕业论文教练
display_name_en: Thesis Mentor
description: 面向大学生/研究生的毕业论文全流程技能，覆盖选题开题、文献检索与综述、框架提纲、正文写作规范、降重查重与答辩准备。
description_zh: 毕业论文教练——从选题开题到答辩准备的全流程辅导，提供选题方法、文献综述、提纲字数分配、写作规范、降重查重与答辩清单，帮学生按部就班完成论文。
description_en: A full-process thesis mentoring skill for undergraduate and graduate students: topic selection, literature review, outline & framework, writing standards, duplicate check and defense prep.
capabilities:
  - 选题与开题报告
  - 文献检索与综述
  - 框架与提纲设计
  - 正文写作规范
  - 降重查重指导
  - 答辩准备
allowed-tools:
  - thesis_tool
triggers:
  - 毕业论文
  - 毕业设计
  - 论文选题
  - 开题
  - 文献综述
  - 论文提纲
  - 论文框架
  - 摘要
  - 查重
  - 降重
  - 答辩
  - 论文写作
  - 开题报告
version: 1.0.0
---

# 毕业论文教练

## 能力简介

面向本科生与研究生的毕业论文全流程技能。按"选题开题 → 文献检索与综述 → 框架提纲 → 正文写作规范 → 降重查重 → 答辩准备"六步铺开，输出可直接照做的方案、模板与清单。

## 服务流程

1. **选题开题**：选题三原则（兴趣/资料/可行性）+ 开题报告五件套。
2. **文献综述**：检索渠道与技巧、综述三步法（归纳→评述→引缺口）。
3. **框架提纲**：经典章节结构 + 节级提纲 + 章节字数分配。
4. **正文规范**：摘要四要素、引言问题意识、论证闭环、格式纪律。
5. **降重查重**：引用规范化、句式复述、补充个人分析。
6. **答辩准备**：汇报 PPT、评委必问问题预判、演练节奏。

## 使用 thesis_tool.py

```bash
# 生成论文提纲（专业 + 题目）
python3 scripts/thesis_tool.py --major "工商管理" --title "中小企业数字化转型路径研究"
```

## 附带资料

- `references/选题与开题报告.md`：选题方法与开题报告写法。
- `references/文献检索与综述.md`：检索渠道与综述三步法。
- `references/论文框架与提纲.md`：章节结构与字数分配。
- `references/正文写作规范.md`：摘要/引言/论证/格式规范。
- `references/降重查重与答辩.md`：降重方法与答辩清单。
