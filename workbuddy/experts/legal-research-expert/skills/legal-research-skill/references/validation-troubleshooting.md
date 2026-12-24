# 法律研究排错日志（v6.1.4）

本文档只用于完整版真实任务的局部排错。把它直接交给 Agent 时，Agent 应当从“快速定位”开始，每次只修最早的根因，然后重跑同一门禁。不伪造证据，不为通过校验改变研究结论。

## 一、快速定位

以本轮实际读取的 `SKILL.md` 所在目录为 `<skill_root>`，任务中间目录为 `<working_dir>`。固定执行链只有：`research-ready → 每个 Q 的 question-complete → all → enrich → 实际读取生成的 <final.md> 并实质通读 → lint`。先保留原文件，确认当前所处阶段，再记录首个错误的类别、错误代码、文件和行号。

```bash
python3 "<skill_root>/scripts/validate_working_files.py" \
  --phase research-ready "<working_dir>"

python3 "<skill_root>/scripts/validate_working_files.py" \
  --phase question-complete --question Q1 "<working_dir>"

python3 "<skill_root>/scripts/validate_working_files.py" \
  --phase all "<working_dir>"
```

不要新增其他局部 phase。已知首错时重跑同一阶段，不直接跳到全量校验。

按下表只修当前层：

| 首个现象 | 先查 | 不要做 |
|---|---|---|
| 规范研究完成后台账仍空，或全部 Q 结束后才统一写入 | `evidence-ledger.md` 的建立时点和每 Q 写入记录 | 继续案例研究或起草报告 |
| 规范 ID 重复、`supports_question` 与 Q 不一致、`provision_nodes` 缺失 | 规范证据行与 P-F-C 的当前 Q 行 | 把同一规范复制成多个 ID |
| 候选队列、评分、可参考性或裁判状态错误 | `case-candidates.jsonl` 或 `case-research.jsonl` 的报错行 | 修改其他行来抵消错误 |
| `CASE_REF` / `CASE_QUOTE` / C＋Q 错误 | JSONL 当前 C＋Q、台账正文用句和编号映射 | 删除 `@Q` 回退到主问题 |
| P-F-C 或规范标记错误 | 台账当前 Q 的 P-F-C 行、规范证据行 | 用案例 JSONL 代替规范证据 |
| `E005` / `F111` / `F113` / `F124` / `F125` 证据消费错误 | 同 Q 的 P-F-C、C＋Q JSONL、案例正文使用、非案例证据行和引用映射 | 仅补编号映射、把 `limited` 权威解释资料写入 `evidence_ids`，或绕过准入 |
| 增强、通读或 lint 发现问题 | 草稿标记、生成报告的对应段落及其权威来源 | 手改已注入引文或删标记 |

校验类别为 `STRUCTURE` / `NUMBERING` / `RETRIEVAL` / `SCORING` / `EVIDENCE_LINK` / `REPORT`。同一根因引发多个错误时，先修行号最靠前的结构或关联错误。

## 二、研究前提与规范研究排错

### 2.1 正确时序

1. 确认卡回写后，检查已有结果是否已为每个 Q 形成规范与案例检索式；基础充分时直接复用，只对缺口执行补充预检索。
2. 用确认后的 Q 创建 `evidence-ledger.md` 骨架，为每个 Q 保留非空目标命题和 P-F-C 行；不要为 research-ready 创建空 JSONL。
3. 完成本轮 MCP 能力探测后，运行 `--phase research-ready`；通过后完成全部确认 Q 的正式规范研究和台账写入，再完整读取 `references/case-retrieval.md` 与 JSONL 结构，才开始案例检索。
4. 完成一个 Q 的规范核验后，立即写入已核验证据、当前 Q 的 `provision_nodes` 和真实缺口。不等全部 Q 完成后统一回填；无法证明已核验的内容写入缺口，不凭记忆补造。

### 2.2 同一规范支持多个 Q

- 同一版本、同一条款保留唯一 `evidence_id`；证据行的 `supports_question` 写入它实际支持的全部 Q。
- 已有重复 ID 时，先核对来源、版本、条款、效力和定位确实相同；保留已被报告或 P-F-C 引用的 `evidence_id`，将其他引用定点改向该 ID，再删除重复证据行和重复规范引用映射。若多个 ID 都已被使用，保留首次完成核验的 ID，并更新全部引用。
- `provision_nodes` 只写在 P-F-C 的当前 Q 行，说明该规范在当前问题中支撑的规范前提或解释节点。同一规范服务 Q1、Q2 时，两个 Q 各写自己的节点用途，不复制证据行。
- 规范引用映射中同一 `evidence_id` 只保留一条。

### 2.3 修复后的局部检查

对每个已完成规范研究的 Q，确认：

- “研究问题”有该 Q；
- “规范与其他证据”有已核验、可准入、定位完整的证据行，或“缺口与限制”如实记录未解决项；
- P-F-C 当前 Q 行有与证据对应的 `provision_nodes` 和 `evidence_ids`；
- `supports_question` 与所有实际使用该证据的 Q 一致。

## 三、五份过程文件的责任边界

```text
question-analysis.json  问题身份、范围和研究强度
case-candidates.jsonl   候选身份、取回路径、评分顺位和缺失材料
retrieval-log.jsonl     每个 Q 一条最终覆盖记录
case-research.jsonl     案例身份、C＋Q 评分、可参考性和尾部说理
evidence-ledger.md      规范证据、案例正文用句、P-F-C、缺口和引用映射
```

`evidence-ledger.md` 必须有五个区块：研究问题、规范与其他证据、案例正文使用、P-F-C 映射、缺口与限制。标题、表头和分隔行均须独占一行。不把案例评分写进 Markdown，不把规范证据写进案例 JSONL。

`retrieval-log.jsonl` 每行必须精确使用 `question_id`、`saturation`、`limitations` 三字段，并且每个 Q 一条最终覆盖记录。不要记录或重放逐调用检索轨迹。覆盖记录评分低于确认强度下限时，在 `limitations` 写明候选耗尽、来源能力或授权范围中的具体限制；发生中断或上下文压缩时，从已落盘的候选和评分记录继续，再重跑 `--phase question-complete --question Qn`。

## 四、案例与 C＋Q 排错

1. 首先检查首次评分后是否已将该批真实 C＋Q 记录写入 `case-research.jsonl`；摘要和基础资格排除不应写入。每行独立解析，唯一键为 `(case_id, question_id)`。修无效 JSON、未知字段、重复键和编号后再查评分。
2. 搜索摘要及案件信息可以直接作为五维评分依据，不限于候选筛选和评分队列。正式评分须有足以复核五个评分维度的可复核材料；进入报告的案例还须由已验证的 `case_reasoning` 路径取得连续、可定位的法院说理原文。`C-low`、`excluded` 保持空说理即可，不要求补足材料或取得说理原文；合格 `B-medium` 只能按限制性用途准入。读取法院说理原文后发现实际法律关系、争点、事实或裁判规则与评分依据不符时，定点回改同一 C＋Q 的分数、方向及分组，必要时剔除该案（保留记录、退出报告选择），不删除记录掩盖改判。
3. Markdown“案例正文使用”以同一 C＋Q 为键；`body_quote` 必须是 JSONL `reasoning.reasoning_unit` 的连续子串，只宽容引号、空白和 `<br>` 差异。
4. P-F-C 要说明案例如何验证、限制或反驳当前节点，不能只写“有案例”。
5. 案例编号映射只负责报告排序和主问题归属。`primary_question_id` 非单个已定义 Q 时只报 `F109`，不会再报 `F113`；值合法但该 C＋Q 不具报告资格时才报 `F113`。
6. `F135` 是阻断错误：只允许空白、引号字形和 `<br>` 排版差异；实质改写、拼接或无法在同一 C＋Q 的 `reasoning_unit` 中定位时，修正 `body_quote` 或停止该案例进入报告。
7. 全量校验同时检查 P-F-C 的正向和反向消费：写入 `case_support` 或 `evidence_ids` 的案例必须有同 C＋Q 准入和正文用句；JSONL 记录只提供客观报告资格，不表达实际选择，不反向强制台账写入。只有当前 Q 无具备报告资格的案例、无正文/编号/evidence_ids 案例消费且唯一覆盖记录的 `limitations` 说明无准入案例或检索边界时，`case_support` 可为空。非案例 `evidence_ids` 必须存在、`admissible=yes`、支持当前 Q 并有正式引用映射。权威解释资料没有确定性映射时保持 `limited|no`，不进入 P-F-C。

## 五、增强与 lint

过程校验无阻断错误后才增强：

```bash
python3 "<skill_root>/scripts/enrich_report_markdown.py" \
  --draft "<draft.md>" \
  --working-dir "<working_dir>" \
  --output "<final.md>"

python3 "<skill_root>/scripts/legal_report_lint.py" "<final.md>"
```

| 数据 | 权威来源 |
|---|---|
| `CASE_REF` 正文用句 | Markdown 台账的“案例正文使用”当前 C＋Q |
| `CASE_QUOTE` 尾部说理 | JSONL 当前 C＋Q 的 `reasoning.reasoning_unit` |
| `NORM_NOTE` / `NORM_STATUS` / `NORM_ANCHOR` | Markdown 台账的规范证据与映射 |

增强失败不应产生 `<final.md>`。未解析的 `CASE_REF`、`NORM_NOTE`、`NORM_STATUS`、`CASE_ANCHOR`、`NORM_ANCHOR` 或 `CASE_QUOTE` 标记，以及未知 ID、重复锚点、导航或定位错误，均由最终 lint 阻断；回到报错指向的草稿或权威来源修复后重新增强。不手改已注入的法院说理原文、脚注或锚点。

增强成功后，必须读取生成的 `<final.md>`（长报告分段读至结束），并依 `references/report-citation-contract.md` 通读正文、法律规定、参考案例和相关脚注：核对法条引用准确、案例信息引用准确、引文与论述相符、论述完整与结论一致。案例引用段和规范引用处按需回查 `case-research.jsonl`、`evidence-ledger.md` 的同一 C＋Q 或证据行；记录仍不足时按已有定位查原始材料。草稿分析、身份表述或结构问题在草稿中修正；引文选择或证据记录问题先修正过程文件、重跑既有校验并重新增强。重新生成后回看变动段以及受影响的结论、脚注和案例条目；有实质调整时确认整篇报告一致，无法解决的缺口须限定结论并披露。

## 六、每次修复都写一条日志

```text
现象：<命令、首个错误代码和报错摘要>
定位：<文件：行号 / Q / C＋Q / evidence_id>
根因：<违反的当前合同；不抄后续连锁报错>
最小修复：<只列本次改动和权威来源>
复验：<重跑命令、退出码和剩余首错>
```

新的首错出现后再开下一条日志。不把多个根因合并成“全量重写”。

## 七、完成判定

以下条件同时满足才停止：

1. 当前 Q 的 `question-complete` 与最终 `--phase all` 重跑退出码均为 0，无阻断错误；
2. 已完成规范研究的每个 Q 都有已核验证据或真实缺口，且有对应 `provision_nodes`；
3. 同版本同条款无重复 `evidence_id`，`supports_question` 和各 Q 实际用途一致；
4. 增强命令成功生成新的 `<final.md>`，已实际读取并完成引用契约要求的实质通读，`legal_report_lint.py` 退出码为 0；
5. 人工复核日志中记录的证据缺口。

不创建 CSV、候选池、快照或跨问题完整引文映射来“兼容”新任务；不删除报告标记、调整真实评分或改写法院说理原文来制造通过。
