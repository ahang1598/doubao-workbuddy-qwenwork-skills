# 剧本格式 story.json

剧本是一个 JSON 文件（不能写注释、最后一项后面不能有逗号、引号用英文引号）。写完运行 `make.mjs <目录> check`，它会检查、算好时间、生成 `story.data.js` 和 `film.html`，并打印分镜时间表。完整的例子：`examples/xuanzang/story.json`。

## 目录
1. 全片字段
2. 字幕 lines
3. 幕的通用字段
4. 地图幕的字段（行程、行军、地名、小注、年份）
5. 卡片 card 和其他幕
6. 自定义画面 custom.js
7. 时间是怎么算的
8. 常见报错

## 1. 全片字段

```json
{
  "title": "玄奘西行",                 // 片名，2–6 字最好
  "subtitle": "一个人走过的十七年",     // 片名下面的一行
  "kind": "journey",                  // journey 人物行程、一生；battle 战役
  "theme": "ink",                     // ink 宣纸水墨 | gold 暗金 | paper 米色纸本
  "person": { "name": "玄奘", "token": "奘", "born": 602, "color": "red" },   // journey 的主角：token 是地图上圆圈里的一个字
  "age": false,                       // 年份框里不显示年龄（生年有争议时关掉）；默认按 born 算虚岁
  "sides": { "shu": { "name": "刘备（蜀）", "color": "red" }, "wei": { "name": "曹操（魏）", "color": "blue" } },   // battle 的交战各方
  "labels": { "guazhou": "bottom", "liangzhou": "right" },   // 地名标签放在点的哪一侧：top / bottom / left / right
  "refs": ["《大唐大慈恩寺三藏法师传》卷一至卷六"],            // 片尾参考（最多 6 条）
  "scenes": [ … ]
}
```

（上面的 `//` 只是说明，真写的时候不能有。）颜色可写 `red`、`blue`、`green`、`purple`、`gold`、`teal`、`brown`，引擎按主题深浅换成合适的色值；也可以写 `#RRGGBB`。

## 2. 字幕 lines

每幕的 `lines` 是字幕数组，一句一项：

```json
"lines": ["贞观三年，玄奘上表请求西行", "朝廷不许，同伴都退了", ["只有他不肯放弃", "He alone refused to give up"]]
```

- 每句不超过 18 字（标点算字），长了拆成两句。
- `【】` 括住的词显示成强调色：`"却死在了今陕西【五丈原】"`。
- 要英文副字幕就写成 `["中文", "English"]`。
- 时长自动算（约 1.2 秒 + 每字 0.2 秒，2.8–6 秒之间）；个别句子要更长写 `{ "zh": "…", "dur": 5 }`。
- 阿拉伯数字（如 “629年”“约12500公里”）必须在 `facts.md` 里原样出现；中文数字（“二十四封”）不查，但也要在账本里写出处。

## 3. 幕的通用字段

| 字段 | 说明 |
|---|---|
| `type` | `hook`、`title`、`map`、`image`、`quote`、`compare`、`stat`、`end`、`custom` |
| `lines` | 字幕；没有字幕的幕要写 `dur`（秒）。`title` 不放字幕，`end` 没字幕时默认 7 秒 |
| `hold` | 最后一句之后多停几秒，让画面喘口气 |
| `accent` | `true`：这一幕开头打一个重拍（配乐的鼓点落在这里）；全片 1–2 处，放在转折和高潮 |
| `image` | 用图片当背景（`assets.json` 里的 id）；`move` 推拉方向：`in` / `out` / `left` / `right` / `up` / `down` |
| `bg` | `map` 或 `plain`，一般不用写：`map`、`hook`、`stat` 默认地图背景，`title`、`quote`、`custom` 跟着上一幕，`compare`、`end` 是素底 |
| `card` | 叠在画面一侧的卡片，见第 5 节 |
| `custom` | 叠一段自定义画面，见第 6 节 |

## 4. 地图幕的字段（`map`、`hook`、`stat`）

地名一律写 `places.json` 里的 id。

**人物行程（journey）：**

```json
{ "type": "map", "go": ["liangzhou", "guazhou"], "lines": ["他昼伏夜行，逃到瓜州", "…"] }
```

- `go`：这一幕主角走过的地名，按顺序；第一项可以省（自动从上一幕的终点接着走）。走完的路段留成淡淡的足迹，人物标记停在终点旁边。
- 默认用整幕的时间走完；只走某几句时写 `"goLines": [1, 2]`（第 1 到第 2 句）。
- `"trail": "all"`：把走过的全部路段提亮（结尾总结用）；战役片里是把前面各幕的行军线一起画出来（不带军队标记），镜头框住全部经过的地名。

**战役（battle）：**

```json
{ "type": "map",
  "moves": [{ "ch": "备", "side": "shu", "path": ["ningqiang", "yangping"], "line": 2 },
            { "ch": "操", "side": "wei", "path": ["yangping", "baocheng", "changan"], "lines": [3, 4], "retreat": true, "ch2": "郃" }],
  "units": [{ "ch": "渊", "side": "wei", "at": "yangping", "line": 1, "dies": 3 }],
  "lines": [ … ] }
```

- `moves`：行军。`ch` 一个字；`side` 是全片 `sides` 里的一方；`path` 经过的地名；`line`（第几句）或 `lines: [起, 止]` 决定什么时候走；`retreat: true` 画虚线；`ch2` 第二个人物；`stay: false` 走到后不停留（默认停到这一幕结束）；`dies` 第几句倒下（走到之后红圈、淡出；写走到之后的那句）；`park: [dx, dy]` 走到后停在终点圆点旁边的哪儿（像素，如 `[0, -64]` 停在上面；不写就自动停在地名标签的对面，同一处的几支分开停）。
- `units`：驻军。`at` 地名；`line` 从第几句出现；`until` 到第几句结束（默认整幕）；`dies` 第几句战死（红圈后消失）；`park: [dx, dy]` 同上。
- 人物标记停在地名标签的另一侧：标签在上，人就停在下面。同一幕里几支军队停在同一个地方时，第二、三支自动停到另外两边。标签方位用全片或这一幕的 `labels` 改。

**地名、小注、取景：**

| 字段 | 说明 |
|---|---|
| `show` | 这一幕要显示的地名；`go`、`moves`、`units`、`notes` 用到的会自动加上。也可写 `{ "id": "x", "sub": true }` 显示“今某地” |
| `key` | 这一幕讲的地名（优先级高，挤的时候别的让它；被挡住 1.5 秒以上质检算问题） |
| `notes` | 地名旁的小注：`{ "at": "changan", "text": "有诏不许，唯法师不屈", "line": 2, "kind": "battle" }`；不超过 12 字；`kind` 写 `battle` / `death` 时有红色脉冲。默认放在地名标签上方；上方被占着时自动换到下方、右边、左边，都占着就往外找空地方、画一条细线连回地名（躲开年份框、图例、卡片、停着的人物军队标记、地名和别的小注；整幕不变，不会跳）。**一般不要写 `dx`、`dy`**：写了就不再自动躲，最容易压住重点地名和人物标记（10-20 测评里赤壁形势图就是这样）；质检报“被小注「…」挡住”时，`make.mjs <目录> fix` 会把它改回自动。小注讲的地名也算 `key` |
| `labels` | 只在这一幕改标签方位：`{ "dingjun": "right" }`，写法同全片 `labels`；进出这一幕时标签淡入淡出地换位置，人物标记跟着停到对面 |
| `river` | 高亮一条河：`"Huang"` 或 `{ "name": "Huang", "line": 2 }`（河名是 mapdata.js 里的英文名） |
| `frame` | 镜头要框住的地名（默认就是这一幕显示的地名）；单个地名时用 `minKm` 定视野宽度（默认 160 公里） |
| `focus` | 幕中推镜头：`[{ "line": 3, "frame": ["a", "b"] }]` |
| `year` | 顶部年份框：`629` 或 `{ "year": 629, "era": "贞观三年", "month": "正月", "note": "时年二十六" }`（`month` 也可以写“春”“秋”）；**不写就沿用上一幕的年份**，年代不确定的幕写 `false` 收起 |

地名挤在一起时引擎自动避让（次要的标签淡出、换到另一侧，人物标记互相推开），不要手排显隐。镜头会自动往地形数据里收，不露出空白边；收不进去时质检报“地图露边”，按报告改取景。

## 5. 卡片 card 和其他幕

卡片放在画面右侧（`"side": "left"` 放左侧），镜头会自动给它留出位置；`line` 决定从第几句出现（默认第 1 句）。

| `card.type` | 字段 |
|---|---|
| `quote` 竖排引文 | `text`：每列一串（每列不超过 10 字，从右往左读）；`src` 出处（必填）；`seal` 印章字。`text`、`src` 都写简体（维基文库的繁体原文照录在 `facts.md`）；讲字形本身才保留繁体，加 `"hant": "保留的理由"` |
| `portrait` 人物画像 | `image`（assets.json 里的 id，必须是真图）；`cap` 图注（写“后人所绘”）；`cap2` 藏处；AI 图只能在用户坚持时用，并写 `"imagined": true` |
| （整屏图片幕） | `{ "type": "image", "image": "<id>", "move": "in" }` 铺满画面；竖幅画像、长卷写 `"fit": "contain"`：整幅放进画面，四周铺同一张图的模糊底 |
| `picture` 文物、古画 | 同上，不要求是画像 |
| `info` 清单 | `title`；`lines` 每行不超过 14 字 |

其他幕：

```json
{ "type": "quote", "text": ["鞠躬尽力", "死而后已"], "src": "《后出师表》", "lines": ["…"] }
{ "type": "compare", "left": "《西游记》", "right": "史书",
  "rows": [["出发", "皇帝赐通关文牒", "朝廷不许，私自出境"], ["时间", "十四年", "十七年"]],
  "lines": ["小说里，皇帝亲手送他通关文牒", "走了十四年，史书里是十七年"] }
{ "type": "stat", "value": "12500", "unit": "公里", "label": "史书记下的这些地方，直线相连", "km": "journey", "trail": "all", "lines": ["…"] }
{ "type": "end", "ask": "如果是你，会在哪一站回头？" }
```

- `compare` 的每一行在对应那句字幕出现时亮出来，所以 `rows` 和 `lines` 一一对应最好；格子里不超过 14 字。
- `stat` 的 `km`：写两个地名（如 `["yangdu", "wuzhangyuan"]`）时算两地直线距离；写 `"journey"` 时算主角走过的全部路段。`value` 和算出来的差超过 6% 会报错；`unit` 写“公里”。
- `end` 的参考来自全片 `refs`，图片出处、AI 图张数自动加（地图数据来源写在交付说明里，画面上不显示）。

## 6. 自定义画面 custom.js

版式表达不了的画面（比如一个计数器、一张自己画的示意图），在片子目录的 `custom.js` 里写函数，剧本里引用：

```json
{ "type": "map", "go": ["guazhou", "mohe", "yiwu"], "custom": "thirst", "lines": [ … ] }
```

```js
window.CUSTOM = {
  thirst(t, s, A, c, api) {            // t 秒数；s 这一幕（s.t0、s.t1、s.lines[i].a/.b）；A 显隐 0–1；c 地图镜头；api.at(地名, c) 屏幕坐标
    const L = s.lines[3], a = A * env(t, L.a - 0.2, s.t1 + 0.3, 0.5, 0.6);
    if (a <= 0.003) return;
    const day = Math.min(5, 1 + Math.floor(ramp(t, L.a, L.b - 0.3) * 5));
    panel(104, 190, 330, 190, a);
    txt(`第 ${day} 日`, 269, 290, { size: 72, fam: FONT.serif, wt: 700, color: COL.gold, align: 'center', a, role: 'label', bg: PANEL_BG });
  },
};
```

- 画图函数见 `references/engine-api.md`（`txt`、`panel`、`line`、`arrow`、`glow`、`env`、`ramp`、`sm`…）。
- 画面只由 t 决定：不用 `Date.now()`、`Math.random()`。字用 `txt` 写（质检才看得见），字号不小于 28，压在地图上的字加 `halo` 或 `bg`。
- `type: "custom"` 的幕整幕自己画（背景跟着上一幕）；别的幕写 `custom` 是叠在上面。

## 7. 时间是怎么算的

第一句字幕在 0.8 秒；每句字幕之间隔 0.25 秒；每幕开头、结尾各留一点空（地图幕 0.5、0.6 秒）；相邻两幕交叉淡化。片名幕默认 4.2 秒，配乐的第一个重拍落在片名出现的时刻；`accent` 的幕开头各打一个重拍。`check` 打印的分镜表就是最终时间，常见片长 2:00–2:45，字幕 25–35 句。

## 8. 常见报错

| 报错 | 改法 |
|---|---|
| JSON 写错了（第几行第几列） | 多了逗号、用了中文引号、写了注释 |
| 地名 x 不在 places.json 里 | 在 `places.list.txt` 加上再跑 `make.mjs places`，或改成已有的 id |
| 地图数据是旧的 | 地名表改过：`make.mjs <目录> map` |
| 「…」里的 629 没有登记在 facts.md | 把这个数照原样写进账本，并写出处 |
| 「…」超过 18 字 | 拆成两句 |
| AI 图不能当真实人物的画像 | 换成搜来的古画；用户坚持时卡片写 `"imagined": true` |
| 还有模板占位没替换 | 把 `（替换：…）` 都换成内容 |
| 坐标取自 CHGIS | CHGIS 只能核对：`places.mjs` 审核单里 `--pick` 一个维基数据或 OpenStreetMap 的候选，或查今地名手填 |
| 图片是网址 / 有 `..` / 指到目录外面 / 内容不是图片 | 先下载进 `assets/img/`，用 `ingest.mjs --file` 登记，再引用 id |
| 第几幕推得很近，底图会发糊（提醒） | 再跑一次 `make.mjs <目录> map` 补细地形（要下载先问用户），或把这几幕的 `minKm` 调大 |
