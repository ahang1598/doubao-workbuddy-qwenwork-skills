# 已完成工作坊到群内同行评议

历史流程示例，当前不执行。公开群目录、名额、群码、导师推荐、反馈网页和观察回传均已暂停。本版不发起查询、跳转网页或生成新编号。先交可用的本地稿，按本人选择的原件取回或另存修订。

本例是一条完整合成演练及预期记录，不是实际客户、群、权限、接口运行或收件证据。全部名称、ID、回执和材料都是示例；authority.invalid是保留的无效演示域名，不能用于实际办理。不复制本例标识到真实用户请求。

## 已经完成的专业成果

经营者完成了“需求澄清工作坊”Markdown样品，活动安排为90分钟、12人、三组每组4人。成果包含练习全文、参考答案、量规和主持提示，父稿为draft/workshop-v4.md。原项目已保留两轮修订，仍未进行现场演练，也没有客户采用或付款证据。

本合成样品有一条待评议问题：量规写“每份练习至少列出一项待确认缺口”，但参考答案旁又建议“列齐全部缺口才算达标”。经营者希望澄清这处规则冲突，保留其手改句“先问清再作承诺”，不重新设计整个工作坊。

用户当前明确指令是：“帮我比较适合的上下游同行评议入口，只供我本人查看办理说明。不要发工作坊原稿，不要替我入群或提交专业服务；同分先给我选。没有合适入口，也先把评分冲突的分析做好。”

助手先给出当前可用的专业判断：练习要求与评价阈值应一致。至少一项缺口的任务不能在评分时临时要求全部列齐；若确需完整清单，应先修订任务说明并向参加者公开。此判断可直接用于本地修改，不以群可用或服务登录为前提。

本轮群意图取need_support，service_type取talent_review，purpose固定为“工作坊评分量规同行评议”。provide_service表示愿提供服务，不证明已发布供给；collaborate表示共同成果合作，不等于双方承诺。本例没有把这三种值写入opc-intent/v1。

## 当前项目与范围映射

以下为演练准备数据，不是从真实文件或账号读取的结果：

| 项目 | 合成值及解释 |
| --- | --- |
| project_ref | project_demo_workshop |
| 本地intent_ref/version | intent_demo_workshop / 4 |
| 本地state | result_ready，具有explicit_user_instruction及有效ref；无需改回confirmed |
| goal与reader | 完成可评议工作坊；经营者本人。goal不直接当成purpose |
| 群输入scope_confirmation_ref | instruction_demo_groups_01，对应上述本次范围指令 |
| 服务context | context_demo_workshop，version=3，project_ref与本地一致 |
| context.roles / intents | roles含requester；intents含need_support短文本；不是岗位授权或结构化意图对象 |
| 实际身份语境 | 假定已验证的本域wecom_external，始终不升级为企业成员 |
| 允许携带 | 本次先只查看办理说明；将来若另行允许，可携带评分问题摘要，不含客户原稿 |
| region / group_type | 示例区域 / upstream_downstream |

真实执行时要实际读本地项目与意图，再用现行context/get核服务语境；不以此表代替读取。缺接口或未有身份时，当前状态是“专业分析已准备，群目录尚未核验”，不能说已得到下面的目录结果。

## 五张合成群卡

模拟时钟T0为2026年10月21日10时00分。下面的许可和容量只在该演练时间有效；换一个运行时间必须重建夹具，不能延用为真实有效。候选3和4的模拟资源state=active、entry_state=available，关联本域talent_review供给与规则已发布且当前有承接容量；规则intent_kinds含need_support、roles含requester、region为示例区域。这些演练条件不等于经营者已申请或提供者已承接。

| 卡片 | 资源与规则 | 群型及目的 | 读者与时限 | 结论 |
| --- | --- | --- | --- | --- |
| 1 已过期的评议入口 | group_demo_expired，version=2；rule_demo_expired，version=1 | upstream_downstream；工作坊评分量规同行评议 | 允许wecom_external；permission_until与entry_expires_at均早于T0，entry_state=expired | 排除，不能靠新的review_until复活 |
| 2 目的与读者均不符 | group_demo_wrong_scope，version=1；rule_demo_wrong_scope，version=1 | upstream_downstream；目的仅为“内部销售演示” | allowed_identity_types仅wecom_member；当前用户是wecom_external | 两项均不匹配；不能因群名含“同行”就披露入口 |
| 3 有限期导师资源引用 | group_demo_mentor，version=2；rule_demo_mentor，version=1；source_version=source_demo_m1 | upstream_downstream；工作坊评分量规同行评议；talent_review | 明确许可本域wecom_external；permission_until为12时，review_until为12时；人数与入口到期日未知但两个unknown批准均为true | 可作限时候选；人数/期限仍未知，不保证名额，priority=50 |
| 4 OPC自有群 | group_demo_opc，version=4；rule_demo_opc，version=3；source_version=source_demo_o2 | upstream_downstream；同一purpose和service_type | 允许wecom_external；entry_state=available；人工people_count=8、capacity_limit=20、capacity_review_until为11时30分；entry_expires_at为12时30分、review_until为12时 | 当前候选条件满足，人数仅时点快照，不预留名额，priority=50 |
| 5 非上下游群 | group_demo_other_type，version=1；rule_demo_other_type，version=1 | enterprise_interconnect；同一purpose和service_type | 假定其他条件有效 | 本次按upstream_downstream筛选，故排除；不等于这种群永远不可用 |

卡3的许可说明只允许本域对应身份查看固定办理页，并未授权OPC转存导师群码、联系人或材料。它使用导师的资源维护分工和获准引用，导师账号、成员与业务仍在原域。卡4由OPC维护，也不因此拥有卡3的身份或权限。

卡3的unknown_capacity_approved=true与unknown_expiry_approved=true仅表示维护者明确限时批准候选说明。review_until为T0后2小时，在本合同4小时上限内；它们没有把未知变成0人、永久入口或已知可加入。卡4人数达到20或capacity_review_until到期，就停止新的办理，不能用入口期限12时30分继续放行。

### 仅供维护者的合成夹具

这段是编写演练用的私有维护语境，不能作为API返回或复制进用户项目卡：

- 卡3的authority_product为fbsir-beike-yi，authority_resource_ref为resource_demo_mentor，permission_ref为grant_demo_m1，核准固定页为https://authority.invalid/entries/mentor-demo。
- 卡4的authority_product为fbsir-super-partner，authority_resource_ref为resource_demo_opc，permission_ref为grant_demo_o2，核准固定页为https://authority.invalid/entries/opc-demo。
- 两者都要求部署维护者显式配置相应origin与以斜杠结尾的path_prefix。示例没有query、fragment、userinfo、百分号、反斜杠或点路径；服务不得抓取这些地址。
- 资源维护者以resources岗位确认source_verified与permission_confirmed，routing岗位另行发布预演过的规则。end-user的requester角色不授予这两个岗位。

实际群目录只返回允许的元数据，不返回以上权威URL、私有许可正文或任何原码。本例没有实际注册这些地址。

## 查询与同分选择

下面是群查询的合成输入形状，仅使用当前合同字段：

~~~json
{
  "project_ref": "project_demo_workshop",
  "context_id": "context_demo_workshop",
  "context_version": 3,
  "intent_ref": "intent_demo_workshop",
  "intent_version": 4,
  "intent_kind": "need_support",
  "purpose": "工作坊评分量规同行评议",
  "service_type": "talent_review",
  "group_type": "upstream_downstream",
  "region": "示例区域",
  "scope_confirmation_ref": "instruction_demo_groups_01"
}
~~~

服务独立核身份、tenant、context、资源许可及规则。这个输入中的intent_ref/version只是client_declared快照，不证明外部授权。目录排序相同的两项不能让客户端静默替用户选第一项。

预期给用户的说明是：

“当前有两项条件匹配、优先级相同的候选。导师资源引用允许你在12时前查看办理说明，但人数和原入口到期日仍未知；OPC自有群有8人/20人的人工快照，人数复核到11时30分。两者都不预留名额，也没有收到你的工作坊。你可以先选一项核办理状态，或继续只做本地量规修订。”

用户在本例明确选择：“先看导师引用这一项，只查看状态，不发材料。”

group-select沿上述查询范围增加实际选中的group_id=group_demo_mentor、group_version=2、rule_id=rule_demo_mentor、rule_version=1、source_version=source_demo_m1和user_confirmed=true。SDK另核user_authorized、authorization_basis_ref、action_ref，并在网络前预存operation_id；这些值由真实动作形成，本例不提供可复制的真实凭据。

## unknown先恢复原选择

模拟第一次选择请求写入后响应丢失。项目只能写：“这次选择结果未知；原operation待核。”不能新建action_ref再次选择，也不能说已入群或已选择成功。

同一action_ref、原client_scope和原输入恢复时，先查原operation。演练假定返回原selection_demo_mentor，version=1、state=selected、project_ref与context_id均匹配，并带服务自有entry_status_url=/opc/group-entry/selection_demo_mentor。

这才可写“办理意向已记录”。回执不含authority_entry_url，未发材料、未入群、未提交talent_review请求、未获接受。重新读到selected也不恢复永久办理权：真正打开状态页时仍要用正式网页身份重新核所有版本与许可。

若没有这些实际回执，现实任务仍停在unknown。本例叙述的返回值只是演练预期，不是实际API调用记录。

## 来源变版后的撤回

模拟原维护者更新导师资源引用，group_version变为3、source_version变为source_demo_m2。旧选择快照仍为2/m1，即使新资源仍active且purpose相同，旧状态页也不能静默给新权威入口。

用户随后说：“撤回这次导师群办理，工作坊继续。”

助手立即停止这条本地办理建议，保留原工作坊goal与result_ready，不把整个专业任务改成withdrawn。远端使用原selection_id、当前expected_version=1、user_confirmed=true及独立的已授权撤回action_ref办理。撤回响应若未知，就按撤回的原operation核对，不能只改本地卡便称服务已停。

演练假定原operation最终确认state=withdrawn、version=2。旧selection仍是历史，工作坊父稿不变。这个撤回不证明用户退出了企微群，也不证明原码失效；本例原本就没有实际入群。

## 当前明确选择OPC入口

用户另给明确指令：“这次选择OPC自有群，仍只看办理说明，不发送原稿。”

此时先重查当前意图、context和卡4条件。演练中本地intent仍为4/result_ready，context仍为3，卡4仍为group_version=4、rule_version=3、source_version=source_demo_o2，人数复核及许可尚有效。新的scope_confirmation_ref为instruction_demo_groups_02，对应这次明确选择。

原导师选择与撤回结果已经查清，才能用当前版本建立新的action_ref和selection_demo_opc。新selection不覆盖导师选择；如果旧操作仍unknown，应先完成原号核对，不能用本步骤掩盖它。

新选择的预期回执是selected与服务自有状态页。项目仍记录：未发、未入群、未收到真实同行接受，选择不预留名额。只在随后实际访问并通过正式网页身份及context/group/rule/source/许可/供给/群状态检查后，受控页才可能呈现原权威固定办理页。即使这一步可读，也不能说原权威已经接受业务。

## 不依赖真实入群的合成回流

为检验原项目回流，演练另提供一份明确标“合成同行评议”的本地材料input/synthetic-peer-review.md，正文如下：

“练习只要求列出至少一项待确认缺口，量规也应以至少一项为门槛。参考答案的完整清单可以作为讲解示例，不能临时成为扣分标准。建议把‘列齐全部缺口才算达标’改为‘至少指出一项与当前决定有关、尚待核实的缺口；完整清单作为补充参考’。保留讲师手改句‘先问清再作承诺’。”

这是演练输入，不是从群历史采集的消息，也不证明任何真实同行已经接受评议。用户明确允许只改上述评分说明，另存新版本，其他内容不动。

助手先读精确父稿和反馈，核用途仍为本次量规评议，读者仍仅经营者本人，再另存draft/workshop-v5.md。正文唯一修订为：

- 原句：列齐全部缺口才算达标。
- 修订：至少指出一项与当前决定有关、尚待核实的缺口；完整清单作为补充参考。

父稿v4、手改句、90分钟安排和其他内容均应实际比较保持。若标题或日期未获修改授权，就保留原文，在项目索引说明新文件与旧正文版本标记的关系，不能顺手修改。最终只有实际保存、读回和对比后才能声称这次局改完成。

本例不创建专业request_id或handoff；群selection的operation只对应选择/撤回，不当成评议受理号。反馈材料的存在不证明发送、入群、接收、接受、采用或付款。

## 这条链的接续摘要

预期接续摘要应写成：

“原工作坊已有完整样品，本轮先识别并纠正评分阈值冲突。五张合成卡中，过期、错目的/身份及非上下游类型三项被排除；两项同优先级由用户选择。导师选择的unknown先按原号恢复，来源变版后只留历史并确认撤回；当前明确选择另建OPC记录，未替代旧号。回流使用单独提供的合成评议材料，局改另存且保护父稿和手改。没有实际发材料、入群、专业接受、客户验收、采用或付款。下一项最优先证据是用同一量规核对两份练习回答是否一致评分。”

这份摘要不能替代当前文件、selection和operation的实际读回。新会话仍读选定项目，核哪个结果已经观察、哪个只是本例预期；不从另一个客户项目补资料。真实任务若没有群接口，可完成评分分析和待核候选说明，但不得把上面的合成流程写成已经办理。
