# Remotion 模板

## 模板范围

`assets/remotion-template/` 是本技能的固定合成工程，包含：

- 1920×1080、30fps 动态 Composition；
- 静态分镜图与 18 帧非加时交叉溶解；
- 旁白字幕；
- 动态姓名纸签；
- 逐镜旁白音频轨；
- 可选全局 BGM 音乐轨：低音量、循环、开头淡入与结尾淡出，仅在正常渲染模式输出；
- 审查用旁白字幕遮罩渲染（不用于终渲，也不渲染 BGM）。

它不包含 node_modules，也不包含任务生成的图片、旁白与 BGM 声音文件。

## 准备工程

```bash
python3 scripts/prepare_remotion_project.py \
  --project-dir . \
  --props temp_data/render-input/remotion-props.json \
  --output temp_data/remotion-project
```

脚本复制固定模板、字体和 props，并把 props 引用的本地图片、旁白音频以及顶层 `bgm.src` 指向的 BGM 文件复制到工程 `public/`（无 `bgm` 字段时不复制音乐）。输出目录必须为空或不存在，避免覆盖已有工程。

## 安装与渲染

进入准备好的工程后：

```bash
npm install
npm run render -- --props=input-props.json ../../out/final-1080p.mp4
```

渲染脚本固定使用 Composition `HistoryComic`、H.264 视频和 AAC 音频。任务参数由 `input-props.json` 提供。

## 时间轴语义

- `shot.from` 与 `durationInFrames` 决定声音和覆盖层边界；
- 非末镜视觉层额外延长 `transitionFrames`，只用于淡出；
- 下一镜仍在其原始 `from` 开始并淡入；
- 前后视觉层重叠不扣减总时长；
- 字幕、姓名签和旁白音频不跟随视觉延长；
- 全局 BGM 从第 0 帧铺到 Composition 结尾并按帧做音量包络，不属于任何镜头，不改变 `shot` 边界与总时长。

## 验证

首次迁移后至少执行：

1. `npm install`；
2. 使用自检生成的 props 运行 `npm run compositions`；
3. 渲染一帧检查字体、字幕与姓名签；
4. 渲染短样例并运行 `scripts/validate_video.py`；
5. 含 BGM 时核对 `public/` 已复制音乐文件、文件哈希与 bgm-asset 记录一致，并确认淡入淡出帧数与 `volume` 已传入；混音后无削波、旁白电平仍高于 BGM。
