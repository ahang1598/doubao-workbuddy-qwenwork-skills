# 可选的 Three 棚拍模块

用于商品、机械结构、实体雕塑等需要材质和体积的画面。仅运行时依赖 `three`，已核对版本 `0.180.0`；不需要 React、HDRI、贴图、Blender 或网络资源。它不自动载入、不改其它路线，也不规定所有三维画面的镜头。示例是原创亚克力折叠灯概念，不是实际商品的保真模型。

## 复用

将本目录复制到任务工程，例如 `src/art-direction/three/`，安装或复用该工程已有的 `three`。在明确选用棚拍时导入：

```js
import {createStudio, disposeObject} from './art-direction/three/studio.mjs';
const studio = createStudio({canvas, width: 1280, height: 720,
  view: {viewHeight: 4.2, target: [0, 1.6, 0], direction: [3, 2, 9], shiftX: -0.15}});
studio.content.add(yourObject);
// 由当前帧直接赋值，不在导出时启动 requestAnimationFrame。
studio.render();
disposeObject(yourObject); // 只释放此对象拥有的几何与材质
studio.dispose();
```

`createStudio` 返回 `renderer / scene / camera / content / floor / key / fill / render / dispose`。色彩管理采用 sRGB 输出、ACES 色调映射；程序生成的柔光箱提供 PMREM 环境反射，方向光提供投影，粗糙地面承接实体。可调整 `background`、`floorColor`、`floorY`、`exposure`、`environmentIntensity`、`environmentColors`（主/侧/顶柔光箱）、`keyIntensity`、`fillIntensity`、`keyPosition`、`shadows` 和 `shadowSize`。`floorY` 变化时需同步移动物件。

相机采用显式的正交构图：`viewHeight` 是画面高度的世界单位，`target` 是取景目标，`direction` 从目标指向相机，`shiftX < 0` 把主体移向画面右侧，`shiftY` 同理。`composeCamera(camera, options)` 可独立使用；它只接受正交相机。传入已有 `camera` 时棚拍模块完全保留它的取景，透视镜头也可直接传入。需要近景、剖面、内部视角或较大的物体时按内容另设相机和投影范围，不强套本例。

传入已有 `renderer` 后，`dispose()` 不销毁它，并恢复模块修改的尺寸、像素比、阴影与色彩设置；不要同时让另一场景改变同一 renderer。模块只释放自己的 PMREM、地面、灯光和自建 renderer。内容、外部纹理由调用方管理；`disposeObject(object, {textures: [ownedTexture]})` 支持明确释放自有纹理，避免误删共享资源。

## 示例与固定时间

`example.js` 导出 `createPleat()` 与 `setup({canvas,width,height,fps})`。后者具备 Three 路线的 `renderFrame(frame) / diagnostics() / dispose()` 接口；导入后可作为自定义 scene 使用。示例本体含真实厚度与倒角的亚克力折页、黄铜竖向铰链、发光条和金属底座；4 秒循环逐帧计算折叠角与每个连接点；`setTime(t)` 是纯时间求值，可前后随机寻帧。页面标题是独立 HTML 编排，不会被 `setup()` 自动注入导出工程；需要时将文案排版一并接入工程。

本目录只带源码。使用工程内已有的 esbuild 本地打包，输出放任务预览目录，不把 bundle 放进 skill：

```sh
mkdir -p work/three-preview
npx --no-install esbuild src/art-direction/three/example.js --bundle --format=iife --platform=browser --target=es2020 --outfile=work/three-preview/example.bundle.js
cp src/art-direction/three/example.html work/three-preview/index.html
```

在预览的 `index.html` 中把字体 URL 改为实际的本地字体路径，或将随包 `assets/remotion-template/public/fonts/NotoSansSC-Regular.otf` 复制到预览目录并改为 `./NotoSansSC-Regular.otf`。通过本地静态服务器打开。若用文件 URL 打开，页面和 bundle 可离线运行，字体是否允许加载取决于浏览器的本地文件策略。

- `index.html?t=0` / `index.html?t=1.5`：固定时间，无自动动画。
- `index.html?play=1`：仅供观察运动的本地播放。
- 页面就绪后 `window.__artPreview.setTime(1.5)` 或 `renderFrame(45)`；`data-ready="true"` 表示初始化和字体等待已完成。`diagnostics()` 返回真实 renderer 统计，不代表美术验收。

画布固定为 1280×720，页面按窗口等比缩放。字体可沿用包内 Noto Sans SC 及其许可。此页是内部视觉资产示例，没有音轨；制作讲解视频仍按 skill 接入包内豆包音色，展示片的音乐按具体作品选择。打包、几何与矩阵检查不能替代实际浏览器 GPU 画面及成片视听检查。

舞台外的“下载当前画面PNG”由点击触发本地 Blob 下载。`preview-export.js` 在字体就绪后，将新渲染的 WebGL 画布立即复制到 1280×720 Canvas，再按页面实际 CSS 位置重绘完整中文排版；不使用 DOM 截图库，不包含控制按钮，也不上传数据。页面提供“播放4秒循环”（`?play=1`）和“定格”（`?t=1.5`）普通链接；这是交互视觉示范，播放性能受浏览器负载影响。

示范页不导出视频文件。正式视频使用已选择的 Three 后端 `renderFrame(frame)` 逐帧管线，并将需要的中文排版和音轨接入正式工程。浏览器演示成功与 PNG 下载成功不代表视频已导出或通过视听验收。

亚克力使用 `MeshPhysicalMaterial` 的 `transmission / thickness / ior / attenuationColor`，边缘为独立材质，暖冷环境反射随折页角度变化。Three 的标准实时透射不包含完整多层折射、焦散或透明彩色阴影；示例让透光板片不投射假实心阴影，由金属结构提供投影与接触关系。若镜头依赖这些光学现象，应在本版六路线与现有可用素材范围内评估实现；无法满足时据实说明，不自动启用Blender。


尺寸改变时调用 `studio.resize(width,height,pixelRatio)`，让 drawing buffer 与相机投影一起更新；不只修改 canvas 的 CSS。默认尺寸为1920×1080、pixelRatio=1。传入外部相机时保留其姿态，resize只更新画幅相关投影。
