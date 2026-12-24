# 当前场景可用实现

<a id="recipe.folder-plastic"></a>

## 文件夹 · 半透明塑料

风格标签：通用。

```json
{
  "id": "recipe.folder-plastic",
  "kind": "recipe",
  "label": "文件夹 · 半透明塑料",
  "tags": [
    "folder",
    "plastic",
    "文件夹",
    "塑料"
  ],
  "components": [
    "shape.folder",
    "material.plastic",
    "decoration.edge",
    "decoration.shadow",
    "decoration.back-sheet"
  ],
  "default_variant": "light",
  "parameter_variants": {
    "light": {
      "--vl-grain": ".14"
    },
    "strong": {
      "--vl-grain": ".36"
    }
  },
  "status": "implemented",
  "template": "material-recipes.html",
  "selector": "article[data-recipe=\"folder-plastic\"]",
  "common": "recipe.common"
}
```


<a id="recipe.folder-glass"></a>

## 文件夹 · 磨砂玻璃

风格标签：通用。

```json
{
  "id": "recipe.folder-glass",
  "kind": "recipe",
  "label": "文件夹 · 磨砂玻璃",
  "tags": [
    "folder",
    "glass",
    "文件夹",
    "毛玻璃"
  ],
  "components": [
    "shape.folder",
    "material.glass",
    "decoration.edge",
    "decoration.shadow",
    "decoration.back-sheet"
  ],
  "default_variant": "light",
  "parameter_variants": {
    "light": {
      "--vl-grain": ".18"
    },
    "strong": {
      "--vl-grain": ".48"
    }
  },
  "status": "implemented",
  "template": "material-recipes.html",
  "selector": "article[data-recipe=\"folder-glass\"]",
  "common": "recipe.common"
}
```


<a id="recipe.folder-paper"></a>

## 文件夹 · 纤维纸张

风格标签：通用。

```json
{
  "id": "recipe.folder-paper",
  "kind": "recipe",
  "label": "文件夹 · 纤维纸张",
  "tags": [
    "folder",
    "paper",
    "文件夹",
    "手作纸张"
  ],
  "components": [
    "shape.folder",
    "material.paper",
    "decoration.edge",
    "decoration.shadow",
    "decoration.back-sheet"
  ],
  "default_variant": "light",
  "parameter_variants": {
    "light": {
      "--vl-grain": ".36"
    },
    "strong": {
      "--vl-grain": ".70"
    }
  },
  "status": "implemented",
  "template": "material-recipes.html",
  "selector": "article[data-recipe=\"folder-paper\"]",
  "common": "recipe.common"
}
```


<a id="recipe.rounded-plastic"></a>

## 圆角容器 · 半透明塑料

风格标签：通用。

```json
{
  "id": "recipe.rounded-plastic",
  "kind": "recipe",
  "label": "圆角容器 · 半透明塑料",
  "tags": [
    "rounded",
    "plastic",
    "圆角",
    "塑料"
  ],
  "components": [
    "shape.rounded",
    "material.plastic",
    "decoration.edge",
    "decoration.shadow"
  ],
  "default_variant": "light",
  "parameter_variants": {
    "light": {
      "--vl-grain": ".14"
    },
    "strong": {
      "--vl-grain": ".36"
    }
  },
  "status": "implemented",
  "template": "material-recipes.html",
  "selector": "article[data-recipe=\"rounded-plastic\"]",
  "common": "recipe.common"
}
```


<a id="recipe.rounded-glass"></a>

## 圆角容器 · 磨砂玻璃

风格标签：通用。

```json
{
  "id": "recipe.rounded-glass",
  "kind": "recipe",
  "label": "圆角容器 · 磨砂玻璃",
  "tags": [
    "rounded",
    "glass",
    "圆角",
    "毛玻璃"
  ],
  "components": [
    "shape.rounded",
    "material.glass",
    "decoration.edge",
    "decoration.shadow"
  ],
  "default_variant": "light",
  "parameter_variants": {
    "light": {
      "--vl-grain": ".18"
    },
    "strong": {
      "--vl-grain": ".48"
    }
  },
  "status": "implemented",
  "template": "material-recipes.html",
  "selector": "article[data-recipe=\"rounded-glass\"]",
  "common": "recipe.common"
}
```


<a id="recipe.rounded-paper"></a>

## 圆角容器 · 纤维纸张

风格标签：通用。

```json
{
  "id": "recipe.rounded-paper",
  "kind": "recipe",
  "label": "圆角容器 · 纤维纸张",
  "tags": [
    "rounded",
    "paper",
    "圆角",
    "手作纸张"
  ],
  "components": [
    "shape.rounded",
    "material.paper",
    "decoration.edge",
    "decoration.shadow"
  ],
  "default_variant": "light",
  "parameter_variants": {
    "light": {
      "--vl-grain": ".36"
    },
    "strong": {
      "--vl-grain": ".70"
    }
  },
  "status": "implemented",
  "template": "material-recipes.html",
  "selector": "article[data-recipe=\"rounded-paper\"]",
  "common": "recipe.common"
}
```


<a id="combination.paper-editorial"></a>

## 暖纸编辑面板

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 暖纸底与独立纸面保留层差，细纤维只绑定纸面。 |
| 图片／装饰素材 | 图片可用矩形图窗，图注在图下；不把纸纹覆盖摄影。 |
| 文字归属与阅读顺序 | 编辑标题与正文共用内对齐轴，眉题和引用形成层级。 |
| 页面／容器／素材安全区 | 页面留白与纸面内边距分开；图注不贴裁切边；长文增高纸面。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 700 |
| 章节／卖点题 | Songti SC 400 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Baskerville 400／400 italic |

匹配依据与边界：偏纸本出版的建议搭配；不因米色就强加书法。


风格标签：通用。

先取 recipe，再依次应用 presets，最后叠加用户要求的局部参数。

```json
{
  "id": "combination.paper-editorial",
  "kind": "combination",
  "label": "暖纸编辑面板",
  "tags": [
    "暖纸编辑面板",
    "组合"
  ],
  "recipe": "recipe.rounded-paper",
  "presets": [
    "palette.warm-paper",
    "layout.compact"
  ]
}
```


<a id="combination.soft-paper-folder"></a>

## 柔色纸本文件夹

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 柔色母底→文件夹背面→内纸页；页签是外壳局部。 |
| 图片／装饰素材 | 图片／图标在内页；夹子、贴纸独立挂边，不占正文位。 |
| 文字归属与阅读顺序 | 页签短标签与内页标题分开；正文沿纸页内容框。 |
| 页面／容器／素材安全区 | 页面边距不等于文件夹内距；避开页签斜坡、夹口和前景贴纸。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 700 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 600 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Kodchasan 500／700，限短英文；数字用中文家族 |

匹配依据与边界：柔色不代表必须圆体或得意黑，当前候选为温和的端正黑体。


风格标签：通用。

先取 recipe，再依次应用 presets，最后叠加用户要求的局部参数。

```json
{
  "id": "combination.soft-paper-folder",
  "kind": "combination",
  "label": "柔色纸本文件夹",
  "tags": [
    "柔色纸本文件夹",
    "组合"
  ],
  "recipe": "recipe.folder-paper",
  "presets": [
    "palette.cream-pink",
    "layout.airy"
  ]
}
```

## 配色、密度与原子来源

- 配色覆盖值直接读 [配色](../colors/palettes.md)；内部密度覆盖值直接读 [布局与字体](../layouts/layout-and-type.md)。
- 形状结构直接读 [容器形状](../shapes/containers.md)；材质参数和纹理直接读 [材质与光照](../surfaces/materials.md)。
- 保留 shape 与 material 的共同 surface 声明，不能整段覆盖后丢失 mask。新增组合需检查窄容器、长文案、字体变化和实际背景。


<a id="combination.retro-pop-collage"></a>

## 复古高饱和拼贴：按节点组合

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 浅纸整底承接红黄蓝局部色块，网点仅指定纸面。 |
| 图片／装饰素材 | 照片衬纸交叠，主照片优先；奖杯、拍板等作为独立素材锚点。 |
| 文字归属与阅读顺序 | 标题与贴纸短注可错位；正文属于自身纸片，人物图注紧随照片。 |
| 页面／容器／素材安全区 | 纸边可叠压空白边；文字避开折角／胶带，人脸保持完整，页面不可裁掉必要信息。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | JiangChengLvDongHei 700（许可待核；端正替代 Source Han Sans 900） |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Kodchasan 700；编号 Arial 400 italic |

匹配依据与边界：江城候选更接近手作跳动字面；不把这种起伏套给所有章节，未核许可时保留替代差异。


风格标签：二级：波普撞色风 / 波普拼贴。

归属依据：本组合共同规定红黄蓝色块、纸本照片叠放、错位与纸面处理，形成波普拼贴关系；各组成原子仍为通用，不继承组合标签。

适合 Brief 指向红黄蓝色块、纸本照片拼贴与少量印刷质感的情况。这里的“复古”不必是低饱和棕色；若参考实际偏胶片、港风或旧报纸，应重新选色、字体和纸面处理，不把本组合当万能匹配。

| 作用对象 | 读取的原子 | 本组合的起始覆盖 |
|---|---|---|
| 全局色彩 | [红黄蓝纸本撞色](../colors/bright-and-playful.md#palette.primary-pop) | 浅底约 60%，红／黄／蓝色块合计约 35%，深色文字约 5%；比例是设计起点 |
| 照片与短便签组 | [叠层拼贴](../layouts/overlap-and-collage.md#layout.collage) | 12 列、gap=12px、外围留白 28px；只允许纸边覆盖主图空白区 |
| 照片纸片 | [照片衬纸](../shapes/notes-and-paper.md#shape.paper-mount) | pad=8px、footer=28px；主片 -3°，副片 +4°；角度记录到实例 |
| 页面纸底 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper)与[共用纹理层](../surfaces/materials.md#surfaces.texture-field) | grain=.10；texture=paper-fiber.svg；不覆盖照片 |

需要可见撕边时，局部选择 [撕纸轮廓](../shapes/tickets-and-notches.md#shape.torn-paper)；需要网印装饰时，局部选择 [网点](../surfaces/paper-and-print.md#surface.dot-pattern)。这两项是可选项，不和玻璃、霓虹一起默认叠加。正文与人脸保护区、字体、照片素材和固定画布仍按已选品类与 Brief 决定。

```json
{
  "id": "combination.retro-pop-collage",
  "kind": "combination",
  "components": ["palette.primary-pop", "layout.collage", "shape.paper-mount", "surface.light-paper"],
  "bindings": [
    {"element_role": "photo-group", "ref": "layout.collage", "overrides": {"--vl-collage-columns": "12", "--vl-collage-gap": "12px", "--vl-collage-inset": "28px"}},
    {"element_role": "paper-background", "ref": "surface.light-paper", "overrides": {"--vl-texture": "url('asset:svg/paper-fiber.svg')", "--vl-grain": ".10"}},
    {"element_role": "photo-main", "ref": "shape.paper-mount", "overrides": {"--vl-paper-pad": "8px", "--vl-paper-footer": "28px", "--vl-rotate": "-3deg"}},
    {"element_role": "note-secondary", "ref": "shape.paper-mount", "overrides": {"--vl-rotate": "4deg"}}
  ]
}
```

bindings 是配方的角色说明，使用时映射到最终 HTML 的真实 DOM id，不另建参数规划文件或固定 schema；rotate 由实例拼贴类消费，paper-mount 自身不负责整体旋转。

## 第二组参考的复用落点

| 参考 | 主要采用 | 保留为素材／复用边界  风格标签（候选） |
|---|---|---|---|
| 演我大赛 | 红黄蓝配色、拼贴、徽章、照片衬纸 | 奖杯、拍板、手作立体人像为图片  波普撞色风 / 波普拼贴 |
| 创作小镇 | 晴空蓝青柠、章节流、S 形导览线 | 街屋和舞台整体为素材；导览线是可编辑装饰  趣味创意风 / 趣味拟物 |
| 假期追剧 | 钴蓝配色、网格、倾斜条幅、弥散光 | 条幅倾斜复用局部 rotate；播放图标与媒体内容按素材／图标职责处理  趣味创意风 / 清新轻艺术 |
| 蓝色生活／出行／二次元活动 | 晴空蓝或钴蓝覆盖、横向卡片、衬纸、拼贴 | 三条展示长页不当成实际页面三列；星空插画为素材  趣味创意风（一级，三页分别判断分支） |
| 数码／音乐／女性电影 | 深色配色局部覆盖、拱窗、对话框、横向卡片、霓虹标题 | 建筑、岩石、唱片与人物仍为素材；不同内容不强制同一色系  都市潮流风（一级，分别匹配音乐现场／字体潮流等） |
| 秋日商业活动 | 暖纸棕、纸纤维、衬纸、拼贴、邮票齿孔或撕边 | 绳索、夹子、树林与食物是素材；纸纹只作用在指定纸面  手账拼贴风 / 旅行手账 |
| 金色猫粮 | 暖金深棕覆盖、主场、玻璃说明卡、对比网格 | 油滴、丝绸、立体金字塔与食材为图像；不编造产品数值  奢雅精致风 / 古典雅奢 |
| 演唱会战报 | 黑底电光青、霓虹亮边、彩色颗粒、点阵字、原文件夹与拼贴 | 人物、签名字形等按素材与字体规则处理；数据来自真实 Brief  都市潮流风 / 音乐现场 |

以上引用均可按 catalog 定位到具体参数；色彩为视觉估计，未将原图品牌、文案或数据做成模板默认内容。


<a id="combination.kraft-editorial-report"></a>

## 牛皮纸时尚编辑战报

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 深浅牛皮纸硬切，细纤维不跨到摄影。 |
| 图片／装饰素材 | 大人物跨版心，标题框在上，斜纸条压空场；商品列表与证据截图平直。 |
| 文字归属与阅读顺序 | 超大窄数字主导战报，下部每行商品左、金额右；纸条短题与长文分别排。 |
| 页面／容器／素材安全区 | 斜条扣折角净空；保护头脸、品牌包款及截图文字；数字描边需留字腔和行距。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 900 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Impact 400用于巨大紧凑金额；Arial 400用于小英文 |

匹配依据与边界：Impact本身是粗窄字，文件weight400，不写700；中文不拉窄模仿品牌定制字。


风格标签：二级：杂志编辑风 / 时尚杂志。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：编辑边线、时尚人像、纸色错层与商品排行共同形成时尚杂志式信息编排。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 深浅纸色 | [暖纸棕](../colors/palettes.md#palette.warm-paper) | tint=#eee5d4，ink=#382b1f，muted-ink=#625643，accent=#7a654b；深纸区 #82735f 配 #fff4df |
| 人物与标题 | [叠层拼贴](../layouts/overlap-and-collage.md#layout.collage) | 人物跨9–11列，标题框置于人物上方；斜条 -3°，文字净距32px |
| 编辑标识 | [章节眉线](../layouts/layout-and-type.md#layout.section-masthead) | 小眉题22px、边线1px、段间留白40px |
| 巨型指标 | [文字描边](../layouts/layout-and-type.md#text.outline) | 大字170px；描边色 #fff0d2，宽度3px；准确数值在真实文字层 |
| 纸面 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper) | grain=.12–.20，size=256px；深纸区适度减弱，不给人像加纸纹 |
| 商品排行 | [规整对齐](../layouts/grid-and-alignment.md#layout.evidence-grid) | 逐行 1fr 1.65fr，gap=28px；同一行容纳商品、名称与金额，行高随内容 |
| 证据截图 | [照片衬纸与胶带](../shapes/notes-and-paper.md#shape.paper-mount) | 衬纸 pad=12px、footer=16px；对证据保持平直，不用大旋转 |

素材与边界：品牌包款、Logo、人物和平台榜单截图均为真实资产。标题框与巨大数字是排版，不把品牌字体当默认字库。深浅纸面硬切配合斜条即可，无须每段加渐变。


<a id="combination.torn-paper-report"></a>

## 撕纸票签人物战报

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 纸白／棕票纸为主体，织纹只在指定底面。 |
| 图片／装饰素材 | 人物场景为首屏，撕纸包裹指标，凭据截图和商品行独立。 |
| 文字归属与阅读顺序 | 书写主题在人物上方净空；侧签竖题；大衬线金额与票纸对齐。 |
| 页面／容器／素材安全区 | 原32px撕边内距按可见轮廓算；保护脸、扇子、截图文字；长条mask随比例重查。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | yuweij 500（许可待核；结构替代 Songti SC 700） |
| 章节／卖点题 | Songti SC 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Bodoni 72 400 italic用于金额；小英文400 |

匹配依据与边界：本地行书只是笔势候选，非原签名字；无许可／原字形时保留缺口，不宣称字体还原。


风格标签：二级：手账拼贴风 / 票据档案。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：撕边纸条、侧挂票签、截图衬纸与凭据排行共同构成档案式拼贴，不因人物服饰而归新中式。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 纸色覆盖 | [暖纸棕](../colors/palettes.md#palette.warm-paper) | tint=#f1e6cc，ink=#442c16，muted-ink=#705d41，accent=#95481f；标签底 #c8bb8f |
| 人物开场 | [聚焦主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.4–1.8；留出顶部书写标题和侧边姓名标签 |
| 指标纸条 | [不规则撕纸边](../shapes/tickets-and-notches.md#shape.torn-paper) | 撕边框只包指标；内容安全距离32px；长条按最终比例调整 mask，不能直接拉伸3:4原版 |
| 指标 | [数字与单位层级](../layouts/layout-and-type.md#text.metric-unit) | metric-size=170px，unit-size=82px；衬线／斜体沿字体协议，浅纸深字 |
| 凭据卡片 | [照片衬纸与胶带](../shapes/notes-and-paper.md#shape.paper-mount) | pad=16px，footer=14px；截图独立，真实文字不叠到截图上 |
| 底面织纹 | [织物手作](../surfaces/textile-and-craft.md#surface.woven-grid) | step=6px，line=.5px，opacity=.06；与纸纹分层，只在参考需要时同用 |
| 商品数据条 | [规整对齐](../layouts/grid-and-alignment.md#layout.evidence-grid) | 两列 1fr 1.6fr；gap=24px，商品、指标与来源同一行 |

素材与边界：人物环境、扇子、服装、叶片等保留为图片；手写标题用真实字体或资产。纸条长度变化较大时使用原子声明的边界策略；未调整轮廓前不得把窄长撕边当成已验证。


<a id="combination.minnan-folk-editorial"></a>

## 朱红民艺图文长页

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 纸白开场切朱红底，长文由白纸片承托；红底不统一模糊。 |
| 图片／装饰素材 | 建筑、民俗人物和船是插画层，局部越纸边；纹样在低干扰区域。 |
| 文字归属与阅读顺序 | 大宋体标题在建筑上方；纸片正文分组，章节小题与编号关联。 |
| 页面／容器／素材安全区 | 长文纸片正向，装饰避开内距；保护屋顶识别线及字组；页面朱红侧题不可裁断。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 900 |
| 章节／卖点题 | Songti SC 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Baskerville 400／700，日期沿正文 |

匹配依据与边界：端正高反差宋体较接近传统标题；未经参考依据不添书法或得意黑。


风格标签：二级：国潮装饰风 / 传统纹样。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：民俗纹样、建筑线描、传统字形与朱红纸白的装饰编排共同支持国潮装饰方向。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 全局 | [珊瑚朱红纸白墨黑](../colors/bright-and-playful.md#palette.coral-paper-ink) | 纸白开场＋珊瑚朱红正文段；红色段的正文放白纸块上，装饰字可用近白 |
| 建筑开场 | [聚焦主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.3–1.65；大标题110px，建筑与民俗插画跨主场，正文不挤进插画细节 |
| 正文纸片 | [照片衬纸与胶带](../shapes/notes-and-paper.md#shape.paper-mount) | pad=24px、footer=0；部分纸片旋转 -1.5°，对长正文保持正向 |
| 章节拼贴 | [叠层拼贴](../layouts/overlap-and-collage.md#layout.collage) | 12列，gap=20px；主纸片跨10列，插画局部破框但不遮正文 |
| 纸面 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper) | grain=.10–.16，size=256px；红底可低强度 .06，文字清晰 |
| 编号与小标题 | [章节眉线](../layouts/layout-and-type.md#layout.section-masthead) | masthead-size=22px，rule-width=1px；标题另用衬线／书写角色 |
| 阅读动线 | [连续流动](../layouts/continuous-flow.md#layout.chapter-flow) | 纸白开场切红底信息段，再由独立纸片承接；保持段尾颜色和下一段一致 |

素材与边界：屋顶、人物、船、剪纸纹样和手绘波浪边保留为插画。波浪边不是已有四角星或撕纸 mask 的别名；无现成几何时用插画边缘或明确硬切。禁止按照片题材替换成任意传统符号。


<a id="combination.oriental-garden-scroll"></a>

## 古画游园长卷

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 沿下文浅纸／深橄榄共同底，不导入黑展示底。 |
| 图片／装饰素材 | 园林环绕中央净空，只有特写配画框；人物和花枝独立越框。 |
| 文字归属与阅读顺序 | 中央窄短文、侧边竖题签与产品图各有归属，保持长卷交替节奏。 |
| 页面／容器／素材安全区 | 三类安全区详见本条原表；保护亭台人物、坛口、标签和酒液，长文增加段高。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 400 |
| 章节／卖点题 | Songti SC 700 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Baskerville 400用于英文主题，数字400 |

匹配依据与边界：细宋配古典英文适合长卷；短书写装饰可另核字体，不能让行书承载长正文。


风格标签：一级：新中式风。

古画人物、园林长卷与现代商品摄影共同组织节令叙事；不硬归宋韵或水墨。以用户黄酒长页参考为依据，展示板外底、并排展示方式不计入页面。以下均为视觉近似起点，按 1080px 成品宽度缩放。

| 对象 | 复用入口 | 局部参数／组装 |
|---|---|---|
| 色彩 | [暖纸棕](../colors/palettes.md#palette.warm-paper) | tint=#e5d5ab，ink=#514a32，muted-ink=#6b6047，accent=#97462d；深章底 #766843、字 #f2e7c6，标签底 #c8af77、字 #4a3b25；替换成对文字颜色 |
| 主场 | [图像主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.65–2.0，园林人物为大面积底图，标题与引言独立；场景之间保留可阅读空场 |
| 长卷节奏 | [章节流](../layouts/continuous-flow.md#layout.chapter-flow)、[疏朗正文](../layouts/airy-and-spacious.md#layout.reading-column) | 交替远景、短文、题签和产品特写；正文宽度约画幅 55–65%，段间距 90–160px |
| 纸面 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper) | grain=.08–.14，texture-size=256–384px，multiply；使用 paper-fiber.svg 短引用；仅纸底，不覆盖摄影或文字 |
| 淡接 | [图片透明衔接](../surfaces/diffuse-light.md#surface.image-fade) | 检查最终裁切后，仅在确有安全空场时设渐隐；78%–100% 是原例试排值，亭台、人物与包装不得被擦除 |
| 题签与画框 | [阶梯边框](../shapes/cards-and-panels.md#shape.stepped-frame)、[图片衬纸](../shapes/notes-and-paper.md#shape.paper-mount) | 细框 1–2px、金棕色；竖题签可用 writing-mode:vertical-rl，正文保持横排；复杂古典花边需独立素材 |

纸纤维只补轻微底纹；古画中的斑驳、山水晕染和笔触由图像承担，不能叠一层噪点声称复原。需要从深章切回浅章时可直接分章，不强行给每段加渐变。产品、节令人物及园林需摄影／插画素材，参考中的品牌和宣传文案不作为默认内容。

### 背景、图框、文字与安全区

| 层／对象 | 布局关系 | 保护范围与调整 |
|---|---|---|
| 章背景 | 浅纸章与深橄榄章分别为共同底；外层黑展示底不属于画面 | 纸纤维局限底层；粗古画斑驳与笔触在插画素材内，不罩在全文上 |
| 园林插画 | 可出血至长卷两侧，环绕中央文字净空；不是每段独立矩形卡 | 标题／引言不能占人物头部、亭台轮廓和高反差山线；净空随素材重新标注 |
| 短文 | 中央窄栏是背景／插画的兄弟节点；长文横排，不统一装进卡片 | 沿用正文宽55–65%，以段落实际占用高度留出上下间隔；文案增长先增加段高，不能缩字压进人物区 |
| 竖题签 | 局部金棕面板承载竖题，插画人物在题签外侧相邻 | 题签内文字框与外部小人物不能重叠；可见转角／缺口以内再留内边距，不能只算外接矩形 |
| 产品画框 | 只有指定特写使用独立画框；框、图像与文字各自可替换 | 包装标签、坛口、倾倒酒液与碗沿为保护主体；装饰人物可以局部越框，但不覆盖这些区域 |
| 前景装饰 | 花枝／人物可高于画框，正文层在其保护净空内单独定位 | “文字z-index更高”不等于允许装饰贴在字后；必要时移动装饰，而不是遮一块白底 |

安全区参数不是截图测量值：以画幅W为基准，页面必要文字先留约6–8%W横向边距；图框／题签的内容距可见轮廓约4–6%容器宽。保持原文中央栏比例；这些只是试排起点，源图缩略细字不能支持精确像素反推。将文字、人物／包装保护区域分别绑定到实际图层，不设覆盖全图的单一安全矩形。

图层关系：章底色→纸纤维→园林／产品图→局部框与题签表面→独立文字；出框装饰为同级单独层，按不遮挡主体及文字调整。图片mask只对空场末端生效。浅深分章是否硬切按参考判断，不把全部画框、文字和背景一起淡出。

纹理实现状态：轻纸纤维已复用 `paper-fiber.svg`；古画云斑、山水笔触及画框古典花边保留素材需求，未声明为已生成的通用纹理。当前回查补的是关系与边界说明，尚未对整张古画长页做完整素材渲染验收。


<a id="combination.invitation-spring-envelope"></a>

**设计方法**：[邀请函风格、布局、配色与质感](../../../../references/style/coding/announcement-poster.md#invitation-visual-css-routing)。先按 Spec 选型与确定画幅，再绑定本配方的原子和必选素材。

## 春绿水彩信封邀请函

风格标签：二级：诗性浪漫风 / 书信叙事。

满版水彩场域上，居中信纸伸入绿色信封；前封片遮纸不遮内容，封印置交界。不是上下两张卡片。背景和燕子为素材职责，信纸、折片、文字为原生层。原图叠在英文里的花体仅是局部书写点缀，不强制替换每个A。

配色覆盖：春绿#92b875/#6e994b、象牙纸#fffef0、黑#172010、金#c39a4b。纸面只让背景色含alpha，正文保持不透明。中文主题直立宋形约70–78px，英文高反差衬线约72px，日期细拉丁60px，信息24–28px；字体的可用family以运行诊断为准。

引用[信纸插入](../layouts/overlap-and-collage.md#layout.letter-in-envelope)、[信封折片](../shapes/notes-and-paper.md#shape.envelope-flaps)、[蜡封](../surfaces/craft-detail.md#shape.wax-seal)。正文末行与折片最高点保留42px，封印不侵入活动地址。文案增长用内容流撑高信纸；若画布高度被用户锁定，调整信息分配后再次验收，不隐去文字。

效果按层绑定，以下值为658px样本的校准起点。复用[通用渐变](../colors/palettes.md#color.gradient)，参数留在组合，不另建同机制原子。背景和封印均为必选资产；纯色底或空封印不能作为此组合的完成效果。

| 效果／承载对象 | 实现、范围与验收 |
|---|---|
| 水彩晕染、颗粒／满版底图 | `spring_watercolor`：浅绿至象牙白、左下深叶绿；湿边、不均匀沉色与约1–3px颗粒（658px成图）；叶片集中四周，中央保持低频净空。满版img覆盖，normal、opacity=1、不平铺，不再叠全页噪点。 |
| 金箔碎片、细金线／同一底图 | 金箔约2–20px碎片及局部更大不规则金斑，细金线约1–2px跨场域；浅金亮部与赭金凹处并存。保持边缘集中、中心疏散；不是同尺寸圆点，缩图仍能辨认金斑与水彩颗粒。已含于底图时不重复加粒子或金线。 |
| 透底信纸／paper背景paint | 从顶部象牙白alpha=.94，经26%的.82、70%的.52，到底部.36；只渐变背景色，不降低article或文字opacity，不模糊底图。纸面越向下越可见叶片、色晕和金线；顶部标题净空仍清楚，不能变成整张不透明奶油卡。 |
| 信封分面／三个折片 | 左右分别135°/225°，浅绿#9abf77→#54823e；前封片180°，#91b66a→#76a452。只用面内渐变表现方向与轻微深度，不附加粗纸纹、玻璃高光或全框投影；交界可辨，渐变不进入信纸正文。 |
| 金色压印／seal透明素材 | `spring_seal`：浅浮雕、不规则圆边、冠形中心；左上乳金窄高光、浅香槟金面、右下蜜金凹槽。复用蜡封的几何职责；旧生成器的暗色GO样例不作为此金属材质验收。透明边界、独立img、约80px盒（可见印章约68–74px），72px缩图仍见高光与冠形，不能退成棕色泥蜡。 |

素材绑定：骨架中的`{{spring_watercolor}}`与`{{spring_seal}}`必须替换成就绪资产；上表同时是生成／检索条件。背景坐标绑定整页，纸面透出同一张底图而非另铺第二张纸纹。换底图后只调paper的alpha色标（上段建议.88–.98，下段.30–.60）；地址后方出现高频枝叶时先调整素材净空，不能降低正文透明度。可选燕子单独叠前景并避让准确文字。

字体与素材：以下是可编辑排版与素材槽位的组合，不声称复原原品牌字体或三维成像。正式字体按[字体绑定契约](#combination-font-binding)核验真实family/weight/style，文案增长应调整行数、区域高度和净空，不默认缩字。样本为658px宽；值为视觉估计。二维码为可替换真实资产，示例不提供可扫码活动地址。

```css
.iv-spring { position:relative; isolation:isolate; box-sizing:border-box; padding:42px 64px 36px; min-height:1424px; background:#d8e8bd; color:#172010; font-family:"Songti SC"; }
.iv-spring__backdrop { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; object-position:center; z-index:-1; pointer-events:none; }
.iv-spring__seal { display:block; width:100%; height:100%; object-fit:contain; }
.iv-spring__header { text-align:center; margin-bottom:32px; }
.iv-spring__wordmark { font:400 70px "Bodoni 72"; letter-spacing:1px; margin:36px 0 0; }
.iv-spring__subtitle { font-size:36px; margin:0; }
.iv-spring__letter { --vl-paper-paint:linear-gradient(180deg,rgba(255,254,240,.94) 0%,rgba(255,254,240,.82) 26%,rgba(255,254,240,.52) 70%,rgba(255,254,240,.36) 100%); --vl-fold-light:#9abf77; --vl-fold-dark:#54823e; --vl-front-light:#91b66a; --vl-front-dark:#76a452; --vl-seal-size:80px; --vl-paper-top:62px; --vl-paper-side:36px; --vl-paper-radius:44px; --vl-envelope-depth:174px; --vl-letter-safe:42px; --vl-letter-gap:38px; text-align:center; }
.iv-spring__theme { font-size:72px; line-height:1.28; font-weight:400; padding:6px 0; margin:30px 0 12px; }
.iv-spring__script { font:italic 42px Baskerville; color:#88a955; margin:0; }
.iv-spring__date { font:400 58px Baskerville; margin:6px 0 0; }
.iv-spring__info { font-size:24px; line-height:1.6; }
.iv-spring__footer { display:flex; justify-content:space-between; font:20px Baskerville; letter-spacing:2px; margin-top:46px; color:#fffef0; }
```

```html
<section class="iv-spring"><img class="iv-spring__backdrop" src="{{spring_watercolor}}" alt="" aria-hidden="true"><header class="iv-spring__header"><p style="text-align:left;font-size:20px;font-family:Songti SC">品牌名称</p><p class="iv-spring__wordmark">INVITATION</p><p class="iv-spring__subtitle">（邀请函）</p></header><section class="vl-letter-envelope iv-spring__letter"><article class="vl-letter-envelope__paper"><div class="vl-letter-envelope__content"><p class="iv-spring__info" style="margin:0">诚挚邀请您莅临我们的开业活动</p><div><h1 class="iv-spring__theme">春启新程<br>共赴美好</h1><p class="iv-spring__script">A New Beginning</p></div><div class="iv-spring__info"><p style="margin:0">活动时间</p><p class="iv-spring__date">06/28</p><p style="font:22px Arial;margin:4px 0">18:00–21:00</p></div><div class="iv-spring__info"><p style="margin:0">活动地点</p><p style="margin:0">城市会客厅 · 五层</p></div></div></article><div class="vl-letter-envelope__front"><div class="vl-envelope-flaps" aria-hidden="true"><span class="vl-envelope-flaps__left"></span><span class="vl-envelope-flaps__right"></span><span class="vl-envelope-flaps__front"></span></div></div><div class="vl-letter-envelope__seal"><img class="iv-spring__seal" src="{{spring_seal}}" alt="金色冠形压印装饰"></div></section><footer class="iv-spring__footer"><span>Nature</span><span>Life</span><span>Beautiful</span></footer></section>
```


<a id="combination.notice-cobalt-paper"></a>

**原子布局对应**：[notice-sheet-stack](../layouts/notice-and-invitation.md#layout.title-letter-stack)、[notice-split-masthead](../layouts/notice-and-invitation.md#layout.split-masthead)、[notice-contact-footer](../layouts/notice-and-invitation.md#layout.contact-footer)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。

## 蓝纸双语公告

**设计选型**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

**产物标签**：公告通知；竖版单屏。适合内容单张发布；不能直接当多章节长图或商品连续页面模板。

**组合状态**：已完成静态结构检查；未做完整视觉渲染验收。

**可复用原子**：[layout.reading-column](../layouts/airy-and-spacious.md#layout.reading-column)、[shape.torn-paper](../shapes/tickets-and-notches.md#shape.torn-paper)、[shape.paper-curl](../surfaces/craft-detail.md#shape.paper-curl)、[surface.light-paper](../surfaces/paper-and-print.md#surface.light-paper)。以下CSS为这些机制的独立、作用域隔离示例，不要求重复叠加原子默认样式；沿用本组合的色值、尺度和作用对象。

### 布局、字体与素材关系

```json
{
  "artifact_tags": [
    "固定画布公告",
    "蓝色纸张",
    "双语排版",
    "外围撕纸拼贴",
    "独立品牌素材",
    "独立二维码",
    "可编辑DOM文案"
  ],
  "dimensions": {
    "canvas": [
      658,
      1170
    ],
    "paper": [
      25,
      90,
      603,
      1009
    ],
    "units": "px",
    "responsive": false
  },
  "layout": {
    "structure": "外围拼贴底层、中央蓝纸、左上中英文标题、右上品牌标识、中文正文、英文正文、底部二维码及说明。",
    "title_bounds": [
      87,
      168,
      370,
      121
    ],
    "chinese_body_bounds": [
      91,
      324,
      466,
      230
    ],
    "english_body_bounds": [
      91,
      608,
      468,
      270
    ],
    "footer_bounds": [
      75,
      928,
      495,
      125
    ],
    "text_handling": "正文使用DOM；中文自然折行，英文保留参考图的行末断词。正文以min-height预留空间，不设置overflow:hidden。"
  },
  "palette": {
    "outer_blue": "#064578",
    "paper_blue": "#086AF4",
    "paper_deep_blue": "#0051E8",
    "text_ivory": "#FFFFED",
    "collage_yellow": "#F0D000",
    "collage_orange": "#F04410",
    "fold_gray": "#B9CED5"
  },
  "relationships": [
    {
      "between": [
        "外围背景",
        "中央蓝纸容器"
      ],
      "detail": "四条局部背景素材覆盖画布外围，中央纸张在x=25、y=90处叠于其上；底部留71px外围拼贴，纸张右侧保留30px。"
    },
    {
      "between": [
        "左上折角素材",
        "蓝纸容器"
      ],
      "detail": "折角在画布[25,90,133,50]处独立叠加，覆盖纸张左上边缘；不与标题混裁。"
    },
    {
      "between": [
        "品牌素材",
        "标题与蓝纸容器"
      ],
      "detail": "品牌位于纸张内[452,63,81,139]，与左侧标题并列；距纸张右边70px，标题框与品牌框间隔20px。"
    },
    {
      "between": [
        "正文",
        "蓝纸容器及品牌素材"
      ],
      "detail": "两种语言正文均从画布x=91起排，距纸张左边66px；中文位于标题及品牌下方，英文从y=608起独立成段，不覆盖任何品牌素材。"
    },
    {
      "between": [
        "二维码素材",
        "页脚文字与纸张"
      ],
      "detail": "二维码位于画布约[279,928,88,89]，下方7px开始两行说明；页脚整体近纸张水平中心，底部保留约47px。"
    }
  ],
  "safe_areas": [
    {
      "target": "背景与纸张",
      "bounds": [
        25,
        90,
        603,
        1009
      ],
      "rule": "外围拼贴不得向此区域追加带文字的裁切；允许独立折角覆盖左上50px高度。"
    },
    {
      "target": "标题",
      "bounds": [
        87,
        168,
        370,
        121
      ],
      "rule": "保持与右侧品牌至少20px框间距，与折角底部至少28px间距。"
    },
    {
      "target": "品牌",
      "bounds": [
        467,
        143,
        101,
        159
      ],
      "rule": "品牌图像四周预留约10px，不侵入正文首行。"
    },
    {
      "target": "中文正文",
      "bounds": [
        91,
        324,
        466,
        230
      ],
      "rule": "区域足以排下当前文案；中文签名与英文首行之间保留空白，不裁字。"
    },
    {
      "target": "英文正文",
      "bounds": [
        91,
        608,
        468,
        270
      ],
      "rule": "当前正文约248px高；至二维码顶部另留50px以上，不允许文字覆盖二维码。"
    },
    {
      "target": "二维码及说明",
      "bounds": [
        75,
        918,
        495,
        145
      ],
      "rule": "二维码四周不得叠加装饰；生产替换二维码时应使用含规范静区的确认版本，并验证实机识别。"
    }
  ],
  "fonts": [
    {
      "target": "中文主标题",
      "family": "Source Han Sans CN",
      "weight": 700,
      "size_px": 49,
      "note": "使用已安装候选中的粗黑体近似参考，不声称与原图定制字形相同。"
    },
    {
      "target": "英文主标题",
      "family": "Arial",
      "weight": 700,
      "size_px": 34,
      "note": "紧字距与紧行距近似原图紧凑粗体效果。"
    },
    {
      "target": "中文正文及页脚",
      "family": "Source Han Sans SC",
      "weight": 400,
      "size_px": [
        15,
        12
      ]
    },
    {
      "target": "英文正文",
      "family": "Arial",
      "weight": 400,
      "size_px": 15.5
    }
  ],
  "texture": {
    "default": "中央纸纹为普通CSS渐变近似，仅模拟明暗折痕，不能等同原图真实纤维、磨损及油墨颗粒。",
    "real_texture_strategy": "以原图无字区域[40,870,225,145]作为蓝纸颗粒与颜色参考，离线生成603×1009无文字、无logo、无二维码的蓝色皱纸材质；通过纹理合成与低频折痕重建消除重复接缝，检查无残留字形。作为本地材质通过--notice-1-paper-texture:url(...)注入，不使用整张海报截图。",
    "perimeter": "外围撕纸与左上折角保留独立局部图像素材，避免CSS伪造复杂纸边。"
  },
  "asset_strategy": {
    "default_network": "无外网依赖，所有{{slot}}由本地资源或data URI绑定。",
    "cropping": "裁切坐标均相对658×1170原图，使用[x,y,w,h]。外围只取可见边带；logo、二维码和折角均独立裁切，不包含旁边正文。",
    "logo": "验证使用原图局部裁切，正式制作优先绑定经授权的透明品牌文件。",
    "qr": "参考二维码仅用于视觉复现，不保证截图码可识别或链接仍有效；生产须绑定已确认design地址生成的清晰二维码。",
    "editable_content": "除真实品牌图形与二维码内部信息外，标题、正文、署名及扫码说明均为可编辑DOM。"
  },
  "limits": [
    "仅执行当前图1，不混入其余图的设计元素。",
    "当前转录为参考图演示文案；三年、第四年、千余个夜晚、署名和design身份等生产内容必须绑定已确认事实，不能直接作为真实公告发布。",
    "原图清晰度限制细小纹理及二维码中心微字的判断，不额外虚构无法辨认内容。",
    "品牌及二维码裁切带少量原图蓝底，可能与CSS近似纸色产生轻微边界；正式透明logo及独立生成二维码可改善。",
    "参考中文粗标题与英文标题存在印刷或定制字形差异，所选字体仅为可用字体近似。",
    "固定画布以当前全文排版校准；更换更长文案必须重新排版、调整字号或段距，不得使用隐藏溢出裁掉正文。",
    "外围边带含原图已有的装饰性残缺印刷痕迹，作为材质保留，不猜测补写其含义。"
  ]
}
```

### CSS 与可编辑文字骨架

```css
.notice-1{position:relative;width:658px;height:1170px;isolation:isolate;background:#064578;color:#ffffed;font-family:'Source Han Sans SC',Arial,sans-serif;font-weight:400}.notice-1 *{box-sizing:border-box}.notice-1 .perimeter{position:absolute;z-index:0;display:block;pointer-events:none}.notice-1 .edge-top{left:0;top:0;width:658px;height:90px}.notice-1 .edge-left{left:0;top:90px;width:25px;height:1009px}.notice-1 .edge-right{left:628px;top:90px;width:30px;height:1009px}.notice-1 .edge-bottom{left:0;top:1099px;width:658px;height:71px}.notice-1 .paper{position:absolute;z-index:1;left:25px;top:90px;width:603px;height:1009px;background:linear-gradient(165deg,rgba(101,199,255,.23),transparent 17%,rgba(0,38,191,.15) 37%,transparent 49%),linear-gradient(10deg,transparent 46%,rgba(0,28,132,.2) 46.4%,transparent 49%),linear-gradient(174deg,transparent 55%,rgba(0,48,161,.25) 55.5%,transparent 57%),linear-gradient(120deg,#086af4,#0051e8 62%,#096df3);box-shadow:2px 3px 3px #002b65}.notice-1 .paper:before{content:'';position:absolute;inset:0;pointer-events:none;opacity:.3;background-image:var(--notice-1-paper-texture,none),repeating-linear-gradient(173deg,transparent 0 37px,rgba(185,228,255,.12) 38px,transparent 41px 78px),repeating-linear-gradient(24deg,transparent 0 69px,rgba(0,34,136,.15) 71px,transparent 75px 122px);background-size:cover,auto,auto}.notice-1 .fold{position:absolute;z-index:3;left:25px;top:90px;width:133px;height:50px;display:block}.notice-1 .heading{position:absolute;left:62px;top:78px;width:370px}.notice-1 h1{margin:0;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:49px;line-height:1.15;letter-spacing:-2px}.notice-1 .heading-en{margin:4px 0 0;font-family:Arial,sans-serif;font-size:34px;line-height:.86;font-weight:700;letter-spacing:-1.2px}.notice-1 .brand{position:absolute;left:452px;top:63px;width:81px;height:139px;object-fit:contain}.notice-1 .copy-cn{position:absolute;left:66px;top:234px;width:466px;min-height:230px;font-size:15px;line-height:27px;letter-spacing:.55px}.notice-1 p{margin:0}.notice-1 .copy-cn .gap{margin-top:24px}.notice-1 .copy-cn .sign{margin-top:25px}.notice-1 .copy-en{position:absolute;left:66px;top:518px;width:468px;min-height:270px;font-family:Arial,sans-serif;font-size:15.5px;line-height:21.25px;font-weight:400}.notice-1 .copy-en .gap{margin-top:21px}.notice-1 .copy-en .sign{margin-top:20px}.notice-1 .footer{position:absolute;left:50px;top:838px;width:495px;text-align:center}.notice-1 .qr{display:block;width:88px;height:89px;margin:0 auto;object-fit:contain}.notice-1 .qr-caption{margin-top:7px;font-size:12px;line-height:15px;font-weight:400;letter-spacing:0}
```

```html
<div class="notice-1"><img class="perimeter edge-top" data-asset-slot="edge_top" src="{{edge_top}}" alt=""><img class="perimeter edge-left" data-asset-slot="edge_left" src="{{edge_left}}" alt=""><img class="perimeter edge-right" data-asset-slot="edge_right" src="{{edge_right}}" alt=""><img class="perimeter edge-bottom" data-asset-slot="edge_bottom" src="{{edge_bottom}}" alt=""><main class="paper"><header class="heading"><h1>重要公告</h1><p class="heading-en" lang="en">IMPORTANT<br>ANNOUNCEMENT</p></header><img class="brand" data-asset-slot="one_third_logo" src="{{one_third_logo}}" alt="1/3 ONE THIRD"><section class="copy-cn" lang="zh-CN" aria-label="中文公告"><p>尊敬的你，<br>这不是一份演出取消通知，但这是一份重要公告：</p><p class="gap">三年间，ONE THIRD与你度过了千余个夜晚，在跨入第四年之际，感谢你一直以来的大力支持，期待我们的下一次相遇！</p><p class="sign">此致<br>ONE THIRD团队</p></section><section class="copy-en" lang="en" aria-label="English announcement"><p>DEAR YOU,<br>WE'RE NOT HERE TO ANNOUNCE A PERFORMANCE CANCELLA-<br>TION BUT AN IMPORTANT MESSAGE:</p><p class="gap">OVER THE PAST THREE YEARS, ONE THIRD HAS SPENT MORE<br>THAN A THOUSAND NIGHTS WITH YOU. AND, NOW WE'RE EN-<br>TERING OUR FOURTH YEAR! THANK YOU FOR YOUR CONTIN-<br>UED SUPPORT. WE'RE LOOKING FORWARD TO SEEING YOU<br>NEXT TIME!</p><p class="sign">SINCERELY,<br>ONE THIRD TEAM</p></section><footer class="footer"><img class="qr" data-asset-slot="notice_qr" src="{{notice_qr}}" alt="ONE THIRD微信design二维码"><p class="qr-caption">长按识别二维码，关注ONE THIRD微信design<br>了解更多嘉宾及派对信息</p></footer></main><img class="fold" data-asset-slot="paper_fold" src="{{paper_fold}}" alt=""></div>
```

### 素材绑定与验证边界

- `edge_top`：顶部蓝底、黄色撕纸及两角拼贴，无公告正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `edge_left`：纸张左侧外围撕纸与蓝色底材窄带，不含正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `edge_right`：右侧外围橙黄碎纸及蓝底窄带，不含公告正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `edge_bottom`：底部紫色、橙红色及蓝色撕纸拼贴。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `paper_fold`：中央蓝纸左上灰色翻折纸角及其阴影，不含标题。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `one_third_logo`：独立1/3与ONE THIRD品牌标识，不含左侧标题及下方正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `notice_qr`：独立二维码及其白边，不含下方扫码说明文字。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。

参考正文、品牌、日期和二维码仅作内部排版样本，不是已确认业务事实。正式生成替换为确认内容；图片槽不得直接引用参考整图或演示裁片。复杂纹理未生成时只能标记近似/待补；页面与文字层不可整体降低透明度。长文先调整分组、容器容量或拆页，不能隐藏溢出；更换标题、字体、素材、尺寸必须重查正文和图片安全区。字体绑定真实文件及字重，核验逐字覆盖；胡敬礼禁用，得意黑不默认回退。正式交付按主Skill路由将样式绑定到图层/行内CSS，示例style规则本身不替代交付协议。


<a id="combination.notice-school-notebook"></a>

**原子布局对应**：[notice-bound-letter](../layouts/notice-and-invitation.md#layout.bound-paper-stack)、[notice-fact-sections](../layouts/notice-and-invitation.md#layout.labeled-facts)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。

## 校园装订通知

**设计选型**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

**产物标签**：公告通知；竖版单屏。适合内容单张发布；不能直接当多章节长图或商品连续页面模板。

**组合状态**：已完成静态结构检查；未做完整视觉渲染验收。

**可复用原子**：[layout.section-masthead](../layouts/layout-and-type.md#layout.section-masthead)、[shape.badge](../shapes/capsules-and-badges.md#shape.badge)、[surface.light-paper](../surfaces/paper-and-print.md#surface.light-paper)。以下CSS为这些机制的独立、作用域隔离示例，不要求重复叠加原子默认样式；沿用本组合的色值、尺度和作用对象。

### 布局、字体与素材关系

```json
{
  "artifact_tags": [
    "图2",
    "固定尺寸公告海报",
    "异形黄色副标题",
    "橙色装订纸",
    "可编辑中文DOM",
    "独立插画素材",
    "无外网依赖"
  ],
  "dimensions": {
    "width": 658,
    "height": 1170,
    "unit": "px",
    "coordinate_origin": "原图左上角",
    "body_region": [
      101,
      470,
      464,
      610
    ]
  },
  "layout": "左上品牌区；顶部红黑双色大标题与拼音；下接黄色异形纸片上的两行副标题；正文位于橙色圆角描边信纸中，六枚橙色装订条跨压上边框；插画沿容器外围和底角分布。根画布固定658×1170，只有画布裁切外伸装饰，正文容器不裁切文字。",
  "palette": {
    "canvas": "#fffaf0",
    "paper": "#fffef9",
    "title_red": "#ff3b10",
    "text": "#090909",
    "subtitle_yellow": "#ffda22",
    "highlight_yellow": "#f6d537",
    "border_orange": "#f7af2b",
    "binding_orange": "#fa9d17",
    "background_yellow": "#fff29a",
    "illustration_accents": [
      "#20bfdf",
      "#3fc6a2",
      "#ff9719"
    ]
  },
  "relationships": [
    "背景与容器：奶油色根背景铺满画布，淡黄有机色块处于最底层；正文纸张在其上以不透明暖白底遮挡，橙框独立清晰。",
    "素材与容器：蓝书位于正文纸张左上方，绿色角色位于右上方；装订条跨越纸张上边框。左侧绿芽、右侧红书和左下橙色角色覆盖边框，形成前后层次。",
    "文字与容器：副标题居中排在黄色异形纸片主体内，不进入下方尖角；正文从纸张左边内缩57px，上边内缩44px，签名右对齐。",
    "文字与素材：左侧插画不进入正文起始列，右侧红书避开提示及落款文本；右中黄色星星放在会议地点右侧留白，不叠压议程。",
    "标题与背景：红色“重要”和黑色“通知”均为独立可编辑文字，采用不同字号及轻微旋转；拼音位于黑色标题上方，黄线独立置于标题与副标题之间。"
  ],
  "safe_areas": [
    {
      "scope": "背景与正文容器",
      "rect": [
        49,
        431,
        560,
        687
      ],
      "rule": "纸张内部覆盖背景色块；描边内侧不得出现未去底素材的矩形底色。"
    },
    {
      "scope": "正文文字",
      "rect": [
        101,
        470,
        464,
        610
      ],
      "rule": "正文完整排入此区域，底部至纸张内边保留约38px；禁止通过overflow:hidden压掉增补文字。"
    },
    {
      "scope": "副标题文字",
      "rect": [
        128,
        283,
        402,
        84
      ],
      "rule": "只放两行标题，不进入黄色纸片尾部尖角，左下蓝书仅靠近外缘。"
    },
    {
      "scope": "主标题与拼音",
      "rect": [
        83,
        94,
        503,
        163
      ],
      "rule": "主标题不得碰品牌区；拼音、叶片、引号分属独立位置，替换字体后需核查字形边界。"
    },
    {
      "scope": "外围素材",
      "rect": [
        18,
        326,
        626,
        844
      ],
      "rule": "各插画遵守自己的定位框，除明确跨框的装饰外不得侵入正文；左下角色允许在画布底部自然裁断。"
    },
    {
      "scope": "品牌",
      "rect": [
        29,
        22,
        219,
        61
      ],
      "rule": "真实logo仅使用独立图像；品牌文字与logo保持16px间隔。"
    }
  ],
  "fonts": [
    {
      "role": "主标题",
      "family": "Source Han Sans CN",
      "weight": 700,
      "size_px": [
        137,
        117
      ],
      "note": "已安装候选中采用粗黑体近似；原图标题有定制字形与不规则笔画，此处不宣称同款字体。"
    },
    {
      "role": "副标题及正文",
      "family": "Source Han Sans SC",
      "weight": 400,
      "size_px": [
        35,
        20,
        19
      ],
      "note": "使用显式换行与分段DOM保持内容可编辑。"
    },
    {
      "role": "称谓、栏目标签及提示标题",
      "family": "Source Han Sans CN",
      "weight": 700,
      "size_px": [
        21,
        20
      ]
    },
    {
      "role": "品牌占位文字及拼音",
      "family": "Arial",
      "weight": 400,
      "size_px": [
        27,
        31
      ],
      "note": "拼音的手写感仅近似。"
    },
    {
      "role": "装饰引号",
      "family": "Songti SC",
      "weight": 700,
      "size_px": 77,
      "note": "旋转字体引号近似原图手绘笔触。"
    }
  ],
  "texture": "默认使用暖白纯色纸面、淡黄色块与CSS异形边缘，属于普通CSS纸感近似，不包含真实扫描纸纹；原图整体较平滑，不额外添加明显噪点。",
  "asset_strategy": "所有复杂角色、星星、叶片及真实logo使用独立本地img槽，默认无外网请求。assets中的crop为原图局部验证框，不含旁边正文。插画须从相应框提取后去除背景、黄底和边框残片，导出保持原框尺寸及透明留白的PNG/WebP，避免矩形裁图压住CSS容器。blue_book框内有少量副标题纸片和黑色装饰短线，不含副标题正文；只保留书本及其自身装饰线。orange_mascot保留角色、喇叭及声波，清除原纸张边框。若生产需要真实纸纹，从原图[260,8,240,72]无字奶油背景和[251,1004,80,99]无字纸面分别采样，去除光照渐变并进行无缝纹理合成，生成独立透明低对比纹理本地资源；不得直接将含文案的整张图用作背景。",
  "limits": [
    "仅重建当前图2，不混用其他图的蓝纸、故障字、爆炸标题或独立银色喇叭。",
    "HTML文案按参考转录，20xx、YOUR LOGO、稿定学校学生发展中心及会议安排均为演示内容；生产必须绑定已确认学校、日期、星期、时间、地点及议程，不得将占位内容当作事实。",
    "参考副标题为第二学期，正文称学期初，落款为20xx年12月15日；保留参考措辞，但生产需核实通知日期与会议日期的实际对应关系。",
    "未辨明或未出现的内容不补写；本图没有二维码，不新增二维码槽。",
    "CSS黄色异形纸、背景色块、手绘引号、黄线及标题字形是可编辑近似，不是原始矢量路径或定制字体的精确复刻。",
    "字体使用指定已安装字体，无远程字体；不同平台字形度量可能略变，交付前须在658×1170实尺寸检查议程末行和会议时间行。",
    "正文使用足够高度的可见内容区，未设置文本裁切；若生产文案增长，应调整字号、行距或结构并重新校验，不能隐藏溢出文字。",
    "素材透明化必须保留抗锯齿边缘；裁切框仅用于定位验证，不应把框内背景直接当成插画的一部分。"
  ]
}
```

### CSS 与可编辑文字骨架

```css
.notice-2{position:relative;width:658px;height:1170px;isolation:isolate;overflow:hidden;background:#fffaf0;color:#090909;font-family:'Source Han Sans SC',Arial,sans-serif;font-weight:400}.notice-2 *{box-sizing:border-box}.notice-2 .wash{position:absolute;z-index:0;background:#fff29a}.notice-2 .wash-left{left:-105px;top:593px;width:278px;height:383px;border-radius:45% 56% 46% 40%;transform:rotate(-13deg)}.notice-2 .wash-right{left:451px;top:322px;width:301px;height:264px;border-radius:61% 26% 42% 44%;transform:rotate(-25deg)}.notice-2 .wash-bottom{left:387px;top:932px;width:345px;height:334px;border-radius:53% 38% 0 0;transform:rotate(8deg)}.notice-2 .brand{position:absolute;left:29px;top:22px;display:flex;align-items:center;gap:16px;z-index:3}.notice-2 .brand img{display:block;width:60px;height:61px}.notice-2 .brand-label{font-family:Arial,sans-serif;font-size:27px;color:#dc381c;white-space:nowrap}.notice-2 .title{position:absolute;left:83px;top:99px;width:503px;height:160px;margin:0;z-index:2;font-family:'Source Han Sans CN',sans-serif;font-weight:700;white-space:nowrap;letter-spacing:-8px}.notice-2 .title-red{position:absolute;left:0;top:-5px;color:#ff3b10;font-size:137px;line-height:1.12;transform:rotate(-5deg)}.notice-2 .title-black{position:absolute;left:247px;top:25px;font-size:117px;line-height:1;transform:rotate(-4deg);letter-spacing:-9px}.notice-2 .pinyin{position:absolute;left:362px;top:94px;z-index:3;font-family:Arial,sans-serif;font-size:31px;letter-spacing:1px;transform:rotate(1deg)}.notice-2 .quote{position:absolute;color:#eca50b;font-family:'Songti SC',serif;font-size:77px;font-weight:700;line-height:1;z-index:2}.notice-2 .quote-left{left:31px;top:107px;transform:rotate(-9deg)}.notice-2 .quote-right{left:591px;top:177px;transform:rotate(9deg)}.notice-2 .underline{position:absolute;left:302px;top:237px;width:270px;height:20px;z-index:2;background:#f3d42a;clip-path:polygon(0 76%,48% 0,53% 14%,54% 45%,77% 11%,100% 4%,100% 28%,75% 37%,51% 75%,51% 32%,1% 100%)}.notice-2 .subtitle-paper{position:absolute;left:103px;top:264px;width:453px;height:141px;z-index:2;background:#ffda22;clip-path:polygon(0 34%,3% 15%,6% 6%,22% 1%,37% 4%,68% 0,82% 4%,93% 2%,98% 7%,100% 19%,99% 43%,96% 54%,84% 56%,78% 80%,68% 87%,61% 100%,59% 96%,57% 81%,39% 78%,21% 76%,13% 66%,5% 58%,1% 47%)}.notice-2 .subtitle{position:absolute;left:128px;top:283px;width:402px;margin:0;z-index:3;text-align:center;font-size:35px;line-height:1.2;letter-spacing:0;font-weight:400}.notice-2 .paper{position:absolute;left:44px;top:426px;width:570px;height:697px;border:5px solid #f7af2b;border-radius:30px;background:#fffef9;z-index:1}.notice-2 .binding{position:absolute;top:410px;width:10px;height:39px;border-radius:2px;background:#fa9d17;z-index:5}.notice-2 .b1{left:105px}.notice-2 .b2{left:143px}.notice-2 .b3{left:180px}.notice-2 .b4{left:472px}.notice-2 .b5{left:509px}.notice-2 .b6{left:547px}.notice-2 .copy{position:absolute;left:101px;top:470px;width:464px;min-height:610px;z-index:3;font-size:20px;line-height:25px;letter-spacing:0}.notice-2 .copy p{margin:0}.notice-2 .copy strong{font-family:'Source Han Sans CN',sans-serif;font-weight:700}.notice-2 .salutation{font-size:21px;line-height:28px}.notice-2 .intro{margin-top:21px!important;text-indent:2.2em}.notice-2 .details{margin-top:10px}.notice-2 .detail-row{display:flex;align-items:baseline;gap:12px;min-height:35px;white-space:nowrap}.notice-2 .label{position:relative;display:inline-block;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:21px;line-height:29px;z-index:0}.notice-2 .label:before{content:'';position:absolute;left:-7px;right:-7px;bottom:2px;height:12px;z-index:-1;border-radius:9px;background:#f6d537;transform:rotate(-1deg)}.notice-2 .agenda-title{margin-top:0!important}.notice-2 .agenda{list-style:none;padding:0;margin:7px 0 0;font-size:19px;line-height:32px;white-space:nowrap}.notice-2 .agenda li{display:flex;align-items:baseline;gap:11px}.notice-2 .check{display:inline-block;position:relative;flex:0 0 17px;width:17px;height:15px;border:1px solid #8e8d7b;top:1px}.notice-2 .check:after{content:'';position:absolute;left:2px;top:-4px;width:16px;height:9px;border-left:3px solid #ed8621;border-bottom:3px solid #ed8621;transform:rotate(-43deg)}.notice-2 .tips{margin-top:20px;line-height:25px}.notice-2 .closing{margin-top:22px!important;text-indent:2.2em;line-height:25px}.notice-2 .signature{margin-top:23px!important;text-align:right;padding-right:14px;line-height:25px}.notice-2 .asset{position:absolute;display:block;object-fit:contain;z-index:4}.notice-2 .leaf{left:523px;top:57px;width:77px;height:68px}.notice-2 .star-top{left:44px;top:243px;width:49px;height:50px}.notice-2 .book-blue{left:64px;top:328px;width:139px;height:84px}.notice-2 .grass-right{left:540px;top:326px;width:89px;height:76px}.notice-2 .grass-left{left:18px;top:649px;width:61px;height:52px}.notice-2 .star-paper{left:522px;top:682px;width:51px;height:51px}.notice-2 .book-red{left:562px;top:849px;width:82px;height:89px}.notice-2 .mascot{left:18px;top:998px;width:222px;height:172px;z-index:6}
```

```html
<div class="notice-2"><div class="wash wash-left" aria-hidden="true"></div><div class="wash wash-right" aria-hidden="true"></div><div class="wash wash-bottom" aria-hidden="true"></div><div class="brand"><img data-asset-slot="brand_logo" src="{{brand_logo}}" alt="稿定标志"><span class="brand-label">YOUR LOGO</span></div><img class="asset leaf" data-asset-slot="orange_leaf" src="{{orange_leaf}}" alt=""><span class="quote quote-left" aria-hidden="true">“</span><h1 class="title"><span class="title-red">重要</span><span class="title-black">通知</span></h1><span class="pinyin" aria-hidden="true">tong&nbsp;&nbsp; zhi</span><span class="quote quote-right" aria-hidden="true">”</span><div class="underline" aria-hidden="true"></div><img class="asset star-top" data-asset-slot="yellow_star_top" src="{{yellow_star_top}}" alt=""><div class="subtitle-paper" aria-hidden="true"></div><h2 class="subtitle">关于召开本学年第二学期<br>家长会的通知</h2><img class="asset book-blue" data-asset-slot="blue_book" src="{{blue_book}}" alt="蓝色书本插画"><img class="asset grass-right" data-asset-slot="green_character" src="{{green_character}}" alt="绿色插画"><div class="paper" aria-hidden="true"></div><i class="binding b1" aria-hidden="true"></i><i class="binding b2" aria-hidden="true"></i><i class="binding b3" aria-hidden="true"></i><i class="binding b4" aria-hidden="true"></i><i class="binding b5" aria-hidden="true"></i><i class="binding b6" aria-hidden="true"></i><section class="copy" aria-label="家长会通知正文"><p class="salutation"><strong>尊敬的各位家长：</strong></p><p class="intro">您好！为了加强家校沟通，共同促进学生的健康成长，我校定于近期召开学期初家长会。具体安排如下：</p><div class="details"><div class="detail-row"><span class="label">会议时间</span><span>20xx年2月21日(星期五)晚上18：30</span></div><div class="detail-row"><span class="label">会议地点</span><span>各班教室</span></div><p class="agenda-title"><span class="label">会议议程</span></p><ul class="agenda"><li><span class="check" aria-hidden="true"></span><span>18:30-19:00 校长讲话（校园广播）</span></li><li><span class="check" aria-hidden="true"></span><span>19:00-19:40 各科任老师介绍学期教学计划</span></li><li><span class="check" aria-hidden="true"></span><span>19:40-20:30 班主任介绍班级工作并与家长交流</span></li></ul></div><div class="tips"><p><strong>温馨提示：</strong></p><p>请家长提前安排时间，准时参会；<br>因校园停车位有限，建议您选择绿色出行；<br>会议期间请将手机调至静音模式。</p></div><p class="closing">期待您的莅临，让我们携手共育，为孩子的成长保驾护航！</p><p class="signature">稿定学校学生发展中心<br>20xx年12月15日</p></section><img class="asset grass-left" data-asset-slot="green_sprout" src="{{green_sprout}}" alt=""><img class="asset star-paper" data-asset-slot="yellow_star_paper" src="{{yellow_star_paper}}" alt=""><img class="asset book-red" data-asset-slot="red_book" src="{{red_book}}" alt="红色书本插画"><img class="asset mascot" data-asset-slot="orange_mascot" src="{{orange_mascot}}" alt="举着喇叭的橙色角色插画"></div>
```

### 素材绑定与验证边界

- `brand_logo`：左上红色圆形稿定真实logo；独立提取，不包含右侧YOUR LOGO文字。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `orange_leaf`：标题右上橙色叶片，透明去底保留不规则叶缘。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `yellow_star_top`：主标题左下黄色手绘星形，独立透明素材。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `blue_book`：副标题左下蓝色拟人书本及自身装饰；不包含邻近副标题文字。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `green_character`：正文容器右上带眼睛绿色角色，去除淡黄色背景。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `green_sprout`：正文纸张左侧绿色芽形插画，去除背后纸框残片。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `yellow_star_paper`：正文右侧留白区黄色星星，框内不含议程文字。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `red_book`：正文纸张右侧红色拟人书本，去除纸面、边框及淡黄背景。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `orange_mascot`：左下橙色举喇叭角色及声波，裁至原图底边；不包含右侧落款或上方正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。

参考正文、品牌、日期和二维码仅作内部排版样本，不是已确认业务事实。正式生成替换为确认内容；图片槽不得直接引用参考整图或演示裁片。复杂纹理未生成时只能标记近似/待补；页面与文字层不可整体降低透明度。长文先调整分组、容器容量或拆页，不能隐藏溢出；更换标题、字体、素材、尺寸必须重查正文和图片安全区。字体绑定真实文件及字重，核验逐字覆盖；胡敬礼禁用，得意黑不默认回退。正式交付按主Skill路由将样式绑定到图层/行内CSS，示例style规则本身不替代交付协议。


<a id="combination.notice-lime-letter"></a>

**原子布局对应**：[notice-sheet-stack](../layouts/notice-and-invitation.md#layout.title-letter-stack)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。

## 荧光信纸公告

**设计选型**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

**产物标签**：公告通知；竖版单屏。适合内容单张发布；不能直接当多章节长图或商品连续页面模板。

**组合状态**：已完成静态结构检查；未做完整视觉渲染验收。

**可复用原子**：[layout.reading-column](../layouts/airy-and-spacious.md#layout.reading-column)、[surface.neon-edge](../surfaces/diffuse-light.md#surface.neon-edge)、[surface.screen-grain](../surfaces/paper-and-print.md#surface.screen-grain)。以下CSS为这些机制的独立、作用域隔离示例，不要求重复叠加原子默认样式；沿用本组合的色值、尺度和作用对象。

### 布局、字体与素材关系

```json
{
  "artifact_tags": [
    "图3",
    "固定尺寸公告海报",
    "荧光绿故障标题",
    "深色渐变背景",
    "灰色信纸",
    "双语致歉信",
    "可编辑DOM"
  ],
  "dimensions": {
    "width": 658,
    "height": 1266,
    "unit": "px",
    "root": ".notice-3",
    "responsive": false
  },
  "layout": {
    "top_logo": [
      258,
      48,
      152,
      76
    ],
    "editable_glitch_heading": [
      43,
      177,
      573,
      178
    ],
    "transparent_title_panel": [
      47,
      326,
      564,
      136
    ],
    "white_slogan_strip": [
      47,
      465,
      564,
      18
    ],
    "gray_letter": [
      47,
      499,
      564,
      656
    ],
    "chinese_copy": [
      109,
      579,
      456,
      312
    ],
    "english_copy": [
      109,
      918,
      456,
      149
    ],
    "letter_brand_art": [
      213,
      1071,
      232,
      53
    ],
    "footer": [
      43,
      1200,
      572,
      38
    ]
  },
  "palette": {
    "background_top": "#11100e",
    "background_mid": "#648b29",
    "background_bottom": "#aafa26",
    "glitch_title": "#eaffb3",
    "fluorescent_accent": "#b0ff36",
    "letter": "#e3e3e3",
    "body_text": "#080808",
    "panel_border": "#b7bf9d",
    "footer_text": "#ffffff"
  },
  "relationships": [
    {
      "elements": "背景与整体容器",
      "description": "深黑至荧光绿渐变铺满658×1266根画布；细横线纹理叠在渐变上，位于所有文字和图片下方。"
    },
    {
      "elements": "顶部logo与根容器",
      "description": "真实logo独立图片居中放置，裁切仅覆盖标志及其下方英文品牌行，不包含故障标题。"
    },
    {
      "elements": "故障标题与透明标题框",
      "description": "两行可编辑英文位于顶部logo下方；NOTICE下缘被326px起始的半透明标题框轻度覆盖，重现参考图的层叠，而非将标题烘焙成图片。"
    },
    {
      "elements": "文字与标题容器",
      "description": "标题框内依次居中排品牌行、英文致歉标题和荧光绿下三角；白色细标语条与框相隔3px。"
    },
    {
      "elements": "灰信纸与背景",
      "description": "灰信纸位于白条下方16px，左右与标题框对齐，底部柔和黑影让纸张浮于绿色背景上。"
    },
    {
      "elements": "正文与灰信纸",
      "description": "中文标题居中，中文正文和英文正文共用109px全局左边界；两段签名右对齐至565px，正文容器不使用overflow:hidden。"
    },
    {
      "elements": "底部品牌素材与正文",
      "description": "信纸内书法品牌图独立裁切，置于英文签名下方；不将相邻英文正文或签名带入图片，灰色裁切底与信纸底色衔接。"
    },
    {
      "elements": "页脚与信纸",
      "description": "联系方式直接置于根背景上，距信纸底边45px；右侧品牌及口号与左侧地址分栏，避免叠字。"
    }
  ],
  "safe_areas": [
    {
      "scope": "根画布",
      "description": "主要信息保持左右43px以上留白；页脚下方至少28px留白。故障装饰横线允许触及画布左右边缘。"
    },
    {
      "scope": "顶部logo",
      "description": "图片上缘距画布48px；logo底部至主标题约53px，不允许正文侵入裁切范围。"
    },
    {
      "scope": "透明标题框",
      "description": "品牌行上方19px；英文标题保持左右约30px安全距离；三角下方约20px。"
    },
    {
      "scope": "灰信纸",
      "description": "正文左内距61px、右内距47px；中文标题距纸顶24px；中文段落与英文段落之间预留约27px。"
    },
    {
      "scope": "英文正文及品牌图",
      "description": "英文区高度149px，采用7.3px字号和17.2px行距；签名下方与品牌图至少留约4px，品牌图底部距纸底31px。"
    },
    {
      "scope": "页脚",
      "description": "左侧地址控制于约420px宽度，右侧口号使用独立定位，生产地址变长须重新排版，不可裁切。"
    }
  ],
  "fonts": [
    {
      "usage": "IMPORTANT / NOTICE",
      "family": "Arial",
      "weight": 700,
      "description": "使用Arial粗体加斜体、负字距及切片错位近似宽厚故障字；参考为经过特殊处理的字形，不宣称与原定制字体相同。"
    },
    {
      "usage": "LETTER OF APOLOGY",
      "family": "Bodoni 72",
      "weight": 700,
      "description": "候选字体中以Bodoni 72粗体近似参考衬线大标题，实际字宽及衬线形态仍有差异。"
    },
    {
      "usage": "中文正文",
      "family": "Source Han Sans SC",
      "weight": 400,
      "description": "14px正文，26.5px行距。"
    },
    {
      "usage": "中文标题及强调句",
      "family": "Source Han Sans CN",
      "weight": 700,
      "description": "荧光填色配黑色细描边。"
    },
    {
      "usage": "品牌文字、英文正文、页脚",
      "family": "Arial",
      "weight": 400,
      "description": "英文正文保留参考小字号；建议提供独立可访问文本版本。"
    }
  ],
  "texture": {
    "implementation": "使用低透明度repeating-linear-gradient模拟背景细横线和纸面微纹理；故障标题以文字副本clip-path切片、错位、发光及横向扫描线近似。",
    "approximation_notice": "CSS纸纹及故障噪点均为近似，不是真实纸张扫描，也不等同原图随机像素故障效果。",
    "real_texture_strategy": "如需真实纸纹，另行本地扫描无字中性灰纸，600dpi采集后去除光照渐变、校正中性灰并制作256×256无缝透明亮度纹理；作为本地素材低透明度平铺，仅作用于信纸。不得从含字区域提取，也不得使用整张海报截图。默认版本不依赖额外纹理文件或外网。"
  },
  "asset_strategy": {
    "mode": "仅真实logo及书法品牌装饰使用局部原图裁切；其余为可编辑DOM与CSS。",
    "source_coordinate_system": "原图658×1266，左上角为[0,0]，crop格式[x,y,w,h]。",
    "slots": {
      "top_logo": "保留实际品牌标识；建议对深色底做透明蒙版以避免裁切矩形边界。",
      "letter_brand_art": "保留复杂书法字及下方极小品牌微字；微字不够清晰，不另行猜写。可保留匹配灰底或仅提取彩色笔画透明层。"
    },
    "offline": true,
    "editable_text": "主标题、中文标题、全部正文、提示句、签名及页脚均为DOM；图片内真实品牌书法不作伪字体重绘。"
  },
  "limits": [
    "原图故障标题包含不规则颗粒、断裂边缘和复杂辉光，当前使用可编辑字形近似，无法保证像素级相同。",
    "英文正文极小，按可辨识内容转录；其中品牌数字以可读的LINGDU2保留，生产前应由品牌方校对原始文字。",
    "底部书法素材附带的极小微字不清晰，仅随原始局部素材保留，不虚构其内容。",
    "电话、地址、活动时间表达、爆满情况和致歉承诺均为参考图演示信息，生产必须绑定并确认真实事实；不可直接视为已核实公告。",
    "固定信纸可排下当前全文且不裁切文字；替换为更长正文时必须校验换行、调整字号行距或重新布局，不能以overflow:hidden隐藏内容。",
    "字体仅使用指定已安装候选，不使用胡敬礼或得意黑；不同系统字体渲染会产生少量行宽与描边差异。",
    "标题故障层使用CSS mask-image及clip-path；不支持相关特性的渲染器会退化为普通发光文字。"
  ]
}
```

### CSS 与可编辑文字骨架

```css
.notice-3{position:relative;isolation:isolate;width:658px;height:1266px;box-sizing:border-box;background:linear-gradient(180deg,#11100e 0%,#14170f 14%,#344422 34%,#648b29 57%,#a5ed26 89%,#aafa26 100%);color:#080808;font-family:'Arial','Source Han Sans SC',sans-serif;font-weight:400}.notice-3 *{box-sizing:border-box}.notice-3 .paper-grain{position:absolute;inset:0;z-index:0;pointer-events:none;opacity:.11;background-image:repeating-linear-gradient(0deg,rgba(255,255,255,.09) 0,rgba(255,255,255,.09) 1px,transparent 1px,transparent 3px)}.notice-3 .brand{position:absolute;z-index:1;left:258px;top:48px;width:152px;height:76px;object-fit:contain}.notice-3 .hero{position:absolute;z-index:1;left:43px;top:177px;width:573px;text-align:center;color:#eaffb3;font-family:'Arial',sans-serif;font-weight:700;font-style:italic;letter-spacing:-6px;line-height:.94;text-shadow:0 0 3px #fff,0 0 9px #eaffbb,0 0 20px #aaff39,0 0 32px #a2f034}.notice-3 .hero-line{position:relative;display:block;width:100%;font-size:84px;white-space:nowrap;transform:scaleX(1.04)}.notice-3 .hero-line:last-child{margin-top:11px;font-size:89px;letter-spacing:-5px}.notice-3 .hero-line:before,.notice-3 .hero-line:after{content:attr(data-text);position:absolute;inset:0;pointer-events:none}.notice-3 .hero-line:before{color:#faffdf;transform:translate(5px,-1px);clip-path:polygon(0 9%,100% 9%,100% 15%,0 15%,0 32%,100% 32%,100% 36%,0 36%,0 66%,100% 66%,100% 72%,0 72%,0 89%,100% 89%,100% 93%,0 93%)}.notice-3 .hero-line:after{color:#b6fb69;transform:translate(-7px,2px);clip-path:polygon(0 20%,100% 20%,100% 23%,0 23%,0 44%,100% 44%,100% 49%,0 49%,0 77%,100% 77%,100% 80%,0 80%)}.notice-3 .interference{position:absolute;z-index:2;left:0;top:185px;width:658px;height:156px;pointer-events:none;opacity:.42;background:repeating-linear-gradient(0deg,transparent 0,transparent 3px,rgba(205,255,169,.5) 3px,rgba(205,255,169,.5) 4px);mask-image:linear-gradient(90deg,transparent,#000 10%,#000 90%,transparent)}.notice-3 .title-panel{position:absolute;z-index:3;left:47px;top:326px;width:564px;height:136px;border:1px solid #b7bf9d;border-radius:5px;background:rgba(124,143,80,.2);box-shadow:inset 0 0 0 2px rgba(238,242,218,.12);text-align:center;color:#fff}.notice-3 .panel-brand{margin:19px 0 3px;font-size:17px;line-height:22px}.notice-3 .apology-title{margin:0;font-family:'Bodoni 72','Songti SC',serif;font-weight:700;font-size:43px;line-height:53px;letter-spacing:1px;white-space:nowrap}.notice-3 .down-arrow{display:block;margin:7px auto 0;width:0;height:0;border-left:9px solid transparent;border-right:9px solid transparent;border-top:12px solid #aeff35}.notice-3 .slogan-strip{position:absolute;z-index:3;left:47px;top:465px;width:564px;height:18px;border:1px solid #829763;border-radius:5px;background:#fff;text-align:center;font-size:10px;line-height:16px;letter-spacing:-.3px}.notice-3 .letter{position:absolute;z-index:2;left:47px;top:499px;width:564px;height:656px;background:#e3e3e3;border:1px solid #c6cbbf;box-shadow:0 19px 18px -13px rgba(18,31,4,.88)}.notice-3 .letter:before{content:'';position:absolute;inset:0;pointer-events:none;opacity:.08;background:repeating-linear-gradient(0deg,rgba(255,255,255,.25) 0,rgba(255,255,255,.25) 1px,transparent 1px,transparent 4px)}.notice-3 .letter-heading{position:absolute;left:30px;right:30px;top:24px;margin:0;text-align:center;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:29px;line-height:39px;color:#b0ff36;-webkit-text-stroke:1px #0b1700;text-shadow:1px 1px 0 #0b1700}.notice-3 .cn-copy{position:absolute;left:61px;top:80px;width:456px;font-size:14px;line-height:26.5px;letter-spacing:-.35px}.notice-3 .cn-copy p{margin:0}.notice-3 .cn-copy .salutation{font-weight:700;margin-bottom:9px}.notice-3 .cn-copy .indent{text-indent:2em}.notice-3 .cn-copy .highlight{margin:9px 0 17px;text-align:center;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:17px;line-height:26px;letter-spacing:0;color:#b5ff47;-webkit-text-stroke:.65px #132300;text-shadow:1px 1px 0 #132300}.notice-3 .cn-copy .signature{text-align:right;line-height:21px;margin-top:-1px}.notice-3 .en-copy{position:absolute;left:61px;top:419px;width:456px;font-family:'Arial',sans-serif;font-size:7.3px;line-height:17.2px;letter-spacing:-.12px}.notice-3 .en-copy p{margin:0}.notice-3 .en-copy .en-salutation{margin-bottom:2px}.notice-3 .en-copy .en-signature{text-align:right;font-size:7.2px;line-height:14px}.notice-3 .letter-brand{position:absolute;left:166px;top:572px;width:232px;height:53px;object-fit:contain}.notice-3 .footer{position:absolute;z-index:2;left:43px;top:1200px;width:572px;color:#fff}.notice-3 .contact{margin:0;font-size:12px;line-height:19px;letter-spacing:-.45px}.notice-3 .contact .address{font-family:'Arial','Source Han Sans SC',sans-serif;font-size:10.5px}.notice-3 .footer-brand{position:absolute;right:0;top:2px;font-size:10px;line-height:15px;font-style:italic;letter-spacing:-.4px}.notice-3 .footer-slogan{position:absolute;right:0;top:22px;font-size:7px;line-height:10px;white-space:nowrap}
```

```html
<div class="notice-3"><div class="paper-grain" aria-hidden="true"></div><img class="brand" data-asset-slot="top_logo" src="{{top_logo}}" alt="LING DU | LIVE HOUSE 2.0"><header class="hero" aria-label="IMPORTANT NOTICE"><span class="hero-line" data-text="IMPORTANT">IMPORTANT</span><span class="hero-line" data-text="NOTICE">NOTICE</span></header><div class="interference" aria-hidden="true"></div><section class="title-panel"><p class="panel-brand">LINGDU²LIVEHOUSE+</p><h1 class="apology-title">LETTER OF APOLOGY</h1><span class="down-arrow" aria-hidden="true"></span></section><div class="slogan-strip">ZERO DEGREE ZERO DEGREE TO GET RICH AND GET RICH</div><main class="letter"><h2 class="letter-heading">致歉信</h2><div class="cn-copy"><p class="salutation">尊敬的LINGDU²LIVE HOUSE+的玩家朋友们:</p><p class="indent">您好!昨天是LINGDU²LIVEHOUSE+的试音派对，也是零度LIVEHOUSE再次新生的时刻，备受众多玩家的关注和支持，再次感谢昨晚每位莅临体验玩家。</p><p class="indent">由于到场的玩家人数众多，场内持续爆满，还是导致许多玩家未能被及时安排，影响到您的体验，在此我们温馨提醒：</p><p class="highlight">提前预定少烦恼&nbsp; 早点到场位置好</p><p class="indent">再次感谢您对LINGDU²LIVEHOUSE+的支持,我们将尽力完善每一个细节，打造最佳氛围的音乐现场。</p><p class="signature">此致<br>LINGDU²LIVEHOUSE+</p></div><div class="en-copy" lang="en"><p class="en-salutation">DEAR LINGDU2LIVE HOUSE+ PLAYERS,</p><p>HELLO! YESTERDAY WAS THE AUDITION CEREMONY OF LINGDU2LIVEHOUSE+, AND IT WAS ALSO THE MOMENT WHEN THE LINGDU2LIVEHOUSE+ WAS REBORN AGAIN, WHICH ATTRACTED THE ATTENTION AND SUPPORT OF MANY PLAYERS.</p><p>DUE TO THE LARGE NUMBER OF PLAYERS PRESENT, THE VENUE CONTINUES TO BE FULL, OR MANY PLAYERS ARE NOT SCHEDULED IN TIME, AFFECTING YOUR EXPERIENCE, WE WOULD LIKE TO REMIND YOU:</p><p>THANK YOU AGAIN FOR YOUR SUPPORT OF LINGDU2LIVEHOUSE+, WE WILL TRY OUR BEST TO PERFECT EVERY DETAIL TO CREATE THE BEST ATMOSPHERE FOR THE MUSIC SCENE.</p><p class="en-signature">SINCERELY<br>LINGDU²LIVEHOUSE+</p></div><img class="letter-brand" data-asset-slot="letter_brand_art" src="{{letter_brand_art}}" alt="零度零度 发财暴富"></main><footer class="footer"><p class="contact">VIP Line / 0527-8898-9898<br><span class="address">Address / 江苏省宿迁市宿豫区中运河非粮库文化创意产业园内 - 零度LIVEHOUSE</span></p><span class="footer-brand">Lingdu Livehouse 2.0</span><span class="footer-slogan">Zero degree zero degree to get rich and get rich</span></footer></div>
```

### 素材绑定与验证边界

- `top_logo`：顶部荧光绿真实标识及LING DU | LIVE HOUSE 2.0品牌行，不含下方主标题。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `letter_brand_art`：灰信纸底部零度零度、发财暴富书法品牌组合与附属微字，不含上方英文正文和右侧签名。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。

参考正文、品牌、日期和二维码仅作内部排版样本，不是已确认业务事实。正式生成替换为确认内容；图片槽不得直接引用参考整图或演示裁片。复杂纹理未生成时只能标记近似/待补；页面与文字层不可整体降低透明度。长文先调整分组、容器容量或拆页，不能隐藏溢出；更换标题、字体、素材、尺寸必须重查正文和图片安全区。字体绑定真实文件及字重，核验逐字覆盖；胡敬礼禁用，得意黑不默认回退。正式交付按主Skill路由将样式绑定到图层/行内CSS，示例style规则本身不替代交付协议。


<a id="combination.notice-pop-promotion"></a>

**原子布局对应**：[notice-bound-letter](../layouts/notice-and-invitation.md#layout.bound-paper-stack)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。

## 波普晋升喜报

**设计选型**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

**产物标签**：公告通知；竖版单屏；内部喜报。适合内容单张发布；不能直接当多章节长图或商品连续页面模板。

**组合状态**：追加抽样完成完整渲染与本地复查，可用于内部组合布局验证，正文无漏句。标题、正文行宽及飘带已校正；素材仍为参考局部。

**可复用原子**：[layout.section-masthead](../layouts/layout-and-type.md#layout.section-masthead)、[shape.badge](../shapes/capsules-and-badges.md#shape.badge)、[surface.dot-pattern](../surfaces/paper-and-print.md#surface.dot-pattern)。以下CSS为这些机制的独立、作用域隔离示例，不要求重复叠加原子默认样式；沿用本组合的色值、尺度和作用对象。

### 布局、字体与素材关系

```json
{
  "artifact_tags": [
    "图4",
    "固定尺寸公告海报",
    "白色爆炸形标题底",
    "橙色装订本",
    "晋升成功",
    "可编辑DOM",
    "局部插画素材"
  ],
  "dimensions": {
    "width": 658,
    "height": 1270,
    "unit": "px",
    "root": ".notice-4",
    "responsive": false
  },
  "layout": {
    "brand": [
      263,
      22,
      137,
      40
    ],
    "title_backplate": [
      24,
      78,
      622,
      361
    ],
    "title": [
      61,
      140,
      537,
      235
    ],
    "period_label": [
      162,
      375,
      355,
      43
    ],
    "notebook": [
      24,
      470,
      610,
      596
    ],
    "white_sheet": [
      24,
      629,
      610,
      420
    ],
    "body_text": [
      59,
      699,
      540,
      319
    ],
    "footer": [
      24,
      1107,
      610,
      117
    ],
    "stacking": "黄色背景与外围色带 → 白色爆炸底与装饰插画 → 黑色标题及日期条 → 橙色本体、装订环及白纸 → 台历手势 → 页脚入口。"
  },
  "palette": {
    "background": "#FFE600",
    "orange_cover": "#FFAE00",
    "orange_label": "#FF8500",
    "orange_text": "#FF8900",
    "paper": "#FFFFFF",
    "text": "#080808",
    "pink": "#FF60C6",
    "purple": "#914AF4",
    "binding": "#E9E8DC"
  },
  "relationships": [
    {
      "type": "背景与容器",
      "detail": "658×1270黄色画布承载顶部白色爆炸底和下方橙色装订本；本体左右各留24px，页脚沿用相同左边界。外围色带仅在独立装饰层裁切，不裁正文。"
    },
    {
      "type": "背景与容器",
      "detail": "白纸从装订本顶部向下159px开始，以左上96px大圆角形成翻页式过渡，底部两道暖色阴影表现叠纸。"
    },
    {
      "type": "素材与容器",
      "detail": "品牌logo独立置于画布顶部中央；笑脸位于爆炸底左上角，奖杯位于右上角，均在标题下层。点赞手势位于画布左侧，跨越日期条下方与装订本起始边缘。"
    },
    {
      "type": "素材与容器",
      "detail": "台历手势相对装订本定位于[405,15]，向右超出本体16px，向下覆盖白纸顶端14px；保留这一越界关系但不覆盖正文。小清单位于日期条右侧。"
    },
    {
      "type": "文字与素材/容器",
      "detail": "两行标题使用独立DOM，整体逆时针旋转4度叠在白爆炸底上；奖杯置于标题下层，避免图片中的透明外框压住标题。日期文字随橙色胶囊逆时针旋转5度。"
    },
    {
      "type": "文字与素材/容器",
      "detail": "正文相对白纸左右各35px、上70px排版，称谓单独一行，正文26px/53px，两段各缩进两字；第一段约三行、第二段约两行，完整结束于白纸底边之前。"
    },
    {
      "type": "文字与素材/容器",
      "detail": "底部左侧评审建议说明与右侧获取链接为两个独立胶囊，间距22px，文字居中；橙色网点底只用于本体和右侧链接。"
    }
  ],
  "safe_areas": [
    {
      "scope": "背景与主容器",
      "area": [
        24,
        22,
        610,
        1202
      ],
      "rule": "主内容不超出左右24px边距；插画和外围色带允许有意越界，正文不允许越界。"
    },
    {
      "scope": "品牌",
      "area": [
        253,
        12,
        157,
        60
      ],
      "rule": "logo外保留约10px净空，禁止标题和装饰穿入。"
    },
    {
      "scope": "标题",
      "area": [
        70,
        139,
        521,
        228
      ],
      "rule": "标题字形尽量留在白底内；字体替换后检查旋转外接框与奖杯、左侧笑脸的重叠。"
    },
    {
      "scope": "素材与白纸",
      "area": [
        429,
        485,
        221,
        158
      ],
      "rule": "台历手势止于y=643，正文始于y=699，二者保留至少56px纵向距离。"
    },
    {
      "scope": "正文",
      "area": [
        59,
        699,
        540,
        319
      ],
      "rule": "称谓、姓名及两段正文共用此区域；当前完整文案约需要319px高度，白纸底部仍有约31px内边距。不设置overflow:hidden或行数截断。"
    },
    {
      "scope": "页脚",
      "area": [
        24,
        1107,
        610,
        117
      ],
      "rule": "两胶囊之间22px净空，底部距画布46px；链接文字与边框至少保留约17px水平空隙。"
    }
  ],
  "fonts": [
    {
      "usage": "主标题",
      "family": "Source Han Sans CN",
      "weight": 700,
      "sizes_px": [
        91,
        137
      ],
      "note": "使用已安装候选中较贴近的粗黑无衬线字体，并以紧字距、轻微横向缩放和旋转近似原图张力；原图标题具有更厚重的定制字形，不声称完全相同。"
    },
    {
      "usage": "中文正文与日期",
      "family": "Source Han Sans SC",
      "weight": 400,
      "sizes_px": [
        26,
        31
      ],
      "note": "正文保持自然字形与53px行高，日期通过紧字距适配胶囊宽度。"
    },
    {
      "usage": "徽章与底部按钮",
      "family": "Source Han Sans CN",
      "weight": 700,
      "sizes_px": [
        13,
        26,
        38
      ]
    },
    {
      "usage": "Dear称谓",
      "family": "Arial",
      "weight": 400,
      "sizes_px": [
        36
      ]
    }
  ],
  "texture": {
    "css_approximation": "橙色装订本与右侧按钮使用10px周期、半径1.7px的半透明圆点模拟印刷网点；白纸使用纯白及暖色叠纸阴影。此为普通CSS近似，不是真实纸纹复原。",
    "real_texture_generation_strategy": "若需真实质感，从原图橙色封面无字、无环、无插画区域[308,535,100,70]提取纹理参考，去除低频明暗后做无缝拼接，生成本地可平铺PNG；白纸可从[310,654,90,35]采样纸面颜色与噪声统计，再生成低对比度纸纤维纹理。两者单独作为可选背景资源，不含文字、不烘焙整张海报，默认CSS不依赖这些额外文件。"
  },
  "asset_strategy": {
    "default": "全部插画和真实品牌图形使用本地槽位素材，无外网依赖；assets中的crop为原图658×1270坐标系中的局部核验框。",
    "extraction": "每个裁切框只覆盖对应插画或logo，不包含旁边正文。对跨越黄色背景、白爆炸底或橙色本体的素材，需要在该框内做前景蒙版并输出透明PNG/WebP，维持原框尺寸和透明边距；不能直接把带矩形底色的截图贴回。",
    "editable_content": "主标题、日期、称谓、正文、徽章及底部文字均为DOM；logo及台历上难以用CSS还原的真实图形保留在独立图像槽。",
    "verification": "先使用原图局部裁切核对位置、尺寸及图形，再进行透明化；不把文字区并入素材以掩盖字体差异。"
  },
  "limits": [
    "日期2023年11月及晋升成功事实仅为参考图演示内容；生产必须同步绑定已确认的晋升窗口、收件人、晋升结果及评审链接，不应把示例当作真实通知。",
    "原图称谓后的姓名为空白下划线，未虚构姓名；右上粉色色带只有被截断的装饰拉丁字母，未擅自补全或转写。",
    "标题候选字体不能完全复刻原图特制粗黑字形；禁止使用胡敬礼及得意黑，也未引用其他未安装字体。",
    "白色爆炸底、外围色带、装订环和黄色对话框由CSS近似，曲线及光影与原图会有差异。",
    "台历、奖杯、笑脸及手势的透明前景需从给定局部框中提取；复杂边缘不可通过emoji或整幅海报背景替代。",
    "固定画布只保证当前转录文案完整排版。生产替换后若正文显著增长，应重新验证白纸高度与页脚间距，不能通过overflow:hidden或省略号裁掉内容。",
    "链接占位符review_url必须在生产绑定已确认地址；所有图片槽位必须绑定本地生成或已授权素材。"
  ],
  "local_review_notes": [
    "奖杯与台历的验证裁片用独立SVG轮廓裁切，去掉原标题与矩形背景；生产必须提供独立透明插画。",
    "展示标题预留字形下伸空间；正文换文案后重新检查容量与安全区。"
  ]
}
```

### CSS 与可编辑文字骨架

```css
.notice-4{position:relative;width:658px;height:1270px;isolation:isolate;background:#ffe600;color:#080808;font-family:'Source Han Sans SC',Arial,sans-serif;font-weight:400}.notice-4 *{box-sizing:border-box}.notice-4 .n4-decoration{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:0}.notice-4 .n4-swoosh{position:absolute;background:#ffad00}.notice-4 .n4-swoosh.a{width:235px;height:62px;left:-22px;top:-14px;transform:rotate(31deg);border-radius:0 0 100% 0}.notice-4 .n4-swoosh.b{width:171px;height:76px;right:-25px;top:-31px;transform:rotate(-15deg);border-radius:100% 0 0 0}.notice-4 .n4-swoosh.c{width:210px;height:88px;right:-51px;top:472px;transform:rotate(22deg);border-radius:0 0 0 100%}.notice-4 .n4-ribbon{position:absolute;height:39px;background:#ff60c6;transform:rotate(-36deg)}.notice-4 .n4-ribbon.left{width:163px;left:-71px;top:270px}.notice-4 .n4-ribbon.right{width:185px;height:58px;right:-74px;top:124px}.notice-4 .n4-white-sliver{position:absolute;left:133px;top:-15px;width:39px;height:64px;background:white;clip-path:polygon(0 0,48% 0,100% 100%,48% 69%)}.notice-4 .n4-star{position:absolute;width:40px;height:40px;background:#fff;clip-path:polygon(50% 0,62% 36%,100% 50%,64% 62%,50% 100%,37% 64%,0 50%,36% 37%)}.notice-4 .n4-star.s1{left:90px;top:67px;width:16px;height:16px}.notice-4 .n4-star.s2{left:179px;top:88px}.notice-4 .n4-star.s3{left:579px;top:318px;width:42px;height:43px}.notice-4 .n4-logo{position:absolute;left:263px;top:22px;width:137px;height:40px;object-fit:contain;z-index:2}.notice-4 .n4-burst{position:absolute;left:24px;top:78px;width:622px;height:361px;background:#fff;clip-path:polygon(0 27%,12% 23%,13% 12%,28% 20%,40% 12%,45% 0,49% 7%,55% 11%,61% 11%,71% 0,70% 14%,84% 17%,88% 27%,97% 36%,100% 36%,94% 43%,92% 52%,95% 63%,85% 66%,80% 78%,62% 81%,55% 99%,45% 86%,29% 99%,28% 86%,10% 84%,12% 75%,11% 65%,7% 63%,0 64%,8% 52%,7% 38%);z-index:1}.notice-4 .n4-title{position:absolute;left:61px;top:140px;width:537px;margin:0;text-align:center;z-index:4;font-family:'Source Han Sans CN','Source Han Sans SC',sans-serif;font-weight:700;transform:rotate(-4deg);letter-spacing:-6px}.notice-4 .n4-title span{display:block;white-space:nowrap}.notice-4 .n4-title .first{font-size:91px;line-height:1.05;transform:scaleX(1.03)}.notice-4 .n4-title .second{font-size:137px;line-height:1.01;transform:scaleX(.99);letter-spacing:-9px}.notice-4 .n4-period{position:absolute;left:162px;top:375px;width:355px;height:43px;margin:0;border-radius:28px;background:#ff8500;color:#fff020;text-align:center;font-size:31px;line-height:43px;letter-spacing:-1.3px;transform:rotate(-5deg);z-index:5}.notice-4 .n4-sticker{position:absolute;object-fit:contain;z-index:3}.notice-4 .n4-face{left:23px;top:96px;width:159px;height:145px}.notice-4 .n4-trophy{left:409px;top:64px;width:190px;height:172px}.notice-4 .n4-thumb{left:0;top:360px;width:139px;height:132px;z-index:6}.notice-4 .n4-checklist{left:526px;top:355px;width:91px;height:79px}.notice-4 .n4-book{position:absolute;left:24px;top:470px;width:610px;height:596px;border-radius:65px 25px 39px 39px;background-color:#ffae00;background-image:radial-gradient(circle,rgba(255,230,43,.32) 1.7px,transparent 2px);background-size:10px 10px;box-shadow:0 5px 0 #f89b00;z-index:2}.notice-4 .n4-rings{position:absolute;left:102px;top:-21px;display:flex;gap:25px;z-index:3}.notice-4 .n4-ring{position:relative;width:37px;height:58px}.notice-4 .n4-ring:before{content:'';position:absolute;left:7px;bottom:1px;width:16px;height:17px;border-radius:50%;background:#080808}.notice-4 .n4-ring:after{content:'';position:absolute;inset:0 1px 5px 0;border:6px solid #e9e8dc;border-right-color:transparent;border-radius:50%;transform:rotate(-8deg)}.notice-4 .n4-badge-art{position:absolute;left:24px;top:46px;width:270px;height:106px}.notice-4 .n4-bubble{position:absolute;left:105px;top:2px;width:139px;height:84px;border-radius:29px;background:#fff000}.notice-4 .n4-bubble:after{content:'';position:absolute;left:75px;bottom:-10px;border-left:12px solid transparent;border-right:12px solid transparent;border-top:13px solid #fff000}.notice-4 .n4-eyes{position:absolute;right:25px;top:35px;width:6px;height:6px;border-radius:50%;background:#080808;box-shadow:-16px 0 #080808}.notice-4 .n4-eyes:after{content:'';position:absolute;left:-12px;top:6px;width:12px;height:8px;border-bottom:3px solid #080808;border-radius:50%}.notice-4 .n4-small-tag{position:absolute;left:19px;top:10px;padding:4px 10px;border-radius:18px;background:#914af4;color:#d3a6ff;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:13px;line-height:18px}.notice-4 .n4-success{position:absolute;left:3px;top:49px;margin:0;width:153px;height:44px;border-radius:25px;background:#fff;color:#ffc000;text-align:center;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:26px;line-height:44px}.notice-4 .n4-success:after{content:'';position:absolute;left:65px;bottom:-11px;border-left:12px solid transparent;border-right:12px solid transparent;border-top:13px solid white}.notice-4 .n4-badge-star{left:258px;top:42px;width:17px;height:22px}.notice-4 .n4-calendar{position:absolute;left:405px;top:15px;width:221px;height:158px;object-fit:contain;z-index:5}.notice-4 .n4-sheet{position:absolute;left:0;top:159px;width:610px;min-height:420px;border-radius:96px 0 36px 36px;background:#fff;box-shadow:0 7px 0 #ffd38a,0 14px 0 rgba(255,206,112,.56);padding:70px 35px 31px;z-index:2}.notice-4 .n4-salutation{margin:0 0 8px;font-family:Arial,'Source Han Sans SC',sans-serif;font-size:36px;line-height:48px}.notice-4 .n4-name-line{display:inline-block;width:119px;height:36px;margin-left:8px;vertical-align:baseline;border-bottom:2px solid #555;font-size:26px;text-align:center}.notice-4 .n4-copy{font-size:26px;line-height:53px;letter-spacing:0;text-align:left;overflow-wrap:break-word}.notice-4 .n4-copy p{margin:0;text-indent:2em}.notice-4 .n4-footer{position:absolute;left:24px;top:1107px;width:610px;height:117px;display:flex;gap:22px;align-items:stretch;z-index:3;font-family:'Source Han Sans CN','Source Han Sans SC',sans-serif;font-weight:700}.notice-4 .n4-footer-label{width:337px;margin:0;border:2px solid #ff9600;border-radius:64px;color:#ff8900;display:flex;align-items:center;justify-content:center;font-size:38px;letter-spacing:-2px;white-space:nowrap}.notice-4 .n4-cta{width:251px;border:3px solid #fff35e;border-radius:64px;background-color:#ffae00;background-image:radial-gradient(circle,rgba(255,232,61,.3) 1.7px,transparent 2px);background-size:10px 10px;color:#fff;text-decoration:none;display:flex;align-items:center;justify-content:center;font-size:38px;letter-spacing:-2px;white-space:nowrap}.notice-4 .n4-cta:focus-visible{outline:3px solid #080808;outline-offset:4px}
/* Local full-composition validation */
.notice-4 .n4-title{padding-bottom:24px}.notice-4 .n4-success{height:48px;line-height:44px}.notice-4 .n4-book,.notice-4 .n4-cta{background-image:radial-gradient(circle,rgba(255,230,43,.23) 1.6px,transparent 1.8px)}
.notice-4 .n4-title .first{transform:none}.notice-4 .n4-title .second{font-size:130px;line-height:1.02}.notice-4 .n4-copy{font-size:25px}.notice-4 .n4-ribbon-detail{position:absolute;left:575px;top:103px;width:83px;height:113px;object-fit:contain;z-index:1;clip-path:polygon(100% 0,0 58%,45% 100%,100% 65%)}
.notice-4 .n4-ribbon-detail{z-index:2}
```

```html
<div class="notice-4" role="article" aria-label="晋升成功公告"><img class="n4-ribbon-detail" data-asset-slot="ribbon_detail" src="{{ribbon_detail}}" alt=""><div class="n4-decoration" aria-hidden="true"><i class="n4-swoosh a"></i><i class="n4-swoosh b"></i><i class="n4-swoosh c"></i><i class="n4-ribbon left"></i><i class="n4-ribbon right"></i><i class="n4-white-sliver"></i><i class="n4-star s1"></i><i class="n4-star s2"></i><i class="n4-star s3"></i></div><img class="n4-logo" data-asset-slot="brand_logo" src="{{brand_logo}}" alt="天纵游戏 TIAN ZONG GAMES"><div class="n4-burst" aria-hidden="true"></div><img class="n4-sticker n4-face" data-asset-slot="orange_face" src="{{orange_face}}" alt="橙色笑脸贴纸"><img class="n4-sticker n4-trophy" data-asset-slot="gold_trophy" src="{{gold_trophy}}" alt="金色星星奖杯"><h1 class="n4-title"><span class="first">恭喜你</span><span class="second">晋升成功</span></h1><p class="n4-period" data-field="promotionPeriod">2023年11月晋升窗口期</p><img class="n4-sticker n4-thumb" data-asset-slot="thumbs_up" src="{{thumbs_up}}" alt="点赞手势插画"><img class="n4-sticker n4-checklist" data-asset-slot="small_checklist" src="{{small_checklist}}" alt="评审清单插画"><section class="n4-book" aria-label="晋升通知正文"><div class="n4-rings" aria-hidden="true"><i class="n4-ring"></i><i class="n4-ring"></i><i class="n4-ring"></i><i class="n4-ring"></i><i class="n4-ring"></i><i class="n4-ring"></i><i class="n4-ring"></i></div><div class="n4-badge-art"><div class="n4-bubble" aria-hidden="true"><i class="n4-eyes"></i></div><span class="n4-small-tag">脱颖而出</span><p class="n4-success">晋升成功</p></div><i class="n4-star n4-badge-star" aria-hidden="true"></i><img class="n4-calendar" data-asset-slot="calendar_hand" src="{{calendar_hand}}" alt="带粉色图案的台历与庆祝手势"><div class="n4-sheet"><p class="n4-salutation">Dear<span class="n4-name-line" data-field="recipientName" aria-label="待填写收件人"></span></p><div class="n4-copy" data-field="confirmedAnnouncement"><p>恭喜你在2023年11月晋升窗口期中通过晋升评审，晋升成功！更高的职级意味着你需要承担更大的责任，付出更多的努力。</p><p>希望你在新的职级上能激发个人潜力，持续产出价值，成就更好的自己。</p></div></div></section><footer class="n4-footer"><p class="n4-footer-label">评委的评审建议</p><a class="n4-cta" href="{{review_url}}" aria-label="点击获取评委的评审建议">&lt;点击获取&gt;</a></footer></div>
```

### 素材绑定与验证边界

- `brand_logo`：顶部天纵游戏及TIAN ZONG GAMES真实logo；保留标志与品牌文字整体，去除黄色底。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `orange_face`：左上橙色爆炸笑脸插画；提取橙色轮廓、白眼及黑色五官，排除背景和右侧标题。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `gold_trophy`：右上金色星星奖杯；保留杯体、把手、底座及自身阴影，剔除底层爆炸白底与邻近标题。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `thumbs_up`：左侧粉色点赞手势及袖口；画布左缘自然截断，透明化原背景，不包含日期正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `small_checklist`：日期条右侧小型清单插画；保留纸页、紫色标记与阴影，不扩展到左侧日期文字。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `calendar_hand`：装订本右上独立台历与粉色庆祝手势组合，含台历图案、金色小环及底部黑影；不包含下方Dear或正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。

参考正文、品牌、日期和二维码仅作内部排版样本，不是已确认业务事实。正式生成替换为确认内容；图片槽不得直接引用参考整图或演示裁片。复杂纹理未生成时只能标记近似/待补；页面与文字层不可整体降低透明度。长文先调整分组、容器容量或拆页，不能隐藏溢出；更换标题、字体、素材、尺寸必须重查正文和图片安全区。字体绑定真实文件及字重，核验逐字覆盖；胡敬礼禁用，得意黑不默认回退。正式交付按主Skill路由将样式绑定到图层/行内CSS，示例style规则本身不替代交付协议。



补充素材槽：`ribbon_detail`为右上飘带可见字样，验证用参考局部；生产绑定确认素材。


<a id="combination.notice-mint-editorial"></a>

**原子布局对应**：[notice-sheet-stack](../layouts/notice-and-invitation.md#layout.title-letter-stack)、[notice-contact-footer](../layouts/notice-and-invitation.md#layout.contact-footer)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。 偏轴主视觉复用[单侧信息轴](../layouts/asymmetric-balance.md#layout.cross-column-axis)，标题错位复用[错落标题](../layouts/asymmetric-balance.md#layout.staggered-title)。

## 薄荷编辑公告

**设计选型**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

**产物标签**：公告通知；竖版单屏。适合内容单张发布；不能直接当多章节长图或商品连续页面模板。

**组合状态**：已做参考局部素材组装与完整本地渲染；画布658×1170、无缺图、无文字盒溢出。主体结构、正文完整性与安全区已复核；纹理、标题占位与临时裁片边缘仍有偏差。不代表独立素材生成完成或目标平台验收。

**可复用原子**：[layout.staggered-title](../layouts/asymmetric-balance.md#layout.staggered-title)、[layout.reading-column](../layouts/airy-and-spacious.md#layout.reading-column)、[surface.fine-grain-mist](../surfaces/diffuse-light.md#surface.fine-grain-mist)。以下CSS为这些机制的独立、作用域隔离示例，不要求重复叠加原子默认样式；沿用本组合的色值、尺度和作用对象。

### 布局、字体与素材关系

```json
{
  "artifact_tags": [
    "固定尺寸公告海报",
    "巨型竖排标题",
    "银色独立喇叭",
    "薄荷绿与淡紫渐变",
    "纸张颗粒",
    "可编辑正文",
    "二维码页脚"
  ],
  "dimensions": {
    "width": 658,
    "height": 1170,
    "unit": "px",
    "coordinate_origin": "原图左上角",
    "canvas": "固定画布，不自适应缩放"
  },
  "layout": {
    "title": "左上竖排“公告”，约占x104–255、y108–506。",
    "brand": "英文位于x257、y148起，下方为中文公司名。",
    "illustration": "银色喇叭位于x253–574、y277–645，斜向右下，与正文框右上部分重叠。",
    "body_container": "x83、y587、w492、h512的细边框半透明浅色公告框。",
    "body_text": "x114起，问候语约y624；内容主体约y680–891，保留手动分行。",
    "footer": "y945附近横线分隔；左二维码，右下署名与日期。",
    "decoration": "左侧大号浅绿英文被画布边界截断，右上角为折角。"
  },
  "palette": {
    "paper": "#F4F5F3",
    "ink": "#202221",
    "mint": "#B4DCD1",
    "lavender": "#E4CBE1",
    "border": "#7D8380",
    "fold": "#A5CEC7",
    "panel": "rgba(249,248,248,0.79)"
  },
  "relationships": [
    {
      "type": "背景与容器",
      "detail": "渐变与颗粒覆盖整个658×1170画布；正文容器位于背景之上，半透明底色让薄荷绿和淡紫轻微透出，但保持正文对比度。只有背景装饰层裁切越界英文。"
    },
    {
      "type": "素材与容器",
      "detail": "喇叭独立透明图层高于正文容器，手柄跨过容器上边界约58px；素材不得附带原图的矩形背景，否则会遮掉边框或形成接缝。"
    },
    {
      "type": "文字与素材",
      "detail": "品牌文字位于喇叭上方；问候语限定在左侧区域，避开右侧手柄。正文第一行从约y680开始，晚于喇叭底部约35px。"
    },
    {
      "type": "文字与容器",
      "detail": "正文左右留约30px与24px，分隔线之上完整安排问候语、五行说明和两行致歉；不对正文设置overflow:hidden。"
    },
    {
      "type": "页脚素材与文字",
      "detail": "二维码固定在页脚左侧109×111px槽内，署名日期右对齐；二者水平分离，避免二维码静区被文字侵入。"
    }
  ],
  "safe_areas": [
    {
      "target": "背景与画布",
      "area": [
        0,
        0,
        658,
        1170
      ],
      "rule": "只允许左侧英文及背景纹理被画布边缘截断；正文不得使用同样的裁切策略。"
    },
    {
      "target": "竖排标题",
      "area": [
        99,
        105,
        156,
        407
      ],
      "rule": "候选字体实际字形需校验，不得碰到右侧品牌或正文框。"
    },
    {
      "target": "品牌文字",
      "area": [
        257,
        148,
        310,
        123
      ],
      "rule": "与右上折角分离；中文基线下方保留间隔，不压住喇叭上缘。"
    },
    {
      "target": "喇叭",
      "area": [
        253,
        277,
        321,
        368
      ],
      "rule": "保持原始透明边缘、银色高光及手柄完整，不拉伸、不以emoji替代。"
    },
    {
      "target": "正文",
      "area": [
        110,
        619,
        441,
        302
      ],
      "rule": "完整排入参考内容，末行与y945分隔线至少间隔约45px；替换长文应重排并校验页脚，不得隐藏溢出文字。"
    },
    {
      "target": "二维码",
      "area": [
        105,
        957,
        127,
        127
      ],
      "rule": "外围保持无文字干扰；生产二维码应重新生成并包含不少于四模块的静区。"
    },
    {
      "target": "署名日期",
      "area": [
        329,
        999,
        222,
        61
      ],
      "rule": "保持右对齐，不侵入二维码及其静区。"
    },
    {
      "target": "左上logo",
      "area": [
        18,
        28,
        56,
        57
      ],
      "rule": "保留圆形标志完整轮廓，不用普通文字伪造真实logo。"
    }
  ],
  "fonts": [
    {
      "usage": "巨型竖排公告",
      "family": "Songti SC",
      "weight": 700,
      "size_px": 181,
      "note": "已安装候选中用宋体粗字近似原图尖锐衬线与大字结构，不宣称与原图定制字相同。"
    },
    {
      "usage": "GAODING",
      "family": "Bodoni 72",
      "weight": 400,
      "size_px": 72,
      "note": "高对比衬线候选，采用轻微横向压缩近似原图窄长英文。"
    },
    {
      "usage": "公司名",
      "family": "Source Han Sans SC",
      "weight": 400,
      "size_px": 31
    },
    {
      "usage": "正文与署名日期",
      "family": "Source Han Sans SC",
      "weight": 400,
      "size_px": 22
    },
    {
      "usage": "左侧装饰英文",
      "family": "Arial",
      "weight": 400,
      "size_px": 177,
      "note": "左侧仅有局部字形可见；GAODING为结合主品牌的装饰性近似，不作为完整可读参考文案的精确转录。"
    }
  ],
  "texture": {
    "css_approximation": "CSS重复径向微点与细线叠加近似纸面颗粒，不是真实纸纹，也不能完全复现原图随机喷点。",
    "real_texture_strategy": "生产高保真版本应单独拍摄或扫描无字白纸，去色、去光照梯度并制成无缝512×512或更大的灰度纹理；再程序生成薄荷绿与淡紫随机喷点层。纹理作为本地透明PNG或WebP平铺在背景内，不从整张海报截图取底，不混入文字、logo、二维码或喇叭。",
    "dependency": "默认仅使用CSS近似，无外网纹理依赖。"
  },
  "asset_strategy": {
    "mode": "局部素材槽与可编辑DOM组合",
    "megaphone": "按给定像素框裁出喇叭后进行精细抠图，输出相同321×368尺寸透明PNG或WebP，去掉裁切范围内的背景及公告框线。裁切范围不包含相邻正文。",
    "logo": "局部裁切真实圆形标志，必要时清除圆外纸底，不重新排字假造。",
    "qr": "参考局部裁切只用于视觉验证，不承诺可识别或链接有效；生产用已确认链接生成新二维码后绑定同一槽。",
    "binding": "所有img由{{slot}}绑定本地或内部素材路径。正文、公司名和日期保持DOM可编辑；示例公司、活动、停业安排以及X/XX日期均为参考演示，发布前必须绑定经确认事实。"
  },
  "limits": [
    "未提供原始字体文件，标题和英文只能用指定已安装字体做近似，不能宣称同款定制字体。",
    "喇叭为复杂珠光金属插画，必须使用独立抠图素材，不能以CSS形状或符号替代。",
    "正文日期按参考保留X.19-X.23、X.26及20XX年XX月17日，不自行补全实际月份、年份。",
    "左侧装饰英文缺少完整可读信息，当前属于视觉近似。",
    "固定画布和参考手动换行只保证当前文案布局；生产替换内容后必须检查行数、字宽与安全区。",
    "CSS纸纹为近似效果，真实随机颗粒需按纹理生成策略另行制作。",
    "局部裁切框以658×1170原图为准，不能直接用带背景的喇叭矩形裁图覆盖DOM公告框。"
  ],
  "local_review_notes": [
    "竖排标题使用宋体400与横向.82光学校准，保留与品牌的视觉间距，不默认宋体粗体。",
    "颗粒改为SVG随机噪声，仅绑定背景层；属于程序近似，不宣称原纹理已抠出。",
    "喇叭生产必须提供透明独立素材；验证版使用SVG轮廓裁切原图局部，非交付级抠图。"
  ]
}
```

### CSS 与可编辑文字骨架

```css
.notice-5{position:relative;width:658px;height:1170px;isolation:isolate;background:#f4f5f3;color:#202221;font-family:'Source Han Sans SC',Arial,sans-serif;font-weight:400}.notice-5 *{box-sizing:border-box}.notice-5 .notice-5-bg{position:absolute;inset:0;overflow:hidden;z-index:0;background:radial-gradient(ellipse 550px 185px at 330px 930px,rgba(219,177,216,.68),transparent 92%),radial-gradient(ellipse 530px 175px at 330px 654px,rgba(128,204,188,.8),transparent 94%),linear-gradient(180deg,#f6f6f4 0%,#f4f6f3 36%,#b4dcd1 57%,#e4cbe1 76%,#f7f7f4 96%)}.notice-5 .notice-5-bg:after{content:'';position:absolute;inset:0;opacity:.19;background-image:repeating-radial-gradient(circle at 17% 29%,rgba(40,67,59,.42) 0 .45px,transparent .65px 2px),repeating-linear-gradient(113deg,rgba(255,255,255,.75) 0 .6px,transparent .9px 3px);background-size:7px 9px,5px 7px;mix-blend-mode:multiply}.notice-5 .notice-5-edge{position:absolute;left:80px;top:-24px;writing-mode:vertical-rl;font-family:Arial,sans-serif;font-size:177px;line-height:1;font-weight:400;letter-spacing:35px;color:rgba(119,194,179,.38);white-space:nowrap;transform:translateX(-100%)}.notice-5 .notice-5-logo{position:absolute;left:24px;top:34px;width:44px;height:45px;z-index:3;object-fit:contain}.notice-5 .notice-5-fold{position:absolute;right:0;top:0;width:73px;height:75px;z-index:3;background:#a5cec7;clip-path:polygon(0 0,100% 0,100% 100%)}.notice-5 .notice-5-fold-line{position:absolute;right:0;top:0;width:73px;height:75px;z-index:4;border-left:1px solid #4c5250;border-bottom:1px solid #4c5250}.notice-5 .notice-5-fold-line:after{content:'';position:absolute;left:0;top:0;width:104px;height:1px;background:#4c5250;transform:rotate(45.8deg);transform-origin:left center}.notice-5 .notice-5-title{position:absolute;left:104px;top:108px;width:151px;margin:0;z-index:2;font-family:'Songti SC',serif;font-weight:700;font-size:181px;line-height:1.1;text-align:center}.notice-5 .notice-5-title span{display:block}.notice-5 .notice-5-brand{position:absolute;left:257px;top:148px;z-index:2}.notice-5 .notice-5-brand-en{margin:0;font-family:'Bodoni 72',serif;font-size:72px;font-weight:400;line-height:1.1;letter-spacing:-2.5px;transform:scaleX(.9);transform-origin:left center}.notice-5 .notice-5-brand-cn{margin:6px 0 0;font-size:31px;line-height:1.25}.notice-5 .notice-5-card{position:absolute;left:83px;top:587px;width:492px;height:512px;border:1px solid #7d8380;background:rgba(249,248,248,.79);z-index:1}.notice-5 .notice-5-message{position:absolute;left:30px;right:24px;top:31px;min-height:314px;font-size:22px;line-height:32px;letter-spacing:.35px}.notice-5 .notice-5-message p{margin:0}.notice-5 .notice-5-message .notice-5-salutation{margin-left:-4px;margin-bottom:24px}.notice-5 .notice-5-message .notice-5-indent{display:inline-block;width:2em}.notice-5 .notice-5-footer{position:absolute;left:0;right:0;top:357px;height:153px;border-top:2px solid #777573}.notice-5 .notice-5-qr{position:absolute;left:30px;top:18px;width:109px;height:111px;object-fit:contain}.notice-5 .notice-5-signature{position:absolute;right:24px;top:55px;margin:0;text-align:right;font-size:22px;line-height:25px}.notice-5 .notice-5-megaphone{position:absolute;left:253px;top:277px;width:321px;height:368px;object-fit:contain;z-index:5;pointer-events:none}
.notice-5 .notice-5-title{width:181px;font-weight:400;transform:scaleX(.82);transform-origin:left top}.notice-5 .notice-5-brand{width:330px}.notice-5 .notice-5-brand-en{width:330px;white-space:nowrap}.notice-5 .notice-5-fold-line:after{width:102px}.notice-5 .notice-5-logo{clip-path:circle(49% at 50% 50%)}
.notice-5 .notice-5-bg:after{background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%22180%22%20height%3D%22180%22%3E%3Cfilter%20id%3D%22n%22%3E%3CfeTurbulence%20type%3D%22fractalNoise%22%20baseFrequency%3D%22.86%22%20numOctaves%3D%223%22%20stitchTiles%3D%22stitch%22/%3E%3CfeColorMatrix%20type%3D%22saturate%22%20values%3D%220%22/%3E%3C/filter%3E%3Crect%20width%3D%22100%25%22%20height%3D%22100%25%22%20filter%3D%22url%28%23n%29%22%20opacity%3D%22.55%22/%3E%3C/svg%3E");background-size:180px 180px;opacity:.36;mix-blend-mode:multiply}
.notice-5 .notice-5-title{height:432px}.notice-5 .notice-5-brand-en{height:84px}.notice-5 .notice-5-brand-cn{margin-top:1px}
/* Local comparison corrections at 658px sample width */
.notice-5 .notice-5-title{top:88px}.notice-5 .notice-5-title span:last-child{position:relative;top:6px}.notice-5 .notice-5-brand-en{position:relative;top:6px;transform:scaleX(.96)}.notice-5 .notice-5-brand-cn{font-size:29px;font-weight:400}.notice-5 .notice-5-edge{left:92px;top:-16px;font-size:200px;letter-spacing:40px}.notice-5 .notice-5-bg:before{content:"";position:absolute;inset:0;pointer-events:none;background-image:url("data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20width%3D%22240%22%20height%3D%22240%22%3E%3Cfilter%20id%3D%22grain%22%3E%3CfeTurbulence%20type%3D%22fractalNoise%22%20baseFrequency%3D%22.66%22%20numOctaves%3D%222%22%20stitchTiles%3D%22stitch%22/%3E%3CfeColorMatrix%20type%3D%22saturate%22%20values%3D%220%22/%3E%3CfeComponentTransfer%3E%3CfeFuncR%20type%3D%22linear%22%20slope%3D%223.6%22%20intercept%3D%22-1.4%22/%3E%3CfeFuncG%20type%3D%22linear%22%20slope%3D%223.6%22%20intercept%3D%22-1.4%22/%3E%3CfeFuncB%20type%3D%22linear%22%20slope%3D%223.6%22%20intercept%3D%22-1.4%22/%3E%3C/feComponentTransfer%3E%3C/filter%3E%3Crect%20width%3D%22100%25%22%20height%3D%22100%25%22%20filter%3D%22url%28%23grain%29%22/%3E%3C/svg%3E");background-size:240px 240px;opacity:.64;mix-blend-mode:screen;mask-image:linear-gradient(180deg,transparent 32%,#000 47%,#000 57%,transparent 67%,#000 81%,transparent 99%)}
```

```html
<div class="notice-5"><div class="notice-5-bg" aria-hidden="true"><div class="notice-5-edge">GAODING</div></div><img class="notice-5-logo" data-asset-slot="notice5_logo" src="{{notice5_logo}}" alt="稿定设计"><div class="notice-5-fold" aria-hidden="true"></div><div class="notice-5-fold-line" aria-hidden="true"></div><h1 class="notice-5-title" aria-label="公告"><span>公</span><span>告</span></h1><header class="notice-5-brand"><p class="notice-5-brand-en">GAODING</p><p class="notice-5-brand-cn" data-field="brand_name">稿定有限公司</p></header><section class="notice-5-card" aria-label="公告正文"><div class="notice-5-message"><p class="notice-5-salutation">亲爱的客户朋友们：</p><p data-field="notice_content"><span class="notice-5-indent"></span>为配合下周在稿定服务中心举办的集团<br>公司行业技能大赛，公司领导研究决定稿定<br>服务中心自下周一至下周五暂停营业一周<br>（X.19-X.23），下下周一（X.26）开始继续<br>营业，望相互告知。</p><p data-field="notice_apology"><span class="notice-5-indent"></span>感谢您一直以来的支持，给您带来的不<br>便，敬请谅解！</p></div><footer class="notice-5-footer"><img class="notice-5-qr" data-asset-slot="notice5_qr" src="{{notice5_qr}}" alt="公告二维码"><p class="notice-5-signature"><span data-field="issuer">稿定有限公司</span><br><span data-field="issue_date">20XX年XX月17日</span></p></footer></section><img class="notice-5-megaphone" data-asset-slot="notice5_megaphone" src="{{notice5_megaphone}}" alt="银色珠光手持喇叭"></div>
```

### 素材绑定与验证边界

- `notice5_logo`：左上角真实稿定设计圆形logo，仅裁标志区域。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `notice5_megaphone`：银色珠光喇叭与完整手柄；裁后精细抠图，剔除背景及框线，以透明独立素材叠加，不含旁边正文。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。
- `notice5_qr`：页脚二维码局部及白底，供参考验证；生产替换为已确认目标的有效二维码。 生产绑定独立就绪资产；参考裁切坐标仅用于内部验证，不作为生产依赖。

参考正文、品牌、日期和二维码仅作内部排版样本，不是已确认业务事实。正式生成替换为确认内容；图片槽不得直接引用参考整图或演示裁片。复杂纹理未生成时只能标记近似/待补；页面与文字层不可整体降低透明度。长文先调整分组、容器容量或拆页，不能隐藏溢出；更换标题、字体、素材、尺寸必须重查正文和图片安全区。字体绑定真实文件及字重，核验逐字覆盖；胡敬礼禁用，得意黑不默认回退。正式交付按主Skill路由将样式绑定到图层/行内CSS，示例style规则本身不替代交付协议。


<a id="combination.invitation-expo-wave"></a>

## 蓝白曲带展会邀请函

风格标签：二级：理性信息风 / 企业宣讲。

上部0–33%为深蓝标题与地址；中部约33%–61%是白曲带中的日期/展位；展台图位于62%–89%，末尾为主办信息与二维码。标题、数字、展台共同构成阅读层级，不把它们做成三张卡片。曲带不能穿过日期字组。

配色覆盖：深蓝#302d9a、白#ffffff、淡紫灰#dfdbea；蓝约55%、白约35%，其余为图像和辅助背带。中文粗直立黑体，日期与展位号选真实粗斜体拉丁字面，分别约76/110px；品牌小字不能压过邀请标题。

复用[主场](../layouts/hero-focus.md#layout.image-stage)、[数字层级](../layouts/layout-and-type.md#text.metric-unit)，新增[非对称曲带](../shapes/organic-shapes.md#shape.sweeping-band)。长展位号允许单独成行，展台仍保留完整主体。

| 效果／承载对象 | 组合中的实现与验收条件 |
|---|---|
| 深蓝色场／页面底 | CSS顶部略亮#38359f→下部#252482；不要统一纯蓝。背景若已带光场，取消此额外光照，只保留底色。 |
| 工业细纹／蓝场域 | `expo_texture`独立纹理，斜向透视网格/微点随纵深缩小，底部明显、标题区退弱；初始opacity=.16（建议.08–.22），normal、不平铺。只覆盖蓝底，被不透明曲带遮住；不能拿规则CSS圆点冒充。 |
| 双曲带／中部 | 白色主曲带下方再偏移100px叠淡紫灰背带，背景→背带→主带→日期，保持硬轮廓，不把两带融合成模糊渐隐。 |
| 展台与地面／独立主体 | `expo_booth`保留材质高光、接触暗部和下方弱反射；含地面时边缘颜色需接蓝场域，透明素材需保留接触暗部。不能用box-shadow替代展台反射。 |

上述材质按当前任务生成或绑定，方案可直接选用；展台和纹理缺失属于本次制作的资产任务，不改变配方可用状态。

字体与素材：以下是可编辑排版与素材槽位的组合，不声称复原原品牌字体或三维成像。正式字体按[字体绑定契约](#combination-font-binding)核验真实family/weight/style，文案增长应调整行数、区域高度和净空，不默认缩字。样本为658px宽；值为视觉估计。二维码为可替换真实资产，示例不提供可扫码活动地址。

```css
.iv-expo { position:relative; isolation:isolate; box-sizing:border-box; padding:52px; min-height:1424px; background:linear-gradient(180deg,#38359f,#252482); color:white; font-family:"Source Han Sans"; }
.iv-expo__band { position:absolute; top:450px; left:0; right:0; z-index:-1; --vl-band-height:560px; }
.iv-expo__texture { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; opacity:.16; z-index:-3; pointer-events:none; }
.iv-expo__backband { position:absolute; top:550px; left:0; right:0; z-index:-2; --vl-band-height:560px; --vl-band-paint:#dfdbea; }
.iv-expo__booth img { width:100%; height:auto; display:block; }
.iv-expo__facts { position:relative; margin:140px 0 0; text-align:right; color:#292783; }
.iv-expo__booth { min-height:300px; margin-top:70px; }
.iv-expo__footer { display:flex; justify-content:space-between; align-items:end; gap:30px; margin-top:36px; }
```

```html
<section class="iv-expo"><img class="iv-expo__texture" src="{{expo_texture}}" alt="" aria-hidden="true"><div class="iv-expo__backband vl-sweeping-band"></div><div class="iv-expo__band vl-sweeping-band"></div><header><p>品牌名称</p><h1 style="font-size:108px;margin:42px 0 12px">邀请函</h1><h2>年度工业展览会</h2><p>展览中心 · 活动地址</p></header><div class="iv-expo__facts"><p>展览时间</p><strong style="font:italic 700 68px Arial">11/05–08</strong><p style="font:italic 700 110px Arial;margin:25px 0">G07</p></div><div class="iv-expo__booth"><img src="{{expo_booth}}" alt="展台展示"></div><footer class="iv-expo__footer"><p>主办单位</p><div>报名入口</div></footer></section>
```


<a id="combination.invitation-ceremony-red"></a>

## 红金多弧信笺邀请函

风格标签：二级：国潮装饰风 / 传统纹样。

红色标题场与米金纸面形成上下嵌接，徽章压在交界；称谓、邀请正文与时间地点属于同一纸面。纸面下方保留二维码位和外侧祝语。

配色：#a30e15红底、#fbefd1纸面、#f4dfaa标题、#6f1214正文。标题直立中粗宋形约100px，主题句约36px，正文22px/1.8。暖纸色不是强制整页纸纹；徽章和标题星芒分别可选。

引用[多弧压边](../shapes/organic-shapes.md#shape.ceremony-edge)、[阅读栏](../layouts/airy-and-spacious.md#layout.reading-column)、[徽章](../shapes/capsules-and-badges.md#shape.badge)。增加邀请正文时增高纸面；第一行必须在中央弧线/徽章以下。

| 效果／承载对象 | 组合中的实现与验收条件 |
|---|---|
| 红色场／页面与压边 | 顶部较亮#bc2024、约26%到#970b10、底部#84070b；压边红面与相接背景同色，不露矩形拼接缝。CSS参数作为起点，使用时随实际素材调整。 |
| 暖纸、暗纹／纸面内部 | paper自身暖米白光场；`ceremony_paper`透明同色织纹/传统暗纹，图案在658px成图约30–70px尺度，opacity=.14起点（.08–.20）；只裁进纸面，正文opacity=1，不把规则网格当织纹。 |
| 金边与徽章／弧线及跨界 | 复用金属反光带的窄亮带：暗蜜金→乳金高光→中金，纵向偏移边保留；中央徽章要有同光向浅浮雕。纯金色线或空徽章只算几何验收。 |
| 祥云、中国结／独立装饰 | 祥云低对比附着纸面，中国结位于外侧保留编织绳股与光泽，不能叠成全页噪点。标题星芒限局部，不代替金属字面。 |

复用[金属反光带](../surfaces/metal-and-relief.md#surface.metal-bands)与[通用渐变](../colors/palettes.md#color.gradient)。原图纸面细纹无法确认精确织法，素材需按可见周期和低对比验收，不虚构源层。

字体与素材：以下是可编辑排版与素材槽位的组合，不声称复原原品牌字体或三维成像。正式字体按[字体绑定契约](#combination-font-binding)核验真实family/weight/style，文案增长应调整行数、区域高度和净空，不默认缩字。样本为658px宽；值为视觉估计。二维码为可替换真实资产，示例不提供可扫码活动地址。

```css
.iv-ceremony { padding:36px 52px; background:linear-gradient(180deg,#bc2024,#970b10 26%,#84070b); color:#f4dfaa; box-sizing:border-box; min-height:1170px; font-family:"Songti SC"; }
.iv-ceremony__title { position:relative; text-align:center; min-height:380px; z-index:2; }
.iv-ceremony__paper { position:relative; margin-top:-35px; padding:120px 36px 60px; background:radial-gradient(ellipse at 50% 12%,#fff6de,transparent 75%),#f4e4bf; color:#6f1214; border:3px solid #e3bd70; border-radius:0 0 18px 18px; text-align:center; }
.iv-ceremony__texture { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; border-radius:inherit; opacity:.14; pointer-events:none; }
.iv-ceremony__cap { --vl-cap-rim:linear-gradient(105deg,#a66d29,#fff2bd 35%,#cd9d45 55%,#fff0b6 78%,#b97e31); --vl-cap-color:#970b10; position:absolute; top:-118px; left:-3px; right:-3px; --vl-cap-height:200px; }
.iv-ceremony__body { position:relative; font-size:22px; line-height:1.8; }
.iv-ceremony__facts { border:1px solid #d4bf8d; border-radius:14px; padding:20px; margin-top:30px; }
```

```html
<section class="iv-ceremony"><header class="iv-ceremony__title"><p>品牌名称</p><h2 style="font-size:34px;margin-top:55px">协同前行 · 共启新程</h2><h1 style="font-size:106px;margin:34px 0">邀请函</h1></header><article class="iv-ceremony__paper"><img class="iv-ceremony__texture" src="{{ceremony_paper}}" alt="" aria-hidden="true"><div class="iv-ceremony__cap vl-ceremony-edge"><span class="vl-ceremony-edge__rim"></span><span class="vl-ceremony-edge__face"></span></div><div class="iv-ceremony__body"><h2>尊敬的合作伙伴</h2><p>诚邀您参与年度交流活动。<br>分享新的思考，与伙伴共同交流，<br>期待与您相聚。</p><div class="iv-ceremony__facts">时间：06月28日 14:00<br>地点：城市会客厅</div><p style="margin-top:55px">报名信息</p></div></article><p style="text-align:center;letter-spacing:8px;margin-top:36px">期待与您共赴新程</p></section>
```


<a id="combination.invitation-holographic-blue"></a>

## 冰蓝虹彩科技邀请函

风格标签：二级：抽象光感风 / 全息虹彩。

全幅虹彩流体为共享背景，标题跨宽，活动信息处于左下，亮点/二维码横跨页尾。不能因玻璃质感套用玻璃卡片。配色：#3265f2/#79d4f3背景、#92fff1辅色、白标题；彩虹反射色由素材保留，不用统一蓝滤镜覆盖。

引用[单侧信息轴](../layouts/asymmetric-balance.md#layout.cross-column-axis)、[主场](../layouts/hero-focus.md#layout.image-stage)、[胶囊](../shapes/capsules-and-badges.md#shape.badge)、[星芒](../shapes/organic-shapes.md#shape.sparkle)。标题细直立黑体，英文几何感；中文96px，英文78px，信息24–30px。几何英文原字体未识别，替换时记录字宽差异。

现有sphere-glass不能表达本图多层透明环体，保留场景素材职责。

| 效果／承载对象 | 组合中的实现与验收条件 |
|---|---|
| 蓝青色场／满版背景 | 上部蓝、右中青白亮场、下部再回蓝；用多个局部光场表达，单条线性渐变不等价。`holo_scene`已烘焙色场时关闭额外光层。 |
| 透明环体、虹彩／连续场景素材 | `holo_scene`满版、不平铺、不拆卡：右上裁出环体，主要弧线从中右向左下贯穿再卷到右下；保留多层透明边、折射重影、青白窄亮带与粉紫反射。必须能看见背景穿透而非实心蓝管，禁止全局蓝滤镜。 |
| 亮点／标题局部 | 小面积白色星芒只放标题边缘；最亮主体避免文字主笔画、左下活动信息。不能用全页柔光抹掉细节换净空。 |

骨架用`{{holo_scene}}`绑定完整场景，normal、opacity=1、cover/center；净空必须包含标题约x54–470/y320–610和左下活动区。占位渐变只是调试底，不算虹彩质感通过。

字体与素材：以下是可编辑排版与素材槽位的组合，不声称复原原品牌字体或三维成像。正式字体按[字体绑定契约](#combination-font-binding)核验真实family/weight/style，文案增长应调整行数、区域高度和净空，不默认缩字。样本为658px宽；值为视觉估计。二维码为可替换真实资产，示例不提供可扫码活动地址。

```css
.iv-holo { --vl-axis-width:58%; --vl-axis-height:1424px; --vl-axis-inset:54px; --vl-axis-pause:110px; --vl-visual-inset:32% 0 20% 34%; background:radial-gradient(ellipse at 90% 42%,#9ee4f4,transparent 56%),radial-gradient(ellipse at 25% 88%,#3051ed,transparent 52%),#376af2; color:white; font-family:"Source Han Sans"; }
.iv-holo__scene { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; z-index:0; pointer-events:none; }
.iv-holo__title { font-weight:300; font-size:96px; line-height:1.1; margin:60px 0 0; }
.iv-holo__english { font:300 78px Arial; margin:0; }
.iv-holo__highlight { display:inline-block; border-radius:50%; background:#92fff1; color:#1852c6; padding:8px 20px; font-size:26px; }
```

```html
<section class="vl-invite-axis iv-holo"><img class="iv-holo__scene" src="{{holo_scene}}" alt="" aria-hidden="true"><header class="vl-invite-axis__header"><p>品牌名称</p><p style="color:#92fff1;font-size:30px;margin-top:70px">人工智能创新峰会</p><h1 class="iv-holo__title">邀请函</h1><p class="iv-holo__english">Invitation</p><p style="border-block:1px solid #ffffff70;padding:14px 0;font-size:28px;letter-spacing:8px">智启未来 × 共创无限</p></header><div class="vl-invite-axis__rail"><div><p>活动时间</p><p style="font:48px Arial">06.28</p><p>14:00–17:30</p></div><div><p>活动地点</p><p>城市创新中心</p></div></div><footer class="vl-invite-axis__footer"><span class="iv-holo__highlight">核心亮点</span><p style="font-size:26px">前沿洞察 · 技术交流 · 实践分享</p><p style="margin-top:60px">扫码报名</p></footer></section>
```


<a id="combination.invitation-nocturne-gold"></a>

## 深蓝金光私享会邀请函

风格标签：二级：奢雅精致风 / 极简精品。

英文标题横跨上方；中文邀请、活动名、日期和地址形成左侧纵轴；玻璃雕塑右侧出血，末尾短祝语与二维码独立。配色#080d1b/#263e61、白#f7f4ed、香槟金#d9bd7e。标题高反差直立衬线，中英各有职责；日期细拉丁，不能全用粗黑。

引用[单侧信息轴](../layouts/asymmetric-balance.md#layout.cross-column-axis)、[眉线](../layouts/layout-and-type.md#layout.section-masthead)、[星芒](../shapes/organic-shapes.md#shape.sparkle)。英文约80px、中文88px、活动名38px、日期60px；金色折角线为局部装饰，不围成卡片。

玻璃材质与金粒不能用金属渐变替代；页脚与前景书写装饰另查避让。

| 效果／承载对象 | 组合中的实现与验收条件 |
|---|---|
| 暗蓝光场／满版底 | 左侧近黑，右上椭圆蓝光，页底约80%–95%高度形成横向蓝灰柔光带再回暗；两个radial-gradient分别控制，不能一层全页发亮。 |
| 玻璃褶皱／右侧素材 | `nocturne_glass`透明前景，右侧出血；深蓝透射、窄白色镜面边、多层弯折与内部暗部并存。保留透明边界，不加矩形底板、不降低整个主体opacity。 |
| 金粒／玻璃内部 | 金粒沿褶皱内缘聚散，粒度在成图约1–3px；只附着素材内部，不全页撒金粉。金粒亮度与玻璃白亮边分开，不能统一染黄。 |
| 标注线、星芒／文字周边 | 香槟金细线与局部白金星芒独立于玻璃；线不围成信息卡，局部高光不遮中文字形。 |

素材已含完整暗底时改用满版场景并关闭CSS光场，避免两次照明；两种素材模式择一。替换时核对左轴x54–355/y400–1200净空、底部浅带背后文字对比与玻璃边缘，缺图不能认定整页效果完成。

字体与素材：以下是可编辑排版与素材槽位的组合，不声称复原原品牌字体或三维成像。正式字体按[字体绑定契约](#combination-font-binding)核验真实family/weight/style，文案增长应调整行数、区域高度和净空，不默认缩字。样本为658px宽；值为视觉估计。二维码为可替换真实资产，示例不提供可扫码活动地址。

```css
.iv-nocturne { --vl-axis-width:52%; --vl-axis-height:1424px; --vl-axis-inset:54px; --vl-axis-pause:70px; --vl-visual-inset:14% 0 12% 40%; background:radial-gradient(ellipse 95% 13% at 58% 88%,#7794a9 0%,transparent 100%),radial-gradient(ellipse at 100% 20%,#365a85,transparent 60%),#080d1b; color:#f7f4ed; font-family:"Songti SC"; }
.iv-nocturne__english { font:400 79px "Bodoni 72"; margin:55px 0 16px; }
.iv-nocturne__rule { display:block; width:170px; height:1px; background:#d9bd7e; margin:14px 0; }
.iv-nocturne__label { color:#d9bd7e; font:24px Arial; }
```

```html
<section class="vl-invite-axis iv-nocturne"><div class="vl-invite-axis__visual"><img src="{{nocturne_glass}}" alt="" aria-hidden="true"></div><header class="vl-invite-axis__header"><p>品牌名称</p><p class="iv-nocturne__english">INVITATION</p><h1 style="font-size:88px;font-weight:400;margin:0">邀请函</h1><p style="color:#d9bd7e;font-size:28px">诚挚邀请您莅临</p></header><div class="vl-invite-axis__rail"><h2 style="font-size:38px;font-weight:400">年度私享会</h2><div><span class="iv-nocturne__label">TIME</span><i class="iv-nocturne__rule"></i><p style="font:60px Baskerville;margin:0">06/28</p><p style="font:24px Arial">18:00–21:00</p><p class="iv-nocturne__label">ADD</p><i class="iv-nocturne__rule"></i><p style="font-size:26px">城市会客厅<br>顶层宴会空间</p></div></div><footer class="vl-invite-axis__footer"><p style="font-size:24px;letter-spacing:5px">期待与您相聚<br>共同迎接新的时刻</p></footer></section>
```


<a id="combination.notice-blue-ticket"></a>

**原子布局对应**：[notice-ticket-sections](../layouts/notice-and-invitation.md#layout.sectioned-ticket)、[notice-fact-sections](../layouts/notice-and-invitation.md#layout.labeled-facts)、[notice-contact-footer](../layouts/notice-and-invitation.md#layout.contact-footer)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。

## 蓝色悬挂票据公告

产物：通知、公告；布局范围：整张单屏。邀请函仅在替换确认事实并重新校验阅读顺序后采用；喜报不可只换标题硬套。本轮未做整套视觉验收。

**选型策略**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

```json
{
  "artifact_tags": [
    "图6",
    "悬挂票据",
    "固定画布",
    "可编辑DOM",
    "三组标签说明",
    "独立二维码联络行"
  ],
  "dimensions": {
    "canvas": [
      658,
      1170
    ],
    "ticket": [
      62,
      69,
      534,
      893
    ],
    "upper_panel": [
      62,
      69,
      534,
      360
    ],
    "lower_panel": [
      62,
      429,
      534,
      533
    ],
    "footer": [
      112,
      1017,
      450,
      127
    ],
    "unit": "px"
  },
  "layout": {
    "structure": "背景纹理、悬挂横杆、双片票据、票内品牌与标题、分隔点线、三组标签正文、票外二维码信息行。",
    "reusable_atoms": [
      {
        "name": "悬挂容器",
        "description": "横杆置于卡片背后，卡片覆盖横杆中段；可承载通知、邀请函及活动票证，不依赖颜色或图片主题。"
      },
      {
        "name": "双区票据分隔",
        "description": "上区集中标题，下区容纳条目；共用分隔轴，左右对称内凹口与横向点线建立上下关联。"
      },
      {
        "name": "品牌—副标题—主标题栈",
        "description": "三个横向居中层级共享卡片中轴，可替换为主办方、活动名和邀请函标题。"
      },
      {
        "name": "标签与说明配对",
        "description": "左侧轻倾斜短标签位于正文上方，正文统一左缩进；三个同构条目按固定节距排列。"
      },
      {
        "name": "独立联络行",
        "description": "方形码、竖分隔线、三级文字组成横向信息行，与主卡片保持独立间距。"
      }
    ],
    "body_capacity": "正文每组宽420px，行高26px，预留至少78px三行空间；原图各组文案预计两行。正文不设隐藏溢出，装饰裁切只作用于空白背景片。"
  },
  "palette": {
    "background_base": "#438ff1",
    "subtitle_blue": "#5c9ff4",
    "paper": "#ffffff",
    "main_text": "#282828",
    "rail": "#183954",
    "footer_ink": "#103760",
    "perforation": "#b3b3b3",
    "tear_dots": "#3988d3"
  },
  "relationships": [
    {
      "type": "背景与容器",
      "description": "纹理覆盖658×1170画布，白票据在x=62至596区域遮挡纹理；横杆位于票据背后，仅两端与上沿可见，阴影向下投射。"
    },
    {
      "type": "容器与容器",
      "description": "上票据结束于y=429，下票据同轴接续；左右缺口最深处分别为x=85和573，蓝色点线贯穿缺口之间。下缘锯齿在y=948至962形成撕票轮廓。"
    },
    {
      "type": "素材与容器",
      "description": "品牌logo嵌于上票据内的品牌行，二维码不放入票据，而在票据下方独立信息行左侧；纹理素材仅承担背景，不包含标题或正文。"
    },
    {
      "type": "文字与素材",
      "description": "YOUR LOGO位于圆形logo右侧17px；二维码右侧18px后设置4px竖线，文字距竖线15px，互不覆盖。"
    },
    {
      "type": "文字与容器",
      "description": "副标题左右距票据57px，主标题使用更宽的480px居中区域；正文统一从全图x=119起排，标签稍向左伸至x约92，制造印章式层级。"
    }
  ],
  "safe_areas": [
    {
      "name": "背景与悬挂区",
      "rect": [
        0,
        0,
        658,
        64
      ],
      "rule": "保留顶部纹理及横杆上方呼吸区，不增加正文。"
    },
    {
      "name": "品牌行",
      "rect": [
        214,
        96,
        242,
        69
      ],
      "rule": "logo与品牌文本不可侵入下方y=168的灰色点线。"
    },
    {
      "name": "标题区",
      "rect": [
        89,
        203,
        480,
        203
      ],
      "rule": "主标题底部应止于缺口开始位置y=406之前；替换标题时须重新检查字宽。"
    },
    {
      "name": "正文区",
      "rect": [
        119,
        539,
        420,
        300
      ],
      "rule": "三组正文分别在y=539、686、829起排，实际第三组安全框见下一项；本区域为前两组主要排版范围，不覆盖印章。"
    },
    {
      "name": "各组正文安全框",
      "rects": [
        [
          119,
          539,
          420,
          78
        ],
        [
          119,
          686,
          420,
          78
        ],
        [
          119,
          829,
          420,
          78
        ]
      ],
      "rule": "每组最多按三行参考容量验收；增加文案须调整字号或组距，不裁字。"
    },
    {
      "name": "票据底边",
      "rect": [
        85,
        909,
        488,
        39
      ],
      "rule": "正文与锯齿之间留白，禁止文字伸入锯齿裁切带。"
    },
    {
      "name": "二维码与联络",
      "rect": [
        108,
        1017,
        450,
        127
      ],
      "rule": "二维码保留原图白底边界；生产替换码须自身含合规静区，底部保留26px画布余量。"
    }
  ],
  "fonts": [
    {
      "usage": "主标题、副标题、印章标签、联络标题",
      "family": "Source Han Sans CN",
      "weight": 700,
      "note": "已安装候选中选用较贴近的粗黑体；原图标题与印章字形更厚且可能有定制处理，不声称完全同款。"
    },
    {
      "usage": "正文",
      "family": "Source Han Sans SC",
      "weight": 400,
      "note": "22px、26px行高，保持可编辑与可读性。"
    },
    {
      "usage": "英文品牌、电话号码",
      "family": "Arial",
      "weight": 700
    }
  ],
  "texture": {
    "reference": "背景为多层斜向交叉刻线、压纹和蓝色明暗斑块；白票据整体近纯白。印章边线带轻微磨损。",
    "css_approximation": "白纸使用纯白CSS近似；印章用双层边框及虚线近似磨损，不是真实纸纹或真实印刷噪点。横杆与纸影亦为CSS近似。",
    "real_texture_generation_strategy": "从assets指定的右侧无文字蓝色背景窄条提取方向、频率与颗粒特征，离线进行纹理合成和多尺度克隆，生成658×1170无文字背景文件绑定background_texture；不得把原图整张直接作为背景，也不得将窄条直接拉伸充满画布。需要真实纸张微纹时另行离线生成低对比中性纤维纸纹，仅施加于空白纸片装饰层，不栅格化正文。"
  },
  "asset_strategy": {
    "default": "所有素材由本地槽位注入，不依赖外网。",
    "background_texture": "裁切框是原图纹理采样来源，不是最终背景尺寸；须先离线合成为658×1170。",
    "brand_logo": "独立裁取原图圆形标志，不将旁侧YOUR LOGO文字烘焙进素材。",
    "contact_qr": "独立裁取二维码含白底；原图示例码仅供视觉复核，生产应替换为已确认目标地址生成的二维码。",
    "editable_content": "所有标题、条目标签、正文、地址和电话均为DOM文本；复杂纹理、logo、二维码分别独立槽。"
  },
  "limits": [
    "稿定风景区、8月5日、09:00-17:30、免费实名预约、提前至少1天、入园证件规则、地址、电话及品牌均为参考图演示文案；生产必须绑定确认事实，不能视为真实公告。",
    "原图日期未给年份，不补写年份。",
    "原图标题及印章字重、切角和磨损无法凭已安装字体逐像素还原；本实现采用候选粗体和CSS边框近似。",
    "二维码裁图清晰度及可扫描性需要单独验证，不推断其目标链接。",
    "固定画布不提供响应式重排；更长文案需要重新分配组距或字号，不能用overflow:hidden裁切。",
    "纹理采样框仅为合成依据，不能保证未经合成处理的素材直接复用达到参考效果。"
  ]
}
```

```css
.notice-6{position:relative;width:658px;height:1170px;isolation:isolate;background:#438ff1;color:#282828;font-family:'Source Han Sans SC',Arial,sans-serif;font-weight:400}.notice-6 *{box-sizing:border-box}.notice-6 .n6-background{position:absolute;inset:0;width:658px;height:1170px;object-fit:cover;z-index:0}.notice-6 .n6-rail{position:absolute;left:36px;top:64px;width:586px;height:20px;border-radius:20px;background:#183954;box-shadow:0 9px 0 rgba(29,55,83,.42);z-index:1}.notice-6 .n6-ticket{position:absolute;left:62px;top:69px;width:534px;height:893px;z-index:2;filter:drop-shadow(0 17px 1px rgba(24,54,82,.42))}.notice-6 .n6-upper{position:absolute;left:0;top:0;width:534px;height:360px;border-radius:11px 11px 0 0;background:#fff;clip-path:polygon(0 0,100% 0,100% calc(100% - 23px),calc(100% - 23px) 100%,23px 100%,0 calc(100% - 23px))}.notice-6 .n6-lower{position:absolute;left:0;top:360px;width:534px;height:533px;background:#fff;clip-path:polygon(23px 0,calc(100% - 23px) 0,100% 23px,100% calc(100% - 14px),98.7% calc(100% - 7px),96.3% 100%,93.9% calc(100% - 14px),91.4% 100%,89% calc(100% - 14px),86.6% 100%,84.1% calc(100% - 14px),81.7% 100%,79.3% calc(100% - 14px),76.8% 100%,74.4% calc(100% - 14px),72% 100%,69.5% calc(100% - 14px),67.1% 100%,64.7% calc(100% - 14px),62.2% 100%,59.8% calc(100% - 14px),57.4% 100%,54.9% calc(100% - 14px),52.5% 100%,50% calc(100% - 14px),47.6% 100%,45.1% calc(100% - 14px),42.7% 100%,40.3% calc(100% - 14px),37.8% 100%,35.4% calc(100% - 14px),33% 100%,30.5% calc(100% - 14px),28.1% 100%,25.7% calc(100% - 14px),23.2% 100%,20.8% calc(100% - 14px),18.4% 100%,15.9% calc(100% - 14px),13.5% 100%,11.1% calc(100% - 14px),8.6% 100%,6.2% calc(100% - 14px),3.8% 100%,1.3% calc(100% - 14px),0 calc(100% - 7px),0 23px)}.notice-6 .n6-brand{position:absolute;left:159px;top:32px;height:59px;display:flex;align-items:center;gap:17px}.notice-6 .n6-logo{display:block;width:59px;height:59px;object-fit:contain}.notice-6 .n6-brand-text{font-family:Arial,sans-serif;font-size:27px;font-weight:700;white-space:nowrap}.notice-6 .n6-perforation{position:absolute;left:23px;top:99px;width:488px;height:6px;background:radial-gradient(circle,#b3b3b3 2.3px,transparent 2.7px) 0 0/16.3px 6px repeat-x}.notice-6 .n6-subtitle{position:absolute;left:57px;top:134px;width:420px;height:63px;margin:0;display:flex;align-items:center;justify-content:center;background:#5c9ff4;border:1px solid #5198ee;color:#fff;font-family:'Source Han Sans CN',sans-serif;font-size:42px;font-weight:700;line-height:1;letter-spacing:-2px;text-shadow:0 2px 0 rgba(43,112,186,.28)}.notice-6 .n6-title{position:absolute;left:27px;top:204px;width:480px;height:133px;margin:0;display:flex;align-items:center;justify-content:center;white-space:nowrap;font-family:'Source Han Sans CN',sans-serif;font-size:112px;font-weight:700;line-height:1;letter-spacing:-5px}.notice-6 .n6-tear-line{position:absolute;left:27px;top:357px;width:480px;height:6px;background:radial-gradient(circle,#3988d3 1.8px,transparent 2.2px) 0 0/8px 6px repeat-x;z-index:3}.notice-6 .n6-section{position:absolute;left:0;width:534px;height:142px}.notice-6 .n6-section-one{top:402px}.notice-6 .n6-section-two{top:549px}.notice-6 .n6-section-three{top:692px}.notice-6 .n6-stamp{position:absolute;left:31px;top:5px;width:151px;height:48px;margin:0;display:flex;align-items:center;justify-content:center;transform:rotate(-9deg);border:3px solid #333;border-radius:4px;outline:1px dashed #fff;outline-offset:-3px;font-family:'Source Han Sans CN',sans-serif;font-size:31px;font-weight:700;line-height:1;letter-spacing:-1.8px}.notice-6 .n6-stamp:before{content:'';position:absolute;inset:3px;border:1px solid #333;pointer-events:none}.notice-6 .n6-copy{position:absolute;left:57px;top:68px;width:420px;min-height:78px;margin:0;font-size:22px;line-height:26px;letter-spacing:-.4px;overflow:visible}.notice-6 .n6-footer{position:absolute;left:112px;top:1017px;width:450px;height:127px;z-index:2;display:flex;align-items:flex-start}.notice-6 .n6-qr{width:108px;height:108px;margin-top:10px;object-fit:contain;background:#fff}.notice-6 .n6-footer-rule{width:4px;height:127px;margin-left:18px;background:#113a68;flex:none}.notice-6 .n6-contact{margin-left:15px;padding-top:13px;white-space:nowrap}.notice-6 .n6-contact-title{margin:0 0 13px;font-family:'Source Han Sans CN',sans-serif;font-size:28px;font-weight:700;line-height:36px;letter-spacing:-1px;color:#103760}.notice-6 .n6-address{margin:0;color:#fff;font-family:'Source Han Sans CN',sans-serif;font-size:22px;font-weight:700;line-height:27px;letter-spacing:-.3px}.notice-6 .n6-phone{margin:0;color:#fff;font-family:Arial,sans-serif;font-size:26px;font-weight:700;line-height:29px}
```

```html
<div class="notice-6" aria-label="景区通知公告"><img class="n6-background" data-asset-slot="background_texture" src="{{background_texture}}" alt="" aria-hidden="true"><div class="n6-rail" aria-hidden="true"></div><main class="n6-ticket"><div class="n6-upper" aria-hidden="true"></div><div class="n6-lower" aria-hidden="true"></div><div class="n6-brand"><img class="n6-logo" data-asset-slot="brand_logo" src="{{brand_logo}}" alt="稿定设计"><span class="n6-brand-text">YOUR LOGO</span></div><div class="n6-perforation" aria-hidden="true"></div><p class="n6-subtitle" data-field="venue_name">稿定风景区</p><h1 class="n6-title">通知公告</h1><div class="n6-tear-line" aria-hidden="true"></div><section class="n6-section n6-section-one"><h2 class="n6-stamp">开放时间</h2><p class="n6-copy" data-field="opening_notice">为保障大家的安全出行，稿定风景区将于8月5日起，调整开放时间为09:00-17:30。</p></section><section class="n6-section n6-section-two"><h2 class="n6-stamp">预约指南</h2><p class="n6-copy" data-field="reservation_notice">景区实行免费实名制预约，需提前至少1天于官网预约。</p></section><section class="n6-section n6-section-three"><h2 class="n6-stamp">入园须知</h2><p class="n6-copy" data-field="entry_notice">游客入园须携带个人身份证，并出示预约码，按次序排队进入景区。</p></section></main><footer class="n6-footer"><img class="n6-qr" data-asset-slot="contact_qr" src="{{contact_qr}}" alt="扫码关注二维码"><div class="n6-footer-rule" aria-hidden="true"></div><div class="n6-contact"><p class="n6-contact-title" data-field="contact_heading">扫码关注&nbsp; 稿定景区</p><p class="n6-address" data-field="contact_address">厦门高林中路稿定大厦27楼</p><p class="n6-phone" data-field="contact_phone">0592-6666888</p></div></footer></div>
```

- `background_texture`：无正文蓝色交叉压纹采样；离线合成完整背景纹理后注入，不直接拉伸此窄条。
- `brand_logo`：圆形稿定设计标志，裁框不含右侧YOUR LOGO文字。
- `contact_qr`：底部独立二维码及原有白底边界，裁框不含右侧竖线和联络文字。

素材槽需绑定独立就绪资产；参考裁片只用于验证。准确正文使用DOM，示例日期、联系方式与品牌必须替换成确认事实；图7页脚黑方块不推断为有效二维码。字体绑定真实family/weight并核对字形，胡敬礼禁用，得意黑不作默认。程序纹理只能标为近似，不能声称原始纹理已提取。正式交付按主Skill路由展开为行内样式。


<a id="combination.notice-summer-notebook"></a>

**原子布局对应**：[notice-bound-letter](../layouts/notice-and-invitation.md#layout.bound-paper-stack)、[notice-fact-sections](../layouts/notice-and-invitation.md#layout.labeled-facts)、[notice-contact-footer](../layouts/notice-and-invitation.md#layout.contact-footer)。按原子读取几何和安全区，以下完整样本保留参考尺寸的局部覆盖；重新组装时用原子骨架，不重复叠加两套默认布局。 偏轴主视觉复用[单侧信息轴](../layouts/asymmetric-balance.md#layout.cross-column-axis)，标题错位复用[错落标题](../layouts/asymmetric-balance.md#layout.staggered-title)。

## 暑假装订纸通知

产物：通知、公告；布局范围：整张单屏。邀请函仅在替换确认事实并重新校验阅读顺序后采用；喜报不可只换标题硬套。本轮未做整套视觉验收。

**选型策略**：[公告通知视觉策略](../../../../references/style/coding/announcement-poster.md#notice-visual-css-routing)。

```json
{
  "artifact_tags": [
    "notice-7",
    "固定尺寸海报",
    "可编辑通知正文",
    "偏轴双层标题条",
    "人物跨层叠放",
    "装订纸容器",
    "药丸小标题",
    "独立底部联络行"
  ],
  "dimensions": {
    "width": 469,
    "height": 1024,
    "unit": "px",
    "canvas": "固定469×1024，不包含预览UI",
    "coordinate_origin": "原图左上角"
  },
  "layout": {
    "header": "顶部0–344px；左上品牌，112px起双层标题条，人物位于右上并覆盖标题右端。",
    "body": "白纸位于[37,344,396,557]；背后绿色纸片轻微旋转，顶部12枚装订环；白纸右下有突出折角。",
    "content": "引言位于[74,396,322,约78]；第一药丸标题[153,495,163,35]，日期框[58,543,354,36]；第二药丸标题[153,606,163,35]，说明框[58,657,354,至少213]。",
    "footer": "联络行独立置于白纸下方，左侧深色方块，右侧电话标识、热线说明、号码和公司名。",
    "reusable_atoms": [
      {
        "name": "偏轴双层标题条",
        "description": "主次标题分置两条轻微错位的矩形条，允许独立设定横向偏移和倾斜；可用于通知、邀请函，不依赖颜色和人物主题。"
      },
      {
        "name": "边缘跨层素材锚点",
        "description": "独立透明素材锚定容器右上，局部压住标题，正文安全区不被侵入；可替换为活动主视觉。"
      },
      {
        "name": "背衬与主纸双层容器",
        "description": "正向正文面板加轻微旋转的背衬，装订件和折角作为独立装饰层。"
      },
      {
        "name": "居中短标题加全宽说明框",
        "description": "短标题居中，内容框沿统一左右边界排列；适合日期、地点、注意事项与邀请说明。"
      },
      {
        "name": "分隔式要点列表",
        "description": "同一正文框内以虚线分隔、圆点引导条目，文本维持正常排版。"
      },
      {
        "name": "独立联络行",
        "description": "左侧方形媒体位，右侧紧凑联系方式及机构信息；与主正文容器分离。"
      }
    ]
  },
  "palette": {
    "background_top": "#ACEEFA",
    "background_middle": "#F4F8DD",
    "background_bottom": "#B9E334",
    "title_lime": "#CDF76B",
    "title_dark": "#252823",
    "paper": "#FFFFFF",
    "back_sheet": "#79C829",
    "content_panel": "#F0F7E0",
    "text": "#161616",
    "emphasis": "#EC6400",
    "divider": "#83B752"
  },
  "relationships": [
    {
      "type": "背景与容器",
      "description": "全画布渐变在最底层；绿色背衬位于渐变之上、白纸之下；白纸承载所有正文，不使用原图正文截图。"
    },
    {
      "type": "素材与容器",
      "description": "人物保持原图[262,4,207,341]锚点，位于标题条上方，鞋底在白纸顶部附近结束；装订环覆盖白纸上边缘，彼此独立于正文。"
    },
    {
      "type": "文字与素材",
      "description": "中文标题保持在左侧主要可视区，人物遮住标题条右端及部分英文是参考图的叠放关系；引言起始高度396px，避开人物和装订环。"
    },
    {
      "type": "文字与容器",
      "description": "引言左右内缩37px；日期框与说明框左右内缩21px；说明框文字再内缩21px，段落、虚线及圆点均在框内排版。"
    },
    {
      "type": "底部媒体与文字",
      "description": "左侧方形位和右侧联络信息保留12px间距；电话号码和机构名为DOM文本，不合并进图像。"
    }
  ],
  "safe_areas": [
    {
      "target": "背景与主容器",
      "region": [
        37,
        344,
        396,
        557
      ],
      "rule": "白纸主体左右各约36px画布留白；背衬可越出纸边，不允许覆盖文字。"
    },
    {
      "target": "人物素材",
      "region": [
        262,
        4,
        207,
        341
      ],
      "rule": "只能参与顶部标题叠放；不得向下侵入396px起的引言。"
    },
    {
      "target": "装订区",
      "region": [
        49,
        334,
        372,
        42
      ],
      "rule": "装订装饰占用纸顶区域，正文与装订最低点保留约20px。"
    },
    {
      "target": "引言",
      "region": [
        74,
        396,
        322,
        83
      ],
      "rule": "完整显示三行左右的参考引言，不用overflow:hidden裁字。"
    },
    {
      "target": "正文说明",
      "region": [
        79,
        675,
        312,
        179
      ],
      "rule": "正文自然换行；说明框使用min-height，原文排完后距白纸底部约31px。"
    },
    {
      "target": "底部联络行",
      "region": [
        72,
        929,
        336,
        52
      ],
      "rule": "机构名保持在画布内，整体距底边约43px；若生产置入二维码，应把所需静区包含在媒体资源内并重新校验可扫性。"
    }
  ],
  "fonts": [
    {
      "usage": "暑假、放假通知",
      "family": "Source Han Sans CN",
      "weight": 700,
      "treatment": "负字距与skew(-10deg)近似原图粗黑斜体标题。",
      "limitation": "为已安装候选中的近似，不声称与原图定制标题字形相同。"
    },
    {
      "usage": "正文、药丸标题、机构名",
      "family": "Source Han Sans SC",
      "weight": 400,
      "treatment": "正文14–16px，小标题20px。"
    },
    {
      "usage": "英文与电话号码",
      "family": "Arial",
      "weight": 400,
      "treatment": "顶部英文使用italic，底部号码20px。"
    }
  ],
  "texture": {
    "css_approximation": "白纸用极低透明度重复细线近似轻微纸面质感；背景以CSS渐变近似，装订环以边框曲线近似。以上均非原图真实纹理。",
    "real_texture_strategy": "如需真实纸纹，从原图白纸无文字区域[43,385,25,240]取样，去除亮度渐变与阴影，离线进行无缝扩展和低对比归一化，生成本地透明纸纹小图；仅叠加到.paper，不生成或烘焙任何正文、标题及整张海报。"
  },
  "asset_strategy": {
    "default": "图片均由本地资产槽注入，不依赖外网；文字、色块、装订环、折角、渐变为DOM/CSS。",
    "student_illustration": "给出的矩形是原图人物整体包围框。人物与英文和标题已有重叠，矩形直裁不可直接使用：需在该坐标框内提取人物、书本、背包和鞋的精确前景蒙版，清除所有背景及标题文字，输出同尺寸透明PNG。最终可见素材不得含旁边正文。",
    "brand_logo": "真实品牌标识独立裁切，不用字体假造；生产应替换成有权使用的品牌资产。",
    "phone_icon": "仅截取电话图标，不带邻近热线文案。",
    "qr": "原图[72,929,51,50]仅能确认深色实心方块，未见可识别二维码，故以CSS方块忠实保留，不虚构二维码。生产需要二维码时，将其替换为<img class=\"qr\" data-asset-slot=\"contact_qr\" src=\"{{contact_qr}}\" alt=\"联系二维码\">，且由确认后的链接离线生成；该新素材不是原图裁切资产。"
  },
  "limits": [
    "仅执行图7；不套用其他图的票据、爆炸标题或竖排公告结构。",
    "2025年及日期区间是参考图可读文案，并非当前有效放假事实；生产必须绑定已确认的机构、年份、日期和通知内容。",
    "152-XXXX-8888与众图网网络科技有限公司属于参考演示信息；不可作为真实热线或发布主体直接投产。",
    "底部极小英文按可辨内容转录为NATIONAL UNIFIED FREE SERVICE HOTLINE，发布前宜以源文件复核。",
    "标题字形、装订环与折角为CSS近似，不保证与原图逐像素一致。",
    "人物槽必须经过前景分离；使用未经去背景的矩形裁切会把原图文字带入，属于不合格资产。",
    "正文区域按参考全文保留足够高度，未使用overflow:hidden；替换为明显更长文案时需重新校验分行、扩展正文布局或精简经确认文案，不能裁字。",
    "低分辨率原图无法恢复高清人物细节和真实纸纹；高分辨率生产需取得对应授权原素材。",
    "固定画布不自适应重排；如外部缩放，应整体等比缩放。"
  ]
}
```

```css
.notice-7{position:relative;width:469px;height:1024px;isolation:isolate;background:linear-gradient(180deg,#aceefa 0%,#e8f9fb 35%,#f4f8dd 58%,#b9e334 100%);color:#161616;font-family:'Source Han Sans SC',Arial,sans-serif;font-weight:400}.notice-7 *{box-sizing:border-box}.notice-7 .corner{position:absolute;left:0;top:0;width:130px;height:78px;background:#fff;border-radius:0 0 105px 0}.notice-7 .logo{position:absolute;left:48px;top:47px;width:84px;height:39px;object-fit:contain}.notice-7 .title-top{position:absolute;left:49px;top:112px;width:318px;height:87px;background:#cdf76b;transform:rotate(.15deg)}.notice-7 .summer{position:absolute;left:19px;top:1px;margin:0;font-family:'Source Han Sans CN',sans-serif;font-size:61px;font-weight:700;line-height:1.32;letter-spacing:-4px;transform:skew(-10deg)}.notice-7 .english{position:absolute;left:147px;top:24px;font-family:Arial,sans-serif;font-style:italic;font-size:22px;line-height:24px}.notice-7 .title-main{position:absolute;left:41px;top:198px;width:313px;height:87px;background:#252823;border:1px solid #111;transform:rotate(-.2deg)}.notice-7 .title-main h1{margin:3px 0 0 21px;color:#d1fa79;font-family:'Source Han Sans CN',sans-serif;font-size:60px;font-weight:700;letter-spacing:-3px;line-height:78px;white-space:nowrap;transform:skew(-10deg)}.notice-7 .student{position:absolute;left:262px;top:4px;width:207px;height:341px;object-fit:contain;z-index:4}.notice-7 .back-sheet{position:absolute;left:38px;top:344px;width:395px;height:557px;background:#79c829;transform:rotate(-3.2deg);z-index:1}.notice-7 .paper{position:absolute;left:37px;top:344px;width:396px;height:557px;background:#fff;box-shadow:2px 2px 3px #35680055;z-index:2}.notice-7 .paper:before{content:'';position:absolute;inset:0;pointer-events:none;opacity:.035;background-image:repeating-linear-gradient(0deg,#777 0,#777 .35px,transparent .35px,transparent 3px)}.notice-7 .paper:after{content:'';position:absolute;right:39px;bottom:-37px;width:61px;height:39px;background:#fff;clip-path:polygon(0 0,72% 0,100% 100%);filter:drop-shadow(2px 2px 1px #42701b55)}.notice-7 .fold-shadow{position:absolute;left:350px;top:887px;width:60px;height:47px;background:#7ec92f;clip-path:polygon(0 0,77% 0,100% 100%);z-index:1}.notice-7 .binding{position:absolute;left:14px;top:-9px;display:flex;gap:3px;height:40px;z-index:3}.notice-7 .ring{position:relative;width:28px;height:35px;border:2px solid #4b9f0e;border-left-color:transparent;border-radius:50%;transform:rotate(-19deg)}.notice-7 .ring:after{content:'';position:absolute;left:1px;bottom:-3px;width:11px;height:8px;border-radius:50%;background:#6b963844;box-shadow:0 2px 2px #50751733}.notice-7 .intro{position:absolute;left:37px;top:52px;width:322px;margin:0;font-size:16px;line-height:26px;text-indent:2em}.notice-7 .pill{position:absolute;left:116px;width:163px;height:35px;margin:0;border-radius:22px;background:#c8f46b;display:flex;align-items:center;justify-content:center;gap:17px;font-size:20px;line-height:35px;font-weight:400;box-shadow:inset 0 0 0 1px #bce95066}.notice-7 .pill:before,.notice-7 .pill:after{content:'';width:9px;height:9px;border-radius:50%;background:#fff;flex:none}.notice-7 .time-title{top:151px}.notice-7 .time-box{position:absolute;left:21px;top:199px;width:354px;min-height:36px;margin:0;padding:6px 12px;border-radius:13px;background:#f1f7e1;text-align:center;font-size:16px;line-height:24px}.notice-7 .notes-title{top:262px}.notice-7 .notes-box{position:absolute;left:21px;top:313px;width:354px;min-height:213px;padding:18px 21px 16px;background:#f0f7e0;border-radius:14px;font-size:14px;line-height:22px}.notice-7 .notes-box p{margin:0}.notice-7 .notes-box strong{font-weight:400;color:#ec6400}.notice-7 .notes-box ul{list-style:none;margin:10px 0 0;padding:0}.notice-7 .notes-box li{position:relative;margin:0;padding:10px 0 9px 15px;border-top:1px dashed #83b752}.notice-7 .notes-box li:last-child{padding-bottom:0}.notice-7 .notes-box li:before{content:'';position:absolute;left:1px;top:18px;width:6px;height:6px;background:#f38a21;border-radius:50%}.notice-7 .footer{position:absolute;left:72px;top:929px;width:336px;height:52px;display:flex;align-items:flex-start;gap:12px;z-index:3}.notice-7 .qr-placeholder{width:51px;height:50px;background:#252728;border:1px solid #121717;flex:none}.notice-7 .qr{display:block;width:51px;height:50px;object-fit:contain;flex:none}.notice-7 .contact{padding-top:4px;flex:1;min-width:0}.notice-7 .phone-row{display:flex;align-items:center;gap:4px;white-space:nowrap}.notice-7 .phone-icon{width:18px;height:21px;object-fit:contain;flex:none}.notice-7 .phone-caption{display:flex;flex-direction:column;line-height:11px}.notice-7 .phone-caption small{font-family:Arial,sans-serif;font-size:5px;letter-spacing:-.1px}.notice-7 .phone-caption span{font-size:11px;letter-spacing:-.3px}.notice-7 .phone-number{font-family:'Arial',sans-serif;font-size:20px;line-height:22px;letter-spacing:-.8px}.notice-7 .company{margin:3px 0 0;font-size:14px;line-height:18px;white-space:nowrap;letter-spacing:.3px}
```

```html
<div class="notice-7" role="article" aria-label="暑假放假通知"><div class="corner" aria-hidden="true"></div><img class="logo" data-asset-slot="brand_logo" src="{{brand_logo}}" alt="众图网 精品素材·每日更新"><div class="title-top"><p class="summer">暑假</p><div class="english">SUMMER<br>VACATION</div></div><div class="title-main"><h1>放假通知</h1></div><img class="student" data-asset-slot="student_illustration" src="{{student_illustration}}" alt="背书包、抱书挥手的学生插画"><div class="back-sheet" aria-hidden="true"></div><div class="fold-shadow" aria-hidden="true"></div><section class="paper" aria-label="通知正文"><div class="binding" aria-hidden="true"><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i><i class="ring"></i></div><p class="intro">我们即将迎来2025年的暑假，为做好暑假安全工作，度过愉快的暑假，就我校暑假安排做出如下通知:</p><h2 class="pill time-title">放假时间</h2><p class="time-box">2025年7月5日-8月30日</p><h2 class="pill notes-title">注意事项</h2><div class="notes-box"><p>为了孩子的安全，请家长在暑假期间对孩子加强<strong>安全教育</strong>和<strong>自我保护意识</strong>，并配合做好以下几点:</p><ul><li>请注意别让孩子玩水、火、气、电等危险的东西<br>不要把孩子独留在家；外出时注意交通安全。</li><li>请科学合理的安排一天生活，注意动静交替，带领孩子坚持身体锻炼、参加各项有意义的活动。</li></ul></div></section><footer class="footer"><div class="qr-placeholder" aria-label="原图深色方块，未显示可识别二维码"></div><div class="contact"><div class="phone-row"><img class="phone-icon" data-asset-slot="phone_icon" src="{{phone_icon}}" alt="电话"><div class="phone-caption"><small>NATIONAL UNIFIED FREE SERVICE HOTLINE</small><span>全国统一免费服务热线:</span></div><span class="phone-number">152-XXXX-8888</span></div><p class="company">众 / 图 / 网 / 网 / 络 / 科 / 技 / 有 / 限 / 公 / 司</p></div></footer></div>
```

- `brand_logo`：左上众图网真实logo及其标语，局部独立裁切，不含通知正文。
- `student_illustration`：右上学生、书本与背包插画的原图定位包围框；必须抠出透明前景，剔除框内背景及被叠压的标题文字，不可直接矩形贴图。
- `phone_icon`：底部独立电话标识，仅图标，不包含相邻热线说明和号码。

素材槽需绑定独立就绪资产；参考裁片只用于验证。准确正文使用DOM，示例日期、联系方式与品牌必须替换成确认事实；图7页脚黑方块不推断为有效二维码。字体绑定真实family/weight并核对字形，胡敬礼禁用，得意黑不作默认。程序纹理只能标为近似，不能声称原始纹理已提取。正式交付按主Skill路由展开为行内样式。


<a id="combinations.assembly"></a>

## 两种使用方式

风格标签：通用（共用实现或组合规则，非独立风格预设）。

**快速复用**：先核对已选图文关系确实需要该载体，再按 recipe 的 `template` 和 `selector` 提取完整 article，按真实内容重排并应用已锁定参数；需要开放排字时只取相关原子。不能先复制卡片再把内容拆成相同数量的格子。原子代码用于理解或修改实现，不必每次重编译。

组合提供参考关系和实现，不替代品类决策。逐项区分继承的布局、配色、材质与影像：只借拼贴布局或纸纹时，不连带继承米黄底、照片数量、卡片、阴影或装饰字。整页背景遵守本次锁定配色，局部衬纸保留局部范围；固定列数、尺寸和角度只适用于原示例的内容量。用户明确复刻时保留锁定特征，仍检查真实文字是否容得下。

**原子组装**：读取 shapes 的结构、layouts 的内容样式、surfaces 共用层与选中材质、colors 的颜色。代码合并建议顺序为 layouts → shapes → colors → surfaces；同一节点的几何声明和表面声明分别保留。需要载体时分别选择形状与材质，圆角按已选边缘语言增加 `.vl-rounded`，不默认启用。选中的局部或预设覆盖最后应用。

根节点保持 position:relative、container-type:inline-size；有职责的 shadow/back 在底层，edge 在其上，surface 再上，正文和页签在最上；未启用投影时不补画影层。材质透明度不作用于根节点或正文。装饰不拦截交互；复制实例后重新分配 data-layer-id。

渐变按作用对象分别组装：章节色场使用逐色标颜色与透明度，局部光场单独绑定位置和强度，图片退场使用图片自身 Alpha 蒙版；文字与图表保持清晰独立。仅对已选的安全空场做图片渐隐，不用于遮盖不相容场景的结构接缝。图像型章节组合仍依赖实际摄影／渲染素材，不等于完整页面复刻模板。

正式 HTML 需要把伪元素展开为实际节点并将样式行内化，再按 [SVG 随包内嵌步骤](../README.md#svg-assets) 将 asset: 短引用替换为内嵌资源。模板属于组装源，不能跳过资源步骤直接交付；最终不在运行时引入 Markdown、CSS、catalog 或 assets 文件。参数优先级沿用 [HTML 组装协议](../../../../references/workflow/html-assembly.md)。


<a id="recipe.common"></a>

## 六个示例共用的局部覆盖

风格标签：通用（共用实现或组合规则，非独立风格预设）。

这些值用于保留当前示例的尺度，不是全局锁定值。其他视觉参数来自各原子文件。

```json
{
  "root_style": {
    "width": "100%",
    "min-height": "236px"
  },
  "overrides": {
    "--vl-tab-height": "30px",
    "--vl-slope": "32px",
    "--vl-radius": "18px",
    "--vl-padding": "26px",
    "--vl-title-size": "30px",
    "--vl-title-leading": "42px",
    "--vl-title-gap-before": "14px",
    "--vl-title-gap-after": "8px",
    "--vl-body-size": "14px",
    "--vl-body-leading": "26px"
  },
  "slot_styles": {
    "body": {
      "white-space": "pre-line"
    }
  }
}
```


<a id="combination-font-binding"></a>

## 组合字体与关系的读取约定

每条组合的“关系与字体复核”与原有参数表一起读取。配方只描述字体角色、视觉重量、对比、姿态与搭配关系，不能判定资源可用性，也不能证明整张参考图已完成字体提取；通用组件只提供角色起点，不能反推原图。需要具体候选时从 [字体推荐入口](../../../../references/rendering/font-recommendation-list.md) 保留本次参考图的可见字形约束，并用目标文案试排；精选清单不是封闭白名单，查询结果只表示候选、缺口和诊断。组合数不是原图数，原“复用落点／覆盖边界”表中的引用仍不代表每张来源已经完整提取。以下是配方级关系复核，不是所有历史成品的逐像素或渲染验收。

本次字体候选依据 2026-09-12 本地真实文件的 family、OS/2 weight 和代表性字样检查。它们不是对参考原字体的鉴定；“本地存在可试排”不等于许可已通过、全部目标文字已覆盖或远端 `artifact-preview` 已装载。配方用于正式 HTML 时，视觉候选确定后仍须执行 [字体资源与执行契约](../../../../references/rendering/font-family-library.md)，用目标环境真实 family／face／weight 回读并核验许可、目标字形覆盖与 Web 加载，不允许浏览器静默回退；用户锁定精确字体而门禁失败时必须请求确认。配方用于 pure-image 时只借用角色、重量、对比与搭配建议，不进入 HTML 资源门禁，也不承诺精确 family。以下本地路径是核验位置，不是远程 URL，也不将系统字体复制入包。

| 精确 family | 本次核验字重／样式 | 本地文件定位与边界 |
|---|---|---|
| Source Han Sans | 100、300、350、400、500、700、900，直立 | `~/Library/Fonts/SourceHanSans-*.otf`；已查到 ExtraLight／Light／Normal／Regular／Medium／Bold／Heavy，各是实际文件；不要混写成缺少Heavy的Source Han Sans SC |
| Source Han Sans SC | 300 Light，直立；本例已实渲染 | `~/Library/Fonts/SourceHanSansSC-Light.OTF`；真实face为SourceHanSansSC-Light，与Source Han Sans分开绑定，不由这一字面推断其他字重 |
| Alibaba PuHuiTi 2.0 | 250、300、400、500、600、700、800、900，直立 | `~/Library/Fonts/AlibabaPuHuiTi-2-*.ttf`；以2.0文件为准，文件名75 SemiBold对应CSS600；105 Heavy字形覆盖少于其他字重，逐字检查。目录ID chinese-0026-2-0-3-0的非标许可按当前用途核验 |
| Songti SC | 300、400、700、900，直立 | 系统 `Supplemental/Songti.ttc` 中SC字面；900的字符覆盖少于400/700，缺字时明确改用700并复排，不能伪粗 |
| Baskerville | 400、600、700及对应真实Italic | 系统 `Supplemental/Baskerville.ttc`；只承担拉丁和数字，不用作中文回退 |
| Bodoni 72 | 400 Book、400 Book Italic、700 Bold | 系统 `Supplemental/Bodoni 72.ttc`；视觉细不表示存在300字重 |
| DIN Condensed | 700，直立 | 系统 `Supplemental/DIN Condensed Bold.ttf`；短英文／数字，不能凭英文窄字把中文压扁 |
| Impact | 400，直立粗窄字 | 系统 `Supplemental/Impact.ttf`；视觉粗不改写成700 |
| Arial | 400、700；400 Italic及700 Bold Italic真字形已核验 | 系统 `Supplemental/Arial.ttf`、`Arial Bold.ttf`、`Arial Italic.ttf`、`Arial Bold Italic.ttf`；作为准确拉丁小字与数字，局部粗斜体短签名绑定Arial-BoldItalicMT，不合成斜体 |
| Kodchasan | 300、400、500、600、700及真实Italic | `~/Library/Fonts/Kodchasan.ttc`；玩具感短英文，不能承载中文 |
| Chalkboard SE | 400 Regular、700 Bold | 系统 `Supplemental/ChalkboardSE.ttc`；400另有Light字面，本表仅指定Regular；手写英文，不承担中文 |
| JiangChengLvDongHei | 700，直立但字面起伏 | `~/Library/Fonts/江城律动黑.ttf`；已看代表字样，当前缺许可证据，作为近形候选而非已准出字体 |
| yuweij | 500，Medium | `~/Library/Fonts/禹卫书法行书简体.ttf`；本地笔势候选，许可待核；不假定原图书法就是此字体 |
| Feibo Zheng Dots | 400，Regular | `~/Library/Fonts/飞波正点体V2.1版本.ttf`；本地毛笔候选，许可待核，定制字组仍有差异 |
| Smiley Sans | 400，Oblique | `~/Library/Fonts/SmileySans-Oblique-2.ttf`；同机另有OTF，实际选择只绑定一个版本。不声明700/900；倾斜窄字只在参考匹配时采用 |

上述系统路径前缀为 `/System/Library/Fonts/`，用户路径 `~` 为当前用户目录。文件定位仅供复查；生产时记录所选文件的真实绝对路径和版本。实际方案通常最多两个家族，表中跨语言、书法与章节候选是按需取舍，不要求全部加载。正文没有理由就不叠纹理／描边；标题字形的斜、窄、圆、粗必须有本条依据。

每条先锁定字形和角色，再核验字体。建议字号、行高仍读取本条原参数，以其声明的1080px或375px基准换算；不混用两个尺度。本节具体字重优先于原表“粗体／细体”等视觉描述；示例CSS的Arial／PingFang及通用font-weight是骨架值，不是字体绑定完成。将所选精确family、真实weight、style、字距、行高写入对应文字元素后，重测行宽与换行。若最贴近候选受限，记录替代及损失的字形特征，不能静默换得意黑或把“字体存在”写成“还原完成”。
