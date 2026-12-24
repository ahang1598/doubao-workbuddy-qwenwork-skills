# 质量门禁

默认运行在 [一次性成片模式](oneshot-mode.md)：确认点只有开头一次风格确认，本文件的“验收”全部由执行方自检完成，并留下可追溯记录。

## 文本自锁与静态检查
四道自检门（史实/叙事/文本/字幕预算）通过后由执行方自锁，正式入口：
```bash
python3 -B scripts/validate_preproduction_package.py --input input/preproduction-package.json --require-locked
```
检查旁白/无声二选一、ID/引用/依赖、场景和总规划时长。草案阶段即禁止 `dialogues` 字段（包括空数组）；第一步大纲和分镜只设计旁白，无对白转换环节。自检门不能由结构合法性代替；pending 史料不当确定事实。

策划包结构校验先拦截身份锚点全部雷同的“撞脸”角色，并对缺省结构化面部字段（face_shape/eyes_brows/nose_mouth/facial_hair/skin_marks）给 warning；视觉素材再按 visual-style 逐张目视自检史实、连续性与面部可区分度——隐去冠帽服装后仍能凭脸型、眉眼、鼻唇、胡须、肤色记号与体型分清每个角色，且各自与本人人物卡一致。结构脚本只校验文字锚点和图片覆盖/尺寸，不具备人脸识别能力，是否真的撞脸必须目视确认并写进自检记录，不能以 valid=true 代替。覆盖/尺寸校验：
```bash
python3 -B scripts/validate_visual_assets.py --manifest temp_data/render-input/production-manifest.json --project-dir .
```

## 音频与字幕
按 audio-production 做旁白全量音频解码/静音/电平/时长检测。逐句发音正确性用客观指标复核（字数时长比、句内长静音、峰值、非静音覆盖）；环境具备 ASR 时可对逐句做文本回归核对。无法由客观手段确认的条目写入交付说明的“未覆盖项”，不得表述为“已试听确认”。人声仅同一个 narrator，不生成角色音频；无声不生成空音频。BGM 按 bgm-production 单独解码与响度质检：无人声纯器乐、非静音、来源可播放；`requires_manual_acceptance` 的条目按来源标签与客观电平复核并记录依据。

生成期测字幕宽度与姓名签边界/时长/重叠；模板字体加载后实测 DOM 宽度。按 overlay-style-spec 生成每段旁白、姓名签和无声截图/真实遮罩，逐张打开截图目视并记录自检，再运行 validate_overlay_screenshots（审查模式不渲染 BGM，截图不受音乐影响）。automatic_valid 不包含人脸识别或文字语义；valid 还要求每条 review 记录齐全且无 failed。不得批量填充 passed。

## 成片
生产清单 timing.mode 须为 audio_retimed，props 与清单来自同一次生成。先完成覆盖层审查，再渲染并运行：
```bash
python3 -B scripts/validate_video.py \
  --video out/final-1080p.mp4 \
  --props temp_data/render-input/remotion-props.json \
  --width 1920 --height 1080 --fps 30
```
自动检查：分辨率/帧率、全量解码、帧数和时长对最终时间轴（2帧容差）、props 无缝覆盖、近黑区间、音轨存在与覆盖末段旁白、电平/静音。加入 BGM 后这些检查作用于旁白与音乐混音后的整片音频，峰值不得触顶削波；若电平异常回到 bgm-production 调整音量并重渲。正常无声尾镜可能没有旁白编码，但铺底 BGM 仍可存在，按最后语音边界检查旁白，不强求旁白覆盖无声结尾。冻结检测只报告停留，因为静态漫画本就应静止；不能按冻结直接失败。

目视补查（抽帧看真图）：源素材语义正确、无花屏/闪白/异常跨镜停住、代表性切点、发言起点与画面对应、音画无异常漂移、字幕与姓名签未压脸或压关键物件。自动解码成功不能证明正确素材、完整发音或音乐适配。

## 门禁结论
所有 errors 必须修复，warnings 必须复核并记录。自动 valid 只表示其已实施检测通过；交付还要求四道自检门通过、截图自检记录齐全、成片抽帧目视完成、音频客观门通过。只有上述门禁全过才交付 final-1080p.mp4。
