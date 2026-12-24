# 来源说明

整合日期：2026-10-15。

## 业务内容

- 统一入口规则整理自 `user_skills/comic-video/SKILL.md`；
- 策划规则与参考文件整理自 `user_skills/history-story-preproduction/`；
- 生产规则、脚本与资产整理自 `user_skills/comic-video-production/`。

本包使用一套统一策划与生产协议，重复的路由和门禁只在 SKILL.md 保留一份。

## 声音脚本

以下脚本复制并裁剪自 `user_skills/run-sound-workflow/scripts/`：

- `run_sound_workflow.py`
- `sound_workflow_core.py`
- `sound_workflow_case.py`
- `sound_workflow_voice.py`
- `sound_workflow_bgm.py`
- `sound_workflow_effect.py`

复制时间为 2026-10-15。它们作为包内实现使用，不再要求目标空间安装原声音技能。

`prepare_bgm_asset.py` 是本包新增脚本（非复制件），消费 `bgm-recommend`/`bgm-catalog` 选定的 `HISTORY_COMIC_BGM_SELECTION`，负责纯器乐校验、BGM 下载、ffmpeg/ffprobe 解码与响度质检，并产出供 props 生成器和 Remotion 模板使用的 `HISTORY_COMIC_BGM_ASSET`。逐镜音效接口虽随声音脚本一同打包，但标准模板不渲染音效。

## Remotion 模板

模板按 `user_skills/remotion-best-practices/` 4.0.520 版规范编写，使用 Remotion 帧驱动动画、本地字体、显式音频 Sequence 和不改变总时长的绝对定位交叉溶解。未复制通用知识库或无关示例。

## 资产

五张风格参考图、字幕参考图与空 VTT 来自原生产技能。正式对外分发前仍需由包所有者确认这些图像资产的再分发权限。

合规边界：这些图像只作为本技能内部的画风基准使用，不再分发给第三方；若平台审核要求提供素材授权证明，先移除 `assets/reference-pages/` 与 `assets/overlay-reference/`，改用 [视觉标准](visual-style.md) 的文字描述作为风格基准（会降低画风稳定性），或替换为用户自有授权素材后再生成。

原生产技能附带的 `SourceHanSansSC-Heavy.ttf` 含损坏的 cmap，Chromium 无法加载，因此未继续打包。当前字体替换为 Debian `fonts-noto-cjk` 提供的 `NotoSansCJKsc-Bold.otf`；Noto 字体按 SIL Open Font License 1.1 分发，许可证随包放在 `assets/fonts/OFL.txt`。
