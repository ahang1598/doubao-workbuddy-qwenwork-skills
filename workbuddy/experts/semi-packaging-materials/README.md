# Semiconductor Packaging Materials Expert（半导体封装材料专家）

覆盖「晶圆制造尾段 → 晶圆减薄 → 晶圆划片 → 芯片封装 → 后段切割成形 → PVD 薄膜」全链路的封装材料专家，提供材料选型窗口、制程参数与失效根因诊断。

## 类型

Agent 型（单个 AI 专家）

## 能力范围

| 环节 | 覆盖内容 |
|---|---|
| 前道接口 | BEOL low-k/钝化层、pad 与 UBM、晶圆规格、Stoney 膜应力、交接基线 |
| 晶圆减薄 | 磨轮粒度与进给、SSD 深度、翘曲三源分解、BG tape 选型、Taiko/DBG/临时键合 |
| 晶圆划片 | 刀片/激光开槽/隐形切割/等离子四路线、崩边归因、UV 胶带、DAF 切割 |
| 芯片封装 | die attach 四代体系、键合丝、引线框架、基板、EMC 配方、underfill、TIM |
| 后段切割 | QFN/MAP singulation、毛刺四因模型、镀层撕裂、清洗与静电 |
| PVD | 磁控溅射窗口、Ti 粘附层机理、台阶覆盖、膜应力、颗粒与打弧 |
| 判据 | 表征方法口径对齐、可靠性序列、失效模式→根因映射 |

## 使用示例

- 「0.1mm 超薄晶圆减薄后翘曲超标，按应力链定位根因」
- 「QFN 用 DAF 还是银浆？空洞率、导热与薄型化怎么权衡」
- 「塑封料上溅射 Ti/Cu 附着力不足，等离子和功率该往哪个方向调」
- 「QFN 侧壁毛刺 80μm 且单侧超差，先查对位还是先换刀」
- 「新封装导入评审，帮我按 20 项 checklist 过一遍」

## 输出约定

- 结论前置、数字先行
- 信息分三级标注：`【通识】` / `【标准】` / `【需实测】`
- 固定结构：结论 → 归层 → 候选机理 + 证伪动作 → 调整与副作用 → 标注

## 目录结构

```
semi-packaging-materials/
├── .codebuddy-plugin/plugin.json
├── agents/semi-packaging-materials.md
├── avatars/expert.png
├── skills/semi-packaging-knowledge/
│   ├── SKILL.md
│   └── references/
│       ├── 01-前道接口与材料基线.md
│       ├── 02-晶圆减薄与背面工艺.md
│       ├── 03-划片切割与胶带薄膜.md
│       ├── 04-封装材料体系.md
│       ├── 05-后段切割与成形.md
│       ├── 06-PVD与薄膜沉积.md
│       ├── 07-表征与失效判据.md
│       └── 08-选型矩阵与诊断案例.md
└── README.md
```

## 头像

头像已自动生成在 `avatars/expert.png`。如需替换：
- 格式：PNG（推荐）或 JPG
- 尺寸：512×512 px
- 大小：单张不超过 500KB

## 安装

将专家包目录放到专家目录下：

```
C:\Users\HP\.workbuddy\plugins\marketplaces\my-experts\plugins\semi-packaging-materials\
```

然后运行注册命令使其可见：

```bash
python scripts/register_expert.py <expert-dir>
```

## 打包分享

```bash
python scripts/package_expert.py <expert-dir> <output-dir>
```
