# 2026-11-07 渲染入库断点 + LoRA 自动解析误判全记录

> 案例项目：某历史题材剧theoH3，项目短码 `xxxxxxxx`
> 发现路径：26 个 N 镜批量渲染收尾 → 审计 manifest + 抽帧画质复核
> 实际收益：**避免了 26 镜 × ~8min 的无谓全量重跑**（对照同日另一起「209 镜全废 / 9.8h 算力」事故）
> 定位：本文是**工程纪律**级知识，与「显存铁律」「静默失效铁律」「资产三层同步铁律」并列。
> 证据强度说明：§4 的画风结论是**语义抽检级**（多人眼抽帧复核），非像素级同 seed A/B——
> 计划中的 C 版（无 LoRA）probe 因会话中断未跑完，文中已如实标注，不夸大。

---

## 0. 一句话结论

**渲染成功 ≠ 已交付；配置错误 ≠ 画质事故。**

发现某批镜头的参数配置「看起来不对」时，正确顺序是
**先抽已有成片建基准 → 再 probe 单镜拿对比数据 → 最后才决定要不要重跑**，
绝不是「发现配置错 → 立刻全量重渲」。

---

## 1. ★ 静默失效第三例：`submit+poll` 绕过 `sync_takes`，产物成「磁盘孤儿文件」

### 症状（最迷惑人的地方）
- 自定义渲染脚本跑完，`poll()` 返回 OK，MP4 在 `output/shots/<proj>/<shot>/` 里好好躺着
- 抽帧看画面也正确
- **但数据库里这个镜 0 条 take**；另一个镜的 take 还指着更早一版失败成片
- 导演台/时间线看到的完全是旧状态，前端不报错

### 根因链
```
主链 render_engine.render_shot_generic(shot_id, ...)
  → submit(wf) → poll(pid)
  → _merge_audio_into_mp4()
  → DF.sync_takes(shot_id, context=...)   ← ★ 唯一入库点
  → manifest._rec("done", ...)
  → return True

自定义脚本（如首帧注入专项）
  → RE.submit(wf) → RE.poll(pid)          ← 只到这，没有 sync_takes
  → 打印 [DONE] OK
  → 结束
```

**`sync_takes` 不在 `submit/poll` 里，是 `render_shot_generic` 尾部的独立一步。**
任何「自己拼 workflow + 直接调 submit/poll」的脚本都会静默跳过它。
这是继「OOM 保护 `except` 吞错」「参考图软删后 `prepare_refs` 静默跳过」之后，
**同一族的第三个静默失效**：文件在、看着正常、链路不报错、但系统状态没更新。

### 判据（别靠猜）
```sql
SELECT shot_id, COUNT(*) FROM takes WHERE shot_id IN (...) GROUP BY shot_id;
```
磁盘 `.mp4` 数量 ≠ take 数量 ⇒ 必有孤儿文件。
另可查 `manifest.jsonl`：**绕主链的渲染不会写 `phase=render` 记录**，
所以「MP4 有时间戳，manifest 里找不到对应行」也是强信号。

### 为什么六维审计没抓到
程序化六维只验规格（时长/分辨率/fps/音轨/帧数/文件存在），
**不验「这个成片有没有进 take 表」**。文件存在 ≠ 交付完成。

---

## 2. 收尾入库 SOP（可复用五步，幂等）

参考实现：`项目目录\_finalize_n16n17.py`（`--plan` 干跑 / `--yes` 真跑）

| 步 | 动作 | 关键约束 |
|---|---|---|
| 1 | 列出该镜目录全部 `.mp4`，按**时间戳**定最终版 | 判版本靠 mtime + 备份目录，**别靠文件编号猜** |
| 2 | 中间版 `shutil.move` 进归档目录（**不删**） | ★ **被现有 take 的 `local_video_path` 引用的文件跳过归档**，否则路径悬空 |
| 3 | 旧的失败版 take → `status='rejected'` + 写 `notes` 失败原因 + `rating=1` | 幂等：只在它还是 `candidate` 时改 |
| 4 | 调 `DF.sync_takes(shot_id)` | 它自带幂等（文件名+mtime）、ffprobe 实测规格、provenance、零费用 job 补录 |
| 5 | 回读校验：`每个镜恰好 ≥1 条 candidate take` | 打印清单逐行确认，不打印到 stdout 就等于没验 |

> ★ 「被引用文件不归档」是本次新踩出来的细节：第 2 步若把所有旧文件都移走，
> 第 3 步标 rejected 的 take 会指向一个不存在的文件，交付审计时反而多一个 FAIL。

---

## 3. LoRA 自动解析双 bug：全项目实体 + 名称关键词

### 现象
`manifest.jsonl` 里 370/418 条 render 记录都带着同一组角色 LoRA：
```
h3_anime_lora.safetensors   strength=0.6
h3_animal_lora.safetensors  strength=0.7
```
而这个项目是**写实明代历史剧**，全片没有一个动物/萌宠角色，动物 LoRA 完全不该出现。

### 根因（两层，都在 `lora_control.resolve`）

**① 解析输入是「全项目实体」，不是「该镜出现的实体」**
`render_engine.render_shot_generic` 里自动解析这么取数：
```sql
SELECT kind, name, description, traits_json FROM entities LIMIT 60
```
把**项目里前 60 个实体**的 name + description 混成 tags，逐个喂给 `resolve()`，
命中的 LoRA 合并去重后**挂到当前这一镜**。
⇒ 只要库里**存在**某实体命中关键词，**所有镜**都会挂上对应 LoRA，
与该镜实际有没有这个角色无关。（`THEOH3_AUTO_LORA=0` 可整体关掉自动解析。）

**② 中文名称误命中 `ANIMAL_HINT`**
```python
ANIMAL_HINT = ("动物","萌宠","宠物","龙","恐龙","兔","狐",...,"兽","幼崽","崽")
```
实体「副将」名字含「**龙**」→ 命中 → `rname="animal"` →
挂 `h3_animal_lora(0.7)`，尽管他是个真人武将、且没出现在任何一镜的参考绑定里。

**③ 配置层放大**
`lora_profile.json` 的 `roles.human.lora_name` 被配成 `h3_anime_lora`（动漫风），
而所有无专属绑定的 character 实体都 fallback 到 `HUMAN_DEFAULT="human"`。
⇒ 写实主角全部走动漫路线。
（本机其实有正确件：`roles.human_realistic → h3_community/h3_realism_people.safetensors`(0.7)，
只是 `human` 默认路线没指过去。）

### 复现 / 自检命令
```python
import lora_control as LC
# 用与 render_engine 相同的 entities 取数方式喂进去，看 resolve 吐出什么
print(LC.resolve(scene=None, entities=ents, accel=None))
```
**把 `resolve()` 的结果和「本镜真正出现的角色」对照**，不一致就是 bug——
别只看 manifest 记录（manifest 只忠实记录 resolve 的输出，不判对错）。

### 修复方向（未执行，需 probe 后决定）
1. 给主角在 `lora_profile.json.characters` 配绑定（`enabled=false` + `fallback_role=human_realistic`）
2. 或把 `roles.human` 指向 realism 件
3. **更根本**：把自动解析的输入从「全项目实体」改成「本镜 `reference_bindings.source_entity_id`」
4. 改完必须按 `guardrails.require_probe_after_change: true` 做单镜 probe 才能进批量

---

## 4. ★ 反直觉实证：配置错了，画质却没崩

### 关键认知修正（差点导致误判）
一开始以为「26 个 N 镜全挂 anime+animal」，复查后发现**两条渲染链行为不一致**：
- 24 个常规镜走 `_batch_render_n.py → render_shot_generic` → 自动解析 → **挂 LoRA**
- N16/N17 踩背专项走自定义 `_render_firstframe.py`，其 `build_workflow(...)` **没传 `loras` 参数**
  → `if loras:` 为假 → **完全无角色 LoRA**

所以「带 LoRA」的样本是那 24 个常规镜（`gen_00001_.mp4`），
N17 的首帧注入版 `gen_00003_.mp4` 其实是「无 LoRA」样本。
**不先分清这个，A/B 基准就整个错了。**

### 实证结果（vision 逐帧复核）
| 样本 | LoRA 状态 | 画风判定 |
|---|---|---|
| N13（解甲铺路） | anime+animal | **写实电影质感**：皮肤毛孔/胡茬、甲片金属反光磨损、水面摄影式景深虚化、低饱和冷灰调、**无任何手绘描边** |
| N22（看水中倒影） | anime+animal | **写实电影质感**：血迹湿润晕染、护心镜反光层次、无描边 |
| N17 `gen_00003`（首帧注入） | 无 LoRA | **写实电影质感** |

### 结论与边界
- **ref2va 的写实参考图主导了画风**，0.6 强度的动漫 LoRA 被压住，未造成可见动漫化。
  动物 LoRA 是明确的配置错误，但在此强度下同样未见可感知的画风偏差。
- ⇒ **「配置错误」与「画质事故」是两件事**。前者要修（防未来踩坑），
  **后者要拿画面数据证明才成立，不能凭配置推断**。
- ⇒ 据此**否决了「26 镜全量重跑」**。省下约 26×8min 算力 + 一堆回归风险。
- ⚠️ 边界：这是**语义抽检级**结论（抽中间帧人眼复核），不是同 seed 像素级 A/B；
  低强度 LoRA 可能有细微质感差异未被抽帧捕获。若将来要做「画质最优化」，
  仍需补严格 probe（见 §7）。但「是否存在成批废片」这个决策，抽检已足够。

---

## 5. 两条渲染链参数不对齐：自定义脚本必须显式对齐主链

| 参数 | `render_shot_generic`（主链） | 自定义 `submit+poll` 脚本 |
|---|---|---|
| 参考图 | `prepare_refs()` + 桥接帧 | 需自己调，容易漏桥接 |
| 音色参考 | `prepare_audio_refs()`（含台词判断） | 需自己判断，漏了会显存超限 |
| 角色/加速 LoRA | `LC.resolve()` + `LC.inject()` + `normalize_accel_lora()` | **默认全都不做** |
| 加速件归一化 | 有 | **手工直提 `/prompt` 会绕过**（专家铁律 8） |
| take 入库 | `DF.sync_takes()` | **无**（本文 §1） |
| manifest 留痕 | `_rec("done", ...)` | **无** |

**纪律**：任何绕开主链的自定义渲染脚本，收尾时逐项对照上表补齐；
至少必须补 `sync_takes` 与 manifest 留痕，否则产物不可交付、不可追溯。
这正是专家铁律 8「参数有真源，改错地方等于没改」的延伸：
**不是「改错地方」，是「根本没走那条链」**。

---

## 6. AddGuide 首帧硬锁：H3 超纲动作的唯一可行解

### 问题
H3 **不会主动发明人体接触**。「士兵脚踩主将背过泥潭」这类多体承重动作，
ref2va 直接渲染会走**安全降级**：士兵站到身侧，全程无接触。
把 prompt 写再细（「first foot steps onto his back」）也没用——
**H3 只执行状态，不执行时序**（专家核心能力 1）。

### 解法（本机实测成功）
1. Qwen-Image 先出一张「脚**已经**踩在背上」的定格首帧图
2. `MiniMaxH3AddGuide` 把它硬锁 `frame_idx=0`，让 H3 从这张图往后演化
3. 接线（`_render_firstframe.py` 已验证）：
   - `TimelineDirector.conditioning(0)` → `AddGuide.positive`
   - `TimelineDirector.latent(1)` → `AddGuide.latent`（**只作参考，不透传**）
   - `VAELoader(0)` → `AddGuide.vae`；`LoadImage(0)` → `AddGuide.image`
   - `AddGuide.positive(0)` → `BasicGuider.conditioning`（原 `[dir,0]` 改指向）
   - `SamplerCustomAdvanced.latent_image` **保持 `[dir,1]` 不变**
   - `frame_idx = 0`
4. 接线原理另见 `h3mise-integration.md` §3（那里讲多帧锚定与 latent 回源），
   区别是**这里用它来强制「已经发生的接触」这个初始状态**

### ★ Qwen 首帧图 prompt 写法（本次最大踩坑）
| 写法 | 结果 |
|---|---|
| 「一只脚踩在背上」（模糊，只描述局部） | **只画主将单人**，没有踩背士兵 |
| 「**两个士兵** + **第二个士兵的脚**踩在**第一个士兵**背上」（明确两人关系） | 成功，接触点清晰 |

配合 seed 也关键（880137 失败 → 880138 成功）。
**生成「关系」而不是「局部」**：多体接触类首帧图必须把主体数量和相互关系写全，
否则生图模型按最省力解只画一个人。

### 验证
抽 0.5/2/4/6s 多帧复核，草鞋底压进甲背/肩甲的接触点清晰、造型锁一致。
**首帧图能生成 ≠ 成片保持接触**，必须多时间点抽帧（H3 可能中途把人分开）。

---

## 7. A/B probe 严谨法（补 `theoh3-engine-ab-evaluator` 现有铁律）

在「固定变量 / 实机 A/B / 样本留存」之外，本次补三条：

1. **先抽已有成片建基准，再决定要不要跑 probe**
   很多时候「现状版」已经躺在磁盘上，先抽帧看清它到底是什么水平，
   可能直接得出「无需重跑」的结论，省掉整轮渲染。
2. **probe 产物落独立目录，不入库、不污染正式 take**
   构建后手改 `SaveVideo` / `SaveAudio` 的 `filename_prefix` 到
   `shots/<proj>/<shot>/probe_<variant>/gen`，绝不与正式产物共用目录。
3. **唯一变量 + 其余全对齐**
   若基准镜走了首帧注入，probe 版也必须带同一张首帧图 + 同一 AddGuide 接线，
   否则画面内容变了，画风对比会混入内容差异（`_probe_lora_ab.py` 即按此设计）。
   显式传 `loras=[...]` 并设 `THEOH3_AUTO_LORA=0`，防止自动解析偷偷插变量。

---

## 8. 决策纪律：发现配置错误时的正确顺序（P0）

```
① 分清哪些成片真的带这个配置（别把不同渲染链混为一谈）  ← 本文 §4 的认知修正
② 抽已有成片建基准，判定「是否已有可见画质事故」          ← 语义抽检即可决策
③ 若无事故 → 只修配置 + 留档，禁止全量重跑
④ 若有事故 / 想做最优化 → 单镜 A/B probe（§7）拿数据
⑤ 改完配置必须按 guardrails.require_probe_after_change 验证再进批量
```
反面教材：同日「209 镜全废 / 9.8h」事故 = 没验就全量跑；
本次若「发现 anime LoRA → 直接重渲 26 镜」= 没验就全量重来，同一类错误。

---

## 9. 可复制核对清单（每批渲染收尾）

- [ ] 每个 shot 的磁盘 `.mp4` 数 == 有效 take 数（无孤儿文件）
- [ ] 每个 shot 恰好 ≥1 条 `candidate` take，失败版已 `rejected` + 写明原因
- [ ] `manifest.jsonl` 有对应 `phase=render` + `status=done` 留痕
- [ ] 自定义脚本已补齐 `sync_takes` / 音色参考判断 / 加速件归一化 / 参数对齐（§5）
- [ ] `LC.resolve()` 输出 vs 本镜实际角色一致（无跨实体误挂）
- [ ] 首帧注入类镜头：多时间点抽帧确认「接触/关系」在全片保持，不只验第 0 帧
- [ ] 若改过 LoRA/规格配置：单镜 probe 已跑 + 差异有数据支撑

---

## 10. 本次明确**不**沉淀的内容（项目特定，留在项目日志/脚本里）

| 内容 | 去向 |
|---|---|
| N16/N17 具体 take id、`gen_0000N` 编号、26 镜清单、62 镜编译输入 | 项目工作日志 `2026-11-05.md` |
| `_finalize_n16n17.py` / `_probe_lora_ab.py` 脚本本体 | `项目目录\`（项目工具，非通用能力） |
| 帧数粗档位 bug、`prepare_audio_refs` 台词判断、`deleted_at=''` 等数据模型坑 | 项目日志（多为本项目一次性修复，且已在代码注释里） |
| `guardrails.vram_ceiling_gb=15.2` 与本机 24GB 不符 | 仅记一笔：配置漂移，改配置时一并校正，不单独进技能 |

---

## 附：本文要同步到的四份副本（2026-11-07 复核，重要）

`minimaxh3-drama-tool` 存在**多份路径**（用户级技能 + 各专家/专家团内嵌副本），但物理文件不是多份：

| 副本 | 位置 |
|---|---|
| 用户级技能 | 用户级 skills 目录 |
| 专家内嵌 | h3-filmpro-engineer / theoh3-film-engineer 内嵌 skills |
| 专家团内嵌 | theoh3-ops-team 内嵌 skills |

**实测结论（单一真源）**：
- references 目录下的 .md 文件在各处是 **NTFS 硬链接、同一物理文件**，改一份多处同步；
  新增 / 修改 lessons **不需要多处齐写**，写任意一份即可。
- **只有 `SKILL.md` 会分叉**（独立文件，行尾 LF / CRLF 也不同）。改完必须校验
  各处 `SKILL.md` 的 md5 一致，否则换专家 / 换专家团会话读不到新章节。
- ⚠️ **写入必须原地覆盖**（`open(p,'r+b')` → `seek(0)` → `write` → `truncate`），或就地文本替换；
  **先删除再新建会断开硬链接**，之后多处 references 会静默分叉。

### ★ 03:20 补充复核：判定手段与例外（不是推翻，是补全）

**判定链接类型只认 PowerShell `Get-Item -Force`**，另两个命令在 junction 路径下会误报：
| 命令 | 结果 | 是否可信 |
|---|---|---|
| `(Get-Item -Force $p).LinkType` / `.Target` | `HardLink` + 3 条目标路径 | ✅ **唯一可信** |
| `fsutil hardlink list $p` | 只列 1 条路径 | ❌ junction 路径下漏报 |
| Git Bash `stat -c 'links=%h'` | 全部 `links=1` | ❌ 对 Windows 硬链接计数不准 |

**例外（仍须显式同步）**：
1. **references 目录下的 .md 文件（9 条 wf 系列 API 文档、`qwen21_registry.md`、
   `h3-anthology-official.md`）是独立物理文件**，inode 各不相同，
   **不在硬链接组内** —— 改动必须逐个拷到两个专家包，否则平台打包会漏。
2. **`SKILL.md` 是独立物理文件**（三处 inode 不同），不在硬链接组内 —— 改完必须显式同步 + md5 校验。
3. `.md` 硬链接是 **03:17 才建立的**；此前确为独立副本，曾出现本文用户级 296 行 /
   专家包 285 行的差异。看到旧笔记里的「三份必须齐写」是历史状态，不是错记。

**负向校验**（改完必跑）：
```powershell
# ① .md 是否仍是硬链接（应输出 HardLink + 3 条 Target）
(Get-Item -Force <用户级>/references/<任一.md>).LinkType
# ② 三份 SKILL.md 的 md5 应完全一致（独立文件，必须显式同步）
# ③ json/js 改动后逐个 md5sum 比对三处
```
```bash
# ④ SKILL.md 里引用的每个 references/ 路径都要能解析，无断链
# ⑤ 新增 .md 会在三处自动出现；新增 .json/.js 不会，必须手动拷
```
两个专家包改完跑 `validate_expert.py` + `register_expert.py`。
