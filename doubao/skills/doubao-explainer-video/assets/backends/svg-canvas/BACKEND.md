# SVG / Canvas

本工程独立渲染原生 Canvas 与 SVG，不经过 Remotion。`src/scene.js` 的内部 smoke 展示信号沿路径经过三个节点；每帧从帧号完整重画，可直接选择后半段捕帧。

场景支持直接导入 CSS；共用构建器在内存生成并提供 JS/CSS/资产，自动挂载样式。回执区分所选路线、实际 bundle 依赖及通过 `loadOptional` 成功加载的 GSAP，不能只据项目名称判断扩展已加载。

运行、PNG 输出、可选 MP4 和场景契约见 README.md。默认只安装 esbuild 与 puppeteer-core。GSAP 不是必需依赖；需要时再安装、在 `src/optional-modules.js` 注册并通过 `loadOptional('gsap')` 加载。将其 timeline 设为 paused，按绝对时间 seek，并验证初始值、回调和随机寻帧。

## 可选 GSAP 场景

`examples/gsap-scene.js` 使用 GSAP 暂停时间线控制数值状态，由原生 Canvas 绘制；每帧用 `totalTime(frame/fps, true)` 绝对定位，不由 ticker 推进。只在选用此例时安装额外依赖：

```sh
npm install --save-exact gsap@3.15.0
cp examples/gsap-scene.js src/scene.js
cp examples/gsap-optional-modules.js src/optional-modules.js
node --test examples/gsap-scene.test.mjs
npm run render -- --out=out/gsap
```

基础 package.json 与 lockfile 不包含 GSAP。启用后保留此工程更新后的锁文件。GSAP 3.15.0 已完成真实依赖安装、完整浏览器 bundle 构建，以及使用真实 GSAP/记录型 Canvas 的前后乱序寻帧测试。该单测检查数值与绘制指令复现，不冒充浏览器像素测试。当前验证宿主拒绝 Chromium 的 macOS Mach 端口注册，尚未成功捕帧或完成视觉验收。

字幕、所选旁白或音乐、科学数据与正式设计按本次任务补齐；讲解固定使用包内豆包参考旁白，展示默认自主配节奏音乐。示例几何不是科学模型。
