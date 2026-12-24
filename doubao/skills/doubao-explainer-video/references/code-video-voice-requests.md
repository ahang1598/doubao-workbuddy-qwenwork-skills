# 可选的旁白请求构造器

仅在[声音方案](code-video-sound-design.md)已选择参考旁白、采用 `audio_to_audio_plus` 适配器，且需要批量参数文件、引用校验或离线准备时读取。非讲解类默认音乐，不读取 profile，也不创建旁白请求、视图或登记。当前工具可直接调用且参数清楚时可直接提交；构造器不执行上传或生成，也不探测当前服务 schema，提交前按[适配器说明](code-video-user-voice.md)核对。

构造器读取 `video-plan.json` 中的旁白视图：独立 Remotion 工程直接使用自己的计划；其他路线或混合工程可从唯一创作源 `composition.json` 导出临时视图，方法见下方。这个接口不要求安装 Remotion。用户只要独立音频时按实际音频工具契约处理，无需为此创建视频工程，也不因此触发视频模式。

本地构造器只生成参数文件并核对参考原件，不上传、不调用服务、不生成音频。真实URL由固定参考的实际上传返回；唯一URL对应 `@音频1`，不支持更换参考或混入其他参考。具体命令与字段见下方；请求文件仅作为任务工作文件，含可能到期的访问链接，不复制进公开成片源码。

讲解旁白固定使用 `assets/voice-profiles/default/profile.json` 中的 `reference-doubao.m4a`。需要构造请求时才创建 `voice-bindings.json`：顶层数组只含1项，`referenceId`必须是`doubao`，`url`填写固定参考的实际上传地址，`sha256`若提供必须与固定原件一致。脚本同时锁定voiceId、参考文件名和已知原件摘要；没有备用或自选声音入口。混合片仅为讲解段建立这些记录。

同一任务的固定参考只上传一次，各段复用仍有效的URL；失效时重新上传固定参考。确需格式转换时遵循[固定参考接入](code-video-user-voice.md)保留原件及转换记录，不能换声音。旁白按连续语义和实际工具限制分段，不机械地为每个画面变化调用一次工具。同段可用多个 cue 驱动画面，保留表达节奏和全部内容。

## 选择请求输入

将 `SKILL_DIR`、`PROJECT_DIR` 分别设为当前 skill 和任务工程的实际绝对路径。**独立 Remotion 工程**直接使用其 `video-plan.json`：`audioMode: "narration"`，目标场景已有 `narration.text`。把下例 `intro` 换成实际场景 ID。构造器固定使用包内豆包音色，不提供 `--profile` 参数：

```sh
python3 -B "$SKILL_DIR/scripts/build_voice_request.py" \
  --project "$PROJECT_DIR" --scene intro \
  --bindings "$PROJECT_DIR/voice-bindings.json" \
  --out "$PROJECT_DIR/work/voice/intro.request.json"
```

**其他路线或混合工程中已选择旁白时**，保持 `composition.json` 为唯一创作源，设 `audioMode: "narration"`，在 `audio` 中记录 `role: "narration"` 及稳定的 `id,text,file`。音乐轨不生成 voice request。旁白文件未生成、画面未渲染时，也能先导出旁白请求视图：

```sh
python3 -B "$SKILL_DIR/scripts/export_voice_plan.py" \
  "$PROJECT_DIR/composition.json" \
  --output-directory "$PROJECT_DIR/work/voice-view-r1"
python3 -B "$SKILL_DIR/scripts/build_voice_request.py" \
  --project "$PROJECT_DIR/work/voice-view-r1" --all \
  --bindings "$PROJECT_DIR/voice-bindings.json" \
  --out "$PROJECT_DIR/work/voice/batch.request.json"
```

导出只提取旁白轨，形成 `{audioMode:"narration",scenes:[{id,narration:{text,audioFile}}]}`；不读取或安装任何后端，不读取媒体、不测时、不生成声音、不更新登记。`sceneId` 对应原音轨 ID，并不要求一轨等于一个画面场景。`audioFile` 原样保留 `composition.json` 的相对路径，仅用于请求兼容；这份视图不是可渲染的 Remotion 工程，不要在其目录建立另一份媒体或声音计划。

只修改原 `composition.json`；正文变化后导出到新的任务工作目录，例如 `voice-view-r2`，再构造受影响音轨的请求。导出器拒绝重复 ID、空正文、没有旁白或非 narration 模式，且不覆盖已有计划或登记。此限制不是要求音乐工程改成 narration：仅配乐保持 `audioMode: "sound"` 与 `role: "music"`，直接使用[音乐接入流程](code-video-audio-delivery.md#音乐与混音)。不要直接修改旧视图后跳过源计划更新；临时视图和请求不是创作入口。

## 参考绑定与批量准备

只接受包内固定profile和唯一`doubao`绑定。CLI没有`--profile`；Python API的兼容参数`profile_path`也只接受包内同一路径，其他路径报`FIXED_PROFILE_REQUIRED`。更改voiceId、参考ID、文件名、备用/偏好参考或原件摘要会被拒绝；修改音频后同时改profile摘要也不能替换固定原件。

`voice-bindings.json`中的URL须来自固定参考的实际上传；构造器只校验本地源文件和绑定，不能离线证明URL指向的远端字节。记录和核对实际上传来源，不能给其他音频贴上`doubao`标签。失败时保留固定参考目标，不转用其他音色。

得到请求 JSON 和同名追加 `.outmeta.json` 的本地准备记录。仅将请求 JSON 中的工具参数传给真实工具；sidecar 是本地追踪信息，不是额外 API 参数。只有用户明确要求该段音频时长时才追加 `--audio-duration 20`。构造器要求该值为正整数是本地输入约束，不宣称服务公开了上下限。

多段新旁白优先一次准备：将上例 `--scene intro` 换成 `--all`，`--out` 改为任务工作目录中的 `batch.request.json`。只改部分旁白时用 `--scenes intro,outro`（真实 ID，以逗号分隔），不重建未变段。批量模式读取一次工程、清单，并对每条参考计算一次哈希；下一次执行仍重新检查，不跨任务缓存参考校验。

批量输出为本地清单 `{schemaVersion, tool, requests: [{sceneId, request}]}`。逐项将 **request** 作为工具参数提交，并按 sceneId 对应返回音频；公共视图中它就是音轨 ID。不要把整个清单传给工具，也不假定存在批量 API。批量模式不接受 `--audio-duration`；有明确音频时长的段落仍用单段命令。`--all` 包含所有有旁白的条目，不自动判断旧音频可否复用；只有实际要生成这些段落时才用它。

文字确定后即可准备并提交请求。工具支持并发/异步时，按实际限流并行生成独立段落，等待期间实现画面；只支持同步时依实际能力安排，不虚构任务 ID 或并发接口。组件先使用场景时长与 cue 驱动，声音返回后更新实测时间线，避免围绕估算秒数重写画面。所有结果完成后再统一校准、试听、登记与导出；重试仍遵守工具错误约束。

正文含 `@音频` 加数字会与工具编号混淆，构造器显式报错。先厘清它是需要读出的正文还是引用说明，不悄悄删词；缺失 URL、参考哈希不符或无对应旁白场景也应修正后再准备。构造器核对本地原件，无法仅凭 URL 证明远端上传字节一致，实际上传绑定仍须准确。

指纹用于识别本次请求内容，不是音频已生成、URL 可访问或质量已通过的证明。仅相同旁白文字不足以复用：固定参考的上传/转换、音色指令、实际工具/模型版本和生效参数变化都可能影响生成结果。工具版本未知时不要声称跨版本缓存可靠；本接入不自动执行生成缓存。

## 音频结果回到原工程

独立 Remotion 仍把实际声音接入原工程并用 `npm run register-audio -- --scene=实际ID` 登记。公共路线将声音保存到原 `composition.json` 的 `audio[].file` 指定路径；核对正文后运行 `python3 -B "$SKILL_DIR/scripts/compose_media.py" register-audio "$PROJECT_DIR/composition.json" --id 实际音轨ID`，写入原工程的 `composition-audio-registry.json`。登记仅校验所选旁白，可以先登记、取得实测时长，再渲染场景，不依赖视觉媒体齐备。不要对临时视图执行 Remotion 登记，也不强制其他路线采用 `public/audio/`。合成前按[公共合成约定](code-video-multi-backend.md)核对实际时长、cue 与完整声音，不能用准备请求代替配音验收。
