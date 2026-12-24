# 当前场景可用实现

<a id="layout.chapter-flow"></a>

## 连续流动原子

风格标签：通用。

| 参数 | 默认值 | 调整与作用 |
|---|---|---|
| `--vl-flow-gap` | `0px` | 连续照片设 0；独立章节可设 12–48px |
| `--vl-section-space` | `48px` | 非满幅章节上下留白 |
| `--vl-section-inset` | `7%` | 非满幅章节左右留白 |

```css
.vl-flow { display:grid; gap:var(--vl-flow-gap,0px); }
.vl-flow > section { min-width:0; }
.vl-flow__section { padding:var(--vl-section-space,48px) var(--vl-section-inset,7%); }
.vl-flow__bleed { padding:0; }
.vl-flow__bleed > img { display:block; width:100%; height:auto; }
```

```html
<main class="vl-flow"><section class="vl-flow__bleed">满幅主图</section><section class="vl-flow__section">文字与证据</section><section class="vl-flow__bleed">下一章主图</section></main>
```

照片章和内容章可按需重复；局部网格放在章节内部。相邻同色区使用同一颜色变量，可连续接底；切换深浅底时同时显式切换 ink。跨段浮动物体需要专门的叠层实现，本原子不包含破框动效。

实现值为视觉近似和可调起点，不是原设计源文件的精确数值。CSS 为生成阶段实现源；正式交付按现有协议展开为行内样式。


<a id="layout.subject-band-bridge"></a>

## 跨段主体与窄幅图带衔接

风格标签：通用。

粒度：上下两段与中间图带的布局。12列：上下正文列1–7、列8留空、主体列9–12跨三行。上/下段最小高300/180px，图带112px，列距12px，内距36px；正值按素材比例与文案调整。正文自然增长，不固定总高。图带z=1、前景z=2、正文z=3，列间避让不能只靠层级替代。独立素材模式：band照片+subject透明素材；完整场景模式：仅scene整幅无字场景，同时移除band和subject，背景不可按文字段拆分。场景图片cover需检查裁切，文字增长后重新适配素材或将增量移出场景，不拉伸主体。原子无默认渐变，文字不继承场景opacity/filter/mask。示例竖排文字仅验证槽位几何，不能充当已复刻木雕。

已核对 [章节流](#layout.chapter-flow) 不含跨段主体，[主场](hero-focus.md#layout.image-stage) 是单场域，[拼贴](overlap-and-collage.md#layout.collage) 未绑定三段与保护列。本实现无运行依赖。

```css
.sbx-bridge{box-sizing:border-box;position:relative;isolation:isolate;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));grid-template-rows:minmax(var(--sbx-top-min,300px),auto) var(--sbx-band-height,112px) minmax(var(--sbx-bottom-min,180px),auto);column-gap:12px;padding-inline:var(--sbx-inset,36px)}.sbx-top,.sbx-bottom{position:relative;z-index:3;grid-column:1/8;min-width:0;overflow-wrap:anywhere;align-self:center;padding-block:28px}.sbx-top{grid-row:1}.sbx-bottom{grid-row:3}.sbx-band{grid-column:1/-1;grid-row:2;min-width:0;min-height:0;margin-inline:calc(-1 * var(--sbx-inset,36px));z-index:1}.sbx-subject{grid-column:9/-1;grid-row:1/4;position:relative;z-index:2;min-width:0;min-height:0;align-self:stretch;pointer-events:none}.sbx-scene{grid-column:1/-1;grid-row:1/4;position:relative;z-index:0;min-width:0;min-height:0;margin-inline:calc(-1 * var(--sbx-inset,36px));pointer-events:none}.sbx-demo{width:600px;max-width:100%;margin:0 auto;color:#29251f;background:#f6f2e9;font-family:'PingFang SC',Arial,sans-serif}.sbx-demo h2{margin:0 0 14px;font:400 30px/1.4 'Songti SC',serif}.sbx-demo p{margin:0;font-size:15px;line-height:1.9}.sbx-demo-strip{height:100%;display:flex;align-items:center;padding-inline:36px;box-sizing:border-box;background:#ded5c6;color:#342d25;font-size:14px;letter-spacing:3px}.sbx-demo-axis{height:100%;display:flex;align-items:flex-end;justify-content:center;padding-bottom:54px;box-sizing:border-box}.sbx-demo-axis span{writing-mode:vertical-rl;font:400 26px/1.8 'Songti SC',serif;letter-spacing:5px}.sbx-subject>img{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;object-position:center bottom}.sbx-scene>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}.sbx-band>img{display:block;width:100%;height:100%;object-fit:cover}
```

```html
<article class="sbx-demo"><section class="sbx-bridge"><header class="sbx-top"><h2>循木纹而行</h2><p>先观察材料的走向，再寻找可以保留的轮廓。每一道转折，都从木头本来的形态出发。</p></header><div class="sbx-band"><div class="sbx-demo-strip">取材 · 修整 · 成形</div></div><aside class="sbx-subject"><div class="sbx-demo-axis"><span>在时间里成器</span></div></aside><section class="sbx-bottom"><h2>细处见手艺</h2><p>放慢落刀的速度，留意边缘与掌心相遇的地方。让坚实的材料，呈现轻盈的线条。</p></section></section></article>
```

示例字体和底色属于演示，不是布局必需；组合另绑定素材、配色、字形和局部渐变。已验证600/420px及四倍正文的几何关系；不代表参考图素材、质感或完整组合效果验证通过。正式输出按目标协议展开样式。
