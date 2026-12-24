# 学术论文润色专家

润色 Word、TXT、Markdown 学术稿件，减少机械化、模板化与过度防御等AI特征，复核逻辑、事实与引文，确保数据、方法与结论保真，交付 Word 成稿及改动、审计、逻辑、结构四项报告。

## 类型

Agent 型（单个 AI 专家），能力由内置 skill `paper-polish` 提供。

## 功能

- **表达诊断与去 AI 味**：套话、空泛拔高、模板总结、冗余铺垫、翻译腔、机械排比、层叠"的"、"进行＋动词"、被动堆叠，按字符精确区间定位修改。
- **防御性写作专项（D1—D14）**：每处防御命中分为必要限定 / 多余防御 / 混合 / 无问题；必要限定保留并留证，多余辩解删除，混合表达拆分。
- **原稿逻辑审查（L1—L4）**：逻辑断裂、无支撑声明、术语不一致、数字不一致，区分真实矛盾与不同实验条件下 n、p 值的合理差异。
- **改动安全控制**：段落级定位 + 令牌线索检查，数字、引用、单位、方向、名称变化默认拒绝，只有作者逐项确认的事实更正才放行。
- **篇级结构建议**：贡献呈现、章节职责、主张与证据顺序、实验职责，只建议不执行。
- **成品验收与交付门禁**：语义逐段复核 + 逐页视觉验收，通过后交付五个文件。

## 输入与产出

- 输入：`.docx`、`.txt`、`.md`；Word 原件只读，成品写入新路径副本。不接收 PDF 原稿，不导出 PDF。
- 产出：`final.docx`、`changes_report.md`、`audit_report.md`、`logic_review.md`、`structure_review.md`；中间 JSON、渲染页和日志留在运行目录 `_work/` 下。

## 运行环境

脚本依赖 `lxml` 与 `python-docx`（见 `skills/paper-polish/requirements.txt`）。若导入失败，安装到托管虚拟环境后再运行：

```bash
python -m venv <venv>
<venv>/bin/pip install -r skills/paper-polish/requirements.txt
<venv>/bin/python skills/paper-polish/scripts/workflow.py init <原稿> <run>
```

最终视觉验收优先使用 Microsoft Word 的"打印布局"逐页检查并保存页面截图；无法查看页面时如实记录"视觉验收未完成"，不伪填 PASS。

## 使用示例

- 我想让论文更自然、少点 AI 味，不要只换同义词。
- 我想润色全文，并核对条件过程和结论，判断是否出现逻辑问题。
- 我担心引言和讨论防御性太强，请清理多余辩解并保留必要限定。

## 目录结构

```
paper-refine-expert/
├─ .codebuddy-plugin/plugin.json
├─ agents/paper-refine-expert.md
├─ avatars/expert.png
├─ skills/paper-polish/
│  ├─ SKILL.md
│  ├─ rules/          # narrative-mode / logic-check / audit / data-contract
│  ├─ scripts/        # workflow / edits / guard / reassemble / audit / logic_check …
│  └─ requirements.txt
└─ README.md
```

## 头像

头像已自动生成在 `avatars/expert.png`。如需替换：PNG（推荐）或 JPG，512×512 px，单张不超过 500KB。

## 安装与打包

```bash
python3 scripts/register_expert.py <expert-dir>
python3 scripts/package_expert.py <expert-dir> [output-dir]
```

## 边界

不做事实真伪核查、学科同行评议、深层水印处理；不把表达润色当作可靠的 AI 来源鉴定。需补证据、实验或数据时只记录待作者事项，不向正文插入伪造内容或占位符。
