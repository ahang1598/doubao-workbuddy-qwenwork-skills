# shot-program

## 导出签名

`compileEventSheet(events,{fps,totalFrames}), compileShotProgram({cfg,production,timeline,registry}), installBrowserProgram(env)`

## 入参契约

镜头连续覆盖 [0,N)；status=draft/implemented；registry 的键须匹配 renderer；同一事件供画面和声音使用。

## 最小例子

```js
import {compileEventSheet} from './shared/choreography/shot-program.js';
const events=compileEventSheet([{id:'reveal',frame:30}],{fps:30,totalFrames:300});
const x=events.track('reveal',[
 {offset:0,value:0},{offset:40,value:240}
]);
export const sample=frame=>x(frame);
```

## Preview 路径

[动效使用说明](../../motions/index.md)；按实际任务检索组件与源码。工程内通过 `project.py preview --directory PROJECT` 查看实际内容。
