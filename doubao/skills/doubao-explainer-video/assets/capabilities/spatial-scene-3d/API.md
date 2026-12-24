# 通用三维场景视频能力

本能力用于代码生成视频画面：空间、材质、灯光、物体运动与相机均由数据和显式帧号控制。skill 内只保留通用构建器、材质、灯光、相机时间线和导航。已认可住宅的完整几何、家具、材质及镜头配方位于单独素材包，使用时通过 `init_approved_video.py --materials` 接入；它们不再内置在此能力中。

本包不交付网页，不创建按钮、方向键、小地图或应用界面，也不监听键鼠。浏览器只是 Three.js 的离屏渲染后端；输出按主 skill 的视频流程编码、合成声音与字幕。

## 初始化和入口

```sh
python3 "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend three --capability spatial-scene-3d --output "$PROJECT" --purpose showcase
python3 "$CODE_VIDEO_SKILL/scripts/run_backend.py" --backend three --project "$PROJECT"
```

讲解任务按主 skill 使用 `--purpose explanation`，保留旁白、字幕与内容推演要求。上例 `showcase` 适用于建筑或展品展示的视频画面。原始帧/无声渲染件属于中间素材，不替代最终有声视频。

`video-config.json` 默认 `1920×1080 / 24fps / 144帧`。随附默认计划只是四个基础图元的技术样例，用于验证渲染与运镜，不是已认可住宅或展厅成品。`spatial-plan.json` 是当前场景、镜头和效果的唯一配置；源码 `src/scene.js` 静态导入它并导出：

```js
export function setup({canvas,width,height,fps,frames,seed,quality}) {
  return {renderFrame(frame), diagnostics(), dispose()};
}
```

所有素材准备在 setup 中完成。每次 `renderFrame(frame)` 都用 `timeSec = frame / fps` 设置物体与相机绝对状态，不调用 RAF、定时器或墙钟推进。可按顺序、跳帧、倒序或重复渲染同一帧。

## 视频计划

外层字段为 `schemaVersion:1`、`preset`、`camera`、`effects`，以及场景定义：

- `preset:custom`（可省略）：必须提供 `scene`（SceneSpec），全部节点、材质、灯光和导航信息由该数据决定。
- 旧 `preset:interior` 不再内置住宅数据。没有原稿素材时，模型主动编写自己的 SceneSpec 并使用 `preset:custom` 继续制作；不要把旧预设名直接传入渲染器，也不要因为没有素材包就中断。
- `effects`：`shadows`、`ambientOcclusion`，可选 `aoScale`（0.25–1）、`aoRadius`、`aoIntensity`（0–1）、`exposure`。内部快速检查可关闭 AO；正式画面须实际查看。AO 中间纹理可以降采样，主场景颜色与 composer 双缓冲始终保持原生输出尺寸。

`examples/basic.json` 是可直接替换到工程根 `spatial-plan.json` 的最小视频技术计划。修改后使用真实画面检查，不能拿旧帧证明新计划已完成。

## 相机关键帧

```json
{
  "mode": "keyframes",
  "fov": 58,
  "near": 0.06,
  "far": 160,
  "interpolation": "smooth",
  "keyframes": [
    {"timeSec": 0, "position": [-3.4,2.2,3.8], "lookAt": [0,0.9,0]},
    {"timeSec": 6, "position": [3.4,2.2,3.8], "lookAt": [0,0.9,0]}
  ]
}
```

时间从 0 开始，严格递增，最后一个关键帧不得超过 `frames/fps`。最后关键帧之后保持该机位。`smooth` 用平滑插值，`linear` 用匀速线性插值；每个关键帧也可设置 `fov`。单位为米，Y 向上。`position` 与 `lookAt` 均为三维坐标，二者不能重合。

关键帧按创作轨迹采样，不自动避碰；镜头穿过物体或墙面时应修改关键帧。需要由可行走路径约束机位时使用下方 tour 模式。

## 自动路线镜头

```json
{"mode":"tour","fov":58,"eyeHeight":1.65,"speed":1.2,"dwellSec":2,"fixedStepSec":0.016666666666666666}
```

默认读取场景的 `spawn`、`points`、`bounds` 和静态碰撞。相机可额外指定 `start`、`points`、`radius`、`gridStep`、`lookDistance`。yaw=0 看向 −Z，正 yaw 转向 +X。至少需要两个合法观景点，每段路径使用同一碰撞规则检查；不可达路线明确失败。

积分固定按 `fixedStepSec` 推进并缓存确定的机位状态，目标帧读取对应时间；倒序读取不改变已缓存机位，reset 后重放得到相同结果。`fixedStepSec` 不随渲染耗时或请求顺序改变。导航是单层地面路径，不包含楼梯、多层移动或动态碰撞体。

## 通用 SceneSpec

```js
{
  bounds:{minX:-6,maxX:6,minZ:-4,maxZ:4},
  materials:{accent:{color:'#286b88',roughness:.5}},
  nodes:[
    {id:'pedestal',type:'box',size:[2,.6,2],position:[0,.3,0],material:'accent',collider:true},
    {id:'orb',type:'sphere',radius:.6,position:[0,1.4,0],material:'accent',spin:[0,.2,0]}
  ],
  lights:[{type:'hemisphere',color:'#fff3de',groundColor:'#61707a',intensity:1.5}],
  spawn:{x:-4,z:2,yaw:.8},
  points:[{id:'a',label:'起点',x:-4,z:2,yaw:.8},{id:'b',label:'终点',x:4,z:2,yaw:-.8}]
}
```

节点支持 `group/box/roundedBox/sphere/cylinder/plane/torus` 和 `children` 层级。`position/rotation/scale` 为三维数组；旋转用弧度。盒子用三项 `size`，平面用两项 `size`；球用 `radius`；圆柱用 `radiusTop/radiusBottom/height`；圆环用 `radius/tube`。可选 `segments` 与 `bevel`。

`material` 引用字典名称或内联材质。PBR 参数包括 `color/roughness/metalness/emissive/emissiveIntensity/opacity/transparent/doubleSided`；可选 `pattern:wood|stone|fabric|grid`、两种 `colors`、`repeat` 和 `seed` 生成纹理。灯光支持半球、环境、平行、点、聚光灯。

`collider:true` 将经过世界变换的几何包围盒投影到地面；它用于 tour 路径规划，旋转物体采用保守的轴对齐范围。地板和天花不应作为地面障碍。`spin:[x,y,z]` 按绝对秒数计算非碰撞展示物的转动；不支持未更新导航范围的旋转碰撞体。场景 `map` 数据可保留用于规划，本版不会将它画成视频界面。

## 可组合的源码 API

`src/index.js` 导出 `createSpatialVideo`、`validateSpatialPlan`、`createCameraSampler`、`createFrameDriver`、`buildScene`、`createMaterial`、`applyLighting` 和纯 `createNavigator`。可在其他代码视频工程中单独使用这些模块。

- `createSpatialVideo(context,plan)`：完整 Three.js 原生帧源。
- `createCameraSampler(cameraPlan,world,{maxTimeSec})`：`sample(timeSec)` 返回 `position/lookAt/up/fov`；tour 模式支持 `reset()` 重放。
- `createFrameDriver(...)`：把绝对帧转换为场景与相机状态后渲染，用于不同后端接口适配。
- `buildScene(sceneSpec)`：返回 Three.js 场景、碰撞、观景点、按 ID 查询的节点和绝对时间 `update(t)`。

主体造型、外部模型或更复杂材质可以通过场景构建插件扩展；本包不包含任意户型图自动识别，不声称复刻参考的尺寸或离线光照烘焙。真实素材与镜头效果需另行核验。

## 验证

`node --test tests/*.test.mjs` 覆盖相机时间采样、同帧幂等、顺序/跳转/倒序一致、tour 重放、碰撞闭环、不同 SceneSpec 与材料变更。渲染后还应比较同一帧按不同访问顺序取得的图像，并检查画面没有应用控件、主颜色缓冲原生尺寸、视角不穿墙、物体运动与镜头推进正确。

`diagnostics()` 记录帧号、实际相机姿态、尺寸、主颜色缓冲、图元数量和固定步长信息。这些是执行证据，不能替代实际看图，也不能证明最终旁白、字幕与内容已验收。
