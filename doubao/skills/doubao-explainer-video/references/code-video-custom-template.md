# 本地自定义整帧模板

编写或修改自定义视频组件时读取；可直接复用的组件只需检查其接口，已有模板只改旁白无需重载。复用骨架的音频登记、测时、时间线、字体与导出，仅新增或修改本次表达缺少的画面代码，不要求每片另写一套模板。

## 计划与注册

`video-plan.json` 使用：

- `design: {direction: "custom", name, rationale, tokens?}`：名称与依据描述本次设计；tokens 为可选 JSON 对象，由组件按需读取。
- `scene.visual: {kind: "custom", renderer, props, assets?}`：renderer 是稳定注册 ID；props 为可编辑内容的 JSON 对象；assets 列出所用素材相对 `public/` 的路径。

从随附预设示例开始时，整体替换 `design`，移除自定义场景的 `composition`、`motion`；这些布局与运动由组件实现，不沿用预设字段。`design.direction: custom` 下所有场景均使用自定义组件。

已有注册项可继续复用；新增组件才在 `src/custom/` 编写，并在 `custom-renderers.json` 登记导出与自包含props Schema，例如：

```json
{
  "schemaVersion": 1,
  "renderers": {
    "focus-flow": {
      "module": "src/custom/FocusFlow.tsx",
      "exportName": "FocusFlowFrame",
      "propsSchema": {
        "type": "object",
        "required": ["headline"],
        "additionalProperties": false,
        "properties": {"headline": {"type": "string", "minLength": 1}}
      }
    }
  }
}
```

这是注册结构示例，不是画面模板。组件名、props 与 Schema 按实际内容设计；props 中不要放函数或 JSX，Schema 不引用外部文件/网络。可改文案、图形参数和数据经 props 传入；静态素材列入 assets，不写制作机绝对路径。

`npm run prepare` 校验注册、props 与素材后生成 `src/generated/custom-renderers.ts`，与时间线一同供渲染使用。不要手改生成映射。新增模板通过注册表接入，无需逐任务修改全局 Schema 或核心 renderer。

## 组件契约

从 `src/custom-types.ts` 使用 `CustomFrameProps<TData>`，组件接收：

| 参数 | 含义 |
| --- | --- |
| `scene` | 当前场景及准备后的时间信息 |
| `frame` | Sequence 内的场景局部帧，包含内容前后留白 |
| `prepared` | 已准备计划；FPS 为 `prepared.video.fps`，字体为 `prepared.font.family` |
| `width`, `height` | Composition 布局尺寸；CLI `--scale` 只缩输出像素，不改此值 |
| `data` | `scene.visual.props` |

组件拥有整帧，自行绘制背景、对象、文字与进退场；系统不强加标题、页脚、构图、默认透明度或 motion。不要为了隐藏预设外壳额外套层。共用音轨已在外部装配，组件不重复播放旁白或背景音乐。

用帧、场景时长和 cue 驱动布局与变化，不依赖墙钟、计时器或未固定随机数。`scene.cueFrames` 已包含 `leadFrames`，直接与局部 `frame` 比较，不再叠加前置留白。字体由共用流程预加载，组件仍须实际引用选定字体。真实图片可通过 `staticFile` 读取已列入 assets 的文件。

已经选择单场景且需要用可靠cue切换阶段时，可用 `src/visual-phases.mjs` 的 `resolveVisualPhase`，再读 [可选阶段接口](code-video-short-narration.md)。普通分场动画无需使用它，不为省请求而增加对齐和迁移工作。

React/SVG 或 HTML 布局均可按内容使用；浏览器外的 SVG 快照只适用于纯 SVG，HTML 场景需要兼容 HTML 的运行时预览。最终按真实尺寸渲染，不把能生成代码视为完成视听验收。

从其他代码动画迁移对象持续、转场或素材事件时间时，按需读 [动画实现与检查](code-video-motion-review.md)。继续使用本地组件与 Remotion；不执行案例的 HyperFrames 安装命令或引入其固定皮肤。

## 失败与验证

注册缺失、导出不匹配、props 或素材错误须修复，不能回退预设。所选渲染入口已包含prepare与类型检查；从同一动态产物检查内容、关系、文字、口播和边界，无需重复导出静态稿及短片。修改props或旁白后只重验受影响路径。

只加载当前计划、注册项、对应组件/Schema 与必要脚本，不递归读取素材包、字体、lockfile 或所有预设。交付保留自定义组件、注册表、props Schema 与素材；生成映射可重新准备。
