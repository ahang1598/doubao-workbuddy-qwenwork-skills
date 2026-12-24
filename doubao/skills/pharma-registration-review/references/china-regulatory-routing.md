# 中国监管信息查询路由

沿用用户的辖区、时点和资料限制；冻结材料题不因有查询Skill就额外联网。中国公开查询采用“查询规则 → 实际调用宿主搜索 → 读取官方原文 → 核对并回答”。宿主提供general_search时调用该工具；名称不同则按等价搜索/读取API的真实合同执行。没有专用数据库API不妨碍检索官方公开资料；有足够既有原文则复用，不能只运行离线计划脚本就宣布完成。

| 所问事项 | 复用入口 | 如何执行及接回 |
| --- | --- | --- |
| 中国药品批准、持有人、剂型规格、当前状态 | [drug-approval-search](atomic-skills/drug-approval-search/SKILL.md) | 读取其NMPA规则，用实际搜索/读取工具匹配官方记录，保留批准文号、主体、状态及日期；脚本中的openFDA只用于美国 |
| 中国器械注册、备案与型号覆盖 | [medical-device-registration-search](atomic-skills/medical-device-registration-search/SKILL.md) | 读取NMPA/省局分支，核注册/备案类别、完整证号、注册人、型号及明示状态/有效期；UDI与送达公告不能补证 |
| 中国药品说明书原文 | [drug-label-search](atomic-skills/drug-label-search/SKILL.md) | 实际可用医学搜索/说明书工具，或可追溯的官方/持有人原文；核产品、剂型规格、批准文号及版本。filetype仅按真实工具合同传入 |
| CDE受理、审评任务、默示许可、优先审评等 | [cde-public-info-search](atomic-skills/cde-public-info-search/SKILL.md) | CDE目录按当前授权调用computer_use_tool填写官方表单、提交并翻页，明确年度；按具体公示类型与受理号核对记录；不从过程记录推断上市批准或所有发补内容 |
| CDE指导原则、政策及注册要求 | [cde-public-info-search](atomic-skills/cde-public-info-search/SKILL.md) | 实际搜索并读取正式发布页及必要附件，分清征求意见、正式/试行版本、日期与实际条款；父流程判断适用性 |
| 中国药物临床试验CTR | [cde-public-info-search](atomic-skills/cde-public-info-search/SKILL.md) | 通过宿主搜索/读取工具定位国内登记平台原记录，保留CTR号、方案/产品/主体及更新日期；无索引命中不代表无试验 |
| 企业专属技术审评、发补文书 | 用户授权提供的申请人之窗原始记录 | 公开查询不替代企业记录，不自动登录、提交或联系监管机构 |

先看本轮实际可用工具，旧规则中的general_search、seed_medical_search只是工具名称示例；没有对应能力不声称执行。已有充分原文不重复检索；访问失败、动态正文未读或零命中均不作为官方阴性结论。

本包未提供稳定的中国注册数据库直连API。中国分支由模型按规则实际调用宿主搜索/阅读接口执行；缺工具、已搜索仅有线索、官方原文已读和当前状态已核实分别记录。浏览器UI仍须当前任务明确许可，不因新增路由而自动授权。
