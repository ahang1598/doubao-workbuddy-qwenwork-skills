# p5.js

本工程直接使用 p5.js，无 React、Remotion 或 Three.js 依赖。`setup` 创建 instance-mode sketch，并调用 `noLoop()`；渲染器按指定帧显式绘制。示例使用固定 seed 初始化粒子，再以绝对时间查询 p5 noise，无累计物理积分。

共用构建器要求 p5 实际贡献 bundle 代码；示例 diagnostics 记录循环状态与画布尺寸。回执另记录通过 `loadOptional` 成功解析的扩展，基础 p5 运行不会声称已经加载 brush。页面/图形错误会中止捕帧，详情见 README.md。

依照 README.md 渲染 PNG 或可选 MP4。`--seed=整数` 改变生成场景；同一 seed/帧应得到相同状态。默认捕帧不会预跑未选中的帧。真正的笔触累计或物理模拟需要重放/缓存，不能只设 randomSeed 就声称任意寻帧。

## 可选 p5.brush 的加载约定

**基础工程不安装 p5.brush；可选实现固定 p5.brush 1.1.4 与 p5 1.11.3。** 已核对官方包的 peer 范围、ESM 导出与绘制初始化接口。`examples/brush-scene.js` 用 brush 绘制一次 WEBGL 纹理，再以不可变 bitmap 做按帧揭示。它不冒充逐帧笔触模拟，也不需要累积重放。

该代码使用官方包实际提供的 `instance(p)`、`load()`、`seed(number)`、`set(name,color,weight)`、`line(x1,y1,x2,y2)` 和 `reDraw()`，选取 `HB` 笔刷；任何接口缺失都会报 `BRUSH_API_MISMATCH`，不会回退普通 p5 图形。启用步骤如下，安装仅发生在选中的工程：

```sh
npm install --save-exact p5.brush@1.1.4
cp examples/brush-scene.js src/scene.js
cp examples/brush-optional-modules.js src/optional-modules.js
node --test examples/brush-api.test.mjs
npm run render -- --out=out/brush
```

官方 npm 元数据显示 p5.brush 1.1.4 要求 p5 ^1.11.0，基础 p5 1.11.3 满足该范围；p5.brush 2.2.3 要求 p5 ^2.2，不能当作同接口直接替换。版本兼容声明不代替实际捕帧验证。动态模块注册内容为：

```js
export const optionalModules = {'p5.brush': () => import('p5.brush/src/index.js')};
```

这里明确选取 1.1.4 的 ESM 源入口，避免其 `browser` 字段选择 UMD 构建。使用 instance mode，不把 p5 赋给全局；在声明 sketch 生命周期之前执行 `brush.instance(p)`，创建 WEBGL 画布后设置 seed 并 `brush.load()`，绘制 HB 后用 `brush.reDraw()` 强制提交缓存，再创建 bitmap。不同大版本不能假定相同初始化方式。

示例通过一次确定绘制及不可变纹理避免每帧累积；若改成随时间增加笔触，必须另行实现 brush 状态重建。完成一次真实动态导出并检查纹理后才报告 brush 已验证。默认 smoke 的点阵仅是 p5 原生几何。

已通过：真实依赖安装、完整浏览器 bundle 构建、ESM API 与 HB 笔刷检查。当前验证宿主拒绝 Chromium 的 macOS Mach 端口注册，浏览器无法启动，故尚无成功捕帧或纹理视觉验收记录；没有将该环境阻断算作渲染通过。
