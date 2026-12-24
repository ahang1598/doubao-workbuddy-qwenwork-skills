# 剧本 film.json 和镜头菜单

一部片子 = 一串幕。每幕从下面四种镜头里选一种、填字段；字幕就是旁白，每句不超过 18 字。写完跑 `make.mjs $F build`。

## 完整例子（《圆的面积》，讲解片）

```json
{
  "title": "圆的面积",
  "subtitle": "把圆拼成长方形",
  "form": "explain",
  "audience": "小学六年级",
  "length": 120,
  "theme": "paper",
  "voice": { "narrator": "tingting", "rate": 170 },
  "cast": { "小明": { "voice": "eddy", "desc": "活泼的小学男生" } },
  "derive": { "textbook": "人教版《数学》六年级上册 第五单元 圆的面积", "assume": ["分得越细，越接近长方形"] },
  "refs": ["人教版《数学》六年级上册 第五单元", "刘徽注《九章算术·方田》"],
  "scenes": [
    { "shot": "free", "id": "pizza", "lines": [{ "who": "小明", "zh": "这块圆饼，到底有多大？" }, "圆不好量，能不能变成长方形？"] },
    { "shot": "card", "type": "title", "title": "圆的面积", "subtitle": "把圆拼成长方形", "dur": 3.5 },
    { "shot": "free", "id": "cut", "lines": ["一双手把纸圆剪成八份", "上下对插，拼成近似的平行四边形"] },
    { "shot": "derive", "id": "rect", "type": "formula", "lines": ["长是半个圆周", "宽是半径", "面积就是 πr 乘 r"],
      "steps": [{ "tex": "\\text{长}=\\pi r", "line": 1 }, { "tex": "\\text{宽}=r", "line": 2 }, { "tex": "S=\\pi r\\times r=\\pi r^2", "line": 3 }] },
    { "shot": "card", "type": "quote", "text": "半周为从，半径为广", "source": "刘徽注《九章算术》", "note": "半个圆周当长，半径当宽", "lines": ["一千七百多年前，刘徽就这样讲过"] },
    { "shot": "card", "type": "ask", "text": "半径 3 厘米的圆，面积是多少？", "chips": ["先算半周", "再乘半径"], "lines": ["课后算一算"] },
    { "shot": "card", "type": "end", "refs": ["人教版《数学》六年级上册 第五单元", "刘徽注《九章算术·方田》"], "notes": ["画面为示意动画"], "dur": 4 }
  ]
}
```

## 全片字段

| 字段 | 说明 |
|---|---|
| `title`、`subtitle` | 片名（2–8 字）、副标题 |
| `form` | 体裁：explain 讲解 / demo 示范 / follow 跟练 / story 故事 / mood 情境（配乐的调子跟着变） |
| `audience`、`length` | 给谁看、要多长（秒；`check` 会查片长差多少） |
| `bpm` | 卡点的拍子（每分钟拍数，如 100）：`words`、`count` 字卡卡在拍子上，`pulse` 配乐按它打鼓点 |
| `aspect` | `"9:16"` 竖屏（默认 16:9 横屏）：画面照常按 16:9 画在中间，上面放片名（和 `subtitle`），下面放大字幕，成片 1080×1920。竖屏现在只支持字卡和自由画面幕，不能有地图、推导幕 |
| `look` | 风格卡（先读 `references/looks.md`，共 40 张：paper、ink、qinglv、cinema、papercut、boxfolk、glowline、trailer、chalk、pixel、guofeng…）：`"papercut"`，或 `"papercut:mint"`（卡加配色），或 `{ "preset": "papercut", "variant": "mint", "pal": {…}, "font": {…} }`。每张卡有 2–3 套配色，不写 `variant` 时按片名固定挑一套。写了 look 就不用写 theme |
| `theme` | paper 米色纸本（默认）/ ink 宣纸水墨 / gold 暗金 / qinglv 青绿古舆图（山体石绿石青、山顶画小山头、双线河，古代史、古诗、人物行迹的地图片用）/ cinema 电影感暗场（近黑暖底、柔光、暗角、颗粒、飘动的光斑，标题数字用衬线字带光晕）；四种镜头同一套颜色。地图片换主题后要重跑 `make.mjs $F map map` 重新烤底图 |
| `palette` | 换配色（按参考图做时用 `tools/style-ref.mjs` 取出来）：`{ "bg": 底色, "ink": 正文, "dim": 次要字, "accent": 强调色, "from": 参考图路径 }`，都是 `#RRGGBB`，写哪个换哪个；字卡、地图、推导、字幕跟着变，自由画面要从 `KIT.shots.col(FILM.theme)` 取色才跟着变 |
| `drift` | 活停：所有镜头缓慢推拉的幅度，默认 `0.03`（24 秒一个来回推近 3%，字幕不动）；`0` 关掉。某一幕写 `"drift": 0` 只关这一幕 |
| `loudness` | 全片响度（LUFS），默认 `-14`（国标网络视听 -15±2）；投电视、进教室大屏写 `-24` |
| `rules` | 内容约束（用户原话记在 `constraints.md`），`check` 逐条核对，见文末“内容约束” |
| `voice` | 旁白：`narrator` 声音、`rate` 语速（每分钟字数，默认 170）、`desc` 用平台配音时的音色描述。写 `false` 是纯字幕版（只有用户明说不要配音时） |
| `cast` | 角色：名字 → `{ "voice", "rate", "desc" }`；台词写 `{ "who": "名字", "zh": "…" }` |
| `music` | 用户给的歌曲或指定配乐：`{ "file": "assets/歌.mp3", "start": 从第几秒用起, "gain": 音量倍数 }`，截到片长、尾部淡出，人声出来自动压低；用了它就不合成配乐 |
| `aiLabel` | 片头右上角的 AI 标识，默认“本片由 AI 合成”（前 4 秒）；写字符串换字，写 `false` 不加（只在用户明说、片子别处已标明时） |
| `map` | 有地图幕时：地图的全片字段（`kind`、`person`、`cast`、`sides`、`labels`…，见 `presets/map/references/story-format.md` 第 1 节） |
| `derive` | 有推导幕时：推导的全片字段（`textbook`、`assume`、`vars`，见 `presets/stem/references/story-format.md` 第 1 节） |
| `refs` | 参考（≤6 条） |
| `kits` | 自由画面要用、但 scene.js 里认不出来的积木（比如 `"fluid"`） |
| `style` | 画风滤镜：`vangogh`（梵高笔触，见 SKILL.md“风格”）；只作用于字卡和自由画面幕 |
| `images` | 自由画面幕要用的图片（`assets/…`），页面加载时预读；scene.js 里 `KIT.shots.img('assets/…')` 取 |

## 每一幕都能写

| 字段 | 说明 |
|---|---|
| `shot` | `card` / `free` / `map` / `derive` |
| `id` | 幕名（自由画面幕必写，scene.js 用它登记画面） |
| `lines` | 旁白和字幕：一句一项，≤18 字；`【】` 括住的词换强调色；台词写 `{ "who": "小熊", "zh": "…" }` |
| `dur` | 没有字幕的幕写秒数；有字幕时时长由配音决定 |
| `hold` | 最后一句说完多停几秒（让学生看清、想一想） |
| `drift` | 这一幕的推拉幅度（写 `0` 关掉：要和上下幕严丝合缝对位的图） |

## 四种镜头

### card 字卡（不写代码）

| type | 字段 | 用在 |
|---|---|---|
| `title` | `title`、`subtitle`、`kicker` | 片名 |
| `question` | `text`、`tag`（默认“想一想”）、`hint` | 开头提问、悬念 |
| `points` | `title`、`items`（2–5 条，可写 `{ "text", "at": 秒 }`） | 分条讲要点 |
| `summary` | `items` | 小结（每条打勾） |
| `quote` | `text`、`source`、`note` | 古诗、古籍、名言；`text` 里写 `\n` 换行（诗一句一行） |
| `stat` | `value`、`label`、`source` | 一个大数字 |
| `ask` | `text`、`tag`、`chips` | 留题 |
| `end` | `refs`、`notes`、`thanks` | 片尾 |
| `image` | `src`（`assets/…`）、`fit`（`contain` 带框 / `cover` 铺满）、`kb`（推近，如 `[1, 1.08]`）、`caption`、`source` | PPT 截图、教材插图、角色形象、照片 |
| `words` | `words`（一串词，`【】` 括住的用强调色）、`beat`（每个词隔几秒，默认 0.5）、`sub`（下面一行小字）、`gap`（词间距，连成一句的写 0.1） | 口号、关键词、片头大字；一个词一拍蹦出来，每个词自带一声轻敲 |
| `count` | `from`（默认 5）、`to`（默认 1）、`beat`（默认 1 秒）、`label`、`then`（数完蹦出的话） | 倒计时、比赛开场；不写 dur 时按数字个数自动算 |
| `reveal` | `title`、`subtitle`、`kicker` | 预告片式开场：光点从四周飞来聚成片名（自带一声上扬的音效） |
| `steps` | `title`、`items`（2–6 步，可写 `{ "text", "at" }`）、`layout`（`h` 横排 / `v` 竖排） | 实验步骤、过程、三道防线这类“一步接一步”：一步步点亮，当前步高亮 |
| `vocab` | `word`、`phonetic`（音标或拼音）、`pos`（词性）、`meaning`、`example`（例句，`【】` 标重点）、`root`（词里要高亮的词根或部首）、`family`（词族，几个词） | 英语单词、汉字部首、构词；配深蓝词卡（`wordcard`）最像抖音的词卡 |
| `timeline` | `title`、`events`（`[{ "year": -138, "label": "第一次出发" }]`，公元前写负数）、`eras`（时期色带 `[{ from, to, label }]`）、`step`（事件间隔秒） | 朝代更替、人物生平、科学发现史；事件逐个弹出，最新的高亮 |
| `poem` | `title`、`author`、`verses`（诗句数组，或 `text` 用 `\n` 分行）、`layout`（`v` 竖排，默认 / `h` 横排，超过 8 句分两栏）、`seal`（印章字，可不写） | 全诗复现、齐读：诗句跟着时间一句句点亮；旁白照常写在 `lines` |
| `chart` | `kind`（`bar` 柱状 / `hbar` 排名 / `line` 折线 / `pie` 环图 / `people` 象形“几个人里有几个”）、`data`（`[{ label, value }]`；`people` 写 `n`、`of`）、`title`、`unit`、`source`、`hl`（高亮第几项） | 数据结论；数字逐个长出来 |
| `compare` | `title`、`left` `{ title, items }`、`right` `{ title, items }`、`vs` | 两个概念对照（纵波和横波、动物细胞和植物细胞）；两边条目依次出现 |
| `quiz` | `q`、`options`（2–4 个，选择题）、`answer`（0 起的下标或 `'A'`；判断题写 `true`/`false`；填空题 `q` 里用 `___` 标出空、`answer` 写答案）、`at`（揭晓的秒数）、`explain`（揭晓后一行解析）、`pick`（演示“选错了”）、`tag` | 课中小测、单元复习、闯关：右上角倒计时，揭晓时对的变绿打勾、选错的标红；有旁白时默认在旁白后留 3.5 秒想一想再揭晓。题目里的结论要先在片子里讲过 |
| `problem` | `src`（出处）、`stem`（题干，照原题一字不差，`\n` 换行）、`options`、`figure`（题图，`assets/…`）、`hl` `[{ "w": 题干里的词, "line": 第几句 }]`（读到哪划到哪）、`strike` `[{ "i": "A", "line": 3, "why": "理由" }]`（逐项排除，理由写在选项右边一行，≤16 字）、`answer` `{ "i": "D", "line": 5 }`（圈答案、盖章）、`known`、`ask`、`knownLine`（已知、求两个框） | 讲题片的原题卡：读题、审题、选择题逐项排除都在这一张上做。`hl` 的词要和题干一字不差，build 会核对 |
| `column` | `op`（+ - × ÷）、`a`、`b`（非负整数）、`title`、`stepLine`（每一步对第几句旁白，不写就均匀排开）、`size` | 竖式一位位写出来：加法进位写小 1、减法退位点、乘法部分积、除法逐位试商落位、写余数。小数竖式还不支持 |
| `segments` | `title`、`rows` `[{ "label": "上午", "parts": [{ "v": 30, "text": "30t", "hl": false, "split": 4, "take": 1, "line": 2 }], "total": "？t" }]`、`note` | 线段图：每行一条量，段长按 `v` 定（各行同一比例），段上写字，大括号写总数或问号；`split` 把一段平均分成几份、`take` 点亮几份（分数应用题的“单位 1”） |
| `presenter` | `title`、`items`（板书要点，≤6 条，一句一条）、`figure`（板书上的图）、`side`（讲师在 left / right）、`who`（谁在讲，默认旁白）、`person`（讲师长相：`{ "kind": "adult", "sex": "girl", "outfit": "suit", "glasses": true }`，同 `KIT.people`）、`board`（`dark` 黑板） | 讲师卡：卡通讲师站在一边讲，按配音动嘴，新的一条出来时指向它，旁边是板书。**用户要数字人口播、真人讲课时用它** |
| `photos` | `images`（用户给的照片，assets/…）、`fx`（转场：fade / cut / slide / flash 闪白 / black 闪黑 / ink 水墨晕开 / fog 雾化）、`captions`（每张一句图注）、`each`（没有字幕时每张几秒）、`beat`（全片有 `bpm` 时每张几拍，卡在鼓点上） | 照片卡：照片一张接一张，慢推慢移。宣传片、活动回顾、社团招新用用户给的真实照片 |
| `screens` | `steps` `[{ "img": "assets/1.png", "click": [x, y], "box": [x, y, 宽, 高], "zoom": 1.6, "text": "点“新建工程”" }]`（坐标是截图上的像素） | 截图教程卡：一步一张截图，光标移过去、点一下、框出来、推近，上方写“第 n 步”。**软件操作教程用用户给的截图，不编造界面** |
| `lyrics` | `items`（一行一句歌词）、`times`（每句从这一幕第几秒开始；全片有 `bpm` 时可改写 `beats` 每句几拍）、`size`、`y` | 歌词卡：一句一句亮，唱到哪金色涂到哪，下一句小字预告。配 film.json 的 `music: { "file": "assets/歌.mp3" }`（用户给的歌曲当配乐） |

字卡是“说给学生的话的提纲”，不是课件：一张卡的字不要超过 4 行。

### free 自由画面（写 scene.js）

角色、手、实物操作、3D 人体、折纸、流体、自己画的示意图都在这里。`$F/scene.js`：

```js
FILM.scene('cut', (u, shot) => {        // u 是这一幕里的秒数（0 到 shot.len），画面只由 u 决定
  const { ctx, W, H, sm, ramp } = FILM;
  const k = sm(ramp(u, 0.5, 2.5));      // 0.5–2.5 秒之间从 0 变到 1
  // …用积木画：KIT.character2d、KIT.hands、KIT.cards、KIT.fold3d（见 kits/README.md）
});
```

- 背景、首尾淡入淡出、字幕、缓慢推拉（drift）都由运行时画；画面暗时字幕自动换浅色字。
- 颜色从主题取：`const c = KIT.shots.col(FILM.theme)`（`c.bg` 底色、`c.ink` 正文、`c.dim` 次要、`c.gold` 强调色），换主题、换参考图配色时自由画面才跟着变。
- 字和要看清的东西放在 `FILM.SAFE` 里（四边各 5%），贴边的再往里收 20 像素（画面会推拉）。
- 用到哪个积木，scene.js 里写到 `KIT.xxx` 就自动带上；3D 人体照 `references/freeform.md` 的 3D 写法。
- 一幕里的动作要配合字幕：第几句说到什么，那时画面正好做到（字幕时刻看 `build` 打印的时间表和 `sheet`）。

### map 地图（地图引擎）

字段就是地图剧本里一幕的字段：`type` 写 `map`、`image`、`quote`、`compare`、`stat` 或 `custom`，`go`、`show`、`notes`、`year`、`card`、`climax`… 都照 `presets/map/references/story-format.md` 第 3–6 节写。地图幕先要准备地名和地形（片子目录里写 `places.list.txt`）：

```bash
node $C/tools/make.mjs $F map places                 # 查坐标（要联网，每个地名 1–3 秒）
node $C/tools/make.mjs $F map map --yes-under 20     # 准备地形：用户同意下载才加；不下载用 --cached
```

相邻的地图幕之间路线连着画；中间插了别的镜头也不断（自动淡出、淡入）。

**地图上不能只有主角一个标记。** 史书里出现的追兵、公文、同行的人、关口、烽燧、事件，都要在地图上出现（用户看《玄奘出关》第一版：“地图上始终只有一个图标，文书追击都没看到表现，丰富度太差”）。手段：

| 要表现 | 写法 |
|---|---|
| 追来的人、追捕公文、送信的使者 | `props`：`{ "kind": "chase", "ch": "牒", "go": ["凉州id", "瓜州id"], "line": 2, "until": 2 }`（圆圈里一个字，红色虚线追过去） |
| 同行的人、随从 | `props`：`{ "kind": "party", "chs": ["琳", "整"], "go": [...], "line": 1 }` |
| 关口、烽燧、飞来的箭、撕开的公文、打翻的水袋、马、水池、营帐、火、印 | `props`：`{ "kind": "icon", "icon": "gate", "at": "地名id", "dx": -100, "dy": -20, "line": 1, "label": "玉门关" }`；一排烽燧：`{ "kind": "beacons", "n": 5, "from": "a", "to": "b", "label": "五烽", "alert": 1, "alertLine": 3 }`（第 1 座在第 3 句中箭、点火） |
| 军队、将领 | `moves`（行军，将旗）、`units`（驻军），见地图 story-format 第 4 节 |
| 对手方、围追堵截（战役、长征、突围） | 双方都要演：对手在 `map.sides` 里登记阵营色；每个阶段至少一幕画出对手的 `units`（驻地、番号）和 `moves`（进军、合围箭头），讲到“围追堵截”“四面合围”时把几路敌军同时画出来，不要只画主角一方的路线。用户点名“国民党是哪个部队、怎么围追堵截”时，片子里对手出现的幕数不少于主角的一半 |
| 人物出场、相逢 | `avatars`（圆形头像挂在地名旁） |
| 沙漠、山地、沼泽 | `terrain`：`{ "type": "desert", "at": "mohe", "r": 140, "line": 4 }` |
| 州名、势力名、地区名 | `regions`：`{ "name": "河西走廊", "at": "guazhou", "dx": 300, "dy": 110 }` |
| 关键一刻推近 | `focus`：`[{ "line": 5, "frame": ["mohe"], "minKm": 420 }]` |

`dx`、`dy` 是屏幕像素偏移，`line`、`until` 是第几句出现、第几句消失。位置按地名算的东西都是示意，在事实账本里写一句。出 `stills` 看图标有没有挤在一起、压住地名；视野太宽挤成一团时，把这一幕的 `minKm` 调小。

### derive 推导（推导引擎）

字段就是数理剧本里一幕的字段：`type` 写 `formula`、`plot`、`bins`、`pairs`、`sim`、`ladder`、`geo`、`three` 等，`steps`、`tex`、`big`、`guess`… 照 `presets/stem/references/story-format.md` 第 3–7、10 节写；算出来的数放在全片的 `derive.vars` 里，字幕里用 `{变量}`（`presets/stem/references/formulas.md`）。`make.mjs $F derive check` 打印每个变量的值。

## 怎么选镜头

| 这一句要讲什么 | 用 |
|---|---|
| 一个问题、一条结论、一句古文、一个大数字 | card |
| 谁在做什么（实验、手工、动作、故事情节） | free（有人在做） |
| 在哪里、怎么走、谁和谁打 | map |
| 怎么算出来、量怎么变、为什么是这个公式 | derive |

同一种镜头不用连着用：讲解片常见“提问卡 → 手的操作 → 推导 → 引文卡 → 留题卡”。能用 card、map、derive 表达的就不写代码；free 只给真正要“演”的地方。

## 时间怎么算

每句的长度 = 配音长度 + 0.3 秒（至少 1.4 秒）；字卡和自由画面幕前留 0.6 秒、后留 0.7 秒；地图、推导幕按各自引擎的留白（`build` 打印实际时间表）。没有配音来源时按字数估。

## 命令

```bash
node $C/tools/make.mjs $F build            # 配音 → 各镜头编译 → 时间表 → 配乐、混音（几秒到半分钟）
node $C/tools/make.mjs $F sheet [--every 2]   # 拼板（统一时刻，每格标时刻和字幕）
node $C/tools/make.mjs $F stills 3.2 40    # 静帧（out/stills/）
node $C/tools/make.mjs $F check            # 各镜头的质检 + 全片检查 → out/check.md
node $C/tools/make.mjs $F film             # 逐帧渲染、拼帧、编码 → out/<片名>.mp4
node $C/tools/make.mjs $F voices           # 列出要配的每一句（用平台配音时）
node $C/tools/make.mjs $F map <步骤>       # 地图引擎的步骤：places、map、qa、fix
node $C/tools/make.mjs $F derive <步骤>    # 推导引擎的步骤：check、qa
```

## 内容约束（rules）

用户点名的约束原话先抄进 `$F/constraints.md`，能机器查的写成 `rules`，`check` 逐条核对旁白、字幕和画面上的字（画面上的字是 check 时一帧帧记下来的，字卡、自由画面、地图、推导都算）：

```json
"rules": {
  "must": ["李白", "床前明月光"],
  "must_say": ["思故乡"],
  "must_show": ["静夜思"],
  "never": ["下雪"],
  "order": ["李白", "床前明月光", "一起读"],
  "length": [50, 80],
  "scenes": [5, 9],
  "max_line": 14,
  "cps": 5,
  "note": ["语气温和，适合五年级"]
}
```

- `must`：旁白或画面上必须出现（比对时忽略空格和标点）；`must_say` 只认旁白，`must_show` 只认画面上的字。
- `never`：旁白、字幕、画面上一处都不能有。
- `order`：这几样第一次出现的先后。
- `length`、`scenes`：片长秒数、幕数的范围；`max_line`、`cps`：每句字数、每秒字数的上限（比默认严时写）。
- `note`：机器查不了的（语气、难度、风格），交付前自己逐条核对。

`check` 的“内容约束”一节列出每条 ✓ / ✗ 和证据，没做到的进“要处理的”；结果也写在 `out/rules.json`，交付时附上。
