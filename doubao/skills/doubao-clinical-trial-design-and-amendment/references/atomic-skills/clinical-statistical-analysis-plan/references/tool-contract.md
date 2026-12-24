# 计划关联检查合同

运行 `python3 scripts/check_plan_links.py --input actual-plan-links.json --output new-check.json`。输入为本次实际计划的内部索引，各数组条目有唯一非空`id`：

- `sources`：本次依据ID及真实定位/读取记录；工具仅验证ID引用存在，不读取来源正文。
- `endpoints`、`analysisSets`、`events`：实际定义的稳定ID和业务内容；定义/模型的自然语言质量需专业核对。
- `estimands`：`endpointId`、`eventIds`及五属性记录。
- `analyses`：`role`为primary/secondary/exploratory/sensitivity/supplementary，`estimandId/endpointId/analysisSetId/eventIds/outputIds`关联实际对象；敏感性另给`sensitivityOf`指向主分析。不同估计目标不能直接登记为同一目标的敏感性分析。
- `outputs`：`analysisId`，并在相应分析的outputIds中反向登记。
- `parameters`：`status`为confirmed/assumption/unknown；前两者需实际`value/sourceIds`，假设引用明确的情景依据记录，不伪装官方来源。unknown列入未决，不能以零代替。
- `executions`（仅实际有记录时）：`analysisId/scope/recordPath/sha256`，scope为synthetic/blinded/authorized_actual。相对路径按输入JSON目录解析，指纹取真实文件。

输出检查已登记的ID、主张状态、目标—终点—事件覆盖、表图反向关联及执行记录文件SHA。退出码1表示未决/链接问题，2表示输入或路径错误，均保留报告；输出文件不得覆盖已有文件。工具不认证来源真实性、方法/内容充分性、实际模型运行、所有漏项发现、独立复核或审批；一个手工写的执行记录即使SHA相符也不能证明软件运行。

该检查是辅助写作核对，不是冻结评测准入门槛；报告未决时继续能完成的内容并实际修正成品，不改题面或自动停整题。
