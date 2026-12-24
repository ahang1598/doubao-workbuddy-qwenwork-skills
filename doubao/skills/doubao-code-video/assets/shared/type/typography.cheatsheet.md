# typography

## 导出签名

`initFonts(options), layoutBlock(ctx,text,options), drawBlock(ctx,text,x,y,options)`

## 入参契约

先按真实文案语种与字重取得并加载实际face；ctx 与真实文字参与测排；o.family/o.size/o.width 显式提供。

## 最小例子

```js
import {layoutBlock,drawBlock} from './shared/type/typography.js';
export function draw(ctx){
 const o={family:'ActualLoadedFont',size:36,width:400};
 const layout=layoutBlock(ctx,'本片实际文案',o);
 drawBlock(ctx,'本片实际文案',40,80,o);
 return layout;
}
```

## Preview 路径

[动效使用说明](../../motions/index.md)；按实际任务检索组件与源码。工程内通过 `project.py preview --directory PROJECT` 查看实际内容。
