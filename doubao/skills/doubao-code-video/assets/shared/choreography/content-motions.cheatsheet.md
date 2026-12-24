# 真实内容的局部动效接口

这是工程副本的参数化适配层，不修改原动效实现。新建用 `--modules shared/choreography/content-motions.js shared/choreography/content-layout.js`；已有工程用 `python3 scripts/project.py assets PROJECT shared/choreography/content-motions.js shared/choreography/content-layout.js`。原选中项仍按原导出方式保留源码与来源。适配函数只返回几何/状态，由当前镜头实际绘制，不自动显示示例品牌、整页背景或控件。

| 源 ID | 函数与输入 | 返回与必须绘制的阶段 |
|---|---|---|
| letter-drop-physics | compileLetterDrop({slots,startFrame,durationFrames,drop})；slots为有唯一id、实测x/y/width/height的字素或独立对象；drop为构图像素 | 返回sampler(frame)；逐项返回位移、旋转、scaleX/Y、opacity、shadow、velocityY。绘制重力下落、两次衰减反弹、触地挤压、随高度变化的接触影、齐整回正；不是普通上滑入场 |
| hashtag-to-pill-materialize | compilePillMaterialize({id,graphemes,from,to,startFrame,durationFrames})；真实字素数组，from/to为同宽高比的实测矩形 | 返回sampler(frame)；typing/materialize/handoff/land/reveal，typedCount、中心x/y、原尺寸、整体scale、lift与揭示状态。文字、图标与胶囊共用同一变换，落槽后由目标真实内容接手 |

frame/startFrame/durationFrames都是调用方统一时基中的帧；默认150/132表示源阶段的适配长度，不自动换算成任意fps下的原秒长。需要保原速度时按源30fps换算到输出fps；缩短时按内容决定哪些阶段需要保留，不把所有实例统一压快。

先编译并缓存sampler，再逐帧采样；接口不会加载字体或测字。字素用Intl.Segmenter，连写语言保整词塑形。letter的y为字槽顶边，接触基线由实际字体决定；阴影放固定接触面，不能跟着空中字形一起飞。Pill的x/y是中心，绘制用translate(-50%,-50%)；缩放围绕共同中心，lift驱动当前主题的软影，reveal时显示本片目标状态。from/to宽高比不同应先重新排目标槽，避免压扁文字。

```jsx
import {compileLetterDrop} from '../shared/choreography/content-motions.js';
// measuredSlots由实际字体测量产生，item还可携带真实text。
const sample=compileLetterDrop({slots:measuredSlots,startFrame:events.title.frame,durationFrames:150,drop:500});
// 在实际Shot组件中：同一frame同时驱动文字与地面阴影。
const glyphs=sample(frame);
return <>{glyphs.map(g=><React.Fragment key={g.id}>
  <div style={{position:'absolute',left:g.x+g.width/2,top:floorY,
    width:g.shadow.width,height:8,background:shadowColor,borderRadius:'50%',
    opacity:g.shadow.opacity,filter:`blur(${g.shadow.blur}px)`,transform:'translateX(-50%)'}}/>
  <div style={{position:'absolute',left:g.x,top:g.y,width:g.width,height:g.height,
    opacity:g.opacity,transformOrigin:'50% 86%',
    transform:`rotate(${g.rotate}deg) scale(${g.scaleX},${g.scaleY})`}}>{g.text}</div>
</React.Fragment>)}</>;
```

以上是必要几何与阶段的源码衍生，不包含原演示完整字体、灯光、运动模糊和背景质感，不宣称完整原样还原。需要完整效果时直接调用原组件或在工程副本继续迁移相关绘制层。采用记录写真实源ID、实际函数、局部作用与保留阶段，不把本模块两个函数算成整库已适配。

卡片/窗口、局部放大、锚点标签、词组强调、跨镜交接沿用content-layout.js；新增cardRegions接实测标题/正文高度、图标尺寸和间距，返回各自不重叠的区域，内容装不下时要求改布局；boxConnector接实际两个对象矩形与外侧净空，返回折线路径、总长与at(progress)用于沿路径移动。它只避开两端对象，不自动避开第三方卡片；复杂图先安排独立布线通道，再连接。
