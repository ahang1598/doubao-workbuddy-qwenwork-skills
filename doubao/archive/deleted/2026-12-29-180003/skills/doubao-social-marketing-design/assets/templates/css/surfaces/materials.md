# 当前场景可用实现

<a id="material.glass"></a>

## 磨砂玻璃

风格标签：通用。

- 材质替换同时复制 root 材质变量、surface 表面声明及 texture/light 两个子层；保留目标形状的几何声明。
- 仅调 grain/alpha/blur 不会把一种纹理变成另一种材质。
- 毛玻璃与透明效果依赖背景；背后有图像或色块时再判断模糊强度。

共用层与下面的材质层一起使用；纹理以 asset:svg 引用本地资源，正式 HTML 按内嵌步骤展开。

```css
.vl-glass {
  --vl-shadow: 0;
  --vl-alpha: .24;
  --vl-blur: 18px;
  --vl-grain: .18;
  --vl-edge: .95;
  --vl-highlight: .40;
  --vl-texture-size: 176px;
  --vl-texture: url("asset:svg/frosted-grain.svg");
}
```


<a id="material.paper"></a>

## 纤维纸张

风格标签：通用。

- 材质替换同时复制 root 材质变量、surface 表面声明及 texture/light 两个子层；保留目标形状的几何声明。
- 仅调 grain/alpha/blur 不会把一种纹理变成另一种材质。
- 纸张颜色同时调整 tint 与 ink；使用 multiply 纹理与漫反射 light。

共用层与下面的材质层一起使用；纹理以 asset:svg 引用本地资源，正式 HTML 按内嵌步骤展开。

```css
.vl-paper {
  --vl-alpha: .97;
  --vl-blur: 0px;
  --vl-grain: .36;
  --vl-edge: .45;
  --vl-highlight: .16;
  --vl-shadow: 0;
  --vl-texture-size: 256px;
  --vl-texture-blend: multiply;
  --vl-texture: url("asset:svg/paper-fiber.svg");
}

.vl-paper .vl-folder__surface::after {
  background: radial-gradient(ellipse at var(--vl-light-x) var(--vl-light-y), color-mix(in srgb, var(--vl-light-color) 53.333333%, transparent), transparent 65%), linear-gradient(0deg, #92774b44, transparent 8%);
  box-shadow: inset 0 1px 1px #fff9, inset 0 -3px 3px #80674722;
}

.vl-paper .vl-folder__surface {
  background: color-mix(in srgb, var(--vl-tint) calc(var(--vl-alpha) * 100%), transparent);
}
```


<a id="decoration.edge"></a>

## 亮边

风格标签：通用。

参数 `--vl-edge` 与 `--vl-edge-color`；文件夹亮边背景在共用 `.vl-folder__edge` 规则中，轮廓来自 shapes。圆角亮边由 shapes 中的原生 border 实现。强度设为 0 可关闭，不改形状遮罩。


<a id="decoration.shadow"></a>

## 底部投影

风格标签：通用。

根伪元素 `.vl-folder::after` 的 box-shadow 位于共用代码。`--vl-shadow` 控制强度，x／y／blur／spread／color 控制环境投影；接触阴影和材质内阴影保持各自职责。默认强度为 0；启用须说明哪个实体向哪个承接面投影，不因选择纸张、胶囊或卡片形状而开启。


<a id="surfaces.base"></a>

## 共用表面、纹理叠层与光照实现

风格标签：通用（共用实现或组合规则，非独立风格预设）。

SVG 源码分别保存为 [塑料纹理](../../../svg/plastic-grain.svg)、[磨砂纹理](../../../svg/frosted-grain.svg)、[纸纤维](../../../svg/paper-fiber.svg)。下面只引用资源；常规调参不读取 SVG。交付时按 [内嵌步骤](../README.md#svg-assets) 处理。

```css
.vl-folder {
  --vl-texture-size-x: var(--vl-texture-size);
  --vl-texture-size-y: var(--vl-texture-size);
  --vl-texture-x: 0px;
  --vl-texture-y: 0px;
  --vl-light-angle: 112deg;
  --vl-light-width: 36%;
  --vl-light-softness: 0px;
  --vl-light-x: 20%;
  --vl-light-y: 10%;
  --vl-shadow-x: 0px;
  --vl-shadow-y: 2px;
  --vl-shadow-blur: 5px;
  --vl-shadow-spread: 0px;
  --vl-alpha: .72;
  --vl-blur: 8px;
  --vl-grain: .14;
  --vl-texture-size: 192px;
  --vl-texture-blend: soft-light;
  --vl-texture: url("asset:svg/plastic-grain.svg");
  --vl-edge: .88;
  --vl-shadow: 0;
  --vl-highlight: .5;
}

.vl-folder, .vl-folder *, .vl-folder *::before, .vl-folder *::after {
  box-sizing: border-box;
}

.vl-folder::after {
  box-shadow: var(--vl-shadow-x) var(--vl-shadow-y) var(--vl-shadow-blur) var(--vl-shadow-spread) color-mix(in srgb, var(--vl-shadow-color) calc(var(--vl-shadow) * 100%), transparent);
}

.vl-folder__edge {
  background: linear-gradient(155deg, color-mix(in srgb, var(--vl-edge-color) calc(var(--vl-edge) * 100%), transparent), color-mix(in srgb, var(--vl-edge-color) calc(var(--vl-edge) * 35%), transparent) 65%, hsl(var(--vl-hue) 95% 65% / var(--vl-edge)));
}

.vl-folder__surface {
  background: linear-gradient(150deg, color-mix(in srgb, var(--vl-tint) calc(var(--vl-alpha) * 100%), transparent), color-mix(in srgb, var(--vl-surface-end) calc(var(--vl-alpha) * 100%), transparent));
  backdrop-filter: blur(var(--vl-blur)) saturate(1.25);
  box-shadow: inset 0 -3px 0 hsl(var(--vl-hue) 90% 55% / .14);
}

.vl-folder__surface::before, .vl-folder__surface::after {
  content: "";
  position: absolute;
  inset: 0;
}

.vl-folder__surface::before {
  z-index: 1;
  opacity: var(--vl-grain);
  background-image: var(--vl-texture);
  background-size: var(--vl-texture-size-x) var(--vl-texture-size-y);
  background-position: var(--vl-texture-x) var(--vl-texture-y);
  background-repeat: repeat;
  mix-blend-mode: var(--vl-texture-blend);
}

.vl-folder__surface::after {
  opacity: var(--vl-highlight);
  filter: blur(var(--vl-light-softness));
  background: linear-gradient(var(--vl-light-angle), transparent 6%, color-mix(in srgb, var(--vl-light-color) 60%, transparent) calc(6% + var(--vl-light-width) * 13 / 36), color-mix(in srgb, var(--vl-light-color) 6.666667%, transparent) calc(6% + var(--vl-light-width) * 24 / 36), transparent calc(6% + var(--vl-light-width))),
    linear-gradient(160deg, #fffa, transparent 29%, transparent 70%, #fff6),
    linear-gradient(0deg, #fff7, transparent 7%);
  box-shadow: inset 0 2px 1px #fffc, inset 0 -5px 8px hsl(var(--vl-hue) 70% 32% / .18);
}
```

半透明塑料覆盖见[塑料材质](plastic-and-gel.md#material.plastic)，与本文件共用层一起使用。


<a id="surfaces.texture-field"></a>

## 独立背景的共用纹理层

风格标签：通用（共用实现或组合规则，非独立风格预设）。

用于没有文件夹或卡片骨架的页面／纸片背景。纸纤维与屏幕颗粒共用本层，只覆盖纹理资源；grain、texture-size、texture-blend 仍由本文件参数表定义。

```css
.vl-texture-field { position:relative; isolation:isolate; background:var(--vl-tint,transparent); color:var(--vl-ink,#302a20); }
.vl-texture-field__texture { position:absolute; inset:0; z-index:-1; pointer-events:none; border-radius:inherit; background-image:var(--vl-texture,none); background-size:var(--vl-texture-size-x,var(--vl-texture-size,256px)) var(--vl-texture-size-y,var(--vl-texture-size,256px)); background-position:var(--vl-texture-x,0px) var(--vl-texture-y,0px); opacity:var(--vl-grain,.12); mix-blend-mode:var(--vl-texture-blend,multiply); }
```

```html
<section class="vl-texture-field" style="--vl-texture:url('asset:svg/paper-fiber.svg');--vl-grain:.12"><span class="vl-texture-field__texture" aria-hidden="true"></span><h2>正文保持清晰</h2></section>
```

纹理与底色分开选择：本层未传 --vl-tint 时保持透明，纹理覆盖在已规划的下层表面；需要不透明纸面时显式传入表面色及配套文字色。纸纤维、颗粒与纸张名称都不自动指定米色。

纹理 span 和内容必须分层。CSS 光场同时使用时保留另一个光层节点，由 HTML 实现 指定两层顺序；照片自带纹理时不重复覆盖。资源交付仍经过 SVG 内嵌脚本。
