# 教训沉淀 · 2026-11-05 资产产线重建（提示词 / 指纹 / 闸门 / 筛选 / 并发）

> 场景：某历史题材剧theoH3 资产库一轮大重建 —— 参考图不显示、旧资产归档、造型描述重写、
> 工作流一致性审计、LoRA 训练集重跑、多窗口协同。项目根 `项目目录`。
> 定位：本文管的是**「资产描述 → 出图 → 筛图 → 入库」这一段**，与「显存铁律」「静默失效铁律」
> 「资产三层同步铁律」并列。产线总图见 `项目目录\docs\PIPELINE_v2.md`。
>
> **适用边界**：本文的提示词行为结论来自 **qwen-image-2512 等图片定妆引擎**，
> **不要与 H3 视频提示词结构混用**（视频见 `@references/anthology-playbook.md`）。
>
> **证据标签纪律**：`[实测]` / `[引用官方]` / `[未验证]`，没实测过的一律标 `[未验证]`。
> 起因：11-05 一天内出现 5 次「先下结论、后被实测推翻」，故设 `docs/CONCLUSIONS.md` 台账。
>
> **本文只沉淀可复用方法**。一次性状态（46/46 CURRENT、`media-150`/`media-368`、
> `e1` 头盔、81 处否定句、任务 ID、耗时）留在项目 `docs/` 与 `_handoff/`，**不进技能**。

---

## 0. ★ 先消解三处冲突：照抄 11-05 原文会教错人

| # | 11-05 原文 | 正确口径 | 依据 |
|---|---|---|---|
| 1 | `PROMPT_SPEC_v1.md` 把「窄锥铁盔」写成通用几何写法 | **士兵**（`ent-0003`/`ent-0006`）窄锥铁帽是对的；**主将 `ent-0001` 应是朱红漆笠形盔 + 宽平帽檐**（考据 §2.1，出土实物辨识特征就是宽檐）。清否定句时曾把主将一起改成 `narrow conical`，属张冠李戴，已由 `_fix_costume.py` 改回 | `[考据+实测]` 11-05 `CONCLUSIONS.md` §提示词行为 |
| 2 | `PIPELINE_v2.md` 示例 `--engine qwen2512`（4 步 Turbo LoRA 快档） | **`--engine prod` 才是生产档**（qwen2512 30 步 / CFG 2.5 / shift 3.1 + compose 补词 + SeedVR2 超分短边 1600，约 200s/张）。11-06 实测判定快档「不像真人 / 粗制滥造 / 手里拿扫帚」，**禁作正式出片资产**；快档只可试构图，产物不得入库 | `[实测]` `@references/lessons-2026-11-06.md` §1 |
| 3 | 交接单 / 老 README 仍写 `H3Mise_4789` | **4789 已于 2026-10-30 卸载**。三服务 = `ComfyUI_8189 → TheoH3_Director_8099 → H3Skills_8899`，间隔 **25s / 20s / 18s**，禁止一次性 for 循环拉起 | `[实测]` 用户级跨项目记录 + `@references/lessons-2026-11-07-asset-binding.md` §10 |

> 三处已在 2026-11-07 就地修订：`docs/PROMPT_SPEC_v1.md`、`docs/PIPELINE_v2.md`、
> 专家团 `README.md`。**读老文档时以本表为准。**

---

## 1. ★ 提示词正面描述规范（P0，跨引擎通用）

**铁律：只写「是什么」，不写「不是什么」。** `[实测]` 2512 对否定句基本不响应，
而且**提到被否定的名词会强化它** —— 11-05 一天踩了四次同一个坑。

| ❌ 不要写 | ✅ 改成 | 实测现象 |
|---|---|---|
| `never straw sandals, never barefoot` | `closed iron-plated armour boots, toe capped in rounded iron, the whole foot enclosed` | 越写「不要草鞋」越出草鞋；倭寇头目脚部改正面几何后目视通过 |
| `no people in frame` | 直接写空场：`headless wooden cross-frames with hats hanging on the top bar, sleeves hanging empty` | 写出人群 |
| `EXACTLY ONE arrow, no second arrow` | `one single arrow lying horizontally across the centre of the frame` | 大写数量词压不住交叉双箭，**换构图才有效** |
| `a bowl helmet, NOT a wide-brimmed hat` | `a narrow conical iron crown with a short down-turned rim, lamellar neck guard hanging behind`（**仅士兵**，见 §0-1） | 写出更宽的檐 |
| `no armour` | `plain hemp robe` | 品类名带出默认形态 |

**四条配套规则** `[实测]`：

1. **形状用几何描述，不用品类名**：写 `helmet` 会调用 "hat" 的先验；写清冠形、檐长、颈护挂片。
2. **数量用排列方式表达**：`one single X, centred, lying horizontally, nothing else in the frame`。构图本身就是最有效的数量约束。
3. **人物必须显式给比例 + 年龄 + 焦段**。2:3 竖幅画全身默认 5–6 头身（头大腿短），不写年龄默认 35–45 岁。全局后缀：
   ```
   seven and a half heads tall, long legs, small head relative to the body,
   narrow waist, upright posture; shot at chest height with an 85 mm lens
   from twelve metres, no wide-angle distortion
   ```
   全局 NEG 同步补：`short legs, oversized head, chibi proportions, stocky, elderly face`。
4. **描述与全局 NEG 不能对冲**：NEG 里有 `stocky`，描述就不能写 `thick-set`（副将两版出四不像）。
   改 `broad-shouldered and powerful, standing full height, long legs`。
   **每条描述自带构图句**：出现 `Full body / standing pose / seamless backdrop` 任一，
   引擎不再追加默认后缀；别让两套构图句同时生效。

**lint 检查清单**（`_lint_prompts.py`）：全文搜 `never / no / NOT / without / exactly one` 应为 0；
每个部件是几何描述；人物有比例句与年龄；数量靠构图；与全局 NEG 无冲突词。
**白名单保留质量词**：`no cast shadow`、`no motion blur` 等不描述实体、不会召唤被否定名词的写法可留。

---

## 2. ★ 工作流指纹：判断「这张图是不是最新工作流产的」（P0）

**不要靠文本比对或 `tags_json` 猜**（11-07 事故证明 tag 不可靠，复用旧 media id 时没改 tag）。
给每张产物落一个**配方指纹**：

```python
WF_CONFIG_VERSION = "20261105a"          # 改配方必须升版本

def wf_hash(prompt, size, engine, steps):
    import hashlib
    raw = "%s|%s|%s|%s|%s|%s" % (WF_CONFIG_VERSION,
        " ".join((prompt or "").split()), "%dx%d" % (size[0], size[1]),
        engine, steps, " ".join(NEG.split()))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]
```

- `gen_one()` 返回 `wf_hash` / `wf_cfg`；`_migrate_wf.py` 给 `media_assets` 加 `wf_hash` / `wf_cfg` 两列并回填，支持 `--force` 重算。
- **回填老图要归一脏数据**：旧 manifest 里 `steps=0` 的 2512 记录按 **4 步**归一，否则指纹永远对不上。
- `_audit_asset_workflow.py` **优先比指纹**判 `CURRENT / STALE`；CSV 被 Excel 占用时降级写时间戳文件（不是静默吞错）。
- **★ 改配方 = 升 `WF_CONFIG_VERSION`**：改了 prompt / size / engine / steps / NEG 却没升版本，
  指纹不变 ⇒ 审计失灵，属于第六类静默失效。**改完做负向测试**：故意改一条描述，确认审计能报 STALE。

`[实测]` 本轮复核 46/46 CURRENT —— 这是**一次性结果，不是常量**，别拿它当验收阈值。

---

## 3. ★ 五道闸门 + 机器判不了的四项（P0）

旧流程「跑完才知道错」，新流程**每步都有闸门，错了当场停**（`docs/PIPELINE_v2.md`）：

| # | 闸门 | 工具 | 拦住什么 |
|---|---|---|---|
| 1 | 提示词规范 | `docs/PROMPT_SPEC_v1.md` + `_lint_prompts.py` | 否定句、缺比例/年龄、与 NEG 冲突 |
| 2 | 工作流指纹 | `asset_regen.wf_hash` + `_migrate_wf.py` | 描述中途被改、产物说不清是哪版产的 |
| 3 | 视觉闸门 | `_qa_asset.py` | 尺寸错、重复图（NCC 16×16/32×32）、道具/场景里有人脸 |
| 4 | 跑批闸门 | `_preflight_gen.py` + `_build_charset.py` | 队列占用、描述过短、数量不足不补、预计耗时 |
| 5 | 结论标签 | `docs/CONCLUSIONS.md` | 把「猜的」当「测过的」写进文档 |

`_qa_asset.py` 的**判据分级**（重要）：`FILE / SIZE / DUP` 是硬判；
`FACE` 用 Haar 在道具、场景图上**天然误报**，降为 `INFO` 不作拦截。
`_preflight_gen.py` 的空闲显存只作提示，不作硬门禁（真实门禁走 `R.VRAM_ABORT_GB`）。

**程序化审计 ≠ 交付。** 以下四项脚本判不了，必须人眼看，逐张打勾：

1. **脚**：甲靴 / 布靴 / 草鞋？有没有露趾（老板点名项：倭寇头目须着具足）。
2. **头**：锥形窄檐还是宽平檐（按 §0-1 分角色判）。
3. **数量**：箭是单支吗？弓是单弦吗？
4. **人群**：男女比例、年龄分布、脸有没有重复。

> 与「程序化六维审计 + 语义抽检」的关系：六维管**成片规格**，本段管**入库前资产**。
> 两道都要过，不能互相替代。

---

## 4. ★ 筛选指标会塑造数据集分布（P0，最容易被忽略）

`[实测]` 用「脸相似度（NCC）排名」选 15 张，结果**8 个角度族全为正面，侧面/背面一张没进**
（池里有 16 张）。两层原因：① 侧脸对正面锚的 Haar 特征天然不相似；② **Haar 根本检测不到侧脸**，
这些图连候选资格都没有。→ 训出来的 LoRA 只会正脸，而片子里三分之四侧镜头很多。

**正确做法：先定配额，再在配额内择优**（`_select_charset.py`）：

| 角度族 | 配额 | 门禁 |
|---|---|---|
| front-full / front-waist | 2 / 2 | NCC ≤ 0.60 |
| face-close | 1 | NCC ≤ 0.60 |
| left-front / right-front | 2 / 2 | NCC ≤ 0.60 |
| **left-profile / right-profile** | 1 / 1 | **豁免人脸门禁**（检测不到侧脸） |
| **left-rear / right-rear** | 1 / 1 | **豁免** |
| holding-saber / low-angle | 1 / 1 | NCC ≤ 0.60 |

侧/背族只在族内取最优并标注「需人眼复核」——**不能因为检测不到脸就当作图坏了**。

配套三个坑 `[实测]`：
- Haar 门禁写 `len(fs)==1` 会中止；改**取最大脸、`len(fs)>=1`**。
- 锚图偏爱特写会把整套拉成大头照：换 `anchor-01` 后 31/36 过阈值；
  锚图评分对**多脸 / 特写**要降权。
- `final_count()` **必须读 `final/_selected.json`**；直接数 png 会把换锚遗留的旧图算进去（实测数出 27 张而非 15 张）。
- 族名解析要剥掉 `a-` 前缀（`family(name)` 修复），否则配额全部落空。

**推广**：任何「择优」型指标都会把数据集推向同质化。先定**分布配额**，再在配额内排序。

---

## 5. ★ 并发协同与描述哈希锁（P1）

- **描述锁**：`_build_charset.py` 启动时把 `desc_hash(ent_id)` 写进 `state.json`；
  再次启动若描述已变，直接 `SystemExit` 并提示先归档旧目录 —— 防白跑 2h18m 的旧造型训练集。
- **`--rebaseline` 是留痕后门，不是绕过**：只有当**人工确认改动语义等价**（例如另一窗口 03:08/03:11 的等价改写）
  才可用，且必须在日志里写明理由。本轮靠它救回 35 张。
- **`IDENT` 从当前描述首段动态取**，删掉硬编码的旧造型串（朱漆笠形盔/靛青布面甲）——
  硬编码会把扩角度图拉回旧造型。
- **单写者约束**：只有一张卡，`project.db` 单写者、ComfyUI 8189 队列单写者、导演台 8099 单写者。
  跑批前查 `curl http://127.0.0.1:8189/queue`，非空别起。
- **`_handoff/inbox/outbox`**：跨窗口任务用文件交接，交接单固定五块
  （状态表 / 五道闸门 / 十条坑 / 下一步 / 文件索引），例 `项目目录\_handoff\HANDOFF_to_pro_20261105.md`。
- **无关任务另开窗口**：硬件检测、工作流优化/搭建、模型盘点等不占本项目 GPU/DB 的事，
  提示用户新建窗口执行，用交接单协同，不要混在同一会话抢单写者。
- **协作纪律**：先审计拿数据再下结论；**先给 2–3 行方案确认，再批量产出**；歧义问一句，别白干一轮。

---

## 6. 静默失效实例清单（P1，补进现有「静默失效铁律」）

这些都不会抛异常，只会「看着跑完了但没生效」，属同一类病（专家铁律 §7）：

| 实例 | 症状 | 修法 |
|---|---|---|
| `str.replace()` 未命中 | 返回原串，改了个寂寞 | 替换后 `assert new != old`，或先 `assert old in text` |
| heredoc 里 `\n` 被吃 | 写进去的是字面量或空行 | 写后回读校验，别信写入动作 |
| `PROJECT` vs `PROJ` 变量名 | 脚本A写、脚本B读另一个名字 | 常量集中一处，跨脚本 import |
| `glob` 未 import | 只在特定分支才炸，主流程正常 | 全分支冒烟，不靠主路径覆盖 |
| `if False else None` 死代码 | 校验分支永远不执行 | 静态扫 `if False` / 永假分支 |
| CSV 被 Excel 锁 | `PermissionError` 被吞 → 报告没落盘 | **降级写时间戳文件并告警**（fail loud），不要 `except: return 默认值` |

**统一原则**：改完校验器/审计器必须做**负向测试**（注入已知错误验证它真能拦住），
否则只是「看起来在工作」。参考第五类静默失效（参考图静默跳过，见 `lessons-2026-11-07-asset-binding.md` §3）。

---

## 7. 结论标签规范（P2）

文档结论只允许三种标签：`[实测]`（本机跑过，附依据）/ `[引用官方]`（附来源）/
`[未验证]`（推测、外推、社区说法）。**禁止把「猜的」写成结论**。
台账落在项目 `docs/CONCLUSIONS.md`；11-07 的教训文档已用「证据强度说明」区分
语义抽检级与像素级 A/B，这个写法要延续。

**推论**：出现「效果不对」时，先按 `数据 → 流程 → 参数 → 模型能力` 顺序归因，
**最后才考虑换模型**。11-05 的矮胖 / 老态 / 鎏金 / 草鞋全部是描述与闸门问题，
换图像底模不会解决；长会话/多文件细致度不足属对话侧问题，与图像引擎无关。

---

## 8. 边界：什么不进技能

- 一次性状态：45/45 缩略图 200、46/46 CURRENT、`media-150`/`media-368`、
  81 处低风险否定句、`ent-0026 箭与弓（作废）`、`charset15_v2.png`、`e1` 头盔、串行排产、任务 ID。
- 项目实测台账（Guider/SAGE/Qwen3-TTS/`created_at`/`<Subject N>` 结构匹配/战甲镜统计）：
  属项目证据，留 `docs/CONCLUSIONS.md` 与 Vault，进技能会过期。
- 11-06 / 11-07 事故（209 镜全废、资产三层同步、`submit+poll` 孤儿文件）：
  已由 `lessons-2026-11-06.md`、`lessons-2026-11-07-asset-binding.md`、
  `lessons-2026-11-07-render-take-lora.md` 沉淀，**不重复，交叉引用即可**。

---

## 9. 开工前检查清单（复制逐项打勾）

```
[ ] 读了 §0 三处冲突消解，没照抄 11-05 原文的造型/引擎/服务口径
[ ] bootstrap_env() 打印并断言项目 title（防活动项目漂移）
[ ] 资产描述过 _lint_prompts.py：否定句 0、比例/年龄齐、与 NEG 不冲突
[ ] 改过配方就升 WF_CONFIG_VERSION；_audit_asset_workflow.py 负向测试能报 STALE
[ ] 出图引擎 = --engine prod（快档产物不入库）
[ ] _preflight_gen.py 过：队列空、描述长度、预计耗时
[ ] _qa_asset.py 过：FILE/SIZE/DUP 硬判全绿；FACE 仅 INFO
[ ] 人工四项：脚 / 头 / 数量 / 人群 逐张看过
[ ] 训练集先定角度配额，侧背豁免 Haar；final_count() 读 _selected.json
[ ] 并发：desc_hash 一致；另一窗口未占 GPU/DB/8099；有交接单
[ ] 结论写进台账时打了 [实测]/[引用官方]/[未验证]
```
