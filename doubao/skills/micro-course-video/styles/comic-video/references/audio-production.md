# 声音生产

唯一旁白生成链路见根 [统一语音规范](../../../references/narration.md)。上传 `$SKILL_ROOT/assets/voice-reference/doubao-voice-reference.mp3`，调用 `audio_to_audio_plus`；不得再使用音色 ID、音色目录或直连 TTS 服务生成第二套旁白。

## 1. 生成与结果交接

优先整段生成，受工具长度限制时按语义段生成。读取工具真实 schema，不猜测参数。锁定文本与原始返回音频逐项对应；整段通过 ASR/对齐映射镜头，分段按实测采样时长累计排布。记录实际工具、参考文件哈希、文本、音频路径、时长和镜头映射。

已有 `audio_manifest_adapter.py case` 是本地文本交换工具，保留以兼容旧项目，不是配音入口。工具输出适配成 `{assets:[{line_id,text,voice_id,audio_url,status_code:0}]}` 后可继续使用下列本地下载与验收链路。`voice_id` 作为内部一致性标识使用 `reference-audio`，不是远端音色选择参数。本地音频可直接生成同 schema 的 download manifest，跳过 URL 下载，继续 finalize。

## 3. 下载与检测
```bash
python3 -B scripts/audio_manifest_adapter.py manifest --package input/preproduction-package.json --result input/audio-result.json --output input/audio-download-manifest.json
python3 -B scripts/download_audio_assets.py --manifest input/audio-download-manifest.json --base-dir .
python3 -B scripts/audio_manifest_adapter.py finalize --manifest input/audio-download-manifest.json --base-dir . --output input/audio-manifest.json
```
finalize使用ffprobe真实时长并全量ffmpeg解码；拼接前后运行 `$SKILL_ROOT/scripts/validate_audio_timeline.py` 检查 overlap、截尾和异常间隔；静音/损坏硬失败，接近满幅峰值、低音量、句内长静音、异常字数时长比作为警告。它不证明没有底噪、截字或读错：逐句发音正确性用客观指标复核（字数时长比、句内静音、非静音覆盖），环境具备 ASR 时可对逐句做文本回归比对；仍无法确认的条目写入交付说明的“未覆盖项”，不得表述为“已试听”。音色一致、锁定文字逐字一致、无声仅timing-only且无音频路径。

如需单条诊断：
```bash
python3 -B scripts/audio_quality.py --audio public/narration/scene-001-shot-01.mp3 --text "锁定旁白"
```
警告必须复核并记录客观依据（电平、时长、字数比、静音分布），或重新生成该条；不能仅因返回valid=true忽略警告。新音色的服务可用性须以实际dry-run结果为准，配置值不是成功配音证明。

## 4. 背景配乐
旁白链路保持单一 narrator，不在这里混入音乐。BGM 按 [BGM 生产](bgm-production.md) 单独走“按风格卡标签 RAG 选曲 → 下载解码/响度质检 → 写入 props 全局音乐轨”的流程，要求无人声纯器乐、低音量铺底且不遮挡旁白；曲目在交付说明中告知，不在中途征求选曲确认。
