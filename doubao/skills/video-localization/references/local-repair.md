# 平坦背景局部残留修复

用户单独要求局部补修时，使用固定脚本 `scripts/repair_regions.py`。

## 输入与执行

依赖：Python 3、NumPy、OpenCV（`opencv-python-headless`）、Pillow、FFmpeg 和 FFprobe。按[切片补修与回填](commands.md#切片补修与回填)准备输入片段。将残留写入 `repair-targets.json`：

```json
[
  {
    "id": "residual-01",
    "start": 0.0,
    "end": 0.2,
    "bbox": [81, 345, 224, 539],
    "background": "flat"
  }
]
```

- 时间为输入视频起点对应的秒数，处理区间为 `[start, end)`，脚本不额外扩展时间。覆盖残留完整出现区间，不能照搬已经扩展余量的云端擦除请求。
- `bbox` 为输入视频的整数像素坐标 `[left, top, right, bottom]`，右、下边界不包含在区域内。区域须覆盖残留的描边和阴影，且四周留有可采样背景；贴边区域返回失败项。
- `background: "flat"` 根据 [Router 图片复核](commands.md#router-图片复核)返回的画面依据填写，脚本不会自动验证。不要把动态背景或复杂梗图标成平坦背景。
- 密集说明文字的多个行框可能连成大片遮罩；逐行填写框并不意味着是小块残留。渐变或纹理背景上的整段文字不要据此使用本地平坦背景修复。候选出现色块、条带或多边形色差时弃用。
- 仅接受从零开始的恒定帧率、常见 8 位无透明通道像素格式的 SDR 视频；可变帧率、时间偏移、HDR 或旋转元数据不支持时沿用已有画面，限制原因保留在回执中，不自动改帧率、移动时间或转换 HDR。

```bash
python3 "$SKILL_DIR/scripts/repair_regions.py" \
  --video "$WORK_DIR/repair-input.nut" \
  --targets "$WORK_DIR/repair-targets.json" \
  --output "$WORK_DIR/local-repair-01"
```

输出目录必须不存在。目标输入有误时按 ID 返回所有检查到的问题，修复在输入校验通过后开始。

## 输出与验收

脚本使用 OpenCV Telea inpaint，固定半径 3 像素。相同帧的重叠区域合并处理，只写回指定区域的像素。输出：

- `candidate.mkv`：无音轨的 FFV1 无损补修片段，保持输入尺寸、帧数、帧率和像素宽高比。
- `decode.stderr.log`、`encode.stderr.log`：FFmpeg 解码与编码错误日志，保留在输出目录；回执的 `logs` 返回已有日志的路径。
- `comparison-001.png` 等：每个目标的局部修复前后对照，包含区域周围上下文；覆盖首个处理帧、中间帧、末个处理帧及两端紧邻的未处理帧（存在时）。时间记在 `summary.json`。
- `summary.json`：标准输出也返回同一摘要，只含状态、产物路径、目标 ID、预览时间和失败项。

退出码 0、`status=rendered_needs_review` 只表示候选生成和机械检查成功。每个目标仍为 `needs_visual_review`；脚本不能据此判断残留已消除或背景自然。

将脚本生成的对照图交给 [Router 图片复核](commands.md#router-图片复核)，根据文字结论定位异常，按[切片补修与回填](commands.md#切片补修与回填)验收片段。

退出码 2、`status=needs_review` 时，查看 `issues`。输入或依赖错误可在补修开始前修正。渲染失败会删除候选视频，保留原画面并记录具体问题。
