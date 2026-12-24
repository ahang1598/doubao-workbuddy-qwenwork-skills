# 画布防重叠排版、报价出片、六维审片与多集续写

Checkpoint 3（资产入画布与确定性排版）和 Checkpoint 4（报价/余额分支/六维审片/合成交付与续集记忆）必读。

## 1. 对话文件优先交付与确定性画布排版

以本地项目目录为准源，**对话内直接交付文件与单图是第一审阅面**（尤其在不支持内置 WebView 打开即梦网页的桌面客户端中）；即梦画布用于素材托管、生成执行与可选的网页端精修。

1. **批量推送文本与卡片**：设定（`story/setting.md`）、各集剧本（`story/E01.md`）以及初始角色/场景卡，推荐用 `jimeng-novel node batch --input-file cards.json` 一次提交（`story/setting` 与 `story/E01` 为 `text` 节点，正文绝不出现 nodeId、key 或英文枚举）。
2. **严禁裸调不带 `origin` 的 `group arrange`，统一用 `canvas_layout.py` 确定性排版**：
   直接按组名调用 `jimeng-novel group arrange --name ... --columns 3` 会默认把所有新建分组堆在原点附近互相遮挡。每次新增节点后、`node run` 前和成片回挂后，一律执行一行确定性排版脚本（不花积分）：
   ```bash
   cd '<剧名>' && python3 '<电商脚本目录>/canvas_layout.py' --project .
   # 画布上已有手工杂乱排布需要重算全局起点时加 --relayout：
   cd '<剧名>' && python3 '<电商脚本目录>/canvas_layout.py' --project . --relayout
   ```
   脚本只排布项目 key 对应的节点，保留人工分组内的节点和独立备注；与人工组同名时另建带「电商短剧」后缀的项目组。首次排版和 `--relayout` 均遵循此规则。
   - **资产区（横向依次排开，组间距 200px）**：`剧本`（`story/setting`、`story/E01`…）→ `商品`（`product/*`）→ `角色`（`cast/*.原图` 与 `cast/*.默认` 挨着排）→ `场景`（`cast/<场景>.默认`）→ `道具`（跨段关联道具图）；
   - **分镜区（排在资产区右侧一列，纵向递增 200px）**：`全剧成片`（`全剧/成片`）→ `第1集分镜`（`E01/成片` 排首位，接 `E01/S01`、`E01/S02`…）→ `第2集分镜`…；
   - 自动按节点类型预留最小槽位（`text: 420×360`、`image: 380×420`、`role: 362×468`、`scene: 420×372`、`video: 420×380`），避让画布上已有的非本剧节点，并回收脚本曾创建的空分镜组。旧项目没有分组 ID 记录时，保留已有组和组内节点。日常排版会重新读取保留组的右边界，为新增节点留出 200px 间距。
3. **用户可见「系列设定」骨架（`story/setting.md`）**：
   - `1. 商品真相与品牌心智规划`（主推 SKU、原图 Logo 位置、不可变外观与反撞色、作用因果链、未知盲区与事实禁区、品牌宣传金句）
   - `2. 剧集世界观、创作风格预设与主视觉配方`（选定预设、同场光源基调、本剧防漂移排斥项）
   - `3. 核心角色、物理空间与关键道具`（2–4 位角色、1–3 个固定空间、跨段关键道具锚定）
   - `4. 分集卖点与宣传金句轮换表`（已打卖点 + 待轮换卖点池）
   - `5. 分集档案`（每集梗概、角色关系推进、未解钩子）

## 2. 报价、试拍、样片模式与任务恢复

1. **提交前必查报价、对话正文明文列「生成方案」并核对余额（铁律 1）**：
   ```bash
   cd '<剧名>' && jimeng-novel credit get -j
   cd '<剧名>' && jimeng-novel credit estimate --key E01/S01 --key E01/S02 --key E01/S03 --key E01/S04
   ```
   发起确认前，**必须在对话正文直接明文列出完整「生成方案」**（零内部 ID / 模型内部枚举，严禁把关键参数只藏在文件里；即便用户明言“直接生成”，提交前也须先交付设定/剧本并在正文列出该方案）：
   - **资产准备**：`<X>` 张空手角色定妆图 + `<Y>` 张纯空镜场景图（商品原图直绑复用，零重画）；
   - **视频分段**：共 `<N>` 段（如 `15s × 4 = 60s`），同批合并提交（严禁拆成小批次绕过确认）；
   - **生成参数**：视频模型展示名｜清晰度（`720p/1080p`）｜目标画幅（`9:16` 等）；
   - **积分预估**：本批预计消耗 `<预计积分>` 积分｜当前余额 `<当前余额>` 积分（以实际扣费为准），**等用户明确同意**后再执行 `node run`。
   **若预估总价 > 当前余额，或返回会员权限限制，立即停止并严格按 `membership-prompt.md` 给出三选一决策分支（严禁擅自降级模型、循环试探其他模型、推算历史余额波动，或残留废弃试拍节点）**。
2. **省钱试拍与样片模式**：
   - 多段中长剧默认建议先试拍 1–2 段（开场段或商品破局段），确认商品保真、画风与空间稳定后再跑全集。
   - 按[样片模式选型](../ops/workflow-and-subagents.md)选择目录可用的 Seedance 或 Kling 样片模型，创建视频节点。对 480p 样片报价，经用户同意后运行并审片。
   - 样片和 1080p 成片分别计费。用户选中样片后执行 `jimeng-novel node finalize --key E01/S01` 免费创建成片节点。按返回的成片 key 用 `jimeng-novel credit estimate --key E01/S01.final` 报成片价，经用户同意后执行 `jimeng-novel node run --key E01/S01.final --wait 480 --out out/E01/`。
3. **运行与查询恢复（铁律 3）**：
   ```bash
   cd '<剧名>' && jimeng-novel node run --key E01/S01 --key E01/S02 --wait 480 --out out/E01/
   # 到期返回 status=running、超时或结果不明时，只查不重提：
   cd '<剧名>' && jimeng-novel node result --key E01/S01 --key E01/S02 --wait 480 --out out/E01/
   ```
   - 任务是否成功看每项的 `status=succeeded`，不能只看命令退出码为 0。
   - 仅当确认服务端未受理或已结束且节点卡住时才用 `node reset`。

## 3. 六维审片质检与精准局部返工

1. **本地免费抽帧审片**：每批分段下载后立刻跑 `frames` 拼审片图（`review/E01.png` **仅供内部自检，不替代最终视频文件交付**）并粗筛模型误烧字幕：
   ```bash
   cd '<剧名>' && jimeng-novel frames out/E01/ --every 1 --detect-subs --sheet review/E01.png
   ```
   用宿主看图能力检查 `review/E01.png`（必要时对痛点前态特写与商品 Hero Shot 区间用 `--from`/`--to --every 0.5` 细看），逐项过 **六维质检**：
   - ① 人物头脸完整、竖屏无严重裁头；
   - ② 商品外观与原图高度一致、正面 Hero Shot 清晰、原图自带 Logo 未丢失，口播讲产品时画面紧贴商品与实景功能（未干停静态人脸，未跳陌生影棚）；
   - ③ 空间逻辑严格连续（单段无背景突变、同场跨段陈设与光源色温一致、合法换场有清晰铺垫），跨段道具一致、无未知背面穿帮；
   - ④ 对白自然不吞字、无模型误烧的错字乱码字幕与五毛发光特效、无拖慢节奏的抒情生视频 BGM；
   - ⑤ 多段衔接处站位、轴线与姿态自然连贯；
   - ⑥ **剧情-画面兑现度与节奏密度**：痛点前态（如牙黄、油渍、扁塌）与使用后对比是否在抽帧中肉眼可见、无“嘴说牙黄脸却雪白”的台词画面矛盾；全片是否保持快节奏切镜，**无超过 3 秒的无意义呆站、长哑剧刷牙或剧尾死空镜**。
2. **最小范围返工（严禁未经用户确认自动重抽视频）**：
   - **防重复扣费铁律**：视频生成消耗积分高，无论审片发现画面瑕疵、跳景还是对白偏差，**严禁未经用户明确确认就自动修改并重调 `node run` 重抽视频**！必须如实向用户指出具体哪一段的问题与建议修改方向，**待用户明确同意并重新 `credit estimate` 确认报价后**，再仅原位定点修改那 1 个问题分段重跑，绝不重画合格角色/场景图或重跑无关分段。
   - 若某段表演、台词和剪辑都满意，只需微调局部（如修正某处背景/商品细节/补路人），优先使用 **Seedance 2.5 视频编辑**（不填 duration 和 ratio，先 `credit estimate` 报价说明按源时长+参考时长计费）：
     ```bash
     cd '<剧名>' && jimeng-novel node create --key 'E01/S02.edit' --type video \
       --model Seedance_2.5 --prompt-file 'shots/E01.md#S02-edit' \
       --ref 'source=file:out/E01/S02.mp4' --ref '商品=node:product/商品.正面' \
       --param taskType=edit --param resolution=720p
     ```
     编辑 prompt 先写保留内容（构图、运镜、剪辑点、人物、口型与原声），再写只改什么、参考 `{{商品}}` 仅贡献被替换外观。

## 4. 本地合成、字幕与成片上画布交付

1. **拼接与接缝检查（本地 FFmpeg，不花积分）**：在 `out/E01/clips.txt` 中按成片顺序每行写一个片段文件名，例如依次写入 `S01.mp4`、`S02.mp4`、`S03.mp4`。
   ```bash
   cd '<剧名>' && jimeng-novel compose --clips-file out/E01/clips.txt --out out/E01.mp4
   ```
   `compose` 自动统一编码、尺寸、帧率并生成接缝拼图 `out/E01.seams.png`；如有需要可加 `--trim S02.mp4:0.3-14.8` 微修接缝。
2. **可选外挂字幕烧录**：需要专业清晰字幕时，先按实扣规则征得用户同意后运行 `transcribe`（把剧本正确台词写进纯文本用 `--text-file` 对齐时间轴防错字），再用同一份片段清单和相同的裁剪参数烧录字幕：
   ```bash
   cd '<剧名>' && jimeng-novel transcribe out/E01.mp4 --text-file out/E01.lines.txt --srt out/E01.srt --wait 180
   cd '<剧名>' && jimeng-novel compose --clips-file out/E01/clips.txt --srt out/E01.srt --out out/E01.mp4
   ```
3. **成片文件直交与回挂画布**：先直接把最终 `out/E01.mp4` 视频文件交付给用户在对话内播放下载，再上传绑定为 `E01/成片` 节点并运行 `canvas_layout.py` 自动排入「第1集分镜」组最右末端：
   ```bash
   cd '<剧名>' && jimeng-novel resource upload --file 'out/E01.mp4' --wait 60 -j
   cd '<剧名>' && jimeng-novel node create --key 'E01/成片' --input '{"type":"video","name":"第1集成片","assetId":"<assetId>"}'
   cd '<剧名>' && python3 '<电商脚本目录>/canvas_layout.py' --project .
   ```

## 5. 多集续写与跨会话接力

- **跨会话接力**：先查 `README.md`、`story/setting.md`、`ls cast shots out/*` 与 `jimeng-novel node list --config`；有正在运行的节点按铁律 3 先 `node result` 查询，绝不盲目重建或重跑。
- **续写下一集**：
  1. 复用现有 `product/*` 商品原图与 `cast/*` 常驻角色/场景卡，最大化零新增生图；
  2. 从「待轮换卖点池」取下一个未拍过的真实卖点承接上集钩子（未指定新走向时，先用宿主联网轻搜近期痛点再给 1 次 3 选 1 方向）；
  3. 仅在剧情确需新场景或大类换装时补最小必要资产；完成后更新 `story/setting.md` 分集档案与 `README.md` 进度。
