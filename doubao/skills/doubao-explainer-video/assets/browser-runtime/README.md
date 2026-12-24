# 独立浏览器后端运行约定

初始化器把本目录复制到选定工程，再复制 `svg-canvas`、`p5` 或 `three` 的内容。这里只共享捕帧设施，不引入 React 或 Remotion。每个工程自己的 package.json 只声明本路线依赖，不安装其余路线。

默认 `video-config.json` 为 1920×1080、24 FPS、48 帧（2 秒）。这是内部无声 smoke 示例，不代表正式视频；正式任务须按用户要求的时长调整 frames 并补齐实际内容与音轨。讲解固定使用包内豆包参考旁白，展示/角色动效默认自主配律动音乐；纯音乐不读取voice-profiles或执行旁白登记，实际声音通过选定合成出口接入。

`render-profile.json` 单独记录用途，缺省为 `{"mode":"final"}`。final 在加载依赖或启动浏览器前要求原生短边 ≥1080；更小的内部探针须显式设为 `{"mode":"preview"}`，其回执 `deliveryReady:false`，不能当成正式高清交付。用户明确要求其他尺寸时才用 `{"mode":"custom","reason":"用户指定的尺寸与用途"}`；custom 会保留原因，不声称满足默认高清门槛。低分辨率输出不能靠放大编码来满足 final。

## 运行

在初始化后的工程根目录执行：

```sh
npm ci
CODE_VIDEO_BROWSER_EXECUTABLE='/absolute/path/to/chrome' npm run render
npm test
```

依赖安装按用户授权和当前网络环境执行。渲染使用 `puppeteer-core` 和本机已有 Chrome/Chromium，不下载浏览器。未设置变量时只探测常见安装路径，找不到会报 `BROWSER_NOT_FOUND`。

```sh
npm run render -- --frames=12-23 --out=out/detail
npm run render -- --overwrite
FFMPEG_PATH='/absolute/path/to/ffmpeg' npm run render -- --out=out/mp4 --mp4
```

帧范围是全片 **闭区间**，有效帧为 `0..frames-1`。局部渲染仍向组件传递原始帧号，PNG 保留原始编号；输出片段的播放时长是捕获帧数除以 FPS。MP4 为可选无声音轨编码；无 FFmpeg 时仍能导出 PNG。MP4 路径使用 libx264/yuv420p、CRF 18，要求宽高为偶数。ffmpeg 是否包含编码器以本机实际环境为准。

默认产物是 `out/frames/frame-000000.png` 等与 `out/render-result.json`。结果记录实际成功捕获帧数、首末帧、尺寸、FPS、seed 和 `hasAudio:false`；失败捕帧不生成成功结果。可选编码失败时保留真实 PNG 结果。输出目录已有帧时需换目录或显式 `--overwrite`，不会静默混入旧帧。

执行器可传 `--requested-backend=svg-canvas|p5|three` 和 `--run-id=安全ID`；直接运行时分别取工程声明与新生成的 UUID。指定路线、`package.json.codeVideoBackend` 与存在时的 `backend-project.json.backend` 必须一致。p5/Three 还要求对应包实际贡献 bundle 代码，不能只修改标签；未使用而被 tree-shaking 移除的导入不算通过。

## 回执与验证含义

回执 `schemaVersion:2` 保留原有帧路径与规格字段，新增：

- `runId`、`requestedBackend`：本次执行身份；`backend` 保留为兼容别名。
- `status:"frames-only"`、`format:"png-sequence"`：默认成功只表示导出了帧。可选 MP4 编码成功后才有 `video` 和 `status:"complete"`，并标记 `validation.video:"encoded-not-probed"`。
- `expected` 与 `actual`：计划规格与已检查的 PNG 尺寸/帧数。PNG 不含帧率，因此不把计划 FPS 声称为测得的媒体 FPS。
- `fingerprints`：浏览器源码/导入素材、config、package.json、可选 lockfile 及实际 bundle 的 SHA-256。`sourceFiles` 列出参与源码指纹的路径。渲染期间相关输入变化会失败。
- `backendEvidence`：esbuild metafile 中实际贡献代码的包及版本、所需引擎检查结果、通过 `loadOptional` 成功解析的模块、捕获到的 Canvas context 类型和可选场景 diagnostics。bundle 中存在某个库不等于已经证明画面质量。
- `bundleOutputs`、`servedAssets`：构建产物与实际提供的本地素材指纹。
- `renderProfile`、`resolutionReady`：输出用途与尺寸门槛状态。所有原生PNG/MP4都是 `artifactRole:"visual-only"`、`deliveryStage:"intermediate"`，顶层 `deliveryReady` 固定为 false；完整高清画面也须经公共合成接入所需声音与字幕，才可检查最终交付。
- `backendEvidence.rasterResolution`：每帧检查可见 Canvas 像素尺寸及 WebGL 的实际 drawing buffer，记录显示尺寸和原生尺寸；拒绝内部低清后用 CSS 放大。该检查不等于验证每张纹理或离屏后处理的精度，仍需代表帧视觉检查。
- `backendEvidence.viewport`：实际固定 stage 的位置、CSS 宽高与 `pixelRatio:1`，来源为 `fixed-page-viewport`；stage/body 的缩放、位移、滤镜或 DPR 变化会失败。
- `backendEvidence.fonts`：默认字体 `CodeVideo` 的本地 URL、`status:"loaded"` 与 `loadedBeforeSetup:true`。它证明默认字体在模块导入及 setup 前已加载，不等于验证每个自定义字体或每个字形的视觉效果。
- `backendEvidence.textLayers`：由 `createTextLayer` 创建的原生二维文字层的 id、背板尺寸和 `source:"native-2d-overlay"`。
- `backendEvidence.renderTargets`：通过 `quality.watchPrimaryRenderTarget` 注册的主场景颜色缓冲，以及 `diagnostics.primaryRenderTargets` 上报的当帧尺寸。包含 `status`、`trackedRenderers`、`targets`、`diagnosticTargets`、`checksPerFrame`。未声明主目标时是 `not-declared`，不会假称所有纹理或后处理缓冲均已检查。
- `backendEvidence.canvasBlits`：实际观察到的 2D canvas→canvas `drawImage` 次数、像素画放大次数及明确声明的辅助效果例外。Three 路线检查所有观察到的 2D canvas，其他路线仅检查 `createTextLayer()` 文字层，范围写入 `scope`。`effectExceptions` 保留 `kind/reason/name`、源尺寸、实际放大次数和最后一次源裁剪/目标像素尺寸；例外不是主画面或文字低清放大的许可。
- `validation`：PNG 头部尺寸、帧数、所需引擎 bundle 和浏览器错误检查的结果；另含 `nativeRasterResolution`、`viewport`、`fontAvailability`、`primaryRenderTargets`、`canvasBlits` 状态。`primaryRenderTargets` 可为 `not-declared`，缺失证据为 `not-checked`；`visual:"not-reviewed"` 明确尚未做视觉验收。

判断本次执行须同时核对退出码、runId 和输入指纹；旧回执存在不能证明新请求成功。统一执行器可为每次执行使用独立输出目录。

## 场景接口

`src/scene.js` 必须导出：

```js
export async function setup({canvas, stage, viewport, width, height, fps, frames,
  seed, fontFamily, fonts, createTextLayer, quality, loadOptional}) {
  // 默认 CodeVideo 已就绪；其他异步资源仍在这里 await。
  const text = createTextLayer({id: 'captions', zIndex: 100});
  text.context.font = `32px "${fontFamily}"`;
  return {
    async renderFrame(frame) {
      // 先绘制当前帧主场景，再绘制原生屏幕文字，不启动自行推进的循环。
      text.clear();
      text.context.fillText('当前步骤', 64, 96);
    },
    dispose() { text.dispose(); /* 同时释放自己的图形资源 */ },
    diagnostics() { /* 可选：返回有限 JSON 数据；渲染异常应抛错 */ },
  };
}
```

`setup` 只调用一次；`renderFrame` 可异步，须能在同一初始化状态下重复/乱序求同一帧。默认捕帧顺序是递增，但直接选择后半段时不会预跑前半段。累积模拟应由组件固定步长重放、恢复检查点或预计算，不能把顺序状态伪装为随机寻帧。

可选 `diagnostics()` 在每次绘制后运行，可异步；返回的数据写入回执，抛出的异常会中止捕帧。Three 示例另将 shader 编译/链接错误转成异常，并检查 context loss；自定义 shader/离屏渲染可补充自己的诊断。页面 `console.error`、未捕获异常、资源失败和图形上下文丢失均视为渲染失败，不能让一个尺寸正确的空白 PNG 充当成功结果。用于正常提示的信息请用 `console.log/warn`。

运行时提供画布及固定尺寸的 `stage`（`#stage` DOM），可在该区域添加 SVG 或 HTML。截图捕获完整 stage 区域，包括 WebGL、Canvas 和 DOM/SVG 叠层，不是只导出主 canvas。`viewport` 是冻结对象，字段为 `width,height,cssWidth,cssHeight,pixelWidth,pixelHeight,pixelRatio`；当前捕帧固定 DPR 1，所以 CSS 尺寸与像素尺寸相同。投影标注用 CSS 像素，不能再乘一次 DPR。

`createTextLayer({id?,zIndex?})` 返回 `{canvas,context,width,height,clear,dispose}`；背板原生匹配输出尺寸，默认字体为 `32px "CodeVideo"`。`clear()` 暂时重置变换后清屏，再恢复调用者的绘图状态。文字层不能经 CSS blur/filter 降质；释放时调用 `dispose()`，runtime 清理时也会移除其余由它创建的文字层。

使用场景帧/FPS计算时间，禁止以墙钟、计时器、`deltaTime` 或默认动画循环作为画面时间源。随机过程需使用 `seed`，且固定随机调用顺序；固定 seed 不会自动修复累积状态。

主画布原生宽高须匹配实际显示像素。Three 的 `setSize(width,height,false)` 与 WebGL drawing buffer、p5 的 `createCanvas(width,height)`、Canvas 的 `width/height` 属性都不能退回 640×360 再拉伸。纯 SVG 不受画布像素限制。只有用户或设计明确采用像素风时，才可给相应画布同时设置 `canvas.dataset.codeVideoPixelArt='true'` 与 `image-rendering:pixelated`；此例外保留锐利像素块，不是允许普通文字或图解低清放大。

### 主渲染目标与低频辅助效果

`quality.trackRenderer(renderer)` 监测已注册主目标的绑定；`quality.watchPrimaryRenderTarget(target,{name?})` 声明实际负责主场景颜色/清晰细节的 RenderTarget，声明时、绑定时和每帧都会检查其 width/height。例如 composer 的 read/write 主颜色缓冲都应声明。自定义管线也可在 `diagnostics()` 返回 `primaryRenderTargets: [{name,width,height}]`，数值必须从当帧真实目标读取。低分辨率 shadow map 或 bloom 中间层不是主颜色目标，不应为了通过检查虚报成主目标，也不因它们较小就自动判错。

Three 路线的 Canvas `drawImage` 默认拒绝把低清中间 canvas 放大到目标背板；同时计入源裁剪尺寸和当前 2D 变换。该中间缓冲检查不限制 p5 / SVG-Canvas 路线的正常笔刷印章和有意放大，但所有路线的 `createTextLayer()` 原生文字层仍检查低清 canvas 放大，原有可见画布和背板尺寸检查也保持启用。明确像素画沿用原有规则：源 `dataset.codeVideoPixelArt='true'`，目标 context 的 `imageSmoothingEnabled=false`。此规则没有被辅助效果例外替换。

仅对**专用、离屏、低频辅助效果**可调用：

```js
const glow = document.createElement('canvas'); // 不挂到 stage；不是主图或文字缓冲
glow.width = 256; glow.height = 144;
const g = glow.getContext('2d');
const gradient = g.createRadialGradient(128, 72, 0, 128, 72, 140);
gradient.addColorStop(0, 'rgba(75,180,220,0.22)');
gradient.addColorStop(1, 'rgba(75,180,220,0)');
g.fillStyle = gradient;
g.fillRect(0, 0, glow.width, glow.height);
quality.allowLowResolutionEffect(glow, {
  kind: 'soft-glow', // gradient | soft-glow | blurred-shadow
  name: 'background-glow',
  reason: '仅生成平滑背景光晕，不包含主体细节、图表或文字。',
});
// 每帧在主场景/文字下方合成。主画布仍须原生输出尺寸。
mainContext.drawImage(glow, 0, 0, width, height);
```

例外要求非空理由，且会检查已观察到的真实绘制操作：允许整张缓冲的渐变/纯色填充，或用纯 `context.filter='blur(Npx)'`（N≥2，源像素）绘制的填充/描边图形。`shadowBlur` 仅给投影加模糊，原形状可能仍有硬边，因此单靠该属性不够。径向光晕可直接使用整张缓冲的径向渐变。

不能用例外包装根画布、原生文字层、可见 canvas、WebGL 主场景、`fillText/strokeText`、`drawImage` 带入的图像、`putImageData` 像素内容，或用 `clip()` 裁出硬边的形状。声明后再加入这类内容，下一次放大仍会失败。应使用新建的专用效果画布，不要复用曾承载文字/主图的缓冲。仅设置 kind/reason 不会让未知或未观察的像素来源自动通过。

这是一项有限范围的来源审计，不是自动判断所有图片、ImageBitmap、GPU 纹理或渐变的艺术用途。低频理由和实际观感仍须看图核对；不得以该例外代替原生主体/字体清晰度。`stage`、可见画布、主颜色缓冲的严格尺寸检查继续生效。

## 字体与素材

素材放在本工程 `public/`，浏览器 URL 为 `/assets/相对路径`。模块由 esbuild 本地打包，由 127.0.0.1 HTTP 服务提供；远程请求会阻断并报告，不能依赖 CDN 或临时签名 URL。

支持在场景中 `import './style.css'`：JS、CSS 及其导入的字体/图片等资产全部在内存构建，通过 `/build/` 提供，生成的 CSS 自动加入页面 link，无须自己注入。源码可导入常见图片/字体/WASM/模型文件获得本地构建 URL；`.glsl/.frag/.vert` 按文本导入。`public/` 服务也提供 JS/MJS、CSS 与 WASM 的正确 MIME，供本地模块和 Worker 使用。动态 Worker 或加载器内部的额外依赖仍须放入本地素材并等待就绪。

默认字体从 `/assets/fonts/NotoSansSC-Regular.otf` 以 `CodeVideo` 注册。运行时先显式调用 `FontFace.load()`、加入 `document.fonts` 并核对可用，再导入 scene/optional 模块、调用 setup，避免模块顶层把回退字体永久画进缓存。该字体必须由工程带在 `public/fonts/`，缺失或损坏将失败，不静默回退到系统字体。

`setup` 获得 `fontFamily:'CodeVideo'` 和 `fonts`，后者包含默认字体证据字段以及 `load(family,url,descriptors?)`。需要其他字体时可 `await fonts.load('Heading','/assets/fonts/Heading.woff2',{weight:'700'})`，URL 只接受本地 `/assets/` 或 `/build/`；不要依赖外网字体。运行时随后仍等待 `document.fonts.ready`、DOM 图片 decode 以及绘制 promise。Three 的纹理/模型、Canvas ImageBitmap、视频定位等其他异步资源由 setup/renderFrame 自行 await。加载失败、页面异常和请求失败会中止渲染，不能把未加载画面当作成功。

## 可选 GSAP / p5.brush

默认不安装这两个包。只在采用时安装所选包、固定并保留实际验证版本，在 `src/optional-modules.js` 注册动态导入，例如：

```js
export const optionalModules = {
  gsap: () => import('gsap'),
  // 仅选择 p5.brush 1.1.4 时启用：'p5.brush': () => import('p5.brush/src/index.js'),
};
```

然后在 `setup` 中 `await loadOptional('gsap')`。GSAP 时间线须 paused，按 `frame/fps` seek，不以 ticker 自动推进；含回调或 from 初始值的动画须验证乱序寻帧。

**p5.brush 不在默认依赖中。** p5 工程的可选示例固定 p5.brush 1.1.4 / p5 1.11.3，已核对实际包的 ESM API，并通过构建与 API 单测；实际浏览器纹理捕帧仍未验证。启用步骤见该工程 BACKEND.md。基础 p5 示例只画 p5 原生几何，不把它称为 brush 渲染。

## 验证范围

可在安装过依赖的初始化工程运行 `npm test`；维护者也可设置 `CODE_VIDEO_TEST_PROJECT` 指向已有 esbuild 的测试工程后运行 `node --test tests/*.test.mjs`。测试实际执行配置/尺寸检查、真实 esbuild 多产物构建与 bootstrap 异常传播，以及 DOM/Canvas 适配器上的字体等待、stage/DPR、文字层、主渲染目标、drawImage 严格检查、像素画和有限辅助效果例外。它们不等于真实浏览器、GPU 或字形看图验收。

正式验证还应捕获目标浏览器的 PNG/视频，检查模型、字体、逐帧标注、裁切与动作。若宿主拒绝 Chromium 启动，例如 macOS 的 `bootstrap_check_in: Permission denied`，应如实记录宿主限制，改在允许启动或已经可用的浏览器环境验证；不要添加关闭安全隔离等参数掩盖限制。回执中的 `visual:"not-reviewed"` 不能用 unit tests 或成功打包自行改写为视觉验收通过。
