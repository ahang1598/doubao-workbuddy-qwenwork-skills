# 固化 HTML 模板与飞书开头规则

## 1. 默认执行链

所有新竞品 HTML 使用 `research-editorial-v1`，除非用户明确要求另一套模板。先完成同一研究底稿，再准备 `layout.json`，调用 `scripts/render_html.py`。禁止为每份报告重新编写整套 CSS/页面骨架，禁止直接复制某份报告的品牌名、日期、章节数量或结论。

```text
python <skill>/scripts/render_html.py --data <report-dir>/report.json --layout <report-dir>/layout.json --output <report-dir>/报告.html --query <本次研究问题>
```

渲染器会执行底稿和 HTML 结构检查；成功后不再重复跑相同校验。独立使用 `validate_report.py` 仍可用于其他模板或错误定位。所有路径相对于技能安装目录/底稿位置解析，不依赖历史会话绝对路径。所有输出显式 UTF-8、LF。

## 2. 固定结构、可变内容

- 顺序固定：导航（Hero 前、封面外）→ Hero（唯一 h1、简短范围信息）→ 外置浅色核心发现卡 → 编号专题 → 来源/详细方法 → 页脚。
- 导航是 body 顶层 `position:sticky;top:0`，不是 Hero 内的局部元素，也不是 Hero 后才出现。真实章节链接顺序等于 output.sections；标题用 scroll-margin-top 避让导航高度。窄屏横向滚动，hover/focus/aria-current 可识别。
- 复用 .hero/.brief/.vcard/.sec-head/.sec-no/.tag/.num/.prose/.line/.lead/.opp/.hyp/.verdict-bar/.mini-grid/.tbl-wrap/.chart-box 组件。发现卡数字是主题底浅字徽章，正文数字是轻量主题色加粗；不得新增固定数字栏。
- 发现、章节、建议、对象数按研究变化，不为了填卡片补结论。编号是阅读索引，不表示研究评分或优先级。
- 机会卡仅用于决策支持；假设用 hypothesis 角色并在正文明确写待验证条件。analysis_only 不强加建议。
- 来源/详细方法默认原生 details 折叠；重要限制、核心分析、机会结论不可折叠。main 必须含 report-main，确保打印展开/还原脚本找到内容。
- CSS、原生 JS、图片/图表全部内联，禁止 CDN、远程字体与运行时加载。内联 SVG 原片段不修改；对象/语义色来自 render_spec。原生表格可复制，窄屏局部滚动。

## 3. layout.json（内部呈现配置）

```json
{
  "brief_section_id": "SEC_SUMMARY",
  "hero_block_ids": ["B_SCOPE"],
  "collapsed_section_ids": ["SEC_SOURCES"],
  "theme": "navy",
  "theme_reason": "根据本次科技品类语义选择，未取得单一主品牌 VI",
  "kicker": "营销竞品分析",
  "blocks": {
    "B_FINDING": {"role": "finding"},
    "B_LEAD": {"role": "lead"},
    "B_LONG": {"role": "prose", "split": "semicolon"},
    "B_OPP": {"role": "opportunity", "split": "sentence"},
    "B_HYP": {"role": "hypothesis"},
    "B_VERDICT": {"role": "verdict"},
    "B_RISK": {"role": "risk"},
    "B_LIST": {"items": ["原文条目一", "原文条目二"]},
    "B_TABLE": {"caption": "原文表题", "rows": [["列一", "列二"], ["值一", "值二"]]}
  }
}
```

示意 ID 仅说明接口，不是完整研究报告。配置引用必须存在于真实 blocks：
- `brief_section_id` 必须为首个章节；Hero 只可承载首章最前的 paragraph 元信息，不能改变块顺序。
- finding 是首章 Hero 元信息之后连续的发现块；组数不限。后续口径说明/主发现不冒充 finding。
- 每个 table/list 必须保留 rows/items（底稿可选增量）或在 layout 明确填写，展平后须等于 block.text，禁止猜表格。
- split 支持 auto/sentence/semicolon/none。复杂分行用 segments，拼接必须逐字等于 block.text；标点、引用、空白均保留，不自动补句号。
- 装饰编号/眉标在 data-block-id 之外；每叶块文本归一化后等于底稿。数据不含 HTML，渲染器转义文本和属性以防注入。
- `report.html_navigation="top_sticky"`，`report.html_navigation_position="before_cover"`；schema_version 仍为 4。旧报告未填 position 按 after_cover 校验，不擅自迁移旧稿。

## 4. 每次 query 的动态色板

选择顺序：用户指定 → 有来源的单一主品牌/产品 VI → 品类语义 → 低饱和 slate。多竞品无主品牌时页面不拼品牌色；可根据品类选择协调色板。无法确认 VI 不凭印象标注官方色。

`themes.json` 提供 wine/forest/navy/amber/slate 五套基础色板，query_rules 是兜底，不等于官方 VI。wine 只适用于相应美妆/礼赠 query，不是永久默认；不预设紫色系。对主色、深色、浅底、辅助色及辅助浅底成套调整，金色不固定。默认纸面/字体/组件间距保留参考风格。

每次在 layout 中记录 theme/theme_reason；明确 VI 可通过 custom_tokens 覆盖已定义的六位 HEX 颜色，保持同色系派生与可读对比度。渲染器检查关键文本配色 ≥4.5:1；浅色仅作为填充/描边，深色标签承担文字。Hero、导航、表头、发现数字、综合判断条、favicon 同源换色。

对象色跨图固定，风险/机会等语义色与对象色独立。SVG 的主色/参照色在生成时按选定色板写入 render_spec 的可选增量字段（如 theme_tokens），再由 visual_snapshot 重算快照和资产哈希；渲染器只装配原 SVG，不对已冻结图表做查找替换。只改页面色板不改图表时不谎称图表已换色。

## 5. 飞书开头与口径说明（通用规则）

- 删除/不生成独立“研究范围、对象与证据口径”章及其长段落；同义的范围/口径导论章也不要换标题保留。
- 顺序：标题 → 原生高亮块（最重要发现/研究答案）→ 一段口径说明 → 核心发现/对象对照/专题。
- 口径说明以加粗“口径说明：”引导，只留实际比较层级、市场/平台范围、观察窗口/必要背景延伸，以及本次影响判断的估算与价格限制；写成一个精炼句子（可用分号），不再附第二段范围介绍。
- GMV 若实际为第三方区间估算，写明不作营销因果证明；如果取得其他口径，则如实写其他口径，不硬贴“区间估算”。价格不可跨币种/规格/渠道/促销条件横比。无 GMV 或价格研究时不机械加入这些句子。
- 引用保留并直达真实来源；层级、日期和 [n] 都从本次底稿生成。用户给定的抗老示例：产品线比较、中国大陆、2026 年 8 月–11 月 4 日、背景延伸至 2025、第三方 GMV 估算不作因果、价格不跨口径横比、保留 [4][5]，仅描述该课题的范围格式，不得把这组日期/编号写入跨课题默认模板；未有对应底稿/来源不得直接套用。
- 详细取证留在内部底稿；必要的补充方法进入已有来源/附录；改变判断的限制仍就近显示，不能因为取消导论章而删除。
- 需要双格式时先在共同底稿完成上述精简，不在飞书独自删块或改写，保证两载体章节/正文/引用一致。此规则不迁移已冻结历史报告，除非用户要求改其内容。
- 创建前读实际 lark-doc 的适用体裁/高亮块和图表规则。高亮块、加粗引导、引用、表格使用原生组件；图表用当前规范允许的组件，不改为静态图片来绕过要求。写入后真实回读，核对开头顺序、无独立范围章、口径说明与引用、正文及图表。

## 6. 维护与边界

模板/导航维护做一次定向测试，记录静态、JS 状态和真实渲染分别测了什么；普通报告不继承维护巡检。运行 test_validate_report.py、test_render_html.py 与 quick_validate.py，所有新增脚本实际执行。旧响应式侧栏资产保留供历史/明确例外模板使用，新报告默认不加载它。
