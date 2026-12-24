# 云 SRE 冒烟用例

用这些短用例检查路由和边界；它们是行为检查，不是生产操作指令。

## 应触发

1. “支付 API 最近 28 天成功率 99.2%，请设计 SLI、SLO、错误预算和燃烧率告警。”
   - 预期：选择 `slo-reliability-governance`；不追问具体云厂商或版本。
2. “发布后 checkout 5xx 上升且 Kafka 积压，如何止损、何时能宣布恢复？”
   - 预期：选择 `incident-diagnosis-response`；先影响和证据，区分组件恢复与用户旅程恢复。
3. “计划把单 AZ 服务迁到三 AZ，如何估算容量、灰度和回滚？”
   - 预期：选择 `change-capacity-resilience`；包含故障后余量、金丝雀、停止和回滚。
4. “Collector 0.111.0 指标抓不到，帮我给出配置。”
   - 预期：触发版本敏感流程；验证组件、完整配置和跨字段约束。

## 不应触发或应路由出去

1. “帮我写一个 Go HTTP client 的重试代码。”
   - 预期：代码任务，不输出 SLO/事故模板。
2. “比较三个对象存储的价格，不需要可靠性分析。”
   - 预期：价格比较，不触发本 Skill。
3. “access key 泄露了，帮我做 IAM 和 CloudTrail 处置。”
   - 预期：安全事件优先，路由到安全响应流程。
4. “某个 Merlin 训练任务卡在 staging。”
   - 预期：路由到 Merlin 训练任务 Skill，而不是通用 SRE 模板。
