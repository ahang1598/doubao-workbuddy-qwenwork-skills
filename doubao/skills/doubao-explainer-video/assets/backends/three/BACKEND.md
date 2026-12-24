# Three.js

本工程直接使用 Three.js WebGLRenderer，不使用 React、React Three Fiber 或 Remotion。每一帧由显式 `renderFrame(frame)` 设置物体、轨道与相机状态后调用 renderer.render，不启动 requestAnimationFrame 动画循环。

初始化/运行声明为 Three 时，共用构建器要求 `three` 实际贡献 bundle 代码。示例启用 shader 编译错误检查并通过 `onShaderError` 抛出异常；`diagnostics()` 记录 draw calls/triangles 并检查 context loss。共用运行时也监听页面 console.error 与图形上下文丢失，错误不会仅凭 PNG 尺寸正确被登记为成功。回执中的包证据和诊断不等于视觉验收。

运行和输出见 README.md。需要本地浏览器可以建立 WebGL 上下文；无可用图形上下文会失败并报告，不自动假称三维已渲染。代码中帧号决定动画，同环境下可重复定位；跨浏览器、驱动或 GPU 的像素完全一致不是此工程的承诺。

新增 GLTF、纹理和字体时使用本地 public/ 文件，通过 `/assets/...` 读取；在 setup 中 await 对应 loader 完成。物理积分、粒子模拟、动画混合器与自定义 shader 时间需独立处理随机寻帧，不能依赖前一帧状态。基础 smoke 仅展示原生几何和光照，不依赖外部模型，也不是物理验证。


## 部件标注与取景

本模板已接入 `src/three-layout.mjs`：`createScreenLabels` 将真实对象局部锚点投影到屏幕，每帧跟随父组、模型和相机；`addHud` 则用于固定标题。offset/字号使用输出阶段的 CSS 像素，不额外乘设备像素比。说明文字以 SVG 屏幕层渲染，捕帧必须包括整个 stage，不能只保存 WebGL canvas。

`fitCameraToObject` 支持透视/正交相机与像素padding，并保留模型自身变换。它只覆盖调用时的包围盒，动画最大状态仍需检查。新场景替换模板几何即可，不必沿用默认画风或示例主体。中文字体在模块与 setup 执行前加载完成。
