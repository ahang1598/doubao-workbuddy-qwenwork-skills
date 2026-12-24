# 引擎接口（写 custom.js 时查）

> 地图片一般用不到这一篇：画面由剧本生成（`references/story-format.md`）。只有写自定义画面（`custom.js`）时，才查这里的画图函数。自定义函数拿到的 `api` 里有 `MAP`（第 8 节的地图接口）、`at(地名, c)`、`chip(字, x, y, a)`、`IMG`。


引擎是几段普通的浏览器脚本，按顺序加载，函数和常量都是全局的。片子的 `film.html` 由 `tools/story.mjs` 生成（不要手改），结构固定：

```html
<canvas id="c"></canvas>
<script id="timeline" type="application/json">{ …时间轴… }</script>
<script src="mapdata.js"></script>          <!-- 有地图幕时 -->
<script src="engine/core.js"></script>      <!-- 必须 -->
<script src="engine/map.js"></script>       <!-- 有地图幕时 -->
<script src="engine/image.js"></script>     <!-- 图片 -->
<script src="story.data.js"></script>       <!-- 剧本编译结果 window.STORY -->
<script src="custom.js"></script>           <!-- 片子目录里有才加载 -->
<script src="engine/player.js"></script>    <!-- 剧本播放器，最后调用 exposeFilm -->
```

渲染时浏览器是断网的，页面只能读片子目录里的文件：`custom.js` 里不要写网址，图片、字体都放进片子目录、用相对路径（质检会报“页面要访问片子目录以外的地址”）。

## 目录
1. 时间轴字段
2. 全局常量
3. 数学与时间
4. 文字
5. 图元
6. 一帧的骨架
7. exposeFilm 与计算类事实
8. 地图插件 map.js
9. 图片插件 image.js
10. 预览与调试
11. 容易踩的坑

## 1. 时间轴字段

时间轴必须是严格的 JSON（键名加双引号，不能有注释和尾逗号）。画面、配乐、质检都读这一份。

| 字段 | 说明 |
|---|---|
| `title` | 片名，也用作成片文件名 |
| `theme` | `gold` / `ink` / `ice` / `paper` / `blueprint` |
| `size` | `[1920, 1080]`、`[1080, 1920]`、`[1080, 1440]` |
| `duration`、`fps` | 片长（秒）、帧率（30） |
| `drop` | 第一个重拍（片名出现）的时刻 |
| `accents` | 其他重拍时刻的数组，配乐模板会对齐 |
| `subs` | 字幕：`{ "a": 开始, "b": 结束, "zh": 中文, "en": 英文（可省）, "hl": [高亮词] }` |
| `subStyle` | 可选：`{ "en": false, "plate": true, "size": 52, "color": "#…", "hlColor": "#…" }` |
| `layout` | 可选：改写版式，如 `{ "subY": 960, "safe": { "x0": 80 } }` |
| `qa` | 可选：改写质检参数，如 `{ "bg": "#E7DCC3" }`（对比度按这个底色算） |
| `aiLabel` | 可选：`true` 时强制加片头“AI 生成”标识 |
| 其他 | 片子自己的关键时刻（如 `"reveal": 97.5`、`"fire": 87.8`），配乐也能读到 |

## 2. 全局常量

| 名字 | 含义 |
|---|---|
| `TL` | 解析好的时间轴 |
| `W`、`H` | 画布尺寸 |
| `ctx` | 画布 2D 上下文 |
| `LAYOUT` | 版式：`safe` 安全区 `{x0,x1,y0,y1}`、`subX`、`subY`、`enY` 字幕位置、`subSize`、`maxChars` |
| `COL` | 主题配色：`bg` 底色、`ink` 正文、`dim` 次要文字、`gold` 强调色、`goldHi` 亮强调、`goldDeep` 深强调（名字沿用暗金主题，别的主题里不一定是金色） |
| `THEME`、`THEME_NAME` | 当前主题的全部参数 |
| `FONT` | `serif` 宋体、`sans` 苹方、`latin` 西文无衬线、`didot` 西文数字衬线、`bask` 公式用衬线 |
| `PANEL_BG` | `panel()` 卡片的底色，卡片上的字传 `bg: PANEL_BG` |
| `BG`、`VIG` | 主题背景、暗角（离屏画布） |
| `SPR_GOLD`、`SPR_SOFT`、`SPR_ICE`、`SPR_BLUE` | 发光贴图，给 `glow()`、`drawDust()` 用 |
| `DUST`、`GRAIN` | 浮尘粒子表、胶片颗粒贴图 |
| `sx(v)`、`sy(v)`、`sr(v)` | 把按 1920×1080 设计的坐标换到当前画幅 |

## 3. 数学与时间

```js
clamp(x, a = 0, b = 1); lerp(a, b, u); ramp(t, a, b)       // ramp：t 从 a 到 b 时 0→1
sm(u)  eio(u)  eo(u)  eoExpo(u)                              // 缓动：平滑、慢进慢出、快出、指数快出
env(t, a, b, fi = 0.6, fo = 0.6)                             // a 到 b 之间显示，fi 秒淡入、fo 秒淡出，返回 0–1
keyed([[t, v], …], t, ease = eio)                            // 关键帧插值，v 可以是数或数组
rng(seed)                                                    // 带种子的随机数发生器，返回 () => [0,1)
rgba('#E2BE6A', 0.5)  mixHex('#B83D28', '#FFFFFF', 0.45)     // 颜色工具
```

所有动画都写成 t 的函数：`const u = eo(ramp(t, 39.0, 43.2))`，不要累加状态。

## 4. 文字

```js
txt(s, x, y, o)          // 画一段字并登记包围盒，返回 {x, y, w, h}
seq(tokens, cx, y, o)    // 带上标的一串字：[{s:'2'}, {s:'42', sup:true}]；it:true 斜体
richLine(s, hl, cx, y, o)// 整行居中、关键词换强调色（字幕用）
vquote(cols, xRight, yTop, a, size = 42, gap = 56, o)  // 竖排引文，从右往左
advance(s, o)            // 量宽度
measure(s, x, y, o)      // 不画，只算 txt 会登记的包围盒（排版前先量一量）
```

`txt` 的选项：

| 选项 | 说明 |
|---|---|
| `size`、`wt`、`fam`、`style` | 字号（px）、字重、字体（`FONT.*`）、`italic` |
| `color`、`a` | 颜色、不透明度 |
| `align` | `left` / `center` / `right` |
| `ls`、`scale` | 字间距、缩放（缩放后的字号也要 ≥ 28px） |
| `grad` | 用强调色渐变填字（片名、大数字） |
| `glow`、`glowColor` | 发光（模糊半径），颜色默认跟主题 |
| `halo`、`haloW` | 描边衬底：字压在地图、图片上时用，颜色写半透明的底色 |
| `bg` | 字下面有色块时，登记色块颜色，质检按它算对比度，也不再报“压在亮物体上” |
| `role` | 质检分类：`title` 片名、`sub` 字幕、`label` 标注（默认）、`year` 年份、`quote` 引文、`map` 地名、`mark` 标记、`end` 片尾、`decor` 装饰（不参与质检） |
| `group` | 同组的字互相重叠不报错（如一个地名和它下面的“今某地”） |

质检对 `role` 的要求：片尾文字必须用 `end`；只为装饰、允许被压住的大号底字（如淡淡的“42”）用 `decor`。

## 5. 图元

```js
glow(x, y, size, a, spr = SPR_SOFT)            // 叠加发光
drawDust(t, alpha, pull, burst, spr)            // 浮尘；pull 往中心收、burst 从中心炸开
hbar(x, y, len, h, a)                           // 发光的横条（长度、比例）
dashLine(x0, y0, x1, y1, a, dash, w)            // 强调色虚线
line(x0, y0, x1, y1, color, a, w, dash)         // 普通线
arrow(x0, y0, x1, y1, color, a, w = 3.5, head = 14)
roundRect(x, y, w, h, r)                        // 只建路径，自己 fill/stroke
panel(x, y, w, h, a, o)                         // 卡片底板，颜色跟主题；上面的字传 bg: PANEL_BG
seal(chars, x, y, size, a, color, ink)          // 印章（白字红底）
quoteCard(cols, x, y, a, src, sealText, { size }) // 竖排引文卡：卡片 + 印章 + 竖排原文 + 出处，返回 { w, h }
pulse(x, y, t, t0, a, color, r0, r1, dur)       // 脉冲圈：t0 时刻扩散一次（“发生了一件事”）
yearPanel(t, spans, { born, name, x, y })       // 顶部年份框：spans = [[开始, 结束, 年份]]；给 born 就加一行“某某 N 岁（虚岁）”
goldStroke(a, w)                                // 线稿图标的描边样式，之后自己 beginPath/stroke
drawYear(t, A, y0, y1, ta, tb, note, {x, y})    // 左上角年份计数器，从 y0 滚到 y1
shape(id, x, y, w, h, lum)                      // 登记亮物体：字压上去会被质检报出来
makeCanvas(w, h)  radialSprite(stops, size)     // 离屏画布、径向渐变贴图
```

自己画的亮东西（月亮、发光点、火焰）用 `shape()` 登记，质检才知道字有没有压在上面。

## 6. 一帧的骨架

```js
function sceneHook(t) {
  const A = env(t, 0.3, 16.95, 1.0, 0.45);   // 整幕的显隐
  if (A <= 0.003) return;                    // 不在这一幕就直接返回，省时间
  // …画这一幕，所有透明度都乘 A…
}
function render(t) {
  beginFrame();                              // 清空质检登记、复位画布、铺主题背景（可传别的背景画布，或 null）
  sceneHook(t); sceneTitle(t); /* … */ sceneEnd(t);
  counterLayer(t);                           // 跨幕的贯穿元素单独画一次
  drawSubs(t);                               // 字幕（读 TL.subs）
  finishFrame(t);                            // 暗角、颗粒、片头片尾淡入淡出、AI 标识
}
```

`finishFrame(t, o)` 的选项：`vignette`（是否压暗角）、`grain`（颗粒强度）、`fade`（淡入淡出颜色）、`fadeIn`、`fadeOut`（秒）。默认值随主题。

相邻两幕的时间要有 0.5–1 秒重叠，交叉淡化；重叠时两幕都在画，所以贯穿元素不能两幕各画一份。

## 7. exposeFilm 与计算类事实

```js
const FACTS = [
  { say: '第 7 次，1.28 厘米', calc: 1e-4 * 2 ** 7 * 100, shown: '1.28' },             // 按 shown 的小数位数核对
  { say: '第 20 次，约 105 米', calc: 1e-4 * 2 ** 20, shown: '105', approx: 0.05 },     // 约数：允许 5% 相对误差
  { say: '第 42 次增加的厚度等于前 41 次的总和', check: 2 ** 42 - 2 ** 41 === 2 ** 41 }, // 直接给判断
];
exposeFilm(render, { facts: FACTS, sources: MAP.credits, assets: [额外要等的 Promise] });
```

- `shown` 写成字符串（`'1.10'` 才能保留末尾的 0）。
- 画面上的数最好由同一个公式算出来再显示（如《对折到月球》的计数器），从源头上不会写错。
- `sources` 是这部片子用到的数据来源（地图片传 `MAP.credits`），写进交付说明，画面上不显示。
- 引擎暴露给工具的接口：`__frame(t)` 出一帧、`__qa(t)` 出一帧的文字和亮物体登记、`__meta()` 画幅和事实、`__contact(times)` 拼板、`__ready` 素材加载完成。

## 8. 地图插件 map.js

`mapdata.js` 由 `tools/map/pack_map.mjs` 生成（见 `maps.md`），坐标是 Web 墨卡托世界像素 `X, Y`。

```js
const MAP = makeMap(window.MAPDATA, {
  labels: { yiling: [-14, -14, 'right'] },            // 地名标签偏移与对齐，默认 [0, -18, 'center']
  view: { x0, x1, y0, y1 },                           // 地图视窗，默认在安全区内收 40px，下边让出字幕区（可省）
  style: { river, flow, halo, land, lake, coast },    // 默认随主题深浅（可省）
  terrainFeather: 150,                                // 地形图四边羽化（地形像素），全景时不露直边；默认 0
  inside: true,                                       // MAP.frame 取景时镜头不超出地形数据（不露空白边、河流不在一条线上被截断）；新片模板默认开
  // declutter: false 关掉自动避让（老片子手排过标签时才关）；maxScale 镜头最大放大倍数，默认 30；
  // parkLead: 0.5 行军标记到达前半秒就往停靠位置偏（不在圆点上停一下再挪开）
});
MAP.shots([                                           // 分镜式镜头：[开始时刻, 取景, 推移秒数（默认 1.6）]
  [0, MAP.frame(['baidi', 'xiaoting'])],              // 全景：两个地名正好装进视窗
  [38.6, MAP.frame(['xiaoting', 'yiling'], 160, { right: 420 }), 2.6],  // 38.6 秒起用 2.6 秒推近，右边留 420px 放卡片
]);
const c = MAP.cam(t);                                 // 在 render 里取当前镜头
```

**自动避让（默认开）。** `MAP.mark`、`MAP.token`（包括 `MAP.march` 画的人物标记）不马上画，记下来在这一帧收尾时统一画（字幕之上、暗角之下）：

- 人物标记挨得太近时互相推开（叠在同一个地名上的左右分开），从另一个身上经过时位置连续变化、后画的那个暂时淡一点；
- 地名标签离人物标记、优先级更高的地名、别的文字、卡片（`panel`）、图片不到 8px 时渐渐淡出，圆点留着；原位置几乎全被挡住时，标签换到圆点另一侧（上↔下、左↔右）淡入；
- 地名和人物标记压在卡片、图片上时整个淡出（垫在地图下面的图传 `drawCover(…, { avoid: false })`）；
- 都按位置连续变化。淡出范围按两者在屏幕上的相对速度放宽（大约 10 帧走完）：人物标记走过、镜头推拉时，地名慢慢淡出再淡回；挡它的东西在走动时只淡出，不换边；
- 镜头飞得很快（地名每帧挪 60px 以上）时，地名的字先隐去、只留圆点，慢下来再淡回。

出全片时，渲染工具会顺手查“地名硬切”（相邻两帧透明度跳了一半以上），有的话列出时刻，写进 `out/flicker.md`。

所以**不要手排每个地名的显隐时间**，该出现的地名按幕给透明度（`env` 淡入淡出）就行。被挡住的地名会写进质检报告的提示，按提示改：挡它的是别的地名，给重要的那个 `pri: 2`；是人物标记，挪人物（`park`）或改标签方位（`labels`）；是卡片，取景时用 `reserve` 留位置。要控制图层顺序（比如地名要被后面的卡片盖住），在那个位置调用一次 `MAP.flush()`。

| 接口 | 说明 |
|---|---|
| `MAP.P[id]` | 地名表里的一条（含 `X, Y, name, sub, kind`） |
| `MAP.frame(ids, pad = 120, reserve)` | 让一组地名装进视窗，返回 `[X, Y, 缩放, 屏幕中心y]`；`reserve` 给一侧留空放画像或引文卡，如 `{ right: 440 }`、`{ left: 600 }`、`{ top: 140 }`。几个地名挨得很近时最多放大到 `maxScale`（默认 30） |
| `MAP.shots([[t, 取景, 推移秒数?], …], move = 1.6)` | 分镜式镜头：每条“从 t 起用几秒推到这个取景，然后停住”，不会因为少写停留帧变成十几秒的慢推；推移还没完就到下一条会报错 |
| `MAP.setCam(keys)` | 直接给关键帧 `[t, X, Y, 缩放, 屏幕中心y]`（老写法，两帧之间全程缓动，停住要写两个同样的关键帧） |
| `MAP.km(a, b)` | 两个地名之间的大圆距离（公里），写进 FACTS |
| `MAP.journey(t, c, stages, a, { color, final })` | 人物行程：`stages = [{ ids, t0, t1, dashed }]` 按时间一段段画出，走完的段淡成足迹；`final` 收尾时把全部段提亮 |
| `MAP.journeyLegs(stages)`、`MAP.journeyKm(stages)` | 行程拆成一段段、直线距离总和（“一生走了多远”） |
| `MAP.cam(t, keys?)` | 镜头：关键帧 `[t, X, Y, 缩放, 屏幕中心y]` 或 `[t, '地名id', 缩放, 屏幕中心y]`，缩放按对数插值 |
| `MAP.layer(t, c, o)` | 画陆地、地形、湖泊、海岸线、河流到 `MAP.canvas`，四边渐隐；之后 `ctx.drawImage(MAP.canvas, 0, 0)` |
| `MAP.mark(id, c, a, { sub, color, label, pri, key, label2 })` | 地名：圆点 + 名字（`sub > 0` 时再显示“今某地”）；`kind: 'feature'` 只写字；`label: [dx, dy, 对齐]` 这一次的标签方位；`pri` 避让优先级（默认 1，越大越不让；一样大时先画的不让）；`key: true` 这一幕讲的地名，被挡住 1.5 秒以上质检算问题；`label2: [dx, dy, 对齐, 权重]` 同时按权重显示在另一个方位（换方位时淡入淡出） |
| `MAP.inside(X, Y, 缩放, cy, 地名数组, 视窗, pad)` | 把镜头往地形数据里挪、地名仍留在视窗里；`makeMap` 开了 `inside` 时 `MAP.frame` 自动调用 |
| `MAP.at(id, c, dX, dY)` | 地名的屏幕坐标（可偏移，单位世界像素），给箭头、标记定位 |
| `MAP.token(字, x, y, color, a, r = 24, { pri, v })` | 圆圈里一个字的标记（人物、军队）；两个人物标记交叉时 `pri` 高的不淡。`v: [dx, dy]` 是这一帧比上一帧挪了多少像素，自动避让靠它让地名慢慢淡；`MAP.march` 会自己算，手画会走动的标记时，用同样的算法、`t - 1/TL.fps` 和 `MAP.prevCam(t, c)` 再算一次上一帧的位置，相减得到 |
| `MAP.prevCam(t, c)` | 上一帧的镜头：`c` 是 `MAP.cam(t)` 时返回 `MAP.cam(t - 1/TL.fps)`，别的镜头原样返回 |
| `MAP.march(t, c, { ch, color, path, until, ch2, dashed, comet, park, keep, a, w, glow })` | 行军：`path: [[出发时刻, 地名], [到达时刻, 地名], …]`，线头上是人物标记，走完停在终点旁边（`park: 'auto'` 停在终点标签另一侧）；`until` 淡出时刻（默认最后到达后 3 秒），`keep` 淡出后留下的足迹透明度，`dashed` 撤退、佯动 |
| `MAP.flush()` | 把这一帧记下的地名、人物标记马上画出来（默认在 `finishFrame` 里自动调用） |
| `MAP.river(name or 序号, part)` | 一条河：`total` 长度、`point(s)` 取点、`at(id)` 地名在河上的位置、`path(c, s0, s1, off)` |
| `MAP.riverRoute(c, s0, s1, a, { color, dashed, off, arrow })` | 沿河的一段路线（行军、撤退） |
| `MAP.route(c, ids, prog, a, { color, comet, glow, arrow, dashed, smooth })` | 经过一串地名的路线，`prog` 0→1 画到哪，`comet` 加发光头（要按时刻经过各个地名、带人物标记的，用 `MAP.march`） |
| `MAP.labelFade(x, y, e = 0)` | 靠近视窗边缘的渐隐系数；`e` 把渐隐带再放宽多少像素 |
| `MAP.credits` | 数据来源（写进交付说明） |

`layer` 的选项：`terrain`、`land`、`lakes`、`coast` 各层透明度；`river`、`riverProg` 第一条河的透明度和画到哪（0–1）；`rivers: [{ name, part, a, prog }]` 多条河；`highlight: [s0, s1, a]` 或 `[{ name, s0, s1, a, color, w }]` 河段高亮。

营寨、军队这类史书没给坐标的东西，位置相对地名算（`MAP.at(id, c, dX, dY)`），画面和片尾都标“示意”。

## 9. 图片插件 image.js

```js
const IM = loadImage('assets/img/s03_1.png', { ai: true });     // core.js 提供；AI 图必须写 ai: true；只认片子目录里的相对路径（网址、绝对路径、.. 会报错）
drawCover(IM, a, { zoom, fx, fy, x, y, w, h, feather, lum, id, aiTag, avoid }) // 铺满一个框（默认全屏），按焦点裁切；feather 四边羽化
framedImage(IM, x, y, w, h, a, { cap, cap2, zoom, fx, fy, mat })  // 画卷小框：衬底连同一两行图注，古画、画像放在地图边上时用
drawContain(IM, a, { zoom, fx, fy })                             // 整幅放进画面（竖幅画像、长卷不裁），四周铺同一张图的模糊底
kenBurns(t, t0, t1, { zoom: 1, fx: 0.4 }, { zoom: 1.12, fx: 0.6 })  // 推拉摇移参数，展开进 drawCover 的选项
const bg = plate(x, y, w, h, a, { color, solid, r })             // 文字衬板，返回给 txt 的 bg
scrim(a, top = 0.45, bottom = 0.6)                               // 画面上下两条暗角渐变
```

图片会登记为亮区域（`lum` 默认 1），压在上面的字必须有 `bg` 或 `halo`，否则质检报错。图上有字幕时在时间轴写 `"subStyle": { "plate": true }`。

**AI 图的标签。** 片子里同时有 AI 图和真图（古画、文物、照片）时，`drawCover`、`framedImage` 自动在 AI 图右上角标“AI 示意”；AI 画了真实人物（只在用户坚持时）传 `aiTag: 'AI 想象'`，不管有没有真图都加。`aiTag: false` 去掉标签，质检会查。片头的“AI 生成”标识另由 `finishFrame` 加。

## 10. 预览与调试

- 浏览器直接打开 `film.html?t=97.5` 看那一帧；`film.html#play` 实时播放（只为看效果，可能掉帧）。
- 打不开或空白时，用 `make.mjs <目录> stills 10`，脚本会把页面里的报错和出错行号打印出来。
- 想看某一刻登记了哪些文字：在浏览器控制台运行 `__qa(12.5).texts`。

## 11. 容易踩的坑

- **不要重复声明引擎已有的名字。** `TL`、`W`、`H`、`COL`、`BG`、`SPR_ICE` 之类用 `const` 再声明一次，整个页面会报错。片子自己的常量起别的名字。
- **时间轴里不能写注释和尾逗号。**
- **显隐不要硬切。** `if (t > 30) MAP.mark(…)` 这样写，地名会一帧之内跳出来；把 `env(t, 开始, 结束, 淡入, 淡出)` 乘到透明度上。地名互相挡的问题交给自动避让，不要靠切时间段躲。
- **页面不能读本地文件。** 数据都做成 `.js`（`window.MAPDATA = …`），用 `<script src>` 加载；图片用 `loadImage`。
- **离屏画布要自己清空。** 每帧复用的离屏画布，开头 `clearRect`，并复位 `globalCompositeOperation`。
- **`save()` 和 `restore()` 要成对。** 少一个 `restore`，后面所有幕的透明度、阴影都会错。
- **阴影很慢。** `shadowBlur` 大的元素数量多时（几百个粒子）改用 `glow()` 贴图。
- **字号要算缩放。** `scale` 小于 1 时，实际字号 = `size × scale`，要 ≥ 28px。
