# 三维课程讲解视频（three-d-course-video）

把有空间结构的知识点做成"分模块讲解"的 3D 教学视频：three.js 代码建模 + Canvas 程序化贴图 + headless Chromium 逐帧渲染 + 配音合成。

## 使用

本目录是 micro-course-video 的内置模块，不单独安装或触发。先读取 `MODULE.md`，路径与命令工作目录遵守根 `references/layout.md`。

## 目录

```
MODULE.md                      # 主线：五道闸门 G0–G4、质量下限、失败模式
references/
  quality-gates.md            # 逐段 8 条验收表 + 翻车复盘
  tech-pipeline.md            # 环境判据、渲染页契约、录制、音频、故障对照
  visual-craft.md             # 材质参数、灯光三层、贴图清单、缺陷修法
  teaching-design.md          # 四段式骨架、模块表字段、讲解词六条规则
  camera-language.md          # 五种镜头、七模块机位模板、安全区
assets/template/              # 起工程时整目录复制
  plan.md                     # 模块表模板
  web/index.html              # 渲染页（__seek/__total/__ready 契约）
  web/js/{model,textures,script,parts}.js
  web/timeline.json
  tools/{record.py,make_timeline.py,assemble.sh}
  audio/narration.json

```

## 依赖

- python3（playwright、Pillow）、chromium（`/usr/local/bin/chromium`）
- ffmpeg（含 libx264）
- `audio_to_audio_plus`（上传包内音色参考生成旁白）、Noto CJK 字体（字幕）
- three.js 0.186.x 本地副本放进 `web/vendor/`（`three.module.js`、`three.core.js`）

## 最小跑通

```bash
cp -r assets/template ~/my-course-video && cd ~/my-course-video
mkdir -p web/vendor out frames refs audio
# 放入 three 本地副本后
cd web && nohup python3 -m http.server 8899 --bind 127.0.0.1 &
cd .. && python3 tools/record.py 20 0 200 0.75
bash tools/assemble.sh
```
