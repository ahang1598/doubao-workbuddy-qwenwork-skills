# Native Canvas + PyAV backend

独立路线：Node.js 的 `@napi-rs/canvas` 在原生 Canvas 上逐帧绘制 PNG，Python/PyAV
读取 PNG 并编码 H.264 MP4；没有浏览器或 Remotion。默认是 1920×1080、24 fps、48 帧
（2 秒）的内部无声演示。编辑 `scene.mjs` 的 `drawFrame(ctx, settings)` 实现内容；
settings 提供 `width/height/fps/frames/frame`，frame 从 0 开始，动画只以帧号为时钟。

缺省按正式画质执行：原生绘制画布短边至少 1080 像素。低清内部试帧须在独立预览工程
添加 `render-profile.json`：`{"mode":"preview"}`，回执会标记 `deliveryReady:false`。
用户明确要求其他尺寸时使用 `{"mode":"custom","reason":"用户要求的具体尺寸"}`。
编码前检查每张 PNG 的真实尺寸，拒绝把低清帧放大伪装成高清；更改 profile 后须重新绘帧。
preview 不会覆盖已有正式视频或无 profile 标记的旧视频。

## 仅安装本路线所需依赖

需要 Node.js ≥20。先使用本目录的精确版本声明安装原生 Canvas：

```sh
npm ci --ignore-scripts
npm run render:frames
```

初始化器须复制 `public/fonts/NotoSansSC-Regular.otf` 与 `OFL.txt`。缺字体/原生 Canvas
二进制会明确失败，不使用系统字体假装同等效果。`@napi-rs/canvas` 0.1.68 使用平台
对应的原生包，请保留 npm 可选依赖。模板包含实际解析的 package-lock.json，交付时保留；
修改依赖后重新生成锁文件。不随包提供 node_modules 或二进制缓存。

完整 MP4 另需 Python/PyAV 和可执行的 ffprobe：

```sh
python -m pip install -r requirements.txt
npm run render
```

推荐 Python 3.11/3.12 的独立虚拟环境，PyAV 固定 13.1.0，使用带 `libx264` 的兼容
wheel。PyAV 自带/链接 FFmpeg 库用于编码，不通过 FFmpeg CLI 编码；**ffprobe CLI**
另外用于实际媒体验收，通常随系统 FFmpeg 安装。没有合适 wheel 时不要把源码构建
失败说成渲染成功。runner 不会安装环境或其他后端。

`PYTHON` 指定编码器 Python 可执行文件，默认 `python3`；`FFPROBE_PATH` 指定 ffprobe。
例如在已激活虚拟环境中，可设置 `PYTHON` 为其 Python 的绝对路径。环境变量为单个
可执行路径，不接受拼接 shell 参数。可独立运行 `python scripts/encode.py --check`
检查 PyAV/libx264/ffprobe；已有帧序列可用 `python scripts/encode.py` 编码。

## 输出与合成契约

- `npm run render:frames` / `node scripts/render.mjs --frames-only`：只生成
  `out/frames/frame-000000.png` 起的 PNG 序列，以及 `out/frames/frames-manifest.json`。
  此模式不需要 Python、PyAV 或 ffprobe，不声称已导出视频。
- manifest 包含 `schemaVersion:1,width,height,fps,frames,pattern:"frame-%06d.png",startNumber:0`。
  pattern 相对 manifest 所在目录；可把它和已核验音频交给公共合成器。
- `npm run render`：先绘帧，再编码，输出 `out/video.mp4` 与 `out/render-result.json`。
  编码器读取并检查每张 PNG 的实际尺寸；ffprobe 解码统计实际帧数，并核对宽高、
  帧率、帧数和无声音轨，全部相符才替换正式文件。
- `metadataVerified` 只代表 ffprobe 技术检查，不代表画面、内容和视听质量已验收。
  frames-only 的清单明确为 `status:"frames-only",metadataVerified:false`。

`out/frames` 为 runner 专用生成目录，重新绘帧会替换它。源配置、绘制源码和脚本保留可编辑；
默认无声 smoke 不替代用户成片所选的旁白或配乐；讲解固定使用包内豆包参考旁白，非讲解默认自主配节奏音乐。默认编码为 libx264、yuv420p、CRF 18、medium；
按需在 encoder 中调整编码参数，并重新检查实际产物。
