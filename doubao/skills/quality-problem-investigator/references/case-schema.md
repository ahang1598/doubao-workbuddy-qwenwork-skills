# 案件JSON契约

供 report_tool.py 校验和渲染。脚本只检查结构、引用关系与可审阅条件，不验证证据真实性或因果是否成立。

## 顶层
- title：非空问题名称。
- output_type：troubleshooting / rca / 8d / fa。
- stage：draft / pending_verification / review_ready。
- methods：非空数组，five_whys / fishbone / hypothesis_checklist / existing_only；existing_only必须独占。
- summary：字符串。
- facts：数组，每项 {id, text, evidence_ids}，事实必须链接来源。
- evidence：数组，每项 {id, source, location, content, kind}，均非空字符串。
- causes：数组，见下。
- actions：数组，见下。
- gaps：数组，每项 {description, blocking}，blocking为布尔。
- sections：报告自定义正文数组，每项 {heading, body}；8D由脚本自动补完整阶段，缺阶段显示待补证。
- analysis：对象，可含five_whys或fishbone，见下。

## 原因
{id, description, status, basis, phenomenon_ids, evidence_ids, verification}
status为reported / hypothesis / verified / rejected。
basis为source / inference。来源已有原因用source；新增待验证分析用inference。
phenomenon_ids引用facts中的id；evidence_ids引用evidence中的id。
verification为对象：{method, result, objective, evidence_ids}。客观验证材料引用编号放verification.evidence_ids；method/result为字符串，objective为布尔。
verified原因必须method/result非空、objective=true、验证证据非空、有对应现象。rejected原因必须证据非空。
reported只表示来源声明，不等于已验证；hypothesis必须在gaps中显示阻塞补证缺口（blocking=true），不能只给笼统警告。

## 措施
{id, description, type, basis, status, cause_ids, phenomenon_ids, owner, due_date, success_criteria, verification_method}
type为containment / correction / corrective / preventive。
basis为source / proposal。status为proposed / planned / implemented / pending_verification / verified。
owner/due_date/success_criteria/verification_method未知时填空字符串并在gaps描述。
每项至少关联一个原因或现象；corrective/preventive必须关联原因。
implemented/verified措施还需implementation_evidence_ids。
verified措施还需effectiveness：{method, result, objective, evidence_ids}，且客观验证字段完整。
source不表示已实施，状态仍须来源证明。

## 方法过程
analysis.five_whys：数组，{question, answer, status, evidence_ids}；status为reported/hypothesis/verified。
analysis.fishbone：数组，{category, causes}，causes为原因ID数组；空分支允许，不强行填原因。

## existing_only
causes.basis全部为source，actions.basis全部为source。analysis.five_whys不允许hypothesis；如果来源本来就是假设，把它记到reported原因/sections，明确“原资料中的假设”，而非新增。

## 可审阅条件
review_ready至少有一个verified原因，所有非rejected原因均verified，没有blocking缺口；选择five_whys时必须存在有证据的分析过程，选择fishbone时必须有至少一个关联原因的有效分支。脚本通过只表示结构满足，不代表批准/认证。draft/pending_verification允许所选方法尚待补齐，但必须保留警告与缺口。

## 运行
使用本次真实路径运行：
`python3 scripts/report_tool.py validate <案件JSON>`
`python3 scripts/report_tool.py render <案件JSON> --format md --output <新报告.md>`
`python3 scripts/report_tool.py render <案件JSON> --format html --output <新报告.html>`

输出文件不覆盖，已存在则使用新的版本名；请勿给未执行的命令写成功回执。校验成功的JSON写stdout；校验失败退出2，结构化错误及validation明细写stderr。渲染失败不输出报告。报告保留原因验证证据，以及措施实施证据和有效性验证方法、结果、证据引用。
