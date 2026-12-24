# 帧驱动实现约定与常见坑

## 一、基本约定

1. **一切动画由帧决定**：只用 `useCurrentFrame()` 取帧，用 `interpolate` / `spring` 算值；**禁止** `useFrame`（在 3D 场景中它会引入真实时钟，导致逐帧渲染不确定）。
2. **随机必须确定性**：任何随机要传种子，保证同一帧渲染多次结果一致。
   ```ts
   export const mulberry32 = (seed: number) => {
     let a = seed >>> 0;
     return () => {
       a |= 0; a = (a + 0x6d2b79f5) | 0;
       let t = Math.imul(a ^ (a >>> 15), 1 | a);
       t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
       return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
     };
   };
   ```
3. **文字全部走 HTML/CSS**，不进 3D：中文字体在离屏渲染时更稳定，无需下载字体。
4. **内联样式**：布局用 `style` 对象，不依赖 Tailwind。

## 二、3D 场景要求

- 3D 画布必须显式指定 `width` / `height`（不是 `style` 尺寸）
- 3D 场景内若使用 `Sequence`，必须加 `layout="none"`
- 相机与灯光放在场景级组件，避免每个场景重复创建
- 材质用 `meshStandardMaterial` 或 `MeshBasicMaterial`；透明度动画走 `transparent + depthWrite=false`

## 三、`interpolate` 的三个坑

1. **`inputRange` 必须严格递增**。若某档需要 `[0, 0, ...]`，`interpolate` 会报错，应按档位分支：
   ```ts
   const inputRange = fade === 0
     ? [0, duration - fadeOut, duration]
     : [0, fade, duration - fadeOut, duration];
   const outputRange = fade === 0 ? [1, 1, 0] : [0, 1, 1, 0];
   ```
2. **`extrapolateLeft/Right` 默认不夹紧**，越界值会飞出屏幕，动画必须显式 `clamp`。
3. **缓动**：`Easing.bezier(...)` 放在 `interpolate` 的 `easing` 参数，不要在外面手算。

## 四、场景编排

```tsx
<Sequence from={start} durationInFrames={d} name={id}>
  <SceneShell durationInFrames={d} fadeInFrames={kind === 'flash' ? 0 : 16}>
    {/* 场景内容 */}
  </SceneShell>
</Sequence>
```

- 每个场景的 `from` 由 `course.config.ts` 中的帧数前缀累加得出，避免手写错位
- 黑场淡变统一 16 帧；需要硬切时显式传 0

## 五、常见报错速查

| 报错/现象 | 原因 | 修法 |
|---|---|---|
| `inputRange` not strictly ascending | 出现了重复边界值 | 按档位分支构造范围 |
| 画面全白/全黑 | 首帧被黑场覆盖，或 `AbsoluteFill` 背景被遮挡 | 检查 `fadeInFrames` 与层级 |
| 中文显示为方块 | 未设置 CJK 字体栈 | 使用 `"Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif` |
| 字体拉取失败 | 用了在线字体 | 改用系统字体栈 |
| 两次渲染画面不同 | `Math.random` 或 `Date.now` | 换确定性种子与固定基准 |
| 3D 画面模糊 | 画布宽高与合成尺寸不一致 | `ThreeCanvas` 显式传 `width/height` |

## 六、类型与静态检查

```bash
npx tsc --noEmit && npx eslint src
```
零错误再进入渲染，避免把问题带进 900 帧的渲染里。
