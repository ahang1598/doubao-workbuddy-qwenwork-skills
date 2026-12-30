# Lark Sheet Chart

## 真对象硬约束与入口决策

要求在飞书表格画图/可视化时，**必须**用图表命令创建真实图表对象，**禁止**用 matplotlib/seaborn 生成静态图片插入（飞书不支持的图表能力按 `references/lark-sheets-workbook.md` 交付完整 Excel）。多组图表复用同一已聚合数据；只改配置时更新原图，不重建数据表、不删图重建，不因可选缩略图失败改交静态图。

**入口决策顺序**（不从原始 snapshot 起步）：
1. 单图创建 → `+chart-create-basic`（支持 `column`/`bar`/`line`/`area`/`pie`/`scatter`/`combo`/`radar`/`bubble`/`waterfall`/`pareto`）
2. 多图创建 → `+batch-chart-create`（每项直接扁平填 `+chart-create-basic` flags + sheet 定位，勿套 `shortcut`/`input`；保留成功项，按原始 `index` 仅重试 `failed` 项）
3. 改数据源/方向/系列 → `+chart-data-update`；改标题/轴/图例/标签/堆叠/平滑/整图配色 → `+chart-config-update`。命令会自行读取快照，已知目标 `chart_id` 时不先调 `+chart-list`。
4. 多图独立改配置或数据源 → 一次 `+batch-chart-update`，每图一项；同图的配置和数据源更新不能放同批，按依赖顺序分别执行。
5. 高级单系列/单数据点/仅改尺寸/特殊字段 → `+chart-create` / `+chart-update --properties`。创建用 `+chart-create --print-example <type>` 取最小模板；更新遇未知字段才用 `--print-schema --flag-name` 查所需子树，已查同一路径直接复用。同一图的高级变更合成一次局部更新；删除 → `+chart-delete`（high-risk）。

**查看已有图表**：复用同一子表中仍有效的 `chart_id`、布局和快照；缺少所需信息才调 `+chart-list`。结果为 `sheets[].charts[]`（`chart_id`/`details.position`/`details.offset`/`details.size`/`details.snapshot`）；只需查看已知的单图时用 `--chart-id` 过滤，`--only-thumbnail` 只取渲染缩略图。布局或配置变化后不复用受影响的数据。该命令不支持 `--output-path`，需存盘时 Bash（含 Git Bash）/ zsh 用 `> file.json`；PowerShell 用 Python `subprocess.run(..., capture_output=True)` 将 `stdout` 原始字节写入二进制文件并分开处理 `stderr` 与退出码。

**典型工作流**：确认表头与数据范围 → 随包有尺寸建议器时取 `data.create_flags.width`/`height`，无脚本时按下文尺寸硬下限设置 → **首次创建一次性传齐**标题、轴标题、图例、数据标签与建议尺寸。失败恢复：按 stderr 修正一次参数（勿把 `--dry-run` 内部 body 复制回命令）；批量顶层 `ok=true` 不代表全成功，查 `succeeded`/`failed`/`results[index]` 仅重跑失败项；结果不符以回读 snapshot 为准在原图语义更新；空输出先查退出码并回读；同类修正再败则停猜 schema 并如实报告。

**图片图表 → 真图表迁移**：① `+float-image-list` 读待替换浮图 ID/位置/尺寸（不混用图片 ID 与图表 ID，不误删 logo/说明图）；② 要求配色样式一致时须用宿主图像理解能力核对原图（无视觉能力先确认或说明未复刻）；③ 优先语义参数按原位置尺寸创建真图表；④ 创建成功后按 `references/lark-sheets-float-image.md` 高风险流程 `+float-image-delete` 删除对应原图（创建失败保留原图）。

## 创建前必查清单（维度 / 尺寸 / 轴 / 标签 / 配色）

- **多图与数量词**：用户要求用多个图表分别展示不同分析（如“占比饼图+数量柱形图”）须按要求分别创建；仅提到多种分析不代表要求制图。遇“每个/每天/分别/各一张图”先数清实体数 `N`，把全部目标图 `M` 写进清单并分别创建（多系列合图不能替 `N` 张独立图；多张单维图不能替分组图）。
- **表头与范围硬规则**：按列标题指定轴/系列时，**必须先 `+cells-get` 读首行表头**确定 1-based `--dim1-index` / `--dim2-indexes`（或气泡图 `--key/x/y/group/size-index`，与 dim1/dim2 互斥），禁猜列号。每图仅 1 个 `dim1`（不支持多级横轴）、最多 50 个数值系列（超限先做汇总/Top-N）；饼图/排列图仅 1 个数值系列，组合图 ≥2 个。
  - 默认 `--data-range` 含真实表头（跳过上方合并大标题）；表头与数据分离时 `--data-range` 传纯数据、`--header-range` 传对应一行（column）或一列（row）覆盖全部维度；均支持逗号多范围与跨子表。
  - **横向类别行**：日期/月份等类别横排时，类别行与数值行同放 `--data-range` 并传 `--data-direction row`（类别行不进 `--header-range`）。
  - **数据源含隐藏行列或筛选**：需展示隐藏/被筛选数据时设 `snapshot.data.includeHiddenOrFilter: true`（默认关闭）；新建仅展示可见数据可省略，已有图切回仅可见用 `+chart-update --properties '{"snapshot":{"data":{"includeHiddenOrFilter":false}}}'` 显式关闭。
  - 数据源须为数值/日期型（`+cells-set` 设 `number_format`），坐标轴格式沿用源单元格格式，不可给 `axes[].label` 编造 `format`。
- **尺寸建议器（随包提供时创建前运行）**：参数须与创建命令一致（含 `--aggregate-categories`、组合图 `--series-*`、轴标题与标签策略），将返回的 `data.create_flags.width`/`height` 原样用于创建（含 `--dry-run`）；若 `size_alone_is_insufficient=true` 先按 `layout_advice` 调结构再重算：

```bash
python3 scripts/lark_chart_size_advisor.py "<表格 URL 或 spreadsheet token>" \
  --worksheet-id "<reference_id>" \
  --chart-type column --data-range "'Sheet1'!A1:C10" \
  --dim1-index 1 --dim2-indexes 2,3 \
  --data-labels value --legend-position bottom --title "销售额对比"
```

- **类别汇总**：新建普通图表默认 `--aggregate-categories=false`（不汇总同名类别），需按类聚合时才传 `true`（高级 `snapshot.data.dim1.serie.aggregate` 同理；更新省略则保留；气泡/排列图用各自规则）。
- **坐标轴与双轴**：未要求固定 Y 轴时省略 `--y-axis-min`/`--y-axis-max`（固定须双界同传，且按实际绘制值/堆积累加值算，不可用源单列极值；瀑布图禁主动设 Y 轴范围）。散点图（`--x-axis-numbers-as values`）或气泡图数据远离 0 且无需 0 基准时，用 `--x-axis-min`/`--x-axis-max`（气泡图建后 `+chart-config-update`）收紧 X 轴，勿改成 `text`。组合图默认首系列左柱、其余右折线；单位/量级相差约 1 个数量级须用 `--series-y-axes` 将小量级/比率放右轴并标清双轴标题。
- **数据标签开关、避让与单点标签**：
  - 折线图及组合图折线系列**默认关闭**逐点标签（折线传 `--data-labels none`，组合图省略全局改用 `--series-data-labels`，如 `value,none`）；其他基础图默认 `--data-labels value`（不凭点数多预先关）。
  - `--data-label-position` 仅用户明确指定且已有标签时传（普通非堆叠柱形图一般 `outside`），不单独开启标签。
  - **系列与单点定位**：`series[].index` 与 `--dim2-indexes`、`data.dim2.series[].index` 一致，按数据区从 1 数列（首列为分类时系列从 2 起）。目标线/阈值线用重复值列作 `line` 系列且不显逐点标签（勿叠稀疏 `scatter` 影响 Excel 导出）。仅标末点/峰值时关闭全局与系列标签，在 `series[].points.point[]`（`index` 1-based 不含表头）设 `labels`/`size`（配 `--aggregate-categories=false`）。
  - **高级标签与避让**：`plotArea.plot.labels` 对象存在即开启（关闭须省略或更新传 `labels: null`）。已有组合图改为按系列显示时，显式清除全局 `labels: null`，仅在需保留的系列上设标签。全部关闭时也清除系列和 `points.point[].labels`。全局标签仍重叠可设 `overlap: true`（仅全局生效，组合图逐系列策略须保持全局缺省，不可写 `{overlap:true}` 开启全局标签）。调整已有系列标签或横轴倾斜标签时，先扩宽图表（`+chart-update` 改 `size`）+ `--x-axis-label-angle 0` 恢复水平；改 `series` 数组须先回读完整 `series` 再回写。
- **配色与文案**：新建未指定配色时省略 `--colors`/`--color-palette`（用 tool 默认色板）；指定/复刻时传 `--colors`（数与系列一致）或预设 `--color-palette`；已有图未要求改色则保留。同指标跨图同色。标题/轴文案用自然语言概括对象/指标/单位，禁写单元格引用、公式、内部 ID、占位符或空括号。

## 需求→图表类型映射

| 用户说 | 图表类型 | 要点 |
|---|---|---|
| 占比 / 比例 / 各XX占多少 | 饼图 `pie` | 单数值系列，默认 `--legend-position bottom` 并加宽画布防标签截断；类别过多改 Top-N/条形图 |
| 对比 / 各XX的YY | 柱形图 `column`（纵向） | 横向条形用 `bar` |
| 趋势 / 变化 / 走势 | 折线图 `line` | 默认 `--data-labels none` |
| 趋势与量级 / 累计变化 | 面积图 `area` | 原生支持 |
| 堆积 / 构成 / 簇状堆积 | 堆积柱 `column` + `--stack normal\|percent` | 无原生簇状堆积，将簇状维度拆入横轴类别实现 |
| 分布 / 相关性 | 散点图 `scatter` | 配 `--x-axis-numbers-as values` |
| 气泡大小 / 三变量 / 分组散点 | 气泡图 `bubble` | 用 `--key/x/y/group/size-index`（x/y 必填） |
| 逐项增减 / 变动贡献 / 期初到期末 | 瀑布图 `waterfall` | 需把第 N 项（0-based 不含表头）转小计时，源表写累计值后 `+chart-update --properties` 传 `{"snapshot":{"plotArea":{"plot":{"extra":{"waterfall":{"subtotals":[{"index":3,"mode":1}]}}}}}}` |
| 主要原因 / 累计占比 / 80-20 | 排列图 `pareto` | 降序柱 + 累计占比线，仅 1 个数值系列 |

## ⚠️ Pivot 数据源排总计 & 图表位置防越界

- **引用 Pivot 必排总计行**：pivot 默认带 `show_row/col_grand_total`，框入总计会压扁柱形图或撑爆饼图。流程：① `+pivot-create` 取 `sheet_id`；② `+csv-get` / `+pivot-list` 读实际范围；③ 排除末行“总计”及嵌套“小计”（瀑布图汇总节点按上文设 `mode=1`）；④ `--data-range` 精确到纯数据行（如 pivot 占 `A1:D9`、总计在行 9 → 用 `A1:D8`）。
- **位置防越界与防遮挡**（避免 `position is out of sheet range` 或盖住原数据）：
  1. `+workbook-info` 查 `row_count`/`column_count`（`+sheet-info` 不含总数）；
  2. 按默认格 **105×27 px** 估跨度：`needCols = ceil(width/105)`、`needRows = ceil(height/27)`；
  3. 校验 `position.row + needRows ≤ rowCount` 且 `col_idx + needCols ≤ columnCount`（`position.row` 为 **0-based**，A=0）；
  4. **落点必在数据区右侧或下方空白**（禁压数据区）；用仍有效的图表清单（缺失时调 `+chart-list`）中 `details.position`/`details.offset`/`details.size` 计算占用矩形，避开所有已有图并保持图间至少 1 行/1 列间距；空间不够优先放下方 `{row: data_end_row + 2, col: "A"}`，否则先 `+dim-insert`（`references/lark-sheets-sheet-structure.md`）扩行列（例：21 列放 600×400 图 `needCols=6, needRows=15`，`col:"W"` 越界，改 `{row:42, col:"A"}` 或先 `+dim-insert --position V --count 6` 再落 `V`）。

## 图表视觉规范与按需预览

优先级：用户显式要求 > 原附件模板 > 下述规范（常规直接走语义参数）。

- **字体与色板**：默认思源宋体、文字色 `#1F2329`；标题 12 粗体 `#0F1E3A`；饼图标签 10；主题 caption `#9B9EA2` 14；大标题 22–24 pt 半粗、副标题 11–12 pt 常规。默认 14 色序列（与 tool 一致，仅供核对勿抄进 `--colors`）：
  `#1F97B9, #B3E0FE, #EDAD78, #F1DB9A, #4BC0AF, #96D3A2, #9689E8, #925BC1, #C788D0, #AFC1FD, #ABE4D8, #82DEEE, #64BBF0, #5E6FC9`
  网格线 `#E2E8F0`（1 px 实线）、备用边框 `#DEE0E3`、数据标签 `#595959`、背景 `#FFFFFF`、外框宽 0。
- **线条与边距**：普通折线 2 px / 组合重点线 2.5 px、数据点 5–6 px（密时隐藏）；坐标轴 1 px（不深于正文 40%）；柱/条形无描边；面积图边 1.5–2 px；无填充雷达 2 px；饼图分隔线 1 px 同背景色；外置标签用引导线避遮挡；绘图区四周内边距 ≥12–16 px。
- **尺寸硬下限（px）**（同表同级图保持等宽高；在线几何按 px 算，不把 Excel pt 行高直接当 px）：柱/折线/面积等默认 `640 × 400`；条形/组合 `720 × 420`；饼图 `720 × 440`。
- **按需查看预览**（仅用户要求预览或定位具体视觉异常时）：

```bash
python3 scripts/lark_chart_thumbnail_decode.py --url "$URL" --sheet-id "$SID" \
  --chart-id "$CID" --output-dir "./chart-preview"
```

返回 `data.images[].path` 与 `data.manifest_path`。

## 成本与总量构成

涉及可相加成本或总量构成时，飞书在线 `+chart-create-basic` 优先使用饼图（`pie`）表达占比（在线基础图表暂不支持环形图）。多个对象分别创建各自的饼图，同类项目保持同色；需要比较多个对象的金额或结构差异时，再增加堆叠图，不能用一张堆叠图替代每个对象的构成图。默认只显示百分比标签并保留底部图例，避免类别名、系列名和值同时堆在标签上；类别过多时按业务意义归并“其他”或改用条形图。

金额与占比使用同期间、同口径合计，总计不作为扇区；无有效正总额或负成本口径未明确时，说明限制并选择适用的表达。归并“其他”时保留完整明细，不改变分母口径。

## Flags

### `+chart-list`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--chart-id` | string | optional | 指定单个图表 reference_id 过滤 |
| `--only-thumbnail` | bool | optional | 仅返回图表渲染缩略图，不返回 snapshot 配置；图片字节位于 details.thumbnail.base64（不含 data: 前缀） |

### `+chart-create-basic`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--chart-type` | string | required | 图表类型（可选值：`column` / `bar` / `line` / `area` / `pie` / `scatter` / `combo` / `radar` / `bubble` / `waterfall` / `pareto`） |
| `--data-range` | string | required | 数据范围；未传 --header-range 时须包含表头，传入时只传纯数据；支持逗号分隔及跨子表多范围 |
| `--header-range` | string | optional | 可选的分离表头范围；column 方向须为一行、row 方向须为一列，表头数须等于数据维度数 |
| `--data-direction` | string | optional | 数据系列方向；column 表示首列为类别，row 表示首行为类别（可选值：`column` / `row`）（默认 `column`） |
| `--aggregate-categories` | bool | optional | 是否汇总相同类别；普通图表默认 false，保留逐行数据点；按类别汇总时显式设为 true；气泡图和排列图沿用各自汇总规则 |
| `--x-axis-numbers-as` | string | optional | 横轴数字的解释方式；text 将数字视为等间距文本类别，values 按连续数值及真实间距绘制（可选值：`text` / `values`）（默认 `text`） |
| `--x-axis-min` | float64 | optional | 连续数值 X 轴的显示范围下界；需同时使用 --x-axis-numbers-as values |
| `--x-axis-max` | float64 | optional | 连续数值 X 轴的显示范围上界；需同时使用 --x-axis-numbers-as values |
| `--y-axis-min` | float64 | optional | 左 Y 轴的显示范围下界；默认省略，仅在用户明确要求固定范围时与 --y-axis-max 同时传；不得直接使用数据源单列最小值，且必须小于上界 |
| `--y-axis-max` | float64 | optional | 左 Y 轴的显示范围上界；默认省略，仅在用户明确要求固定范围时与 --y-axis-min 同时传；须按图表实际绘制值计算，且必须大于下界 |
| `--dim1-index` | int | optional | 唯一类别/X 轴维度在数据范围中的 1-based 索引；默认 1；不支持多个字段组成多级横轴 |
| `--dim2-indexes` | string | optional | 值/Y 轴系列的 1-based 索引列表，逗号分隔；不能包含 dim1，最多 50 个。气泡图旧调用按 `x,y[,group][,size]` 顺序传 2–4 个，新调用优先使用角色索引；饼图和排列图只传 1 个 |
| `--series-types` | string | optional | 仅组合图；按 --dim2-indexes 顺序指定系列类型，逗号分隔，可选 column、line、area、scatter，数量必须与数值系列一致 |
| `--series-y-axes` | string | optional | 仅组合图；先比较系列单位和量级，将会被压扁的系列放到 right 轴；按 --dim2-indexes 顺序传 left 或 right，数量必须与数值系列一致 |
| `--series-data-labels` | string | optional | 仅组合图；按显式 --dim2-indexes 顺序指定每个系列的数据标签，逗号分隔，数量必须一致；none 关闭该系列标签；与 --data-labels 互斥，--data-label-position 统一作用于其余系列 |
| `--key-index` | int | optional | 仅气泡图：标识/名称维度的 1-based 索引；与 dim1/dim2 索引互斥，默认 1 |
| `--x-index` | int | optional | 仅气泡图：X 值维度的 1-based 索引；须与 --y-index 一起提供 |
| `--y-index` | int | optional | 仅气泡图：Y 值维度的 1-based 索引；须与 --x-index 一起提供 |
| `--group-index` | int | optional | 仅气泡图：可选分组维度的 1-based 索引 |
| `--size-index` | int | optional | 仅气泡图：可选气泡大小维度的 1-based 索引 |
| `--title` | string | optional | 图表标题 |
| `--subtitle` | string | optional | 图表副标题 |
| `--legend-position` | string | optional | 图例位置；饼图默认 bottom，hidden 隐藏图例（可选值：`top` / `bottom` / `left` / `right` / `hidden`） |
| `--x-axis-title` | string | optional | X 轴标题 |
| `--y-axis-title` | string | optional | 左 Y 轴标题 |
| `--secondary-y-axis-title` | string | optional | 右 Y 轴标题 |
| `--x-axis-label-angle` | int | optional | X 轴标签旋转角度（可选值：`-90` / `-45` / `0` / `45` / `90`） |
| `--y-axis-label-angle` | int | optional | 左 Y 轴标签旋转角度（可选值：`-90` / `-45` / `0` / `45` / `90`） |
| `--data-labels` | string | optional | 整系列逐点标签内容；折线图默认传 none，仅用户明确要求时开启整系列标签，末点或关键点标签可按需单独设置；组合图默认关闭折线系列标签，按 series-data-labels 逐项设置，不传全局 data-labels；其他基础图默认传 value，不要仅因点数或系列较多关闭；value、category、percentage 可按 value_category_percentage 顺序组成任意非空组合；series 显示系列名称（可选值：`none` / `value` / `category` / `percentage` / `value_category` / `value_percentage` / `category_percentage` / `value_category_percentage` / `series`） |
| `--data-label-position` | string | optional | 普通非堆叠柱形图显示标签时一般传 outside；其它场景仅当用户明确指定时传入；只调整已有数据标签的位置，不会单独开启标签（可选值：`auto` / `top` / `bottom` / `left` / `right` / `center` / `inside` / `outside`） |
| `--stack` | string | optional | 堆叠模式（可选值：`none` / `normal` / `percent`） |
| `--smooth` | bool | optional | 是否使用平滑曲线；显式关闭使用 --smooth=false |
| `--color-palette` | string | optional | 预设整图配色主题；与 --colors 互斥。用户未指定配色时省略两者：新建图使用 tool 默认色板，已有图保留配色。需要预设主题时，多类别可选 brand/rainbow/contrast，正负可选 diverging，柔和淡色可选 muted，单色可选 mono-<色>（可选值：`brand` / `rainbow` / `contrast` / `diverging` / `muted` / `mono-blue` / `mono-cyan` / `mono-green` / `mono-yellow` / `mono-orange` / `mono-red` / `mono-gray`） |
| `--colors` | string_slice | optional | 自定义整图系列颜色，逗号分隔且至少 2 个十六进制色值；与 --color-palette 互斥 |
| `--anchor-cell` | string | optional | 可选图表锚点单元格，如 F2；省略时放到数据范围右侧 |
| `--width` | int | optional | 可选图表宽度；必须与 --height 同时传；饼图及长类别标签场景应适量加宽以避免截断 |
| `--height` | int | optional | 可选图表高度；必须与 --width 同时传 |

### `+chart-config-update`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--chart-id` | string | required | 目标图表 reference_id |
| `--legend-position` | string | optional | 图例位置；hidden 隐藏图例（可选值：`top` / `bottom` / `left` / `right` / `hidden`） |
| `--x-axis-min` | float64 | optional | 连续数值 X 轴的显示范围下界；必须小于 --x-axis-max |
| `--x-axis-max` | float64 | optional | 连续数值 X 轴的显示范围上界；必须大于 --x-axis-min |
| `--data-labels` | string | optional | 全局数据标签内容；value、category、percentage 可按 value_category_percentage 顺序组成任意非空组合；series 显示系列名称，none 隐藏标签。组合图各系列需要不同标签策略时不要使用此全局参数；先回读 snapshot，再通过 +chart-update --properties 配置系列标签（可选值：`none` / `value` / `category` / `percentage` / `value_category` / `value_percentage` / `category_percentage` / `value_category_percentage` / `series`） |
| `--data-label-position` | string | optional | 仅当用户明确指定时传入；只调整已有数据标签的位置，不会单独开启标签；省略时按图表类型自动优化数据标签位置（可选值：`auto` / `top` / `bottom` / `left` / `right` / `center` / `inside` / `outside`） |
| `--aggregate-categories` | bool | optional | 是否汇总相同类别；稀疏标点或需要保留逐行数据点时使用 --aggregate-categories=false，省略时保留当前设置 |

_同 `+chart-create-basic`：`--title`、`--subtitle`、`--x-axis-title`、`--y-axis-title`、`--secondary-y-axis-title`、`--x-axis-label-angle`、`--y-axis-label-angle`、`--y-axis-min`、`--y-axis-max`、`--stack`、`--smooth`、`--color-palette`、`--colors`_

### `+chart-data-update`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--chart-id` | string | required | 目标图表 reference_id |
| `--data-range` | string | required | 新数据范围；未传 --header-range 时须包含表头，传入或原图已使用分离表头时只传纯数据；支持逗号分隔及跨子表多范围 |
| `--header-range` | string | optional | 可选的分离表头范围；提供后自动使用 detached 表头映射，省略时保留原图已有的 detached 映射 |
| `--data-direction` | string | optional | 数据系列方向；省略时沿用现有图表方向（可选值：`column` / `row`） |
| `--dim1-index` | int | optional | 唯一类别/X 轴维度在数据范围中的 1-based 索引；省略时使用第 1 个维度；不支持多个字段组成多级横轴 |
| `--dim2-indexes` | string | optional | 值/Y 轴系列在数据范围中的 1-based 索引，逗号分隔；省略时使用除 dim1 外的全部维度 |

_同 `+chart-create-basic`：`--key-index`、`--x-index`、`--y-index`、`--group-index`、`--size-index`_

### `+chart-create`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--properties` | json(@/-) | required | 图表完整配置 JSON。顶层字段为 `position` / `offset` / `size` / `snapshot`（无顶层 `data`，也无再嵌一层 `properties`）；图表数据配置在 `snapshot.data` 下（含 `refs` / `headerMode` / `dim1` / `dim2`）；必须至少含 `snapshot.data.dim1.serie.index` 或 `dim2.series[].index` 之一，否则 server 拒。结构嵌套深，完整结构跑 `--print-schema --flag-name properties` |
| `--print-example` | string | optional | 打印指定图表类型的最小可用 `--properties` 模板后直接退出（`area` / `bar` / `bubble` / `column` / `combo` / `line` / `pareto` / `pie` / `radar` / `scatter` / `waterfall`）。纯本地执行，不需要 locator flag、不发网络请求；传入未知类型时列出全部可用类型 |

### `+chart-update`

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--chart-id` | string | required | 目标图表 reference_id |
| `--properties` | json(@/-) | required | 图表配置补丁 JSON；默认只传变化字段，未传字段保持不变；普通对象递归合并，数组整体替换 |

### `+chart-delete`（high-risk）

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--chart-id` | string | required | 目标图表 reference_id |

### `+batch-chart-create`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--operations` | json(@/-) | required | 图表创建操作 JSON 数组；每项直接填写 `+chart-create-basic` 的 flag 和目标 sheet 定位，不要再套 `shortcut` / `input`。CLI 内部固定使用 `+chart-create-basic`。默认允许部分失败，成功图表保留，只重试失败项 |
| `--continue-on-error` | bool | optional | 单个图表失败后是否继续；默认 true |

### `+batch-chart-update`

_无 sheet 定位（仅 URL/token）_

| Flag | Type | 必填 | 说明 |
| --- | --- | --- | --- |
| `--operations` | json(@/-) | required | 图表更新操作 JSON 数组；每项使用 `+chart-config-update` 或 `+chart-data-update`，input 传对应命令的 flag 集合和目标 sheet 定位。CLI 会先读取各图表当前快照，再生成 partial properties；默认允许部分失败 |

_同 `+batch-chart-create`：`--continue-on-error`_

## Schemas

> 顶层字段速查；深层见示例或 `--print-schema`。

### `+chart-create` `--properties` / `+chart-update` `--properties`

_创建/更新的图表属性_

**顶层字段**：
- `position` (object?) — 必填 { row: number, col: string }
- `offset` (object?) — 可选 { row_offset?: number, col_offset?: number }
- `size` (object?) — 必填 { width: number, height: number }
- `snapshot` (oneOf?) — 图表快照配置

### `+batch-chart-create` `--operations`


**数组项**（类型 object）：
- `sheet_id` (string?) — 目标子表 ID；与 sheet_name 二选一
- `sheet_name` (string?) — 目标子表名；与 sheet_id 二选一
- `chart_type` (enum) [column / bar / line / area / pie / scatter / combo / radar / bubble / waterfall / pareto]
- `data_range` (string)
- `header_range` (string?)
- `data_direction` (enum?) [row / column]
- `dim1_index` (integer?)
- `dim2_indexes` (oneOf?)
- `series_types` (oneOf?)
- `series_y_axes` (oneOf?)
- `series_data_labels` (oneOf?)
- `key_index` (integer?) — 气泡图标识/名称维度的 1-based 索引；默认 1
- `x_index` (integer?) — 气泡图 X 值维度的 1-based 索引；与 y_index 同时提供
- `y_index` (integer?) — 气泡图 Y 值维度的 1-based 索引；与 x_index 同时提供
- `group_index` (integer?) — 气泡图可选分组维度的 1-based 索引
- `size_index` (integer?) — 气泡图可选气泡大小维度的 1-based 索引
- `title` (string?)
- `anchor_cell` (string?)

### `+batch-chart-update` `--operations`


**数组项**（类型 object）：
- `shortcut` (enum) [+chart-config-update / +chart-data-update]
- `input` (object) — 对应图表更新 shortcut 的 flag 集合；包含 sheet_id 或 sheet_name，不包含 spreadsheet token/url

## Examples

### `+chart-create-basic` / `+chart-update`

```bash
# 柱形图（默认落数据右侧）
lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type column --data-range "'Sheet1'!A1:C10" \
  --title "销售额对比" --x-axis-title "品类" --y-axis-title "销售额" \
  --legend-position bottom --data-labels value

# 双轴组合图：前两列左轴柱，第 4 列右轴折线
lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type combo --data-range "'Sheet1'!A1:D13" \
  --dim1-index 1 --dim2-indexes 2,3,4 \
  --series-types column,column,line --series-y-axes left,left,right \
  --title "价格与效率" --y-axis-title "价格" --secondary-y-axis-title "效率" \
  --anchor-cell F2 --width 720 --height 420

# 辅助线仅标末点：先建图关目标线标签，再回写完整 series 数组标第 6 点（不含表头）
lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type combo --data-range "'Sheet1'!A1:C7" \
  --dim1-index 1 --dim2-indexes 2,3 \
  --series-types line,line --series-y-axes left,left \
  --series-data-labels value,none --aggregate-categories=false \
  --title "趋势与目标线" --anchor-cell E2 --width 720 --height 420

lark-cli sheets +chart-update --url "..." --sheet-name "Sheet1" --chart-id "$CHART_ID" \
  --properties - <<'JSON'
{"snapshot":{"plotArea":{"plot":{"series":[
  {"index":2,"comboType":"line","yAxisPosition":"left","labels":{"value":true}},
  {"index":3,"comboType":"line","yAxisPosition":"left","points":{"point":[{"index":6,"size":6,"labels":{"value":true}}]}}
]}}}}
JSON

# 气泡图 / 数值散点图 / 分离表头 / 横向类别行
lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type bubble --data-range "'Sheet1'!A1:E20" \
  --key-index 1 --x-index 2 --y-index 3 --group-index 4 --size-index 5 --title "客户分布"

lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type scatter --data-range "'Sheet1'!A1:B20" \
  --x-axis-numbers-as values --x-axis-min 237 --x-axis-max 239

lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type line --data-range "'Sheet1'!A2:A10,'Sheet1'!K2:L10" \
  --header-range "'Sheet1'!A1,'Sheet1'!K1:L1"

lark-cli sheets +chart-create-basic --url "..." --sheet-name "Sheet1" \
  --chart-type line --data-range "'Sheet1'!A1:M1,'Sheet1'!A3:M3" \
  --data-direction row --dim1-index 1 --dim2-indexes 2
```

### `+batch-chart-create` / `+batch-chart-update`

```json
[
  {"sheet_name":"Sheet1","chart_type":"column","data_range":"'Sheet1'!A1:C10","title":"分类对比","anchor_cell":"F2"},
  {"sheet_name":"Sheet1","chart_type":"line","data_range":"'Sheet1'!E1:G10","title":"趋势变化","anchor_cell":"F18"}
]
```

```bash
lark-cli sheets +batch-chart-create --url "..." --operations @ops.json
```

```json
[
  {"shortcut":"+chart-config-update","input":{"sheet_name":"Sheet1","chart_id":"chrA","title":"新标题"}},
  {"shortcut":"+chart-data-update","input":{"sheet_name":"Sheet1","chart_id":"chrB","data_range":"'Sheet1'!A1:D10"}}
]
```

```bash
lark-cli sheets +batch-chart-update --url "..." --operations @updates.json
```

### `+chart-data-update` / `+chart-config-update` / 局部 `+chart-update` / `+chart-delete`

```bash
# 仅改数据源（保留标题/配色/图例/落点与既有 detached 表头映射）
lark-cli sheets +chart-data-update --url "..." --sheet-id "$SID" --chart-id "chrXXX" \
  --data-range "'Sheet1'!A1:M6"

# 仅改配置（只传变化字段；关闭平滑传 --smooth=false）
lark-cli sheets +chart-config-update --url "..." --sheet-id "$SID" --chart-id "chrXXX" \
  --title "新标题" --x-axis-label-angle 0 --legend-position right

lark-cli sheets +chart-config-update --url "..." --sheet-id "$SID" --chart-id "chrXXX" \
  --data-labels value_percentage --stack percent --aggregate-categories=false

# 仅调尺寸（无需带 snapshot）；开启显示隐藏与被筛选数据；查局部 schema 子树；删除图表（high-risk 须 --yes）
lark-cli sheets +chart-update --url "..." --sheet-id "$SID" --chart-id "chrXXX" \
  --properties '{"size":{"width":640,"height":400}}'
lark-cli sheets +chart-update --url "..." --sheet-id "$SID" --chart-id "chrXXX" \
  --properties '{"snapshot":{"data":{"includeHiddenOrFilter":true}}}'

lark-cli sheets +chart-update --print-schema --flag-name properties.snapshot.plotArea.axes

lark-cli sheets +chart-delete --url "https://example.feishu.cn/sheets/shtXXX" --sheet-id "$SID" \
  --chart-id "chrXXX" --dry-run
lark-cli sheets +chart-delete --url "https://example.feishu.cn/sheets/shtXXX" --sheet-id "$SID" \
  --chart-id "chrXXX" --yes
```

**高级 `properties` 边界**：`snapshot` 普通对象递归合并，`refs`/`axes`/`series` 数组整体替换。改单项须基于完整、仍有效的目标数组并保留未改成员；没有该数组才用 `+chart-list --chart-id` 读取。`snapshot.data.isStaticData` 不可 update（切换须删建）；raw detached 表头须设 `headerMode='detached'` 并给 `dim1.serie.nameRef` / `dim2.series[].nameRef`；raw 堆叠位于 `snapshot.plotArea.plot.extra.stack`。

===== 全文完（共 362 行）=====
