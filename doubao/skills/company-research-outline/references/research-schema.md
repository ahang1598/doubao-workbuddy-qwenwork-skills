# 生成输入：schema_version=13

本协议兼容既有底稿，常规底稿只写页面需要的字段、来源映射及必要计算。不带独立核查功能。此处字段足以调用生成器，无需为了理解输入通读 Python 源码。所有正文值均为纯文本；生成器转义 HTML，勿填 Markdown 粗体或自行拼样式。UTF-8 与 UTF-8 BOM 均可。

## 顶层与正文

下列数组在无内容时写 `[]`；有重要未知就写足，不因精简底稿削减有效内容。

| 字段 | 内容 |
|---|---|
| schema_version | 整数 13 |
| company, code, title | 简称、带市场后缀代码、聚焦议题的标题（通常 12–24 字，尽量不超过 32 字），不重复题头公司名 |
| compiled_on, cutoff | 生成日期、信息截止日；区分编制时点与最后取得的披露时点 |
| basis, unit, meeting, minutes | 报告基准、币种／单位说明、会面背景或建议、整数分钟数 |
| thesis, thesis_facts | 核心矛盾文字及事实 ID 数组 |
| metrics | 每项 `label,value,unit,context,fact_ids`；可选 qualifier |
| hypotheses | 每项 `id,claim,evidence,impact,fact_ids,question_ids,impact_analysis`；说明见下 |
| question_groups | 每项 `group,intro,fact_ids`；覆盖 questions 的全部 group，各组唯一 |
| questions | 每项 `id,group,priority,title,audience,ask,purpose,fact_ids`；有追问时写 followups，P0 必须有有效追问 |
| charts, tables | 数值图与独立表数组；默认一张主图完整成节，第二单元按 research-method 的增量条件选入，连同 evidence_notes 通常不超过两个 |
| agenda | 每项 `label,minutes,question_ids`；时长加总等于顶层 minutes，开场／机动题号可空 |
| takeaways | 每项 `item,question_ids,caliber,use`：会后数据、题号、口径、用途 |
| limitations | 实际材料缺口、适用边界或计算假设的文字数组 |
| sources, facts, calculations | 来源、事实映射、必要计算数组，见后文 |
| visual_seed | 新报告初始化时取一次 0–4294967295 整数（如 secrets.randbits(32)）并保存，修改和重跑沿用 |

指标的 value 是单一数字文本或“未取得／不适用”，不含第二指标或单位；unit 单列，qualifier 放“约／超过”等限定。context 是简短比较，不丢限定词或精度。样式已经处理指标字号、六项两行三列、紧凑布局和表格数字右对齐。

假设 id 可用 H1 等；claim 对应单一命题，evidence 写适用事实、说法与证据限制，impact 写具体条件、机制及判断修正。**impact_analysis 常规只需 `{"fact_ids":["F1"]}`**，指向 impact 实际依据；不要求重复生成 failure_case／mechanism／revision／boundary 四段文字。该引用可与假设相同，也可不同，按具体支持关系填写。重要的限制必须在 evidence／impact／limitations 中说清。

questions.priority 为 P0/P1/P2；followups 为纯文本数组，无追问可省略或写 []，省略按空数组呈现。P0 必须有有效追问，其他题按未知深度决定，不能为少写字段删掉必要追问；purpose 只写提问目的。followup_emphasis 可选，与 followups 等长的二维短语数组，每行 0–2 个短语。短语在原句中连续、唯一，不交叉，通常 2–24 字，总长度不超过该句 40%；不强制每条强调。生成器定位并使用既定深色加粗，不接受任意 CSS。

可选顶层：`priority_question_ids` 按实际讨论顺序指定重点题；省略取 P0，未进入议程的重点题仍在时间轴下保留。`baseline_title` 通常省略，默认“关键观察与调研线索”，只有用户要求改名才填。`evidence_notes` 仅用于重要事件证据，每项 `title,observation,fact_ids,question_ids`；确有顺序时可加 2–5 个 steps，每步 `title,evidence,fact_ids`，不填进度或待确认内容。

## 来源与计算：保留出处，不重复抄材料

sources 每项：`id,title,date,period,status,locator,url`。只引用实际阅读的 `read` 或 `relevant_excerpt` 材料；`search_only/failed` 不能当正文依据。locator 写已读范围／表页／附件定位；url 未取得用 null，不自造。可选 origin_id 仅用于确认同源的镜像；否则按 URL（忽略片段）或标题、日期、期间去重。实际 URL 参数和片段保留。

facts 每项：`id,source_ids` 为引用解析所需；用简短 `text` 标识具体事实／口径，不重复粘贴已在正文或图表出现的整段内容。保留 `kind:disclosed|calculated|assumption` 区分事实性质；需要单独计算事实时填 calculation_id，也可直接引用 calculations 中的 ID，免写重复映射；重要假设写 assumption_note。ID 不替代真实材料，也不能将一份 IR 拆成多个 ID 当成独立证据。

calculations 只写实际用到的计算，每项 `id,expression,inputs,result,unit,source_ids,assumptions`；inputs 为变量字典，每个变量记录 `value,unit,source_ids`，特殊定位才加 locator。expression 记录四则公式，不由渲染器求值；result 是研究阶段的计算结果。保留原值、量纲、期间和必要假设即可，不再另写同义计算长文或检查记录。未用到计算可为 `[]`。

```json
{
  "id":"C1","expression":"current - previous",
  "inputs":{
    "current":{"value":12,"unit":"万元","source_ids":["S1"]},
    "previous":{"value":10,"unit":"万元","source_ids":["S2"]}
  },
  "result":2,"unit":"万元","source_ids":["S1","S2"],
  "assumptions":"同口径可比期间；仅教学数据"
}
```

所有 fact_ids（含图表逐点、thesis_facts 与 impact_analysis.fact_ids）可引用 facts 或 calculations 中已存在的 ID，例如 `["F1","C1"]`。事实、计算、来源各用不同 ID（建议 F/C/S 前缀）；历史同名 ID 保持事实优先。计算引用会合并计算及其全部输入来源，既不执行公式，也不补造缺失值。无需为直接引用 C1 再创建只转接 C1 的 F 条目；旧写法仍兼容。sources 只列原始材料，不能把模型计算伪装成外部来源。页面按首次引用顺序显示 [1]、[2]…，不显示 F/C/S 内部编号或整份事实底稿。公式和测算属性写在相关图注；研究材料不足时明确缺口。

## 图表共同字段

每图写 `type,title,insight,period,unit,labels,series,note,fact_ids,question_ids`。title 通常 10–22 字；insight 描述图形实际呈现的新增关系，不能只由说明文字承担、图里却没有相应编码；period 是完整可比窗口；note 写必要单位、公式、估算／缺失边界。fact_ids 覆盖全图，question_ids 对应真正相关的问题，不能用题号链接冒充关联。连续趋势的流量窗口须一致，不将全年与部分年度拼接；字段满足图型接口不代表内容值得独立成图。

labels 为 1–12 个期间或类别。series 为 1–4 项，每项 `name,values,fact_ids`；values 为与 labels 等长的数字／null 数组，逐点 fact_ids 也是等长数组，每个已知点对应至少一个事实 ID。null 表示缺失，不当零，不补造数值。下面仅示范共同结构，具体 type 按研究关系选择，不默认此图：

```json
{
  "name":"可比口径","values":[12,10,null],
  "fact_ids":[["F1"],["F2"],[]]
}
```

可选 `layout:wide|half` 默认全宽；落单 half 升级全宽，只有相邻适宜的两张 half 并排。`annotations` 每项 `index,text,fact_ids`，index 为 labels 的零基索引；只标有依据的关键位置。图旁原值表、来源、缺失标记、图／表切换均由生成器处理，不另复制为独立表。

comparison 与 information_gain 是**可选的简短选图备注**，不要求在 JSON 再写两段同义说明。选题与第二单元取舍按 research-method 落实，不增加 score、通过条件或审核字段。仅补充一句事实即可理解的内容并入相关正文，不因有独立表接口就另占一个单元。

## 图型字段速查

| type | 数据条件与额外字段 |
|---|---|
| bar / horizontal_bar | 同单位、同轴水平比较；柱条零基准，长标签优先横条；同单位不代表可计算不同定义数据的差额 |
| dumbbell | 恰好两个同指标、同单位、可比系列；每类显示②−①，百分率差是百分点；缺项不算差额 |
| line | 1–4 个同单位系列共享纵轴；时序至少 3 个可比点，缺失断线；可选 axis_mode=zero（默认）或 focus（自动局部范围且标提示） |
| stacked_bar | 互斥可加总的非负完整组成；不得含 null、负项或父子重叠部分 |
| waterfall | 一个系列、至少三项；roles 为 `["total","delta",...,"total"]`，首项＋中间贡献＝末项，无缺失贡献；残差只能按证据标“其他／未解释” |
| aligned_trends | 2–3 个相关系列，共享至少 3 期，每系列至少 3 个已知点；各系列补 unit，可选 axis_mode；不同单位独立轴，全宽；单位完全相同会自动合并为零基线 line |
| heatmap | labels 是列，series 是行；2–4 行、2–12 列且至少 4 个已知值，同单位同含义；全图统一色阶，不逐行归一化或混成主观评分 |
| scatter | 恰好两个系列分别 X、Y，各补 unit；labels 为对象，至少 3 个完整坐标对；图级 unit 写“各坐标轴分别标注”，缺任一坐标不绘点，不自动拟合因果 |
| range | 下界、上界两个系列，可加区间内点值第三系列；至少 2 个完整区间，同单位；每对象上下界同时有值或同时 null，lower≤point≤upper；加 range_meaning 说明观察／条件范围、期间与依据 |
| combo | 按下节的轴与标记协议；不能只为外观丰富强用组合图 |

瀑布的最大绝对变动不超过首尾最大绝对总量的 15% 时，生成器自动改成总量摘要＋贡献横条；这是布局切换，不是经营重要性阈值。柱条不截断零线，折线局部范围不与别轴斜率或交点比较因果。

### combo 的完整接口

- x_kind 为 `time`（至少 3 期）或 `category`（至少 2 类）。2–4 个系列，每系列除共同字段外填 `mark:bar|line|point,axis:left|right,unit,basis`。basis 简述流量窗口／期末存量／类别口径；至少一个 bar 与一个 line／point，每系列至少两个已知值，连线至少三个。
- 分类组合用 point，不连接无顺序类别；时间组合可用 line。分类布局为共享类别行、系列分列，金额横条和有刻度的位置标记对齐，数值列尾显示；不使用 category_panels 纵向分面。
- 同轴同单位；全部同单位只用 left，不为制造贴合重复建轴。不同单位可左右轴，图级 unit 可写“各轴分别标注”，实际轴单位由系列决定。axis_reason 必填一句简短说明，解释指标共同呈现的关系及轴口径；该字段用于图形的无障碍说明，不重复长段分析。
- combo_axes 可选 `{"left":"zero","right":"focus"}`，默认 zero；有柱的轴保持 zero，仅线／点专属轴可用 focus。刻度由程序决定，不手调上下界。
- 始终全宽，缺失断点，保留逐点精确值与来源。程序不替代单季拆分、同比或单位换算，所需计算先做并记录。

### 样式变化

charts[].view 默认 auto；有 visual_seed 时仅在兼容候选中稳定选择，无种子的旧底稿保留原布局。fixed 固定原型；显式样式只选兼容者，不要求阅读候选函数源码。

- bar／horizontal_bar／dumbbell 可在适宜的条柱形式间变化；两个同口径系列可设 comparison_mode=paired，加入哑铃并保留差值。
- 类别 combo 同单位、零基准时允许横条／短标签分组柱；明确 paired 时可用哑铃。不同单位保持分类对齐；明确双变量关联、恰好两个系列、零基准且至少五个完整对象对时，comparison_mode=association 可加入 scatter。
- time combo、line、waterfall、stacked_bar、aligned_trends、heatmap、scatter、range 保留原语义，不随意跨型。其他比较用默认 comparison_mode=levels，不能错标关系来扩大随机池。
- 同报告有多个 auto 图时，在各自仍有兼容候选的范围内避免相同呈现；不改原值、系列、口径、配色或来源。候选只有一种或随机重复均属正常，不凑更多图。

## 表格与兼容字段

tables 每项 `title,headers,rows,caption,fact_ids,question_ids`，rows 为与 headers 等宽的二维文本。可选 numeric_columns 为数字列零基索引数组；省略自动识别并右对齐对应表头和单元格，特殊单位可显式指定，空数组全部左对齐。不添加单元格色条／进度槽，不重复图内精确表。

**新底稿不必填的内部字段：** questions 的 unknown、variable、answer_form、disclosure_check、disclosure_evidence；hypotheses 的 evidence_review 和 impact_analysis 中四段分析文字；charts 的 comparison、information_gain；visual_limit_reason。它们所表达的研究标准仍适用，内容需体现在最终问题、证据和图形里；特殊未决冲突才用简短内部备注。旧底稿保留这些字段仍可渲染，不要求迁移。

已停用的 alternative、clear_targets、focus_points、dont_ask、careful、analysis、inquiry_gap、steps.gap、tables.bar_columns 不填写、不恢复到页面，也不换标签搬回其内容。旧值由现有渲染器忽略，独有事实按实际需要放入合适正文位置。

直接运行 SKILL.md 所列渲染命令。生成器返回成功即交付；这里没有额外 JSON 检查、成品统计或视觉核查步骤。实际运行报错时才修对应问题，文件已存在时使用新名称保留旧版。
