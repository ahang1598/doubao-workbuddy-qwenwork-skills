# Three.js

声音按[声音设计](../code-video-sound-design.md)由内容用途决定。产品展示、视觉短片等非讲解内容默认自主选配有律动且匹配画面的音乐，不读取 voice-profiles；三维原理讲解按讲解段固定接入包内豆包参考旁白。不因后端或字幕推断需要口播。

仅命中三维对象、空间结构、模型运动、相机和实时材质表达时读取。适合科学结构、设备拆解与空间示意；照片级效果仍需足够的模型、灯光、材质和采样设计，不能因采用 Three.js 就声称写实。二维界面或简单形变优先评估 SVG/Canvas，避免为二维效果引入无用的三维复杂度。

需要程序化产品/角色、受力动作、产品镜头或景深/运动模糊时，按需读取[three-product-motion 能力包](../capabilities/three-product-motion.md)，并在 audit/init 明确选中它；普通 Three.js 项目不自动附加。模块可分开复用，示例角色、Dock、20 秒编排与配色都不是所有任务的默认要求。首次检查应包含本次有意义的动作及接触帧，不能只凭一个立方体出帧宣布质量通过。

产品棚拍或材质质感不足时，可按需使用[可调棚拍示例](../../assets/art-direction/three/USAGE.md)：程序环境反射、柔光、地面与相机取景均可独立调整。它是可复制的实现资源，不是额外后端或capability参数，也不自动加入每个Three工程。复杂场景、室内漫游与特定镜头应按内容另设灯光和相机。

部件标签与引线采用[三维锚点与清晰标注](../code-video-three-layout.md)中的 `createScreenLabels`，在当前帧物体、父组与相机更新之后调用 `update()`。`anchor` 是对象局部三维坐标，offset 是屏幕 CSS 像素；无需乘 DPR。讲解标签用 SVG/DOM 屏幕层，保持清晰并一同截取 stage；实际贴在产品表面的文字可用足够分辨率的纹理，加载字体后再绘制。`fitCameraToObject` 可给标题和标签留出像素安全区，仅作用相机，不修改模型位置。

中文 `CodeVideo` 字体由共用运行时在场景模块加载前准备。`setup` 可直接使用 `fontFamily`、`fonts`、`stage` 和 `viewport`；新增其他字体仍须显式 await `fonts.load()`。自定义主画面 RenderTarget/Composer 须按输出尺寸配置，并通过 `quality.watchPrimaryRenderTarget(target,{name})` 或 `diagnostics().primaryRenderTargets` 上报实际尺寸，辅助阴影和低频效果不必使用全分辨率。完整API见工程README。

在完成同版资源审计后运行 `python "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend three --output PROJECT`；进入 PROJECT，有 lockfile 用 `npm ci`，否则 `npm install` 并保存锁文件；用 `CODE_VIDEO_BROWSER_EXECUTABLE` 指定已有兼容浏览器，执行 `npm run render`。不自动下载浏览器。云电脑需实际验证 WebGL 可用性和显存，不能把软件渲染假定为等速 GPU。仅安装命中路线依赖。

`video-config.json` 仅含 `width,height,fps,frames`；`src/scene.js` 导出 `setup({canvas,width,height,fps,frames,seed,loadOptional})`，返回含 `renderFrame(frame)` 的对象。复用给定 canvas 建立 renderer，使用画幅计算相机比例；模型、纹理与字体在捕帧前加载完毕。种子用 `--seed=整数`；输出从零开始的 `out/frames/frame-%06d.png` 和 `out/render-result.json`。

用 `frame / fps` 驱动相机、对象、材质和动画，不使用 `Clock.getDelta()`、requestAnimationFrame 或机器速度推进。骨骼、粒子和物理模拟必须能定位到指定状态，必要时预计算缓存；同一帧重复或乱序渲染应一致。明确随机种子、材质时间与渲染设置，释放不用的 GPU 资源，不能通过资源泄漏维持历史状态。

检查模型尺度、法线、纹理方向、相机裁切、透视、阴影、抗锯齿和色彩；关键标签不得被模型遮挡。低分辨率预览后还要核对正式分辨率的细线与纹理。透明交付需在 renderer 和实际输出中保留 alpha，检查半透明排序、阴影及预乘边缘；黑色背景不代表透明通道。

本路线可通过公共编码出口独立成片；按[多后端契约](../code-video-multi-backend.md)也可作为分镜或透明图层合成，不强制进入 Remotion。共用计划规定时间与声音归属；纯配乐用 `audioMode: "sound"` 和 music/sfx 音轨，不调用旁白登记或请求导出。无声模板仅作内部冒烟，不能作为已配乐的成片。跨引擎相机、光照、材质无法仅凭媒体导出保留可编辑语义，混合效果须验证。

本路线的PNG/MP4原生渲染件属于中间画面，回执始终 `deliveryReady:false`。按任务根 `delivery-requirements.json` 经公共合成完成所需声音和字幕检查后，才能成为最终交付。

正式与preview模式、原生像素及合成放大限制见[六路线清晰度约定](../code-video-output-quality.md)。
