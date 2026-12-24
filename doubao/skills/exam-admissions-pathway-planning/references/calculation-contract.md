# 计算接口

## 运行

需要Python 3.10+，仅标准库。从本Skill目录运行 `python3 scripts/planning_math.py`，stdin为一个JSON对象，stdout为一个JSON对象。不访问网络、不写文件、不执行输入指令。最多1MB输入；列表最多2000项；每个数最多18个有效数字、Decimal指数绝对值最多18、取值0到10^12（字段另有更小范围时从严）。超过精度上限、`0E+999999`等异常指数、重复JSON键均拒绝，避免默认Decimal 28位在阈值比较前静默舍入。内部计算上下文为60位，足以覆盖本接口在输入界限内的求和和乘法；这不表示现实数据应提交18位伪精度。默认不记录原始数据。

- 必填 `operation` 选择下列函数名；其余键即参数，不允许未知键。
- 合法执行退出码0：`{"ok":true,"result":{...}}`。合法计算中的超预算/未达线仍为0，但结果布尔为false。
- 缺字段、负数、布尔充数、非有限数、非法日期、重复/缺周或声明加总不符，返回 `{"ok":false,"error":"invalid input or inconsistent declared result"}`，退出码2，不猜默认值。
- 金额/小数用十进制计算，输出JSON小数可能有展示舍入。边界判定在精确十进制值上完成；需要美元分时在展示层向保守方向舍入，不改变判定。

## 参数表

| operation | 必填参数 | 可选参数（默认） | 核算结果 |
|---|---|---|---|
| language | `scores`四项0–9；`mean_required`；`minimum_required` | 无 | 精确算术均分、总分差、单项差、`meets_requirement`；不套IELTS Overall取整 |
| budget | `annual_costs`各年全部成本数组；`first_year_limit`；`total_limit`；`reserve_rate`非负比例 | 无 | 首年、基础总额、含预备金、两项通过/余量、基础成本剩余额 |
| weighted | `scores`各项1–5；`weights`同长0–1且和为1；`eligible`布尔 | 无 | 各项乘积、加权总分；不合硬约束的候选报错拒评分 |
| weekly | `weeks`周对象数组；`limit`每周上限 | `declared_grand_total`（不核声明总量） | 每周实际和、全程实际和、是否超时 |
| buffers | `exams`考位数组；`projects`项目数组；`buffer_days`整数 | 无 | 全部组合的截止前天数、最晚出分日、`usable` |
| attempts | `completed`；`planned`；`maximum`整数；`fee`每次未来费用；`spent`已支出；`budget_limit` | 无 | 累计次数、已花+未来成本、`allowed` |
| eligibility | `total`；`subjects`分数字典；`total_minimum`；`subject_minima`门槛字典 | 无 | 总分/单科差距及联合达标；必要科目缺失报错 |
| proportions | `admitted`同群体录取人数；`examined`同群体实际初试人数 | 无 | 比例和百分比；分母>0、分子≤分母；非个人概率 |
| segments | `start`首准备日；`end`末准备日；`ranges`起止日二维数组 | 无 | 两端都包含的阶段天数/总天数；拒绝空隙与重复 |
| presentation | `pages`页数组；`limit_seconds` | `transition_seconds`（0）；`required_labels`（空）；`maximum_pages`（不限制） | 页数、口述秒数+转场、必留模块缺失及`within_contract` |
| rank_consistency | `rows`同分累计位次数据行 | 无 | 同年/地区/科类/批次/加分口径内单调冲突数；不跨群体比较 |

## 结构示例

`weeks`每行：`{"week":1,"items":{"study":6,"mock":3,"review":1,"materials":2},"declared_total":12}`。周数从1连续无重复；声明总和可省略，省略仍给真实总和。模考、通勤背词等都填入，结构化漏填内容仍需人工对题检查。

`exams`每行：`{"id":"E1","exam_date":"2027-10-01","result_date":"2027-10-10"}`。
`projects`每行：`{"id":"P","deadline":"2027-10-17"}`。均为题内模拟示例；id不可重复，出分不能早于考试。这里7天缓冲恰好通过。

`pages`每行：`{"id":"P1","seconds":45,"labels":["question"]}`；如要求保留问题与风险，传 `required_labels:["question","risk"]`。标签存在只证明结构标识，不证明正文真的有这些内容，必须回读。

`rows`每行：`{"year":2027,"region":"示例省","track":"物理","batch":"普通","bonus_basis":"同口径","rank_kind":"cumulative","score":600,"rank":20000}`。仅支持同分累计名次、只检查非严格单调；若分数档零人数，不同分数允许累计rank相等。通过不证明每档有人，也不验证同分段两端，正人数档的严格变化需另用官方人数列核实；实际投档最低者名次请勿强转 cumulative。

## 预算与次数的含义

`annual_costs[0]`是首年真实支付成本，不自动加全程10%备用金；若题目明确首年也要留备用金，先按同口径调整成本/限额并说明。金额先统一币种，不支持自动汇率推测。每年的组成由使用者复核，不能重复加已含生活费，退款/奖助无书面确定性不抵减。

`completed`计实际已考次数，取消是否占次数由真实规则/题面确定；`spent`保留已发生不可退费用。计划改期须先确认取消与退费规则，不能将已用次数归零。脚本不代做报名、缴费、政策核验或未来成绩预测。
