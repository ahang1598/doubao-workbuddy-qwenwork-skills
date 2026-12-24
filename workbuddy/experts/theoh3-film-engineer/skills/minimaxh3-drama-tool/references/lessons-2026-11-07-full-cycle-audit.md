# 全周期铁律补遗（2026-10-23 ~ 2026-11-07）

> **定位**：MEMORY.md 只留索引，细节落在这里。本文件收录「四态盘点」后判定为
> **【未沉淀·值得补】** 的 12 条，按 5 块归并。已在技能/MEMORY.md 的主题、以及一次性
> 台账（索引口径、待拍板决策、装机排障）**不再重复**，见文末 §F 排除清单。
>
> **来源**：`项目目录/03_审计与复盘/` 99、100、101 号与资产审计报告；
> `00_总控/2026-11-06_Obsidian协同上线.md`；`docs/CONCLUSIONS.md`；
> `references/lessons-2026-11-07-asset-binding.md`、`lessons-2026-11-07-render-take-lora.md`。

---

## A. 资产内容正确性：结构全过 ≠ 内容正确（11-06/11-07 事故族）

### A1 ★ 资产替换三层同步，缺一层即事故
改资产必须同时改：① `entities.image_asset_id` ② **`reference_bindings.asset_id`**
（`prepare_refs()` 真正读的是这张表）③ 清理软删僵尸引用。
11-07 只改 ① ⇒ 209 镜裸渲染、**9.8 小时算力全废**。
详见 `lessons-2026-11-07-asset-binding.md` §2。

### A2 ★ 第五类静默失效，必须 fail loud
`_asset_src()` 找不到参考图会**静默跳过**，渲染照常 `success`、日志无 ERROR。
批量开跑前必须断言每镜 `refs>0`，缺一镜即中止；校验器要做**负向测试**。
另两例：`submit+poll` 绕过 `sync_takes` 产生「磁盘孤儿文件」；`lora_control.resolve`
按全项目实体+名称关键词误判。见 `lessons-2026-11-07-render-take-lora.md` §1/§3。

### A3 生效要三层验证，前两层过 ≠ 第三层过
DB（覆盖=shots 数 / 0 孤儿 / 0 软删）→ 磁盘（**以项目目录为根**逐文件 `isfile`）
→ 引擎运行时（单镜试片日志 `refs>0` + 抽帧看造型）。
**DB 判活陷阱**：活资产 `deleted_at=''`（不是 NULL，`IS NULL` 会误报 0 条）；
`tags_json` 不能判新旧（看 `file_name` 里的 `-prod1106`）；动手前先 `PRAGMA table_info`。

### A4 审计漏项：脸与道具比例（docs/资产审计 根因 A）
结构/语义六维全过 ≠ 内容正确。`asset_audit.py` 必须补两项检查：
「群像是否同脸」「道具比例是否正确」。只查字段与路径会放行错片。

### A5 prompt 内部自相矛盾 + 画布比例
箭矢案例：镞形 / 微距 / 正方形 1024² 三处矛盾 ⇒ 模型选「微距填满画面」，
杆:镞 2:1 且无箭羽。改**横长画布 1664×640**。
群像「every face distinct」是抽象要求，模型画不出差异 ⇒ **逐人点名**脸型/年龄/胡须/体型。

### A6 资产重抽禁与视频渲染并行
单卡显存叠加超限；且 `/interrupt` 是**全局**的，900s 超时会打断正在跑的 N20/N22 链。
重抽必须等 GPU 空闲、单独执行。

---

## B. 防幻觉与零干扰审计纪律（docs/99）

- **服务活着 ≠ 主链在用**：判断「谁在干活」不能看端口/进程，要看实跑数据。
  最硬证据是解析 **`/queue` 此刻正在跑的那条 prompt**；历史报告是快照，不能反推现状。
- **文档层 / 渲染层解耦**：实跑 prompt **不读任何 md**。整理只做在 Obsidian 呈现层；
  **物理重组文档会断掉出片脚本的相对路径，禁止**。
- **单一真值 / 零副本 / 原地挂载**：`theoh3-obsidian` 技能已固化「没有第二份副本、
  禁止把文档复制到别处编辑」；本条与 A2 的「单一真源」是同一原则在不同层的表现。
- 零干扰判据：改动前后各取一次**双快照**（队列 0/0、服务 HTTP 200、产物目录），
  只做只读取证，不提交 `/prompt`、不加载卸载模型。

---

## C. 社区接入断点：先接入，不是先卸载（docs/100 §9 + 101 §0/§2）

- **798 总节点 / 12 改写**：其余 786 个是 H3 主链节点。
  因「改写没用上」就按 `MiniMaxH3*` 前缀清节点包会**毁掉生产主干**。
- ★ **布局代差**：社区 `ollama_store.py:127` **只扫 `manifests/`**；
  本机 Ollama 0.40.13 清单在 **`manifests-v2/`**，全包零 `manifests-v2` 字面。
  ⇒ 实机 12 个改写节点 `ollama:` 下拉 **0 项**；`MINIMAX_H3_OLLAMA_MODELS` /
  `OLLAMA_MODELS` 未设、`models.json` 无 `ollama_stores` 键。**这是断点，不是模型没用**。
- **社区可就地读 Ollama GGUF**：`ollama:` 前缀直读仓库，不复制/转换/下载，
  且 **Ollama 服务不必在跑**（可停、禁用、甚至卸载）。见 `h3-community-standard-build.md:217`。
- **100 号 🟢 档被 101 号推翻**：Ollama 30B 17.95 + 27B 15.33 GiB 从「保留」升为
  **「应接入」**；8B GGUF 5.38 GiB 改判**保留（冷备）**（删了 8B 路线彻底断）。
  ⚠ 引用 100 号结论时必须带上这条修订，别照抄旧判。
- **接入优先 NTFS 硬链接**（同盘不额外占 33 GiB）把 blob 挂到 `ComfyUI/models/LLM/`，
  或给 `models.json` 的 `writers` 加 `repo` 绝对路径；不要在 Ollama 自身动布局。
- **能卸的是 Ollama「服务」，不是「模型」**：`storyboard_llm.py` / `qc_image.py`
  的分镜与质检旁路仍依赖 11434；两边可并存。

---

## D. 社区官方 Ref2VA 写法与分级 A/B（101 §0/§1）

- **官方三件套**：`MiniMaxH3UniversalWriter(task='Ref2VA')`
  + `MiniMaxH3PromptCheck` + `MiniMaxH3ReferenceSlots`（社区示例 3 / 6）。
  **`reference_assets` 必填，留空会被拒**。
- ⚠ `--prompt` CLI **没有 `--refs` / `--ref-notes`**，`rewrite_one` 的 `ref_notes`
  只给 Ollama 后端用 ⇒ **不能直接拿 CLI 跑 Ref2VA A/B**（节点因缺 `reference_assets` 拒掉）。
  绕法：ComfyUI 内按示例 3 搭链并把 `subject_definitions` 贴进 `reference_assets`
  （`render_engine.ref_notes_from_prompt()` 是纯函数），或调
  `prompt_rewriter.rewrite_one(..., refs=render_engine.prepare_refs(shot_id))`
  ——注意 `prepare_refs()` 会往 `ComfyUI/input/h3mise/` 拷参考图。
- **A/B 必须分两级**：社区明说只有示例 **5 / 6 / 8** 会加载 H3 检查点，
  其余到文本为止 ⇒ 先做**纯文本层 A/B**（只占 Omni ~9 GiB，不占 H3 19.5 GiB），
  胜出才做**出片层 1 镜**。判据用社区 `PromptCheck.findings` + 项目 `prompt_kit.check()` 双过。
- **改写入口是安全的**：`render_engine.py` 的改写钩子只改局部变量 `prompt`，
  **没有任何 UPDATE / INSERT 回写项目库**；失败/超时/未过校验一律回退原 prompt、不挡渲染
  ⇒ 不会污染某历史题材剧9261 条提示词。
- **失效入口 `video_analyzer`**：`H3VLMModelLoader` 在 `ComfyUI目录\ComfyUI` 全盘 `.py`
  **零定义**、`GET 8189/object_info/H3VLMModelLoader` 返回 `{}`；但 `director_web.py:5672`
  **仍在 import** ⇒ Director 8099 的「参考片反推 prompt」端点静默失败。
  依社区为主 ⇒ 用 `MiniMaxH3ReferenceCaption` / `MiniMaxH3MultiReferenceCaption`
  + `UniversalWriter` + `PromptCheck` **重定向底层**，保留端点契约；
  **不补 16 GiB bf16 权重、不装旧节点包、不硬改孤儿适配层**。

---

## E. 环境与依赖真值（docs/CONCLUSIONS.md，11-05 实测）

- **乱音根因 = transformers 5.12 不兼容**：`GenerationMixin.generate()` 的 EOS 停止机制
  与 Qwen3-TTS codec 不兼容 ⇒ `eos_token_id`(4198) 不被识别、跑满 512 tokens(41s) 才停。
  降温 / 调 repetition_penalty **无效**。
- **修复**：transformers 5.12→**4.57.3** + diffusers 0.41→**0.38**
  （design 试音 40.83s → **3.10s**，EOS 正常，`_verify_qwen_tts.py` PASS）。
  ⚠ **连带坑**：transformers 4.57.3 要 `huggingface-hub<1.0`，diffusers 0.41 要 `>=1.32`
  **无交集** ⇒ 必须同步降 diffusers；降到 0.34 会让 SeedVR2 `IMPORT FAILED`（缺 `diffusers.quantizers`）。
- **批量渲染后 H3 驻留 14GB**：生图前须 `POST /free`（14GB→1.4GB）
  + `THEOH3_CLIP_DEVICE=cpu`（TE 搬 CPU，只剩 UNet 6.9GB）。
  「24GB 卡 CLIP_DEVICE=default 可用」只在**干净显存**下成立。
- **新机事实（旧文档 5080/16GB/4789 已过时）**：RTX 5090 Laptop **24GB** /
  `SAFE 21.51GB` / `ABORT 22.0GB`；三服务顺序 **8189 →(25s)→ 8099 →(20s)→ 8899 →(18s)**，
  **H3Mise_4789 已于 2026-10-30 卸载**。§9.14.3 的「720P 必 OOM / 红线 15.6GB」是
  5080 16GB 旧机实测，仅作历史证据；新机排产先 probe。
  验证服务活没活要 `Invoke-WebRequest` 拿 **HTTP 200**，别只看端口 listen。

---

## F. 明确排除（防止后人重复打捞）

以下经判定为**一次性记录 / 已沉淀**，不再进任何资产：
- docs/99 的索引 138/139 口径、frontmatter 10/144、双链 4 条误报、零干扰双快照数值；
- docs/100 的 🟢 档原判（已被 101 推翻）、8B 改判过程、`H3VLMModelLoader` 单次核查；
- 101 号 §4 汇总决策表与「等老板一句跑」的待拍板状态（是台账不是知识）；
- Obsidian 上线的 ghfast.top 镜像、4 段 Range、winget→NSIS `/S`、备份移出 Vault（装机排障）；
- 26 号 `verify_unique` md5 去重、阈值 >2 不是 >1（工具级细节）；
- 已在技能的主题：boundary 首帧注入、笠形盔/抗倭长刀考据、音色参考、4 步加速、
  下载通道、Ref2VA 六段式、`prompt_kit.check`、混流 sidechaincompress、无人值守续跑、
  `H3MemoryOptimization`、`TESpeedMiniMaxH3` 两档、seed888 定妆、CFG=1 负向无效、
  死参数清单、Qwen 系工作流对比、早期 01/18/19/21 表体系（底模选型/止损/直立/弱约束重复）。

---

## 维护约定

- **单一真源**：本文件位于 `~/.workbuddy/skills/minimaxh3-drama-tool/references/`，
  两个专家包（`h3-filmpro-engineer`、`theoh3-film-engineer`）与专家团（`theoh3-ops-team`）内嵌副本由同步脚本保持一致。
  **只改用户级，再同步**，禁止三处各写各的。
- 新增铁律前先做四态盘点（未沉淀 / 已在技能 / 已在 MEMORY.md / 一次性），
  已存在的主题只补引用不复制正文。
