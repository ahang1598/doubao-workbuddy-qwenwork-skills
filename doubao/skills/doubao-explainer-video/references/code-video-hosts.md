# 宿主与运行环境

用于豆包工作云电脑等宿主时读取。模型负责内容、路由、代码和修改；宿主提供文件、命令、图形运行时、长任务、媒体观察和交付。此包不依赖特定 LLM API；agents/openai.yaml 仅是 Codex UI 元数据，其他宿主可忽略。目标宿主必须实际拿到完整的 code-video 文件树；内嵌入口文本不代表磁盘资源已更新。先按[部署与执行核验](code-video-installation.md)对齐发布号和实际路径。

只检查选中路线的依赖。init_backend.py 不安装；check_environment.py --backend ID 只检查该路线，存在性不等于渲染通过。为项目准备环境，成功安装后保留锁文件并复用。纯 SVG 不需要 Manim、Three.js 或 PyAV；native-canvas 的仅帧模式不需要 PyAV。

浏览器路线用 CODE_VIDEO_BROWSER_EXECUTABLE 指定兼容浏览器，Remotion 沿用 REMOTION_BROWSER_EXECUTABLE。FFmpeg/ffprobe 可由 FFMPEG_PATH / FFPROBE_PATH 指定。交付源码不写制作机绝对路径。不能下载缺失依赖时继续独立内容/代码工作，说明缺口，不伪造成功记录。

本版仅准备六条代码路线，不检查或安装 Blender、Cycles、EEVEE。Three.js 所需 WebGL 与浏览器能力在当前宿主实际出帧后判断；软件渲染可能较慢，先用代表场景检查复杂度，再保持目标画质安排正式输出。已有依赖与可用素材继续复用。

先按[声音设计](code-video-sound-design.md)依内容用途选声音。非讲解类默认由模型自主选配有律动、匹配画面的音乐，取得真实可用文件并试听，不读取 voice-profiles、不创建旁白请求或登记。讲解类及混合片的讲解段固定使用包内`reference-doubao.m4a`音色，不使用其他参考或普通TTS声音；不按后端或有无字幕判断。

所需配音以宿主实际工具为准。build_voice_request.py 仅构造 audio_to_audio_plus 参数，上传、请求、等待和下载需接实际能力；参考音色中的未验证标记不代表生成成功，不能因宿主改变自动换声；所需能力缺失时报告固定旁白未完成，继续独立画面工作。音乐准备也须使用实际可用能力，不能把尚未取得的音乐或内部无声检查称为已配乐成片。

渲染使用宿主支持的后台任务与日志读取，保存项目、有效素材和失败阶段，恢复时只重跑受影响部分。并发受到宿主工具、内存和图形上下文限制，不把子任务数直接当作渲染 worker 数。

把关键帧、动作片段和报错回传给模型修改。能看静帧不代表能审阅完整动作，能检测音轨不代表已经试听；遵守[音频交付](code-video-audio-delivery.md)边界。以目标宿主可用的方式交付实际文件，不能假定本机路径在云电脑存在。


## 浏览器宿主参数

使用已有兼容浏览器时设 `CODE_VIDEO_BROWSER_EXECUTABLE`。宿主需要额外启动参数时，可将实际需要的参数字符串数组放入 `CODE_VIDEO_BROWSER_ARGS_JSON`，需要管道通信时设 `CODE_VIDEO_BROWSER_PIPE=1`；非法JSON或非字符串数组会在开渲前报错。默认不附加这些选项，不自动下载浏览器或更改系统设置。回环HTTP不可用、浏览器或图形上下文启动失败时，报告具体环境缺口，不把编译成功当出帧。
