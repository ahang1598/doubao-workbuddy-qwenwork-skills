# drawing

## 导出签名

`ring(ctx,x,y,r,options), strokePath(ctx,points,progress,options), morphPoints(a,b,t)`

## 入参契约

几何坐标为工程像素；颜色、线宽与形状由本片选择；随机身份固定，不每帧重抽。

## 最小例子

```js
import {ring} from './shared/drawing/drawing.js';
import {ease} from './shared/time/timing.js';
export function draw(ctx,frame){
 ring(ctx,200,200,90,{start:-Math.PI/2,
  progress:ease((frame-30)/40),width:4,color:'#146f85'});
}
```

## Preview 路径

[动效使用说明](../../motions/index.md)；按实际任务检索组件与源码。工程内通过 `project.py preview --directory PROJECT` 查看实际内容。
