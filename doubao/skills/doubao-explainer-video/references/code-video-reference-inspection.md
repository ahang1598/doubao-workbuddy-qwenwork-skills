# 本地参考片的抽帧与证据准备

已经取得本地参考视频，需要看关键画面或记录来源时使用。工具只准备原片元数据、少量静帧和联系表；不下载站点、不读取 cookies、不解析登录页面，也不从标题猜测没有看到的画面。网站只返回页面壳或错误页时，先通过正常可用入口取得原片，再执行本流程。

```sh
python3 -B scripts/inspect_reference.py --input /absolute/path/reference.mp4 --output work/reference-01
python3 -B scripts/inspect_reference.py --input /absolute/path/reference.mp4 --output work/reference-keypoints --times 0,1,3,5,10,15,19.97
```

脚本相对 skill 根目录；输入可为本地绝对或相对路径，拒绝 URL、`file://`、管道协议等。需要现有 FFmpeg 与 ffprobe，可通过绝对路径 `FFMPEG_PATH`、`FFPROBE_PATH` 指定；不会安装或下载工具。子进程使用参数数组并限制输入协议为本地文件/管道，不拼接 shell 命令。

未指定时，按片长选 6、7 或 8 个均匀分布的概览时点，并给尾部留出可解码余量；已知帧数很少时减少抽帧。它不是镜头检测，不保证抓到每次转场。已知动作或问题发生位置时，应使用自己的时间点，单次最多 24 个。时间必须位于 `[0, 视频时长)`，会排序去重。

## 时间与帧索引

`--times` 单位为秒，相对视频流起点。为接近请求位置，工具采用半个名义帧间隔的预留和片尾限制；记录请求秒数、实际传给 FFmpeg 的 seek 位置。它没有测量返回帧的 PTS，因此标签写“requested ≈ … s”，不能当作逐帧或词级精确时间戳。

需要明确帧号时使用：

```sh
python3 -B scripts/inspect_reference.py --input /absolute/path/reference.mp4 --output work/reference-frames --frames 0,90,150,300,599
```

帧索引从 0 开始，通过 FFmpeg 对解码后展示顺序的 `n` 筛选，一次解码取得指定帧；不先按秒定位。索引模式也可用于可变帧率视频，但不能直接把 `index / 平均FPS` 称为精确秒数。ffprobe 的平均/名义帧率相同也不证明已验证 CFR。元数据有帧数时先检查范围；缺失目标帧则失败，不以更少的图片冒充完成。

## 产物与覆盖

输出包含：

- `still-001.png` 等：按时间/帧号排序的静帧；原片保持不变。
- `contact-sheet.png`：FFmpeg 缩放、留边、tile 生成的联系表，不裁切画面。
- `contact-sheet.html`：带序号和请求位置的静帧索引，无外部依赖；避免依赖 FFmpeg 的 drawtext 或特定系统字体。
- `reference-evidence.json`：原片绝对路径、SHA-256、媒体元数据、请求位置、静帧实际路径/尺寸/哈希、工具路径及验证限制。

输出目录必须全新或为空。`--overwrite` 仅替换该工具自己生成且没有混入其他文件的旧输出；不会清空任意目录，也不允许输出目录包含原片。先在临时目录完成抽帧和结构检查，再提交结果；失败不提交新的成功回执。使用不同目录可保留多轮分析。

## 如何解释证据

工具会记录视频流、编码尺寸、时长、帧率分数、元数据帧数、旋转/像素比例和音轨存在性。静帧经过 FFmpeg 自动旋转与方形像素 RGB 转换；未验证 HDR 色彩管理，检测到 HDR transfer 时会在回执中标明限制。

`wholeVideoViewed`、`audioListened`、`visualQualityAssessed` 始终为 `false`：成功探测或抽出几张图，不等于看完原片、听过音轨、理解了连续动作，也不产生画质评分、作者/制作软件归因、碰撞验证或自动转写。后续实际看图、看片或试听时再记录相应观察；不要把未执行的检查写成通过。

本地回归测试：

```sh
python3 -B -m unittest discover -s scripts/tests -p test_inspect_reference.py
```

有可用 FFmpeg/ffprobe 时，测试会在临时目录生成短测试素材，实际验证抽帧、联系表、显式覆盖和原片哈希不变；缺工具时仅跳过媒体集成测试，不声称其通过。
