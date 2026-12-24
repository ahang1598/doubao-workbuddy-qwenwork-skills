# 人物提示词格式总结与复用模板

使用**人物造型档案式双联图提示词**，用全身照说明服装，用面部特写说明人物身份与妆发。

## 一、共同格式

按下列顺序写清可观察的视觉信息。

**画面类型与背景 → 左右分镜与裁切 → 人物姿态与比例 → 面部与妆发 → 风格来源 → 服装分区与穿搭层次 → 材质与配件 → 摄影与光线 → 色板、气氛和画幅 → 关键约束复述。**

| 模块 | 要说明什么 | 写法示例 |
| --- | --- | --- |
| 画面任务 | 这是什么类型的图 | 手机拍摄质感的服装记录照、双联图 |
| 空间背景 | 人物站在哪里 | 无缝浅中性灰影棚背景及地面，环境无杂物 |
| 左侧画面 | 如何展示完整造型 | 正面全身，机位约在胸部高度，头顶与鞋尖完整入镜，上下留白 |
| 右侧画面 | 如何展示身份与妆容 | 紧裁面部特写，重点呈现眼睛、皮肤、唇妆和脸侧发丝 |
| 姿态 | 身体如何摆放 | 正对镜头、双脚略分、手臂自然下垂或略离身体，表情克制 |
| 人物基础 | 年龄、体型和比例 | 高挑纤细的 27 岁成年女性，长腿、窄胯、长躯干和长颈 |
| 面部身份 | 脸型及辨识特征 | 脸型、颧骨、鼻子、下巴、眼睛、眉毛、嘴唇分项描述 |
| 妆发 | 发型和妆容怎样实现 | 发色、发根、分缝、湿润度或蓬乱程度；底妆、眼影范围、眼线形状、唇色与光泽 |
| 服装结构 | 穿什么、穿在哪、如何叠穿 | 按内搭、外套、胸衣、腰带、裙装、手套、靴子等部位组织 |
| 材质细节 | 表面应当看起来怎样 | 丝绒压痕、雪纺破边、皮革颗粒与裂纹、金属反光、珠串等 |
| 摄影与成像 | 用什么视觉语言呈现 | iPhone 主摄观感、柔和均匀平光、自然皮肤细节、清晰低噪点 |
| 色彩与气氛 | 整体如何统一 | 限定主色与点缀色；冷淡、疏离、忧郁或危险的气氛 |
| 输出约束 | 什么必须保留或避免 | 完整鞋尖、面部特写不出现躯干、无界面元素或数字伪影、指定画幅 |

## 二、提示词写法

### 连续叙述型

**顺序：** 人物与双联图 → 左侧全身与姿势 → 全套服装 → 右侧面部与妆容 → 光线与材质 → 色板、气氛和比例。

- 服装以一整串清单写出，重点是深蓝、黑、红的配色，以及丝绒、雪纺、钩织、金属和珠串的混合质感。
- 面部描写相对简短，主要依靠苍白皮肤、冷眉、烟熏眼妆和可可色唇妆建立气质。
- 适合作为初版造型描述；服装复杂时，建议进一步明确各层的位置和关系。

### 构图细化型

**顺序：** 风格与背景 → 左右画面严格裁切 → 姿态 → 身体比例 → 脸与妆发 → 分层服装 → 摄影、色板、气氛与比例。

- 更明确地限定全身画面的头脚留白，以及特写画面只保留脸部。
- 将“高挑”展开为长腿、长窄躯干、长颈、窄胯等具体比例。
- 对服装的内外层、开衩、垂落、裙摆拖地和饰品悬挂位置说明更细。
- 适合服装层次较多、需要同时控制人物比例和穿搭关系的情况。

### 模块化写法

**顺序：** 双联图与背景 → 左右分镜 → 相机与姿态 → `FACE LOCK` → `THE GARMENT` → 领肩、上身、垂褶、腰部、裙装、手套、靴子 → 光线、材质、色板 → 核心特征复述。

- 用显式模块名把人物身份与服装结构分开，方便后续只替换某一部分。
- 按角色需要细化发根颜色、脸侧发丝、眼线或妆面痕迹的位置。
- 服装按身体区域展开，先说明整体轮廓和覆盖范围，再说明局部构造。
- 结尾复述蜂腰、高领、尖肩、窄裙和长垂带，强调左侧应展示的关键特征。
- 适合结构复杂的高级定制服装，以及需要反复修改、保持身份描述一致的系列创作。

> `FACE LOCK` 是文本组织标签，不是生成工具通用的身份锁定功能。仅凭文字无法保证多次生成的人脸完全一致；有参考图或角色一致性功能时，应结合使用。

## 三、最值得复用的写法

### 1. 先规定画面的分工

左侧负责“全身比例、服装轮廓、叠穿关系、鞋履”；右侧负责“面部身份、皮肤细节、妆容和发丝”。先定义分工，再写细节，可减少左右画面内容混杂。

### 2. 人物和服装分别成块

把人物身份写进 `SUBJECT` 与 `FACE & HAIR`，把造型写进 `OUTFIT`。换装时可以保留人物段落；换人时可以保留服装段落。

### 3. 每件服装使用同一描述语法

**部位／单品 + 形状与长度 + 材质 + 颜色 + 表面处理 + 连接或叠穿关系。**

例如：

> 一条从腰部延伸至脚踝的修身直筒裙，以钢蓝色蛇纹金属皮革片构成；皮革片通过细银珠链和小环连接，覆盖在完整皮革底层之上。

这比单写“未来感哥特长裙”更容易表达具体设计。

### 4. 用可见特征支撑风格词

“冷淡”可以落实为直视镜头、闭合嘴唇、克制表情；“解构”可以落实为破边、错位拼接、不对称裙摆；“雕塑感”可以落实为尖肩、硬挺高领和收紧腰线。

设计师或时代参考用于说明方向，具体轮廓、材料与结构仍应写清楚。

### 5. 区分材质、光线与情绪

- **材质：** 颗粒皮革、压皱丝绒、半透明雪纺、拉丝金属。
- **光线：** 均匀柔光、低反差、保留轻微落地阴影。
- **情绪：** 冷淡、忧郁、疏离、危险。

三者分别描述，避免为了“危险气氛”引入强烈戏剧光，破坏服装记录照的清晰度。

## 四、明确画幅、机位与造型

- 分开描述整体画幅和面板布局，例如“整体为横向 1.85:1，内含左右并排的两个面板”。
- 全身照选择胸部高度或眼平高度，相机保持水平。面部特写另写裁切范围，从发际线到下巴下缘。
- 在人物设定中说明头发长度。右侧画面只显示进入裁切范围的脸侧发丝。
- 使用均匀柔光，脚下保留轻微接触阴影。
- 若造型含靴子，给当前角色选定一种靴筒长度，例如及踝、及膝或过膝。

若两个面板等宽且无间隔，整体 1.85:1 时，每个面板约为 0.925:1，接近方形。若希望每个面板都呈明显修长的竖幅，应另外调整总画幅或面板宽度；提示词中的比例也需与生成工具的实际尺寸设置一致。

## 五、推荐的标准格式

以下是便于编辑的完整框架。方括号内容需要替换；不需要的单品模块可以删除。

```text
COMPOSITION & BACKGROUND
A side-by-side two-panel diptych of smartphone costume documentation photographs. The overall canvas is landscape, with a [1.85:1] aspect ratio. The same adult [age]-year-old [subject] appears in both panels, against a seamless [background color] studio wall and floor.

LEFT PANEL — FULL BODY
A straight-on full-body photograph with the camera positioned at [chest / eye] height and kept level. Show the entire subject from the top of the hair to the tips of the shoes, with clear space above the head and below the feet. All major garment features must remain visible. A soft contact shadow rests beneath the feet.

RIGHT PANEL — FACE CLOSE-UP
A tight face-only portrait, cropped from [the hairline] to just below the chin. The face fills the panel. Show the facial features, makeup, skin texture, and strands of hair beside the cheeks. No shoulders, torso, hands, or outfit details appear in this panel [except a minimal collar edge, if required]. Both panels depict the same facial identity, hairstyle, and makeup.

SUBJECT & POSE
[Height, build, body proportions, neck, shoulders, torso, legs.] The subject faces the camera with [head position], [arm position], and feet [position]. Expression: [specific visible expression].

FACE & HAIR
[Face shape, cheekbones, cheeks, nose, chin, lips, eye color, brows.] Skin: [tone, finish, visible natural texture]. Hair: [color, roots, parting, length, styling, texture, loose strands]. Makeup: [base and contour], [eyeshadow color and placement], [eyeliner shape], [lashes], [lip color and finish].

OUTFIT — OVERALL DIRECTION
[Design era or aesthetic reference], expressed through [specific silhouette, construction, and material choices]. The outfit covers [coverage range] and has [overall volume, length, and proportions].

BASE LAYER
[Garment, fit, material, color, opacity, and relationship to outer layers.]

COLLAR & SHOULDERS
[Collar height, opening, stiffness, shoulder shape, and extension.]

BODICE & SLEEVES
[Neckline, corsetry, waist shape, fastening, sleeve length, and fit.]

DRAPE & SASH
[Material, starting point, direction, folds, length, and endpoint.]

WAIST & ACCESSORIES
[Belt placement, width, material, buckle, chains, beads, pendants, and tassels.]

SKIRT / LOWER GARMENT
[Silhouette, length, layers, lining, panels, slit location, exposed underlayers, hem, and train.]

GLOVES & FOOTWEAR
[Glove length, fit, material, folds.] [Boot height, toe shape, heel shape, material, and surface treatment.]

MATERIAL DETAIL
Clearly render [specific grain, wrinkles, pleats, frayed edges, hardware, and reflective surfaces]. Preserve the distinction between [key materials].

CAMERA & LIGHTING
Natural iPhone main-camera appearance, with soft, flat, even studio lighting and restrained contrast. Preserve realistic skin pores and garment texture, gentle material reflections, and a subtle floor shadow. Sharp, naturally rendered, low-noise digital detail.

PALETTE & MOOD
Dominant colors: [main colors]. Accent colors: [accent colors]. Overall atmosphere: [mood words supported by the pose, makeup, and styling].

FINAL CONSTRAINTS
The left panel clearly shows [three to five defining garment features] and the complete footwear. The right panel remains a pure face close-up. No text, labels, UI overlays, or digital artifacts. Overall aspect ratio: [ratio].
```

## 六、精简复用版

```text
[画面与背景]：横向双联人物造型档案照，左右并排两个面板；同一位成年人物；无缝浅灰影棚背景与地面。
[左侧构图]：正面全身，相机水平，头顶至鞋尖完整入镜，上下留白，服装结构清楚可见。
[右侧构图]：纯面部紧特写，从发际线至下巴下缘，仅展示脸、妆容及脸侧发丝。
[人物]：年龄、身高感、体型比例、站姿、手臂位置和表情。
[面部与妆发]：脸型、五官、肤色与肌理、发色发型、眉眼妆、唇色与光泽。
[服装总方向]：风格参考、整体轮廓、覆盖范围和主要材质。
[服装分区]：内搭 → 领肩 → 上身与袖子 → 垂褶 → 腰带配件 → 下装 → 手套 → 鞋靴。
[材质]：各材料的颗粒、褶皱、破边、透明度和反光差异。
[摄影]：自然手机主摄观感、均匀柔光、低反差、细节清晰、轻微落地软阴影。
[色板与气氛]：主色、点缀色、人物情绪及整体氛围。
[约束]：左侧全身完整、右侧只保留面部、两侧人物一致、无文字和界面元素、指定总画幅。
```

默认使用上面的标准格式，写清构图、人物比例与服装层次。造型简单时可使用精简模板。优先保留决定轮廓和辨识度的特征，每项特征使用一套一致的描述。
