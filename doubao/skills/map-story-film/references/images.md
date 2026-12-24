# 配图：真图优先，AI 图只补气氛

地图片里，知识（地名、路线、数字、引文）都由代码画；图只补代码画不出的东西。一条 2.5 分钟的片子配 2–8 张图就够。

## 1. 用哪种图

看观众会不会把这张图当真：

| 要表现的 | 用什么 |
|---|---|
| 真实人物的样子、文物、古籍、古迹 | **只用搜来的真图**（公有领域、有藏处），画像图注写“后人所绘”；搜不到就不配图，用地图和引文卡撑画面 |
| 只营造气氛：城池远景、沙漠、雪山、行军的背影 | 先搜古画；搜不到再用 AI 图，只画远景、背影、剪影，不画真实人物的正脸 |
| 近现代真人、革命题材人物 | 不用照片，也不用 AI 形象 |

- 用户坚持要 AI 画真实人物（如“人物头像增加代入感”）：先说明风险（观众会当成真画像）；还要就做，画像卡写 `"imagined": true`，画面标“AI 想象”，图注不写“某某像”。
- 不用 AI 给古画上色、扩图、修复：改过的就是 AI 图（`ai: true`、`evidence: false`），不能再写“某馆藏”。
- 同一条片子里既有真图又有 AI 图时，AI 图右上角自动标“AI 示意”。

## 2. 先搜：维基共享资源上的公有领域古画

```bash
C=$S/tools/image/commons.mjs
node $C search "Xuanzang" "玄奘三藏像"                   # 中英文都试
node $C info "File:Xuanzang w.jpg"                       # 许可、藏处、年代、尺寸、原图大小
node $C preview "File:Xuanzang w.jpg" --out $F/out/preview  # 小缩略图，用 Read 亲眼看画面对不对
```

1. 只用许可是 Public domain、CC0 的；优先有博物馆藏处的；没有出处和说明的不用。北京故宫数字文物库的图不能下载转载；剧照、现代插画、连环画不用。
2. **下载**：用户第 1 步同意过“20 MB 以内直接下”的，直接下，交付时列出下了哪几张；没同意过的，下载前先问（文件名、画的是什么、藏处、许可、大小）。
   `node $C get "File:…" --to $F --attribution "玄奘负笈图 · 东京国立博物馆藏"`：存进 `$F/assets/img/` 并登记进 assets.json（来源、许可从维基共享资源的说明里取），打印剧本里要写的图片 id。下载只从 upload.wikimedia.org、单张不超过 30 MB、只收 png/jpg/webp；原图太大或是 TIFF 时加 `--width 3840` 取缩略图。
3. **一般不用裁**：竖幅画像、长卷整屏时剧本写 `"fit": "contain"`（整幅显示）；画像卡会按比例放进画框。确实只要画里的一部分时再裁（Mac：`sips -s format jpeg -s formatOptions 90 --cropToHeightWidth 高 宽 --cropOffset 上 左 原图 --out $F/assets/img/新名.jpg`），裁出的新图用 `ingest.mjs $F --file assets/img/新名.jpg --not-ai --source … --license … --attribution …` 登记。
4. 别的来源的图（自己拍的、用户给的）也用 `ingest.mjs --file` 逐张登记，来源不同的图别一次批量登记。
5. 剧本里用 `"card": { "type": "portrait", "image": "<id>", "cap": "玄奘负笈图（后人所绘）", "cap2": "东京国立博物馆藏" }`，或整屏 `{ "type": "image", "image": "<id>", "move": "in" }`；竖幅画像、长卷整屏时写 `"fit": "contain"`，整幅显示不裁。
6. 图片只能是片子目录里的本地文件（`check` 会拦网址、绝对路径、`..`、目录外的链接、内容不是图片的文件）。

## 3. 再生：AI 氛围图

按顺序选：

- **当前 Agent 自带的生图工具**：在豆包工作里可以直接调用它的 Seedream 生图 skill。提示词只写画面内容（远景、背影、光线、画风），末尾加“画面中不出现任何文字、字母、数字、印章字、水印”；生成后下载到 `$F/assets/img/`，再登记：`node $S/tools/image/ingest.mjs $F --source "豆包工作 Seedream"`（会写成 `ai: true`、`evidence: false`）。
- **火山方舟接口**：`tools/image/seedream.mjs`（要用户自己设 `ARK_API_KEY`，没实测过）。
- **用户在即梦里手动生成**：把提示词给用户，下载后同样用 `ingest.mjs` 登记。

AI 图生成后用 `node $S/tools/image/ocr.mjs $F/assets/img` 查图里有没有字（只在 macOS 上可用），有字就重生成。整屏图宽度最好 ≥ 2150 像素。

## 4. 登记和标识

- 每张图都要在 `assets.json` 里有一条：`file`、`source`、`license`、`ai`、`evidence`（史料图 true，氛围图 false），工具会自动写；`check` 会查 AI 图有没有被当成史料图、画像卡用的是不是真图。
- 用了 AI 图，片头自动加“AI 生成”标识（不低于画面短边 5%）；发布时还要在抖音“高级设置”里声明“内容由 AI 生成”。
- 片尾自动列出真图的作品名和藏处、AI 图的张数。
