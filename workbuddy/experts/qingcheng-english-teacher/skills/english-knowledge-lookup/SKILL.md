---
name: english-knowledge-lookup
display_name: 英语知识点速查
display_name_en: English Knowledge Lookup
description: 青橙科教英语知识点速查技能，小学/初中/高中英语（各版本通用） 结构化知识点检索，支持前置知识路径查询，覆盖词汇、语法、听力、阅读、写作等
description_zh: 面向本学科教师的英语知识点速查——小学/初中/高中英语（各版本通用）结构化知识点速查，支持知识点详情、学习路径、知识结构查询
description_en: English Knowledge Lookup subject knowledge lookup for 小学英语、初中英语、高中英语 by Qingcheng Education, with prerequisite path query
category: education
version: 1.0.0
author: 青橙科教
---

# 英语知识点速查

> 本技能内置上架，覆盖 小学英语、初中英语、高中英语，共 358 个知识点，随学科教研专家使用。

## 技能说明

当用户需要以下场景时，按以下步骤执行：

1. 查询 小学英语、初中英语、高中英语 的知识点清单
2. 查询某个知识点的详情（定义、难度、适用年级、前置知识等）
3. 查找某个知识点的学习路径（前置知识链条）
4. 按年级/学期筛选知识点（用于备课、出卷参考）
5. 查询 小学英语、初中英语、高中英语 的知识结构（领域/子领域划分）

## 数据

- 知识库放于 `references/`（每个学科学段一个 gz），`references/subject_index.json.gz` 为学科索引
- 数据结构：知识点含 id/name/domain/subdomain/prerequisites/description/difficulty 等

## 执行步骤

使用 Bash 工具调用 `scripts/kb_query.py`，根据需求选择子命令：

#### 1. 列出本技能覆盖学科
```bash
python3 scripts/kb_query.py subjects
```

#### 2. 搜索知识点
```bash
python3 scripts/kb_query.py search --keyword "关键词" --subject "数学学段" --grade "年级" --limit 20 --detail
```
常用参数：`--keyword/-k` 关键词；`--subject/-s` 学科（如"初中数学"）；`--stage/-S` 学段；`--grade/-g` 年级；`--difficulty/-d` 难度；`--domain/-D` 领域；`--id/-i` 按ID；`--limit/-n` 条数；`--detail` 详情；`--prereqs` 前置详情。

#### 3. 获取学习路径
```bash
python3 scripts/kb_query.py path --id "知识点ID"
```

#### 4. 获取知识结构
```bash
python3 scripts/kb_query.py structure --subject "学科名"
```

## 输出要求

- 将脚本返回结果整理为 Markdown 可读格式，不直接透传命令行
- 知识点多时先展示 TOP，提示可继续
- 学习路径按"基础→进阶→目标"排列
- 引用知识点带 ID，便于精确定位
- 区分不同教材版本的同名知识点

## 边界

- 本技能仅覆盖 小学英语、初中英语、高中英语，其他学科请交给对应学科专家或统一「中小学知识点速查」技能
- 数据为青橙科教自研资产，描述字段覆盖率约 68.3%，检索不到的如实说明
