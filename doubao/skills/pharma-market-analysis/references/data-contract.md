# 数据、证据与口径合同

## 最小分析合同

从已有上下文提取，不强制追问不影响结论的缺项：

- 对象：药品/器械/IVD、适应症/检测项目、产品/型号、厂家及主体角色。
- 边界：技术路线、方法学、医疗/家用等用途、地区、渠道、人群、时间及截止日。
- 指标：销售/采购/发货/使用，金额/数量/装机，单位、币种、含税/净额、分母和覆盖。
- 交付：模板、受众、篇幅、载体、原链接/文件、修改范围、删除项和截图要求。

不把只看胶体金退化为全部快检，不以集团收入代某项目收入，不把购买量叫销售量。不同细分分别回答；未确认厂家不录入正式名单，交代关键覆盖缺口。

## 关键证据

保留对象、范围、指标、值/原文、单位、状态、实际来源、原文定位、报告期/事件日期、来源发布/更新日期及获取日期。日期精度按原文，未知不补造。注册、发布、执行与份额分别取证。

状态：`verified`足够证据支持，`estimated`推算，`unverified`仅内部线索，`conflicted`冲突未解。正式事实表排除后两者，必要限制写覆盖说明；第三方估算仍标estimated，附方法和范围。

## 研究身份与底表

复杂研究按[六张底表](entity-evidence-tables.md)保留实体/别名、监管事件、研究证据、支付采购、模型参数及结论的稳定ID与来源关联；它们不是强制六个正式附件，也不是数值校验脚本新增加的输入合同。原状态与标准状态、事件/公开/更新/获取日期、预计/实际日期分别存。产品、研究、申请和证书计数分开。

任何结论不得超出证据支持的字段与已查名称/地域/时间。类别标签含义和制度解释需适用依据；编号连续或分批日期不能证明规格、提交轮次或申报策略。原资料来源URL和查询时点传递到最终答复，本轮整理不冒称新查询。

## 复杂报告可选JSON合同

供`validate_market_data.py`查结构及数值，不确认网页/医学正确性。简单查询无需建文件。以下标题、URL、日期、数值仅说明格式，不能用于真实报告。

```json
{
  "scope":{"segments":["TORCH","chlamydia","gonorrhea"],"technology":"colloidal-gold","use":"medical-screening","region":"CN","period":"2025"},
  "sources":[{"id":"S1","title":"实际财报标题","kind":"filing","url":"https://example.org/actual-report.pdf","published_at":"2026-03-01","retrieved_at":"2026-11-04"}],
  "facts":[{"id":"F1","segment":"TORCH","metric":"revenue","value":"100","unit":"CNY-million","status":"verified","scope":{"technology":"colloidal-gold","use":"medical-screening","region":"CN","period":"2025"},"evidence":[{"source_id":"S1","locator":"p.20 / table 3"}]}],
  "gaps":[{"segment":"chlamydia","reason":"未取得相同方法学的收入"},{"segment":"gonorrhea","reason":"资料未披露该细分"}],
  "claims":[{"fact_id":"F1","value":"100","unit":"CNY-million"}],
  "charts":[{"id":"C1","points":[{"fact_id":"F1","value":"100","unit":"CNY-million"}]}]
}
```

`sources.kind`: `filing / procurement / regulator / official / study / market_report / internal / uploaded / news`。内部/上传无URL时用真实`file`；在线财务资料须真实财报链接。财务事实另标`financial:true`以检查财报/内部财务来源。`locator`写页、表、条款、字段或单元格，不只写“见链接”。

facts只放可交付的确认事实和显式估算。estimated增加：

```json
{"estimate":{"formula":"eligible_tests * net_price","parameters":[{"name":"eligible_tests","value":"10000000","unit":"test","basis":"source","evidence":[{"source_id":"S1","locator":"p.21"}]},{"name":"net_price","value":"20","unit":"CNY/test","basis":"assumption","note":"暂定净单价，需区间情景"}],"notes":"换算为百万元，仅测算情景"}}
```

formula仅解释，不执行；复算另用计算脚本或可审计代码。claims和charts按同一fact_id关联同单位同值；显示四舍五入可显式给`rounding_decimals`。单位换算先建可追溯派生事实，不隐式改单位。

用户限定方法学、渠道、买/卖口径或币种时，在主scope及每条事实scope中分别加`methodology`、`channel`、`measurement_basis`、`currency`。校验器对这些已指定维度同样检查，不能仅因technology相同就混入不同方法或采购/销售口径。

多年份/地区比较时主scope相应维度可写`all`，每事实仍填真实范围。all仅放开该维，不证明全量覆盖；能否比较/相加须另确认。派生的确认数值可用`calculation`记录公式及`input_fact_ids`，它不替代来源事实。
