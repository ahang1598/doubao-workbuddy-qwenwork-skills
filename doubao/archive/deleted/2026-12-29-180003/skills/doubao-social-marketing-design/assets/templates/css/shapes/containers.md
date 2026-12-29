# 当前场景可用实现

<a id="shape.rounded"></a>

## 圆角容器：明确的几何覆盖

风格标签：通用。

先读取[文件夹基础结构](tabs-and-folders.md#shape.folder)，再使用根类 `.vl-folder vl-rounded vl-glass`（材质类可换）。不放 back 与 tab，内部保留 edge、surface、content。`--vl-border-width` 只在这个形状中生效。

```css
.vl-rounded .vl-folder__edge {
  clip-path: none;
  background: none;
  border-radius: var(--vl-radius);
  border: var(--vl-border-width) solid color-mix(in srgb, var(--vl-edge-color) calc(var(--vl-edge) * 100%), transparent);
}
.vl-rounded .vl-folder__surface {
  clip-path: none;
  mask-image: none;
  inset: calc(var(--vl-border-width) + .5px) var(--vl-border-width) calc(var(--vl-border-width) + 1px);
  border-radius: calc(var(--vl-radius) - var(--vl-border-width));
}
```
