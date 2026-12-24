# 本地交付与历史记录

普通专业对话和首稿不要求Node、CLI、登录、服务或项目。需要本地项目/文件辅助时，助手可按需使用本包原生辅助脚本；用户无需填写技术字段。`opc-client.cjs capabilities`和`status`为离线本机检查，无需登录或联网；它们只说明本机能力/配置，不证明服务在线、身份有效、事项已受理或已送达。

```text
node "<技能>/scripts/opc-project.cjs" init|resume|intent|inspect-legacy|events --project "<选定项目>" --input "<项目内JSON>"
node "<技能>/scripts/opc-delivery.cjs" generate|patch --project "<选定项目>" --input "<项目内JSON>"
node "<技能>/scripts/opc-delivery-check.cjs" --project "<选定项目>" --input "<项目内JSON>"
node "<技能>/scripts/opc-client.cjs" capabilities|status
```

`resume`不需input。客户端代理/Node条件按`capabilities`提示执行，不关闭TLS验证。Hook脚本只由宿主触发，绝不手动调用以冒充宿主证据。

## 本地项目与意图

init输入形状：`{user_selected_project:true,goal:"本次目标",reader:"本人",basis_ref:"实际指令引用",local_event_recording:false}`。只有实际选定的项目才可填true；本地事件记录默认关闭，明确选择后才能开启。

intent输入形状：`{expected_version:0,state:"confirmed",goal:"本次目标",reader:"本人",confirmation_basis:{kind:"explicit_user_instruction",ref:"实际指令引用"},unresolved:[]}`。第一次版本0，后续从读回取当前版，不能猜。模型提案用proposed，不能假填本人确认。已确认同用途字段可用`existing_same_purpose_confirmation`，当前来源、读者、目标和有效性仍须核。

`.opc/project.json`和`.opc/intents/`是选定项目的最小辅助记录，不是全局画像或授权凭证。resume只给该项目已保存记录，服务状态未查询、采用未观察不能升级。inspect-legacy只读明确files集合；不迁账号、权益或权限。

停止后续本地Hook记录可用events：`{enabled:false,user_confirmed:true,basis_ref:"实际撤回指令引用"}`。历史事件留存、已发服务材料和当前用途是不同问题；不声称一个本地开关收回全部外部数据。

## 文件生成与局改

generate JSON形状如下。尖括号由实际读取值替换；字段确认须有用户有效指令/材料依据，不能为通过校验补造。

```json
{
  "artifact_ref": "research_sample",
  "version": 1,
  "reader": "本人",
  "formats": ["md", "docx"],
  "draft": "draft.md",
  "sources": [{"path":"draft.md","sha256":"<实际64位摘要>","allowed_readers":["本人"]}],
  "reader_review": {"confirmed":true,"basis_ref":"<实际读者依据>"},
  "private_markers": []
}
```

来源数组包含实际获准来源及草稿本身；先从允许来源写新草稿，再登记其读者，不能把私用原稿直接改allowed_readers来绕过语义审阅。source hash变化即重新读当前文件。

patch沿用上述字段，增加`parent:{path:"outputs/research_sample-v001.md",sha256:"<实际摘要>"}`、`replacements:[{before:"唯一旧文字",after:"指定新文字"}]`、`user_edit_anchors:["必须保留的实际手改原文"]`。父稿也须在sources内。只接受经字节往返核验的UTF-8 Markdown基线，保留未替换部分的BOM、CRLF和尾部空白，不猜测转换其他编码；不声称可编辑任意原DOCX。原DOCX手改应先实际读取并用支持该格式的宿主工具处理。

Markdown局改必须直接调用patch，不先编辑父稿再调用generate。助手自行从只读父稿准备JSON；每个before须唯一，替换范围不能顺带扩到标题、版本或状态。patch回执含`parent_readback:{path,before:{bytes,sha256},after:{bytes,sha256},unchanged}`；新稿的实际字节和SHA在files内。父稿读回失败时after为null并有error；变化或不可读均返回`parent_original_changed`及带失败状态的partial_result，已生成文件保留待核，不自动恢复父稿，也不报告交付成功。前后快照不构成并发锁；助手还须读回并核允许片段之外的内容。已有有效范围内可记录版本映射，不能擅自改冻住的正文元数据。

产物保存在outputs，新版不覆盖。files逐件返回路径、字节、摘要与结构读回状态；DOCX仍为`visual_review_not_done`，需另行渲染逐页检查。`partial`时保留成功文件并列缺件，不报告全部完成；回执写入失败也先核实已存在文件，再用新版本补齐。

delivery-check输入为`{files:["outputs/选定文件.md","outputs/选定文件.docx"],private_markers:["实际私用标记"]}`，私用标记只在私有JSON里，不在命令行或用户共享报告复述。它只查支持的部件与字面串，语义、来源读者、视觉和外部接收不由passed推出。

## 版本变化与原项目接续

本候选版本以专家清单为准（当前为`2026.12.1709`）。2026-10-25原生安装只读检查曾发现，同产品名/版本`2026.10.25`的有效缓存可能被复用，文件内容变化不会自动生成新缓存身份；R1使用的`2026.10.261`为历史基线；R2 `2026.10.30`的102项Windows隔离测试为历史证据，不代表301已加载或Mac已验证。当前候选仍须由Root核对实际定义、缓存、加载路径与行为；安装仍须按原生流程确认，不能从版本字符串推导安装完成，也不能手改缓存或全局配置绕过原生流程。

本地文件写入先在同目录的具名暂存文件中完成并读回，再以不覆盖既有文件的方式发布。写失败时核`file_recovery`中的目标、暂存路径和发布状态，保留两者，不自动覆盖或重放。既有坏JSON会返回`project_json_invalid`和`project_diagnostic.path`；先核该具名文件，不静默跳过可能包含撤回决定的意图。达到1000个意图版本后停止新增；既有1001版本可完整读回，并以`version_limits.can_append_intent=false`提示不可继续追加。保留最新撤回状态和历史，只有用户明确选择后才建立项目后继，不删历史解锁。

生成后来源或历史回执读回失败时，核`partial_result.files`、`readback_failures`及`receipt_path`；必要的恢复回执可能位于`delivery-recovery`。文件存在不等于全部交付完成，先逐件读回，再按明确范围另存新版本。

## 可选本地事件的锁维护

事件锁异常不影响普通原生任务。需要维护时，先只读查看选定项目，不读取凭据或联网：

```text
node "<技能>/scripts/opc-hooks.cjs" lock-status --project "<选定项目>"
```

无锁返回`status=absent`；存在时返回路径、字节、SHA和持有者状态。`owner_state`区分`alive`、`dead`、`unknown`或`unidentified`，不能仅按锁年龄判断或删除。

锁不存在但事件记录仍失败时，用`node "<技能>/scripts/opc-hooks.cjs" events-status --project "<选定项目>"`只读取得具名事件或暂存链接诊断；它不删记录、不清锁，须按诊断核对并完成明确独占维护后，再运行同一只读检查确认事件可读。

只有已经停止该项目全部Hook、确认独占维护时，才由助手在该项目保存恢复输入，填入刚读回的锁SHA：

```json
{"user_confirmed_no_hook_processes_running": true, "expected_lock_sha256": "<当前锁的64位SHA256>"}
```

```text
node "<技能>/scripts/opc-hooks.cjs" recover-lock --project "<选定项目>" --input "<项目内恢复JSON相对路径>"
```

确认字段必须有实际停止与独占维护依据，不能为了通过检查自行填真。缺确认、锁摘要变化、活跃持有者或跨主机未知持有者均拒绝；旧空锁或损坏锁也只有在上述明确独占确认下才可移除。恢复不改变事件记录授权，不补造缺失事件，也不通过手动运行普通Hook制造宿主证据。状态未知时保留现场并继续可完成的原生工作。

## 既有项目与旧协议边界

普通文件工作继续使用用户选定的原项目、来源与正确父稿；本地项目/交付辅助不要求服务版本检查。不要为升级重建`.opc/project.json`、改变项目引用、覆盖手改或要求用户先关联服务。旧 OPC SDK 业务在本版停用，不提供旧绑定、配置或未知操作的兼容和迁移。

| 遇到的情况 | 本版处理 |
| --- | --- |
| 旧项目有 OPC SDK 配置、绑定或 journal | 本版不读取它们来办理业务，不改写、不清除、不迁移，也不宣称兼容。普通原生工作继续使用用户选定项目。 |
| 历史事项结果未知 | 保留原号和已有资料，不重发、不跳转 |
| 福帮手网页事项有答复 | 只有实际状态`answered`的答复可作为真实答复。本人将必要内容带回正确的选定项目，助手按授权另存新稿并读回；不自动同步。 |
| 服务/网页当前不可用 | 保留现有本地成果，说明网页步骤尚未完成。不得为了通过旧 SDK 调用而登录、配对、重配客户端或创建替代业务号。 |

本版不提供旧 OPC SDK 服务配置、绑定或 journal 的自动改写/迁移。旧服务合同见[service-api.json](service-api.json)，仅作历史记录，明确不启用。该合同及其 API、版本兼容表和 SDK 模板不能作为 OPC.21 的活动接口。

## 当前业务事项的人工作业

公开群目录、名额、群码、导师推荐、反馈网页和观察回传均已暂停。本版不发起查询、跳转网页或生成新编号。先交可用的本地稿，按本人选择的原件取回或另存修订。

如服务另行恢复，也须本人就本次用途明确选择并核实当时的授权范围。旧编号仅供查证，不自动重试，不代为联系或提交。

旧服务合同只用于理解历史记录。停用旧业务调用，不迁移原绑定、凭据和未决操作。

## 预算加总

出现预算表时，实际执行计算并核最小/最大合计。可用当前宿主计算工具；持续项目可调用`node "<技能>/scripts/opc-capacity.cjs" --project "<已选工作空间>" --input "<项目内预算JSON>"`。输入为`available_minutes`及`items:[{min_minutes,max_minutes}]`；任何未知项用null，不自动填零。返回只证明算术，不证明交付可行或用户同意。

容量计算按已解析数值的最短十进制表示精确累加和比较，不先舍入合计再判断超限。`range_classification`、`within_budget`、规范结论和表格使用同一计算结果；`exact_decimal`保存精确十进制文本，旧数值字段为兼容而保留，可能受JavaScript Number表示精度限制。原始JSON数值在解析时已丢失的精度无法恢复；这不验证来源的测量精度、真实容量或承诺。未知项继续保持null，不按0计。

同一候选可加`scope_label`和`excluded_phase_ids`，每行使用`phase_id/label/min_minutes/max_minutes`。已排除的phase_id仍被计入时返回`capacity_scope_conflict`。返回的`best_case_margin_minutes`、`worst_case_margin_minutes`和`range_classification`区分全部估计可容纳、部分可容纳、仅下界和全部超出；未知保持null。`next`中部分可容纳对应`measure_key_effort_before_reducing_scope`，仅全部超出对应`reduce_scope_or_defer`；仅下界和全部可容纳仍须实测才能声称可行，未知先补证据。下一步是决策建议，不是执行授权。用户全文及索引的预算判断沿用`canonical_conclusion`，不能在别处追加相反的唯一方案或可行承诺。`scope_phase_check:not_fully_labeled`表示未完整标阶段，不能当作排除项已经核对。

`within_budget`只表示最大估计是否未超上限；false不能代替`range_classification`判断原范围完全不可容纳。`markdown_section`是由同一计算结果确定性生成的预算表和完整容量结论，放进用户成果时逐字采用，避免自由改述再次引入区间错误。它只展示结构化估计，不生成约定、不决定试做范围。用户只要一份服务候选时不另算第二套；最小评议动作的时间从本周上限内预留，不能被当成完整服务实测。

服务合同中原request-submit字段仅属历史OPC SDK接口，不用于当前发行。涉及网页事项时以福帮手本人网页与实际回执为准；不得从历史schema推断当前表单、权限或操作成功。

前代WorkBuddy 5.8.3验证记录曾观察SessionStart、UserPromptSubmit、PreToolUse、PostToolUse、Stop、PreCompact六种事件，不代表opc.20已完成当前宿主验证。该次正常退出到进程归零未观察SessionEnd，因此本候选不启用该事件；脚本保留兼容处理不代表宿主支持。接续依靠实际项目文件与Stop时的核对，不等待结束事件。重复与超时的隔离测试不冒充宿主实测；事件稳定ID缺失时关联确定性保持unknown。


## 有界交接字段与接收者读回

历史 OPC SDK handoff/create/readback 合同和示例不适用于 OPC.21。跨端文件需由用户手动携带，实际接收和可读分别确认；不声称自动发送或同步。
