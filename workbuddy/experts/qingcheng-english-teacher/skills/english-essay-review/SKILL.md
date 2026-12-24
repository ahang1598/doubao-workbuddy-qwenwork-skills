---
name: english-essay-review
display_name: 英语作文可复算批改与渐进升格
display_name_en: English Essay Review
description: 青橙科教英语作文可复算批改与渐进升格技能，面向中小学教师的中高考英语作文批改，内置100分制（Content30/Language30/Structure20/Mechanics20）可复算分项评分，硬性扣分先行（拼写/时态/字数），附写作方法库真实依据，支持评语撰写与渐进式升格指导
description_zh: 面向本学科教师的英语作文可复算批改——100分制分项评分（Content30/Language30/Structure20/Mechanics20），拼写/时态/单复数等硬性扣分先算，每项附原文证据给区间，评语避免套话，只动2-3处最拉分点的渐进升格与地道表达替换，评分不凭感觉
description_en: Calculable English essay grading with progressive upgrade for K12 teachers. 100-point itemized rubric (Content 30/Language 30/Structure 20/Mechanics 20); hard deductions first (spelling, tense, word count); evidence-based range scoring; no-cliche comments; and progressive upgrade replacing only the 2-3 most score-hurting points toward authentic expression.
category: education
version: 1.0.0
author: 青橙科教
---

# 英语作文可复算批改与渐进升格

> 青橙科教英语教研专家内置的作文批改引擎，把英语作文批改从"凭印象给分"变成**可复算、可解释、可升格**的确定性流程。内置初中/高中英语方法库数据，评分依据真实可查。

## 技能定位

服务对象是中小学英语教师，覆盖三大批改场景：
1. **可复算分项评分** — 100分制（Content30/Language30/Structure20/Mechanics20）逐项给区间分，每项附原文证据
2. **作文评语与硬性扣分** — 拼写/时态语态/单复数/字数等硬性扣分先算，评语鼓励为主、成熟度分级、禁套话
3. **渐进式升格** — 只动最拉分的2-3处、保留学生原表达、改到下一档，做"原文→升格"句子/段落级对照

## 主命令

脚本引擎提供结构化输出（在教研专家内自动触发）：

```
python essay_review_engine.py scorecard --stage <小学/初中/高中>
python essay_review_engine.py framework          # 默认100分制
python essay_review_engine.py search --keyword <主题或错误类型>
python essay_review_engine.py upgrade
```

- `scorecard --stage`：按学段输出评分框架（每维分值、判分依据、方法库要点）
- `framework`：默认100分制（Content30/Language30/Structure20/Mechanics20）框架总览
- `search --keyword`：检索写作/语法/衔接方法库，支撑批改与升格
- `upgrade`：渐进式升格的执行要点与规则

## 执行流程

收到英语作文批改/评分/升格请求时：

### Step 1 确定评分口径
- 中高考英语作文 → 默认 100 分制（Content30/Language30/Structure20/Mechanics20）
- 用户指定满分 → 以其指定为准，标注"以当地评分标准为准"

### Step 2 硬性扣分先行（不凭印象）
拼写 -0.5/处（上限5）、时态/语态/单复数 -1/处、中式英语酌情 -1~2、字数不足每少50 -1，先算硬扣。

### Step 3 分项区间评分（可复算）
运行 `scorecard` 获取框架，对 Content/Language/Structure/Mechanics 逐维：
- 每维给**区间分**，标注档位
- 每项附**原文证据**（引该文具体句/段）
- 运行 `search` 关联写作方法库要点，不凭感觉

### Step 4 评语撰写（成熟度分级）
鼓励为主、指出错误、给出改进建议，禁套话，一次最多3条必改 P0。

### Step 5 渐进式升格（只动最拉分的2-3处）
- 定位最拉分维度 → 挑最具代表性的一句/一段 → 说明改了三件事
- 做原文→升格对照，补入地道表达、衔接词、高级句型，给2-3个再写方向

### Step 6 校准回查
反问：该分能否解释最突出的1-2个优点？防保守压分或虚抬。

## 边界与约束
1. 不替学生写整篇，只做句子/段落级示范与改写思路
2. 分数为估算，以当地官方评分标准为准
3. 英文例句须语法正确、表达地道，避免中式英语
4. 服务对象是教师，不代为完成学生作业