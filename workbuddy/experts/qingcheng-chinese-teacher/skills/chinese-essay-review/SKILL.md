---
name: chinese-essay-review
display_name: 语文作文可复算批改与渐进升格
display_name_en: Chinese Essay Review
description: 青橙科教语文作文可复算批改与渐进升格技能，面向中小学教师的中高考作文批改，内置60分制（内容30/结构15/语言15）与小学30分制A-D级可复算分项评分框架，附读写方法库真实依据，支持硬性扣分先行、区间给分、评语撰写与渐进式升格指导
description_zh: 面向本学科教师的语文作文可复算批改——中高考60分制分项评分（内容30/结构15/语言15）、小学30分制A-D级描述性评价，硬性扣分先行、每维附原文证据给区间、评语禁套话、只动2-3处最拉分点的渐进升格，评分不凭感觉
description_en: Calculable Chinese essay grading with progressive upgrade for K12 teachers. 60-point itemized rubric (content 30/structure 15/language 15) and 30-point A-D descriptive scale for primary; hard-deduction first, evidence-based range scoring, no-cliche comments, and progressive upgrade touching only the 2-3 most score-hurting points.
category: education
version: 1.0.0
author: 青橙科教
---

# 语文作文可复算批改与渐进升格

> 青橙科教语文教研专家内置的作文批改引擎，把教师在批改作文时的"凭印象打分"变成**可复算、可解释、可升格**的确定性流程。内置初中/高中语文方法库数据，评分依据真实可查。

## 技能定位

服务对象是小学/初中/高中语文教师，覆盖三大批改场景：
1. **可复算分项评分** — 按60分制（内容30/结构15/语言15）逐项给区间分，每项附原文证据
2. **作文评语与硬性扣分** — 错别字/卷面/字数等硬性扣分先算，评语鼓励为主、禁套话
3. **渐进式升格** — 只动最拉分的2-3处、改到下一档、保留原作文风，做"原文→升格"段落级对照

## 主命令

本技能通过脚本引擎提供结构化输出，调用方式（在教研专家内自动触发）：

```
python essay_review_engine.py scorecard --stage <小学/初中/高中>
python essay_review_engine.py framework          # 默认非小学60分制
python essay_review_engine.py search --keyword <主题或病点>
python essay_review_engine.py upgrade
```

- `scorecard --stage`：按学段输出评分框架（每维分值、判分依据、方法库评分要点）
- `framework`：默认60分制（内容30/结构15/语言15）评分框架总览
- `search --keyword`：检索可用于批改/升格的写作方法库（审题、立意、结构、语言、素材等）
- `upgrade`：渐进式升格的执行要点与规则

## 执行流程

收到作文批改/评分/升格请求时：

### Step 1 确定评分口径
- 高/中考或非小学 → 默认 60 分制（内容30/结构15/语言15）
- 小学 → 30 分制 A-D 级（五素养维度描述性评价）
- 用户指定满分 → 以其指定为准，标注"以当地考试说明为准"

### Step 2 硬性扣分先行（不凭印象）
按错别字、标点、字数、卷面、偏题、套作、残篇等逐项先算硬性扣分。

### Step 3 分项区间评分（可复算）
对内容/结构/语言逐维：
- 运行 `scorecard` 获取该学段的分值框架与方法库依据
- 每维给**区间分**（如内容24~26），标注档位（一类/二类/三类/四类）
- 每项附**原文证据**（引该文具体句说明亮点/扣分点）
- 运行 `search` 关联方法库评分要点，避免凭感觉

### Step 4 评语撰写（三层）
亮点 / 问题 / 总评。鼓励为主、拒空泛表扬，一次最多3条必改 P0。

### Step 5 渐进式升格（只动最拉分的2-3处）
- 定位最拉分维度 → 挑最具代表性的一段 → 说明改了三件事
- 做"原文→升格"段落级对照，给2-3条可直接套用的素材 + 2-3个再写方向

### Step 6 校准回查
算出总分后反问：该分数能否解释最突出的1-2个优点？防止保守压分或虚抬。

## 边界与约束
1. 不替学生写整篇，只做段落级示范与改写思路
2. 分数为估算，以当地官方考试说明为准
3. 评分依据引用本包内置方法库，不确定的地方说明"基于公开资料整理"
4. 服务对象是教师，不代为完成学生作业