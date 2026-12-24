# Remotion 工程约定

API以锁定版本的官方文档和类型为准，不依赖另装Remotion skill。

## 骨架与命令

将 [assets/remotion-template/](../assets/remotion-template/) 复制到任务工程复用制作链路，不在 skill 模板目录安装或渲染。按内容适配现有组件与素材；缺少合适的表达时才新增组件，接口见 [code-video-custom-template.md](code-video-custom-template.md)。内置示例不是所有新片的默认画面。

`video-plan.json` 是制作内容入口，结构见 [video-plan.schema.json](../assets/remotion-template/schemas/video-plan.schema.json)。`npm run prepare` 生成 `src/generated/timeline.json` 和自定义组件映射；不人工编辑生成文件。自定义组件通过本地注册表及其 props Schema 接入，无需逐任务修改全局 Schema 或核心 renderer。

| 命令 | 作用 |
| --- | --- |
| `npm ci` | 首次或依赖变化时按 lockfile 安装；生命周期也执行 prepare |
| `npm run check` | 底座/校验改动后的开发回归：测试、prepare、类型检查 |
| `npm run studio` | prepare 后打开开发预览 |
| `npm run render` | prepare、类型检查，导出 `out/video.mp4`；自动保存diagnostics耗时 |
| `npm run mark -- voice-ready` | 记录一个实际工作流时点，不代表生成或试听通过 |
| `npm run render:preview` | 一次准备/类型检查，缩小输出、快速编码，独立预览文件 |
| `npm run render:profile` | 正式默认参数渲染，附阶段耗时 |

按任务选择一个入口，不固定串联check、studio、render。局部范围与预览参数见[迭代效率](code-video-speed.md)。声音按[内容用途](code-video-sound-design.md)：讲解类固定使用包内豆包参考旁白，非讲解类默认自主选配律动音乐，预览沿用同一方案。纯配乐用audioMode: music、真实music文件和narration: null，不读取voice-profiles或登记旁白；无声样例仅供内部检查。接入步骤见[音频交付](code-video-audio-delivery.md)。

先读计划、Schema 和本次修改的组件；遇到校验或渲染问题再读对应脚本。不要递归读取整个 `assets/`，也不要把字体、lockfile 与无关组件全部载入设计上下文。

## 内容与设计接口

- 全部可见文字、图形数据、素材引用和场景顺序来自计划；组件负责表现。场景总数从数组计算，不保留案例的硬编码标签或数量。
- 选择自定义画面时用 `design.direction: custom` 与 `visual.kind: custom`，由组件拥有整帧；已有注册组件可继续适配。`steps/curve/text/diagram/comparison` 是可选图形，不限制业务表达，也不替代内容设计。
- `cues` 是 `{id, timeSec}` 数组，时间相对该场景内容/旁白起点，不含 `timing.leadSec`。`items[].cue`、`nodes[].cue` 或支持 cue 的 `visual.cue` 引用 ID；未指定时的均分动作仅是起步配置。
- `scene.composition/motion` 和内置配色只供预设使用，不约束自定义组件。缺少 design 的预设回退仅兼容旧计划，不用于掩盖自定义组件失败。
- 顶层 `footer` 供预设页脚使用；自定义组件决定是否呈现。`music` 与旁白继续由共用时间线装配，避免在组件中重复播放。
- 照片与其他素材使用实际本地文件，列入自定义场景的 `assets`；注册、props 或素材无效时修复具体问题，不退回预设假装完成。

内置预设按 16:9 设计。自定义组件接收Composition宽高；改计划画幅须重排，CLI `--scale` 只缩输出，不改布局。

## 帧与时间线

内容、媒体元数据、时间线和渲染组件分层。起止帧只在时间线计算一次，Composition 与音频装配读取同一结果。

- `useCurrentFrame()` 在 `Sequence` 内读取局部帧，转为全局时间时加起点；FPS 取 `useVideoConfig()`。
- 用 `interpolate`、`spring` 等帧函数控制属性并按需钳制区间。CSS transition、计时器和墙钟不能承担导出动画；随机元素使用稳定种子。
- 设计时长用秒，按当前 FPS 换算。骨架非重叠场景帧数为 `round(leadSec×fps) + ceil(实测旁白秒数或silentSec×fps) + round(tailSec×fps)`，累计得到下一场起点。
- 区间为 `[from, from+durationInFrames)`，最后有效帧是总帧数减一。帧数须有限、整数且场景至少一帧；未知音频时长、缺失 ID、越界 cue 应在渲染前报错。
- 场景时间线默认连续、不重叠。内置预设使用淡入淡出，自定义组件自行控制进退场；扩展重叠转场时只扣一次重叠帧，并明确旁白是否也应重叠。
- 同代码、素材和固定环境应重现画面，不承诺不同编码环境字节一致。素材准备在渲染前完成，避免逐帧联网或依赖系统时间。

## 环境与图形

固定兼容的 Node、Remotion、CLI、React 版本并提交 lockfile；接收者应可通过 `npm ci` 使用可访问的依赖源。浏览器用 Remotion 支持的管理方式，已有浏览器可通过 `REMOTION_BROWSER_EXECUTABLE` 指定；不继承绝对制作机路径或证书绕过。

字体、音频与图片使用工程相对路径及当前版本支持的 `staticFile` 等 API。中文需要明确的本地字体和许可，捕帧前等待加载；仅有 Inter 不等于包含中文字体。不要把临时签名 URL、本机路径或密钥写入交付包。

SVG 用于路径、图解与几何，CSS 用于布局，Canvas 按需使用。精确数据保留换算逻辑、单位与尺度；ECharts 如进入视频，要关闭其自行推进动画或按帧控制，并确认捕帧前完成绘制。固定视频画布不套聊天 renderer 的容器、内联 CSS、代码块与触控约束。

## 工程验证

渲染入口已做类型和内容/媒体检查。覆盖主要组件、中文、转场与首尾；可从同一动态产物抽帧和试听，长文改动补查溢出。首次建立新底座时验证标题修改与长音频联动，后续只重查受影响路径。

干净目录从 lockfile 安装并渲染才支持重建结论；未做时报告本机验证范围。视觉方向验收见设计参考，口播、音轨和源码包验收见音频交付参考，不重复加载无关材料。

官方资料：[Fundamentals](https://www.remotion.dev/docs/the-fundamentals)、[calculateMetadata](https://www.remotion.dev/docs/calculate-metadata)、[renderMedia](https://www.remotion.dev/docs/renderer/render-media)。费用与许可依版本和使用主体判断，不将“无视频生成 API”说成零总成本。
