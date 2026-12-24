---
name: chinese-methods-lookup
display_name: 语文学科学习方法速查
display_name_en: Chinese Study Methods Lookup
description: 青橙科教语文学科学习方法速查技能，初中与高中语文学科学习方法与解题技巧结构化检索，覆盖现代文阅读、古诗文、作文、文言文、语言运用等模块，含步骤与易错提示
description_zh: 本技能为语文学科学习方法速查——初中与高中语文学科学习方法与解题技巧结构化检索，覆盖现代文阅读、古诗文、作文、文言文、语言运用等模块，含步骤与易错提示
description_en: Structured lookup of Chinese study methods & problem-solving tips for middle/high school, covering modern reading, classical poetry, composition, classical Chinese, with steps and pitfalls.
category: education
version: 1.0.0
author: 青橙科教
---

# 语文学科学习方法速查

> 语文学科学习方法速查技能，覆盖 初中、高中 学科方法库，共 235 条学习方法，按「初中语文、高中语文」结构化组织，含解题步骤与易错提示。本技能随学科教研专家内置上架，作为统一"学科学习方法速查"技能之外的独立保险。

## 技能说明

当用户需要以下场景时，按以下步骤执行：

1. 查询 初中、高中 的学习方法与解题技巧
2. 查找 初中语文、高中语文 某个知识点/题型对应的解题方法
3. 需要某模块的学习策略、易错点、操作步骤
4. 为讲题/答疑提供解题方法参考
5. 为备课/出题补充对应题型的解题技巧

## 核心能力

| 能力 | 说明 |
|---|---|
| 多维度检索 | 按学科、学段、模块、关键词精准检索学习方法 |
| 方法详情 | 每条方法含名称、适用场景、操作步骤、易错提示 |
| 初中语文、高中语文 覆盖 | 面向本学科教师与学生的方法库 |
| 结构化组织 | 按方法库→模块→方法分层，检索高效 |

## 方法库索引

数据存放于 `references/`（每个学科学段一个 gz 压缩方法库），通过 `@references/_index.json` 索引定位：

| 学段 | 学科方法库文件 |
|------|---------------|
| 初中 | 初中语文.json.gz |
| 高中 | 高中语文.json.gz |


## 执行步骤

### 第一步：确定用户需求

判断用户需求属于以下哪类：

1. **按学科方法库查询** — 了解本学科某学段的全部学习模块与解题方法
2. **按关键词检索方法** — 查找某个知识点/题型对应的解题方法（最常用）
3. **获取方法详情** — 了解某个方法的具体步骤与易错点
4. **按模块浏览** — 查看某学段某个知识模块有哪些方法

### 第二步：调用检索脚本

使用 Bash 工具调用 `scripts/methods_query.py`，根据需求选择对应子命令：

#### 1. 列出所有学科方法库
```bash
python3 scripts/methods_query.py subjects
```

#### 2. 搜索学习方法（按关键词，最常用）
```bash
python3 scripts/methods_query.py search --keyword "现代文阅读" --subject "初中语文"
python3 scripts/methods_query.py search --keyword "文言文实词"
python3 scripts/methods_query.py search --subject "高中语文" --module "阅读与鉴赏"
```

参数说明：
- `--keyword`：搜索关键词（会匹配方法名称、适用场景、步骤、提示）
- `--subject`：限定学科（如"初中语文"），不填则全库搜索
- `--module`：限定模块名（如"阅读与鉴赏"）
- `--limit`：返回条数（默认 10）
- `--detail`：显示完整详情（步骤 + 易错提示）

#### 3. 获取某个方法的完整详情
```bash
python3 scripts/methods_query.py get --id 初中语文-cz-001 --detail
```

#### 4. 浏览某学科某学段的全部模块
```bash
python3 scripts/methods_query.py modules --subject "高中语文"
```

## 检索脚本说明

- 脚本会自动读取 `@references/_index.json` 索引，并按 `file` 字段（.json.gz）加载对应方法库
- 关键词会匹配方法名称、适用场景、操作步骤、易错提示四类字段，名称命中权重最高
- 检索到结果后，按教师实际使用场景做教研化加工，不直接透传原始数据

## 边界

- 本技能仅覆盖 初中语文、高中语文，其他学科请交给对应学科专家或统一"学科学习方法速查"技能
- 数据来自青橙科教方法库，检索不到时如实说明，可结合学科教师自身经验补充
