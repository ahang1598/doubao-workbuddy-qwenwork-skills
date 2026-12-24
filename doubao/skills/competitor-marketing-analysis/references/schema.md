# 统一研究与报告数据合同（v4，兼容历史 v2/v3）

研究时持续维护 report.json；字段服务取证、分析、制图和双格式一致性，不是默认用户交付物。快速聊天无需 JSON。
新报告使用 v4，飞书呈现由当前飞书 Skill 的实际规则决定。历史 v2 的共用 PNG 与 v3 的分载体 SVG/PNG 合同继续兼容，只用于既有报告；不能为绕开当前飞书规则创建新的历史合同报告。query/object/source/insight 关联方式保持。

## 必需结构

report:
- schema_version: 4（历史报告可保留 2/3）
- title, level（brand/product_line/model/account）, region, window
- response_depth: analysis_only（默认）/decision_support/activation_plan；专业报告不默认要求建议
- research_depth: professional/quick
- delivery_formats: ["standalone_html"] / ["feishu_doc"] / 两者
- format_confirmed: true；format_basis: 当前请求或本次上下文的选择依据，用户委托自行选择也注明
- content_version: 同一研究快照/内容版本
- HTML 默认 html_navigation: top_sticky、html_navigation_position: before_cover，导航在 Hero 上方/封面外。data-report-toc="top-sticky"。position 为可选 v4 增量：before_cover/after_cover；旧 top_sticky 缺省 position 按 after_cover 校验，不迁移历史产物。responsive_sidebar 继续兼容，data-report-toc="responsive-sidebar"，用于历史/明确例外。
- 飞书交付增加 feishu_policy，记录实际读取的飞书 Skill 规则，见下节；不凭本 Skill 或已有图文件猜测平台要求。

## 飞书呈现规则 feishu_policy

仅请求飞书时需要记录：
{skill, basis, chart_presentations[], image_formats[], html_constraints?}

- skill：当前飞书文档 Skill 名称/版本或可追溯标识。basis：实际读取的适用体裁、图表与素材规范及要求，必要时注明用户明确覆盖的要求。
- chart_presentations：当前规范允许的数据图表组件；本校验适配 html5_block、img。若豆包分析报告要求 HTML 块且禁止图片图表，必须仅记录 ["html5_block"]；不能把“工具支持图片”当作“此体裁允许图片图表”。
- image_formats：当前规范允许的原始证据图片格式；已适配 png/jpeg/webp/gif，JPG 以 jpeg 登记但可保留 .jpg 文件名。不能为了通过校验加入未经确认的格式；不统一转换为 PNG。
- html_constraints：从实际规范提取，按需登记 max_bytes（字节上限）、reference_width_px（参考可用宽度）及 required_meta（必须出现的 meta 名称和值）。未规定的参数不自行增加，具体值不在本 Skill 固定。宽度是制作参考，静态校验不声称测量实际渲染宽度。
- html5_block 的资源格式为 html，img 使用规范允许的图片格式。未来其他组件需补相应合同适配，不伪装已有类型。
- 程序只检查所登记规则和产物的一致性，不能证明规则确实来自当前 Skill；执行时必须实际读取，不能伪造 basis。

queries: {id, ask, required, answer_ids[]}。
objects: {id, name, level, region, role, identity_status, source_ids[]}；account 增加 account_url、platform；model 保留 release_date、sale_status、generation、latest_definition、is_latest_under_definition。未解决的身份只作为待确认线索，不编造。
sources: {id, number, title, publisher, date, accessed_at, url, status, access_status, notes?}。access_status: opened/snippet_only/inaccessible。
evidence: {id, type, object_id, level, label, value, period, scope, source_ids[], status, limitations?}。
- type: fact/data/event/price/sample。
- 数字 data/price 增加 metric、unit，value 是真实有限数值，不是带单位字符串。
- metric 和 scope 使用统一定义，不把对象名称混入字段；scope 明确地区、平台、自然内容/广告等范围。名称与叙述不同但实际口径相同时，先核实再归一化，不为通过校验改写真实范围。
- sample 增加 sample: {n, rule, dedup, coverage, account_url?}。
- 计算值增加 calculation: {formula, input_ids[]}；程序检查引用，公式有效性仍需分析复核。
- 背景与比较范围用 scope 明确说明，不通过 source 的机构名猜测。
- 核心依据可增加 anchors: [{source_id, kind: excerpt/observation, text, locator?}]，记录短原文或可定位案例观察；source_id 必须属于该条 evidence.source_ids。限定词、观察区域或视频时间点保留在 text/locator，不把解释写成原文。
- 比较所需字段可增加 comparison_scope: {region?, channel?, specification?, price_basis?, content_basis?}；只登记相关项，值为非空文字，未取得用 unknown。直接数值横比时，已登记字段须在各数据点都有相同已知值；未登记项仍由研究核验，程序不能自动证明可比性。
coverage: {id, object_id, dimension, importance: critical/supporting, status: covered/partial/gap/not_applicable, evidence_ids[], attempts?, impact?, resolution?}。
- 重要 partial/gap 填补证尝试、影响、降级/处理；gap 可以存在，不得伪装已覆盖。
insights: {id, query_ids[], headline, facts, mechanism, marketing_lens[], competitive_impact, evidence_ids[], source_ids[], claim_type: observation/inference/hypothesis, limitations?}。
- 核心判断至少有与所用 evidence 对应的已打开来源，不允许借无关已打开链接支撑摘要/不可达线索；事实不足则清晰降级，不能补造证据。
- 原文/案例支持范围可在 facts、mechanism、limitations 中简要记录，也可增加 supports: [{evidence_id, supports, boundary}] 和 reasoning（连贯的推断步骤）。supports 中的 evidence_id 必须属于该判断的 evidence_ids；boundary 说明不能推出什么或仅适用于哪里。结构化字段服务关键判断，不要求全部背景材料填写。
- anchors/comparison_scope/supports/reasoning 为 v4 可选增量，无需升级合同或补齐历史底稿；提供后校验字段与关联，未提供不代表已自动核验内容深度。
suggestions（按需）: {id, basis_insight_ids[], headline, priority_reason, min_action, success_signal, key_risk, condition, stop_condition}；不设条数上限。

关键依据与判断的片段示意（合成，不能单独作为完整报告运行）：
```json
{
  "evidence": {
    "id": "E01",
    "source_ids": ["S01"],
    "anchors": [{"source_id": "S01", "kind": "observation", "text": "同一页面展示杯盖锁扣、倒置测试与规格入口", "locator": "首屏后第二个模块"}],
    "comparison_scope": {"region": "中国", "channel": "品牌官网", "content_basis": "公开产品表达"}
  },
  "insight": {
    "evidence_ids": ["E01"],
    "supports": [{"evidence_id": "E01", "supports": "把防漏主张转为可检查的动作与结构细节", "boundary": "仅支持页面表达，不能证明消费者信任或实际转化"}],
    "reasoning": "通勤用户担心包内漏水，倒置动作把抽象主张转成可见检查；可能降低理解成本，但该效果仍需用户或链路数据验证"
  }
}
```

## visuals（使用时）

每项：
{id, kind, question, insight_ids[], evidence_ids[], alt, caption, date, source_ids[], render_spec, content_sha256, assets}
- kind: bar/stacked/trend/matrix/timeline/path/case。
- render_spec: {title, object_colors: {对象id: "#六位HEX"}, semantic_colors: {状态: "#六位HEX"}, annotations: ["重要标注"]}。图表从该定义和 evidence/points 生成；对象颜色跨图一致，语义色与对象色分开。无需语义色/标注时用空对象/数组。
- assets 按交付载体登记；每项 {asset, format, sha256, content_sha256, presentation?}。asset 相对 report.json，不可越界；独立 HTML 常规图表使用 svg，真实案例 case 使用实际图片格式；飞书按 feishu_policy 选择 html5_block/html 或 img/图片格式。飞书资产必须带 presentation。只登记已请求载体所需资产；仅 HTML 无需 PNG 或飞书 HTML 文件。
- sha256 分别对应各资产：HTML 文件及图片计算原始字节；SVG 为 UTF-8 片段，去除文件首尾空白后计算。独立 HTML 直接插入该 SVG 片段，不更改内部空白、属性或标签；引用编号放图外，不能插入图后再更改资产。
- content_sha256 是共同内容快照，不是 PNG/SVG 文件哈希。以 scripts/validate_report.py 的 visual_snapshot(visual, evidence_index, report) 计算；冻结后在 visual 与每个资产中写同一值。更新数据、标签、结论、样式或重要标注后重新生成两个已请求载体。
- 快照涵盖 kind/question/alt/caption/date/qualitative_rule/comparison/mixed_status_note/exhaustive/limitations/render_spec/points/source_ids、content_version，以及 evidence_ids 按原顺序对应的完整证据记录。用 ensure_ascii=False、sort_keys=True、separators=(",", ":")、allow_nan=False 的 JSON UTF-8 字节计算 SHA-256；不含 assets 和哈希自身，避免循环。
- quantitative 图增加 points: [{label, evidence_id, group?}]。图数值从对应 evidence.value 读取，不再存第二份 value。
- comparison: true 代表直接横比；比较 metric/unit/scope/level，非 trend 还需相同 period。背景数据或不同范围不能硬声明可比。
- mixed_status_note: 对不同数据性质（如实际与预测）并列的解释，图中也标识。
- stacked: exhaustive: true/false；完整百分比构成各 group 的合计须约 100，rounding_tolerance 默认 0.5，最高 1；非完整构成必须说明，不自动补余项。
- 定性图写 qualitative_rule，路径可在其中说明未核验节点。case 增加 {object_id, observed_at, observation, source_ids[], limitations}，记录真实对象、日期、观察点、来源和证据边界；来源包含在 visual.source_ids 中。保留关键上下文，不制作假账号/评论，单图不能证明效果。
- HTML 块为完整离线单文件，包含静态可读核心内容。图表容器或 SVG 根绑定 data-visual-id、data-source-ids、data-content-sha256；内部采用 SVG 时沿用 SVG 可读文字和基本可访问性要求，其他实现遵循飞书 Skill。不得把生成的静态图嵌入 HTML 规避禁止图片图表的规定；原始证据图片单独使用图片块。
- 图中数据、标签、样式应从同一证据生成。内容快照验证的是输入声明一致，程序不能证明 PNG 像素或 SVG 图形实际表达了正确结论；不能把哈希一致称为语义自动核验。这是制作要求，不触发逐图截图。

分资产示意（哈希为示意，占位值需替换）：
```json
{
  "render_spec": {"title": "结论型标题", "object_colors": {"O01": "#31594b", "O02": "#ad6948"}, "semantic_colors": {"risk": "#9b4935"}, "annotations": ["仅展示公开可见样本"]},
  "content_sha256": "共同内容快照",
  "assets": {
    "standalone_html": {"asset": "visuals/V01.svg", "format": "svg", "sha256": "SVG片段字节哈希", "content_sha256": "共同内容快照"},
    "feishu_doc": {"asset": "visuals/V01.html", "presentation": "html5_block", "format": "html", "sha256": "HTML字节哈希", "content_sha256": "共同内容快照"}
  }
}
```

SVG 根节点含 data-visual-id、data-source-ids（空格分隔全部来源 id）、data-content-sha256；保留 viewBox、role="img"、aria-labelledby 与唯一 id 的 title/desc、原生 text。禁止脚本、事件处理器、foreignObject、外部图片/字体/样式依赖；静态片段不含 XML 声明/DOCTYPE/实体或嵌套 SVG。不同图的 title/desc/defs id 不得重复。

历史 v2 继续使用视觉项顶层 asset、sha256（PNG）；v3 使用 assets 与共同快照、HTML SVG/飞书 PNG。不强制历史报告换导航或补新字段。新报告使用 v4；校验历史合同会提示其仅用于历史产物。

案例图片的格式可以不同，但图注、来源、观察点与上下文一致。case 元数据纳入 v4 的共同内容快照；不把生成的数据图表改标 case 来绕过飞书图表规则。

## 完整报告内容 output

summary_ids: 研究摘要中的核心判断 ids，不要求绑定行动建议。
sections: [{id, title, query_ids[], insight_ids[]}]，包含摘要和参考资料等实际章节（它们可不绑定分析 id）。
blocks: 按展示顺序的全部内容叶块：
{id, section_id, kind, text, source_ids[], visual_id?}
- kind: paragraph/table/list/callout/visual/references。
- text 是完整可见文本，含 [n]，不含 Markdown/HTML 布局标记；表格按标题/行列阅读顺序存文本。布局另由渲染器实现，不用 text 再生成摘要。
- 章节标题在 sections 中，块内不重复标题；图块 text 为完整可编辑图注，visual_id 指向共同图表定义及分载体资产。SVG 内的 title/desc/标签由视觉快照管理，不再计入图注 text。
- 引用 URL 由 source_ids 映射；块实际数字引用须与 source_ids 一致。
- HTML 每叶块 data-block-id、章节 h2 data-section-id，章节容器/标题真实 id。默认 nav data-report-toc="top-sticky" 在 Hero 前/封面外，report.html_navigation_position="before_cover"；旧 top_sticky 缺省位置按 Hero 后校验；旧 responsive_sidebar 仍在封面外/章节前。目录按 sections 顺序覆盖真实锚点；核心发现默认外置 Hero，所有折叠内容仍记完整叶块。Feishu 原生 block 映射内部保留，实际回读才产生 readback。
- rows/items 可作为表格/列表块的可选结构化增量；或在 layout.json 明确记录，展平后必须等于 text。layout 属呈现配置，不另造研究结论，不改变正文顺序。双格式先共同整理简短口径说明与附录，不只在某载体删章。
- HTML 唯一 h1 与 report.title 一致，并用 meta name="report-content-version" 的 content 存同一 content_version。
- 所有主要分析、建议和参考资料都应出现在 blocks；程序检查 id/文本一致，是否充分仍需人工或模型复核。

示意（字段含义而非可直接通过校验的空模板）：
```json
{
  "report": {"schema_version": 4, "delivery_formats": ["standalone_html", "feishu_doc"], "format_confirmed": true, "format_basis": "用户明确要求两种", "content_version": "2026-11-04.a", "html_navigation": "responsive_sidebar", "feishu_policy": {"skill": "当前飞书文档 Skill 标识", "basis": "实际读取的分析报告规范要求 HTML 块，证据素材使用图片", "chart_presentations": ["html5_block"], "image_formats": ["png", "jpeg"]}},
  "output": {
    "summary_ids": ["I01"],
    "sections": [{"id": "SEC01", "title": "内容差异", "query_ids": ["Q01"], "insight_ids": ["I01"]}],
    "blocks": [{"id": "B01", "section_id": "SEC01", "kind": "paragraph", "text": "完整研究结论与证据 [1]", "source_ids": ["S01"]}]
  }
}
```

## 实际飞书回读

```json
{
  "title": "与底稿相同",
  "content_version": "2026-10-30.a",
  "section_titles": ["内容差异"],
  "blocks": [{"id": "B01", "text": "从实际文档读取的文本 [1]", "citations": [{"number": 1, "url": "https://原始来源"}]}],
  "visuals": [{"id": "V01", "present": true, "presentation": "html5_block", "verification": "html_readback", "block_id": "从实际文档回读得到的HTML块ID", "downloaded_asset": "doc-fetch-resources/V01.html"}]
}
```
HTML 图表使用 html_readback：present=true、presentation="html5_block"、实际 block_id，以及 html（实际资源字符串）或 downloaded_asset（相对回读 JSON 的本地文件路径）。从实际 reference_map 等资源映射读取 data/path；不能只记录占位 data-ref 或自填 content_sha256 代表已验证。校验内容、绑定、离线约束及从当前规范提取的限制，再与底稿 HTML 的标签/属性/文本/样式/脚本归一化记录比较；忽略注释及格式化空白，不要求平台返回字节与原文件完全相同。

原始证据图片使用 presentation="img"、content_readback：present=true 且提供实际图片 block_id，确认与上传映射相符，不需截图。可选 byte_match（已有下载图片时另带 downloaded_asset，与 assets.feishu_doc.sha256 核对）或 visual_readback（用户要求/明确异常时局部查看）。尚不能确认插入时标待回读；未截图本身不是待验项。不能复制本地底稿冒充实际回读。

## 校验能力边界

python scripts/validate_report.py --data report.json [--report report.html] [--feishu-readback feishu-readback.json]

校验格式已明确、问题关联、关键字段、已提供的原文/支持范围关联及结构化比较范围、覆盖缺口说明、数字类型、图表数据绑定/构成、分资产哈希/共同内容快照、SVG 合法性/离线依赖/基本可访问性、导航模式与合同一致/目录位置及真实章节链接、正文引用（含折叠内容）、完整文本与顺序、登记的飞书规则和所选组件一致性、HTML 块及所提供的实际回读、证据图片格式/元数据。
CSS 吸顶、字号实际显示和当前章节运行状态由组件实现；静态脚本不声称验证了运行时布局或 PNG 图像语义。
不联网、不验证来源内容真假、不代替研究时的采样/因果判断。未提供已请求载体或必要飞书内容回读时标 PENDING；错误返回 1，待验返回 2，结构通过返回 0。静态校验通过后按默认流程交付，不要求追加浏览器或截图。
