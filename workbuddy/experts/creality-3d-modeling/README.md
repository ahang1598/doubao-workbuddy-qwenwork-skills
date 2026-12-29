# 创想三维 3D 建模与打印专家

版本 1.7.4。根据文字、图片、尺寸或已有模型生成可切片网格，交付源码、预览和几何校验报告。内置生成器是“台面与四腿”构件族示例，其他拓扑需另写实现或使用合适的外部工具；本包不内置 B-rep CAD 内核或 STEP 导出器。建模前可先检索现成模型，内置机器可读的 3D 打印设计规则库，并支持交付后主动询问切片、选择 Creality Print 或 OrcaSlicer CLI 两条路径。

## 1.7.4 修订：预览法线斜纹

- 修复交互预览的**法线平均斜纹**：`make_preview.py` 的多零件（parts-data）路径把 STL 焊合顶点直接写进索引 BufferGeometry 并调用 `computeVertexNormals()`，90° 台阶与平面共享顶点后法线被平均，沿三角剖分斜对角线在平面上形成明暗条纹。新增 `split_sharp_edges()`，按 **32° 二面角阈值**复制硬边顶点（等同切片器 auto-smooth）：圆滑面继续共享顶点保持圆润，硬边各自独立保持锐利；三角面数量与位置完全不变，只增加顶点数。
- 分裂在 `main()` 中三条 parts 来源（彩色 3MF base materials、对象区分色 3MF、场景节点分件）**汇合后统一执行一次**，避免只修其中一条；校验用的几何仍从模型文件独立加载，`rebuild_from_parts()` 的降级路径靠 `process=True` 自动合并重复顶点，水密性与体积不受影响；单条零件分裂失败只记 note、不丢零件。
- 新增 `tests/test_crease_174.py`（8 项）与 `tests/test_lift_174.py`（4 项）：覆盖立方体硬边分裂、几何不变、球面不被过度分裂、空/单面输入、全部来源统一修复、重建路径仍水密、以及真实复杂塔身件（修复前 91% 顶点簇含硬边，修复后残留 0）。
- 该问题是**纯显示伪影**，不影响 STL/3MF 几何与切片结果；base64 单件路径走 STLLoader 的非索引几何，不受此问题影响。
- 本版全包回归 **95 项全过**（1.7.3 的 83 项 + 新增 12 项）；生产验收脚本改用动态版本号命名报告，1.7.4 报告为 [production-acceptance-1.7.4-final.json](tests/production-acceptance-1.7.4-final.json)，状态 `partial_runtime_validation`（宿主加载 `manual_required`，浏览器 WebGL 未运行，未虚报通过）。

## 1.7.3 安全加固与生产验收

- 修复交互预览 HTML 注入风险：`parts-data` JSON 在写入 HTML raw-text script 元素前转义 `<`、`>`、`&`、U+2028/U+2029；模板改为单次 token 替换，避免用户标题、说明或零件名称中的占位符文本被后续替换成 HTML。
- 新增 `test_security_173.py`，覆盖恶意 3MF 零件名、标题、说明、规格字段、`</script>` 终止符和模板占位符重入；可用 Chromium 时还会执行浏览器级注入检查。
- 新增 `tests/production_acceptance.py`，分别检查专家包静态结构、浏览器 WebGL/预览渲染、切片器 CLI 真实切片和 manifold3d/rtree 几何后端。缺少宿主、浏览器、切片器或后端时返回 `manual_required` / `unavailable` / `blocked`，不将缺失项记为通过。
- WorkBuddy 宿主加载必须在 WorkBuddy 中导入并实际调用 Skill 验收；脚本只能验证 ZIP 内元数据、Agent/Skill 路径和头像，不能从包外替代宿主验收。
- 切片器测试默认只探测可执行文件；真实 G-code 冒烟测试需显式传入当前版本的 CLI 参数及完整配置档案，使用临时立方体和临时输出目录，不上传、不连接打印机、不启动打印。
- 装配后端冒烟测试使用解析可知的几何：10 mm 立方体相交体积应为 500 mm³，分离立方体间隙为 1 mm，拔出曲线最终相交体积应归零。该测试不验证材料强度或真实打印公差。

本次回归共 83 项，75 项通过、8 项因缺少 `lib3mf` 跳过，0 失败；HTML 注入专项测试全部通过。当前容器的生产验收为 `partial_runtime_validation`：专家包静态检查通过，但 WorkBuddy 宿主需人工验收，Chromium WebGL/CDN 被当前运行环境限制，未安装切片器 CLI、`manifold3d` 和 `rtree`。详见 [1.7.3 最终验证记录](tests/verification-1.7.3-final.json)。

### 1.7.3 前序功能修复与验证

- 新增 `assembly_validation.py`，支持按 manifest 加载零件、应用装配变换，执行干涉体积、双向最近表面采样与拔出方向几何曲线检查；缺少 `manifold3d` / `rtree` 时明确返回 `unverified`，不推断物理强度。
- 修复多对象 3MF 预览按场景节点展开实例并应用世界变换，保留重复引用同一几何体的多个实例；声明了非毫米单位时转换为毫米。
- 修正无 base materials 的多对象 3MF 预览标签，默认调色板明确标为“对象区分色”，不再误称真实材料颜色；真实材料分组与色数分开统计。
- 修复模型下载响应识别，要求 2xx 状态并按 HTML/JSON 错误特征、ZIP 结构/CRC 和支持的模型格式内容识别，不再仅凭 `application/*` 响应头接受文件。
- 扩展环境探测模块清单与能力矩阵，覆盖 shapely、mapbox-earcut、manifold3d、networkx、Pillow、rtree 等；能力标记仅表示依赖存在，不代替实际运行验证。
- 新增 `test_regression_173.py`，覆盖以上功能修复。当前环境执行 74 项测试，66 项通过、8 项因缺少 `lib3mf` 跳过，0 失败；装配布尔/间隙后端在当前环境未安装，因此相关实际几何运算保持 `unverified`。

## 1.7.2 新增与修订

- 新增组件拆分的**接口契约与装配态验证**要求：多零件任务建模前为每个配对关系记录接口类型、配合尺寸与公差、定位基准、限位、防呆、连接方式和装配顺序，交付前执行装配态检查（干涉、配合间隙实测、抗拔性质），与单件几何报告分开。方案由用户确认，不预设；未执行项标 `unverified`。
- 上述要求只规定跨模型通用的信息项与验证动作，不规定具体建模方法；原第 6、8 条的案例经验（榫接锁止、网格装配踩坑）继续作为备查，不升格为强制步骤。
- 新增 [组件拆分与接口设计经验](skills/sdf-modeling/references/assembly-interface-guide.md)，集中整理拆件决策、接口契约模板、连接方式选型、配合起点、定位/限位/防呆、装配态验证与装配顺序，并说明与两份案例笔记的分工。
- `sdf-modeling` 建模清单新增第 9 条作为该要求的入口；其余规则与命令不变。

## 1.7.1 新增与修订

- 新增 `model-search` 技能：用户描述想做的模型后先询问「先搜现成还是直接设计」。嘉立创模型商城提供公开结构化检索，一次给出多条候选（名称、封面图、作者、许可、下载数、详情页）；其余站点只给人工入口，不谎称已检索。
- 合规取件：官方接口不直接返回文件时，脚本给出官方详情页链接，由用户在官方平台获取；专家只提供公开链接、不处理私有内容。若取得公开文件则留存来源 `.source.json` 并按规则 B 复核几何。接口逆向自前端，可能失效，详见 [候选站点说明](skills/model-search/references/sites.md)。
- 新增 `design-rules` 技能：760 条结构化设计规则，每条带稳定 id、数值、来源视频链接与质量标记（来源分级、aging、时间戳未核实、冲突规则）。
- 配套只读查询脚本 `query_rules.py`，支持 stats / topic / keyword / 数值区间 / 单位 / id / 冲突对 / JSON 输出；默认排除过期与时间戳未核实条目，按需包含。
- 规则是候选经验起点，不覆盖用户约束、几何实测或打印验证；不把数据集数值写成已验证结论。详见 [设计规则库](skills/design-rules/SKILL.md) 与 [数据血缘](skills/design-rules/references/data-provenance.md)。
- 技能文档补齐 Bash / PowerShell 对照：变量、虚拟环境激活、顺序执行与建模/校验/交付命令；Creality Print GUI 启动命令覆盖三平台。
- 模型交付或上色完成后**主动询问**是否切片或打开 Creality Print；用户要切片时二选一切片路径（A. Creality Print GUI / B. OrcaSlicer CLI），选 B 由专家实际执行 CLI 切片，预设、机型与 CFS 映射约束不变。
- 规则 I 明确安装边界：禁止的是**未经用户明确同意的擅自安装**；用户明确同意后可代装外部软件（仅官方来源、执行前说明、装完复检，拒绝则保持待办）。OrcaSlicer 官方来源为 `https://www.orcaslicer.com/`。
- `pip`、`npm` 等包管理器安装的必备依赖**不属于**上述"外部软件"：可在隔离虚拟环境或项目本地按需安装，不逐次走代装询问；仍说明用途、不改动系统级环境。

## 1.6.6 修复

- 修复彩色 3MF 预览的平移、旋转、非均匀缩放与镜像变换；lib3mf 路径支持按正确顺序组合嵌套组件变换。
- 按轴、Z 分带和 zones 分色先沿边界切分三角形，再分配材料；共享交点保持水密，并核对尺寸、表面积、体积与连通体数。
- 新增 16 项针对性回归，覆盖两条读取路径、重复实例、嵌套变换、颜色越界、规则优先级与纯 Python 导出。

## 1.6.6 历史修复

- 修复多对象 3MF 校验报告与打包协议、名称冲突及缩放后校验。
- 源码交付自动收集同目录模块与依赖清单，附重跑说明；彩色 3MF 在发布前回读几何与材料索引。
- 将 FreeCAD / CadQuery 的精确实体建模、OpenSCAD 的参数化 CSG、Blender / sand3d 的程序化网格建模分开，按实际版本与导出结果验证能力。
- 能力缺口按必需交付项判断。无法满足 STEP、配合精度或工程特征时明确受阻项，可独立完成的工作继续，不能将 SDF 降级当作等价完成。
- Agent 保留职责、边界与分流，操作规则及命令归各技能维护，WORKFLOW 只保留阶段和规则索引。

## 安装与入口

通过 WorkBuddy 的专家包安装流程启用。`plugin.json` 已声明四个技能；宿主实际加载仍需在 WorkBuddy 验证。

| 需要做什么 | 查看位置 |
|---|---|
| 理解职责、默认假设与任务分流 | [Agent](agents/creality-3d-modeling.md) |
| 查看阶段与分支 | [WORKFLOW](WORKFLOW.md) |
| 定位插件、只读探测、工具缺口与安装选择 | [creality-printing 的准备与规则 I](skills/creality-printing/SKILL.md) |
| 准备 Python 依赖、选择建模工具、执行模型与交付命令 | [sdf-modeling](skills/sdf-modeling/SKILL.md) |
| 查看 sand3d 的程序化网格 API 与边界 | [sand3d 备查](skills/sdf-modeling/references/sand3d-api-notes.md) |
| 组件拆分、接口契约与装配态验证 | [接口设计经验](skills/sdf-modeling/references/assembly-interface-guide.md) |
| 装配方案与网格处理经验（案例备查） | [接头备查](skills/sdf-modeling/references/joint-design-notes.md)、[网格备查](skills/sdf-modeling/references/mesh-assembly-lessons.md) |
| 切片、局域网与设备操作 | [creality-printing 的规则 E、G](skills/creality-printing/SKILL.md) |
| 设计参数经验起点、带来源规则查询 | [design-rules](skills/design-rules/SKILL.md) |
| 建模前先搜现成模型、候选呈现与合规取件 | [model-search](skills/model-search/SKILL.md) |
| 候选站点、接口边界与许可 | [model-search 站点说明](skills/model-search/references/sites.md) |
| 3D 打印生态工具/资源社区索引（备查，未验证） | [生态资源备查](skills/model-search/references/ecosystem-resources.md) |
| Python 依赖版本范围 | [requirements.txt](requirements.txt) |
| 生产环境自动/手动验收 | [production_acceptance.py](tests/production_acceptance.py)、[验收步骤](tests/PRODUCTION_ACCEPTANCE.md) |

命令、依赖和规则不在 README 重复维护。经验笔记只作备查，不替代方案选择、实际能力探测或最终产物校验。

## 验证与限制

前序 1.7.3 功能修复基线见 [verification.json](tests/verification.json) 和 [regression-1.7.3.log](tests/regression-1.7.3.log)。本轮安全加固与生产验收的整合结果见 [verification-1.7.3-final.json](tests/verification-1.7.3-final.json)，详细回归日志见 [regression-1.7.3-final.log](tests/regression-1.7.3-final.log)，生产环境验收报告见 [production-acceptance-1.7.3-final.json](tests/production-acceptance-1.7.3-final.json)，验收步骤见 [PRODUCTION_ACCEPTANCE.md](tests/PRODUCTION_ACCEPTANCE.md)。测试入口包括 `tests/test_regression_173.py`、`tests/test_security_173.py` 与 `tests/test_production_acceptance_173.py`。

1.7.3 生产验收结果以 [production-acceptance-1.7.3-final.json](tests/production-acceptance-1.7.3-final.json) 为准；1.7.4 见上节。本次构建环境不包含 WorkBuddy 宿主、可用 WebGL、切片器 CLI、`manifold3d` 和 `rtree`，因此这些目标环境项仍为 `manual_required` / `blocked` / `unavailable`，没有虚报通过。几何检查通过不代表可打印性或承载能力已经验证。局部壁厚、强度、装配公差、自相交和实际打印仍需专门验证。3MF 材质管线仅支持逐三角形 base materials，ColorGroup 渐变和贴图不在支持范围。

## 官方参考

- [sand3d](https://github.com/Sandflow-ai/sand3d)
- [trimesh 场景](https://trimesh.org/trimesh.scene.scene.html)
- [3MF Core Specification](https://github.com/3MFConsortium/spec_core)
- [lib3mf](https://github.com/3MFConsortium/lib3mf)
- [Moonraker API](https://moonraker.readthedocs.io/en/latest/external_api/printer/)
