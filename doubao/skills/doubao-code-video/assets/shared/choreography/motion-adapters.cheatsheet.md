# 参数化动效适配

从已采用动效中提取可复用的时间与几何机制，原库保持原样。本模块输出真实几何/状态，需接到本片绘制；不会自动生成角色、事实、文字或整片编排。项目创建加`--modules shared/choreography/motion-adapters.js`，已有工程用`project.py assets`补装。

| 已选动效 | 可直接用的接口 | 保留与可改部分 |
|---|---|---|
| radial-wave | `compileRadialWave({points,origin,startFrame,durationFrames})` | 保留距离错峰和两阶段脉冲；输入本片对象的唯一id、x/y及起点，返回scale/opacity；对象轮廓、颜色、文字由本片绘制 |
| before-after-slider-scrub | `compileComparisonSweep({rect,startFrame,durationFrames,from,anticipation,overshoot,hold,to})` | 保留预备、甩出、回落、保持、慢回五段；位置为0–1比例，返回滑线x和两侧裁切矩形；两侧须画真实可比内容 |
| circle-match-iris | `compileMatchIris({anchor,viewport,startFrame,durationFrames,discRadius,ringRadius,ringWidth})` | 保留圆盘转圆环与延迟扩张；共同anchor绑定主体局部，按实际视口算覆盖，返回radius/width/clipRadius；前后画面由本片提供 |
| diagram-cascade | `compileDiagramCascade({nodes,startFrame,nodeFrames,edgeFrames,gap,radius})` | 节点含id、parent、x/y、width/height（中心坐标）；父节点建立后先沿真实弧长走引线，再建立子节点；返回节点progress和edge的d/length/progress/head；当前接口用于向下展开图 |

所有时间参数用帧：从共同事件取startFrame，durationFrames取实际可用窗口；30fps与60fps均传本片帧数，按相对阶段求值。几何为本片统一逻辑坐标，不混用屏幕像素。比较和虹膜只用于承担真实画面关系的镜头，不因有组件而给每镜加同样转场。

```jsx
import {compileDiagramCascade} from '../shared/choreography/motion-adapters.js';
// 此例写在src/shots.tsx；建立时执行一次，节点用本片真实机制和布局，不在逐帧函数里重新编译。
const cascade=compileDiagramCascade({
  nodes:[{id:'input',x:460,y:180,width:220,height:80},
         {id:'result',parent:'input',x:820,y:440,width:260,height:90}],
  startFrame:events.explain.frame,nodeFrames:12,edgeFrames:20
});
// 在本片SVG镜头内消费：引线和其头部共用同一进度。
const items=cascade(frame);
const lines=items.filter(n=>n.edge).map(n=>{
 const e=n.edge;
 return <g key={n.id}>
   <path d={e.d} fill="none" stroke={theme.accent} strokeWidth={5}
     strokeDasharray={e.length} strokeDashoffset={e.length*(1-e.progress)}/>
   {e.progress>0&&e.progress<1&&<circle cx={e.head.x} cy={e.head.y} r={7} fill={theme.accent}/>}
 </g>;
});
```

此模块适合内容替换后的二次适配，不替代其他动效源码的采用。需要库项完整默认外观时直接使用导出的原组件；其他库项仍按同片概览选用，在同一`studio.py show --motion ... --snippet --read ...`中批取接口和必要源码，再仅改本片副本。
