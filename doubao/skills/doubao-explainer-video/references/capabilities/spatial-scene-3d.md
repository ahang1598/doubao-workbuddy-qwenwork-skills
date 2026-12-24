# 三维场景与运镜视频能力

用于建筑、展厅、产品空间等三维代码视频，搭配 `three`。skill 保留 SceneSpec、通用材质、灯光、相机采样、导航和按帧渲染；具体住宅的家具、造型、材质方案、配乐与原稿不随 skill 内置。

已认可原稿来自独立素材包。有可用素材时按[外部原稿接入](../code-video-approved-source.md)复用；未提供时继续自主规划住宅或其他三维空间，用SceneSpec/场景代码实现，不要求补素材后才继续，并将结果标为自主创作。

初始化与最终音视频交付见[通用视频流程](../code-video-reusable-visuals.md)，字段和代码接口见[能力契约](../../assets/capabilities/spatial-scene-3d/API.md)。

- `video-config.json` 设置画布、FPS和总帧数。
- `spatial-plan.json` 使用显式 SceneSpec，定义节点、材质灯光、相机时间线和效果。
- `examples/basic.json` 仅包含基础图元、灯光和镜头，是运行检查用的小型技术样例。
- 关键帧镜头由 `timeSec` 对应的 `position/lookAt/fov` 驱动；需要限制在可行走区域时，使用固定步长tour。

`setup(context)` 返回 `renderFrame(frame)`、`diagnostics()` 和 `dispose()`。相机和物体从绝对时间采样；顺序、倒序与重复请求同一帧应得到一致结果。SSAO可以降低辅助遮蔽纹理的采样尺寸，但主颜色缓冲和最终捕帧须满足正式尺寸。

新场景可修改或导入相应节点与素材，再复用这些代码。关键帧运镜不自动避碰，需检查穿墙和穿物；tour按静态障碍约束路径，限于单层地面。造型变化后同步导航范围与观景点。

出帧后检查构图、阴影、反射、材质与遮挡，再合成所需配乐或讲解旁白及字幕。本能力不包含自动户型图识别、离线烘焙或完整动态物理。Three.js许可证保留在[依赖许可](../../assets/capabilities/spatial-scene-3d/THIRD_PARTY_LICENSE.txt)。
