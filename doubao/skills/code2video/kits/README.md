# 积木

统一剧本（film.json）里：`scene.js` 写到 `KIT.xxx` 就自动带上那个积木（流体这类认不出的写进 film.json 的 `kits`）；旧写法在 `build.mjs` 的 `writeFilm({ kits: [...] })` 里写。2D 积木是普通脚本，挂在 `window.KIT`；人体是 ES 模块，`import`；字卡镜头和统一字幕在 `shots.js`（运行时自动带）。不够用就在片子自己的 `scene.js` 里写，不改这里。

| 积木 | 什么时候用 | 完整用法看 |
|---|---|---|
| `cards.js` | 所有片子：字幕、原词字卡、要点、节名、拍点、轨迹箭头、角标 | 各示例 |
| `hands2d.js` | 手工、操作、实验里“有人在做” | `examples/demo-zongzi` |
| `fold3d.js` | 能卷、能折的面（叶子、纸、布），不用 WebGL 的简易 3D | `examples/demo-zongzi` |
| `character2d.js` | 故事片、绘本、低年级科学启蒙的卡通角色和场景 | `examples/story-bear` |
| `human3d` | 跟练片、需要全身动作的示范（要人物模型） | `examples/follow-warmup` |
| `fluid` | 水里墨水、热对流、扩散这类二维流体 | `examples/demo-inversion` |
| `people.js` | Q 版人物（小孩、大人、老人，发型、校服、汉服、白大褂）、方块小人、给物件画脸和胳膊腿（拟人：图标直接写 `icon(ctx, 'tv', x, y, 边长, { face: {…}, limbs: {…} })`，大小自动配好）、室内（窗、钟、书桌、台灯、沙发、床） | `examples/looks-gallery`，文件开头的注释 |
| `icons.js` | 55 个图标：日常物品、电子产品、交通、安全标识、对错问号、学科小件；钟能拨时间，电视、手机能加一张脸 | 同上 |
| `type.js` | 字效：蹦字、打字机、卡拉 OK、竖排、拼音、印章、对话气泡、弹幕、引线标注、荧光笔 | 同上 |
| `fx.js` | 粒子、炸开、粒子聚成字形、沿线流动的光点（电流、血流）、拖尾、放射光、冲击波、分形闪电 | 同上 |
| `nature.js` | 天空、日月、云、星、雨雪、落叶、层叠远山、卡通山坡、水面、草地、树、花、种子发芽长大、雾 | 同上 |
| `paper.js` | 剪纸片、纸卡、撕边纸、纸胶带、白边贴纸、纸纹 | 同上 |
| `bio.js` | 细胞（动物、植物、细菌、红细胞、淋巴）、黏膜上皮（纤毛、黏液、破口）、病毒、吞噬细胞（伸伪足包住）、淋巴细胞、抗体、溶菌酶、毛细血管、磷脂双分子层、DNA、染色体、线粒体、神经元 | 同上 |
| `lab.js` | 烧杯、锥形瓶（瓶口气球）、试管、量筒、酒精灯、滴管、铁架台、显微镜（粗细准焦螺旋可转、可高亮）、天平、弹簧测力计、气泡 | 同上 |
| `phys.js` | 矢量箭头、方块、斜面、小车、弹簧、导线（电荷流动）、电池、灯泡、开关、电阻、电表、磁铁和磁感线、三种波、分子热运动、抛体、圆周运动、水槽、光线、透镜、平面镜、尺寸线 | 同上 |
| `astro.js` | 天文：太阳、八大行星（自转、背光暗面、土星环）、轨道、太阳系俯视、月相和月相一圈、地轴倾斜和四季、日食月食、星空、星座连线、彗星、旋涡星系 | 文件开头的注释；`examples/looks-gallery2` |
| `timeline.js` | 时间轴：年代轴（公元前自动写“前”）、事件、时期色带、整条历史时间轴 `history`、年份滚动数字、拍点网格和播放线 | 同上 |
| `flow.js` | 流程：节点（圆角、药丸、菱形、圆、六边形，可带图标）、自动接边的箭头（可弯、可流动）、步骤链、循环图、树状图、判断分支 | 同上 |
| `ui.js` | 界面：窗口、终端打字、代码（行号、着色、逐字打出、高亮行）、手机、聊天气泡、按钮和鼠标、进度条、通知、弹窗、搜索框、表格、新闻字幕条、滚动快讯、HUD 角框、编曲音轨 | 同上 |
| `chart.js` | 图表：柱状、条形排名、折线、环图、仪表、象形统计、光柱（数据实体化）、数字滚动 | 同上 |
| `music.js` | 乐谱：五线谱、音符、旋律走谱（歌词、当前音高亮）、简谱、钢琴键盘、节拍器 | 同上 |
| `aids.js` | 教具：直尺（量一段标长度）、量角器（角从 0 张开）、圆规画圆、三角板、算盘（拨珠动画）、小棒和小棒捆、十进制方块、分数条和分数圆、数轴跳跃、七巧板（散开到拼好）、钉子板 | 文件开头的注释；`examples/looks-gallery3` |
| `sports.js` | 体育：场地俯视（篮球、足球、羽毛球、排球、乒乓球、400 米跑道）、队员标记、跑位路线、传球弧线、球、计时器、比分牌、队形 | 同上 |
| `pixel.js` | 像素游戏：像素小人和道具（勇者、史莱姆、宝箱、金币、爱心、钥匙、树、房子……）、地图块、像素字、RPG 对话框、血条经验条、命令菜单、关卡横幅 | 同上；配 `pixel` 风格卡最像 |
| `chem.js` | 化学：原子球（按元素配色）、原子结构示意（电子分层转）、常见分子球棍模型、离子、化学式（自动下标、电荷上标）、反应式（箭头上写条件）、周期表格子、离子晶体 | `examples/looks-gallery4` |
| `mech.js` | 机械：齿轮和咬合齿轮组、杠杆（力臂）、定滑轮和动滑轮、四冲程内燃机剖面（按冲程动）、传送带 | 同上 |
| `algo.js` | 算法：数组格子（指针、交换动画）、排序柱、二分查找、栈、队列、链表、二叉树（高亮路径）、图（按访问顺序点亮）、网格（迷宫、动态规划表）、约瑟夫环 | 同上 |
| `section.js` | 地理剖面：地球内部圈层（切开一角、莫霍面和古登堡面）、岩层（断层、褶皱、化石、新老）、森林土壤剖面、地形剖面（地上河、V 形谷、U 形谷）、火山剖面（喷发）、板块边界（张裂、碰撞、俯冲） | 同上 |
| `quiz.js` | 测验：选择题（揭晓时对的变绿打勾、选错的标红）、判断题、填空题、倒计时圆环、对错印章；字卡 `quiz` 也用它 | 同上 |
| `silhouette.js` | 剪影：逆光渐变天和落日、层叠山脊（远淡近浓）、城市天际线（窗灯）、飞鸟（人字队）、树林、骑马的人（旗、矛）、走路的人（拄杖、斗笠、背篓） | 同上 |
| `construct.js` | 作图：坐标系、函数图像一笔笔画出来、尺规作图（垂直平分线、角平分线，分步带圆规）、轨迹（抛物线、椭圆的定义）、傅里叶本轮（方波、锯齿波，可展开成波） | 同上 |
| `comic.js` | 漫画：分格版面（格子依次出现，每格里自己画）、集中线和动感线、拟声大字、旁白框、网点；对话气泡用 `type.bubble` | 同上 |
| `ink.js` | 水墨：毛笔线（起笔重、收笔虚、飞白）、淡墨、泼墨、墨笔集中线、留白的月亮；减笔古人 `figure`（11 种身份：文士、老者、君王、文臣、武将、刺客、仕女、童子、僧、农夫、士兵；9 种姿势：站、走、作揖、指、举剑、张臂怒、长跪、跪坐、伏地；眉眼 5 种情绪；佩剑、拄杖、竹简、笏板、长戟），国风卡上给 `color` 着色 | 文言课文、古代历史故事、古诗配人物 |
| `shanshui.js` | 水墨山水：层叠远山（山脚化进雾里）、主峰（皴笔、苔点）、松树、扁舟和蓑笠翁、亭子、云雾、水纹 | 同上 |
| `iso.js` | 等轴 2.5D：投影、地面网格、方块（三面明暗、从地面升起）、圆柱、小树、小人，`scene` 混着按远近排序；浮空标签、沿路径流动的箭头 | 同上 |
| `annot.js` | 标注：尺寸线、角标（含直角）、等长和平行记号、手绘圈、弯箭头、大括号、虚线框——叠在任何画面上“指给观众看” | 同上 |
| `column.js` | 竖式：加减乘除整数竖式一位位写出来（进位小 1、退位点、部分积、试商落位、余数）；字卡 `column` 也用它 | `examples/solve-demo` |
| `segment.js` | 线段图：一行一条量、按数值定长、段上写字、大括号写总数或问号、平均分几份点亮几份；字卡 `segments` 也用它 | 同上 |
| `rig2d.js` | 图片切部件做骨骼动画（`KIT.rig`）：一张角色图（AI 生成或用户给的）按多边形切成部件、绕关节转，关键帧缓动、周期摆动；白底只抠和边缘连着的部分。积木画不了的角色走这条路，坐标用 `tools/rig-grid.mjs` 出的坐标格图来找 | `examples/kits-batch5` |
| `body2d.js` | 动作人偶（`KIT.body`）：正面、侧面的小人按关节角度摆姿势，22 个常用姿势（上举、侧平举、叉腰、下蹲、弓步、体侧屈、转体、高抬腿、开合跳……）、跟拍子的动作串、八拍计数、多人队形、脚印步法图、动作箭头。不要人体模型，云电脑也能跑 | 同上 |

`character2d.js` 加了 `bird`（麻雀、小鸡、燕子、乌鸦、山雀：扇翅、俯冲、跳、张嘴、炸毛）；`paper.js` 加了 `tear`（沿毛边线撕开、撕波浪线）。

**新积木的共同点：**
- 都画在 `ctx` 上，颜色默认从 `FILM.col()` 取（跟风格卡走），画法跟风格卡的 style 走（剪纸投影 / 平涂细边 / 发光线框 / 同色描边 / 刻线 / 水彩 / 剪影……）。剪影画法只给人物、自然这类点名要它的积木，流程框、气泡、图表照常平涂，字不会糊进黑块。
- 各函数的参数写在每个文件开头的注释里，那就是说明书。
- scene.js 里写到 `KIT.people`、`KIT.bio` 这类名字就自动带上；`people` 会顺带带上 `type` 和 `icons`。
- 自己画的东西也想跟着风格卡变：颜色用 `FILM.col()`（bg、ink、dim、gold 强调色、c1–c4、line），形状用 `FILM.shape(ctx, g => { 描路径 }, 填色)`。

3D 器材（玻璃瓶、气球、液体）没做成积木，照 `examples/demo-balloon/scene.js` 写（three.js 的透光玻璃材质、液面、气球按体积变大）。

## cards（`KIT.cards`）

| 函数 | 用法 |
|---|---|
| `subtitle(ctx, { lines, t, y, size, names })` | 旁白字幕。`lines` 就是 `TL.lines`；`names` 写 `{ cub: '小熊' }` 时前面加角色名 |
| `wordCard(ctx, { word, color, anchor, offset, t, t0, t1 })` | 课文原词字卡：`anchor` 是实物的屏幕坐标 `{x, y}`，在 `t0–t1` 之间弹出、停留、淡出，一条虚线指着实物 |
| `caption(ctx, { main, detail, alpha, y })` | 两行要点框（默认在画面下方 868 像素） |
| `pill(ctx, { text, alpha, y })` | 一行小条（默认在顶部），跟做时放要点 |
| `section(ctx, { label, name, index, total, alpha, tag })` | 左上角“第二节 + 节名 + 进度条”，`tag` 是下面的小标签（如“镜面示范”） |
| `counter(ctx, { text, alpha, accent })` | 右上角小面板，`accent` 为橙色强调（“看示范 · 慢动作”） |
| `beats(ctx, { b, n, alpha, y })` | 下方拍点，`b` 是第几拍（0 是第一拍，可带小数） |
| `trail(ctx, pts, alpha, color)` | 轨迹箭头：一串屏幕点（按时间先后）画成渐显粗线 + 箭头 |
| `burst(ctx, p, u)` | 拍手、碰撞的放射线，`u` 0→1 |
| `star(ctx, x, y, r, a)` | 小星星 |
| `mark(ctx, text)` | 右下角“示意动画” |
| `fade(t, t0, t1, a, b)` | 淡入淡出系数 |

## hands2d（`KIT.hands`）

`hand(ctx, x, y, ang, k, pose, mirror, { spoonRice, skin, sleeve })`
- `pose`：`open`（按）、`grip`（握）、`pinch`（捏）、`spoon`（拿勺）；`(x, y)` 是锚点：捏的指尖、握的指节、按的掌心、勺心。
- `ang` 手指朝向（屏幕角度，0 朝上、顺时针为正）；`k` 缩放（手长约 115·k 像素）；`mirror` 画左手。
- `at(track, t, lerp, ease)`：按关键帧插值，`track = [[时刻, () => 位置, 手势, 朝向, 远近偏移], …]`。
- 3D 场景里：手的锚点放在三维里（跟着叶子、杯子走），投影到屏幕再画，和别的东西一起按远近排序。

## fold3d（`KIT.fold3d`）

- 向量：`v add sub mul dot cross norm vlerp radial rotAxis rotY`。
- `cam = makeCam({ F, cx, cy })`；`cam.set({ elev, dist, target, yaw })`；`cam.proj(p) → { x, y, z }`；`cam.px(z)` 每毫单位多少像素（画线宽、手的大小用）。
- `painter = makePainter()`；`painter.push(z, () => 画)`；`painter.flush()`（远的先画）。
- `sheet(ctx, painter, cam, grid, { colors, veins, edge, edgeAlpha })`：画一张面，`grid[i][j]` 是世界坐标点阵。
- `wrapCone(x, y, isa, { apex, front, layer })`：平面上的点按圆锥展开面卷到圆锥上；`isa = 1/sinα` 从 1（摊平）到约 2.28（绕 1.14 圈）。
- `roundTri(P, m, front, amp)`：横截面从圆变成圆角三角。
- 折盖、掖边这类：先算“折好后的位置”，再从当前位置绕折痕转过去、逐渐贴上（示例的 `lidTarget` / `foldPt`）。

## character2d（`KIT.character2d`）

- `critter(ctx, x, y, s, { species, facing, walk, arms, mouth, eyes, blink, lick, bag, apron, glasses, scarf })`：`species` 是 bear / rabbit / cat / dog / panda；`(x, y)` 是脚底。
- `mouthOf(lines, who, t, fps)`：按配音响度给张嘴程度；`blinkAt(t, seed)`。
- 场景：`sky cloud hills tree flowers`；转场 `circleWipe(ctx, u)`。

## human3d（ES 模块）

```js
import { makeRig } from './kits/human3d/rig.js';
import { makePoses, LEFT, RIGHT } from './kits/human3d/poses.js';
rig = makeRig(gltf.scene);          // 自动认 Mixamo 骨骼名前缀
P = makePoses(rig, FILM);           // 尺寸从模型自己量
rig.pose({ hip, pelvis, chest, head, arms: [左, 右], legs: [左, 右], curl: [左, 右] });
```
- 姿势是世界坐标（米），人面朝 +z，左手在 +x；镜面示范时学生的“左”是 `LEFT = -1`（画面左边）。
- `arms[i] = { hand, pole, palm, dir, elbow? }`：手腕目标、肘的弯曲朝向、掌心朝向、手指方向；给了 `elbow` 就不用 IK（绕肩这种肘走圆的动作）。
- `legs[i] = { ankle, pole, toe: { dir, up } }`：踝目标、膝盖朝向、脚尖方向和脚背朝向。
- 小件：`base()` 立正、`armDown` `armHips`（叉腰）、`legAt`、`shoulderOf` `hipJoint` `kneeOf`（手扶膝盖先算膝盖）、`keyed`（整拍关键姿势、拍间缓动）、`groove`、`bump`、`mixPose`、`transition`（换节：手往外绕）。
- 每节写 `motion(b)`、`demo`、`track`，见 `examples/follow-warmup/scene.js` 的 `SECTIONS`。

## fluid（`EVSIM`，Node 和页面都能用）

`EVSIM.makeSim(mode, seed, P, NX, NY)`：二维水杯里的温度、墨水浓度（Boussinesq 近似：半拉格朗日平流 + 压力投影 + 涡度增强）。`kits/fluid/bake.mjs` 是“先在 Node 里逐帧算好存 PNG”的范例，页面只贴图。参数和两种模式（下热上冷对流、下冷上热分层）的写法见 `examples/demo-inversion`。
