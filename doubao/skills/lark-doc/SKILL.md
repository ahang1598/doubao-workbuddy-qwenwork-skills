---
name: lark-doc
description: 飞书/豆包在线文档（`/docx`、`/wiki`）的阅读、新建和修改以及操作思维笔记，使用此技能。不处理 Office Word(.docx)、PDF文件；创建文档副本走 drive；`/page/{token}` 为妙搭应用，非飞书云文档
metadata:
  version: v7
  requires:
    bins: ["lark-cli"]
  cliHelp: "lark-cli docs --help;lark-cli mindnotes --help"
---

# lark-doc

## 权威经验

system reminder 中可能已经加载了文档内容，truncated 字段表示文档内容加载是否被截断。若本轮的 system reminder 中已加载了未截断的文档内容，或者加载的内容已足够完成用户的任务，那么直接使用预加载内容即可，不需要再次读取文档。
在多轮对话的情况下，用户要求重新修改文档时，**必须重新阅读文档，除非最新一轮的 system reminder 中已完整加载文档内容**。因为用户可能自己手动编辑过文件，此时文件的内容可能与上下文内容不一致，直接使用之前读取的内容会造成用户手动编辑的内容丢失。

**写作业务优先级：用户本次明确指定的要求和风格 > 用户过往文档中有原文依据、且适用于当前场景的风格 > 本 skill 的[通用写作与体裁指南](references/writing-taxonomy.md)。** 此顺序适用于本文件及全部参考文件，包括体裁、XML、HTML 指导中的内容组织、篇幅、语言、编号、配色和组件建议，但不得违反事实准确性、接口语法及正确渲染所必需的技术约束。

**遵循用户的写作风格**：无论是新建还是编辑已有文档，生成正文前通过需 [`scripts/personal_style.py`](scripts/personal_style.py) 获取并读取相关历史样文，并按[创建工作流](references/lark-doc-create-workflow.md)或[更新工作流](references/lark-doc-update.md)中的要求筛选原文片段、记录习惯并对照验稿，并在后续写作和编辑过程中遵照用户风格，除非用户明确要求不这么做。

**关注路径权限**: 本文件所处路径为 `skill` 专用路径，为**只读权限**，当使用的指令需要新建文件时会报错，请关注 `SystemPrompt` 中 `Main project directory` 相关内容，该路径具备可写权限，当需要进行新建时需切换到该路径执行相关指令，例如执行 `scripts/personal_style.py` 或写入正文草稿。脚本和草稿均从用户可写的任务目录运行，使用 skill 的实际绝对路径定位脚本；不要在可能只读的 skill 安装目录创建输出。

不使用“一、”“（一）”等格式的文字编号，而应该使用 `seq="auto"` 系统自动编号，除非用户要求，或者在用户的历史文档写作风格中出现类似风格，或写作指南有要求。

不默认在文末罗列参考文档列表，除非用户要求，或者在用户过往写作风格中有体现，或写作指南有要求。

用户要求将前轮对话转换为飞书文档时，须保留可视化组件的原始格式与交互，echarts 块及 HTML 组件（含原图叠加和内嵌 SVG）均可通过 html5-block 承接，可编辑的 SVG 和 mermaid 都使用画板承接并优先保留其原格式。



## skill 边界

明确本 skill 的适用边界，并非所有写作任务都适用于此 skill，对于不应使用本文能力的情况请选择更加合适的 skill

- 典型应该使用本 skill 的情况：
  - 明确要求交付的是飞书/豆包在线文档
  - 明确给定的是飞书/豆包在线文档要求基于此编辑
  - 读取在线云文档及其评论

- 典型不应该使用本 skill 的情况：
  - 应路由到 [`word`](../word/SKILL.md) Skill：
    - 给定 PDF 文件要求转换为 Word 文件
    - 用户明确要求交付 Word 文件
    - 用户提供一份 Word 文件作为模板要求基于此进行 Word 写作
    - 用户提供一份 Word 文件要求基于此进行修改编辑
  - 应路由到 [`lark-drive`](../lark-drive/SKILL.md):
    - 要求把一个飞书/豆包在线文档导出为 Word 文件
    - 添加、分页查看、回复评论或增删 reaction；读取文档评论先用 `docs +fetch`，仅当返回的评论信息无法满足需求时再用 `lark-drive` 补查。
    - 给定一个 Word 文件要求上传为在线文档
    - 找文档、导入导出、云空间文件上传 / 下载 / 权限管理
    - 复制文档、创建副本或另存为副本时，按其指引使用 `drive +copy`

- 对于一个**写作类**任务，但用户没有明确告知交付载体时，应该遵循如下判断

  | 体裁 | 典型场景 | 默认交付载体 |
  |---|---|---|
  | 学术教研与基础教育教学 | 学习计划、备考路径、复习讲义、试卷与讲评、教案、公开课、教学设计、课程材料、论文写作与指导 | Word |
  | 党政公文和其他正式文书写作 | 党政机关、事业单位、基层党组织面向体系内或公共部门的正式文书；企业、社会组织等境内法人向党政部门、事业单位提交的正式文书及党建材料；个人向政府、基层村居或党组织提交的思想汇报、申请等材料 | Word |
  | 事业单位/国有企业/人民团体组织内的职场文书 | 事业单位、人民团体、国有企业的总结、计划、汇报、方案、会议材料、制度、发言稿等非党建公文材料正式文书 | Word |
  | 专业法律文书与商务协议 | 围绕具体案件、法律问题或权利义务关系的法律意见、律师函、催告、起诉、答辩、上诉、代理、辩护、仲裁及程序申请；采购、服务、合作、买卖、租赁、承揽、补充协议、履约约定 | Word |
  | 专业领域文书 | 工程技术方案与医疗文书、财务与审计报告，以及其他需要适用于现行专业规则的文书 | Word |
  | 媒体与传播 | 微信公众号推文、小红书图文笔记、邮件、短视频口播稿、短视频分镜脚本、平台标题、封面文案和标题库 | 在线文档 |
  | 创意写作 | 网文、小说、故事、同人、剧本、互动叙事、故事大纲 | 在线文档 |
  | 品牌营销 | 营销策划、品牌认知、产品上市、内容种草、活动战役、增长转化、客户经营、渠道动销与整合营销 | 在线文档 |
  | 生活应用与攻略 | 旅行计划、旅行路书、城市或景点攻略、健身计划、减脂计划、生活指南 | 在线文档 |
  | 分析报告与决策支持 | 基于表格、数据、调研材料、多个附件或可核验来源形成详细分析、研究、比较、诊断或建议 | 在线文档 |
  | 市场化企业职场文书 | 民营、外资及一般商业组织的项目提案、工作总结、正式汇报、项目提案、岗位说明、培训材料、会议纪要（非政务党建类） | 在线文档 |
  | 无法判断 | 没有明确载体要求，且无法匹配以上体裁 | Word |

> ⚠️ 交付载体为在线文档的才应该使用本 skill，本 skill 可以与其他 skill 一起共同解决用户的问题。比如使用别的 skill/工具获取用户提供的非在线文档信息，再使用本 skill 的能力输出在线文档；或者使用本 skill 的能力先读取在线文档，然后交由别的 skill/工具完成后续的非在线文档产物交付。

## 在线文档场景与 Shortcut 路由

- **CRITICAL：先判断场景，再读取该场景的参考文件；不要在任务开始时一次性读取全部参考文件。每个文件只在首次进入对应阶段时读取一次。**
- 同一阶段需要读取多个文件时，将已确定需要且互不依赖的文件放在同一批次并发读取。文件路径或是否需要读取取决于前一步结果时，取得结果后再读。
- 用户附件必须**逐一盘点**，完整提取结果可以落盘保存，只把当前任务需要的证据载入上下文。
- **本地文件引用统一遵循文件访问权限：CWD 内优先使用 `@./相对路径`，其他目录使用 `@绝对路径`。XML 内的相对资源路径先查 CWD；仅文件不存在时再查源 XML 文件所在目录，同名文件以 CWD 为准。内联内容、stdin、在线文档没有源文件目录，不执行回退。**
- **Windows 兼容性**：SystemPrompt 出现 `Computer OS: Windows` 或为 windows os 时遵循以下指令
  - Bash 工具实际按 PowerShell 语法执行：每次 Bash 调用只执行一条外部命令；禁止使用 `&&` / `||` 串联命令，多步操作拆成多次 Bash 调用。禁止使用 PowerShell `Get-Content` 读取待传给 `lark-cli` 的本地文件，也不得通过变量或管道中转文件内容；
  - 参数支持文件输入时，必须直接使用上述 `@file` 形式（`@` 前必须加双引号），避免文本解码或重编码导致内容损坏。常见问题：在 PowerShell 5.X 上，双引号会被直接移除，导致内容解码失败。
  - 文件读写走工具本身或 Python**：不要用 `>` / `Out-File` / `Get-Content ... | cli --xxx -`，PowerShell 5 默认非 UTF-8、加 BOM、走 stdin 时非 ASCII 字节会被重编码。读写文件形式时使用统一编码，比如 utf-8
- **身份：文档操作推荐显式指定 `--as user`。**
- **最终给用户的回复不要过长**：最重要的产物是你最终生成的文档产物，而不是给用户的最终回复。最终回复 **不能超过300字，也不能超过 8 行**，只需要简单介绍一下产物即可

### 文档意图澄清

当用户基于一个文档提出 prompt，结合当前请求和已有对话仍无法判断是希望编辑文档，还是仅需要回答问题时（如“帮我翻译第 xx 段”），**先调用 `interaction.ask` 询问，并按下述选择或超时规则处理；未明确选择编辑时不修改文档**。用户意图已明确时直接执行，不重复询问。

**`interaction.ask` 调用方式**：按工具当前提供的参数定义调用，**必须以选项形式询问用户，提供“编辑文档”和“仅回答问题”两个可点击选项**。询问文案中注明“1）编辑文档；2）仅回答问题”，方便用户直接回复数字，同时告知“选择超时默认仅回答，不修改文档”。弹框外不重复列出选项。不要用普通文本代替可用的交互工具；仅当 `interaction.ask` 不可用时，使用相同问题和数字选项以普通文本询问，按同样的选择或超时规则处理。

**按钮与文字等价**：用户通过按钮、数字或明确文字选择“编辑文档”（`1`）时进入编辑流程；选择“仅回答问题”（`2`）时只在对话中回答，不修改文档。收到明确选择后不再二次确认；回复含糊或互相矛盾时才继续澄清。

**选择超时**：工具或当前交互通道明确返回选择超时时，默认仅在对话中回答，不修改文档，不将超时视为编辑授权。

### 文档内容

- **读取 / 摘要 — [`+fetch`](#lark-doc-fetch)**：先读参考再获取文档，可同时读取正文和评论。
- **创建 — [`+create` 工作流](references/lark-doc-create-workflow.md)**。从零创作或基于原文改写后另建新稿时，完整执行 Step 1–7，**简单任务也须执行**。仅创建空文档或原样导入用户提供的完整内容时，按其中的 Shortcut 直接创建。
- **编辑 / block 直达链接 — [`+update`](references/lark-doc-update.md)**。进入文档编辑流程时，先并发读取该更新工作流和 [XML 格式参考](references/lark-doc-xml.md)。改写、润色、扩写、缩写、重组或补写需要生成新措辞时，按更新工作流在本次修改范围内准备并应用用户风格。纯排版等操作按常规更新流程完成。

### 辅助能力

- **草稿初始化、解析与统计 — [`+script`](references/lark-doc-script.md)**：支持解析文档 URL / token 与本地 XML，统计字数并返回字符诊断；不支持 Markdown 输入。
- **历史版本 — [`+history-list` / `+history-revert` / `+history-revert-status`](references/lark-doc-history.md)**：查询、回滚文档历史版本或检查回滚任务状态。

### 资源、画板与思维笔记

- **插入本地素材 — [`+media-insert`](references/lark-doc-media.md#lark-doc-media-insert)**：在文末插入本地图片或文件。
- **预览素材 — [`+media-preview`](references/lark-doc-media.md#lark-doc-media-preview)**：预览文档或评论中的图片、附件或素材。
- **下载素材 — [`+media-download`](references/lark-doc-media.md#lark-doc-media-download)**：下载文档中的图片、附件、素材或画板缩略图。
- **Docx 封面 — [`+resource-download` / `+resource-update` / `+resource-delete`](references/lark-doc-resource-cover.md)**：下载、更新或删除 Docx 封面。
- **画板 — [`画板工作流`](references/lark-doc-visualization.md#lark-doc-whiteboard)**：创建或更新画板时先读取工作流；更新已有画板必须复用现有 token，禁止新建空白画板；使用 [`whiteboard +update`](../lark-whiteboard/references/lark-whiteboard-update.md) 写入。
- **思维笔记 — `mindnotes`**：已有思维笔记走 [`思维笔记链路`](references/lark-doc-mindnote.md)；新建思维笔记走 [`lark-doc-whiteboard`](references/lark-doc-visualization.md#lark-doc-whiteboard)。

<a id="lark-doc-fetch"></a>

## docs +fetch（读取飞书云文档）

读取整篇文档，或按目录、章节、区间和关键词获取局部内容。

### 常用示例

```bash
# 读取整篇文档，并附带当前用户可见的未解决评论；
lark-cli docs +fetch --doc "文档URL或token"

# 按 URL 中的 #share 锚点局部读取
lark-cli docs +fetch --doc '文档URL#share-anchor'

# 按关键词定位
lark-cli docs +fetch --doc Z1Fj...tnAc --scope keyword --keyword "部署|发布|上线"

# 先查看目录，再读取指定章节
lark-cli docs +fetch --doc Z1Fj...tnAc --scope outline --max-depth 3
lark-cli docs +fetch --doc Z1Fj...tnAc --scope section --start-block-id blkTitle
```

### 参数

|参数|必填|说明|
|-|-|-|
|`--doc`|是|文档 URL 或 token，支持 `/docx/`、`/wiki/` 和带 `#share-...` 的选区链接|
|`--doc-format`|否|`xml`（默认）\| `markdown` \| `im-markdown`（供后续 `lark-im` 场景使用）|
|`--detail`|否|`simple`（默认）\| `with-ids` \| `full`|
|`--revision-id`|否|文档版本号；`-1` 表示最新版本（默认）|
|`--scope`|否|`outline` \| `range` \| `keyword` \| `section`；省略则读取整篇|
|`--start-block-id`|否|`range` 的起点，或 `section` 的锚点（`section` 必填）|
|`--end-block-id`|否|`range` 的终点；`-1` 表示读到末尾|
|`--keyword`|否|`keyword` 模式的关键词；支持多级自动匹配和多分支 OR|
|`--context-before`|否|返回命中项之前的顶层兄弟块数量（默认 `0`）|
|`--context-after`|否|返回命中项之后的顶层兄弟块数量（默认 `0`）|
|`--max-depth`|否|`outline` 表示标题层级上限；其它模式表示子树深度（默认 `-1`，不限）|

### 选择详细度：`--detail`

|目的|取值|返回内容|
|-|-|-|
|浏览、总结|`simple`（默认）|简洁 XML/Markdown，不含 block ID、样式和引用元数据|
|定位、跳转|`with-ids`|包含 block ID，可用于 `+update --block-id`，也可拼成 `文档URL#block_id` 直达链接|
|编辑文档|`full`|包含 block ID、样式和引用元数据，保留完整结构信息|

需要修改文档时使用 `full`；只读场景通常不必获取额外元数据。

### 选择读取范围：`--scope`

`--scope` 与 `--detail` 可以组合。优先读取满足任务所需的最小范围；只有确需全文时才省略 `--scope`。

|模式|适用场景|关键参数|返回行为|
|-|-|-|-|
|`outline`|结构未知，先查看目录|`--max-depth`|扁平列出标题；返回的标题 ID 可作为 `section` 或 `range` 的端点|
|`section`|读取某个标题对应的整节|`--start-block-id`（必填）|顶层标题展开到下一个同级或更高级标题之前；容器内节点（含内嵌标题）返回包含该节点的最小容器，节点在表格内时返回表头和命中的行|
|`range`|已知精确起止位置|`--start-block-id`、`--end-block-id` 至少一个|同一顶层序列按区间切片；同一容器返回整个容器；同一表格返回表头和范围内的数据行；跨顶层时完整返回端点所在的顶层块|
|`keyword`|只有关键词或模糊线索|`--keyword`（必填）|命中项在容器内时，返回包含该项的最小容器；同一容器的多处命中自动去重，同一表格的多行命中合并为一份节选，保留表头和命中的行|

`keyword` 会依次尝试子串、归一化、分词形变和 RE2 正则匹配。多关键词使用 `|` 表示 OR，例如 `部署|发布|上线`；任一分支命中即返回。

范围参数的共同规则：

- `--max-depth`：`outline` 中 `3` 表示列出 h1～h3；其它模式中 `0` 表示仅返回块自身，`-1` 表示不限深度。
- `--context-before` / `--context-after`：仅对完整的顶层块生效。命中位于容器或表格内时会被忽略；如需更大范围，改用 `section` 或 `range`。

推荐选择顺序：

|已知信息|首选方式|后续动作|
|-|-|-|
|具体术语、错误码或标识|`keyword`|上下文不足时，用返回的 `top-block-id` 再执行 `section` 或 `range`|
|章节或标题|`outline --max-depth 3`|获取标题 ID 后执行 `section`|
|精确起止位置|`range`|按需调整端点或深度|
|没有关键词，也不了解结构|`outline`|根据目录转入 `section` 或 `range`|
|确实需要整篇|省略 `--scope`|—|

### 返回值

```json
{
  "ok": true,
  "identity": "user",
  "data": {
    "tips": "<safe replay, degradation or comment guidance>",
    "document": {
      "document_id": "docToken",
      "revision_id": 12,
      "content": "<title>标题</title><p>文档内容...</p>",
      "reference_map": {
        "<block_type>": {
          "<ref>": {
            "<real-attr-key>": "<real-attr-value>"
          }
        },
        "comments": {
          "c1": {
            "data": "<comment comment-id=\"xx\" block-id=\"xx\" bbox=\"0.315 0.745 0.385 0.810\"><quote>引用内容</quote><msg>评论内容</msg></comment>"
          }
        }
      }
    }
  },
  "citations":[]
}
```
- `content` 的格式由 `--doc-format` 决定。`reference_map` 是随正文返回的引用对照表，一级键表示引用组：普通资源组通常以 `block_type` 命名，二级键 `ref` 对应正文中的临时引用，其值由真实属性组成；保留组 `comments` 使用 `<ref>.data` 保存评论。XML、Markdown 和 IM Markdown 在存在可见评论时都会返回该组；Markdown 正文没有与评论 key 对应的内联引用，这是有意的协议设计。没有提取数据时，`reference_map` 可能为空。`data.tips` 与 `data.document` 同级，提示如何原样写回引用数据、如何在依赖项不可用时继续处理，以及如何查看评论；返回评论时会提醒结合正文读取，评论截断时会提示补查。`content` 和 `reference_map` 属于同一份响应，应保留完整 JSON 响应；`im-markdown` 仅用于获取内容后在 `lark-im` 场景下使用。设置 `--scope` 时会被 `<fragment>` 包裹，详见下文“局部读取的输出结构”。
- 同时读取 `content` 和 `reference_map.comments`（含回复），并关注 `data.tips`。
- 图片评论的 `bbox` 为归一化坐标（0～1），顺序为 `x_min y_min x_max y_max`。x 乘原图宽、y 乘原图高定位选区，结合其中的文字和视觉元素确定评论指向的具体内容。
- 出现评论或回复缺失或截断提示，或用户明确要求获取全部评论时，按需使用 [`lark-drive`](../lark-drive/SKILL.md) 补查。
- 凡在最终回复中需要引用本文档信息时，须保留 citations 字段，提取 url 进行回复。

#### 理解局部读取结果

### 参数

设置 `--scope` 后，`content` 外层是 `<fragment>`，并按需携带 `mode`、`requested-start`、`requested-end` 或 `keyword` 属性。其子节点有两种形式：

- **顶层块**：直接作为 `<fragment>` 的子节点，表示返回了完整块。
- **`<excerpt top-block-id="..." parent-block-path="...">`**：表示只返回了容器或表格中的节选。
  - `top-block-id` 是节选所在的顶层块 ID。需要查看完整块时，可将它作为 `section` 或 `range` 的锚点重新读取。
  - `parent-block-path` 是从顶层块到节选内容直接父节点的 ID 路径，以 `/` 分隔；表格切片中即表格自身 ID。

看到 `<excerpt>` 时，不要假设已经获取了整个顶层块。

表格默认瘦身：即使 `<table>` 本身是顶层块，也只返回表头和命中的行。读取整张表时，使用 `range --start-block-id <table-id> --end-block-id <table-id>`。如果切片覆盖全部数据行，SDK 会自动返回完整表格，不再包裹 `<excerpt>`。

### 处理文档内嵌资源

|返回内容|处理方式|
|-|-|
|`<img>`、`<source>`|有 `url` 时仅下载可信的公开 HTTPS URL：拒绝 userinfo 及解析到 private、loopback、link-local、multicast、unspecified 地址的 host，并逐次校验重定向；不满足时禁止请求。无 `url` 时提取 `token`，预览用 `docs +media-preview`，下载用 `docs +media-download`|
|`<whiteboard>`|提取 `token`，使用 `docs +media-download`|
|`<sheet>`、`<cite file-type="sheets">`|提取 `token` 和 `sheet-id`，转到 [`sheet`](../sheet/SKILL.md)|
|`<bitable>`、`<cite file-type="bitable">`|提取 `token` 和 `table-id`，转到 [`lark-base`](../lark-base/SKILL.md)|
|`<vc-transcribe-tab>`|提取 `vc-node-id`，使用 [`lark-meeting`](../lark-meeting/SKILL.md) 的 `note +detail`|
|`<synced_reference>`|提取 `src-token` 和 `src-block-id`，读取源文档并定位 block|

### 参考

- [lark-doc-media-preview](references/lark-doc-media.md#lark-doc-media-preview) — 预览素材
- [lark-doc-media-download](references/lark-doc-media.md#lark-doc-media-download) — 下载素材或画板缩略图
