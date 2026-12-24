# Three.js 屏幕标注与稳定构图

本模块是 Three 路线的布局工具，不是新增渲染后端。源码位于 `assets/backends/three/src/three-layout.mjs`，初始化后的 Three 工程从 `src/three-layout.mjs` 导入。

## 两种坐标归属

- **固定 HUD**：标题、步骤、页脚等属于屏幕。使用 `addHud`，`position` 为 stage 内的 CSS 像素；它不跟随模型或相机。
- **世界锚定标签**：部件名称、尺寸说明等属于某个三维点。使用 `addWorld`，`anchor` 是指定 `object` 的局部坐标；未指定 `object` 时才表示世界坐标。模块每帧沿 `matrixWorld → camera.matrixWorldInverse → projectionMatrix → viewport` 投影。

不要把局部坐标直接当世界坐标，也不要只加 `object.position`。嵌套组的平移、旋转、缩放均由 `matrixWorld` 处理。标签文字、底板、引线在独立 SVG 屏幕层内共同布局，不加入模型组，不继承父对象的三维旋转、缩放或透视缩小。讲解文字不使用低清 CanvasTexture/Sprite。

## 接入

```js
import {createScreenLabels, fitCameraToObject} from './three-layout.mjs';

// runtime 应先加载 CodeVideo；不要在捕帧时等系统字体回退。
await document.fonts.load('500 24px "CodeVideo"');
await document.fonts.ready;

const viewport = {x: 0, y: 0, width, height}; // CSS 像素，原点在 stage 左上角
const labels = createScreenLabels({camera, canvas, container: stage,
  viewport, fontFamily: 'CodeVideo', fontSize: 24});
await labels.ready;
labels.addHud({id: 'title', text: '结构与运动', position: [64, 48],
  fontSize: 34, padding: 12});
labels.addWorld({id: 'part', object: partMesh, anchor: [0, 0.4, 0],
  text: '部件名称', offset: [28, -24], align: 'left', verticalAlign: 'bottom'});

// 在动画最大展开姿态或能够涵盖全程的边界上执行一次，避免逐帧重新 fit 造成呼吸缩放。
const framing = fitCameraToObject(camera, productRoot, {viewport,
  padding: {top: 150, right: 70, bottom: 70, left: 70}});
// 如果场景使用 OrbitControls，还需执行 controls.target.copy(framing.target)，
// 否则下一次 controls.update 会覆盖布局。

function renderFrame(frame) {
  const time = frame / fps;
  applyMotion(time); // 先更新模型与相机
  renderer.render(scene, camera);
  labels.update();   // 再投影并更新屏幕层；之后才截图捕帧
}

function diagnostics() { return {screenLabels: labels.diagnostics()}; }
function dispose() { labels.dispose(); }
```

`width/height`、`viewport`、`offset`、`position`、padding 与字体尺寸均为 **CSS 像素**。不要乘 `devicePixelRatio`，不要从 `canvas.width/height` 或 `getDrawingBufferSize()` 推算标注尺寸。DPR 只属于渲染器背板；SVG 文字始终按屏幕像素排版。

省略 `viewport` 时，模块通过 canvas 与 container 的 DOM 矩形计算偏移和大小，并处理 stage 的 CSS 缩放。可以传入 `viewport: () => currentViewport` 或调用 `setViewport()`。分屏、letterbox、带边框/内边距的 canvas，以及自定义 scissor，请明确提供实际绘图区的 **stage CSS 矩形**，不要传 WebGL 的左下角 framebuffer 坐标。stage 应是专用于渲染的定位容器。

## 标签 API

`addWorld` 与 `addHud` 返回传入的字符串 `id`。共同选项包括 `text`（字符串或函数）、`offset`、`align`（left/center/right）、`verticalAlign`（top/center/bottom）、`fontFamily/fontSize/fontWeight`、`padding`（数字或 `{x,y}`）、`color/background/backgroundOpacity`、`borderRadius`。

世界标注还支持 `object`、`anchor`（数组、Vector3 或返回该值的函数）、`lineColor/lineWidth`、`dotRadius`、`leader: false`。HUD 使用 `position`（数组、`{x,y}` 或函数）。文字更新使用 `setText(id, text)`；删除使用 `remove(id)`。

默认不把标签夹到画面边缘，也不把已经离屏的三维锚点伪装成可见点。确实需要标签约束时显式设置 `constrain: true`；这只改变标签框，真实投影锚点与引线起点保持原位。模块不自动解决标签互相碰撞，应按内容设计 offset 并检查整段动画。

## 可见性与检查

`projectAnchor()` 和每个标签的诊断明确返回 `visible/reason`：`visible`、`behind-camera`、`near-clip`、`far-clip`、`outside-viewport`、`object-hidden`、`non-finite`。空文字标注返回 `empty-text`。这里只判断投影/裁剪和对象显隐，**不做其他物体的遮挡射线检测**。

`labels.diagnostics()` 提供真实 `projectedAnchor`、`worldPoint`、`cameraPoint`、`ndc`、`depth`、`labelBox`、`leader.from/to/visible`、`labelOutOfBounds` 以及 stage/viewport。HUD 的 world/camera/NDC 为 null。隐藏标签保留投影原因，不保留伪造的屏幕框。引线终点始终在按真实字体测量得到的标签边缘；锚点落在标签内部时不画零意义引线。

`fitCameraToObject()` 支持透视与正交相机，保留相机方向，不修改对象变换；透视相机按 viewport 更新 aspect，正交相机更新 zoom，并在需要时扩大近远裁剪范围。返回 `center/target/position/distance/zoom/bounds`。相机父级可平移、旋转，但 fit 要求相机层级没有缩放，否则明确抛错；锚点投影本身不受此 fit 限制。fit 只涵盖调用时的世界包围盒，不宣称覆盖未经检查的未来动画姿态。

测试入口：`node --test tests/three-layout.test.mjs`。测试覆盖嵌套变换、动态相机、正交/透视裁剪、偏移 viewport、DPR、屏幕缩放、HUD 稳定、标签边界/引线、非对称标题留白、相机 view/lens offset，以及明确失败的无效输入。数学/DOM 适配器测试不代替正式浏览器的字体和逐帧看图验收。
