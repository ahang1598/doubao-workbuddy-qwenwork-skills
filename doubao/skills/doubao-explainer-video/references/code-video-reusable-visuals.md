# 通用代码视频效果

本 skill 的目标始终是代码动画视频、动态视频预览或可编辑视频工程。流场、水墨、对象行为、材质、空间与相机能力用于生成视频画面；浏览器负责离屏渲染，不能把应用页面、操作控件或互动网页当作最终成果。

## 按画面任务选用

| 视频效果 | 能力包 | 视频后端 | 当前计划 |
| --- | --- | --- | --- |
| 墨迹、染料、烟流、彩色流迹、粒子和对象联动 | `flow-field-2d` | `svg-canvas` | `flow-plan.json` |
| 建筑、展厅、产品空间、材质灯光与镜头移动 | `spatial-scene-3d` | `three` | `spatial-plan.json` |

只读取选中的[流场接口](capabilities/flow-field-2d.md)或[空间接口](capabilities/spatial-scene-3d.md)。造型与题材通过数据或场景模块改变，共享数值模拟、时间控制、材质与相机算法。它们不会增加第七种渲染后端，也不改变讲解、声音、字幕或画质规则。

## 接入同一条视频流程

定位本次实际 skill 根为 `CODE_VIDEO_SKILL`。例如制作流场展示片：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend svg-canvas --capability flow-field-2d --purpose showcase --output "$PROJECT"
```

三维空间展示片改用 `--backend three --capability spatial-scene-3d`。讲解任务使用 `--purpose explanation`，并先完成理解目标、推演链和正文，再生成固定参考旁白、测量时长及编排画面。

初始化保留原后端依赖、字体、审计与输出契约，复制所选能力的 `src/scene.js`、核心源码和计划。进入工程，按其依赖说明安装，然后：

```sh
npm ci
npm run render -- --mp4
```

这一步产生 `out/frames/`、执行回执和 `out/render.mp4`，都是中间画面。初始化生成的 `composition.json` 引用此 MP4；根据实际声音完善其 `audio`、时段和字幕，再运行：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/compose_media.py" check "$PROJECT/composition.json"
python3 "$CODE_VIDEO_SKILL/scripts/compose_media.py" render "$PROJECT/composition.json" --output out/final.mp4
```

旁白先按原约定登记；纯配乐不登记旁白。生成的合成骨架 `audio` 为空，代表声音尚未接入，会被检查拒绝，不能改成静音来规避任务要求。预览同样保留本次声音策略；仅内部画面检查可使用明确的独立产物。

也可用 `run_backend.py` 保留统一运行证据，它对浏览器路线输出 `out/runs/<runId>/frames/`。此时按当前回执把合成层改为对应 PNG 序列，并填写实际 `startNumber`；不能继续引用未生成的 `out/render.mp4`。局部帧只用于相应片段，不把局部输出当完整影片。

## 从实时效果转换为视频时间线

- 光标拖尾改为发射器路径，每个控制点都有 `timeSec`；可以模拟落笔、绕行、停顿或泼墨，无需渲染时移动真实鼠标。
- 对象生成改为 `startSec/endSec` 或明确 cue；风、雨、昼夜切换有固定时间。
- 自由漫游改为相机位置/朝向关键帧，或固定步长推进的可行走路线；画面没有方向键、按钮或默认小地图。
- 所有状态从帧号与 FPS 得出。流场跳到后帧需补齐中间步，倒序需重放；同一帧重复绘制不能继续积累墨量或旋转。
- 用实际旁白或音乐时点决定上述时间，不以网页运行了几秒或键鼠事件到达时刻代替视频时间。

默认6秒计划仅用于能力检查，不是用户影片时长。用户指定时长优先；讲解按完整内容与实际音频安排。`video-config.json` 决定总帧数、FPS和最终画布，改变时必须同步核对视觉事件与声音范围。低分辨率预览不自动缩短能力时间线。

## 验收和交付

先检查关键帧，再生成完整所需区间。比较例如第0、72、143帧以及72→0→72的结果；相同输入、种子与帧号应得到一致的画面。检查墨迹、造型、镜头推进、遮挡、源像素和首尾，最后从实际 MP4 核对声音与字幕。

纯画面出口始终 `deliveryReady:false`。只有经过所选声音/字幕检查的最终合成才能满足技术交付条件；技术通过仍不代替讲解深度、视听或美术检查。不要交付网页链接来替代本次要求的视频。

## 环境和旧工程

其他模型需要完整 ZIP、文件读写、Python/Node、当前后端依赖、可用浏览器及 FFmpeg/ffprobe。按所选路线准备，不安装全部引擎。浏览器参数按[宿主适配](code-video-hosts.md)处理；没有实际出帧能力时明确尚未渲染。

r16的独立网页入口、预构建HTML与交互交付流程已从本版删除。已有视频工程可把纯模块接入自己的帧函数；新工程使用统一 `init_backend.py`。旧网页工程不能只换说明就被称为视频工程，应迁移时间推进、画面入口和合成计划。
