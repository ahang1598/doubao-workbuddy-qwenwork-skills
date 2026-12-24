# 来源与成品的执行核验

本节服从[单一正式交付](single-formal-output.md)：仅一种正式格式、默认一份成品；内部核验资料不默认另交。

本流程核对当前任务，不扩展成新的业务审批、完整SAP或用户未要求的文书。由当前agent完成，不创建子agent。

## 先固定原任务与来源

1. 将本次用户原任务原样保存为工作区`task.txt`。读取用户材料及必要参考，将本次明确交付项逐条绑定到原任务短句。不得把内部检查项变成用户新增工作。
2. 建立最小`task_plan.json`，仅登记当前任务需要的来源、交付项、比较对象和版本成员。来源角色：`input`为题面/业务资料，`reference`为规范或参考，`execution_record`为用户已给的真实执行记录，`decision_record`为实际修订/决定记录。自己写出的计划和表单不能登记成后两类。
3. 在起草前运行：

```bash
python3 scripts/verify_delivery.py freeze --task task.txt --plan task_plan.json --lock input_lock.json
```

核验器实际读文件并记录SHA256。冻结后不要改原任务、来源、角色或验收预期来让输出通过；范围真正变化时重建并说明原因。它不证明模型已理解所有内容。合并PDF要先识别内部文档、版本和页段，不能把整份PDF只登记为一个已核对版本。

最小任务计划示例（路径、短句按真实任务替换）：

```json
{
  "requirements": [{"id":"R1","task_quote":"给出审批检查表"}],
  "sources": [{"id":"S1","path":"业务资料.md","role":"input"}]
}
```

`task_quote`须在原任务中存在。需要对照表时，另加`comparison_objects`，例如`{"文件甲":["甲批准文件"],"文件乙":["乙许可文件"]}`，别名要来自本次问题或资料，不能预设固定业务答案。跨文档任务另加`comparison_groups:[{"id":"G1","members":["主文","分析附件","登记记录"]}]`，成员按实际资料盘点。需要异常处置时加`required_gates:[{"id":"E1","outcomes":["暂停","升级","恢复"]}]`，仅列当前任务确实需要的出口。法规时点任务加`as_of:"YYYY-MM-DD"`；使用任务指定日期，无指定时明确真实核验日期，不继承旧样例。

## 从实际原件生成，随后读回成品

关键结论先分`fact`原文事实、`proposal`建议、`unknown`待确认、`completed_action`实际业务已完成。数值、单位、适用范围、版本和状态共同保存。先给所需结果，不为了填满模板补造内容。完成撰写/运行核验属于制作过程，不是业务审批或发布已完成。

生成后建立`delivery_audit.json`，引用真实最终文件，不另写一份“预期答案”充当成品。聊天是唯一交付时，将完整最终答复原样保存为一个UTF-8文件核验；有正式文件时同时登记聊天和每份正式产物。

```json
{
  "artifacts": [{"id":"A1","path":"最终检查表.md"}],
  "coverage": [{"id":"R1","outputs":[{"id":"A1","quote":"最终表格中实际存在的一句内容"}]}],
  "claims": [{"id":"C1","kind":"fact",
    "sources":[{"id":"S1","quote":"原资料中的完整原句","locator":"具体章节/页/字段"}],
    "outputs":[{"id":"A1","quote":"最终交付物中实际存在的完整断言"}]}]
}
```

执行：

```bash
python3 scripts/verify_delivery.py check --lock input_lock.json --audit delivery_audit.json --report delivery_check.json
```

必须读取`delivery_check.json`中的`findings`、`evidence_pairs`和`semantic_review_required`。前两者来自实际文件和摘录匹配；逐对检查“来源原句—最终断言”，确认主体、前提、例外、数量、时序、权限和未知状态。留下修正结果或保留理由；不以“已检查/符合”空勾选代替对照。

- 机械检查发现问题，修改真实成品后重跑；不能只改审计JSON里的值。修改成品后检查器会记录新的文件哈希。
- 表格检查`table_shapes:[{"artifact":"A1","table_index":0,"columns":5}]`直接检查实际列数；`table_index`从0起。检查的是当前任务指定表格，不强迫其他表格同形。
- `object_comparisons:[{"artifact":"A1","table_index":0,"axis":"columns"}]`从真实表头读取对象；对象放在首列时用`rows`。正文提到正确对象，不能弥补专门对照表比较错对象。
- `bindings`用于原文中的明确参数：`{"id":"P1","source":{"id":"S1","quote":"总量为20份"},"value":"20","outputs":[{"id":"A1","quote":"总量为20份","value":"20"}]}`。来源值和成品值都必须实际存在，不允许另填一个相同预期值自证通过。语义等价、换单位和派生计算仍另行复算。
- 跨文档`comparisons`按冻结组提交每个成员的`source:{id,quote,locator}`及该摘录内的原始`value`，保留`status`与实际成品`outputs`。不同值不能直接标`aligned`；状态用`conflict/pending/difference_explained/resolved`区分。解释粒度差异须有`explanation`；`resolved`必须引用实际`decision_record`的`resolution_sources`，不得由自己生成的修订建议证明已闭合。
- 异常`decision_gates`按冻结ID提供`branches`；每条有`outcome`及`trigger/owner/action/exit_condition/record`五个最终文件摘录引用。必须确认这些句子真正构成决策条件，不能拿同一“启动调查”泛句代替所有步骤。
- 关键事实清单须覆盖影响结论的所有确定性断言，尤其是摘要、表头、图注和已完成/已确认字段；脚本不能自动保证你没有漏登记断言。

## 读取边界与通过表述

支持UTF-8文本、Markdown/CSV、HTML正文/表格、DOCX正文/表格；PDF仅尝试环境已有的文本读取能力，不安装依赖。扫描PDF或其他格式须使用当前可用工具读取原件并导出文本。可在来源登记`extracted_path`绑定提取文本与原文件哈希；报告会明确标为外部提取，仍须核对原件页图和覆盖，不能假称脚本直接验证了扫描件。不要把图像、超链接对象或交互可用性当成纯文本检查已覆盖。

`mechanical_checks_passed`只表示本次登记的机械检查通过，不证明法律/医学正确、全文无遗漏、已获批准或业务已经执行。任何工具无法读取或运行的部分如实列待核，继续交付能完成的结果；不能为绕过检查改写来源或无证据补值。用户只需正常业务结果及必要未决项，工作JSON和检查日志留在内部，不强制附给用户。

## 本Skill需要特别落实的核验

- 合并PDF中的主方案、不同修订版、SAP、附录分别盘点为文档成员；保留页段和显式引用的外部依赖。需要跨文件核对时将这些实际成员冻结进组，不能只比较最后一版与登记后就宣布全包一致。
- 人群、分母、事件、时间窗、分层、确认条件和缺失出口，按当前任务实际范围逐字段记录原句。建议或待决值不能在正文、图表或摘要变成“已确认”。`comparisons`保留不同原句；算法或算式通过不证明其他文件已同步。
- 依赖图任务：从实际引用形成清单，逐条映射图/表与未提供项；内部清单的来源摘录也须核到原件。不要额外要求当前任务不涉及的完整SAP或生产配置。
- 规则/状态机任务：用当前任务相关的未知、冲突、边界、缺少后续记录和相反时序检查出口；保留方案允许的医学判断，不为了自动化强造唯一规则。原`check_constraints.py`只验已提取约束，继续保留，不能代替来源—成品核对。
