# 外部场景素材的视频工程

编辑 `reference-plan.json` 的时长、事件或镜头时间表，然后 `npm ci`、`npm run render`。需要 Node.js 20+、已有 Chrome/Chromium 以及 FFmpeg。

指定 `CODE_VIDEO_BROWSER_EXECUTABLE` 和 `FFMPEG_PATH`；宿主额外参数通过 `CODE_VIDEO_BROWSER_ARGS_JSON` 与 `CODE_VIDEO_BROWSER_PIPE` 传入。渲染只访问本地临时画面，按帧捕获，输出 `out/render.mp4`、帧序列和来源回执。

`original/` 和 `renderer/` 来自初始化时指定的独立素材包，分别是认可源码和最小视频时钟适配。两者都有摘要保护，不应为了改题材重写。新设计使用主skill的通用效果流程。

原生MP4不含最终配音/配乐。展示模式的 `composition.json` 已接入素材包提供的环境伴奏；讲解模式仍需登记真实旁白并生成完整字幕。运行主skill公共合成器输出最终有声视频，不交付原生静音中间件。
