# Remotion

声音统一按[声音设计](../code-video-sound-design.md)从内容用途与用户要求决定，不按后端或有无字幕决定。讲解段固定使用包内豆包参考旁白，非讲解内容默认由模型自主选配有律动且匹配画面的音乐；不需要旁白时不读取 voice-profiles。

仅命中此路线时读取和准备依赖。适合 React 组件复用、图文与数据视频、复杂排版、分镜和声音编排；可在组件内使用 SVG、HTML/CSS 或 Canvas。已有 Remotion 工程优先延续。纯数学演算、程序笔触或三维空间若有更合适后端，可整片改选或按分镜组合，不要求其他后端最后回到 Remotion。

在完成同版资源审计后运行 `python "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend remotion --output PROJECT`；进入 PROJECT 后用 `npm ci`。Node、兼容浏览器及当前锁定版本要求见工程 README。只安装此工程所需依赖；素材尚未齐全导致安装生命周期受阻时可先 `npm ci --ignore-scripts`，正式渲染前仍须补齐校验。

使用 `video-plan.json` 记录内容、选定声音、素材和 cue；画面组件经 `custom-renderers.json` 注册。细节按需读[组件契约](../code-video-custom-template.md)与[Remotion 工程约定](../code-video-remotion.md)。需要旁白的场景才接入实际音频并执行 `npm run register-audio -- --scene=实际ID`。纯配乐用 `audioMode: "music"` 和真实 `music` 文件，各场景 `narration: null`、`timing.silentSec`；后者是无旁白内容时长，不代表无声，不调用旁白登记或请求导出。混合片只为讲解段接入旁白，顶层使用 `narration` 模式。`npm run render` 会准备时间线、检查类型并输出 `out/video.mp4`；局部检查用 `npm run render:preview`，开发预览用 `npm run studio`。

时间由实测旁白或明确的无旁白时长计算，组件使用当前帧和 FPS。`scene.cueFrames` 已含前置留白，不再叠加；不要修改 `src/generated/`。外层已播放旁白和音乐，组件不得重复播放。登记、文本哈希与测时属于本模板封装，不是所有 Remotion 工程自动具备的能力。

检查中文排版、重叠与遮挡、转场两侧、首尾和实际声音；类型检查不代替观看。模板默认 MP4 不保留透明通道；有分层需求时另外选择并验证透明输出，检查边缘及合成效果，不只修改扩展名。

本路线可独立交付，render/preview/native均读取项目根 `delivery-requirements.json` 并执行声音/字幕检查；缺文件、所需声音或字幕时失败。模板附带讲解要求，静音示例只有显式 `npm run render -- --visual-only` 才能用于内部检查，回执不可交付。参与[多后端合成](../code-video-multi-backend.md)时保留真实规格和帧区间，显式约定片段是否已含旁白、音乐或音效；外部合成不得再次叠加同一声音。复杂跨引擎对象和转场需另行实现及验收，不承诺无损互转。

正式与preview模式、原生像素及合成放大限制见[六路线清晰度约定](../code-video-output-quality.md)。
