# sand3d 建模备查接口（经验备查，非默认依赖）

> 来源：Sandflow-ai/sand3d 官方文档 `docs/api.md`（https://github.com/Sandflow-ai/sand3d/blob/main/docs/api.md）。
> PyPI 包名 `sand3d`。本文是速查笔记，**接口语义以官方文档为准**；发现不一致时以官方文档修正本文。

## 定位与边界

- **备查接口，不是本包依赖**：`requirements.txt` 不含 sand3d。适用于用户点名或其程序化网格建模能力适合当前任务的情况；需要新安装时，按 `creality-printing` 技能规则 I 处理。
- **它基于 Blender 的 `bpy`**：`pip install sand3d` 会带上 bpy wheel，体积大、对 Python 版本敏感；属于程序化网格建模工具，不将其归类为 B-rep 精确实体 CAD，也不据此承诺 STEP。官方列出的输出为 GLB、URDF、USD、IFC、OBJ、STL；本包只衔接其网格输出。安装失败或版本不匹配时按规则 I 判断是否存在满足本次要求的替代路径，不能默认 SDF 等价满足必需项。
- **坐标约定与本包一致**：默认毫米（其他单位需先 `units("m")`）；每个实体从 `z = 0` 起底、X/Y 居中——与包内 `mesh_io` / 校验的毫米、Z-up 假设吻合。
- **产物仍走本包门槛**：用 `export(root, "out/model.stl")` 导出 STL 后，必须经 `validate_mesh` → 预览 → 交付打包，未运行的代码不当作已验证几何；导出的 STL 是三角网格，不得再称"参数化 CAD"。
- 机械命名（makers）传入名字、返回实体；编辑类动词返回实体。边和面用 maker 的名字引用（`top bottom side rim seam start end cut`、工具名、`plate.top`）。

## 核心 API 速查

### 轮廓（profiles）

```python
rect(w, d, r=0, chamfer=0)          # 居中；圆角/切角
circle(d)  /  ellipse(w, d)         # 居中
slot(l, d)                          # 沿 X 的圆头槽
polygon(n, d)                       # 正 n 边形，角在 +X
poly(pts, fillet=0, chamfer=0)      # 折点轮廓（直线/弧/样条）
arc(center, r, start, end)          # 弧；end>start 逆时针
spline(pts, closed=False)           # 平滑曲线；closed=轮廓
superellipse(w, d, n=2, taper=0)    # 椭圆(n=2)→方(n=4)；taper 收窄 +Y 侧
station(z, w, d, ...)               # 放样截面（高度 z）
text(s, size, font=None)            # 居中轮廓文字
offset(p, t)  /  stroke(path, t)    # 轮廓放大 / 沿路径带宽
mirror(p, flip='x')                 # 轮廓加镜像
```

### 实体与路径（solids / paths）

```python
extrude(name, profile, h=None, taper=0, twist=0, both=False, on=None, until=None)
revolve(name, profile, angle=360)   # X 半径、Y 高度、绕 Z
sweep(name, profile, path)          /  loft(name, *sections)
box(name, w, d, h)                  # Z=0 起底，X/Y 居中
cylinder(name, d, h)  /  tube(name, d, d_in, h)  /  cone(name, d, h, d2=0)
sphere(name, d)  /  torus(name, d, d_wire)  /  dome(name, d, h)
wedge(name, w, d, h, top=0)         # 顶面收窄的盒
wire(name, path, d, fillet=0)  /  helix(d, pitch, h, left=False)
```

### 编辑（edits）

```python
cut(ob, *tools)  /  join(ob, *others)  /  intersect(ob, tool)
split(ob, frame, keep='above')  /  copy(ob)  /  delete(ob)
hole(ob, d, on=(0,0), depth=None, cbore=None, csk=None)   # 通孔/沉孔/锪孔
pocket(ob, profile, depth=None, on=None)
merge(*obs)      # 不做布尔
scale(ob, s)  /  fillet(ob, r, edges='all')  /  chamfer(ob, d, edges='all')
soften(ob, r, angle=30)             # 全体锐边倒圆
shell(ob, t, open=None)             # 抽壳；open 指定开口面
dent(ob, points, r, depth)
```

### 放置与阵列（frames / placement）

```python
Frame(origin, normal, up)           # .offset/.turn/.move/.point
ob.face(which)  /  ob.edge(which)   # 命名面/边的坐标系
bbox(ob, which)                     # "+X"面、"+X-Y"棱、"+X-Y+Z"角
local(ob, x, y, z, rx, ry, rz)      # 自身空间中的坐标系
at(ob, x, y, z, rx, ry, rz, on=None, anchor=None)   # 放置：只设置给定的值
transform(ob, ..., mirror=None)     # 作为父级整体移动（含镜像）
grid(nx, ny, px, py)  /  ring(n, r)  /  along(path, pitch)  /  snap(...)
```

要点：`at` 只改给定的值；传帧列表给 `on=` 即逐帧重复（`hole`/`pocket` 同理）；动词"消耗"的对象不再存在，`copy` 保留，始终使用 `at` 的返回值。面的坐标系 Z=法向；法向 ±Z 的面 X 取 +X，其余面 X = Z×法向。

### 零件、关节与装配

```python
gear(name, teeth, module, width, bore=0, angle=20)   # 渐开线直齿
knurl(name, d, h, pitch=None)  /  thread(name, d, length, pitch, left=False)
material(ob, kind, color=None, ...)  # oak/steel/brass/plastic/glass...
joint(name, child, on, kind='revolute', axis='normal', range=None, follows=None, ratio=1)
pose(ob, value, joint=None)          # 驱动机构；静止位为 0
seat(host, part)                     # 从 host 挖出 part 静止位占的体积
group(name, *children)  /  assembly(name, *children, **anchors)  /  attach(handle, name, *children)
```

关节要点：`joint` 不移动零件，只声明运动方式；`on` 在**父级**空间读取；正数值沿轴滑动或右手定则转动；`follows`+`ratio` 可串联关节（丝杆：转动+随动平移）；无关节零件随组移动。

### 导出

```python
export(root, path)   # .glb 当前位姿（关节存 extras）；.urdf 每动件一 link；
                     # .usda（含材质）；.ifc；.obj / .stl 当前位姿网格
empty_scene()  /  units(name=None)  /  fingerprint()
```

## 与本包流程的衔接

1. 建模：按上表写构造式脚本，参数集中为函数默认值（可仿照包内 `sdf_plate_legs.py` 的参数化风格）。
2. 导出：`export(root, "out/model.stl")` —— 毫米数值直接落进 STL。
3. 后续完全走本包管线：`make_preview.py` 预览 → `stl_to_3mf.py` / `colorize_3mf.py` 上色 → `package_delivery.py` 打包；几何证据以 `validate_mesh` 为准。
4. 装配类模型的关节/URDF 能力本包管线不消费（本包面向打印），导出 `.stl` 即可；不要把 URDF 交付物混进打印交付包。

## 何时不用

- 形状适合 SDF 场函数（台面+四腿同族）且无精确配合要求 → 直接走包内 SDF 生成器，省一次大依赖安装。
- sand3d 当前不可用且用户未选择安装 → 不执行依赖它的代码；若已可用，可按任务适配情况使用，无需重复申请安装选择。
- 只需对已有 STL/3MF 做校验、预览、上色、打包 → 本包脚本已覆盖，无需 sand3d。
