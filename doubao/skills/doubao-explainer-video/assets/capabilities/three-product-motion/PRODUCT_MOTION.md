# Three.js 产品动效能力包

本文件随 `three-product-motion` 复制到独立 Three.js 工程。能力按需选择，不是每个视频的默认模板。程序角色、Dock、面板、示例配色与参考剧情都可更换；不把 20 秒示例时长、某个角色或整套场景固定到新任务。

初始化时使用实际 skill 根：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/audit_install.py" --backend three --capability three-product-motion --expected-release code-video-20261113-r20
python3 "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend three --capability three-product-motion --output "$PROJECT" --expected-release code-video-20261113-r20
```

已有本工程时不重复初始化。入口只是复制，不安装或渲染；错误后端或缺少能力文件会失败。未选中能力时，基础 Three.js 工程不读取或复制这些模块。

## 编辑入口

- `video-config.json`：宽、高、FPS、总帧数；按本次用途与目标时长制定。
- `product-motion.json`：示例的标题、面板文案、角色颜色和 effects 配置。
- `src/scene.js`：整合资源、动作、镜头和渲染；导出 `async setup({canvas,width,height,fps,frames,seed})`，返回 `renderFrame(frame)`、可选 `diagnostics()` 与 `dispose()`。
- `src/product-motion/assets.mjs`、`motion.mjs`、`effects.mjs`：可分别复用和修改，不需要每次保留全部示例对象。

这是一套程序造型工具，不附品牌产品模型或外部图片。精准产品展示应使用实际取得的模型、尺寸、纹理与字体；需要 GLTF 等资源时另行接入相应加载器并等待完成。本包的通用几何与图标不能当作真实产品外观的证据。

## 资源与姿态

资源模块提供 `createDock`、`createTile`、`createPanel`、`createButton`、`createToast`、`createActor`、`getLocalBounds` 等。工厂返回包含 `group` 和 `dispose()` 的句柄；面板的 `updateContent()` 只在内容改变时上传新纹理。坐标采用 Y 向上，板件厚度在局部 Y 轴，顶部高度由 `topY` 提供。

实际终端屏幕、按钮和物体印字保留透视纹理；说明、数值标注和标题使用 DOM/SVG 屏幕层，不把讲解文字烘焙进低分辨率图片。注册字体后，先 `await prepareProductFonts({fontFamily})`，再调用同步资源工厂，避免把备用字体永久画进纹理。显式换字体后可调用 `panel.refreshText()`，它会重绘现有 canvas。

在最终相机矩阵更新后，对 `dock.tiles`、panel、tile、button、toast 调用 `asset.ensureTextureResolution({camera,width,height,maxTextureSize,anisotropy})`。其中宽高是**输出像素**，`maxTextureSize` 与 `anisotropy` 不超过实际 renderer 能力。它按世界变换、相机投影和默认 1.5 倍采样预算增大纹理，保留长宽比例、mipmap 与各向异性过滤；只在跨越尺寸档位时重绘，不会每帧创建 canvas。尺寸增大时会释放 Three.js 的旧 GPU 存储，复用同一个 JS 纹理句柄。若仍触及 4096/设备上限，应调整画幅、分镜或将说明文字转为屏幕层，不能继续放大低清纹理。`textureDiagnostics()` 提供实际纹理与投影尺寸供验收。

`createActor()` 返回手、脚、眼睛与 Group 枢轴；`applyPose()` 使用绝对姿态并将角色底部归零。它不是完整骨骼蒙皮、脚步 IK 或人物表演系统。运动状态需要在场景中明确接入，例如：

```js
const state = sampleJump(jumpSpec, frame / fps);
actor.group.position.set(state.pos.x, state.pos.y, state.pos.z);
actor.group.rotation.y = state.yaw;
actor.applyPose({
  scale: [state.bodyScale.x, state.bodyScale.y, state.bodyScale.z],
  lean: state.lean,
  limbSwing: state.limbSwing,
  armSwing: state.armSwing,
});
```

`jumpSpec` 的 `from/to` 是实际站立点，`start/end/prepare/settle` 单位为秒，`end` 表示首次接触而非回弹结束。根据承接面的实际 `topY` 和世界坐标确定落点，不照抄示例高度。`impactPulse` 可同步驱动接收物；接触阴影是视觉近似，不能替代接触几何检查。

`sampleCamera(keyframes,time)` 返回位置、目标、FOV 与 focus。`evaluateStory` 是六个 Dock 落点、终端、文件与按钮的示例编排；其 20 秒基准可均匀映射到传入时长，但不会自动重写动作和音乐关系。新故事直接组织通用函数和自己的关键帧，需要时替换示例编排。

## 灯光与效果

`resolveEffects()` 支持 `preview`、`balanced`、`high`。三个档位都默认只采样当前帧、关闭景深，优先保证产品轮廓和文字清晰；分别采用 512/1024/2048 阴影贴图与 0/2/4 MSAA。需要摄影效果时显式设置 `depthOfField: true` 或 `motionSamples: 2/4`，原有 `shutter`、`aperture`、`maxBlur`、`exposure` 控制继续生效。`shutter` 数值本身不会偷偷启用多次运动采样。模板支持的上限以校验器为准，实际 MSAA 会受设备能力限制。

通过 `configureRenderer`、`addStudioLighting` 和 `createProductPipeline` 组装效果。管线调用 `render(frame,frames,applyFrame)`；`applyFrame` 必须能重建任意小数帧，并可返回 `{focusDistance}` 更新景深焦点。它在子帧上渲染并在线性光中累积，最后输出；不要在回调里取墙钟或把小数帧都取整。渲染后可读 `diagnostics()`，结束时释放资源。渐变色、灯光与接触阴影均是可修改的视觉选择。

输出尺寸改变时调用 `pipeline.resize(width,height)`；参考场景返回 `resize({width,height})`，也兼容两个数字。它同步更新 renderer、相机 aspect、Composer、景深和运动累积 RenderTarget；固定输出 pixelRatio=1，不重复乘显示器 DPR。CSS 预览缩放只改变屏幕显示尺寸。诊断中的 `primaryRenderTargets`、`depthRenderTarget`、`viewport` 必须与本次输出匹配。色彩纹理为 sRGB，累积为线性光，最后仅一次 ACES/sRGB 输出，不能在各个子帧重复 tone mapping。

## 运行与验收

沿用工程 README 的 Node、Three.js、已有浏览器和依赖准备方式；本能力不引入新包。正常编辑不重新安装，所需依赖齐备后可用 `npm test` 检查资产、运动与效果接口。需要成片检查时使用统一入口，项目记录会自动带出 capability：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/run_backend.py" --backend three --project "$PROJECT" --expected-release code-video-20261113-r20 --frames "$CODE_VIDEO_FRAMES"
```

先给 `CODE_VIDEO_FRAMES` 赋本次重要动作的起止帧，如覆盖预备至落地回弹结束；不是固定照抄某段时间。第一段必须看真实接触、受力、相机与阴影，再检查正式尺寸下的文字和纹理、景深焦点及运动模糊。单个立方体、一次 WebGL 清屏或接口测试通过，都不能证明产品动效达到要求。回执记录的是本次源文件及产物，不要求用户场景等于演示代码；未实际检查的效果保持未验证。

声音按用途选择，讲解段固定使用包内豆包参考音色。非讲解产品展示和角色动效默认由模型自主选择有律动、匹配画面的音乐，不加载 voice-profiles、不建立旁白文案或登记；讲解或混合片仅相应段落采用同一包内固定旁白。帧序列/无声视频通过公共合成安排实际音乐，音乐片使用 `audioMode: "sound"` 和 music/sfx 音轨；内部无声检查不能冒充配乐成片。按真实音轨安排重拍、动作和片尾，并试听结果。
