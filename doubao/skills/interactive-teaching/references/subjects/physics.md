# 物理

物理页用到的电学、电与磁、力学、光学、热学、声学器材函数，以及电路实验和光路作图的写法片段。页面从外壳 `stage.html` 或 `stage-problem.html` 写起，器材的加载方式和通用约定见 [器材](../instruments.md)。

## 器材

### electric.js：电学

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `meter` | 电流表、电压表（按教材：滚花接线柱，负接线柱银色、两个正接线柱红色，接哪个量程看导线；A、V 居中写在指针轴上方，带下划线；调零螺丝在指针轴下方的梯形窗里） | 表壳中心 | `kind` 'A' / 'V'，`range`（A：0.6 / 3；V：3 / 15），`value`，`size`（'small' 为 240×256，只写接入量程的数字），`key`（同页几只表时区分，指针从上次示数摆过去） | `terminals {neg, small, big}`，`over`，`reversed` |
| `battery` | 电池盒（1–4 节，金色干电池印 ⊕；接线柱横装在盒两端面，正红负银，不写「+」「−」） | 盒中心（也是接线柱高度） | `cells`，`vertical` | `terminals {pos, neg}` |
| `knifeSwitch` | 闸刀开关 | 底座中心 | `closed`，`vertical` | `terminals {a, b}`，`handle`（放拖动点） |
| `resistor` | 定值电阻（绕线瓷管、卡箍、接线片、支脚） | 瓷管中心 | `label`（'10 Ω'） | `terminals {a, b}`：接线片的孔，在 (x ± 129, y − 51)，不与中心同高 |
| `rheostat` | 滑动变阻器（A、B 是瓷管两端的红接线柱，C、D 是支架外侧的滚花螺母） | 瓷管中心 | `t`（0 在 A 端，1 在 B 端） | `terminals {A, B, C, D}`，`slider`，`range`（滑片行程 x ± 170；线圈两端在 x ± 184，行程两头各收 14，让簧片始终压在线圈上） |
| `bulb` | 小灯泡（玻璃泡、灯丝中心在 (x, y − 100)，页面放在灯泡上的点击区用这个点） | 底板中心 | `brightness`（0 不亮，1 正常，>1 超额定电压） | `terminals {a, b}`（x ± 95，与 y 同高），`over` |
| `wire` | 导线 | 起点 | `points`（直角拐点），`dots`（连接点序号，0 是起点），`flow`（电流流动的点：电流 ÷ 电流表量程，0 停住，不写不画） | `points` |
| `symbol` | 电路图符号 | 符号中心 | `kind`：cell、battery、switch、resistor、rheostat、bulb、ammeter、voltmeter、motor；`vertical`，`cells`，`closed`，`t` | `terminals`，与实物同名 |

切换「实物图 / 电路图」时只换绘图函数，连线代码用同一组 `terminals`。电表符号的 `small`、`big` 是同一个「+」端。

`flow` 的点按折线顺序走，速度随电流变，开关断开时停住。折线从电源正极一侧画向负极一侧（教材的电流方向）；只给串联主路的导线加，电压表支路不加。

**电路版面**（写法见下文「切换实物图和电路图，边操作边记数据」）：实物元件尺寸固定（变阻器宽 568、电池盒 2 节宽 388、电表 300），随手摆一定挤，按下面的规则放：

- 实物图里电表用 `size: 'small'`。只有单独看表盘、练读数时才用默认大小。
- 伏安法电路：下排放电源、开关、变阻器，上排放电流表、待测元件，电压表放在待测元件正上方。数据表放右栏，宽 340 左右；I–U 图放在电压表右边、变阻器上方的空处。
- 所有元件画在一个设计坐标组里（伏安法实物图约 1760×800），整组按 `fit` 的 `unit` 缩放；不要只按比例改位置、元件不缩，那样 4:3 下元件会互相压住。图上文字画在缩放组外面，位置按元件坐标换算，字号不随电路缩小。
- 导线横平竖直，只走元件之间的空隙，不穿过元件外框和文字。并联的电压表从接线柱向下拐一次再接到待测元件两端。变阻器 A、B 从外侧水平引出，C、D 向上引出。实物电流表的「+」接线柱在右，接在电流从右向左流的导线上；导线从表下方接到「−」和所用量程的接线柱，不压过另一个量程的接线柱。
- 电路图视图用 `symbol` 画教材图；伏安法实验右栏上面 I–U 图、下面数据表，U、I 读数在标题行。
- I–U 图用 math.js 的 `axes` + `plot`：横轴 U、纵轴 I，`plot(g, A, { rows: state.rows, x: 'U', y: 'I' }, …)` 与数据表用同一组 `state.rows`，点「记录」时表和图一起更新；两组以上加 `fit: 'origin'`，开关闭合时用 `mark(…, { open: true })` 标出当前的 (U, I)。
- 滑片用 `handle(..., { axis: 'x' })` 加 `track` 画出滑片行程；开关用只能点的 `handle`，标签写「闭合开关 / 断开开关」，放在开关下方。

### electric-home.js：静电、电能与家庭电路、电磁感应

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `electroscope` | 验电器（金属球、金属杆、绝缘垫、金属箔；箔片张角随电荷量） | 框中心 | `charge`（−1…1，绝对值 1 时每片偏 60°），`signs`（写 + / − 号），`key`，`labels`、`highlight`、`hidden` | `ball`，`top`（带电体接触点；A、B 间的棒用 `rod()` 从 top 画到 top），`ground`，`angle` |
| `energyMeter` | 电能表（单相电度表：5 格计数器，最后一格红框是十分位；转盘窗；铭牌） | 表壳中心 | `value`（kW·h，一位小数），`revs`（默认 600），`current`（默认 '10(20)'），`turns`（转盘圈数，标记随它移动） | `terminals {liveIn, liveOut, neutralIn, neutralOut}`，`disk` |
| `jouleSetup` | 焦耳定律实验装置（两个密闭容器、U 形管、刻度板，电阻丝串联） | 两容器底边连线中点 | `r`（默认 [5, 10]），`shunt`（右容器外并联 5 Ω），`t`（通电时间 0…1，液面高度差 ∝ I²Rt） | `terminals {a, b}`，`rise`，`heat` |
| `householdCircuit` | 家庭电路（结构图：进户线、电能表、总开关、保险盒、火线、零线、插座、开关、电灯、三孔插座、接地线） | 图中心 | `closed`（电灯开关），`wired`（false 时不画支路导线，留给学生连），`ground`，`scale`、`labels`、`highlight`、`hidden` | `parts`，`box`，`live`、`neutral`（纵坐标），`span`，`lit`，`ports {插座, 三孔插座, 开关, 电灯}` |
| `galvanometer` | 灵敏电流计（零刻度在中央，写 G；接线柱 −、+） | 木框中心 | `value`（带正负，从 + 流进向右偏），`max`（满偏，默认 1），`key` | `terminals {neg, pos}`，`over` |

### magnet.js：电与磁

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `magnet` | 条形、蹄形磁体（N 红 S 蓝，写 N、S） | 条形：磁体中心；蹄形：两极端面中心连线的中点 | `shape` 'bar' / 'horseshoe'，`length`，`angle`（条形 N 极朝向 / 蹄形开口朝向，顺时针为正），`flip`（蹄形 N 换到另一臂），`letters` | `N`，`S`（两极端面中心），`field`（给 fieldLines、compassNeedle），`box` |
| `fieldLines` | 磁感线（外部从 N 到 S，中点一个箭头；疏密按磁通量）或铁屑分布 | 区域中心 | `source`（magnet()、solenoid() 的返回值或数组），或 `magnets`（描述数组，连磁体一起画），`count`，`width`，`height`，`filings`，`arrows` | `lines`，`dir(x, y)`（该点磁场方向），`box` |
| `compassNeedle` | 小磁针：俯视菱形，或架在支架上的侧视（奥斯特实验） | 转轴 | `angle`（N 极方向，顺时针为正），`source` / `magnets`（按该点磁场自动转向），`length`，`stand`，`label` | `angle`，`N`，`S`，`pivot` |
| `solenoid` | 通电螺线管（纸筒、7 匝、两根引线向下；按安培定则定 N 极） | 纸筒轴线中点 | `turns`，`length`，`wind`（1 / -1 绕向），`current`（1 从左引线流进，-1，0），`core`，`poles`，`arrows` | `north`（'left' / 'right' / 'none'），`N`，`S`，`leads {a, b}`，`field`，`box` |
| `electromagnet` | 电磁铁：铁钉绕线圈，钉尖吸起几串曲别针 | 钉帽顶面中心 | `turns`，`current`（A），`core`，`count`（不写按匝数 × 电流算） | `count`，`terminals {a, b}`，`tip` |
| `relay` | 电磁继电器的构造（结构图：衔铁、弹簧、电磁铁、触点） | 底座上表面中点 | `on`（通电时 B 接 C，断电时 B 接 A），`scale`，`labels`，`highlight`，`hidden` | `parts`，`box`，`terminals {A, B, C, D, E}`，`on` |
| `conductorInField` | 磁场中的导体 ab（立体：上 N 下 S 两极块、竖直磁感线） | 两极之间、极块正面中线上 | `mode` 'force' / 'induce'，`current`，`move`（'forward' / 'back' / 'up' / 'down' / 'left' / 'right' / 'none'），`closed`，`flip`，`offset`，`rails`，`scale` | `force`，`current`（1 为 a→b），`cutting`，`terminals {a, b}`，`rod` |
| `motorCoil` | 直流电动机原理（结构图：凹面磁极、线圈 abcd、换向器 E/F、电刷 A/B） | 转轴前端 | `angle`（0 为线圈水平、ab 靠 S 极；90 为平衡位置），`commutator`，`current`，`flip`，`scale`，`labels`，`highlight`，`hidden` | `current`，`torque`（'cw' / 'ccw' / 'none'），`balance`，`terminals {pos, neg}`，`parts`，`box` |

### mechanics.js：力学与长度

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `ruler` | 刻度尺（透明塑料），分度值 1 mm | 0 刻度线与上边缘交点 | `length`（cm），`unit`（px/cm，默认 60） | `x(cm)` |
| `stopwatch` | 停表：大盘 30 s 一圈、分度值 0.1 s，外圈黑字 2…30、内圈红字 31…59；小盘 0–15 min | 大表盘中心 | `value`（s） | `crown`，`over` |
| `springScale` | 弹簧测力计 0–5 N，分度值 0.2 N | 拉环顶点 | `value`（N），`max`，`minor`，`height` | `ring`，`hook`，`over`，`under` |
| `spring` | 弹簧 | 固定端 | `length`，`angle`（默认 90 向下），`coils`，`radius` | `end` |
| `balance` | 托盘天平，游码 0–5 g、分度值 0.2 g；分度盘在支点上方，指针向上指 | 底座底边中点（支点在其上方 220） | `tilt`（正值右盘下沉），`rider`（g），`labels`（true 或名称数组：游码、分度盘、指针、横梁、平衡螺母、标尺），`highlight`，`hidden` | `leftPan`，`rightPan`，`rider`，`riderX(g)` |
| `weights` | 钩码，每个 50 g | 最上挂点 | `count` | `top`，`bottom` |
| `pulley` | 定滑轮 / 动滑轮 | 轮轴 | `radius`，`fixed` | `axle`，`left`，`right`，`hook` |
| `lever` | 杠杆 | 支点 | `units`，`unit`，`angle` | `holes(i)`（i 取 −units…units），`pivot` |
| `trolley` | 小车 | 两轮着地点中点 | `angle`（斜面倾角） | `front`，`back`，`top` |

弹簧测力计挂钩随示数下移，满量程比零点低 `height`，页面放在实验区上部。

### measure.js：测量实验装置

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `incline` | 测平均速度的斜面：长板带路程刻度，右端垫木块，金属片，小车车头朝下坡 | 长板低端着桌面的点 | `length`（cm，默认 100），`unit`（px/cm，默认 12），`height`（木块垫高，cm，默认 6），`plate`（金属片位置，cm；null 不画），`car`（车头位置，cm；false 不画），`ticks`，`table` | `at(cm)`，`angle`，`bottom`，`top`，`plate`，`car {front, back, top}`，`hit` |
| `weightBox` | 砝码盒（100、50、20、20、10、5 g）和镊子 | 盒子前侧板底边中点 | `taken`（夹出的砝码），`pan`（balance 的 `rightPan`，把夹出的砝码摆进盘里），`tweezers`（镊子尖位置），`hold`（镊子夹着的砝码） | `slots`，`onPan [{mass, top}]`，`total`，`tweezers` |
| `immersedSolid` | 量筒排水法测固体体积：细线系住的石块放进量筒里的水中 | 量筒底座底面中心 | `capacity`（默认 100），`water`（V1，mL，默认 50），`solid`（cm³，默认 10），`drop`（0 悬在水面上方…1 沉底），`thread`，`height` | `reading`，`volume`，`immersed`，`stone`，`thread`，`over` |

### optics.js：光学

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `ray` | 光线 | 起点 | `points`，`virtual`（细一级的虚线、无箭头），`cls`（颜色类，默认 'bd-observe'），`arrowAt`，`focus`（false 时细线小箭头） | `end` |
| `objectArrow` | 光路图里的物体 AB、像 A′B′ | 主光轴上的脚点 | `height`（正值向上，倒立传负值），`virtual`（虚像：箭杆画成虚线，箭头仍实心），`cls`（像传 'bd-compare'），`label` | `tip`，`foot` |
| `lensRays` | 透镜三条特殊光线 | 光心 | `type`，`f`，`object`（物体顶端），`image`（像顶端，由 model 算出），`height`（透镜高，打在镜体外的第 ③ 条不画），`extent`，`rays` | `hits` |
| `lens` | 凸透镜 / 凹透镜 | 光心 | `type`，`height`，`f`（px），`schematic`，`showFoci`，`axis [x0, x1]` | `center`，`F [左, 右]`，`F2`，`top`，`bottom` |
| `planeMirror` | 平面镜，背面画斜线 | 镜面中点 | `length`，`angle`，`side` | `a`，`b`，`normal(t) → {point, dir}` |
| `candle` | 蜡烛 | 底面中心 | `height`，`flame`（火焰高，默认 70；光具座实验取 100 以上） | `tip`（物体顶端），`flame`，`top` |
| `lightScreen` | 光屏 | 屏板底边中心 | `height`，`image {y, h, sharp}`（画正面和烛焰的像，h 为负表示倒立），或侧视光斑 `spot {y, r, sharp}` | `center`，`top`，`bottom`，`off`（像不完整） |
| `opticalBench` | 光具座，分度值 1 cm | 0 cm 与导轨上边缘交点 | `length`（cm），`unit`（px/cm，默认 12） | `x(cm)`，`cm(px)` |
| `holder` | 光具座支架（立杆、套环、圆底座） | 底座在导轨上的位置 | `height`（不足 60 时不画上端套筒） | `top` |
| `prism` | 三棱镜，可画色散 | 三角形中心 | `size`，`angle`，`spectrum {from, x, top, bottom}` | `vertices` |
| `eye` | 观察者的眼睛（侧面线描符号） | 瞳孔中心的高度、眼睛前后的中点 | `dir` 'left' / 'right' | `pupil`（瞳孔前缘） |
| `angleMark` | 角弧和角度标签 | 角的顶点 | `a`、`b`（两条边上各一点：光线上的点、法线上的点），`label`（'i = 40°'），`cls`（与光线同色，默认 'bd-observe'），`r`（弧半径，默认 64） | `deg`，`label`（标签中心），`radius` |
| `laser` | 激光笔 | 出光口 | `angle`（出光方向，度，逆时针为正） | `tip`，`grip`（放拖动点） |

透镜成像分两种画面，不要混在一张图里：
- **光路图**：`lens` + `objectArrow` 画物体和像 + `lensRays` 画三条特殊光线。物体高取透镜高的 1/4 到 1/3，一屏只画一张图，f 取 160–200，像才看得清。
- **光具座实验**：`opticalBench` + `holder` + `candle`（`flame` ≥ 100）+ `lens` + `lightScreen`（`image` 画屏上倒立的烛焰）。实验图不画光线。

**反射、折射光路**（写法见下文「先做实验，再让学生作图，页面判对错」）：`planeMirror` 给法线方向，激光笔出光口对准入射点，光束用 `ray()` 从 `tip` 画到入射点。先画「法线」「入射光线」「反射光线」这些文字，再画 `angleMark`，角度标签才会避开它们；同一个 `parent` 里的几个角度标签互相避开，角太小时引线到角外。拖动点放在激光笔的 `grip` 上（`ring`），不放在入射点。

作图题用 `components.js` 的 `drawRay`（不在器材文件里，因为它绑事件）：学生从入射点拖出法线、反射光线，组件吸附到入射点和法线方向，返回与法线的夹角和在法线哪一侧，页面判「法线与镜面垂直」「两线分居法线两侧」「反射角等于入射角」，写在左下角 `.bd-note`，对错同时用图标、颜色和文字。用法见 [组件](../components.md)。

像的位置和大小由页面的 `model(state)` 按 1/u + 1/v = 1/f 算出（v < 0 是虚像，像高 = 物高 × (−v / u)），再传给 `lensRays`、`objectArrow`、`lightScreen`。教材两侧焦点都标 F、二倍焦距点标 2F、光心标 O，字母标在点的左下方。

### optics-lab.js：光学实验

第一行 `@requires` 写了 optics.js，拼入时 `inline.py` 自动带上。

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `mediumBoundary` | 两种介质的界面（水面、玻璃、玻璃砖） | 入射点 O | `medium`（'water' / 'glass'），`shape`（'surface' / 'block'），`angle`，`from`（'air' / 'medium'），`object`（水中物点，画虚像），`n`，`width`，`height`，`depth`，`angles`（true / 'value' / false），`labels`，`highlight` | `parts`，`box`，`O`，`i`，`r`，`start`，`end`，`exit`（玻璃砖出射点），`image`，`total`（全反射） |
| `reflectionBoard` | 探究光的反射：平面镜上可折转的纸板 ENF（斜视） | 入射点 O（纸板底边中点） | `angle`，`fold`（NOF 向后折转，度），`reverse`（光路可逆），`width`，`height`，`laser`，`angles`，`labels`，`highlight` | `parts`，`box`，`O`，`N`，`start`，`end`，`shown`（反射光画在纸板上） |
| `glassPlate` | 探究平面镜成像：白纸、玻璃板、蜡烛 A 和 B（斜视） | 玻璃板底边中点 | `a`、`ax`（蜡烛 A 的距离和左右位置），`b`、`bx`（蜡烛 B），`tilt`（玻璃板倾斜，度），`screen`（像的位置放光屏），`marks`，`width`，`height`，`labels`，`highlight` | `parts`，`box`，`A`，`B`，`image`，`u`，`v`，`match`（B 与像重合） |
| `visionCorrection` | 近视眼、远视眼及其矫正（简化眼球） | 眼球中心 | `type`（'normal' / 'myopia' / 'hyperopia'），`object`（'far' / 'near'），`glasses`（加凹透镜或凸透镜，焦距自动算），`size`（眼球半径），`labels`，`highlight`，`hidden` | `parts`，`box`，`focus`，`retina`，`state`（'on' / 'front' / 'behind'） |

### heat.js：热学实验与热机

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `boilingWater` | 观察水沸腾的装置：铁架台、陶土网、烧杯盖硬纸板，温度计用细线挂着插进水里，酒精灯加热（约 360×960，实验区放不下给 `scale`） | 铁架台底座底面中心 | `temp`（°C，默认 90），`bp`（沸点，默认 100），`lit`（默认 true），`lid`（硬纸板，默认 true），`t`（0…1 气泡、白气上升的相位），`scale` | `boiling`，`reading`，`bulb`，`surface`，`rim`，`gauze`，`flame`，`vent`，`clamp` |
| `engine` | 四冲程汽油机剖面（结构图，scale 1 约 525×1020）：汽缸、进气门、排气门、火花塞（柴油机为喷油嘴）、活塞、连杆、曲轴 | 曲轴中心 | `angle`（0…720°，0 是吸气冲程开始），`stroke`（'吸气' / '压缩' / '做功' / '排气'），`diesel`，`arrows`（默认 true），`scale`，`highlight`，`hidden`，`labels` | `parts`，`box`，`angle`，`stroke`，`valves {进气门, 排气门}`，`energy`（压缩、做功冲程才有），`piston`，`pin` |

### sound.js：声现象

| 函数 | 器材 | 锚点 | opts | 返回 |
| --- | --- | --- | --- | --- |
| `tuningFork` | 音叉，可带共鸣箱、橡皮锤、悬挂的乒乓球 | 共鸣箱底边中点（不带箱时是叉柄下端） | `box`（默认 true），`freq`（写在铭牌上），`amplitude`（0…1），`t`（振动相位），`ball`（乒乓球摆角，度），`hammer` | `base`，`tips {left, right}`，`ball`，`pivot`（放铁架台的铁夹），`contact` |
| `waveform` | 示波器方格屏上的声音波形，10×8 格 | 屏幕左上角 | `kind`（'fork' / 'piano' / 'flute' / 'noise'），`periods`（屏内周期数，表示音调，默认 4.3），`amp`（0…1，表示响度），`cell`（默认 40），`t`，`label`，`cls` | `box`，`mid`，`period` |

比较音调、响度、音色时并排画几屏：`periods` 相同表示音调相同，`amp` 相同表示响度相同，`kind` 不同表示音色不同。

## 写法

片段摘自能运行的页面，`// …` 处省略了与这种写法无关的代码。课题数据只留一两项，换成本课的数据和 model。

### 切换实物图和电路图，边操作边记数据

适合：学生在同一套电路上改接法、改测量位置，读电表示数，记进表格后比较几组数据。

```js
var E = 3, RANGE = 0.6, MAX_ROWS = 3;
var SPEC = [{ name: '甲', R: 10 }, { name: '乙', R: 12 }, { name: '丙', R: 15 }];
var INIT = { view: 0, mode: 0, closed: false, at: 'A', l1: 0, l2: 1 };
function model(s) {
  var r1 = SPEC[s.l1].R, r2 = SPEC[s.l2].R, i1 = 0, i2 = 0;
  if (s.closed && s.mode === 0) i1 = i2 = E / (r1 + r2);
  if (s.closed && s.mode === 1) { i1 = E / r1; i2 = E / r2; }
  var at = s.mode === 0 ? { A: i1, B: i1, C: i1 } : { A: i1, B: i2, C: i1 + i2 };
  return { i1: i1, i2: i2, main: s.mode === 0 ? i1 : i1 + i2, read: +at[s.at].toFixed(2) };
}
// 开关只能点；A、B、C 三处点一下把电流表接到这里
var knife = handle(svg, 'subject', null, function () { state.closed = !state.closed; draw(); }, { label: '闭合开关', ring: true });
var slots = {};
['A', 'B', 'C'].forEach(function (k) { slots[k] = handle(svg, 'observe', null, function () { state.at = k; draw(); }); });
// 电路画在设计坐标 W×H 里，整组按 unit 缩放；数据表和图上文字不缩放
function frame() {
  var a = fit(svg, [0, 0, W, H], { yUp: false, pad: 24 }).area;
  var L = fit(svg, [0, 0, W, H], { yUp: false, pad: 24, area: { w: (a.w - TW - 48) / a.w } });   // 右栏留给数据表
  var u = L.unit, ox = L.X(0), oy = L.Y(0);
  var g = svgEl(scene, 'g', { transform: 'translate(' + ox + ',' + oy + ') scale(' + u + ')' });
  return { g: g, u: u, table: [a.x + a.w - TW - 24, a.y + 96], P: function (x, y) { return [ox + x * u, oy + y * u]; } };
}
function path(g, pts, flow) { wire(g, pts[0][0], pts[0][1], { points: pts.slice(1), flow: flow }); }
function draw() {
  var m = model(state);
  scene.textContent = '';
  T = frame();
  var g = T.g, real = state.view === 0, put = {};
  // 实物图和电路图只换绘图函数，导线用同一组 terminals
  var bat = real ? battery(g, 250, YB, { cells: 2 }).terminals : symbol(g, 250, YB, { kind: 'battery', cells: 2 }).terminals;
  var sw = real ? knifeSwitch(g, 1100, YB, { closed: state.closed }) : { terminals: symbol(g, 1100, YB, { kind: 'switch', closed: state.closed }).terminals, handle: [1100, YB - 24] };
  path(g, [bat.pos, sw.terminals.a], m.main / RANGE);   // flow = 电流 ÷ 量程，开关断开时为 0
  // …（电流表只画在 state.at 那一处）
  // var t = meter(g, x, y - 138, { kind: 'A', range: RANGE, value: m.read, size: 'small', key: 'am' }).terminals;
  drawTable(T.table[0], T.table[1], m);   // 表下的「记录」把 m.read 写进 state.rows[state.mode]
  // 点击区在 svg 末尾，按设计坐标换算到 viewBox；put 是画元件时记下的 A、B、C 和灯泡位置
  ['A', 'B', 'C'].forEach(function (k) {
    var p = T.P(put[k][0], put[k][1]);
    slots[k].at(p[0], p[1]);
    slots[k].el.style.display = k === state.at ? 'none' : '';
  });
  var kn = T.P(sw.handle[0], sw.handle[1]), c = T.P(1100, YB + 30);
  knife.at(kn[0], kn[1]);
  knife.label(state.closed ? '断开开关' : '闭合开关', c[0] - kn[0], c[1] - kn[1] + 56);
}
toggles($('view'), function (i) { state.view = i; draw(); });
var setMode = toggles($('mode'), function (i) { state.mode = i; state.at = 'A'; draw(); });
var STEPS = [
  { hint: '先猜：三处电流有什么关系' },
  { hint: '串联：A、B、C 各测一次并记录', mode: 0 },
  { hint: '并联：支路和干路各测一次', mode: 1 },
  // …
];
stepper($('prev'), $('next'), $('hint'), STEPS, function (i) {   // 第 2、3 步切到对应接法
  var mode = STEPS[i].mode;
  if (mode != null && state.mode !== mode) setMode(mode); else draw();
});
```

- 数据记在 `state.rows`，每种接法一份。表格、图像都从这一份数据画，「记录」只改数据再 `draw()`，几处才不会对不上。
- 电流表、开关、灯泡这些点选位置画在图上，不放进控件行；控件行只放视图、接法这类全局切换和上一步 / 下一步。
- `wire` 的折线按电流方向画，从电源正极一侧走向负极一侧；电流表只接在电流从「+」流入的方向上，否则指针反偏。
- 示数由 model 算出后取到电表的分度值，表格和读数用同一个 `m.read`。

### 先做实验，再让学生作图，页面判对错

适合：学生先拖器材观察光线和角度怎样变，再自己画出法线和光线，页面指出错在哪。

```js
var I_MAX = 80, TASK_I = 45, TOL = 6, O = [800, 520], R_OUT = 340;
var MEDIA = [{ name: '水', n: 1.33 }, { name: '玻璃', n: 1.5 }];
function refract(i, n) { return Math.asin(Math.sin(i * Math.PI / 180) / n) * 180 / Math.PI; }
function model(s) { return { i: s.i, g: refract(s.i, MEDIA[s.medium].n), medium: MEDIA[s.medium] }; }
// 拖激光笔：指针相对 O 的方向就是入射角
var laserDrag = handle(svg, 'observe', function (x, y) {
  var p = T.inv(x, y), deg = Math.atan2(O[0] - p[0], O[1] - p[1]) * 180 / Math.PI;
  state.i = Math.max(0, Math.min(I_MAX, Math.round(deg)));
  draw();
}, null, { ring: true });
// 作图：学生从 O 拖出线，松手后判定
var pen = drawRay(svg, {
  onMove: function (r) { state.preview = toDesign(r); draw(); },
  onDone: function (r) { state.preview = null; if (r) judge(toDesign(r)); draw(); },
});
// 设计坐标只定位置：点用 P() 换成 viewBox 坐标再画，线宽和字号不随图形缩放
function frame(w, h) {
  var L = fit(svg, [0, 0, w, h], { yUp: false, pad: 24 }), u = L.unit, ox = L.X(0), oy = L.Y(0);
  return { u: u, P: function (p) { return [ox + p[0] * u, oy + p[1] * u]; }, inv: function (x, y) { return [(x - ox) / u, (y - oy) / u]; } };
}
function P(p) { return T.P(p); }
function toDesign(r) { return { from: T.inv(r.from[0], r.from[1]), to: T.inv(r.to[0], r.to[1]), angle: r.angle, side: r.side, onPoint: r.onPoint }; }
// 与法线夹角 deg 的点：side −1 在法线左边（入射一侧），1 在右边；down 为 true 时在界面下方。
function at(deg, len, side, down) { var a = deg * Math.PI / 180; return [O[0] + side * len * Math.sin(a), O[1] + (down ? 1 : -1) * len * Math.cos(a)]; }
function draw() {
  var m = model(state), drawing = state.view === 1;
  // …（读数、左下角反馈）
  scene.textContent = '';
  T = frame(1600, 900);
  var g = scene, o = P(O);
  drawMedium(g, m.medium);
  if (drawing) drawTask(g, m.medium, refract(TASK_I, m.medium.n)); else drawExperiment(g, m);
  pen.at(o, [0, -1]);
  pen.on(drawing && state.step < 2);
  laserDrag.el.style.display = drawing ? 'none' : '';
}
// drawRay 的 angle 从向上的法线量起：射入介质的线 angle > 90°，折射角 = 180° − angle
function judge(r) {
  var med = MEDIA[state.medium], tg = refract(TASK_I, med.n);
  function no(text) { state.feedback = { ok: false, text: text }; }
  if (state.step === 0) { /* 法线：过 O、与界面垂直，对了 state.step = 1 */ return; }
  state.refr = r;
  if (!r.onPoint) return no('折射光线要从入射点 O 射出');
  if (r.angle <= 90) return no('折射光线进入' + med.name + '中，画在界面下方');
  if (r.side === 0) return no('光斜射入' + med.name + '中，传播方向会改变，不沿法线');
  if (r.side !== 1) return no('折射光线和入射光线分居法线两侧');
  var g = 180 - r.angle;
  if (g >= TASK_I) return no('光从空气斜射入' + med.name + '中，折射角小于入射角。现在折射角 ' + g + '°，入射角 ' + TASK_I + '°');
  if (Math.abs(g - tg) > TOL) return no('方向对了，偏折' + (g < tg ? '太多' : '不够') + '：入射角 ' + TASK_I + '° 时' + med.name + '中的折射角约 ' + Math.round(tg) + '°，你画的是 ' + g + '°');
  state.refr = { from: O, to: at(tg, R_OUT, 1, true), angle: 180 - tg, side: 1, onPoint: true };   // 误差内按算出的方向画
  state.step = 2;
  state.feedback = { ok: true, text: '折射光线向法线偏折，折射角约 ' + Math.round(tg) + '°，小于入射角 ' + TASK_I + '°，作图正确' };
}
var selectView = toggles($('view'), function (i) { state.view = i; draw(); });
stepper($('prev'), $('next'), $('hint'), [
  { hint: '认一认法线、入射角和折射角' },
  { hint: '先猜折射角大小，再拖激光笔' },
  { hint: '垂直射入：看光的方向变不变' },
  { hint: '拖大入射角，看折射角怎样变' },
  { hint: '点「玻璃」，比一比偏折多少' },
  { hint: '作图：先画法线，再画折射光线' },
], function (k) {   // 第 3 步入射角拨到 0，第 6 步切到作图
  if (k === 2) state.i = 0;
  if (k === 5) selectView(1); else if (state.view === 1) selectView(0); else draw();
});
```

- 反馈按「先查最基本的错」排序：过不过入射点、在不在对的一侧、角度大小关系、最后才是数值误差。反馈写学生画错的后果，不只写「错」。
- 判定的容差（如 6°）只用来认对；认对之后按 model 算出的方向重画，后面的标角和读数才准确。
- `angleMark` 的两边传延长到画面外的点，角度标签才不会越过光线的延长线；画面缩小时标签仍贴在角旁。
- 实验和作图共用一个入射点 O 和同一套画光线的函数，切换时画面不跳。
