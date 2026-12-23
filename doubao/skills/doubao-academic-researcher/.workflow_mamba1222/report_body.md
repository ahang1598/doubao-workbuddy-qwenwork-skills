# Mamba 的三年：从"替代 Transformer"到"成为 Transformer 的一部分"——线性时序模型的论文全景与 2025—2026 技术突破

## 一、核心结论

**总体判断**：Mamba 这条线现在有哪些论文、最新突破到哪一步，可以压成一句：它已经不再是一个"要替代注意力"的模型，而是一族被工业界拆开、按比例装进大模型的线性时序组件。真正的突破发生在三个层面——离散化与状态结构（Mamba-3）、混合配方的规模化定型（Nemotron 3 全系）、以及 kernel 与硬件的协同（NVFP4 训练、Mamba-3 专用 GPU 核）；与此同时，纯 SSM 的能力上限已被理论工作钉住，"纯 Mamba 大模型"这条路基本退场。下面按"谱系怎么走到今天 / 它为什么不够 / 工业界怎么用它 / 视觉与多模态是否买账 / 部署层发生了什么 / 应用落在哪"六条展开。

1. **这是一条不断在"效率"与"表达力"之间重新取衡的谱系，不是单调变强的模型迭代。** S4 用结构化状态矩阵把长序列建模变成可卷积训练的线性递推（Gu et al.，2022）；Mamba 把状态转移做成输入依赖的"选择性"，换来内容寻址能力（Gu and Dao，2024）；Mamba-2 用 SSD 对偶把训练并行化、速度优先，代价是状态转移退化为标量乘单位阵、表达力下降（Dao and Gu，2024）；Mamba-3 又回头补表达力，用更精细的离散化、复数状态与多输入多输出结构把质量拉回来（Lahoti et al.，2026）。四次改动，方向相反，逻辑一致：**每次都是在固定推理预算下重新分配"记忆怎么写入、怎么读出"。**

2. **2025—2026 最硬的技术突破是 Mamba-3，而且它的三个改动都来自 SSM 自身的数学结构，不是堆参数。** 指数-梯形离散化让递推等价于对输入做隐式卷积，从而可以去掉 Mamba-2 里那条"短因果卷积"；复数状态更新等价于数据依赖的旋转位置编码（RoPE），使模型能解出此前线性模型只能随机猜的算术/状态追踪任务；MIMO 把外积式状态更新换成矩阵乘，在状态尺寸不变的前提下把解码 FLOPs 提到最高 4 倍而时延持平。1.5B 规模上，MIMO 版平均下游准确率比 Transformer 高 2.2 个点、比 Mamba-2 高 1.9 个点、比 Gated DeltaNet 高 1.8 个点；状态尺寸 64 的 Mamba-3 达到 Mamba-2 状态 128 的困惑度（Lahoti et al.，2026）。

3. **纯 SSM 的短板是结构性的，已被三类独立证据钉住：复杂性上界、状态容量、训练动力学。** Merrill et al.（2024）证明 SSM 的状态追踪能力落在 TC0 之内，无法完成需要随序列增长的中间状态的任务；Jelassi et al.（2024）证明固定状态模型在复制任务上受状态容量硬约束，Transformer 可以复制指数长字符串而 SSM 不行；Chen et al.（2024b）进一步发现状态维度放大反而让模型"无法遗忘"、长序列性能退化。合成数据实验也显示，某些结构任务上的困难不是数据或规模能弥补的（Chen et al.，2025）。这解释了为什么"再加几层 Mamba"补不上短板，必须引入注意力或外部记忆。

4. **混合架构已从工程权宜变成默认配方，且出现了明显的比例收敛。** Jamba 用 1:7 的注意力/Mamba 层比加 MoE，把 52B 总参、12B 激活的模型塞进单张 80GB 卡并支撑 256K 上下文（Lieber et al.，2024）；Zamba 用共享注意力层压参数（Glorioso et al.，2024）；Hymba 与 Falcon-H1 把混合推进到头内并行（Dong et al.，2024；Falcon-H1 Team，2025）；NVIDIA 从 Nemotron-H 走到 Nemotron 3，直接以 Mamba-2 为默认主干、只保留少量 GQA 注意力层（NVIDIA，2025a；NVIDIA，2025b）。独立的系统对照也给出同向结论：纯线性模型随规模退化，混合是稳定解（Wang et al.，2025）。

5. **规模化证据已经到产品级，卖点是"长上下文 + 高吞吐"同时成立。** Nemotron 3 Nano（30B 总参、3B 激活）在 8K 输入/16K 输出的推理负载下，吞吐是同等规模 Transformer MoE（Qwen3-30B-A3B）的 3.3 倍；1M 上下文 RULER 得分 54.19，而同源稠密混合模型从 512K 到 1M 从 75.12 掉到 23.43（NVIDIA，2025b）。这些是厂商自评数字，需独立复现，但方向与 Jamba、Nemotron-H 一致，且已配套 NVFP4 低精度训练（25T tokens）与开源权重。

6. **视觉与多模态的收益是有条件的，来源是结构而不是"SSM"这个标签。** Vim 与 VMamba 在高分辨率、长序列、检测分割上占优（Zhu et al.，2024；Liu et al.，2024），VideoMamba 在长视频上省显存（Li et al.，2024）；但 MambaOut 的受控消融显示，普通 ImageNet 分类并不需要 SSM，只有在长序列、密集预测类任务上 Mamba 才有结构性优势（Yu and Wang，2025）；Demystify 进一步把 Mamba 重写为"带遗忘门的线性注意力"，说明视觉增益主要来自分块扫描、层级设计等宏观结构（Han et al.，2024）。多模态侧的代表是 Cobra，用约 43% 的参数量达到 LLaVA 可比性能（Zhao et al.，2025）。

7. **竞争重心已从"架构论文"转到"部署层"，应用扩散但证据强度不均。** 算法侧有 SSD 对偶，系统侧有剪枝（Muñoz et al.，2025）、低精度训练（NVIDIA，2025b）与专用 GPU 核（Raja et al.，2026），说明这一方向已经进入"kernel、精度、硅"的竞争。应用上证据最强的是基因组——序列天然超长，Caduceus、HybriDNA、JanusDNA 三条线都给出正向结果（Schiff et al.，2024；Ma et al.，2025；Duan et al.，2025）；时序（Wang et al.，2024b）与离线强化学习（Dai et al.，2024）次之，收益依任务而定。

## 二、研究范围与方法

本次检索围绕"Mamba 论文全景 + 最新突破"拆成六个视角分头展开：架构演进（S4/Mamba/Mamba-2/Mamba-3）、理论边界与失效机制、混合架构与规模化、视觉与多模态、系统与硬件、垂直应用。主要检索式包括 "Mamba linear-time sequence modeling with selective state spaces"、"Mamba-3 improved sequence modeling state space principles"、"hybrid Mamba Transformer Jamba Nemotron"、"illusion of state in state space models TC0"、"Mamba DNA genomics"、"Mamba vision survey"、"gated delta networks linear attention" 等，另以中文关键词"状态空间模型 综述"补检一轮，未获得可核验的中文核心期刊条目（检索局限，见第九节）。

纳入标准：ML 顶会（NeurIPS、ICML、ICLR、COLM、ACL）与领域顶会（CVPR、ECCV、MICCAI、NAACL）论文、官方技术报告、被广泛引用的预印本、以及系统综述。排除：产品博客、榜单式横评、无方法细节的二次报道。最终纳入 45 篇，核心文献 45 条全部核验到标题、第一作者、发表处与摘要层；其中 Mamba-3 与 Nemotron 3 两份材料读到方法与结果细节，其余停在摘要层，正文不引用其未公开的消融数字。

| 证据类型 | 含义 | 在本综述中的定位 |
|---|---|---|
| 架构论文（顶会） | 提出新递推/新离散化并在公开基准比较 | 支撑"谱系如何演进"的主证据 |
| 官方技术报告 | 厂商自建模型族的训练与评测披露 | 支撑"规模化与吞吐"，但需标注自评属性 |
| 理论/复杂性分析 | 可证明的表达力上界与构造 | 支撑"能力边界为何是结构性的" |
| 系统与硬件工作 | kernel、量化、剪枝、专用加速器 | 支撑"部署层竞争"的判断 |
| 垂直应用论文 | 基因组、时序、视频、RL 等任务结果 | 支撑"收益依赖任务匹配"的判断 |

阅读深度上，Mamba-3 与 Nemotron 3 读到方法与结果段，其余为摘要层；所有具体数字只取自可核验的摘要或正文，未做外推。

## 三、文献多维地图

| 主题 | 支持文献数 | 代表文献 | 争议 / 反对 | 研究空白 / 后续价值 |
|---|---:|---|---|---|
| A. 架构谱系与离散化 | 8 篇 | Gu et al.（2022）；Gu and Dao（2024）；Dao and Gu（2024）；Lahoti et al.（2026） | Mamba-2 以表达力换速度、Mamba-3 又补回表达力，代价评估尚无第三方复现 | 离散化与状态结构的通用设计准则仍缺 |
| B. 理论边界与失效 | 8 篇 | Merrill et al.（2024）；Jelassi et al.（2024）；Chen et al.（2024b）；Chen et al.（2025） | "复数状态能否绕过 TC0 上界"尚无定论 | 缺少把理论界限翻译成架构约束的中间层研究 |
| C. 混合架构与规模化 | 10 篇 | Lieber et al.（2024）；Dong et al.（2024）；NVIDIA（2025b）；Wang et al.（2025） | 层间/头内/序列级三种粒度各说各好，缺同预算对照 | 最优混合比例没有理论，只有经验 |
| D. 视觉与多模态 | 11 篇 | Zhu et al.（2024）；Liu et al.（2024）；Yu and Wang（2025）；Han et al.（2024） | MambaOut 直接质疑视觉必要性，与 VMamba/Vim 结论冲突 | 扫描顺序缺少可学习的设计方法 |
| E. 系统、量化与硬件 | 3 篇 | Muñoz et al.（2025）；Raja et al.（2026）；NVIDIA（2025b） | 低精度敏感层机制未解释 | SSM 与 MoE 的联合压缩几乎空白 |
| F. 垂直应用 | 5 篇 | Schiff et al.（2024）；Ma et al.（2025）；Wang et al.（2024b）；Dai et al.（2024） | 小规模对照出现"无明确赢家"，收益依赖规模 | 边缘设备与非英文任务证据稀薄 |

这张表显示：证据密集区在 C（混合与规模化）和 D（视觉），A 是源头但增速放缓，B 最关键却最薄——它决定"哪些短板可以靠架构改动补、哪些必须靠混合补"；E 只有个位数文献，说明部署层刚起步。

## 四、研究视角与本文结构

现有研究大致沿三条主线、两条横切线展开。三条主线按**被替代的对象**划分：替代"序列混合算子"（架构谱系：S4→Mamba→Mamba-2→Mamba-3）、替代"纯注意力堆叠"（混合架构：层间/头内/序列级）、替代"特定任务的专用主干"（视觉、视频、基因组、时序）。这个分类轴互斥——一篇工作基本只改动其中一层——且覆盖了从算子到系统的全部粒度。

两条横切线是**能力边界**与**部署**：前者用复杂性理论与合成实验界定"线性递推做不到什么"，后者用 kernel、量化、剪枝与硬件回答"能不能便宜地跑起来"。它们不属于任何单一主线，却决定了主线的取舍方向，因此各单独成节。

下文按此展开：（一）谱系如何四改其道；（二）纯 SSM 的能力上限在哪；（三）混合配方如何收敛到 Nemotron 3；（四）视觉与多模态的条件性收益；（五）系统与硬件如何成为新战场；（六）应用版图的证据强度差异。

## 五、核心逻辑图

核心逻辑图按"算子演进 → 能力边界 → 混合配方 → 部署与应用"的因果链组织，节点间的边标注了扩展、限定、反驳与分化关系；每个节点可追溯到第三、六节引用的文献编号。

{{WHITEBOARD}}

## 六、主题章节

### （一）从 S4 到 Mamba-3：一条"效率—表达力"反复取衡的谱系

*本节文献：Gu et al.（2022）；Gu and Dao（2024）；Dao and Gu（2024）；Lahoti et al.（2026）；Yang et al.（2024a）；Yang et al.（2025a）；Somvanshi et al.（2025）；Waleffe et al.（2024）*

要理解 2026 年的突破，得先看清这条线的取舍结构。S4 的贡献不是"更快"，而是把状态空间模型变成一个可训练的对象：用 HiPPO 式的结构化矩阵初始化状态转移，使长程依赖可以被压缩进固定维度的隐状态，并在训练时展开成卷积、推理时退化为常数代价的递推（Gu et al.，2022）。这奠定了此后所有工作的共同骨架——**固定大小的记忆 + 线性时间的更新**——但也留下一个要害：状态转移与输入无关，模型无法根据内容决定"记住什么、丢掉什么"。

Mamba 的答案是"选择性"：让 Δ、B、C 随输入变化，等价于给递推加上内容寻址的门控（Gu and Dao，2024）。这一步换来了在语言建模上与同规模 Transformer 相当的质量，以及随序列长度线性增长的吞吐；代价是卷积形式不再成立，必须依赖硬件感知的并行扫描（scan）kernel。Mamba-2 则反向而行：Dao and Gu（2024）证明注意力与 SSM 在同一数学框架下对偶（SSD），把状态转移约束为"标量乘单位阵"，从而可以用矩阵乘（matmul）实现，训练速度显著提升、并天然支持多头结构；作者自己承认，这是以部分表达力换取训练与实现效率。这两步一进一退，把"效率—表达力"的取舍摆到了台面上。

Mamba-3 是第三次回调，而且第一次把改动下沉到"离散化"这一层。Lahoti et al.（2026）从"推理优先"出发做了三件事：用指数-梯形离散化替代 Mamba-2 的启发式离散化，使递推展开后等价于对输入做隐式卷积，于是 Mamba-2 里那条被普遍认为必不可少的短因果卷积可以被去掉；把状态更新视为复数域，等价于在状态上施加数据依赖的旋转（RoPE），使模型能做需要"计数/位置算术"的状态追踪；把状态更新从外积改为矩阵乘（MIMO），在状态尺寸不变时把解码的算术强度提上去。三者的组合效果是：1.5B 规模下，MIMO 版平均下游准确率较 Transformer 高 2.2 点、较 Mamba-2 高 1.9 点、较 Gated DeltaNet 高 1.8 点；状态 64 的 Mamba-3 与状态 128 的 Mamba-2 困惑度相当；在合成算术任务上，带 RoPE 的版本接近全对，不带 RoPE 的 Mamba-3 与 Mamba-2 都只有随机水平（Lahoti et al.，2026）。

这条谱系还有一个常被忽略的旁支：线性注意力。DeltaNet 用 delta 规则把"写记忆"变成最小二乘修正，并给出可并行训练算法（Yang et al.，2024a）；Gated DeltaNet 再把门控加进去，直接以"改进 Mamba-2"为目标（Yang et al.，2025a）。Mamba-3 把 Gated DeltaNet 当作最强基线并战而胜之，说明两条线已经合流：**谁也不再纠结"这是 SSM 还是线性注意力"，只比谁的记忆读写规则更好。**

| 代际 | 核心机制 | 解决了什么 | 付出的代价 | 代表工作 |
|---|---|---|---|---|
| S4 | 结构化时不变 SSM，训练卷积化 | 长序列线性时间建模 | 无输入选择，内容寻址弱 | Gu et al.（2022） |
| Mamba | 输入依赖的 Δ/B/C 选择 + 并行扫描 | 选择性、长上下文吞吐 | 无法卷积化，依赖 scan kernel | Gu and Dao（2024） |
| Mamba-2 | SSD 对偶，状态转移标量化、多头化 | 训练吞吐、实现简单 | 表达力下降（作者自述） | Dao and Gu（2024） |
| Mamba-3 | 指数-梯形离散化 + 复数状态 + MIMO | 质量、状态追踪、解码效率同时改善 | 实现复杂度与 kernel 成本上升 | Lahoti et al.（2026） |

上表的走向说明：这一领域的进步不是"参数更多"，而是**每次换一个更合适的数学约束**；Mamba-2 与 Mamba-3 的方向相反，却都在同一张"质量—时延"帕累托前沿上向前挪。

> **小结**：Mamba 的谱系史是一部"约束置换史"——S4 约束状态矩阵、Mamba 放开输入依赖、Mamba-2 收紧状态结构换速度、Mamba-3 用离散化与复数域再把表达力买回来。

### （二）纯 SSM 的能力上限：状态追踪、复制与"忘不掉"

*本节文献：Merrill et al.（2024）；Jelassi et al.（2024）；Sarrof et al.（2024）；Chen et al.（2024a）；Chen et al.（2024b）；Chen et al.（2025）；Huang et al.（2025）；You et al.（2025）*

如果只看架构论文，很容易得出"线性递推迟早追平注意力"的印象；理论文献给出的图景要冷得多。Merrill et al.（2024）把 SSM 的状态追踪能力放进电路复杂性里衡量，结论是这类模型的可计算范围落在 TC0：它能做固定深度的并行判断，但无法维持随序列长度增长的中间状态，因此在奇偶校验、括号匹配这类任务上存在可证明的上界。Sarrof et al.（2024）从形式语言角度给出同一方向的结论：SSM 与 Transformer 识别的语言类不同，混合结构才能覆盖两者的并集。这两项工作共同说明，"把 Mamba 堆得更深"不能突破上限，因为限制来自状态更新的代数形式，不是深度。

第二条限制是容量。Jelassi et al.（2024）证明固定状态模型在复制任务上受状态维度硬约束：Transformer 可以复制指数级长的字符串，而状态大小固定的模型做不到；预训练模型的实证与理论一致。这条结论对工程的含义很直接——**检索、复制、长距离精确引用，本质上要求"记得住原文"，而压缩式记忆天生不擅长。**

第三条更反直觉：状态不是越大越好。Chen et al.（2024b）发现把状态维度放大到超过训练序列所需后，模型会失去"遗忘"能力，长序列上的表现反而变差；作者把它归因于状态更新在数值上被"塞满"。这与 Mamba-3 选择"状态 64 达到 128 的效果"形成有趣呼应：**有效的记忆不是容量，而是可写入、可擦除的动力学。** Chen et al.（2025）用合成数据进一步分离出若干"本质困难"，指出某些结构任务上的失败无法靠数据规模或训练技巧弥补；You et al.（2025）则发现 Mamba 倾向依赖局部模式捷径，导致长度泛化受限。

Huang et al.（2025）的分析把"选择性"拆成三条通路：近似能力、记忆、联想召回。结论是选择性确实提升了近似能力与联想召回，但对"精确记忆"帮助有限——这与 Jelassi 的容量论证互补，也解释了为什么 Mamba-3 的复数状态只解决了状态追踪（算术类），而没有解决复制（容量类）。

| 限制 | 机制 | 关键证据 | 对设计的含义 |
|---|---|---|---|
| 状态追踪上界 | 状态更新落在 TC0，无法维持增长型中间状态 | Merrill et al.（2024）；Sarrof et al.（2024） | 需注意力/复数状态/外部记忆补 |
| 复制容量 | 固定状态无法保存任意长原文 | Jelassi et al.（2024） | 检索类任务必须混合 |
| 过大状态 | 状态被塞满后无法遗忘 | Chen et al.（2024b） | 状态维度需与训练长度匹配 |
| 结构任务困难 | 局部卷积式拟合，缺全局算法 | Chen et al.（2025） | 架构改动或课程训练 |
| 局部捷径 | 短卷积偏置导致长度泛化差 | You et al.（2025） | 需专门的泛化训练 |

四类限制指向同一个设计结论：**纯 SSM 是一个高效但"记不精确"的压缩器**；需要精确检索与算法式推理的任务，必须由注意力或外部记忆承担。这也解释了下一节为什么工业界的答案几乎一致地是"混合"。

> **小结**：Mamba 的天花板不是训练不够，而是"固定状态 + 线性更新"这两条假设本身的代数后果；能改的是离散化与状态结构，改不了的是容量与寻址。

### （三）混合架构：从 Jamba 到 Nemotron 3 的配方收敛

*本节文献：Lieber et al.（2024）；Glorioso et al.（2024）；Dong et al.（2024）；Falcon-H1 Team（2025）；NVIDIA（2025a）；NVIDIA（2025b）；Wang et al.（2024a）；Wang et al.（2025）；Li et al.（2025）；Yang et al.（2025b）*

混合不是新想法，但 2024—2026 年间它从"几种可行方案"收敛成了"一套默认配方"。最早的系统性证据来自 Jamba：AI21 把 Transformer 层与 Mamba 层按 1:7 交错、再插入 MoE，做出 52B 总参、12B 激活的模型，在单张 80GB GPU 上可推理，上下文撑到 256K（Lieber et al.，2024）。它的真正贡献不是分数，而是证明"少量注意力 + 大量线性层"能在工程上跑通。Zamba 走另一条路：只保留一个共享的全局注意力层，其余用 Mamba，用参数效率换质量（Glorioso et al.，2024）。

NVIDIA 的路线更能说明收敛方向。Nemotron-H 系列（8B/47B/56B）明确以推理吞吐为目标做混合（NVIDIA，2025a）；到 Nemotron 3，架构变成"以 Mamba-2 为主干、少量 GQA 注意力层、其余交给 MoE"，官方给出的理由是注意力层需要随生成长度线性增长的 KV cache，而 Mamba-2 只需常数状态（NVIDIA，2025b）。换言之，**注意力被降级为"少量高保真路由层"，线性层承担绝大多数序列混合。** 这与 Jamba 的 1:7 在精神上一致，只是比例更激进。

粒度上还有两条支线。头内并行：Hymba 在同一层里并行放置注意力头与 SSM 头，靠可学习的门控融合，主打小模型与缓存效率（Dong et al.，2024）；Falcon-H1 把同一思路做成 0.5B—34B 的产品族（Falcon-H1 Team，2025）。序列级切换：TransMamba 让短序列走注意力、长序列切到 Mamba，把"何时用哪种算子"变成一个可训练决策（Li et al.，2025）。改造存量模型则是第三条：Mamba in the Llama 用蒸馏把 Llama 的注意力层替换成 Mamba 层（Wang et al.，2024a），Zebra-Llama 用逐层替换加量化给出显存与吞吐收益（Yang et al.，2025b）。这些路线的共同点是**不重新预训练，而是把已有 Transformer 线性化**，对工业界吸引力很大。

最能说明"收敛"的是一篇系统对照：Wang et al.（2025）在统一预算下比较多种线性注意力与不同混合比例，结论是纯线性模型随规模增大出现质量退化，而混合结构稳定；同时，混合比例的选择对结果的影响不亚于算子本身。这解释了为什么各家最终都停在"少量注意力 + 大量线性层"，而不是纯线性。

| 模型 | 混合方式 | 规模 | 报告的收益 | 主要局限 |
|---|---|---|---|---|
| Jamba | 层间 1:7 + MoE | 52B 总参/12B 激活 | 256K 上下文、单卡 80GB 可推理 | 依赖 MoE 工程，未独立复现 |
| Zamba | 共享注意力层 + Mamba 主干 | 7B | 参数效率 | 规模有限 |
| Hymba | 头内并行（注意力头 + SSM 头） | 1.5B | 缓存与吞吐 | 小模型验证 |
| Falcon-H1 | 头内并行 | 0.5B—34B | 多尺寸产品化 | 厂商自评 |
| Nemotron-H | 层间混合 | 8B/47B/56B | 吞吐优先 | 厂商自评 |
| Nemotron 3 | Mamba-2 主干 + 少量 GQA + MoE | 30B-A3B 起 | 3.3× 吞吐、1M 上下文 | 厂商自评，Super/Ultra 未全发布 |
| TransMamba | 序列级切换 | 未报告统一规模 | 长短序列兼顾 | 切换策略复杂 |

这张表最值得注意的是"收益口径"：各家比的都是自家基线与自家负载，缺少同预算、同数据的第三方横评；因此"混合更好"这一结论可靠，但"哪种混合最好"目前没有答案。

> **小结**：混合的胜利不是某个比例的胜利，而是"把精确检索交给少量注意力、把长程压缩交给线性层"这一分工的胜利；比例仍是经验参数。

### （四）视觉与多模态：收益来自结构，不来自 SSM 标签

*本节文献：Zhu et al.（2024）；Liu et al.（2024）；Yang et al.（2024b）；Hatamizadeh and Kautz（2024）；Yu and Wang（2025）；Han et al.（2024）；Li et al.（2024）；Rahman et al.（2024）；Xu et al.（2024）；Zhao et al.（2025）；Ma et al.（2024）*

视觉是 Mamba 扩散最快的领域，也是争议最集中的领域。正向证据很具体：Vim 用双向选择性扫描替代自注意力，在 1248×1248 高分辨率推理上比 DeiT 快 2.8 倍、显存省 86.8%（Zhu et al.，2024）；VMamba 提出四向扫描（SS2D）把二维图像展平成一维序列时的方向偏差补回来，在检测与分割上超过同规模 Swin（Liu et al.，2024）；PlainMamba 进一步指出扫描顺序与层级设计才是性能关键（Yang et al.，2024b）；VideoMamba 把时空扫描用于长视频，靠线性复杂度省显存（Li et al.，2024）。医学分割里的 U-Mamba 也属同一逻辑：CNN 提取局部、SSM 建模长程（Ma et al.，2024）。

反向证据同样硬。MambaOut 做了一件很"工程"的事：用完全不含 SSM 的门控 CNN 堆叠搭出同构主干，在 ImageNet 分类上反超同规模视觉 Mamba，于是作者得出结论——**对不需要长序列建模的分类任务，Mamba 并非必要；只有在检测、分割这类长序列、内存密集的任务上，线性复杂度才转化为真实优势**（Yu and Wang，2025）。Demystify 从机制上给出解释：把 Mamba 改写成线性注意力后可以发现，它与"带遗忘门的线性注意力"高度等价，视觉上的增益主要来自分块扫描、层级下采样等宏观设计，而非 SSM 的状态空间结构本身（Han et al.，2024）。两项工作合起来，把"视觉 Mamba"从"新范式"降格为"一种高效的长序列主干"。

这也解释了为什么视觉侧的下一步是混合而非纯化：MambaVision 在主干里保留注意力块做全局交互（Hatamizadeh and Kautz，2024）；多模态侧的 Cobra 用 Mamba 做视觉-语言投影、以约 43% 参数量达到 LLaVA 可比性能（Zhao et al.，2025）。两篇综述（Rahman et al.，2024；Xu et al.，2024）对版图的归纳也一致：分类任务增益有限，检测/分割/视频/高分辨率医学影像增益明确。

| 工作 | 任务 | 相对基线 | 关键设计 | 结论 |
|---|---|---|---|---|
| Vim | 分类/检测/分割 | DeiT | 双向扫描 | 高分辨率省显存 |
| VMamba | 检测/分割 | Swin | 四向扫描 SS2D | 密集预测占优 |
| VideoMamba | 视频理解 | ViT | 时空扫描 | 长视频省显存 |
| MambaOut | 分类（对照） | 同结构去 SSM | 受控消融 | 分类不需要 SSM |
| Demystify | 机制分析 | 线性注意力 | 等价重写 + 消融 | 增益来自宏观结构 |
| Cobra | 多模态 VLM | LLaVA | Mamba 投影 | 参数效率 |

上表的分歧不是"谁对谁错"，而是任务条件不同：序列越长、输出越稠密，线性主干的性价比越高；序列短、以全局分类为目标时，注意力的精确寻址更划算。

> **小结**：视觉 Mamba 的真实卖点是"把二次复杂度换成长序列上的显存与吞吐"，而不是"SSM 比注意力更懂图像"；判断一个视觉任务该不该用它，看序列长度与输出密度即可。

### （五）系统、量化与硬件：架构竞争变成部署竞争

*本节文献：Dao and Gu（2024）；Muñoz et al.（2025）；NVIDIA（2025b）；Raja et al.（2026）；Ibrahim et al.（2026）；Lahoti et al.（2026）*

当模型结构稳定下来，瓶颈就转移到"能不能便宜地跑"。Mamba-2 的 SSD 对偶本身就是一次系统级重写：把递推变成分块矩阵乘，才能吃到 GPU 的 tensor core（Dao and Gu，2024）。Mamba-3 更进一步，明确以"解码阶段算术强度低、硬件大量空闲"为问题起点，用 MIMO 把内存受限的状态更新变成可并行的矩阵乘，官方称在状态不变时解码 FLOPs 提升至 4 倍而时延持平，并随论文放出训练与推理 kernel（Lahoti et al.，2026）。

部署侧的第二条线是压缩。Mamba-Shedder 系统评估了 Mamba 层的剪枝与结构化压缩，发现线性层对剪枝的敏感度与注意力层不同，需要专门的敏感度准则（Muñoz et al.，2025）。第三条线是数值精度：Nemotron 3 在混合 Mamba-MoE 架构上把 NVFP4 训练推到 25T tokens，并披露 Mamba 输出投影层在低精度下"大量溢出为零"（最高 40%），必须保持 MXFP8（NVIDIA，2025b）。这条工程细节比任何 benchmark 都更能说明问题——**SSM 的数值行为与注意力不同，低精度配方不能照搬。**

最后是硬件。Raja et al.（2026）为 Mamba-3 的递推设计了集成 GPU 核心，说明学术界已开始为特定线性递推做电路级优化；视觉侧的 Beyond ZOH 则把 Mamba-3 的离散化改进迁移到视觉主干（Ibrahim et al.，2026），显示"离散化"已经成为一个可独立复用的创新模块。

| 层面 | 代表工作 | 解决了什么 | 仍然缺什么 |
|---|---|---|---|
| 算法 | SSD 对偶（Dao and Gu，2024） | 训练可矩阵乘化 | 解码算术强度低 |
| kernel | Mamba-3 训练/推理 kernel（Lahoti et al.，2026） | 解码效率 | 框架与硬件覆盖有限 |
| 压缩 | Mamba-Shedder（Muñoz et al.，2025） | 层剪枝 | 与 MoE 路由的交互未研究 |
| 数值 | NVFP4 25T tokens（NVIDIA，2025b） | 低精度稳定训练 | 敏感层机制未解释 |
| 硬件 | Mamba-3 GPU 核（Raja et al.，2026） | 递推专用加速 | 流片与生态 |

这张表说明竞争已经换赛道：论文层面的"新架构"边际收益在下降，而 kernel、精度、压缩、硅的联合优化才决定实际吞吐。

> **小结**：Mamba 的第二次生命不在 arXiv 的架构图上，而在 kernel 与数值配方里；谁的部署栈先成熟，谁的线性层就有价值。

### （六）应用版图：基因组最强，时序、RL 与多模态次之

*本节文献：Schiff et al.（2024）；Ma et al.（2025）；Duan et al.（2025）；Wang et al.（2024b）；Dai et al.（2024）；Li et al.（2024）；Zhao et al.（2025）；Ma et al.（2024）*

判断一个方向是否真的需要 Mamba，最直接的标准是"序列是否长到注意力付不起"。按这个标准，基因组是最匹配的场景：DNA 序列动辄数十万到百万碱基，且需要双向、等变的结构先验。Caduceus 用双向等变 Mamba 在基因组基准上超过 Transformer 基线，作者阵容里同时有 Gu 与 Dao（Schiff et al.，2024）；HybriDNA 走混合路线，用 Transformer-Mamba2 组合在多项 DNA 任务上对比纯 Transformer（Ma et al.，2025）；JanusDNA 把双向混合结构推到基础模型规模（Duan et al.，2025）。三条线方法不同、结论同向：**在超长、低冗余的生物序列上，线性主干的性价比最高。**

时序预测是第二密集的场景。S-Mamba 一类工作在 13 个公开数据集上做系统评测，结论比语言模型侧保守——Mamba 能打平或略优于强基线，但优势不稳定，且对归一化与通道建模很敏感（Wang et al.，2024b）。离线强化学习是第三类：把决策轨迹当作序列建模，Mamba 在长轨迹上有吞吐优势，但在需要精确信用分配的任务上不如 Transformer（Dai et al.，2024）。视频与多模态则延续视觉一节的条件性结论（Li et al.，2024；Zhao et al.，2025）。

| 领域 | 代表工作 | 证据强度 | 适配原因 / 边界 |
|---|---|---|---|
| 基因组 | Caduceus；HybriDNA；JanusDNA | 强（顶会 + 多任务） | 序列超长、双向等变先验明确 |
| 视觉/视频 | Vim；VMamba；VideoMamba | 中强（密集预测占优） | 高分辨率、长视频省显存 |
| 医学影像 | U-Mamba | 中（单任务族） | 3D 体数据长程依赖 |
| 时序预测 | S-Mamba 系 | 中（增益不稳） | 依赖归一化与通道设计 |
| 离线 RL | Mamba 决策器 | 中（条件性） | 长轨迹吞吐优势，信用分配弱 |
| 多模态 | Cobra | 中（参数效率） | 以省参换可比性能 |

这张表的分布很能说明问题：证据强度与"序列长度 × 任务对精确检索的依赖"负相关——越依赖精确检索，Mamba 越需要混合；越只是长，纯线性越划算。

> **小结**：Mamba 的应用价值不在"通用替代"，而在"长序列且不需要逐字检索"的任务；基因组是它的天然主场，时序与 RL 是条件性收益。

## 七、争议与开放问题

- **纯 SSM 与混合架构之争，实质是"表达力缺口能否被架构改动补上"。** Mamba-3 用复数状态把合成状态追踪从随机水平拉到接近全对，说明部分缺口可补（Lahoti et al.，2026）；但 Jelassi et al.（2024）的容量论证与 Merrill et al.（2024）的 TC0 上界针对的是"固定状态 + 有限精度"，复数化并未改变状态大小，因此复制类任务的上限仍在。当前证据支持的条件性结论是：**算法式状态追踪可补，逐字记忆不可补。**
- **混合粒度没有定论。** 层间（Jamba、Nemotron 3）、头内（Hymba、Falcon-H1）、序列级（TransMamba）三种方案各自报告优势，但缺少同预算、同数据、同硬件的对照；Wang et al.（2025）的系统分析只覆盖了层间比例。因此"哪种粒度最好"目前证据不足以判断。
- **视觉是否需要 SSM。** MambaOut 的消融显示分类任务不需要（Yu and Wang，2025），VMamba/Vim 显示密集预测需要（Liu et al.，2024；Zhu et al.，2024）。两者并不矛盾，条件差异在任务类型与序列长度；但"什么时候跨过临界点"没有定量刻画。
- **厂商自评与独立复现的落差。** Nemotron 3 的 3.3× 吞吐、1M 上下文 RULER 54.19 均来自官方白皮书（NVIDIA，2025b），Jamba、Falcon-H1 亦然；目前缺少第三方在统一推理栈上的复测。这不否定结论方向，但意味着具体倍数应打折看待。
- **Mamba-3 与 Gated DeltaNet 的胜负未定。** Mamba-3 报告领先 GDN 0.6—1.8 点（Lahoti et al.，2026），而 GDN 一侧仍在迭代（Yang et al.，2025a），且两者在不同状态尺寸下的交叉点未系统给出。

开放问题（均经检索确认尚无成熟工作）：

- **混合比例的理论。** 现有 1:7、1:3 等比例均为经验值，缺少"给定任务与预算下的最优比例"的预测模型。
- **1M 上下文的"有效利用"评测。** RULER 类基准主要测检索，缺少多跳聚合、长程一致性、位置偏置的系统评估。
- **SSM 与 MoE 的交互。** 路由是稀疏的、状态更新是稠密的，两者如何相互影响几乎没有研究。
- **低精度下的 SSM 数值理论。** NVFP4 报告了敏感层，却没有解释为什么 Mamba 输出投影会大量溢出为零（NVIDIA，2025b）。
- **视觉扫描顺序的学习化。** 四向、Z 序、希尔伯特曲线均为手工设计，缺少可学习、可迁移的扫描策略。
- **边缘设备与非英文任务。** 现有应用证据集中在数据中心 GPU 与英文/生物序列，端侧与中文场景的证据稀薄。

## 八、可研究的方向

1. **《给定预算下混合比例的可预测性：Mamba 与注意力的最优配比曲线》**
   缺口：混合比例全靠经验（第三节末、第七节开放问题）。方法思路：固定参数量、训练 token 与优化器，在 1B—3B 规模上扫 0/1/3/7/15 的层间比例，拟合"比例—困惑度—吞吐"的三维曲面，并检验其是否随规模平移；难点是训练成本与多 seed 方差，可先用 300M 小模型做代理。

2. **《复数状态 SSM 能否突破 TC0 状态追踪上界：构造性与界限分析》**
   缺口：Mamba-3 只证明了合成算术任务可解，未触及一般上界（第二节、第七节）。方法思路：构造需要计数、奇偶、有限群运算的任务族，对比 Mamba-3、Gated DeltaNet 与混合模型；同时用电路复杂性给出复数更新的可计算类，判断是"绕开"还是"仅在特例上绕开"；难点在理论刻画与任务族的覆盖性。

3. **《1M 上下文中的有效利用：从检索到多跳聚合的评测协议》**
   缺口：现有长上下文评测偏重单点检索（第七节开放问题）。方法思路：构造跨文档多跳、长程一致性、干扰项位置偏移三类任务，比较 Mamba-2、Mamba-3 与 Nemotron 式混合模型，测量状态衰减曲线与位置偏差；需控制训练长度，区分"能检索"与"会用"。

4. **《视觉 Mamba 的扫描顺序学习：从手工四向到可学习路由》**
   缺口：扫描顺序靠人工设计（第四节、第六节）。方法思路：把扫描路径参数化为可学习的置换或图路由，在 ADE20K/COCO 上与 VMamba 对比，做顺序消融与跨数据集迁移；难点是自定义扫描的 kernel 支持，可先在中小分辨率上验证。

5. **《低精度训练下的 SSM 稳定性：Mamba 输出投影为何对量化敏感》**
   缺口：NVFP4 报告敏感层但无机制解释（第五节）。方法思路：对开源 Mamba/混合检查点做逐层量化消融，结合状态谱与激活分布，定位"溢出为零"与状态条件数的关系；可用公开检查点，无需从头训练，成本较低。

## 九、局限性

- 检索以英文文献为主，中文关键词"状态空间模型 综述"未检回可核验的核心期刊条目，中文社区工作可能遗漏；这不等于不存在，属本次检索边界。
- 阅读深度以摘要层为主，只有 Mamba-3 与 Nemotron 3 读到方法与结果细节；其余工作的具体消融数字未引用，正文只停在"做了什么、结论指向哪"。
- 规模化证据大量来自厂商技术报告（Jamba、Nemotron-H、Nemotron 3、Falcon-H1），存在自评偏差，且缺少统一推理栈下的第三方复现。
- 时间覆盖截至 2026 年 12 月，Mamba-3 之后的跟进工作（如 Gated DeltaNet-2、视觉侧离散化改进）仍在快速出现，本报告只能捕捉到其中一部分。
- 范围集中在架构、混合、视觉、部署与少数应用，未覆盖推荐系统、点云、语音、机器人等分支，也未深入 SSM 的数值线性代数实现细节。

## 十、完整文献综述参考稿

提示：以下内容是基于本次大方向调研生成的文献综述格式参考稿，用于示范如何组织已有研究、判断与引用；后续若要围绕具体细分题目写作，仍需根据该细分方向重新筛选、核验和补充文献，不应直接作为论文成品段落使用。

{{REVIEW_DRAFT}}

## 十一、参考文献

Gu, A., Goel, K., Ré, C. Efficiently Modeling Long Sequences with Structured State Spaces. ICLR, 2022. [arXiv](https://arxiv.org/abs/2111.00396)

Gu, A., Dao, T. Mamba: Linear-Time Sequence Modeling with Selective State Spaces. COLM, 2024. [arXiv](https://arxiv.org/abs/2312.00752)

Dao, T., Gu, A. Transformers are SSMs: Generalized Models and Efficient Algorithms Through Structured State Space Duality. ICML, 2024. [arXiv](https://arxiv.org/abs/2405.21060)

Lahoti, A., Li, K. Y., Chen, B., et al. Mamba-3: Improved Sequence Modeling Using State Space Principles. ICLR, 2026. [PDF](https://proceedings.iclr.cc/paper_files/paper/2026/file/8abd2043b71a074278d5f687947bff9c-Paper-Conference.pdf)

Yang, S., Kautz, J., Hatamizadeh, A. Gated Delta Networks: Improving Mamba2 with Delta Rule. ICLR, 2025a. [PDF](https://proceedings.iclr.cc/paper_files/paper/2025/file/4904fad153f6434a7bcf04465d4be2cc-Paper-Conference.pdf)

Yang, S., Wang, B., Zhang, Y., et al. Parallelizing Linear Transformers with the Delta Rule over Sequence Length. NeurIPS, 2024a. [PDF](https://papers.nips.cc/paper_files/paper/2024/file/d13a3eae72366e61dfdc7eea82eeb685-Paper-Conference.pdf)

Somvanshi, S., Islam, M. M., Mimi, M. S., et al. From S4 to Mamba: A Comprehensive Survey on Structured State Space Models. arXiv:2503.18970, 2025. [arXiv](https://arxiv.org/abs/2503.18970)

Waleffe, R., Byeon, W., Riach, D., et al. An Empirical Study of Mamba-based Language Models. arXiv:2406.07887, 2024. [arXiv](https://arxiv.org/abs/2406.07887)

Merrill, W., Petty, J., Sabharwal, A. The Illusion of State in State-Space Models. ICML, 2024. [arXiv](https://arxiv.org/abs/2404.08819)

Jelassi, S., Brandfonbrener, D., Kakade, S. M., Malach, E. Repeat After Me: Transformers are Better than State Space Models at Copying. arXiv:2402.01032, 2024. [arXiv](https://arxiv.org/abs/2402.01032)

Sarrof, Y., Veitsman, Y., Hahn, M. The Expressive Capacity of State Space Models: A Formal Language Perspective. NeurIPS, 2024. [PDF](https://papers.nips.cc/paper_files/paper/2024/file/485e0981e81766248b61fd1ec43c118f-Paper-Conference.pdf)

Chen, Y., Li, X., Liang, Y., et al. The Computational Limits of State-Space Models and Mamba via the Lens of Circuit Complexity. arXiv:2412.06148, 2024a. [arXiv](https://arxiv.org/abs/2412.06148)

Chen, Y., Zhang, X., Hu, S., et al. Stuffed Mamba: Oversized States Lead to the Inability to Forget. arXiv:2410.07145, 2024b. [arXiv](https://arxiv.org/abs/2410.07145)

Chen, T., Lin, P., Wang, Z., Xu, Z.-Q. J. Achilles' Heel of Mamba: Essential Difficulties of the Mamba Architecture Demonstrated by Synthetic Data. NeurIPS, 2025. [PDF](https://proceedings.neurips.cc/paper_files/paper/2025/file/f8e55d98b0c2569bd0aa25b076e6b3f8-Paper-Conference.pdf)

Huang, N., Sarabia, M., Moudgil, A., et al. Understanding Input Selectivity in Mamba: Impact on Approximation Power, Memorization, and Associative Recall Capacity. ICML, 2025. [arXiv](https://arxiv.org/abs/2506.11891)

You, W., Tang, Z., Li, J., et al. Revealing and Mitigating the Local Pattern Shortcuts of Mamba. ACL Findings, 2025. [PDF](https://aclanthology.org/2025.findings-acl.629.pdf)

Lieber, O., Lenz, B., Bata, H., et al. Jamba: A Hybrid Transformer-Mamba Language Model. ICLR, 2025. [arXiv](https://arxiv.org/abs/2403.19887)

Glorioso, P., Anthony, Q., Tokpanov, Y., et al. Zamba: A Compact 7B SSM Hybrid Model. arXiv:2405.16712, 2024. [arXiv](https://arxiv.org/abs/2405.16712)

Dong, X., Fu, Y., Diao, S., et al. Hymba: A Hybrid-head Architecture for Small Language Models. arXiv:2411.13676, 2024. [arXiv](https://arxiv.org/abs/2411.13676)

Falcon-H1 Team. Falcon-H1: A Family of Hybrid-Head Language Models Redefining Efficiency and Performance. arXiv:2507.22448, 2025. [arXiv](https://arxiv.org/abs/2507.22448)

NVIDIA. Nemotron-H: A Family of Accurate and Efficient Hybrid Mamba-Transformer Models. arXiv:2504.03624, 2025a. [arXiv](https://arxiv.org/abs/2504.03624)

NVIDIA. NVIDIA Nemotron 3: Efficient and Open Intelligence. arXiv:2512.20856, 2025b. [arXiv](https://arxiv.org/abs/2512.20856)

Wang, J., Paliotta, D., May, A., et al. The Mamba in the Llama: Distilling and Accelerating Hybrid Models. NeurIPS, 2024a. [PDF](https://papers.nips.cc/paper_files/paper/2024/file/723933067ad315269b620bc0d2c05cba-Paper-Conference.pdf)

Wang, D., Zhu, R., Abreu, S., et al. A Systematic Analysis of Hybrid Linear Attention. arXiv:2507.06457, 2025. [arXiv](https://arxiv.org/abs/2507.06457)

Li, Y., Xie, R., Yang, Z., et al. TransMamba: A Sequence-Level Hybrid Transformer-Mamba Language Model. arXiv:2503.24067, 2025. [arXiv](https://arxiv.org/abs/2503.24067)

Yang, M., Rezagholizadeh, M., Li, G., et al. Zebra-Llama: Towards Extremely Efficient Hybrid Models. arXiv:2505.17272, 2025b. [arXiv](https://arxiv.org/abs/2505.17272)

Zhu, L., Liao, B., Zhang, Q., et al. Vision Mamba: Efficient Visual Representation Learning with Bidirectional State Space Model. ICML, 2024. [arXiv](https://arxiv.org/abs/2401.09417)

Liu, Y., Tian, Y., Zhao, Y., et al. VMamba: Visual State Space Model. NeurIPS, 2024. [arXiv](https://arxiv.org/abs/2401.10166)

Yang, C., Chen, Z., Espinosa, M., et al. PlainMamba: Improving Non-Hierarchical Mamba in Visual Recognition. BMVC, 2024b. [arXiv](https://arxiv.org/abs/2403.17695)

Hatamizadeh, A., Kautz, J. MambaVision: A Hybrid Mamba-Transformer Vision Backbone. arXiv:2407.08083, 2024. [arXiv](https://arxiv.org/abs/2407.08083)

Yu, W., Wang, X. MambaOut: Do We Really Need Mamba for Vision? CVPR, 2025. [arXiv](https://arxiv.org/abs/2405.07992)

Han, D., Wang, Z., Xia, Z., et al. Demystify Mamba in Vision: A Linear Attention Perspective. NeurIPS, 2024. [arXiv](https://arxiv.org/abs/2405.16605)

Li, K., Li, X., Wang, Y., et al. VideoMamba: State Space Model for Efficient Video Understanding. ECCV, 2024. [arXiv](https://arxiv.org/abs/2403.06977)

Rahman, M. M., Tutul, A. A., Nath, A., et al. Mamba in Vision: A Comprehensive Survey of Techniques and Applications. ACM Computing Surveys, 2024. [arXiv](https://arxiv.org/abs/2410.03105)

Xu, R., Yang, S., Wang, Y., et al. Visual Mamba: A Survey and New Outlooks. arXiv:2404.18861, 2024. [arXiv](https://arxiv.org/abs/2404.18861)

Zhao, H., Zhang, H., Zhao, H., et al. Cobra: Extending Mamba to Multi-Modal Large Language Model for Efficient Inference. AAAI, 2025. [arXiv](https://arxiv.org/abs/2403.14520)

Ma, J., Li, F., Wang, B. U-Mamba: Enhancing Long-range Dependency for Biomedical Image Segmentation. MICCAI, 2024. [arXiv](https://arxiv.org/abs/2401.04722)

Raja, S., Desueza, W., Joshi, A. Integrated GPU Core for Mamba-3. arXiv:2611.20409, 2026. [arXiv](https://arxiv.org/abs/2611.20409)

Muñoz, J. P., Yuan, J., Jain, N. Mamba-Shedder: Post-Transformer Compression for Efficient Selective Structured State Space Models. NAACL, 2025. [PDF](https://aclanthology.org/anthology-files/pdf/naacl/2025.naacl-long.195.pdf)

Ibrahim, F., Liu, G., Wang, G. Beyond ZOH: Advanced Discretization Strategies for Vision Mamba. arXiv:2604.20606, 2026. [arXiv](https://arxiv.org/abs/2604.20606)

Schiff, Y., Kao, C.-H., Gokaslan, A., et al. Caduceus: Bi-Directional Equivariant Long-Range DNA Sequence Modeling. ICML, 2024. [PDF](https://pmc.ncbi.nlm.nih.gov/articles/PMC12189541/)

Ma, M., Liu, G., Cao, C., et al. HybriDNA: A Hybrid Transformer-Mamba2 Long-Range DNA Language Model. arXiv:2502.10807, 2025. [arXiv](https://arxiv.org/abs/2502.10807)

Duan, Q., Huang, B., Song, Z., et al. JanusDNA: A Powerful Bi-directional Hybrid DNA Foundation Model. NeurIPS, 2025. [PDF](https://proceedings.neurips.cc/paper_files/paper/2025/file/638fdcfbbe10b2040b0b2b0dbfb2b2c0-Paper-Conference.pdf)

Wang, Z., Kong, F., Feng, S., et al. Is Mamba Effective for Time Series Forecasting? arXiv:2403.11144, 2024b. [arXiv](https://arxiv.org/abs/2403.11144)

Dai, Y., Ma, O., Zhang, L., et al. Is Mamba Compatible with Trajectory Optimization in Offline Reinforcement Learning? NeurIPS, 2024. [PDF](https://papers.nips.cc/paper_files/paper/2024/file/5c186016d0844767209dc36e9e61441b-Paper-Conference.pdf)
