---
name: sdf-modeling
description: 在允许网格交付且精度满足用途时使用 SDF 与 marching cubes 生成同族台面四腿网格；或对 STL、3MF、OBJ 等生成预览、几何校验报告、模型 3MF 和交付包。需要精确配合、齿轮或参数化 STEP 时优先选择 CAD，不把此生成器当通用建模引擎。
---

# SDF、网格校验与文件交付

## 准备

插件根目录、独立工作目录及只读环境探测按 [creality-printing 的准备与只读探测](../creality-printing/SKILL.md) 执行。解析一次 `PLUGIN` 后，所有脚本与依赖清单都使用 `"$PLUGIN/..."` 绝对路径，产物写工作目录。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r "$PLUGIN/requirements.txt"
```

```powershell
python -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install -r "${env:PLUGIN}/requirements.txt"
```

两种 shell 任选其一。下文命令块以 Bash 书写，PowerShell 的逐条等价命令与语法对照见 `creality-printing` 技能文件（同目录上一级）的「Shell 命令对照（Bash / PowerShell）」小节。外部建模软件或切片器缺失时先按打印技能规则 I 判断任务影响。

依赖安装在隔离虚拟环境进行，`requirements.txt` 是版本范围的唯一来源。命令与应用探测按打印技能执行。

| 能力 | 依赖与缺失处理 |
|---|---|
| SDF、网格与静态渲染 | 依赖清单中的核心数值、网格与图像模块，缺少实际所需模块时先在隔离环境补齐；不能假设 WorkBuddy 已预装 |
| 单色及多对象模型 3MF | `stl_to_3mf.py`、`parts_to_3mf.py` 需要 `lxml`；缺失时停止这两条路径，不把未生成文件列入清单 |
| 彩色 3MF 写入 | 优先 `lib3mf`，缺失或写入失败时回落纯 Python，报告记录 backend；这条路径不依赖 `lxml`，但需要核心建模依赖 |
| 彩色 3MF 读取 | 优先 `lib3mf`，未安装时由内置纯 Python 解析标准逐三角形 base materials；复杂 components / transform 不保证兼容，无法解析时标明颜色未渲染 |
| 精确二维轮廓挤出 | 根据任务使用 `shapely`、`mapbox_earcut`；缺失时选择其他建模路径或说明降级 |
| 精确布尔与装配干涉 | `manifold3d`；缺失时相关检查必须标 `unverified`，不得将布尔失败解释为无干涉 |
| 装配间隙采样 | `trimesh` + `rtree`；缺失时最近表面距离标 `unverified`，采样结果是近似值 |
| 交互预览 | 模型数据内嵌，Three.js 走 CDN，需要网络与 WebGL；不可用时说明预览限制，不声称已生成未实际产出的静态图 |

这些脚本是**参考实现，不是不可改的模板**：参数、默认值和目录结构都可根据实际任务调整优化，改完能跑通、校验仍通过即可。同族构件优先改参数复用，不同拓扑另写场函数。

```bash
python "$PLUGIN/skills/sdf-modeling/scripts/sdf_plate_legs.py" --outdir out
python "$PLUGIN/skills/sdf-modeling/scripts/make_preview.py" out/plate_legs_riser.stl --spec out/plate_legs_riser.spec.json --dims
python "$PLUGIN/skills/sdf-modeling/scripts/stl_to_3mf.py" out/plate_legs_riser.stl
```

## 规则 A · 工具类别与降级条件

按最终交付要求选型。环境探测只证明模块或命令存在，不能证明其建模、导出、精度或切片能力；缺口处理见 [规则 I](../creality-printing/SKILL.md)。

| 类别 | 工具示例 | 使用条件与边界 |
|---|---|---|
| 精确实体 CAD | FreeCAD、CadQuery | 用于需要 B-rep 实体、STEP 或工程特征的任务；现场验证内核、相关特征及导出能力，仍需独立校验尺寸与配合 |
| 参数化 CSG | OpenSCAD | 可按参数生成机械外形，但不因存在 OpenSCAD 就承诺参数化 B-rep 或 STEP；按实际版本和导出链路核验 |
| 程序化网格建模 | Blender、sand3d | sand3d 基于 Blender `bpy`，可用参数描述轮廓、零件与装配；不据此承诺 B-rep 或 STEP。网格精度、布尔结果和单位需实测 |
| SDF 与网格生成 | 本包 SDF 示例、marching cubes、trimesh | 适合形状匹配且允许网格交付的任务；内置生成器仅覆盖台面与支腿同族，体素误差必须满足本次尺寸要求 |

没有所需实体 CAD 时，先判断用户是否接受网格交付、关键几何是否能实现、误差与验证是否满足用途，再决定使用程序化网格或 SDF。STEP 必需、精密配合或特定工程特征无法实现时，不自动降级为“等价完成”，不通过标记 `unverified` 绕过必需项。

SDF 示例采用二维圆角矩形、二次多项式 `smin` 和变截面支腿符号场。`smin` 会改变外轮廓及融合处表面，需控制内收、嵌入和融合范围，并执行规则 B；公式见 [sdf-cookbook.md](references/sdf-cookbook.md)。

## 建模

1. 按规则 A 选择满足必需交付项的工具。仅在形状适合且精度要求允许时修改 `sdf_plate_legs.py` 参数，其他拓扑另建实现。
2. 使用毫米，并按关键特征设置体素步长。降低步长会立方增加体素量，使用分层计算和 `--max-voxels` 控制预算。
3. 将名义尺寸、公差与最终网格实测值分开记录。`--tolerance` 默认 0.75 mm 是此演示生成器的外尺寸门槛，不适用于精密配合。
4. 保留 `spec.json` 中的完整参数，并交付生成源码及其本地依赖模块。修改后运行回归检查。
5. 需要公式、采样误差和融合限制时读取 [sdf-cookbook.md](references/sdf-cookbook.md)。
6. 拆件构件的榫接/锁止设计可查 [joint-design-notes.md](references/joint-design-notes.md) 作**经验备查**。该文档只是一例做法与踩坑记录，不是默认方案：仍须先列出多种可行方案（含代价与未验证项）交用户选择，用户拍板后再建模；其中过盈量需试配块校准、0.5 mm 级配合用精确布尔等只是该例的实现要点。
7. 程序化网格建模备查接口 [sand3d-api-notes.md](references/sand3d-api-notes.md)：sand3d（基于 bpy 的构造式建模库）的 API 速查、与本包管线的衔接与"何时不用"。**经验备查**：非本包依赖；已可用且适合任务时可选用，需要新安装时按打印技能规则 I 处理。
8. 板类/等截面零件、简化落盘、镜像、布尔误报、多件单文件交付等实战踩坑见 [mesh-assembly-lessons.md](references/mesh-assembly-lessons.md)（**经验备查**）：轴对齐板件优先 shapely 轮廓精确挤出（`mapbox_earcut`）而非 MC；简化网格必须在 STL 落盘重载后验收；多零件单文件交付用多对象 3MF（`trimesh.Scene`），拼版 STL 无法单独选件。
9. **多零件任务的接口与装配**（跨模型通用的信息项与验证动作，非方法规定）：建模前按 [assembly-interface-guide.md](references/assembly-interface-guide.md) 第 1 节为每个配对关系建立接口契约（接口类型、配合尺寸与公差、定位基准、限位、防呆、连接方式、装配顺序），方案由用户确认，不预设；交付前使用 `assembly_validation.py` 按该文档第 5 节执行装配态几何检查（干涉、配合间隙采样、拔出方向相交体积曲线），与单件几何报告分开记录。缺少 `manifold3d` / `rtree` 时对应项目标 `unverified`，不能将后端缺失解释为通过。该工具不计算插入力、抗拔力、材料强度、疲劳或蠕变；这些项目仍需实物测试。

装配验证使用独立 manifest，零件路径相对 manifest 文件解析，所有尺寸按 mm：

```bash
python "$PLUGIN/skills/sdf-modeling/scripts/assembly_validation.py" \
    --manifest out/assembly.json --out out/assembly.validation.json
```

`assembly.validation.json` 记录零件 SHA-256、装配变换、各接口检查状态与未验证原因。只有所有请求的几何检查均完成且通过时总状态才为 `pass`；物理强度仍单独标记 `unverified`，不得将总报告描述为实物装配认证。

## 规则 B · SDF 直检清单

SDF 诊断直接检查设计场，比只看最终网格更早发现问题。交付前按此清单采样：

- 包围盒实际值 vs 设计值——抓 `smin` 撑大轮廓的问题。
- 上表面是否被融合顶出：对内部采样点求实体最高点，与解析上表面比偏差。
  求最高点**不能**从下往上二分——台面悬空在支腿上方时符号不单调。正确做法是"从上往下逐层扫描找首个实体层，再在该层内局部二分"。
- 各高度横截面连通体数（如 4 条腿 → 合并为 1 个台面）与最小截面等效直径。
- 轮廓为空、采样越界或非有限值必须报错，不从全空掩码的 argmax 得出尺寸。
- 用剖面图自检形状后再交付，避免靠想象判断。

## 验证门槛

几何门槛失败时先停止正式交付，最多先做两次有明确依据的修复；仍失败则只交付诊断与源码并标明失败，不冒充可打印成品。未执行的工程检查须明确列出，不能声称全部合格。

生成器输出 `.validation.json`，报告以 SHA-256 绑定实际导出文件，执行几何门槛失败时以非零退出码终止，不导出本次 STL/OBJ。每次任务使用新的输出目录，避免把旧文件误当成本次成功结果。

- `geometry_status=pass` 只表示已执行的基础几何门槛通过。
- `status=unverified` 表示壁厚、强度、支撑、自相交或目标切片器导入等仍未验证。
- `delivery_allowed=true` 允许作为明确标注未验证项的候选模型交付，不等于打印质量认证。
- `--no-check` 只跳过 SDF 诊断，始终保留网格门槛，并在报告中记录跳过。
- SDF 轮廓为空、采样越界、非有限值或顶部采样缺失必须报错，不把缺失值当作零偏差。
- 截面等效直径只是面积统计。最小壁厚没有专门测量就必须保持未验证。

对其他来源模型可单独运行几何检查。多零件按设计显式传入预期连通体数，不能为了过检查自行修改预期。

```bash
python "$PLUGIN/skills/sdf-modeling/scripts/mesh_validation.py" model.stl --out model.validation.json --expected-dims 100 60 20 --tolerance 0.5 --components 1
```

## 规则 C · 结构选型与支撑预警

**不要对模型类别下普适断言**（既不说"任意朝向必然需要支撑"，也不说"天然免支撑"）——支撑取决于局部悬垂角、跨度、朝向、层高和材料，必须在目标切片器确认。

但已知的高风险形态要在建模阶段就提醒。典型案例：**细支腿 + 大面积水平台面**。正放时台面下表面是大跨度朝下悬空面；倒放时若台面带凹腔，凹面朝下又变成穹顶悬空。两种朝向都可能要支撑。遇到这种形态应如实告知用户，并主动给出"平顶免支撑"等替代方案供选择，而不是等切片失败。

## 规则 D · 每轮交互式预览

每轮交付都使用 `make_preview.py` 生成交互式预览供外观和尺寸确认；浏览器或 CDN 不可用时按依赖矩阵降级，不因此阻塞可独立完成的模型交付。`--dims` 默认展开尺寸标注。预览报告按原模型 X/Y/Z 顺序显示尺寸，Z-up 模型转换为显示坐标并落地。约 20 MB 以上模型先尝试经校验的简化，仍过大时可另实现分文件预览并说明依赖关系，不能声称内置脚本已有该功能。

## 预览与格式

使用 `make_preview.py` 加载 STL/3MF/OBJ/PLY；应用场景变换并展开实例。模型数据内嵌，但 Three.js 依赖 CDN，需要网络与 WebGL；没有网络时仍可交付模型与静态图。未经有效几何检查的输入不显示为已验证封闭体积。预览 HTML 将外部模型名称与元数据视为不可信输入，必须保留 `safe_json_for_html_script()` 的 raw-text 安全编码和 `render_template()` 的单次替换；不要改回直接把 `json.dumps()` 结果插入 `<script>` 或连续调用字符串 `.replace()`。

输入为 3MF 且确有 base materials 时，按每个（对象 × base material）分组渲染真实颜色，并在页头分别标注对象数、材质分组数与色数；优先用官方 `lib3mf` 解析，未安装时退回内置纯 Python 解析。没有 base materials 但存在多个场景实例时，使用对象区分色并明确标注"非真实材料颜色"；单对象或无法解析场景时退回单色，页头标明"颜色未渲染"。场景预览按节点应用世界变换，并展开同一几何体的重复实例。只支持逐三角形的 base material；ColorGroup 顶点渐变与贴图不在支持范围内。

使用 `stl_to_3mf.py` 导出模型 3MF。输入 STL 按毫米解释，居中 X/Y、底面移到 Z=0；输出不带切片参数、CFS 映射或 G-code，也不恢复 CAD 特征。元数据经 XML 编码，缩略图经关系引用，输出先解析并回读几何再发布，并产生 `.3mf.validation.json`。打包多个格式时可重复传入 `--validation`；任一模型缺少匹配的哈希报告都会阻止带验证交付。多色和复杂摆放需专门工具，不由该脚本承诺支持。

**多零件任务**：默认用 `parts_to_3mf.py` 把全部零件打成**单一多对象 3MF**（每个零件一个命名对象，切片器中可单独点选/移动/改份数），而不是每个零件一个 3MF，更不是拼版 STL（STL 无物体结构，切片器无法单独选件）。脚本先逐件几何校验、导出后回读复核对象名/包围盒/水密并输出带哈希的 `.3mf.validation.json`：

```bash
python "$PLUGIN/skills/sdf-modeling/scripts/parts_to_3mf.py" out/side.stl out/shelf.stl \
    --names side_outer,shelf --out out/plate_all_in_one.3mf
```

轴对齐板类零件（背板/侧板/托盘/隔板）优先用 shapely 轮廓 + `trimesh.creation.extrude_polygon`（需 `mapbox_earcut`）精确挤出，尺寸零偏差；marching cubes 只留给含曲面/斜面的零件。简化网格必须在 STL 落盘重载复核通过后才能采用（参考实现 `sdf_plate_legs.py` 已内置该验收）。踩坑细节见 [mesh-assembly-lessons.md](references/mesh-assembly-lessons.md)。

打包时附上实际生成的模型、预览、源码、参数与校验报告。打包器会递归收集所附 Python 源码导入的同目录模块，默认补充插件 requirements.txt，并生成 REPRODUCE.md；跨目录源码依赖需显式传入。对含失败检查的报告，打包脚本应阻止正式交付；省略报告不等于验证通过。

```bash
python "$PLUGIN/skills/sdf-modeling/scripts/package_delivery.py" --out delivery.zip --validation out/plate_legs_riser.validation.json out/plate_legs_riser.stl out/plate_legs_riser.obj out/plate_legs_riser_preview.html out/plate_legs_riser.spec.json "$PLUGIN/skills/sdf-modeling/scripts/sdf_plate_legs.py" "$PLUGIN/skills/sdf-modeling/scripts/sdf_check.py" "$PLUGIN/skills/sdf-modeling/scripts/mesh_validation.py" "$PLUGIN/skills/sdf-modeling/scripts/mesh_io.py" "$PLUGIN/requirements.txt"
```

## 规则 F · 用户验收、格式与基础交付

用户明确接受当前模型前，只提供候选文件与预览，不进入正式基础交付、上色或切片；需要修改则回到设计与建模。外部成品只要求上色的例外见规则 H。用户接受后按以下格式规则打包。


用户没有明确要求格式时，**不要默认只给 STL，也不要默认附加 3MF**——以二选一方式询问是否需要附带 3MF 工程文件。询问前先按本技能依赖矩阵做自检：`lxml` 不可用时明确告知单色或多对象模型 3MF 导出路径暂不可用，让用户选择"先安装依赖"或"本次只要 STL/OBJ/预览/报告"，不要先承诺再失败。

**多零件任务（用户打印需 ≥2 个实体或同件多份）必须首推 3MF，且最终 3MF 是"多对象合一"的单一文件**：每个零件作为命名对象（`零件名_序号`）打进一个 3MF，导入切片器后各元件可单独点选、移动、改份数；**不要交付"每个零件一个 3MF"**（用户要导入 N 次再手动摆位），也不要只给拼版 STL（STL 无物体结构，切片器里无法单独选件，需用户自己找"拆分"功能补救）。用 `parts_to_3mf.py` 生成并经 round-trip 校验；同件多份可传同一 STL 多次命名，或在交付说明中写明"切片器中复制/改份数"。STL（单零件打印用）与 OBJ/预览/校验报告照常附上。

| 用户选择 | 交付内容 |
|---|---|
| 需要 3MF（多零件时为**首推默认项**） | **单一多对象 `plate.3mf`（全部零件合一）** + 各零件 `.stl` + `.obj` + 预览 `.html` + `.png` + 源码 + 校验报告 |
| 不需要 3MF | 各零件 `.stl` + `.obj` + 预览 `.html` + `.png` + 源码 + 校验报告 |

必须区分**模型 3MF**（几何 + 元数据 + 缩略图，可再编辑）与 **`.gcode.3mf`**（切片器输出、含 G-code 的打印任务，只能由切片软件产出）。不得把模型 3MF 说成可直接打印文件。单零件或多色/指定摆放涉及关键选择时再追加询问。

## 规则 H · 基础交付后的可选上色

用户确认模型、规则 F 的基础交付包已给出后，才在进入打印技能规则 E 前询问是否上色。用户提前主动要求上色时记下需求，基础交付后直接落实，不再重复问是否需要；上色是增量交付，不替换或重做基础包。建模中不提前抛出配色问题。

本规则也适用于外部 STL / OBJ / PLY。用户导入的成品视为已接受；用户明确只要上色时，说明后可跳过基础交付，直接生成上色版首个交付物，无需 SDF 重建，几何验证仍须执行。

需要上色时，由用户指定常见颜色、英文名或 `#RRGGBB`，或由专家给出自动方案与理由供用户确认后导出，不默默套用。颜色是材料索引，最终颜色取决于实际料卷与切片器 CFS 映射。默认最多 4 色，超出时需核对实际 CFS 扩展与映射。

导出、回读与彩色预览完成后，将彩色 3MF、预览、配色和校验报告打成增量包，不重复询问交付格式。具体分区、命令和产物见下一节；依赖及降级行为只按本技能依赖矩阵维护。

## 上色脚本与产物

按规则 H 完成选择后执行。多连通体模型（如一块板 + 四个分离脚件同在一个 STL）会按连通体导出为**多个独立对象**（object + build item），在切片器中可单独选中、移动、旋转；材料索引逐三角形保留。适用于建模产物与外部导入的网格。单连通体的功能分区用 `--mode axis`（`--axis`+`--cuts` 沿任意轴分段）或 `--mode zones`（`--zones` 空间规则 JSON，格式见 `colorize_3mf.py` docstring），不再只有 Z 分带。

```bash
python "$PLUGIN/skills/sdf-modeling/scripts/colorize_3mf.py" out/plate_legs_riser.stl --colors "红,白" --out out/colored.3mf
python "$PLUGIN/skills/sdf-modeling/scripts/colorize_3mf.py" out/plate_legs_riser.stl --auto --out out/colored_auto.3mf
python "$PLUGIN/skills/sdf-modeling/scripts/make_preview.py" out/colored.3mf --out out/colored_preview.html
```

- `--colors` 接受红/绿/蓝/黑/白/黄/橙/紫/灰/粉、英文名或 `#RRGGBB`，逗号分隔；`--auto` 由专家按分区数从预设调色板取色。确认要求见规则 H；脚本在未给配色时会拒绝执行。
- 按轴、Z 分带和 zones 分色会先沿边界细分网格，再按面分配材料，避免跨边界的整片三角形被染成同一色；细分不封口、不拆成独立实体，并校验水密性、尺寸、表面积、体积和连通体数。边界仍由用户确认的轴或空间规则定义，不具备语义识别能力。
- 分区策略 `--mode auto|parts|bands`：多连通体按部件分色，单连通体按 Z 高度分段；`--regions` 控制段数。这是几何启发式，不是语义识别。
- `--max-colors` 可放宽颜色上限，实际料位确认要求见规则 H。
- 输出 `.3mf`（逐三角形 `pid`/`p1` 的 base materials）、`.palette.json`、`.validation.json`。后端选择及缺失处理见本技能依赖矩阵，报告标明 backend；最终输出发布前回读几何和材料索引。
- 交付前提醒用户：在 Creality Print 检查「颜色 → CFS 料位」映射，出现 `--` 要手动指定；不要把彩色 3MF 说成可直接打印的 G-code。
