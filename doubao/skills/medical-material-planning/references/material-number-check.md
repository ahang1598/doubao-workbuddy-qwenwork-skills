# 回读成品后核数字关系

存在组内/组间对照、置信区间或多套议程时，依据已核原件和实际成品做相应计算。可运行下列脚本，或使用宿主等价的计算与文件回读能力；不能只检查两处抄了同一个数。

从原件先分清统计量、组别、样本、观察期、单位和方向，再读最终表格及邻近脚注，逐格对应。组间差异单独列；比率与差值、变化值与减少幅度不能混列。估计值与其区间不相容时先回原文查定义，不能自动翻转符号。每个正式备选议程单独加总，讨论占比使用实际分配的时长与明确分母。

脚本实际读取最终文件、核SHA和登记摘录，再计算登记项；它不会发现全部数字，不识别表格视觉列位，也不证明医学语义或来源正确。成稿中主张的发现与取证仍按claim-source-review.md；实际页的列位与脚注仍须查看。记录只留工作区，不默认新增用户附件。

```bash
python3 scripts/check_material_numbers.py --manifest numeric_checks.json --report numeric_check.json
```

内部清单包含最终文件及真实摘录。下例仅示字段，不是医学证据：

```json
{
  "artifact": {"path":"final.txt", "sha256":"实际SHA256"},
  "checks":[
    {"id":"table-difference", "kind":"estimate_ci", "locator":"表1组间差异列", "quote":"成品中实际存在的含估计值和区间的短句", "estimate":-4, "lower":-6, "upper":-2, "measureType":"between_arms", "columnType":"between_arms"},
    {"id":"safety-scope", "kind":"result_scope", "locator":"安全表及脚注", "quote":"成品中实际存在的含样本和观察期的短句", "sampleText":"该结果实际分析样本", "windowText":"该结果实际观察期"},
    {"id":"agenda-option", "kind":"duration_total", "locator":"备选方案", "quote":"成品中实际存在的全部环节时长", "minutes":[10,40,40,10,40,40,30,10], "expectedMinutes":220}
  ]
}
```

数字必须来自登记的真实成品摘录；不以内部清单补充成品中缺失的样本/观察期。可选的`discussionMinutes`、`discussionBaseMinutes`与`claimedDiscussionRatio`用于核讨论占比，比例填0到1，分母含不含茶歇按实际说明。区间检查中`measureType`与`columnType`可为`within_arm`、`between_arms`或`event_rate`，应忠实登记实际表头与原统计量，不为通过检查改标签。

发现问题修改真实成品，再更新SHA并复查受影响项；不能只改检查清单。无法取得原值的项目保持可见待核，并交付能完成的部分，不把脚本通过说成整稿已通过医学或发布审批。
