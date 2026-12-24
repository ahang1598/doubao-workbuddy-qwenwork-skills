# 原创三维材质雕塑

用于三维产品/抽象雕塑类宣传画面。`scene.mjs` 提供橙色实体扭结、薄荷色环、金属球、透射球、舞台与小几何体。动作由绝对时间决定，模型使用真正的网格和相机，不将图片侧转冒充实体旋转。

选用时复制本目录，并保留其相对引用的 `../../art-direction/three/studio.mjs`，或调整该导入为实际文件位置。运行依赖仅 `three@0.180.0`。不需要外网贴图或Blender。

```js
import {setup} from './promo-showcase/three/scene.mjs';
const scene = await setup({canvas, width: 1280, height: 720, fps: 30});
scene.renderFrame(60);
// 捕帧后可以任意寻帧；完成时释放资源。
scene.dispose();
```

`setup()` 返回 `renderFrame(frame)`、`setTime(seconds)`、`diagnostics()`、`dispose()`，可接入已选Three后端的同名接口。`createSculpture()` 可单独提供对象和时间求值，以便使用自己的舞台或相机。颜色、位置、物件和灯光均可在源码中调整。

本例不含字幕或声音，正式宣传片应由已选合成方案添加品牌/文字和音乐。`diagnostics()` 只报告真实绘制统计，不判断美术。Three标准实时透射有自身光学限制，本例不宣称完整焦散或多层折射。

发布验证记录见[样例实测](validation.json)。这些短段验证不代表已生成完整60秒宣传片或已在所有云电脑运行。
