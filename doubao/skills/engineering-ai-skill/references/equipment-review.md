# 设备数量、型号与短结论

先按回路/系统独立识读图面实物，再读清单数量与原型号，避免反向凑数。跨层引用记录来源页、所接对象与物理楼层；能用独立回路区分的引用计入该物理对象一次，不能用型号相同合并不同实例。每一实物给唯一 ID；未读型号留空，候选实体不计为实物；设备表数量可读不代表型号可读。

用 [equipment_reconcile.py](../scripts/equipment_reconcile.py) 聚合已登记证据，不能依赖它识图。输入 JSON：
- `schedule`: `{id,group,label_state,model,quantity,locator}[]`，`label_state` 为 `readable/obscured/missing`；后两种的 `model` 必须为 `null`。位置写设备表页与行，数量为原表整数。
- `observations`: `{id,group,floor,locator,kind,label_state,model,identity_evidence}[]`。`kind` 为 `instance/projection/candidate`；实物必需身份依据；重复投影需 `instance_id` 指向实物。`floor` 用实物所在层或明确的“位置待核”，不是截图层。
- 可选 `comparable_groups`: 已证明范围一致、可统计该组图示标签的组。不能因总数相等就加入此列表。可选 `candidate_links`: `{schedule_id,observation_id,basis}[]`，只记录拟对应，绝不参加分类和求差。

运行 `python -B scripts/equipment_reconcile.py evidence.json --output reconciliation.json`。结果 `Match` 仅指该行图示编号计数相同；`LabelGap` 仅描述已标号数量差，不能称最终实物短缺；`NotComparable` 不显示差值；`Difference` 仅在同范围、无未分类对象/候选影响时表示数量差。组总量相等不等于逐型号一致，反过来也不能据表内冷量填补遮挡的型号。若回路尺寸/额定能力与表中参数匹配，可列参数层面的匹配线索，不改原始编号。

主表、分层小计和最终短结论只用同一份结果。送出前检查任何“全一致”“该台承担缺额”“短缺/缺项”的语句是否得到对应状态与证据支持；遇到待核条目，先说图与表的可读数量，再说对应未定和最小补件。项目不要求独立台账时，不重复交同一表。
