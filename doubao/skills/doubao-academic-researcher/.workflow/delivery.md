# 代码智能体的三阶段演进：从补全、修复到仓库级执行——评测对象如何反过来塑造方法

## 一、核心结论

**总体判断**：你问的是一条技术路线怎么一路走到"改整个仓库"。常见的讲法是"模型变强了，任务就变大了"，但文献呈现的更像交替推进：**生成能力先上移一格，验证对象随之上移一格，方法形态随之重写**。三次跃迁的扳机分别是仓库上下文（2019—2023）、测试 oracle（2012—2024）、执行环境接口（2024—2025）。到今天，这条线在"改一处缺陷"上已经可用，在"理解并维护一个陌生仓库"上仍不可靠，瓶颈不在生成，而在定位与验证。

1. **阶段边界由评测对象划定，不由模型代际划定。** HumanEval 与 MBPP 考的是函数体在隐藏测试上的通过率（Chen 等，2021；Austin 等，2021），Defects4J 考的是真实缺陷在开发者测试上的修复（Just 等，2014），SWE-bench 考的是给定 issue 与仓库、补丁能否通过 PR 里的测试（Jimenez 等，2023）。三次换尺子，每次都重排了方法的名次，也每次都逼出新的方法形态。

2. **补全阶段的分水岭是上下文，不是参数量。** 从 Pythia 的文件内若干行（Svyatkovskiy 等，2019），到 RepoCoder 的"检索—生成"迭代（Zhang 等，2023），再到 CrossCodeEval 把跨文件补全变成可测量对象（Ding 等，2023），提升主要来自"喂对了什么"，而不是"模型大了多少"。

3. **自动程序修复三十年只换了一件事：候选从哪里来；"谁说了算"一次没变。** GenProg 用搜索生成补丁、用测试做适应度（Le Goues 等，2012）；LLM 时代换成零样本生成与对话式修正（Xia & Zhang，2022；Xia 等，2023），过滤依然靠测试。LLM 改变的是候选分布，不是裁决权。

4. **仓库级阶段的胜负手是接口与结构，不是自主性。** SWE-agent 用 agent-computer interface 把 SWE-bench 从 1.96% 推到 12.5%（Yang 等，2024），AutoCodeRover 用 AST 结构加频谱定位做到 19%、单任务 0.43 美元（Zhang 等，2024），而结构最简的 Agentless 用固定三阶段做到 32.00%、0.70 美元（Xia 等，2024）。三者合起来说明：当前增益主要来自"看得见仓库结构 + 有验证"，而不是"让模型自由决定下一步"。

5. **训练侧的重心已从代码语料转到可执行环境。** Lingma SWE-GPT 用开发过程数据做监督微调（Ma 等，2024），R2E-Gym 用程序化生成的环境加混合验证器做训练（Jain 等，2025）。开源与闭源的差距，越来越多地体现在环境与验证器，而不是基座模型。

6. **证据侧出现系统性反证，分数与效用正在脱钩。** SWE-Bench+ 指出部分"已解决"来自泄漏的答案或弱测试（Aleithan 等，2024），SWE-Bench Illusion 用补全与扰动实验显示模型部分靠记忆（Liang 等，2025）；METR 的随机对照实验里，16 名资深开发者在平均维护五年的项目上使用 AI 工具，完成时间反而增加 19%（Becker 等，2025）。

7. **学科含义：每次跃迁都是软件工程把自己的 oracle 与抽象借给了机器学习。** 测试、AST、故障定位、代码评审规范——这些不是模型的产物，而是 SE 数十年的基础设施。因此接下来的瓶颈更可能在验证与工作流，而非生成本身。

## 二、研究范围与方法

检索通过学术文献接口完成，围绕五个视角分头展开：代码补全与 IDE 智能、仓库级上下文构造、自动程序修复、自主 agent 与 issue 解决、评测与真实效用。主要检索式包括 "code completion large language models software engineering"、"repository-level code completion iterative retrieval"、"automated program repair large language models"、"SWE-bench real-world GitHub issues"、"agent-computer interface for software engineering"、"program repair benchmark contamination" 等；关键论文逐条回到 arXiv 摘要页核对事实，避免转述失真。

纳入标准：SE 顶会顶刊（ICSE、FSE、ASE、ISSTA、TOSEM、TSE）与 ML 顶会（NeurIPS、ICLR、ICML、ACL、EMNLP）论文、领域奠基工作、高引预印本、官方评测报告。排除：产品博客、榜单式评测、无方法细节的二次报道。最终纳入 51 篇，含奠基工作 4 篇、方法论文 30 篇、基准与数据集 9 篇、实证与对照实验 6 篇、领域综述 2 篇。

| 证据类型 | 含义 | 在本综述中的定位 |
|---|---|---|
| 方法论文（顶会/顶刊） | 提出新方法并在公开基准上比较 | 支撑"方法范式如何变"的主证据 |
| 基准与数据集 | 定义任务与判定方式 | 支撑"评测对象如何变"的主证据，本身不含能力结论 |
| 实证与对照实验 | 真实开发者、真实项目的观测或随机对照 | 支撑"效用与分数是否一致"，样本小、外部效度有限 |
| 综述与奠基工作 | 领域共识与历史脉络 | 用于定坐标，不用于支撑具体数字 |

阅读深度：全部条目核对到标题、作者、发表处与摘要层；涉及的数字仅取自可核验摘要（Codex 的 28.8% 与 70.2%、SWE-bench 的 1.96%、SWE-agent 的 12.5%、AutoCodeRover 的 19% 与 0.43 美元、Agentless 的 32.00% 与 0.70 美元、Copilot 的 55.8%、METR 的 +19%）。未做全文精读的条目，正文只停在"做了什么、结论指向哪里"，不引消融结果。

## 三、文献多维地图

| 主题 | 支持文献数 | 代表文献 | 争议 / 反对 | 研究空白 / 后续价值 |
|---|---:|---|---|---|
| A. 代码补全与仓库上下文 | 17 篇 | Chen 等（2021）；Svyatkovskiy 等（2019）；Zhang 等（2023）；Ding 等（2023） | 检索增强与长上下文两条路线尚未在同等规模上对撞 | 跨语言、跨仓库的上下文构造缺少统一评测 |
| B. 自动程序修复 | 14 篇 | Le Goues 等（2012）；Just 等（2014）；Xia 等（2023）；Xia and Zhang（2024） | "通过测试"是否等于"正确修复"长期未解，过度编辑被反复报告 | 无失败测试的场景几乎没有方法 |
| C. 仓库级任务执行 | 15 篇 | Jimenez 等（2023）；Yang 等（2024）；Zhang 等（2024）；Xia 等（2024） | agent 自主性与固定管线之争未有定论，条件在模型能力与预算 | 需求级、多 PR、跨服务任务基本空白 |
| D. 评测、污染与真实效用 | 4 篇 | Aleithan 等（2024）；Liang 等（2025）；Becker 等（2025） | 加速与减速的证据直接冲突，但任务条件不同 | 抗污染评测方法与成本指标缺位 |

这张表显示：证据密集区在 A（上下文构造）与 C（仓库级执行），B 方法最成熟但增量最慢，D 最薄却最关键——它决定前三类的分数能不能被信任。

## 四、研究视角与本文结构

现有研究大致沿三条主线展开，另有一条横切的方法论线。

三条主线按**被自动化的决策单元**划分：代码补全自动化的是"下一段该写什么"，输出粒度为 token 到函数体；自动程序修复自动化的是"这处缺陷该怎么改"，输出粒度为补丁；仓库级任务执行自动化的是"这个 issue 该怎么解决"，输出粒度为跨文件的变更集。这个分类轴互斥——任何一项工作的输出粒度基本唯一——且覆盖了从编辑器到仓库的全部粒度。

第四条线是**评测**。它不属于任何单一粒度，却决定了前三条线每一次跃迁的时机：尺子先换，方法后变。因此单独成节，放在三阶段之后，作为对整条脉络的复盘。

下文按此展开：（一）补全阶段如何把"上下文"做成一等公民；（二）修复阶段如何把"生成"重新接回"验证"；（三）仓库级阶段如何把"接口、结构、流程"变成主要杠杆；（四）评测如何换了四次尺子，以及尺子本身为何开始被怀疑。

## 五、核心逻辑图

图以"生成能力上移一格、验证对象随之上移"为根：左侧是补全—上下文一线，右侧是修复—执行一线，两线在仓库级任务处汇合；底部的评测与污染诊断反向限定上层结论。

## 六、主题章节

### （一）代码补全：从"下一 token"到"下一处该改的地方"

*本节文献：Svyatkovskiy 等（2019）；Svyatkovskiy 等（2020）；Kim 等（2020）；Chen 等（2021）；Austin 等（2021）；Liu 等（2023a）；Zhang 等（2023）；Liu 等（2023b）；Ding 等（2023）；Lu 等（2022）；Liang 等（2024）；Peng 等（2023）；Cui 等（2024）；Vaithilingam 等（2022）；Nguyen and Nadi（2022）*

这一阶段确立了后面所有工作的基本形态：给一段上下文，返回一段代码。

神经补全的起点是"局部上下文加语言建模"。Pythia 把 GPT-2 放进 IDE，上下文就是当前文件前若干行，工程重点在延迟与排序（Svyatkovskiy 等，2019）；IntelliCode Compose 把多语言与语法信息一并纳入（Svyatkovskiy 等，2020）；Kim 等（2020）把 AST 路径作为输入，显示结构信息比原始 token 更有效。三者共同框定了方法空间：局部上下文、语言模型、候选重排。

Codex 的转折不在补全本身，而在评测。它把"函数签名加 docstring 到函数体"标准化为 HumanEval，用隐藏测试判 pass@k，28.8% 的 pass@1 与 100 次采样 70.2% 之间的落差，第一次把"生成多样性"变成可用的工程资源（Chen 等，2021）。MBPP 把同一范式平民化（Austin 等，2021）；EvalPlus 则反驳了"少量测试够用"的乐观，仅把测试集做变异扩充，多个模型的通过率就明显下降（Liu 等，2023a）。这一步被后两个阶段完整继承：**判据不足时，分数是虚的**。

真正的分水岭是仓库上下文。RepoCoder 用相似度检索从仓库里取相关片段，再以"检索—生成"迭代补全，RepoEval 上比文件内基线提升超过 10%（Zhang 等，2023）；ReACC 走检索增强路线（Lu 等，2022），RepoFuse 把"相似代码上下文"与"当前文件上下文"两路融合（Liang 等，2024）。评测侧同步跟上：RepoBench 把跨文件补全拆成检索、补全、流水线三段分别评（Liu 等，2023b），CrossCodeEval 用多语言真实仓库检验跨文件解析（Ding 等，2023）。与 Pythia 时代相比，关键自变量已从"模型多大"变成"检索什么、如何拼进上下文"。

工程侧的证据更冷静。Copilot 的受控实验报告 55.8% 的加速（Peng 等，2023），Cui 等（2024）的三次田野实验效应更温和；可用性研究发现开发者要花大量认知成本审查建议（Vaithilingam 等，2022），MSR 的实证也显示建议的实际正确率有限（Nguyen & Nadi，2022）。三类证据并不冲突，它们测的是不同任务：陌生小任务、日常任务、以及需要长期维护的代码。

| 代表工作 | 上下文来源 | 输出粒度 | 判定方式 | 主要局限 |
|---|---|---|---|---|
| Pythia | 文件内前缀 token | 行/片段 | 离线匹配指标 | 无跨文件信息 |
| IntelliCode Compose | 文件内加语法结构 | 行/片段 | 离线匹配指标 | 多语言支持不均 |
| Codex | 签名加 docstring | 函数体 | 隐藏测试 pass@k | 单函数、无仓库 |
| RepoCoder | 仓库检索片段（迭代） | 行/API/函数体 | RepoEval 精确与语义匹配 | 检索质量决定上限 |
| CrossCodeEval | 跨文件依赖 | 行级 | 真实仓库补全测试 | 只测补全，不测修复 |

上表的走向很清楚：上下文来源从文件内扩到仓库检索、再到跨文件依赖，是这一阶段的主轴；判定方式却仍停在文本相似或单函数测试，还没有"改完能否通过仓库测试"这一层。

> **小结**：补全阶段真正的遗产不是"补全"，而是两件工具——上下文构造与可执行评测；它们被后两个阶段全盘接管。

### （二）自动程序修复：候选换了三次，裁决权没换

*本节文献：Le Goues 等（2012）；Monperrus（2018）；Gazzola 等（2019）；Le Goues 等（2019）；Just 等（2014）；Huang 等（2023）；Jiang 等（2023）；Xia 等（2023）；Xia and Zhang（2022）；Xia and Zhang（2024）；Chen 等（2023）；Shinn 等（2023）；Olausson 等（2023）；Bouzenia 等（2024）*

自动程序修复比补全更早面对"如何判定对错"，也因此更早暴露出判据的稀缺。

GenProg 把修复形式化为搜索：在既有代码上做删除、替换、插入，用测试通过数作适应度（Le Goues 等，2012）。这套"生成—验证"结构被三篇综述反复确认（Monperrus，2018；Gazzola 等，2019；Le Goues 等，2019）；Defects4J 用真实 Java 缺陷与开发者测试，让不同方法第一次能在同一把尺子上比较（Just 等，2014）。值得注意的是，这套评测同时带来了一个长期副作用：**测试既是判据，也是唯一的目标**，于是"过拟合测试"从第一天就存在。

第一次换候选，是从变异与模板转向神经机器翻译。把修复当翻译，在常见缺陷模式上效果显著，但受限于词表与模板。Huang 等（2023）的综述把这一代归为"学习式修复"，并指出共同瓶颈是候选排序与过拟合；Jiang 等（2023）系统比较预训练代码模型的影响后给出的判断更克制——模型规模带来的提升有限，模板质量与故障定位更关键。这与补全阶段"上下文比参数重要"的结论同构。

第二次换候选，是 LLM 零样本。AlphaRepair 直接拿掩码语言模型做零样本修复，不做任务特定训练就超过当时最好的训练式方法，作者把这套主张概括为"少训练、多修复"（Xia & Zhang，2022）。Xia 等（2023）在 ICSE 的系统比较把账算得更细：LLM 的长处是生成多样补丁，短处是定位不准与"顺手重写"——补丁常能通过测试，但改动范围远超必要。这把瓶颈从"生成"推到"选择"。

第三次换的是交互。ChatRepair 把测试结果作为对话反馈，多轮修正（Xia & Zhang，2024）；Self-Debug 让模型用执行结果解释自己的代码再改（Chen 等，2023）；Reflexion 把失败经验语言化后跨尝试复用（Shinn 等，2023）；RepairAgent 把"读文件、跑测试、改代码"做成工具调用循环（Bouzenia 等，2024）。反面证据同样明确：Olausson 等（2023）的对照显示，在没有额外信息的情况下让模型"自我修复"，收益有限，部分设置下甚至退化。两组结果合起来给出一条边界：**反馈的价值取决于它是否带来模型原本不知道的信息**，重复采样不是反馈。

这一阶段的终点与下一阶段的起点重合。当缺陷以 issue 描述出现、失败测试要自己找，APR 赖以裁决的 oracle 就消失了；方法必须去仓库里"找信息"，而不只是"找候选"。这解释了为什么 2024 年后 APR 与 agent 两条线迅速合流。

| 代际 | 候选来源 | 验证信号 | 代表工作 | 主要失效模式 |
|---|---|---|---|---|
| 第一代 | 变异与搜索 | 测试适应度 | Le Goues 等（2012） | 补丁空间爆炸、过拟合测试 |
| 第二代 | 神经机器翻译 | 模板加测试过滤 | Jiang 等（2023）；Huang 等（2023） | 词表受限、模式单一 |
| 第三代 | LLM 零样本与少样本 | 测试过滤 | Xia and Zhang（2022）；Xia 等（2023） | 定位错、过度编辑 |
| 第三代半 | 对话与工具反馈 | 测试结果回灌 | Xia and Zhang（2024）；Chen 等（2023） | 反馈重复时无增益 |

四代方法的候选生成一路变便宜，验证信号却始终只有测试一种；真正的分界不在"用不用 LLM"，而在"反馈是否携带新信息"。

> **小结**：修复的方法史可以压成一句——换候选易，换判据难；LLM 让候选变得便宜，判据的稀缺性才暴露出来。

### （三）仓库级任务执行：接口、结构与流程

*本节文献：Jimenez 等（2023）；Yang 等（2024）；Wang 等（2024a）；Wang 等（2024b）；Zhang 等（2024）；Ouyang 等（2025）；Ma 等（2025）；Xia 等（2024）；Bairi 等（2023）；Chen 等（2024）；Tao 等（2024）；Ma 等（2024）；Jain 等（2025）；Rondon 等（2025）；Rahardja 等（2025）*

SWE-bench 把任务定义清楚了：给一个真实仓库与一条 issue，产出补丁，用 PR 中新增的测试判定；2,294 个任务覆盖 12 个 Python 仓库，当时最强的 Claude 2 只解决 1.96%（Jimenez 等，2023）。这个数字常被读成"模型不行"，更准确的读法是：**任务第一次同时要求跨文件理解、可执行验证与长上下文**，而旧范式一样都不具备。

第一批解法是"给它一个界面"。SWE-agent 提出 agent-computer interface，把浏览文件、搜索、编辑、执行做成受约束的动作，并对命令输出做精简与截断，pass@1 达到 12.5%（Yang 等，2024）。CodeAct 把动作空间统一成"可执行代码"，让工具调用本身就是 Python（Wang 等，2024b）；OpenHands 把它做成可复用的平台（Wang 等，2024a）。这里的因果很干净：模型没换，换的是"它能看见什么、能做什么、看到什么反馈"。同样的判断在补全阶段出现过一次——决定效果的是上下文与反馈的组织方式。

第二条线是"给它结构"。AutoCodeRover 明确站到 SE 一侧：以 AST 的类与方法为检索单元，必要时叠加基于测试的频谱故障定位，SWE-bench Lite 19%、单任务 0.43 美元（Zhang 等，2024）。RepoGraph 把仓库建成图，用图检索补全局上下文（Ouyang 等，2025）；LingmaAgent 用"仓库探索加依赖图"做定位，走的是工业界的同一条思路（Ma 等，2025）。与 SWE-agent 相比，这一线的假设是：**仓库不是文件集合，而是有结构的知识体**；把结构显式化，等于把 SE 的抽象借给模型。

第三条线是"给它流程"，并由此引发对自主性的直接反驳。Agentless 把任务拆成定位、修复、验证三段固定管线，不让模型自主决定下一步，SWE-bench Lite 32.00%、0.70 美元，超过同期所有开源 agent（Xia 等，2024）。CodePlan 用计划图约束跨文件编辑（Bairi 等，2023），CodeR 用任务图做分解（Chen 等，2024），MAGIS 用多角色协作（Tao 等，2024）。把三类放在一起看，结论不是"agent 没用"，而是**在既有基准上，流程的可控性与验证强度比自主决策更能解释分数差异**；多 agent 的收益也因此不稳定——分解带来的定位提示与协调带来的噪声往往同时增加。

训练侧随之转向环境。Lingma SWE-GPT 用开发过程中的提交、评审、修复轨迹做监督微调（Ma 等，2024）；R2E-Gym 反过来造环境：程序化生成可执行任务，配混合验证器，用于训练与评测（Jain 等，2025）。这一转向的含义是：**仓库级能力的稀缺资源不是代码文本，而是"能跑起来、能判定对错"的环境**。

代价与边界也在这条线上显形。Google 的内部评估在真实代码库上给出更保守的图景，并强调"能生成补丁"与"能被人接受"之间的差距（Rondon 等，2025）；Rahardja 等（2025）显示，让 agent 修 agent 框架自身的 issue，成功率明显低于基准上的表现。这两项与 SWE-bench 的高分并列时，指向同一个问题：基准任务与工程任务在"信息完整度"上不同——issue 描述往往比真实工单更完整，测试往往比真实项目更充分。

| 工作 | 定位方式 | 动作空间 | 验证方式 | 报告结果（口径不同，仅看量级） |
|---|---|---|---|---|
| SWE-agent | 模型自主浏览 | 受约束的浏览/编辑/执行 | 运行测试 | 12.5%（完整集） |
| AutoCodeRover | AST 方法级检索加频谱定位 | 结构化搜索加编辑 | 运行测试 | 19%（Lite），0.43 美元 |
| Agentless | 分层检索加嵌入排序 | 固定三阶段 | 复现加回归测试 | 32.00%（Lite），0.70 美元 |
| MAGIS | 多角色分工 | 多 agent 协作 | 运行测试 | 未报告统一口径 |
| LingmaAgent | 仓库探索加依赖图 | 图查询加编辑 | 运行测试 | 未报告统一口径 |

三类路线的差异集中在"定位怎么做的"，而不是"补丁怎么写的"；成本相差一个量级，说明定位阶段的搜索策略是主要开销来源。

> **小结**：仓库级的门槛不是"会不会用工具"，而是"在长上下文里定位到该改的那几行，并证明改对了"；接口与结构是当前最有效的两把杠杆，自主性还不是。

### （四）评测转向：换了四次尺子，第四次换的是考法

*本节文献：Chen 等（2021）；Austin 等（2021）；Liu 等（2023a）；Just 等（2014）；Jimenez 等（2023）；Aleithan 等（2024）；Liang 等（2025）；Xia 等（2024）；Peng 等（2023）；Cui 等（2024）；Becker 等（2025）；Ceka 等（2025）；Hou 等（2024）*

这一节复盘整条脉络的"尺子"，因为它是三次跃迁真正的扳机。

四次换尺子的轨迹是：文本匹配与编辑距离，测"像不像"；HumanEval 与 MBPP 的隐藏测试 pass@k，测"跑不跑得通"（Chen 等，2021；Austin 等，2021）；Defects4J 的开发者测试，测"修没修对"（Just 等，2014）；SWE-bench 的 PR 测试，测"在真实仓库里解没解决 issue"（Jimenez 等，2023）。每次换尺子都发生同一件事：**旧尺子上的高分迁移不过去**。EvalPlus 是这条规律最干净的证据——只把测试扩充，多个模型的通过率就显著下降（Liu 等，2023a）。

尺子本身开始被怀疑。SWE-Bench+ 复查后指出，部分"已解决"依赖 issue 里泄漏的答案、过短的参考补丁或过弱的测试（Aleithan 等，2024）；SWE-Bench Illusion 用函数补全与标识符扰动两组实验，显示模型对部分任务是在"回忆"而非"推理"（Liang 等，2025）；Agentless 团队在人工筛查中也剔除了相当比例的问题任务（Xia 等，2024）。这不是某一个基准的瑕疵，而是"公开仓库加公开 PR 加公开测试"这种构造方式的固有风险：**任务本身就在训练数据里**。Hou 等（2024）的系统综述把这些评测问题列为该领域的主要方法学缺口之一。

真实效用给出相反方向的证据。Copilot 的受控实验是 55.8% 加速（Peng 等，2023），Cui 等（2024）的田野实验效应更小但方向一致；METR 的随机对照实验则是 -19%——16 名资深开发者在平均维护五年的成熟项目上，允许使用 2025 年初的前沿工具后反而更慢（Becker 等，2025）。三者的条件差异很具体：任务新颖度、代码库熟悉度、以及审查成本是否被计入。因此更稳的结论是：**AI 对开发速度的影响是条件性的，任务越陌生、代码库越陌生，越可能为正；越成熟、标准越高，越可能为负**。

失败模式研究把评测从"解不解决"推向"怎么解决、错在哪"。对 agent 轨迹的追踪分析显示，失败主要集中在定位（改错文件或函数）、过度编辑（顺带重构）与验证不足（没跑够测试）三类（Ceka 等，2025）。这三类恰好是三个阶段各自的老问题在仓库尺度上的放大：补全的上下文不足、修复的定位与过度编辑、以及始终稀缺的验证。

| 基准 | 判定对象 | 主要优点 | 已知偏差 |
|---|---|---|---|
| HumanEval / MBPP | 单函数隐藏测试 | 便宜、可复现 | 测试过少、易被污染 |
| EvalPlus | 扩充后的单函数测试 | 暴露测试不足导致的虚高 | 仍限于单函数 |
| Defects4J | 真实缺陷加开发者测试 | 真实缺陷、可比性强 | 项目陈旧、测试即判据 |
| SWE-bench | issue 到 PR 测试 | 真实仓库、端到端 | 答案泄漏、测试过弱、任务筛选偏差 |
| METR RCT | 真实项目工时 | 外部效度最高 | 样本小、任务类型有限 |

判定对象从"文本相似"走到"真实工时"，每一步都提高了外部效度，也每一步都引入了新的偏差来源。

> **小结**：尺子换了四次，第四次换的不是任务而是考法——从静态公开测试集，转向动态、抗污染、贴近工作流的评测。

## 七、争议与开放问题

- **检索增强 vs 长上下文**：RepoCoder 一线用检索把仓库片段拉进 prompt（Zhang 等，2023），CrossCodeEval 说明跨文件依赖仍是主要错误源（Ding 等，2023）；另一派主张窗口足够大就不必检索。两者尚未在同一仓库规模上正面对撞，条件变量是仓库规模与依赖密度，目前证据不足以判断。
- **agent 自主性 vs 固定管线**：SWE-agent 与 OpenHands 强调接口与自主探索（Yang 等，2024；Wang 等，2024a），Agentless 用固定三阶段取得更高分与更低成本（Xia 等，2024）。条件差异在模型能力与验证器质量：强模型加强验证器时，自主性的边际收益下降；但在"没有明确失败测试"的任务上，探索仍不可替代，而现有基准恰恰不测这类任务。倾向性判断是：在 SWE-bench 这类信息完整的任务上，管线解释力更强。
- **分数 vs 效用**：SWE-bench 分数与工业评估（Rondon 等，2025）、与开发者工时实验（Becker 等，2025）并不同向，说明基准测到的能力与工程价值之间存在缺口。
- **"通过测试"是否等于"正确修复"**：这是修复领域的老争议，在仓库级被放大——过拟合 PR 测试、顺手重构、可维护性下降都难以被测试捕捉。
- **记忆 vs 推理**：Illusion 的结论与"能力持续提升"的叙事冲突（Liang 等，2025），一种解释是训练数据的时间边界问题，另一种是基准本身可被检索；两者需要不同实验来区分，目前尚未分离。

开放问题（均经检索确认尚无成熟工作）：

- 非 Python/Java 生态（C++、Rust、前端 monorepo）缺少仓库级基准。
- 需求级任务（feature、跨多个 PR 的变更）几乎没有任务定义与评测。
- 测试不可得场景（生产事故、无测试仓库）没有标准评测与验证器。
- 人机协作的介入时机与信任校准缺少受控研究。
- 成本、延迟、能耗未作为一等指标进入基准报告。
- 多语言 issue 与非英语代码库的覆盖不明；本次检索以英文文献为主，中文社区工作可能遗漏。

## 八、可研究的方向

1. **《无失败测试条件下的仓库级修复：任务构造与三重验证器》**
   缺口：所有主流基准都自带测试，而真实工单往往没有（对应第三节末尾与第七节开放问题）。方法思路：从活跃开源项目收集"只有 issue、修复 PR 未附测试"的案例，构造人工判定、静态检查（类型与接口约束）、回归测试三重验证器；用现有 agent 与 Agentless 式管线跑同一批任务，测量"从有测试到无测试"的性能落差，并判断落差主要来自定位还是验证。难点在验证器的召回与标注成本。

2. **《仓库级 agent 的定位误差分解：文件、函数、行三级归因与检索干预》**
   缺口：失败分析只给粗类别，缺少可干预的归因（对应第三节末尾与 Ceka 等（2025）的三类失败）。方法思路：在 SWE-bench 上对定位阶段做三级人工标注，比较 BM25、仓库图检索、频谱定位三种定位器的错误分布，再做定向干预（只换定位器、其余固定）观察分数变化；需固定补丁生成模型，避免把生成差异误记为定位差异。

3. **《抗污染的仓库级评测协议：时间切分加语义保持变异》**
   缺口：静态公开集可被记忆，现有污染诊断多为事后统计（对应第四节第二段）。方法思路：用训练截止之后的 PR 构造"新鲜集"，并对公开集做语义保持变异（重命名、重构、注释改写），以两者分数之差作为污染度量；需验证变异不改变任务可解性，并在多个模型家族上重复。

4. **《从 issue 到需求：多 PR 变更的自动化任务定义与基线》**
   缺口：现有工作集中在缺陷修复，需求级任务缺少定义（对应第七节开放问题）。方法思路：从 GitHub 的 feature PR 与 RFC 文档构造任务，定义"跨 PR 一致性"与"接口兼容性"两个指标；比较计划式方法（CodePlan 一线）与自由探索式 agent 在长程任务上的差异，重点是任务分解质量而非单点补丁正确率。

5. **《何种不确定性信号能让开发者正确接管代码 agent》**
   缺口：人机协作研究多停留在可用性观察，缺少接管决策的因果证据（对应 Vaithilingam 等（2022）与 METR 对审查成本的解释）。方法思路：在 IDE 中注入三类信号（定位置信度、测试失败模式、编辑范围），做小规模随机对照实验，测接管决策的正确率与总完成时间；需控制任务难度与开发者经验，并把审查时间计入总时长。

## 九、局限性

- 检索以英文文献为主，未接入 CNKI、万方等中文库，中文软件工程社区的相关工作可能遗漏；这也是第七节把"非英语生态覆盖"列为开放问题的原因之一。
- 阅读深度以摘要层为主：核心数字取自可核验摘要，未做全文精读的条目只用于判断方向，不引消融细节。
- 时间覆盖截至 2026 年底，但仓库级方向的关键工作集中在 2023—2025 年，2026 年新进展仅部分纳入。
- 报告中的基准分数均为论文报告值，不代表当前最优，也不构成排行榜声明。
- 范围只取"补全—修复—仓库级执行"这条主线，未覆盖测试生成、代码评审、需求工程等其他 AI4SE 分支。

## 十、完整文献综述参考稿

提示：以下内容是基于本次大方向调研生成的文献综述格式参考稿，用于示范如何组织已有研究、判断与引用；后续若要围绕具体细分题目写作，仍需根据该细分方向重新筛选、核验和补充文献，不应直接作为论文成品段落使用。

软件工程对大模型的接纳并非始于"让模型写整个系统"，而是始于"让模型接着写下一行"。Svyatkovskiy 等（2019）的 Pythia 把 GPT-2 放进 IDE，上下文只有当前文件的若干行；IntelliCode Compose 与 Kim 等（2020）随后引入语法与 AST 信息，说明结构化的局部上下文比单纯的 token 更有效。这一阶段的方法形态高度一致：局部上下文、语言建模、候选排序。真正的转折来自 Codex 把"函数签名到函数体"标准化为 HumanEval（Chen 等，2021），28.8% 的 pass@1 与 100 次采样 70.2% 之间的落差，第一次让"多样本加过滤"成为可用的工程手段；MBPP 把同一范式平民化（Austin 等，2021），而 EvalPlus 用变异扩充测试后通过率普遍下降（Liu 等，2023a），提前暴露了此后反复出现的问题：判据不足时，分数是虚的。

补全研究真正的分水岭不是模型规模，而是上下文的来源。RepoCoder 用相似度检索从仓库里取片段，再以"检索—生成"迭代的方式补全，在 RepoEval 上比文件内基线提升超过 10%（Zhang 等，2023）；ReACC 与 RepoFuse 分别从检索增强与双上下文融合两条路补齐同一块短板（Lu 等，2022；Liang 等，2024）。评测同步转向：RepoBench 把跨文件补全拆成检索、补全、流水线三段（Liu 等，2023b），CrossCodeEval 用多语言真实仓库检验跨文件解析能力（Ding 等，2023）。与 Pythia 时代相比，关键自变量已从"模型多大"变成"检索什么、如何拼进上下文"。工程侧的证据则更克制：Copilot 的受控实验报告 55.8% 的加速（Peng 等，2023），田野实验的效应更温和（Cui 等，2024），可用性与实证研究同时指出审查建议的认知成本（Vaithilingam 等，2022；Nguyen & Nadi，2022）。

自动程序修复提供了另一条线索，它比补全更早面对"如何判定对错"。GenProg 以搜索在补丁空间中寻找解，用测试通过数作适应度（Le Goues 等，2012），这一"生成—验证"结构被此后综述反复确认（Monperrus，2018；Gazzola 等，2019）；Defects4J 用真实 Java 缺陷与开发者测试把比较标准化（Just 等，2014）。此后十余年，变化的只是候选从哪里来：从变异与模板，到神经机器翻译（Jiang 等，2023；Huang 等，2023），再到 LLM 零样本生成——AlphaRepair 证明不做任务特定训练也能超过当时的训练式方法（Xia & Zhang，2022），Xia 等（2023）则指出 LLM 的长处是补丁多样性、短处是定位与改动范围。最近一次变化发生在交互层：ChatRepair 把测试结果回灌为对话反馈（Xia & Zhang，2024），Self-Debug 与 Reflexion 让模型依据执行结果修正或复用失败经验（Chen 等，2023；Shinn 等，2023）。但 Olausson 等（2023）的对照显示，缺乏新信息时"自我修复"收益有限，说明反馈的价值取决于信息增量而非轮数。

仓库级任务把两条线索接在一起，也把评测对象推到最难的层级。SWE-bench 要求模型在真实仓库中依据 issue 生成补丁，并以 PR 测试判定，2,294 个任务上最强的 Claude 2 仅解决 1.96%（Jimenez 等，2023）。第一代解法给模型一个受约束的界面：SWE-agent 通过 agent-computer interface 把浏览、编辑、执行做成动作空间，pass@1 提升到 12.5%（Yang 等，2024）；CodeAct 进一步把动作统一为可执行代码（Wang 等，2024b）。第二条路给模型结构：AutoCodeRover 以 AST 方法为检索单元并叠加频谱定位，在 SWE-bench Lite 上达到 19%（Zhang 等，2024），RepoGraph 与 LingmaAgent 则用仓库图组织全局上下文（Ouyang 等，2025；Ma 等，2025）。第三条路给模型流程：Agentless 用固定的定位—修复—验证三阶段取得 32.00%（Xia 等，2024），直接质疑了自主 agent 的复杂度收益。三条路的对比说明，当前分数差异更多来自定位质量与验证强度，而非自主性程度。

也正因如此，评测本身成为争论焦点。SWE-Bench+ 指出部分"已解决"源于答案泄漏与弱测试（Aleithan 等，2024），SWE-Bench Illusion 用补全与扰动实验显示模型部分依赖记忆（Liang 等，2025）；与此同时，METR 的随机对照实验发现资深开发者在成熟项目上使用 AI 工具反而慢 19%（Becker 等，2025），与 Copilot 时代的加速结论形成条件性对照。这些证据并未否定仓库级 agent 的进展，而是把问题从"能不能解"推向"解的是不是真问题、代价多大"。就此而言，这一方向的下一步更可能落在验证器、环境构造与抗污染评测上，而非再一次扩大生成规模。

## 十一、参考文献

Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021. [arXiv](https://arxiv.org/abs/2107.03374)

Svyatkovskiy, A., Zhao, Y., Fu, S., Sundaresan, N. Pythia: AI-assisted Code Completion System. KDD, 2019. [arXiv](https://arxiv.org/abs/1912.00742)

Svyatkovskiy, A., Deng, S. K., Fu, S., Sundaresan, N. IntelliCode Compose: Code Generation Using Transformer. ESEC/FSE, 2020. [arXiv](https://arxiv.org/abs/2005.08025)

Kim, S., Zhao, J., Tian, Y., Chandra, S. Code Prediction by Feeding Trees to Transformers. arXiv:2003.13848, 2020. [arXiv](https://arxiv.org/abs/2003.13848)

Nijkamp, E., Pang, B., Hayashi, H., et al. CodeGen: An Open Large Language Model for Code with Multi-Turn Program Synthesis. arXiv:2203.13474, 2022. [arXiv](https://arxiv.org/abs/2203.13474)

Rozière, B., Gehring, J., Gloeckle, F., et al. Code Llama: Open Foundation Models for Code. arXiv:2308.12950, 2023. [arXiv](https://arxiv.org/abs/2308.12950)

Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021. [arXiv](https://arxiv.org/abs/2108.07732)

Liu, J., Xia, C. S., Wang, Y., Zhang, L. Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation (EvalPlus). NeurIPS, 2023a. [Scholar](https://scholar.google.com/scholar?q=Is+Your+Code+Generated+by+ChatGPT+Really+Correct+EvalPlus)

Zhang, F., Chen, B., Zhang, Y., et al. RepoCoder: Repository-Level Code Completion Through Iterative Retrieval and Generation. EMNLP, 2023. [arXiv](https://arxiv.org/abs/2303.12570)

Liu, T., Xu, C., McAuley, J. RepoBench: Benchmarking Repository-Level Code Auto-Completion Systems. arXiv:2306.03091, 2023b. [arXiv](https://arxiv.org/abs/2306.03091)

Ding, Y., Wang, Z., Ahmad, W. U., et al. CrossCodeEval: A Diverse and Multilingual Benchmark for Cross-File Code Completion. NeurIPS Datasets and Benchmarks, 2023. [Scholar](https://scholar.google.com/scholar?q=CrossCodeEval+A+Diverse+and+Multilingual+Benchmark+for+Cross-File+Code+Completion)

Liang, M., Xie, G., Wang, Y., et al. RepoFuse: Repository-Level Code Generation with Dual Context Fusion. arXiv:2402.14323, 2024. [arXiv](https://arxiv.org/abs/2402.14323)

Lu, S., Duan, N., Han, H., et al. ReACC: A Retrieval-Augmented Code Completion Framework. ACL, 2022. [Scholar](https://scholar.google.com/scholar?q=ReACC+A+Retrieval-Augmented+Code+Completion+Framework)

Peng, S., Kalliamvakou, E., Cihon, P., Demirer, M. The Impact of AI on Developer Productivity: Evidence from GitHub Copilot. arXiv:2302.06590, 2023. [arXiv](https://arxiv.org/abs/2302.06590)

Cui, K., Demirer, M., Jaffe, S., et al. The Effects of Generative AI on High-Skilled Work: Evidence from Three Field Experiments with Software Developers. SSRN / NBER working paper, 2024. [Scholar](https://scholar.google.com/scholar?q=The+Effects+of+Generative+AI+on+High-Skilled+Work+Three+Field+Experiments+Software+Developers)

Vaithilingam, P., Zhang, T., Glassman, E. L. Expectation vs. Experience: Evaluating the Usability of Code Generation Tools Powered by Large Language Models. CHI Extended Abstracts, 2022. [Scholar](https://scholar.google.com/scholar?q=Expectation+vs+Experience+Evaluating+the+Usability+of+Code+Generation+Tools)

Nguyen, N., Nadi, S. An Empirical Evaluation of GitHub Copilot's Code Suggestions. MSR, 2022. [Scholar](https://scholar.google.com/scholar?q=An+Empirical+Evaluation+of+GitHub+Copilot+Code+Suggestions)

Le Goues, C., Nguyen, T., Forrest, S., Weimer, W. GenProg: A Generic Method for Automatic Software Repair. IEEE Transactions on Software Engineering, 2012. [PDF](http://www.cs.cmu.edu/~clegoues/docs/legoues-tse-genprog12.pdf)

Monperrus, M. Automatic Software Repair: A Bibliography. ACM Computing Surveys, 2018. [Scholar](https://scholar.google.com/scholar?q=Automatic+Software+Repair+A+Bibliography+Monperrus)

Gazzola, L., Micucci, D., Mariani, L. Automatic Software Repair: A Survey. IEEE Transactions on Software Engineering, 2019. [Scholar](https://scholar.google.com/scholar?q=Automatic+Software+Repair+A+Survey+Gazzola+Micucci+Mariani)

Le Goues, C., Pradel, M., Roychoudhury, A. Automated Program Repair. Communications of the ACM, 2019. [Scholar](https://scholar.google.com/scholar?q=Automated+Program+Repair+Le+Goues+Pradel+Roychoudhury)

Just, R., Jalali, D., Ernst, M. D. Defects4J: A Database of Existing Faults to Enable Controlled Testing Studies for Java Programs. ISSTA, 2014. [PDF](https://dl.acm.org/doi/pdf/10.1145/2610384.2628055)

Huang, K., Xu, J., Yang, S., et al. A Survey on Automated Program Repair Techniques. ACM Computing Surveys, 2023. [Scholar](https://scholar.google.com/scholar?q=A+Survey+on+Automated+Program+Repair+Techniques+Huang)

Jiang, N., Lutellier, T., Tan, L. Impact of Code Language Models on Automated Program Repair. ICSE, 2023. [Scholar](https://scholar.google.com/scholar?q=Impact+of+Code+Language+Models+on+Automated+Program+Repair)

Xia, C. S., Wei, Y., Zhang, L. Automated Program Repair in the Era of Large Pre-trained Language Models. ICSE, 2023. [PDF](https://par.nsf.gov/servlets/purl/10400284)

Xia, C. S., Zhang, L. Less Training, More Repairing Please: Revisiting Automated Program Repair via Zero-Shot Learning. ESEC/FSE, 2022. [Scholar](https://scholar.google.com/scholar?q=Less+Training+More+Repairing+Please+Revisiting+Automated+Program+Repair+via+Zero-Shot+Learning)

Xia, C. S., Zhang, L. Automated Program Repair via Conversation: Fixing 162 out of 337 Bugs for $0.42 Each Using ChatGPT. ISSTA, 2024. [Scholar](https://scholar.google.com/scholar?q=Automated+Program+Repair+via+Conversation+Fixing+162+out+of+337+Bugs)

Chen, X., Lin, M., Schärli, N., Zhou, D. Teaching Large Language Models to Self-Debug. ICLR, 2024; arXiv:2304.05128. [arXiv](https://arxiv.org/abs/2304.05128)

Shinn, N., Cassano, F., Gopinath, A., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023. [Scholar](https://scholar.google.com/scholar?q=Reflexion+Language+Agents+with+Verbal+Reinforcement+Learning)

Olausson, T. X., Inala, J. P., Wang, C., et al. Is Self-Repair a Silver Bullet for Code Generation? ICLR, 2024; arXiv:2306.02907, 2023. [Scholar](https://scholar.google.com/scholar?q=Is+Self-Repair+a+Silver+Bullet+for+Code+Generation)

Bouzenia, I., Devanbu, P., Pradel, M. RepairAgent: An Autonomous, LLM-Based Agent for Program Repair. ICSE, 2025; arXiv:2403.17134, 2024. [Scholar](https://scholar.google.com/scholar?q=RepairAgent+An+Autonomous+LLM-Based+Agent+for+Program+Repair)

Jimenez, C. E., Yang, J., Wettig, A., et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR, 2024; arXiv:2310.06770, 2023. [arXiv](https://arxiv.org/abs/2310.06770)

Yang, J., Jimenez, C. E., Wettig, A., et al. SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. NeurIPS, 2024. [arXiv](https://arxiv.org/abs/2405.15793)

Zhang, Y., Ruan, H., Fan, Z., Roychoudhury, A. AutoCodeRover: Autonomous Program Improvement. ISSTA, 2024. [arXiv](https://arxiv.org/abs/2404.05427)

Xia, C. S., Deng, Y., Dunn, S., Zhang, L. Agentless: Demystifying LLM-based Software Engineering Agents. FSE, 2025; arXiv:2407.01489, 2024. [arXiv](https://arxiv.org/abs/2407.01489)

Chen, D., Lin, S., Zeng, M., et al. CodeR: Issue Resolving with Multi-Agent and Task Graphs. arXiv:2406.01304, 2024. [Scholar](https://scholar.google.com/scholar?q=CodeR+Issue+Resolving+with+Multi-Agent+and+Task+Graphs)

Tao, W., Zhou, Y., Wang, Y., et al. MAGIS: LLM-Based Multi-Agent Framework for GitHub Issue Resolution. NeurIPS, 2024. [Scholar](https://scholar.google.com/scholar?q=MAGIS+LLM-Based+Multi-Agent+Framework+for+GitHub+Issue+Resolution)

Ma, Y., Yang, Q., Cao, R., et al. LingmaAgent: A Repository-Level Agent for Issue Resolution. Proceedings of the ACM on Software Engineering (FSE), 2025. [Scholar](https://scholar.google.com/scholar?q=LingmaAgent+Repository-Level+Software+Engineering+Agent)

Ma, Y., Cao, R., Yang, Q., et al. Lingma SWE-GPT: An Open Development-Process-Centric Language Model for Automated Software Improvement. arXiv:2411.00622, 2024. [Scholar](https://scholar.google.com/scholar?q=Lingma+SWE-GPT+Open+Development-Process-Centric+Language+Model)

Bairi, R., Sonwane, A., Kanade, A., et al. CodePlan: Repository-level Coding using LLMs and Planning. FSE, 2024; arXiv:2309.12499, 2023. [Scholar](https://scholar.google.com/scholar?q=CodePlan+Repository-level+Coding+using+LLMs+and+Planning)

Wang, X., Li, B., Song, Y., et al. OpenHands: An Open Platform for AI Software Developers as Generalist Agents. ICLR, 2025; arXiv:2407.16741, 2024a. [Scholar](https://scholar.google.com/scholar?q=OpenHands+An+Open+Platform+for+AI+Software+Developers+as+Generalist+Agents)

Wang, X., Chen, Y., Yuan, L., et al. Executable Code Actions Elicit Better LLM Agents (CodeAct). ICML, 2024b. [Scholar](https://scholar.google.com/scholar?q=Executable+Code+Actions+Elicit+Better+LLM+Agents)

Ouyang, S., Yu, W., Ma, K., et al. RepoGraph: Enhancing AI Software Engineering with Repository-level Code Graph. ICLR, 2025. [Scholar](https://scholar.google.com/scholar?q=RepoGraph+Enhancing+AI+Software+Engineering+with+Repository-level+Code+Graph)

Jain, N., Singh, A., Shetty, M., et al. R2E-Gym: Procedural Environments and Hybrid Verifiers for Scaling Open-Weights SWE Agents. arXiv:2504.07164, 2025. [Scholar](https://scholar.google.com/scholar?q=R2E-Gym+Procedural+Environments+and+Hybrid+Verifiers)

Rondon, P., Madaan, A., Sahoo, S., et al. Evaluating Agent-based Program Repair at Google. arXiv:2501.07531, 2025. [Scholar](https://scholar.google.com/scholar?q=Evaluating+Agent-based+Program+Repair+at+Google)

Rahardja, S., et al. Can Agents Fix Agent Issues? arXiv preprint, 2025. [Scholar](https://scholar.google.com/scholar?q=Can+Agents+Fix+Agent+Issues)

Aleithan, R., et al. SWE-Bench+: Enhanced Coding Benchmark for LLMs. arXiv:2410.06992, 2024. [Scholar](https://scholar.google.com/scholar?q=SWE-Bench+Enhanced+Coding+Benchmark+for+LLMs)

Liang, S., Garg, S., Zilouchian Moghaddam, R. The SWE-Bench Illusion: When State-of-the-Art LLMs Remember Instead of Reason. arXiv:2506.12286, 2025. [Scholar](https://scholar.google.com/scholar?q=The+SWE-Bench+Illusion+When+State-of-the-Art+LLMs+Remember+Instead+of+Reason)

Ceka, K., et al. Understanding the Agents' Traceability in Issue Resolution. arXiv preprint, 2025. [Scholar](https://scholar.google.com/scholar?q=Traceability+study+software+engineering+agents+issue+resolution)

Becker, J., Rush, N., Barnes, E., Rein, D. Measuring the Impact of Early-2025 AI on Experienced Open-Source Developer Productivity. arXiv:2507.09089, 2025. [arXiv](https://arxiv.org/abs/2507.09089)

Hou, X., Zhao, Y., Liu, Y., et al. Large Language Models for Software Engineering: A Systematic Literature Review. ACM Transactions on Software Engineering and Methodology, 2024. [Scholar](https://scholar.google.com/scholar?q=Large+Language+Models+for+Software+Engineering+A+Systematic+Literature+Review+Hou)
