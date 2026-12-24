# 几何账本与冻结来源库存 v1.1

## 总体

v1.1先冻结独立来源库存，再生成几何账本。账本用 `source_inventory_sha256` 绑定冻结库存，并用 `delivery_claim` 声明 `evidence_only` / `partial_redraw` / `full_redraw`。没有库存绑定的旧账本可以继续生成部分交付，但不能通过full-redraw gate。

`project_code`,`version`用于同层目录文件命名；`model_units`仅mm/m；`model_scale`必须1。`expected_pages`为需要盘点的全部页ID；`required_redraw_pages`为需真正重绘的子集（省略时默认全部）；`pages`每项含id、source_name、source_version、source_sha256、source_page实际物理页、plot_scale_denominator（未知null）。缺页不会默删，审核输出PARTIAL。

`points`是ID→[x,y]，坐标用精确十进制字符串或整数，禁止float/NaN/Infinity，绝对值不超过1e12，至多30有效位。模型是右手二维XY，Z=0；PDF→模型方向与原点由本次材料确定，不由脚本猜。

`layers`为名称→{color:ACI整数1..255,lineweight:DXF百分之一毫米标准值,linetype:CONTINUOUS/DASHED/CENTER}。ID/图层/图块名采用安全ASCII标识符，中文可保留在TEXT与来源描述。

## 实体

每条`entities`含id、type、layer、page、basis、source_location、feature_ids；written要求source_quote，derived要求derivation，unknown/calibrated要求图层以`_UNCERTAIN`结尾。下列字段坐标用point ID，不直接嵌套另一个坐标系统。

- LINE：start/end。
- LWPOLYLINE：points数组、closed布尔。
- TEXT：at、text（单行）、height，可选rotation角度。
- CIRCLE：at圆心、radius。
- ARC：at圆心、radius、start_angle/end_angle（度，0≤角度<360，沿模型XY逆时针，跨零度可表示；两角不能相同，整圆使用CIRCLE）。用于有来源的开启弧、圆角等，不把缺失曲线默补为常见构造。
- HATCH：points为单个闭合边界（无需重复首点），pattern为SOLID或ANSI31，spacing正数；当前无孔洞/复合边界；ANSI31固定45度单向线，其他样式不默映射。
- INSERT：at、block，缩放1旋转0。`blocks`是block名→上述非INSERT实体数组；禁止嵌套。定义使用模型单位局部坐标，插入点平移，不会自动从重复几何中识别图块。

DXF新写出由已有ezdxf生成AC1024原生关系；非ASCII文字保留可编辑TEXT，解析读回按Unicode转义规范化。font_file可指定实际可用字体引用，不认证目标CAD字形显示。没有IMAGE实体。不包含关联DIMENSION：保留尺寸线、界线、箭头和数字时按实际取点建立图形，不把单个数字视作尺寸体系。原有DXF不要经本子集重建；使用native_review只读登记所有记录和句柄关系。

## 来源feature、文字及跨页

`features`每项id/page/kind/source_location，kind可geometry/text/dimension/hatch/block/table/symbol。每项对应若干实体；text至少TEXT，dimension至少LINE+TEXT，hatch要求HATCH，block要求INSERT，否则MISSING。图元数量不证明来源清单完整，清单必须先从原图独立整理。

库存绑定时，feature集合及page/kind/source_location必须与冻结库存完全一致。每个顶层实体增加 `primary_feature_id`，且该值必须位于本实体的 `feature_ids` 中；覆盖信用只计primary feature。冻结库存为每个required feature登记 `expected_min_entities`，completion gate按该值加权，而不是只看feature是否挂到至少一个实体。

`annotations`每项id/page/source_location/original_text/value/basis/notes。保留文字原貌，不可把校准值标written。`cross_page_checks`每项id/left/right/status/reason/impact/recommended_action，left/right各含page/source_location/original_text，status为MATCH/CONFLICT/UNKNOWN。

CSV对可能作为表格公式执行的前缀增加单引号，未转义原文完整保存在geometry-audit.json；不要拿CSV安全转义说成原始图纸本来有该字符。

## 锚点/尺寸链/校准

anchors：id/page/start/end/unit/basis=written/source_quote/value/tolerance；unit必须同模型单位。可选measurement_axis=distance/x/y（默认distance）分别比较直距、横向或纵向投影；取点必须指向原实际对象，不按文字位置猜端点。程序保留差异，不能修改原value迎合几何。

pages可选paper_layout={paper_size_mm:[宽,高],view_center:[x,y]}，须有plot_scale_denominator；创建真实纸空间视口，模型仍1:1。省略时仍只保留比例元信息。视口尺寸与单位为毫米，当前布局仅用于毫米模型，其他单位先明确转换。

`dimension_chains`每条id/parts（十进制字符串数组，可含null）/total/tolerance/source_locations。追加`total_scope`与同序`part_scopes`：各含object_id、view_id、axis（x/y/aligned）、unit（mm/m）、start_station/end_station、confirmed；每个part另含source_location、measured_feature。station是同一原图测量方向的端点站位，不是文字位置；confirmed须来自实际原图取点复核。原链可能方向相反，脚本按区间归一后核连续、不重叠且覆盖total范围。

数值齐全但缺scope、混对象/视图/方向/单位、缺段或重叠，保持UNKNOWN及reason；算术sum/difference保留，但不是图纸冲突。仅关系已证实再给MATCH/CONFLICT；缺值保持sum/difference=null，不按零计算。该校验不代替对原图端点含义的人工核对。

calibrated仅当根`allow_calibrated_geometry:true`且实体calibration_id指向`calibrations`允许。每个校准对象含page/anchor_id/source_distance_pdf_points/written_length/unit；anchor须为同页书面来源，PDF距离正数，written_length及unit必须与锚点一致。记录只是可追溯核查，不把量取自动变成书面数据。实体仍属UNCERTAIN，禁止跨页借比例。

## 冻结来源库存与完成声明

`cad-source-inventory.v1.1`包含：

- `source_files`：原文件名、SHA256、实际页数。
- `expected_pages`与`required_redraw_pages`。
- `pages`：source page绑定、`source_density`、source zones、required feature IDs、expected kinds、`minimum_native_entities`。
- `features`：source location、zone、kind、inventory basis、count evidence、`expected_min_entities`、`required_for_full_redraw`。
- 至少两遍 `review_passes`，每遍覆盖全部required redraw pages并绑定evidence SHA。
- 固定full policy：weighted coverage=1，missing=0，uncertain=0，全部重绘页存在；任务运行时不可下调。

用 `coverage_gate.py freeze` 生成 `cad-source-inventory-frozen.v1.1` envelope。冻结SHA只覆盖inventory正文；任何冻结后字段变化都会使hash失效。发现漏盘时创建新库存版本并记录diff，不回写旧版本。

completion gate同时检查库存hash、来源页绑定、feature不可缩减、唯一primary信用、expected entity counts、逐页minimum native entities、缺页、书面锚点和尺寸链。`full_redraw`任一失败即阻断交付；`partial_redraw`允许落盘，但必须输出 `completion-gate.json`、冻结库存副本和PARTIAL声明。

## 读回与变化边界

native_review.py只读保留HEADER、TABLES、BLOCKS、ENTITIES、OBJECTS所有原始记录及句柄引用，比较版次时同时保留头变量和无句柄记录的增加删除。`review_summary`提取layouts/viewports/dimensions/application_records/xdata/block_references；`focused_changes`按唯一逻辑定位输出字段差异，多候选不强配。空间/打印/显示字段口径见 [spatial-checks.md](spatial-checks.md)，原值仍可追溯到record_index与完整pairs。assert_safe_removal(path,handles)在有跨对象引用时拒绝；没有登记引用不代表实体无用途，不执行删除。原文件禁止经子集writer覆盖，复杂厂商对象、关联标注及布局使用真实原生能力处理。

`write_dxf`实际写文件再用`read_dxf`逐组码检查必需段、AC1024版本、$INSUNITS、unique handles、图层与主图/图块原生对象；`verify_native`比对坐标、文字/高度/旋转、polyline闭合和计数、圆半径、填充图案及块引用。不是通用DXF修复器，不接受非本子集或假DWG。

`translate_selected(ledger,entity_ids,dx,dy,fixed_point_ids)`拒绝触碰固定点或会让未选对象移动的共享点；返回新账本与diff，原账本不变。`diff_ledgers`同时检查模型单位不漂移。其他几何变换未实现，不冒称任意拉伸或设计变更。

合成fixture见tests，仅用于验证算法。对用户源，输入页数、尺寸、图元、比例与布局均来自当次实际材料，不能拷贝fixture代替绘图。
