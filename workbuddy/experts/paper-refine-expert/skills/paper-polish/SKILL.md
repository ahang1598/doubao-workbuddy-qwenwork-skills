---
name: paper-polish
version: "1.0.0"
display_name: "学术论文润色"
display_name_en: "Paper Refinement"
description_zh: "润色学术论文表达，减少模板化、机械化的 AI 腔表达及多余防御性写作，进行改前改后逻辑审查并提供篇级重构建议。支持 Word、TXT 和 Markdown；Word 在原稿副本逐段编辑。"
description_en: "Polish academic manuscripts by reducing formulaic, mechanical, AI-like phrasing and unnecessary defensive writing. Review logic before and after editing and suggest structural improvements. Supports Word, TXT, and Markdown, with paragraph-level editing of Word copies."
description: "润色学术论文表达，减少模板化、机械化的 AI 腔表达及多余防御性写作，进行改前改后逻辑审查并提供篇级重构建议。支持 Word、TXT 和 Markdown；Word 在原稿副本逐段编辑。"
---
# paper-polish 论文润色

使用 `/paper-polish <manuscript>` 或“润色论文、去 AI 味、减少防御性写作、论文润色与审查”时执行。

核心能力均执行：表达诊断 → 原稿逻辑审查 → 去 AI 味句段润色 → 防御性写作专项修改 → 改后逻辑和事实复核 → 篇级重构建议 → 成品验收。

模型负责上下文诊断、两轮改写及语义/视觉验收；脚本负责位置绑定、令牌线索检查、文件应用和交付门禁。脚本不会自行生成可信的语义评估。

## 输入与保护边界

- 支持 `.docx`、`.txt`、`.md`，粘贴文字先保存 UTF-8 TXT。PDF 不作为论文原稿或交付成品；其他源文件格式也不支持。
- Word 原件只读，在新路径生成副本；直接提取 XML 段落，**不做原稿→Markdown→原稿转换**。内部 JSON 是段落位置与修改依据，不是交付正文。
- Word 仅编辑普通文字段落。包含公式、图片、超链接、域、修订、书签等复杂节点的段落，以及表格、文本框、参考文献正文，保守设为只读。需要修改这些位置时记录待作者处理事项，不绕过保护。
- 同一段落内可调整句子；不自动拆并、清空、移动段落，不调整章节结构。修改跨不同字符样式时，缩小修改范围；不能安全表达则只建议。
- TXT/MD 新建 Word，Markdown 作为输入文字读取，模型识别其标题与正文，不走 Pandoc 传输格式。参考文献、表格等分区需输入核验；不能把表格当普通正文润色。
- 不改数值、引用、单位、方法身份、结果方向、必要范围和不确定性；不虚构证据，不把相关写成因果，不把探索写成确证。核心对比的不利结果必须保留。
- 用户对本篇稿件提出的具体润色要求优先于默认润色策略。若某项要求看起来会改变事实、数据、引用、单位、方法身份、结果方向、因果关系、证据强度或必要限定，先暂停该处修改，并向用户指出原文、拟议改文及可能影响。只有用户明确确认这项具体改文是事实更正，并提供或确认其事实依据后，才可继续；须在修改清单中逐项记录作者确认内容和依据。一般性的“同意润色”或“写得更强”不构成事实更正授权。未收到明确答复前，不自行改写该处，也不将其记为已完成。不得编造事实或证据。
- 保留合理专业表达；不因词表命中机械删词。

## 准备

使用具备 `lxml`、`python-docx` 的 Python。优先使用环境提供的工作区运行时。所有命令中的脚本路径相对于本 skill 目录；`<run>` 使用新的绝对路径。

Python 依赖列于 `requirements.txt`。最终视觉验收优先使用 Microsoft Word 打开 `final.docx`，在“打印布局”中逐页检查，并为每页保存可辨认的页面截图。使用其他经过验证的 DOCX 查看器或渲染器时，记录工具名称和检查方式。缺少可查看的页面和逐页证据时，可以保留内部稿和诊断，但不能完成最终交付验收。

```text
python scripts/workflow.py init <原稿> <run>
```

输出原件哈希、带稳定段落 ID 的 `_work/source.json`、原稿统计、逻辑线索及第一轮清单框架。不得修改基线 JSON。需修正纯文本分区时，先修正 ingest 的识别依据并重新建立基线，不能篡改基线以绕过验证。

详细数据契约、模型产物字段及命令见 [数据与验收契约](rules/data-contract.md)。

## 1. 原稿表达诊断与逻辑审查

读取 `source.json` 与原稿统计，依据 [改写与防御性写作规则](rules/narrative-mode.md) 逐段识别套话、冗余、句式问题，以及 D1—D14 防御模式。

防御命中先分 `NECESSARY_CAVEAT`、`DEFENSIVE`、`MIXED`、`CLEAN`。记录必要限定，即使不改也保留复核依据。每个确认问题使用唯一 ID、原文证据和位置；同一问题不重复计入多维度。

读取原稿逻辑线索，按 [逻辑审查规则](rules/logic-check.md) 完成 L1—L4 诊断；不同实验的 n、p 值变化只作为线索，不能当确定矛盾。原稿问题只诊断，不替作者改数据或补证据。逻辑审查始终开启。

## 2. 第一轮：去 AI 味与信息密度

先处理套话、重复总结、冗余铺垫、翻译腔和机械句式；没有明确问题的段落不改。第一轮不机械删科学限定，防御性专项留给下一轮。按字符精确区间填写 `_work/expression_plan.json`。

```text
python scripts/edits.py <run>/_work/source.json <run>/_work/expression_plan.json <run>/_work/expression.json
```

所有修改在指定段落定位，记录类别、原文、新文和原因。脚本遇到区间错位、重叠、受保护段落、清空段落或污染即拒绝整轮。数字、引用、单位、方向和名称线索变化默认拒绝；仅当对应修改带有逐项匹配的作者确认更正记录时才放行。未被更正记录覆盖的令牌变化仍拒绝。

## 3. 第二轮：防御性写作专项处理

对照**原稿和第一轮稿**检查，避免第一轮误删信息后仅凭中间稿继续。必要限定保留，多余防御删改，混合表达拆分后保留必要部分。第二轮清单以 `expression.json` 的段落位置与哈希为基准，阶段为 `defensive`。

```text
python scripts/edits.py <run>/_work/expression.json <run>/_work/defensive_plan.json <run>/_work/defensive.json
python scripts/guard.py <run>/_work/source.json <run>/_work/defensive.json
python scripts/workflow.py refresh <run>
```

即使某轮无需修改也要提交空清单，明确该轮已检查。令牌检查不能当成事实或语义等价证明。防御性非主张声明中的否定词调整须按数据契约提交精确范围复核记录。用户确认的事实更正须记录在对应编辑上，不能借此放行其他数字、引用、方向或名称变化。检查发生误报时调整不必要的改写或记录作者事项，不能删除检查、改基线或伪造通过结果。

## 4. 改后逻辑、事实及必要限定复核

对照原稿、第二轮稿、两轮清单与改后逻辑线索：逐一核对实体—指标—数值—条件—方向的对应关系、否定、因果、显著性、必要限定和不利结果。模型须读取表格/公式等只读上下文，不能只看可编辑段落。

逻辑问题记录“仍存在／已解决／待作者确认／润色引入且已修复”。原稿未解问题明确提示；润色引入的新错误必须返工，不能只写免责声明交付。重做两轮清单时从原始基线重放，不能只改目标 JSON。

完成 `_work/logic_review.json` 与 `_work/assessment.json`。表达评估按 [审计规则](rules/audit.md) 分四维度 0—3 级，附改前改后依据；不计算 AI 概率或总质量分。

## 5. 篇级复核：只建议，不执行

检查贡献呈现、章节职责、主张与证据顺序、实验职责。填写 `_work/structure_review.json`，生成 `structure_review.md`。

每条建议写位置与原文、当前问题、具体调整方案、论证影响及作者需确认事项；明确“仅建议，未执行”。没有建议时说明结构为何适当。不重选口径回避不利结果，不把未执行建议记为已改。防御性措辞实际修改放前后对比报告，不混入结构报告。

## 6. 应用到副本并全量核对

```text
python scripts/reassemble.py <run>/_work/source.json <run>/_work/defensive.json <run>/final.docx --verification <run>/_work/verification.json
```

脚本重放两轮清单、核对原件哈希；Word 逐段原位替换文字并保留空格。包内除正文 XML 外的部件逐字节比较；正文除文字内容外的对象、顺序、样式、结构比较一致。**对全部段落逐字核对目标与实际成品**。失败不发布本次成品，禁止降级重建 Word 原件。

文字修改可能改变换行、分页；对象检查通过不表示版式逐像素一致。

## 7. 模型成品验收

实际读取 `final.docx`，对全部已改段落完成语义复核；核对原文与成品的必要限定、事实对应和只读上下文。检查词间空格、旧文残留、重复插入和位置归属。

优先在 Microsoft Word 的“打印布局”中打开成品，逐页检查分页、表格、公式、图片、字体与遮挡，并为每页保存截图。实际查看**全部页面**后记录 `_work/acceptance.json`，包含使用的查看器、检查方式、成品哈希和每页截图哈希。Word 不可用时可使用其他经过验证的 DOCX 查看器或渲染器，并记录所用工具；没有可查看的页面证据时保留内部稿和诊断，明确“视觉验收未完成”，不得伪填 PASS 或宣称可交付。

模型验收记录是有依据的人工式判断，脚本只能检查记录完整、哈希匹配和全文一致，不能证明判断本身正确。

## 8. 交付门禁与文件

```text
python scripts/workflow.py finalize <run>
```

门禁核对当前原件、成品、修改清单、逻辑线索处理、评估与全部改动验收记录，报告只反映最终文件实际修改。通过后产生 `_work/delivery.json` 的文件哈希清单。

默认交付五个文件：`final.docx`、`changes_report.md`、`audit_report.md`、`logic_review.md`、`structure_review.md`。只链接这五个文件。交付前确认文件与清单哈希仍一致。此 skill 不接收 PDF 论文原稿，也不导出 PDF 成品。

内部 JSON、诊断材料、渲染页和日志放 `_work/`，不默认推给作者。所有临时文件不得混入顶层；交付内容为 Word 成品及报告。报告里的原文引用可以用于解释，不能当成输入格式的传输语法写回 Word。

## 来源与限制

原创脚本与规则编排；句式检查思路参考 Humanizer-zh，防御性写作参考 anti-defensive-writing、academic-defensive-writing-auditor、reduce-defensive-academic-writing，信息密度参考 clearmode，逻辑检查参考 Paper-Polish-Workflow，贡献清晰呈现参考相关公开方法。

不做事实真伪核查、学科知识同行评审、深层水印处理或 PDF 输入/输出。不把表达润色称作可靠的 AI 来源鉴定；不使用“首次”“证明”等词提高证据不支持的主张强度。
