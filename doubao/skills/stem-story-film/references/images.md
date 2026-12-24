# 配图：数理片一般不用图

数理片的知识（公式、数、图像、模拟）都由代码画，大多数片子一张图都不用。只有两种情况要图：

| 要表现的 | 用什么 |
|---|---|
| 科学家本人、历史手稿、原版书页、真实的实验装置 | **只用搜来的真图**（公有领域、有出处）；搜不到就用文字卡（`card` 的 `info`）或引文卡 |
| 只营造气氛：星空、实验室远景、教室的背影 | 先搜公有领域图；搜不到再用 AI 图，只画远景、背影，不画真实人物的正脸；AI 图里不能有字 |

- 用户坚持要 AI 画真实人物：先说明风险（观众会当成真画像）；还要就做，画像卡写 `"imagined": true`，画面标“AI 想象”。
- 画面上的公式、数字、图表一律用代码画，不让 AI 图带出来（像素模型写不对公式）。

## 1. 先搜：维基共享资源

```bash
C=$S/tools/image/commons.mjs
node $C search "Carl Friedrich Gauss" "高斯"              # 中英文都试
node $C info "File:Carl Friedrich Gauss 1840 by Jensen.jpg"   # 许可、藏处、年代、尺寸、原图大小
node $C preview "File:…" --out $F/out/preview            # 小缩略图，用 Read 亲眼看对不对
```

1. 只用许可是 Public domain、CC0 的；优先有机构藏处的；没有出处和说明的不用。
2. **下载前问用户**（第 1 步一次问完）：文件名、画的是什么、出处、许可、大小。同意后一条命令下载并登记：
   ```bash
   node $C get "File:…" --to $F --width 1600 --attribution "高斯像 · Christian Albrecht Jensen 绘，1840"
   ```
   存进 `$F/assets/img/`、登记进 `assets.json`，打印剧本里要写的图片 id。下载走安全模块：只连维基共享资源，单张不超过 30 MB，只收 png、jpg、webp。画像卡只显示约 420 像素宽，`--width 1600` 就够。
3. 剧本里用 `"card": { "type": "portrait", "image": "<id>", "cap": "高斯像（1840 年）", "cap2": "Christian Albrecht Jensen 绘" }`。
4. 图片只认片子目录里的本地文件：剧本、custom.js 里不能写网址或目录外的路径（`check` 和引擎都会拦下）。
5. 在世人物（如获奖的数学家）的照片多数不是公有领域：没有明确授权就不用，改用文字卡写名字、单位、获奖年份。

## 2. 再生：AI 氛围图

- 当前 Agent 自带的生图工具（豆包工作里的 Seedream 生图 skill）：提示词只写画面内容，末尾加“画面中不出现任何文字、字母、数字、公式、水印”；生成后下载到 `$F/assets/img/`，再登记：`node $S/tools/image/ingest.mjs $F --source "豆包工作 Seedream"`（自动写成 `ai: true`、`evidence: false`）。
- 火山方舟接口：`tools/image/seedream.mjs`（要用户自己设 `ARK_API_KEY`，密钥只从环境变量读、不写进文件；返回的图只从方舟的存储域名下载；没实测过）。
- 生成后用 `node $S/tools/image/ocr.mjs $F/assets/img` 查图里有没有字（只在 macOS 上可用），有字就重生成。

## 3. 登记和标识

- 每张图都要在 `assets.json` 里有一条：`file`、`source`、`license`、`ai`、`evidence`，工具会自动写；`check` 会查 AI 图有没有被当成真图。
- 用了 AI 图，片头自动加“AI 生成”标识；发布时还要在抖音“高级设置”里声明“内容由 AI 生成”。片尾自动列出真图的出处、AI 图的张数。
