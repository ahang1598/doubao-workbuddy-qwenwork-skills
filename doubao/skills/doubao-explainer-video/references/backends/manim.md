# Manim Community

声音统一按[声音设计](../code-video-sound-design.md)从用途判断。数学证明讲解固定使用包内豆包参考旁白；仅展示几何美感或节奏的非讲解动画默认自主配乐，不读取 voice-profiles。是否使用 Manim、是否出现公式或字幕都不能代替内容判断。

仅命中数学推导、几何关系、坐标系、函数和可计算对象变化时读取。数学对象与动画必须来自正确模型，不能因图像流畅就认为证明成立。品牌界面、自由笔触和普通图文通常有更合适的浏览器路线。本包采用 Manim Community 0.19.0；它不是 ManimGL，GL 案例需要按当前 API 适配，不能混用安装命令和类。

在完成同版资源审计后运行 `python "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend manim --output PROJECT`。进入 PROJECT，按 `USAGE.md` 准备独立 Python 环境，建议 Python 3.11/3.12；用 `python -m pip install -r requirements.txt` 安装锁定依赖。另需 ffprobe 做实际帧数检查；Cairo/Pango 等按本机 wheel 与构建要求准备，LaTeX 仅在相应对象需要时准备。不要顺带安装其他后端。

实际入口为 `python scripts/render.py`，规格读取 `video-config.json`，修改 `scene.py` 的 `SmokeScene`；其他类用 `--scene=类名`。`PYTHON`、`FFPROBE_PATH` 可指定各可执行文件。默认输出 `out/video.mp4` 和 `out/render-result.json`；`metadataVerified` 仅表示媒体探测通过，不等于数学、视觉或配音验收。默认几何样例不含文字，新增中文须注册并实际使用 `public/fonts/` 中的本地字体。

统一计划按所选声音安排时长与必要停留：讲解段依据实际旁白，配乐段依据动作与音乐节拍，再将 cue 映射到本地动画。`play`、`wait` 的累计时间须符合分镜目标，不能另建漂移的声音时间轴。使用固定随机状态；模拟或更新器按受控时间计算。渲染后核对真实帧数和首尾，不能仅凭等待秒数判断片段长度。

检查公式字形、上下标、符号对应、坐标尺度与单位，以及变换前中后状态。多个对象形变要保持语义与对应关系；结果有可读停留。透明合成须选用并实测适用的输出格式、alpha 与边缘；默认 MP4 不能当透明图层，修改后缀也不会产生透明通道。

可以单后端直接制作，再用[公共合成入口](../code-video-multi-backend.md)安排声音；也可输出数学分镜参与其他路线，无需经过 Remotion。仅音乐/音效时用 `audioMode: "sound"`，不调用旁白登记或请求导出。声音由一处负责并实际试听；无声样例仅作内部冒烟，不冒充已配乐成片。复杂跨引擎合成须核对色彩、边界与时间，不承诺无损互转。

本路线的PNG/MP4原生渲染件属于中间画面，回执始终 `deliveryReady:false`。按任务根 `delivery-requirements.json` 经公共合成完成所需声音和字幕检查后，才能成为最终交付。

正式与preview模式、原生像素及合成放大限制见[六路线清晰度约定](../code-video-output-quality.md)。
