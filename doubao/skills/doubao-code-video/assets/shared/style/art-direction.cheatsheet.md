# art-direction

## 导出签名

`resolveArt(id,theme), artStyle(id,theme), surfaceStyle(id,theme)`

## 入参契约

仅八套附可执行参数；显式选中后 apply。其他风格仍可选，需自己编写材质与色值；字体名不能代替已加载文件。

## 最小例子

```js
import {resolveArt,artStyle} from './shared/style/art-direction.js';
// Explicitly selected paper-popup; this is not a universal preset.
export const kit=resolveArt('paper-popup');
export const style=artStyle('paper-popup');
// Consume kit.palette / material on actual objects in the shot.
```

## Preview 路径

[动效使用说明](../../motions/index.md)；按实际任务检索组件与源码。工程内通过 `project.py preview --directory PROJECT` 查看实际内容。
