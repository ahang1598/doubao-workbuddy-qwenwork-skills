# 二维流场视频能力

此能力搭配 `svg-canvas`，保留速度/压力/颜色输运、示踪粒子、发射路径、对象行为接口和固定帧时间线。具体水墨成品素材单独提供，skill本体不再内置山竹梅龙画面或它们的完整场景代码。

制作新流场效果时按[通用视频流程](../code-video-reusable-visuals.md)初始化，字段与扩展接口见[能力API](../../assets/capabilities/flow-field-2d/API.md)。`flow-plan.json` 和 `examples/flow.json` 仅是小型通用技术样例；可更改颜色、路径、风力及粒子，并通过显式注册的 `update/draw` 行为接入新对象。

有可用墨境原稿时，使用[外部素材接入](../code-video-approved-source.md)复用。未提供素材时，模型直接规划新的水墨/流场视频，用通用流场和自己实现的对象行为继续制作；不要因此中断，也不要将自主创作称为原稿复现。

默认入口仍是 `setup(context)` → `renderFrame(frame)` → 原生帧或中间MP4，再经公共合成接入声音和字幕。重复、跳转、倒序请求相同帧应可重放；不监听真实鼠标，不生成网页操作界面，不将无声原生画面作为完成的有声成片交付。
