---
name: doubao-teaching-materials
version: 1.0.135
description: 制作课堂教学 PPT、飞书课件或将教案转成幻灯片。适用于新授、复习、实验与练习课。默认交付在线幻灯片，按需导出 PPTX。
metadata:
  requires:
    bins: ["lark-cli"]
  cliHelp: "lark-cli slides --help"
---

# doubao-teaching-materials

**制作与交付**：从零新建、按模板制作和编辑在线稿，都按本技能对应流程，通过 `lark-cli slides` 及配套脚本写入页面。用户说“做个 PowerPoint”“给我一个 PPTX 文件”“输出 .pptx 格式”时，默认交付在线 Slides 链接。明确说“导出到本地”“把 .pptx 作为附件发我”“只要文件，不要链接”或指定本地输出路径时，仍在同一份 Slides 上完成制作，再按 [Step 8](#step-8--交付) 导出；不改用 `python-pptx` 另做成稿。

五星红旗、国旗国徽、党旗党徽、标准地图、行政区划图仅引用官方规范素材，此类图像禁止模型生成或改写；讲者备注不含风险话术；不使用明星、影视 IP 人物形象；全片不出现二维码、网址链接与可跳转外链。

本文是总入口和流程主线。按场景路由进入对应分支（新建 / 编辑），逐步执行并在每一步读取该步指向的 `references/` 文档。文档按职责分四类：`style/`（怎么设计）、`cli/`（怎么操作命令）、`xml/`（具体定义）、`workflow/`（流程：排障 / 模板改写 / 编辑）。

## 权威经验

1. **页面写入默认请求跳过 lint**：`+add-slide`、`+update-slide`、`+replace-slide` 均传 `--no-lint`；含图页的 `publish_slide()` 也采用此默认。成功后记录页面 ID 并继续。默认制作与交付不主动执行 lint、布局或视觉自检、成稿预览和写后内容验收，也不分页阅读报告、建立 lint 基线或进入清零修复循环。独立检查与审查工具仅在用户明确要求检查时调用。服务端仍可能拒绝写入，失败处理见 [`error-handling.md`](references/workflow/error-handling.md)。
2. **开工通知与成稿交付分开**。新建稿按 Step 5 通知开工；成稿按 [Step 8](#step-8--交付) 用 `present_files` 交付。
3. **按当前场景、需求和步骤选中的必读文档必须完整读完，尾部有重要信息，不要中途截断**。Read 工具单次返回有 token 上限，`limit` 单位为行数；大文件需用 `offset` + `limit` 分段续读，直到返回 `[End of file.]` 为止。
4. 牢记幻灯片 URL 和关键 ID（`xml_presentation_id`、`slide_id`、`revision_id`、`file_token`、`block_id`、`obj_token`）。
5. 牢记每一页幻灯片的真实完成状态，区分「已落本地 XML 文件」「已写入幻灯片」；以写入响应的 `ok` 和页面 ID 确认落库，不把请求跳过 lint 描述成通过校验。编辑任务保留原稿 XML 和内容快照，后续读取另存。素材同理，区分「已取到本地」「已去底色（或确认无需抠 / 已回退原图）」「已上传拿到 `file_token`」。
6. 用户指定的模板、品牌规范与视觉要求优先；按确定的设计方向制作，并遵守下文[通用设计要求](#通用设计要求)。各 style 可规定更大的字号与具体层级，不能降低正文可读性下限；字号统一用 px，教学多行正文用 1.5 倍行距，其他场景默认双倍。
7. **本地电脑模式背景补充**：运行环境只看最后一个含 `Main project directory` 的 `<system-reminder>`（忽略更早 SR）：`Computer OS` 为 `Windows` / `macOS` 判为本地电脑；无 `Computer OS` 时，`Main project directory` 为 `/home/user/Doubao/...` 判为云电脑，`/Users/...`、`C:\...` 等判为本地电脑。判为本地电脑时，**在阅读完本 SKILL后，必须完整 Read [`workflow/local-compat.md`](references/workflow/local-compat.md)，查看在本地电脑模式下执行命令所需要知道的背景，否则会出现大面积报错**。
8. **Windows 平台差异**：按「本地电脑模式背景补充」中的规则判定当前环境为 Windows 时，**在阅读完 local-compat.md 后，必须完整 Read [`workflow/windows-compat.md`](references/workflow/windows-compat.md)，查看在 windows 平台上执行命令所必须要注意的问题，否则会出现大面积报错**。
9. 跨轮编辑后的交付（强制）：只要本轮对用户可见的幻灯片发生了实际写入或更新，写入成功后必须在本轮再次调用 present_files 交付最新版本。即使该幻灯片链接已在前序轮次交付、URL 没有变化，也不得复用前轮产物卡片或只提示用户刷新。
10. **Organizer 仅用于用户明确要求的审查或优化任务**：默认新建、编辑和模板制作在写入成功后直接交付。
11. **模板专属规则**：模板任务的解析、读取频次、逐页制作、发布和复核，按 [workflow.md](references/template/workflow.md) 执行。
12. **除了 chart 库生成的 svg 以外的 svg 图必须走 atomize**：手画的概念图/示意图/流程图/装饰图必须读 svg-writing-guide.md，用 drawing 库（`scripts/svg_lib/svg_drawing.py`，常用接口已列在指南第四节）画图，`to_slide` 输出可编辑原生元素。chart 库（`gen_svg_charts.py`）的数据图用 `chart_slide(...)` 放入页面，得到半可编辑结果（文字原生、同色色块可整体换色）。这两类结果直接按页用 `publish_slide()` 写入（默认请求跳过 lint）；图形按设计要求生成后直接转换并写入，默认不调用 `d.check()`、`d.review()` 或 `d.preview()`；本次新绘的按数值画长短的条形/点（如 ORR、比例对比）也属于数据图，使用 `chart_slide` 或所选 style 明确指定的 Exhibit 图表能力，不能用 rect 拼。商务场景的瀑布图与帕累托图按 [business-deck](references/style/business-deck.md) 使用 Exhibit，通过 `ex.to_slide(...)` 转换后交公共 `publish_slide()` 写入。本条只规定已选用 SVG 的转换与写入，图表选型按内容与确定的设计方向安排。
13. **【非常重要】MUST RELOAD SKILL：对于 PPT 的任务而言，无论之前是否读过 SKILL.md 文档，当用户提出了新的指令时，你的第一个工具调用必须是重新 Read 本技能（doubao-teaching-materials）的 SKILL.md 文档，在此之前禁止使用任何其他工具或执行 xml 相关指令；若用户新上传了附件需要下载或解析，解析完附件后也必须立即重新 Read 本技能的 SKILL.md 再继续，不得跳过。**
14. 不要使用 `artifact-preview` 或 `verifier-hub` 验证最终 PPT 产物，做完交付即可，速度优先。

### 事实依据与内部引用

新建、模板制作和编辑时，对本轮新增或改写的事实，先选依据、定说法，再写正文和讲稿并记录引用；不要先写结论再凑出处。**事实也包括经历、能力、成熟度、效率和因果判断，宣传或内部复盘同样需要依据。**

1. **保留材料性质与限定**：用户明确提供的事实优先；写作要求不能证明实际经历、能力或成果。示例、计划、备选和待确认项保留原属性；“可选”仅指是否展示时，不降低已确认事实。缺信息可待补，继续完成有依据的部分。不能从同主题资料或图片推定本次实际到场、采访、采集或实施，也不能用系统日期、文件时间代填业务日期。
2. **依据能支持多强，就写多强**：`direct` 直接转述已读材料；`calculated` 给出原数、单位、口径和公式；`inferred` 必须有已知事实前提和可复核的推导，不能借“推断／内部判断”补出材料没有的具体经历、业绩或能力。前提不足就改为待核实的问题、建议或明确的假设，不把假设写成既成事实。缺少足以支撑的事实依据和推导时，只能作为待核实的条件或假设，未确认的选项不能全部写成已发生，对象、时间、状态、单位与口径在每处复述中保持一致。
3. **详细依据集中保存**：每份演示在作者稿工作目录只维护一份 `references.json`。`references` 数组每条对应一个具体事实，字段为：`id`（从1开始的整数）、`fact`（事实及限定）、`sources`（数组，每项含真实文件名/URL/用户消息 `source`、页码/单元格/段落 `locator`、已读原文/原数 `evidence`）、`kind`（`direct` / `calculated` / `inferred` / `example`）、`status`（材料中的确认、计划、预测等状态）。计算和推断另写 `derivation`，内容见上条。摘录保留标题、前句、脚注中的必要限定。自拟示例用 `kind: "example"`、`sources: []`，明确标为示例；缺依据放入同文件的 `gaps`，不作为事实引用。纯结构、装饰和无具体断言的待补占位免记。
4. **使用处只标编号**：作者 XML 在对应文字元素前紧邻写 `<!-- citation: [1] -->`，多项事实写 `<!-- citation: [1][2] -->`。标题、正文、图注和讲稿逐项绑定，讲稿放在对应 `<p>` 前，不能只列整页编号。不同事实分开记录，同一事实跨页、正文与讲稿复用同一编号；多个来源放在该事实的 `sources`。新增事实追加编号，已有编号不重排、不转给其他事实。
5. **同步修改并保留作者稿**：每处实际句子仍须由原文支持，`fact` 摘要不能代替证据。改删内容同步改编号，更正依据时核对所有使用处。编辑旧稿保留原稿，将本轮涉及的旧完整引用转存到集中记录并换成编号，不补造来源；仅改样式保留原引用。含注释的作者 XML 与 `references.json` 一起保留，服务端回读另存；解析、发布或导出可能丢注释，不据此重复写入或声称最终 PPT 携带引用。编号只在 XML 注释中，不新增元素、属性或可见角标；默认不增加页脚、来源备注，用户要求或原稿已有出处除外，此条优先于风格指南的来源位置建议。

完整字段与正文、讲稿编号复用见 [XML 完整示例](references/xml/xml-schema-quick-ref.md#完整示例)，实际任务替换为真实已读材料。

## 通用设计要求

- **字号统一用 px，正文不得小于 14 px，标题不小于 28 px**：飞书 XML 的 `fontSize` 单位是 px，不把 pt 数值换算后当作本规则的字号。以 960×540 画布上完成排版与缩放后的有效字号为准，正文、结论说明、论据、建议、表格内容及读图所需的数据标签均 **≥14 px**，主要结论 **≥16 px**；学术、金融研究与咨询分析均适用。Drawing 的图内标签、节点文字和简短标注允许 12 px，保留适合图形的紧凑排布；不要把图外的分析段落或主要结论当成 Drawing 小字。图旁解释、风险和成立条件只要承载实质分析，就不能改作 10.5／12 px 的“注释”。脚注、来源与页码默认同样 ≥14 px；仅所选 style 明确允许的真正辅助信息可另设，不能承载分析正文。教学页按[教育与科普](references/style/learning-and-training.md)覆盖通用及组件默认值，标题 ≥30 px，正文 ≥22 px。14 px 是底线，不是所有正文的推荐大小。先定字号再排版，放不下就精简重复内容、调整布局或拆页，不靠缩字塞内容；`content`、内联 `span`、表格和图表同步设置，关闭自动缩字，不沿用组件的小字默认值。标题过长优先进行一个缩减其次才是缩小字号。
- **框内和同一层级文字对齐**：多行正文在框内顶部对齐，文本框或形状显式设置 `verticalAlign="top"`，不因文本框等高而将正文垂直居中。单行正文可以根据排版需要设置对齐方式，同一层级的内容需要文本框顶部或者左边坐标是对齐的，不能把结论塞进页面小角落，只有同一层级才用一样的方式做表达呈现。
- **行距要大于等于 1.5 倍**：多行正文、要点与说明显式使用 `lineSpacing="multiple:1.5"`，正文行间距设置为 1.5–2.0 倍；Drawing 图内短标签的行距按图形结构安排。按行距分配文本框高度与周围空间，放不下先重排或拆页，不自行压行距塞内容。用户明确指定的行距或需要保真复刻的排版从其要求。
- **段落间距体现内容分组**：行距控制段内阅读，段间距区分段落与要点。正文段前通常设为 0，段后可根据需要增加间距，随字号、段长与版面密度调整；同组短条目可更紧凑，不同主题适当拉开，同类段落保持一致。
- **字号梯度少而清楚**：正文页通常控制在 3–4 个字号档位，分别承载标题、小标题、正文和辅助信息；同类信息统一字号，不为每个模块另设档位，不层层缩小。次要差异优先用字重、间距与对齐表达。
- **流程图按需使用**：仅在需要解释明确的步骤衔接、分支或反馈时使用，不把目录、并列要点和普通活动安排套成连续块状箭头；儿童场景优先用实物、情境配图或连续画面讲清过程。`chevron` 等形状示例仅作语法参考，不是默认页型。
- **正文聚焦，标题与脚注简洁**：正文只放需要读者关注、理解或据此作判断的必要信息，以正常正文层级呈现，不夹带无意义小字注释、旁白式补充或制作说明。避免在标题下添加灰色小字注释或解释性副标题。补充背景、详细口径与延伸说明放入备注或参考资料页；理解结论不可缺少的条件应直接写进主要表述。脚注仅保留必要的来源或简短口径，干净清晰、不超过一行，不靠缩字或降低对比度塞进页脚。
- **装饰必须服务表达**：禁止随意用 shape、圆形或无关的抽象图案凑装饰；图形须承担明确的内容表达、信息组织或指向功能，不为填空添加。
- **禁止卡片贴边竖条**：任何卡片均不得添加贴边装饰竖条，包括窄色块和加粗竖向边框。
- **一页一个核心观点，信息之间有逻辑**：每页围绕一个明确的观点、问题或任务组织材料，标题、证据、图表与说明共同支持这一重点。通过分组、对照、顺序和必要形状连线呈现比较、因果、递进或流程等真实关系，避免把互不相连的要点平铺成清单或卡片。
- **图文并茂与页型变化**：高质量幻灯片应兼顾信息表达与阅读体验。根据内容选用高质量图片、截图、图表或必要的结构示意图，让视觉素材帮助解释观点、展示证据，避免通篇堆文字或仅用图标装饰。**生活类、面向消费者或公众的演示通常需要图片参与表达**：用贴合主题的人物、实物、场景照片或插画辅助理解、烘托气氛、吸引注意，并围绕图片组织图文，而非写完文字后随意配一张小图。仅有图标、色块或文字卡片不能替代这些场景所需的图片。不必为凑图片数量或满足“每页有图”而强行塞入无关图片；整套演示应有适当的页型变化，如大图页、图文分栏页、数据页、对比页和案例页；变化应体现在构图与信息层级，不能只改变卡片颜色、数量或位置，也不为凑页型强行变换布局。卡片按需使用，**不要全稿只用卡片布局**，不把每段文字、每组信息都装进框里，不要依靠卡片堆叠或嵌套来组织层级；应根据内容关系选择合适的排版方式，通过排版展示信息逻辑而不是罗列。保持字体、配色与视觉风格统一，避免连续多页机械套用同一布局。
- **整页构图，充分利用内容区**：标题、正文与主图共同利用完整内容区，不能因框内顶部对齐而全部堆到页面上方。在统一边距内展开主图、文字和图表，按信息主次分配空间。内容少或区域明显空着时，优先放大正文与主图、增加有效列宽并重新分配区域，不让几行小字缩在大框里，也不把 14 px 底线当成固定字号。用对齐与疏密建立秩序，留白服务阅读和分组；不为铺满页面增加冗余内容或装饰。
- 合理安排页面元素，留白要有设计感。
- **主品牌 Logo 贯穿正文页**：有明确主品牌或单一公司研究对象且取得可靠官方 Logo 时，封面实际呈现，**每张正文页右上角复用同一 Logo**，统一位置与视觉尺寸，为标题和图表预留空间。保持原比例、净空与清楚对比，按品牌规范选彩色或反白版本，不裁切、拉伸或重绘。不能只放封面，也不能用产品照片里的商标或文字品牌名代替正文页标。用户模板、VI 与明确的无 Logo 要求优先；多公司比较不擅自把某家竞品设为整稿主品牌，按各自身份使用标识。无法取得可靠 Logo 时说明素材缺口。
- **默认禁用的设计**：除非用户明确要求，禁止使用 AI pattern 的渐变背景、圆形气泡装饰、彩虹配色、背景跳色、竖条卡片和阴影效果，不为制造层次、节奏或“设计感”自行添加。
- **整稿色系统一，不滥用深色跳色页**：沿用统一的底色体系、主色和强调色，工作材料内容页优先纯白底；品牌展示与营销场景可按品牌气质与素材适当使用深色底，纳入整稿统一的色彩体系。不得为强调结论、分隔章节或制造节奏，随意插入深色背景页。页面变化主要通过构图、信息层级和素材形成。封面和结尾页不得使用蓝紫渐变、深蓝深绿渐变、绿色、橙色渐变等带有 AI pattern 的设计；封面与背景用色要别出心裁、有质感，并符合整套演示的主题与调性。
- **元素动画**：用户明确要求使用动画，或路由到的 style 设计系统建议当前内容使用动画时，添加元素动画。若使用了元素动画，在最终回复中简要告知用户，并说明主要动画内容及播放方式。
- **圆形 shape 内的序号**：圆形 shape 自身文本中的序号只写单个数字，如 `1`、`2`、`3`或中文一二三，序号居中，不要写 `01`、`02`、`03`，避免文本溢出。本条仅针对 shape 内置文本，不适用于与圆形 shape 组合或叠放的独立文本框。

## 一、场景路由

先判断任务类型，再进入对应分支。无论改动是大是小、命令是否熟悉，无论此前是否用过类似命令、做过类似任务，无论之前是否读过对应分支的 MD 文档，**必须重新 Read 对应分支的 MD 文档之后才能动手**。**特别是多轮对话中用户对前轮已有 PPT 的任何修改/扩写/压缩精简/组合合并/重新排版/调整风格等，都属于"编辑已有幻灯片"场景，本次动手前必须先完整 Read references/workflow/slides-editing.md，不得凭上一轮记忆直接改 XML。**

| 任务                                                            | 对应分支（必读）                                                                                          |
| ------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| **新建幻灯片**（从零、附件作事实材料，或把图片/PDF 同内容 1:1 复刻）                     | [`SKILL.md`](SKILL.md) 中「二、新建幻灯片」Step 1 → Step 8                                                  |
| **编辑已有幻灯片**（修改已有的 PPTX 或 Slides，或多轮对话里改前轮产物）                  | [`workflow/slides-editing.md`](references/workflow/slides-editing.md)                             |
| **提供视觉规范制作新内容**（PPTX/Slides 模板、空母版、VI、PDF/图片风格参考；含已有 PPT 换模板） | [`template/workflow.md`](references/template/workflow.md)                                         |
| **读取分析已有幻灯片**                                                 | [`cli/lark-slides-xml-presentations-get.md`](references/cli/lark-slides-xml-presentations-get.md) |

## 二、新建幻灯片

**核心顺序：理解需求 → 确定设计方向 → 收集素材 → 理大纲 → 准备工作 → 图片处理 → 逐页完成 → 交付。**

### Step 1 · 理解需求

先确定：**目的、受众、页数、风格倾向、输入类型**（仅主题 / 完整文档 / 逐页大纲讲稿）。

- **页数**：用户指定则以用户为准；给了逐页大纲/讲稿则对齐其页数；只给主题或给了结构化长文档时，自行估计页数（课件在 Step 4 按教学内容定稿），并在回复里说明你定的页数与理由。
- **默认不打断，能推测就直接做**：需求不完全明确时，优先按合理默认推进，不要为小问题反复发问。只有确实无法推进的硬阻塞才停下来，直接回复向用户说明并提问即可，例如：附件/URL 打不开导致缺关键素材、意图自相矛盾（选了某设计系统又要一个完全冲突的风格 / 既要"做 10 页"又要"输出 30 页以上"）。

### Step 2 · 确定设计方向

以下指南仅提供部分场景的设计引导，不要求所有任务套用固定设计系统。没有匹配的场景时，根据主题、受众和内容自行设计，并据此确定素材需求。

- 先排除两类不走本步的任务：用户给的是**模板、空版式、VI 或新内容的视觉参考** → 走 [`template/workflow.md`](references/template/workflow.md)；**复刻任务（把图片/PDF 1:1 还原成幻灯片）** → 不做场景选择，改为分析原图：估算每个元素的位置、字号、配色、间距，尽量 1:1 复刻原稿的版式与视觉。

**优先遵循用户指定的教材、教案、模板、品牌规范与参考风格。根据整份演示的主要沟通目的，判断是否有匹配的场景指南**，以用户需求和附件内容为依据，不仅凭行业、单位身份、是否带 Logo 或是否包含数据判断。选用某个 style 时完整读取，按主题与受众灵活运用，不机械套用；自行设计时同样遵守通用设计要求。

| 类别        | 主要目的与适用场景                                                                                                                     | 指南                                                  |
| --------- | ----------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------- |
| 商业分析与汇报 | 工作与述职汇报、经营复盘、项目评审、产品/技术/运营规划、资源安排与董事会汇报等，以工作进展、经营业绩或内部决策为主体。市场与竞品分析仅在服务这些任务时使用。营销策划、传播推广、商业推介及相关活动复盘统一归品牌，即使面向内部或管理层；个人介绍、作品集与通用展示也归品牌。 | [商业分析与汇报](references/style/business-deck.md) |
| 金融研究 | 仅用于金融研究和咨询报告：服务投资判断的宏观、行业、公司、信用、盈利预测与估值研究，以及围绕明确问题开展系统诊断、方案比较和证据论证的咨询报告。一般工作汇报不走本档。 | [金融研究](references/style/financial-research.md) |
| 学术研究 | 以研究问题、方法、证据与结论为主，包括论文与文献汇报、课题开题及研究进展、学位答辩、学术会议报告和科研海报；适用于自然科学、工程及人文社科研究。按研究论证任务判断，不以单位身份判断。 | [学术研究](references/style/academic-research.md) |
| 品牌、营销与通用展示 | 以品牌建设、营销决策与传播，或介绍、展示、吸引兴趣为主要目的。包括品牌与企业形象、产品与服务介绍、发布演讲、营销策略与传播提案、新品推广、Campaign 创意、种草与媒介投放、营销规划及活动复盘，以及个人介绍、作品集、生活方式和公众主题分享。服务营销决策的消费者、市场与竞品分析也归本类。同一指南内区分通用品牌展示与营销 / Marketing 情境，共用视觉规则。 | [品牌、营销与通用展示](references/style/brand-storytelling.md) |
| 教育与科普 | 以系统教会知识、方法或技能为主要任务，有明确学习目标，需要按学习者基础组织讲解与学习过程。包括课程、培训、实训、复习、自学及具有教学目标的科普。 | [教育与科普](references/style/learning-and-training.md) |
| 党建与党政     | 党政、党建及党史相关演示，包括党建工作汇报与述职、党课宣讲、党员教育、专题学习、主题党日、活动展示、经验交流、党史教学与展陈，以及党政工作部署、政策解读与研讨。适用于机关、各类企业、学校、社区、农村及社会组织等，不以讲述人的公务员身份或单位性质限制。 | [党建与党政](references/style/government-and-party.md)   |

**金融阅读型路由**：选择 `financial-research.md` 时完整读取并持续执行其“通用表达补充”；用户明确指定阅读型的经营、市场或竞品研究也可进入本路由。正文至少 14 px、主要结论至少 16 px，多行正文默认双倍行距；12 px 可用于来源、脚注、页码、简短单位／期间等辅助标注及 Drawing 图内短标签；图外的结论、解释与建议仍按正文层级。数据图保留原 Exhibit，其入口优先于通用 `chart_slide`／`chart_help`；有明确业务或数值含义的节点与图形允许使用，装饰禁令仍适用。

### Step 3 · 收集素材

按确定的设计方向决定素材需求，本步负责**确定要哪些素材、并把它们找齐**（联网搜索、搜图、生图都在这里做完）。

- **读取材料时记依据，定大纲前保存 `references.json`**：按[事实依据与内部引用](#事实依据与内部引用)区分材料性质，记录拟采用事实、来源、定位、原文及限定，缺口列入 `gaps`。集中记录只是索引，不能把自己的摘要当证据；不另建重复的 `facts.md`。
- **阅读用户附件（重要性与权威性都最高）**：用户上传/提供的一切材料都是本次任务的第一手事实来源，优先级高于联网搜索和你的先验知识。用户附件里有很多关键信息藏在图/表/公式里，只跑 `paragraphs` / `pdftotext` 会丢掉它们；如果之前读取附件时只获得了文本信息或没有读取附件，那你必须再一次解析附件内容获得更多相关信息，docx 必须再跑 `doc.tables` + `doc.inline_shapes` + `unzip word/media/`，pdf 必须再跑 `fitz.get_images` + `fitz.find_tables` 来获得一些附件中的图片/表格信息或使用 `page.get_pixmap` 来获得 pdf 中的截图，附件中的图片与表格应保留完整信息，不为适配版面删去内容；可缩放，也可在保留完整原图供对照的基础上，补充局部放大、标注或练习用的临时遮挡视图；与其它来源冲突时以用户附件为准。**在创建 PPT 前，你必须完整阅读附件中嵌入的文字/图片/表格等信息才能创建**。（本条仅适用于作为内容或素材来源的 DOCX、PDF、XLSX、图片等辅助附件。作为主原稿或模板的 PPTX/Slides 必须先导入或读取在线 Slides，再通过服务端 XML 分析，不做本地 PPTX 解析。）
- **教学取材**。优先用所给教案和材料。指定教材时，定位对应版本的本课原页，连同图注、任务栏与课末练习，按原意、条件和单位讲清核心知识，落实本课明确的讲练要求（如区分会认与会写）。只补缺失的关键依据，未核实的内容不当作教材要求。
- **联网搜索**：补齐必要事实与案例，注明来源和缺口，不编造。非教学任务给出完整文档或逐页大纲且未限制扩写时，默认联网补充案例。学术场景可使用学术搜索。
- **网页精读**：对于搜索到的重要的网页，可以使用 web fetch 工具阅读网页中的完整内容，来补充更多真实数据，对于 academic 场景的 ppt 而言，精读论文可以拿到真实的完整数据，不要跳过这一步，同时也不要过度滥用这个工具，一次 academic 相关的任务只使用1-3次
- **搜图工具**：缺少真实实体图片时用搜图工具。搜图时每次少搜一些（工具默认返回 6 张，可把数量设为 4 张），避免一次拉取过多。
- **生图工具**：教学仅用生图补情境插画，其他场景可生成插画、封面主视觉、示意图及兜底图。用于背景或封面的图不应带文字，生成后检查，出现文字必须重做。**在生成 ppt 的过程中，禁止去阅读 “doubao creative design” 这个 skill**， 可以直接调用生图工具，阅读这个 skill 会造成大量不必要的 token 消耗

**记录图片的宽高比**，供 Step 7 写 `<img>` 时安排缩放与裁剪参考。

#### 封面与内容页配图

- **重视封面，按场景设计**：按确定的设计方向安排封面的视觉形式、素材与背景，结合主题、受众和品牌统筹标题、画面与留白。
- **内容页配图服务信息表达**：根据当前页的观点与材料选择合适的图片，用于解释概念、展示对象或提供证据，图文相互支持；强调视觉和设计的策划、画册等需要注意配图的质感。

### Step 4 · 理一份轻量大纲

想清楚即可，不必写成文件。**教学先按学生这一步要得出的结果分页，再定页数。** 同一份材料和能直接读出的短结论放在一起。需要换一套条件、另讲一个方法或展开第二段分析时翻页。以下是分配方式，不必为每个环节另建一页：

- **概念与小结**。一个概念配一个例子或主图，旁边用 2–3 条短说明。成因或应用需另作解释时翻页。小结用一条关系链或一组对照，保留关键条件，不重讲例题。
- **阅读与比较**。长文按完整语意分段，先用宽栏放一段或一组短段。配一个阅读问题，逐句详解时另页带回关键句。比较对象同屏对齐，同一组材料的几条短批注或对比结论随材料揭示。
- **图表与实验**。同组数据选一张主图或表放大，配一个观察问题和必要标注，短结论就近揭示。操作流程、数据处理都较长时分开，分析页带回所需数据和单位。
- **推导与示范**。一页讲清一个关键转折，通常用 2–3 行关键变形。长推导在可用的中间结果处翻页，续页从该结果开始。
- **练习与检测**。每页只放一道独立题，题干、选项和必需材料同屏，留出作答区。短反馈（如一两行代入、两处图注）同页揭晓，需分段讲解的长解析另页。同一材料下连续完成的填空或配对算一题，需分别推理或讲评的逐题分开。

题量未指定时，优先在例题中留一步让学生做，减少重复出题。固定页数先去可选拓展、合并重复回顾，用户指定的题量与页数优先。

大纲设计必读：

- 明确整稿要让受众理解什么、形成什么判断或完成什么任务，再安排逐页内容。每页承担清楚的表达任务，相邻页面有承接，目录与后续内容正确对应。版式与翻页节奏随内容安排。内容组织和语言风格应贴合场景、受众与所选指南，保持整稿主线清楚、前后衔接自然。充分、合理地使用用户附件，补充与引申紧扣主题；事实、数据、案例和引用真实可追溯，不编造内容或来源，并区分事实、推断与示例。
- **成稿直接表达内容，不写制作旁白**：标题、目录、正文和总结使用符合实际场景的自然语言，直接呈现主题、观点、结果或安排，不介绍这份 PPT 准备怎么写、怎么讲。“一页说完三件事”“先用一页讲完”“这页只做一件事”等写作与讲述安排不进入页面；“三张报表”“一共四件事”等只强调条目数量的说法，也不能替代具体内容。目录写实际主题，总结提炼本案结论与后续安排；有业务含义的时间、数量正常保留，不为凑“三点、四步”拼凑或删改内容。
- **叙事顺序按任务决定**：不默认添加执行摘要，也不把“结论先行”作为通用写法；垂类场景用这种方式更好、用户明确要求或本次沟通确需要的时候可以使用采用。根据内容的理解过程和沟通目的安排开篇与展开顺序，不预设先给结论，也不强制改成另一套固定顺序。
- **页面设计**：先落实[通用设计要求](#通用设计要求)，再安排各页细节。
  - 目录按需设置，同级项结构与层级一致，单列自上而下、多列逐行从左到右；重复展示时保留顺序与位置，只突出当前章节。
  - 内容页按真实主次强调，同级且同等重要的信息保持相同的强调程度，不因排列先后或装饰需要随意放大、加粗。
  - 同级字体与颜色含义保持一致，保证文字和背景的对比；避免彩虹式装饰和大面积高饱和渐变，不以章节切换为由随意改换底色。

格式参考：

```text
幻灯片标题：
目标受众与沟通目的：
整稿主线：[核心问题/命题，以及内容如何推进和收束]
本稿设计方向：[用一句话说明]
配色方案：[主色 / 辅色 / 强调色]
页面规划（共 N 页）：
第 N 页 - 本页要解决的问题；关键信息；支撑材料与来源；与前后页的联系
```

### Step 5 · 准备工作

动手落 XML 之前，先把语法读到位、把承接页面的空幻灯片建好。

1. **读语法**：生成任何 XML 前必读 [`xml/xml-schema-quick-ref.md`](references/xml/xml-schema-quick-ref.md)，篇幅较长，务必完整读完；图表按内容和确定的设计方向选择入口；使用原生图表或编辑已有原生 `<chart>` 时，必须先用 `python3 scripts/slides_chart_tool.py get <id-or-keyword>` 获取对应 XML 片段，再照抄工具输出；使用 Exhibit 图表时，从 `scripts.svg_lib.exhibit` 导入并查阅 `exhibit_help`；商务瀑布图查 `exhibit_help('bridge')`，帕累托图查 `exhibit_help('pareto')`，转换与合页可查 `exhibit_help('atomize')`。使用 `scripts.gen_svg_charts` 的专业图表前跑 `python3 -c "from scripts.gen_svg_charts import chart_help; print(chart_help())"` 一次拿到完整的调用范式总览，**不要接 `| head` / `| tail` 截断，末尾的全部入口索引也要看到**（也可 `chart_help('sankey')` 拿单张详情）；需要使用到树状图时先跑 `python3 -c "from scripts.gen_svg_relations import relation_help; print(relation_help())"`（也可 `relation_help('<slug>')` 拿单张详情），支持范围以当前 manifest 为准；正式 Slides 必须用 `make_relation_atomized(..., strict_no_embed=True)` 或 CLI `--atomized` 输出多个独立元素，不得用 `<embed>` 作树状图主体；**手写 SVG 前必读 [`xml/svg-writing-guide.md`](references/xml/svg-writing-guide.md)** 了解规则；用图标先用 `python3 scripts/iconpark_tool.py search --query "<关键词>"` 检索（见 [`xml/iconpark.md`](references/xml/iconpark.md)）；选择、修改字体必读 [`xml/fonts.md`](references/xml/fonts.md)，不要凭记忆填写 `fontFamily`。
2. **建空白幻灯片（两步创建·第一步）**：先 `slides +create --title <幻灯片标题>`（不带 `--slides`）建一份空白幻灯片（见 [`cli/lark-slides-create.md`](references/cli/lark-slides-create.md)），**必须从工具返回结果中拿到并记下 `xml_presentation_id` 和 `url`**。Step 6 上传图片、Step 7 写入要用 `xml_presentation_id`，Step 5 通知、Step 8 交付要用幻灯片链接 `url`，缺失时先检查完整响应，并用已有 ID／链接只读确认创建状态，按 [`error-handling.md`](references/workflow/error-handling.md) 恢复；仅确认未创建成功后才重试创建，状态不明不得直接重建。
3. **开工通知**：用 present_files 工具把上一步拿到的 `url` 发给用户，并在回复里附上简短说明。这个链接和 Step 8 交付用的是同一个地址，但两次都必须发，不能省掉任何一次：这里是开工通知，Step 8 才是成稿交付。

present_files 提交的链接会变成一张可点击的产物卡片，你需要直接回复向用户说明**PPT 已经开始制作，可以点击卡片，关注进度**，为了确保用户看到，**开工通知务必放在思考过程之外，以用户可见的回复正文输出**（思考过程内容在展示时会被折叠）。这个能边做边看进度的体验非常棒，所以通知环节非常关键，一定要让用户感受到。

### Step 6 · 图片处理

已选用的图片按本步落地成 `file_token`：**取到本地 → 图片去底色 → 上传**。逐页制作时补充的图片素材同样执行本步。图片裁剪在 Step 7 中用 `<img>` 的 `<crop>` 实现，不需要在本步处理。

1. **取到本地**：禁止 http(s) 外链，飞书 slides 渲染端不会代理外链图，外链 `src` 在幻灯片里通常不显示；网图必须先 `curl -L` 下载到 CWD 内，生图/搜图工具的产物同样先落成 CWD 内的文件。从已有 Slides 复用图片时，从实时回读 XML 的 `<img src>` 获取 `file_token`，再用 `lark-cli api GET "/open-apis/drive/v1/medias/<file_token>/download" --output "<file>"` 下载到本地。
2. **图片去底色**：论文与附件中的原始图表、显微/遥感/实验图像及扫描件等证据素材保留原背景，不按普通配图自动抠底，以免损坏数据、信号、坐标或比例尺。以下去底色流程用于需要融入页面背景的普通配图：对 Step 3 收集到的图片素材，调用去底色工具前完运行 `mediakit-cli image remove-image-background --help` 与 `mediakit-cli image remove-image-background --schema` 获取命令的输入输出说明，注意该命令里的boolean 参数--need-crop-background 必须写成 --need-crop-background=true / --need-crop-background=false，--image-url 参数可以接受搜索到的图片URL，直接使用即可；未完成上述读取和检查前禁止直接调用，logo徽标、动漫卡通图片使用 `--scene=general`，人像、真人、实物使用 `--scene=product`。**黑白灰底色的图片必须抠**，渐变底和复杂背景直接跳过不要硬抠；命令成功后立即下载返回的 `image_url`，另存为新的 PNG（不覆盖原图、不可存 JPG）；无需去底色、跳过处理或抠图效果差时，使用原图作为最终素材；**抠完逐张检查，确认背景透明、主体边缘无残留色块、主体内部无误抠，如果抠后效果差回退使用原图**。
3. **上传拿 `file_token`**：上传最终选用的图片；若处理改变了图片比例，更新用于排版的宽高比记录。逐个 `+media-upload --file <图片路径> --presentation <id>` 上传，**拿到各自的 `file_token`**（见 [`cli/lark-slides-media-upload.md`](references/cli/lark-slides-media-upload.md)）。

### Step 7 · 逐页完成

**按页完成：落 XML → 带 `--no-lint` 提交 → 确认写入结果**。写入成功后再做下一页，不要攒完整份再统一写入，禁止批量创建。

默认追加时，页序由成功写入的先后决定，与文件名编号无关。当前页写入失败或尚未确认时，不得跳过它继续追加后续页，否则稍后补写会落到末尾。

1. **落 XML**：按本页实际主题、问题、阶段或有依据的判断确定标题，根据确定的设计方向安排版式与配色。教学页按[教学排版](references/style/learning-and-training.md#教学排版)留位，同类页复用分区。带图页把 Step 6 拿到的 `file_token` 写进 `<img src>`。不用写 `<?xml ...?>` 声明，也不用包 `<presentation>`，只提交单个 `<slide>` 元素。元素上不要自己编 `id`，留空即可（ID 由服务端分配，自造 ID 容易撞车）。文本和属性值里的 `&`、`<`、`>` 必须转义为 `&amp;` / `&lt;` / `&gt;`。**全篇禁止使用 emoji（任何位置都不能出现）**，语义图标一律用检索到的 IconPark `<icon>`。

2. **图片使用**：**图片可以裁剪或缩放大小来适配 PPT 的排版布局，不要溢出画布**；**附件图片与表格保留完整信息**，可缩放，并在保留完整原图供对照的基础上补充局部放大、标注或练习用的临时遮挡视图；`<img>` 的 `width:height` 对齐原图比例就不会裁剪，只会缩放大小；对不上会自动裁剪，且默认从中心裁掉多余部分，可用 `<crop>` 的 `anchor` 指定保留哪一侧。**图片可按内容需要跨页复用**，服务于连续叙事、对照、回顾或对同一对象的深入讲解。同一教学对象的讲解、练习、解析可以复用原图，通过标注、临时遮挡、局部放大或明确说明的条件变化推进理解；避免无信息增量的装饰性重复。Logo 与统一识别元素按通用设计要求复用，明确主品牌的正文页持续保留 Logo。

3. **素材补充与兜底**：教学或学术任务缺少论文原图、实验图像或结果数据时，补充可靠来源、使用已有真实证据或说明缺口，不用近似生成图或模拟结果替代；教学配图遵循教育指南，下述生图兜底仅适用于可用概念图表达的非教学素材。制作过程中发现素材缺口，或已有素材无法满足当前页的内容表达、质量或版面需求时，允许继续联网搜索、搜图或生图补充素材；新增图片服务当前页的信息表达，并按 Step 6 完成处理与上传。主视觉优先用真实素材，绝不留空白图框。缺图先用搜图工具或生图工具补这一页要用的图；补不到或不可用时，用生图工具生成替代的近似图或抽象图。仍不可用时，按内容类型兜底：数据图根据内容与设计方向选择已有能力；结构示意用手写 SVG 或 `<shape>`+`<line>` 等可编辑元素。数据类可视化缺真实数据时不要编造数字，确需图表占位时按数据含义选入口，并标注「模拟数据，仅占位，待替换真实数据」。

4. **演讲者备注**：需要在每页 `<slide>` 的 `<note>` 中提供 3–5 句可直接照读的讲稿。

5. **提交前核对引用**：读取本页已保存的作者 XML 和 `references.json`，从标题、正文、图注与讲稿的实际句子，反查编号对应的原文、定位及对象、时间、状态、确定程度和口径。**核对整句支撑，不只数编号；混合句拆开核，数字有依据不代表附带的能力或因果判断成立，预测不能改成已发生的实绩。**检查编号唯一对应记录、紧邻使用处，计算和推断有 `derivation`。支撑不足时补真实依据，或修改实际句子及引用；不能仅改注释、`kind` 或末页说明。修改后重读最新作者稿再提交。使用 `publish_slide` 时一并核对待传图形片段与数据，保留合页前的含注释作者稿，不手工拼页。这是提交前内容核对，不启动视觉 lint 或截图

6.  **写入幻灯片（两步创建·第二步）**：每页用 `slides +add-slide` 写入（见 [`cli/lark-slides-add-slide.md`](references/cli/lark-slides-add-slide.md) 与本步末尾的示例）。**页面里有 SVG 数据图或示意图（`chart_slide` / `ex.to_slide` / `d.to_slide` 的片段）时改用 `publish_slide`**，写法见 svg-writing-guide.md「合页与写入：publish_slide」一节：它负责合页、文本框适配及带 `--no-lint` 写入；这类页不要自己拼 `<embed>` 塞 SVG，也不要把片段手动拼进 XML 再调 `+add-slide`。**某页写入失败时，先按失败原因处理当前页（不要先写后面的页）**；已写错位置时插到正确位置再删旧页。**默认追加到整份幻灯片的末尾；要插入到某页之前，必须传 `--before-slide-id <目标页的slide_id>`。** **记下返回的 `slide_id`**：它是这一页的唯一关联键，后续编辑与异常状态确认都按它定位。写入命令见本步末尾的示例。

7. **处理写入结果**：成功时从 `data` 记录页面 ID 和版本并继续；成功响应附带的 `issues` / `slide_issues` 不触发 lint 报告阅读、修复或复检。`ok: false` 时该次写入未确认成功，按 [`error-handling.md`](references/workflow/error-handling.md) 处理。`4000153` 表示服务端仍拒绝了页面，即使传了 `--no-lint` 也不能标记已写入；保留失败状态，不自动重试或进入 lint 清零循环。

8. **写入确认与失败排障**：写入后检查完整 CLI 响应，只有 `.ok == true` 且 `.data.slide_id` 非空，才能标记该页已写入，并记下页码与 ID 的对应关系。Shell 退出码为 0 不代表业务成功。遇到解析失败、ID 缺失、`invalid param`、创建失败、空白页或 3350001 等异常时，按 [`workflow/error-handling.md`](references/workflow/error-handling.md) 查看原始响应并回读确认实际状态，再决定修复或补写，不得假定成功或直接重试。补到非末尾位置前，先核实非空的插入锚点 ID，定位失败不得退化为末尾追加。

**写入命令（关键）**：把每页 XML 存成文件，用 `--slide @<文件>` 传入（必须是当前工作目录内的相对路径，不接受绝对路径或 `../`），不要把 XML 内联进命令行（中文/引号/特殊字符易被 shell 转义或截断）。例：

```bash
cd "<本页XML所在目录>" &&
lark-cli slides +add-slide --no-lint \
  --presentation "<xml_presentation_id>" \
  --slide @slide-01.xml
```

如需插入到某页之前，在上述命令中增加 --before-slide-id "<已核实的目标页ID>"；追加和插入二选一，不要重复执行。

### Step 8 · 交付

在线成稿用 `present_files` 按本轮要求交付，正文简述完成情况，不重复贴链接。编辑后即使 URL 未变，也须在本轮重新交付。

| 用户要什么 | 交付动作 |
|---|---|
| “做个 PPT”“给我一个 PPTX 文件”“可下载的 PowerPoint”，仅描述所需产物 | 交付最终在线 Slides 链接。新建稿用 `+create` 返回的 `url`，模板和编辑用实际成稿的 URL。 |
| “帮我下载到本地”“导出后发附件”，或指定本地输出路径 | 从最终在线稿导出 PPTX，用导出成功后的实际文件路径交付。后续单独要求下载已有在线稿时直接导出该稿。 |
| 明确要在线链接和本地文件两份 | 从同一成稿导出，一次交付链接和文件路径。 |

导出时，使用最终在线稿的 `xml_presentation_id` 和实际输出目录（使用CWD内相对路径）；用户指定文件名时传 `--file-name`。导出失败时保留成稿，按回执处理，仅在文件实际生成后交付路径。

```bash
lark-cli drive +export --token "$xml_presentation_id" --doc-type slides --file-extension pptx --output-dir "$output_dir"
```

直接编辑本地原稿按[本地编辑规则](references/workflow/local-compat.md)交付原始画布路径或实际副本路径。上述导出命令仅用于在线稿。

## 三、参考文档地图

### `style/`

已有场景指南及适用范围见[新建流程 Step 2](#step-2--确定设计方向)。仅在匹配时选用，未匹配时自行设计。

### `xml/`

| 文档                                                                        | 何时读                                                                |
| ------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| [`xml-schema-quick-ref.md`](references/xml/xml-schema-quick-ref.md)       | 生成任何 XML 前必读，元素与属性速查                                               |
| [`slides_chart_tool.py`](scripts/slides_chart_tool.py)                    | 画原生 `<chart>` 前按类型获取 XML 片段并照抄工具输出；禁止直接通读 demo                     |
| [`slides_xml_schema_index.md`](references/xml/slides_xml_schema_index.md) | 语法下钻权威来源：按元素摊平、已展开继承的可 grep 索引，含属性、枚举、约束、内容模型与最小 XML；精确定义 grep 本文件 |
| [`iconpark.md`](references/xml/iconpark.md)                               | IconPark 图标检索与用法                                                   |
| [`iconpark-index.json`](references/xml/iconpark-index.json)               | 图标离线索引，供脚本检索，不用手读                                                  |
| [`svg-writing-guide.md`](references/xml/svg-writing-guide.md)             | 图表库调用 + 手写 SVG 示意图（drawing 库、转换边界、atomize 与合页）                     |



### `cli/`

| 文档                                                                                            | 何时读                                                                      |
| --------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| [`lark-slides-create.md`](references/cli/lark-slides-create.md)                               | `+create` 创建幻灯片（两步创建第一步：建空白幻灯片）                                          |
| [`lark-slides-add-slide.md`](references/cli/lark-slides-add-slide.md)                         | `+add-slide` 逐页追加/插入单页（两步创建第二步）                                          |
| [`lark-slides-xml-presentations-get.md`](references/cli/lark-slides-xml-presentations-get.md) | `+xml-get` 回读全文或单页 XML                                                 |
| [`lark-slides-replace-slide.md`](references/cli/lark-slides-replace-slide.md)                 | `+replace-slide` 块级替换/插入                                                 |
| [`lark-slides-update-slide.md`](references/cli/lark-slides-update-slide.md)                   | `+update-slide` 整页原地覆盖（多页每页一次）                                           |
| [`lark-slides-delete-slide.md`](references/cli/lark-slides-delete-slide.md)                   | `+delete-slide` 按 `slide_id` 删除单页                                        |
| [`lark-slides-media-upload.md`](references/cli/lark-slides-media-upload.md)                   | `+media-upload` 上传图片拿 `file_token`                                       |
| [`lark-slides-screenshot.md`](references/cli/lark-slides-screenshot.md)                       | `+screenshot` 页面截图 |
| [`lark-slides-history.md`](references/cli/lark-slides-history.md)                             | `+history-list` / `+history-revert` / `+history-revert-status` 查看与回滚历史版本 |



### `workflow/`

| 文档                                                           | 何时读                                            |
| ------------------------------------------------------------ | ---------------------------------------------- |
| [`slides-editing.md`](references/workflow/slides-editing.md) | 在原稿上改的完整流程：理解原稿 → 定位改哪里 → 按需备素材 → 修改并确认写入 → 交付 |
| [模板制作流程](references/template/workflow.md)                    | L1–L9 唯一制作入口：解析资产 → 内容与版式配方 → 逐页发布 → 完整稿复核与交付  |
| [`error-handling.md`](references/workflow/error-handling.md) | XML 语法/接口/错误码排障与失败处理                           |
| [`validation-xml.md`](references/workflow/validation-xml.md) | 写入响应确认、失败状态处理及按需读取原稿                           |
| [`windows-compat.md`](references/workflow/windows-compat.md) | windows 本地电脑操作报错兼容说明                           |
| [`local-compat.md`](references/workflow/local-compat.md)     | windows/mac 本地电脑模式操作背景说明                       |



### `scripts/`

| 脚本                                                         | 用途                                                                                                                                                                                                                                                                                                                               |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`xml_inspect.py`](scripts/xml_inspect.py)                 | `--mode summary`（默认）输出摘要及其它模式用法提示；`--mode content` 输出不截断的页面文字/数据，不含演讲者备注；`--mode raw` 返回含完整 XML 的 JSON。summary 固定读全稿，不接受 `--slide-id`；content/raw 可加 `--slide-id ID...` 选页，不传则读全稿。精确编辑、模板继承必须读 raw XML                                                                                                                           |
| [`iconpark_tool.py`](scripts/iconpark_tool.py)             | IconPark 图标检索，最小用法 `python3 scripts/iconpark_tool.py search --query "<关键词>"`（再按需 `resolve`）                                                                                                                                                                                                                                      |
| [`gen_svg_charts.py`](scripts/gen_svg_charts.py)           | SVG 图表生成：先写下每页数据图要回答的研究问题，按 `chart_help()` 的学科表选专业入口（文献已报告的汇总值即可作图）；类别柱状只用于没有更贴切问题的单值概览。`chart_slide(slug, x=, y=, width=, height=, **kwargs)` 返回半可编辑页面片段（`make_<slug>` 只返回 SVG）。**主入口**：`python3 -c "from scripts.gen_svg_charts import chart_help; print(chart_help())"` 获取数据条件与名称短索引；`chart_help('<slug>')` 按需获取签名、示例、变体和组合条件 |
| [`svg_lib/svg_drawing.py`](scripts/svg_lib/svg_drawing.py) | 手写示意图的几何与排布助手：轮廓端口、连线避障、行/列/网格/环形排布、两列配对、端口分配、按文字定尺寸的节点框与自动标签。**主入口**：`python3 -c "from scripts.svg_lib.svg_drawing import drawing_help; print(drawing_help())"`，用法见 svg-writing-guide.md 第四节                                                                                                                                    |
| [`gen_svg_relations.py`](scripts/gen_svg_relations.py)     | SVG 树状图生成：支持范围以当前 manifest 为准，运行 `relation_help()` / `relation_help('<slug>')` 或 CLI `--list` 查看。正式 Slides 必须用 `make_relation_atomized(..., strict_no_embed=True)` 或 CLI `--atomized` 输出拆分的独立元素；**主入口**：`python3 -c "from scripts.gen_svg_relations import relation_help; print(relation_help())"`                               |
| [`safe_update_slide.py`](scripts/safe_update_slide.py)     | 目标页级 CAS 保护的 `+update-slide` 包装：语义级 diff（元素签名：元素数/id 集合/几何/文本前 60 字），一致才允许写入，不一致 abort 并把服务端最新版覆盖本地。**仅 Organizer 流式检查+refine 模式使用**；MainAgent 主流程走裸 `+update-slide` 即可                                                                                                                                                          |
| [`parse_template.py`](scripts/template/parse_template.py)  | template-editing 分支 Step 1 用：离线解析 PPTX 产出 `template-manifest.json`（每页 role / 壳层 shape / 可用区 bbox / 占位文本清单 / 缩略图路径）+ `theme.json`（配色 + 字体）+ 抽全部图片到 `assets/` + 渲染每页缩略图到 `thumbs/`。用法：`python3 scripts/template/parse_template.py --pptx <path> --work-dir <WORK_DIR>`                                                             |



### `svg`

数据图（`chart_slide`）、树状图（`make_relation_atomized`）、手画示意图（drawing 库）以及任何手写 SVG，动手前读 [`xml/svg-writing-guide.md`](references/xml/svg-writing-guide.md)；图表目录以 `chart_help()` 为准，树状图以 `relation_help()` 为准。维护图表生成代码时，不得修改 `scripts/embed_svg_validator.py` 和 `scripts/embed_svg_validator_test.py`。



## 四、核心概念



### URL 格式与 Token

| URL 格式     | 示例                                          | Token 类型              | 处理方式                                  |
| ---------- | ------------------------------------------- | --------------------- | ------------------------------------- |
| `/slides/` | `https://xxx.larkoffice.com/slides/xxxx`    | `xml_presentation_id` | 路径中的 token 直接作为 `xml_presentation_id` |
| `/wiki/`   | `https://xxx.larkoffice.com/wiki/wikcnxxxx` | `wiki_token`          | ⚠️ **不能直接用**，需先查询拿真实 `obj_token`      |

**Wiki 链接特殊处理**：直接调用原生 API 前，先查 wiki 节点，确认 `node.obj_type == "slides"`，再用 `node.obj_token` 作为真实 presentation ID：

```bash
lark-cli wiki spaces get_node --params '{"token":"wiki_token"}'
```

> `+replace-slide`、`+media-upload`、`+xml-get` 等 shortcut 会自动解析 `/slides/` 和 `/wiki/` URL；只有手动调 `xml_presentations.*` / `xml_presentation.slide.*` 原生 API 时才需要自己解析 wiki。

### 资源关系

```text
Wiki Space (知识空间)
└── Wiki Node (obj_type: slides)
    └── obj_token → xml_presentation_id

Slides (演示文稿)
├── xml_presentation_id (演示文稿唯一标识)
├── revision_id (版本号)
└── Slide (页面)
    └── slide_id (页面唯一标识)
```



### Shortcut 与原生 API

Shortcut 是常用操作的高级封装（`lark-cli slides +<verb> [flags]`），有 shortcut 优先用：

| Shortcut                                                          | 说明                                                         |
| ----------------------------------------------------------------- | ---------------------------------------------------------- |
| [`+create`](references/cli/lark-slides-create.md)                 | 创建幻灯片（统一两步：先建空白幻灯片，再逐页 `slide create`；`--slides` 一步法不再作默认） |
| [`+xml-get`](references/cli/lark-slides-xml-presentations-get.md) | 读全文或单页 XML 并存本地文件，避免终端截断                                    |
| [`+media-upload`](references/cli/lark-slides-media-upload.md)     | 上传本地图片，返回 `file_token`（最大 20 MB）                           |
| [`+replace-slide`](references/cli/lark-slides-replace-slide.md)   | 块级替换/插入，不改页序                                               |
| [`+update-slide`](references/cli/lark-slides-update-slide.md)     | 整页原地覆盖，`slide_id` 和页序不变；没写进 `--content` 的元素会被删除            |
| [`+screenshot`](references/cli/lark-slides-screenshot.md)         | 页面截图 |

没有 shortcut 覆盖时用原生 API；调用前必须先看参数结构：

```bash
lark-cli schema slides.<resource>.<method>   # 调 API 前必先看参数结构
lark-cli slides <resource> <method> [flags]  # 调 API
```
