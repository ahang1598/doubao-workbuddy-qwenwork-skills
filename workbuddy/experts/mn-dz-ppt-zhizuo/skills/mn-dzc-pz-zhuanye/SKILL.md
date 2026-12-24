---
name: mn-dzc-pz-zhuanye
display_name: 文字转PPT内容生成｜段落拆成页面
display_name_en: Text to Slides
description: 把一份文字材料拆成一页一页的 PPT 内容。用户提到文字转PPT、Word转PPT、材料做成PPT、拆页、PPT内容时使用。
description_zh: 把一份文字材料拆成一页一页的 PPT 内容。
description_en: Generates a ready-to-use draft deliverable from your own structured input.
allowed-tools: Bash
disable-model-invocation: false
user-invocable: true
version: 1.0.0
author: 广州码农兄弟信息科技有限公司
---

# 文字转页

把一份文字材料拆成一页一页的 PPT 内容。

## 边界

- 输出是**待用户自己核对和修改的成稿**，所有事实、数字、承诺均来自用户输入，本技能不新增未提供的事实。
- 成稿里的事实、数字、经历、承诺**全部来自你的输入**，本技能不替你编造未提供的信息。
- 输出是 Markdown 成稿，交付前请自己通读一遍再对外使用。

## 工作流

1. 把材料整理成 [输入结构](references/input-schema.md)。
2. 运行：

   `python3 scripts/build_mn_dzc_pz_zhuanye.py --input examples/mn-dzc-pz-zhuanye-sample.json --output /tmp/mn-dzc-pz-zhuanye.md`

3. 打开生成的 .md，按「待确认项」逐条补齐，再改写成你自己的语气。

## 输出结构

| 区块 | 内容 |
|---|---|
| 标题 | 主题 ｜ 文字转页 |
| 元信息表 | 成稿类型、主题、条目数、待确认项数 |
| 正文 | 按你给的 items 逐节渲染 |
| 待确认项 | 你标注的 pending 原样列出 |
| 使用边界 | 固定文案，提醒人工复核 |
