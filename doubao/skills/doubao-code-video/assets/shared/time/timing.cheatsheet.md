# timing

## 导出签名

`clamp(x,a=0,b=1), ease(u,type), compileTrack(keys), worldOpacity(alpha,floor)`

## 入参契约

帧为绝对整数；keys 用 {frame,value,ease}。worldOpacity 仅用于持续世界层，不能给所有淡入硬加不透明度。

## 最小例子

```js
import {ease,worldOpacity} from './shared/time/timing.js';
const event={id:'reveal',frame:30};
export const sample=frame=>({
 x:240*ease((frame-event.frame)/40),
 worldAlpha:worldOpacity(1)
});
```

## Preview 路径

[动效使用说明](../../motions/index.md)；按实际任务检索组件与源码。工程内通过 `project.py preview --directory PROJECT` 查看实际内容。
