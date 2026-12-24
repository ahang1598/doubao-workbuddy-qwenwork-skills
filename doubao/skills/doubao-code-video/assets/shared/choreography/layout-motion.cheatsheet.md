# layout-motion

## 导出签名

`compileBoxLayout(from,to), gridWave(frame,options), progressAt(frame,interval), slotAt(frame,entries,rect)`

## 入参契约

from/to 必须有同一组唯一 id 和正 w/h；sample 使用归一化进度；布局坐标共享同一空间。

## 最小例子

```js
import {compileBoxLayout} from './shared/choreography/layout-motion.js';
const move=compileBoxLayout(
 [{id:'subject',x:20,y:20,w:120,h:40}],
 [{id:'subject',x:240,y:80,w:360,h:200}]
);
export const sample=frame=>move((frame-30)/40);
```

## Preview 路径

[动效使用说明](../../motions/index.md)；按实际任务检索组件与源码。工程内通过 `project.py preview --directory PROJECT` 查看实际内容。
