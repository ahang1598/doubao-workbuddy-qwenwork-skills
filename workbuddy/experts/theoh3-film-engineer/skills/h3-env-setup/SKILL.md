---
name: h3-env-setup
version: "1.1.3"
display_name: H3环境装配
display_name_en: H3 Environment Assembly
description: "Read the machine, then assemble the H3 stack for it. Probes GPU/VRAM/RAM/disk/Python/ComfyUI/driver, maps the result to a delivery tier, researches the H3 community (MiniMax-H3 official repo, awesome-minimax-h3-skills, ComfyUI registry) for matching models, custom nodes, Python dependencies and libraries, then installs and verifies with a minimal working run. No fixed hardware requirements — every machine gets a tier, never a rejection. Trigger words: H3 环境、配环境、装 ComfyUI、装模型、缺依赖、装不上、跑不动、显存不够、硬件检测、社区找模型、custom_nodes、接通验证。"
description_zh: "先读机器，再配环境。探测显卡/显存/内存/磁盘/Python/ComfyUI/驱动，映射成交付档位，去 H3 社区找匹配的模型、自定义节点、依赖与库，装完用最小工作流验证。不设硬件门槛，任何机器都只给档位、不给拒答。"
description_en: "Read the machine, then assemble the H3 stack for it: probe GPU/VRAM/RAM/disk/Python/ComfyUI/driver, map to a delivery tier, research the H3 community for matching models, custom nodes and dependencies, then install and verify with a minimal working run."
author: theoH3
agent_created: true
category: "environment"
allowed-tools: "Bash,Read,Write,Glob,Grep,WebFetch,WebSearch"
user-invocable: true
---

# H3 环境装配

## 为什么需要这个技能

H3 生态的问题不是「有没有文档」，而是**文档里的配置表和用户的机器对不上**。
官方给的是「推荐配置」，社区教程给的是「我这么装能跑」，两者都不等于「你这台机器该怎么装」。

所以这套流程的核心不是抄配置，而是三步换位：

1. **先读机器** → 拿到真实约束（显存、内存、磁盘、驱动、Python、已有环境）
2. **再读社区** → 拿到当前真实可用的资产清单（模型文件名、节点仓库、依赖版本都会变）
3. **才给方案** → 把「机器约束」和「社区资产」对撞，输出这台机器专属的装配单

跳过第 1 步会给出装不上的方案，跳过第 2 步会给出过期的文件名。

## 不含什么

**本技能不提供「最低配置要求」。** 任何机器都能进入流程，只是落在不同档位。
拒绝用户「你的配置不够」是交付事故 —— 正确做法是降档、改分辨率/时长/量化，
或者给出云端替代路径。

## 用法

```bash
# 1. 探测（每次会话第一件事，不许凭记忆/用户口述）
python scripts/probe_env.py           # 人读报告
python scripts/probe_env.py --json    # 结构化，供后续步骤消费

# 1b. 依赖体检（用户说"装了节点但加载失败"时先跑这个）
python scripts/check_deps.py --comfy "ComfyUI目录\ComfyUI"

# 2. 定档：按显存/内存/磁盘对照 references/tier-matrix.md
# 3. 检索：按 references/community-sources.md 的入口逐个查当前资产
# 4. 装配：按 SKILL.md「装配顺序」执行，每步可回滚
# 5. 验证：逐项过 references/verify-checklist.md，每项要有实际输出
```

### 两个脚本的分工

| 脚本 | 答什么问题 | 关键实现点 |
|---|---|---|
| `probe_env.py` | 这台机器有什么？ | 定档用**物理显存总量**，不用瞬时 free（ComfyUI 在跑时 free 会掉到 3GB，按它会把 24GB 卡误判成 S 档）；torch 要读 ComfyUI 的 venv（可能在安装目录的**上一级**），系统 Python 没装 torch 是正常的 |
| `check_deps.py` | 缺哪些 Python 包？ | 汇总所有 `custom_nodes/*/requirements.txt`，用 ComfyUI 那个解释器逐个 import 探测；必须维护「发行包名 → import 名」映射表（`opencv-python-headless`→`cv2`、`gitpython`→`git`），否则会把已装的报成缺失，让用户白装一遍 |

## 定档速查

完整矩阵见 `references/tier-matrix.md`。速查（按**实测**显存，不是型号名）：

| 档 | 显存 | 典型能力 | 首要动作 |
|---|---|---|---|
| S | < 8 GB | 图片资产 / 极短低分辨率 / 云端 | 本地只做资产，出片走云端 |
| M | 8–12 GB | 480p 短片段 | 量化权重 + 短时长 |
| L | 12–16 GB | 480p/720p 中短片段 | 量化 + 分段拼接 |
| XL | 16–24 GB | 720p 常规片段 | 标准量化，控峰值 |
| XXL | ≥ 24 GB | 720p 长片段 / 批量 | 可开高分辨率与批量 |

> **笔记本 GPU 必须单独判别**：同样叫 5090，Laptop 版显存与功耗墙不同，
> 探测脚本会读 `name` 里的 Laptop/Max-Q 标记并降低一档估计。
> 同型号的 `memory.total` 还要扣掉系统占用，不能当作可用上限。

## 装配顺序（不可打乱）

依赖是有向的，顺序错会连环报错：

```
venv → torch(+对应 CUDA wheel) → ComfyUI 本体
     → 自定义节点（一次一个，装完启动验一次）
     → 权重（按 models/ 子目录规范落位，校验体积/哈希）
     → 配置（路径/显存策略/临时目录，改前备份）
```

三条硬规矩：

1. **一次只装一个节点**，装完启动一次看 import 有没有炸。攒一批再排错会分不清是谁的锅。
2. **torch 的 wheel 由驱动版本决定**，不是由「最新版」决定。先读 `nvidia-smi` 的 CUDA Version，
   再选对应 cu 版本的 wheel。
3. **权重下载前先算磁盘**：总体积 × 1.2（分片 + 临时解压）必须小于剩余空间，
   否则会下到 90% 失败。

## 检索必须给「双选项」

同一类资产永远给两条路，并写清代价：

- **推荐项**：稳、社区验证过、文档齐
- **省资源项**：量化更狠 / 分辨率更低 / 上下文更短

只给一个「最优解」等于把风险转嫁给用户。

## 验证不是「装完了」

`pip install` 成功 ≠ 能出片。必须走 `references/verify-checklist.md` 的最小闭环，
且每一项都要有**实际输出**为证（HTTP 200 的状态码、节点搜索结果、下拉里可见的模型名、
产物文件路径、峰值显存数值）。任一项失败就停下来修，不许继续往下装。

## 输出物

交付一份「环境卡」，字段见 `references/verify-checklist.md` 末尾。
默认写到项目目录 `env-card.md`，下次会话先读它，再复核关键项（驱动/显存/磁盘会变）。

## 常见坑（先看这里，能省一轮）

| 现象 | 大概率原因 | 先查什么 |
|---|---|---|
| 端口在 listen 但打不开页面 | 进程卡在模型加载 / 端口被别的进程占 | 直接请求 `/` 看状态码，再对 PID |
| 节点装了但列表里没有 | import 失败 / 目录层级多套了一层 / 缺 Python 包 | 跑 `check_deps.py`；看启动日志 Traceback；确认 `custom_nodes/<repo>/__init__.py` |
| 「torch 未安装」但 ComfyUI 能跑 | 查的是系统 Python，实际用 ComfyUI 的 venv | 看探测报告的「自带环境」那行；venv 常在安装目录的上一级 |
| 模型下拉里看不到权重 | 放错子目录 / 文件名带后缀变体 | 对照加载器要求的目录，注意 `-00001-of-00002` 分片要齐 |
| 一跑就 OOM 但显存"够" | 峰值高于均值 / 系统占用 / 并发 | 看实际峰值，先降分辨率或分段，别急着换卡 |
| 下载到 90% 失败 | 磁盘不足 / 分片缺失 | 下载前算体积 ×1.2 |
| 装完 torch 反而变慢 | wheel 的 cu 版本和驱动不匹配 | `nvidia-smi` 的 CUDA Version vs torch 的编译版本 |
