# 原生 Canvas + 自建时间函数 + PyAV

声音按[声音设计](../code-video-sound-design.md)从内容用途与用户要求选择；非讲解片默认由模型自主选配有律动且匹配画面的音乐，不读取 voice-profiles。是否有字幕、是否使用原生 Canvas 都不决定需要旁白。讲解旁白固定使用包内豆包参考音色，不更换参考或启用普通TTS声音。

仅在大量二维程序绘图、可计算纹理或需要绕开浏览器捕帧时读取。此路线用 Node 的 `@napi-rs/canvas` 绘图、Python PyAV 编码；时间函数由场景代码编写，不是完整可视化时间线编辑器。它没有浏览器 DOM、CSS 布局或 WebGL；依赖这些能力的界面、p5 插件与三维效果不要直接照搬。

在完成同版资源审计后运行 `python "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend native-canvas --output PROJECT`。进入 PROJECT，按 `USAGE.md` 准备 Node≥20；有锁文件时执行 `npm ci --ignore-scripts`，修改依赖后更新锁文件；保留平台可选依赖。Canvas 固定0.1.68。完整视频另需独立 Python 环境，以 `python -m pip install -r requirements.txt` 安装 PyAV 13.1.0，并准备 ffprobe；只导帧不需要这三项。不安装其他引擎。

默认入口 `npm run render`，读取 `video-config.json`；修改 `scene.mjs` 的 `drawFrame(ctx,{width,height,fps,frames,frame})`。Node 绘图后由 `scripts/encode.py` 编码，输出 `out/video.mp4` 与 `out/render-result.json`。仅导帧用 `npm run render:frames`，输出零起编号的 `out/frames/frame-%06d.png` 和同目录的 `frames-manifest.json`。`PYTHON` 指定编码环境，`FFPROBE_PATH` 指定探测工具；PyAV 编码无需 ffmpeg CLI。

每一帧的对象状态由帧号、FPS 和固定输入确定；不要用机器时间、上一帧残留或未固定随机数。需要模拟时预计算或确定性重放。编码使用明确时间基和递增 PTS，输出有效区间为 `[0, frames)`；避免多输出重复尾帧，也不要用墙钟速度决定视频速度。

初始化复制本地中文字体和许可，绘图前须注册并实际使用。检查字体度量、换行、路径、阴影及与浏览器参考的差异；不同 Canvas 实现不保证像素完全相同。视频规格用实际媒体探测核对，技术探测不能替代观看。透明图层优先保留并验证 PNG alpha；默认 MP4 不保留透明，色彩和边缘须在最终合成中检查。

本路线可直接导出中间画面，再把片段或帧序列交给[多后端合成](../code-video-multi-backend.md)，不需要 Remotion。公共计划负责时长与声音归属；纯配乐用 `audioMode: "sound"` 和 music/sfx 音轨，不调用旁白登记或请求导出。PyAV 编码不代表声音方案完成，无声模板不能冒充配乐成片；合成后实际试听并避免音轨重复。跨引擎混合不承诺无损或自动保持源代码可编辑性。

本路线的PNG/MP4原生渲染件属于中间画面，回执始终 `deliveryReady:false`。按任务根 `delivery-requirements.json` 经公共合成完成所需声音和字幕检查后，才能成为最终交付。

正式与preview模式、原生像素及合成放大限制见[六路线清晰度约定](../code-video-output-quality.md)。
