# 历史漫画视频生产流程

## 项目与预检
任务使用独立项目 input/public/temp_data/out，保留 Skill 根目录不落任务缓存。输入为已自锁的策划包、可选 namecards.json、audio-manifest.json 与 bgm-asset.json；不准备对白或气泡文件。

```bash
python3 -B scripts/validate_preproduction_package.py --input input/preproduction-package.json --require-locked
python3 -B scripts/generate_production_artifacts.py --input input/preproduction-package.json --output-dir temp_data/render-input
```
第二条可以先作预估，不要求真实音频；字幕已做字体宽度预算。第一阶段已直接产出纯旁白策划包，生产阶段只读取锁定旁白，无对白转旁白步骤。

## 视觉和声音
遵守 [视觉标准](visual-style.md)：每次编辑携带5 张风格参考图；全部人物卡与复杂环境/单人/多人试镜先做内部校准自检，通过后直接批量逐镜图，不再逐项征求用户确认。人物锚点仅用于画面连续性。

```bash
python3 -B scripts/validate_visual_assets.py --manifest temp_data/render-input/production-manifest.json --project-dir .
```
声音按 [声音生产](audio-production.md)；人声只有 narrator，默认包内参考音频；逐镜锁定原文逐字生成。无声镜不生成空音频。finalize全量解码、测电平/静音、测时长，不能从规划估值或服务推测值建立终渲；发音正确性以客观指标复核并按交付说明标注未覆盖项。背景配乐按 [BGM 生产](bgm-production.md) 按风格卡标签自动选曲、下载质检为 input/bgm-asset.json；旁白是全片唯一人声，BGM 为独立的无人声纯器乐音乐轨，与旁白人声分开混音、不占用镜头时间轴。

## 最终时间轴
```bash
python3 -B scripts/generate_production_artifacts.py \
  --input input/preproduction-package.json \
  --namecard-config input/namecards.json \
  --audio-manifest input/audio-manifest.json \
  --bgm-asset input/bgm-asset.json \
  --retime-to-audio \
  --narration-tail-padding-seconds 0.45 \
  --final-tail-padding-seconds 0.8 \
  --silent-shot-hold-seconds 1.2 \
  --transition-frames 18 \
  --output-dir temp_data/render-input
```
`--bgm-asset` 为可选项：提供时 props 写入一条全局 BGM 音乐轨，省略时退回无 BGM 的旁白-only 产物。姓名签可省略；有配置时明确指定适合所在镜头的delay/fade/hold，不自动缩短。镜头边界按旁白实际帧数+普通尾留白0.45s（末镜0.8s）计算；无声默认1.2s或timing-only覆盖。时长向上对齐30fps整帧；视觉溶解不加时，BGM 也不改变镜头时长。生成器阻断纸签越界/越镜/同镜同时显示/与字幕重叠以及字幕超宽。

## 渲染与闭环
按 [模板](remotion-template.md) 准备自包含工程，注册随包字体并实测加载。渲染旁白字幕/音频、一条可选全局 BGM 音乐轨（低音量、循环、首尾淡入淡出）、姓名签和分镜图，无声镜不显示语音文字。

按 [覆盖层规范](overlay-style-spec.md) 生成全部截图与真实字幕遮罩；逐张打开截图目视并填写 `agent-self-review` 记录，不批量填passed。按 [门禁](quality-check.md) 通过后终渲/检验/交付唯一final-1080p.mp4。

用户看完成片提出修改时进入返修：内容、镜头顺序/旁白变动重新自锁并重做受影响下游；视觉变动重出对应图与证据；音色、BGM 曲目或混音参数、字幕/姓名签位置、时间轴或转场变动重建证据并重渲。已交付成片不随Skill更新自动重做。
