# 任务规则节选

用于本子任务涉及下述内容时的专业核对。执行入口、任务范围与交付选择以本目录的 SKILL.md 为准；来源中的旧工具名按当前环境实际可用能力匹配。

### WHO IVD 与 NMPA 的型号级联结

跨 WHO 与 NMPA 的结论以“一个 WHO 产品代码/型号对应一条证据行”为最小单位。WHO 侧优先从 [WHO 当前已预认证 IVD 在线名录](https://extranet.who.int/prequal/vitro-diagnostics/prequalified/in-vitro-diagnostics)和 [WHO IVD 公开报告](https://extranet.who.int/prequal/vitro-diagnostics/prequalification-reports/whopr)取证。证据底稿每行至少保留：WHO Product ID/PQDx 编号、原始 `Product Code`、产品名、制造商、名录观察、`Regulatory Version`、预认证年份、WHO 资料日期/获取日期和官方链接；NMPA 注册证号、产品名、注册人、覆盖的型号/规格/包装规格、页面明确展示的状态/有效期、核验日期和官方链接或查询入口。聊天比较表保留产品身份、关键匹配字段及状态，官方依据用相邻角标承载，不单设长链接列；用户明确要求完整核验底稿时再展开。

每行分开输出两个判定轴，不能把身份关联和当前效力压成一个 `exact match`：

1. `identity_linkage`：`exact_direct`（NMPA 官方记录直接出现 WHO 的原始产品代码/型号）、`exact_official_bridge`（NMPA 官方注册附件、核准说明书或官方 UDI 记录明确把原始代码映射到同一注册证）、`related_only`（仅同企业、同品牌、近似产品名或同类技术）、`not_verified`。
2. `nmpa_status`：`current_verified`（NMPA 官方当前记录明确展示当前状态或有效期）、`historical_or_expired`（官方资料只支持历史获批、已过期、注销或撤销）、`not_verified`。

型号关联还必须满足 WHO 制造商与 NMPA 注册人一致，或有官方文件证明主体法律关系及对应产品范围。原始产品代码必须保留；大小写、空格和 Unicode 连字符的规范化只用于发现候选，不能单独建立关联，更不能用系列名、品牌名或语义近似替代。

只有 `identity_linkage` 为 `exact_direct` 或 `exact_official_bridge`，且 `nmpa_status=current_verified`，才能陈述“该 WHO 所列型号已在中国注册且当前有效”。官方 UDI、注册附件或核准说明书可以证明其明确记载的型号身份映射，但不能单独证明当前有效；批准文件送达、第三方报道、同一技术平台或同系列其他型号不能补足型号关联。

WHO 当前在线名录命中写“截至本次获取日期，该条目出现在 WHO 已预认证 IVD 名录中”；仅有历史文件则写“出现在日期为 X 的名录中，当前名录状态未核验”。`Regulatory Version` 是监管版本字段，预认证年份是年份字段，二者都不是通用 `Active` 状态。WHO 明确暂停、撤列或仅供历史参考时按原文报告，不能据此证明中国注册。

证据成立与链接可分享性分开判断：必须实际读取官方记录及支持字段，搜索摘要或查询入口本身不能形成型号/状态结论。优先给稳定详情页；官方动态查询没有稳定详情 URL 时，给有标题的官方查询入口、精确记录编号、核验日期和“未取得可分享的直接记录页”说明。缺少稳定详情 URL 是交付限制，不自动推翻已经实际读取的官方事实。
