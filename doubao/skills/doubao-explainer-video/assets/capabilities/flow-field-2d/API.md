# 通用二维流场视频能力

本目录保留数值场、对象行为接口、固定步进时间线和原生帧渲染。固定水墨成品的山竹梅龙绘制器、场景组合、音乐和原稿对照已经移到独立素材包；需要同款原稿时，使用主skill的[外部素材接入流程](../../../references/code-video-approved-source.md)。

## 默认工程与出帧

```sh
python3 "$CODE_VIDEO_SKILL/scripts/init_backend.py" --backend svg-canvas --capability flow-field-2d --purpose showcase --output "$PROJECT"
```

`video-config.json` 决定画布、FPS和帧数；`flow-plan.json` 是当前流场计划。默认1920×1080、24fps、144帧，只包含一条发射路径与少量示踪粒子，用于验证引擎。`examples/flow.json` 是同一份小型技术样例，不是已经完成的水墨作品。

后端入口为 `setup({canvas,width,height,fps,frames,seed,fontFamily})`，返回 `renderFrame/diagnostics/dispose`。按正常视频后端安装、出帧，再通过公共合成器接入实际配乐或固定参考旁白与字幕；原生无声画面仍不可作为完成的有声视频交付。

## 计划字段

- `schemaVersion:1`，`style` 仅为 `flow` 或省略。旧的 `style:ink` 不是新的通用配置。缺少原稿素材时，模型应主动使用 `style:flow` 并注册自己设计的绘制行为继续制作，而非把旧预设名直接交给渲染器或中断任务。
- `title` 可选画面标题，默认空；`background` 是六位HEX背景色。
- `palette` 为1–8种六位HEX颜色。发射器和粒子的 `color` 是有效通道下标。
- `seed` 固定随机初态。运行器seed默认1时保留计划seed；其他运行seed构成确定变体，诊断记录来源。
- `field` 支持 `width/height/velocityDissipation/dyeDissipation/vorticity/pressureIterations`。
- `render` 支持 `gain/opacity/maxAlpha/blendMode`，混合方式为 `source-over/screen/lighter`。
- `environment` 目前只含 `wind`；有序 `cues:[{timeSec,wind}]` 在给定时间改变风力。
- `objects` 内置类型仅有 `tracers`，使用 `count`、可选 `color` 和 `startSec/endSec`。固定景物需外部素材或显式注册的行为。
- `emitters` 支持 `id/color/amount/radius/force/spin/path`。路径点为严格递增的 `{timeSec,x,y}`，x/y在0–1，原点左上。

发射量按每秒计，路径在线段之间插值并补样。对象和cue的时间相对全片起点；计划中的未来事件可以保留用于截取片段，但视频帧范围和实际旁白时长仍需一致。

## 扩展新对象

具体对象通过代码模块注册，不塞进固定内置词典。`FlowTimeline` 的 `behaviors` 接受类型到 `{update,draw,layer,validate?}` 的映射，计划中对应类型可带位置、时间区间、尺寸及 `data` 参数：

```js
import {FlowTimeline,createFlowRenderer} from './src/index.js';
const plan={schemaVersion:1,palette:['#304b61'],objects:[
  {id:'marker',type:'marker',x:0.3,y:0.4,data:{radius:12}}
]};
const timeline=new FlowTimeline(plan,{fps:24,frames:144,behaviors:{
  marker:{
    update(o,dt,stage){
      const velocity=stage.field.sample(o.x,o.y);
      o.x+=velocity.vx*dt;
    },
    draw(o,ctx,{width,height}){
      ctx.fillStyle='#304b61';ctx.beginPath();
      ctx.arc(o.x*width,o.y*height,o.data.radius,0,Math.PI*2);ctx.fill();
    },
    validate(o){if(!(o.data.radius>0))throw new Error('Invalid radius');}
  }
}});
const renderer=createFlowRenderer(context,width,height,timeline);
renderer.draw(60);
```

行为更新发生在固定步进中，绘制应只读状态。未知类型会报 `FLOW_OBJECT_BEHAVIOR_REQUIRED`，不会伪造已加载的素材。计划对象会在倒序重放时从其初态恢复，包括嵌套data。动态创建/销毁更复杂对象池时可直接使用底层 `FlowStage` 并由调用方管理时间线。

## 可组合的核心

- `FlowField2D`：`inject/step/sample/rgba/rasterize/render/clear/statistics`，数值场与最终像素分辨率分离。
- `FlowStage`：`register/add/step/render/clear`，对象可采样场，也可施加力与颜色，支持图层及固定随机源。
- `FlowTimeline`：计划、固定 `1/fps` 步进与 `seek(frame)`。跳帧补算，倒序清零重放；重复同帧不再推进。
- `createFlowRenderer`：背景、原生像素浓度场、示踪粒子及注册对象的绘制。

数值浓度直接重建到最终像素大小，不通过放大一个低清成品截图来冒充高清。该求解器仍是二维视觉模拟，不是科学计算级三维流体。

## 验证

运行 `node --test tests/core.test.mjs`，检查固定步进/乱序一致、时间区间、发射路径和参数变化、原生栅格、外部景物拒绝以及自定义行为的重放。随后实际出帧核对轨迹、浓度、遮挡和可读性。它只验证引擎和已声明内容，不替代素材本身的质量、视听或内容检查。
