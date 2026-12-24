# 可编辑的代码动画工程

这是代码视频的制作底座。新视频按内容适配素材与已有组件，只为缺少的表达新增代码，复用音频、时间线、字体和导出。随包 3 个无声预设场景仅用于内部验证；不能把它们当作已配乐或已配旁白的成片，示例曲线也不代表真实数据。

声音按内容用途决定。讲解类动画固定用技能包内`assets/voice-profiles/default/reference-doubao.m4a`的豆包音色生成当前新文案旁白，执行宿主读取这份参考，不选择其他profile、备用音色或普通TTS声音；产品展示、角色动效、视觉短片等非讲解内容，默认由模型自主选配有律动、匹配画面的音乐，不默认旁白、不读取 voice-profiles。不要按后端或有没有字幕判断。混合片只为讲解段接入同一固定旁白，其他段落按画面安排音乐。动态预览沿用对应声音方案。

新视频未指定时长时，以约 60 秒为目标，合理控制在 45–75 秒：讲解按核心问题、实测旁白与停留组织；非讲解按动作与音乐乐句编排。用户指定时长优先，局部修改沿用原时长，局部预览按请求范围执行。通过内容规划控制片长，不截断旁白或擅自变速；视频目标时长不自动写入配音工具的 `duration` 参数。

所有标题、页脚 `footer`、屏幕文案、图形数据、场景顺序、设计选择和音频引用都来自 `video-plan.json`。React 组件负责画法；`src/generated/timeline.json` 是可再生结果，不要手动修改。按工程内的 [schemas/video-plan.schema.json](schemas/video-plan.schema.json) 编写制作配置。五种内置图形保留为可选项，自定义场景通过本地组件及其 props Schema 登记接入，无需逐次修改核心枚举。

## 按内容适配组件

先确定表现对象、关系、阅读顺序、空间布局和动作，复用适合的素材和组件；需要新增时再创建 `src/custom/` 下的React/TSX组件。组件接收 `{scene, frame, prepared, width, height, data}`，`data` 来自 `visual.props`。它拥有整帧，可返回SVG或HTML，不自动添加预设背景、标题、页脚、布局或动画。

制作计划使用 `design:{direction:"custom",name:"当前设计名称",rationale:"为什么适合这个内容",tokens:{...}}`，场景使用 `visual:{kind:"custom",renderer:"稳定标识",props:{...},assets:[]}`。自定义布局和动作由组件与 props 定义，不填写预设 `composition/motion`。可见文案和业务数据放在 props；素材路径在 assets 中声明，路径相对 public/。

将组件登记到 `custom-renderers.json`，例如：

```json
{
  "schemaVersion": 1,
  "renderers": {
    "my-scene": {
      "module": "src/custom/MyScene.tsx",
      "exportName": "MyScene",
      "propsSchema": {
        "type": "object",
        "required": ["message"],
        "properties": {"message": {"type": "string"}},
        "additionalProperties": false
      }
    }
  }
}
```

这是登记格式示例，需先写出该组件，不会自动产生一个同名画面。props Schema 随当前内容定义，不限于示例的 message。运行 `npm run prepare` 时检查登记、源文件、props 和声明的素材，再生成 `src/generated/custom-renderers.ts`；Video 将映射传入 SceneFrame。未登记或验证失败会停止，不回退到预设皮肤。源文件的导出与组件类型由后续 TypeScript/bundle 检查。

注册表默认留空，避免另一个固定“自定义模板”被反复套用。组件可复用 SvgText、帧函数或合适的基础图形，但由内容决定是否复用。只改已有视频的旁白时保留其组件，不重新生成视觉。自定义组件的实际排版、对比度、音画同步仍需渲染验收。

## 预设方向：按需复用

用户需要快速预设，或某个已有样式确实符合内容时，可选 `editorial` 纸感编辑、`blueprint` 技术蓝图、`cutout` 几何拼贴、`minimal` 清爽极简。它们保留作为兼容和快速选择，不是模型自定义模板时的必选项。

```json
"design": {
  "direction": "blueprint",
  "background": "grid",
  "rationale": "这次解释机械反馈，使用技术图纸感和清晰的连接关系。"
}
```

`background` 可选 `solid/paper/grid/shapes`；未设时沿用方向的背景。`palette` 可局部覆盖 `background/surface/ink/secondary/accent/line` 六个十六进制色值，准备阶段会检查基本文字对比度。`rationale` 只记录设计依据，不进入画面。

页脚 `footer` 可以留空，默认示例不附固定口号；无需让所有视频都保留相同角标或页脚文案。

预设场景可设置 `composition`：`split/center/poster/stack`；以及 `motion`：`reveal/build/drift`。自定义组件不受这些枚举限制。配色与字体在同一片内保持一致，构图随表达目的变化；用户品牌优先。旧计划可继续使用预设字段。

## 运行

使用 Node.js 20 或更新版本。复制到任务工程后，仅在首次使用、依赖变化或缺失时执行 `npm ci`；已有兼容依赖与浏览器直接复用。npm安装生命周期也执行prepare，素材未准备时可先 `npm ci --ignore-scripts`，随后由渲染入口完成校验。

`delivery-requirements.json` 独立记录这次要交付什么；不能根据音频文件是否已经存在反推要求。模板默认 `{"schemaVersion":1,"purpose":"explanation"}`，要求当前旁白和完整字幕；展示片使用 `purpose:"showcase"`，默认实际配乐与无旁白字幕。正式渲染和普通预览都会先核对这个要求与实际计划，缺旁白、音乐或字幕就报错。随包静音场景只能通过下面的内部画面检查入口运行；prepare、类型检查和安装不需要先完成配音。

用户明确改变声音或字幕时，可设置 `audio:"narration"|"music"|"silent"`、`captions:true|false`，并用非空 `reason` 记录用户原意。声音偏离用途默认、关闭旁白字幕或静音都必须有原因。`captions:true` 与声音独立：旁白使用 `scene.narration.captions`；无旁白场景可用 `scene.captions`，其中 `startSec/endSec` 相对场景内容起点，`timingSource:"authored"` 表示按画面编排，不宣称同步口播。两种来源不能在同一场景叠加。未指定 `captions` 时随所选声音类型默认：旁白为true，其余为false。计划中的 `audioMode`、音乐和字幕开关必须与要求一致；缺少服务或素材不能作为降低要求的理由。

按目标选一个入口，不依次执行整张表：

| 目标 | 命令 |
| --- | --- |
| 正式成片 | `npm run render` |
| 动效预览 | `npm run render:preview` |
| 单场景预览 | `npm run render:preview -- --scene=understand` |
| 场景及相邻转场 | `npm run render:preview -- --scene=understand --context-frames=12` |
| 转场区间预览 | `npm run render:preview -- --frames=108-125`（先确认本次范围） |
| 正式默认参数并记录耗时 | `npm run render:profile` |
| 未完成配音时的内部画面检查 | `npm run render -- --visual-only` 或 `npm run render:preview -- --visual-only` |
| 交互式开发 | `npm run studio` |
| 修改底座后的开发回归 | `npm run check` |

渲染入口各自完成一次prepare与类型检查，不额外先跑check/prepare。`render` 名称与原生CLI参数用法保留，默认输出 `out/video.mp4`，自动记录 `diagnostics/render-latest.json` 与历史。普通任务不要求手动打点；明确诊断等待时才用 `npm run mark -- voice-start` / `voice-ready` 等必要事件，不为补记录重跑。源码包保留已有diagnostics；记录不证明未标记过程或视听质量。

`--visual-only` 明确产生未完成的内部产物，默认写 `out/visual-only.mp4`，不能覆盖 `out/video.mp4`。回执标记 `artifactKind:"intermediate"`、`deliveryChecks.passed:false` 和 `deliveryReady:false`，包括1080p完整画面也一样。旧工程没有要求文件时仅允许这个内部入口；普通入口必须补齐独立要求。

普通输出完成编码后再检查实际音轨：有声结果必须恰好一条混合音轨并完成编码后响度验收；明确静音的结果必须无音轨。旁白字幕逐场核对当前正文与真正交给渲染器的字幕事件。渲染途中要求文件变化会停止发布，失败保留原有成片。只有完整非preview结果同时通过这些检查才标记 `deliveryReady:true`；尺寸或任务计划本身永远不能给出这个状态。`deliveryChecks` 仍不能代替实际试听、检查字幕像素与动作同步。

需要旁白时按语义、服务能力与修改粒度分段，不强制30～60秒用一条。配乐段按实际乐句和动作确定事件。已有可靠cue且确需单scene多阶段时可用 `resolveVisualPhase(scene, frame, phases)`；第一阶段不填fromCue，后续引用实际cue。它不推断口播或节拍边界。单scene的 `--scene` 预览会选整片，局部阶段用 `--frames`；已有分场工程无需迁移。

预览只缩小输出并使用JPEG 80、ultrafast/CRF 28，保留Composition尺寸、布局、FPS与音轨；常见1080p输出960×540，特殊尺寸为满足偶数约束可能保留原尺寸。输出为 `out/preview.mp4` 或带scene/frames的独立文件，不能冒充正式成片。预览与profile支持 `--output`、`--concurrency`、`--dry-run`；闭区间frames使用准备后的全局帧号。dry-run只生成计划，不做类型检查或渲染。

新入口用 `out/render-latest.timings.json` 记录最近一次运行；任务建立后也写输出旁的 `.timings.json`。记录准备、类型检查、渲染及总耗时，准备失败同样标出阶段和时间。渲染计时包含打包/浏览器/捕帧/编码，不包含模型设计、素材获取或TTS；成片规格与声音要求的自动检查另记在回执中，不代表视听验收完成。

第一次渲染时，Remotion 可能需要下载匹配的浏览器。使用已有兼容浏览器时可设置 `REMOTION_BROWSER_EXECUTABLE`；模板没有固定的机器路径、证书绕过或隐含 GPU 配置。依赖的确切版本保存在公共 npm registry 的 lockfile 中。

目录内须有 `public/fonts/NotoSansSC-Regular.otf` 和 `public/fonts/OFL.txt`。默认字体随模板提供，许可请一并保留。`prepare` 遇到缺失字体会报错，渲染通过 `@remotion/fonts` 等待本地字体加载；不靠系统中文字体补位。

## 修改场景与无旁白时长

编辑 `video-plan.json` 后直接运行所需的预览或正式渲染入口；仅改动部分场景时先检查对应区间。

- `id` 是稳定标识，不随标题变化；增删或重排场景时，页码、总数和累计起点自动生成。
- `visual.kind` 支持 `steps`、`curve`、`text`、`comparison`、`diagram`。对应字段就是画面读取的数据；既可文字为主，也可让关系或对比成为主画面。
- 无旁白场景使用 `narration:null`，并设置 `timing.silentSec`；它是无旁白内容长度，不表示静音，场景仍可播放全片配乐。`leadSec` 与 `tailSec` 是内容前后留白，时长按 fps 换算。
- `curve.dataKind` 为 `illustrative`、`provided` 或 `verified`；如使用真实数据，填写可核对的 `sourceLabel`。程序检查结构，事实与来源仍须核验。
- 此骨架按横屏设计。其他尺寸会等比缩放居中；竖屏交付应重新设计布局并检查可读性，不把横屏缩小当成竖屏适配。

`comparison` 使用 `left/right:{label,detail?,value?}`，可加 `conclusion` 和 `cue`。`diagram` 使用 `nodes:[{id,label,detail?,cue?}]` 与 `edges:[{from,to,label?}]`，`arrangement` 可选 `chain/radial`，径向排列的首节点居中。边必须来自真实内容关系；更换方向不会改变边的语义。密集文字应更换构图、精简屏幕表述或拆分场景，不把字段长度上限当成可读性保证。

关系图的跳连会绕开中间节点，反向边分道，节点和边共享运动。若节点、标签和连线无法无歧义排布，会抛出 `DIAGRAM_LAYOUT_AMBIGUOUS`；应换构图、排列或拆分场景，不把遮挡后的连线当成正确关系。

文字在可用区域和最小字号下仍放不下时，会明确抛出 `TEXT_LAYOUT_OVERFLOW`。应调整构图、压缩屏幕表述或拆场景，再检查实际画面；不会静默截掉文字。

`SceneFrame.tsx` 是视频实际使用的画面入口。SVG 自定义组件可在无浏览器时经 React 服务端渲染生成同源SVG预览；调用时还需传入 prepare 生成的 customRenderers 映射。依赖浏览器的 HTML/Canvas 组件需要相应执行环境验证；静态预览不等于完整视频导出和音轨验证。

## 加入旁白：生成与登记是两步

本节仅用于讲解段或用户明确要求旁白的内容；纯配乐跳过，不调用旁白请求导出或登记。工程**不会调用 TTS**，先用同一包内参考生成当前文案的真实旁白文件，已有文件须确认同一音色和正文，再：

1. 把文件放在 `public/audio/`，把顶层 `audioMode` 改为 `narration`。
2. 对该场景设置 `narration:{"text":"与声音对应的完整旁白","audioFile":"audio/scene.wav"}`，删除 `timing.silentSec`。其他无旁白场景保留 `narration:null` 和 `timing.silentSec`，可继续使用配乐。
3. 显式登记这一份新音频：

```sh
npm run register-audio -- --scene=understand
npm run render
```

`audioFile` 相对 `public/`，不能是 URL 或目录外路径。`register-audio` 测量媒体，写入 `audio-registry.json`：场景 ID、音频路径、旁白文本 SHA256、音频文件 SHA256、实际时长和格式元数据。文本 hash 仅归一化 NFC 与 CRLF；内容修改会失效。登记表示你确认这份声音对应当前旁白，不是自动识别或验证转写。

需要预览时，将上面最后一条换成 `npm run render:preview`。已有文字、声音和参数不变的段落复用登记音频，仅更新受影响部分。

`prepare` 每次重新测量音频、核对两种 hash，**不会自动登记或改写 registry**。只改旁白、替换音频、改引用或改时长元数据都会被检测。修改文字但音频字节未变时，连 `register-audio` 也会拒绝：须先生成新音频。较长的新音频登记后，下游场景起点自动后移。

支持完整、已写回长度头的 PCM/IEEE-float WAV，包括有元数据 chunk 的 WAV；该路径只用 Node.js，无需 ffprobe。流式 WAV 的未知长度头、损坏 chunk、压缩 WAV 会明确报错，先用可靠音频工具规范化为 PCM WAV；例如有 ffmpeg 时：

```sh
ffmpeg -i input.wav -c:a pcm_s16le normalized.wav
```

MP3、M4A、AAC、FLAC、OGG 需要可执行的 `ffprobe`，可通过 `FFPROBE_PATH` 指定。没有 ffprobe 时会要求提供规范 WAV，不估算媒体长度。

## 配乐主导与讲解配乐

非讲解内容默认由模型选配有律动、符合动作和画面气质的实际音乐；讲解内容按需要加配乐。样例的 `music:null` 只是内部无声配置。把真实音乐放入 `public/audio/` 后在 plan 中设置；下例音量是示意，不能机械用于所有音乐主导短片：

```json
"music": {
  "file": "audio/music.wav",
  "volume": 0.14,
  "loop": true,
  "fadeInSec": 0.5,
  "fadeOutSec": 1
}
```

仅有配乐时设置 `audioMode:"music"`，各场景 `narration:null` 并设置 `timing.silentSec`；有旁白的混合片仍用 `audioMode:"narration"`，只登记讲解或用户指定旁白的场景。`audioMode:"silent"` 表示整片没有旁白和配乐。`volume` 是 0–1 固定音量，`loop` 是布尔值。纯配乐不读取 voice-profiles、不调用 register-audio 或旁白请求导出，但 prepare 会检查音乐文件并实际测长；缺失或损坏媒体会停止构建。

循环配乐播放到合成末尾；不循环时在音乐素材或合成先到达的结尾停止。淡入淡出的总长度必须适合这段实际播放时间。音量包络沿整段时间线计算，不会在每次循环重启；合成范围之外没有音频。这里只实现固定音量、循环和首尾淡化，没有自动压低旁白期间配乐音量的 ducking，需要自行调整音量并听取混音结果。

## 语义 cue

`cues:[{"id":"explain-step","timeSec":1.2}]` 中的秒数相对该场景**内容/旁白开始**，不含 lead 或 tail。`steps.items[].cue`、`curve.cue`、`text.cue`、`comparison.cue` 和 `diagram.nodes[].cue` 可引用它。cue 必须有唯一 ID、按时间排列、落在实测旁白或无旁白内容时长以内；缺失引用会报错。未指定 cue 时按内容时长均分动作。程序不会自动提取句子或音乐节拍时间戳，口播或卡点同步都需实际核对事件。

每场景帧数 = `round(leadSec × fps) + ceil(实测音频秒数或silentSec × fps) + round(tailSec × fps)`，总帧数由累计求和得到。场景无重叠，淡入淡出只占显式的 lead/tail，不吞掉内容帧；不是交叉溶解转场。动效会压缩到 cue 之后剩余的内容帧，只有一帧时直接显示完成状态；极短场景也有可见画面，但实际阅读时间仍需人工验收。

## 验收与交付

`npm run check` 是底座开发回归，覆盖内容、媒体登记、时间线、渲染入口与图形等。普通case的渲染入口保留必要的计划/媒体/类型校验；从同一动态产物检查场景、转场、最长文字和首尾，有声音时试听。已有版本已通过的检查只在受影响时重复；技术检查不能代替观看。

内部音频验收不创建智能纪要或云端文档。需要转写时使用本地或不创建文档的能力，不调用会生成纪要的 `analyze_audio`；AI 总结不能替代逐字稿，转写不能替代实际试听。缺少相应能力时完成可执行的媒体检查，保留有声视频并明确未核验项；不要逐段建纪要或将检查缺口说成已通过。交给其他执行者验收时也传递这条边界。用户明确要求纪要／文档交付时按该独立需求处理。

准备生成的timeline与组件映射仅在字节内容变化时写入，避免无变化重写扰动后续缓存；音频hash和实测时长仍每次核验，不使用可能误认旧素材的stat-only缓存。

交付工程时保留 `video-plan.json`、源码、scripts/tests、package/lockfile、实际引用的字体/许可与音频，以及本说明；使用旁白时保留对应 `audio-registry.json`。纯配乐不为交付新增旁白登记。不要打包 `node_modules`，`src/generated` 可由 prepare 重建。完整成片与可编辑工程分别交付；单独通过代码检查不代表已经生成有声视频。
