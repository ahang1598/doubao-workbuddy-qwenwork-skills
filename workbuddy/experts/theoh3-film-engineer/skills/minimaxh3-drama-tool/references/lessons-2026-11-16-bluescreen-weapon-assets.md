# Lessons · 2026-11-16 · 蓝屏防护 + 冷门武器资产重生成

> 触发场景：某历史短剧项目 8 种冷门武器（狼筅/镋钯/藤牌/长牌/仿倭长刀/长枪/雁翎腰刀/野太刀）资产重生成。
> 机器：RTX 5090 Laptop 24GB / Windows 11。本机实测，其余档位需 probe。

## 一、蓝屏防护（P0 最高，今天 9 次蓝屏踩出来的）

### 根因诊断
- **0x133 DPC_WATCHDOG_VIOLATION**：9 次全同，参数 100% 一致（p1=0x1、p2=0x1e00=7680μs、**p3 低16位=0x53c8**、p4=0x0）。
- **p3 偏移 0x53c8 一致 = 同一个驱动同一个代码点稳定复现**（非随机崩溃）。
- 每次蓝屏前 2~3 分钟 `nvlddmkm` Event 153 报错。
- 嫌疑驱动：`nvlddmkm.sys`（NVIDIA）+ `OrayIddDriver`（向日葵虚拟显示驱动，需排查）。
- **本质**：RTX 5090 Laptop 在**持续 GPU 高负载**（ComfyUI 批量推理）下，DPC 处理极限被突破。**不是硬件"坏了"，是任务安排超了它 24GB 的持续负载极限**。

### 防护铁律（老板拍板，实测有效）
1. **单批 2 张 + 批间冷却 5 分钟**（`time.sleep(300)`）。实测：单批 3 张 + 冷却 2 分钟仍蓝屏；单批 2 张 + 冷却 5 分钟稳定。
2. **高 denoise i2i 单独对待**：denoise 0.6 比 t2i 更耗 GPU，硬件疲劳时更容易触发蓝屏。
3. **全天控制 GPU 总时长**：连续多轮批量任务（降噪→抽卡→精细→修复）中间要留 30 分钟休息。
4. **限功耗**：`nvidia-smi -pl` 对 5090 Laptop **不支持**（EC 控制），只能走 ArmouryCrate/NVIDIA 面板（本机老板暂不改，靠任务侧降负载）。
5. **蓝屏重启后 CUDA 上下文坏**：ComfyUI 虽 HTTP 200，但队列 pending 不 running + `VAELoader: CUDA error: unknown error`。必须 `Stop-ScheduledTask TheoH3_Guard_8189` + 杀 8189 端口进程 + `Start-ScheduledTask` 重启 ComfyUI。

### 蓝屏取证
- 事件：`Get-WinEvent Id=1001`（BugCheck）、`Id=41`（Kernel-Power）、`nvlddmkm Id=153`（驱动错误前兆）。
- minidump 在 `C:\Windows\Minidump\`，**需管理员权限读取**（`ls` 能列、`cp` 读被拒）。提权 bat 用 `robocopy`。
- 本机无 WinDbg/dumpchk，dump 需离线 `!analyze -v` 定位 0x53c8 所属模块。

## 二、冷门形制锚定（铁律16 强化）

### 核心结论：实物图/彩色照片锚定 >> 线描图锚定（本机实测 3 次验证）
| 武器 | 线描图锚定结果 | 实物/彩色照片锚定结果 |
|---|---|---|
| 镋钯 | 《武备要略》线描 → 仍画"向下回卷月牙钩"+变黑白 | 叉形器实物图(660x440) → 横股"向上弯翘U形"达标 |
| 狼筅 | 线描(交叉网格) → 规整稀疏网格 | B站五米狼筅封面(彩色照片) → 自然有机分叉达标 |

**原因**：线描图锚定会 ① 把"黑白线描"质感带进来 ② 线描的简化几何（规整网格）被 AI 固化为规整形制。实物/彩色照片才有真实的有机形态和材质。

### 狼筅正确形制（⚠️ 2026-11-16 晚纠正，此前"密集蓬松大扫帚"是错误认知）
- 是**稀疏分叉枝 + 枝端倒装钢钩 + 顶端铁矛头 + 后段光杆 + 保留竹叶**，像"带刺鹿角/带枝长竹竿"，**不是密集扫帚**。竹枝从竹节处伸出、8-10 层、枝间有明显空隙；枝端装倒钩（钢钩/尖杈）；顶端尖锥铁矛头；下段 1/3~1/2 是光杆无枝。
- 之前反复追求"THICK DENSE bushy 密集竹枝"是方向性错误——qwen2512 画不出"密集"，且正确形制本来就不密集。老板给的两张参考图（低模3D + 标注图）锚定后一次到位（denoise 0.55 去文字）。

### 镋钯正确形制（易错，重点）
- 《武备志》"上有利刃，**横以弯股**"：横股是**先平伸外展、再向上弯翘成 U形/牛角、尖端朝上**，正锋是笔直锥刺、比横股高 2 寸。**不是向下回卷的月牙钩**（t2i/线描 i2i 都画错成这个）。
- **补充细节**（2026-11-16 晚老板图确认）：横股是**扁平带刃的弯弧、内侧带锯齿状小尖刺/倒钩**（不是简单圆杆）；叉头下方有管状**銎部**（带箍节）套接木杆；完整深棕长木柄。
- 权威锚定图：冷兵器研究所网易文（DPBG846M052383PU）里的《武备要略》镋钯线描 + 东征军叉形器实物图 + **老板图1（完整三股叉实物照 586x960，含叉头+长木柄，最终锚定用）**。

### i2i 镜像幻觉 + 底图水印（2026-11-16 晚踩坑）
- denoise 0.5 i2i 竖版长兵器时，qwen2512 会**在底部镜像补一个倒置叉头**（构图对称幻觉）。解法：denoise 降到 0.42 + prompt 明确否定"single head at top only, no second head, no reflection"。
- **底图带水印要先裁掉**再 i2i（否则 denoise 不够高水印会残留，高了又跑形制）。水印位置先用 ViewImage 定位，PIL crop 裁掉水印区再锚定。

### 长牌形制（⚠️ 2026-11-16 晚纠正，此前"上窄下宽"是百度百科转述错误）
- 是**上宽下窄的梯形大木盾**（《纪效新书》图式原文"下头比上略小四五分"），白杨木，牌面绘虎头纹，背面绳结+木橄榄。易错：t2i 画成"无把手无包边的门板"、或"风筝形"。**解法不是改 prompt，是禁 t2i、用《纪效新书》图式(aipai_bk_9.jpg)锚定**。

## 三、资产重生成执行要点

1. **大参考图先缩图**：3649x2160 封面图 i2i 时 VAE 编码卡死 14 分钟不出图，需先缩到 1536 宽。
2. **直接调 `Q.gen_image`/`Q.gen_i2i` 绕过 `imgprod.generate` 的 ensure_vram**：ensure_vram 在 `--disable-dynamic-vram` 下每张都重启 ComfyUI（巨慢），直接调 Q 模块让模型常驻连续生成。
3. **精细生成** = 达标候选做 i2i(denoise 0.35) + "weathered photorealistic, high detail, real material texture" 质感词 + SeedVR2 超分短边 1600。
4. **落库三层同步**：复用 media id 覆盖同名文件（file_name 不变 → entities.image_asset_id / reference_bindings 自动同步），改 DB size/w/h。原图备份 `.bak_20261116_重生成前`。
5. **⛔ t2i 对冷门器物一律无效（2026-11-16 晚老板问责后升级的铁律，原第50行"藤牌/长牌可t2i"是错误分类，已废除）**：
   - **冷门器物 = 镋钯 / 狼筅 / 藤牌 / 长牌**（四个，不是两个）。判定标准：**该器物的正确形制是否在文生图模型训练数据里有足够正确样本**。藤牌的正确形制是「同心圆藤编+中心尖顶凸起+中心圆孔+包边」，长牌是「上宽下窄梯形挨牌+白杨木+虎头纹+绳结木橄榄」——这两个同样冷门，t2i 必然画成「人字纹平盾 / 门板·风筝形」，全是废资产。
   - **铁律（硬约束）**：镋钯/狼筅/藤牌/长牌，**禁止 t2i 凭空画，禁止线描图 i2i，必须「实物图/彩色照片」锚定，且 denoise ≤ 0.35 只做材质增强、不做结构重画**。没有可用的实物图/彩色照片，就停下找图，不硬画。
   - 主流兵器（野太刀/雁翎腰刀/明军长枪/仿倭长刀）训练样本足，才允许 t2i/轻 i2i。

## 四、Python sqlite3 陷阱

- `for x in cur.execute(SELECT)` 遍历时用同一 `cur` 做 UPDATE，**只更新第一条**（游标被干扰）。必须 `fetchall()` 先读全再循环 UPDATE。

## 五、资产验收硬标准（2026-11-16 晚老板问责后新增）

**只看"形制对不对"不够，必须同时看"是不是真实器物质感"。塑料感 = 废资产，不落库。**

| 维度 | 判定 |
|---|---|
| 形制 | 结构对不对（叉头方向/盾牌形状/竹枝疏密…） |
| **真实质感** | 有没有真实器物的有机纹理、岁月包浆、材质随机性；**纹路逻辑是否自洽**（藤牌"上半放射下半横向"= AI 拼接废图）；有没有塑料感/CG 渲染感 |

- 反面案例：qwen2512 t2i 画的藤牌，中心凸脐对了但"纹路上下不自洽 + 无包浆 + 塑料感"，形制分看似达标，实际是废资产。
- **判废先人眼逐张看**，别只看"某项达标"就放行落库。

## 六、蓝屏根源（社区交叉验证）+ ControlNet 锁轮廓方案（2026-11-17 凌晨）

### 蓝屏根源：RTX 50 系架构级 NVIDIA 驱动 bug（不是过热/硬件/引擎锅）
- **0x133 DPC_WATCHDOG_VIOLATION**，本机 12 次，p3 低16位 = **0x53c8 恒定**。
- **机制**（NVIDIA 官方论坛多用户 WinDbg 交叉验证）：驱动在 **P-state（电压/频率）切换时死锁**（卡 EtwWrite/KePulseEvent 反复调用直到 DPC 看门狗 7.68s 超时）。触发 = GPU 在**低功耗态（P4）↔ 高负载（P0）切换瞬间**，**空闲桌面也会炸**（社区原话 idle with nothing running on dGPU）。
- **不是硬件缺陷**：社区做了 4 组"全新 5090 × 高端主板"交叉，同一驱动地址崩溃。驱动 621.24 仍带 bug（"3月至今无好驱动"）。
- **本机证据**：空闲 P4（915MHz 降频）→ ControlNet 拉负载 P4→P0 切换 → 死锁蓝屏。
- **根治方案（社区验证最有效）**：NVIDIA 控制面板 → 管理 3D 设置 → **电源管理模式 →「最高性能优先」**，让 GPU 锁 P0 不降频，绕开切换 bug。实测改完 GPU 从 P4→P0（2212MHz），蓝屏停。辅助：Windows 电源 → PCIe 链接状态电源管理 → 关闭（但本机 ArmouryCrate 接管电源方案，powercfg 命令行报"参数无效"改不了，只能 GUI 手动）。
- **纠正**：之前说"硬件缺陷（社区 #15489）"是错的，准确是"50 系驱动 P-state 死锁 bug"。

### ControlNet 锁冷门形制轮廓（长牌"长方形平顶"实测跑通）
- **本机 DiffSynth 方案走不通**：`ModelPatchLoader` 不识别 `Qwen-Image-2512-Fun-Controlnet-Union` 的 patch 格式（它匹配 `img_mlp.out.weight`，2512 实际是 `img_mlp.net.0.proj.weight`）→ 报 `cannot access local variable 'model'`。
- **改用 InstantX 标准方案（跑通）**：`ControlNetLoader` 加载 `qwen-image\instantx\qwen_image_controlnet_union.safetensors`（落 models/controlnet）+ `Canny`（low 0.4/high 0.8）+ `ControlNetApplyAdvanced`（插在 **conditioning 链**：TextEncode 之后、Guider 之前，需 vae、strength、start/end_percent）。代码见 qwen2512_image.py `gen_i2i(control_image=..., cnet_strength=0.9)`。
- **关键踩坑：底图和控制图要同一个**。长牌第一版底图=虎头燕尾牌（有燕尾凹口）+ 控制图=纪效新书图式（平顶）→ 顶部凹口残留（双参考打架）。改成**底图=控制图=纪效新书图式**，denoise 0.6，顶部平顶成功、虎头上色成功。
- **长牌形制（纠正）**：上宽下窄梯形（《纪效新书》图式原文"下头比上略小四五分"），白杨木，牌面虎头纹，背面绳套木橄榄。此前"上窄下宽"是百度百科转述错误。

## 第六类静默失效：同名覆盖资产 + 浏览器缓存 → 导演台显示旧图（2026-11-17 P0）

**现象**：资产全部重做落库，四层（磁盘/DB/`image_asset_id`/`reference_bindings`）实测全对，
`/api/assets` 返回的 `file_name` 也都是最新 `*-reroll.png`，但老板坚持"8099 资产库没更新"。

**根因**：`director_web.py` 的 `/api/asset_img` 原实现给死了浏览器强缓存——
原图 `cache-control: max-age=3600`、缩略图 `max-age=86400`。
而资产替换是**同名覆盖**（都叫 `*-reroll.png`，URL 不变）→ 浏览器在 1~24h 内一直显示缓存的旧图。
数据全对、前端看不见 —— 这是第六类静默失效。

**修法**（`director_web.py` 的 `asset_img` 路由，原图 + 缩略图两分支都要改）：
- 头改 `cache-control: no-cache` + `last-modified`（`email.utils.formatdate(mtime, usegmt=True)`）
- 加 304 协商：客户端 `If-Modified-Since` >= 文件 mtime → 返回 304 + 空体（省流量）
- 需 `from email.utils import formatdate, parsedate_to_datetime`

**验证三步（缺一不算修好）**：
1. 头检查：`curl -sD - -o /dev/null` → 必须见 `no-cache` + `last-modified`
2. 304 协商：带匹配 `If-Modified-Since` → **304 + 0 字节**；带旧时间戳 → **200 + 全量**
3. **哈希铁证**：`md5(磁盘文件) == md5(从 8099 下载)`，逐张比对 → 证明服务的是新资产

**三个易错点**：
- `backend/main.py` 的 `app.mount("/assets", _CachedStaticFiles(...))` 挂的是**前端自身 JS/CSS**
  （白名单 `_IMMUTABLE` → 1 年 immutable 缓存，其余 no-cache），**不是项目图片**，别改错地方。
  项目图片链路是：前端 `/api/asset_img?file=` → `legacy_bridge` → `director_web.Handler`。
  前端**无任何 `/data/` 图片直链**（`grep -rn "'/data/" frontend/` 为空）。
- **改完必须重启 8099**（`项目目录\_start_8099.bat`，杀 8099 端口进程后重启），否则跑旧代码。
- 老板端还需**一次硬刷新 Ctrl+F5**：旧的 `max-age` 缓存是浏览器按旧头存的，不硬刷不会主动失效。

**教训推广**：任何"同名覆盖"的资产交付（图片/视频/音频），服务端都必须给 `no-cache` + `Last-Modified`，
**绝不能给 max-age**。否则"落库成功"和"老板看见新图"是两件事。
