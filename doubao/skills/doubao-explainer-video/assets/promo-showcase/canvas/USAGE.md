# 宣传片二维包装与两段实际作品

这组源码演示“用途问题卡 → 真实作品”的宣传节奏。它不是后端能力清单，也不是完整宣传片；可抽取片头、问题卡、片尾或任一案例用于自己的时间线。模块只做画面，配乐、音效及最终视频由公共合成计划统一安排。

所有绘图函数都是纯时间函数：同样的 `time`、尺寸、文字和字体得到同样的画面，可任意跳帧。没有外部网络资源、DOM 绘图依赖、墙钟或累积画布状态。内部设计坐标为 1920×1080，默认示例实际输出为 **1280×720、30 fps、8 秒、240 帧**。改变宽高时请保持 16:9；竖版需要重新排版，不能直接拉伸。

## 导入与接口

```js
import {
  drawCodeIntro, drawQuestionCard, drawOutro,
  drawHanddrawnStory, drawNeonScene, drawPromoSample,
} from './index.mjs';

drawQuestionCard(ctx, {
  width: 1280, height: 720,
  time: frame / fps,             // 本段内的秒数
  fontFamily: 'CodeVideo',        // 调用方已加载/注册的字体别名
  number: '03', keyword: '三维', suffix: '视频？',
  accent: '#b7caed', caption: '让形状拥有光影与质感。',
});
```

`ctx` 为浏览器 `CanvasRenderingContext2D` 或 `@napi-rs/canvas` 的 2D 上下文。公共参数：`width`、`height` 默认取 `ctx.canvas`；`time` 为有限数值，缺省 0；`fontFamily` 默认 `Promo Noto Sans SC`。每次绘制覆盖完整画面，保存并恢复调用方的 Canvas 状态。不要把它当透明前景层。

| 函数 | 默认推荐段长 | 可修改文字 | 可见动作 |
| --- | --- | --- | --- |
| `drawCodeIntro` | 2.4 秒 | `eyebrow`、`line1`、`line2`、`footer` | 代码列推进，大标题进入 |
| `drawQuestionCard` | 1 秒 | `number`、`eyebrow`、`lead`、`keyword`、`suffix`、`caption`；`accent` 配色 | 大字短促进入，侧面细光线推进 |
| `drawHanddrawnStory` | 3 秒 | `number`、`eyebrow`、`headline`、`arrowLabel`、`fromLabel`、`toLabel`、`footer` | 笔尖描电脑、连接箭头、视频图标；上盖真实合拢再轻抬 |
| `drawNeonScene` | 3 秒 | `number`、`eyebrow`、`title`、`subtitle`、`footer` | 文字进入、透视网格持续向前、两次短促局部故障 |
| `drawOutro` | 2.4 秒 | `brand`、`headline`、`question`、`footer` | 暖光缓动，品牌与结语进入 |
| `drawPromoSample` | 固定 8 秒 | `entryFlash`；两组文字见 [sample.mjs](sample.mjs) | 按下面的节奏硬切，案例进入短闪白 |

问题卡的 `keyword + suffix`、霓虹 `title` 自动适配限定宽度；其它文字按给定字号绘制。建议问题卡关键词 2–4 个汉字、手绘大标题不超过 12 个汉字、霓虹主标题不超过 12 个拉丁字母；改长文案后重看实际帧。文本的“粗”来自显式字重和少量同色描边，避免仅写 `900` 而把细字误当成粗字。

## 8 秒可用时间线

| 全片时间 | 场景 | 可读状态与动作窗口 |
| --- | --- | --- |
| 0–1 秒 | 想做手绘视频？ | 0.26 秒后完整问题卡 |
| 1–4 秒 | 代码 → 视频 | 1.03–1.67 描电脑；1.66–2.06 画箭头；2.02–2.89 画视频图标；2.7–3.7 场记板抬起、合拢与轻抬；3.7 秒后完整停留 |
| 4–5 秒 | 想做潮流视频？ | 4.26 秒后完整问题卡 |
| 5–8 秒 | NEON FLOW | 5–5.52 秒标题进入；全段网格推进；6.28–6.39、7.37–7.44 秒局部故障，其余时间大字保持清晰 |

片头片尾未塞进这 8 秒。需要扩成完整宣传片时，把更多“问题卡 + 已制作的具体案例”接入同一总时间线，再统一加片头、收尾和声音；不逐段生成独立配乐。

样段在 1 秒、5 秒的案例进入时叠加约 0.12 秒白层并迅速退去，完全由绝对时间计算，场景主体随后恢复正常色彩。这只是参考包装的可选手法，`drawPromoSample(ctx, {...options, entryFlash: false})` 可关闭；单独调用两个案例函数不会自动闪白。`drawOutro` 的缺省品牌为 `code-video`，可以按项目传入 `brand`。

## 字体与依赖

复用包内 `assets/remotion-template/public/fonts/NotoSansSC-Regular.otf`，许可为同目录 `OFL.txt`。不依赖操作系统中的中文字体，不下载新的字体，也不把 `node_modules` 放进素材包。

Node 示例用 `@napi-rs/canvas` **0.1.68**，与 `native-canvas` 路线一致。调用方必须先注册字体：

```js
import {createCanvas, GlobalFonts} from '@napi-rs/canvas';
GlobalFonts.registerFromPath('/实际包根/assets/remotion-template/public/fonts/NotoSansSC-Regular.otf', 'CodeVideo');
const canvas = createCanvas(1280, 720);
drawPromoSample(canvas.getContext('2d'), {
  width: 1280, height: 720, time: 3.55, fontFamily: 'CodeVideo',
});
```

浏览器示例 [example.html](example.html) 使用同一字体的相对地址；从包根启动一个本地 HTTP 服务后打开该文件。页面等待字体就绪再绘制，提供播放、逐时寻帧和 `window.renderFrame(time, kind)` 捕帧钩子；`kind` 为 `sample` / `intro` / `outro`，`window.__PROMO_READY__` 为就绪标记。浏览器和 Skia 的抗锯齿可能不同，不保证像素一致。

## 导出 PNG 与接入成片

从已经装好本路线依赖的环境调用 [example-native.mjs](example-native.mjs)，或把 `PROMO_CANVAS_MODULE` 指向已有兼容依赖的 `index.js`。`PROMO_FONT` 仅用于字体位置改变时显式指定。不要为了这个示例重装六条路线。

```sh
PROMO_CANVAS_MODULE=/实际项目/node_modules/@napi-rs/canvas/index.js \
node /实际包根/assets/promo-showcase/canvas/example-native.mjs \
  --out /任务目录/work/promo-canvas --width 1280 --height 720 --fps 30 --frames
```

省略 `--frames` 只出 10 张代表 PNG；带 `--frames` 另出 `frames/frame-000000.png` 至 `frame-000239.png` 和说明规格、顺序的 `canvas-manifest.json`。这些是内部无声音画检查材料，脚本不编码 MP4，不代表声音要求已完成。检查目录必须在任务工作区，不能写回 skill 的源码目录。

在原生 Canvas 项目中，也可把 [sample.mjs](sample.mjs) 的 `drawFrame(ctx, config)` 作为入口；它会以 `config.frame / config.fps` 驱动画面，并使用原生模板的 `CodeVideo` 字体别名。跨后端拼接时按总时间线统一为同一尺寸和帧率：例如前 240 帧为本样片，接 30 帧三维问题卡，再接 90 帧三维案例，得到 1280×720 / 30 fps / 12 秒视觉段。

## 代表帧及动作检查

先检查 0.60 秒问题卡、3.55 秒手绘主画面、6.50 秒霓虹主画面；再看 1.38、2.50 秒的笔尖与图标关系，以及 6.28–6.39 秒故障窗口。完整顺序渲染后检查 1、4、5 秒边界，确认是有意硬切且没有缺帧。

可接受的改动应保留具体对象：手绘案例要能看见电脑、代码符号、箭头、场记板和播放图标；霓虹案例应同时看见大字、太阳、城市与透视网格。底色与色团只是衬底，不能代替这些主体。不要把本案例中的文案换成框架名称并宣称已展示该能力。

代码开场默认使用装饰性代码文本，不是当前影片源码。若镜头要证明代码与画面对应，应替换为本次实际可运行的代码片段。复制浏览器示例到其他目录时同步调整字体相对地址；Node示例可用PROMO_FONT指定实际字体。
