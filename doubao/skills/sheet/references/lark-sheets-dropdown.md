# Lark Sheet Dropdown

管理飞书表格单元格下拉列表（数据验证）：查看已有下拉配置（`+dropdown-get`）、设置单区域下拉（`+dropdown-set`）、批量更新多区域下拉（`+dropdown-update`）及删除下拉规则（`+dropdown-delete`，high-risk 需 `--yes`）。

## 选项来源：`--options` 与 `--source-range` 二选一

| flag | 选项来源 | 适用场景 |
|---|---|---|
| `--options '["a","b","c"]'` | 写在命令里的固定列表 | 选项集是常量、不需要事后维护 |
| `--source-range ''\''Sheet1'\''!T1:T3'` | 已有单元格里的值 | 选项要跟数据动态同步；想维护一张「枚举值」列后多处引用 |

两个 flag **必须传一个、且只能传一个**——同时传或都不传，CLI 会立刻报错。`--source-range` 用 A1 + sheet 前缀写法（如 `'Sheet1'!T1:T3`，sheet 名按 A1 标准单引号包裹），可以指同 sheet 也可以指其它 sheet（如 `'Refs'!A1:A10`）。

## 多选下拉：验证规则与选中值是两层数据

`+dropdown-set --multiple` 只把目标单元格的验证规则设为“允许多选”，**不会写入当前选中值**。后续用 `+cells-set` 填充多选结果时，必须把每个选项写成 `multiple_values` 数组项；不要把多个选项用逗号拼成一个普通 `value`，否则整串会被当成单值并触发数据验证失败。

```bash
# 先创建允许多选的下拉规则
lark-cli sheets +dropdown-set \
  --spreadsheet-token shtXXX --sheet-id "$SID" \
  --range "E2:E15" \
  --options '["A","B","C","D"]' \
  --multiple

# 再向 E6 写入 3 个选中值
lark-cli sheets +cells-set \
  --spreadsheet-token shtXXX --sheet-id "$SID" \
  --range "E6" \
  --cells '[[{"multiple_values":[{"value":"A"},{"value":"B"},{"value":"C"}]}]]'
```

## 配色：新建默认用内置色板，更新保留已有配色

下拉**默认带胶囊高亮**——新建时不传 `--highlight` / `--colors`，所有选项按内置 10 色色板循环上色，跟 UI 手动配下拉的默认行为对齐。只有用户明确指定自定义颜色，或选项具有清晰的语义配色（如状态、风险、优先级，且颜色有助于理解）时才传 `--colors`。

下拉胶囊文字默认是黑色。自定义颜色时应使用**浅色、低饱和度背景**，避免鲜艳或偏深的色值影响可读性。

`+dropdown-update` 会重写整条验证规则（覆盖选项、多选开关、高亮开关与配色）。若用户只改选项且未要求重置已有设置，先用 `+dropdown-get` 回读原规则的 `data_validation`（含 `enable_highlight`、`highlight_colors`、`support_multiple_values` 以及 `items` / `range`）：
- **配色按选项位置对应**：不要直接原样回传旧 `highlight_colors`（删减选项会触发 `--colors` 超长报错，调换顺序会互换颜色）；应先建立「原选项值 → 颜色」映射，再按新选项顺序重新组装 `--colors`（删除项同步移除，新增项排在末尾留空自动补色或指定浅色）。
  - 固定列表（`list`）：直接用 `+dropdown-get` 返回的 `items` 与 `highlight_colors` 按下标建立映射。
  - 引用单元格区域（`listFromRange`）：`+dropdown-get` 只返回源区域地址 `range` 和按行排列的 `highlight_colors`，**不含选项文本**；若要更换或重排来源并保留配色，须在变更前先读取旧源区域的单元格值，再与 `highlight_colors` 对齐建立映射并按新顺序组装 `--colors`。
- **高亮开关**：若回读到 `enable_highlight: false`，必须显式传 `--highlight=false` 才能保持无高亮，省略会恢复默认胶囊配色。
- **多选与分批**：若回读到 `support_multiple_values: true`，须同时传 `--multiple`（省略会退回单选）；若多个目标区域的多选、高亮或配色设置不同，应按设置分组分批更新。

| 想要的效果 | 怎么传 |
|---|---|
| 新建时使用默认色板 | 都不传 `--highlight` / `--colors` |
| 更新时保留已有配色、高亮与多选状态 | 先 `+dropdown-get` 回读（`listFromRange` 另读旧源区域值）：按「原选项值 → 颜色」映射依新顺序组装 `--colors`；读到 `enable_highlight: false` 时传 `--highlight=false`；读到 `support_multiple_values: true` 时传 `--multiple` |
| 用户明确要求或选项有语义配色 | 只传浅色、低饱和度的 `--colors '["#hex",...]'`（不需要再传 `--highlight`） |
| 纯白下拉、不要高亮 | 传 `--highlight=false`（注意 `=false` 不能省，单写 `--highlight` 等价于 `true`） |

`--colors` 长度**可以短于**选项数（list 模式短于 `--options` 长度，listFromRange 模式短于 `--source-range` 的单元格数），未指定的选项按内置色板循环补色；但**不能长于**——CLI 在 Validate 阶段就会拦截，错误形如 `--colors length (4) must not exceed dropdown source size (3)`。

当 `--highlight=false` 显式关闭高亮时，`--colors` 即使传了也会被忽略（语义自相矛盾，但不报错）。

> ⚠️ **`--source-range` 必须带 sheet 前缀**（即使跟 `--range` 同 sheet）。回读这种 listFromRange 下拉单元格时，`data_validation.range` 看起来不带 sheet 前缀（形如 `$T$1:$T$3`），若要写回 `--source-range`，**必须自己重新补上 sheet 前缀**，否则会被拒。
>
> ⚠️ **`--ranges` 的 sheet 前缀支持标准 A1 单引号写法**——`+dropdown-update` / `+dropdown-delete` 的 `--ranges` 每项必须带 sheet 前缀；普通表名可裸写（如 `明细!A2:A100`），**表名含 `!` 等特殊字符时必须用单引号包裹**（如 `'Q1!预算'!A2:A100`），去掉引号会导致表名与范围拆错。`--source-range` 与 `--range` 同样遵循标准 A1 写法。

## Shortcuts

| Shortcut | Risk | 分组 |
| --- | --- | --- |
| `+dropdown-get` | read | 对象 |
| `+dropdown-set` | write | 对象 |
| `+dropdown-update` | write | 对象 |
| `+dropdown-delete` | high-risk-write | 对象 |

## Flags

### `+dropdown-get`

_公共四件套 · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | required | A1 范围，如 `A2:A100`（不带 sheet 前缀；用 `--sheet-id` / `--sheet-name` 指定 sheet） |

### `+dropdown-set`

_公共四件套 · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--range` | string | required | 目标范围（A1 格式，如 `A2:A100`） |
| `--options` | string + File + Stdin（复合 JSON） | xor | 下拉选项 JSON 数组，例如 `["opt1","opt2"]`。服务端不限制选项数量，也不限制单个选项长度；含逗号的选项可以接受（写入时会自动转义）。大量选项建议改用 `--source-range`。 |
| `--colors` | string + File + Stdin（简单 JSON） | optional | 下拉胶囊背景色，RGB hex 数组。新建时默认不要传：省略即使用内置 10 色色板；仅在用户明确要求或选项有清晰语义配色时传。胶囊文字默认黑色，应选浅色、低饱和度背景。长度可短不可长——超长 Validate 拦截（`--colors length (N) must not exceed dropdown source size (M)`），未指定项按内置色板循环补色。单独传即生效；`--highlight=false` 时被忽略。 |
| `--multiple` | bool | optional | 启用多选；默认 `false`。本 flag 只设置验证规则，不会写入选中值；后续用 `+cells-set` 写值时必须传 `multiple_values` 数组，不要传逗号拼接的 `value` |
| `--highlight` | bool | optional | 下拉胶囊背景色高亮开关。**不传 = 开**（按内置 10 色色板循环上色）；`--highlight=false` 关闭得到纯白下拉。配色用 `--colors` 覆盖。 |
| `--source-range` | string | xor | listFromRange 模式的下拉源 range，A1 表示法 + sheet 前缀（如 `'Sheet1'!T1:T3`）。映射到 server `data_validation.range`，搭配 server `data_validation.type='listFromRange'` 自动生效。跟 `--options` 二选一：传 `--options` 走 inline 列表（type=list），传本 flag 走 range 引用（type=listFromRange）。`--colors` 长度规则不变（≤ 源 range 单元格数），`--highlight` / `--multiple` 行为相同。当 `--highlight` 开启且 source 覆盖单元格数超过 2000 时，服务端会将该下拉判为 option-error（这是不支持的组合）；CLI 会在返回结果的 `data.warnings` 中给出 warning。如需取消，传 `--highlight=false`。 |

### `+dropdown-update`

_公共：URL/token（无 sheet 定位） · 系统：`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--ranges` | string + File + Stdin（简单 JSON） | required | 目标范围 JSON 数组（最多 100 个），每项必须带 sheet 前缀（如 ["Sheet1!A2:A100","'Q1!预算'!C2:C100"]，支持标准 A1 单引号，表名含 ! 等特殊字符时须用单引号包裹）；前缀必须与 sheet 真实显示名完全一致（含大小写），不接受 sheet reference_id |
| `--options` | string + File + Stdin（复合 JSON） | xor | 下拉选项 JSON 数组，例如 `["opt1","opt2"]`。服务端不限制选项数量，也不限制单个选项长度；含逗号的选项可以接受（写入时会自动转义）。大量选项建议改用 `--source-range`。 |
| `--colors` | string + File + Stdin（简单 JSON） | optional | 下拉胶囊背景色，RGB hex 数组（按选项位置对应）。更新会重写整条验证规则：若用户未要求重置配色，先用 +dropdown-get 回读（listFromRange 须在变更前另读旧源区域单元格值），按「原选项值 → 颜色」映射依新顺序组装本 flag（切勿在删减/重排选项后原样回传旧 highlight_colors）；若回读到 enable_highlight: false 则改传 --highlight=false；省略会按内置 10 色色板重建。用户明确要求新配色或选项有清晰语义配色时，应选浅色、低饱和度背景以适配黑色文字。长度可短不可长——超长 Validate 拦截（--colors length (N) must not exceed dropdown source size (M)），未指定项按内置色板循环补色。单独传即生效；--highlight=false 时被忽略。 |
| `--multiple` | bool | optional | 启用多选。本 flag 只更新验证规则，不会写入选中值；后续用 `+cells-set` 写值时必须传 `multiple_values` 数组，不要传逗号拼接的 `value` |
| `--highlight` | bool | optional | 下拉胶囊背景色高亮开关。**不传 = 开**（按内置 10 色色板循环上色）；`--highlight=false` 关闭得到纯白下拉。配色用 `--colors` 覆盖。 |
| `--source-range` | string | xor | listFromRange 模式的下拉源 range，A1 表示法 + sheet 前缀（如 `'Sheet1'!T1:T3`）。映射到 server `data_validation.range`，搭配 server `data_validation.type='listFromRange'` 自动生效。跟 `--options` 二选一：传 `--options` 走 inline 列表（type=list），传本 flag 走 range 引用（type=listFromRange）。`--colors` 长度规则不变（≤ 源 range 单元格数），`--highlight` / `--multiple` 行为相同。当 `--highlight` 开启且 source 覆盖单元格数超过 2000 时，服务端会将该下拉判为 option-error（这是不支持的组合）；CLI 会在返回结果的 `data.warnings` 中给出 warning。如需取消，传 `--highlight=false`。 |

### `+dropdown-delete`

_公共：URL/token（无 sheet 定位） · 系统：`--yes`、`--dry-run`_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--ranges` | string + File + Stdin（简单 JSON） | required | 目标范围 JSON 数组（最多 100 个），每项必须带 sheet 前缀（如 ["Sheet1!E2:E6","'Q1!预算'!E2:E6"]，支持标准 A1 单引号，表名含 ! 等特殊字符时须用单引号包裹）；前缀必须与 sheet 真实显示名完全一致（含大小写），不接受 sheet reference_id |

## Schemas

> 复合 JSON flag 字段速查（只列顶层 + 一层嵌套）。深层结构看下方 `## Examples`，或用 `--print-schema` 读完整 JSON Schema（用法见 SKILL.md「公共 flag 速查」与「Agent 使用提示」）。

### `+dropdown-set` `--options` / `+dropdown-update` `--options`

_列表选项_

**数组项**（类型 string）：
- 标量：string

## Examples

### `+dropdown-get`

```bash
lark-cli sheets +dropdown-get \
  --url "https://example.feishu.cn/sheets/shtXXX" --sheet-name "明细" \
  --range "A2:A100"
```

### `+dropdown-set`

**`--options` 模式 — 默认色板（最常见）**：

```bash
lark-cli sheets +dropdown-set \
  --url "https://example.feishu.cn/sheets/shtXXX" --sheet-id "<id>" \
  --range "A2:A100" \
  --options '["待开始","进行中","已完成","已取消"]'
```

**用户明确要求语义配色时**：

```bash
lark-cli sheets +dropdown-set \
  --url "https://example.feishu.cn/sheets/shtXXX" --sheet-id "<id>" \
  --range "A2:A100" \
  --options '["待开始","进行中","已完成"]' \
  --colors '["#E8F3FF","#FFF3D6","#E8F8E8"]'
```

**`--source-range` 模式**（先在 `'Sheet1'!T1:T3` 维护选项，再让 `B2:B21` 引用它）：

```bash
lark-cli sheets +dropdown-set \
  --url "https://example.feishu.cn/sheets/shtXXX" --sheet-id "<id>" \
  --range "B2:B21" \
  --source-range ''\''Sheet1'\''!T1:T3'
```

**纯白下拉**（仅用户明确要求“不要彩色”时使用）：

```bash
lark-cli sheets +dropdown-set \
  --url "https://example.feishu.cn/sheets/shtXXX" --sheet-id "<id>" \
  --range "A2:A100" \
  --options '["低","中","高"]' \
  --highlight=false
```

### `+dropdown-update` / `+dropdown-delete`

`+dropdown-update`（多 range 批量更新）的目标 `--ranges` 是 JSON 数组（每项带 sheet 前缀，表名含 `!` 等特殊字符时用单引号包裹），会将同一份选项、多选开关、高亮开关与配色整条替换到所有 range——仅改选项时需回读原规则（`listFromRange` 另在变更前读旧源区域值），按选项值映射重排 `--colors`（读到 `enable_highlight: false` 时传 `--highlight=false`），并在读到 `support_multiple_values: true` 时透传 `--multiple`（不同多选、高亮或配色设置的区域应分批更新）；`+dropdown-delete` 属 high-risk-write，需先 `--dry-run` 确认后再带 `--yes` 执行。

```bash
# 批量更新单选下拉规则（按原选项值匹配旧颜色并按新顺序组装 --colors；读到 enable_highlight: false 时改传 --highlight=false）
lark-cli sheets +dropdown-update --url "https://example.feishu.cn/sheets/shtXXX" \
  --ranges '["明细!A2:A100","汇总!B2:B50"]' \
  --options '["待开始","进行中","已完成"]' \
  --colors '["#E8F3FF","#FFF3D6","#E8F8E8"]'

# 更新已有多选下拉时必须同时传 --multiple，否则会退回单选
lark-cli sheets +dropdown-update --url "https://example.feishu.cn/sheets/shtXXX" \
  --ranges '["'\''Q1!预算'\''!E2:E15"]' \
  --options '["A","B","C","D"]' \
  --multiple

# 删除下拉规则（high-risk，先 --dry-run 预览）
lark-cli sheets +dropdown-delete --url "https://example.feishu.cn/sheets/shtXXX" \
  --ranges '["明细!A2:A100"]' --dry-run
```

===== 全文完（共 197 行）=====
