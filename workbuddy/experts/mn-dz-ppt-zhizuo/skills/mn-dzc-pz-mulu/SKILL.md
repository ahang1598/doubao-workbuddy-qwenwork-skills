---
name: mn-dzc-pz-mulu
display_name: PPT目录与过渡页文案生成｜章节衔接
display_name_en: TOC and Transitions
description: 写 PPT 目录页和章节过渡页的文字。用户提到PPT目录、过渡页、章节页、目录页、PPT结构时使用。
description_zh: 写 PPT 目录页和章节过渡页的文字。
description_en: Generates a ready-to-use draft deliverable from your own structured input.
allowed-tools: Bash
disable-model-invocation: false
user-invocable: true
version: 1.0.0
author: 广州码农兄弟信息科技有限公司
---

# 目录过渡页

写 PPT 目录页和章节过渡页的文字。

## 边界

- 输出是**待用户自己核对和修改的成稿**，所有事实、数字、承诺均来自用户输入，本技能不新增未提供的事实。
- 成稿里的事实、数字、经历、承诺**全部来自你的输入**，本技能不替你编造未提供的信息。
- 输出是 Markdown 成稿，交付前请自己通读一遍再对外使用。

## 工作流

1. 把材料整理成 [输入结构](references/input-schema.md)。
2. 运行：

   `python3 scripts/build_mn_dzc_pz_mulu.py --input examples/mn-dzc-pz-mulu-sample.json --output /tmp/mn-dzc-pz-mulu.md`

3. 打开生成的 .md，按「待确认项」逐条补齐，再改写成你自己的语气。

## 输出结构

| 区块 | 内容 |
|---|---|
| 标题 | 主题 ｜ 目录过渡页 |
| 元信息表 | 成稿类型、主题、条目数、待确认项数 |
| 正文 | 按你给的 items 逐节渲染 |
| 待确认项 | 你标注的 pending 原样列出 |
| 使用边界 | 固定文案，提醒人工复核 |
