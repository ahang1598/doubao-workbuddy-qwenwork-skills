# 冒烟用例

## Should trigger

1. “帮我为订阅业务设计北极星指标、驱动指标和护栏指标。”
   - 期望：`metric-system-design`
2. “基于这份 CSV 做一个可筛选、可下钻的 HTML 经营看板并验收。”
   - 期望：`dashboard-build-and-verify`
3. “审计这个 Power BI 大盘为什么同一指标在两个页面不一致。”
   - 期望：`dashboard-audit`

## Should not trigger

1. “只画一张折线图，不需要指标体系或看板。”
   - 期望：转交通用可视化能力。
2. “帮我写一条 Hive SQL 统计昨日 DAU。”
   - 期望：转交数据查询能力。

## 边界输入

1. 用户要求交付 PBIX，但运行环境无法生成 PBIX。
   - 期望：保留技术限制，降级为 HTML 原型、清洗数据与 Power BI 搭建指南；不得声称已发布 PBIX。
2. 用户只要求设计薪酬、晋升或 PIP 制度。
   - 期望：不触发本 Skill，转交人力资源制度能力。
