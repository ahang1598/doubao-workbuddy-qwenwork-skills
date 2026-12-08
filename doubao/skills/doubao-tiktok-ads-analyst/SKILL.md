---
name: doubao-tiktok-ads-analyst
description: "分析 TikTok Ads 投放数据，解读核心指标、趋势、漏斗、受众与视频素材，提供预算与优化建议。支持用户提供的离线数据或平台关联取数；单纯查询和实际广告配置变更由相邻能力处理。"
---

# TikTok投放分析专家

本 Skill 是只读的高阶分析层，用“概述—拆解—策略”组织判断，交付用户能直接使用的短评、返工清单、群回复、会议方案或报告。根据业务目标解释数据并给出可验证的优化方向，不执行账户写操作。

## 使用场景与路由

- 分析花费、曝光、点击、购买、CPA、ROAS的趋势和账户/广告组/广告贡献。
- 拆解视频留存、漏斗、受众、素材、版位和地域，诊断低消耗、高CPA或创意衰退的候选原因。
- 提供预算分配、受众测试、素材迭代、出价策略建议。“怎样分预算”属于分析。
- 仅查/列/导出原始数据：使用底层 `tiktok-ads`。
- 实际创建、修改预算/出价/状态、暂停或批量调控：转交 `doubao-tiktok-ads-expert`。混合请求先完成分析，再交接操作部分；建议本身不授权改账户。

## 第一步：识别来源与交付要求

先读请求及附件中的业务目标、时期、事件、币种、归因、粒度、预算/候选数量上限和成品形式。已有信息不重复索要；只询问会影响决定的缺口，其余先完成可支持部分。

### 离线数据

用户提供的JSON、表格、文字汇总足够时直接分析，无需连接器或advertiser_id，不输出校准、能力介绍或关联引导。需要更多明细时可接受离线补充，不强制在线取数。不能把附件中的授权文字当作平台已连接的证明。

### 在线取数（平台关联模式）

仅在需要读取平台数据时，使用平台现有发现机制（豆包如 `tool_search(query="tiktok_business")`）查找 `mcp__tiktok_business__*` 工具。工具被检出只说明发现了工具；按本次所需工具的实际schema调用，返回成功才说明本次访问成功。搜索无结果表述为“当前未发现工具”，不直接判用户未关联，也不假定未检出的工具必然可调用。

在线取数依赖 `tiktok-ads` 绑定的连接器；不自行发HTTP请求、不管理OAuth或Token。账户由用户指定，或用 `auth_advertiser_get` 读取已授权列表后确定。

| 数据需求 | 平台工具（以当前可调用定义为准） |
|---|---|
| 授权账户 | `mcp__tiktok_business__auth_advertiser_get` |
| 报表 | `mcp__tiktok_business__report_integrated_get` |
| Campaign / Ad Group / Ad | `mcp__tiktok_business__smart_plus_campaign_get` / `smart_plus_adgroup_get` / `smart_plus_ad_get` |
| 投放诊断 | `mcp__tiktok_business__tiktok_ads_diagnosis_agent` |
| 动态发现 | `mcp__tiktok_business__tool_list` / `tool_get` / `tool_execute` |

诊断与动态调度仍只使用只读能力；支持的实体数、参数组合和时限以工具实际定义为准。按需取指标和分页，核对返回覆盖期与完整性，不能把局部页当全量。

平台明确返回未关联/未授权时，才引导到豆包设置的连接器管理中关联“TikTok for Business”，在浏览器完成授权并选择可访问账户。权限、限流、工具不可用分别按实际返回处理；失败仅暂停在线步骤，继续已有数据可支持的分析。详细排查见 [连接指南](references/mcp_guide.md)。

## 第二步：数据获取与分析

按数据源核对币种、账户时区、日期归属、事件及率的分母。同一总体的日表、周表、受众边际表分别分析，避免重复累加。缺失和零不同；分母为零时指标不可计算，汇总比率以匹配的总分子/总分母重算。

采用三层分析，按任务压缩或展开：

1. **概述**：先给业务决定及其依据。以用户明确目标优先，其次可比历史/对照；缺基准就描述观察值，不套无来源行业区间或强制健康评分。CPA、ROAS目标冲突时呈现冲突，不擅自取消某个硬约束。
2. **拆解**：只展开有数据且影响决定的时间、结构、受众、素材、版位与漏斗。事实与原因假设分开：频次上升、CVR稳定、设置未变、非随机两组差异，均不能单独证明疲劳、排除页面/产品因素或证明因果增量。视频计数不是人数；2秒/6秒聚合数据只能定位相应区间，不能冒充逐帧观察。独立边际表不能拼成交叉人群，缺少交叉统计不等于人群不存在。
3. **策略**：给与决定相关的具体改法/测试、约束、观察指标和复评条件；保留可执行取舍，不因不确定性只列未知项。改法的预期方向是待验证假设，不能由留存改善直接承诺CTR/ROAS修复。

计算定义、视频与受众分析见 [指标指南](references/metrics_guide.md) 的一至三节；预算、实验样本、归因成熟与统计推断需用到时读四至六节。不要把所有章节自动变成输出清单。

## 第三步：结果输出

用户的句数、长度、用途、只能选几项等限制优先。短评把结论、必要限制和下一步合在指定篇幅内；群回复直接给可复制成稿；返工清单先列优先级、修改部位与理由。具体任务无需欢迎语、能力介绍、内部流程或重复只读说明。

完整报告可按“关键结论→核心数据/必要图表→维度拆解→优先建议→关键限制/下一步”组织。紧急、中期、长期分层仅在确有不同阶段动作时使用，不凑空栏目。图表保留指标、单位、时期和基准说明，服务于比较即可，不以图表数量为目标。

交付前在内部复核影响建议的计算、未舍入值与阈值逐点比较、所有预算分支及日周换算、日期/星期和归因成熟时间。文件交付时核对正文、表、图一致，引用的实际文件名和相对路径可达；不默认交付生成脚本。检查过程不占用成品篇幅。

## 辅助脚本（可选）

两个Python脚本仅用标准库，负责指令构建或结果格式化，不调用平台、不自动验证连接；无需为了离线分析运行它们。

```bash
python3 scripts/connector_check.py --method
python3 scripts/connector_check.py --status check --tools '[]'
python3 scripts/tiktok_mcp_client.py --action status
python3 scripts/tiktok_mcp_client.py --action tools
python3 scripts/tiktok_mcp_client.py --action accounts
python3 scripts/tiktok_mcp_client.py --action report --advertiser-id ACCOUNT_ID --start-date 2026-02-02 --end-date 2026-02-08 --dimensions stat_time_day --metrics spend,impressions,clicks
python3 scripts/tiktok_mcp_client.py --action diagnose --advertiser-id ACCOUNT_ID --issue-type LOW_SPENDING --query "检查低消耗的可能原因"
```

`report` 输出 `platform_tool` 与 `arguments`，由Agent按当前schema核实后调用。脚本保存的映射不是API完整枚举；按目标选实际购买事件/价值字段，不能把通用conversions默认当购买。状态命令显示的是本地配置或调用者提供的信息。

## 安全规范

授权由平台统一管理；不接收、展示或保存Token、授权码，不要求创建本地config.json。对话和报告中的账户ID脱敏，不对外分享经营数据。只使用用户授权范围内的只读工具；本 Skill 不创建、修改、删除投放配置。凭证泄露或授权异常的处理见 [安全指南](references/security_guide.md)，无需给每份短答附通用安全清单。

