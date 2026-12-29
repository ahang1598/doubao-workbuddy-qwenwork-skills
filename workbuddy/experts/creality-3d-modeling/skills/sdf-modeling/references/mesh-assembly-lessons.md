# 网格化与多件装配 · 实战踩坑备查

> **定位**：经验备查，不是规程。结论来自 1.6.5 期间一次"手机平放收纳架"任务（4 个唯一零件、19 件插接装配 → 后迭代为 6 件搁置式）的实际调试，仅记录踩坑与解法；未实测项一律 `unverified`。

证据文件（该任务工作区 `3d-work/`）：生成源码 `sdf_phone_rack.py`（SDF+棱柱混合）、`sdf_phone_stack.py`（纯棱柱）、装配/干涉检查内嵌于会话脚本。

## 索引

| 遇到这个场景 | 结论 | 章节 |
|---|---|---|
| 轴对齐、等截面的板类零件 | 用 2D 轮廓精确挤出，别用 marching cubes | 1 |
| 简化网格 STL 落盘后破裂 | float32 量化 + merge + 重载复核 | 2 |
| 镜像零件体积为负 / 法线反 | trimesh 负缩放已自动修正绕序，别再 invert() | 3 |
| 布尔干涉检查报几十 mm³ 重叠 | 共面贴合 / 近平行面误报，用 closest_point 复核 | 4 |
| 用户要求"一个文件但能单独选件" | 多对象 3MF（trimesh.Scene），不是 STL 拼版 | 5 |
| 装配后零件位置不对 / 相互碰撞 | 零件级数值断言前置，别等全装配后盲查 | 6 |

## 1. 轴对齐等截面件：精确棱柱 >> marching cubes

背板、侧板、托盘、隔板这类**所有特征轴对齐**的板件，MC 的体素量化会带来 0.3~0.9 mm 尺寸偏差和陡斜边阶梯误差；而它们的本质是"2D 轮廓 + 沿第三轴拉伸"：

```python
from shapely.geometry import Polygon
from shapely.ops import unary_union
poly = unary_union([Polygon(外轮廓), Polygon(榫头)])          # 布尔合并
poly = poly.difference(unary_union([Polygon(h) for h in holes]))  # 开孔
mesh = trimesh.creation.extrude_polygon(poly, height=厚度)    # 需 mapbox_earcut
```

要点：
- `trimesh.creation.extrude_polygon` 依赖 `mapbox_earcut` 做三角剖分，缺了会报错，装上即可。
- 孔必须**逐个拉伸成 3D 盒体再布尔相减**（`trimesh.boolean.difference`，manifold3d 后端）；shapely 里不相交的多个 hole 传给 `Polygon(outer, holes)` 会因 MultiPolygon 失败。
- 拉伸后的轴置换/交换变换要逐一验证（`apply_transform` 后 `bounds` 对不上就说明矩阵写错）；变换后查 `volume` 符号确认绕序。
- 结果：面数 28~128、尺寸**零偏差**、天然水密。MC 只留给真正含曲面的零件。
- 装配干涉检查要求全部输入 `is_volume=True`，棱柱件天生满足。

## 2. 简化网格过不了 STL 落盘

`fast_simplification.simplify()` 输出含重复顶点，内存中水密，但 STL 以 float32 逐顶点写出后，内存 float64 与落盘 float32 的量化路径不一致，重载即出现微裂缝（`is_watertight=False`、连通体数暴涨）。可行流程：

```python
v2, f2 = fast_simplification.simplify(v32, f, target_count=N)
m2 = trimesh.Trimesh(vertices=np.asarray(v2, np.float32).astype(np.float64),
                     faces=f2, process=True)
m2.update_faces(m2.nondegenerate_faces()); m2.update_faces(m2.unique_faces())
m2.merge_vertices()
m2.export(path)          # 落盘值与内存值一致
# 必须 reload 复核水密/连通体，失败则保留原始网格
```

教训：**简化必须在"落盘重载"之后验收**，内存中通过不算数；对棱柱零件通常根本不需要简化（本来就没几片面）。

## 3. trimesh 镜像后不要 invert()

`mesh.apply_transform(np.diag([-1.0, 1, 1, 1]))` 后 trimesh **已自动修正法线绕序**（volume 仍为正）。再手动 `invert()` 会把它转回负体积、破坏 `is_volume`。镜像件正确流程：`copy → apply_transform(负缩放) → 断言 is_volume` 即可。

## 4. 共面贴合会让 manifold 布尔"误报"干涉

两零件存在设计贴合面（托盘底面坐在台阶上、分隔板底面搭在托盘上）时，`trimesh.boolean.intersection` 会报出几十 mm³ 的"重叠"，且体积不随真实间隙参数变化。判别方法：改用表面最近点采样复核——

```python
from trimesh.proximity import closest_point
cp, dist, _ = closest_point(零件A, 采样点B内缩0.05的点)
# 最小距离 ≈ 设计间隙 + 0.05 → 真实无干涉，布尔结果为误报
```

注意采样点要取**实际配合坐标**（曾因采样点 x 坐标写错测出假 0 间隙）。交付说明中如实记录："N 对为共面贴合误报，最近点实测 X mm"。

## 5. 多零件单文件交付：多对象 3MF，不是拼版 STL

**STL 只是一堆三角形，没有"物体"概念**——拼版 STL 导入切片器后是单个对象，用户无法单独点选元件（需要切片器的"拆分物体"功能补救）。正确做法是把每个零件作为命名对象导出多对象 3MF：

```python
sc = trimesh.Scene({'side_outer_1': m1, 'shelf_1': s1, ...})
sc.export('plate.3mf')    # 切片器导入后每个元件可单独点选/移动/改份数
```

实测（用户 Creality Print 确认）有效。命名用 `零件名_序号`；各零件仍按打印姿态摆放。此路径已固化为 `scripts/parts_to_3mf.py`（逐件校验 + round-trip 复核 + 哈希报告，见 SKILL.md），多零件任务直接用它；拼版 STL 可留作备用，交付说明里写明两条路径。

## 6. 装配位置 bug：零件级数值断言前置

本次连续踩了三个装配 bug（镜像件建成同侧、平移参数错位、孔位坐标系写错），全靠装配后布尔检查兜底，浪费多轮。正确顺序：**每写完一个 build 函数立刻打印 `bounds` 与设计预期对照**（镜像件查 x 区间、托盘查 z 层位、孔用截面环数验证），全部通过后再拼装配、跑布尔。

层间净空要做**双向校验**：本层零件顶 vs 上层零件底（本次初版分隔板 20mm 高撞上层托盘即此漏检）；配合间隙（榫-孔）用 closest_point 验证实测值与名义间隙一致。
