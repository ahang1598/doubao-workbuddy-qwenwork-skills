# 2026-11-07 资产绑定事故全记录（209 镜全废 / 10 小时算力）

> 项目：某历史题材剧theoH3，`项目目录\data\projects\项目-xxxxxxxx.h3studio\project.db`
> 代价：209/209 镜渲染成功、耗时 9.8h、峰值显存 20.98GB，**但全部是废片**。
> 这是截至 2026-11-07 最贵的一次事故。本文是「开工前必读」级知识，优先级等同显存铁律 / 静默失效铁律。

---

## 0. 一句话结论

**资产生成完 ≠ 资产能用。资产替换必须同步三层数据，漏第二层就会全量裸渲染，而且不报任何错。**

---

## 1. 事故时间线与根因

| 阶段 | 做了什么 | 埋下的雷 |
|---|---|---|
| 资产重生成 | `asset_regen.py --engine prod --kind … --force --tag prod1106`，47 张（14 角色 + 19 道具 + 14 场景）0 失败 | 只更新了 `entities.image_asset_id`，旧文件移入 `assets/_archive_old_20261106/` |
| 归档 | 124 个老文件移走，仅留 3 张 REFSHEET | 旧参考图**物理消失** |
| 导演台空白修复 | 清空被绑定 media 的 `deleted_at` / `trash_path` | 误以为「资产已在库里 = 镜头能用」 |
| 全量渲染 | `_batch_render.py --yes` 跑完 209 镜，exit 0，无失败 | `prepare_refs()` 读的是 **`reference_bindings`**，不是 `entities` |
| 验收 | 用户发现「分镜不对、用的模型不是资产库内容」 | 201 镜完全无参考图、8 镜部分缺图、**0 镜齐全** |

**根因链**：
```
渲染引擎 prepare_refs()
  → 查 reference_bindings.asset_id（不是 entities.image_asset_id）
  → 指向已归档/软删的旧 media_assets
  → _asset_src() 发现文件不存在 → 【静默跳过】
  → 镜头以 0 张参考图「裸渲染」
  → 渲染成功、status=success、日志无 ERROR、成片有画面
  → 直到人眼看画面才发现造型完全不是资产库内容
```

**为什么没早发现**：程序化六维审计只验规格（时长/分辨率/fps/音轨/帧数/文件存在），
不验「参考图有没有真的进引擎」；渲染成功不等于参考图生效。

---

## 2. ★ 铁律一：资产替换三层同步（缺一层即事故）

改任何资产（重生成 / 换底图 / 归档 / 补多视角）后，**三层必须一起改并逐一验证**：

| 层 | 表 / 字段 | 谁读它 | 漏了的后果 |
|---|---|---|---|
| ① 实体→资产 | `entities.image_asset_id` | 导演台 UI、资产面板 | 界面显示旧图 / 空白 |
| ② **镜头→参考图** | **`reference_bindings.asset_id`** | **`render_engine.prepare_refs()`（渲染真正读的）** | **全量裸渲染废片** ← 本次事故 |
| ③ 僵尸引用 | `media_assets.deleted_at` / `trash_path` | 资产库可见性 | 绑定指向软删件，引擎静默跳过 |

**重映射链**（`_fix_reference_bindings.py` 的写法，可直接复用）：
```
旧 asset_id → media_assets.entity_id → entities.image_asset_id(新资产)
→ 更新 reference_bindings.asset_id → 去重 → 处理孤儿（本次 shot-074/media-210 手动映射 ent-0035 蒙古弯刀）
```
本次结果：567 条原始绑定 → 566 条可映射 → 去重 121 条 → **446 条、覆盖 209/209 镜、0 残留旧引用**。

**验证 SQL（复制即用）**：
```sql
-- 覆盖率：必须 = shots 总数
SELECT COUNT(DISTINCT shot_id) FROM reference_bindings;
-- 孤儿绑定：必须 = 0
SELECT COUNT(*) FROM reference_bindings r
  LEFT JOIN media_assets m ON m.id = r.asset_id WHERE m.id IS NULL;
-- 指向软删件：必须 = 0（注意 deleted_at 活值是空串 ''）
SELECT COUNT(*) FROM reference_bindings r
  JOIN media_assets m ON m.id = r.asset_id
  WHERE m.deleted_at IS NOT NULL AND m.deleted_at != '';
```

---

## 3. ★ 铁律二：这是「第五类静默失效」，必须 fail loud

CH01（2026-10-20）已固化四类静默失效（dub-index 双重前缀 / shots 缺 frames / env 错配 / 显存守护）。
**本次新增第五类：参考图静默跳过**——`_asset_src()` 找不到文件就 `continue`，不 raise、不告警，
渲染照常成功。它和「try/except 吞错」是同一种病。

**强制门禁**：批量渲染前必须断言每镜 refs 数量 > 0，缺任一镜就 **中止，不许开跑**。
```
开工前：for shot in shots: assert len(prepare_refs(shot)) > 0, shot.id
单镜试片：渲染日志里 refs 数量必须 > 0，并抽帧肉眼确认造型用上了资产
```
**改完校验器要做负向测试**（故意删一张参考图，验证它真能拦住），否则只是「看起来在工作」。

---

## 4. ★ 铁律三：断点状态是「废片轮」的，重跑前必须重置

`.batch_render_state.json` 在**项目目录**里（`…\项目-xxxxxxxx.h3studio\`），
**不在** `项目目录` 脚本根目录。本次实测 `done=209, failed=0`。

> ⚠️ 直接 `_batch_render.py --yes` 续跑 → 209 镜**全部跳过**、空转、还报「已完成」。
> 重跑前必须清空 `done` / 用强制参数，且**先确认 state 归属当前项目**（活动项目会漂移，
> 与脚本所在目录无关，写数据脚本开头 `bootstrap_env()` 打印并断言 `info['title']`）。

同理：`_fix_costume_shots.py` 之类修过 prompt 的镜，若已在 `done` 里，
要单独 `_rerender_one.py --shot <id> --yes` 重跑，别指望全量自动带上。

---

## 5. 数据库判活陷阱（本次实测踩到，会得出完全相反的结论）

| 陷阱 | 错误写法 | 真相 |
|---|---|---|
| 活资产不是 NULL | `WHERE deleted_at IS NULL` → **返回 0 条**，误报「资产全被软删」 | 活资产存的是**空字符串 `''`**；374 条软删是 unix 时间戳字符串，还有少量 ISO 日期串 |
| `tags_json` 不能判新旧 | `tags_json LIKE '%prod1106%'` → 只有 12 条命中，误判「446 条引用了老资产」 | 多数资产 tags 是 `["regen_v2"]`（复用旧 media id 时没改 tag），**要看 `file_name` 里的 `-prod1106`** |
| 表结构凭记忆写 | 查 `tags` 列 → `no such column: tags` | 真列名是 `tags_json`；动手前先 `PRAGMA table_info(...)` |
| 文件大小相同 ≠ 内容相同 | 两个 mp4 字节数一样就判定「同一版」 | 用 `md5sum` 才证明 gen_00004 / gen_00006 是不同新版 |

**活资产判据（正确）**：
```sql
WHERE deleted_at = '' OR deleted_at IS NULL
```

---

## 6. 参考图生效的三层验证（前两层过了 ≠ 第三层过）

| 层 | 本次实测 | 判据 |
|---|---|---|
| ① DB | 446 绑定 / 209 镜全覆盖 / 0 孤儿 / 0 指向软删 | §2 的四条 SQL |
| ② 磁盘 | 去重后 43 个资产，**43/43 真实落盘** | 以**项目目录**为根拼 `file_name`（不是 `项目目录` 根！），`os.path.isfile()` 逐个查 |
| ③ 引擎运行时 | **尚未验证**（本次止步于此） | 单镜试片：日志 refs>0 + 抽帧看黑铁札甲/抗倭长刀造型 |

> 本次状态：①② 已通过，③ 待做。**新窗口接手第一件事就是③，通过后才允许全量重跑。**

---

## 7. 资产生成与审计（别再产出「粗制滥造」）

- **引擎选型**：`--engine prod` 才是 theoH3 主出图工作流（qwen2512 **30 步 / CFG 2.5 / shift 3.1** + SeedVR2 超分短边 1600）。
  `--engine qwen2512` 是 4 步 Turbo LoRA 快档，用户实测判定「不像真人、粗制滥造、手里拿扫帚」→ **禁用作出片资产**。
- **负向词**：2512 爱「给刀找手」，`NEG` 必须含 `holding a sword / sword in hand / drawn sword` 等。
- **造型考据**（《战神》参考）：黑铁札甲 + 抗倭长刀/腰刀；抗倭明军统一抗倭长刀；
  主将常服胡子锚点；狼筅/长枪按历史兵器；**破布面甲稻草人保留**（这是刻意设定，别当废片改掉）。
- **审计标准不是「生成成功/文件存在」**，是抽帧看真人感、服装、手持物、甲片。
- **多视角**走导演台 `POST /api/gen_views`（`{"entity_id":"ent-0001|ent-0044","count":3,"sync":"1","engine":"auto"}`，edit/i2i），
  **不是** `_build_charset.py` 的 LoRA 训练集 12 角度。
  `asset_studio.accept_image` 两处已修 bug：`entity_id or None` → `''`；media id 自增（否则 `media-regenv5-0003` 会让 `media-001` 撞 UNIQUE）。
- **按已验收资产改**，不要擅自重生成、不要浪费算力；老资产归档而非直接删（本次 `assets/_archive_old_20261106/`，124 个文件）。

---

## 8. 提示词 / 分镜 / 入库（本次一并学到）

- **道具特写主体矛盾**：prompt 里 `anchored` 写「close-up of the protagonist」但 `Framing` 写「刀枪平放桌上对比」
  → H3 把静物画成人物持械（shot-170 出成两支长矛）。同类矛盾共 6 镜（170/015/091/166/123/083/084），
  修法：anchored 与 Framing 主体必须一致（改「close-up of sword-and-spear length comparison」）。
  H3 对「纯静物平放」有天花板，能画出「刀短一截」即可 PASS，别死磕完全平放。
- **踩背戏 N16/N17**：把「时序」改写成**空间关系** + 否定指令后（脱甲版 pv-N16/N17-ff-unarmoured），
  普通 `ref2va` 就能画出士兵脚踩主将背上、接触点明显，**不再必须 AddGuide 首帧硬锁**。抽帧已验证。
- **prompt-gate 三类警告**（非废片级但影响成片）：
  ① N 系列正文缺 `[Shot 1]` 标记（H3 按 shot 读结构，可能读偏）；
  ② 非台词镜未声明 `no human voice` → H3 音画一体会自己配人声（60 个非台词镜 100% 长出过台词）；
  ③ 台词单句超 12 字 → 加速念完吞字（如 shot-083 的 24 字）。
- **Take 入库纪律**：`_finalize_n16n17.py` 的旧 `FINAL` 字典会覆盖错版本，
  必须先改 `FINAL` + `REJECT` 再 `--plan` 预览、`--yes` 执行；**Take 永不覆盖**。
- **prompt 版本**：修造型时新建最新版本（68 镜修正版），渲染取 `ORDER BY created_at DESC LIMIT 1`；
  9 镜破败/道具类保持原样。

---

## 9. 渲染完成后的收尾（本次仍未做）

1. **208 镜有多 candidate 并存**（2~13 个），合并成片前必须收敛为每镜选最新版。
2. `timeline_clips = 0`，尚未合并成片。
3. 全量重跑后要重新抽帧语义抽检（程序化六维 ≠ 交付）。

---

## 10. 本机硬件与服务事实（2026-11-07 实测，旧文档里的 5080/16GB/4789 已过时）

| 项 | 值 |
|---|---|
| 机器 | ROG Strix SCAR 18 G835LX / Ultra 9 275HX / Win11 |
| 内存 | 63.4 GB（用户口径 64GB） |
| GPU | **RTX 5090 Laptop 24GB** |
| 显存线 | `SAFE = 21.51GB`、`VRAM_ABORT = 22.0GB`；本轮 209 镜**峰值 20.98GB**（在线内） |
| 三服务 | `ComfyUI_8189` →(25s)→ `TheoH3_Director_8099` →(20s)→ `H3Skills_8899` →(18s) |
| 已卸载 | **H3Mise_4789 于 2026-10-30 卸载**，老文档里带 4789 的启动顺序全部作废 |
| 常驻 | 腾讯管家 + Defender、ArmouryCrate/Asus/AuraWallpaper、搜狗、Ollama、NVIDIA Overlay；无向日葵/Docker/QQ Live |

> 旧的「896×512 带音 14.6GB / 720P 必 OOM / 红线 15.6GB」是 **5080 16GB 旧机实测**，
> 保留作为历史证据，但**新机排产不要直接套用**，先 probe 单镜确认。

---

## 11. 协作纪律（用户明确要求，写进流程）

- **不要「一说就对对对」**：先自己审计、拿数据实锤再下结论；发现问题要主动上报，不要等用户问。
- **按已验收资产改动**，不擅自重生成、不浪费算力。
- **旧文档/旧资产删干净**（归档而非散落），界面上只显示最新资产。
- **先给 2~3 行方案确认，再批量产出**；歧义就问一句，别白干一轮。
- 用专家和技能判断；完成要通知。
- 账务/退款类诉求：智能体无权限，如实给官方渠道，不辩解、不重复免责话术。

---

## 12. 开工前检查清单（复制逐项打勾，缺一项不许开全量）

```
[ ] bootstrap_env() 打印并断言项目 title（防活动项目漂移）
[ ] PRAGMA table_info 确认列名，不凭记忆写 SQL
[ ] reference_bindings 覆盖 = shots 总数；0 孤儿；0 指向软删
[ ] 活资产判据用 deleted_at='' 不是 IS NULL
[ ] 被引参考图以项目目录为根逐个 os.path.isfile()，43/43 之类必须全绿
[ ] 单镜试片：日志 refs>0 + 抽帧确认造型 = 资产库内容
[ ] .batch_render_state.json 归属本项目；废片轮 done 已清空
[ ] 修过 prompt 的镜不在 done 里，或已单独 _rerender_one.py 重跑
[ ] prompt-gate 三类警告已过（[Shot 1] / no human voice / 单句 ≤12 字）
[ ] 资产引擎 = prod（非 4 步快档）；负向词含「给刀找手」抑制
[ ] 峰值显存 probe ≤ SAFE 21.51GB
[ ] 收尾计划：candidate 收敛 + timeline_clips 合并 + 语义抽检
```
