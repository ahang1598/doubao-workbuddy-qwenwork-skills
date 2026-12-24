# 技术管线

## 一、环境判据

| 检查 | 命令/方法 | 结论 |
| --- | --- | --- |
| 有无 GPU | `ls /dev/dri` 为空 → 无 | 只能 SwiftShader，别试 `--use-gl=egl` |
| ffmpeg | `ffmpeg -version` 看 libx264 | 有则直接编码 |
| chromium | `which chromium` | playwright 自带浏览器常缺失，必须 `executable_path` |
| 字体 | `fc-list :lang=zh` | 缺 Noto CJK 会出方块字 |

## 二、渲染页契约（index.html）

1. 场景状态必须是**时间纯函数**：`__seek(t)` 内部把整棵场景按 t 重算，禁止依赖 `performance.now()` 或动画累积。
2. 暴露四个全局：
   - `window.__ready`：首帧渲染完成后置 true；
   - `window.__total()`：返回总时长（秒）；
   - `window.__seek(t)`：把场景推进到 t 秒并同步渲染一帧；
   - `window.__scene` / `window.__renderer`：调试用。
3. 地址栏开关：`#t=<秒>&pr=<渲染比>`，另有 `noenv`（关环境贴图）、`fast`（关阴影/补光）用于排障与提速。
4. 字幕与标注用 DOM 层（`#cap`、`.lb`），在 `__seek` 里同步更新文本与位置，屏幕坐标 clamp 到安全区（左右各留 8%，下方留 12% 给字幕）。

## 三、逐帧录制（tools/record.py）

- 单实例、单标签页、前台窗口；后台标签会被 rAF 节流导致丢帧。
- 每帧：`__seek(i/fps)` → 等两帧 `requestAnimationFrame` → `screenshot({type:'jpeg', quality:95})`。
- **截图类型只接受 `png|jpeg|webp`**；写 `jpg` 会抛参数错误。
- 断点续传：目标文件存在且 >20 KB 就跳过，可反复重跑补缺帧。
- 帧命名 `frame_%05d.jpg`，与 `assemble.sh` 的 `-i frames/frame_%05d.jpg` 一致。
- 想验证某段是否被代码改动影响：删一帧重录，与旧帧算像素平均差；<1 判定等价，可保留旧帧省时间。

## 四、音频合成参数

| 项 | 值 |
| --- | --- |
| 采样率 / 声道 | 48000 Hz / mono（TTS 输出统一重采样到 48k） |
| TTS | `audio_to_audio_plus` + 包内 `$SKILL_ROOT/assets/voice-reference/doubao-voice-reference.mp3`，以真实音频时长驱动时间轴 |
| 段内补静音 | `apad=whole_dur=<段时长>`，保证每段音频长度 = 槽位长度 |
| 段间留白 | 1.0 s `anullsrc`，与 timeline 的 `gap` 一致 |
| 拼接 | concat demuxer（文件列表），再 `-c:a pcm_s16le` 输出 |
| 校验 | `ffprobe format=duration`，与 `Σdur + gap×(n-1)` 之差 <0.2 s |

## 五、性能调速顺序（无 GPU）

1. `pr=0.75`（内部渲染比，1080p 输出仍清晰）；
2. 关补光/环境贴图（`noenv`、`fast`）——琉璃瓦本来就该低 envMapIntensity；
3. 降帧率（20 → 15，成本降 25%，运动略滞）；
4. 最后才降分辨率（720p 省时明显但成片观感下降）；
5. 不要开多实例并行：4 核实测无线性加速；降 viewport 分辨率几乎无收益。

## 六、故障对照表

| 现象 | 判断 | 处置 |
| --- | --- | --- |
| 全黑 / 全白帧 | 强开 GPU 或环境贴图强度过高 | 关 `noenv` 复测；`envMapIntensity` 降到 0.15 |
| 文字/标注永不出现 | 场景内用了相对时间 | 改为 `__seek(t)` 直接算状态 |
| 整段缺帧 | 标签页在后台被节流 | 前台单标签；或用 `--disable-background-timer-throttling` |
| 俯视屋顶整片发黑 | 三角面绕序反 | 翻转索引，或材质 `side: DoubleSide` |
| 录制脚本 `type` 报错 | 传了 `jpg` | 改 `jpeg` |
| 合成脚本 exit 2、无输出 | `set -o pipefail` + `ls|head` 触发 SIGPIPE | 用 `FILES=(frames/*.jpg)` 取首帧，`$((10#...))` 去前导零 |
| 音画差 1 s 以上 | 音频按旧时长拼的 | 按当前 timeline 重拼 `audio_mix.wav` |
| 页面 404 / 取到别的项目 | 8899 端口上跑的是另一个工程 | `pkill -f "http.server 8899"` 后重新指向本工程 web 目录，确认 `curl` 200 |
