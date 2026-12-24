# SVG / Canvas，可选 GSAP

声音选择遵循[声音设计](../code-video-sound-design.md)，依据内容用途和用户要求，不由此后端或字幕决定。非讲解片默认自主选配有律动且匹配画面的音乐，不读取旁白音色参考。讲解旁白固定使用包内豆包参考音色，不更换参考或启用普通TTS声音。

仅命中此路线时读取和准备依赖。适合精确二维图解、路径绘制、文字运动、流程、界面与图表；需要真实三维镜头时选 Three.js，需要复杂数学对象变换时评估 Manim。先按视觉表达选路线，不因模板最容易启动而降低效果。

在完成同版资源审计后运行 `python "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend svg-canvas --output PROJECT`；它只复制所选模板、共享浏览器运行时和字体，不安装。进入 PROJECT，有 lockfile 用 `npm ci`，否则用 `npm install` 并保留锁文件；用 `CODE_VIDEO_BROWSER_EXECUTABLE` 指定已有兼容浏览器，随后 `npm run render`。运行时不自动下载浏览器，不安装其他后端。

`video-config.json` 仅含 `width,height,fps,frames`。`src/scene.js` 导出 `setup({canvas,width,height,fps,frames,seed,loadOptional})`，返回含 `renderFrame(frame)` 的对象，两者可异步。可在固定 `#stage` 中加入 SVG/HTML，所有可见元素共用时间函数。先完成素材和字体加载，再绘制指定帧；SVG 先解析并等待可绘制，不留逐帧网络请求。默认输出从零编号的 `out/frames/frame-%06d.png` 和 `out/render-result.json`，PNG 序列还不是有声视频。

画面由 `frame / fps` 求值。GSAP 按需安装、锁定版本，并在 `src/optional-modules.js` 注册供 `loadOptional` 加载；暂停自动推进，用明确时间定位，不让 ticker、CSS transition 或墙钟决定状态。种子用 `--seed=整数`，同一帧顺序和乱序访问应一致。SVG 路径插值先匹配几何结构，不能任意插值不同字形。

已提供实际可选示例 `examples/gsap-scene.js`：GSAP 暂停时间线更新数值，Canvas 绘制该状态，按 `totalTime` 定位。仅选用时执行 `npm install --save-exact gsap@3.15.0`，将该示例复制为 `src/scene.js`、`examples/gsap-optional-modules.js` 复制为 `src/optional-modules.js`，然后运行渲染；保留更新后的工程 lockfile。基础依赖与锁文件不包含 GSAP，启用步骤见工程 BACKEND.md。

可用 `node --test examples/gsap-scene.test.mjs` 检查前后乱序寻帧。Canvas 指令单测不能替代目标环境的像素和视觉验收。

检查中文字体、路径端点、遮罩、缩放后清晰度，以及动作前中后和最终停留。需要透明叠加时检查实际 PNG 的 alpha 和边缘，并验证后续合成格式；白底截图不能当透明素材。浏览器渲染成功只证明生成了帧，不代表排版和动效已通过。

时间、素材与声音遵循[多后端契约](../code-video-multi-backend.md)。整片或片段均可经 `scripts/compose_media.py` 指定的 JSON 合成计划编码、串联、分层和安排音轨，不必进入 Remotion。仅音乐/音效时用 `audioMode: "sound"` 和对应 music/sfx 音轨，不调用旁白登记或请求导出。声音只由一处播放；无声模板仅用于内部冒烟，不能冒充已配乐成片。跨引擎结果需实际检查，不承诺无损迁移。

本路线的PNG/MP4原生渲染件属于中间画面，回执始终 `deliveryReady:false`。按任务根 `delivery-requirements.json` 经公共合成完成所需声音和字幕检查后，才能成为最终交付。

正式与preview模式、原生像素及合成放大限制见[六路线清晰度约定](../code-video-output-quality.md)。
