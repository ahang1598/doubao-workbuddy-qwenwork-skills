# 报到事项字段与分类

## 原子事项原则

一个事项只描述一个可完成动作。例如把“登录迎新系统、上传照片并缴费”拆成三个事项。每项能判断“完成、待办或不适用”；展示时可将同一窗口的连续动作合成一行，但保留各动作的前置关系和凭据。

## 阶段

- `before_arrival`：到校前；
- `arrival_day`：报到当天；
- `first_week`：入校首周；
- `after_registration`：报到后续；
- `unknown`：阶段尚未确认。

## 分类

- `admission_identity`：录取与身份核验；
- `online_onboarding`：迎新系统、账号激活、信息确认；
- `fees_and_payment`：学费、住宿费和其他明确费用；
- `documents_and_copies`：材料原件、复印件和照片；
- `student_records`：纸质或电子档案；
- `party_youth_relation`：党团组织关系；
- `residence_and_hukou`：户口迁移或居住登记；
- `financial_aid`：助学贷款、绿色通道和困难认定；
- `dormitory_checkin`：宿舍入住；
- `health_and_training`：体检、军训和保险告知；
- `campus_services`：校园卡、网络、图书馆等；
- `other`：无法归入上述类别的报到事项。

## 事项字段

每个事项使用以下字段：

- `id`：唯一、稳定、只含字母数字下划线或连字符；
- `title`：动词开头的短标题；
- `category`、`stage`；
- `requirement`：`required`、`conditional` 或 `recommended`；
- `evidence_status`：`confirmed`、`user_provided`、`to_verify` 或 `not_applicable`；
- `applies_to`：适用对象，未知时写“待确认”；
- `deadline`：年份为 2000-2100 的 ISO 8601 日期/时间或 `null`；
- `location`：地点或 `null`；
- `materials`：材料名称数组，不含证件号码；
- `actions`：按顺序排列的动作数组；
- `prerequisites`：前置条件数组；
- `completion_evidence`：完成后可核对的回执、状态或实物；
- `fallback`：失败或错过后的官方咨询/补救路径；
- `source_ids`：来源编号数组；
- `notes`：限制、冲突和原文保留说明；
- `risk_level`：`low`、`medium` 或 `high`，用于内部核对。
- 可选 `depends_on`：明确依赖的事项ID数组，默认空；须能从原文定位，不按常识造依赖。
- 可选 `progress`：`pending`（默认）或 `completed`，办理进度与证据状态分别记录。
- 可选 `time_text`：原文窗口或事件时间，保留多窗口与发起/接收等动作语义。
- 可选 `planned_time`：依据个人可用时段的建议安排，不能替代官方时间。

`deadline`只放此动作的真实截止；事件开始、推荐到场和建议提前量不放此字段。用户已完成的个人事实可作为背景，确需结构化记录时用`user_provided + completed`，不自动要求重复核验。

## 关键规则

- `confirmed` 必须引用至少一个 `official: true` 且 `scope_context` 与当前任务相符的来源。
- 联网来源只有在 `access_method: public_web`、`authorization_status: authorized`、`retrieved_at` 有值且运行时 Tool 为 `available_authorized` 时才能支持 `confirmed`。用户提供或离线来源不得伪装成联网核验。
- 已确认的日期、地点或费用必须来自适用范围匹配的官方来源。
- 先满足显式 `depends_on`，无依赖项按阶段、真实截止和原输入顺序排序；禁止未知、自身、循环、不适用前置及阶段倒置。脚本不从中文猜依赖。带偏移量统一换算UTC，无偏移量按 `context.timezone` 解释。
- `required` 且状态不是 `not_applicable` 的事项须有动作。完成凭据和异常渠道按来源填写，通知未写可留空；不要为通过校验编造回执或咨询处。用户需要知道怎样算办完但原文不足时，明确区分可观察的动作完成与未载明的学校确认标准，必要时列真实缺口。
- `conditional` 必须说明条件；条件未知时状态只能为 `to_verify`。
- 只有材料名称可以进入 `materials`，禁止放入个人号码或账户数据。
- 多个事项引用同一来源是允许的，但每个事项仍要独立说明适用对象。

## 材料总表生成规则

从适用事项中合并完全同名材料，字符串保留材料形态和份数原文，用中文事项名称显示用途。未写数量不猜测；不要把已写明的数量标成待确认。原件与复印件分别记录，动作或说明中写清出示、留存和退回。用户已备但明确不用交的物品可记入相应 `not_applicable` 事项的 `materials`（保留数量），脚本另列不用交清单，不能从不适用推断用户库存。
