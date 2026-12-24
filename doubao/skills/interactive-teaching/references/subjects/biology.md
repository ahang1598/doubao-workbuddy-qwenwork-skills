# 生物

本页是生物课用的结构图函数（`instruments/biology.js` 和六个 `bio-*.js`）和两种常用写法的代码片段。页面从外壳写起，片段只给实验区里的状态、绘制和交互。

## 器材

### biology.js：生物结构图与显微镜

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `microscope` | 光学显微镜（镜筒升降式，侧视，按教材镜臂在左） | 镜座底面中心 | `tube`（镜筒高度 0…1，粗准焦螺旋带动），`objective` 'low' / 'high'，`mirror` 'flat' / 'concave'，`light`（画对光光路） | 结构表，`knob`（粗准焦螺旋中心），`tip`（物镜镜头），`stage`（台面 y） |
| `cell` | 植物细胞 / 动物细胞模式图（`labels: true` 按教材：植物细胞名称全在右侧，动物细胞全在左侧；并排时动物细胞放左边） | 细胞中心 | `type` 'plant' / 'animal' | 结构表 |
| `heart` | 心脏结构示意图（正面剖开，图左是心脏右侧；左心室壁最厚；「瓣膜」一个名称引两条线）。心腔按含氧多少着红、蓝紫，教材解剖图全红，交付说明写「颜色表示含氧多少，不是血管本身的颜色」 | 心脏中央 | 只有共用 opts | 结构表 |
| `respiratory` | 呼吸系统（头颈正中矢状切面 + 躯干正面，图左是人体右侧） | 气管分叉处 | `breath`（0 呼气末 … 1 吸气末：膈顶下降变平、肋骨上抬外移、肺扩张），`motion`（1 吸气 / −1 呼气：画运动方向箭头） | 结构表，`airway {trunk, left, right}`（从鼻孔起的气流折线，给 bioFlow），`spot`（左肺下叶里放大镜的位置），`brace`（`labels: true` 时「呼吸道」大括号的组） |
| `alveolus` | 肺泡与毛细血管（七下图 4-30）：剖开一个肺泡，后面的肺泡外包蜂窝格毛细血管网，左蓝紫（静脉血）右红（动脉血） | 剖开那个肺泡的中心 | `t`（0…1 循环：红细胞流过、由蓝紫变红；氧气进血液、二氧化碳进肺泡），`gas`（false 不画气体），`clip`（半径：裁成圆，放进 bioZoom） | 结构表 |
| `flower` | 桃花纵剖（人教七上图 3-21） | 子房中心 | `tube`（0…1：花粉管从柱头长到胚珠，管尖两个精子） | 结构表，`groups`，`pollen`（花药 → 柱头折线，给 bioFlow），`tube`，`ovule` |
| `seed` | 菜豆种子 / 玉米种子纵剖（图 3-10） | 种子中心 | `type` 'bean' / 'corn'，`iodine`（玉米胚乳遇碘变蓝） | 结构表，`groups` |
| `leaf` | 叶片的结构，立体切块（图 3-29） | 正面（横切面）中心 | `open`（气孔 0 闭合 … 1 张开），`gas`（水蒸气出、二氧化碳进），`t`（颗粒时刻） | 结构表，`groups`，`stoma`（给 bioZoom），`gas {h2o, co2}` |
| `stoma` | 气孔表面观，圆形视野（图 3-30） | 气孔中心 | `open`，`clip` | 结构表 |
| `rootTip` | 根尖纵切，根冠朝下（图 3-17） | 图顶（成熟区上端）中线 | `grow`（0…1：伸长区伸长、根尖下移），`marks`（等距墨线） | 结构表，`zones`，`tip`，`marks` |
| `heartBeat` | 心脏工作示意（七下图 4-39），和 `heart` 是同一颗心的轮廓；血管从心脏直着伸出，下腔静脉从右心房底部向下 | 房室之间的中点 | `phase`（0…1 三等分：心房收缩 / 心室收缩 / 全心舒张），`arrows` | 结构表，`stage`，`valves` |
| `bloodCirculation` | 血液循环（人教七下「血液循环的途径」，管路走法参照苏教图 10-10）：血管横平竖直、转角圆角，上腔静脉从上、下腔静脉从下进右心房，肺静脉从肺动脉和主动脉后面进左心房；毛细血管网是蜂窝格 | 心脏房室之间的中点 | `t`（红细胞时刻），`flow`（'both' / 'systemic' / 'pulmonary' / false） | 结构表，`loops {systemic, pulmonary}`，`spots {lung, body}` |
| `digestive` | 消化系统（七下图 4-22） | 正中线上膈的高度 | `t`（写了才画食物团，从口腔走到肛门） | 结构表，`tract`，`marks`，`spot` |
| `urinary` | 泌尿系统（七下图 4-43） | 正中线上肾门的高度 | `cut`（剖开图右的肾：肾锥体、肾盂），`fill`（膀胱尿量），`t`（写了才画尿液）；`labels: true` 时器官和肾动脉在右，肾静脉在左 | 结构表，`ureters`，`spot`（给 bioZoom 放大到肾单位） |
| `nephron` | 肾单位与尿的形成（图 4-44、4-45），毛细血管画成网 | 图中心 | `t`（过滤、重吸收颗粒），`clip` | 结构表 |
| `eyeball` | 眼球（水平切面，角膜朝左，约 610×460） | 眼球中心 | `near`（0 看远 … 1 看近：晶状体变厚），`rays`（光线会聚到视网膜） | 结构表，`focus`，`lens` |
| `ear` | 耳（冠状剖面，外耳在右，约 980×560）；结构含鼓室 | 鼓膜中心 | 只有共用 opts；`labels: true` 时耳郭、外耳道、鼓膜在右，其余在左 | 结构表，`sound`（声波到听觉神经的折线，给 bioFlow） |
| `neuron` | 神经元（细胞体在左，轴突向右、末段向下分成神经末梢，约 1230×510） | 细胞体中心 | `clip`，`cx`、`cy`（裁切圆心）；`labels: true` 时细胞体、细胞核、树突在左，轴突、髓鞘、神经末梢在右 | 结构表，`impulse`（给 bioFlow，cls 用 `bd-bio-impulse`） |
| `reflexArc` | 反射弧·膝跳反射（脊髓横切面 + 坐姿的腿，约 920×1110） | 脊髓中央管 | 只有共用 opts；`labels` 传五部分的数组时只标反射弧；传出神经、效应器的名称固定在左侧 | 结构表，`arc`，`afferent`、`center`、`efferent`，`spot` |
| `joint` | 关节（纵切面，关节头在上，约 370×660） | 关节腔正中 | 只有共用 opts；`labels: true` 时名称全在右侧，「关节软骨」一个名称引两条线 | 结构表 |
| `arm` | 屈肘和伸肘（侧面，上臂竖直；伸肘约 260×1260，屈肘约 760×660） | 肘关节中心 | `bend`（0 伸肘 … 1 屈肘：肱二头肌变短变粗） | 结构表，`elbow`，`hand` |
| `fish` | 鱼（侧视，头朝左） | 身体中央 | `gill`（掀开鳃盖露出鳃丝），`water`（0…1 水流颗粒），`clip`（半径或 `[cx, cy, r]`） | 结构表，`spot`，`water` |
| `frog` | 青蛙的发育（背面看） | 身体中央 | `stage`（0 受精卵 … 1 成蛙） | 结构表，`phase` |
| `frogCycle` | 青蛙生殖发育周期（四阶段一圈） | 圈心 | `stage`（当前阶段亮起），`center` | 结构表，`phase`，`now` |
| `bird` | 鸟的气囊与双重呼吸（家鸽侧面，身体斜立，名称在右侧） | 胸腔中部 | `breath`（0…1：气囊从连肺处胀缩，肺不变） | 结构表，`air {inhale, exhale}` |
| `bacterium` | 细菌（杆菌纵切面） | 菌体中心 | `capsule`，`flagellum` | 结构表 |
| `fungus` | 真菌 | 图中心 | `type` 'yeast' / 'penicillium' / 'mushroom'，`bud`（芽体大小） | 结构表，`spot` |
| `virus` | 病毒 | 病毒中心 | `type` 'phage' / 'tmv' / 'adeno' | 结构表 |
| `chromosome` | 染色体、DNA 和基因（三级放大） | 图中心 | `level` 'nucleus' / 'chromosome' / 'dna'，`gene`，`clip` | 结构表，`spot`（下一级位置），`genes` |
| `ecoOrganism` | 食物链生物小图 | 图中心 | `name`（草、兔、鼠、食草昆虫、吃虫的鸟、蜘蛛、青蛙、蛇、狐、猫头鹰、分解者；图 1-16 的植物、毛虫、燕子），`plate` | `box` |
| `foodWeb` | 食物网（箭头从被吃者指向取食者） | 图中心 | `chain`（只亮一条食物链），`t`（能量颗粒） | 结构表，`links`，`chains` |
| `ecosystem` | 生产者、消费者和分解者的关系（植物、毛虫、燕子、分解者，照人教图 1-16） | 图中心 | `t`（能量、物质颗粒） | 结构表，`links` |
| `bioFlow(parent, points, t, opts)` | 沿折线走的颗粒 | — | `count`，`cls`（`bd-bio-airdot` 空气 / `bd-bio-o2` / `bd-bio-co2` / `bd-bio-impulse` 神经冲动），`r`，`dir`，`fade` | 颗粒位置。呼吸运动里 t 取 k × breath，吸气进、呼气出 |
| `bioZoom(parent, from, to, opts)` | 放大镜：原图一圈连到放大处一圈 | — | `from`、`to` 为 `[x, y, r]`，`back`（false 不铺白底） | `inner`（把放大图裁到这个半径以内），`lines` |

结构图共用一套接口。每个结构是 `<g data-part="名称">`，共用 opts：`scale`（只缩放图形，名称字号不变）、`highlight`（名称数组：结构外加焦点色光圈，名称加荧光黄底）、`hidden`（名称数组：名称换成空白框，识图填空用，和 `labels` 一起用）、`labels`（`true` 名称按教材的版式放两侧，引线水平；`'left'` / `'right'` 全放一侧，两张图并排时朝外放）。返回 `{ parts: { 名称: { el, els, anchor, label } }, box }`：`els` 是同名的全部组，淡出（`.bd-dim`）和绑点击用它；`label` 是名称组，点名称也算点结构；`box` 不含名称，名称在 box 左右各约 260 宽，排版时留出来。

结构名称：显微镜 目镜、镜筒、转换器、物镜、载物台、通光孔、压片夹、遮光器、反光镜、粗准焦螺旋、细准焦螺旋、镜臂、镜座（教材不标镜柱）；植物细胞 细胞壁、细胞膜、细胞质、细胞核、液泡、叶绿体、线粒体（动物细胞只有细胞膜、细胞质、细胞核、线粒体）；心脏 左心房、左心室、右心房、右心室、主动脉、肺动脉、肺静脉、上腔静脉、下腔静脉、瓣膜；呼吸系统 鼻、咽、喉、气管、支气管、左肺、右肺、膈、肋骨、肋间肌（`labels: true` 时鼻到支气管用大括号归为「呼吸道」，`highlight`、`hidden` 可写「呼吸道」）；肺泡 肺泡、肺泡壁、毛细血管、红细胞。花 花瓣、萼片、花托、花柄、花药、花丝、柱头、花柱、子房、胚珠（组：雄蕊、雌蕊）；菜豆 种皮、胚芽、胚轴、胚根、子叶；玉米 果皮和种皮、胚乳、子叶、胚芽、胚轴、胚根（组：胚）；叶片 上表皮、叶肉、下表皮、叶脉、气孔、保卫细胞（组：表皮）；根尖 根冠、分生区、伸长区、成熟区、根毛；消化系统 口腔、咽、食道、胃、十二指肠、小肠、大肠、肛门、唾液腺、肝脏、胆囊、胰；泌尿系统 肾脏、输尿管、膀胱、尿道、肾动脉、肾静脉；肾单位 肾小球、肾小囊、肾小管、入球小动脉、出球小动脉、毛细血管；眼球 角膜、虹膜、瞳孔、晶状体、睫状体、玻璃体、视网膜、脉络膜、巩膜、视神经；耳 耳郭、外耳道、鼓膜、听小骨、半规管、前庭、耳蜗、咽鼓管、听觉神经；反射弧 感受器、传入神经、神经中枢、传出神经、效应器（另有灰质、白质）；鱼 背鳍、胸鳍、腹鳍、臀鳍、尾鳍、侧线、鳃盖；细菌 荚膜、细胞壁、细胞膜、细胞质、DNA、鞭毛；病毒 蛋白质外壳、遗传物质。名称照人教版教材的字（如「耳郭」「肝脏」「听觉神经」）。`highlight`、`labels` 里写组名等于写全部成员，页面淡出时跳过组名。共用 opts 的 `labels` 还可以是名称数组，只标这几个结构。动脉血红色，静脉血蓝紫色。

结构和过程可以画在同一张结构图上：点结构亮起、播放过程、换到上一层或下一层的图，分组（动脉、静脉）各占一步，写法见下文「同一张结构图上认结构、播过程、换一层看」。肺泡图和心脏工作示意是一层层叠出来的，单个结构淡出会透出后面的线条，所以只能整图淡出，用 `highlight` 光圈指出结构。

结构识别：点结构跳到讲它的那一步，「考一考」隐去名称、一步一题按题点结构，写法见下文「点结构看名称和作用，两张图对照，考一考」。目录里没有的结构不要用一张整图凑：按 [图片](../images.md)「解剖、器官、细胞」一行把每个器官分开生成、叠成分层图，或照目录里的画法用 SVG 分层画；名称都用 `callouts()`。

下面六个文件调用 biology.js 的公用部件（`bioFinish`、`bioFlow`、`bioZoom` 等），结构图接口和上表相同。它们第一行的 `@requires` 写了 biology.js（有的还有 lab.js），拼入时 `inline.py` 自动带上，页面不用另写。

### bio-cell.js：细胞分裂、单细胞生物、显微镜视野与分类

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `cellDivision` | 细胞分裂（植物细胞形成新的细胞壁 / 动物细胞缢裂；可选染色体复制与平分） | 细胞中心 | `type` 'plant' / 'animal'，`t`，`chromosomes` | 结构表，另 stage |
| `protist` | 单细胞生物：草履虫 / 眼虫 / 变形虫；`slide` 画练习 3 的食盐、肉汁刺激 | 虫体中心 | `type` 'paramecium' / 'euglena' / 'amoeba'，`t`，`slide` 'salt' / 'broth' | 结构表，另 toward、cells |
| `microscopeView` | 显微镜视野里的物像（倒像；洋葱内表皮、口腔上皮、「上」字、人血涂片） | 视野中心 | `specimen`，`shift`，`eyepiece`，`objective`，`light`，`bubble`，`dirt` | 结构表，另 field、magnification、brightness、image |
| `slidePrep` | 临时装片的制作（擦片、滴液、放材料、盖盖玻片、染色、吸引） | 载玻片上表面中心 | `step`，`liquid`，`specimen`，`coverAngle`，`bubbles`，`stain` | 结构表 |
| `petriDish` | 培养皿与菌落（灭菌、接种、培养；细菌菌落、真菌菌落、对照） | 培养皿中心 | `step`，`source`，`days`，`colonies`，`control` | 结构表，另 colonies |
| `taxonomyLadder` | 生物分类等级（苏教等级图 / 人教狼的分类台阶，成员是名称卡） | 图中心 | `style` 'tree' / 'pyramid'，`tree`，`members`，`focus` | 结构表，另 nodes |
| `evolutionTree` | 生物进化树（动物、植物两大枝，类群名称方框） | 图中心 | `blank`，`route`，`order` | 结构表，另 nodes、branch |

### bio-plant.js：植物的生活与实验

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `sporePlant` | 孢子植物：衣藻、水绵（显微镜下，人教七上图 3-1、苏教八上图 14-2）、葫芦藓、蕨（示意，地下茎和叶背孢子囊群） | 衣藻、水绵：细胞（视野）中心；葫芦藓、蕨：植株基部的地面 | `type` 'chlamydomonas' / 'spirogyra' / 'moss' / 'fern'，`zoom`（衣藻、水绵：默认 true 画细胞放大，false 画低倍圆形视野） | 结构表 |
| `seedGermination` | 种子萌发的过程：菜豆、玉米，土剖开（图 3-15、3-16），一次画一株，按几个 t 并排成连续图 | 种子正上方的土面（种子埋在下面 100） | `type` 'bean' / 'corn'，`t`（0…1 萌发进度），`soil`（默认 true 画土块），`map`（胚根与根、胚轴、胚芽与茎和叶、子叶各一种分类色） | 结构表，`names`（当前的结构名），`ground`（土面 y） |
| `germinationJars` | 种子萌发的环境条件：四个放倒的罐头瓶（3 号在冰箱格里），或培养皿测发芽率、清水与「酸雨」对照 | 一排容器在桌面上的中点 | `jars`（[{ water 0/1/2, temp 'room'/'cold', acid }]，默认教材四瓶），`vessel` 'jar' / 'dish'，`seeds`（粒数，默认 10），`t`（天数），`rate`（默认 0.9） | 结构表，`germinated`（各容器已萌发的粒数），`vessels`（各容器中心） |
| `fruitFormation` | 受精与果实、种子的形成：子房内胚珠放大（图 3-22）、受精过程（图 3-25）、子房发育成桃和对照图（图 3-26） | ovule：胚珠中心；fertilize、fruit：子房腔中心；map：两图中间 | `stage` 'ovule' / 'fertilize' / 'fruit'，`t`（花粉管生长到受精，或子房膨大成果实），`map`（fruit：子房 → 果实、子房壁 → 果皮、胚珠 → 种子、受精卵 → 胚对照） | 结构表，`tube`（花粉管折线），`egg`（卵细胞或受精卵中心） |
| `starchLeafTest` | 绿叶在光下制造有机物：暗处理、黑纸片遮光、光照、酒精水浴脱色、清水漂洗、滴碘液、见光部分变蓝（教材照片画成示意）；玻璃罩加清水或氢氧化钠溶液的变式 | dark、cover、light：花盆底面中心；decolor：铁架台底座底面中心；rinse、iodine、result：培养皿中心（俯视） | `step` 'dark' / 'cover' / 'light' / 'decolor' / 'rinse' / 'iodine' / 'result'，`t`（脱色、碘液铺开的进度），`mask`（黑纸片遮住的区域），`bath`（false 演示直接加热的错误），`co2` 'normal' / 'absorbed' | 结构表，`blue`（见光部分是否变蓝），`leaf`（叶片中心） |
| `seedRespiration` | 种子的呼吸作用三个演示：暖水瓶插温度计、瓶中气体通入澄清的石灰水、燃烧的蜡烛放入甲乙两瓶 | 桌面上装置的中心 | `test` 'heat' / 'co2' / 'o2'，`seeds`（[甲, 乙]：'germinating' / 'boiled'），`t`（heat 为小时，co2、o2 为 0…1 进度），`open`（co2：阀门打开、注入清水） | 结构表，`temps`（heat：甲乙温度），`turbid`（co2：浑浊程度），`burning`（o2：甲乙蜡烛是否燃烧） |
| `woodlouseTray` | 光对鼠妇分布的影响：斜二测铁盘，后一半盖纸板、前一半盖玻璃板，鼠妇随时间爬到阴暗一侧；也可换成干土、湿土 | 铁盘前面底边中点 | `variable` 'light' / 'moisture'，`cover`（纸板在 'back' / 'front'），`wet`（湿土在哪一半），`count`（只数，默认 10），`t`（0…1） | 结构表，`count`（两半的只数），`mid`（中线两端） |

### bio-body.js：呼吸、消化和生殖

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `bellJarModel` | 钟罩模型（人教七下演示实验：玻璃罩模拟胸廓，玻璃管模拟气管、支气管，气球模拟肺，橡皮膜模拟膈；`labels: true` 时名称下写模拟的结构） | 罩口底边中心 | `pull`（−1 上推 … 1 下拉：下拉时气球胀大，同吸气），`t`（气流颗粒，页面设为 k × pull） | 结构表，`airway {left, right}`（给 bioFlow），`balloons`，`membrane`（橡皮膜拉手，放拖动点） |
| `salivaTest` | 馒头在口腔中的变化（三支试管放进温水烧杯，旁插温度计；滴碘液后有淀粉的显蓝） | 烧杯底面中心 | `tubes`（最多三支 `{ food: 'crumb' / 'block', liquid: 'saliva' / 'water', stir }`，默认教材①②③），`temp`（℃，默认 37），`t`（分钟，默认 10），`iodine`，`labels`（烧杯下写各管处理），`highlight` '①' '②' '③' | 结构表，`tubes [{ mouth, bottom, starch, blue }]` |
| `digestionMolecules` | 营养物质的消化（淀粉六边形链、蛋白质珠串、脂肪滴；酶画成剪刀，胆汁画一滴绿色） | 图中心 | `nutrient` 'starch' / 'protein' / 'fat' / 'all'，`site`（不写画全过程三阶段；'mouth' / 'stomach' / 'intestine' 画一处的变化），`t`（一处的分解进度 0…1），`hidden`（名称换空白框），`highlight`（行名，整行铺荧光底） | 结构表（每行一个），`rows` |
| `intestineVillus` | 小肠的皱襞和绒毛（三级放大：一段小肠剖开看环形皱襞 → 肠壁纵切看皱襞上的绒毛 → 一根绒毛纵切看一层上皮细胞、毛细血管、毛细淋巴管） | tube 管中心 / fold 皱襞底部中点 / villus 绒毛中心 | `level` 'tube' / 'fold' / 'villus'，`t`（villus：吸收颗粒进毛细血管和毛细淋巴管），`clip`（半径：裁成圆，放进 bioZoom） | 结构表，`spot`（下一级放大的位置），`flow {blood, lymph}`（villus） |
| `fertilization` | 排卵、受精和胚泡发育（人教七下图 4-9：一侧卵巢、输卵管，子宫剖开） | 图中心 | `t`（不写画全程各阶段；0 排卵 … 0.25 受精 … 0.85 进入子宫 … 0.92 起附着在子宫内膜上），`zoom`（放大圈：全程四个，写了 t 一个） | 结构表，`path`（细胞走的折线），`cell`、`stage`（写了 t 时） |
| `reproductiveSystem` | 男性、女性生殖系统（人教七下图 4-5、图 4-7，躯干下部正面；男性名称分两侧，女性全在右侧） | 躯干中心 | `sex` 'male' / 'female'，`notes`（名称下写教材括号里的功能） | 结构表 |

### bio-blood.js：血液和血管

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `bloodCells` | 血液的分层与血细胞：`view` 'tube' 试管里加抗凝剂的血液（上层淡黄色血浆约 55%，交界处一薄层白细胞和血小板，下层红细胞，名称在左）；'smear' 显微镜下的血涂片（红细胞两面凹、无核，白细胞大、有核，血小板最小） | 图形中心 | `view`，`settle`（tube：0…1 静置分层，0 时整管一种红），`blood` 'arterial' / 'venous'（tube：红细胞层鲜红 / 暗红），`zoom`（tube：右边画「白细胞和血小板」「红细胞」两个放大圈），`counts` { rbc, wbc, plt }（smear：各画几个，放不下的少画） | 结构表；tube 另有 `layers`，smear 另有 `counts` |
| `fishTailFlow` | 观察小鱼尾鳍内血液的流动：`view` 'setup' 装置（湿棉絮包住小鱼，平放在培养皿里，尾鳍上盖载玻片）；'field' 低倍镜视野（从主干流向分支的是动脉，由分支汇集到主干的是静脉，红细胞单行通过的是毛细血管；红细胞都画红色，靠流向判断） | 图形中心 | `view`，`t`（field：红细胞流动，动脉里最快、毛细血管里最慢），`arrows`（field：画主干旁的流向箭头） | 结构表 |
| `bloodVessels` | 三种血管：`view` 'network' 动脉在左分支成毛细血管网，再汇入右边的静脉（红渐变到蓝紫）；'cross' 横切面（动脉管壁厚、管腔小，静脉管壁薄、管腔大，毛细血管壁只有一层上皮细胞）；'valve' 纵剖静脉和静脉瓣（图上方通向心脏） | 图形中心 | `view`，`t`（红细胞走动），`arrows`（network，默认 true），`dir`（valve：1 向心流、瓣膜打开 / −1 倒流、瓣膜关闭），`open`（valve：0…1） | 结构表；valve 另有 `valve`（'开' / '关'） |
| `capillaryExchange` | 血液与组织细胞之间的物质交换（毛细血管纵剖，红细胞单行，由动脉血变成静脉血；上下两排组织细胞，周围是组织液）。和 `alveolus` 配对讲两处气体交换 | 毛细血管中线的中点 | `t`（0…1 循环：红细胞和物质颗粒），`gas`（默认 true 只画氧、二氧化碳；false 另画营养物质、废物），`clip`（半径：裁成圆，放进 bioZoom，接 `bloodCirculation` 的 `spots.body`）。scale 小于 0.8 时不写物质名称 | 结构表 |
| `skin` | 皮肤的结构（立体剖块：表皮、真皮、皮下组织，汗腺的导管和分泌部，毛发、皮脂腺、血管、感受器）。`labels: true` 按教材：表皮、真皮、皮下组织在右侧，导管、分泌部在左侧，用大括号归为「汗腺」；`labels` 是名称数组时还可以写角质层、生发层、毛发、皮脂腺、血管、感受器 | 正面的中心 | `sweat`（0…1 排汗：汗液沿导管流到汗孔，汗珠变大），`t`（汗液颗粒的时刻）；highlight、hidden 里写「汗腺」时连大括号一起变 | 结构表，`duct`（分泌部 → 汗孔的折线），`pore`（汗孔），`brace` |

### bio-neuro.js：神经调节与激素调节

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `eyeMyopia` | 近视成像与矫正（简化眼球，角膜朝左，平行光从左边射入） | 正常眼球的中心 | `state`（'normal' / 'myopia' / 'corrected'：配戴凹透镜），`cause`（'axial' 眼球前后径过长，默认 / 'lens' 晶状体曲度过大），`image`（画物体和倒立的物像） | 结构表，`focus`，`retina`，`ahead`（会聚点在视网膜前方多远） |
| `nervousSystem` | 神经系统的组成（人体背面：脑、脊髓、神经） | 正中线上颈根的高度 | 只有共用 opts；`highlight`、`labels` 里可以写组名「中枢神经系统」「周围神经系统」 | 结构表，`groups`，`impulse`（给 bioFlow，cls 用 `bd-bio-impulse`） |
| `brain` | 脑（额叶在左） | 大脑中部 | `view`（'section' 纵剖面：大脑、小脑、脑干 / 'cortex' 外侧面：另有运动、感觉、语言、听觉、视觉中枢） | 结构表，`activity`（cortex：中枢 → 配的活动，如运动中枢 → 打篮球） |
| `endocrineGlands` | 人体主要的内分泌腺（正面） | 正中线上颈根的高度 | `sex`（不写时两种都画 / 'female' / 'male'），`hormone`（名称后括注分泌的激素） | 结构表，`hormones` |

### bio-animal.js：动物、遗传和生命起源

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `insect` | 昆虫外部形态：蝗虫侧视（人教八上图 5-16，头朝右，头部、胸部、腹部之间画分界虚线；名称照教材分上、下、左、右）/ 蜂背视（苏教图 14-16，两对翅、三对足） | 身体中部 | `type` 'locust' / 'bee'，`wings`（false：不画翅，蝗虫画翅芽即若虫） | 结构表 |
| `birdFlight` | 鸟适于飞行的形态结构（家鸽侧视、头朝左、翼上举；四层同一姿势；名称：胸肌、胸骨在左，翼、羽毛在右） | 身体中部 | `layer` 'outline' / 'feather' / 'muscle' / 'skeleton'，`flap`（0 翼上举 … 1 下拍，绕肩部转 80°） | 结构表，`tip`（翼尖） |
| `insectCycle` | 昆虫的生殖和发育：家蚕（卵 → 幼虫 → 蛹 → 成虫，完全变态）/ 蝗虫（卵 → 若虫 → 成虫，不完全变态）排一圈，箭头旁写孵化、吐丝结茧、羽化、蜕皮 5 次、交尾产卵 | 圈心 | `type` 'silkworm' / 'locust'，`stage`（0…1，当前阶段亮起），`center`（false 圈心不画放大图），`compare`（两圈并排） | 结构表，`phase`，`cycles`（compare 时） |
| `egg` | 鸡卵的结构（人教八下，纵剖、钝端朝右；卵黄、胚盘、卵白在上方，卵壳膜、卵壳、系带在左，气室、卵黄膜在右）和实验三步 | 卵的中心 | `view` 'section' / 'shell'（整卵）/ 'open'（敲开钝端看气室）/ 'dish'（倒入培养皿） | 结构表，`disc`（胚盘中心） |
| `geneticCross` | 遗传图解：亲代（一对染色体和基因）→ 生殖细胞（精子、卵细胞）→ 受精卵 → 子代性状，父方线蓝、母方线橙（人教八下图 7-13、练习 2） | 图中心 | `trait` 'pea' / 'tongue' / 'sex'，`parents`（如 ['Dd', 'Dd']、['XY', 'XX']），`blanks`（哪几列换成填图空框），`draws`（模拟抽取次数，画累计条） | 结构表，`zygotes`，`ratio`，`tally`（draws 时） |
| `millerApparatus` | 米勒实验装置（人教八下：烧瓶沸水 → 球形容器里的气体和电极 → 冷凝器 → 取样活塞；「甲烷、氨、氢气等气体」「沸水」写在容器里） | 图中心 | `t`（颗粒沿管路循环，溶液里的有机物随 t 增多），`spark`（电极放电），`model`（容器里的字换成原始大气、原始海洋、模拟闪电） | 结构表，`gas`（颗粒路径），`spark`（两电极尖端），`sample`，`organic` |

## 写法

### 点结构看名称和作用，两张图对照，考一考

适合：学生要认出结构的名称和位置，比较两种生物或两种状态有什么相同、不同（菜豆种子和玉米种子、植物细胞和动物细胞）。

```js
// 一步一个结构，bean、corn 是这一步在两张图上的结构名称，没有的写空数组；hint 是名称和作用一句
var INFO = [
  { name: '子叶', bean: ['子叶'], corn: ['子叶'], hint: '子叶：菜豆两片，玉米一片' },
  { name: '胚乳', bean: [], corn: ['胚乳'], hint: '胚乳：储存营养，遇碘变蓝' },
  // …
];
// 两个模式各一套步骤：认识结构第 1 步总览、最后比较（sum 是结论，进这一步时遮住）；考一考一步一题
var STEPS = [
  [{ hint: '点种子的结构，看名称和作用' }].concat(INFO, [{ hint: '比较：营养储存在哪里', sum: ['菜豆 / 玉米', '子叶 / 胚乳'] }]),
  [['corn', '胚乳'], ['bean', '子叶']].map(function (q) { return { hint: '点出' + seedName(q[0]) + '的' + q[1], quiz: q }; }),
];
var INIT = { mode: 0, step: 0, found: [], wrong: null };
// current()：当前这一步；answered()：这一题已答对；focusOf(type)：这一步在这张图上的结构名称；stepOf(type, 名称)：结构属于第几步

function draw() {
  scene.textContent = '';
  var quiz = state.mode === 1, st = current();
  // … 用 fit() 的 area 算两张图的缩放 s 和横坐标 xs，名称标在右侧
  SEEDS.forEach(function (sd, i) {
    var focus = focusOf(sd.type), hidden = [];
    if (quiz) ['种皮', '果皮和种皮', '胚芽', '胚轴', '胚根', '子叶', '胚乳'].forEach(function (n) {
      if (state.found.indexOf(sd.type + ':' + n) < 0) hidden.push(n);   // 没答对的名称换成空白框
    });
    var r = seed(scene, xs[i], cy, { type: sd.type, scale: s, labels: 'right', highlight: focus, hidden: hidden });
    var lit = [];
    focus.forEach(function (n) { lit = lit.concat((r.groups[n] || []).concat([n])); });
    for (var n in r.parts) {
      if (r.groups[n]) continue;   // 组（胚）的元素就是成员的元素，只按成员绑一次
      var p = r.parts[n], els = p.els.concat(p.label ? [p.label] : []);
      els.forEach(function (el) {
        if (!quiz && lit.length && lit.indexOf(n) < 0) el.classList.add('bd-dim');
        if (quiz && state.wrong === sd.type + ':' + n) el.classList.add('bd-bio-alert');
        el.addEventListener('click', pick.bind(null, sd.type, n));
      });
    }
  });
  $('rc').style.display = st.sum ? '' : 'none';   // 结论读数只在比较那一步出现
  // … 对错反馈
}

// 认识时跳到讲这个结构的那一步；考一考时判对错
function pick(type, name) {
  if (state.mode === 0) { stepBar.go(stepOf(type, name)); return; }
  if (answered()) return;
  var q = current().quiz;
  if (type === q[0] && name === q[1]) { state.found.push(q.join(':')); state.wrong = null; }
  else state.wrong = type + ':' + name;
  draw();
}

// 每个模式一套步骤，换模式时 set() 换成这个模式的步骤，回到第 1 步
var stepBar = stepper($('prev'), $('next'), $('hint'), STEPS[0], function (i) {
  state.step = i; state.wrong = null;
  if (STEPS[state.mode][i].sum) $('rc').classList.add('bd-covered');   // 结论先遮住，老师点读数揭开
  draw();
});
coverable($('rc'));
function setMode(i) { state.mode = i; stepBar.set(STEPS[i]); }
toggles($('mode'), setMode);
```

- 两张图上同名的结构由同一步点亮，`INFO` 里分别写出两张图上的名称：玉米最外层叫「果皮和种皮」，菜豆叫「种皮」，名称不一样也是同一步。
- 绑点击时跳过组名（`r.groups`），只绑成员。组的元素就是成员的元素，按组再绑一次，点一下会触发两次。
- 每步的一句写结构名称和作用；两张图的异同由高亮看出（玉米有胚乳，菜豆没有），不另写成段说明。比较的结论放在遮住的读数里，老师揭开。
- 考一考一步一题，题目就是这一步的一句；上一步 / 下一步换题，答对的名称留在图上。
- 点错时给结构加 `bd-bio-alert`，反馈写「这是玉米种子的胚芽，再找找」，说出点中的是什么，不只写「错」。

### 同一张结构图上认结构、播过程、换一层看

适合：学生先认出器官的结构，再看它怎样工作，最后放到上一层系统里看（心脏 → 心脏工作 → 血液循环；呼吸系统 → 呼吸运动 → 肺泡）。

```js
var INIT = { mode: 0, t: 0, step: 0 };   // mode 0 结构 / 1 心脏工作 / 2 血液循环；t 秒；step 当前步
var BEAT = 3;   // 放慢后一次心跳 3 s
// 三个模式各一套步骤。parts：这一步亮起的结构；sum：结论，进这一步时遮住；flow、blood：血液循环只让这一条途径流动、血液的变化
var STEPS = [
  [{ hint: '点结构或名称，看它的作用', parts: [] }, { hint: '右心房：接收上、下腔静脉的血', parts: ['右心房'] }, /* … 各结构 */
    { hint: '看四个腔：左右两侧不相通', parts: ['左心房', '左心室', '右心房', '右心室'], sum: ['心脏', '输送血液的泵'] }],
  [{ hint: '看血液由心房流进心室', parts: ['左心房', '右心房', '房室瓣'] }, /* … 心室收缩、全心舒张 */
    { hint: '看瓣膜开闭：血液怎样流', parts: [], sum: ['血流方向', '心房 → 心室 → 动脉'] }],
  [{ hint: '体循环：从左心室到右心房', flow: 'systemic', blood: '动脉血 → 静脉血', parts: [/* 经过的结构 */] }, /* … 肺循环 */
    { hint: '看两条途径在哪里连通', parts: [], sum: ['两条途径', '在心脏处连通'] }],
];
function model(st) { return { phase: (st.t % BEAT) / BEAT, cells: st.t / 9 }; }

// focus 以外的结构淡出；点结构或名称调 onPick
function wire(r, focus, onPick) {
  Object.keys(r.parts).forEach(function (n) {
    var p = r.parts[n];
    p.els.concat(p.label ? [p.label] : []).forEach(function (el) {
      if (focus.length && focus.indexOf(n) < 0) el.classList.add('bd-dim');
      if (onPick) el.addEventListener('click', function () { onPick(n); });
    });
  });
}

function draw() {
  scene.textContent = '';
  var m = model(state), st = STEPS[state.mode][state.step], focus = st.parts;
  var a = fit(svg, [0, 0, 1, 1], { yUp: false, pad: 0 }).area, r, s, H = a.h - 56;   // 底部留出左下角说明的一行
  var side = 260;   // 名称在两侧各约 260
  if (state.mode === 0) {
    s = Math.min((H - 24) / 684, (a.w - 2 * side - 48) / 540, 1.3);
    r = heart(scene, a.x + a.w / 2, a.y + (H - 684 * s) / 2 + 384 * s, { scale: s, labels: true, highlight: focus });
    wire(r, focus, pick);
  } else if (state.mode === 1) {
    s = Math.min((H - 24) / 574, (a.w - 2 * side - 48) / 506, 1.4);
    r = heartBeat(scene, a.x + a.w / 2, a.y + (H - 574 * s) / 2 + 300 * s, { scale: s, phase: m.phase, labels: ['左心房', '左心室', '右心房', '右心室', '房室瓣', '动脉瓣'], highlight: focus });
    wire(r, [], null);   // 只加光圈，不淡出
    // … 读数：r.stage（阶段）、r.valves（房室瓣、动脉瓣开闭）
  } else {
    s = Math.min((H - 24) / 998, (a.w - 2 * side - 48) / 600);
    r = bloodCirculation(scene, a.x + a.w / 2, a.y + (H - 998 * s) / 2 + 596 * s, { scale: s, t: m.cells, flow: st.flow || 'both', labels: true, highlight: focus });
    wire(r, focus, null);
  }
  $('rc').style.display = st.sum ? '' : 'none';   // 结论读数只在 sum 那一步出现
  $('player').style.display = state.mode === 0 ? 'none' : '';
}

var player = playback($('play'), $('t'), function (t) { state.t = t; draw(); }, 1);
function setTime(t) { player.pause(); $('t').value = t; state.t = t; }
// 每个模式一套步骤，换模式时 set() 换成这个模式的步骤，回到第 1 步；心脏工作每一步把时间拨到这个阶段的中点
var stepBar = stepper($('prev'), $('next'), $('hint'), STEPS[0], function (i) {
  state.step = i;
  if (state.mode === 1 && i < 3) setTime((i + 0.5) * BEAT / 3);
  if (STEPS[state.mode][i].sum) $('rc').classList.add('bd-covered');   // 结论先遮住，老师点读数揭开
  draw();
});
coverable($('rc'));
function setMode(i) { state.mode = i; player.pause(); stepBar.set(STEPS[i]); }
function pick(name) { stepBar.go(stepOf(name)); }   // 跳到讲这个结构的那一步
toggles($('mode'), setMode);
```

- 三个模式用同一个 `state.t` 和播放器，切换模式时暂停，换成这个模式的步骤并回到第 1 步，避免停在另一张图的步骤上。
- 停在过程的某一步时，用 `setTime` 把时间拨到这个阶段的中点，并暂停播放。只改 `state.step` 的话，画面仍在播放，和这一步对不上。
- 心脏工作示意、肺泡图是叠出来的图，`wire(r, [], null)` 不淡出，只靠 `highlight` 光圈。
- 每个模式的左下角说明各写一句：颜色表示含氧多少；动作放慢、阶段画成等长；血管长短不按比例。
