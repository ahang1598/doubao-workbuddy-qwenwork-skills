---
name: short-drama-highlight
description: 适用于真人短剧、漫剧、动画或 AI 短剧的高光选段与剪辑。围绕剧情看点筛选候选片段、制定分镜方案，或制作独立高光片段、吸睛开场、预告和高光合集。剧本还原或仅处理字幕的请求请使用对应技能。
metadata:
  display_name: 短剧高光剪辑
  display_description: 从真人、漫剧、动画或 AI 短剧中筛选精彩剧情，结合对白与画面，
    围绕剧情高光串联必要铺垫、结果与悬念，制作独立片段、吸睛开场、
    预告或高光合集，也可仅输出带时间戳的片段清单与分镜方案。
  privacyPolicyUrl: https://docs.volcengine.com/docs/legal-agreements/volcano-engines-privacy-policy?lang=zh

---

# Short-drama highlights

Build each highlight around a high-impact moment the viewer can see or hear in the footage. Follow the user's scope, order, duration, count, ending, and packaging requirements. Decide whether the deliverable is candidate ranges, a storyboard, or a finished edit. In the examples, set `$skill_dir` to the absolute path of the folder containing this `SKILL.md`. Run commands from the task workspace.

Ensure Node.js 20+ is available before running local scripts.

## Original language and packaging

Keep the original audio and preserve dialogue captions already burned into the picture. Add [dialogue subtitles](references/local-editing.md#dialogue-subtitles) only on the user's explicit request, in the language spoken in the footage. When dialogue evidence is needed, use [MediaKit CLI ASR](references/evidence-and-selection.md#collect-source-evidence) with the source language the user specified or with automatic language detection.

Use the bundled packaging templates only for Chinese-language footage. A finished Chinese-language highlight includes the drama title, corner badge, and performance disclaimer unless the user explicitly omits an element. [Place the title lower-center and verify its footprint against protected regions](references/hyperframes-overlays.md#export-and-use-the-asset) before rendering; hide it for every overlapping interval, even if no safe title window remains. For other or undetermined languages, export with the original dialogue treatment and apply separately requested graphics when supplied or specified. Determine template eligibility from the retained dialogue and its source language.

Keep the drama picture [full-screen](references/local-editing.md#full-screen-picture). Place subtitles and packaging over the picture within the output canvas.

## Workflow

1. **Review the sources.** Start [dialogue and picture analysis](references/evidence-and-selection.md#collect-source-evidence) as material becomes available. Use timed dialogue and source-linked video or frames in the Agent’s native media understanding. Probe the media and gather supplied transcripts or notes in parallel. Confirm the source language before choosing a [bundled graphics template](references/hyperframes-overlays.md#choose-a-template).
2. **Select the high point and build its arc.** Draft possible arcs while video understanding runs. Lock the selection only after reviewing the completed Agent picture and dialogue observations for every in-scope source and [comparing the strongest candidates](references/evidence-and-selection.md#select-the-high-point) across the full set. Trace the winning moment backward to its stakes and forward to its consequence and next unresolved question. Use the [timing guide](references/storyboard-and-timing.md) to set the opening and joins. For candidates or storyboards, stop here and deliver source ranges, selection reasons, and unresolved evidence.
3. **Assemble and review the rough cut.** For a finished edit, assemble the planned source ranges. If the user requested subtitles, prepare [original-language dialogue cues](references/local-editing.md#dialogue-subtitles) in parallel and use the bundled renderer for newly burned-in captions. For Chinese-language highlights using bundled packaging, record every face, nameplate, caption, on-screen text and key action in the title band as a [title-protection plan](references/hyperframes-overlays.md#export-and-use-the-asset), then let `scripts/prepare_overlay.py --protection-plan title-protection.json` compute and apply the title hide ranges. Run `scripts/check_title_safety.py` against the plan to confirm `status: passed` before rendering the overlay; do not render while the check fails. Review the actual [picture and audio joins](references/local-editing.md#review-the-rough-cut) and align the dependent layers.
4. **Deliver the highlight.** Use the reviewed cut to [export the MP4](references/local-editing.md#export-the-finished-highlight) in one pass with the applicable graphics and [flash-and-zoom ending](references/storyboard-and-timing.md#flash-and-zoom-ending). Omit the effect only on the user's explicit request. Deliver the cut manifest, actual duration and count, selection reasons, and reviewed source scope.

## Attention

- Review decoded frames from the source and finished export with the Agent.
- For Chinese-language highlights, prioritize the built-in three-element HyperFrames template. Choose it according to the footage style and adjust the placement as needed. Render the local template as transparent WebM, then verify it in the finished picture.
- For the title-safe gate, use `scripts/prepare_overlay.py --protection-plan` and `scripts/check_title_safety.py`; both share the deterministic footprint and collision checks in `scripts/title_safety.py`.
- Deliver checked local files through the built-in attachment or upload capability when the user needs a file card or a URL.
