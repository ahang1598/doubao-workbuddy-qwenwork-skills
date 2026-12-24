# CH01 实战沉淀：静默失效与逐镜帧数（2026-10-20）

> 来源：CH01 首集（54 镜 / 382.30s）生产验证。
> 配套技能章节：`SKILL.md §9.14`。本文件是完整记录，SKILL §9.14 只留不可替代的结论。
> 核心主题：**让失败显形**。CH01 最大的坑不是某个算法错，而是「脚本假设文件存在/完整，失败时却不报错」，错误被层层放大。

---

## 0. 一句话总纲

> **任何「文件已存在 / 表一致 / 配置已生效」的断言，都必须实查后才有资格成立；凡是假设，必在某一环静默失效。**

CH01 的所有修复都围绕这条：把「静默吞错」改成「该报错就报错」。

---

## 1. 静默失效（silent failure）四类形态

### 1.1 🔴 dub-index 相对路径双重前缀（最严重，已修）

- **现象**：`voices/dub/_dub_index.json`（109 条）的 `file` 字段存的是 **theoH3 根目录相对路径**（`data\projects\...\voices\dub\CH01-A\xxx.wav`），但 12 个消费方用 `os.path.join(base, file)`，而 `base` 又指向 theoH3 根目录 → 路径被双重前缀成 `root/data/projects/.../data/projects/.../xxx.wav`，文件找不到。**大多消费方不抛错，静默跳过** → 配音/混流缺素材却看似成功。
- **根因**：索引存相对路径 + 消费方又拼根目录，二者约定不一致。
- **修复**：把 109 条 `file` 全部规范化为**绝对路径**（`项目目录/data/projects/...\voices\dub\...`）。消费方三种解析方式（silence_trim 式 / make_voice_exec 式 / 绝对直读）全部验证通过。
- **铁律**：
  1. 索引/清单里的路径，**要么全绝对**，要么消费方统一用「相对清单自身所在目录」解析。
  2. **绝不允许「相对路径 + 又拼根」**这种混合约定。
  3. 路径拼接后必须 `assert os.path.exists(...)`，缺失立即报错，不要 try/except 吞掉。

### 1.2 🔴 shots 缺 frames 列 → 时长错配（已修）

- **现象**：DB `shots` 表只有 `duration_seconds`，渲染引擎按 profile 固定帧数（如 145 帧）出片 → 3.0s 镜头出成 6s，13.6s 出成 6s，节奏全乱且**无报错**。
- **根因**：帧数不是 per-shot 推导，而是 profile 默认值；`duration_seconds` 与出片帧数脱节。
- **修复**：
  - `ALTER shots ADD frames INTEGER`；按 `h3_nearest_frames(duration_seconds, 24)` 回填（5+17n 网格，73→328 帧）。
  - 新增 `_resolve_shot_frames(row, sp, fps, override)` **单一真源**，优先级 `override > 列 > 时长 > profile`。
  - **一致性守护**：`abs((frames-1)/fps - duration_seconds) > 0.5` 立即抛 `ValueError`（坏数据不再静默通过）。
  - `frames_override` 透传 `render_shot_generic → build_workflow`。
- **验证**：54/54 解析一致，0 违例；守护对损坏行确实抛错。
- **备份**：`project.db.bak_frames_20261020_080539`。

### 1.3 🔴 环境变量错配（THEOH3_PROJECT_DIR vs DIRECTOR_PROJECT_DIR）

- **现象**：脚本靠 env 定位活动项目，env 没设或指错 → 默认落到别的项目目录，误改别的数据，却报「代码写错了」。
- **铁律（环境变量双保险）**：
  1. 同时探测 `THEOH3_PROJECT_DIR` 与 `DIRECTOR_PROJECT_DIR`，任一命中即可。
  2. 任何写数据脚本开头先 `bootstrap_env()`，**打印并断言项目身份**：
     ```python
     info = PRJX.bootstrap_env()
     print('PROJECT =', info['title'], '|', info['dir'])
     assert '目标项目名' in info['title'], '先在导演台切换活动项目'
     ```
  3. 活动项目是**全局状态**，与工作目录无关；在 A 目录里改 B 数据是经典误判。

### 1.4 显存守护静默失效（历史，已修，见衡器）

- 原 `PF.vram_used_gb()` 方法不存在 + `except` 吞错 → OOM 保护从未生效。
- 已修：阈值实时探测 + 边距推导（`R.VRAM_*_GB` 自适应）；改任何配置先跑 **probe 单镜**验 ≤ 安全线。

---

## 2. 逐镜帧数模式（per-shot frame resolution）

- **规格真源 = `render_spec.py`**（全项目唯一），禁止业务脚本另写一套帧数/分辨率。
- H3 帧网格：`5 + 17n`（n≥0）；`h3_valid_frames` 吸附，`h3_nearest_frames(dur, fps)` 取最近。
- `length` 参数**只向上吸附**（snap up）；训练区间约 124–362 帧；硬上限 3600。
- **一致性守护必须内置**：帧↔时长差 >0.5s 立即抛错，不让坏数据进渲染。

---

## 3. 720P-OOM 纪律（2026-10 旧机 16GB 独显实测 · 历史对照）

> ⚠️ 本节数值是**旧机实测，勿套用到新机**（RTX 5090 Laptop 24GB）；
> 当前阈值一律以 `render_spec.VRAM_SAFE_GB / VRAM_ABORT_GB` 实时探测为准。

| 配置 | 峰值显存 | 结论 |
|---|---|---|
| 896×512 无音轨 | ~5.1GB | ✅ 安全 |
| 896×512 带音轨 | ~14.6GB | ⚠️ 临界（prod） |
| 720P 1280×720 / 175帧 / 带音 | ~15.22GB | ❌ **必 OOM** |

- `prod` = 896×512 带音（~14.6GB，临界）；`prod_720p_na` **不可用于本机**（缺 `prod_896_na` 无音档）。
- **launcher 默认档必须指向 896×512**，禁止默认 720p；需新增 `prod_896_na`（896×512 无音 ~5.1GB，稳）。
- 音频 VAE 是大头：关音轨同卡可上高一档分辨率。

---

## 4. 声线卡纪律（配音）

- 「**里正平直、无起伏、不是放慢**」——放慢 ≠ 沉稳；降速会拖节奏且 CPS 失真。
- 参数映射走 `08_音色设定表`；`forbid_completion` / `target_cps` / `cps_in_table` 必须随台词写入 dub 索引，否则下游混流无据可查。
- 自动对齐：av_mix 的 `shot_duration` 取自**渲染成片 ffprobe 实测**，逐镜帧数自动对轴，无需改 av_mix。

---

## 5. 交叉验证纪律（杜绝假设）

- 任何「文件存在 / 表一致」断言，必须实查：
  - DB：`PRAGMA table_info(<t>)` 先打印 schema，再 `SELECT`；不要凭记忆写审计（曾误报 `no such column: mode`）。
  - 文件系统：`os.path.exists` / `glob`，不要假设路径形态（theoH3 根相对 vs 项目内相对，差一层目录）。
- 跨表审计：`prompt_versions`(54) / `reference_bindings`(147，0 孤儿/0 软删/0 缺文件) / `media_assets`(9) 三表交叉印证一致性。
- 审计脚本**先打印 schema 再比对**，避免列名假错；False-positive（如 wav 缺 109 条）多是路径解析错，不是真缺。

---

## 6. 已落地的代码/配置改动（THEOH3 侧，备查）

| 文件 | 改动 | 备份 |
|---|---|---|
| `项目目录\render_engine.py` | 6 处：`_shot_row` 取 frames、`_resolve_shot_frames` 单一真源、`render_shot_generic`/`build_workflow` 加 `frames_override` 透传、行 396 帧数取值改走 override | — |
| `project.db` | ALTER `shots` ADD `frames` + 回填 54 行 | `project.db.bak_frames_20261020_080539` |
| `voices/dub/_dub_index.json` | 109 条 `file` 相对→绝对 | `_dub_index.json.bak_pathnorm_20261020_081137` |
| `manifest.jsonl` | 追加 `ch01_per_shot_frames_sync` 运行记录 | 追加式，无覆盖 |

---

## 7. 仍待办（pending，需用户裁决 / 外部条件）

| 项 | 性质 | 状态 |
|---|---|---|
| EP01 分集重裁（234.67s vs 150s 规格） | 创作决策，需用户 | 待裁决 |
| 试听包 19 角色听审 + 9 双 take 初选 | 创作决策，需用户 | 待用户 |
| launcher 默认档冲突 + 缺 `prod_896_na` | 代码改动 | 待实施 |
| av_mix 三处修复（P0 env mode / P1 MIN_VOICED_SEC=0.20·MAX_TAIL_SILENCE=1.5 / P2 DUCK_THRESHOLD 0.03→0.0025） | 代码改动 | 待实施 |
| 896×512 连渲稳定性测试 | 需 ComfyUI 在线（当日 502） | 阻塞于环境 |

---

## 8. 给专家团的行动项（已并入 lead / README / plugin.json）

1. **静默失效铁律**写入主理人 SOP（见 lead.md），与显存铁律同级。
2. **逐镜帧数 + 环境变量双保险**写入施工铁律。
3. 新增 3 名成员补 CH01 暴露的缺口：
   - **配音数据治理（dub-data-steward，已并入拟声）**：台词与配音数据治理，专职防 1.1 类静默失效。
   - **较真（engine-ab-evaluator）**：引擎 A/B 客观评测，避免「凭感觉选模型」。
   - **音砌（chapter-sfx-designer）**：分章音效/环境声设计，补声画上游空白。
