# 当前场景可用实现

<a id="layout.collage"></a>

## 叠层拼贴

风格标签：通用。

参考演我大赛、蓝色活动、秋日商业活动和演唱会战报。纸张／照片共享网格占位，旋转、位移与层级只由实例覆盖；不复制四套拼贴实现。

| 参数 | 默认值 | 作用与调整 |
|---|---|---|
| `--vl-collage-columns` | `12` | 正整数；页内使用统一列数 |
| `--vl-collage-gap` | `12px` | 网格间距，建议 0–32px |
| `--vl-collage-inset` | `24px` | 为旋转与外伸预留空间 |
| `--vl-col-start` | `auto` | 实例起始列 |
| `--vl-col-span` | `6` | 实例列跨度，不能大于总列数 |
| `--vl-row-start` | `auto` | 实例起始行；同一行允许叠放 |
| `--vl-row-span` | `1` | 实例行跨度 |
| `--vl-stack-order` | `0` | 实例层级，数值更大则靠前 |

```css
.vl-collage { display:grid; grid-template-columns:repeat(var(--vl-collage-columns,12),minmax(0,1fr)); gap:var(--vl-collage-gap,12px); padding:var(--vl-collage-inset,24px); isolation:isolate; }
.vl-collage__item { position:relative; min-width:0; grid-column:var(--vl-col-start,auto)/span var(--vl-col-span,6); grid-row:var(--vl-row-start,auto)/span var(--vl-row-span,1); z-index:var(--vl-stack-order,0); transform:translate(var(--vl-shift-x,0px),var(--vl-shift-y,0px)) rotate(var(--vl-rotate,0deg)); transform-origin:center; overflow-wrap:anywhere; }
:where(.vl-collage__item img) { display:block; max-width:100%; height:auto; }
```

```html
<section class="vl-collage">
  <figure class="vl-collage__item" style="margin:0;--vl-col-start:1;--vl-col-span:8;--vl-row-start:1;--vl-rotate:-3deg">主照片</figure>
  <aside class="vl-collage__item" style="--vl-col-start:8;--vl-col-span:5;--vl-row-start:1;--vl-stack-order:1;--vl-rotate:4deg;--vl-shift-y:30px">短便签</aside>
</section>
```

rotate、shift-x/y 复用 [局部位移参数](layout-and-type.md#layouts.parameters)。默认网格占位不会为 transform 外伸自动增加空间；在 HTML 实现 明确遮挡对象、允许区域、正文保护区和外边界。上例重叠一列，只适合右侧有空白的主图；不要遮挡人脸、关键商品或正文。窄画布改为单列时同时设置实例 --vl-col-start:auto、col-span=1、row-start=auto 并取消重叠位移。


<a id="layout.letter-in-envelope"></a>

## 信纸插入信封的叠层布局

风格标签：通用。

粒度：组件布局。已有collage是通用网格与实例位移，未提供信封底部遮挡带和随内容增高的安全区契约；本条将其明确为独立结构。

[信封折片](../shapes/notes-and-paper.md#shape.envelope-flaps)只负责形状；本条负责信纸在后、折片在前、封印跨界及内容避让。paper padding-bottom=折片深度+安全距，保证最后一行位于整个折片包围盒上方；长文案增长时信纸和外容器一起增高，前封片保持贴底。封印固定在折片交界，不随正文段落定位。

默认值以约540px组件宽度试排；envelope-depth建议120–200px，letter-safe建议32–56px；可覆盖，必须为正且适配组件宽度。窄组件先减左右内距，不压缩字形。信纸只让背景paint半透明，不对含文字article设置opacity。文字内容和所有前景装饰均需独立检查。

```css
.vl-letter-envelope { position:relative; isolation:isolate; width:100%; box-sizing:border-box; --vl-envelope-depth:180px; --vl-letter-safe:42px; }
.vl-letter-envelope__paper { position:relative; z-index:1; margin:0 var(--vl-paper-inset,8px); padding:var(--vl-paper-top,60px) var(--vl-paper-side,48px) calc(var(--vl-envelope-depth) + var(--vl-letter-safe)); box-sizing:border-box; border-radius:var(--vl-paper-radius,44px) var(--vl-paper-radius,44px) 0 0; background:var(--vl-paper-paint,#fffdf1); }
.vl-letter-envelope__content { display:flex; flex-direction:column; gap:var(--vl-letter-gap,38px); min-width:0; }
.vl-letter-envelope__front { position:absolute; inset:auto 0 0; height:var(--vl-envelope-depth); z-index:3; pointer-events:none; }
.vl-letter-envelope__seal { position:absolute; left:50%; bottom:calc(var(--vl-envelope-depth)*.52); transform:translate(-50%,50%); width:var(--vl-seal-size,72px); height:var(--vl-seal-size,72px); z-index:4; pointer-events:none; }
```

```html
<section class="vl-letter-envelope">
 <article class="vl-letter-envelope__paper"><div class="vl-letter-envelope__content"><h2>活动主题</h2><p>邀请正文</p><div>时间与地点</div></div></article>
 <div class="vl-letter-envelope__front"><!-- 放置shape.envelope-flaps的完整节点 --></div>
 <div class="vl-letter-envelope__seal"><!-- 可选shape.wax-seal；不在此重复维护封印材质 --></div>
</section>
```
