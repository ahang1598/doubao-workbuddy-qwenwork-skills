# Lark Sheet Conditional Format

## 条件联动使用真实规则，固定标注使用静态样式

按值或规则决定颜色且需要随数据更新时，用 `+cond-format-create` / `+cond-format-update` 创建或维护规则。明确的固定标注、装饰性着色用静态样式；单独出现颜色词不强制改为条件格式。下列指令带条件或联动语义时适用：

- **颜色动作**："标红 / 标黄 / 标绿 / 上色 / 染色 / 涂色 / 表红色 / 表黄色"
- **视觉强调**："高亮 / 突出 / 标记 / 标注 / 区分"——**限带条件语义的**（按值 / 规则决定哪些格上色）；纯装饰性无条件上色（斑马纹、整行固定底色）不在强制范围，按视觉规范直接设背景色
- **条件触发**："重复的标出来 / 异常的圈出来 / 过期的染红 / 大于 X 的标黄 / 不达标的标红"
- **联动语义**："颜色随数据变 / 联动 / 自动更新 / 改了数据颜色也跟着变"
- **数值可视化**："数据条 / 色阶 / 渐变色 / 进度条样式"

需要联动的标色不能只刷静态颜色，例如过期提醒应随日期变化。用户要求一次性的固定标记时，不据此增加联动规则。

**大数据量首选**：当数据量 > 1000 行时，条件格式是首选——它由飞书自身渲染，比"本地脚本逐行计算 + `+cells-set` 写静态背景色"更高效、更稳（颜色还能随源数据自动联动）。

## 使用场景

读写条件格式规则（`+cond-format-list|create|update|delete`）；仅用户要求核验计算后样式时查 `+cond-format-result-get`（或同次取数加 `+cells-get --include conditional_format`）。

已有规则需修改且缺定位时先读配置；否则复用已有字段、范围与规则ID，直接创建/更新/删除。成功回执后，没有后续定位需要、用户核验要求或已知异常时，直接继续任务或交付，不追加规则列表、计算样式查询或导出截图。应用范围沿用实际行号，首尾均包含；排除表头不再减末行，统计范围与应用范围分别覆盖全部适用记录，行号有缺口时分段，构造见 `references/lark-sheets-read-data.md`。

**常见配置错误（必须注意）**：
- **范围与触发粒度一致**：逐格条件用相对引用，整行条件锁定判定列；条件表达式必须引用用户指定的**实际判定指标列**（如统一币种折算列、环比/变化值列、净值列），不得误引原始币种列或绝对成绩列。逐格规则只引用当前格，避免将逐格条件写成整行着色
- **`style.back_color` vs `style.fore_color` 的中文语义**：用户中文语境下的"**标红/染色/标记**"指**单元格背景色**，用 `back_color`；"**文字红/字体红/把字变红**"才用 `fore_color`。默认无说明时选 `back_color`。用户说"**标红**"用标准红 `back_color: "#FF0000"`（或按原表风格用浅红底 `#FFC7CE` 配深红字 `#9C0006`）；说"**高亮/突出**"用浅色底（如 `#FFE6E6` / `#FFF2CC`）配合可选的 `fore_color` 加深字体——把"标红"做成浅粉会被认为没按要求标色，也不得将标红/警示条件格式设为黑底白字（`#000000`）等与原表冲突的异常底色
- **日期比较先区分有效日期、空值与异常文本**：确认日期为数值型后，可用 `=AND(ISNUMBER(E1),E1<TODAY())` 判断早于今天，包含当天时按用户要求改为 `<=`。文本日期先按明确格式解析；无效日期另列为异常，不把它当成未过期或自动纠正成别的日期，也不把空白当作 0 标红。
- **公式条件注意引用方式**：自定义公式条件中的单元格引用需要根据实际场景选择相对/绝对引用（如 `=E1<=TODAY()` 而非 `=$E$1<=TODAY()`，后者只比较一个格）
- **判重先确定字段与保留规则**：`duplicateValues` 只按单列判重；多字段用 `COUNTIFS` 等表达联合条件，或构造不会因分隔符而碰撞的辅助键。标记重复组全部成员使用全区间计数 `>1`，仅标记第二次及以后出现使用从首行到当前行的累计计数 `>1`；两者不可互换。编号按文本处理，条件值含 `*`、`?`、`~` 时按函数语义转义或改用精确比较，避免通配符扩大匹配。

⚠️ **用户明确要求“辅助列 + 条件格式”两步走时，禁止用 `expression` 绕过**（如“增加辅助列/判断列/标记列，再/然后标记…”、“先计算/判断 XX 是否 YY，再标记”；用户要肉眼看到表内判断列，缺辅助列视为操作不完整；仅未要求辅助列、只要“标红符合条件的行”时才单独用 `expression`）：
1. 先写新增列表头，用 `+cells-set`（按 `references/lark-sheets-write-cells.md`）在全部适用记录写判断公式（如 `=IF(A2>B2,"是","否")`，禁部分写公式部分写死值）；
2. 再基于辅助列创建条件格式（如 `rule_type: "expression"`, `ranges: ["A2:H100"]`, `attrs: [{formula: ["=$H2=\"是\""]}]`, `style: {back_color: "#FFECEC"}`）。

**按字段语义设置条件引用**：用已读取的表头、字段值与类型信息确定列对应。表头含义不明或类型信息不足时，再读取相关数据；不凭列名猜日期、数值或文本含义。

## 辅助判断列与动态高亮示例

需要展示规则判断并动态标记结果时，可采用「判断公式 → 辅助列 → 条件格式」。这也是导入不支持元素时的一个候选方案；是否替代按 `references/lark-sheets-workbook.md` 的通用原则选择，不要求采用本例。此实现用于提示，不会阻止录入。

采用本例时，先从源文件或用户要求读取判断规则、作用范围和空值策略，不从已丢失配置的在线表猜规则。按 `references/lark-sheets-write-cells.md` 确认真实表头行、首条数据行及空白辅助列；辅助列只放在允许新增的范围内。公式与条件格式范围保留实际业务条件，起止行按实际数据首行至真实末行（`max_row`）全覆盖（不按首屏估算截断末行），涉及唯一性时覆盖实际输入全区间。重复标红先区分全部重复行（整区间 `COUNTIFS>1`）与仅非首次重复行（待删场景用向上累计 `COUNTIFS($B$2:B2,B2,...)>1`），多字段联合键保留前导零文本态。

示例仅演示「允许空白；录入值为非负数字且不超过同一行上限」：已确认 B 列是上限、C 列是录入值，字段表头在第 2 行、数据在第 3–12 行，F 是原末列、G 全空且允许新增。按真实结构和源规则改写，不能照抄字母与行号；要求必填时空值须返回「非法」，不能沿用示例的空字符串分支。

```bash
# 先继承表头与数据样式；不覆盖上方合并标题
lark-cli sheets +range-copy --url "<表格URL>" --sheet-name "<真实表名>" \
  --source-range "F2:F12" --target-range "G2" --paste-type formats
lark-cli sheets +cells-set --url "<表格URL>" --sheet-name "<真实表名>" \
  --range "G2" --cells '[[{"value":"输入校验"}]]'

# 写入辅助列公式并按相对引用扩展；IFERROR 按本例规则将输入错误归为非法
lark-cli sheets +cells-set --url "<表格URL>" --sheet-name "<真实表名>" \
  --range "G3" --cells '[[{"formula":"=IFERROR(IF(C3=\"\",\"\",IF(AND(ISNUMBER(C3),C3>=0,C3<=B3),\"合法\",\"非法\")),\"非法\")"}]]' \
  --copy-to-range "G3:G12"

# 锁辅助列、让行号随数据行变化，范围不含表头
lark-cli sheets +cond-format-create --url "<表格URL>" --sheet-name "<真实表名>" \
  --rule-type expression --ranges '["A3:G12"]' \
  --properties '{"attrs":[{"formula":["=$G3=\"非法\""]}],"style":{"back_color":"#FF0000"}}'
```

写入后按回执处理 `formula_errors` 和失败项，修复仅作用于已确认受影响的范围；成功后继续用户要求的后续操作或交付。

采用该方案时，在交付说明中写明实际判断规则和使用限制，例如「提示非法值，不会阻止录入」，并列出与原实现的差异。

### 仅按用户明确要求核验该方案

按用户要求选择诊断范围与项目，以下命令用于公式及条件格式结果核验：

```bash
lark-cli sheets +formula-verify --url "<表格URL>" --sheet-name "<真实表名>" \
  --range "G3:G12" --exit-on-error
lark-cli sheets +cond-format-list --url "<表格URL>" --sheet-name "<真实表名>"
lark-cli sheets +cond-format-result-get --url "<表格URL>" --sheet-name "<真实表名>" \
  --range "A3:G12"
```

按实际规则比对合法值、非法值、上下界和允许的空值；涉及唯一性时包含重复记录。用户要求测试动态联动时，在独立测试副本中修改输入并观察提示与颜色，不为测试改写用户原始记录。公式诊断返回 `partial` 时说明未覆盖范围，按所需诊断范围拆分继续。

## Flags

### `+cond-format-list`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--rule-id` | string | optional | 按规则 id 过滤 |

### `+cond-format-result-get`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | required | A1 范围，如 `A1:F10`（不带 sheet 前缀；用 `--sheet-id` / `--sheet-name` 指定 sheet） |
| `--max-chars` | int | optional | 单次返回字符上限，默认 500000（防止返回内容过大） |

### `+cond-format-create`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--properties` | json(@/-) | required | 规则配置 JSON，含 `style`（命中样式，必填）和 `attrs?`（规则参数列表，因 `rule_type` 不同结构而异）/ `has_ref?`。`rule_type` 和 `ranges` 已拎为独立 flag |
| `--rule-type` | string | required | 条件格式规则类型；优先级高于 `--properties` 中同名字段（可选值：`duplicateValues` / `uniqueValues` / `cellIs` / `containsText` / `timePeriod` / `containsBlanks` / `notContainsBlanks` / `dataBar` / `colorScale` / `rank` / `aboveAverage` / `expression` / `iconSet`） |
| `--ranges` | json-arr(@/-) | required | 应用条件格式的 A1 范围 JSON 数组（如 `["A1:A100","C2:C50"]`）；优先级高于 `--properties` 中同名字段 |

### `+cond-format-update`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--rule-id` | string | required | 目标规则 id |
| `--properties` | json(@/-) | required | 规则配置 JSON，结构同 `+cond-format-create` 的 `--properties`；update 是整组覆盖式 |

_同 `+cond-format-create`：`--rule-type`、`--ranges`_

### `+cond-format-delete`（high-risk）

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--rule-id` | string | required | 目标规则 id |

## Schemas

> 顶层字段速查；深层见示例或 `--print-schema`。

### `+cond-format-create` `--properties` / `+cond-format-update` `--properties`

_创建/更新的条件格式属性_

**顶层字段**：
- `rule_type` (enum) — 条件格式规则类型 [duplicateValues / uniqueValues / cellIs / containsText / timePeriod / containsBlanks / notContainsBlanks / dataBar / colorScale / rank / aboveAverage / expression / iconSet] — ⚠️ 已独立为 `--rule-type`，勿重复填
- `ranges` (array<string>) — 应用条件格式的 A1 范围列表 — ⚠️ 已独立为 `--ranges`，勿重复填
- `style` (object) — 命中规则时应用的单元格样式 { back_color?: string, fore_color?: string, text_decoration?: enum, font?: enum }
- `attrs` (array<oneOf>?) — 规则参数列表
- `has_ref` (boolean?) — 可选

## Examples

### `+cond-format-list`

```bash
# 列出当前 sheet 全部条件格式规则（拿 rule_id 供 update/delete）
lark-cli sheets +cond-format-list --url "..." --sheet-id "$SID"
```

### `+cond-format-create`

`--rule-type` / `--ranges` 是独立 flag（不要再放 `--properties`）；`style` / `attrs` 等结构走 `--properties`：

```bash
# 重复值高亮
lark-cli sheets +cond-format-create --url "..." --sheet-id "$SID" \
  --rule-type duplicateValues --ranges '["A1:A100"]' \
  --properties '{"style":{"back_color":"#FFD7D7"}}'

# 数据条
lark-cli sheets +cond-format-create --url "..." --sheet-id "$SID" \
  --rule-type dataBar --ranges '["B2:B100"]' \
  --properties @rule.json
```

### `+cond-format-result-get`

用于读取条件格式**计算后的样式结果**，不是读取规则对象，也不是写入后必走步骤。仅用户要求查看/核验结果或已知具体异常需定位时使用；相邻目标合并为一个必要范围，远隔区域分段，不逐格串行查询。同轮已有完整有效结果且数据、规则与时间条件未变时直接复用；失败/部分回执只恢复未完成范围，不修改源数据试色。

CLI 会对白名单字段做输出裁剪：顶层只保留警告、分页和返回单元格计数；每个 range 只保留请求/实际范围、真实行列坐标、截断标记和二维 `cells`；每个 cell 只保留 `cell_styles`，不返回 `value` / `formula` / `note` / `data_validation` / `border_styles` 等其它单元格数据。`cell_styles` 是底层开启条件格式计算后得到的最终合并样式，不包含 `rule_id` 或独立的命中标记。该命令不支持 `--output-path`，需存盘时 Bash（含 Git Bash）/ zsh 用 `> file.json`；PowerShell 用 Python `subprocess.run(..., capture_output=True)` 将 `stdout` 原始字节写入二进制文件并分开处理 `stderr` 与退出码。

```bash
# 读取 B2:B10 的条件格式命中样式，返回 cell_styles.background_color / font_color 等
lark-cli sheets +cond-format-result-get --url "..." --sheet-id "$SID" \
  --range "B2:B10"

# 如果只想在普通读取里临时合并条件格式，也可用 +cells-get --include conditional_format
lark-cli sheets +cells-get --url "..." --sheet-id "$SID" \
  --range "B2:B10" --include conditional_format
```

### `+cond-format-update`

整组覆盖式：先 `+cond-format-list --rule-id <id>` 拿当前完整配置，改后整组传回。

### `+cond-format-delete`

```bash
lark-cli sheets +cond-format-delete --url "..." --sheet-id "$SID" --rule-id "$RULE_ID" --yes
```

> 一次只删一个 `--rule-id`。要删**多个**条件格式时，先 `+cond-format-list` 拿到各 `rule-id`，再用 `+batch-update` 把多个 `+cond-format-delete` 合并为单次批量提交（fail-fast，失败处置见 `references/lark-sheets-batch-update.md`），不要逐个调用。

### 校验约束

- 按 `--rule-type` 填写 `--properties` 的 `attrs` 数组。`cellIs` 项需 `compare_type` 和 `value`，`expression` 项需 `formula` 数组，`colorScale` 按顺序提供 2–3 个含 `value_type` 和 `color` 的对象，按阈值类型补 `value`。完整字段见 `--print-schema --flag-name properties`。

===== 全文完（共 190 行）=====
