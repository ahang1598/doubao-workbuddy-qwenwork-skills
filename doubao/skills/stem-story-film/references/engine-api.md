# 引擎接口（写 custom.js 时查）

> 一般用不到这一篇：画面由剧本生成（`story-format.md`）。只有写自定义画面（`custom.js`）时才查这里。自定义函数签名：`(t, s, A, box, api)`，见 `story-format.md` 第 6 节。

画布 1920×1080，坐标原点在左上角。全局常量：`W`、`H`、`LAYOUT`（`safe` 安全区、`subY` 字幕基线 946）、`COL`（主题色：`bg ink dim gold goldHi goldDeep`）、`FONT`（`serif sans latin didot`）、`LIGHT_THEME`（米色、宣纸主题为 true，配色要深一些）、`PANEL_BG`（卡片底色，字写在卡片上时传 `bg: PANEL_BG`）。

先知道这几条，省得去读源码：
- `txt` 的 y 是**文字基线**，不是顶边；字的包围盒大约从 y − 0.8×字号 到 y + 0.2×字号。
- 舞台 `box` 默认是 x 104–1816、y 80–826（让出了字幕）；这一幕有上方公式、侧边卡片时会自动变小。
- 自定义画面在这一幕所有版式之后画，盖在最上面；字幕最后画。
- 质检“太暗”：同一串字在画面上停留满 1 秒，全片最亮的那一刻不透明度要 ≥ 0.78（暗着出场、后面再点亮的没问题）；只当装饰的字写 `role: 'decor'`。
- 质检“画面空着”：只有字幕、没有别的东西超过 3 秒会报。`txt` 写的字、卡片、图片都算画面（左上角那一行前提不算）；自己用 `ctx` 画的线条图形要算画面，调用一次 `shape('viz', x, y, w, h, 0, a)` 登记（剧本里的 `custom` 幕已经自动登记了）。
- 质检“一闪而过”：一串字露出来（不透明度 ≥ 0.45）连起来不到 1 秒会报；同一个位置换内容的计数器不算。
- 页面在断网的浏览器里打开，只能读片子目录里的文件：custom.js 里不要写网址、`fetch`，图片用 `loadImage('assets/img/…')`（要先在 assets.json 登记）。

## 1. 时间与缓动

| 函数 | 说明 |
|---|---|
| `clamp(x, a=0, b=1)`、`lerp(a, b, u)` | 夹紧、插值 |
| `ramp(t, a, b)` | t 在 a→b 之间时从 0 到 1 |
| `sm(u)`、`eio(u)`、`eo(u)`、`eoExpo(u)` | 平滑、缓入缓出、缓出 |
| `env(t, a, b, 淡入秒, 淡出秒)` | 一段时间内的显隐（0–1） |
| `keyed([[t, v], …], t)` | 关键帧插值（v 可以是数组） |
| `rng(种子)` | 带种子的随机数（每次调用给下一个 0–1 的数）；**不要用 Math.random** |

## 2. 文字与图形

| 函数 | 说明 |
|---|---|
| `txt(字, x, y, { size, fam, wt, color, a, align, ls, glow, grad, halo, bg, role })` | 写字并登记给质检；`role: 'decor'` 的不参与质检；返回包围盒 |
| `advance(字, { size, fam, wt })`、`measure(字, x, y, o)` | 字宽；包围盒（不画） |
| `richLine(字, [强调词], cx, y, o)` | 一行居中、强调词换色 |
| `seq([{ s, sup, it, color }], cx, y, o)` | 一串带上标的字（如 2⁴²），简单的指数不用排公式时用 |
| `rgba(hex, a)`、`mixHex(a, b, u)` | 颜色加透明度、两个颜色混合 |
| `panel(x, y, w, h, a, { r })` | 卡片底板（登记成卡片） |
| `line(x0, y0, x1, y1, color, a, w, [虚线])`、`arrow(x0, y0, x1, y1, color, a, w, head)` | 线、箭头 |
| `glow(x, y, size, a)`、`pulse(x, y, t, t0, a, color, r0, r1, dur)` | 光晕、一圈扩散的脉冲 |
| `roundRect(x, y, w, h, r)` | 圆角矩形路径（再 `ctx.fill()` / `ctx.stroke()`） |
| `quoteCard(cols, x, y, a, 出处, 印章字, { size })` | 竖排引文卡 |
| `shape(id, x, y, w, h, 亮度, a)` | 登记一块亮的区域（字压上去质检会报） |

直接画图用全局的 `ctx`（CanvasRenderingContext2D）；画完 `ctx.restore()` 恢复状态。

## 3. 公式

```js
const F = texLayout('P(n)=1-\\prod_{k=0}^{n-1}\\frac{365-k}{365}', 64);   // 排版（有缓存）；F.w 宽、F.h 基线以上、F.d 基线以下
texDraw(F, x, y, { a, align: 'center', reveal: u, color, hl, glow, role, bg });   // reveal 0–1 从左往右擦出；登记给质检
```
写法见 `formulas.md`。`custom.js` 里不能用 `\val{}`（那是编译时替换的）：要显示算出来的数，用 `vizFmt(值, '%1')` 自己拼进字符串，值按 `vars` 里同一个式子算。

## 4. 数学画面组件（剧本播放器用的就是这些）

| 函数 | 说明 |
|---|---|
| `vizFmt(值, 格式)` | 按格式写数，和字幕的 `{变量|格式}` 完全一样（`int`、`.2`、`%1`、`,`、`万1`、`~3`、`sci`） |
| `vizPerson(x, y, 大小, color, a, 实心)` | 小人图标 |
| `vizChip(字, cx, cy, a, color, { size })` | 一小块带底的标注 |
| `vizFormula(F, t, A, box)` | 公式推导（`F = { steps: [{ tex, t, note }], mode }`） |
| `vizPlot(P, t, A, box)` | 函数图像（`P` 的字段见 player 编译出的 `s.plot`：`pts x0 x1 y0 y1 xTicks yTicks draw marks hlines …`） |
| `vizBins`、`vizPairs`、`vizSim`、`vizBars`、`vizGuess`、`vizCrowd`、`vizBig`、`vizLadder` | 装箱、两两连线、模拟、柱状对比、猜题、一群人、大字、对数阶梯 |
| `vizIcon(kind, x, y, 高, a)` | 参照物线稿（person building tower mountain plane iss moon），(x, y) 是底边中点 |
| `vizGeo(G, t, A, box)` | 几何作图（engine/geo.js）：`G` 是 story.mjs 编译好的 `s.geo`（`pts` 点、`shapes` 图形、`view` 取景、`move` 动点时段）；在 custom.js 里从 `api.ST.scenes` 拿某一幕的 `geo` 改一改再画最省事 |
| `vizLen(米)` | 长度写成毫米、厘米、米、千米、万千米 |

这些组件的参数是 `tools/story.mjs` 编译好的数据；在 `custom.js` 里调用时，最省事的是从 `api.ST.scenes` 里拿某一幕的数据改一改再画。

## 5. 图片

`loadImage(路径, { ai })`（图片要先在 `assets.json` 登记）、`drawCover(img, a, kb)`、`framedImage(img, x, y, w, h, a, { cap })`；规矩见 `images.md`。
