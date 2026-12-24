# 当前场景可用实现

<a id="surface.crumpled-paper"></a>
## 揉皱纸折面

风格标签：通用。机制：纸张印刷；适用对象：card / background。

分片明暗＋折线＋细粒。强折痕为三角折面近似，不是照片级揉纸；强度建议 .25–.65。

```bash
python3 scripts/runtime/make-craft-texture.py crumpled-paper /任务目录/crumpled-paper.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="crumpled-paper.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="shape.fiber-edge"></a>
## 撕边外露纤维

风格标签：通用。机制：纸张印刷；适用对象：card。

不规则轮廓与短纤维线；透明外缘保留20px，文字安全区至少32px。不是旧撕边轮廓的重复登记，增加了外露纤维。

```bash
python3 scripts/runtime/make-craft-texture.py fiber-edge /任务目录/fiber-edge.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="fiber-edge.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="shape.paper-curl"></a>
## 纸张卷角

风格标签：通用。机制：纸张印刷；适用对象：card。

右下角向内翻起的纸背、原角留空和独立接触阴影；卷角边长为短边27%，内容避开该区。只支持单角二维近似。

```bash
python3 scripts/runtime/make-craft-texture.py paper-curl /任务目录/paper-curl.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="paper-curl.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="surface.crumpled-foil"></a>
## 粗糙金箔浮雕

风格标签：通用。机制：金属浮雕；适用对象：text / card / background。

多尺度噪声高度场＋定向光照；颜色建议 #b99a48，强度默认 .45，建议 .2–.5；起伏已降低，高光收敛。属于浮雕金箔近似，不是实拍金属反射。

```bash
python3 scripts/runtime/make-craft-texture.py crumpled-foil /任务目录/crumpled-foil.svg --width 600 --height 360 --color '#b99a48' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="crumpled-foil.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="shape.wax-seal"></a>
## 蜡封凸缘与压印

风格标签：通用。机制：金属浮雕；适用对象：card。

不规则圆缘、凹环与双层错位压印。示例用两字母印记；复杂玫瑰徽章需提供真实路径，不声称已复刻玫瑰。蜡封为局部装饰，不铺整页。

```bash
python3 scripts/runtime/make-craft-texture.py wax-seal /任务目录/wax-seal.svg --width 600 --height 360 --color '#b99a48' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="wax-seal.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="surface.graph-paper"></a>
## 方格纸印纹

风格标签：通用。机制：纸张印刷；适用对象：text / card / background。

两向等距细线，可调格距与颜色；step为最终SVG像素格距，缩放后检查线条。

```bash
python3 scripts/runtime/make-craft-texture.py graph-paper /任务目录/graph-paper.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="graph-paper.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="surface.ruled-paper"></a>
## 横线纸印纹

风格标签：通用。机制：纸张印刷；适用对象：text / card / background。

水平等距细线；文字行高与横线间距分别控制，不能自动认定基线已对齐。

```bash
python3 scripts/runtime/make-craft-texture.py ruled-paper /任务目录/ruled-paper.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="ruled-paper.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="surface.gingham"></a>
## 格纹布与经纬细纹

风格标签：通用。机制：织物编织；适用对象：text / card / background。

横竖半透明宽色带交叠成深格，叠加细经纬；格距建议24–64px，区别于仅有细线的woven-grid。真实布面皱褶仍需另加折面或素材。

```bash
python3 scripts/runtime/make-craft-texture.py gingham /任务目录/gingham.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="gingham.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="surface.chevron"></a>
## 锯齿印花

风格标签：通用。机制：纸张印刷；适用对象：text / card / background。

周期折线印花，线宽为周期25%；只生成印花，不自动添加布料厚度。

```bash
python3 scripts/runtime/make-craft-texture.py chevron /任务目录/chevron.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="chevron.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察纹理尺度、边缘裁切、文字安全区与缩图摩尔纹。不存在引用图片即自动完成材质的判定。


<a id="surface.applique"></a>
## 贴布缝线字

风格标签：通用。机制：织物编织；适用对象：text。

真实SVG文字轮廓描边＋虚线针脚＋粗糙外缘＋字形内侧微阴影（偏移0.8px、模糊0.55px、透明度0.22；600px画布）＋松线，非矩形缝线框。字符保持可编辑；粗绒、逐根毛线和精密刺绣为近似。

```bash
python3 scripts/runtime/make-craft-texture.py applique /任务目录/applique.svg --width 600 --height 360 --color '#87b2d0' --base '#f8f1df' --weight 700
```

HTML 绑定（文件在任务中复制／内嵌，路径按任务调整）：

```html
<img src="applique.svg" alt="" aria-hidden="true" style="display:block;width:100%;height:auto;pointer-events:none">
```

检查：在最终输出尺寸观察字腔是否堵塞、针脚是否沿字形、字体是否实际加载。不存在引用图片即自动完成材质的判定。


## 布艺拼贴字体组合

以下为参考图启发的可用搭配，非原字形鉴定。拉丁字选 **Arial 700**（预览实际使用；轮廓较规整），中文选 **Source Han Sans 900**，任务中先验证字体文件加载。需要参考中摇摆、膨胀的字形时须单独调整字形，不能声称换色后已复刻。描边8px、针脚2px／3px虚线在600px示例画布上定义，随SVG等比缩放；标题建议最终不小于36px。投影仅保留字形内部窄边，不向下外扩；针脚层位于内阴影上方。四组共用applique与gingham，不复制纹理实现。
