---
name: unity-game-suite
description: "Unity 游戏开发技能包（策划到工程两阶段）。阶段一把点子收敛成完整策划案（定位/核心循环/机制/关卡数值/目标平台/美术风格/可行性）；阶段二据此搭 Unity 工程骨架、写核心系统 C# 代码、落美术资源、做性能与构建收口，交付可运行雏形。当用户提出游戏点子想要策划案、要写 GDD 或数值关卡、要定平台与美术风格、要新建 Unity 工程、要写或排查 C# 脚本、要导入美术资源、要判断能不能做出来、或要把开发方案落成文档时使用。"
description_zh: "Unity 游戏开发技能包：从点子出策划案，再落地工程、代码与美术，交付可运行雏形。"
description_en: "Unity game development skill pack: idea to design document, then project scaffold, C# code and art assets, delivering a runnable prototype."
version: 1.2.1
author: 银橙AI
---

# Unity 游戏开发技能包

> 两阶段一条链：**点子 → 策划案** → **策划案 → 可运行工程雏形**。
> 本包是**路由中心**：先按「二、适用场景」定位，再加载对应 reference，按那份文档的流程与硬约束执行。
> 每份 reference 结构一致：**要看什么 → 怎么做 → 硬约束 → 自检清单**。不要跳过自检清单。

## 一、定位与边界

**做什么**：把口语化的游戏点子推进到「能在 Unity 里跑起来的项目雏形」，交付物是策划案 + 工程骨架 + 核心系统代码 + 美术资源规格与占位资源 + 验证证据。

**不做什么**：

| 边界 | 说明 |
|---|---|
| 不代做商务与外包 | 不承诺排期、报价、对接美术外包与发行商 |
| 不替代产品决策 | 只给方案、证据与权衡，拍板权在用户 |
| 不做服务端架构 | 联网后端、账号体系、支付风控不在本包范围（客户端接入点可给） |
| 不生成侵权素材 | 不复制或换色规避受版权保护的角色与 IP，不模仿在世艺术家个人风格 |
| 不虚构技术事实 | Unity 版本、包版本、API 签名、商店政策不确定时先问或标注来源 |

## 二、适用场景（先定位，再加载）

### A. 阶段一：点子 → 策划方案

| 用户诉求 | 加载 |
|---|---|
| 只有一句点子，要一份能落地的完整策划案 | `references/design-idea-to-gdd.md` |
| 要设计核心循环、玩法节奏、系统清单 | `references/design-gameplay-loop.md` |
| 要写机制细节：状态机、判定、输入、反馈、边界 | `references/design-mechanics.md` |
| 要数值公式、成长曲线、经济与掉率、关卡难度 | `references/design-level-numeric.md` |
| 问「发到哪个平台、有什么硬要求」 | `references/design-platform-spec.md` |
| 要定美术风格、色彩板、资源清单 | `references/design-art-style.md` |
| 问「这套设计做得出来吗、要砍什么」 | `references/design-feasibility.md` |

### B. 阶段二：策划方案 → 可运行工程

| 用户诉求 | 加载 |
|---|---|
| 新建一个可打开、能跑的 Unity 工程骨架 | `references/unity-scaffold.md` |
| 要命令行建工程 / 构建 / 批量跑 Editor 脚本 | `references/unity-cli-batchmode.md` |
| 定目录结构、程序集划分、命名与数据驱动 | `references/unity-architecture.md` |
| 实现输入、状态机、对象池、存档、UI、音频 | `references/unity-core-systems.md` |
| 导入图片模型音频、配导入设置、做预制体 | `references/unity-art-pipeline.md` |
| 要生成占位美术资源、写图像生成提示词 | `references/unity-art-generation.md` |
| 掉帧、内存涨、包体超、要出包 | `references/unity-perf-and-build.md` |
| 报错、空场景、资源丢失、要跑工程自检 | `references/unity-verify-and-debug.md` |

### C. 交付与可追溯

| 用户诉求 | 加载 |
|---|---|
| 问「交付什么形态、放哪、怎么复核」 | `references/delivery-rules.md` |
| 阶段一收尾要冻结设计；或问「代码到底实现了策划案的哪几条」「需求改了怎么同步」 | `references/design-freeze-and-traceability.md` |

### D. 运行与门禁（流水线 / 提交钩子 / 噪音治理）

| 用户诉求 | 加载 |
|---|---|
| 检查报了一堆第三方插件或程序化产出目录的噪音，想让它长期可用 | `references/check-suppression-and-baseline.md` |
| 老工程一上来就红一片，想只卡新增问题 | `references/check-suppression-and-baseline.md` |
| 要接流水线或提交钩子、要定门禁强度 | 本文件第六节「接进流水线」 |

## 三、核心能力

| 阶段 | 能力 | 覆盖内容 |
|---|---|---|
| 一 | 策划案生成 | 结构化骨架、待确认清单、每章输入输出定义 |
| 一 | 玩法与机制设计 | 核心循环含每环节耗时与流失点、系统清单与详设五要素、边界情况 |
| 一 | 关卡与数值框架 | 成长曲线关键节点、公式含极值验算、经济三件套、掉率期望值、难度波形 |
| 一 | 平台与美术规格 | 分辨率、输入方式、包体与商店要求、风格锚点、色彩板、资源清单与优先级 |
| 一 | 可行性评估 | 三档结论（直接做 / 要裁剪 / 建议换形态）与砍需求优先级 |
| 二 | 工程搭建 | 无编辑器 GUI 建可运行骨架、目录与程序集规范、最小场景 |
| 二 | 核心系统实现 | 输入、状态机、对象池、存档、UI、音频、数据驱动的 C# 模块化交付 |
| 二 | 资源与收口 | 美术导入与规范、程序化占位资源、性能与构建检查、离线工程自检 |
| 交付 | 可追溯与门禁 | 设计冻结清单、需求编号体系、工程侧引用标记、覆盖率统计、未冻结不许开工 |

## 四、使用方法

1. **判阶段**：用户手上是「点子」还是「已有策划案」，决定从阶段一还是阶段二进入。
2. **先定位再加载**：按「二、适用场景」找到对应 reference，**只加载需要的那几份**，不要一次性吞下整个包。
3. **按流程执行**：每份 reference 的「怎么做」是步骤清单，照步走；「硬约束」违反即返工。
4. **过自检清单**：每份 reference 末尾的自检清单逐条过，没过完不交付。
5. **阶段设确认点（硬门禁）**：策划案未经用户确认不进入建工程阶段。确认后产出设计冻结清单并置为 frozen；规格文件打开 `requireFrozenDesign` 后，未冻结或缺清单都会被自检脚本拦下。
6. **交付后收口**：默认落成 Markdown 文件；按 `references/delivery-rules.md` 收口并询问是否要 PPT。

## 五、四条跨阶段铁律

1. **先定标准再产出**：风格锚点、数值红线、目录规范没定，不开始批量写代码或批量出图。
2. **先取证再下结论**：说「跑得通」「性能够」「能上架」必须附验证方式与实测结果。
3. **锁版本**：所有结论只在「特定 Unity 版本 + 特定平台」成立，换版本要重新验证。
4. **改完给对照**：任何改动都要能给出「改前 vs 改后」的差异与影响面。
5. **需求要可追溯**：策划案确认项有编号，工程侧用 `@trace 编号` 引用；覆盖率由脚本统计，不靠回忆。

## 六、附带脚本与模板

| 资产 | 用途 | 运行方式 |
|---|---|---|
| `scripts/check_unity_project.py` | 离线校验 Unity 工程：14 项检查，覆盖结构、资源引用、悬空 GUID、设计可追溯与真实编译 | 见下方命令 |
| `templates/project-spec.example.json` | 工程规格样例（必需目录、级别、白名单、门禁开关），规则全部下沉到这里 | 作为 `--spec` 输入 |
| `templates/design-freeze.example.json` | 设计冻结清单样例（阶段一交付物） | 复制到工程 `docs/design-freeze.json` |
| `templates/ci-unity-project-check.yml` | 流水线片段：先自检脚本本身，再跑工程自检并留档报告 | 放进流水线配置目录 |
| `templates/pre-commit-unity-check.sh` | 提交前钩子：只跑「提交即破坏」相关的检查项 | 放进本地钩子目录 |

### 检查项一览

| 检查项 | 检查什么 |
|---|---|
| `layout` | 必需目录与必需文件（建议目录仅告警） |
| `projectVersion` | 编辑器版本字段是否存在且格式合理 |
| `manifest` | 包依赖清单是否为合法 JSON 且有非空 dependencies |
| `metaPairing` | 资源与元数据的配对完整性、孤儿元数据 |
| `guidUnique` | 元数据 GUID 的格式与唯一性（重复会导致引用错乱） |
| `scenes` | 磁盘上的场景是否都写入了构建列表 |
| `buildSettings` | 构建列表是否引用了缺失的场景、是否有被禁用的场景 |
| `asmdef` | 程序集定义是否为合法 JSON 且含名称 |
| `csharp` | 编码合法性、字面量是否闭合、括号是否配平 |
| `danglingGuids` | 序列化资产是否引用了 Assets 中不存在的 GUID（悬空引用） |
| `absolutePaths` | 文本资产是否残留机器绝对路径 |
| `traceability` | 冻结清单的引用覆盖率、编号合法性、未确认条目、冻结门禁 |
| `compileLog` | 解析真实编译日志里的 error CS 与构建结果 |
| `dotnetBuild` | 存在解决方案且 dotnet 可用时做真实编译 |

```bash
# 校验一个 Unity 工程（人读输出）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir>

# 带规格文件与设计冻结清单（推荐：规则与门禁都生效）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> \
  --spec templates/project-spec.example.json \
  --freeze docs/design-freeze.json \
  --json report.json

# 只跑关心的几项 / 跳过某几项（CI 与提交钩子常用）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --only layout,metaPairing,danglingGuids
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --skip csharp

# 真实编译：解析已有编译日志，或在有解决方案时直接调用 dotnet
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --compile-log Logs/build.log
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --dotnet-build

# 收敛悬空引用噪音：导出未解析的 GUID 候选清单
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --emit-guid-allowlist guids.json

# 批量扫描一个目录下（默认深度 3）的所有 Unity 工程
python3 skills/unity-game-suite/scripts/check_unity_project.py --scan-root D:/Projects --json batch.json

# 噪音治理：按检查项 + 路径抑制（规则写在规格文件的 ignore 里，必须给理由）
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --spec spec.json --no-ignore

# 历史欠债治理：固化基线，之后只判新增问题
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --write-baseline unity-baseline.json
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --baseline unity-baseline.json --fail-on-warn

# 没有规格文件时，按现有工程结构生成一份
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --init-spec spec.json

# CI 场景：把警告也当作失败
python3 skills/unity-game-suite/scripts/check_unity_project.py <unity-project-dir> --fail-on-warn

# 列出全部检查项 / 看版本 / 跑脚本自检（10 组断言）
python3 skills/unity-game-suite/scripts/check_unity_project.py --list-checks
python3 skills/unity-game-suite/scripts/check_unity_project.py --version
python3 skills/unity-game-suite/scripts/check_unity_project.py --selftest
```

退出码：`0` 全部通过 / `1` 发现问题（加 `--fail-on-warn` 时警告也算）/ `2` 参数、规格文件或环境问题 / `3` 脚本内部错误或自检失败。

运行时约定：

- **读取失败不当成通过**：文件被其他进程（如 Unity 编辑器）占用而读不到时，单列一条警告并说明「这些文件本轮未被校验」；需要它直接失败就加 `--fail-on-warn`。
- **参数冲突显式拒绝**：`--baseline` / `--write-baseline` / `--init-spec` 不能与 `--scan-root` 同用，会直接返回退出码 2，不会静默忽略。
- **输出顺序稳定**：结论里的文件按路径排序，同一工程多次运行输出一致，可直接用于改前改后对照。

### 接进流水线

1. **只依赖 Python 3**：脚本零第三方依赖，不需要安装 Unity，可以直接跑在任意构建机上。
2. **先自检再校验**：流水线第一步跑 `--selftest`，确认检查器自身没坏，再让它去判定工程。
3. **报告留档**：始终带 `--json`，报告含每条结论的 `hint` 字段，可直接作为整改清单分发。
4. **门禁强度自选**：宽松用默认，严格加 `--fail-on-warn`；历史欠债多的工程先用 `--only` 收敛到关键项，再逐步放开。
5. **可追溯性门禁**：规格文件打开 `requireFrozenDesign` 后，未冻结的设计会让流水线直接失败，把「阶段一确认」变成硬约束。
6. **先治噪音再上量**：不可修的外部问题写进规格 `ignore`（必须给理由、粒度要窄），历史欠债用 `--baseline` 只判新增；两者都要求把「已抑制 / 已修复」的条数打进报告，不允许静默放过。

## 七、硬约束（红线）

- **不臆造 Unity 版本与包版本**：以用户已安装版本为准，读工程文件或直接问，不写凭记忆拼的版本号。
- **不手写场景与预制体 YAML**：用 Editor 脚本或运行时程序化构建，避免 GUID 与序列化格式踩坑。
- **不把未验证的代码标为完成**：没跑过编译或自检的模块一律标「待验证」。
- **不跳过元数据配对**：新增资源必须连同元数据文件一起产生或交由编辑器生成，只拷资源不拷元数据会丢引用。
- **不生成侵权素材**；不模仿在世艺术家个人风格。
- **不改已确认设计**：已确认的数值红线、风格锚点、命名规范，未经明确要求不得回退。
- **未冻结不开工**：设计冻结清单未置为 frozen，不得进入工程阶段；需求变更必须改清单并递增版本，禁止只改代码。
- **不注水覆盖率**：`@trace` 标记只能写在真正实现该条目的文件里，凑覆盖率比低覆盖率更危险。

## 八、自检清单

- [ ] 本阶段加载的 reference 是否与用户诉求匹配（不误加载）
- [ ] 该 reference 的「怎么做」步骤是否全部执行
- [ ] 「硬约束」是否逐条满足
- [ ] 该 reference 末尾的自检清单是否全部通过
- [ ] 数值/公式是否可复算并附极值验算
- [ ] 结论是否标注了适用的 Unity 版本与平台
- [ ] 是否产出了可复核的落盘产物，而非只留在对话里
- [ ] 不确定项是否显式列出并向用户提问
- [ ] 是否已过脚本自检（`--selftest` 通过后再用它判定工程）
- [ ] 工程是否至少跑过一遍结构自检，结论是否附 JSON 报告
- [ ] 冻结清单是否存在且为 frozen，工程引用覆盖率是否与人工核对一致
- [ ] 若有抑制规则：是否都写了理由、粒度是否够窄、是否定期用 `--no-ignore` 复核
- [ ] 若用了基线：是否只判新增、每轮修复后是否重跑更新、是否汇报了已修复条数


## 自检清单

- [ ] 首轮是否交了结论摘要、适用口径、依据与推导、待确认清单四样，而不是只有提问。
- [ ] 六段骨架 S1–S6 是否齐全，S1 每条结论是否带可执行动作。
- [ ] 待核实事项是否六字段齐全，无则写「无」。
- [ ] 拒答矩阵是否按本角色写、替代输出是否非空。
- [ ] 最终交付物末尾是否已加固定落款。

---

银橙AI出品，官网 https://yinchengai.cn/，反馈邮箱：yincheng@yinchengai.cn，微信公众号：银橙AI。
