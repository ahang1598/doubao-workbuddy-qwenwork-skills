# 普通短剧与漫剧创作流程

目标是每次生成都拿到准确的 prompt 和正确的参考图。剧本、角色、场景、分镜都为这一步服务。

一次处理多个选题或剧本时，同一阶段的写作规范只读一次。只有用户明确指定其他写作技能时，才查找或读取该技能。

## 项目目录与节点 Key

```
<剧名>/                 建在用户启动目录下
  README.md            项目卡：比例、风格句、集数/单集时长、模型、进度、已做的假设、用户约束清单
  source/              用户给的原文，只读
  story/setting.md  outline.md  E01.md …
  cast/<角色>.md        外观唯一来源；## 设定 + 每个造型一个 ## 小节（小节正文 = 提交的 prompt）
  cast/<角色>.<造型>.png   场景、道具同样放这里
  shots/E01.md         顶部分段表；每段一个 ## S01（小节正文 = 提交的视频 prompt）
  out/E01/S01.mp4 …  out/E01.mp4
  .jimeng/config.json  CLI 写，不手改
  .canvas-sync.json    project.py canvas 写，不手改
```

- md 都由你写，一个实体一个 `##` 小节；图和视频由 CLI 的 `--out` 落盘。`<skill>/templates/` 存有按媒介划分的角色、非人与场景骨架（由 `project.py` 直接读取）。
- 节点 key：角色卡、场景卡用 `cast/<名>.<造型或版本>`，道具图 `cast/<道具>.<状态>`，剧本文本 `story/setting`、`story/outline`、`story/E01`，片段 `E01/S01`；`--out cast/`、`--out out/E01/` 正好落到上述路径。
- `README.md` 里单集时长写成「单集时长：60-90 秒」一行，`scripts/count_chars.py` 会读它。用户每提一条要求，当场记进约束清单。

## 同步画布与阶段交付

- **本地 md 为准，画布同步走 `project.py`**：剧本与 `cast/*.md` 写好或改过后跑 `python3 '<skill>/scripts/breakdown/project.py' canvas push --project .`；分镜图和片段视频用 `project.py canvas shots --project . --nodes-file nodes.json`；接着做或改东西前先 `project.py canvas diff --project .` 把用户在画布上的改动合回本地 md。

从创意起稿时，先交故事设定，用户确认后再写分集大纲，大纲确认后再写剧本。多集先交第 1 集，确认后再写其余集。每阶段把正文写入对应的 `story/setting.md`、`story/outline.md` 或 `story/E01.md` 等分集文件，随即运行 `project.py canvas push`。核对同步成功且本阶段节点已推送或与本地一致，再给用户画布链接、节点名称和摘要。还有后续阶段时，请用户选「确认并继续」或「修改这一版」。收到修改意见就更新同一节点；遇到同步失败要交代当前状态，画布有用户编辑时先 `diff` 合回。

用户已提供或确认的阶段直接沿用，完整剧本走导入流程。明确要求连续出稿时，各阶段仍随写随同步，付费操作按铁律 1 确认。角色和场景描述、分镜、prompt 依用户任务推进。时间线不通、超载这类问题在你写的内容里直接改，改完说明。只推进不改变前提的部分：用户没给的身份、经历、关系、实物外观、新角色外形，按原话最朴素的字面写。补错只需局部改的（集数、时长）记成假设，交付时在消息开头请用户顺带确认；补错会让已写产物整体返工的（风格、比例，新写剧本时用即梦的 DreamScript 生成还是你直接写），首条消息没给就第一轮一次问完，本阶段中不依赖这些选择的内容可先写。

## 推荐流程与按需路由

```
S1 设定 → S2 大纲 → S3 剧本 → S4 提取角色与场景 → S5 资产生图 → S6 资产审图 → S7 拆分镜 → S8 出片验收与返修 → S9 合成交付
                                            可选前置：分镜图、白模预演作为额外参考
```

用户要出视频、风格和画布都定了之后，默认推荐先试拍 1–2 段（第一段或最难拍的一段）：只为它们建节点、跑一次 `credit estimate`，整集按单价乘时长口算一句，不逐模型逐段比价：试拍暴露的问题多半全集都有。用户明说要整集就按整集报；说了先不生成，就只交文档，不估价、不劝出图。

进入普通流程后，只读下表当前那一行的「先读」，其余到那一步、碰到那种情况再读。可跳步、可并行、可回头：给了剧本就从解析/资产或分镜开始，给了分镜就直接出视频（没角色图也能出，先说清一致性风险）；想先定角色就先建 cast 文件出角色图，剧本后写；给了角色的图就照图出角色图。剧本方式（DreamScript 花积分，直接写不花）已表态就沿用，导入或局部修改时不问。

| 阶段 / 场景 | 先读 | 遇到时再读 |
|---|---|---|
| **S1** 故事立项、定题材与人物 | [story-setting.md](script/story-setting.md) | |
| **S2** 分集大纲规划 | [outline.md](script/outline.md) | 付费模型写剧：[ai-script-tools.md](script/ai-script-tools.md) |
| **S3** 逐集剧本写作、计时与自检 | [episode-writing.md](script/episode-writing.md)、执行 `scripts/count_chars.py` | 轻量十维评分：[script-review.md](script/script-review.md)；外部导入：[script-import.md](script/script-import.md)；全剧商业诊断：[doctor/README.md](doctor/README.md) |
| **S4** 提取角色与场景设定（`.breakdown/` → `cast/*.md` 骨架） | [assets/breakdown.md](assets/breakdown.md)、执行 `scripts/breakdown/` | 多集并发派子代理：[ops/workflow-and-subagents.md](ops/workflow-and-subagents.md) |
| **S5** 定画风与写资产生图词（报价生图） | [style-system.md](assets/style-system.md)，按需读角色 [cast-character-prompts.md](assets/cast-character-prompts.md) / 场景与道具 [cast-scene-prop-prompts.md](assets/cast-scene-prop-prompts.md) | 先做角色后写剧本/照图起稿：见角色篇对应小节 |
| **S6** 资产图验收与点改修图 | [asset-review.md](assets/asset-review.md) | |
| **S7** 分镜拆解与视频提示词（报价出片） | [segmenting.md](shots/segmenting.md)、[video-prompt.md](shots/video-prompt.md) | 28 种运镜速查：[camera-moves.md](shots/camera-moves.md)；分镜图/草稿：[storyboard-image.md](shots/storyboard-image.md)；3D 白模预演：[previs.md](previs/previs.md) |
| **S8** 视频验收、归因、局部重拍与 Seedance 2.5 编辑 | [video-qc-and-revise.md](post/video-qc-and-revise.md) | |
| **S9** 字幕、拼接、BGM、超分与交付 | [compose.md](post/compose.md) | |
| **运维** 首次建画布、登录排障、冲突恢复、优惠、会员引导 | [ops/cli-and-canvas.md](ops/cli-and-canvas.md) | |
| **协作** 跨会话接力、回改上游、样片转成片、多集子代理分工 | [ops/workflow-and-subagents.md](ops/workflow-and-subagents.md) | |

做单段视频时，写好 `## S01`，在分镜清单里填 `key=E01/S01`、`promptFile=shots/E01.md#S01`、模型、参考和生成参数；用 `project.py canvas shots` 建好并归组，再 `credit estimate` 报价；用户同意后 `node run --key E01/S01 --wait … --out out/E01/`，出片后读 [video-qc-and-revise.md](post/video-qc-and-revise.md) 用 `frames --every 1` 审片。
