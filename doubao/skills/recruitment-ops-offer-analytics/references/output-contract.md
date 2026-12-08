# 交付与内部结构

## 对用户呈现

- 单一政策问答：直接结论、原文支持的理由及必要条件；无需另写“可复制答复”重复一遍。
- 周会：快照时间与范围、核心卡点表（负责人、停留、时限、动作）、必要的条件预测或指标。来源就近标注，建议时间明确为建议；有用户需求时给宣读稿。
- Offer：完整候选稿与内部说明分开；摘要、薪酬表与正文采用相同审批限定。仅写稿无需新增发送确认流程。
- Accepted 交接：候选、岗位／经理、签回版本及日期、报到日、材料依赖和跟进方即可；据转述起草时在来源处说清，未知字段可留空，不冒充原件核验。
- 指标解释：给算式、分母含义、快照与变化条件；不把接受等同实际入职或HC达成。
- 缺口就近标明，或集中列实际影响本任务的项。归档确需追溯时再加“结论／依据材料／核验状态”表；只知道提问方转述就这样写，不补造来源角色和日期。

不输出内部路由、机器状态、哈希、工具文件名、完整性自评。风险章节仅在有实际风险需集中处理时增加；简单制度解读不自动附法律免责声明。

## 内部结构（仅在需要机器接口或复杂归档时）

`artifact_type=recruitment_ops_decision_pack`；`artifact_state` 沿用 ready、degraded、intake_required、confirmation_required、routed、stopped。状态只表示本次交付／动作，不能据此推断业务审批、接受或入职已完成。

可用字段：mode、complexity、executive_summary、frozen_scope、capability_slots、claim_ledger、recruiting_policy、pipeline、offer、warming、recruiting_metrics、accepted_handoff、actions、confirmations、audit、limitations、next_steps、routing。仅保留本任务适用项，不为完整键集填 null。草稿完整与可发送是不同条件。

复杂 claim ledger 保留 claim、类型、对象、时点、单位、实际来源及核验状态；若调用脚本的 pipeline/offer 模式，按脚本现有 CLAIM_FIELDS 组装。source_tier 是输入对来源的描述，不代表脚本认证。工具结构检查通过不能将用户转述升级成 primary 原件核验；有疑义在业务正文降格说明。

工具输出 full/compact 是内部计算记录，`source_verification` 标识其不独立核验来源；不当作新增业务证据。artifact gate 仅证明两份内部文件一致。缺关键字段不应 ready；字段齐、只写草稿可 ready，但审批仍可 pending，发送权限仍可 false。

路由只在目标真实可用时调用；若宿主没有相邻 Skill，说明边界并提供最小交接信息，不虚构已路由成功或公司没有相应流程。
