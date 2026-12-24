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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：粒度：组件或章节组合；适配产物：长图；适配产物：详情页单屏。组合不是完整长页；只在确需此组件的屏段使用。标签用于检索，不覆盖 Brief 已锁定的产物。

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

原案例素材包括猫、食材、流心奶酪、苔藓草地、菌体、透明液滴和立体光轨，不是跨主题使用清单。当前素材由 Brief 决定；仅借绿金配色、特写与信息关系时，不附带生成原案例对象。真实材质起伏、微距高光与复杂折射由摄影／渲染提供；CSS 渐变不替代这部分质感。需要弧形小字时复用 [路径排字](../layouts/layout-and-type.md)，不另存一套 SVG。

### 清透微距感官长图（清透果茶变体，同组合）

用途：需要微距、虚实对比与连续色场的感官叙事；果茶、水果为参考题材，换品类按视觉关系判断；交付为一整个连续长图。风格候选：自然质朴风／清雅自然；强调食材感官时可搭配感官生活风／滋养疗愈，不以粉色、绿色或水果名称单独决定风格。

布局采用 [微距叙事长图](../layouts/continuous-flow.md#layout.sensory-macro-longpage)。读取 food-sensory-templates.html 的 food-variant=3、food-layout=3、food-skin=3。仅一个main，以局部放大、虚实对比、连续色场与疏密变化组织长图。参考中的叶影、系列介绍、果肉、双材质、流体及原料静物是可替换槽位内容；没有双材质或流体需求时可改为其他有职责的细节或场景，并删改相应局部结构，不因缺少这些对象否定组合适配。需要局部对读时可用两列，不代表整页双栏。用户明确要求连续长图，旧参考并排展示方式不作为输出结构。

皮肤用 `--page / --ink / --on-photo / --font-family / --field-top / --field-middle / --field-bottom / --muted-ink` 分别控制底色、正文、图上文字、字体族和连续色场；全部可替换。绿色、石榴红只是主题实例，不进入纯布局。标题清晰无衬线，正文轻量；不复制原品牌、宣称或参考字体身份。

背景与素材：标题与主摄影共享场景背景，不加独立标题色块。局部材质及静物保留图窗，连续背景不等于全页只能一张图片。相邻场景先按实际边缘取色；`--hero-edge-mask`、`--flesh-edge-mask`未设置时均为none。仅在已确认无主体、无文字的留白边缘，按实际留白范围显式设置所需方向的淡出；换素材先取消旧值重新判断，不沿用演示百分比。禁止统一白蒙层擦除果肉，禁止用图注白色托底掩盖素材净空不足。图注优先正常流；局部叠字须匹配新素材净空。

素材槽位按视觉职责选择：虚实交叠的主场、局部出框的细节、具有节奏差异的局部对读、可连续展开的材质或场景、轻量收束。叶影、果肉、水珠、双材质和流体仅为参考表现，按商品与主题替换，不强制生成。摄影要求包含主体占比、裁切方向、清晰与虚焦区域和文字净空；不只写题材关键词。换主题全部使用无字新素材，原照片中的图注不可当作可编辑文本。

验证分两项：实现检查单画布、正常流、无溢出与真实槽位；视觉检查背景连续性、图窗与铺底区别、主体尺度、虚实、透明度和文字净空。结构正确不等于还原通过。石榴测试已修复主要接缝及蒙层问题，果影重量和流体细丝仍与原参考不同；不把这类差异写成CSS能力或宣称完整复刻。

完整销售页按Spec另补商品资料，不为凑章节编造功效。模板只分发参数与素材槽位，参考照片、石榴实例和测试记录保留在任务目录；最终按short行内HTML协议组装。


<a id="combination.industrial-silver-panel"></a>

## 银灰工业科技面板

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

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


<a id="combination.oriental-vermilion-scent"></a>

## 朱砂墨底东方香叙

**产物适用标签**：产物：详情页长图；适配产物：详情页单屏；适配产物：长图；粒度：长页组合。标签用于检索，不覆盖 Brief 已锁定的产物。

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


<a id="combination.playful-product-editorial"></a>

## 潮玩拟物产品长页

**产物适用标签**：产物：详情页长图；适配产物：详情页单屏；适配产物：长图；粒度：长页组合。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：产物：详情页长图；适配产物：详情页单屏；适配产物：长图；粒度：长页组合。标签用于检索，不覆盖 Brief 已锁定的产物。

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

**产物适用标签**：产物：详情页长图；适配产物：详情页单屏；适配产物：长图；粒度：长页组合。标签用于检索，不覆盖 Brief 已锁定的产物。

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


<a id="combination.camera-ui-explainer"></a>

## 相机界面与蓝白说明长页

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 天空蓝相机主场转浅灰信息底；白色窗是正文容器。 |
| 图片／装饰素材 | 雪山置取景框内、快门置下方；对比照片位于信息窗，状态角标独立。 |
| 文字归属与阅读顺序 | 中文衬线主句与黑体关键词混排；窗内先正文后对照，图注对应照片。 |
| 页面／容器／素材安全区 | 扣信息窗顶栏与内距；取景角线不穿字；状态标记不盖对比重点，渐隐不擦山体。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Songti SC 400；关键词 Source Han Sans 700 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Arial 400用于技术英文／数字 |

匹配依据与边界：混排按字组绑定，不能让根节点一种Arial回退吞掉衬线主句。


风格标签：二级：未来科技风 / 产品科技。

归属依据是相机取景框、快门控件、桌面信息窗与对比图共同构成产品技术说明，而不是单凭蓝色。首屏图像主导，下部转为清晰说明；与科研分子结构不同。

复用 [证据网格](../layouts/grid-and-alignment.md#layout.evidence-grid)、[图片渐隐](../surfaces/diffuse-light.md#surface.image-fade)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 白灰#f0f0ef约60%，天空蓝#079de2/#0064b8约30%，文字#222及局部蓝#468edf；绿黄仅标记关键词 |
| 文字 | 主标题可用中文衬线与黑体关键词混排；说明题24px/700，正文13px/1.7；不识别为某个精确字库 |
| 主视觉 | 雪山天空素材约首屏55%；取景角线为绝对定位装饰，快门置底；正文不能嵌进截图 |
| 卡片／纹理 | 白色信息窗在浅灰底，顶部三色窗点，圆角12px；页面本身不加颗粒 |
| 渐变 | 天空底#0265be→#16b2df；下缘白雾独立层 alpha0→1；不模糊标题 |
| 图文关系 | 窗内先短文后2×2对比图；状态标记放图角，说明为独立图注 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-camera {background:#efefee;color:#222;font-family:Arial,"PingFang SC",sans-serif;padding:0 18px 28px;}
.vl-camera__hero {position:relative;isolation:isolate;min-height:360px;padding:26px 18px 50px;margin:0 -18px 26px;background:linear-gradient(160deg,#0564b9,#13abe1);color:white;border-radius:0 0 28px 28px;overflow:hidden;}
.vl-camera__hero:after {content:"";position:absolute;inset:75% 0 0;background:linear-gradient(transparent,#efefee);z-index:-1;}
.vl-camera h2 {font-size:30px;line-height:1.2;font-weight:400;margin:0 0 24px;}.vl-camera h2 b{font-weight:800;}
.vl-camera__view {height:155px;border:1px solid #a8e7ee;border-radius:18px;display:grid;place-items:center;object-fit:cover;width:100%;}
.vl-camera__shutter {width:44px;height:44px;border:6px solid #d4f4fa;border-radius:50%;margin:18px auto;background:#fff8;}
.vl-camera__window {background:#fff;border-radius:12px;overflow:hidden;margin:20px 0;padding:0 14px 16px;font-size:13px;line-height:1.7;}
.vl-camera__bar {background:#e2e3e3;height:22px;margin:0 -14px 12px;padding-left:12px;letter-spacing:3px;color:#4195d3;}
.vl-camera__compare {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;}.vl-camera__compare>*{min-height:82px;background:#e3edf1;border-radius:6px;padding:8px;}
.vl-camera h3 {font-size:23px;color:#468edf;margin:26px 0 10px;}
```

```html
<article class="vl-camera"><header class="vl-camera__hero"><h2>图像技术<br><b>所见与所得</b></h2><div class="vl-camera__view" data-slot="hero">雪山天空素材</div><div class="vl-camera__shutter" aria-hidden="true"></div></header><h3>清晰呈现每个细节</h3><section class="vl-camera__window"><div class="vl-camera__bar" aria-hidden="true">●●●</div><p>先解释技术解决的问题，再呈现同条件的对比。</p><div class="vl-camera__compare"><div data-slot="before">对比图 A</div><div data-slot="after">对比图 B</div></div></section></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.ocean-orbit-campaign"></a>

## 海洋星球与地点卡活动

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 深海蓝转钴蓝，白胶囊与彩色地点板独立；星空颗粒仅局部。 |
| 图片／装饰素材 | 星球轨道占首屏下半，作者图卡横排，地点信息纵排。 |
| 文字归属与阅读顺序 | 顶部厚白字；地点、日期、地址按行对应，局部衬线关键词有独立角色。 |
| 页面／容器／素材安全区 | 轨道绕过标题，地点板扣圆角及标签；人物卡保护脸，静态版完整呈现必要地点。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 900 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 700；局部关键词 Songti SC 700 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Kodchasan 700短英文；日期沿正文500 |

匹配依据与边界：厚字比得意黑窄斜字更贴近；需要宋体关键词时算明确混排，不强制增加家族。


风格标签：二级：趣味创意风 / 趣味拟物。

星球、轨道与海洋被拟物成活动空间；明快地点卡形成信息节奏。与未来科技设备说明分开。

复用 [横向卡列](../layouts/grid-and-alignment.md#layout.card-rail)、[弥散光](../surfaces/diffuse-light.md#surface.diffuse-field)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 钴蓝#0759cc主底约65%，白/青#c8f7ff说明面；黄#e8fa56、紫#bba3f1、绿#4beaac作为地点分类 |
| 文字 | 主标题34px/900、紧行距1.05，白字轻光晕；章节标题蓝色28px，中文衬线关键词可局部穿插 |
| 图文 | 星球轨道素材占首屏下半，不能穿过主标题；作者图卡横向展示；地点卡纵向堆叠，每卡左地点右日期/地址 |
| 卡片 | 白胶囊边框与青色短标签，地点卡圆角18px；卡片颜色分类须同时带文字标签 |
| 渐变／纹理 | 顶部深海蓝→钴蓝；星球光圈来自素材，标题阴影局部；细颗粒仅在星空/行星，不默认满页 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-ocean{background:linear-gradient(#032a58 0,#0759cc 330px);color:#fff;padding:24px 18px;font-family:Arial,"PingFang SC",sans-serif;}
.vl-ocean h2{font-size:34px;line-height:1.08;margin:0;text-shadow:0 0 7px #8ce8ff;font-weight:900;}
.vl-ocean__planet{min-height:175px;display:grid;place-items:center;color:#b2efff;object-fit:contain;width:100%;}
.vl-ocean__panel{background:#fff;color:#26a4d9;border:4px solid #a6edff;border-radius:25px;padding:16px;margin:18px 0;box-shadow:0 0 18px #19c7ff66;font-size:25px;font-weight:800;}
.vl-ocean__rail{display:flex;gap:10px;overflow:auto;padding:8px 0 22px;}.vl-ocean__rail>*{flex:0 0 44%;min-height:125px;background:#198fd2;border-radius:8px;padding:8px;font-size:12px;}
.vl-ocean__place{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:18px;background:#e8fa56;color:#141719;border-radius:18px;margin-top:6px;font-size:14px;}.vl-ocean__place:nth-of-type(2){background:#bba3f1;}.vl-ocean__place:nth-of-type(3){background:#4beaac;}.vl-ocean__place strong{font-size:22px;}
```

```html
<article class="vl-ocean"><h2>一起探索<br>海洋影像</h2><div class="vl-ocean__planet" data-slot="orbit">星球与轨道素材</div><section class="vl-ocean__panel">创作者与影像相遇</section><div class="vl-ocean__rail"><div data-slot="creator-photo">作者图卡 A</div><div data-slot="creator-photo">作者图卡 B</div></div><section><div class="vl-ocean__place"><strong>地点 A</strong><span>日期<br>活动地址</span></div><div class="vl-ocean__place"><strong>地点 B</strong><span>日期<br>活动地址</span></div><div class="vl-ocean__place"><strong>地点 C</strong><span>日期<br>活动地址</span></div></section></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.theatre-collage-guide"></a>

## 舞台剪贴与图解导览

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 浅灰编辑底，蓝帷幕仅开场上沿，黄色信息板是局部。 |
| 文字归属与阅读顺序 | 蓝色巨字居主场，黄色英文底条附属；导览步骤标题与路径线成组。 |
| 页面／容器／素材安全区 | 避开帷幕褶皱与人物头部；黄板扣内距；箭头沿截图之间净空走，不穿说明。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 900 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Arial 700用于黄色底条，步骤数字400 |

匹配依据与边界：蓝色粗黑是字形主体；涂鸦线属于装饰，不要求中文整体手写。


风格标签：二级：趣味创意风 / 清新轻艺术。

剧场帷幕、报纸舞台、手绘标题标记与截图导览组合成轻艺术活动页；纸纹只在舞台/衬纸，不全页继承。

复用 [导览流](../layouts/continuous-flow.md#layout.route-flow)、[照片衬纸](../shapes/notes-and-paper.md#shape.paper-mount)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 暖灰#dededb约55%、蓝#4088ed约20%、淡黄#fafb9f约20%，正文近黑 |
| 字体 | 主标题蓝色粗黑体42px，英文黄色底条16px；章节题24px/700，操作说明13px |
| 首屏 | 帷幕压顶部，报纸质感舞台做背景，人物剪影贴舞台底部；标题独立前景 |
| 卡片与渐变 | 浅黄圆角卡薄橄榄边；背景基本纯色，舞台边缘按真实场景或载体轮廓收束，不默认叠灰白渐隐；蓝色手绘线为局部装饰 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-theatre{background:#dededb;color:#222;font-family:Arial,"PingFang SC",sans-serif;padding:20px 16px;}
.vl-theatre__stage{min-height:300px;position:relative;padding:50px 14px 20px;background:#eaeae7;isolation:isolate;}
.vl-theatre__curtain{position:absolute;inset:0 0 auto;height:60px;background:#244879;color:white;display:grid;place-items:center;z-index:-1;}
.vl-theatre h2{font-size:42px;line-height:1.08;color:#4088ed;margin:0;}.vl-theatre mark{background:#fafb9f;color:#3279d3;font-size:16px;}
.vl-theatre__audience{min-height:80px;display:grid;place-items:center;margin-top:30px;background:linear-gradient(transparent,#dededb);}
.vl-theatre h3{text-align:center;color:#4088ed;font-size:25px;}
.vl-theatre__card{border:1px solid #c5c761;border-radius:10px;padding:14px;background:#fafb9f;margin:12px 0;font-size:13px;line-height:1.6;}
.vl-theatre__shots{display:grid;grid-template-columns:1fr 24px 1fr;align-items:center;gap:4px;}.vl-theatre__shots div{min-height:92px;background:#fff;border:1px solid #76a4cb;border-radius:8px;padding:6px;}.vl-theatre__shots span{color:#4088ed;text-align:center;font-size:22px;}
```

```html
<article class="vl-theatre"><header class="vl-theatre__stage"><div class="vl-theatre__curtain" data-slot="curtain">帷幕素材</div><h2>好戏<br>就在这里</h2><mark>Theater Guide</mark><div class="vl-theatre__audience" data-slot="stage-audience">报纸舞台与观众素材</div></header><h3>看懂参与步骤</h3><section class="vl-theatre__card"><b>路径一 · 找到入口</b><p>先说明动作，再展示操作前后的界面。</p><div class="vl-theatre__shots"><div data-slot="screenshot-before">入口截图</div><span aria-hidden="true">→</span><div data-slot="screenshot-after">结果截图</div></div></section></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.clay-craft-office"></a>

## 手作事务所与活页说明卡

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 奶油连底、天空首屏、浅黄活页，绿地弧线是场景边界。 |
| 图片／装饰素材 | 黏土工具商店为首屏素材，铅笔／手作角色只在卡边穿插。 |
| 文字归属与阅读顺序 | 吊牌大题→场景→居中邀请文；活页正文清晰分组，动作在自己的纸面区。 |
| 页面／容器／素材安全区 | 吊牌避绳孔，活页扣线圈；道具可出纸边不可盖规则，页尾按钮保留完整。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 900 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 700 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Kodchasan 700／500，短英文约中文视觉高度1/3 |

匹配依据与边界：本地普惠体是较温和厚字替代，未精确覆盖参考圆润定制字；不以700加描边伪装黏土字。


风格标签：二级：趣味创意风 / 趣味拟物。

玩具化工具与手作场景组成首屏，纸本活页承担长文；体积感属于素材，卡片布局可复用。

复用 [轻纸纹](../surfaces/paper-and-print.md#surface.light-paper)、[活页／纸卡](../shapes/notes-and-paper.md#shape.paper-mount)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 奶油#faf6e7、浅黄#f4dfa0为底；草绿#88ba78、天空#d7edf2；棕#795c3c文字 |
| 字体 | 短粗圆标题30px/900；说明18px/700；正文13px/1.7；中英比例约3:1 |
| 图文关系 | 首屏吊牌标题→工具商店场景→草地弧底；说明卡文字居中，道具只越出卡片外缘 |
| 卡片 | 浅黄活页卡，左边孔/线圈，胶带色条；纸卡不能伪装成厚玻璃 |
| 纹理/渐变 | 纸底少量纤维可选；角色黏土质感保留图像；下部渐变仅小范围奶黄→纸白 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-craft{background:#faf6e7;color:#795c3c;font-family:Arial,"PingFang SC",sans-serif;padding:20px;}
.vl-craft__sign{border-radius:18px;background:#f4dfa0;text-align:center;padding:14px;font-size:30px;font-weight:900;box-shadow:0 3px 0 #d6bd80;}
.vl-craft__scene{min-height:210px;background:linear-gradient(#d7edf2 0 75%,#88ba78 75%);display:grid;place-items:center;margin:0 -20px 22px;width:calc(100% + 40px);object-fit:contain;}
.vl-craft__note{position:relative;border-radius:12px 22px 14px 12px;background:#f5e3a8;padding:24px 20px 24px 30px;font-size:13px;line-height:1.8;}
.vl-craft__note:before{content:"";position:absolute;left:8px;top:15px;bottom:15px;width:8px;background:radial-gradient(circle,#b08a59 3px,transparent 3.5px) 0 0/8px 24px;}
.vl-craft h3{background:#88ba78;color:#fff;padding:6px 12px;display:table;font-size:20px;transform:rotate(-2deg);margin:0 0 12px;}
.vl-craft__cta{display:table;margin:18px auto 0;border:0;border-radius:24px;padding:10px 22px;background:#efac77;color:#69492f;font-size:16px;}
```

```html
<article class="vl-craft"><header class="vl-craft__sign">手作事务所</header><div class="vl-craft__scene" data-slot="clay-workshop">工具与手作商店素材</div><section class="vl-craft__note"><h3>欢迎创作</h3><p>用清楚的短段落介绍活动。道具可以靠近纸边，但不覆盖说明文字。</p><p>参与条件和时间单独列出，保持阅读顺序。</p><button class="vl-craft__cta">查看参与方式</button></section></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.clay-parenting-collage"></a>

## 育儿玩具与照片拼贴活动

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 蓝色章带与白格底相接，网格归背景，照片内不加网格。 |
| 图片／装饰素材 | 大角色首屏，白边亲子照片成组，玩具出现在边角；不是所有段落都需卡壳。 |
| 文字归属与阅读顺序 | 蓝绿主标题及章节题，照片配邻近短图注，奖励区为独立文字层级。 |
| 页面／容器／素材安全区 | 照片白边内扣裁切安全区；人物脸／手与玩具保护；长图注改开放图文流，不能硬塞两列。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 900 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 700 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Kodchasan 700用于玩具感英文，日期500 |

匹配依据与边界：厚实端正字作可编辑近似；真正鼓胀圆体尚有差异，不给正文套字面浮雕。


风格标签：二级：趣味创意风 / 趣味拟物。

与手作事务所共享玩具素材语言，但白格底照片拼贴和蓝色章节分隔不同，独立保存组合。

复用 [拼贴布局](../layouts/overlap-and-collage.md#layout.collage)、[照片衬纸](../shapes/notes-and-paper.md#shape.paper-mount)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 蓝#4c91ff、白#fafbf8、绿#5dc479、奶黄#f7e0aa；约蓝白各40% |
| 文字 | 主标题蓝绿交替，圆体34px/900；章节蓝绿26px；正文蓝灰13px，避免多种装饰字体混排 |
| 图文关系 | 大角色首屏约40%；照片按实际比较关系与阅读尺寸排列；原例两列仅适合短图注，长说明用开放图文流；玩具只占边缘空白，奖励以文字层级归组 |
| 卡片 | 白底细浅灰网格28px，照片白边6px；确需照片载体时可用圆角16px与蓝边，默认无外投影；白格纹不要求额外卡片 |
| 渐变与质感 | 头尾明蓝线性渐变；角色材质为3D素材，不对照片加浮雕；网格只在白底 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-parenting{background:#fafbf8;color:#50728e;font-family:Arial,"PingFang SC",sans-serif;}
.vl-parenting__hero{padding:24px 20px;background:linear-gradient(#c6e3ff,#4c91ff);border-radius:0 0 45% 5%;}
.vl-parenting h2{font-size:34px;font-weight:900;line-height:1.12;margin:0;color:#428bdf;}.vl-parenting h2 em{font-style:normal;color:#5dc479;}
.vl-parenting__figure{min-height:210px;display:grid;place-items:center;object-fit:contain;width:100%;}
.vl-parenting__body{padding:24px 20px;background-image:linear-gradient(#dfe5e455 1px,transparent 1px),linear-gradient(90deg,#dfe5e455 1px,transparent 1px);background-size:28px 28px;}
.vl-parenting h3{font-size:26px;color:#4c91ff;text-align:center;}.vl-parenting__photos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;align-items:start;}
.vl-parenting__photos figure{margin:0;background:white;padding:6px;border-radius:9px;box-shadow:none;transform:rotate(-3deg);}.vl-parenting__photos figure:nth-child(even){transform:rotate(3deg);margin-top:18px;}.vl-parenting__photos [data-slot]{min-height:115px;background:#dfeaf0;display:grid;place-items:center;}.vl-parenting figcaption{font-size:12px;padding:8px 0;}
.vl-parenting__reward{margin-top:26px;padding:20px;background:#fff;border:3px solid #c6e3ff;border-radius:20px;font-size:14px;line-height:1.7;}
```

```html
<article class="vl-parenting"><header class="vl-parenting__hero"><h2>成长<em>好时光</em></h2><div class="vl-parenting__figure" data-slot="clay-family">育儿玩具人物素材</div></header><section class="vl-parenting__body"><h3>记录日常</h3><div class="vl-parenting__photos"><figure><div data-slot="photo-one">照片 A</div><figcaption>照片下的简短说明</figcaption></figure><figure><div data-slot="photo-two">照片 B</div><figcaption>独立图注避免覆盖主体</figcaption></figure></div><div class="vl-parenting__reward">活动奖励、参与条件与领取方式分段填写。</div></section></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.personified-fashion-stage"></a>

## 拟物时装舞台与身份标签

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 天空→舞台／跑道→白色标签区，草地属于局部素材条。 |
| 图片／装饰素材 | 拟人门、路锥、道具为一组透视场景；斜便签与身份小物件后续独立。 |
| 文字归属与阅读顺序 | 白色首题在天空净空；规则跟随便签平面；每个身份标签文字与物件缩图关联。 |
| 页面／容器／素材安全区 | 舞台字不盖核心道具；斜便签扣可用内面；图标让开身份名称与动作入口。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Alibaba PuHuiTi 2.0 700 |
| 章节／卖点题 | Alibaba PuHuiTi 2.0 600 |
| 正文／注释 | Alibaba PuHuiTi 2.0 400 |
| 英文／数字 | Baskerville 400 italic用于短时装副题；标签数字沿正文 |

匹配依据与边界：主场是清爽白色黑体，时装感英文只是辅助，不让它反向控制中文。


风格标签：二级：趣味创意风 / 趣味拟物。

拟人路锥、舞台门和草地候场区组成日常物件时装秀，下方身份标签采用规整可读的彩色网格。

复用 [拼贴](../layouts/overlap-and-collage.md#layout.collage)、[卡列](../layouts/grid-and-alignment.md#layout.card-rail)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 白与天空蓝#95d9f2为大底；红#e54738集中舞台；绿紫粉标签点缀，不全页堆叠高饱和 |
| 文字 | 首屏白色粗体32px；步骤标题蓝#238ab8/24px，粉色英文作为短注；正文13px |
| 主视觉 | 门/帷幕/路锥/跑道是一组透视素材；CSS文字只贴在独立安全区，不能逐字伪透视 |
| 图文关系 | 主场→倾斜规则便签→身份标签网格→内容卡；标签一块一身份并带物件缩图槽 |
| 卡片与纹理 | 横线纸作为局部笔记载体，默认无投影；约-3°倾斜仅用于已选拼贴关系，标签轮廓按内容，草地纹理仅素材 strip |
| 渐变 | 天空蓝→白；跑道阴影与舞台光由素材负责，白底标签区不发光 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-fashion{background:white;color:#1c1d1e;font-family:Arial,"PingFang SC",sans-serif;padding:0 18px 25px;}
.vl-fashion__hero{padding:25px 15px 0;margin:0 -18px;background:linear-gradient(#95d9f2,#ecf8f9);text-align:center;}.vl-fashion h2{font-size:32px;color:white;margin:0 0 16px;}
.vl-fashion__runway{min-height:250px;background:linear-gradient(100deg,#bfc1bf,#eeede9);display:grid;place-items:center;width:100%;object-fit:contain;}
.vl-fashion__note{margin:25px 8px;padding:22px 16px;font-size:14px;line-height:1.8;background:repeating-linear-gradient(#fff 0 25px,#dce2e2 25px 26px);box-shadow:none;transform:rotate(-3deg);}
.vl-fashion h3{font-size:24px;color:#238ab8;}.vl-fashion h3 small{color:#de87b1;font-size:16px;}
.vl-fashion__tags{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;}.vl-fashion__tags>div{padding:16px 12px;min-height:65px;border-radius:18px 4px;background:#dfdfb7;font-size:16px;font-weight:700;}.vl-fashion__tags>div:nth-child(2){background:#067f63;color:white;}.vl-fashion__tags>div:nth-child(3){background:#b6ddf1;color:#254567;}.vl-fashion__tags>div:nth-child(4){background:#f2bad2;}
```

```html
<article class="vl-fashion"><header class="vl-fashion__hero"><h2>生活时装秀</h2><div class="vl-fashion__runway" data-slot="runway">拟人物件与透视舞台素材</div></header><section class="vl-fashion__note">先介绍入场方式，再展示身份选择。<br>纸卡上的正文独立清晰。</section><h3>选择你的身份 <small>Step 01</small></h3><div class="vl-fashion__tags"><div>日常观察家</div><div>自然同行者</div><div>城市漫游者</div><div>色彩收藏家</div></div></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.pop-campaign-ranking"></a>

## 波普活动排行与人像矩阵

**产物适用标签**：产物：长图；适配产物：详情页单屏；粒度：长页组合。详情页单屏只借局部关系，不移植整条活动规则或长图流程。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 浅灰共同底，黄排行板与红边白规则板局部分组。 |
| 图片／装饰素材 | 首屏沿基底奖杯／拍板；人像卡三列，任务小物件在所属卡内。 |
| 文字归属与阅读顺序 | 蓝斜章节号与黑标题同行；左名次右奖励，姓名在头像下条，不遮脸。 |
| 页面／容器／素材安全区 | 名次列容纳Top 1／10／100完整语义；规则板扣红边；头像护脸，长姓名增高底条。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | JiangChengLvDongHei 700（首屏沿基底，许可待核） |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Arial 400 italic章节号；Top与数字Arial 400同组 |

匹配依据与边界：首屏手作展示字与正文黑体分开；得意黑不承担所有章节或排行标签。


风格标签：二级：波普撞色风 / 波普拼贴。

在现有红黄蓝拼贴基础上补充排行、章节号与人像矩阵的结构变体；不重复收录原奖杯拼贴首屏。

基底：[复古高饱和拼贴](#combination.retro-pop-collage)。首屏仍引用基底；本变体只规定新的信息区。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 沿用红黄蓝纸本配色；浅灰#f0f0ee底，黄#ffe72c排行板、红#ff294d外围、蓝#287fda标题号 |
| 文字 | 章节号蓝色斜体30px，章节题黑粗体22px；手写主标题来自真实字形，正文12–14px |
| 排行 | 左窄列名次右宽列说明；Top数字可装饰，但正文奖励数字必须来自brief |
| 人像 | 3列头像卡，红黄蓝循环；裁切优先人脸，姓名和标签置独立底条，不遮脸 |
| 纹理/渐变 | 原纸底可轻纹，新增列表以纯色为主；不要自动加霓虹/玻璃 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-pop-rank{padding:24px 18px;background:#f0f0ee;color:#171717;font-family:Arial,"PingFang SC",sans-serif;}
.vl-pop-rank__tabs{display:flex;gap:4px;margin:12px 0;}.vl-pop-rank__tabs span{flex:1;padding:10px 4px;text-align:center;background:#ddd;border-radius:9px 9px 0 0;font-size:12px;}.vl-pop-rank__tabs span:first-child{background:#ff294d;color:white;}.vl-pop-rank__rules{border:7px solid #ff294d;background:white;padding:14px;font-size:13px;line-height:1.7;box-shadow:5px 5px 0 #ffe72c;}.vl-pop-rank__tasks{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;background:#ffe72c;padding:12px;}.vl-pop-rank__tasks div{background:white;border-radius:8px;padding:15px 6px;font-size:12px;text-align:center;}
.vl-pop-rank h3{font-size:23px;line-height:1.2;display:flex;align-items:baseline;gap:8px;}.vl-pop-rank h3 i{font-size:32px;font-weight:400;color:#287fda;}
.vl-pop-rank__list{padding:14px;background:#ffe72c;transform:rotate(1deg);}.vl-pop-rank__row{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:12px;align-items:center;margin:8px 0;}.vl-pop-rank__row>b{color:#ff294d;font-size:24px;font-weight:500;white-space:nowrap;}.vl-pop-rank__row>p{background:white;border-radius:7px;padding:12px;margin:0;font-size:13px;}
.vl-pop-rank__people{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px;}.vl-pop-rank__people>figure{margin:0;padding:6px;border-radius:9px;background:#287fda;color:#fff;}.vl-pop-rank__people>figure:nth-child(3n+2){background:#ff294d;}.vl-pop-rank__people>figure:nth-child(3n){background:#ffe72c;color:#171717;}.vl-pop-rank__photo{aspect-ratio:3/4;object-fit:cover;width:100%;border-radius:6px;background:#fff8;display:grid;place-items:center;font-size:12px;}.vl-pop-rank figcaption{padding:7px 0;font-size:12px;}
```

```html
<section class="vl-pop-rank"><h3><i>02</i>参与方式</h3><div class="vl-pop-rank__tabs"><span>开始阶段</span><span>展示阶段</span><span>结果阶段</span></div><div class="vl-pop-rank__rules">活动要求与内容方向分段填写。页签仅示范静态视觉，交互逻辑需要业务实现。</div><h3><i>03</i>活动激励</h3><div class="vl-pop-rank__list"><div class="vl-pop-rank__row"><b>Top 1</b><p>对应名次的真实奖励说明</p></div><div class="vl-pop-rank__row"><b>Top 2</b><p>对应名次的真实奖励说明</p></div></div><h3><i>04</i>创作者展示</h3><div class="vl-pop-rank__people"><figure><div class="vl-pop-rank__photo" data-slot="portrait">人像素材</div><figcaption>创作者 A</figcaption></figure><figure><div class="vl-pop-rank__photo" data-slot="portrait">人像素材</div><figcaption>创作者 B</figcaption></figure><figure><div class="vl-pop-rank__photo" data-slot="portrait">人像素材</div><figcaption>创作者 C</figcaption></figure></div><h3><i>05</i>互动任务</h3><div class="vl-pop-rank__tasks"><div>任务一<br>素材槽</div><div>任务二<br>素材槽</div><div>任务三<br>素材槽</div></div></section>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。

补充规则阶段页签、红边白纸面板和三列任务卡。交互不是CSS提取的一部分，静态示例不可宣称报名或抽奖功能可用；首屏仍复用基底。


<a id="combination.clinical-cyan-evidence"></a>

## 净白青蓝功效说明

**产物适用标签**：产物：详情页长图；适配产物：详情页单屏；适配产物：长图；粒度：长页组合。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 净白整底，浅青局部过渡；证据面保持白／灰，无通用纸纹。 |
| 图片／装饰素材 | 首瓶中右，凝胶与泡沫在机理段；皮肤前后对照并列，底部产品承接结语。 |
| 文字归属与阅读顺序 | 左右错落短句、青色关键词与轻大数字；图注靠证据，比例／单位语义完整。 |
| 页面／容器／素材安全区 | 保护瓶标、检测图局部与对照条件；图框扣图注空间；泡沫mask不覆盖字。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 500 |
| 章节／卖点题 | Source Han Sans 500 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Source Han Sans 300用于大比例；小英文／单位400 |

匹配依据与边界：轻中等无衬线接近原图，不能用900展示黑或运动斜字统一替换。


风格标签：二级：理性信息风 / 数据图解。

以白底错位标题、成分比例、过程图解和对比证据构成理性说明，不因商品用途称作商务。

复用 [净白青蓝](../colors/calm-and-rational.md#palette.clinical-cyan)、[错位标题](../layouts/asymmetric-balance.md#layout.staggered-title)、[证据网格](../layouts/grid-and-alignment.md#layout.evidence-grid)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 复用净白青蓝，白#f6f7f5约80%，青#20bbc5约12%，黑#171717与浅灰注释 |
| 字体 | 中文无衬线主标题30px/500，关键词青色；大数字36px/300，正文12px/1.65；小英文10px/灰 |
| 文字布局 | 左右错位短句分段，单段最多两处关键词强调；数字和单位分开但不拆散语义 |
| 图文 | 瓶身首屏居中偏右，说明靠左；成分比率图横向对齐；前后证据图2列有独立图注 |
| 材质 | 卡片白/浅灰，无通用纸纹；泡沫凝胶油滴与皮肤质感在图像素材中 |
| 渐变 | 局部浅青→白，漂浮产品底白雾作图片mask，文字不受mask影响；不要复制图中疗效与检测值 |

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-clinical{padding:24px 20px;background:#f6f7f5;color:#171717;font-family:Arial,"PingFang SC",sans-serif;}
.vl-clinical h2{font-size:30px;font-weight:500;line-height:1.15;letter-spacing:-1px;margin:12px 0;}.vl-clinical em{font-style:normal;color:#20bbc5;}
.vl-clinical__hero{position:relative;min-height:300px;background:radial-gradient(ellipse at 70% 65%,#ceeceb,transparent 65%);}.vl-clinical__product{width:75%;min-height:195px;margin-left:25%;object-fit:contain;display:grid;place-items:center;color:#398e96;}
.vl-clinical__section{padding:24px 0;border-top:1px solid #e1e4e2;}.vl-clinical__section:nth-of-type(even) h2{text-align:right;}
.vl-clinical__ratio{display:grid;grid-template-columns:1fr 1fr;gap:14px;align-items:center;margin:18px 0;}.vl-clinical__ratio>div:first-child{height:75px;background:linear-gradient(135deg,#e1f1ee,#fff);border-radius:20px 6px;display:grid;place-items:center;}.vl-clinical__ratio strong{font-size:32px;font-weight:400;color:#20bbc5;}.vl-clinical p{font-size:12px;line-height:1.65;}
.vl-clinical__evidence{display:grid;grid-template-columns:1fr 1fr;gap:8px;}.vl-clinical__evidence figure{margin:0;background:white;}.vl-clinical__evidence [data-slot]{min-height:85px;background:#dde8e8;display:grid;place-items:center;font-size:12px;}.vl-clinical figcaption{padding:8px;font-size:12px;background:#171717;color:#fff;}
```

```html
<article class="vl-clinical"><header class="vl-clinical__hero"><h2>成分说明<br>从<em>清晰信息</em>开始</h2><div class="vl-clinical__product" data-slot="product">产品瓶身素材</div></header><section class="vl-clinical__section"><h2>配方结构<br><em>逐项解释</em></h2><div class="vl-clinical__ratio"><div data-slot="ingredient">成分图像</div><div><strong>比例</strong><p>填写经过核实的成分与单位。</p></div></div></section><section class="vl-clinical__section"><h2>对比条件<br><em>清楚标注</em></h2><div class="vl-clinical__evidence"><figure><div data-slot="evidence-before">证据图 A</div><figcaption>条件与时间</figcaption></figure><figure><div data-slot="evidence-after">证据图 B</div><figcaption>条件与时间</figcaption></figure></div></section></article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。


<a id="combination.black-orange-product-stage"></a>

## 黑橙光场与产品功能矩阵

**产物适用标签**：产物：详情页长图；适配产物：详情页单屏；适配产物：长图；粒度：长页组合。标签用于检索，不覆盖 Brief 已锁定的产物。

### 关系与字体复核

| 对象 | 本组合约定 |
|---|---|
| 背景／卡面 | 黑整底与低位橙色光场，黑灰功能卡另有轻微表面差。 |
| 图片／装饰素材 | 首屏为通栏完整场景，3/4产品偏中右是场景内部构图，不是独立右列图片。产品、地面、接触阴影和橙色光场保持同一坐标；卡内细节图与剖面铺到卡边，左剖面可跨行；网布质感属于素材。 |
| 文字归属与阅读顺序 | 标题、副题、价格和标识叠在首屏场景的真实留白区，文字边距只约束文字、不使场景内缩。功能题与完整说明在卡顶部，橙色参数分别对应续航和防护注释；不能删去单位、限定语和关键技术说明来简化样例。 |
| 页面／容器／素材安全区 | 扣功能卡内距；产品不得顶入标题，保护腔体及端口；光场不让正文对比消失。 |

字体按 [核验状态与绑定约定](#combination-font-binding) 使用，以下为最贴近的本地候选及已知差异：

| 角色 | 精确 family 与字重 |
|---|---|
| 主标题 | Source Han Sans 700 |
| 章节／卖点题 | Source Han Sans 700 |
| 正文／注释 | Source Han Sans 400 |
| 英文／数字 | Source Han Sans 500用于参数，400用于单位；拉丁沿同家族 |

匹配依据与边界：直立现代黑体贴近产品信息表达；不把橙色和科技题材自动映射到得意黑。


风格标签：二级：未来科技风 / 产品科技。

大幅真实产品渲染、受控橙色地平线光与规整功能矩阵共同表达产品科技；与银色工业面板不同。

复用 [主图聚焦](../layouts/hero-focus.md#layout.image-stage)、[证据网格](../layouts/grid-and-alignment.md#layout.evidence-grid)、[弥散光场](../surfaces/diffuse-light.md#surface.diffuse-field)。

| 对象 | 参数与图文规则 |
|---|---|
| 配色 | 近黑#050505/#151515约85%，橙#ff6500局部，标题#fff、正文#b7b7b7；不另建只换色的palette |
| 文字 | 主标题32px/700，功能题21px/700，说明13px/1.5；关键参数橙色36px，单位有独立基线 |
| 主场 | 通栏完整场景内的倾斜3/4产品置中右，左上为文字净空；场景不受文字padding影响，不拆成标题栏＋右侧矩形产品裁片。保留原场景比例、光向、地面与投影 |
| 矩阵 | 双列功能卡，左侧结构剖面可跨两行；卡内文字顶部、产品图底部，功能图不顶住正文 |
| 质感 | 网布/金属/腔体高光来自真实素材；卡片仅黑灰微渐变和1px边，不加统一噪点 |
| 光照渐变 | 首屏橙色低位椭圆光与细弧线分层；顶部保持黑；深色功能卡不重复大光晕 |


### 原图对照的关键约束

- 本参考首屏约为2160×1624的通栏场景（比例为本例观察值），图片铺满首屏；左右安全边距作用于标题、价格等文字层。只有参考明确为图文分栏时才拆列，不能由“产品偏右”推断两列。
- 下方卡片的文字有内边距，摄影可铺满卡宽并抵达底边；不能将二者套入同一padding。原例保留双列、左侧剖面跨行、右侧组合图／参数／连接信息的不同段高，不改成等高卡。
- 校对细节清单：主副题、价格及限定语、品牌／奖项标识、功能题及副说明、高低音单元说明、低音模式、调音标识、续航／防护各自图注和连接方式。仅在本次资料确实提供时沿用，不把参考参数当其他商品事实。
- 没有无字场景源时，内部测试可复用授权参考的摄影区域并明确保留的图内字；不能用整页截图代替组装，也不能把局部黑底遮挡原字后留下的矩形块当成融合完成。摄影边界、文字编辑边界分别记录。
- 验收除越界外，还要比较场景宽度／段高、产品视觉占比、文字安全区、功能图占卡比例与细节清单。任一核心场景关系丢失均判该段失败，不能以“几何无溢出”降为通过。

以下是可复制的结构骨架。标注“素材”的节点是图片槽，不是已经提取出的产品／人物；接入真实 img 时沿用同名 class，设置 width/height 与 object-fit，并提供准确 alt。尺寸以约375px阅读宽度为起点，扩画布应同时调整字级、间距和素材尺寸，不能只放大图片。示例文案均为中性占位。

```css
.vl-speaker{container-type:inline-size;background:#151515;color:white;font-family:"Source Han Sans",sans-serif;padding:0 0 20px;}
.vl-speaker__hero{position:relative;isolation:isolate;aspect-ratio:var(--vl-speaker-hero-ratio,2160/1624);padding:0;overflow:hidden;background:#030303;}
.vl-speaker__scene{position:absolute;inset:0;width:100%;height:100%;z-index:0;}
.vl-speaker__scene>img{display:block;width:100%;height:100%;object-fit:cover;object-position:center;}
.vl-speaker__hero-copy{position:absolute;left:6.1%;top:9%;right:12%;z-index:1;}
.vl-speaker__hero h2{font-size:8.5333cqw;font-weight:700;line-height:1.2;margin:0 0 1.5cqw;}
.vl-speaker p{font-size:3.4667cqw;font-weight:400;line-height:1.5;color:#b7b7b7;margin:0;}
.vl-speaker__price{position:relative;margin-top:1.5cqw;font-size:5cqw;font-weight:500;line-height:1.2;color:#ddb968;z-index:1;}
.vl-speaker__brand{position:absolute;right:4%;top:5%;width:8%;z-index:1;}
.vl-speaker__awards{position:absolute;left:8%;bottom:12%;max-width:22%;z-index:1;}
.vl-speaker__grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1.55cqw;margin:3.2cqw;}
.vl-speaker__card{background:linear-gradient(#030303,#111);border:1px solid #242424;border-radius:2cqw;padding:0;overflow:hidden;display:flex;flex-direction:column;min-width:0;}
.vl-speaker__copy{padding:3cqw 3cqw 2cqw;}
.vl-speaker h3{font-size:5.6cqw;font-weight:700;line-height:1.3;margin:0 0 1.5cqw;}
.vl-speaker__image{width:100%;margin-top:auto;aspect-ratio:var(--vl-speaker-image-ratio,1.5);}
.vl-speaker__image>img{display:block;width:100%;height:100%;object-fit:cover;}
.vl-speaker__card--tall{grid-row:span 3;}.vl-speaker__card--tall .vl-speaker__image{aspect-ratio:1.15;}
.vl-speaker__specs{display:grid;grid-template-columns:1fr 1fr;gap:1cqw;text-align:center;padding:3cqw 1cqw;}
.vl-speaker__spec{font-size:9.6cqw;font-weight:500;color:#ff7b28;display:block;}
.vl-speaker__connections{display:flex;justify-content:space-around;gap:1cqw;padding:2cqw 1cqw;color:#d58a43;font-size:1.8cqw;}
```

```html
<article class="vl-speaker">
  <header class="vl-speaker__hero">
    <div class="vl-speaker__scene" data-slot="full-bleed-hero-scene"><!-- 同比例的完整无字场景img：产品、光场、地面、投影共用同一资产；不是右侧产品裁片 --></div>
    <div class="vl-speaker__hero-copy"><h2>产品主标题</h2><p>准确副标题</p>
    <div class="vl-speaker__price" data-slot="verified-price">真实价格及限定语</div></div>
    <div class="vl-speaker__brand" data-slot="brand-mark"></div>
    <div class="vl-speaker__awards" data-slot="verified-awards"></div>
  </header>
  <section class="vl-speaker__grid">
    <div class="vl-speaker__card"><div class="vl-speaker__copy"><h3>外观设计</h3><p>完整功能说明</p></div><div class="vl-speaker__image" data-slot="detail"></div></div>
    <div class="vl-speaker__card"><div class="vl-speaker__copy"><h3>光效展示</h3><p>完整光效说明</p></div><div class="vl-speaker__image" data-slot="lighting"></div></div>
    <div class="vl-speaker__card vl-speaker__card--tall"><div class="vl-speaker__copy"><h3>音效与内部结构</h3><p>高低音单元、模式说明与调音标识按资料分别排版，不删成一句短注。</p></div><div class="vl-speaker__image" data-slot="cutaway"></div></div>
    <div class="vl-speaker__card"><div class="vl-speaker__copy"><h3>组合使用</h3><p>准确的组合与串联条件</p></div><div class="vl-speaker__image" data-slot="pair"></div></div>
    <div class="vl-speaker__card vl-speaker__specs"><div><span class="vl-speaker__spec">续航</span><p>真实数值及条件</p></div><div><span class="vl-speaker__spec">防护</span><p>真实等级及条件</p></div></div>
    <div class="vl-speaker__card vl-speaker__connections" data-slot="verified-connections">按实际接口逐项填充</div>
  </section>
</article>
```

正文不要继承装饰的 blur、opacity、mix-blend-mode。主视觉素材的轮廓、内部光照与纹理不由卡片CSS生成；素材未齐时必须显式记录缺项，不能把本骨架宣称为参考图完整复刻。

本骨架的首屏槽位必须绑定完整就绪场景，空槽不算渲染验证。图内已有品牌、奖项或文字时，先明确复用／拆分边界，避免在同一位置重复覆字。卡片图像比例及分区高度按本次实际资产和文案调整；上述跨行数对应本例右侧三组信息，不是所有产品的固定规则。


<a id="combination.mist-green-performance-longpage"></a>

## 雾绿性能跑鞋长页

风格标签：二级：未来科技风 / 产品科技。产物：详情页长图；粒度：完整长页。

采用[性能递进长页](../layouts/continuous-flow.md#layout.product-performance-longpage)的完整结构，读取依赖后追加本条 recipe 皮肤；只取布局时不加载该皮肤。

```json
{
  "components": [
    "layout.product-performance-longpage"
  ],
  "overrides": {
    "root": {
      "--vl-tint": "#dce4dc",
      "--vl-ink": "#111"
    },
    "skin": "读取本条登记的 recipe 样式；不将该层复制到布局原子"
  },
  "asset_mode": "integrated-caption + independent-image-slots"
}
```

风格依据：大尺度悬浮产品、外底／支撑细节与技术层级构成产品科技叙事；雾绿并非独立风格依据。

| 外观职责 | 本组合参数／实现 |
|---|---|
| 底色 | 雾灰绿#dce4dc；浅灰信息区#f1f1ef；白色规格区 |
| 深场／文字 | 深绿#243b31承载白字；浅场#111正文 |
| 点缀 | 荧光黄绿来自产品／技术标识素材，不另铺无关高亮色块 |
| 字体 | 编辑正文Arial/PingFang SC；独立H2 38px、轻量H2 44px、正文18–19px（658px画幅） |
| 特殊标题 | 原参考斜切／粗黑展示标题属于合成素材；未识别具体font face，不以系统黑体冒充 |
| 表面 | 山雾、飞石、网布与金属结构用真实／合成图；资料面板白底24px圆角 |
| 过渡 | mesh/weight的双轴渐变按相邻素材横向多点采样，保留大范围中间色；新素材重采样，不固守色标 |
| 尺码表 | 本组合四列、条带底、女士／男士分组；真实数据替换演示数据，行数随内容增长 |

默认皮肤完整存于模板 recipe 样式，既有根变量 `--vl-tint/ink` 只控制根角色，其余场景底、边缘色和表格必须按章节一起替换。图库内的 photo-bg 只在皮肤选择器，不混入布局节点。

材质图与轻量图之间的过渡先预留无主体／无字边缘，再采左右多个位置；若图片本身没有可用净空，扩展背景素材，不能用遮罩抹掉飞石、产品或标题。未把缺失的门店互动尾部补为该参考能力。

纯布局只保存页面顺序、图窗宽高关系、对齐和留白，字体／配色／表面在组合皮肤层。单独选布局时加载 layout 样式与 main 骨架，不加载 recipe 样式；另选配色、字体和素材。组合与布局共用该 main，不复制第二套排版。图片 width/height 是参考比例而非固定显示高度，所有正文正常流增高。

素材契约：`{{pageN_asset_XX}}` 为真实素材槽，逐图的 alt 和 data-asset-ratio 说明角色及比例。完整合成场景包含标题或引线时保留一体素材，禁止 HTML 重复叠字；若需换产品／改图内文案，应重新制作该场景或获得可分离源素材。图窗边界不等于允许任意裁切，换图先核对主体净空。摄影、飞石、山雾、织物、特殊标题字形均不由布局 CSS 生成，参考图和私人本地路径不进入库模板。

安全底线：禁止给正文模块设固定高度或隐藏溢出；新字体按实际 face 检查字宽、字级和行框。先增加文案区高度，再调整栏宽／图文方向；不靠缩字和裁切过关。以画布容器宽度而非浏览器宽度触发480px窄版重排：性能页资料/用途改单列、测量改图文行；摄影页APP改单列、渠道改双列、缩减门店与页尾内距。背景换色须同步素材边缘与所在章节，不能仅改根变量就宣称整图换色完成。420px 与658px是已测画幅；更窄或更长内容须再次试排。

验收边界：组合效果已验，限本参考可见范围及资产槽位关系；不代表全字可编辑或商业素材、字体、交互授权。微字使用近密度演示文案，正式商品数据需替换。

**short 组装约束：** 此处样式与模板用于读取结构。按实际固定画布选择布局分支，将变量、选择器与继承展开到真实元素行内 style，伪元素转为真实装饰节点；最终 HTML 不保留 style 节点、媒体／容器查询或响应式缩放脚本。658／420 仅为历史测试宽度，不锁定新作品尺寸。参考中含字影像不自动授权新任务烘焙章节文字：按 Brief 保留准确文字 DOM，仅获准图内文字随图使用且不重复覆字。


<a id="combination.cream-sport-editorial-longpage"></a>

## 奶油复古穿搭长页

风格标签：二级：杂志编辑风 / 时尚杂志。产物：详情页长图、长图、品牌专题；粒度：完整长页。

采用[摄影分章长页](../layouts/continuous-flow.md#layout.editorial-lookbook-longpage)的完整结构，读取依赖后追加本条 recipe 皮肤；只取布局时不加载该皮肤。

```json
{
  "components": [
    "layout.editorial-lookbook-longpage"
  ],
  "overrides": {
    "root": {
      "--vl-tint": "#eee8d4",
      "--vl-ink": "#292821"
    },
    "skin": "读取本条登记的 recipe 样式；不将该层复制到布局原子"
  },
  "asset_mode": "integrated-caption + independent-image-slots"
}
```

风格依据：三组服装摄影循环、非对称照片窗口、单品开放排版与刊物式留白形成时尚杂志分支；不是因为米黄色就归复古商业风或感官生活风。

| 外观职责 | 本组合参数／实现 |
|---|---|
| 连续底 | 奶油#eee8d4；墨色#292821 |
| 章节色 | 草绿／赭黄／酒红来自穿搭摄影；页面不额外堆叠色卡 |
| 门店／强调 | 棕灰#927c68、浅字#eee8d4；发布标题#a28a70 |
| 字体 | 正文系统无衬线/PingFang SC，22px/1.65；门店20px；页尾说明13px；按实际内容复测 |
| 展示标题 | 窄粗拉丁与中文大标题留在摄影主场资产，保持原图字形角色，不再覆盖HTML文字 |
| 图像边缘 | 7px轻圆角照片窗；主体保持完整；产品图在开放底，不增加投影卡片 |
| 地图／建筑 | 装饰地图和门店线描为独立净底素材；不重复编码复杂线稿 |
| 尾景 | 一张连续墙面至庭院的摄影背景，100%宽、自然比例；顶端120px过渡，背景不能用小块纹理无限拉伸 |

纯色面板不能替代全幅摄影主场。商品图和建筑图须干净；本次参考清理的多边形裁角、门店裁边、6px淡边不内置模板。新素材需渐隐时，先验证净空，再选既有图片渐隐机制。尾景明暗随真实资产调整；本次验证尾景由图片编辑补全，不代表恢复原隐藏像素。

三个完整摄影章节可复用 look-cycle 增减，配色须同步摄影后期、连续底与文字对比。电商入口只是示意结构，发布前绑定真实链接；生成静态图时按需求移除交互模块。

纯布局只保存页面顺序、图窗宽高关系、对齐和留白，字体／配色／表面在组合皮肤层。单独选布局时加载 layout 样式与 main 骨架，不加载 recipe 样式；另选配色、字体和素材。组合与布局共用该 main，不复制第二套排版。图片 width/height 是参考比例而非固定显示高度，所有正文正常流增高。

素材契约：`{{pageN_asset_XX}}` 为真实素材槽，逐图的 alt 和 data-asset-ratio 说明角色及比例。完整合成场景包含标题或引线时保留一体素材，禁止 HTML 重复叠字；若需换产品／改图内文案，应重新制作该场景或获得可分离源素材。图窗边界不等于允许任意裁切，换图先核对主体净空。摄影、飞石、山雾、织物、特殊标题字形均不由布局 CSS 生成，参考图和私人本地路径不进入库模板。

安全底线：禁止给正文模块设固定高度或隐藏溢出；新字体按实际 face 检查字宽、字级和行框。先增加文案区高度，再调整栏宽／图文方向；不靠缩字和裁切过关。以画布容器宽度而非浏览器宽度触发480px窄版重排：性能页资料/用途改单列、测量改图文行；摄影页APP改单列、渠道改双列、缩减门店与页尾内距。背景换色须同步素材边缘与所在章节，不能仅改根变量就宣称整图换色完成。420px 与658px是已测画幅；更窄或更长内容须再次试排。

验收边界：组合效果已验，限本参考可见范围及资产槽位关系；不代表全字可编辑或商业素材、字体、交互授权。微字使用近密度演示文案，正式商品数据需替换。

**short 组装约束：** 此处样式与模板用于读取结构。按实际固定画布选择布局分支，将变量、选择器与继承展开到真实元素行内 style，伪元素转为真实装饰节点；最终 HTML 不保留 style 节点、媒体／容器查询或响应式缩放脚本。658／420 仅为历史测试宽度，不锁定新作品尺寸。参考中含字影像不自动授权新任务烘焙章节文字：按 Brief 保留准确文字 DOM，仅获准图内文字随图使用且不重复覆字。


<a id="combination.warm-bakery-story-longpage"></a>

## 暖烘焙食品长页

风格标签：一级：感官生活风。场景标签：暖烘焙；不是新增一级或二级风格。范围：完整长页；曲奇是主版的参考题材；适配范围由编号递进、主辅图组与资料收束是否服务当前内容决定，不按商品类别限定。

[编号分章 · 图文递进](../layouts/continuous-flow.md#layout.numbered-media-longpage)

```json
{"dependencies":["layout.numbered-media-longpage"]}
```

主版采用模板 food-variant=1、food-layout=1、food-skin=1。参考内容依次为原料组成、制作过程、烘烤表现、食用场景、包装关系与产品资料，不是必须保留的六章。复用的是编号分章、影像与解释交替、主辅图组和资料收束关系；按新主题替换内容，必要时删减、重排或重复槽位并调整编号与节奏。不为凑模板编造事实；跨品类同样按上述视觉关系评估组合适配。

| 外观职责 | 可替换参数 |
|---|---|
| 主底／标题 | 奶油浅底 #fff3df；深棕 #702100 |
| 强调／卡片 | 焦糖 #b86024；近白 #fffdfa；低对比辅助棕 #b89981，微字需按成品复核 |
| 容器 | 媒体卡25–37px圆角、白底信息卡；不把食品原有光影重复施加为卡片投影 |
| 材质 | 裂纹、馅料、黄油反光、烤箱光及包装印刷由实际素材承担，不新增噪点或“食品纹理”CSS |

素材策略：Hero保留大产品与标题净空；原料图承担组成识别；手作图突出动作；双细节图只补充主图信息；烘烤图承担工艺氛围；两场景卡分别描述场景；包装三图需有各自内容，资料表使用真实字段。原料标签和包装标识属于必须保护区域，图片替换后重新检查。纯色标题底不能盖掉原图枝叶、产品与渐变接缝。

参考资产边界：主版Hero、原料引线照片、双原料图中的原图文字随照片保留，非独立可编辑文字；其余标题、编号、场景卡标题与参数为原生DOM。库只分发可替换槽位，不分发参考商品图、品牌文案或字体文件。新作品以Brief确定准确文字职责，禁止把整张长页作为一个图片槽交付。

### 烘焙沉浸摄影变体（同一组合，不另设CSS ID）

采用 food-variant=2、food-layout=2、food-skin=2。欧包参考中的悬浮陈列、卖点、切面、手掰、原料、托盘、包装与参数均为可替换内容。核心关系是大尺度影像主场、整体与局部的尺度推进、场景展开、连续摄影与疏朗留白；不要求同样章节、动作或产品对象。按内容调整槽位后仍须保留影像主导与景别节奏；不叠加主版编号和场景标题栏。

色彩为麦香橙 #e8a767、奶油 #faf2df、棕色 #65370f；标题采用相对轻的无衬线，照片承担主要重量。此变体的手掰、麦田、托盘、包装参考为含字连续场景，照片内标题不可单独编辑；新作品需要改文案时使用干净完整场景并原生排字，或获准编辑整体素材，不用不透明矩形盖字。

过渡按相邻素材真实安全边缘取色，保留波浪轮廓及无字图像背景；不能用统一白蒙版抹去商品或装饰。当前参考校准仍存在局部接缝与字体差异，非逐像素复刻。此变体已验证完整内容关系，不新增另一全页布局原子。

### 选型与安全

需要编号分章、多图解释与资料收束关系时选主版；需要影像主导、整体与局部的尺度变化及连续摄影时选沉浸变体。包装、切面或动作不是必填内容。换色同步主底、正文、强调与卡片；字体来自既有候选，不将配色变化另立风格。普通圆角、网格、编号、图片标注不重复新建原子。主版长标签换行增高；变体遇到照片内长文案必须重新安排素材净空，不视为自动安全。

最终按short固定画布行内HTML执行；模板仅供读取结构和皮肤，不能保留style节点或媒体查询作为交付。先确认字体与素材就绪，测高、收尾安全区和完整截图分别验收。外部商业宣称不作为模板默认事实。


<a id="combination.beverage-sensory-longpage"></a>
## 清透饮品摄影叙事长页

风格标签：二级：自然质朴风 / 清雅自然。以浅黄绿、留白、通透摄影、错位相框与纸卡组织饮品叙事，适用长图和详情页长图。结构通用可复用，但不将原有风格改为无风格通用模板。

**入库就绪＝结构与槽位契约就绪。** 本条目按槽位、内容说明、必要性与可替换性验收；不以生图或原图摄影还原为前提。参考摄影、真实素材及字体还原未验，使用时按业务填槽；不据此宣称最终视觉通过。

### 模板读取

```json
{"template":"beverage-sensory-longpage.html","selector":"main[data-recipe=\"beverage-sensory-longpage\"]","styleSelector":"style[data-recipe-css=\"beverage-sensory-longpage\"]"}
```

同时读取 main 与对应 style，保持附件 HTML 布局，不新增原子或未知依赖。宿主负责外部页面边距和底色，测量以 main 实际宽度为准。背景使用 `data-background-slot`，素材使用 `data-asset-slot`，不是另设 `data-slot`。渐变、纸卡、相框、徽章、分隔线均为 CSS，不计图片。

### 复用必选与可选

本段优先于下文的案例主题、章节名称和示例数量。采用首屏主场结构时，其背景必需；其余章节背景、相框、照片图窗及拼贴仅在保留对应图文模块时条件必需，纯装饰可选。允许跨主题替换、删章、增减或重排模块；这些均为合法的业务适配版，并同步重排/清空指涉、编号、图注、alt及专用占位，不留破图或无效空白。slice/cup/bottle/bag/rim是稳定接口名，分别承载薄透细节、第一产品场、第二产品场、包装或原料展示、近距离感官细节，不强制切片、杯、瓶、透明袋或杯沿；历史也不是必选业务内容。替换以同视觉职责及适配后文案为准，不限原案例对象，但保留清雅自然的风格及背景/独立素材边界。8＋4是默认模板登记槽数，不是所有任务必选素材数。以下尺寸、比例、焦点和净空参数均为适配起点，须按实际内容复核；模板同时提供逐槽构图标记与可选图片渐隐接口，默认不启用渐隐。

### 槽位契约：默认8 背景＋4 素材，共 12 槽

必要性与可替换性独立：必需表示采用对应核心结构时须提供承担该视觉职责的内容，不表示必须使用某一张图片；条件必需仅在保留对应图文模块时成立。所有槽均可替换为同视觉职责、同风格且与新业务一致的素材，不限定饮品、青果、原品牌或指定产品。替换时同步更新标题、配方或业务说明、图注、alt与叙事，不虚构品牌历史或效果宣称。

所有背景为不透明照片，`object-fit:cover`；相框、满宽照片和独立细节图窗采用不透明照片，历史接口的拼贴可用透明底或匹配场景底色的不透明底。四个独立素材槽均为`width:100%;height:auto;object-fit:contain`。若采用透明容器、冰块、液体或其他薄透对象，其通透感由素材提供，不由CSS伪造；对象通透与图片背景透明是不同属性。

表中“不提供时处理”是使用阶段规则，不在本条目中改写HTML。必需槽及条件成立的槽未填时，不输出破图或未解析占位地址；可用现有场景底色作明确标注的结构预览，但不算完成业务填槽，也不阻碍结构入库。删除对应章节或图文模块是合法业务适配，须清理关联文字、专用包装、空位和失效指涉；共享容器仍有内容时仅清理被删项。所得版本标为业务适配版，并同步重排/清空指涉。

|槽名|背景/素材类型|内容说明|必需/条件必需/可选|可替换及约束|不提供时处理|
|---|---|---|---|---|---|
|beverage-hero-bg|背景；不透明摄影|`.bs-hero` 通透摄影主场，承载业务主体及相关环境或材料；比例364/1074，焦点50% 50%，底色#d5dc7d|必需：采用首屏主场结构时|可换同视觉职责的跨主题首屏照片；上部标题及底部脚注净空，保留清雅自然的光色，不限定饮品或容器|待填并仅作结构预览；取消首屏结构时标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-slice-bg|背景；不透明摄影|`.bs-slice` 薄透细节与材料搭配场；比例364/665，焦点50% 72%，底色#e0e3ac|条件必需：保留该章节背景时|可换薄透材质、叶片、织物或其他同视觉职责的细节摄影，不要求切片；主体偏下，上方留标题与说明，透光由照片提供|待填并仅作结构预览；可删该章，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-cup-bg|背景；不透明摄影|`.bs-cup` 第一产品展示子场；比例364/614，焦点50% 60%，底色#e8eabd|条件必需：保留第一产品子场时|可换适配业务的产品、作品或材料陈列，不限定杯装；顶部说明和底部两端标注保持净空，图文须一致|待填并仅作结构预览；可删该子场，标为业务适配版，并同步重排/清空双场对照及其他指涉|
|beverage-bottle-bg|背景；不透明摄影|`.bs-bottle` 第二产品展示子场；比例364/602，焦点50% 45%，底色#e4e6b7|条件必需：保留第二产品子场时|可换适配业务的另一产品、作品或展示视角，不限定瓶装；顶部业务说明及底部文字留空，双场均保留时保持光色协调|待填并仅作结构预览；可删该子场，标为业务适配版，并同步重排/清空双场对照及其他指涉|
|beverage-bag-bg|背景；不透明摄影|`.bs-bag` 包装或原料展示场；比例364/670，焦点57% 55%，底色#ecedce|条件必需：保留该章节背景时|可换包装、材料组合或同视觉职责摄影，不要求袋装或透明包装；避让顶部配对标签及左上标题，若有透明质感须由照片提供|待填并仅作结构预览；可删该章，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-ingredient-bg|背景；不透明摄影|`.bs-ingredient` 深色材料或环境底场，承托上部浅色文案及保留时的下部独立细节图窗；比例364/650，焦点50% 50%，底色#5b7e27|条件必需：保留该章节背景时|可换同风格、同承托职责的材料或环境摄影；维持浅字对比，不把保留的独立图窗并入背景|待填，底色仅供结构预览；可删该章，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-rim-bg|背景；不透明近摄或微距摄影|`.bs-rim` 近距离感官细节背景，展示材质、纹理、光泽或其他感官线索；比例364/602，焦点50% 55%，底色#d8e0a7|条件必需：保留该章节背景时|可换同视觉职责的近摄或微距照片，不要求杯沿、冰块或液体；顶部标题、底部短句留空；真实光学细节不由CSS伪造，保留该模块时不改作独立小图窗|待填并仅作结构预览；可删该章，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-closing-bg|背景；不透明摄影|`.bs-closing` 自然环境收尾，四周露景承托信纸；比例364/590，焦点50% 55%，底色#42562a|条件必需：保留收尾背景模块时|可换同承托职责、同风格的环境摄影；保护中央信纸和底部状态条的可读性，不要求树干枝叶或固定树种|待填并仅作结构预览；可删该章，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-frame-photo|素材；不透明照片|`.bs-frame-story` 错位相框主图，名义比例180:370；业务主体偏左，右侧与文字卡交叠|条件必需：保留相框图文模块时|可换与业务一致的主体、材料或过程照片，不限定果实、茶叶；保留卡片叠压安全区，主体不能被关键文字卡遮没|待填；不得保留空相框冒充实图；可删该模块，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-botanical-photo|素材；不透明照片|`.bs-botanical` 满宽环境或材料照片，名义比例364:510；图注在图外|条件必需：保留满宽照片模块时|可换与新业务相关、同风格的环境或材料摄影，不限定饮品原料或植物；不叠正文，检查与前后章节的色调和接缝|待填；可删整幅照片及图注，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-ice-photo|素材；不透明独立矩形照片|`.bs-ingredient .bs-ice-window` 独立感官或材料细节图窗，名义比例284:402|条件必需：保留独立细节图窗时|可换同视觉职责的业务细节照片，不要求冰块、气泡或饮品；主体完整入窗，窗内不排文字，不并入beverage-ingredient-bg；真实光学细节来自摄影|待填；不得留空图窗或用CSS假造素材细节；可删图窗，标为业务适配版，并同步重排/清空指涉及专用占位|
|beverage-history-montage|素材；透明或不透明摄影拼贴|`.bs-history` 业务补充信息拼贴，可展示样品、来源、制作、观察或其他相关内容，名义比例272:270；正文在图外|条件必需：保留拼贴图文模块时|可换同信息组织职责的拼贴，不要求历史、研发或年表；允许透明拼贴，或匹配场景底色的不透明拼贴，检查边缘与对比，文字须与材料事实一致|待填；可删拼贴模块及空figure，标为业务适配版，并同步重排/清空图文指涉及专用占位|

### CSS关键参数

- 根 `.bs`：`width:364px;max-width:100%;margin:auto`，正文 `13px/1.8`，`overflow-wrap:anywhere`，全体 `box-sizing:border-box`。
- 变量：`--bs-hand:"Kaiti SC","STKaiti","KaiTi",serif`；`--bs-body:system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif`；`--bs-ink:#38592b`、`--bs-gold:#a17d27`、`--bs-paper:#e9e9bc`。
- 场景 `.bs-scene`：相对定位、`isolation:isolate`、纵向 flex、`aspect-ratio:var(--bs-ratio)`；背景绝对定位 `inset:0;z-index:-1;width:100%;height:100%`；场景底色允许由 `--bs-scene-paint` 覆盖。比例、焦点、底色逐槽见表；`--bs-focus` 回退 `50% 50%`，`--bs-base` 回退 `#e6e7b2`。`.bs-space{flex:1}` 保持原有上下文案关系。
- 常规 h1/h2/h3 为 `34/28/25px`，手写字体、字重400、行高1.35；小字通常12px。保留章节覆盖：介绍26px、相框标题31px、杯装26px、瓶装24px、袋装27px、原料章18px系统正文栈、微距29px、历史23px。
- 关键场景内边距依次为：首屏 `112px 24px 30px`、薄片 `32px 26px 24px`、杯装 `62px 22px 24px`、瓶装 `24px 24px 56px`、袋装 `54px 22px 24px`、原料 `58px 28px 38px`、微距 `54px 24px 22px`、收尾 `90px 24px 32px`。不以这些数值保证真实摄影净空。
- 错位段保留12列共享网格，相框占 `1/8`，文字卡占 `7/13`、同一行、`margin-top:86px;z-index:1`；相框内7列、图占 `1/7`。相框边框5px，标题旋转 `-3deg`，章节 header 内边距16px。
- 独立冰果窗 `margin-top:auto;margin-inline:12px`，不与背景合并。信纸内边距 `25px 22px 34px`；信纸 header 内边距12px、允许换行、底部间距65px；徽章旋转 `10deg`。

### 章节顺序与适配边界

默认示例顺序（主题对象可替换，章节可按业务增删重排）：通透首屏 → 留白介绍 → 错位相框与笔记 → 满宽植物照 → 薄片搭配 → 杯瓶双子场 → 透明原料袋 → 绿色底场与独立冰果窗 → 杯沿微距 → 历史拼贴 → 自然背景信纸收尾。共11个顶层 section，杯瓶属于同章的两个 scene；参考裁图重叠不新增章节。

8背景＋4素材是默认模板槽位登记，不要求每次业务全部启用。保留相框纸卡、独立细节图窗或收尾信纸模块时，分别保持其交叠、背景与素材分离及文字承托关系。可按业务替换文案、摄影、焦点及协调配色，也可增删重排章节或产品子场；不把摄影细节拆成新原子。适配后标为业务适配版，并同步重排/清空指涉、编号及专用占位；新增重复项沿用对应槽位职责并明确映射，不以默认登记数量限制业务。

`max-width:319px` 时相框与文字卡改为单列，相框宽82%，局部内边距收紧，首屏上内边距78px，信纸 header 底部间距38px；320px不触发该断点。保留附件现有规则，不额外添加断点。完整采用本配方时，正式 Hero 保留 `beverage-hero-bg` 的原有高度关系，不因长文自动增高；内容无法安全容纳时调整构图或说明尺寸冲突。其他非 Hero 场景可随内容增高并改变 cover 裁切，独立照片比例变化也可影响页面总高。不得通过隐藏溢出或强行缩字维持高度；使用时复核标题换行、叠压、主体安全、对比度、接缝与导出尺寸。

### 字体与使用验收

推荐 `font-curated-pool.json → combinations → combination.beverage-sensory-longpage`，为已有有效推荐方案，不代表已加载。附件实际使用上述楷体和系统字体栈；字体缺失会回退，不能据此认定参考字形已还原。不新增字体依赖，使用已具备的授权方案时复核字宽与换行。

附件中的占位和历史结构测试描述不等于本次真实素材验收。保留结构状态与视觉状态的区分；绑定素材时同步更新演示文案和状态说明。入库验收到结构与槽位契约为止，业务发布前再核实真实素材、配方事实、摄影净空与字体表现。

### 微距构图与过渡合同

#### 范围与景别
本规则可跨主题复用，不限定饮品、青果、冰块或杯瓶，可替换为承担相同视觉职责的对象；本组合默认保持11章、12场、8背景＋4素材。cup/bottle共章，ice属于ingredient内部图窗，不另计场。裁片重叠不是新增章节。未绑定时为结构就绪；真实图片绑定并复核后才判断视觉成立，不承诺已经还原。

主场以放大的局部与材质细节建立感官识别，不要求每图出现完整主体。保留微距版时，rim与ice均须呈现真实、可辨的材质微距细节，可使用同视觉职责的其他对象，不固定为冰杯，也不能以普通远景低清放大代替。slice为可替换的细节近摄，不承担唯一微距证明。杯瓶陈列、历史拼贴与林地不强制微距。允许按需删章；仍保留本组合微距识别时，至少留下一个实际微距场景。

属性表达素材职责，不是已验证结果。`conditional-alpha`只允许条件核验，不自动开启蒙版；hard保持明确边界。

#### 12槽构图表
以下宽×高均为主体在最终可见画面中的占比范围，属于设计目标，非原图实测；背景槽按cover后画面计算，素材槽按自身图窗计算。坐标原点左上。文字净空另须容纳真实排版包围盒及四周至少12px间距；表内比例不是可直接启用的渐隐范围。下列表格及调用片段中的果实、杯瓶、冰块、林地、配色与陈列文案仅作构图示例，不是必需题材；槽名仅为既有接口标识。换题材时沿用景别职责、裁切保护、文字净空和边缘核验机制，将具体对象及保护部位对应到实际主体；占比目标与安全区须按实际主体、裁切和排版重新复核，示例百分比不构成启用依据。

|槽名|景别；主体宽×高目标|主体／焦点区域|裁切允许|清晰与虚焦|文字净空|安全区与替换条件|
|---|---|---|---|---|---|---|
|beverage-hero-bg|近景优先；90–100%×55–75%|中下部巨幅容器局部、气泡与青果|可切容器上沿、侧壁，不必全产品|气泡、凝露和果皮清楚；远层可虚|顶部约35%，底部脚注另留空|只验上下无主体空场；切掉材质证据或文字拥挤则换图|
|beverage-frame-photo|近景优先；65–90%×65–90%|偏左两果，右侧让给叠卡|可切次要果缘，不切主果识别点|主果清晰，后果可浅虚|文字在图外卡片；避开右侧遮挡|相框内硬切；主果被卡片遮住则换左重构图|
|beverage-botanical-photo|近景优先；85–100%×85–100%|枝叶斜贯、果实与水珠分组|可切枝端、边缘次果|主果水珠清晰，边叶可虚|图内不加正文，图注在外|满幅图窗硬切；枝果关系不清则换图|
|beverage-slice-bg|近景优先；85–100%×42–58%|下部透光薄片、果肉边缘|可切薄片侧缘，保留厚薄与透光证据|薄片边缘清晰，远背景可虚|顶部约40–48%|仅验空白边缘；底部接触点不得淡出；冲突则换细节近摄|
|beverage-cup-bg|中景或环境；65–90%×42–60%|中下部杯组与台面|可切道具，不切主要杯口、杯底|主杯轮廓清晰，背景可虚|顶部约30%，底部规格行净空|上下纯空场才候选；杯体或台面接触点受损则换图|
|beverage-bottle-bg|中景或环境；65–90%×45–62%|中段主瓶、果实与器皿|可切次要器皿，不切瓶盖、瓶底和必要标签|主瓶清晰，后景可虚|顶部约20%，底部约22%|仅验上下空场；标签不可读或挡正文则换图|
|beverage-bag-bg|近景优先；80–100%×70–95%|右下斜向透明袋、杨桃与青果|可切袋口及侧缘，保留袋膜和果形|袋膜高光、果肉清晰；背景柔化|左上及左侧标题区低细节|斜袋接边默认硬切；文字落在果实上则换右重构图|
|beverage-ingredient-bg|近景优先；95–100%×90–100%|绿色果皮或切面纹理铺场|可裁纹理，勿伪造成独立透明层|可辨真实纹理，正文背后低反差|左上标题区；下部留给ice图窗|章边硬切；噪乱、抢图窗或遮字则换低干扰纹理|
|beverage-ice-photo|微距必需；85–100%×85–100%|冰中果实、气泡与折射界面居中|可切冰块外缘，不切主要折射证据|关键气泡、果皮与冰界面清晰；非焦面可虚|图内不叠字|矩形内边界硬切；无真实微距细节或低清放大则换图|
|beverage-rim-bg|微距必需；95–100%×60–78%|中下部杯沿弧线、碎冰和泡沫|可切杯身及左右边缘，不追求全杯|杯沿、冰晶清晰，液体深处可虚|顶部约20%，底部脚注低细节区|只验主体外空场，禁止消去冰尖；不够微距或标题冲突则换图|
|beverage-closing-bg|中景或环境；90–100%×90–100%|树干、枝叶环境包围信纸|可裁外围枝叶，保留树干支撑关系|环境纹理自然，可虚但不抹平|正文位于不透明信纸内|复杂林地硬切；纸外背景破碎或争抢视觉则换环境图|

#### 11个邻接接缝
以下为设计建议；参考裁片不能证明透明通道，不能称为测得Alpha。同色承接也可保留硬边，不必做渐隐。

|顺序|接缝规则|
|---|---|
|hero→intro|浅黄绿同色承接；默认硬切。hero底边确有安全空场才可选局部Alpha，果实接边时禁用。|
|intro→frame|章底浅色场承接，保留frame上边细线硬切；无图片Alpha职责。|
|frame→botanical|明确硬切进入满幅枝果；相框、卡片边界不淡化。|
|botanical→slice|保留图注及分隔硬切；浅色可协调，不擦除枝叶。|
|slice→cup|浅黄绿同色承接、默认硬切；slice底或cup顶安全空场可择一退场，避开薄片接触点。|
|cup→bottle|同色陈列承接、默认硬切；cup底或bottle顶经验证后可择一Alpha，不淡化容器。|
|bottle→bag|浅色同色承接、默认硬切；仅bottle底边空场可选Alpha，bag斜袋边保持。|
|bag→ingredient|浅色到深绿明确硬切，作为风味换场，不统一蒙白。|
|ingredient→rim|深绿到浅绿明确硬切；ice内部矩形始终硬切，不拿窗口代替章间渐隐。|
|rim→history|浅色同色承接、默认硬切；rim底边仅在无杯身、冰晶和图内字时可选Alpha。|
|history→closing|明确硬切进入林地；不以平均绿色拼接复杂树叶，不跨信纸淡出。|

#### 四层与执行顺序
1. 摄影自带光学：真实景深、折射、透射、散景、凝露留在原图内，不自动拆成多层素材，不用滤镜制造折射。
2. 章底CSS色场：只负责图片下方承接。`.bs-scene`支持`--bs-scene-paint`，未设置时仍使用原`--bs-base`，默认视觉不变。
3. 局部光场：只做独立的低对比亮区，不冒充摄影光学、不替代边缘Alpha；本合同不自动新增光场节点或原子。
4. 图片Alpha：复用[surface.image-fade](../surfaces/diffuse-light.md#surface.image-fade)，只作用显式带`vl-image-fade`的img。文字容器不加蒙版，正文保持opacity=1。

先绑定真实图，确定容器与object-position。背景cover缩放系数s=max(窗宽/图宽,窗高/图高)，再按定位求裁切偏移，将主体、图内字和接触点映射到可见坐标；contain图窗按实际显示尺寸核验，不能套用cover裁切值。随后分别取接缝上侧实际底缘色A、下侧实际顶缘色B，必要时用章底A→B色场承接；不得用统一白色或统一tint擦主体。复杂纹理无法连续时直接硬切。

仅当最终可见边缘中存在不含主体、材质证据、图内字及接触点的低细节安全空场，且下方有可衔接色场，才设置退场范围。检查窄屏、实际文字高度及上下邻章后启用；不能为套比例改变主角。已有轮廓mask时不覆盖原mask，本模板默认不启用第二种遮罩。

#### 显式调用与撤销
模板已加入原子原文CSS，仅增加`.bs`作用域，不改参数接口。12个默认图片均不加`vl-image-fade`，无mask生效；属性标记本身不触发样式。不新增槽、不自动生成图片。

以下是绑定真实图并核验后才可采用的调用片段，不是默认模板状态。色值仅演示A/B写法，须替换为双侧实际取色；80%→100%仅适用于已经验证的对应20%安全空场。

底边启用示例：仅当cup槽实际素材底部20%经复核不含主体、材质证据、接触点和图内文字时适用；cup不限定杯装对象。

```html
<section class="bs-scene bs-cup" style="--bs-scene-paint:linear-gradient(#e8eabd,#e4e6b7)">
  <img class="bs-bg vl-image-fade" data-shot="medium-environment" data-edge-policy="conditional-alpha" data-background-slot="beverage-cup-bg" src="{{beverage-cup-bg}}" alt="" style="--vl-fade-angle:180deg;--vl-fade-stops:#000 0%,#000 80%,rgb(0 0 0 / .65) 91%,transparent 100%">
  <h2>杯装陈列</h2>
</section>
```

顶边启用示例：仅适用于bottle素材顶部20%已确认为安全空场时；0deg使退场指向顶部。

```html
<section class="bs-scene bs-bottle" style="--bs-scene-paint:linear-gradient(#e8eabd,#e4e6b7)">
  <img class="bs-bg vl-image-fade" data-shot="medium-environment" data-edge-policy="conditional-alpha" data-background-slot="beverage-bottle-bg" src="{{beverage-bottle-bg}}" alt="" style="--vl-fade-angle:0deg;--vl-fade-stops:#000 0%,#000 80%,rgb(0 0 0 / .65) 91%,transparent 100%">
  <h3>瓶装陈列</h3>
</section>
```

上述两例是同一接缝的备选，不默认叠加。调用时保留正式模板其余正文与布局。删除图片的`vl-image-fade`即可恢复未蒙版整图；同时移除自定义`--bs-scene-paint`可恢复原章底色。未配置stops时原子默认全不透明。换图、改裁切或改排版后，先撤销class，再重新验证。


### 原子采用映射

当前`.bs-*`为组合内联实现，尚未引用下述库类。`layout.dual-anchor-scene`已独立验证，可供调用，但原饮品微距组合尚未迁移。当前映射不新增硬依赖；只有CSS与节点迁移实际落地后，才将相应条目登记为依赖。

```json
{"dependencies":[],"planned_adoptions":["layout.dual-anchor-scene","layout.image-stage","layout.collage","shape.paper-mount","shape.badge","color.gradient"],"optional_candidates":["palette.botanical-green-gold","shape.rounded","material.paper"]}
```

#### 已实现机制与迁移边界

- **双端场景**：`.bs-scene`已有纵向flex、`.bs-bg`绝对覆盖、上下正常流文案及`.bs-space`弹性空场。hero/cup/bottle/rim/closing适合迁移至`layout.dual-anchor-scene`。根节点须实际增加`vl-stage vl-dual-scene`，背景增加`vl-stage__image`，上下内容包装并挂对应类，空场改为`vl-dual-scene__space`，移除被替代的内联布局声明。`--bs-ratio`对应`--vl-stage-ratio`，上述五段依次为364/1074、364/614、364/602、364/602、364/590；`--bs-focus`对应`--vl-stage-position`，fit=cover。原空场无安全下限，迁移可从96px试起，但属于新增保护，可能改变段高，不承诺像素等价。
- **非双端场景**：slice、bag仅有顶部内容，宜按`layout.image-stage`单端适配；ingredient下方为独立图窗，不是底部文案，保留`.bs-ice-window{margin-top:auto}`的组合关系。比例、padding和焦点仍按实例绑定，不机械套用双端原子。
- **拼贴**：`.bs-shared-grid`、`.bs-frame`、`.bs-text-card`对应`layout.collage`候选。迁移使用12列、gap=0、inset=0；相框start=1/span=7/row=1，文卡start=7/span=6/row=1/order=1。文卡86px顶部占位必须保留为margin-top，不改成脱离占位的shift-y。小于319px时改1列、gap=22px，各项start=auto/span=1/row=auto并取消重叠。相框内部7列、图像占6列仍属组合适配。
- **相框衬纸**：`.bs-frame`对应`shape.paper-mount`候选，paper-pad=8px、paper-footer=25px、tint=#e8e7c7；5px描边、阴影与内部网格另保留。小屏footer改8px。当前无胶带节点，不为采用原子额外添加胶带。
- **徽章**：`.bs-seal`对应`shape.badge`候选，radius=50%、pad-y=10px、pad-x=8px、border=2px，背景#e8e79b、边色#758441。它是自适应多行章，不加固定圆形circle类；rotate(10deg)、字体和line-height=1.35由组合保留。
- **渐变**：intro可映射180deg、#e8e9bc→#e7e5b5；frame-story可映射110deg、#e1e4aa→#f0edc4。history现为`radial-gradient(ellipse at 60% 35%,#f2efbf,#e5e4af)`，隐式farthest-corner不与原子的显式半径天然等价，未校准前保留内联，不称完全复用。
- **可选配色与表面**：`palette.botanical-green-gold`仅颜色角色相近；当前ink=#38592b、gold=#a17d27、paper=#e9e9bc，不是已绑定的库预设。`shape.rounded`未采用；若改造须实际引入`shape.folder`的edge/surface/content结构，方角卡片无需强加层级。`material.paper`未实现：无纤维资源与texture/light材质层，浅底、渐变和阴影不能等同纸纤维。

#### CSS与槽位验证

原样式下完成280/320/364px × 普通/双倍文本共6组验证；每组11段、12槽全部加载，其中8个背景、4个独立图像，无报告级水平溢出或正文越界。四模块截图可见相框与错位文卡、背景与独立图窗、双端文案与当前净空、信纸与徽章的几何和层级效果。当前响应式规则为280px单列，320/364px保留共享网格。

成立范围仅为CSS与槽位。第二模块浅黄文字在灰色测试背景上对比偏弱，正式背景需重新验收可读性。原`.bs-space{flex:1}`仍可缩至0，双倍文本测试通过不保证任意长文的中央净空。新原子的12组独立验证不替代组合迁移后的回归测试。

中性标尺图不是摄影；源图净空坐标可能被cover裁切，不能据此保证真实主体位置。实际微距摄影、素材焦点、指定字体及纸纤维均未测，不作摄影还原或整图还原声明。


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
