---
name: lark-base
version: 1.5.12
description: 多维表格：可视化表格数据库与业务系统，可搭建台账/进度/项目/订单/客户/排班等业务场景，具备多表联动、多视图、表单问卷、仪表盘、自动化工作流、行列权限；遇到 /record/ 记录分享链接时使用
metadata:
  requires:
    bins: ["lark-cli"]
  cliHelp: "lark-cli base --help"
---

# 多维表格（Base）

## 概述

按交付目标选主责 Scene，由它组织依赖、执行和交付。SKILL 管边界与分流，Scene 管业务决策与完成条件，Reference 管命令、协议与恢复。

- **只读单表原始记录**：直接按[读记录快路径](#读记录快路径)执行，跳过 CLI 调用契约。
- **其他任务**：执行第一条 `lark-cli base` 命令前，先读 [CLI 调用契约](references/shared-cli-invocation.md)及其[命令写法速查](references/shared-cli-invocation.md#命令写法速查)。参数名、JSON 顶层键和返回键以契约为准。

## 使用场景与能力边界

- 用 `lark-cli base +...` shortcut，不用旧聚合式 `+table / +field / +record / +view / +history / +workspace`，不依赖 `lark-cli schema`。`lark-cli api` 只用于尚无类型化命令的仪表盘权限统计开关、全局筛选、按钮绑定，按 [Dashboard 入口](scenes/dashboard.md#任务导航)的专属协议并满足功能开关和资源条件，不作通用回退。
- 收到 `/app/` 链接先[区分 BaseApp 和妙搭](#区分-baseapp-和妙搭)，再选择场景。
- BaseApp 的搭建、迭代、页面／组件配置与信息获取进入 [AppMode](scenes/app-mode.md#任务分流)。
- 本轮交付物包含 App（已有 BaseApp 链接、`app_token`，或本轮新建）且涉及角色、成员、分享授权或权限申请时，进入 [App 权限](scenes/app-permission.md)；新建 App 时排在 `+app-create` 成功后。新建角色未提页面时，全部已有页面默认可阅读且按钮可见；有页面范围要求时按原话和真实对象配置，不从数据表权限反推页面范围。数据表不因页面可见或取数补权；更新保留未触及源权限。App 使用 `app_token` 与 `+app-role-*`，不在关联 Base 上建普通 Base 角色代替（用户明确要求该 Base 自身权限的除外）。
- 模板 App 的分享授权和权限申请先按 [模板 App 的权限边界](references/lark-base-app-role-config.md#模板-app-的权限边界)处理；角色预览仍可用。
- 只用当前用户身份 `--as user`。凭证、scope 或资源权限不足按实际错误和平台现有授权入口处理，不调未提供的认证命令，不换身份或接口绕过拒绝；Context／SQL 明确拒绝时停止受影响分析。

### 区分 BaseApp 和妙搭

两者都使用 `/app/<id>`。用户明确说明或纠正应用类型时，以用户说明为准。否则先看 URL 域名，不能仅凭 `app_` 前缀或 `+url-resolve` 返回的 `resource_type=baseapp` 判断。

- 用户明确说是 **BaseApp（多维表格应用模式）**，或未说明类型且 URL 域名匹配 `*.larkoffice.com`、`*.feishu.cn`（除 `miaoda.feishu.cn`）、`*.larksuite.com`、`*.doubao.com` 之一时，先用 `lark-cli base +url-resolve --url '<url>'` 解析，再用 `lark-cli base +app-get --app-token <app_token>` 只读核实。
- 用户明确指定的 **妙搭** 应用，或 `miaoda.feishu.cn` 域名，跳过 BaseApp 命令。将原链接和用户诉求交给 [lark-apps](../lark-apps/SKILL.md)。
- 用户未说明类型且 URL 属于其他域名，或 `+app-get` 返回 `91402 NOTEXIST` 时，可能是妙搭的 URL，转 [lark-apps](../lark-apps/SKILL.md) 用原链接尝试一次，无需用户重发。权限不足或超时不切换入口，确认目标前不写入。

## 核心概念与对象关系

```text
Base（base_token）
  资源目录 Base Block（资源 ID，可由 Folder 组织）
    Table（table_id，同一业务粒度）：Field（field_id）｜Record（record_id）｜CellValue（结构随字段类型）｜View（view_id，多视图共享底层记录）｜Form（form_id，有效提交创建底表记录）
    Dashboard（dashboard_id，图表、指标卡、视图、文本、交互组件的页面）→ Dashboard Block（block_id，配置与计算结果分别读取）
    Workflow（workflow_id，触发器、动作、分支等节点及连接）｜Docx（目录与正文分别标识，正文走文档工具）
  高级权限 → Role（role_id，成员对表、字段、记录的访问范围）
```

App（app_token）是独立应用资源，包含 Page／PageGroup、组件和 App Role；通过 ref 关联 Base 的表。App 标识不代替 base_token，App 角色不代替普通 Base 角色。

对象关系只用于判断归属、引用与受影响范围，不扩大授权。

- Link 建记录关系，Formula 按表达式计算，Lookup 按条件从源表取值或聚合（无须先建 Link）；可写边界、计算结果与附件按各自协议。
- Bitable 是 Base 的历史名称，调用路径相同；不凭历史返回字段名判断资源类型，兼容字段见 [Base 返回协议](references/base-commands.md#身份与返回)。

## Base 定位与读取

续接任务没给链接时沿用本会话已交付的 Base，不按标题搜索或新建；新建任务用创建返回的坐标。可信坐标和读取结果复用，只补缺的 ID；缺坐标走 [Base 定位流程](scenes/base.md#定位已有-base)按输入选路并消歧；名称和 ID 只取可信返回，不猜，不以新建替代定位。

按目标读取：Base 本体走 [Base 读取](scenes/base.md#读取-base)，结构走 Table，原始明细走 Record，独立分析走 Analyze-data。先确认所需真实结构，跨表覆盖依赖表；只需表或记录时不探测资源目录。Excel／CSV／`.base` 导入走 [导入交接](scenes/base.md#导入文件并返回-base)，Drive 导入后回 Base 继续交付。

操作涉及或可能涉及全表或完整筛选范围时，先确认该范围的行数；超过 1000 行，禁止将全量原始记录读取到本地处理，应使用后端统计或完整条件筛选，具体执行 [共同查询约束](scenes/query.md#共同查询约束)。

## 模块职责与入口

- [Base](scenes/base.md)：定位、创建复制、导入交接、模板、时区、资源目录、交付类别
- [Table](scenes/table.md)：建表、读取、复制、维护，逐表数据目标与条数结果，视图交接
- [Field](scenes/field.md)／Link：字段选型、选项、关联、派生，变更时保护存量数据
- [Record](scenes/record.md)：明细读写、筛选排序、附件、分享、历史、完整性证据
- [View](scenes/view.md)：视图生命周期、配置与实际结果
- [Form](scenes/form.md)：收集方案、题目、设置、分享、提交，回查底表
- [Dashboard](scenes/dashboard.md)：组件配置、数据、布局、交互；按场景入口继续读取配置、排序与样式的专项协议；AI 图表按 [普通图表与 AI Block](scenes/dashboard.md#普通图表与-ai-block) 路由
- [Webpage](scenes/webpage.md)：基于表数据生成或修改 Base 页面，支持自定义布局、样式与交互，并提交编辑预览
- [Workflow](scenes/workflow.md)：定义、接收人、启停、执行证据，区分定义验证与运行验证
- [Permission](scenes/permission.md)：普通 Base 的高级权限、角色、成员；普通文件协作者交 Drive；BaseApp 交 [App 权限](scenes/app-permission.md)
- [AppMode](scenes/app-mode.md#任务分流)：应用搭建、迭代、页面／组件配置与信息获取
- [App 权限](scenes/app-permission.md)：应用角色、页面与数据范围、成员、分享授权和权限申请
- [Formula／Lookup](scenes/field-formula-lookup.md)：计算依赖、表达式或匹配条件、实际值
- [Query](scenes/query.md)：Context／SQL、完整性、精度、受控回退；独立分析交付归 Analyze-data
- [Mock](scenes/mock-data.md)：样例数量、人员与业务一致；提交与运行验证回 Form／Workflow
- [Analyze-data](scenes/analyze-data.md)：口径、查询编排、结论，查询／产物／答复一致
- [Build-system](scenes/build-system.md)：业务建模、模块选型、依赖编排、组合交付

Query、Mock、计算字段也可承接独立目标；用到依赖能力不改交付主责。

## 任务选择

### 写入前路由

第一次写入前按原话命中下表，不因任务简单、命令已知、已读 Reference 或字段已明确而跳过；多目标分别记录产物与主责，共用一份交付清单。`--fields` 数组、表单生成字段、批量脚本也按内容路由，不免除子对象决策；筛选、统计路由也用于只读任务，不改主责、查询选路或写入授权。做不到标 `blocked`，不用近似产物或会话说明替代。

| 触发信号 | 强制路由与完成条件 | 禁止替代 |
|---|---|---|
| 新建、复制、导入 Base，或明确搭建业务系统 | 先读 [Build-system](scenes/build-system.md)，第一条写命令前登记模块、依赖和[类别目标](scenes/base.md#新-base-的交付类别)（例外见该节）：普通新建**至少 3 类页面级产物**（数据表、非表格视图、仪表盘、表单、工作流等各算一类；grid 视图不论怎么筛选分组都算数据表类；`table + permission` 只算 2 类）；原话有“每周／按周”时建 `WEEKNUM([日期])` 周次字段并让视图或图表按它分组，只做“本周”筛选不算完成 | 只建一堆表、只交付表+权限或表+工作流都不算系统完成；只列出要做的操作（如“建表并排序、改名”）不构成“只要这些对象”的限定 |
| 本轮创建任意业务表（含 Base 初始表及已有 Base 内新建的登记、收集、事件、下游表） | 逐表交 [Table](scenes/table.md#数据与展示目标) 和 [Mock](scenes/mock-data.md#数据来源与数量)，**每建好一张表就读 Mock [开工必读](scenes/mock-data.md#开工必读)并写样例**（人员空缺、时间晚于当前、状态与日期矛盾等规则在此）。除原话明确要空表／空模板、指定数量或只保留来源数据（指本轮用户给了真实数据；表以后由工作流、机器人或外部系统写入不算）外，**每表不少于 5 条（一般 5~10 条）**；下游表受上游状态限制时调整上游样例分布使每表达标 | 不能只给主表写样例或用创建成功代替 Mock；自行推断“以后由用户/表单/流程填写”“正式表保持干净”“让大家自己报名／填写”、原话只列了字段清单都不是空表例外；表只由自动化、外部系统或对外问卷写入，或担心样例混进真实数据，也照写，在答复里说明哪些是样例、可直接删除；验算公式的 2~4 条不算达标 |
| 创建或修改字段（含 Base／Table 初始 `--fields`、表单生成字段和批量脚本） | 构造字段 JSON 前按 [Field 字段决策](scenes/field.md#字段决策)逐字段登记 `业务语义 → type → style／单位／多值 → 来源`；后续执行缺少必需的字段 ID／定义、部分成功／结果未知或用户明确要求核验时，才定向读 `+field-list` | 字段名和 `type` 不能替代必需的样式、单位、多值和业务粒度 |
| 本轮创建业务表后的条数检查 | 按实际成功项累计本轮 `record_count` 并逐表列出；非例外且不足 5 条继续补写。部分成功／结果未知按 Record 恢复。数据目标随表传给 Form、Workflow 等依赖模块；维护既有表不自动补数据 | 不能把计划写入数或失败批次计入实际条数 |
| 创建或修改自动计算、关联取值、累计、匹配、计数等持续派生字段 | 交 [Field](scenes/field.md) → [Formula / Lookup](scenes/field-formula-lookup.md)，写清来源、结果粒度和定义；业务执行产生的结果交 Workflow。部分成功／结果未知或用户明确要求时核验实际值 | 不能用脚本算一次后填入普通字段冒充持续派生 |
| 只要一个统计答案：计数、排名、Top N、占比、对比、趋势 | 先读 [Analyze-data](scenes/analyze-data.md#开工必读)，用 SQL 在完整数据上算，答复数字照抄查询结果；原话点名的类别能对上字段选项时，第一条取数命令（SQL 或 `+record-list`）就只取这些选项 | 不能凭部分记录估算或心算；不能省略筛选边界 |
| 自然语言筛选、Top N、分组、比率、占比或动态时间 | 当前主责先读 [统计口径与条件](references/shared-statistics-rules.md#任务口径与核对)，把口径对应到实际查询或保存配置及结果 | 不能仅靠名称、文案或另一对象的正确配置证明范围正确 |
| 新建或追加 Dashboard 组件 | 交 [Dashboard](scenes/dashboard.md)，第一条 `+dashboard-block-create` 前读其[开工必读](scenes/dashboard.md#开工必读)（指标口径在此）；原话里的筛选、分组、排序写进图表组件本身，另建筛选视图只算补充，“出单／单量”用计数；**规划任何组件坐标前完整读 [视觉规范](references/dashboard-visual-standards.md)（Read 传 `limit: 600`）**（画布 48 列、组件清单决策树、尺寸表、骨架只在此），按它定好每个组件坐标；为凑页面类别补建或顺带建的看板同样适用，不因是补充产物跳过；完成组件配置与布局 | 不能只建组件而漏掉布局操作 |
| 报名、登记、收集、问卷、表单链接，或本轮实际创建表单（包括视图组合中的表单） | 设计底表字段及创建或改题前读 [Form 开工必读](scenes/form.md#开工必读)：指定底表原表绑定、原字段 ID／原名复用，显式题型优先；完成题目、题序、有效期、原生通知与提交按钮，再按需交付入口 | 不新建同义表／字段，不用文案或 Workflow 替代实际表单配置 |
| 未来触发的提醒、定时、事件触发的通知、自动汇总、状态联动或自动写入 | 表单提交／定时通知（含群接收人）交 [Form 通知](references/form-settings.md#通知配置form-notifications-get--form-notifications-update)；非表单通知交 [Workflow](scenes/workflow.md)，第一条 `+workflow-create` 前读其[开工必读](scenes/workflow.md#开工必读)定动作、写入目标和接收人，再按协议写请求体 | 禁止 Base 外 scheduled job（包括平台的定时任务工具，如 `create_cron_job`）；禁止只建字段、视图或发一条即时消息代替未来执行 |
| 已确认的 BaseApp 链接、app_token，或原话明确 AppMode、应用页面、页面组、导航、应用组件、应用内入口 | 交 [AppMode](scenes/app-mode.md#任务分流)；泛称“应用/入口/看板”不单独触发 | 不用普通 Base 产物替代 App |
| 交付物包含 App（含本轮新建）时的角色、页面可见性、表／字段／记录范围或复制限制 | 交 [App 权限](scenes/app-permission.md)；先分新建 / 更新，分别固定页面、数据表的授权原句与对象，再生成权限并逐角色回读 | 页面可见、组件取数和关联关系不授权数据表，数据表授权也不开放页面；不得用关联 Base 角色代替 App 权限 |
| 普通 Base 的角色、字段/记录范围、敏感数据或排他访问 | 交 [Permission](scenes/permission.md)，第一条 `+role-create` 前读其[开工必读](scenes/permission.md#开工必读)（原话到 table_rule_map 的对照表在此）；生成“允许主体 × 排除主体 × 资源 × 能力”账本并按权限安全流程执行；只为题面出现的角色建角色，只对题面点名的表授权，能力不超过原话（“查看”即 `read_only`，未点名的表不写入角色）；“所有数据表”“其他表保持只读”等集合表述按 Permission 正文展开 | 不自建题面没有的「普通用户」等兜底角色，不借它给未点名的表开放编辑 |
| 只要求当前一次性总结、即时通知或会话内分析 | 即时通知走消息路径，不因“提醒/通知”字样建 Workflow；分析交 Analyze-data；明确要求保存/沉淀才建持久结果 | 不得擅自新增 Workflow、总结表、Helper 表或下游表；一次性但未来执行的表单提醒交原生 Form 通知，其他未来执行任务交 Workflow |
| 从外部数据源导入数据到多维表格、将外部数据同步至多维表格，或查找多维表格三方扩展能力（插件能力） | 先读 [插件搜索](references/plugin-search.md)，使用 `+plugin-search` 做全局发现。外部数据导入或同步时，将 `--plugin-types` 指定为 `data_connector`，并优先使用外部产品名作为 `--keyword`；有匹配候选时优先向用户推荐连接器方案，未找到、候选能力不满足或用户明确要求自建时再考虑其他实现路径 | 插件搜索无需先定位、创建或猜测 Base；外部数据导入或同步先搜索连接器候选，再决定是否需要自建；候选不能表述成已安装、已授权或已经完成导入／同步 |
| 用户明确要求生成或修改基于 Base 数据的网页、页面或网站，提供已有 Base 页面，或还原 Base 页面历史版本 | 生成或修改时，交 [Webpage](scenes/webpage.md#开工必读)，先完整读取该 Scene，再按其流程开发并提交 Base 页面；还原历史版本时，先用 `+url-resolve` 解析完整链接，`block_type=webpage` 时读 [网页历史还原](references/webpage-history-restore.md)，其他类型交对应入口 | 未明确页面载体时，表单、原生仪表盘、看板视图和 HTML 仍走原入口；不得因原生组件不支持而自动改走 Webpage；不凭“还原”或 `table` 参数猜目标类型，页面历史还原不走页面开发或 push 流程 |

“看板”按 Dashboard 处理；原话说“看板视图”或要求按字段分列展示记录卡片时才建 `kanban` 视图。

#### 执行前的通用约束

| 约束 | 内容 |
|---|---|
| 写法与返回键 | 具体命令的参数写法、JSON 顶层键、返回键不确定时**先查**[命令写法速查](references/shared-cli-invocation.md#命令写法速查)和[返回键速查](references/shared-cli-invocation.md#返回键速查)：速查表里的写法已验证，只替换其中的 ID 和值即可，不必再探测 |
| 命令确认 | 速查表没有这条命令，或语法、版本仍不确定、调用返回未知命令或 flag 时，**才**读精确子命令 `--help`，确认 Usage 指向该命令（父级帮助退出 0 不证明子命令存在）；已确认且仍有效的参数信息复用，不反复探测。帮助或 dry-run 只验证本地调用，不证明 API 支持；遇到明确的未知字段或能力错误，保留错误并按对应 Reference 核对支持条件；不猜命令、不移植其他命令的参数、不删减业务约束 |
| ID 来源 | Base、表、字段、选项及各类 ID 取自本次任务的可信返回。未确认目标先按 [Base 定位与读取](#base-定位与读取)定位。跨命令传递 ID 时直接提取原值，避免手工转抄。批量组装请求时可用 jq 或 Python 从已有返回提取并核对目标 ID，要求全量覆盖时检查有无遗漏、重复或多余项。报 ID 不存在或归属不符时，先核对上级对象和 ID 差异，已有信息不足再查询 |
| 换行 | 裸字符串 flag（如 `--description`）传真实换行：`$'第一行\n第二行'`，`'...'`、`"..."` 中的 `\n` 会原样落库；JSON 参数（如 `--json`、`--questions`）必须传 `\n` 转义，传真实换行会解析失败。提交前按参数类型构造；出现字面 `\n` 的实际证据时再修正 |
| 响应解析 | stdout、stderr、退出码分别保留；普通 JSON 先确认退出成功且 `ok=true`，`--jq` 投影结果按表达式解析，不要求原信封；Record NDJSON 的 stdout 是 manifest，不套 `data` 层，按[读取协议](references/record-read.md#解析返回与完整分页)检查 manifest 与完整分页。按命令实际层级读取，不盲读 `data`／`items`／`blocks`，不把失败当空数据；解析失败只修解析，不重放已成功的写入 |
| 取输出 | 取值用 `--jq`；成功 JSON 在 stdout，`Tip:` 和失败 JSON 在 stderr；不用 `2>&1 \| python3 -c 'json.load(...)'` |
| `--jq` 写法 | `+record-list` 配 `--jq` 必须带 `--format json`，此时 `--limit` 为 1～200；jq 对象键写 `{"日期":.[0]}`（加双引号）或英文键，`{日期:.[0]}` 这类裸中文键会被拒；按字段名取列用 `(.data.fields\|index("字段名")) as $i \| .data.data[] \| .[$i]`。`--jq` 报 `cannot iterate over: null` 时：只读命令去掉 `--jq` 重跑一次看真实错误；创建、更新类命令不重跑写入，先用对应的 list 命令查是否已写入，再按返回键速查改取值路径 |
| 写入结果不明 | 解析失败（含 python `JSONDecodeError`／`KeyError`）或超时时写命令多半已成功：先用对应 list／get 回查再决定是否补写，不重发同一批写入 |
| 高风险写入 | `+field-update`、`+field-delete`、`+record-delete`、`+form-questions-delete`、`+dashboard-delete`、`+dashboard-block-delete`、`+role-update`、`+role-member-remove` 带 `--yes`；`+field-update` 用 `--field-id` 定位 |
| 计算字段 | `+field-create`／`+field-update` 的 `formula`／`lookup` 读完 [Formula / Lookup](scenes/field-formula-lookup.md) 后带 `--i-have-read-guide` |
| 不存在的命令 | 没有 `+record-update`（改记录用 `+record-batch-update`）、`+permission-*`、`+form-question-list`、`+advperm-get` |
| 复制表 | “复制一张表／表副本”在同一 Base 内 `+table-copy`，不复制整个 Base |

### 对象操作与模块搭建

单项操作与完整模块搭建走同一 Scene 流程，按目标取舍：改表单必填与搭报名表都归 Form，仪表盘补计算字段后仍由 Dashboard 完成交付。从 CLI 帮助或兼容入口直达 Reference 也须完成该 Scene 的前置、授权和业务要求。已有 Base 内补建依赖表或字段不重启系统规划，仍履行新表要求。

### 系统搭建

新 Base、业务系统或多模块组合由 [Build-system](scenes/build-system.md) 首写前统筹，再交各 Scene 执行并汇总交付结果；已有清单沿用。用户要求的查看方式是交付物，落为 View、Dashboard 或汇总对象，不以会话查询结果代替。

### 数据分析

独立分析（从单表计数到多表聚合）由 [Analyze-data](scenes/analyze-data.md) 主责，组织 [Query](scenes/query.md) 走 Context → 固定口径 → SQL → 核验；纯分析只读，不触发系统搭建。硬规则：

1. 总量取全部同单位分量之和（总耗时＝各分项耗时相加）。
2. 类别和范围词先读出字段全部取值，写明纳入与排除。
3. “最高／最多／占比”结论用同一次查询结果核对，“多”按绝对量排序；小结、建议里的合计、占比、缺口、约数也取自本轮查询，写“最／唯一／同时”前用 `ORDER BY` 前两行核对。

“金额最大的 10 条订单”是记录排序，“销售额最高的 10 个客户”是聚合分析。搭建中的辅助计算走对象 Scene，SQL 不代替对象写操作；分析要持久产物时由 Analyze-data 交接产物模块并保持结论一致。

## 读记录快路径

适用：只读某张表的原始记录（查看、筛选、排序、取前 N 条）。命中时直接执行，不必先读 Record 场景。
不适用：计数、求和、排名、占比、跨表 → [Analyze-data](scenes/analyze-data.md)；要写入 → [Record](scenes/record.md)。

1. 坐标：`/app/` 先[区分 BaseApp 和妙搭](#区分-baseapp-和妙搭)。Base 链接先 `+url-resolve --url`（wiki、分享链接同样走它，不从链接里截 token）；上下文已有 base_token 直接用。
2. 表和字段传名字或 ID 都行。表名来自用户原话或上文返回就直接传；不知道是哪张表才 `+table-list`。
3. 字段名来自用户原话或上文返回才用于 `--field-id`。不确定时先不带投影预览一次（`--format json --limit 5`），返回的 `data.fields` 就是真实字段名；要按单选筛选且不知道选项时用 `+field-list`。
4. 两种固定搭配，不混用：
   - 少量 / 预览：`--format json --limit <1~200>`，可加 `--jq`。返回是矩阵：`data.fields` 是列名，`data.data` 每行是数组，行内没有 record_id（在 `data.record_id_list`，同序）。按列名取值：`(.data.fields|index("字段名")) as $i | .data.data[] | .[$i]`；jq 对象键用英文或加双引号。
   - 全量 / 要本地处理：`--format ndjson --output ./x.ndjson`，文件名必须以 `.ndjson` 结尾，不加 `--jq`，不要把 stdout 重定向成 `x.manifest.json`。stdout 是摘要，`has_more=true` 时用 `--offset <next_offset>` 续读到另一个文件。
5. 筛选：`--filter-json '{"logic":"and","conditions":[["状态","intersects",["进行中"]],["金额",">=",100]]}'`；排序：`--sort-json '[{"field":"日期","desc":true}]'`。
6. 没有 `--page-size`、`--page-all`、`--output-path`、`--fields`；翻页只用 `--limit` + `--offset`。
7. 返回里有 `ignored_fields` 说明字段名写错了，不是没有数据；改正后重读。

## 核心流程：执行与交付

### 执行与协作

只读主责 Scene 和路由命中的 Scene（先读开工必读），其他 Scene 不读；Reference 按 Scene 指引按需读，不按目录通读；已读仍适用的不重读。分段读按任务导航取必需章节，提示有后文就补读；读到目录不算读到操作、恢复、完成条件。

写任务首写前把显式要求和适用默认项拆成原子交付项（内部记录），对象、时间、状态、维度等限定各定预期和完成条件，简单任务只列必要项；更新先确认替换／合并／增量语义，保护原配置。

- **位置与口径分别检查**：交付物落在用户指定的对象与层级，数值对不代替位置对，不擅换对象。
- **保持业务要求**：条件无命中时如实交付空结果，不放宽条件或造记录凑数；给已有表新增的字段不给存量记录批量填值或设默认值；缺指标时按计算字段流程从真实来源构造并验证，不用近似字段；样例只按已触发的数据规则准备。
- **状态条件正向列出，按字面取值**：“还没开始”只取未开始；先读状态字段全部选项，“未完成／待处理／进行中”写成包含全部未结束选项的条件，不用 `!=` 或只排除一个终态；结束状态通常不止一个。
- **相对时间进筛选并保持动态**：“本周、本月、今年、近 N 天”写进视图、组件或工作流条件，不写死换算日期，名称写“本月”不算；“近 N 次／最近 N 条”按条数取，先在源表建标记公式（如 `IF([表].COUNTIF(CurrentValue.[日期]>[日期])<N,"是","否")`）再按它筛选，不用全表平均代替；修饰被筛记录的时间词（如“这个月的工资里没发的”，含句首背景时间词）在视图里要有时间条件；结果为空时保留条件，答复说明并另列条件外记录参考。
- **相对日期写法**：仪表盘组件筛选日期直接用 `["CurrentMonth"]` 等关键字；视图只有 `Today`／`Yesterday`／`Tomorrow`，其他范围先建返回文本的辅助公式再筛（本月：`IF(AND(YEAR([日期])=YEAR(TODAY()),MONTH([日期])=MONTH(TODAY())),"是","否")`），写法见 [筛选元组](references/shared-filter-tuple.md)。
- **视图配置写进视图**：新建看板、日历、甘特视图是空壳，创建后用 `+view-set-group`／`+view-set-timebar` 设分组和起止字段。
- **仪表盘从明细表统计**：普通图表优先以明细表为数据源；组件标题里的范围（渠道、本月、某状态）也写进该组件筛选；拆维度配分组，“各 X 的 A、B”每个指标都按 X 分组（平均值也不用全局指标卡）；点名指标在 `data_config` 都有字段和聚合；比率、合格率、及时率先建公式字段；排名按聚合指标排序。
- **自动化先预检再启用**：新建 Workflow 先 disabled；启用前按 Workflow Scene 用 `+workflow-get` 核对完整定义、条件右值和外发／写入目标，并对照原话核对接收人；通过后 `+workflow-enable`，异步未终态、部分成功／结果未知或用户明确要求核验时再读状态。
- **写样例数据前先读 [Mock](scenes/mock-data.md#开工必读)**：人员字段空缺、时间晚于当前、状态与日期矛盾、表内少于 5 条都是数据缺陷，这些规则只写在 Mock。
- **派生状态用公式**：由日期、金额、阈值等字段决定的状态（逾期、达标、迟到、金额档位）及可算的金额、余额、人数建公式字段，不建也不留同义手填列。
- **已有实体用关联**：新表字段指向 Base 中已有实体表时建 Link 写对端记录 ID（从源表搬数据直接用源 `record_id`，不转文本）。仅为展示关联记录的主字段时复用 Link，独立列必要性按 [Field](scenes/field.md#字段类型选择含公式关联) 判断。本记录自身的单号、批次号等独立业务编号仍保留。
- **保护授权与非目标对象**：删除、移除、停用前唯一确认同类型目标和保留项，过 CLI 确认门禁；业务描述不授权删记录。目标不唯一、不存在或不足时报告缺口，不跨类型替代或改非目标资源凑数。检查不扩大写入、启用、触发或外发授权。

跨 Scene 交接带上目标与主责、阶段、待补依赖、授权范围、保留项，复用真实 ID、口径、逐表计划和已确认信息，不另建文档；依赖模块只补缺项，交回实际对象、结果与缺口由原主责继续执行；不重复创建、造数，不重置授权与恢复预算。

### 完成与交付

- App 角色逐个用 `+app-role-get` 核页面、表、字段、记录与复制范围，按 [App 权限验收](scenes/app-permission.md#验收与交付) 区分创建与更新；关联 Base 的 `+role-*` 结果不算 App 权限证据。以下按需读取规则继续适用于普通 Base。

- 按所属 Scene 定向读取所需对象和范围：后续执行缺少必需 ID／定义、更新或全量覆盖需保护现状、异步任务尚未终态、部分成功／结果未知、删除／权限等安全操作，或用户明确要求核验。
- 多步骤按用户顺序执行；失败项只修该项，恢复读取见所属 Scene。
- 新建 Base 交付前对照原话：分类维度、筛选条件、指定顺序和规划过的视图，以及点名的仪表盘组件、指标、时间维度（日／周／月、近 N 次）和筛选查看方式都已建成，缺的当场补建。
- 交付时汇总实际对象、入口和数量；未执行、失败、部分成功、结果未知或受阻项分别写明，不以局部成功代替整体。
- **产物链接：结果是具体对象就给该对象的链接。** 在 Base 链接（`+base-get` 的 `data.base.url`、创建返回或用户链接去掉 `?` 后的部分；不猜域名，不沿用当前页参数）后追加：表 `?table=<table_id>`，视图 `?table=<table_id>&view=<view_id>`，表单始终交视图链接 `?table=<table_id>&view=<form_id>`（要他人填写时再另附 `share_url`，不能替代视图链接），仪表盘 `?table=<dashboard_id>`，工作流 `?table=<workflow_id>`；ID 取本轮返回，一般分别以 `tbl`、`vew`、`blk`、`wkf` 开头，仪表盘组件 `block_id`（一般以 `cht` 开头）、字段、记录、角色 ID 不进链接。产物是 Base 本身或高级权限／角色时只给 Base 链接，高级权限没有锚点，不拼参数。

## 异常恢复与停止条件

- 命令报错按[通用恢复](references/shared-cli-invocation.md#通用恢复)和[专项错误索引](references/shared-cli-invocation.md#专项错误索引)按错误类型处理；对象与业务异常进所属 Scene，恢复后回原任务。
- 写入结果未知或部分成功：按「写入结果不明」回查，只续做未成功项；异步操作按协议生效条件核验。
- **同一原因只做一次定向修正并检查结果**；仍失败报告具体未完成项，继续不依赖它的工作。切换 Scene、Reference 或工具不重置预算；恢复沿用原交付清单，不删业务条件换成功。
- 恢复后对照原要求：自动更新退为通知、专用输入退为普通文本等降级，原能力仍未完成，不移出清单或标 `verified`。
- 必需文件缺失、版本解析失败、能力不支持或前置不成立时停止受影响操作并说明缺口；路径以当前 Skill 根目录为准，不猜本机路径或复杂请求，不用反复写入探测缺失契约。
- 等待只用工具明确支持的等待／后台机制，不拼 `sleep`，被拒不改用脚本绕过。最终答复用最新实测状态。
