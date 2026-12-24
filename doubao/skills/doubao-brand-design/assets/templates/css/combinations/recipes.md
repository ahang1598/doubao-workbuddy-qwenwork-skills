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


<a id="combination.clear-light"></a>

## 清透光感面板

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 光感底与半透明面板分层；本条是局部容器，不推断整页背景。 |
| 图片／装饰素材 | 图标／缩图在内容区独立占位；反射层只装饰壳体。 |
| 文字归属与阅读顺序 | 标题、说明、动作在面板内按阅读流排列，不继承壳体透明度。 |
| 页面／容器／素材安全区 | 页面遵守所属章节边距；面板扣除边缘高光；图标不侵入字行。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 600 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 500 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Arial 400／700，数字与单位同组 |

匹配依据与边界：中性清透面板没有唯一原图字体；依据内容选平直、开放字腔，不自动用斜体。


风格标签：通用。

先取 recipe，再依次应用 presets，最后叠加用户要求的局部参数。

```json
{
  "id": "combination.clear-light",
  "kind": "combination",
  "label": "清透光感面板",
  "tags": [
    "清透光感面板",
    "组合"
  ],
  "recipe": "recipe.rounded-glass",
  "presets": [
    "palette.aqua-lime",
    "layout.airy"
  ]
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

以上引用均可按 catalog 定位到具体参数；色彩为视觉估计，未将原图品牌、文案或数据做成模板默认内容。


<a id="combination.luminous-sphere"></a>

## 球面玻璃与立体字组合

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 背景与球壳分别承担色场、反光；不是通用满页玻璃。 |
| 图片／装饰素材 | shell、shine及星光分别定位，真实曲面折射仍属素材。 |
| 文字归属与阅读顺序 | 标题居球面前的可读区域，挤出字与正面字同源；小字不做挤出。 |
| 页面／容器／素材安全区 | 页面按所属布局；圆形内部安全区扣除弧缘与高光；星光不压字腔。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 900 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 700 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Kodchasan 700，数字沿标题家族 |

匹配依据与边界：较宽厚的展示笔画接近体积字起点，不能冒充原图球面变形字。


风格标签：通用。

对应蓝色圆形主题徽章。轮廓、壳体、弧形高光和字面分开读取：

```json
{
  "id": "combination.luminous-sphere",
  "kind": "combination",
  "components": [
    "shape.badge",
    "material.sphere-glass",
    "surface.type-relief",
    "color.gradient",
    "text.paint"
  ],
  "bindings": [
    {
      "element_role": "badge",
      "ref": "shape.badge",
      "overrides": {
        "--vl-badge-size": "128px"
      }
    },
    {
      "element_role": "shell",
      "ref": "material.sphere-glass",
      "overrides": {
        "--vl-sphere-tint": "#1679c4",
        "--vl-sphere-alpha": ".50",
        "--vl-sphere-shine": ".85"
      }
    },
    {
      "element_role": "title",
      "ref": "surface.type-relief",
      "overrides": {
        "--vl-text-depth-x": "2px",
        "--vl-text-depth-y": "3px",
        "--vl-text-side-color": "#084779"
      }
    },
    {
      "element_role": "title-face",
      "ref": "text.paint",
      "overrides": {
        "--vl-gradient-stops": "#baf1ff 0%,#43bbee 48%,#1573bb 100%"
      }
    }
  ]
}
```

标题用真实文字，两层必须同源。徽章壳体用独立 shell / shine span，字面填充用 linear + text-paint，侧面用 type-relief。不要把 sphere 的透明度应用到整组文字。默认只做视觉近似；原参考的定制字形、球面变形和不均匀折射仍未复现。

## 补查后的覆盖边界

| 已提供参考中的特征 | 对应实现 | 当前边界 |
|---|---|---|
| 粉色手作布面、缝线、弧形店名 | 经纬织纹 + 规则缝线 + text.arc | 手绘动物、真实纤维毛边为素材；字形按真实字体决定 |
| 青绿文件夹与活动面板 | 原文件夹／圆角 + 玻璃／塑料 + 通用渐变 | 立体图标为素材 |
| Aha 纸本长页与春日信件 | 轻纸纹、章节流、网格、邮票／撕边 | 插画、照片和特殊品牌字形不转成通用 CSS |
| 糕点章节的拱顶、暖金纸面 | 拱顶面板 + 暖金配色／渐变 | 食品、礼盒、木桌为素材 |
| 蓝色圆形主题徽章 | 球面玻璃 + 文字挤出／填色 | 近似球面高光，不是真实折射或变形字形 |
| 夹着纸片的蓝白绳与粉色夹子 | 衬纸／拼贴 + 双色绳 + 简化夹子 | 近似直绳与二维夹具；鱼袋、绳结、真实夹口仍为素材 |
| 金色标题、渐变透明说明区 | 通用逐色标渐变 + 填字／反光带 | 油滴、丝绸、金属倒影和三维金字塔仍为图像 |

覆盖以实际代码和参数为准。“近似”保留了可编辑的视觉机制，不表示参考的所有细节都已经封装。SVG 的内部几何参数与 CSS 外层参数分别记录，不能仅凭改名或颜色宣称新增材质能力。

球面徽章旁的细小星光可按需读取 [四角星芒](../shapes/organic-shapes.md#shape.sparkle)，尺寸和腰部内收独立调整，不合并进玻璃材质。


<a id="combination.science-blue-white"></a>

## 蓝白科研信息组合

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 白信息章与蓝主场交替；网格退后，图表面保持干净。 |
| 图片／装饰素材 | 产品与上升动线共享主场；分子／骨骼图在机理章，比较栏使用独立真实资产。 |
| 文字归属与阅读顺序 | 眉线统一章节轴；主副标题左对齐；标注邻接机理节点，双栏按同一指标行对齐。 |
| 页面／容器／素材安全区 | 沿已有84px文字边距试排；比较卡扣内距；轨迹不穿字，保护产品标签、结构端点及数字。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 700 |
| 章节／卖点题 | Source Han Sans 500 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Source Han Sans 300用于轻大数字；参数400，强调700 |

匹配依据与边界：端正中粗黑体与参考信息秩序接近；不用得意黑的斜向字面。


风格标签：一级：理性信息风。

参数以 1080px 成品宽度试排，全部为视觉近似。展示板底色、外框投影、并排陈列不进入页面预设；最终成品是单条连续长页。下表用于规划 HTML 实现，不规定固定章节数，准确文案、数据和认证来自本次任务资料。

归属依据：蓝白交替、重复章节眉线、清晰比较栏和信息标注共同形成理性信息秩序；橙色与分子图本身不单独决定风格。

| 作用对象 | 复用实现 | 本组合起始参数 |
|---|---|---|
| 全页颜色 | [科研蓝白橙](../colors/calm-and-rational.md#palette.science-blue-orange) | light / dark 按章节切换；两种状态不叠加 |
| Hero | [主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.65–1.9，先试 1.75；1080 宽对应 1890 高；产品与上升动线共享舞台 |
| 标题与眉线 | [章节眉线](../layouts/layout-and-type.md#layout.section-masthead) | 两侧 84px；标题 80px/1.15，副标题 64px/1.2；眉线后 42px |
| 双栏比较 | [网格](../layouts/grid-and-alignment.md#layout.evidence-grid) | ratio=`1.25fr 1fr`；gap=30px；每项以同一行网格对齐，不独立堆两个失配列表 |
| 参数数字 | [数字单位](../layouts/layout-and-type.md#text.metric-unit) | size=112px；unit=48px；说明=30px；数值准确，不能照抄参考 |
| 成分机理段 | [图像标注](../layouts/grid-and-alignment.md#layout.annotated-figure) | 中图保持完整；标注 28px，线 36px；图中物件、箭头端点按实际资产校准 |
| 深蓝场景底 | [渐变](../colors/palettes.md#color.gradient) | angle=180deg；stops 使用 dark 配色；不要叠透明黑遮罩压暗全图 |
| 辅助光场 | [弥散](../surfaces/diffuse-light.md#surface.diffuse-field) | color=#b6dcff，opacity=.16，x=70%，y=72%，width=75%，height=45% |
| 场景出口 | [图片淡出](../surfaces/diffuse-light.md#surface.image-fade) | 仅安全空场使用；信息白区可以直接换章，不强求全部软接 |

可选背景细网格是两层正交线性渐变，共用一份声明，不新增纹理 SVG：

```css
.vl-science-guide { position:absolute; inset:0; pointer-events:none; opacity:var(--vl-guide-alpha,.07); background-image:linear-gradient(to right,var(--vl-guide-color,#fff) 1px,transparent 1px),linear-gradient(to bottom,var(--vl-guide-color,#fff) 1px,transparent 1px); background-size:var(--vl-guide-step,64px) var(--vl-guide-step,64px); }
```

guide 放章节背景之上、主体和文字之下；浅底时 line-color=#164d96、alpha=.045。参数表和真实图表优先保持纯净底色。比较面板复用普通圆角，主列蓝底白字，次列灰白底深字，颜色差异作用于面板而非降低整列透明度。顶端商品可破框，但为商品与首行文案预留净距。

原案例素材包括产品及包装、成长剪影、分子／骨骼机理图和立体绕行箭头，仅用于说明来源，不是本组合必需资产。当前素材由 Brief 的内容与证据决定，不因采用蓝白布局而新增医学结构或箭头。CSS 负责布局和信息，不重建真实三维折射或医学结构；图表应以真实数据生成，参考图中的证书和数值不做默认内容。


<a id="combination.botanical-green-gold"></a>

## 植萃绿金感官组合

组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 奶白、草绿、深绿按章形成场景底；光场与白色证据板独立。 |
| 图片／装饰素材 | 食材／产品／猫等占感官主场，液滴与机理图承担局部说明，不套满页玻璃。 |
| 文字归属与阅读顺序 | 大标题在图上方净空，双指标并列；科研标注靠近对象，证据板正文独立。 |
| 页面／容器／素材安全区 | 标题沿72px边距起排；白板扣内距；保护主体识别面、食材边缘与图表数字，渐隐只过空场。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 700 |
| 章节／卖点题 | Source Han Sans 500 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Source Han Sans 300用于轻指标，400用于单位 |

匹配依据与边界：字面宽松端正，标题靠字重和尺度建立力度；金色细数字不能用浓重斜体代替。


风格标签：通用。

参数以 1080px 成品宽度试排，全部为视觉近似。展示板底色、外框投影、并排陈列不进入页面预设；最终成品是单条连续长页。下表用于规划 HTML 实现，不规定固定章节数，准确文案、数据和认证来自本次任务资料。

本组结合自然场景、感官特写与科研图像，没有稳定单一风格归属，保持通用；按具体画面选择整体风格，不新增混合风格大类。

| 作用对象 | 复用实现 | 本组合起始参数 |
|---|---|---|
| 章节颜色 | [植萃绿金](../colors/fresh-and-natural.md#palette.botanical-green-gold) | 奶白、草绿、墨绿按内容切换；金色为次级强调 |
| Hero 与感官特写 | [主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.7–2.0，先试 1.8；1080 宽对应 1944 高；主体和环境共同占位 |
| 标题区 | [宽松文字](../layouts/layout-and-type.md#layout.airy) | 主标题 108px/1.12，副标题 62px/1.2；两侧 72px；标题不压主体识别面 |
| 并列大数字 | [网格](../layouts/grid-and-alignment.md#layout.evidence-grid)＋[数字单位](../layouts/layout-and-type.md#text.metric-unit) | 两栏 gap=48px；数字 150px/300，单位 66px，说明 36px；暗底采用浅金 |
| 科研图标注 | [图像标注](../layouts/grid-and-alignment.md#layout.annotated-figure) | 图像占据中央可见主场，正文 30px；复杂弧线／光轨由图像或任务路径承载 |
| 深绿底亮区 | [弥散](../surfaces/diffuse-light.md#surface.diffuse-field) | color=#b7ce66，opacity=.20，x=45%，y=42%，width=90%，height=65%；深色底仍保留 |
| 奶白向草绿 | [渐变](../colors/palettes.md#color.gradient) | 180deg；复用 light stops；白／浅绿段长度随主体和文案区调整 |
| 图片向下退场 | [图片淡出](../surfaces/diffuse-light.md#surface.image-fade) | 默认 80% 前不透明，91% 透明度 .65，100% 全透明；底色匹配下一段 |
| 指标白面板 | [圆角](../shapes/containers.md#shape.rounded) | radius=24px；纯白或近白表面、深色字；图表区不强加磨砂 |

图层顺序为章节颜色 → 可选光场 → 主体／环境图片 → 独立标注与文字。图片若已含光晕或浓烈高光，就取消同区域 CSS 光层；透明退场只能穿过空场，不能把肉类、包装或数据擦掉。若图片要从奶白过渡至深绿，可将落底色直接设为下一段深绿，并重新试排尾部白字；不要在同一文字组中跨越反差不足区。

原案例素材包括猫、食材、流心奶酪、苔藓草地、菌体、透明液滴和立体光轨，不是跨主题使用清单。当前素材由 Brief 决定；仅借绿金配色、特写与信息关系时，不附带生成原案例对象。真实材质起伏、微距高光与复杂折射由摄影／渲染提供；CSS 渐变不替代这部分质感。需要弧形小字时复用 [路径排字](../layouts/layout-and-type.md#text.arc)，不另存一套 SVG。

### 清透微距感官长图（清透果茶变体，同组合）

用途：需要微距、虚实对比与连续色场的感官叙事；果茶、水果为参考题材，换品类按视觉关系判断；交付为一整个连续长图。风格候选：自然质朴风／清雅自然；强调食材感官时可搭配感官生活风／滋养疗愈，不以粉色、绿色或水果名称单独决定风格。

布局采用 [微距叙事长图](../layouts/continuous-flow.md)。读取 food-sensory-templates.html 的 food-variant=3、food-layout=3、food-skin=3。仅一个main，以局部放大、虚实对比、连续色场与疏密变化组织长图。参考中的叶影、系列介绍、果肉、双材质、流体及原料静物是可替换槽位内容；没有双材质或流体需求时可改为其他有职责的细节或场景，并删改相应局部结构，不因缺少这些对象否定组合适配。需要局部对读时可用两列，不代表整页双栏。用户明确要求连续长图，旧参考并排展示方式不作为输出结构。

皮肤用 `--page / --ink / --on-photo / --font-family / --field-top / --field-middle / --field-bottom / --muted-ink` 分别控制底色、正文、图上文字、字体族和连续色场；全部可替换。绿色、石榴红只是主题实例，不进入纯布局。标题清晰无衬线，正文轻量；不复制原品牌、宣称或参考字体身份。

背景与素材：标题与主摄影共享场景背景，不加独立标题色块。局部材质及静物保留图窗，连续背景不等于全页只能一张图片。相邻场景先按实际边缘取色；`--hero-edge-mask`、`--flesh-edge-mask`未设置时均为none。仅在已确认无主体、无文字的留白边缘，按实际留白范围显式设置所需方向的淡出；换素材先取消旧值重新判断，不沿用演示百分比。禁止统一白蒙层擦除果肉，禁止用图注白色托底掩盖素材净空不足。图注优先正常流；局部叠字须匹配新素材净空。

素材槽位按视觉职责选择：虚实交叠的主场、局部出框的细节、具有节奏差异的局部对读、可连续展开的材质或场景、轻量收束。叶影、果肉、水珠、双材质和流体仅为参考表现，按商品与主题替换，不强制生成。摄影要求包含主体占比、裁切方向、清晰与虚焦区域和文字净空；不只写题材关键词。换主题全部使用无字新素材，原照片中的图注不可当作可编辑文本。

验证分两项：实现检查单画布、正常流、无溢出与真实槽位；视觉检查背景连续性、图窗与铺底区别、主体尺度、虚实、透明度和文字净空。结构正确不等于还原通过。石榴测试已修复主要接缝及蒙层问题，果影重量和流体细丝仍与原参考不同；不把这类差异写成CSS能力或宣称完整复刻。

完整销售页按Spec另补商品资料，不为凑章节编造功效。模板只分发参数与素材槽位，参考照片、石榴实例和测试记录保留在任务目录；最终按short行内HTML协议组装。


<a id="combination.urban-pink-cinema"></a>

## 黑粉巨字电影专题

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 900 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Arial 700；局部窄数字 DIN Condensed 700 |

匹配依据与边界：参考为端正厚重巨字；字腔、宽度优先，辉光不应用斜窄得意黑替代。


风格标签：二级：都市潮流风 / 字体潮流。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：巨字与重复文字、黑粉高反差、发光标题和电影栏目共同构成字体主导的都市专题。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 全局 | [炭黑玫粉](../colors/high-contrast-pop.md#palette.charcoal-rose) | 底色 #080808，文字 #fff5fa，accent=#e63c8b；玫粉栏目底 #b83272 |
| 开场 | [聚焦主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.25–1.5；主标题 150–200px、行高 .95–1.05，明确分行，不把整段正文放大 |
| 标题光 | [霓虹亮边与文字发光](../surfaces/diffuse-light.md#surface.neon-edge) | neon-color=#ffb4da，blur=12–20px；仅主标题字形发光，不给全文加光 |
| 章节入口 | [拱顶章节面板](../shapes/organic-shapes.md#shape.arch-panel) | 拱顶开启新章节；图片与标题分别放到独立节点，拱顶不裁主标题 |
| 电影内容 | [横向卡片列](../layouts/grid-and-alignment.md#layout.card-rail) | card-width=82%，gap=30px；静态导出需要完整内容时改网格 |

素材与边界：主标题可用 text.paint / text.outline，但高度失真的定制字形需字体或艺术字素材。暗粉光场退到底黑时，使用独立径向光层；不把整张主标题透明化。


<a id="combination.urban-blue-concert"></a>

## 蓝银演出与磁带专题

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 黑蓝共底与蓝银光场相接；颗粒只在屏幕／壳体。 |
| 图片／装饰素材 | 现场照纵向主导，磁带、票根倾斜叠放；地图与奖品为后续独立信息。 |
| 文字归属与阅读顺序 | 窄长标题与银色英文分层；说明随票根净空，侧边规则字沿独立轴。 |
| 页面／容器／素材安全区 | 斜票根内容一起变换，扣除边框和重叠；保护现场人物、磁带窗口与票据关键字。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 500 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | DIN Condensed 700短英文／年份；Baskerville 400 italic仅签写副题，二选一 |

匹配依据与边界：参考定制窄字和签名字无法精确识别；不横向压缩中文，不默认全篇斜体。


风格标签：二级：都市潮流风 / 音乐现场。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：现场摄影、磁带票根与蓝银字形共同构成音乐现场视觉，而非仅凭蓝色归类。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 局部换色 | [钴蓝荧绿](../colors/high-contrast-pop.md#palette.cobalt-acid) | 复用钴蓝结构；tint=#07090f，ink=#eef2ff，muted-ink=#b4bfda，accent=#819bf3，label-bg=#314da7，label-ink=#fff；取消荧绿 |
| 开场 | [聚焦主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.4–1.75；标题 120–158px，演出现场占开场纵向主体 |
| 磁带与票根 | [叠层拼贴](../layouts/overlap-and-collage.md#layout.collage) | 12列；主物件跨10列，旋转 -5°；文字说明另层，不能压住关键字 |
| 数码颗粒 | [彩色屏幕颗粒](../surfaces/paper-and-print.md#surface.screen-grain) | grain=.06–.12，仅背景和指定壳体 |
| 蓝银光场 | [弥散光晕](../surfaces/diffuse-light.md#surface.diffuse-field) | color=#7b93d3，opacity=.20，x=65%，y=45%，width=85%，height=65% |
| 现场退场 | [图片边缘透明衔接](../surfaces/diffuse-light.md#surface.image-fade) | 主体以下安全区域从75%开始淡出，到100%露出 #07090f |
| 票根信息容器 | [文件夹轮廓](../shapes/tabs-and-folders.md#shape.folder) | 复用轮廓；边色 #9aa8d0，表面 #213568；不强加玻璃 |

素材与边界：磁带、唱片、舞台、城市地图和真实条码为素材；装饰条码不能当成可扫描凭证。侧边规则入口绑定实际文本节点，不默认变成页面悬浮按钮。银色反光只在需要的边缘用 metal-bands，照片自带高光不叠一遍。


<a id="combination.industrial-silver-panel"></a>

## 银灰工业科技面板

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 墨黑工程底→细网格→暗灰工业板；银色反光局部。 |
| 图片／装饰素材 | 悬浮拼图为独立主资产，螺钉在板角，方向小物件支持分类。 |
| 文字归属与阅读顺序 | 标题居主场顶部，正文落在板内；任务双列各自题文动作，编号轴统一。 |
| 页面／容器／素材安全区 | 原40px板内距扣除螺钉；保护拼图轮廓与行动文本；页边编号不出画。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 900 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | DIN Condensed 700用于短标题／数字，说明沿正文 |

匹配依据与边界：直立硬边粗黑更接近工业面板；银色填充不代表需要运动斜字。


风格标签：二级：未来科技风 / 工业科技。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：硬边信息板、工程秩序、银色立体主体与荧黄标记共同形成工业科技表达。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 全局 | [炭黑银灰荧黄](../colors/high-contrast-pop.md#palette.industrial-silver-lime) | 墨黑底、银灰字、荧黄小标记；暗面板 #242727，正文 #eef0e8 |
| 开场 | [聚焦主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.2–1.5；产品或拼图主体宽为本段55%–72%，标题 115–145px |
| 信息秩序 | [章节眉线](../layouts/layout-and-type.md#layout.section-masthead) | rule-width=1px，masthead-size=22px；编号与标签保持同一轴线 |
| 工业信息板 | [圆角容器](../shapes/containers.md#shape.rounded) | radius=12px，border-width=1px，edge-color=#666c68，padding=40px；避免大圆角软萌感 |
| 并列任务 | [规整对齐](../layouts/grid-and-alignment.md#layout.evidence-grid) | 两列，gap=30px；说明与动作入口分别对齐 |
| 局部银色 | [金属反光带近似](../surfaces/metal-and-relief.md#surface.metal-bands) | stops=#777f83 0%,#e9eeee 35%,#929a9e 52%,#f3f6f4 58%,#677075 100%；只用于装饰边或大字 |
| 编号与指标 | [数字与单位层级](../layouts/layout-and-type.md#text.metric-unit) | metric-size=112px，unit-size=44px；荧黄只强调短数字／箭头 |

素材与边界：悬浮拼图、复杂折射及金属曲面保留为图像。螺钉可用独立圆形 span 与短槽线近似：直径18px、银灰渐变、槽线10×2px，放在角内20px，不作按钮；需要真实螺纹则用素材。工程网格复用科研组合的细网格声明，step=72px、alpha=.05，不复制纹理实现。

细网格来源：[蓝白科研组合](#combination.science-blue-white)，使用其 `vl-science-guide` 声明并局部覆盖参数。


<a id="combination.antique-illustrated-story"></a>

## 古典插画人文长页

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 古纸赭黄或灰蓝整底二选一，纸纹与版画插图分层。 |
| 图片／装饰素材 | 长船／帆面或拱门／立柱组织连续阅读，不新加圆角卡。 |
| 文字归属与阅读顺序 | 标题围绕插画留白，正文居中窄栏；日期属于拱门内部，不能用外框代替内面。 |
| 页面／容器／素材安全区 | 沿72–80%正文栏起排；帆面文字避桅杆和缆绳；人物轮廓与印章不遮字。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 900 |
| 章节／卖点题 | Songti SC 700 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Baskerville 700用于古典英文，日期400 |

匹配依据与边界：宋体仅接近书卷骨架；原图做旧雕刻／手写的缺口保留为字形／资产需求，不把噪点覆字当完成。


风格标签：二级：杂志编辑风 / 人文出版。

下列尺寸按 1080px 成品宽度试排，色值与比例为参考估计；用户参考及真实内容优先。展示板的并排列、黑／蓝外底、设计师签名、水印和外框投影不计入成品。使用主场、章节流与准确文字组合；本配方不是完整成品 HTML，身份照片、插画与品牌素材另行就绪。

归属依据：插画、章题、居中阅读栏与纸本编排共同形成图文人文出版方向；赭黄／灰蓝是组合内配色分支。

| 对象 | 实现引用 | 起始参数与绑定 |
|---|---|---|
| 赭黄分支 | [古纸赭黄墨棕](../colors/rich-and-retro.md#palette.antique-ochre) | 古纸底、棕黑线稿、赭黄插画；长船形叙事背景依靠图像 |
| 灰蓝分支 | [灰纸靛蓝砖红](../colors/soft-and-muted.md#palette.oxide-blue-paper) | 灰青纸、靛蓝插画、砖红短标题；两套配色二选一 |
| 叙事开场 | [聚焦主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.5–1.9；人物／船／建筑插画占主导，图上标题遵守安全区 |
| 正文 | [疏朗留白](../layouts/airy-and-spacious.md#layout.reading-column) | 内容宽72%–80%；正文32px/1.65，章节标题72px，段间留白64–96px |
| 印刷底 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper) | grain=.14–.24，size=256–384px；只处理纸底 |
| 灰蓝拱门段 | [拱形图片窗](../shapes/cards-and-panels.md#shape.arch-window) | ratio=3/4，图片窗与日期文字分层；立柱和门饰为插画 |
| 连续关系 | [连续流动](../layouts/continuous-flow.md#layout.chapter-flow) | 船帆或建筑分区承担叙事，内容高度随真实文案，不把每段改成卡片 |

素材与边界：古典人物、船、陶器、建筑、纹章与复杂印刷字形必须由相应插画和字体承载；CSS 纸纹不等于版画／古希腊艺术复现。赭黄长船的每段文字对齐实际帆面安全区，不能把通用网格当船帆轮廓。时间与活动信息全部替换为本次真实内容。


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


<a id="combination.oriental-vermilion-scent"></a>

## 朱砂墨底东方香叙

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 沿下文红黑连续底；细纤维、大片云斑、植物暗纹分别承担。 |
| 图片／装饰素材 | 左右错落香调插画／产品，黑底静物大图；只局部方图用矩形。 |
| 文字归属与阅读顺序 | 书法大字为独立字组，香调编号与短说明邻近图片净空，曲线避开字。 |
| 页面／容器／素材安全区 | 三类安全区详见本条原表；保护瓶盖高光、果实与金字，暗纹不吞笔画。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Feibo Zheng Dots 400（许可待核；书法还原未完成） |
| 章节／卖点题 | Songti SC 400 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Baskerville 400／400 italic，香调编号优先细衬线 |

匹配依据与边界：飞波正点体仅作待重新验证的本地近似候选；宋体可暂排结构但不能替代已锁定书法结论。


风格标签：二级：新中式风 / 当代东方。

依据石榴香氛参考：书法构成、朱砂墨色、植物插画和现代静物摄影共同定义风格。尺寸按 1080px 宽度试排，不提取展示板外层的棕色纹理。

| 对象 | 复用入口 | 局部参数／组装 |
|---|---|---|
| 配色 | [酒红奶油](../colors/rich-and-retro.md#palette.burgundy-cream) | tint=#762b1e，ink=#eee0a5，muted-ink=#dcc8a2，accent=#c8a15d；黑段 tint=#090706，ink=#f0e6bf；label-bg=#e4ce91、label-ink=#4a2017 |
| 主场与字 | [主场](../layouts/hero-focus.md#layout.image-stage)、[错落标题](../layouts/asymmetric-balance.md#layout.staggered-title) | H/W=1.7–2.0；书法标题占主要视觉，短句与小英文错落排布；定制书法需字体或艺术字，不能用普通宋体拉伸替代 |
| 红黑色场 | [通用渐变](../colors/palettes.md#color.gradient) | angle=180deg；stops=#762b1e 0%, #612319 60%, #090706 100%；独立底层，不对正文整体设 opacity |
| 纸墨底纹 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper) | paper-fiber.svg；grain=.12–.20，texture-size=256–384px，multiply。仅近似纤维，不等同原图大尺度斑驳 |
| 纹理退场 | [图像渐隐](../surfaces/diffuse-light.md#surface.image-fade) | 仅在红场转黑场的实际换场区渐退纹理；起止按最终素材与阅读区确定，不在每章重置淡出；底色渐变与图片 Alpha 分别控制 |
| 香调章节 | [章节流](../layouts/continuous-flow.md#layout.chapter-flow)、[图像标注](../layouts/grid-and-alignment.md#layout.annotated-figure) | 初段／中段／尾段错落，细引导线 1–2px；插画、说明、产品各自独立，实际文案决定章数 |
| 产品暖光 | [局部光场](../surfaces/diffuse-light.md#surface.diffuse-field) | 摄影未自带光场时才补红橙局部光，透明度 .15–.25；产品照片已有光影则关闭重复叠光 |

粗细两种尺度不能混成重噪点：细纸纹复用已有 SVG；明显红褐云斑、印染起伏需单独纹理图，透明度从 .12 起按图调整，不能由 screen-grain 冒充。植物暗纹是插画图层，建议透明度 .06–.12，不是随机噪点。摄影与纹理分层，纹理不污染香水瓶高光及可读文案。

### 背景、局部图块、文字与安全区

| 层／对象 | 布局关系 | 保护范围与调整 |
|---|---|---|
| 红黑章底 | 连续朱砂→黑色色场，细纤维、大斑驳是两个尺度的独立层 | 大尺度斑驳尚需真实纹理素材；不能用提高细噪点强度代替；外侧棕色展示底没有作为页面纹理入库 |
| 书法主标题 | 大小字错落构成独立字组，短引言在其下方净空 | 保留字间负空间；定制书法须真实字形，不能任意拉伸宋体；黑色退场不能吞掉细金字 |
| 香调图文 | 插画／产品在左右不同位置，章节号与短说明沿邻近净空安排 | 不是等宽两列卡片；引导曲线位于文字之外，不能横穿字行、瓶标或花果主体 |
| 局部方图 | 末段小型产品／材质比较可保留矩形图窗；香调主体融底须采用透明主体或与共同红黑场同源的场景素材，不将独立矩形实景靠渐变强融 | 不给每个香调段添加卡片底、边框或统一阴影；小图留自身安全边距，不强拉成通栏 |
| 黑底静物 | 大幅石榴／香水静物可独立占据章节上部，文字置下部或侧边黑场 | 产品轮廓、瓶盖高光、花瓣与果实关键轮廓是保护区；若实际照片缺少净空，先编辑扩展同源场景或在同组阅读区重排；不自动追加通栏说明条 |
| 植物暗纹 | 插画装饰层位于底色上、正文下，原记录opacity .06–.12仅为试排范围 | 字后暗纹仍须可读性检查；减少／移开暗纹优先于增加文字描边，暗纹不是随机噪点 |

以画幅W试排，必要文案横向边距约6–8%W；文字与主体可见轮廓、引导曲线之间先保留约3–5%W净空。局部图块安全区基于自身轮廓计算，不沿用全页边距。上述为布局起点，不是已从低清图精确量得的值。每个段落分别记录文字框、产品保护区和纹理允许区域；文案增长时增段高、移动插画，不能靠减字距或将文字淡化避让。

层级：章底色→细纸纹／独立云斑→低对比植物暗纹→主插画与产品→引导线和文字（线仍在文字保护区外）。纹理与背景可共同渐退至黑，产品和文字不继承此mask。安全区不仅检查越界，还检查文字与高频斑驳、明亮摄影和装饰线的空间冲突。

纹理实现状态：细纸纹及红黑色场已有代码／依赖；大尺度红褐云斑、真实印染起伏与石榴植物暗纹仅记录了素材职责和参数，尚未形成独立可调用纹理资产。本次不得将这部分标为“完整提取”。外侧展示底若单独作为纹理参考处理，应另登记来源和用途。

### 连续图文的素材交接

主图与短文案联合确定高度，索引不以大段空白撑满一屏。主体位置、景别和疏密推动阅读，红黑渐变与纹理坐标在组内连续。

每张图在原 asset_slots 声明透明主体、同源场景或独立图窗，并给出邻接区域和保护范围。同源场景共享背景与光向；透明花果保留真实轮廓；木质若是独立材质证据图，保留有意取景边界，不以模糊黑边冒充空间连续。先预合成一组香调图文检查接缝与阅读密度，再扩展其余段落。收束商品图有新的总结／行动职责才保留，避免重播首屏。


<a id="combination.oriental-family-album"></a>

## 东方家族影像册

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 暖白纸是成品底；外侧粗糙灰米展示底不进入长页，布纹属于照片。 |
| 图片／装饰素材 | 大人像、花窗照片、卷轴照片各自独立；花窗mask与边框同路径。 |
| 文字归属与阅读顺序 | 中英短题放图间纸面，照片内短题只占真实净空；卷轴图注在图外。 |
| 页面／容器／素材安全区 | 沿64–90px页边距起排；扣花窗收口和卷轴端头；头顶、手部、边缘人物都需保护。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 400 |
| 章节／卖点题 | Songti SC 700 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Bodoni 72 400用于ORIENTAL式英文，短数字400 |

匹配依据与边界：中英高反差衬线构成雅致编辑感；书法小签不是整页字体。


风格标签：二级：新中式风 / 当代东方。

依据新增家族摄影长页：中式服装与陈设、花窗式取景、卷轴、暖纸和现代中英编辑排版形成组合。不能仅凭米色或拱窗把其他页面归为新中式。展示板外侧的粗糙灰米底、英文制作说明及外投影不是长页背景。

| 对象 | 复用入口 | 局部参数／组装 |
|---|---|---|
| 色彩 | [暖纸棕](../colors/palettes.md#palette.warm-paper) | tint=#f1eadc，ink=#211c17，muted-ink=#6a5e4b，accent=#a08b57，edge-color=#c8b47c；label-bg=#e4d7bc、label-ink=#352b20。朱红 #80382c 仅作小印记；不把照片服装颜色强行铺满纸底 |
| 开场 | [图像主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.4–1.8；人物照片占主要空间，标题可在照片安全空场或下方纸面，人物脸部不可遮挡 |
| 图文节奏 | [章节流](../layouts/continuous-flow.md#layout.chapter-flow)、[疏朗正文](../layouts/airy-and-spacious.md#layout.reading-column) | 大幅照片→中英短题→花窗照片→卷轴照片；横向边距约 64–90px，图间距 100–160px，短说明与照片独立 |
| 普通拱窗 | [拱形图片窗](../shapes/cards-and-panels.md#shape.arch-window) | 只用于单拱图窗；金色描边约 1–2px。复杂多瓣花窗不能直接用单拱代替；定制 mask 与边框使用同一路径，先核对人物裁切 |
| 纸底细纹 | [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper) | texture=asset:svg/paper-fiber.svg，grain=.06–.12，texture-size=256–384px，multiply；放在纸色上、照片与文字下，不加全页阴影 |
| 稀疏纸屑 | [共用纹理层](../surfaces/materials.md#surfaces.texture-field) | 与密集纤维分开：少量不规则棕灰颗粒，静态节点尺寸约 1–3px、opacity=.12–.22，每 1080×1080 区域先试 12–24 个；固定坐标，可按内容避让。不是彩色屏幕噪点，也不是规则波点 |
| 织物 | [织纹近似](../surfaces/textile-and-craft.md#surface.woven-grid) | 默认不叠加：背景织物已存在于照片。仅当另做独立布面装饰时可试 step=5px、line=.5px、opacity=.06；实际布面起伏由素材提供 |

纹理分工：暖白纸面的零散颗粒属于可编排表面；人物服装、背后布面和地毯属于摄影，保留原图。外底看似压纹／粗纤维的起伏无法仅凭截图确认材质，也不并入纸纹默认值。长页本身不需要强渐变；优先保持干净暖纸与照片清晰切换。

卷轴端头、织锦滚轴及装饰花窗属于形状／素材依赖，并非已有 CSS 原子已完整覆盖。使用授权素材或任务专用 SVG；新增可复用 SVG 随 skill 保存，以 asset:svg/... 短引用交由现有脚本内嵌；不编造云端短链、不在 Markdown 展开 SVG。复杂花窗必须检查头顶、手部和边缘人物是否被裁；卷轴照片保持为独立可替换节点。

三组纹理复核：以最终输出宽度和缩小到手机宽度各看一次，检查纤维是否消失、织纹是否产生摩尔纹、纸屑是否像污点、渐隐是否留下接缝。上述值为可调起点，不宣称是原图精确参数；通用纸纹、织纹和渐变不新增风格标签。


<a id="combination.doodle-learning-guide"></a>

## 手绘涂鸦知识长页

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 奶油连底，大色块用于章节与书封；木桌只在开场局部。 |
| 图片／装饰素材 | 抱书人、文具、翻角为插画，书页／便签是容器，边框抖动不传给字行。 |
| 文字归属与阅读顺序 | 标题在人物上方；封面引言、页内知识、对话框各自对应；进度条是章间装饰。 |
| 页面／容器／素材安全区 | 沿原64–90px页边距；扣书脊、翻角、夹板夹口；人物手和水果不能盖正文。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | JiangChengLvDongHei 700（许可待核；替代 Alibaba PuHuiTi 2.0 900） |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 700 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Chalkboard SE 700用于手写英文，数字沿正文 |

匹配依据与边界：江城起伏字面较接近趣味手写，仍不等于原手绘字；描边只在大标题且不堵字。


风格标签：二级：趣味创意风 / 涂鸦手作。

归属依据：粗黑抖动轮廓、文具插画、书本／便签式信息容器、明亮分章色和中英混排共同形成手绘知识指南。与 [复古高饱和拼贴](recipes.md#combination.retro-pop-collage) 共享颜色和少量形状，但本组合以讲解顺序和手绘线条为主，不默认照片拼贴、复古网点或纸纹。用户开学指南图为视觉依据；文字事实与示例品牌不进入模板默认文案。以下按 1080px 输出宽度换算为试排起点，不宣称原图精确参数。

### 配色与文字配搭

复用 [红黄蓝纸本撞色](../colors/bright-and-playful.md#palette.primary-pop) 的颜色角色，局部覆盖为奶油、天蓝、糖粉、黄绿、柠黄，不另建同机制 palette：

```css
.vl-doodle-guide {
 --vl-tint:#fcf7e5; --vl-ink:#171714; --vl-muted-ink:#48483d;
 --vl-accent:#149dd1; --vl-accent-2:#e984b6; --vl-accent-3:#a9d84c;
 --vl-edge-color:#171714; --vl-label-bg:#149dd1; --vl-label-ink:#ffffff;
 --guide-yellow:#f4e744;
 background-color:var(--vl-tint); color:var(--vl-ink);
}
```

| 对象 | 字体／字号关系 | 色彩与排版 |
|---|---|---|
| 首屏主标题 | 粗黑体或经确认的手绘展示字，约 120–160px，行高 1.05–1.15；最多 2–3 行 | 蓝／粉逐行区分，黑边约 2–4px，仅大字使用；复用 [文字描边](../layouts/layout-and-type.md#text.outline)，保持字腔清晰；偏斜定制字形另需字体或艺术字 |
| 章节导航 | 中文粗黑体 56–72px＋窄体／手写感拉丁章节序号 48–60px | 黑色承载标题主句，括号中的主题蓝、粉、绿按章固定；英文仅短标签，拼写按真实内容校对，不复制参考中的拼写问题 |
| 副标题 | 粗黑体 44–54px，行高 1.25–1.4 | 黑字搭小段同色下划线／重点色块，不整行加描边 |
| 正文 | 清晰常规黑体 32–40px，行高 1.45–1.65 | 深色为主；关键词可用章色，但浅粉／黄绿文字在奶油底不够清晰时改深色字＋色块，不能以原色强行套用 |
| 书封／色签 | 中粗字 42–56px | 大字可白字配较深粉／蓝，长文用深色字；随实际色值检查对比度 |
| 英文手写补笔 | 24–32px | 小面积辅助，不能承担正文；中文正文不跟随变成难读的手写体 |

页面视觉面积起点：奶油／白约 65%，明亮色块约 25%，黑字和描边约 10%；这些是布局估计而非像素采样。章色各有职责，黄色主要用于人物、进度提示和小装饰，不能把五种亮色平均撒到每个模块。主展示中文＋短英文辅助＋清晰中文正文构成搭配，不识别或虚构原字体名称。

### 布局、图文与线条

| 对象 | 原子／实现 | 参数与限制 |
|---|---|---|
| 开场 | [主场](../layouts/hero-focus.md#layout.image-stage) | H/W约1.35–1.6；上部主标题，下部人物抱书，书封承载短引言；插画与可编辑标题分层 |
| 知识分章 | [章节流](../layouts/continuous-flow.md#layout.chapter-flow) | 横向安全边距约64–90px、章间距100–150px；疑问概览→连续知识章→结语，数量由内容决定 |
| 对话解释 | [对话框](../shapes/cards-and-panels.md#shape.speech-panel) | 复用文本、尾部独立结构；粗边3–5px、内边距36–48px。手绘不规则边不是该规则圆角自动生成的，必要时用任务SVG路径 |
| 便笺／夹板 | [衬纸](../shapes/notes-and-paper.md#shape.paper-mount)、[简化夹子](../shapes/notes-and-paper.md#shape.binder-clip) | 夹子作为独立节点，外框绿、夹子蓝；文字另层；翻角、活页孔、书脊等定制形状需素材或路径，不用撕纸mask冒充 |
| 书本内容 | 书本插画／定制边框＋独立正文区 | 先给文字留净空和中缝安全区，再配书页轮廓；页内行距不随边框抖动 |
| 装饰 | 文具、水果、问号、音符等图标或插画 | 优先出现在节点边角与章节起点；不遮字、不让每个段落都增加装饰 |

装饰进度条只提示阅读节奏，非真实加载状态。规则几何可用以下局部近似，外边轻微手绘感需独立路径；fill 取0%–100%，多章可递增，不能据此声称任务完成率：

```css
.vl-guide-progress { position:relative; height:26px; border:3px solid #171714; border-radius:16px; overflow:hidden; background:#fffbed; }
.vl-guide-progress__fill { position:absolute; inset:0 auto 0 0; width:var(--guide-progress,33%); background:#f4e744; }
.vl-guide-progress__stripes { position:absolute; inset:0; background:repeating-linear-gradient(110deg,transparent 0 30px,#171714 30px 33px); }
```

使用三个实际节点容器／fill／stripes，纹理层在fill之上、文字之外。默认没有表面噪点、强光或渐变。手绘质感来自轮廓和笔画的轻微不规则，而非全页加 grain 或扭曲文本；原图桌面木纹属于局部插画／图片，不铺满全文。

素材需求：抱书人物、打开的书本、复杂翻角和有特征的手绘轮廓。已有CSS承担布局、色彩、文字和规则进度条；未提供素材时明确缺口。导出前检查大标题描边是否堵字、粉绿关键词是否可读、书页正文是否碰边、装饰是否遮住阅读顺序。


<a id="combination.playful-product-editorial"></a>

## 潮玩拟物产品长页

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 白／浅灰功能板，黑色章节条明确换章，不满页加纸纹。 |
| 图片／装饰素材 | 主产品、多色款、细节、拆解图按各章事实选镜头；挂件为配角，不靠旋转复用一个视角。 |
| 文字归属与阅读顺序 | 上方／侧方粗标题与图像净空配对，英文在中文下方成组，箭头指向实际部件。 |
| 页面／容器／素材安全区 | 原40–64px内容距；保护吸管、杯口、挂件和结构端点，长标题先重排图文。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 900 |
| 章节／卖点题 | Source Han Sans 900 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | DIN Condensed 700短英文，规格数字沿正文500 |

匹配依据与边界：参考是紧凑但端正的编辑粗黑，不能因玩具题材换成细窄斜得意黑。


风格标签：二级：趣味创意风 / 趣味拟物。

归属依据：玩具感产品比例、爱心／花朵挂件、趣味标签与粗黑编辑排版共同构成商品展示，不能仅凭黑白红归类。用户杯子长图已分段检查；记录构图和素材用途，不将参考品牌、结构参数、材质与功能宣称用作其他产品的真实事实。以下为1080px宽的近似试排参数。

### 配色与文字布局

沿用 [红黄蓝纸本撞色](../colors/bright-and-playful.md#palette.primary-pop) 的变量机制，局部换为白／浅灰／黑／深红；黄、蓝、粉主要来自真实产品色款，不让参考产品色成为所有商品的固定配色。

```css
.vl-playful-product {
 --vl-tint:#ffffff; --vl-ink:#080d0c; --vl-muted-ink:#414442;
 --vl-accent:#a22736; --vl-accent-2:#e7e7e5; --vl-accent-3:#ead9ca;
 --vl-label-bg:#080d0c; --vl-label-ink:#ffffff; --vl-edge-color:#080d0c;
 background-color:var(--vl-tint); color:var(--vl-ink);
}
```

| 文字角色 | 参数起点 | 空间关系 |
|---|---|---|
| 首屏主标题 | 极粗黑体约140–185px、行高.98–1.08，2行主句 | 左上主导，短红色椭圆签在剩余空白；大字不压过商品身份关键部件 |
| 功能章节标题 | 粗黑体约100–140px、行高1.05–1.15 | 常用左上两行／右上两行；复用 [错位标题](../layouts/asymmetric-balance.md#layout.staggered-title)，按图片净空选择，不把每段随机倾斜 |
| 英文对应词 | 紧凑粗体约34–52px、全大写短语、行高1.05–1.15 | 在中文下方成组，或另一侧作较小平衡块；不承担必要信息，不复制装饰小字或品牌英文 |
| 章间黑条 | 黑底白字24–36px，条高约80–120px | 承接章节，短栏目名／品牌和信息分左右；图文板块以浅灰间隙分隔 |
| 功能短注 | 粗黑体36–48px、行高1.2–1.4 | 紧靠指向对象的净空，椭圆圈或箭头作为辅助；长解释移到图下 |
| 章末总结 | 粗字40–54px | 主图下方单句收束，与页首主标题形成层级，不新增一套大标题竞争 |
| 真实规格 | 常规／中粗字32–42px、行高1.4–1.6 | [规整网格](../layouts/grid-and-alignment.md#layout.evidence-grid) 与分隔线，名称／值明确对应；不得以小装饰字代替规格 |

不要为塞长标题横向压扁字形；优先重新分行、调整图像位置，再适度降字号。竖排英文仅作边缘装饰，不强制每段添加。色签、括号和星芒只是强调手段，避免同一句同时套满。

### 图文关系：根据功能选择版式

复用 [主场](../layouts/hero-focus.md#layout.image-stage)、[章节流](../layouts/continuous-flow.md#layout.chapter-flow) 和 [图像标注](../layouts/grid-and-alignment.md#layout.annotated-figure)。开场H/W约1.7–2.1，单个功能章约1.25–1.7；短细节横条单独降低，不统一锁定全部段高。白色图文板圆角约32–44px，浅灰章间隙约8–16px，内容安全边距40–64px。

| 关系 | 实际编排 | 约束 |
|---|---|---|
| 顶部标题＋主物件 | 顶部约20–28%用于标题，产品占主体区，下方短收束 | 大产品约占章节视觉面积55–70%，图片可以出画，但吸管、开口等当前卖点不可裁掉 |
| 对角多色款 | 产品沿对角线错落，标签跟随色款，文字留在剩余角落 | 每个色款是独立真实资产；不靠CSS滤镜改色冒充商品SKU |
| 近景材质 | 标题在上，杯口／表面大特写在下并可局部出画 | 图像重点和标题卖点一致，只有该材质被真实确认才配对应说明 |
| 结构分解 | 主体在右或中间，编号／标签位于左侧或图下 | 图层顺序依照真实结构，箭头端点跟随部件位置；不可把3列标注原子硬套全部拆解图 |
| 双模式对照 | 两个不同功能部位分居上下或对角，短标签各自贴近 | 保持阅读映射，不重复放同一角度图冒充两个模式 |
| 场景组合 | 桌面用品／饮品围绕主产品，色调统一，顶部留字 | 环境配角体量和对比弱于产品；不在视觉上混淆商品与赠品 |
| 横条细节 | 文字占左侧约35–42%，右侧为局部裁切大图 | 使用图片真正的空白区，不能直接用白色遮罩盖掉功能部件 |
| 收尾规格 | 产品家族合照在上，结构化数据在下 | 所有色款比例统一；规格必须来自用户资料，参考只是排版示范 |

### 产品配图清单与资产职责

| 配图类型 | 需要表现什么 | 素材准备要求 |
|---|---|---|
| Hero主视角 | 完整轮廓、造型趣味、识别性部件 | 3/4视角，产品与可选挂件分清；上方预留标题空间，输出尺寸按主场比例 |
| 色款组合 | 不同配色与统一系列关系 | 保持同一型号几何、比例、镜头与光向；各色款单独透明底或一致白底 |
| 材质特写 | 内胆、表面、边缘、接合等真实材质 | 宏观纹理与高光来自摄影／渲染，CSS不替代；不能随意给所有部件同一塑料质感 |
| 结构／拆洗图 | 部件、连接顺序、操作方向 | 有产品结构资料再制作；保持结构准确，分解件与标注文案对应 |
| 使用场景 | 饮品、办公、携带等用途 | 选真实适用场景；搭配道具仅作情境，不自动列为包装内物品 |
| 功能演示 | 倒置、切换方式等视觉演示 | 功能已获真实资料支持后才制作；摔落／防漏图片不能独立构成性能证据 |
| 多角度／细节 | 顶部、侧面、底部和关键部位 | 围绕各章问题选角度，避免以同一主图任意旋转代替真实视角 |
| 系列与规格合照 | 一致尺度下的产品比较 | 保持相机、光照、投影一致，品牌及标识遵守真实素材 |

配图需求在同一素材清单中记录角色、所需角度、画幅、文字净空和事实依据；每张图与相应章节绑定，不只写“生成一张产品图”。主要产品、文字、圈签、箭头为独立可编辑层，照片原有标签不要重复叠加。

纹理与渐变：页面白／灰背景大体纯色，黑条为实色；产品本身有亮漆、磨砂、陶瓷般反光以及挂件的粗绒感，分别由对应素材提供，不全页铺噪点。阴影沿素材光向，避免重复CSS投影；仅在照片白底与版面白色存在细微接缝时调整素材或安全空场，不对产品边缘强行渐隐。真实材质名称以产品资料为准，截图只说明视觉感受。

调用前检查产品是否具有趣味造型或配件，普通严肃设备不因粗黑标题就强制玩具化。导出时核对长标题、产品部件裁切、颜色真实性、箭头对位、灰白接缝与规格可读性。


<a id="combination.osmanthus-poetic-light"></a>

## 桂花柔光香叙

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 共用奶金柔光底，不给每件产品添加不透明矩形卡。 |
| 图片／装饰素材 | 瓶偏右、罐偏左且错落于连续场景；花影／丝带在独立气氛层，具体顺序沿本条单品区。 |
| 文字归属与阅读顺序 | 标题随产品邻近净空定位，卖点另沿左侧清晰区域；不是机械镜像两列。 |
| 页面／容器／素材安全区 | 沿单品区实际坐标试排，保护瓶标及罐沿；花影不占卖点行，柔焦不传给文字。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 400 |
| 章节／卖点题 | Songti SC 400 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Baskerville 400 italic用于香调英文；小数字400 |

匹配依据与边界：较细宋体与古典斜英文接近原图轻盈感；字体自身不用blur，细笔画靠足够对比保护。


风格标签：二级：诗性浪漫风 / 情绪影像。

归属依据：暖金人物与静物摄影、虚实花影、诗句留白和香调叙事共同构成情绪影像。香氛题材本身不是判断条件，也不只凭奶油金配色归类。以用户桂花洗护参考为依据，三列展示不变成成品三列布局。下列按1080px宽试排，非原稿精确值。

| 对象 | 原子引用 | 覆盖与图文关系 |
|---|---|---|
| 配色 | [桂香奶金](../colors/soft-and-muted.md#palette.osmanthus-cream) | 奶油约60–70%、暖金摄影约25–35%、棕色文字少量；照片颜色不强制服从精确比例。浅章tint=#f2eddb、ink=#514733；深暖章字=#fff6df，保证成对切换 |
| Hero | [主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.7–2.1；人物、屏风光影和产品礼盒构成场景，标题放上方净空，短引言放主体以下；图内已有艺术字时不重复叠标题 |
| 字体搭配 | [疏朗阅读栏](../layouts/airy-and-spacious.md#layout.reading-column) | 中文细宋／衬线＋细衬线英文，书写字只用于主题短题；标题64–90px、正文30–38px、英文辅题24–30px，正文行高1.6–1.85。细字不可淡到不可读，不虚构原字体名 |
| 短诗与香调 | [章节流](../layouts/continuous-flow.md#layout.chapter-flow) | 短诗2–4行可居中，长正文左对齐；香调标签与内容成行对齐，英文词与中文名不散落成装饰；上下留白100–180px按文字量调整 |
| 产品介绍 | [图像标注](../layouts/grid-and-alignment.md#layout.annotated-figure) | 同一连续长图中产品右→左→右错落，标题和卖点沿各段实际净空分布；首个瓶身偏右、第二个罐体偏左。不是两个等宽栏，也不是图上文下或矩形照片与文字卡交替；见下方连续产品区实现 |
| 柔焦 | [局部柔焦与薄雾](../surfaces/diffuse-light.md#surface.soft-focus-mist) | 背景花枝或独立前景blur=12–24px、opacity=.6–.85；人脸、产品标识和正文保持清晰。原片有失焦先不加filter |
| 薄雾 | [局部柔焦与薄雾](../surfaces/diffuse-light.md#surface.soft-focus-mist) | 奶白雾层opacity=.10–.18，方向朝实际净空；色标可从rgb(249 245 228 / .85)到同色alpha0，范围不超过需要区域 |
| 暖光 | [弥散光晕](../surfaces/diffuse-light.md#surface.diffuse-field) | color=#d8a344、opacity=.12–.18、x=65%、y=35%、width=90%；只补素材没有的光层，不重复模拟原片光照 |
| 图片淡接 | [图片渐隐](../surfaces/diffuse-light.md#surface.image-fade) | 以最终裁切后的安全空场决定色标；原例80%／91% alpha.65／100%透明不作默认，落底色等于下章首缘；场景不相容则明确换章，不靠雾遮接缝 |

### 配图与质感职责

人物场景负责情绪开场；礼盒静物负责商品识别；桂花／茶杯负责香气联想；树皮或原料近景负责质感停顿；单品瓶罐负责功能说明。配图应共享暖光方向与奶油金环境，但不把每张照片全部蒙黄。通过视距变化形成长页节奏，不能同一产品图反复放大填充。

背景虚化的花枝、轻纱般光感、液体与包装高光来自摄影／渲染；CSS薄雾只做辅助。纸粒默认关闭，不能用噪点冒充空气感。柔焦记录到具体图层及保护区域，不只写“朦胧风”。实际洗护功效、香调和原料须来自用户资料，参考中的数字与文案不默认继承。

复核：细宋体与白字在金色亮区的对比，朦胧图是否丢失产品识别，薄雾是否遮标，照片与章节是否自然衔接。主体可以具有原生摄影柔感，但不因组合要求对全部主体强制滤镜。

### 单品区：连续画布中的左右产品与文字

本段专门约束参考右侧的产品介绍长图，不改变前面的暖金人物开场、诗句或礼盒静物章节。

- **第一段：瓶身偏右**，标题在左上；第一组卖点在左侧，后续卖点向左下延伸。产品与轻纱／花影可以越过想象中的中线，文字避开瓶标与浓重图像。
- **第二段：罐体偏左**，标题在右上；罐体周围保留大面积柔雾空场，说明落在下方偏左的净空。不是把第一段机械镜像成“左图右文”。
- **后续段：产品继续左右错落**，标题与注释按素材净空安排，顺着长图从上到下阅读。第三段完整下部在当前裁切中不可见，示例位置仅为可调整骨架，不当作精确还原。
- 页面共享奶油雾色底，产品图透明底或用同色环境自然淡接。**不得使用带完整窗台、桌沿与矩形边界的照片卡来替代漂浮产品场景**。复杂纱幔和局部失焦用素材处理，不给整张产品统一高斯模糊。
- 标题、产品、卖点和环境层彼此独立。可以用不可见网格辅助定位，但成品不能出现等宽双栏分割、卡片边框、统一编号列或逐段硬切背景。

以下CSS只负责位置和层级。cqw按连续画布宽度缩放；文本超过约定长度时，应增加段高并下移后续内容，不能压缩字距或裁字。每个figure需插入真实img（尺寸与alt由素材决定），素材应自带合适透明边缘，空槽仅用于排版测试。

```css
.vl-osm-stream {container-type:inline-size;position:relative;isolation:isolate;overflow:hidden;background:#eeeadd;color:#615c47;font-family:"Songti SC","Noto Serif CJK SC",serif;}
.vl-osm-scene {position:relative;min-height:160cqw;isolation:isolate;}
.vl-osm-scene::before {content:"";position:absolute;inset:-8cqw -12cqw;z-index:-1;pointer-events:none;background:radial-gradient(ellipse at 75% 44%,#d9c18a33,transparent 64%);}
.vl-osm-heading {position:absolute;top:7cqw;left:7%;width:85%;z-index:3;margin:0;font-size:6cqw;font-weight:400;line-height:1.35;}
.vl-osm-heading small {display:block;font-size:3.6cqw;font-style:italic;line-height:1.5;margin-bottom:1cqw;}
.vl-osm-product {position:absolute;top:32cqw;left:39%;width:70%;height:85cqw;margin:0;z-index:1;display:grid;place-items:center;}
.vl-osm-product img {display:block;width:100%;height:100%;object-fit:contain;}
.vl-osm-benefits {position:absolute;left:7%;top:40cqw;width:34%;z-index:3;font-size:3.7cqw;line-height:1.6;}
.vl-osm-benefits p {margin:0 0 5cqw;}.vl-osm-benefits strong {display:block;font-size:4cqw;font-weight:500;}
.vl-osm-benefits--lower {top:108cqw;width:48%;}
.vl-osm-scene--left {min-height:164cqw;}
.vl-osm-scene--left .vl-osm-heading {left:auto;right:7%;text-align:right;}
.vl-osm-scene--left .vl-osm-product {left:-9%;top:32cqw;width:78%;height:80cqw;}
.vl-osm-scene--left .vl-osm-benefits {top:111cqw;left:7%;width:60%;}
.vl-osm-atmosphere {position:absolute;inset:0;z-index:2;pointer-events:none;}
.vl-osm-atmosphere::after {content:"";position:absolute;inset:60% -10% -8cqw;background:linear-gradient(180deg,#eeeadd00 0%,#eeeadd00 45%,#eeeadd80 80%,#eeeadd 100%);}
.vl-osm-scene--left::before {background:radial-gradient(ellipse at 24% 50%,#d8ba7830,transparent 64%);}
```

```html
<div class="vl-osm-stream">
 <section class="vl-osm-scene vl-osm-scene--right">
  <h3 class="vl-osm-heading"><small>Product / 01</small>洗发水 · 产品名称</h3>
  <figure class="vl-osm-product" data-slot="transparent-product-right" role="img" aria-label="右侧漂浮瓶身素材槽"></figure>
  <div class="vl-osm-benefits"><p><strong>卖点一</strong>左侧净空内的短说明。</p></div>
  <div class="vl-osm-benefits vl-osm-benefits--lower"><p><strong>卖点二</strong>沿产品下侧留白继续说明。</p><p><strong>卖点三</strong>保持文字独立清晰。</p></div>
  <div class="vl-osm-atmosphere" aria-hidden="true"></div>
 </section>
 <section class="vl-osm-scene vl-osm-scene--left">
  <h3 class="vl-osm-heading"><small>Product / 02</small>发膜 · 产品名称</h3>
  <figure class="vl-osm-product" data-slot="transparent-product-left" role="img" aria-label="左侧漂浮罐体素材槽"></figure>
  <div class="vl-osm-benefits"><p><strong>卖点一</strong>罐体下方的说明文字。</p><p><strong>卖点二</strong>长句按文字量增加段高。</p></div>
  <div class="vl-osm-atmosphere" aria-hidden="true"></div>
 </section>
 <section class="vl-osm-scene vl-osm-scene--right">
  <h3 class="vl-osm-heading"><small>Product / 03</small>护发精华 · 产品名称</h3>
  <figure class="vl-osm-product" data-slot="transparent-product-right" role="img" aria-label="右侧精华素材槽"></figure>
  <div class="vl-osm-benefits"><p><strong>卖点一</strong>沿侧边净空排布。</p></div>
  <div class="vl-osm-atmosphere" aria-hidden="true"></div>
 </section>
</div>
```

环境渐隐只是装饰层，不能覆盖标题与卖点；若侵入产品识别区，应调整渐隐起点而非降低整组opacity。产品的漂浮角度优先由素材决定，不统一旋转不同包装。花枝仅在边角或两段之间作连接，照片自带纹理不重复叠加纸粒。


<a id="combination.woody-scent-editorial"></a>

## 木质香氛编辑长页

标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 浅灰米编辑底与黑花影章交替；真实木纹仅是一段近景，不平铺全文。 |
| 图片／装饰素材 | 大产品静物保持矩形，小图左右错落但不旋转；花影拖影来自图像。 |
| 文字归属与阅读顺序 | 上中英短题、长文左对齐，小图对应邻近段落；淡英文只作次级层。 |
| 页面／容器／素材安全区 | 原26–38%小图宽按阅读检验；保护瓶标，字不压高频木裂纹；图窗扣图注净距。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 400 |
| 章节／卖点题 | Songti SC 400 |
| 正文／注释 | Songti SC 400 |
| 英文／数字 | Baskerville 400／400 italic；数字沿对应字体 |

匹配依据与边界：细衬线及留白接近编辑原图；资料说明很密时可单独选 Source Han Sans 400，不整页默认粗黑。


风格标签：二级：自然质朴风 / 侘寂质朴。

归属依据：粗粝木皮与克制瓶身、黑白花影、低饱和色场和疏朗图文共同体现自然材质的静谧对比；编辑版式是组织方式，不仅凭衬线字体判风格。用户木质香氛参考首屏到末尾已分段查看；低分辨率背景细纹不作精确材质判断。按1080px画幅给出近似参数。

| 对象 | 原子引用 | 覆盖与图文关系 |
|---|---|---|
| 色彩 | [暖纸棕](../colors/palettes.md#palette.warm-paper) | 局部tint=#e6e5d9、ink=#33342b、muted-ink=#5e5d51、accent=#80634b、label-bg=#33342b、label-ink=#f0eee2。暗章底=#0c0e09、字=#eeeade；棕色主要来自木料而非全页滤色 |
| Hero | [主场](../layouts/hero-focus.md#layout.image-stage) | H/W=1.8–2.2；上部中英标题，中下部横向朦胧花影；超大淡英文仅作次级背景，不能遮住必要中文 |
| 字体 | [阅读栏](../layouts/airy-and-spacious.md#layout.reading-column) | 细衬线英文标题66–96px，中文标题58–80px，正文30–38px／行高1.65–1.9；不把参考中极小的装饰字当信息承载；留白比阴影与边框更重要 |
| 编辑节奏 | [章节流](../layouts/continuous-flow.md#layout.chapter-flow) | 黑色花影→浅灰短文→黑白图组→产品静物→木纹满幅横章→品牌服务说明→产品收尾；由实际内容取舍，不复制固定营销章节 |
| 小图错落 | [叠层拼贴](../layouts/overlap-and-collage.md#layout.collage) | 复用网格但rotate=0，不默认胶带纸边；图宽约26–38%，左右错位留出正文，不随机重叠 |
| 主产品静物 | [主场](../layouts/hero-focus.md#layout.image-stage) | 独立矩形大图，瓶身与木块对比明确；构图预留标题和瓶标；主图保持高于小图组的视觉权重 |
| 木纹章节 | 真实近景素材＋[章节流](../layouts/continuous-flow.md#layout.chapter-flow) | 用木截面／木皮宏观纹理作为一段转场；不可把少量木纹拉伸铺满长页，文字放实际暗部净空 |
| 局部失焦 | [局部柔焦与薄雾](../surfaces/diffuse-light.md#surface.soft-focus-mist) | 默认blur=0；选用自带横向拖影的花影素材。普通背景柔化可试8–16px，但不能声称复原首屏方向性拖影；雾层默认关闭 |
| 边缘过渡 | [图片渐隐](../surfaces/diffuse-light.md#surface.image-fade) | 只有首屏图像安全空场需融入黑底时才加；其他编辑图片保持矩形边界，避免每张图都被模糊成光团 |

### 材质、配图和清晰层级

- 黑白花影：传达气味与空间的情绪，允许局部失焦和原生拖影；正文不可用同一滤镜。花瓣轮廓仍需有辨识度。
- 木块与瓶身：粗木裂纹／边缘与清洁瓶面产生材质对比。金属或玻璃具体材质以产品资料为准，截图只用于视觉参考；不能对二者统一叠纸纹。
- 木纹横图：提供章节停顿和微距尺度；摄影已有方向性模糊时不额外加全局blur。
- 产品小图组：不同规格或使用形态的真实照片，保持光向、比例与留白一致；错位图组由网格组织，不靠随机旋转冒充编辑感。

浅灰米底可先用实色；只有更清晰参考确认纤维后才复用 [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper)，grain=.04–.08作为轻量试排值，不能将截图缩放纹理直接判断为纸面。木纹、花影、瓶身均保留为实际素材，不新造“木纹噪点”SVG。

长文左对齐，短引言可居中；中英文各有层级，细分隔线约1px、间距80–150px。核对浅字对比、瓶身标签、木纹是否重复平铺、小图错位是否打乱阅读顺序。参考品牌服务、产品用途与广告陈述不自动纳入其他产品的事实。


<a id="combination.menu-kraft-doodle"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 牛皮纸手绘菜品拼贴菜单

**产物适用**：菜单单页竖版。长图／单屏只能借用局部关系，必须重新分配信息密度，不自动串联菜单面。

### 背景、图文关系与安全区

**参考画幅**：710×948，仅为设计比例，不等于印刷毫米尺寸。

整张纸底上的六盘开放拼贴；图注位于各盘邻侧净空，盘圈与涂鸦单独描绘。左上吉祥物是独立纸贴纸，保留浅色异形边，不用通用矢量涂鸦替代；品牌字标另设素材槽。英文Otter靠右、中文大标题跨上部。没有价格证据，不加价格。

背景或异形色卡 → 独立菜品与装饰素材 → 标题、菜名、译名和价格为分层关系；所有文字绑定其所属菜品或分类。背景纹理不能影响正文透明度，照片内原有文字必须清除或排除，不再重复叠写。页面外围至少2%留白；图注与图片可见轮廓至少4–8px；图注和价格保留6px间隔；标签完全落在所属图片或卡片安全区。文字变化时重排邻接对象，不靠缩小字号或裁切掩盖溢出。

### 配方字体与质感

中文标题 Feibo Zheng Dots 400（飞波正点体V2.1，当前四字已整图核验）；品牌使用独立字标资产，禁止缺字回退混排；拉丁标题 Brush Script MT 400；中文图注 Source Han Sans SC 400，英文图注 Chalkboard 400（常规手写字款，不使用伪斜）；不使用得意黑。

以上为本地实际可用候选及字重，不声称识别出原作者字体。先按目标环境核实字体文件、真实字款、中文覆盖与使用许可；不以字体名称相同或400参数相同代替整图视觉验证。字体选择必须连同配色、描边、背景和图文关系一起渲染。纸纹使用独立低对比噪声/纤维层；复杂真实纸纤维与产品摄影属于素材能力，不把规则点阵或裁片背景当成等价实现。

### CSS 组合实现

下面为已实渲染关系的维护源。生产按目标HTML行内化协议处理；文案是参考排版样例，营业事实由Brief绑定，不能沿用演示价格。照片已替换为独立资产槽，不携带原图、局部截图或本机路径。每槽绑定对应菜品，保留素材原比例；参考裁片的临时遮罩不带入生产。正文内联坐标为相对所属画布百分比，cqw字号随画布缩放。缩到手机宽度不代表可读性通过。

```css
.vl-menu-kraft-doodle .panel{position:relative;container-type:inline-size;width:100%;overflow:hidden;font-synthesis:none}.vl-menu-kraft-doodle .n{position:absolute;box-sizing:border-box}.vl-menu-kraft-doodle .text{white-space:pre-wrap;line-height:1.16;overflow-wrap:normal;margin:0}.vl-menu-kraft-doodle .photo{overflow:hidden}.vl-menu-kraft-doodle .break{height:18px;background:#dfdbd2}
```

```html
<section class="vl-menu-kraft-doodle"><main class="panel" data-width="710" data-height="948" style="aspect-ratio:710/948;background:#E4C992"><svg class="n" width="100%" height="100%" style="opacity:0.15;pointer-events:none"><filter id="noise0"><feTurbulence type="fractalNoise" baseFrequency=".67 .19" numOctaves="3" seed="9"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#noise0)"/></svg><div class="n shape" data-node="0:0" style="left:2.112676056338028%;top:2.0042194092827006%;width:95.77464788732394%;height:95.78059071729957%;background:radial-gradient(ellipse at 37% 24%, #F0DDA755 0%, #E4C99200 68%, #BE975E16 100%);border-radius:0;border:none;"></div><div class="n photo" style="left:14.084507042253522%;top:2.109704641350211%;width:17.74647887323944%;height:13.0897583429229%;filter:drop-shadow(0 .15cqw .12cqw #74583b28);border-radius:0.0cqw;"><img data-asset-slot="mascot_sticker" src="{{mascot_sticker_url}}" alt="透明底异形纸贴纸；保留原浅色轮廓和蓝色线稿，不重画成涂鸦" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n shape" data-node="0:2" style="left:0.0%;top:0.0%;width:0.0%;height:0.0%;background:transparent;border-radius:0;border:none;"></div><div class="n photo" style="left:14.366197183098592%;top:15.928270042194093%;width:18.591549295774648%;height:4.606452840963167%;border-radius:0.0cqw;"><img data-asset-slot="brand_wordmark" src="{{brand_wordmark_url}}" alt="已核对品牌文字的独立字标，不能缺字回退混排" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-node="0:4" style="left:34.78873239436619%;top:2.6371308016877637%;width:51.40845070422535%;height:17.932489451476794%;font-family:&quot;Brush Script MT&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:19.577464788732392cqw;color:#593827;text-align:right;">Otter</div><div class="n text" data-node="0:5" style="left:11.830985915492958%;top:20.35864978902954%;width:71.83098591549296%;height:12.974683544303797%;font-family:&quot;Feibo Zheng Dots&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:13.802816901408452cqw;color:#593827;text-align:center;">咖喱满堂</div><div class="n path" data-node="0:6" style="left:74.22535211267606%;top:14.662447257383967%;width:9.43661971830986%;height:10.970464135021098%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M16 35 C6 35 8 29 14 28 C11 20 18 20 21 26 C27 20 34 26 27 32 C34 36 29 43 23 38 C24 47 17 48 16 39 Z M67 11 L74 1 L79 11 L91 12 L82 20 L83 32 L74 26 L63 31 L66 20 L57 16 Z M70 30 L64 42 M76 31 L70 45 M23 43 L20 58 M13 46 L16 57 M21 66 L29 87 L38 61 M33 91 L63 65 M28 91 L48 48 M18 85 L9 67" fill="none" stroke="#60422D" stroke-width="3" stroke-linecap="round"/></svg></div><div class="n photo" style="left:61.267605633802816%;top:32.80590717299578%;width:29.577464788732392%;height:16.350210970464136%;border-radius:0.0cqw;"><img data-asset-slot="dish_1" src="{{dish_1_url}}" alt="本条菜品完整独立素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:8" style="left:60.4225352112676%;top:32.80590717299578%;width:31.12676056338028%;height:16.877637130801688%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M20 16 C-2 32 -1 60 13 79 C31 103 68 105 89 79 M9 31 C-4 58 8 87 37 96" fill="none" stroke="#658EA5" stroke-width="1.25" stroke-linecap="round"/></svg></div><div class="n shape" data-node="0:9" style="left:47.74647887323943%;top:36.075949367088604%;width:8.732394366197182%;height:7.383966244725738%;transform:rotate(9deg);background:#EEDBB0;border-radius:48% 38% 53% 39% / 39% 45% 35% 51%;border:none;"></div><div class="n path" data-node="0:10" style="left:48.732394366197184%;top:36.81434599156118%;width:6.338028169014084%;height:5.274261603375527%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M21 8 Q31 -1 43 9 Q56 -2 66 9 Q88 8 95 27 Q100 48 82 52 L61 45 Q46 44 40 58 Q61 54 62 70 Q59 84 42 75 Q41 100 26 94 Q28 79 15 75 Q-1 64 5 42 Q5 17 21 8 Z M73 24 L76 28 M35 66 Q22 54 16 64" fill="none" stroke="#658EA5" stroke-width="3" stroke-linecap="round"/></svg></div><div class="n text" data-node="0:11" style="left:10.704225352112676%;top:38.81856540084388%;width:32.53521126760563%;height:2.4261603375527425%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.2535211267605635cqw;color:#5C89A3;text-align:left;">◦ 一道汤咖喱 &amp;BBQ慢烤鸡腿</div><div class="n text" data-node="0:12" style="left:13.521126760563378%;top:41.139240506329116%;width:26.056338028169012%;height:4.219409282700422%;font-family:&quot;Chalkboard&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.971830985915493cqw;color:#59452E;text-align:left;">Asoup curry
BBQ Chicken Leg</div><div class="n photo" style="left:12.112676056338028%;top:45.9915611814346%;width:25.915492957746476%;height:14.873417721518987%;border-radius:0.0cqw;"><img data-asset-slot="dish_2" src="{{dish_2_url}}" alt="本条菜品完整独立素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:14" style="left:11.126760563380282%;top:46.20253164556962%;width:27.74647887323944%;height:15.084388185654007%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M30 8 C8 13 -4 34 4 56 C15 89 65 107 87 89 C109 72 92 40 78 31 C70 25 61 20 50 18 M28 12 C6 19 1 42 11 63 C27 91 64 102 85 86" fill="none" stroke="#638DA5" stroke-width="1.3" stroke-linecap="round"/></svg></div><div class="n path" data-node="0:15" style="left:31.83098591549296%;top:44.303797468354425%;width:3.3802816901408446%;height:5.485232067510549%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M38 3 L9 0 L29 14 Q62 28 51 40 Q33 49 63 61 Q80 69 59 79 L92 99" fill="none" stroke="#654A31" stroke-width="5" stroke-linecap="round"/></svg></div><div class="n text" data-node="0:16" style="left:43.239436619718305%;top:45.88607594936709%;width:17.183098591549296%;height:2.4261603375527425%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.2535211267605635cqw;color:#5C89A3;text-align:left;">◦ 葱油鲜虾拌面</div><div class="n text" data-node="0:17" style="left:44.929577464788736%;top:48.20675105485232%;width:28.450704225352112%;height:4.430379746835443%;font-family:&quot;Chalkboard&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.971830985915493cqw;color:#59452E;text-align:left;">scallion oil
Shrimp mixed with noodles</div><div class="n photo" style="left:36.61971830985916%;top:55.379746835443036%;width:27.1830985915493%;height:14.767932489451477%;border-radius:0.0cqw;"><img data-asset-slot="dish_3" src="{{dish_3_url}}" alt="本条菜品完整独立素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:19" style="left:35.774647887323944%;top:54.85232067510548%;width:28.87323943661972%;height:15.822784810126583%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M48 3 C75 -6 97 9 99 33 C104 61 83 87 55 96 C29 108 7 96 2 76 C-5 54 11 19 48 3 Z M10 45 C-3 75 17 98 43 96 C69 93 92 75 98 52" fill="none" stroke="#648EA6" stroke-width="1.2" stroke-linecap="round"/></svg></div><div class="n text" data-node="0:20" style="left:67.88732394366197%;top:54.43037974683544%;width:25.915492957746476%;height:2.4261603375527425%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.2535211267605635cqw;color:#5C89A3;text-align:left;">◦ 一道汤咖喱&amp;炸猪排</div><div class="n text" data-node="0:21" style="left:69.57746478873239%;top:56.856540084388186%;width:16.19718309859155%;height:4.219409282700422%;font-family:&quot;Chalkboard&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.971830985915493cqw;color:#59452E;text-align:left;">Asoup curry
Tonkdesignu</div><div class="n path" data-node="0:22" style="left:85.35211267605634%;top:56.9620253164557%;width:6.901408450704226%;height:6.118143459915612%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M15 22 L0 0 L29 7 M5 6 C46 20 107 49 76 62 C62 68 9 37 24 42 C56 47 112 98 86 99 L45 92" fill="none" stroke="#61432C" stroke-width="4" stroke-linecap="round"/></svg></div><div class="n photo" style="left:62.95774647887325%;top:61.9198312236287%;width:27.042253521126757%;height:17.405063291139243%;border-radius:0.0cqw;"><img data-asset-slot="dish_4" src="{{dish_4_url}}" alt="本条菜品完整独立素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:24" style="left:62.25352112676056%;top:61.60337552742617%;width:28.450704225352112%;height:18.354430379746837%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M45 8 L51 3 L57 5 L60 0 L71 4 C92 9 103 29 98 59 C96 84 76 100 52 98 C24 99 2 80 1 55 C-1 31 18 15 43 11 M39 12 C18 18 1 38 5 61 C10 86 33 96 56 95" fill="none" stroke="#638DA5" stroke-width="1.35" stroke-linecap="round"/></svg></div><div class="n text" data-node="0:25" style="left:9.43661971830986%;top:66.03375527426161%;width:26.76056338028169%;height:2.4261603375527425%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.112676056338028cqw;color:#5C89A3;text-align:left;">◦ 印度咖喱黄油鸡(配薄饼)</div><div class="n text" data-node="0:26" style="left:10.985915492957748%;top:68.45991561181435%;width:25.774647887323944%;height:4.430379746835443%;font-family:&quot;Chalkboard&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.971830985915493cqw;color:#59452E;text-align:left;">Butter Chicken Indian Curry
Paired with pancakes</div><div class="n path" data-node="0:27" style="left:7.323943661971831%;top:68.67088607594937%;width:4.647887323943662%;height:5.063291139240507%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M1 0 Q58 10 41 28 L33 40 L63 50 L56 67 L81 81 L67 92 L99 99" fill="none" stroke="#654A31" stroke-width="4" stroke-linecap="round"/></svg></div><div class="n photo" style="left:9.43661971830986%;top:74.47257383966245%;width:29.43661971830986%;height:14.978902953586498%;border-radius:0.0cqw;"><img data-asset-slot="dish_5" src="{{dish_5_url}}" alt="本条菜品完整独立素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:29" style="left:8.591549295774648%;top:73.94514767932489%;width:30.985915492957744%;height:15.928270042194093%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M75 22 C55 4 31 -5 13 9 C-5 23 -2 51 14 73 C32 99 66 108 87 87 C96 79 99 67 98 59 C107 40 91 24 75 22 Z M9 20 C-3 43 10 72 35 87 C57 102 79 96 91 79" fill="none" stroke="#638DA5" stroke-width="1.2" stroke-linecap="round"/></svg></div><div class="n text" data-node="0:30" style="left:37.605633802816904%;top:72.67932489451476%;width:23.098591549295776%;height:2.4261603375527425%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.2535211267605635cqw;color:#5C89A3;text-align:left;">◦ 川香辣奶油虾面</div><div class="n text" data-node="0:31" style="left:39.436619718309856%;top:75.10548523206751%;width:21.971830985915496%;height:4.430379746835443%;font-family:&quot;Chalkboard&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.971830985915493cqw;color:#59452E;text-align:left;">Sichuan Spicy Cream
Shrimp Noodles</div><div class="n path" data-node="0:32" style="left:56.056338028169016%;top:68.88185654008439%;width:5.492957746478874%;height:5.590717299578059%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M0 24 L99 0 L9 48 L83 35 L25 76 L39 72 L20 97" fill="none" stroke="#654A31" stroke-width="4" stroke-linecap="round"/></svg></div><div class="n photo" style="left:37.605633802816904%;top:82.80590717299579%;width:29.718309859154928%;height:13.924050632911392%;border-radius:0.0cqw;"><img data-asset-slot="dish_6" src="{{dish_6_url}}" alt="本条菜品完整独立素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:34" style="left:36.76056338028169%;top:82.38396624472574%;width:30.985915492957744%;height:14.556962025316455%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M46 5 C69 -5 94 2 98 23 C107 49 88 78 65 91 C40 107 13 99 4 80 C-8 57 17 17 46 5 Z M8 49 C-4 78 20 98 42 96 C64 93 87 77 96 55" fill="none" stroke="#638DA5" stroke-width="1.3" stroke-linecap="round"/></svg></div><div class="n text" data-node="0:35" style="left:68.30985915492957%;top:83.43881856540084%;width:29.577464788732392%;height:2.4261603375527425%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.112676056338028cqw;color:#5C89A3;text-align:left;">◦ 一道汤咖喱 &amp;牛肉汉堡饼</div><div class="n text" data-node="0:36" style="left:69.57746478873239%;top:85.9704641350211%;width:25.492957746478872%;height:4.430379746835443%;font-family:&quot;Chalkboard&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.971830985915493cqw;color:#59452E;text-align:left;">Asoup curry
Beef Burger Cake</div><div class="n path" data-node="0:37" style="left:68.87323943661971%;top:90.71729957805907%;width:9.15492957746479%;height:4.219409282700422%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M1 99 C14 54 44 11 66 30 C92 50 25 112 42 65 C54 33 81 10 95 0 M77 1 L95 0 L89 23" fill="none" stroke="#654A31" stroke-width="2.5" stroke-linecap="round"/></svg></div></main></section>
```

### 验证与适配边界

验证覆盖完整组合的字体、配色、背景／卡片、图片／素材、文字归属及安全区，不能用骨架或字体样张单独代表通过。完整组合评审不等于像素级字标复刻，也不等于已完成印刷校样。参考照片分辨率、独立抠图、准确商标及复杂纸纤维仍依赖正式资产；正式交付需检查长菜名、价格宽度、实际物理尺寸下字号和安全区。


<a id="combination.menu-retro-diner"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 复古餐馆交错图注菜单

**产物适用**：菜单单页竖版。长图／单屏只能借用局部关系，必须重新分配信息密度，不自动串联菜单面。

### 背景、图文关系与安全区

**参考画幅**：658×944，仅为设计比例，不等于印刷毫米尺寸。

左品牌区与右双行标题分开。六图按三列错位，外列上图注、中列下图注，椭圆价签是独立DOM元素；不能把原照片旧价签留在裁图内再叠新价签。

背景或异形色卡 → 独立菜品与装饰素材 → 标题、菜名、译名和价格为分层关系；所有文字绑定其所属菜品或分类。背景纹理不能影响正文透明度，照片内原有文字必须清除或排除，不再重复叠写。页面外围至少2%留白；图注与图片可见轮廓至少4–8px；图注和价格保留6px间隔；标签完全落在所属图片或卡片安全区。文字变化时重排邻接对象，不靠缩小字号或裁切掩盖溢出。

### 配方字体与质感

品牌区 Bodoni 72 400 Italic（真实Book Italic字款），窄高几何处理并描边；标题及菜名 DIN Condensed 700；说明 Source Han Sans SC 400；椭圆价格 Arial Rounded MT Bold 700。

以上为本地实际可用候选及字重，不声称识别出原作者字体。先按目标环境核实字体文件、真实字款、中文覆盖与使用许可；不以字体名称相同或400参数相同代替整图视觉验证。字体选择必须连同配色、描边、背景和图文关系一起渲染。纸纹使用独立低对比噪声/纤维层；复杂真实纸纤维与产品摄影属于素材能力，不把规则点阵或裁片背景当成等价实现。

### CSS 组合实现

下面为已实渲染关系的维护源。生产按目标HTML行内化协议处理；文案是参考排版样例，营业事实由Brief绑定，不能沿用演示价格。照片已替换为独立资产槽，不携带原图、局部截图或本机路径。每槽绑定对应菜品，保留素材原比例；参考裁片的临时遮罩不带入生产。正文内联坐标为相对所属画布百分比，cqw字号随画布缩放。缩到手机宽度不代表可读性通过。

```css
.vl-menu-retro-diner .panel{position:relative;container-type:inline-size;width:100%;overflow:hidden;font-synthesis:none}.vl-menu-retro-diner .n{position:absolute;box-sizing:border-box}.vl-menu-retro-diner .text{white-space:pre-wrap;line-height:1.16;overflow-wrap:normal;margin:0}.vl-menu-retro-diner .photo{overflow:hidden}.vl-menu-retro-diner .break{height:18px;background:#dfdbd2}
```

```html
<section class="vl-menu-retro-diner"><main class="panel" data-width="658" data-height="944" style="aspect-ratio:658/944;background:#f5ecd8"><svg class="n" width="100%" height="100%" style="opacity:0.11;pointer-events:none"><filter id="noise0"><feTurbulence type="fractalNoise" baseFrequency=".67 .19" numOctaves="3" seed="9"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#noise0)"/></svg><div class="n text" data-bind="text-0:0" style="left:11.398176291793312%;top:2.5423728813559325%;width:30.091185410334347%;height:7.627118644067797%;font-family:&quot;Bodoni 72&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:9.270516717325227cqw;color:#f5edda;text-align:center;font-style:italic;transform:scaleX(0.76);transform-origin:top left;-webkit-text-stroke:.7px #173d48;text-shadow:1.5px 1px 0 #173d48;">Lake</div><div class="n text" data-bind="text-0:1" style="left:11.246200607902736%;top:9.216101694915254%;width:30.69908814589666%;height:6.1440677966101696%;font-family:&quot;Bodoni 72&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:7.446808510638298cqw;color:#f5edda;text-align:center;font-style:italic;transform:scaleX(0.76);transform-origin:top left;-webkit-text-stroke:.7px #173d48;text-shadow:1.5px 1px 0 #173d48;">House</div><div class="n shape" data-node="0:2" style="left:21.12462006079027%;top:15.995762711864407%;width:10.638297872340425%;height:2.9661016949152543%;transform:rotate(-5deg);background:#153c46;border-radius:50%;border:1px solid #ad8045;"></div><div class="n text" data-bind="text-0:3" style="left:22.036474164133736%;top:16.41949152542373%;width:8.814589665653495%;height:2.11864406779661%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.21580547112462cqw;color:#d5b97d;text-align:center;">BREWPUB
&amp; DINER</div><div class="n text" data-bind="text-0:4" style="left:36.32218844984803%;top:5.296610169491525%;width:30.3951367781155%;height:6.25%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:6.5349544072948325cqw;color:#153c46;text-align:left;">DINER MENU</div><div class="n text" data-bind="text-0:5" style="left:36.01823708206687%;top:11.016949152542372%;width:42.097264437689965%;height:7.733050847457627%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:9.270516717325227cqw;color:#a87538;text-align:left;">HOT SPECIAL</div><div class="n path" data-node="0:6" style="left:67.17325227963525%;top:4.025423728813559%;width:22.9483282674772%;height:6.779661016949152%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M1 82 L98 82 M7 77 L7 47 L13 47 L13 76 M10 47 L12 9 L15 47 M17 77 L17 40 L29 30 L43 40 L43 77 M15 41 L29 25 L47 40 M22 76 L22 51 L29 51 L29 76 M33 50 L39 50 L39 62 L33 62 Z M45 76 L45 48 L53 48 L53 76 M49 47 L50 2 L52 47 M55 75 L69 75 L69 63 L78 63 L78 77 M58 62 L58 55 M53 56 Q59 44 65 56 Z M81 78 L90 74 L90 62 M91 79 L94 78 L94 64 M2 87 Q28 84 45 88 T96 88 M18 94 L51 94 M60 94 L81 94" fill="none" stroke="#b1854f" stroke-width="0.8" stroke-linecap="round"/></svg></div><div class="n path" data-node="0:7" style="left:78.57142857142857%;top:11.334745762711865%;width:11.398176291793312%;height:7.309322033898305%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M7 4 L95 98 M2 12 L89 99 M91 2 L5 99 M97 9 L12 98 M50 5 C76 5 93 23 93 48 C93 75 75 94 50 94 C25 94 7 75 7 48 C7 22 24 5 50 5 Z M44 42 L50 35 L56 42 L64 45 L59 52 L58 60 L50 58 L42 61 L41 52 L35 46 Z M46 69 Q30 86 50 96 Q70 86 54 69 M40 77 L59 88 M59 77 L41 88" fill="none" stroke="#a87538" stroke-width="1.2" stroke-linecap="round"/></svg></div><div class="n text" data-bind="text-0:8" style="left:82.52279635258358%;top:11.546610169491526%;width:3.7993920972644375%;height:3.4957627118644066%;font-family:&quot;Songti SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.4954407294832825cqw;color:#a87538;text-align:center;">H</div><div class="n text" data-bind="text-0:9" style="left:79.0273556231003%;top:14.088983050847459%;width:3.4954407294832825%;height:2.6483050847457625%;font-family:&quot;Songti SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.343465045592705cqw;color:#a87538;text-align:center;">L</div><div class="n text" data-bind="text-0:10" style="left:85.86626139817629%;top:14.088983050847459%;width:3.64741641337386%;height:2.6483050847457625%;font-family:&quot;Songti SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.343465045592705cqw;color:#a87538;text-align:center;">B</div><div class="n shape" data-node="0:11" style="left:7.446808510638298%;top:19.597457627118644%;width:85.56231003039514%;height:0.1059322033898305%;background:#b18c57;border-radius:0;border:none;"></div><div class="n shape" data-node="0:12" style="left:9.270516717325227%;top:21.398305084745765%;width:24.012158054711247%;height:2.754237288135593%;background:#f5ecd8;border-radius:0;border:1px solid #b18c57;"></div><div class="n text" data-bind="text-0:13" style="left:9.878419452887538%;top:21.927966101694913%;width:22.796352583586625%;height:2.11864406779661%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.43161094224924cqw;color:#153c46;text-align:center;">MACKEREL IN JOSPER</div><div class="n text" data-bind="text-0:14" style="left:8.206686930091186%;top:24.68220338983051%;width:26.443768996960486%;height:3.8135593220338984%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">Macrou în josper cu cartofi
prăjiți și salată din varză
roșie</div><div class="n shape" data-node="0:15" style="left:14.74164133738602%;top:28.8135593220339%;width:13.37386018237082%;height:0.1059322033898305%;background:#bda579;border-radius:0;border:none;"></div><div class="n text" data-bind="text-0:16" style="left:10.030395136778116%;top:29.23728813559322%;width:22.796352583586625%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">200/120/100/40 g</div><div class="n shape" data-node="0:17" style="left:16.109422492401215%;top:30.93220338983051%;width:10.638297872340425%;height:3.7076271186440675%;background:#153c46;border-radius:50%;border:1px solid #ac854e;"></div><div class="n shape" data-node="0:18" style="left:16.565349544072948%;top:31.25%;width:9.72644376899696%;height:3.0720338983050848%;background:#153c46;border-radius:50%;border:1px solid #e0cd9d;"></div><div class="n text" data-bind="text-0:19" style="left:17.02127659574468%;top:31.46186440677966%;width:8.814589665653495%;height:2.860169491525424%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.4954407294832825cqw;color:#f6eedb;text-align:center;">100.</div><div class="n photo" style="left:7.598784194528875%;top:35.27542372881356%;width:27.659574468085108%;height:20.127118644067796%;border-radius:0.0cqw;"><img data-asset-slot="dish-1" src="{{dish_1_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n photo" style="left:36.474164133738604%;top:20.55084745762712%;width:27.659574468085108%;height:20.44491525423729%;border-radius:0.0cqw;"><img data-asset-slot="dish-2" src="{{dish_2_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n shape" data-node="0:22" style="left:45.13677811550152%;top:41.52542372881356%;width:10.638297872340425%;height:3.7076271186440675%;background:#153c46;border-radius:50%;border:1px solid #ac854e;"></div><div class="n shape" data-node="0:23" style="left:45.59270516717325%;top:41.84322033898305%;width:9.72644376899696%;height:3.0720338983050848%;background:#153c46;border-radius:50%;border:1px solid #e0cd9d;"></div><div class="n text" data-bind="text-0:24" style="left:46.048632218844986%;top:42.05508474576271%;width:8.814589665653495%;height:2.860169491525424%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.4954407294832825cqw;color:#f6eedb;text-align:center;">165.</div><div class="n shape" data-node="0:25" style="left:38.753799392097264%;top:46.08050847457627%;width:23.10030395136778%;height:2.754237288135593%;background:#f5ecd8;border-radius:0;border:1px solid #b18c57;"></div><div class="n text" data-bind="text-0:26" style="left:39.361702127659576%;top:46.61016949152542%;width:21.88449848024316%;height:2.11864406779661%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.5835866261398177cqw;color:#153c46;text-align:center;">SALMON STAKE</div><div class="n text" data-bind="text-0:27" style="left:37.38601823708207%;top:49.36440677966102%;width:25.835866261398177%;height:3.8135593220338984%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">Steak de somon cu sos de
frișcă și muștar, cartofi prăjiți
și salată din varză roșie</div><div class="n text" data-bind="text-0:28" style="left:39.361702127659576%;top:53.813559322033896%;width:21.88449848024316%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">150/120/100/40 g</div><div class="n shape" data-node="0:29" style="left:68.38905775075987%;top:21.398305084745765%;width:21.580547112462007%;height:2.754237288135593%;background:#f5ecd8;border-radius:0;border:1px solid #b18c57;"></div><div class="n text" data-bind="text-0:30" style="left:69.14893617021278%;top:21.927966101694913%;width:20.060790273556233%;height:2.11864406779661%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.5835866261398177cqw;color:#153c46;text-align:center;">LULA KEBAB</div><div class="n text" data-bind="text-0:31" style="left:66.10942249240122%;top:24.68220338983051%;width:26.13981762917933%;height:3.8135593220338984%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">Lula-Kebab din carne de
pui și vită, în sos picant de
frișcă</div><div class="n shape" data-node="0:32" style="left:72.49240121580547%;top:28.8135593220339%;width:13.37386018237082%;height:0.1059322033898305%;background:#bda579;border-radius:0;border:none;"></div><div class="n text" data-bind="text-0:33" style="left:68.84498480243161%;top:29.23728813559322%;width:20.66869300911854%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">320 g</div><div class="n shape" data-node="0:34" style="left:73.86018237082067%;top:30.93220338983051%;width:10.638297872340425%;height:3.7076271186440675%;background:#153c46;border-radius:50%;border:1px solid #ac854e;"></div><div class="n shape" data-node="0:35" style="left:74.3161094224924%;top:31.25%;width:9.72644376899696%;height:3.0720338983050848%;background:#153c46;border-radius:50%;border:1px solid #e0cd9d;"></div><div class="n text" data-bind="text-0:36" style="left:74.77203647416414%;top:31.46186440677966%;width:8.814589665653495%;height:2.860169491525424%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.4954407294832825cqw;color:#f6eedb;text-align:center;">105.</div><div class="n photo" style="left:65.34954407294833%;top:35.27542372881356%;width:27.659574468085108%;height:20.127118644067796%;border-radius:0.0cqw;"><img data-asset-slot="dish-3" src="{{dish_3_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:38" style="left:7.598784194528875%;top:56.355932203389834%;width:27.659574468085108%;height:1.8008474576271187%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#a87538;text-align:center;">LAKE HOUSE BREWPUB &amp; DINER</div><div class="n text" data-bind="text-0:39" style="left:36.474164133738604%;top:56.355932203389834%;width:27.659574468085108%;height:1.8008474576271187%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">LAKE HOUSE BREWPUB &amp; DINER</div><div class="n text" data-bind="text-0:40" style="left:65.34954407294833%;top:56.355932203389834%;width:27.659574468085108%;height:1.8008474576271187%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#a87538;text-align:center;">LAKE HOUSE BREWPUB &amp; DINER</div><div class="n shape" data-node="0:41" style="left:10.638297872340425%;top:60.063559322033896%;width:21.580547112462007%;height:2.754237288135593%;background:#f5ecd8;border-radius:0;border:1px solid #b18c57;"></div><div class="n text" data-bind="text-0:42" style="left:11.398176291793312%;top:60.59322033898306%;width:20.060790273556233%;height:2.11864406779661%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.5835866261398177cqw;color:#153c46;text-align:center;">PORK KNUCKLE</div><div class="n text" data-bind="text-0:43" style="left:8.206686930091186%;top:63.347457627118644%;width:26.443768996960486%;height:3.8135593220338984%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">Ciolan de porc cu cartofi
prăjiți, varză murată, sos chili
și ketchup</div><div class="n text" data-bind="text-0:44" style="left:9.878419452887538%;top:67.6906779661017%;width:23.10030395136778%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">540/150/125/50/50 g</div><div class="n shape" data-node="0:45" style="left:16.109422492401215%;top:69.49152542372882%;width:10.638297872340425%;height:3.7076271186440675%;background:#153c46;border-radius:50%;border:1px solid #ac854e;"></div><div class="n shape" data-node="0:46" style="left:16.565349544072948%;top:69.8093220338983%;width:9.72644376899696%;height:3.0720338983050848%;background:#153c46;border-radius:50%;border:1px solid #e0cd9d;"></div><div class="n text" data-bind="text-0:47" style="left:17.02127659574468%;top:70.02118644067797%;width:8.814589665653495%;height:2.860169491525424%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.4954407294832825cqw;color:#f6eedb;text-align:center;">220.</div><div class="n photo" style="left:7.598784194528875%;top:73.83474576271186%;width:27.659574468085108%;height:20.127118644067796%;border-radius:0.0cqw;"><img data-asset-slot="dish-4" src="{{dish_4_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n photo" style="left:36.474164133738604%;top:59.0042372881356%;width:27.659574468085108%;height:20.44491525423729%;border-radius:0.0cqw;"><img data-asset-slot="dish-5" src="{{dish_5_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n shape" data-node="0:50" style="left:45.13677811550152%;top:80.08474576271186%;width:10.638297872340425%;height:3.7076271186440675%;background:#153c46;border-radius:50%;border:1px solid #ac854e;"></div><div class="n shape" data-node="0:51" style="left:45.59270516717325%;top:80.40254237288136%;width:9.72644376899696%;height:3.0720338983050848%;background:#153c46;border-radius:50%;border:1px solid #e0cd9d;"></div><div class="n text" data-bind="text-0:52" style="left:46.048632218844986%;top:80.61440677966102%;width:8.814589665653495%;height:2.860169491525424%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.4954407294832825cqw;color:#f6eedb;text-align:center;">250.</div><div class="n shape" data-node="0:53" style="left:39.66565349544073%;top:84.53389830508475%;width:21.428571428571427%;height:2.754237288135593%;background:#f5ecd8;border-radius:0;border:1px solid #b18c57;"></div><div class="n text" data-bind="text-0:54" style="left:40.27355623100304%;top:85.0635593220339%;width:20.212765957446805%;height:2.11864406779661%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.5835866261398177cqw;color:#153c46;text-align:center;">STEAK RIBEYE</div><div class="n text" data-bind="text-0:55" style="left:37.234042553191486%;top:87.8177966101695%;width:26.13981762917933%;height:3.8135593220338984%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">Steak Ribeye cu legume la grătar
și cartofi prăjiți, sos chili și
ketchup</div><div class="n text" data-bind="text-0:56" style="left:39.361702127659576%;top:92.26694915254238%;width:21.88449848024316%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">450/150/50/50 g</div><div class="n shape" data-node="0:57" style="left:68.38905775075987%;top:60.063559322033896%;width:21.580547112462007%;height:2.754237288135593%;background:#f5ecd8;border-radius:0;border:1px solid #b18c57;"></div><div class="n text" data-bind="text-0:58" style="left:69.14893617021278%;top:60.59322033898306%;width:20.060790273556233%;height:2.11864406779661%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.5835866261398177cqw;color:#153c46;text-align:center;">PORK RIBS BBQ</div><div class="n text" data-bind="text-0:59" style="left:66.10942249240122%;top:63.347457627118644%;width:26.13981762917933%;height:3.8135593220338984%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">Costițe de porc glazurate
cu cartofi prăjiți, sos chili
și ketchup</div><div class="n text" data-bind="text-0:60" style="left:67.62917933130699%;top:67.6906779661017%;width:23.10030395136778%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.3677811550151975cqw;color:#153c46;text-align:center;">380/150/50/50 g</div><div class="n shape" data-node="0:61" style="left:73.86018237082067%;top:69.49152542372882%;width:10.638297872340425%;height:3.7076271186440675%;background:#153c46;border-radius:50%;border:1px solid #ac854e;"></div><div class="n shape" data-node="0:62" style="left:74.3161094224924%;top:69.8093220338983%;width:9.72644376899696%;height:3.0720338983050848%;background:#153c46;border-radius:50%;border:1px solid #e0cd9d;"></div><div class="n text" data-bind="text-0:63" style="left:74.77203647416414%;top:70.02118644067797%;width:8.814589665653495%;height:2.860169491525424%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.4954407294832825cqw;color:#f6eedb;text-align:center;">150.</div><div class="n photo" style="left:65.34954407294833%;top:73.83474576271186%;width:27.659574468085108%;height:20.127118644067796%;border-radius:0.0cqw;"><img data-asset-slot="dish-6" src="{{dish_6_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n shape" data-node="0:65" style="left:25.835866261398177%;top:95.65677966101694%;width:15.653495440729484%;height:0.1059322033898305%;background:#b18c57;border-radius:0;border:none;"></div><div class="n text" data-bind="text-0:66" style="left:42.24924012158054%;top:95.02118644067797%;width:15.19756838905775%;height:1.3771186440677965%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:0.911854103343465cqw;color:#9d783e;text-align:center;">LAKE HOUSE BREWPUB &amp; DINER</div><div class="n shape" data-node="0:67" style="left:58.20668693009119%;top:95.65677966101694%;width:15.653495440729484%;height:0.1059322033898305%;background:#b18c57;border-radius:0;border:none;"></div></main></section>
```

### 验证与适配边界

验证覆盖完整组合的字体、配色、背景／卡片、图片／素材、文字归属及安全区，不能用骨架或字体样张单独代表通过。完整组合评审不等于像素级字标复刻，也不等于已完成印刷校样。参考照片分辨率、独立抠图、准确商标及复杂纸纤维仍依赖正式资产；正式交付需检查长菜名、价格宽度、实际物理尺寸下字号和安全区。


修订约束（2026-09-13）：字标与椭圆标分离保护；加料区按卡片内实际文字边界验收，禁止内容底边越出卡片。887px参考画布中加料正文8.5–9px仅用于该信息密度，转印刷或手机时重新排版，不直接等比缩小。


<a id="combination.menu-orange-combo"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 橙色主推与套餐矩阵菜单

**产物适用**：菜单横版。长图／单屏只能借用局部关系，必须重新分配信息密度，不自动串联菜单面。

### 背景、图文关系与安全区

**参考画幅**：1460×982，仅为设计比例，不等于印刷毫米尺寸。

横版上品牌条、左两大主推、右五组套餐、下两行五列单品。价格与套餐图分属同一条目，主推照片完整，菜品不得重复充数，图组不能压住分类标题。

背景或异形色卡 → 独立菜品与装饰素材 → 标题、菜名、译名和价格为分层关系；所有文字绑定其所属菜品或分类。背景纹理不能影响正文透明度，照片内原有文字必须清除或排除，不再重复叠写。页面外围至少2%留白；图注与图片可见轮廓至少4–8px；图注和价格保留6px间隔；标签完全落在所属图片或卡片安全区。文字变化时重排邻接对象，不靠缩小字号或裁切掩盖溢出。

### 配方字体与质感

中文大标题 Feibo Zheng Dots 400；分类及菜名 FZZJ-DHTMBKSJF 400；价格 Arial 700 Italic（真实Bold Italic字款）；中文功能字 Source Han Sans SC 400。

以上为本地实际可用候选及字重，不声称识别出原作者字体。先按目标环境核实字体文件、真实字款、中文覆盖与使用许可；不以字体名称相同或400参数相同代替整图视觉验证。字体选择必须连同配色、描边、背景和图文关系一起渲染。纸纹使用独立低对比噪声/纤维层；复杂真实纸纤维与产品摄影属于素材能力，不把规则点阵或裁片背景当成等价实现。

### CSS 组合实现

下面为已实渲染关系的维护源。生产按目标HTML行内化协议处理；文案是参考排版样例，营业事实由Brief绑定，不能沿用演示价格。照片已替换为独立资产槽，不携带原图、局部截图或本机路径。每槽绑定对应菜品，保留素材原比例；参考裁片的临时遮罩不带入生产。正文内联坐标为相对所属画布百分比，cqw字号随画布缩放。缩到手机宽度不代表可读性通过。

```css
.vl-menu-orange-combo .panel{position:relative;container-type:inline-size;width:100%;overflow:hidden;font-synthesis:none}.vl-menu-orange-combo .n{position:absolute;box-sizing:border-box}.vl-menu-orange-combo .text{white-space:pre-wrap;line-height:1.16;overflow-wrap:normal;margin:0}.vl-menu-orange-combo .photo{overflow:hidden}.vl-menu-orange-combo .break{height:18px;background:#dfdbd2}
```

```html
<section class="vl-menu-orange-combo"><main class="panel" data-width="1460" data-height="982" style="aspect-ratio:1460/982;background:#F7EEDB"><svg class="n" width="100%" height="100%" style="opacity:0.05;pointer-events:none"><filter id="noise0"><feTurbulence type="fractalNoise" baseFrequency=".67 .19" numOctaves="3" seed="9"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#noise0)"/></svg><div class="n shape" data-node="0:0" style="left:0.0%;top:0.0%;width:100.0%;height:9.164969450101832%;background:#EB510B;border-radius:0;border:none;"></div><div class="n text" data-bind="text-0:1" style="left:1.9863013698630139%;top:1.2219959266802443%;width:15.0%;height:6.924643584521386%;font-family:&quot;Feibo Zheng Dots&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.9726027397260277cqw;color:#FFF7E7;text-align:left;">麻六记</div><div class="n text" data-bind="text-0:2" style="left:17.671232876712327%;top:1.7311608961303464%;width:10.684931506849315%;height:3.360488798370672%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.8493150684931507cqw;color:#FFF7E7;text-align:left;">酸 辣 粉</div><div class="n text" data-bind="text-0:3" style="left:17.73972602739726%;top:5.193482688391039%;width:10.753424657534246%;height:2.4439918533604885%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#FFF7E7;text-align:left;">川渝名小吃</div><div class="n text" data-bind="text-0:4" style="left:82.1917808219178%;top:1.6293279022403258%;width:15.753424657534246%;height:2.5458248472505094%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5753424657534247cqw;color:#FFF7E7;text-align:right;">MALIUJI</div><div class="n text" data-bind="text-0:5" style="left:79.45205479452055%;top:4.786150712830957%;width:18.493150684931507%;height:3.054989816700611%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.8493150684931507cqw;color:#FFF7E7;text-align:right;">400-0286-366</div><div class="n shape" data-node="0:6" style="left:1.9863013698630139%;top:10.692464358452138%;width:26.986301369863014%;height:86.25254582484725%;background:linear-gradient(180deg,#F8EEDB 4%,#F7D7B4 36%,#F27634 64%,#ED510D 100%);border-radius:0;border:none;"></div><div class="n photo" style="left:2.1232876712328768%;top:11.303462321792262%;width:17.602739726027398%;height:25.788088023446427%;border-radius:0.0cqw;"><img data-asset-slot="dish-1" src="{{dish_1_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n photo" style="left:2.4657534246575343%;top:34.317718940936864%;width:25.410958904109588%;height:19.85052987676482%;border-radius:0.0cqw;"><img data-asset-slot="dish-2" src="{{dish_2_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n path" data-node="0:9" style="left:19.17808219178082%;top:18.228105906313647%;width:7.602739726027398%;height:13.441955193482688%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M49 3 C79 0 98 23 96 51 C98 78 82 97 53 98 C23 100 3 79 4 49 C1 25 23 3 49 3 Z" fill="none" stroke="#BC511D" stroke-width="2.2" stroke-linecap="round"/></svg></div><div class="n text" data-bind="text-0:10" style="left:19.726027397260275%;top:19.45010183299389%;width:6.575342465753424%;height:11.09979633401222%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5068493150684932cqw;color:#AA4619;text-align:center;">地道
骨汤熬制
手工制粉
纯正</div><div class="n text" data-bind="text-0:11" style="left:3.287671232876712%;top:54.88798370672098%;width:16.986301369863014%;height:2.5458248472505094%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1643835616438356cqw;color:#FFF6DF;text-align:left;">推荐 ★★★★★</div><div class="n text" data-bind="text-0:12" style="left:3.287671232876712%;top:58.044806517311606%;width:16.43835616438356%;height:3.5641547861507124%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.7808219178082192cqw;color:#FFF8E8;text-align:left;">经典杂酱酸辣粉</div><div class="n text" data-bind="text-0:13" style="left:20.616438356164384%;top:56.72097759674134%;width:6.712328767123288%;height:5.091649694501019%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.945205479452055cqw;color:#FFF8E8;text-align:right;font-style:italic;">¥18</div><div class="n photo" style="left:2.3972602739726026%;top:62.83095723014257%;width:25.54794520547945%;height:24.09033748410995%;border-radius:0.0cqw;"><img data-asset-slot="dish-3" src="{{dish_3_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:15" style="left:3.287671232876712%;top:87.37270875763747%;width:16.78082191780822%;height:2.4439918533604885%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1643835616438356cqw;color:#FFF4DC;text-align:left;">推荐 ★★★★★</div><div class="n text" data-bind="text-0:16" style="left:3.287671232876712%;top:90.22403258655804%;width:16.71232876712329%;height:3.462321792260693%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.7808219178082192cqw;color:#FFF8E8;text-align:left;">超级豪华酸辣粉</div><div class="n text" data-bind="text-0:17" style="left:3.287671232876712%;top:93.9918533604888%;width:17.671232876712327%;height:2.3421588594704685%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1643835616438356cqw;color:#FFF8E8;text-align:left;">（肥肠+牛肉+三脆+牛杂）</div><div class="n text" data-bind="text-0:18" style="left:20.616438356164384%;top:90.020366598778%;width:6.712328767123288%;height:5.193482688391039%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.945205479452055cqw;color:#FFF8E8;text-align:right;font-style:italic;">¥38</div><div class="n text" data-bind="text-0:19" style="left:30.82191780821918%;top:11.710794297352342%;width:26.71232876712329%;height:11.507128309572302%;font-family:&quot;Feibo Zheng Dots&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:6.301369863013699cqw;color:#1E1B15;text-align:center;">超值会员</div><div class="n shape" data-node="0:20" style="left:31.506849315068493%;top:22.912423625254583%;width:24.863013698630137%;height:11.303462321792262%;transform:rotate(-3deg);clip-path:polygon(1% 12%,53% 4%,98% 0%,100% 33%,94% 36%,98% 79%,64% 86%,62% 96%,11% 100%,13% 85%,0% 84%,0% 62%,8% 58%);background:#EF5A14;border-radius:0;border:none;"></div><div class="n text" data-bind="text-0:21" style="left:32.602739726027394%;top:21.792260692464357%;width:18.424657534246574%;height:12.423625254582484%;font-family:&quot;Feibo Zheng Dots&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:7.260273972602739cqw;color:#1E1B15;text-align:center;">套餐</div><div class="n text" data-bind="text-0:22" style="left:48.6986301369863%;top:29.124236252545828%;width:5.136986301369863%;height:3.8696537678207736%;font-family:&quot;DIN Condensed&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:0.8904109589041096cqw;color:#261F16;text-align:center;">MALIUJI
酸辣粉</div><div class="n path" data-node="0:23" style="left:49.45205479452055%;top:24.338085539714868%;width:7.397260273972603%;height:7.841140529531568%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M3 30 C24 1 69 0 77 28 C88 63 61 84 53 56 C48 31 79 7 88 45 L93 77 M76 64 L94 80 L100 54" fill="none" stroke="#211B13" stroke-width="5" stroke-linecap="round"/></svg></div><div class="n text" data-bind="text-0:24" style="left:61.438356164383556%;top:12.118126272912424%;width:14.315068493150685%;height:3.2586558044806515%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.7808219178082192cqw;color:#B94D20;text-align:left;">必点单人套餐</div><div class="n text" data-bind="text-0:25" style="left:61.57534246575342%;top:15.376782077393075%;width:10.479452054794521%;height:5.39714867617108%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.808219178082192cqw;color:#C54912;text-align:left;font-style:italic;">¥24</div><div class="n photo" style="left:59.24657534246576%;top:20.061099796334013%;width:13.972602739726028%;height:10.386965376782078%;border-radius:0.0cqw;"><img data-asset-slot="dish-4" src="{{dish_4_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n photo" style="left:76.78082191780821%;top:12.830957230142568%;width:15.273972602739727%;height:11.35437881873727%;border-radius:0.0cqw;"><img data-asset-slot="dish-5" src="{{dish_5_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:28" style="left:77.19178082191782%;top:24.84725050916497%;width:16.36986301369863%;height:3.2586558044806515%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.7808219178082192cqw;color:#B94D20;text-align:left;">经典单人套餐</div><div class="n text" data-bind="text-0:29" style="left:77.32876712328766%;top:28.30957230142566%;width:11.301369863013697%;height:4.786150712830957%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.8767123287671232cqw;color:#C54912;text-align:left;font-style:italic;">¥20</div><div class="n text" data-bind="text-0:30" style="left:31.164383561643838%;top:36.96537678207739%;width:14.383561643835616%;height:3.1568228105906315%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.8493150684931507cqw;color:#B94D20;text-align:left;">经典双人餐</div><div class="n text" data-bind="text-0:31" style="left:31.232876712328768%;top:40.42769857433808%;width:9.520547945205479%;height:5.7026476578411405%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.0136986301369864cqw;color:#C54912;text-align:left;font-style:italic;">¥52</div><div class="n photo" style="left:36.36986301369863%;top:44.5010183299389%;width:13.013698630136986%;height:12.293098986170964%;border-radius:0.0cqw;"><img data-asset-slot="dish-6" src="{{dish_6_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:33" style="left:53.90410958904109%;top:34.92871690427698%;width:14.794520547945206%;height:3.2586558044806515%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.8493150684931507cqw;color:#B94D20;text-align:left;">经典双人餐</div><div class="n text" data-bind="text-0:34" style="left:54.041095890410965%;top:38.69653767820774%;width:9.794520547945206%;height:5.7026476578411405%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.0136986301369864cqw;color:#C54912;text-align:left;font-style:italic;">¥66</div><div class="n photo" style="left:58.83561643835616%;top:43.58452138492871%;width:13.013698630136986%;height:13.899618418896459%;border-radius:0.0cqw;"><img data-asset-slot="dish-7" src="{{dish_7_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:36" style="left:75.89041095890411%;top:36.252545824847246%;width:15.753424657534246%;height:3.360488798370672%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.8493150684931507cqw;color:#B94D20;text-align:left;">豪华双人套餐</div><div class="n text" data-bind="text-0:37" style="left:76.02739726027397%;top:40.020366598778004%;width:10.136986301369863%;height:5.7026476578411405%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.0136986301369864cqw;color:#C54912;text-align:left;font-style:italic;">¥80</div><div class="n photo" style="left:81.23287671232877%;top:43.58452138492871%;width:13.013698630136986%;height:12.431012103880207%;border-radius:0.0cqw;"><img data-asset-slot="dish-8" src="{{dish_8_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n shape" data-node="0:39" style="left:30.34246575342466%;top:62.52545824847251%;width:67.6027397260274%;height:34.419551934826885%;background:linear-gradient(180deg,#ED691E 0%,#F3B787 23%,#F7EBD7 54%,#F7EEDB 100%);border-radius:49px 61px 8px 8px / 43px 52px 8px 8px;border:none;"></div><div class="n text" data-bind="text-0:40" style="left:31.506849315068493%;top:57.5356415478615%;width:29.93150684931507%;height:5.6008146639511205%;font-family:&quot;Feibo Zheng Dots&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.8767123287671232cqw;color:#B84A19;text-align:left;">招牌酸辣粉系列</div><div class="n text" data-bind="text-0:41" style="left:80.95890410958904%;top:59.67413441955194%;width:16.095890410958905%;height:2.9531568228105907%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5068493150684932cqw;color:#B84A19;text-align:right;">精选红薯 手制鲜粉</div><div class="n shape" data-node="0:42" style="left:31.780821917808222%;top:80.44806517311609%;width:64.65753424657534%;height:0.10183299389002036%;background:#DFCCB3;border-radius:0;border:none;"></div><div class="n shape" data-node="0:43" style="left:71.5068493150685%;top:65.071283095723%;width:0.0684931506849315%;height:31.05906313645621%;background:#E4CDB3;border-radius:0;border:none;"></div><div class="n text" data-bind="text-0:44" style="left:31.438356164383563%;top:64.56211812627292%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">经典杂酱酸辣粉</div><div class="n photo" style="left:32.32876712328767%;top:67.92260692464357%;width:9.315068493150685%;height:8.024820602622912%;border-radius:0.0cqw;"><img data-asset-slot="dish-9" src="{{dish_9_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:46" style="left:33.21917808219178%;top:76.37474541751527%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥16</div><div class="n text" data-bind="text-0:47" style="left:44.86301369863014%;top:64.56211812627292%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">泡椒三脆酸辣粉</div><div class="n photo" style="left:45.75342465753425%;top:67.92260692464357%;width:9.315068493150685%;height:7.950516708154182%;border-radius:0.0cqw;"><img data-asset-slot="dish-10" src="{{dish_10_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:49" style="left:46.64383561643836%;top:76.37474541751527%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥22</div><div class="n text" data-bind="text-0:50" style="left:58.28767123287671%;top:64.56211812627292%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">红烧肉酸辣粉</div><div class="n photo" style="left:59.178082191780824%;top:67.92260692464357%;width:9.315068493150685%;height:8.024820602622912%;border-radius:0.0cqw;"><img data-asset-slot="dish-11" src="{{dish_11_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:52" style="left:60.06849315068493%;top:76.37474541751527%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥22</div><div class="n text" data-bind="text-0:53" style="left:72.80821917808218%;top:64.56211812627292%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">清汤杂酱粉</div><div class="n photo" style="left:73.6986301369863%;top:67.92260692464357%;width:9.315068493150685%;height:8.024820602622912%;border-radius:0.0cqw;"><img data-asset-slot="dish-12" src="{{dish_12_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:55" style="left:74.58904109589041%;top:76.37474541751527%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥18</div><div class="n text" data-bind="text-0:56" style="left:85.75342465753425%;top:64.56211812627292%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">番茄肉酱粉</div><div class="n photo" style="left:86.64383561643835%;top:67.92260692464357%;width:9.315068493150685%;height:8.024820602622912%;border-radius:0.0cqw;"><img data-asset-slot="dish-13" src="{{dish_13_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:58" style="left:87.53424657534246%;top:76.37474541751527%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥18</div><div class="n text" data-bind="text-0:59" style="left:31.438356164383563%;top:82.28105906313645%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">牛杂酸辣粉</div><div class="n photo" style="left:32.465753424657535%;top:85.64154786150712%;width:9.04109589041096%;height:7.907032466754524%;border-radius:0.0cqw;"><img data-asset-slot="dish-14" src="{{dish_14_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:61" style="left:33.21917808219178%;top:94.09368635437882%;width:7.602739726027398%;height:4.480651731160896%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥24</div><div class="n text" data-bind="text-0:62" style="left:44.86301369863014%;top:82.28105906313645%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">肥肠酸辣粉</div><div class="n photo" style="left:45.89041095890411%;top:85.64154786150712%;width:9.04109589041096%;height:8.03881634120043%;border-radius:0.0cqw;"><img data-asset-slot="dish-15" src="{{dish_15_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:64" style="left:46.64383561643836%;top:94.09368635437882%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥26</div><div class="n text" data-bind="text-0:65" style="left:58.28767123287671%;top:82.28105906313645%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">红烧牛肉酸辣粉</div><div class="n photo" style="left:59.31506849315068%;top:85.64154786150712%;width:9.04109589041096%;height:8.03881634120043%;border-radius:0.0cqw;"><img data-asset-slot="dish-16" src="{{dish_16_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:67" style="left:60.06849315068493%;top:94.09368635437882%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥26</div><div class="n text" data-bind="text-0:68" style="left:72.80821917808218%;top:82.28105906313645%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">红烧肉粉</div><div class="n photo" style="left:73.83561643835617%;top:85.64154786150712%;width:9.04109589041096%;height:8.03881634120043%;border-radius:0.0cqw;"><img data-asset-slot="dish-17" src="{{dish_17_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:70" style="left:74.58904109589041%;top:94.09368635437882%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥22</div><div class="n text" data-bind="text-0:71" style="left:85.75342465753425%;top:82.28105906313645%;width:11.164383561643836%;height:2.74949083503055%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.36986301369863cqw;color:#261D14;text-align:center;">冒节子肥肠粉</div><div class="n photo" style="left:86.78082191780821%;top:85.64154786150712%;width:9.04109589041096%;height:8.03881634120043%;border-radius:0.0cqw;"><img data-asset-slot="dish-18" src="{{dish_18_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:73" style="left:87.53424657534246%;top:94.09368635437882%;width:7.602739726027398%;height:3.6659877800407332%;font-family:&quot;Arial&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.1232876712328768cqw;color:#BF4915;text-align:center;font-style:italic;">¥26</div></main></section>
```

### 验证与适配边界

验证覆盖完整组合的字体、配色、背景／卡片、图片／素材、文字归属及安全区，不能用骨架或字体样张单独代表通过。完整组合评审不等于像素级字标复刻，也不等于已完成印刷校样。参考照片分辨率、独立抠图、准确商标及复杂纸纤维仍依赖正式资产；正式交付需检查长菜名、价格宽度、实际物理尺寸下字号和安全区。


<a id="combination.menu-pastel-dessert"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 柔色甜品异形卡片与双语价目菜单

**产物适用**：菜单多面横版。长图／单屏只能借用局部关系，必须重新分配信息密度，不自动串联菜单面。

### 背景、图文关系与安全区

**参考画幅**：887×625；887×632，仅为设计比例，不等于印刷毫米尺寸。

两个独立横版面。第一面粉色大异形冰品区、米白咖啡区、浅绿麻薯区；图片可以突破色卡但不能侵入图注净空。第二面左品牌竖条、两列品类价目与底部加料区，不把两个面拼成长菜单。

背景或异形色卡 → 独立菜品与装饰素材 → 标题、菜名、译名和价格为分层关系；所有文字绑定其所属菜品或分类。背景纹理不能影响正文透明度，照片内原有文字必须清除或排除，不再重复叠写。页面外围至少2%留白；图注与图片可见轮廓至少4–8px；图注和价格保留6px间隔；标签完全落在所属图片或卡片安全区。文字变化时重排邻接对象，不靠缩小字号或裁切掩盖溢出。

### 配方字体与质感

英文标题 Arial Rounded MT Bold 700；中文标题 FZZJ-DHTMBKSJF 400；下页正文及价格 Source Han Sans SC 400，正文约10.5–11.5px（887画布）；正文不用细小书法体。

以上为本地实际可用候选及字重，不声称识别出原作者字体。先按目标环境核实字体文件、真实字款、中文覆盖与使用许可；不以字体名称相同或400参数相同代替整图视觉验证。字体选择必须连同配色、描边、背景和图文关系一起渲染。纸纹使用独立低对比噪声/纤维层；复杂真实纸纤维与产品摄影属于素材能力，不把规则点阵或裁片背景当成等价实现。

### CSS 组合实现

下面为已实渲染关系的维护源。生产按目标HTML行内化协议处理；文案是参考排版样例，营业事实由Brief绑定，不能沿用演示价格。照片已替换为独立资产槽，不携带原图、局部截图或本机路径。每槽绑定对应菜品，保留素材原比例；参考裁片的临时遮罩不带入生产。正文内联坐标为相对所属画布百分比，cqw字号随画布缩放。缩到手机宽度不代表可读性通过。

```css
.vl-menu-pastel-dessert .panel{position:relative;container-type:inline-size;width:100%;overflow:hidden;font-synthesis:none}.vl-menu-pastel-dessert .n{position:absolute;box-sizing:border-box}.vl-menu-pastel-dessert .text{white-space:pre-wrap;line-height:1.16;overflow-wrap:normal;margin:0}.vl-menu-pastel-dessert .photo{overflow:hidden}.vl-menu-pastel-dessert .break{height:18px;background:#dfdbd2}
```

```html
<section class="vl-menu-pastel-dessert"><main class="panel" data-width="887" data-height="625" style="aspect-ratio:887/625;background:#c6e3c9"><svg class="n" width="100%" height="100%" style="opacity:0.05;pointer-events:none"><filter id="noise0"><feTurbulence type="fractalNoise" baseFrequency=".67 .19" numOctaves="3" seed="9"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#noise0)"/></svg><div class="n shape" data-node="0:0" style="left:3.9458850056369785%;top:18.08%;width:48.47801578354002%;height:78.4%;transform:rotate(-5deg);background:#efc1c8;border-radius:47% 58% 49% 38% / 41% 36% 61% 59%;border:none;"></div><div class="n shape" data-node="0:1" style="left:50.28184892897407%;top:4.8%;width:46.89966178128523%;height:55.2%;background:#faf8e6;border-radius:49% 33% 24% 31% / 28% 34% 37% 33%;border:none;"></div><div class="n shape" data-node="0:2" style="left:50.84554678692221%;top:62.56%;width:45.88500563697858%;height:33.76%;transform:rotate(-2deg);background:#e1efb3;border-radius:35% 47% 29% 43% / 39% 33% 50% 42%;border:none;"></div><div class="n shape" data-node="0:3" style="left:2.593010146561443%;top:3.6799999999999997%;width:10.259301014656144%;height:15.36%;transform:rotate(-6deg);background:#efc6cb;border-radius:48% 51% 42% 47% / 43% 48% 52% 49%;border:3px solid #fff7e9;"></div><div class="n path" data-node="0:4" style="left:4.735062006764374%;top:5.92%;width:5.975197294250282%;height:7.68%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M21 43 C5 31 16 12 34 22 C43 8 64 10 72 24 C92 17 100 37 83 46 L85 69 C78 87 28 89 19 68 Z M35 48 L36 53 M64 48 L65 53 M44 65 Q50 71 57 64" fill="#f4d5d3" stroke="#b48285" stroke-width="3" stroke-linecap="round"/></svg></div><div class="n text" data-bind="text-0:5" style="left:3.269447576099211%;top:13.76%;width:9.357384441939121%;height:4.0%;font-family:&quot;Brush Script MT&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.142051860202931cqw;color:#a77379;text-align:center;">Lucky Joy</div><div class="n text" data-bind="text-0:6" style="left:14.430665163472378%;top:3.52%;width:19.84216459977452%;height:15.040000000000001%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:4.3968432919954905cqw;color:#fffbee;text-align:left;">Shaved
Ice</div><div class="n text" data-bind="text-0:7" style="left:33.370913190529876%;top:4.16%;width:12.73957158962796%;height:8.16%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:4.8478015783540025cqw;color:#69a67e;text-align:left;">雪花</div><div class="n text" data-bind="text-0:8" style="left:30.665163472378804%;top:11.52%;width:16.1217587373168%;height:6.72%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.720405862457723cqw;color:#69a67e;text-align:center;">冰冰滋</div><div class="n photo" style="left:9.92108229988726%;top:18.08%;width:19.95490417136415%;height:27.242608695652176%;border-radius:0.0cqw;"><img data-asset-slot="dish-1" src="{{dish_1_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:10" style="left:30.101465614430666%;top:21.12%;width:19.729425028184895%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.4656144306651635cqw;color:#65564e;text-align:left;">Mango Pomelo Sago</div><div class="n text" data-bind="text-0:11" style="left:30.101465614430666%;top:24.16%;width:12.62683201803833%;height:5.4399999999999995%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#65564e;text-align:left;">何以解愁
杨枝甘露</div><div class="n text" data-bind="text-0:12" style="left:30.214205186020294%;top:29.759999999999998%;width:8.793686583990981%;height:3.52%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.029312288613303cqw;color:#76a781;text-align:left;">£9.5</div><div class="n photo" style="left:32.581736189402484%;top:30.080000000000002%;width:19.95490417136415%;height:26.105027932960894%;border-radius:0.0cqw;"><img data-asset-slot="dish-2" src="{{dish_2_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:14" style="left:24.01352874859076%;top:46.56%;width:9.244644870349493%;height:4.4799999999999995%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.2401352874859075cqw;color:#65564e;text-align:left;">Red bean
matcha</div><div class="n text" data-bind="text-0:15" style="left:24.01352874859076%;top:51.2%;width:9.244644870349493%;height:2.4%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#65564e;text-align:left;">红豆抹茶刨冰</div><div class="n text" data-bind="text-0:16" style="left:24.01352874859076%;top:54.08%;width:9.244644870349493%;height:3.36%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.6910935738444193cqw;color:#76a781;text-align:left;">£9.5</div><div class="n photo" style="left:2.593010146561443%;top:41.28%;width:21.08229988726043%;height:22.517113402061856%;border-radius:0.0cqw;"><img data-asset-slot="dish-3" src="{{dish_3_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:18" style="left:7.328072153325817%;top:64.8%;width:14.656144306651633%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#65564e;text-align:left;">Strawberry</div><div class="n text" data-bind="text-0:19" style="left:7.328072153325817%;top:67.84%;width:15.219842164599775%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.6910935738444193cqw;color:#65564e;text-align:left;">莓莓郁郁了</div><div class="n text" data-bind="text-0:20" style="left:7.440811724915446%;top:72.0%;width:8.568207440811724%;height:3.52%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.029312288613303cqw;color:#76a781;text-align:left;">£9.5</div><div class="n text" data-bind="text-0:21" style="left:24.577226606538897%;top:57.599999999999994%;width:13.303269447576099%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.4656144306651635cqw;color:#65564e;text-align:left;">Bubble Milk Tea</div><div class="n text" data-bind="text-0:22" style="left:24.577226606538897%;top:60.64000000000001%;width:12.063134160090192%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#65564e;text-align:left;">你珍的是嘛</div><div class="n text" data-bind="text-0:23" style="left:24.689966178128522%;top:64.64%;width:7.440811724915446%;height:3.52%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.029312288613303cqw;color:#76a781;text-align:left;">£9.2</div><div class="n photo" style="left:32.91995490417137%;top:60.0%;width:19.052987598647125%;height:22.65921787709497%;border-radius:0.0cqw;"><img data-asset-slot="dish-4" src="{{dish_4_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n photo" style="left:15.89627959413754%;top:68.8%;width:20.180383314543406%;height:29.73551912568306%;border-radius:0.0cqw;"><img data-asset-slot="dish-5" src="{{dish_5_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:26" style="left:9.357384441939121%;top:76.64%;width:9.92108229988726%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.4656144306651635cqw;color:#65564e;text-align:left;">Chocolate</div><div class="n text" data-bind="text-0:27" style="left:9.470124013528748%;top:79.84%;width:7.7790304396843295%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.6910935738444193cqw;color:#65564e;text-align:left;">巧克力</div><div class="n text" data-bind="text-0:28" style="left:9.582863585118377%;top:84.0%;width:7.215332581736189%;height:3.6799999999999997%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.029312288613303cqw;color:#76a781;text-align:left;">£9.2</div><div class="n text" data-bind="text-0:29" style="left:53.10033821871477%;top:4.32%;width:20.293122886133034%;height:15.040000000000001%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:4.3968432919954905cqw;color:#edafb7;text-align:left;">Lucky
Coffee</div><div class="n text" data-bind="text-0:30" style="left:71.47688838782412%;top:7.68%;width:13.416009019165728%;height:10.879999999999999%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.1567080045095826cqw;color:#79ad88;text-align:center;">牛马
口服液</div><div class="n photo" style="left:85.56933483652762%;top:3.84%;width:10.033821871476889%;height:16.77782178217822%;border-radius:0.0cqw;"><img data-asset-slot="dish-6" src="{{dish_6_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:32" style="left:55.58060879368658%;top:22.24%;width:17.925591882750847%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Orange C Americano</div><div class="n text" data-bind="text-0:33" style="left:55.58060879368658%;top:24.959999999999997%;width:11.61217587373168%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">橙C美式</div><div class="n text" data-bind="text-0:34" style="left:68.5456595264938%;top:24.959999999999997%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:35" style="left:55.58060879368658%;top:28.16%;width:17.925591882750847%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Grape Americano</div><div class="n text" data-bind="text-0:36" style="left:55.58060879368658%;top:30.880000000000003%;width:11.61217587373168%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">葡你没事</div><div class="n text" data-bind="text-0:37" style="left:68.5456595264938%;top:30.880000000000003%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:38" style="left:55.58060879368658%;top:34.08%;width:18.1510710259301%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.2965050732807215cqw;color:#625e50;text-align:left;">Green Grape Americano</div><div class="n text" data-bind="text-0:39" style="left:55.58060879368658%;top:36.8%;width:11.61217587373168%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">人间青醒</div><div class="n text" data-bind="text-0:40" style="left:68.5456595264938%;top:36.8%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:41" style="left:55.58060879368658%;top:40.0%;width:18.26381059751973%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.33032694475761cqw;color:#625e50;text-align:left;">Strawberry Americano</div><div class="n text" data-bind="text-0:42" style="left:55.58060879368658%;top:42.72%;width:11.61217587373168%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">莓有心事</div><div class="n text" data-bind="text-0:43" style="left:68.5456595264938%;top:42.72%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:44" style="left:55.58060879368658%;top:45.92%;width:17.925591882750847%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Lychee Americano</div><div class="n text" data-bind="text-0:45" style="left:55.58060879368658%;top:48.64%;width:11.61217587373168%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">理智没事</div><div class="n text" data-bind="text-0:46" style="left:68.5456595264938%;top:48.64%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:47" style="left:55.58060879368658%;top:51.839999999999996%;width:18.038331454340472%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Pineapple Americano</div><div class="n text" data-bind="text-0:48" style="left:55.58060879368658%;top:54.559999999999995%;width:11.61217587373168%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">喂，凤梨</div><div class="n text" data-bind="text-0:49" style="left:68.5456595264938%;top:54.559999999999995%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:50" style="left:75.19729425028186%;top:22.24%;width:19.165727170236753%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.33032694475761cqw;color:#625e50;text-align:left;">Green Apple Americano</div><div class="n text" data-bind="text-0:51" style="left:75.19729425028186%;top:24.959999999999997%;width:12.62683201803833%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">青苹果美式</div><div class="n text" data-bind="text-0:52" style="left:89.62795941375423%;top:24.959999999999997%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:53" style="left:75.19729425028186%;top:28.16%;width:19.165727170236753%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Guava Americano</div><div class="n text" data-bind="text-0:54" style="left:75.19729425028186%;top:30.880000000000003%;width:12.62683201803833%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">芭乐美式</div><div class="n text" data-bind="text-0:55" style="left:89.62795941375423%;top:30.880000000000003%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£5.5</div><div class="n text" data-bind="text-0:56" style="left:75.19729425028186%;top:34.08%;width:19.165727170236753%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Latte  Iced/Hot</div><div class="n text" data-bind="text-0:57" style="left:75.19729425028186%;top:36.8%;width:12.62683201803833%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">拿捏</div><div class="n text" data-bind="text-0:58" style="left:89.62795941375423%;top:36.8%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£4.0</div><div class="n text" data-bind="text-0:59" style="left:75.19729425028186%;top:40.0%;width:19.165727170236753%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Americano  Iced/Hot</div><div class="n text" data-bind="text-0:60" style="left:75.19729425028186%;top:42.72%;width:12.62683201803833%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">没事</div><div class="n text" data-bind="text-0:61" style="left:89.62795941375423%;top:42.72%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£3.2</div><div class="n text" data-bind="text-0:62" style="left:75.19729425028186%;top:45.6%;width:19.39120631341601%;height:2.4%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.1837655016910935cqw;color:#625e50;text-align:left;">Ice Cream Coconut Latte</div><div class="n text" data-bind="text-0:63" style="left:75.19729425028186%;top:48.64%;width:13.641488162344984%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5219842164599773cqw;color:#625e50;text-align:left;">冰淇淋椰椰拿铁</div><div class="n text" data-bind="text-0:64" style="left:89.62795941375423%;top:48.64%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£6.0</div><div class="n text" data-bind="text-0:65" style="left:75.19729425028186%;top:51.839999999999996%;width:19.165727170236753%;height:2.7199999999999998%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.3528748590755355cqw;color:#625e50;text-align:left;">Tiramisu Latte</div><div class="n text" data-bind="text-0:66" style="left:75.19729425028186%;top:54.559999999999995%;width:13.528748590755354%;height:3.04%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#625e50;text-align:left;">提拉米苏拿铁</div><div class="n text" data-bind="text-0:67" style="left:89.62795941375423%;top:54.559999999999995%;width:4.3968432919954905%;height:3.04%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79ab87;text-align:right;">£6.0</div><div class="n text" data-bind="text-0:68" style="left:53.43855693348365%;top:64.0%;width:17.36189402480271%;height:5.4399999999999995%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.494926719278467cqw;color:#6aa56d;text-align:left;">Rice Ball</div><div class="n text" data-bind="text-0:69" style="left:69.67305524239008%;top:64.96%;width:7.666290868094701%;height:4.32%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.818489289740699cqw;color:#efb7bd;text-align:left;">With</div><div class="n text" data-bind="text-0:70" style="left:53.43855693348365%;top:69.12%;width:27.73393461104848%;height:5.76%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:3.3821871476888385cqw;color:#6aa56d;text-align:left;">Cheese Cream</div><div class="n text" data-bind="text-0:71" style="left:78.24126268320181%;top:63.04%;width:17.023675310033823%;height:7.199999999999999%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.9458850056369785cqw;color:#70a773;text-align:left;">奶怪丸子</div><div class="n photo" style="left:80.15783540022548%;top:70.88%;width:15.219842164599775%;height:23.935135135135134%;border-radius:0.0cqw;"><img data-asset-slot="dish-7" src="{{dish_7_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-0:73" style="left:55.01691093573844%;top:75.84%;width:9.582863585118377%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">Original</div><div class="n text" data-bind="text-0:74" style="left:55.01691093573844%;top:78.88%;width:5.975197294250282%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">原味</div><div class="n text" data-bind="text-0:75" style="left:62.119503945885%;top:78.88%;width:4.284103720405862%;height:3.2%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79a47a;text-align:right;">£4.8</div><div class="n text" data-bind="text-0:76" style="left:68.65839909808342%;top:75.84%;width:9.470124013528748%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">Matcha</div><div class="n text" data-bind="text-0:77" style="left:68.65839909808342%;top:78.88%;width:4.96054114994363%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">抹茶</div><div class="n text" data-bind="text-0:78" style="left:74.97181510710259%;top:78.88%;width:4.1713641488162345%;height:3.2%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79a47a;text-align:right;">£5.2</div><div class="n text" data-bind="text-0:79" style="left:55.01691093573844%;top:82.56%;width:11.837655016910936%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">Chocolate</div><div class="n text" data-bind="text-0:80" style="left:55.01691093573844%;top:85.6%;width:5.975197294250282%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">巧克力</div><div class="n text" data-bind="text-0:81" style="left:62.119503945885%;top:85.6%;width:4.284103720405862%;height:3.2%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79a47a;text-align:right;">£5.0</div><div class="n text" data-bind="text-0:82" style="left:68.65839909808342%;top:82.56%;width:9.470124013528748%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">Oreo</div><div class="n text" data-bind="text-0:83" style="left:68.65839909808342%;top:85.6%;width:5.2987598647125145%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">奥利奥</div><div class="n text" data-bind="text-0:84" style="left:74.97181510710259%;top:85.6%;width:4.1713641488162345%;height:3.2%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79a47a;text-align:right;">£5.2</div><div class="n text" data-bind="text-0:85" style="left:60.20293122886133%;top:89.28%;width:12.514092446448705%;height:2.88%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">Tiramisu</div><div class="n text" data-bind="text-0:86" style="left:60.20293122886133%;top:92.32000000000001%;width:8.117249154453212%;height:3.2%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.5783540022547913cqw;color:#627550;text-align:left;">提拉米苏</div><div class="n text" data-bind="text-0:87" style="left:69.56031567080045%;top:92.32000000000001%;width:4.3968432919954905%;height:3.2%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:1.5783540022547913cqw;color:#79a47a;text-align:right;">£5.0</div><div class="n path" data-node="0:88" style="left:4.96054114994363%;top:24.64%;width:3.494926719278467%;height:5.76%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M50 4 L50 96 M5 25 L95 75 M5 75 L95 25 M36 10 L50 23 L64 10 M36 90 L50 77 L64 90" fill="none" stroke="#fffbea" stroke-width="5" stroke-linecap="round"/></svg></div><div class="n path" data-node="0:89" style="left:39.120631341600905%;top:87.83999999999999%;width:9.019165727170236%;height:6.72%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M3 93 C24 25 80 3 69 56 C63 92 41 54 65 28 C76 15 90 13 98 17 M6 99 C29 43 69 12 58 55" fill="none" stroke="#fff7e6" stroke-width="3" stroke-linecap="round"/></svg></div><div class="n path" data-node="0:90" style="left:47.23788049605411%;top:53.92%;width:6.087936865839909%;height:5.92%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M9 65 C35 57 71 7 89 13 C106 22 67 45 35 54 C0 52 0 75 16 88 C30 99 45 75 35 54" fill="none" stroke="#e1edb4" stroke-width="4" stroke-linecap="round"/></svg></div></main><div class="break"></div><main class="panel" data-width="887" data-height="632" style="aspect-ratio:887/632;background:#fffbe7"><svg class="n" width="100%" height="100%" style="opacity:0.055;pointer-events:none"><filter id="noise1"><feTurbulence type="fractalNoise" baseFrequency=".67 .19" numOctaves="3" seed="9"/><feColorMatrix type="saturate" values="0"/></filter><rect width="100%" height="100%" filter="url(#noise1)"/></svg><div class="n shape" data-node="1:0" style="left:0.0%;top:0.0%;width:16.910935738444195%;height:100.0%;background:#efb8bd;border-radius:0;border:none;"></div><div class="n shape" data-node="1:1" style="left:18.714768883878243%;top:75.63291139240506%;width:80.04509582863585%;height:22.468354430379748%;background:repeating-linear-gradient(90deg,#dcebc9 0px,#dcebc9 15px,#cce2bd 15px,#cce2bd 29px);border-radius:0;border:none;"></div><div class="n text" data-bind="text-1:2" style="left:2.254791431792559%;top:4.430379746835443%;width:12.401352874859075%;height:5.8544303797468356%;font-family:&quot;Brush Script MT&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.3821871476888385cqw;color:#fffbe7;text-align:center;">Lucky</div><div class="n text" data-bind="text-1:3" style="left:2.705749718151071%;top:11.39240506329114%;width:11.499436302142051%;height:4.430379746835443%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.367531003382187cqw;color:#fffbe7;text-align:center;">喝碗糖水</div><div class="n text" data-bind="text-1:4" style="left:4.6223224351747465%;top:20.569620253164558%;width:7.891770011273957%;height:53.32278481012658%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:3.8331454340473505cqw;color:#fffbe7;text-align:center;">喝
碗
糖
水
顺
风
顺
水</div><div class="n text" data-bind="text-1:5" style="left:2.142051860202931%;top:82.75316455696202%;width:12.62683201803833%;height:11.708860759493671%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:center;">All Sweet Soup
With Brown Sugar
Coconut Milk
Fresh Milk
Milk tea</div><div class="n text" data-bind="text-1:6" style="left:20.180383314543406%;top:4.746835443037975%;width:20.9695603156708%;height:8.069620253164556%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.593010146561443cqw;color:#e6a5ad;text-align:left;">Tofu Pudding
Sweet Soup</div><div class="n text" data-bind="text-1:7" style="left:36.865839909808344%;top:4.588607594936709%;width:6.426155580608793%;height:9.018987341772151%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.818489289740699cqw;color:#80b78e;text-align:center;">富贵
豆花</div><div class="n photo" style="left:42.16459977452086%;top:7.9113924050632916%;width:16.459977452085685%;height:16.972358563678636%;border-radius:0.0cqw;"><img data-asset-slot="dish-8" src="{{dish_8_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-1:9" style="left:20.293122886133034%;top:13.924050632911392%;width:21.42051860202931%;height:4.588607594936709%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Pure Tofu Pudding
with Osmanthus Honey</div><div class="n text" data-bind="text-1:10" style="left:20.293122886133034%;top:18.670886075949365%;width:15.332581736189402%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">桂花蜂蜜豆花</div><div class="n text" data-bind="text-1:11" style="left:36.41488162344983%;top:18.670886075949365%;width:4.735062006764374%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£5.88</div><div class="n text" data-bind="text-1:12" style="left:20.293122886133034%;top:21.518987341772153%;width:21.307779030439683%;height:2.3734177215189876%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Tofu Pudding, Red bean, Taro ball</div><div class="n text" data-bind="text-1:13" style="left:20.293122886133034%;top:24.050632911392405%;width:15.44532130777903%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">红豆芋圆豆花</div><div class="n text" data-bind="text-1:14" style="left:36.52762119503946%;top:24.050632911392405%;width:4.735062006764374%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£7.99</div><div class="n text" data-bind="text-1:15" style="left:20.293122886133034%;top:27.056962025316455%;width:34.72378804960542%;height:2.3734177215189876%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Tofu Pudding, Rice Ball, Sweet Fermented Rice</div><div class="n text" data-bind="text-1:16" style="left:20.293122886133034%;top:29.746835443037973%;width:27.50845546786922%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">酒酿丸子豆花</div><div class="n text" data-bind="text-1:17" style="left:50.3945885005637%;top:29.746835443037973%;width:4.735062006764374%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£7.99</div><div class="n text" data-bind="text-1:18" style="left:20.293122886133034%;top:32.75316455696203%;width:34.83652762119504%;height:4.430379746835443%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Tofu Pudding, Red bean, Egg Pudding,
Grass Jelly, White Tapioca</div><div class="n text" data-bind="text-1:19" style="left:20.293122886133034%;top:37.5%;width:27.62119503945885%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">豆花、红豆、布丁、仙草、白珍珠</div><div class="n text" data-bind="text-1:20" style="left:50.3945885005637%;top:37.5%;width:4.735062006764374%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£8.99</div><div class="n text" data-bind="text-1:21" style="left:20.293122886133034%;top:40.50632911392405%;width:35.062006764374296%;height:2.3734177215189876%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Tofu Pudding, Rice ball, Pandan Jelly, Osmanthus Jelly</div><div class="n text" data-bind="text-1:22" style="left:20.293122886133034%;top:43.196202531645575%;width:27.62119503945885%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">豆花、丸子、斑斓冻、桂花冻</div><div class="n text" data-bind="text-1:23" style="left:50.3945885005637%;top:43.196202531645575%;width:4.735062006764374%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£9.20</div><div class="n text" data-bind="text-1:24" style="left:20.293122886133034%;top:46.20253164556962%;width:35.062006764374296%;height:2.3734177215189876%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Tofu Pudding, Sago, Red bean, Mashed Taro, Taro ball</div><div class="n text" data-bind="text-1:25" style="left:20.293122886133034%;top:48.892405063291136%;width:27.62119503945885%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">豆花、西米、红豆、芋泥、芋圆</div><div class="n text" data-bind="text-1:26" style="left:50.3945885005637%;top:48.892405063291136%;width:4.735062006764374%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£9.50</div><div class="n text" data-bind="text-1:27" style="left:61.668545659526494%;top:5.2215189873417724%;width:14.092446448703495%;height:9.49367088607595%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.593010146561443cqw;color:#e6a5ad;text-align:left;">Grass
Jelly Soup</div><div class="n text" data-bind="text-1:28" style="left:75.87373167981961%;top:5.379746835443038%;width:9.92108229988726%;height:8.38607594936709%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.142051860202931cqw;color:#80b78e;text-align:center;">被迫营业
烧仙草</div><div class="n photo" style="left:84.32919954904172%;top:2.848101265822785%;width:13.641488162344984%;height:15.169182083739047%;border-radius:0.0cqw;"><img data-asset-slot="dish-9" src="{{dish_9_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-1:30" style="left:61.89402480270575%;top:16.930379746835442%;width:19.052987598647125%;height:4.272151898734177%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Egg Pudding, Tapioca,
Red Bean, Coconut Jelly</div><div class="n text" data-bind="text-1:31" style="left:61.89402480270575%;top:21.677215189873415%;width:19.165727170236753%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">布丁、珍珠、红豆、椰果</div><div class="n text" data-bind="text-1:32" style="left:61.89402480270575%;top:24.68354430379747%;width:7.328072153325817%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:left;">£8.99</div><div class="n text" data-bind="text-1:33" style="left:83.0890642615558%;top:16.930379746835442%;width:14.543404735062007%;height:4.272151898734177%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Red bean, Taro Ball,
Ice Cream, sago</div><div class="n text" data-bind="text-1:34" style="left:83.0890642615558%;top:21.677215189873415%;width:14.656144306651633%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">红豆、芋圆、雪糕、西米</div><div class="n text" data-bind="text-1:35" style="left:83.0890642615558%;top:24.68354430379747%;width:7.328072153325817%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:left;">£9.20</div><div class="n text" data-bind="text-1:36" style="left:61.89402480270575%;top:28.79746835443038%;width:19.616685456595263%;height:6.487341772151899%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Sweet Fermented Rice,
Rice Ball, Osmanthus Jelly,
Coconut Pudding</div><div class="n text" data-bind="text-1:37" style="left:61.89402480270575%;top:35.75949367088608%;width:19.616685456595263%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">酒酿、丸子、桂花冻、椰子冻</div><div class="n text" data-bind="text-1:38" style="left:61.89402480270575%;top:38.607594936708864%;width:7.328072153325817%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:left;">£9.50</div><div class="n text" data-bind="text-1:39" style="left:83.0890642615558%;top:28.79746835443038%;width:14.656144306651633%;height:6.487341772151899%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Pandan Jelly,
Red Bean, Rice Ball,
Ice Cream</div><div class="n text" data-bind="text-1:40" style="left:83.0890642615558%;top:35.75949367088608%;width:14.768883878241262%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">斑斓冻、红豆、丸子、雪糕</div><div class="n text" data-bind="text-1:41" style="left:83.0890642615558%;top:38.607594936708864%;width:7.328072153325817%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:left;">£9.50</div><div class="n text" data-bind="text-1:42" style="left:61.668545659526494%;top:42.405063291139236%;width:21.195039458850058%;height:9.81012658227848%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.818489289740699cqw;color:#e6a5ad;text-align:left;">Happy
Mochi Soup</div><div class="n text" data-bind="text-1:43" style="left:77.90304396843291%;top:42.721518987341774%;width:6.426155580608793%;height:9.968354430379748%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.705749718151071cqw;color:#80b78e;text-align:center;">开心
麻薯</div><div class="n photo" style="left:84.10372040586246%;top:42.24683544303797%;width:13.86696730552424%;height:15.569620253164556%;border-radius:0.0cqw;"><img data-asset-slot="dish-10" src="{{dish_10_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-1:45" style="left:61.668545659526494%;top:51.89873417721519%;width:21.645997745208568%;height:2.3734177215189876%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Mochi, Taro Ball, Sweet Soup</div><div class="n text" data-bind="text-1:46" style="left:61.668545659526494%;top:54.58860759493671%;width:14.768883878241262%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">麻薯、芋圆、糖水</div><div class="n text" data-bind="text-1:47" style="left:77.33934611048478%;top:54.58860759493671%;width:5.186020293122886%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£7.99</div><div class="n text" data-bind="text-1:48" style="left:61.668545659526494%;top:57.75316455696202%;width:35.963923337091316%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Mochi, Mango, Pomelo, Sago, Ice Cream</div><div class="n text" data-bind="text-1:49" style="left:61.668545659526494%;top:60.28481012658228%;width:28.52311161217587%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">麻薯、芒果、西柚、西米、雪糕</div><div class="n text" data-bind="text-1:50" style="left:92.10822998872604%;top:60.28481012658228%;width:5.5242390078917705%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£8.99</div><div class="n text" data-bind="text-1:51" style="left:61.668545659526494%;top:63.29113924050633%;width:35.963923337091316%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Mochi, Rice Ball, Sweet Fermented-Rice</div><div class="n text" data-bind="text-1:52" style="left:61.668545659526494%;top:65.82278481012658%;width:28.52311161217587%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">麻薯、丸子、酒酿</div><div class="n text" data-bind="text-1:53" style="left:92.10822998872604%;top:65.82278481012658%;width:5.5242390078917705%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£7.99</div><div class="n text" data-bind="text-1:54" style="left:61.668545659526494%;top:68.82911392405063%;width:35.963923337091316%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Oreo Family, Mochi, Ice Cream, Tapioca</div><div class="n text" data-bind="text-1:55" style="left:61.668545659526494%;top:71.36075949367088%;width:28.52311161217587%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">奥利奥、麻薯、雪糕、珍珠</div><div class="n text" data-bind="text-1:56" style="left:92.10822998872604%;top:71.36075949367088%;width:5.5242390078917705%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£8.88</div><div class="n text" data-bind="text-1:57" style="left:20.180383314543406%;top:52.37341772151899%;width:17.587373167981962%;height:9.49367088607595%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.593010146561443cqw;color:#e6a5ad;text-align:left;">Coconut
Sago Soup</div><div class="n text" data-bind="text-1:58" style="left:33.70913190529876%;top:52.37341772151899%;width:18.1510710259301%;height:4.588607594936709%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:2.818489289740699cqw;color:#80b78e;text-align:left;">椰汁西米露</div><div class="n shape" data-node="1:59" style="left:35.062006764374296%;top:57.27848101265823%;width:7.215332581736189%;height:2.689873417721519%;background:#92bd91;border-radius:45% 34% 43% 28% / 38% 50% 35% 45%;border:none;"></div><div class="n text" data-bind="text-1:60" style="left:35.400225479143174%;top:57.43670886075949%;width:6.538895152198422%;height:2.3734177215189876%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:center;">Iced/Hot</div><div class="n photo" style="left:43.291995490417136%;top:59.96835443037975%;width:15.332581736189402%;height:15.690928270042196%;border-radius:0.0cqw;"><img data-asset-slot="dish-11" src="{{dish_11_url}}" alt="绑定本条菜品的完整照片或透明底素材" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="n text" data-bind="text-1:62" style="left:20.293122886133034%;top:61.07594936708861%;width:22.435174746335964%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Red Bean, Coconut Sago Soup</div><div class="n text" data-bind="text-1:63" style="left:20.293122886133034%;top:63.60759493670886%;width:15.44532130777903%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">红豆椰汁西米露</div><div class="n text" data-bind="text-1:64" style="left:36.64036076662909%;top:63.60759493670886%;width:5.5242390078917705%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£6.88</div><div class="n text" data-bind="text-1:65" style="left:20.293122886133034%;top:66.45569620253164%;width:22.435174746335964%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">Red bean &amp; taro coconut sago</div><div class="n text" data-bind="text-1:66" style="left:20.293122886133034%;top:68.9873417721519%;width:15.44532130777903%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.1837655016910935cqw;color:#52644b;text-align:left;">红豆芋圆椰汁西米露</div><div class="n text" data-bind="text-1:67" style="left:36.64036076662909%;top:68.9873417721519%;width:5.5242390078917705%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£7.50</div><div class="n text" data-bind="text-1:68" style="left:20.293122886133034%;top:71.83544303797468%;width:16.234498308906424%;height:2.2151898734177213%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#52644b;text-align:left;">Mango coconut sago</div><div class="n text" data-bind="text-1:69" style="left:36.64036076662909%;top:71.83544303797468%;width:5.5242390078917705%;height:2.5316455696202533%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2965050732807215cqw;color:#427653;text-align:right;">£7.20</div><div class="n text" data-bind="text-1:70" style="left:20.293122886133034%;top:77.21518987341773%;width:13.641488162344984%;height:3.79746835443038%;font-family:&quot;Arial Rounded MT Bold&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:700;font-size:2.133032694475761cqw;color:#e6a5ad;text-align:left;">Toppings</div><div class="n text" data-bind="text-1:71" style="left:20.293122886133034%;top:81.64556962025317%;width:13.416009019165728%;height:7.120253164556963%;font-family:&quot;FZZJ-DHTMBKSJF&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.2604284103720407cqw;color:#80b78e;text-align:left;">缤纷小料区
（多加多快乐）</div><div class="n text" data-bind="text-1:72" style="left:20.40586245772266%;top:90.34810126582279%;width:13.19052987598647%;height:4.588607594936709%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.0180383314543404cqw;color:#52644b;text-align:left;">Fresh milk / Soya
换鲜奶/豆奶</div><div class="n text" data-bind="text-1:73" style="left:20.40586245772266%;top:94.9367088607595%;width:8.455467869222097%;height:2.689873417721519%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.4543404735062007cqw;color:#427653;text-align:left;">£0.5</div><div class="n text" data-bind="text-1:74" style="left:36.18940248027058%;top:77.05696202531645%;width:25.817361894024803%;height:3.322784810126582%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.745208568207441cqw;color:#427653;text-align:left;">£0.8</div><div class="n shape" data-node="1:75" style="left:36.076662908680944%;top:80.85443037974683%;width:26.268320180383313%;height:16.455696202531644%;background:#f1ccd0;border-radius:5% 8% 4% 7% / 10% 7% 12% 6%;border:none;"></div><div class="n text" data-bind="text-1:76" style="left:36.865839909808344%;top:81.9620253164557%;width:24.689966178128522%;height:5.379746835443038%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.0146561443066515cqw;color:#52644b;text-align:center;">Popping Pearl · 爆爆珠
Mango, Lychee, Strawberry,
Water Chestnut, Green Apple</div><div class="n text" data-bind="text-1:77" style="left:36.865839909808344%;top:88.4493670886076%;width:12.175873731679818%;height:7.753164556962025%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:0.9582863585118376cqw;color:#52644b;text-align:left;">White Tapioca 白珍珠
Tapioca 珍珠
Grass Jelly 仙草
Green Grape Jelly 葡萄冻</div><div class="n text" data-bind="text-1:78" style="left:49.71815107102593%;top:88.4493670886076%;width:12.063134160090192%;height:7.753164556962025%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:0.9582863585118376cqw;color:#52644b;text-align:left;">Oreo 奥利奥
Cheese Cream 奶盖
Egg Pudding 布丁
Sweet Red Bean 蜜红豆</div><div class="n text" data-bind="text-1:79" style="left:64.71251409244645%;top:77.05696202531645%;width:15.107102593010147%;height:3.322784810126582%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.745208568207441cqw;color:#427653;text-align:left;">£1.0</div><div class="n shape" data-node="1:80" style="left:64.4870349492672%;top:80.85443037974683%;width:15.670800450958286%;height:16.455696202531644%;background:#fffbe7;border-radius:8% 5% 9% 4% / 9% 13% 6% 11%;border:none;"></div><div class="n text" data-bind="text-1:81" style="left:65.2762119503946%;top:82.27848101265823%;width:14.205186020293123%;height:13.765822784810128%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.0146561443066515cqw;color:#52644b;text-align:center;">Tiramisu Cheese Cream
提拉米苏奶盖
Matcha Cheese Cream
抹茶奶盖
Mini Taro ball 小芋圆
Sago 西米 · Mochi 麻薯
Ice Cream 雪糕</div><div class="n text" data-bind="text-1:82" style="left:82.41262683201805%;top:77.05696202531645%;width:15.107102593010147%;height:3.322784810126582%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.745208568207441cqw;color:#427653;text-align:left;">£1.2</div><div class="n shape" data-node="1:83" style="left:82.2998872604284%;top:80.85443037974683%;width:15.219842164599775%;height:16.455696202531644%;background:#e8efbd;border-radius:8% 5% 7% 10% / 12% 7% 10% 6%;border:none;"></div><div class="n text" data-bind="text-1:84" style="left:83.0890642615558%;top:82.27848101265823%;width:13.641488162344984%;height:13.765822784810128%;font-family:&quot;Source Han Sans SC&quot;,&quot;Source Han Sans SC&quot;,sans-serif;font-weight:400;font-size:1.0146561443066515cqw;color:#52644b;text-align:center;">Osmanthus Jelly 桂花冻
Coconut Pudding 椰子冻
Pandan Jelly 斑斓冻
Tofu Pudding 豆花
Taro ball 大芋圆
Rice Ball 小丸子</div><div class="n path" data-node="1:85" style="left:40.58624577226607%;top:23.259493670886076%;width:2.705749718151071%;height:3.0063291139240507%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M5 85 Q42 77 41 48 Q40 25 69 21 L92 12 M72 8 L93 12 L87 35" fill="none" stroke="#5d6655" stroke-width="5" stroke-linecap="round"/></svg></div><div class="n path" data-node="1:86" style="left:81.28523111612176%;top:51.89873417721519%;width:2.705749718151071%;height:3.1645569620253164%;"><svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M8 90 Q29 40 90 28 M66 10 L91 28 L70 49" fill="none" stroke="#5d6655" stroke-width="5" stroke-linecap="round"/></svg></div></main></section>
```

### 验证与适配边界

验证覆盖完整组合的字体、配色、背景／卡片、图片／素材、文字归属及安全区，不能用骨架或字体样张单独代表通过。完整组合评审不等于像素级字标复刻，也不等于已完成印刷校样。参考照片分辨率、独立抠图、准确商标及复杂纸纤维仍依赖正式资产；正式交付需检查长菜名、价格宽度、实际物理尺寸下字号和安全区。


修订约束（2026-09-13）：字标与椭圆标分离保护；加料区按卡片内实际文字边界验收，禁止内容底边越出卡片。887px参考画布中加料正文8.5–9px仅用于该信息密度，转印刷或手机时重新排版，不直接等比缩小。


<a id="combination.menu-warm-korean"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 暖木招牌场景与分类陈列菜单

风格标签：一级：自然质朴风。

**产物／载体候选**：产物：菜单多页；载体：横版册页；用途：餐厅分类点单。这些为适用条件，不改变 Brief 已锁定的产物；长图／单屏只可借局部图文关系，必须重排，不自动把菜单单页串成。

**范围与证据**：上下两块独立横向菜单：约y28–628、y655–1252；黑色展示底与间隔排除。比例与色值为从参考估计的实现起点。此组合为布局与配色结构实现；原品牌、艺术字、实拍材质不声明已复刻。

### 设计关系与安全区

- 背景／卡片：第一面左满栏牛肉场景＋右纸纹共底；上品牌横条有摄影材质，分类货架局部有木质承托。第二面纸纹满幅，分类分隔线贯穿。
- 图片／素材：第一面左主菜明显大于右条目；右四大必点为器皿陈列、六必吃为矩形摄影、汤锅为独立碗图。第二面上方开放器皿图鉴，下方小吃/拌饭独立图窗，两种图片边界不能合并。
- 文字归属：章节编号和宋体分类题引导；木质货架上小价格牌分别归菜；图窗底部窄色条为菜名价格，开放锅具旁为侧注。避免所有文本固定在图上方。
- 空间参数：第一面左约33%场景，右分类4/3/3列由不同菜组决定；第二面上方4列器皿、下方两分类各3列图窗。使用现有菜单规范 MN-S10 的实质关系。
- 安全区：页边2%–3%估计；锅柄、托盘和器皿完整保留；主视觉图像文字位于上方净空而非覆盖肉面；价格小牌有内边距，条目窄色条需容纳完整价格；长菜名加高标签区。
- 纹理／渐变：牛肉场景的暗化/木纹属于摄影；页底是纸纤维，不把照片的木纹扩展到全部列表底。

### 配色、字体与资产

纸白 #f6efdf；暖棕 #63442d；木色 #815333；推荐朱红只局部。

章节为中等衬线/宋体，候选 Songti SC 400/700；拉丁点缀 Baskerville 400 Italic；功能价名 Source Han Sans 400，价格 Arial 400/700。主标题与品牌字形须分别核验。

完整牛肉环境图、透明器皿图、独立小菜照片、真实木质货架和品牌资产；程序棕条只能示意承托而非真实木纹。

### 复用与内容适配

纸底按需引用 [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper)；纹理独立于准确内容层，示例稀疏点纹仅为位置检查，不算真实纸纤维验证。共用 [图像主场](../layouts/hero-focus.md#layout.image-stage)、[拼贴](../layouts/overlap-and-collage.md#layout.collage)、[规整对齐](../layouts/grid-and-alignment.md#layout.evidence-grid) 的对应关系。品类内容与计价沿用 [菜单规范](../../../../references/style/coding/scenarios/menu-spec.md)，不得以模板演示文字生成营业事实。

参考的艺术标题、版式拓扑与功能字体分开核对；模板中的宋体／Arial是可读占位。照片自带价格、商标或说明时不得在其上再叠不同数字。本库只保留实现代码，不打包参考图。


### 本轮版式校正

**独立画布**：844×600；828×597（参考有效区域的像素比例，不是毫米印刷尺寸）。展示板的上下拼接不属于菜单内部。

第一面左主视觉、右4/3/3分类；第二面上方器皿在列间有高度错落，图注按图左/图右交替放置，下方左右各一分类照片矩阵。开放图鉴、独立照片和木质承托三种关系分别实现。

几何优先绑定节点坐标与父画布宽高；正文超出净空时应重新分配该条目、分类或页面，而不是让容器自动撑长改变横版比例。375px只是缩图检查，不能视为手机可读性通过。当前为原图关系约束下的固定画布骨架，参考中细小营业文案未转录。

### CSS 组合实现

下列按参考有效画布保留关键位置；资源路径为真实菜品/品牌/场景槽位，不含参考图片。源码中的left/top/width/height为父画布百分比。生产遵循原有HTML行内化和字体协议。

```css
.vl-menu-warm-korean *{box-sizing:border-box}.vl-menu-warm-korean{position:relative;container-type:inline-size;width:100%;overflow:hidden;background:var(--paper,#f7efdc);color:var(--ink,#67472c);font-synthesis:none}.vl-menu-warm-korean .node{position:absolute}.vl-menu-warm-korean .text{margin:0;line-height:1.17;overflow-wrap:normal}.vl-menu-warm-korean .photo{position:absolute;overflow:hidden}.vl-menu-warm-korean .title{font-family:"Songti SC";font-weight:700}.vl-menu-warm-korean .price{white-space:nowrap}.vl-menu-warm-korean .label{background:#f9efdc;border:1px solid #b5976c;text-align:center;padding:.35cqw}.vl-menu-warm-korean .panel-gap{padding:12px;font-size:13px;color:#555}.vl-menu-warm-korean .caption{font-size:1.7cqw}.vl-menu-warm-korean .shape{position:absolute;width:100%;height:100%;inset:0;z-index:0}.vl-menu-warm-korean .sheet-notice{padding:12px;font-size:13px}.vl-menu-warm-korean .cutout-fixture{clip-path:polygon(25% 0,65% 0,90% 20%,100% 50%,90% 85%,60% 100%,20% 90%,0 60%,5% 30%)}.vl-menu-warm-korean .section-rule{border-bottom:1px solid #a99571}.vl-menu-warm-korean .brand{font-family:Baskerville,serif}.vl-menu-warm-korean .compare-note{margin:14px;font-size:14px}
```

```html
<main class="vl-menu-warm-korean korean-a" data-width="844" data-height="600" style="aspect-ratio:844/600;--paper:#f6efdf;--ink:#63442d"><div class="node " style="left:0.0%;top:0.0%;width:33.41232227488152%;height:100.0%;background:#7c684a" ></div><div class="node photo source-hero" style="left:0.0%;top:0.0%;width:33.41232227488152%;height:99.66666666666667%;"><img src="dish-1.png" data-asset-slot="dish-1" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:34.59715639810427%;top:0.0%;width:64.0995260663507%;height:9.166666666666666%;border-radius:0 0 15px 15px;background:#65432e" ></div><div class="node text " style="left:36.25592417061612%;top:2.666666666666667%;width:61.25592417061612%;height:5.666666666666666%;font-size:3.080568720379147cqw;font-weight:400;text-align:left;color:#fff5dc;font-family:Songti SC;" >品味料理 · 分类菜单</div><div class="node text section-rule" style="left:35.18957345971564%;top:12.5%;width:62.44075829383886%;height:4.833333333333333%;font-size:2.843601895734597cqw;font-weight:400;text-align:left;font-family:Songti SC;" >01 四大必点</div><div class="node text section-rule" style="left:35.18957345971564%;top:39.33333333333333%;width:62.44075829383886%;height:4.833333333333333%;font-size:2.843601895734597cqw;font-weight:400;text-align:left;font-family:Songti SC;" >02 六个必吃</div><div class="node text section-rule" style="left:35.18957345971564%;top:78.66666666666666%;width:62.44075829383886%;height:4.833333333333333%;font-size:2.843601895734597cqw;font-weight:400;text-align:left;font-family:Songti SC;" >03 汤锅料理</div><div class="node " style="left:34.952606635071085%;top:31.333333333333336%;width:63.74407582938388%;height:4.333333333333334%;background:linear-gradient(#a5774a,#714624)" ></div><div class="node photo " style="left:36.018957345971565%;top:18.0%;width:14.099526066350712%;height:14.143442622950818%;"><img src="dish-2.png" data-asset-slot="dish-2" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:36.25592417061612%;top:31.166666666666664%;width:13.744075829383887%;height:3.0%;background:#f5e8ca" ></div><div class="node text " style="left:36.492890995260666%;top:31.666666666666664%;width:13.270142180094787%;height:2.5%;font-size:1.3033175355450237cqw;font-weight:400;text-align:center;" >对应菜名 —</div><div class="node photo " style="left:51.54028436018957%;top:18.0%;width:14.099526066350712%;height:13.608272506082725%;"><img src="dish-3.png" data-asset-slot="dish-3" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:51.77725118483413%;top:31.166666666666664%;width:13.744075829383887%;height:3.0%;background:#f5e8ca" ></div><div class="node text " style="left:52.014218009478675%;top:31.666666666666664%;width:13.270142180094787%;height:2.5%;font-size:1.3033175355450237cqw;font-weight:400;text-align:center;" >对应菜名 —</div><div class="node photo " style="left:67.06161137440758%;top:18.0%;width:14.099526066350712%;height:13.052706552706553%;"><img src="dish-4.png" data-asset-slot="dish-4" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:67.29857819905213%;top:31.166666666666664%;width:13.744075829383887%;height:3.0%;background:#f5e8ca" ></div><div class="node text " style="left:67.53554502369668%;top:31.666666666666664%;width:13.270142180094787%;height:2.5%;font-size:1.3033175355450237cqw;font-weight:400;text-align:center;" >对应菜名 —</div><div class="node photo " style="left:82.58293838862559%;top:18.0%;width:14.099526066350712%;height:13.718055555555555%;"><img src="dish-5.png" data-asset-slot="dish-5" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:82.81990521327015%;top:31.166666666666664%;width:13.744075829383887%;height:3.0%;background:#f5e8ca" ></div><div class="node text " style="left:83.0568720379147%;top:31.666666666666664%;width:13.270142180094787%;height:2.5%;font-size:1.3033175355450237cqw;font-weight:400;text-align:center;" >对应菜名 —</div><div class="node photo " style="left:35.18957345971564%;top:45.0%;width:20.14218009478673%;height:13.333333333333334%;"><img src="dish-6.png" data-asset-slot="dish-6" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:35.18957345971564%;top:57.99999999999999%;width:20.14218009478673%;height:3.3333333333333335%;background:#79573b" ></div><div class="node text " style="left:35.66350710900474%;top:58.5%;width:19.194312796208532%;height:3.0%;font-size:1.3033175355450237cqw;font-weight:400;text-align:left;color:#fff8eb;" >对应菜名      —</div><div class="node photo " style="left:56.39810426540285%;top:45.0%;width:20.14218009478673%;height:13.333333333333334%;"><img src="dish-7.png" data-asset-slot="dish-7" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:56.39810426540285%;top:57.99999999999999%;width:20.14218009478673%;height:3.3333333333333335%;background:#79573b" ></div><div class="node text " style="left:56.872037914691944%;top:58.5%;width:19.194312796208532%;height:3.0%;font-size:1.3033175355450237cqw;font-weight:400;text-align:left;color:#fff8eb;" >对应菜名      —</div><div class="node photo " style="left:77.60663507109004%;top:45.0%;width:20.14218009478673%;height:13.333333333333334%;"><img src="dish-8.png" data-asset-slot="dish-8" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:77.60663507109004%;top:57.99999999999999%;width:20.14218009478673%;height:3.3333333333333335%;background:#79573b" ></div><div class="node text " style="left:78.08056872037915%;top:58.5%;width:19.194312796208532%;height:3.0%;font-size:1.3033175355450237cqw;font-weight:400;text-align:left;color:#fff8eb;" >对应菜名      —</div><div class="node photo " style="left:35.18957345971564%;top:61.66666666666667%;width:20.14218009478673%;height:13.333333333333334%;"><img src="dish-9.png" data-asset-slot="dish-9" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:35.18957345971564%;top:74.66666666666667%;width:20.14218009478673%;height:3.3333333333333335%;background:#79573b" ></div><div class="node text " style="left:35.66350710900474%;top:75.16666666666667%;width:19.194312796208532%;height:3.0%;font-size:1.3033175355450237cqw;font-weight:400;text-align:left;color:#fff8eb;" >对应菜名      —</div><div class="node photo " style="left:56.39810426540285%;top:61.66666666666667%;width:20.14218009478673%;height:13.333333333333334%;"><img src="dish-10.png" data-asset-slot="dish-10" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:56.39810426540285%;top:74.66666666666667%;width:20.14218009478673%;height:3.3333333333333335%;background:#79573b" ></div><div class="node text " style="left:56.872037914691944%;top:75.16666666666667%;width:19.194312796208532%;height:3.0%;font-size:1.3033175355450237cqw;font-weight:400;text-align:left;color:#fff8eb;" >对应菜名      —</div><div class="node photo " style="left:77.60663507109004%;top:61.66666666666667%;width:20.14218009478673%;height:13.333333333333334%;"><img src="dish-11.png" data-asset-slot="dish-11" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:77.60663507109004%;top:74.66666666666667%;width:20.14218009478673%;height:3.3333333333333335%;background:#79573b" ></div><div class="node text " style="left:78.08056872037915%;top:75.16666666666667%;width:19.194312796208532%;height:3.0%;font-size:1.3033175355450237cqw;font-weight:400;text-align:left;color:#fff8eb;" >对应菜名      —</div><div class="node photo " style="left:36.37440758293839%;top:85.83333333333333%;width:13.38862559241706%;height:13.858490566037734%;"><img src="dish-12.png" data-asset-slot="dish-12" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:50.0%;top:87.83333333333333%;width:6.753554502369669%;height:7.5%;font-size:1.4218009478672986cqw;font-weight:400;text-align:left;" >汤锅<br>—</div><div class="node photo " style="left:57.58293838862559%;top:85.83333333333333%;width:13.38862559241706%;height:13.064564564564565%;"><img src="dish-13.png" data-asset-slot="dish-13" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:71.2085308056872%;top:87.83333333333333%;width:6.753554502369669%;height:7.5%;font-size:1.4218009478672986cqw;font-weight:400;text-align:left;" >汤锅<br>—</div><div class="node photo " style="left:78.7914691943128%;top:85.83333333333333%;width:13.38862559241706%;height:12.947916666666668%;"><img src="dish-14.png" data-asset-slot="dish-14" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:92.41706161137441%;top:87.83333333333333%;width:6.753554502369669%;height:7.5%;font-size:1.4218009478672986cqw;font-weight:400;text-align:left;" >汤锅<br>—</div></main><div class="panel-gap">独立菜单第2面</div><main class="vl-menu-warm-korean korean-b" data-width="828" data-height="597" style="aspect-ratio:828/597;--paper:#f6efdf;--ink:#63442d"><div class="node " style="left:0.0%;top:0.0%;width:100.0%;height:7.537688442211055%;background:#63442d" ></div><div class="node text " style="left:2.898550724637681%;top:1.675041876046901%;width:94.44444444444444%;height:4.522613065326634%;font-size:3.0193236714975846cqw;font-weight:400;text-align:left;color:#fff5dc;font-family:Songti SC;" >分类点单 · 韩式料理</div><div class="node text section-rule" style="left:0.966183574879227%;top:9.715242881072026%;width:97.82608695652173%;height:5.025125628140704%;font-size:2.898550724637681cqw;font-weight:400;text-align:left;font-family:Songti SC;" >04 传统韩料类</div><div class="node photo " style="left:1.2077294685990339%;top:16.750418760469014%;width:18.115942028985508%;height:17.664077965585502%;"><img src="dish-15.png" data-asset-slot="dish-15" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:19.806763285024154%;top:20.100502512562816%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:31.280193236714975%;top:18.76046901172529%;width:18.115942028985508%;height:17.89770771666552%;"><img src="dish-16.png" data-asset-slot="dish-16" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:26.207729468599034%;top:22.110552763819097%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:51.20772946859904%;top:16.750418760469014%;width:18.115942028985508%;height:17.08542713567839%;"><img src="dish-17.png" data-asset-slot="dish-17" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:69.80676328502415%;top:20.100502512562816%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:81.28019323671496%;top:18.76046901172529%;width:18.115942028985508%;height:17.899957302854137%;"><img src="dish-18.png" data-asset-slot="dish-18" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:76.20772946859904%;top:22.110552763819097%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:1.2077294685990339%;top:38.69346733668342%;width:18.115942028985508%;height:13.691210543736648%;"><img src="dish-19.png" data-asset-slot="dish-19" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:19.806763285024154%;top:42.04355108877722%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:31.280193236714975%;top:40.7035175879397%;width:18.115942028985508%;height:15.414495791842647%;"><img src="dish-20.png" data-asset-slot="dish-20" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:26.207729468599034%;top:44.0536013400335%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:51.20772946859904%;top:38.69346733668342%;width:18.115942028985508%;height:16.356952547974775%;"><img src="dish-21.png" data-asset-slot="dish-21" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:69.80676328502415%;top:42.04355108877722%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node photo " style="left:81.28019323671496%;top:40.7035175879397%;width:18.115942028985508%;height:15.389447236180903%;"><img src="dish-22.png" data-asset-slot="dish-22" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node text " style="left:76.20772946859904%;top:44.0536013400335%;width:5.434782608695652%;height:12.227805695142377%;font-size:1.4492753623188406cqw;font-weight:400;text-align:left;" >对应<br>料理<br>—</div><div class="node text section-rule" style="left:0.966183574879227%;top:57.6214405360134%;width:47.70531400966183%;height:5.025125628140704%;font-size:2.898550724637681cqw;font-weight:400;text-align:left;font-family:Songti SC;" >05 韩式小吃</div><div class="node text section-rule" style="left:50.84541062801933%;top:57.6214405360134%;width:47.70531400966183%;height:5.025125628140704%;font-size:2.898550724637681cqw;font-weight:400;text-align:left;font-family:Songti SC;" >06 经典拌饭</div><div class="node photo " style="left:0.966183574879227%;top:64.321608040201%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-23.png" data-asset-slot="dish-23" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:0.966183574879227%;top:77.72194304857621%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:1.328502415458937%;top:78.22445561139028%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:17.51207729468599%;top:64.321608040201%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-24.png" data-asset-slot="dish-24" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:17.51207729468599%;top:77.72194304857621%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:17.874396135265698%;top:78.22445561139028%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:34.05797101449276%;top:64.321608040201%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-25.png" data-asset-slot="dish-25" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:34.05797101449276%;top:77.72194304857621%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:34.42028985507246%;top:78.22445561139028%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:50.60386473429952%;top:64.321608040201%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-26.png" data-asset-slot="dish-26" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:50.60386473429952%;top:77.72194304857621%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:50.96618357487923%;top:78.22445561139028%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:67.14975845410628%;top:64.321608040201%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-27.png" data-asset-slot="dish-27" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:67.14975845410628%;top:77.72194304857621%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:67.512077294686%;top:78.22445561139028%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:83.69565217391305%;top:64.321608040201%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-28.png" data-asset-slot="dish-28" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:83.69565217391305%;top:77.72194304857621%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:84.05797101449275%;top:78.22445561139028%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:0.966183574879227%;top:81.90954773869346%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-29.png" data-asset-slot="dish-29" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:0.966183574879227%;top:95.30988274706867%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:1.328502415458937%;top:95.81239530988275%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:17.51207729468599%;top:81.90954773869346%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-30.png" data-asset-slot="dish-30" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:17.51207729468599%;top:95.30988274706867%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:17.874396135265698%;top:95.81239530988275%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:34.05797101449276%;top:81.90954773869346%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-31.png" data-asset-slot="dish-31" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:34.05797101449276%;top:95.30988274706867%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:34.42028985507246%;top:95.81239530988275%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:50.60386473429952%;top:81.90954773869346%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-32.png" data-asset-slot="dish-32" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:50.60386473429952%;top:95.30988274706867%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:50.96618357487923%;top:95.81239530988275%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:67.14975845410628%;top:81.90954773869346%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-33.png" data-asset-slot="dish-33" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:67.14975845410628%;top:95.30988274706867%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:67.512077294686%;top:95.81239530988275%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div><div class="node photo " style="left:83.69565217391305%;top:81.90954773869346%;width:15.458937198067632%;height:13.721943048576216%;"><img src="dish-34.png" data-asset-slot="dish-34" alt="对应菜品或完整场景，须绑定真实资产" style="display:block;width:100%;height:100%;object-fit:contain"></div><div class="node " style="left:83.69565217391305%;top:95.30988274706867%;width:15.458937198067632%;height:3.350083752093802%;background:#75533c" ></div><div class="node text " style="left:84.05797101449275%;top:95.81239530988275%;width:14.734299516908212%;height:2.680067001675042%;font-size:1.328502415458937cqw;font-weight:400;text-align:left;color:#fff5dc;" >对应菜名  —</div></main>
```

### 验证边界

本轮检查独立画布比例、标题定位、异形轮廓、交错图注与照片等比。原品牌艺术字、精确手写字形、摄影透明边缘与纸/木纹仍属于素材依赖；原图裁片只在内部fixture使用，不能视为整图复刻通过。文字长度/字体改变后需重新测量内容安全区。


<a id="combination.four-zone-imagery"></a>

## 四区影像组合

风格标签：二级：杂志编辑风 / 时尚杂志。

**适用与状态**：粒度：展开组合；适配产物：折页展开视觉、品牌画册。两组展开关系作为一个组合的两种配置；不附折法。 已保存完整展开结构；来源版本记录其原参考关系验证通过，本次使用仍须复核；印刷折法与内外面序仍未确认。 完整组合关系验证通过，素材与精确字形边界见末段；不等于精确字形、素材授权或生产拼版通过。

归属与新增依据：大尺度影像、黑白分区、密疏文字与品牌大字共同形成商业编辑语法；四个视觉区的关系不同于既有纵向植萃长页。

### 提取内容与实现归属

| 提取内容 | CSS类型／处理 |
|---|---|
| 背景、图片、文字的组合内关系 | 布局几何统一引用[四区展开 · 图文穿插](../layouts/fold-full-page.md#layout.fold-four-zone-editorial)；不由通用图文骨架重新生成。 |
| 配色 | 组合内覆盖；视觉近似：白#FFFFFF、黑#080A07为结构底，深绿#34482B为影像基调，浅橄榄#A6BC72用于B末区约1/4；比例随配置变化，灰展示底不采纳。 |
| 字体 | 角色与字形选择见下表；沿用[字体绑定契约](#combination-font-binding)，不新增字体资源索引 |
| 质感／渐变 | 叶片、水面、岩土和柔焦保留在摄影中；不做CSS噪点、玻璃、金属或纸张阴影。 |
| 摄影／插画 | 图片素材槽位；满高环境远景、微距背景、叶片小图、带产品环境图、图表及地图式线图。叠字处留低细节区；产品外观、品牌、图表数据、地图和二维码均须替换授权内容，不复制事实。 |

### 背景、图窗与文字的关系

| 区域 | 归属与约束 |
|---|---|
| A展开 | 4等视觉区；左图文、白编号栏、白底小图接黑底产品区、全黑图文栏；第三和第四区下部同色连续。 |
| B展开 | 远景满高背景＋叠字／白色阅读栏／微距背景＋局部图窗／浅绿索引栏；满高图像不是卡片。 |
| 保护区 | 四栏样本900px宽、单栏225px；普通正文内距22–26px。背景叠字必须有可用净空；小图有自己的焦点与图注。 |

文字描述用于选型；精确几何和色值以本次已验证的布局源与主题源为准，900px展开宽是验证坐标，不是印刷规格。先分清全幅背景与局部图窗：背景可跨面共享，图窗只裁取景，无证据不附加底板、圆角或阴影。真实光照和绘画笔触留在素材内；新增CSS遮光须由实际叠字对比问题触发，不能把整张图片默认压暗。

### 字体与内容适配

保留粗细无衬线对比、细密编辑正文与大品牌字。来源版本的字体绑定见主题源 `--fold-font-*`；字号、行距、列宽见布局源，不沿用旧局部样例参数覆盖母版。字体替换后重查真实face、断行和溢出；原参考具体family未确认。

正文槽位按参考行密度设计；超量内容应明确调整信息分配并重验，不能隐藏、截字或全局缩成微字。窄屏展示按整体画布缩放；响应式重排与生产拼版另行确认。

### 组装起点

读取下方完整源，保留一次主结构；正式输出按目标协议行内化。普通正文组用纵向flow或flex，gap=16–18px、padding=26px仅作样本起点、min-width:0；共享背景与跨区元素归展开共同层，局部图窗保留自身取景边界，不将跨区关系套入单栏flow或面板裁切；背景层独立isolation，图片使用object-fit:cover和经主体核验的object-position，文字不继承图片滤镜。此骨架表达槽位而非来源素材下载地址，先落实槽位再输出成品。



上例只表达 A 的共同背景层：55% 为分界起点，按图文容量校准展开高度和分界；不能为各栏再铺不透明底遮断黑色连续区。B 另按下述关系绑定背景和图窗，不沿用 A 的黑底。基础划为约四个等宽视觉区。A：左区上图下文，第二白底编号说明，第三白底小图接下部产品图，末区全黑配图文；黑底延入第三底部。B：左区满高风景叠大字，第二白底说明与图表，第三微距背景接白色窄区并叠小图，第四浅绿底线图。背景、图窗、文字分别建层。

可变项：标题、正文量、图窗数量与实际资产；固定项为本组合主次、共享背景范围和图文归属。屏幕结构验证允许增高，固定印刷成品不能随文案任意增高或移动折线；超量时调整信息分配或增加页面。折面、出血与开合按[三折页Spec](../../../../references/style/coding/scenarios/tri-fold-spec.md)绑定，视觉分区不等于物理折面：按展开坐标适配共享背景、局部图窗与文字归属，不按折面机械重切视觉分区；局部复用须保留采用关系，未确认折法不等于布局不可用。

**局部验证与剩余边界**：两配置在900px展开宽渲染，原生文字、局部图片取景与背景层分开；检查基础/加长文案、文字边界、实际字体、背景连续性和无默认投影。源图裁片只用于本次验证，不加入库素材目录、不作为跨任务默认内容。图表、地图式线图与二维码的精确形态未提取；需清晰源图和本次真实数据。微距纹理仅作为摄影资产，不宣称CSS还原。 原参考的品牌、人物、联系方式、产品陈述均不继承；每次真实素材替换后重查主体和文字保护区。

### 完整实现与单面取用

布局：[ 四区展开 · 图文穿插 ](../layouts/fold-full-page.md#layout.fold-four-zone-editorial)。主题源只含 `style[data-fold-theme="botanical"]`，不能单独作为完整页面。先读取本组合和必需布局的模板节点，组合使用布局源的唯一主结构，不再从描述或旧局部骨架重建。

```json
{"dependencies":["layout.fold-four-zone-editorial"]}
```

只换配色／字体／质感时采用同一布局；单面取用按布局中的具名视区坐标及 `layout.fold-panel-view` 保留全局关系。跨栏标题、共享图窗所在面不得裁掉字词后冒充独立单页，需保留展开使用或明确重排。素材槽位保持独立实例；参考摄影、书法与图形资产不包含在主题源中。


<a id="combination.offset-cut-window"></a>

## 错层切角组合

风格标签：二级：奢雅精致风 / 极简精品。

粒度：两幅展开组合；适配折页展开视觉、品牌画册。深浅错层、轻重无衬线、切角实景与细密编辑内容共同定义本组。下列定位、字重和净距包含实测修正，不宣称原简略配方独立通过。原字体身份、原摄影及印刷面序仍未确认。

### 图文关系与依赖

复用[规整对齐](../layouts/grid-and-alignment.md#layout.evidence-grid)、[阅读栏](../layouts/airy-and-spacious.md#layout.reading-column)、[图片主场](../layouts/hero-focus.md#layout.image-stage)、[章节流](../layouts/continuous-flow.md#layout.chapter-flow)。完整几何由[三栏展开 · 错层图窗](../layouts/fold-full-page.md#layout.fold-cut-window)维护；上述通用原子只解释局部关系，不作为替换母版。三主区宽比285:330:285，不等同物理三折面；面序、折线、出血按[三折页Spec](../../../../references/style/coding/scenarios/tri-fold-spec.md)绑定。

每幅以900×570为验证坐标，来自参考约597×378；不是印刷规格。坐标x/y/w/h均相对所属展开，未指定高度的正文自然流。背景、局部图窗和文字分别建立归属，不把六区变成六张卡。

| 区域 | 背景、图片与文字约束 |
|---|---|
| A左 | 白底；主副题45/39/195，短文45/139/135；室内图50/228/185/225，左上切角。图边的局部深色签只承载短文案，不额外塞头像；小圆印记与正文分占水平空间。 |
| A中 | x=285,w=330，深底延至y=218后硬切白底；室内主图318/78/264/253跨分界，右下切角。栏目在图下约17px，正文接在其下，细线与联系组约从y=443开始；不把标题压进照片。 |
| A右 | 深底；Modern/Interior/Design题组664/114/201，最后一行到照片之间留24–36px净距；室内图669/271/231/299贴右下边，左上切角；竖向细字归独立窄区。 |
| A跨区题注 | 318/26/534，跨中右的细线与微字属于展开共同父层，不挂在中栏后以越界撑到右栏。 |
| B左 | 白底至y=391后硬切深底；新品牌小像33/58/82/123与短文并列；Opening/Soon题组约33/206/219；陈设图35/310/214/205跨分界，右下切角。 |
| B中 | 深底；工作近景339/31/228/193，左上切角；职业题组339/236/241放在照片下。两组头像简介约从y=315、399开始，头像约51×60；头像与简介局部成组，不另加底板。 |
| B右 | 白底；New/Season题组658/29/204；陈设图658/132/181/250，下接约3行说明和小图形说明。中右页脚基线约y=510，以共享对齐关系组织，不靠统一卡高。 |

坐标用于同尺度试排，真实文案替换后重算净距。圆箭头约47px，是与图边校准的独立方向标记，不是未实现的按钮；细线与标记不烘焙进图片。图片单角切入约15%–20%，只切最终取景空场，不能切椅子、沙发、双手或人脸；先核验object-fit与object-position再判断裁切通过。

### 配色、质感、渐变与透明

| 类型 | 本组绑定 |
|---|---|
| 配色 | 白#fff、近黑暖棕#1b150f为大色场，灰褐#a88d74用于轻标题、圆标和细线；照片保留自然暖灰、木色及绿植。参考外部格网纸与展示阴影不入库。 |
| 质感／资产 | 木纹、织物、墙面及窗光由高质量独立照片承担，不加纸纹或落地阴影。室内中远景、陈设、工作手部及人物头像分别绑定职责；不能用客厅替代工作或人物，也不把完整实景降成局部纹理。 |
| 渐变／光场 | 无额外柔化光场。A中和B左只是双色硬分区；可用同位置色标实现，例如linear-gradient(#1b150f 0 218px,#fff 218px)，不在两色之间插透明带。照片自身光照不重复叠黑渐变。 |
| 图片Alpha／表面透明 | 页面、图片和普通文字默认opacity:1，无图片渐隐或父层透明。若换图确有局部叠字对比需求，按通用承托规则重新判断，不让filter、mask或opacity作用于正文。 |

完整组含9个图像槽位：A三处室内图；B新品牌小像、陈设、工作近景、两头像及右陈设。室内图、陈设或头像可按明确意图复用同一资产，分别记录取景；不因素材现成向局部色签加图。主体图建议短边≥1024px；本次用独立生成照片，原参考裁片不入库或默认内容。

### 字体与内容密度

按[字体绑定契约](#combination-font-binding)核验真实face；不能按h1/h2标签给所有标题统一加粗。以下均为900px展开的校准字号，不是跨品类默认或印刷pt值。

| 文字角色 | 本轮字体／字级 |
|---|---|
| Brand、Opening、New等强调主词 | Source Han Sans 700，40–43px，直立粗体 |
| Sale、Soon、Season及Modern等轻副词 | Source Han Sans SC 300，32–40px，直立细体；不描边或投影 |
| Interior/Design空间主题 | Source Han Sans 400，约39px；不能沿用主词700，三行题组保持独立净空 |
| 栏目／职业小题 | 常规400约16px；职业分行强调约20px仍用400，字级形成主次，不靠全粗 |
| 正文／窄栏简介 | 一般11px／1.5；窄新品牌说明9px／1.45、头像简介9.5px／1.5；辅助8–9px。按栏宽与参考行数核验，不能只缩字适配超量文案 |
| 局部斜体签名 | Arial Bold Italic真字形约11px，仅短辅助语；不扩散为整页正文斜体 |

A保留活动短文、图下栏目、约3行主场说明、细线及联系细项；B保留新品牌图文、开场题、工作图、两组简介、季节题与环境说明。参考微字不可读时用同职责、接近行密度的完整演示文案，不写解释性占位。段距6–10px、普通图到短题12–18px、主题组距按内容约24–32px；有参考锚点时优先保护指定净距，不套全局统一gap。

长词、数字单位及末行孤字／单词须逐行检查；先重分语义、调整列宽或信息分配，不用隐藏溢出、强压字体或任意扩大固定印刷成品。窄屏展示固定画布时整体缩放，另有响应式要求才重排。品牌、人物、联系信息及优惠事实不从参考继承。

### 组装与验收

**完整实现入口**：[最终校准版 CSS／HTML](interior-cut-window-spread.html)。提取 `main[data-recipe="interior-cut-window-spread"]` 与 `style[data-recipe-css]`；样式限定在 `.vl-interior-spread`，不污染其他组合。`style[data-preview-only]` 仅展示底，不复制到成品。模板保留全部六区与真实密度演示文案；绑定 `data-asset-slot` 后再渲染，不能以空槽位声明效果通过。六个资产角色为 `interior-room`、`interior-lounge`、`interior-stilllife`、`interior-work`、`designer-a`、`designer-b`，共同服务9个图像节点；重复角色独立保留取景参数。正式输出仍按组装协议行内化样式并内嵌资源。

模板以成功版为准，保留空间主题400、主词700、轻副词300、共享题注直属展开层及修正后的正文断行；圆箭头字符使用实际Arial 400，局部圆印记为实色，摄影不继承透明或滤镜。配方约束与模板实现一起维护，不能只更新文字说明而留下旧尺寸或旧字重。

每幅创建relative/isolation的共同父层；大色场由三个区建立，跨区题注／线条直接归共同层，局部照片只裁自身图窗。文字内部用自然流，图边色签、箭头和竖题独立定位并校准；源图刻意贴边与切角不能推广为正文可越界。

整组实测保留六区与9个图片槽位，真实常规／粗体／细体加载；标题到右图约35px，正文末行单词与共享题注归属已修正，未检测到文字互相重叠或字形越界，无阴影／附加透明滤镜，只有两处硬色标分区。仍需对真实素材替换后的主体裁切、长文案及最终印刷阅读距离重新验证；该样本不是所有内容长度和字体环境的通过证明。

### 完整实现与单面取用

布局：[ 三栏展开 · 错层图窗 ](../layouts/fold-full-page.md#layout.fold-cut-window)。主题源只含 `style[data-fold-theme="interior"]`，不能单独作为完整页面。先读取本组合和必需布局的模板节点，组合使用布局源的唯一主结构，不再从描述或旧局部骨架重建。

```json
{"dependencies":["layout.fold-cut-window"]}
```

只换配色／字体／质感时采用同一布局；单面取用按布局中的具名视区坐标及 `layout.fold-panel-view` 保留全局关系。跨栏标题、共享图窗所在面不得裁掉字词后冒充独立单页，需保留展开使用或明确重排。素材槽位保持独立实例；参考摄影、书法与图形资产不包含在主题源中。


<a id="combination.vertical-title-whitespace"></a>

## 竖题留白组合

风格标签：二级：新中式风 / 当代东方。

**适用与状态**：粒度：展开组合；适配产物：折页展开视觉、品牌画册。六个独立竖面及其局部组合；不绑定实际折法 已保存完整展开结构；来源版本记录其原参考关系验证通过，本次使用仍须复核；印刷折法与内外面序仍未确认。 完整组合关系验证通过，素材与精确字形边界见末段；不等于精确字形、素材授权或生产拼版通过。

归属与新增依据：竖排书写主视觉、宋形栏目、淡绿留白与茶园影像共同构成当代东方；书写字资源尚未就绪，不能把宋体代排当完成。

### 提取内容与实现归属

| 提取内容 | CSS类型／处理 |
|---|---|
| 背景、图片、文字的组合内关系 | 布局几何统一引用[六面分工 · 竖题图文](../layouts/fold-full-page.md#layout.fold-tea-six-panels)；不由通用图文骨架重新生成。 |
| 配色 | 组合内覆盖；近似米白#F5F3E7占全组约六成；浅绿#97B79B至#D9E5D6服务单面背景；深绿#355D43用于标题，照片绿色保留。苔绿信笺仅作近邻配色复用。 |
| 字体 | 角色与字形选择见下表；沿用[字体绑定契约](#combination-font-binding)，不新增字体资源索引 |
| 质感／渐变 | 仅保留有证据的淡斑点及竹叶线描，不添加纤维或纸张投影。摄影光照随资产保留；渐变可CSS实现，四瓣裁切可SVG遮罩实现。 |
| 摄影／插画 | 图片素材槽位；茶园纵景需在左缘留标题保护区；采茶近景适配曲线窗，流程用横幅动作图；茶具横景及包装透明图独立提供。标识、工艺说明和产品事实必须替换为授权内容。 |

### 背景、图窗与文字的关系

| 区域 | 归属与约束 |
|---|---|
| 六面关系 | 分别保留流程、曲线窗、竖题主视觉、下图叙事、通栏图文、产品信息六个逻辑面，面序未定。 |
| 背景与容器 | 米白面开放排字；渐变只作用于品牌面。流程照片为图窗；产品信息的浅绿底确有载体边界，产品轮廓独立越出上缘。 |
| 保护区 | 900px三栏样本、单面300px；内距26px；主视觉图约55%面宽，竖题占左25%，不遮茶园主体；产品越界预留34px以上。 |

文字描述用于选型；精确几何和色值以本次已验证的布局源与主题源为准，900px展开宽是验证坐标，不是印刷规格。先分清全幅背景与局部图窗：背景可跨面共享，图窗只裁取景，无证据不附加底板、圆角或阴影。真实光照和绘画笔触留在素材内；新增CSS遮光须由实际叠字对比问题触发，不能把整张图片默认压暗。

### 字体与内容适配

保留竖向书写主视觉、宋形栏目与细正文。来源版本的字体绑定见主题源 `--fold-font-*`；字号、行距、列宽见布局源，不沿用旧局部样例参数覆盖母版。字体替换后重查真实face、断行和溢出；原参考具体family未确认。茶叶书法使用独立字形素材槽，不能用宋体代排后宣称完成。

正文槽位按参考行密度设计；超量内容应明确调整信息分配并重验，不能隐藏、截字或全局缩成微字。窄屏展示按整体画布缩放；响应式重排与生产拼版另行确认。

### 组装起点

读取下方完整源，保留一次主结构；正式输出按目标协议行内化。普通面板内容用纵向flow或flex，gap=16–18px、padding=26px、min-width:0；背景层独立isolation，图片使用object-fit:cover和经主体核验的object-position，文字不继承图片滤镜。此骨架表达槽位而非来源素材下载地址，先落实槽位再输出成品。



以约170:360竖面为基准，普通内边距约9%。主视觉图占右侧约60%宽、约70%高，大字在左上；渐变面曲线窗置上部中央。内容面采用标题—正文—通栏照片，产品面两块信息底纵排，产品独立叠在上沿。

可变项：标题、正文量、图窗数量与实际资产；固定项为本组合主次、共享背景范围和图文归属。屏幕结构验证允许增高，固定印刷成品不能随文案任意增高或移动折线；超量时调整信息分配或增加页面。折面、出血与开合按[三折页Spec](../../../../references/style/coding/scenarios/tri-fold-spec.md)绑定，图1这类四区展开不得强转三等面。

**局部验证与剩余边界**：两配置在900px展开宽渲染，原生文字、局部图片取景与背景层分开；检查基础/加长文案、文字边界、实际字体、背景连续性和无默认投影。源图裁片只用于本次验证，不加入库素材目录、不作为跨任务默认内容。主视觉书写字、细斑纹与竹叶线描待授权资源；四瓣窗只验证近似曲线，不宣称精确轮廓；产品越界以几何槽位检查，未完成真实商品边缘验证。 原参考的品牌、人物、联系方式、产品陈述均不继承；每次真实素材替换后重查主体和文字保护区。

### 完整实现与单面取用

布局：[ 六面分工 · 竖题图文 ](../layouts/fold-full-page.md#layout.fold-tea-six-panels)。主题源只含 `style[data-fold-theme="tea"]`，不能单独作为完整页面。先读取本组合和必需布局的模板节点，组合使用布局源的唯一主结构，不再从描述或旧局部骨架重建。

```json
{"dependencies":["layout.fold-tea-six-panels"]}
```

只换配色／字体／质感时采用同一布局；单面取用按布局中的具名视区坐标及 `layout.fold-panel-view` 保留全局关系。跨栏标题、共享图窗所在面不得裁掉字词后冒充独立单页，需保留展开使用或明确重排。素材槽位保持独立实例；参考摄影、书法与图形资产不包含在主题源中。


<a id="combination.dark-editorial"></a>

## 暗调编辑组合

风格标签：二级：奢雅精致风 / 古典雅奢。

粒度：两幅展开组合；适配折页／品牌画册。暗花绘画、高反差衬线品牌字与浅色密排栏共同定义本组。已做参考校准的完整效果验证并回写以下参数；原字体身份、原画精确复原及印刷面序不据此确认。普通文字与框由HTML/CSS实现，绘画为独立可替换素材。

### 图文关系与依赖

复用[网格](../layouts/grid-and-alignment.md#layout.evidence-grid)、[阅读栏](../layouts/airy-and-spacious.md#layout.reading-column)、[图片主场](../layouts/hero-focus.md#layout.image-stage)、[章节流](../layouts/continuous-flow.md#layout.chapter-flow)。完整几何统一由[三栏展开 · 暗花编辑](../layouts/fold-full-page.md#layout.fold-floral-editorial)维护；保留连续场域和独立图窗，不由通用骨架重建。面序、折线和出血由[三折页Spec](../../../../references/style/coding/scenarios/tri-fold-spec.md)约束。

两幅各以900×665、三面各300px为验证坐标；这只是参考比例起点，不是印刷规格。下表坐标均在所属展开内，x/y/w/h单位px；未列高度的正文按指定字级与完整文案自然流动，固定成品超量须重新分配内容。

| 对象 | 背景／图片／文字归属与几何 |
|---|---|
| A左编辑栏 | x=0,w=300，纸底；局部瓶花图35/33/232/294；文字组35/369/232，含英文栏目、中文小题、3组正文和小英文页脚 |
| A中右共享场域 | 300/0/600/665；一个连续暗花背景作为两面的共同父层，两个文字区为兄弟节点，不各自复制底图或加背景卡 |
| A圆标与短句 | 圆标350/222/126/126；MOFAY类短标与中文同行且整组测量；下方居中3行短句，x=348,y=361,w=150 |
| A联系区 | x=324,y=535,w=238；74×62独立小图窗，下接必要联系标签；它不是满版背景的一部分 |
| A右框题 | 638/194/231/274，纵向暖灰标签、双细线，无投影；品牌、英文辅助、中文主题及底部短句分四个字级／位置组；顶部与框下另有细字 |
| B左侧题与图文 | x=0,w=80橄榄题带；整行英文旋转−90°，不是斜体字形；瓶花图80/29/198/330；文字组128/425/150 |
| B中服务栏 | 334/45/234；英文栏目＋中文小题，下接4组服务短题与完整正文；横向细节图331/575/240/72，不给每组套卡 |
| B右主场 | 600/0/300/665独立全高花画；中央椭圆629/289/242/90，主标和小英文居中，文字不继承背景色阶处理 |

### 配色、质感、渐变与透明

| 类型 | 本组绑定 |
|---|---|
| 配色 | 纸底#c8c5af、墨字#24251f、暗底#1e1e1e、橄榄题带#6a6c55、局部标签#d1cdca；色值来自参考采样，花画色阶随最终图核验 |
| 质感 | 暗花轮廓与细笔触来自连续绘画，瓶花是更明亮、完整的独立画作；不得把瓶花小裁片放大成所有背景，也不靠随机噪点替代笔触 |
| 色彩渐变／光场 | 本组无独立CSS渐变或光晕需求；绘画自身明暗由素材承担，纸底与暗底为有意硬分区 |
| 图片Alpha／表面透明 | 默认不透明，无自动渐隐；花画过亮时按目标色阶修订素材并复核文字净空，不固定叠黑罩；任何按需透明层必须独立于正文和品牌文字 |

暗花资产覆盖A中右与B右两个槽位，可有明确同资产复用意图；分别绑定object-position并验证裁切。建议成图至少1024×1536，A横向覆盖会裁去部分上下区域，须保留花型、净空与暗调；不拉伸。局部瓶花需完整主体，适配竖画及小横窗；同资产不同取景仍独立记录。素材就绪后才能判定主体保护区通过，不以文件存在代替视觉检查。

### 字体、密度与内容

按[字体绑定契约](#combination-font-binding)核验实际face。以下为900px展开上的校准值，不向其他配方传播为默认字号；品牌角色与编辑角色分开测量。

| 角色 | 字体／字级与节奏 |
|---|---|
| 框题／椭圆品牌主标 | Bodoni 72 400，42px，line-height:1；不用合成粗体 |
| 英文栏目 | Bodoni 72 400，25px／1.12；旋转侧题40px／1.1 |
| 中文小题／服务短题 | Songti SC 400，15px／1.4；服务短题11.5px／1.5 |
| 正文 | Songti SC 400，10.5px／1.6；段距7px，服务组距18px；A左约3组、每组3行，B中4组，每组约3–5行 |
| 辅助英文／联系／圆标 | 辅助9–11px；圆标英文18px、中文12px，短标整体不换行并核对圆内净距 |

原图极小字无法可靠读出时，以同职责、接近行数的完整演示文案验证，不写“此处说明／保留留白”等解释句。正文偏大应先比对同尺度字级与栏宽，不能只扩大面板或删正文；过小同样要检查阅读距离。圆标、框内短句和数字单位不得掉成孤字；正文变化后重验相邻组与末行净距。

### 组装与验收

为每幅建立relative/isolation的共同坐标层；纸底与暗花场域先分父层，再按几何表绑定img、真实DOM文字和独立框形。连续背景使用覆盖共同父层的单一图片节点，局部图窗另建img。文字组内部采用自然流，品牌框的分级文字使用各自内容区；形状不承担整段透明度。

局部绘画、共同场域、圆标、纵框、细字、侧题和四组服务正文均属于完整效果的必需项；缺少其中关键角色只能标局部布局已验。实际小字号版已渲染并确认Bodoni 72 Book与Songti SC Regular加载、图片完整加载、无横向溢出；精确原画／原字体、文案替换后的断行和固定印刷尺寸仍需各自核验。参考品牌与业务示例不作为其他项目默认事实。

### 完整实现与单面取用

布局：[三栏展开 · 暗花编辑](../layouts/fold-full-page.md#layout.fold-floral-editorial)。组合模板仅提供`style[data-fold-theme="floral"]`；配套读取布局CSS及唯一`main[data-fold-layout="floral"]`，不要重新生成三栏。

```json
{"dependencies":["layout.fold-floral-editorial"]}
```

按布局正文的具名视区使用`layout.fold-panel-view`取面；跨面背景和完整展开结构仍保留。主题覆盖配色与字体，图窗、曲线、文本位置在布局层维护。仅换视觉时也需检查对比度及素材背景融合。


<a id="combination.spanning-display-title"></a>

## 跨列大字组合

风格标签：二级：理性信息风 / 企业宣讲。

**适用与状态**：粒度：展开组合；适配产物：折页展开视觉、品牌画册。两组展开视觉的配套组合，不定义折法与面序。 已保存完整展开结构；来源版本记录其原参考关系验证通过，本次使用仍须复核；印刷折法与内外面序仍未确认。 完整组合关系验证通过，素材与精确字形边界见末段；不等于精确字形、素材授权或生产拼版通过。

归属与新增依据：红黑白对比、跨列活动标题、人物序列与议程对齐形成企业活动宣讲；没有新增“活动导览”风格分支。

### 提取内容与实现归属

| 提取内容 | CSS类型／处理 |
|---|---|
| 背景、图片、文字的组合内关系 | 布局几何统一引用[三栏展开 · 跨栏大字](../layouts/fold-full-page.md#layout.fold-title-agenda)；不由通用图文骨架重新生成。 |
| 配色 | 组合内覆盖；近似#D2222A红占20%–30%，#F5F4F1白占主体，#151515用于标题与图标；灰阶主要来自照片和次级文字。排除外灰底及样机暗部。 |
| 字体 | 角色与字形选择见下表；沿用[字体绑定契约](#combination-font-binding)，不新增字体资源索引 |
| 质感／渐变 | 平面色块无需材质CSS；照片承担真实光照。局部圆角可用CSS，大弧裁图可用SVG遮罩；不加纸纤维、卡片阴影或样机折影。 |
| 摄影／插画 | 图片素材槽位；会议中景1处、人物肖像3处、主题近景1处；保护脸部与主动作。品牌、日期、姓名、联系方式及议程均由真实内容替换，禁止复制示例身份事实。 |

### 背景、图窗与文字的关系

| 区域 | 归属与约束 |
|---|---|
| A展开 | 三列对齐；左会议图和简介，中部红底与大标题，右侧次行标题和日期场；主标题可跨第二、三列，须占真实预留行。 |
| B展开 | 左人物序列、中引语与议程、右大弧图窗接说明；红色是分区底和强调，不是每条信息外壳。 |
| 保护区 | 900px样本内距26px；主标题测试430px宽、82px字级；邻栏其他标题下移，不使用负间距；名单和时间单位保持语义整体。 |

文字描述用于选型；精确几何和色值以本次已验证的布局源与主题源为准，900px展开宽是验证坐标，不是印刷规格。先分清全幅背景与局部图窗：背景可跨面共享，图窗只裁取景，无证据不附加底板、圆角或阴影。真实光照和绘画笔触留在素材内；新增CSS遮光须由实际叠字对比问题触发，不能把整张图片默认压暗。

### 字体与内容适配

保留粗重无衬线跨栏标题、轻数字日期与常规正文。来源版本的字体绑定见主题源 `--fold-font-*`；字号、行距、列宽见布局源，不沿用旧局部样例参数覆盖母版。字体替换后重查真实face、断行和溢出；原参考具体family未确认。

正文槽位按参考行密度设计；超量内容应明确调整信息分配并重验，不能隐藏、截字或全局缩成微字。窄屏展示按整体画布缩放；响应式重排与生产拼版另行确认。

### 组装起点

读取下方完整源，保留一次主结构；正式输出按目标协议行内化。普通正文组用纵向flow或flex，gap=16–18px、padding=26px仅作样本起点、min-width:0；共享背景与跨区元素归展开共同层，局部图窗保留自身取景边界，不将跨区关系套入单栏flow或面板裁切；背景层独立isolation，图片使用object-fit:cover和经主体核验的object-position，文字不继承图片滤镜。此骨架表达槽位而非来源素材下载地址，先落实槽位再输出成品。



每组以约三等列建立对齐。上组左列上半为会议图窗、下半为简介；中列顶部红底与右列标题相接，下置联系信息；右列下部红底日期区。下组左列纵排三个人像，中列上引语下议程，右列上大弧裁图下说明。标题、红底和图窗分别归属文字层、背景层、资产层。

可变项：标题、正文量、图窗数量与实际资产；固定项为本组合主次、共享背景范围和图文归属。屏幕结构验证允许增高，固定印刷成品不能随文案任意增高或移动折线；超量时调整信息分配或增加页面。折面、出血与开合按[三折页Spec](../../../../references/style/coding/scenarios/tri-fold-spec.md)绑定，视觉分区不等于物理折面：按展开坐标适配共享背景、局部图窗与文字归属，不按折面机械重切视觉分区；局部复用须保留采用关系，未确认折法不等于布局不可用。

**局部验证与剩余边界**：两配置在900px展开宽渲染，原生文字、局部图片取景与背景层分开；检查基础/加长文案、文字边界、实际字体、背景连续性和无默认投影。源图裁片只用于本次验证，不加入库素材目录、不作为跨任务默认内容。样机透视与阴影明确排除；原人物姓名、日期及折线位置未知，不作为默认内容；跨列字体候选已试排，原字体名未确定。 原参考的品牌、人物、联系方式、产品陈述均不继承；每次真实素材替换后重查主体和文字保护区。

### 完整实现与单面取用

布局：[ 三栏展开 · 跨栏大字 ](../layouts/fold-full-page.md#layout.fold-title-agenda)。主题源只含 `style[data-fold-theme="conference"]`，不能单独作为完整页面。先读取本组合和必需布局的模板节点，组合使用布局源的唯一主结构，不再从描述或旧局部骨架重建。

```json
{"dependencies":["layout.fold-title-agenda"]}
```

只换配色／字体／质感时采用同一布局；单面取用按布局中的具名视区坐标及 `layout.fold-panel-view` 保留全局关系。跨栏标题、共享图窗所在面不得裁掉字词后冒充独立单页，需保留展开使用或明确重排。素材槽位保持独立实例；参考摄影、书法与图形资产不包含在主题源中。


<a id="combination.ribbon-image-group"></a>

## 曲带图组组合

风格标签：二级：理性信息风 / 企业宣讲。

**适用与状态**：粒度：展开组合；适配产物：折页展开视觉、品牌画册。同一展开组合的A、B两种视觉变体，不推断正反面。 两套完整展开已通过API原参考对照；实际布局源与主题源均已登记。印刷折法、真实素材及精确字形仍按本次任务确认。

归属与新增依据：服务分类、真实活动照片与亲和插画共同服务机构宣讲；亲和是表现特征，不新增“亲和服务”二级风格。

### 提取内容与实现归属

| 提取内容 | CSS类型／处理 |
|---|---|
| 背景、图片、文字的组合内关系 | 统一读取[三栏展开 · 波浪串联](../layouts/fold-full-page.md#layout.fold-care-waves)的完整结构；通用原子仅解释局部关系。 |
| 配色 | 组合内覆盖；近似#FFFFFF与#4C8BBD为主场，A蓝约40%、B蓝约15%–20%；#153958用于标题，#F4C59C、#F8E9CE及#C8A25D作小面积柔化与勾边。比例排除照片及灰底。 |
| 字体 | 角色与字形选择见下表；沿用[字体绑定契约](#combination-font-binding)，不新增字体资源索引 |
| 质感／渐变 | 摄影保留原光照；平涂插画、植物、波浪和飘带优先用授权SVG或透明图。金色仅作色带，不默认金属反射；无需纸纹、浮雕或投影CSS。 |
| 摄影／插画 | 图片素材槽位；A含园艺主图、交流活动小图及人物插画；B含两张圆形人物图、三张环境图及底部插画。保护脸部、手部活动与空间主体；人物身份、机构名和服务资质不得自动复制。 |

### 背景、图窗与文字的关系

| 区域 | 归属与约束 |
|---|---|
| A变体 | 左服务阅读栏独立白底；中右共享蓝色场域，主活动图和局部照片在其上，人物插画是前景资产。 |
| B变体 | 白底居多；中栏圆图叠放、短标签与飘带串联，右栏环境图窗和说明配对；不自动沿用A大蓝底面积。 |
| 保护区 | 900px样本内距26px；圆图重叠只穿过非人脸区域；正文与插画分开留空；标题按完整短语断行，背景曲线不能切割文字。 |

以上比例与色值是参考目测起点，900px展开宽仅为局部验证尺度。先分清全幅背景与局部图窗：背景可跨面共享，图窗只裁取景，无证据不附加底板、圆角或阴影。真实光照和绘画笔触留在素材内；新增CSS遮光须由实际叠字对比问题触发，不能把整张图片默认压暗。

### 字体与内容适配

保持方整无衬线标题、常规正文和圆形短标签的层级。真实family通过组合主题的`--fold-font-*`绑定；字号、行距及图文槽位以已验证布局源为准，不能用旧局部样例的28px标题和通用gap覆盖母版。长文案、不同字体或图片换入后检查短语断行、人脸与正文净空。

### 组装与素材边界

共享蓝色背景、波浪与飘带由布局内曲线路径实现；照片与人物插画分别绑定独立素材槽位。正式插画应使用有透明背景的授权资产，不能把蓝色矩形裁片覆盖到连续场域上。原参考裁片仅用于本次对照验证，不随库分发；验证用局部羽化与轮廓遮罩不能替代正式资产的边缘检查。

固定画布换文案需复查容量，不能隐藏正文或任意扩大印刷成品。A/B是两种展开配置，不自动等同正反面；折线、面序、出血遵循[三折页Spec](../../../../references/style/coding/scenarios/tri-fold-spec.md)。

### 完整实现与单面取用

布局：[三栏展开 · 波浪串联](../layouts/fold-full-page.md#layout.fold-care-waves)。组合模板仅提供`style[data-fold-theme="care"]`；配套读取布局CSS及唯一`main[data-fold-layout="care"]`，不要重新生成三栏。

```json
{"dependencies":["layout.fold-care-waves"]}
```

按布局正文的具名视区使用`layout.fold-panel-view`取面；跨面背景和完整展开结构仍保留。主题覆盖配色与字体，图窗、曲线、文本位置在布局层维护。仅换视觉时也需检查对比度及素材背景融合。


<a id="combination.menu-paper-hot-cold"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 米色纤维纸三分类咖啡菜单

**产物适用**：产物：菜单单页；载体：竖版印刷；冷热双列；纯文字价目；纸纤维。

### 提取与组合规则

```json
{
  "artifact_tags": [
    "图2",
    "单页纸质菜单",
    "三组分类",
    "HOT/COLD双价格列",
    "米色纸感",
    "无产品照片"
  ],
  "dimensions": "近读试排示例宽794px，内容自然撑高；左分类150px，品项区与两列64px价格共同排布。示例用于内容试排，按目标载体重算宽度、列数与分页；试排后测量并锁定最终画布。锁定纸张放不下时调整分区或分页，不缩小整版，也不无限加长纸张。",
  "relationships": [
    {
      "type": "背景/容器",
      "description": "menu-2本身为唯一纸张容器；低对比米色渐变和细噪点作为纸张背景，正文不做透明度衰减。三组共用左侧竖向细线，组间靠留白区分。"
    },
    {
      "type": "图片素材",
      "description": "无产品照，不设置img或照片资产槽。三个器具图形采用小型内联SVG线描近似，不使用emoji，也不使用整张参考图。"
    },
    {
      "type": "文字所属",
      "description": "左上宋体字属于品牌文字近似；左列为三个中英分类；右列每行品名及英文属于同一品项，HOT/COLD固定网格列对应价格。手冲附烘焙度和风味说明；底部注释独立属于整页。"
    }
  ],
  "safe_areas": [
    {
      "type": "页面",
      "description": "四周36px留白；正文自然排版，页脚在内容之后，不以固定高度裁掉条目。"
    },
    {
      "type": "分类与品项",
      "description": "分类与品项间距24px，分类组间28px；长菜名、英译和风味说明换行撑高，HOT/COLD表头与两列价格对齐。"
    },
    {
      "type": "图片",
      "description": "无产品照片；分类SVG只作分类提示，不侵入品名价格。"
    }
  ],
  "fonts": [
    {
      "family": "Source Han Sans SC",
      "weight": 400,
      "role": "品名与价格20px，中文分类24px，说明16px，英译、英文分类及页脚14px；是近读试排字级，不替代目标载体可读性验收。"
    },
    {
      "family": "Songti SC",
      "weight": 700,
      "role": "品牌近似，系统 Songti SC 真正700字款；禁用合成粗体，不宣称原字标。"
    }
  ],
  "texture": "暖米色纸底，低对比多向渐变模拟轻微色差，SVG turbulence细噪点模拟纤维颗粒；不覆盖整页照片，不对正文叠加透明遮罩。",
  "limits": [
    "参考左上品牌字疑似“岚”，仅以可编辑宋体字近似，不复刻或冒充真实标志。",
    "手冲第一项风味末段清晰度不足，当前转录“太阳城茶”存在识别不确定性，正式制作应核对原稿。",
    "底部常见过敏原及中间短句清晰度有限，当前转录需核对；未补造联系方式或地址。",
    "各品项双列价格按参考保留，包括拿铁HOT ¥26、COLD ¥24这一不常见价格顺序；无供应价格使用原图双短横线。",
    "纸张明显褶皱与真实纤维无法直接分离，使用低对比程序纹理近似；器具线描为简化重绘。",
    "较长菜名、英译与风味说明在品名列内自然换行并撑高行；价格列独立，不借用相邻品项空白。示例用于内容试排，按目标载体重算宽度、列数与分页；试排后测量并锁定最终画布。锁定纸张放不下时调整分区或分页，不缩小整版，也不无限加长纸张。"
  ]
}
```

### CSS组合

```css
.menu-2{width:794px;padding:36px;box-sizing:border-box;color:#303126;background-color:#e9e7cb;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.72' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' opacity='.115' filter='url(%23n)'/%3E%3C/svg%3E"),linear-gradient(117deg,transparent 24%,rgba(128,127,83,.045) 24.5%,transparent 25.4%,transparent 64%,rgba(255,255,244,.2) 65%,transparent 67%),linear-gradient(27deg,#e9e6ca,#eeecd5 48%,#e4e3c7);font-family:'Source Han Sans SC',sans-serif;font-weight:400;font-size:18px;line-height:1.5;font-synthesis:none;-webkit-font-smoothing:antialiased}
.menu-2 *{box-sizing:border-box}
.menu-2 .brand{margin:0 0 20px;font-family:'Songti SC',serif;font-weight:700;font-size:48px;line-height:1.2}
.menu-2 .price-head{margin-left:174px;display:grid;grid-template-columns:minmax(0,1fr) 64px 64px;gap:8px;font-size:16px;margin-bottom:12px}
.menu-2 .price-head span{text-align:center}
.menu-2 .menu-body{display:grid;grid-template-columns:150px minmax(0,1fr);row-gap:28px}
.menu-2 .category{border-right:1px solid rgba(104,105,69,.5);display:flex;flex-direction:column;justify-content:center;gap:8px;padding-right:20px;min-width:0}
.menu-2 .category-cn{font-size:24px;line-height:1.4}
.menu-2 .category-en{font-size:14px;line-height:1.4;color:#424535;overflow-wrap:anywhere}
.menu-2 .line-art{width:72px;height:48px;fill:none;stroke:#74775b;stroke-width:.75;stroke-linecap:round;stroke-linejoin:round}
.menu-2 .items{padding-left:24px;min-width:0}
.menu-2 .item{display:grid;grid-template-columns:minmax(0,1fr) 64px 64px;column-gap:8px;align-items:start;min-height:58px;padding:10px 0;break-inside:avoid}
.menu-2 .item-copy,.menu-2 .item-name{min-width:0}
.menu-2 .item-name{margin:0;font-size:20px;line-height:1.5;font-weight:400;overflow-wrap:anywhere}
.menu-2 .english{display:block;color:#55583e;font-size:14px;line-height:1.5}
.menu-2 .detail{margin:4px 0 0;font-size:16px;line-height:1.5;overflow-wrap:anywhere}
.menu-2 .price{font-size:20px;line-height:1.5;text-align:center;white-space:nowrap;font-variant-numeric:tabular-nums}
.menu-2 .footer{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px 20px;margin-top:32px;color:#55583e;font-size:14px;line-height:1.5}
```

```html
<main class="menu-2" aria-label="咖啡与茶饮菜单"><h1 class="brand" aria-label="岚">岚</h1><div class="price-head"><span></span><span>HOT</span><span>COLD</span></div><div class="menu-body"><section class="category category-hand" aria-label="手冲咖啡分类"><svg class="line-art hand-art" viewBox="0 0 55 36" aria-hidden="true"><path d="M20 11h17l-1 21H22zM23 8h12M27 6h5M37 15c10-4 12 12 0 12M20 15l-7-6-10 1 10 3 7 9M42 30h7M47 28l-2-7"/></svg><div class="category-cn">手冲咖啡</div><div class="category-en">HAND BREWED COFFEE</div></section><section class="items hand-items" aria-label="手冲咖啡品项"><div class="item"><div class="item-copy"><p class="item-name">巴拿马瑰夏<span class="english">Panama Geisha</span></p><p class="detail">烘焙度：中度烘焙</p><p class="detail">风味：奶油巧克力、柑橘、太阳城茶</p></div><div class="price">¥98</div><div class="price">--</div></div><div class="item"><div class="item-copy"><p class="item-name">哥伦比亚月夜<span class="english">Flower Moonlit Night</span></p><p class="detail">烘焙度：中度烘焙</p><p class="detail">风味：荔枝、芒果、玫瑰花茶</p></div><div class="price">¥98</div><div class="price">--</div></div><div class="item"><div class="item-copy"><p class="item-name">牙买加蓝山<span class="english">Jamaica Blue Mountain</span></p><p class="detail">烘焙度：中度烘焙</p><p class="detail">风味：枫糖、陈皮、小青柑茶</p></div><div class="price">¥98</div><div class="price">--</div></div></section><section class="category category-espresso" aria-label="意式咖啡分类"><svg class="line-art espresso-art" viewBox="0 0 53 35" aria-hidden="true"><ellipse cx="21" cy="12" rx="14" ry="4"/><path d="M7 12c1 12 5 15 14 15s12-5 14-15M35 14c12-3 9 9-3 8M8 29c7 4 22 4 28-1M43 27c4-6 9-3 6 1s-8 3-6-1M44 29l5-4"/></svg><div class="category-cn">意式咖啡</div><div class="category-en">ESPRESSO COFFEE</div></section><section class="items espresso-items" aria-label="意式咖啡品项"><div class="item"><p class="item-name">美式咖啡<span class="english">Americano</span></p><div class="price">¥22</div><div class="price">¥24</div></div><div class="item"><p class="item-name">意式浓缩<span class="english">Italian concentration</span></p><div class="price">¥22</div><div class="price">¥24</div></div><div class="item"><p class="item-name">拿铁<span class="english">Latte</span></p><div class="price">¥26</div><div class="price">¥24</div></div><div class="item"><p class="item-name">抹茶拿铁<span class="english">MatchaLatte</span></p><div class="price">¥26</div><div class="price">¥28</div></div><div class="item"><p class="item-name">海盐焦糖<span class="english">Sea salt caramel</span></p><div class="price">¥28</div><div class="price">¥30</div></div><div class="item"><p class="item-name">奥利奥雪顶<span class="english">Oreo Snow Top</span></p><div class="price">¥28</div><div class="price">--</div></div></section><section class="category category-tea" aria-label="茶与饮品分类"><svg class="line-art tea-art" viewBox="0 0 51 36" aria-hidden="true"><path d="M13 13c2 13 7 20 18 20s15-9 15-20M13 15L4 11l4 11 9 2M15 12c3-5 8-4 13-6l2-3 3 4c5 0 10 1 13 5M13 13c8 4 24 4 33 0M46 15c6-2 6 9-3 10"/></svg><div class="category-cn">茶＆饮品</div><div class="category-en">TEA＆DRINK</div></section><section class="items tea-items" aria-label="茶与饮品品项"><div class="item"><p class="item-name">红丝绒牛奶<span class="english">Red velvet milk</span></p><div class="price">¥16</div><div class="price">--</div></div><div class="item"><p class="item-name">可乐姜茶<span class="english">Cola ginger tea</span></p><div class="price">¥16</div><div class="price">¥16</div></div><div class="item"><p class="item-name">黑糖红茶<span class="english">Black sugar tea</span></p><div class="price">¥22</div><div class="price">--</div></div><div class="item"><p class="item-name">蜜桃乌龙茶<span class="english">Peach Oolong Tea</span></p><div class="price">--</div><div class="price">¥22</div></div></section></div><footer class="footer"><span>常见过敏原:牛奶/糖/麦等</span><span>· 咖啡与茶，感谢与你相遇</span><span>送你一阵山风，欢迎你常来</span></footer></main>
```

### 使用与验证边界

参考文案与价格仅用于关系验证，生产必须绑定已确认菜单事实。图像槽必须替换成独立商品素材；预览引用的参考局部不进入生产。纸纹与文字分层，不降低正文透明度。固定价格列禁止换行，长品名增加行高，不覆盖相邻行；“--”为参考中不可选状态，不推断为零价格。双页各自保留安全区，中缝不是页面外边距的替代。图示尺寸是参考比例，不是印刷毫米；出血和装订量需由实际成品规格确定。字体先核实文件、逐字覆盖及许可，胡敬礼禁用，不默认得意黑。


<a id="combination.menu-minimal-coffee-spread"></a>

**内容适配**：先按[菜单图文尺度与容量](../../../../references/style/coding/systems/menu-visual-system.md#图文尺度与容量)共同试排图字，再重算列数、坐标与页数。借用关系，不照搬参考的小字、小图或固定几何；按目标显示宽度验收，不靠整版缩小适配。

**设计方法**：[菜单风格、布局、配色与图片](../../../../references/style/coding/scenarios/menu-spec.md#menu-visual-css-routing)。先选方法，再按内容借用本配方。

## 双页纸感咖啡茶饮价目单

**产物适用**：产物：菜单双页；载体：独立竖版双页；多规格价格；小图主推；中缝安全区。

### 提取与组合规则

```json
{
  "artifact_tags": [
    "双页竖版菜单",
    "咖啡价目表",
    "现冲茶饮",
    "白色纸感",
    "分组比较",
    "分类细横线",
    "两列产品展示"
  ],
  "dimensions": "近读试排示例左右各800px，展示间距40px；单页独立排版、内容自然撑高，并排不是折页证据。示例用于内容试排，按目标载体重算宽度、列数与分页；试排后测量并锁定最终画布。锁定纸张放不下时调整分区或分页，不缩小整版，也不无限加长纸张。",
  "relationships": [
    {
      "type": "背景/容器",
      "description": "menu-3展示两张独立纸感页面；各页内部以自然流组织分类，分类细线分隔，不使用浮动卡片或阴影。"
    },
    {
      "type": "图片素材",
      "description": "左右页各四张独立产品图，两列展示；object-fit:contain，先清理素材无功能留边，保留杯型与配料，不含标题价目或整页参考。"
    },
    {
      "type": "文字所属",
      "description": "品牌归左页页眉，口号归右页页眉；品名、冷热规格、价格归各自分类下的grid行。照片名称和价格为图片外可编辑DOM；门店信息归右页页脚。"
    }
  ],
  "safe_areas": [
    {
      "area": "页面与中缝",
      "description": "每页32px内边距；40px展示间距不替代页面安全区，图文不跨页。"
    },
    {
      "area": "分类与条目",
      "description": "分类标题允许副标题换行；列表双列间距24px，品名换行撑高但保留规格价格归属。"
    },
    {
      "area": "图片",
      "description": "产品展示按两列组织，图框高160px，图下留12px；清理无功能留边并保留杯型与配料，实际素材仍须验收有效主体尺度。"
    },
    {
      "area": "页脚",
      "description": "门店信息在正文之后留32px，不用绝对定位覆盖茶饮条目。"
    }
  ],
  "fonts": [
    {
      "family": "Source Han Sans SC",
      "weight": 400,
      "role": "价格18px，规格与单位14px，口号24px，门店字段16px；按目标显示尺度验收。"
    },
    {
      "family": "Source Han Sans CN",
      "weight": 700,
      "role": "品名20px、分类标题26px、品牌英文16px；使用真实700字重字体。"
    },
    {
      "family": "Source Han Sans CN",
      "weight": 700,
      "role": "品牌近似，实际粗黑字款；非原字标"
    }
  ],
  "texture": "浅白底叠加低对比暖灰渐变与低透明度SVG细噪点，仅作为容器背景，不降低正文透明度。",
  "limits": [
    "八个资产槽须替换为已确认对应关系的独立产品素材；不得以整页参考、emoji或含相邻文字的裁片充当商品图。",
    "联系电话、地址及二维码无法可靠确认，未转录或生成虚假联系信息；页脚使用中性“门店信息”字段和非二维码占位框。",
    "品牌用可编辑文字与通用豆形装饰近似，不是原logo复刻。",
    "参考小字较密，个别产品字形与规格需对高清原稿复核；无法确认的规格留空，不推断补填。",
    "图片内容按参考位置配置，右页展示杯型与手冲分类的对应关系沿用参考，不自行改换成常规手冲器具。",
    "示例用于内容试排，按目标载体重算宽度、列数与分页；试排后测量并锁定最终画布。锁定纸张放不下时调整分区或分页，不缩小整版，也不无限加长纸张。加载实际字体并替换素材后重新验收；手机端按单页重排，不将双页整体缩小。"
  ]
}
```

### CSS组合

```css
.menu-3{width:1640px;display:grid;grid-template-columns:800px 800px;gap:40px;margin:0;color:#171916;background:#fff;font-family:'Source Han Sans SC',sans-serif;font-weight:400;font-size:16px;line-height:1.5;font-synthesis:none;-webkit-font-smoothing:antialiased}
.menu-3 *{box-sizing:border-box}
.menu-3 .page{min-width:0;padding:32px;background-color:#fafaf8;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.78' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Cpath fill='%236e695d' opacity='.045' filter='url(%23n)' d='M0 0h140v140H0z'/%3E%3C/svg%3E"),linear-gradient(105deg,rgba(229,225,217,.13),rgba(255,255,255,.15) 55%,rgba(230,228,221,.1));}
.menu-3 .brand{display:flex;flex-direction:column;align-items:center;margin:0 0 32px}
.menu-3 .brand-main{display:flex;align-items:center;gap:12px;font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:42px;line-height:1.3}
.menu-3 .brand-en{font-size:16px;letter-spacing:4px;margin-top:8px}
.menu-3 .bean-mark{position:relative;display:inline-block;flex:none;width:22px;height:22px;transform:rotate(-24deg)}
.menu-3 .bean-mark:before,.menu-3 .bean-mark:after{content:'';position:absolute;width:12px;height:18px;border-radius:70% 45% 65% 40%;background:linear-gradient(100deg,#171916 43%,#fafaf8 46%,#fafaf8 51%,#171916 54%)}
.menu-3 .bean-mark:before{left:0;top:3px;transform:rotate(-30deg)}
.menu-3 .bean-mark:after{left:9px;top:0;transform:rotate(28deg)}
.menu-3 .section-title{display:flex;align-items:center;flex-wrap:wrap;gap:8px 12px;border-bottom:1px solid #92948e;margin:0 0 20px;padding-bottom:12px}
.menu-3 .section-title strong{font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:26px}
.menu-3 .section-title small{font-size:14px;overflow-wrap:anywhere}
.menu-3 .featured{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
.menu-3 .product{min-width:0;text-align:center;break-inside:avoid}
.menu-3 .product img{display:block;width:100%;height:160px;object-fit:contain;margin:0 auto 12px}
.menu-3 .product-name,.menu-3 .item{font-family:'Source Han Sans CN',sans-serif;font-weight:700;font-size:20px;line-height:1.5;overflow-wrap:anywhere;min-width:0}
.menu-3 .product-meta,.menu-3 .unit,.menu-3 .spec{font-size:14px}
.menu-3 .product-meta{margin-top:4px}
.menu-3 .product-price,.menu-3 .price{font-size:18px;font-variant-numeric:tabular-nums;white-space:nowrap}
.menu-3 .recommend{display:inline-block;width:14px;height:12px;position:relative;margin-right:6px;vertical-align:0}
.menu-3 .recommend:before{content:'';position:absolute;left:4px;top:4px;width:9px;height:7px;border-radius:1px;background:#151714;box-shadow:-4px 0 0 -1px #151714}
.menu-3 .recommend:after{content:'';position:absolute;left:6px;top:0;width:3px;height:7px;background:#151714;transform:rotate(14deg);border-radius:1px}
.menu-3 .split-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}
.menu-3 .espresso-list,.menu-3 .origin-featured{margin-top:24px}
.menu-3 .list{min-width:0}
.menu-3 .row{display:grid;grid-template-columns:minmax(0,1fr) 44px 134px;align-items:baseline;column-gap:8px;min-height:48px;padding:8px 0;break-inside:avoid}
.menu-3 .row.two{grid-template-columns:minmax(0,1fr) 100px}
.menu-3 .spec{text-align:center;white-space:nowrap}
.menu-3 .price{text-align:right}
.menu-3 .plain-indent{padding-left:20px}
.menu-3 .flavors,.menu-3 .tea{margin-top:32px}
.menu-3 .right-header{text-align:right;margin-bottom:32px}
.menu-3 .slogan{font-size:24px;letter-spacing:.7px}
.menu-3 .signature{display:block;width:72px;height:22px;margin:8px 4px 0 auto;position:relative;transform:rotate(-10deg)}
.menu-3 .signature:before,.menu-3 .signature:after{content:'';position:absolute;border-bottom:1px solid #8c8c84;border-radius:50%;width:44px;height:15px;left:0;top:0;transform:rotate(-10deg)}
.menu-3 .signature:after{left:30px;top:6px;width:38px;transform:rotate(-15deg)}
.menu-3 .store{margin-top:32px;display:grid;grid-template-columns:64px minmax(0,1fr);gap:24px;align-items:center}
.menu-3 .store-label{font-size:16px;line-height:1.5}
.menu-3 .store-placeholder{width:64px;height:64px;border:1px solid #c4c5be;display:grid;place-items:center;font-size:14px;line-height:1.5;text-align:center;color:#51534c;background:rgba(255,255,255,.35)}
.menu-3 .store-rule{height:1px;background:#d7d8d0;margin-top:12px}
```

```html
<main class="menu-3" aria-label="双页咖啡茶饮菜单"><article class="page page-left" aria-label="意式咖啡与风味拿铁"><header class="brand"><div class="brand-main"><span class="bean-mark" aria-hidden="true"></span><span>稿定咖啡</span></div><div class="brand-en">GAODING COFFEE</div></header><section class="espresso"><h2 class="section-title"><span class="bean-mark" aria-hidden="true"></span><strong>意式咖啡经典系列</strong><small>YISHIKAFEIJINGDIANXILIE</small></h2><div class="featured"><div class="product"><img data-asset-slot="espresso_latte" src="{{espresso_latte}}" alt="拿铁"><div class="product-name"><span class="recommend" aria-label="推荐"></span>拿铁</div><div class="product-meta">热/冷</div><div class="product-price">¥22 / ¥24</div></div><div class="product"><img data-asset-slot="espresso_cappuccino" src="{{espresso_cappuccino}}" alt="卡布奇诺"><div class="product-name">卡布奇诺</div><div class="product-meta">热/冷</div><div class="product-price">¥20 / ¥22<span class="unit">/杯</span></div></div><div class="product"><img data-asset-slot="espresso_americano" src="{{espresso_americano}}" alt="美式咖啡"><div class="product-name">美式咖啡</div><div class="product-meta">热/冷</div><div class="product-price">¥18 / ¥18<span class="unit">/杯</span></div></div><div class="product"><img data-asset-slot="espresso_caramel_macchiato" src="{{espresso_caramel_macchiato}}" alt="焦糖玛奇朵"><div class="product-name">焦糖玛奇朵</div><div class="product-meta">热/冷</div><div class="product-price">¥23 / ¥25<span class="unit">/杯</span></div></div></div><div class="split-list espresso-list"><div class="list"><div class="row plain-indent"><span class="item">摩卡</span><span class="spec">热/冷</span><span class="price">¥25 / ¥27<span class="unit">/杯</span></span></div><div class="row plain-indent"><span class="item">澳瑞白</span><span class="spec">热/冷</span><span class="price">¥24 / ¥26<span class="unit">/杯</span></span></div><div class="row plain-indent"><span class="item">康宝蓝</span><span class="spec"></span><span class="price">¥20<span class="unit">/杯</span></span></div></div><div class="list"><div class="row"><span class="item">Dirty Coffee</span><span class="spec">冷</span><span class="price">¥22<span class="unit">/杯</span></span></div><div class="row"><span class="item">焦化奶咖啡</span><span class="spec"></span><span class="price">¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item">爱尔兰咖啡</span><span class="spec"></span><span class="price">¥28<span class="unit">/杯</span></span></div></div></div></section><section class="flavors"><h2 class="section-title"><span class="bean-mark" aria-hidden="true"></span><strong>风味拿铁创意系列</strong><small>FENGWEINATIECHUANGYIXILIE</small></h2><div class="split-list"><div class="list"><div class="row"><span class="item"><span class="recommend" aria-label="推荐"></span>榛果拿铁</span><span class="spec">热/冷</span><span class="price">¥24 / ¥26<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">香草拿铁</span><span class="spec">热/冷</span><span class="price">¥23 / ¥25<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">抹茶拿铁</span><span class="spec">热/冷</span><span class="price">¥22 / ¥24<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">红茶拿铁</span><span class="spec">热/冷</span><span class="price">¥21 / ¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item"><span class="recommend" aria-label="推荐"></span>桂花拿铁</span><span class="spec">热/冷</span><span class="price">¥24 / ¥26<span class="unit">/杯</span></span></div></div><div class="list"><div class="row"><span class="item">椰香拿铁</span><span class="spec">热/冷</span><span class="price">¥24 / ¥26<span class="unit">/杯</span></span></div><div class="row"><span class="item">樱桃拿铁</span><span class="spec">热/冷</span><span class="price">¥23 / ¥25<span class="unit">/杯</span></span></div><div class="row"><span class="item">巧克力橙拿铁</span><span class="spec">热/冷</span><span class="price">¥22 / ¥24<span class="unit">/杯</span></span></div><div class="row"><span class="item">玫瑰拿铁</span><span class="spec">热/冷</span><span class="price">¥21 / ¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item">黑芝麻拿铁</span><span class="spec">热/冷</span><span class="price">¥24 / ¥26<span class="unit">/杯</span></span></div></div></div></section></article><article class="page page-right" aria-label="手冲单品与现冲茶饮"><header class="right-header"><div class="slogan">@用心冲每一杯咖啡</div><span class="signature" aria-hidden="true"></span></header><section class="single-origin"><h2 class="section-title"><span class="bean-mark" aria-hidden="true"></span><strong>手冲单品咖啡精选</strong><small>SHOUCHONGDANPINKAFEI</small></h2><div class="split-list origin-list"><div class="list"><div class="row two"><span class="item"><span class="recommend" aria-label="推荐"></span>耶加雪菲</span><span class="price">¥30<span class="unit">/杯</span></span></div><div class="row two plain-indent"><span class="item">哥伦比亚慧兰</span><span class="price">¥32<span class="unit">/杯</span></span></div><div class="row two plain-indent"><span class="item">巴西山多士</span><span class="price">¥28<span class="unit">/杯</span></span></div></div><div class="list"><div class="row two"><span class="item">曼特宁</span><span class="price">¥30<span class="unit">/杯</span></span></div><div class="row two"><span class="item">危地马拉安提瓜</span><span class="price">¥32<span class="unit">/杯</span></span></div><div class="row two"><span class="item">肯尼亚 AA</span><span class="price">¥30<span class="unit">/杯</span></span></div></div></div><div class="featured origin-featured"><div class="product"><img data-asset-slot="special_yunnan_latte" src="{{special_yunnan_latte}}" alt="云南小粒咖啡"><div class="product-name">云南小粒咖啡</div><div class="product-price">¥28<span class="unit">/杯</span></div></div><div class="product"><img data-asset-slot="special_panama_geisha" src="{{special_panama_geisha}}" alt="巴拿马瑰夏"><div class="product-name">巴拿马瑰夏</div><div class="product-price">¥38<span class="unit">/杯</span></div></div><div class="product"><img data-asset-slot="special_iced_berry_drink" src="{{special_iced_berry_drink}}" alt="洪都拉斯雪莉桶发酵"><div class="product-name">洪都拉斯雪莉桶发酵</div><div class="product-price">¥35<span class="unit">/杯</span></div></div><div class="product"><img data-asset-slot="special_ethiopia_flower_drink" src="{{special_ethiopia_flower_drink}}" alt="埃塞俄比亚花魁"><div class="product-name">埃塞俄比亚花魁</div><div class="product-price">¥33<span class="unit">/杯</span></div></div></div></section><section class="tea"><h2 class="section-title"><span class="bean-mark" aria-hidden="true"></span><strong>现冲茶饮</strong><small>XIANCHONGCHAYIN</small></h2><div class="split-list"><div class="list"><div class="row"><span class="item"><span class="recommend" aria-label="推荐"></span>英式红茶</span><span class="spec">热/冷</span><span class="price">¥20<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">玫瑰花茶</span><span class="spec">热/冷</span><span class="price">¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">铁观音</span><span class="spec">热</span><span class="price">¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">小青柑</span><span class="spec">热</span><span class="price">¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item plain-indent">云南普洱</span><span class="spec">热</span><span class="price">¥23<span class="unit">/杯</span></span></div></div><div class="list"><div class="row"><span class="item">碧螺春</span><span class="spec">热</span><span class="price">¥25<span class="unit">/杯</span></span></div><div class="row"><span class="item">白茶</span><span class="spec">热</span><span class="price">¥23<span class="unit">/杯</span></span></div><div class="row"><span class="item">正山小种</span><span class="spec">热</span><span class="price">¥25<span class="unit">/杯</span></span></div><div class="row"><span class="item">老枞红茶</span><span class="spec">热</span><span class="price">¥23<span class="unit">/杯</span></span></div></div></div></section><footer class="store"><div class="store-placeholder">门店<br>信息</div><div class="store-label">门店信息<div class="store-rule"></div></div></footer></article></main>
```

### 使用与验证边界

参考文案与价格仅用于关系验证，生产必须绑定已确认菜单事实。图像槽必须替换成独立商品素材；预览引用的参考局部不进入生产。纸纹与文字分层，不降低正文透明度。固定价格列禁止换行，长品名增加行高，不覆盖相邻行；“--”为参考中不可选状态，不推断为零价格。双页各自保留安全区，中缝不是页面外边距的替代。图示尺寸是参考比例，不是印刷毫米；出血和装订量需由实际成品规格确定。字体先核实文件、逐字覆盖及许可，胡敬礼禁用，不默认得意黑。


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
