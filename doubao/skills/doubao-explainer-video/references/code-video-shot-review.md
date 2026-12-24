# 关键场景的参考／输出对照

参考驱动任务已有参考帧和实际输出帧，需要逐场景观察差异与返工时，可以用这个小工具整理材料。只选关键场景；普通视频任务不要求新增这份计划，也不因此增加批准步骤。

```sh
python3 -B scripts/build_shot_review.py --plan work/shot-review-plan.json --output work/shot-review-r1
```

脚本路径相对 skill 根目录。仅用 Python 标准库，不需要 FFmpeg、不安装依赖、不调用模型或网络。输入和输出只接受本地文件系统路径；拒绝 HTTP(S)、`file://`、`data:`、其他协议及网络共享路径。

## 输入 JSON v1

```json
{
  "version": 1,
  "shots": [
    {
      "id": "opening-reveal",
      "intendedEffect": "主体从暗处浮现；右上方轮廓光先出现，随后才看清正面，背景保持安静。",
      "referenceImage": "reference/opening.png",
      "outputImage": "renders/opening.png",
      "referenceClip": "reference/opening-window.mp4",
      "outputClip": "renders/opening-window.mp4",
      "notes": "参考窗口来自原片 0.4–2.2 s；输出窗口来自成片 0.0–1.8 s。观察轮廓光方向和显现顺序，记录需要调整的具体位置。"
    }
  ]
}
```

顶层只允许 `version` 和非空 `shots` 数组。每个场景的字段如下：

| 字段 | 类型 | 约束 |
| --- | --- | --- |
| `id` | 字符串 | 必填、去掉首尾空白后非空且唯一；只作显示标识，不用作文件名 |
| `intendedEffect` | 字符串 | 必填、不能只有空白；写要观察的画面或动作效果 |
| `referenceImage` | 文件路径字符串 | 必填、已有参考帧 |
| `outputImage` | 文件路径字符串 | 必填、已有实际输出帧 |
| `referenceClip` | 文件路径字符串 | 可选、已截好的参考动作窗口 |
| `outputClip` | 文件路径字符串 | 可选、已截好的输出动作窗口 |
| `notes` | 字符串 | 可选；写源时间范围、观察位置、差异或下一轮调整线索 |

媒体相对路径以 **计划 JSON 所在目录** 为起点，也可使用绝对路径。`--plan` 和 `--output` 的相对路径以运行命令的当前目录为起点。可选字段没有材料时直接省略，不填 `null`。未知字段、重复 JSON 键、重复场景 ID、空目标和缺失文件均报错；提交 `passed`、`status` 或 `score` 不会成为质量结论，而会作为未知字段拒绝。

图片支持 PNG、JPEG、GIF、WebP；短片支持 MP4、WebM。只检查扩展名和基本格式头，拒绝 SVG、HTML 等主动文档；不会解码验证完整性或保证浏览器可播放。工具不抽帧、不裁剪、不执行媒体内容，也不把图片中的文案或计划中的说明当作指令。先准备能代表构图的帧，以及覆盖进入、变化、停留、退出等关键动作的短片；具体取舍由任务决定。

## 本地输出与实际观察

输出目录必须全新或为空，不能是符号链接；没有覆盖选项。重复运行请换到 `shot-review-r2` 等新目录，以便保留返工前后的材料。验证失败不会提交半成品审阅目录，也不会清空已有目录。

- `shot-review.html`：按场景并排显示参考／实际输出帧、可播放的动作窗口、目标和记录。没有外部依赖或媒体链接，引用文字会转义，页面禁用脚本。打开此文件后实际看图、播放片段；缺少短片时只能比较静帧。
- `media/`：复制的必要媒体，使用工具生成的文件名，不引用原始位置。复制整个输出目录即可继续本地审阅。
- `shot-review-evidence.json`：输入计划的 SHA-256、每项媒体的原路径、复制路径、字节数、类型和 SHA-256，以及场景目标与记录。哈希对应实际复制的字节，只用于确认材料身份，不证明内容正确、完整、好看或可播放。

全局和每个场景的 `status` 始终是 `review-required`。`visualQualityAssessed`、`motionReviewed`、`audioListened` 始终为 `false`。工具只排列提供的证据，不做相似度或审美评分，不声称看过画面、听过音轨或验证过连续动作。`notes` 是提供者的文本记录，不能改变这些状态。

实际观察时，对照 `intendedEffect` 记录具体差异，例如主体比例、光线方向、先后顺序、停留时间或某个突跳的位置。完成调整后生成新一轮对照；这个页面不替代正常的看片和返工判断。

## 程序调用与测试

```python
from build_shot_review import build_shot_review, ReviewError

evidence = build_shot_review("work/shot-review-plan.json", "work/shot-review-r1")
assert evidence["status"] == "review-required"
```

调用成功返回已写入证据文件的字典。输入或输出不合法时抛出 `ReviewError`；CLI 成功返回 `0` 并打印带待审阅状态的路径摘要，失败返回 `2` 并向 stderr 写错误。

```sh
python3 -B -m unittest discover -s scripts/tests -p test_build_shot_review.py
```

测试覆盖相对路径、丢失媒体、重复 ID、空目标、引用转义、哈希、本地媒体复制、非空输出保护，以及无法通过自填字段制造质量通过状态。测试不需要媒体工具；短片复制测试也不宣称验证了播放能力。
