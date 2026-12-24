# 离线工具合同

`python3 scripts/analyze_feasibility.py impact --input judgments.json --output new-impact.json`

输入JSON为`criteria`（有序且唯一的条款ID数组）和`records`数组。每条记录有去标识`id`及`criteria`对象，后者对每项条款显式给`pass/fail/unknown`，含义是该条要求的判定结果，已转换排除条款方向；工具不从年龄/病历自动判医学资格。重复ID、漏字段或非法状态报错。输出为汇总，不带个体ID：确认合格、尚未排除但含未知、逐项失败/未知、固定顺序筛损和移除条件情景。`newConfirmedIfCriterionRemoved`包括仅该条未知者，故同时给失败/未知分项；这是改变规则后的算术情景，不是新增医学合格者。未知不当通过或失败；多个移除收益不能相加。

`python3 scripts/analyze_feasibility.py forecast --input monthly.json --output new-forecast.json`

输入`candidateBasis`固定为`unique_available_in_active_period`；`months`每行需`scenario/site/month/active/candidates/capacity/evidenceRef/transitions`。`candidates`已反映活跃期间、当地季节、去重、竞争及可达范围；不要再乘相同调整。`capacity`是同期间可完成新增入组的容量，不是病床总量。`transitions`每项含唯一`name`、0–1的`conditionalRate`及`evidenceRef`，条件率的分母为前一步剩余者。引用可为真实来源ID或明确的内部情景假设ID，不以该字段存在证明已取证。关闭月份显式active=false且候选/容量为0；未知不能填0，先补证或不输出该情景的完整预测。

输入数字必须有限且非负，拒绝重复情景×中心×月份；输出为各步期望、容量限制及按情景总量，允许小数，不自动上取整或给置信区间。各中心转诊重叠、条件率与实际可达性、存量消耗及参数不确定性由前置研究核对；模型只是条件算术，不认证统计预测。输出路径须新建，保留原输入与SHA，不联网、不改源文件、不联系患者。
