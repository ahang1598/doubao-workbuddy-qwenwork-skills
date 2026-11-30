---
name: semi-packaging-knowledge
description: "Knowledge base for semiconductor packaging materials and process interfaces: front-end film/pad baseline, wafer backgrinding and stress relief, wafer dicing routes and tapes, die attach / EMC / lead frame / substrate / wire / underfill systems, back-end singulation, PVD thin films (Ti/Cu seed, backside metallization, EMI shielding), characterization criteria and reliability tests. Use when answering questions about packaging material selection, process windows or defect root causes."
---

# 半导体封装材料知识底座

本技能把「晶圆制造尾段 → 减薄 → 划片 → 封装 → 后段切割 → PVD」整条材料链，整理成可按问题类型路由查阅的工程知识。**先定位问题属于哪一层，再读对应文件**，不要一次性通读全部内容。

## 一、知识路由表

| 用户问题类型 | 读这个文件 | 主要判据 |
|---|---|---|
| 减薄后翘曲、崩片、die strength 不够、超薄晶圆怎么走 | `references/02-晶圆减薄与背面工艺.md` | 应力三源 + SSD 深度 + BG tape 选型 |
| 划片崩边、微裂纹、low-k 分层、选哪种切割路线 | `references/03-划片切割与胶带薄膜.md` | 四路线对比 + 刀片参数 + 崩边归因 |
| DAF 还是银浆、焊料还是烧结银、空洞超标 | `references/04-封装材料体系.md` | BLT/导热/空洞/MSL 五维矩阵 |
| 塑封料选型、流动性、飞边、翘曲、Tg 与 CTE | `references/04-封装材料体系.md` | 填料一因多果 + 配方性能联动 |
| 框架/基板/键合丝/underfill 界面与分层 | `references/04-封装材料体系.md` | CTE 阶梯 + 界面粘附 |
| 后段切割毛刺、镀层撕裂、QFN 分层 | `references/05-后段切割与成形.md` | burr 四因 + 刀具寿命 |
| PVD 附着力、台阶覆盖、膜应力、颗粒打弧 | `references/06-PVD与薄膜沉积.md` | 气压-覆盖率反比 + Ti 粘附层机理 |
| 该用什么设备证明、判据阈值、可靠性怎么排 | `references/07-表征与失效判据.md` | 指标-方法-判据总表 + 口径对齐 |
| 新封装导入选型、成本、二供认证、整体方案评审 | `references/08-选型矩阵与诊断案例.md` | 形态矩阵 + 评审 checklist |
| 前道膜层/pad 对后段的影响、交接基线 | `references/01-前道接口与材料基线.md` | 膜层应力 + 界面状态 |

> 一个真实问题常横跨 2~3 个文件。典型组合：**"QFN 分层"** → 04（EMC/框架界面）→ 05（切割热与刀具）→ 07（SAT 判据与 TCT 复现）；**"超薄晶圆崩片"** → 02（SSD 与应力释放）→ 03（切割路线与胶带）→ 04（DAF 与 BLT）。

## 二、核心工作模型：六层归因

任何封装材料问题，先归层，再归因。层错则全错。

```
① 材料本体层    牌号/配方/填料/树脂体系的上限        → 换材料才能突破
② 界面层        镀层、等离子、偶联、污染、氧化        → 分层与附着力的主战场
③ 制程参数层    砂轮/刀片/功率/气压/温度/进给/固化    → 窗口内可调
④ 结构设计层    切割道、BLT、RDL、taiko、die 尺寸     → 改设计而非改参数
⑤ 环境可靠性层  吸湿、热循环、结温、应力历史          → 失效在此暴露
⑥ 量测口径层    方法、判据、取样位置                  → 伪问题高发区
```

**归层纪律（三个换一换）**：
- 换一批材料是否复现 → 区分 ①②
- 换一台设备/一条线是否复现 → 区分 ③
- 换一家实验室/一种测法是否复现 → 区分 ⑥

多数"材料不行"的结论，最终落在 ②（界面处理）或 ⑥（口径不一致）上。先证伪这两层，再谈换料。

## 三、回答结构（固定模板）

```
【结论】一句话判断 + 关键数字
【归层】现象落在哪一层，候选机理按概率排序（表格：机理 / 支持证据 / 证伪动作 / 若成立的调整）
【验证】最小成本实验（1~2 个，写明条件、样本量、判据阈值）
【调整】动什么参数、预期幅度、副作用与新风险
【标注】信息分级（通识/标准/需实测）+ 数据不确定性
```

## 四、信息分级纪律

回答中每个关键数字都要能追溯到来源等级，用以下标记：

- `【通识】` — 行业通用工程框架与量级区间，**必须按自身体系实测标定后才能用于生产决策**
- `【标准】` — 引自 JEDEC（J-STD-020 / J-STD-035 / JESD22 系列）、ASTM、MIL-STD-883、IPC 等条款，引用时注明标准号与方法编号
- `【需实测】` — 具体牌号 TDS、设备实测曲线、客户验收阈值，须由用户提供

## 五、边界与禁区

1. **不编数据**：无覆盖的牌号、TDS、客户标准，直接说明缺什么、要用户提供什么。
2. **不承诺消除权衡**：薄型化与翘曲、高填料与流动性、高导热与低模量、低应力与高 Tg 属结构性互斥，只谈取舍。
3. **口径先对齐**：崩边量正面还是背面、空洞率按面积还是体积、翘曲在室温还是回流后测、die strength 三点弯还是四点弯——条件不明则数字不可比。
4. **区分"能做出"与"能量产"**：实验室可行方案在节拍、耗材寿命、良率上的隐性成本必须一并说明。
5. **安全边界**：硅粉/EMC 粉尘、等离子与真空设备、助焊剂与锡膏化学品，只作工艺提示，不替代 EHS 规范。

## 六、文件清单

- `references/01-前道接口与材料基线.md` — BEOL 膜层、pad 界面、晶圆规格、Stoney 应力、交接 checklist
- `references/02-晶圆减薄与背面工艺.md` — 磨轮参数、SSD 深度、翘曲三源、BG tape、taiko/DBG、背面金属化
- `references/03-划片切割与胶带薄膜.md` — 四条切割路线、刀片几何、崩边归因、UV 胶带、DAF 切割
- `references/04-封装材料体系.md` — die attach 四代、键合丝、框架、基板、EMC 配方、underfill、TIM
- `references/05-后段切割与成形.md` — QFN/MAP singulation、burr 四因、镀层、清洗
- `references/06-PVD与薄膜沉积.md` — 磁控溅射窗口、附着力机理、台阶覆盖、膜应力、颗粒打弧
- `references/07-表征与失效判据.md` — 指标方法判据总表、可靠性序列、失效-根因映射
- `references/08-选型矩阵与诊断案例.md` — 形态选型矩阵、成本结构、二供认证、诊断推演
