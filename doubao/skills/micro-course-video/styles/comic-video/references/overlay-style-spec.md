# 字幕与覆盖层验收规范

## 固定字幕
只在旁白镜显示锁定旁白。默认 Noto Sans CJK SC 700（随包 `NotoSansCJKsc-Bold.otf`）、42px、行高1.2、字距4px、白字黑色5px全周描边、无底板/高亮、底边距85px；左右安全边距120px，最大宽1680px，最多一行。

Unicode 标点显示为空格并合并空白，音频仍读原文。超长旁白按 [一次性成片模式](oneshot-mode.md#3-自锁用自动改稿替代内容确认) 自动拆镜或精简后重新自锁（最多两轮），不缩字、截断或两行。姓名签/字幕不能遮挡脸、手势、关键物件。无声镜无语音文字；不生成对白气泡。

## 两层测量
1. 生成器加载随包字体做宽度/边界预算，检查姓名签时长和字幕/纸签重叠。
2. Remotion 在字体加载后用真实 DOM 宽度再阻断超宽。审查脚本渲染真实字幕遮罩，按像素计算 bbox，不信任手填 bbox。

## 生成实际证据
工程安装依赖后运行：
```bash
python3 -B scripts/generate_overlay_audit.py \
  --props temp_data/render-input/remotion-props.json \
  --render-project temp_data/remotion-project \
  --output-dir temp_data/overlay-audit
```
输出目录须不存在，以免覆盖以前证据。每个旁白、无声镜和姓名签都生成完全显示阶段样本；截图、遮罩、帧号、文本和 props 哈希绑定。新 props 必须重新审查，不能沿用旧证据。

## 自检验收及门禁
逐张打开每张 normal 截图（真实看 1920×1080 图），核对实际文字、人物对应、可读性、单行、无遮挡。把 `overlay-audit.json` 各条 `review` 填为 status=passed/failed，`reviewer` 固定写 `agent-self-review`，`checked_at` 写真实时间，`notes` 写具体观察。默认 pending；只能为真正看过的截图填 passed，不得批量填充；仅填 occludes=false 不能通过。

```bash
python3 -B scripts/validate_overlay_screenshots.py \
  --props temp_data/render-input/remotion-props.json \
  --audit temp_data/overlay-audit/overlay-audit.json
```
`automatic_valid` 只表示维度、哈希、完整样本覆盖、渲染遮罩几何通过；`valid` 还要求全部自检记录齐全且无 failed。脚本不做人脸识别、OCR或道具语义判断，自检记录不能被描述成自动检测证明，也不能对外表述为“已人工验收”。
