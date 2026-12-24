# 渲染与逐帧验收

## 一、为什么不靠浏览器截图验收

Studio 的实时预览受机器性能影响，可能掉帧或停在中间态；最终成片由离屏渲染决定。用 `npx remotion still` 抽帧，拿到的是与成片完全一致的像素，问题暴露更早。

## 二、验收流程

### 第一步：抽关键帧

```bash
bash scripts/render_frames.sh Course out/check 0,150,240,330,510,690,880
```

要点：覆盖"每个场景的首帧 + 中段 + 尾帧"，以及所有硬切/闪光帧。硬切帧必须是**单帧精确**校验（例如白闪帧应全白）。

### 第二步：目视检查清单

- [ ] 首帧无黑屏或空帧（除刻意淡入）
- [ ] 文字不越界、不压主体、不被裁切
- [ ] 3D 主体居中、比例合适、无穿模
- [ ] 发光体不发灰、粒子不变大灰点
- [ ] 标签与对应物体位置一致（逐场景核对）
- [ ] 公式/单位排版正确，符号不粘连
- [ ] 转场无突兀跳变

### 第三步：出片

```bash
bash scripts/render_video.sh Course out/course.mp4
```

### 第四步：成片校验

```bash
ffprobe -v error -select_streams v:0 \
  -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration \
  -of default=noprint_wrappers=1 out/course.mp4
```

核对：编码 h264、分辨率、帧率 30、总帧数与设计一致（例如 30 秒 = 900 帧）、时长整数秒。

再抽一处成片帧确认时间轴对齐（`ffmpeg -ss <秒> -i out/course.mp4 -frames:v 1 check.png`）。

## 三、性能与等待

- 1080p 3D 场景单帧约 0.4–0.8 秒；2x 并发下 900 帧约 5–10 分钟
- 渲染是长任务，应在后台执行并关注退出码，不要用短超时的前台命令
- 渲染过程中出现的 `THREE.Clock deprecated` 一类警告属无害提示，可忽略

## 四、常见失败

| 现象 | 原因 | 修法 |
|---|---|---|
| 某帧全白/全黑 | 淡变覆盖或白闪帧错位 | 检查 `fadeInFrames` 与帧号 |
| 渲染到一半退出 | 内存不足 | 降 `--concurrency` 或分段渲染 |
| 成片有音轨缺失 | 未配置音频源 | 检查 `Audio`/`staticFile` 路径 |
| 首尾多出黑帧 | 场景帧数配置多算 | 核对 `course.config.ts` 的时长累加 |

## 五、验收留痕

建议每个微课保留一份 `out/check/` 关键帧目录，作为"已逐帧验收"的证据；交付时在说明里写明验了哪些帧。
