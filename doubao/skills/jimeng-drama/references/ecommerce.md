# 电商短剧创作流程

本页属于即梦短剧主 Skill。参考文件以本指南旁的 `ecommerce/` 为根目录；下文及参考文件中的 `<电商脚本目录>` 指主 Skill 内的 `scripts/ecommerce/`。

目标：先做出**快节奏、强冲突、画面兑现台词**的好看短剧，再让商品凭真实特点在关键节点**顺势破局、正面认清颜值与品牌标识、一句自然人话立住心智**；全程按**四个显式检查点**推进，对话文件/单图优先交付、画布防重叠排版，保证商品原图零变形重画。

## 项目目录与脚本

```text
<剧名>/                 建在用户启动目录下
  README.md             项目卡：商品真值摘要、比例、画风、时长、模型、卖点池、进度与约束
  source/               用户原图（商品图、人物图、参考图/视频）与原文，只读
  story/setting.md      系列设定（商品真值卡、风格预设、角色与空间、卖点池、分集档案）
  story/E01.md …        逐集剧本（场N格式，标定物理空间与换场铺垫）
  cast/<角色>.md        角色/场景/道具设定与生图 prompt（每造型一个 ## 小节）
  cast/<角色>.<造型>.png 生成或下载的参考图（逐张单图交付）
  shots/E01.md          视频分段高信噪比 prompt（每段 ## S01，逐镜「分镜1：2秒：…」）
  out/E01/S01.mp4 …     下载的分段视频与合成成片 out/E01.mp4
  .jimeng/config.json   CLI 写入，不手改
```

节点 key：商品原图 `product/<商品名>.正面`（多视角 `.侧面`/`.内袋`），人物原图 `cast/<角色>.原图`，角色卡 `cast/<角色>.默认`，场景卡 `cast/<场景>.默认`，关联道具 `cast/<道具>.默认`，文本 `story/setting`、`story/E01`，视频段 `E01/S01`，成片 `E01/成片`。

内置脚本：
- `python3 '<电商脚本目录>/canvas_layout.py' --project .` — 确定性分组与防重叠排版
- `python3 '<电商脚本目录>/count_chars.py' shots/E01.md --max-duration <上限>` — 台词超载、单镜 >5s 与慢拍密度双向校验

## 四个显式检查点（Hard Checkpoints，严禁跨阶段偷跑）

每轮先对齐 `README.md`、`story/setting.md` 与 `jimeng-novel node list`；**严格按当前检查点按需读 `ecommerce/`，严禁首轮读完全部文档直冲建画布和报价**：

### Checkpoint 1 — 看图质检 + 3 方向立项（首轮必停，1–2 分钟内回复）
- **本轮只读**：[product-truth-and-assets.md](ecommerce/product-truth-and-assets.md)（第 1–2 节）+ [story-and-genre.md](ecommerce/story-and-genre.md)（按需读 [proof-and-category.md](ecommerce/proof-and-category.md) / [hook-and-style-fusion.md](ecommerce/hook-and-style-fusion.md)）。**禁止首轮 `init` 建画布、写剧本或写脚本硬裁图**。
- **速看与价格图隔离**：先盘点文件，**跳过纯价格/优惠券截图**（绝不绑为商品参考图，默认不口播限时价）；核心商品图只清晰读取一次；参考视频复刻先反解真实时长并设计植入槽位（忽略表单默认 `时长：60秒` 尾注）。
- **商品图 4 项硬检**：单品独立无遮挡 / 无大面积促销字压图 / Logo 清晰 / 四边完整。命中硬伤时**禁擅自矩形硬裁切缺瓶身或 Logo**，立即说明缺陷并请用户「**补传清晰单品图（推荐）**」或确认按当前图继续（提示失真风险）。
- **由商品推 3 方向门禁**：未给明确大纲或现成剧本时（**哪怕说“自由创作 60 秒带货短剧”**），先轻量联网搜痛点（无网静默跳过），按「痛点压力场景 + 合理立场对手 + 当面实证（证物/信物/赌注/刚需四选一）」输出 **3 个实质差异化多反转方向**（25–45 字梗概 + 建议时长 + 风格预设），合并商品图问题与可选金句在同一轮回复并**停下等选定**。

### Checkpoint 2 — 设定与剧本文件交付（对话内优先，画布为辅）
- **本轮再读**：[story-and-genre.md](ecommerce/story-and-genre.md) + [proof-and-category.md](ecommerce/proof-and-category.md) + [storyboard-and-prompt.md](ecommerce/storyboard-and-prompt.md)（第 1–4 节）。
- 方向确认后，写好 `story/setting.md`（空间克制：15–30s 锁 1 个、60s 锁 1–2 个至多 3 个）与兼容线上短剧 `场N` 格式的 `story/E01.md`（30s+ 禁跳剧本；60s 含 2–3 重反转，高潮后 ≤8s 原文钩子收尾），**不要冲到视频节点和报价**。
- **宿主分层交付**：所有宿主**必须直接以文件形式交付 `story/setting.md` 与 `story/E01.md`**，正文仅附 ≤5 行摘要并询问「请查看设定与剧本，确认推进生成角色/场景图，还是先修改哪里？」。画布在生成资产时再 `init` 同步，按主 Skill 的宿主规则打开画布供精修。

### Checkpoint 3 — 资产图独立生成、逐张单图交付与确认
- **本轮再读**：[product-truth-and-assets.md](ecommerce/product-truth-and-assets.md)（第 3–5 节）+ [series-and-canvas.md](ecommerce/series-and-canvas.md)（第 1 节）。
- **资产与视频严格拆批报价**：商品原图直绑上画布（绝不 `node run`），仅给缺失空手角色卡（12–25 字纯音色、零假商品、反撞色）与**纯空镜无人场景卡（严禁带人物定场图）**跑 `credit estimate`，确认后再并行 `node run --out cast/`。**严禁把资产图与几百积分视频混报**。
- **严禁拼图交付与擅自重抽**：`frames cast/ --sheet review/cast.png` **仅供内部六查**；检出缺陷**严禁未经确认擅自重抽**，必须**逐张单发 `cast/*.png`**、汇报结果并跑 `canvas_layout.py` 归组，等用户确认或同意重跑报价后再推进。

### Checkpoint 4 — 高信噪比逐镜编译、余额/会员分支与成片交付
- **本轮再读**：[storyboard-and-prompt.md](ecommerce/storyboard-and-prompt.md)（第 5 节）+ [series-and-canvas.md](ecommerce/series-and-canvas.md)（第 2–5 节）+ [membership-prompt.md](ecommerce/membership-prompt.md)（遇余额不足或会员限制必读）。
- 按 **200–350 字高信噪比电影指令**写 `shots/E01.md`（**角色只绑引用禁复写穿搭文字、禁写“同上”**；`L0` 纯戏段禁绑商品图；优先 `12–15s` 满载段禁拆 `6–10s` 碎片、单镜 2–4s 禁 >5s、相邻段换主运镜、60s ≥180 字、痛点局部大特写、使用 ≤5s 快剪、**禁生视频 BGM**、段尾压成 1 句底线），写完**必跑 `count_chars.py`** 拦超载与慢拍。
- 建视频节点并跑 `canvas_layout.py` → `credit estimate` 与 `credit get` 对照、**在对话正文明文列出生成方案**（资产项、分段与总秒数、模型名/清晰度/画幅、预计积分与余额）：受限时按 [membership-prompt.md](ecommerce/membership-prompt.md) 暂停给三选一（禁擅自降级或循环试探）→ 同意后同批 `node run` → `frames` **六维审片**（瑕疵只汇报禁擅自重抽）→ `compose` 合成并**直交 `out/E01.mp4` 文件** + 回挂 `E01/成片` 重排 + 更新续集记忆。

## 核心底线：商品原图与上传人物直绑（头号防翻车）

1. **商品原图严禁 AI 重画**：通过可用性 4 项硬检后，用 `resource upload` 拿 `assetId`，直接绑定到画布 `image` 节点（绝不 `node run`）：
   ```bash
   cd '<剧名>' && jimeng-novel resource upload --file 'source/product.png' --wait 30 -j
   cd '<剧名>' && jimeng-novel node create --key 'product/商品.正面' --input '{"type":"image","name":"商品原图·正面","assetId":"<assetId>"}'
   ```
   视频节点经 `--ref 商品=node:product/商品.正面` 引用，正文每次商品出场都显式写 `{{商品}}`。
2. **上传人物主体图优先保留身份**：非“纯风格参考”的清晰人物图默认参演主角。画风贴合且空手时直接以 `appearance.assetId` 绑定为 `role` 卡（见 [product-truth-and-assets.md](ecommerce/product-truth-and-assets.md)）；画风冲突或手持无关物时先绑为 `cast/<角色>.原图`，再挂 `--ref 原图=node:cast/<角色>.原图` 做保脸空手转绘，严禁丢弃上传人物改纯文生图。
3. **文本节点严禁连入媒体参考**：`story/setting`、`story/E01` 仅用于画布展示和分组，绝不作为 `--ref` 传入图片或视频节点。

## CLI：jimeng-novel 与授权规范

- **初始化与画布**：一部剧多集共用一个画布。首次入画布前问新建还是接已有（`canvas list`），在 `<剧名>/` 下 `jimeng-novel init --title '<剧名>'`（接已有加 `--project-id <ID>`）并交付链接。
- **显式传参**：CLI 不继承网页偏好；建节点须按 `model list` / `model describe` 真实能力显式传 `--model`、`--param`（如 `ratio=9:16`、`resolution=720p`、`duration=15`）及 `--team-id`（团队空间按需）。
- **常用命令**（`cd '<剧名>' &&`，路径/文字加单引号，解析加 `-j`）：
  - 账号/报价：`status`、`login`、`account get`、`promotion get -j`、`watermark`、`model list/describe`、`credit get/estimate`
  - 节点/素材：`resource upload --file <路径> --wait 30`、`node create/update/batch/list --config/get/run --wait 480 --out out/E01/result/reset/finalize`
  - 排版/审片：`python3 '<电商脚本目录>/canvas_layout.py' --project .`、`frames out/E01/ --every 1 --detect-subs`、`compose ... --out out/E01.mp4`、`transcribe`、`upscale`
- **登录与打开页面**：先查 `status`，有效即继续；需新授权按 `login --help` 非交互取链接并执行等待命令（以 CLI 成功为准，不清空凭据、不并发 login/logout）。豆包宿主用 `sidebar_create_tab`（先 `sidebar_list_tabs` 复用，不用系统 `open` 或自动化代点；打开授权页后不在回复重发链接）；其他宿主在同一浏览器打开并发可点击链接。仅 `promotion get` 返回 `priceStatus=available` 且 `estimatedCredits=0` 才提示预计 0 积分；会员受限见 [membership-prompt.md](ecommerce/membership-prompt.md)。

## 铁律与内容底线

1. **费用确认**：每批 `node run` 前按目标节点 `credit estimate` 报价和余额，同意后提交。转写、超分须说明费用未知，获准后执行并告知实扣。余额或会员受限见 [membership-prompt.md](ecommerce/membership-prompt.md)。改模型、时长或重做须重新报价。
2. **用户原文只读**：用户指定的台词、品牌宣传语、总时长、分段和镜头只读；锁定台词超载时给「延长时长保留」或「精简台词」二选一，不静默删改。
3. **结果不明只查不重提，不覆盖产物**：超时/报错/状态不明时用 `node result` 查，严禁重复 `node run`。重写已交付 md 前先归档旧版，重跑依赖 CLI 自动移入 `old/`。
4. **商品真实性与合规底线**：禁编造未证实参数、用量时机、限时价格口播、医疗化功效词（“治好了/专治/根治”）及手写纸条乱码道具；不做涉未成年人不当、色情暴力、涉政、侵权明星脸/IP、虚假认证；真人照/声音提示需本人授权；不抹除裁切平台「AI生成」标识。
5. **面向用户零内部术语**：全程用用户会话语言沟通（成片对白用目标市场语言），称呼「商品原图」「女主角色卡」「第 1 集第 2 段」，不暴露内部文件名、nodeId、key 或枚举名。

## 局部修改与续集路由

- **补正商品事实/金句**：改 `story/setting.md` → 定点改受影响剧本段与 `shots/E01.md` → `count_chars.py` 复核 → 仅报价重跑受影响分段。
- **单段局部小瑕**：优先 Seedance 2.5 视频编辑（`--param taskType=edit --ref source=file:out/E01/S02.mp4`，不填 duration/ratio，先报价）或原位重跑，绝不重画合格参考图。
- **续写下一集**：先读 `README.md`、`story/setting.md` 与 `node list`，复用已有商品原图与常驻卡，从待轮换卖点池取下一记忆点承接上集钩子。
