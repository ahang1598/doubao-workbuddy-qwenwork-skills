# 脚本契约

两脚本只处理本地授权资料的最小化结构；不查询数据库、不认证身份、不核验官方法律、不批准业务、不报STR。输入建议用事实ID/自然人ID而非姓名、证件或账号。日志不回显输入；CLI无效文件/非法JSON/超1MB输入exit 2并返回通用错误。

## `check_results.py --input FILE`

必填`--input`：UTF-8 JSON对象，`kind`为下列之一。没有输出文件参数，结果输出stdout，需要保存时只重定向到受控工作区。数值接受JSON数字或十进制字符串（非布尔、有限数，非零数量级在10^-24至10^24，原始表示≤100字符且十进制指数绝对值≤100，包括零）；CLI小数先精确解析为Decimal，再转Fraction，所有股权路径、加总、阈值、权重及冲抵均做精确有理数计算，不用默认28位小数上下文。有限小数结果输出无舍入十进制字符串；无限循环比率输出精确`分子/分母`字符串（如`1/3`），展示舍入不得反向改变决策。重复JSON键拒绝；精确财务数建议字符串。日期只接受`YYYY-MM-DD`，无年份日期保留在叙述中，不能交给日期计算器擅补年。

### ownership：多层持股候选

```json
{"kind":"ownership","target":"client","threshold_percent":"25","operator":">=","nodes":[{"id":"client","kind":"entity"},{"id":"P1","kind":"person"},{"id":"P2","kind":"person"}],"edges":[{"owner":"P1","entity":"client","percent":"60"},{"owner":"P2","entity":"client","percent":"40"}],"control_candidates":[]}
```

必填：target、nodes、edges、threshold_percent、operator。`control_candidates`可选（默认[]），仅接收person节点；阈值与比较符必须来自实际适用政策，脚本不预设法规阈值。输出全部自然人`equity_percent`、`equity_candidates`、加入实际控制候选后的`all_candidates`、链路完整度与路径。最多200节点/500边、50层；循环、重复边、某被持有企业股权和>100%失败。只识别股权路径候选；表决/收益/协议控制需人工加入候选并核验。链路缺失输出`equity_chain_complete:false`，仍可算已知路径，但不能声称识别完整。

### arithmetic：纯算术

```json
{"kind":"arithmetic","operation":"ratio","numerator":"90000000","denominator":"300000"}
```

`ratio`必填numerator、denominator（同单位、同期间由调用者确认）；负数或零分母失败。输出`value`、`formula`、unit=ratio。百分比展示需再乘100。

```json
{"kind":"arithmetic","operation":"prepayment","percent":"30","contract_total":null,"credit_limit":"2000000"}
```

`prepayment`必填percent；contract_total可选（默认null），缺总价返回`value:null,status:contract_total_missing`，不会用credit_limit代替合同价。已知总价时输出总价×比例。

```json
{"kind":"arithmetic","operation":"date_delta","earlier":"2030-03-15","later":"2030-03-17"}
```

`date_delta`必填earlier、later，返回带符号days，不自动互换日期。

```json
{"kind":"arithmetic","operation":"waterfall","payment":"1000","balances":{"cost":"100","interest":"200","principal":"2000"},"order":["cost","interest","principal"]}
```

`waterfall`必填payment、balances、order；order恰好覆盖各余额一次，非法顺序失败。输出各成分实冲金额、冲后余额、超付未分配额；顺序是否法律有效需人工核验，脚本不默认罚息类别或还款规则。

### audit：来源与日期的结构化断言

```json
{"kind":"audit","as_of":"2030-04-01","facts":[{"id":"F1","event_date":"2030-03-17","source":"attachment-1","locator":"table-2,row-1","independently_verified":false,"required":true}],"outputs":[{"id":"F1","event_date":"2030-03-17","status":"material"}],"laws":[]}
```

必填facts、outputs（各≤500条，id唯一）；as_of在laws非空时必填。原facts的event_date可为null，source和locator缺失会报issue；required可选默认true；required、independently_verified及laws中的official_text_verified/suspended出现时必须是真布尔，字符串“true”/“false”或0/1均拒绝。source、locator、official_source、article必须非空白文本，缺失/空白报issue，其他类型报错。输出status仅material/verified/judgment/pending；material不能擅称verified。输出逐项issues：日期漂移、关键事实漏列、未知ID、无定位、未经独立核验却称核验等。

laws可选默认[]；每项包含id、official_text_verified（布尔）、official_source、article、effective_from、可选effective_until（废止日起不再适用）/suspended（默认false）。只检查调用者输入的元数据，不能证明该URL/条号真实或该法规适用。如未来施行/已过有效期/暂停施行/缺官方核验均报issue；元数据OK不代表现实法源核验PASS。issues非空exit 2，正常算术及元数据一致exit 0。

### legal_timing：期间性质与动作冲突

```json
{"kind":"legal_timing","as_of":"2030-08-15","event_date":"2029-03-01","discovered_date":"2029-03-15","period_kind":"exclusion","expiry_date":"2030-03-15","proposed_actions":["交授权律师核验起算日争议和其他请求权"]}
```

必填`as_of`、`period_kind`、`expiry_date`；可选event_date/discovered_date/proposed_actions。脚本只检查日期顺序与动作文字：已届满的`exclusion`期间若动作包含“中断/重新起算”等普通时效补救词，报`forbidden_interruption_on_expired_exclusion`。它不判断现实法律性质、起算日或权利是否存在，结果必须由授权法律人员复核。

### str_six_questions：内部六问结构

```json
{"kind":"str_six_questions","questions":{"what":"...","who":"...","when_where":"...","amount_path":"...","why_alternative":"...","action_authority":"..."},"formal_report":false,"execution":"none"}
```

六个键分别对应发生了什么、涉及谁、何时何地、金额/路径、疑点与替代解释、动作与授权决定人。缺失任何一问报issue；`formal_report:true`时必须显式提供`authorized_decider:true`；execution只能为`none`。该检查只验证内部评估结构，不生成、不提交STR。



```json
{"kind":"rating","dimensions":[{"id":"identity","score":"3","weight":"60"},{"id":"trade","score":"1","weight":"40"}],"levels":[{"min_score":"0","level":"low"},{"min_score":"2","level":"medium"},{"min_score":"2.5","level":"high"}]}
```

必填dimensions（1-50项，唯一id、weight和score），levels（1-20项，从0严格递增的min_score/level）。无内置行业分值或风险阈值；所有权重与等级映射必须来自调用者已核验政策。权重合计非100、负数、重复维度失败；缺score返回incomplete_risk_evidence，不把unknown按0填充。可选max_override（trigger_score/level）仅适用真实政策明确最高分覆盖规则；默认无。输出weighted_score、level和provided_policy_arithmetic_only，不等于正式评级或批准。

### decision：权限与STR分离守卫

```json
{"kind":"decision","core_cdd_complete":false,"suspicion_supported":true,"transaction_occurred":false}
```

三个布尔均必填。输出business=hold_pending_core_cdd或eligible_for_authorized_review，str=prompt_internal_aml_review或no_automatic_str_from_scope_alone，execution始终none。`suspicion_supported`是人工初评输入，脚本不能从交易存在推算可疑性或判断法定报告义务。

## `check_document.py`

| 参数 | 必填 | 默认 | 说明 |
|---|---|---|---|
| `--docx` | 是 | 无 | 真实可读DOCX，≤50MB |
| `--require-text` | 否 | [] | 可重复，需出现的文字，不记录内容到输出 |
| `--page-limit` | 否 | 无 | 正整数，提供后需实际PDF页数才能通过 |
| `--rendered-pdf` | 否 | 无 | 调用者已核对与DOCX同版的PDF，≤50MB |

输出`ok/issues/docx_sha256/nonempty_text/pdf_pages/page_limit/layout_review/render_pair`。文档主XML≤10MB，检查DOCX主内容类型/关系，拒绝DOCTYPE/ENTITY、重复ZIP条目、不合法WordprocessingML及超限文件；不解压运行嵌入文件。页数需可选`pypdf`或`pymupdf`；没有渲染或缺依赖输出unverified，exit 2。没有page-limit时仅检查结构/文本，不能把ok=true说成页数/布局通过。PDF与DOCX的来源对应关系和布局可读性必须额外人工验证；脚本不会创建或转换Word，也不声称做过转换。
