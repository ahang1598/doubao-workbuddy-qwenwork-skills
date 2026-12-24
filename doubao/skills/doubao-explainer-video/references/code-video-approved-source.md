# 外部场景素材接入视频流程

skill提供代码视频的装配、时间控制、构建与验收；具体原稿素材单独提供。墨境与庭院住宅的固定源码、视频适配器、配乐、时间表和对照图均在独立的 `doubao-video-scene-materials` 素材包中，不复制回skill目录。

## 支持的两类原稿素材

| reference | 素材提供的内容 | skill负责 |
| --- | --- | --- |
| `mojing-v2` | 原稿水墨造型、布局、墨迹算法、适配器、事件时间表和配乐 | 校验并装配素材，按帧回放，合成视频 |
| `qiju-v1` | 原稿住宅、家具、材质灯光、适配器、镜头时间表和配乐 | 校验并装配素材，控制摄影时间线，合成视频 |

只要支持这些场景，skill不必内置具体房子、游龙或整套项目。通用流场、对象扩展、SceneSpec、相机与视频后端仍可用于新设计；同款复现时优先读取外部素材；没有可用素材时继续自主规划同类代码视频，明确属于自主创作。

## 使用方式

素材包是可选输入。有素材时分别解压/安装skill和素材包。`CODE_VIDEO_SKILL` 是skill根，`MATERIALS_DIR` 是包含 `material-pack.json` 的独立素材目录，`PROJECT` 是新的工程目录：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/init_approved_video.py" --materials "$MATERIALS_DIR" --reference mojing-v2 --output "$PROJECT" --purpose showcase
```

住宅使用 `--reference qiju-v1`。初始化只复制选中场景的资源，技能侧提供构建与捕帧脚本、所选依赖和字幕字体；素材侧提供原稿、视频适配器、计划、配乐及来源清单。不会把外部素材安装进skill，也不会自动重签其来源摘要。

未提供 `--materials`，或素材目录/所选素材不存在、不可用时，初始化入口正常返回 `planning-required`（非错误退出）。模型应继续按 `suggestedBackend/suggestedCapability` 和用户题材规划画面、脚本与时间线，再用 `init_backend.py` 创建代码视频工程。不要停在这份状态记录，不要要求用户补包后才继续，也不要把技术样例直接当成最终场景。

工程内执行：

```sh
npm ci
npm run render
```

用已有浏览器和FFmpeg，设置 `CODE_VIDEO_BROWSER_EXECUTABLE`、`FFMPEG_PATH`；需要时设置 `FFPROBE_PATH`。额外宿主参数遵循 `CODE_VIDEO_BROWSER_ARGS_JSON` 与 `CODE_VIDEO_BROWSER_PIPE` 约定。

`out/render.mp4` 是中间画面。展示模式的 `composition.json` 已连接素材包的配乐，再生成最终视频：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/compose_media.py" render "$PROJECT/composition.json" --output out/final.mp4
```

讲解模式使用 `--purpose explanation`，仍需生成并登记固定参考旁白和完整字幕；素材包的配乐不能代替旁白。原生中间视频保持 `deliveryReady:false`。

## 素材与skill分别校验

- skill使用自身 `release-manifest.json` 检查脚本、runtime、依赖清单与字体。
- 素材包使用 `material-pack.json` 检查包标识、格式版本、所选文件及摘要，版本独立于skill发布号。
- `source-profile.json` 继续绑定原稿和视频适配器，初始化和渲染均检查。模型不能为了过检查自动重签、更换原稿或删掉检查。
- 缺场景素材或素材不可用时，公开初始化入口转入自主规划，并记录具体原因；不声称使用了原稿。低层素材检查仍严格验证摘要，便于维护排错。其他通用视频能力不依赖素材包存在。

有可用材料时，其中的默认 `reference-plan.json` 决定已认可画面的时间表。首次要求同款视频时直接使用默认配置；用户明确需要改时长、事件或镜头时才修改对应参数，不重新设计素材本身。

## 视觉与交付边界

原稿捕获保留素材提供的视觉实现，包括原流场网格的显示插值。其验证依据是来源一致、原生最终视口/主画布与同状态图像对照，不冒称覆盖所有中间栅格的通用质量审计。跨宿主仍需检查字体与GPU差异，并从最终MP4核对声音和画面。

这条流程交付视频或可编辑视频工程，不交付网页产品。具体素材可以单独更新或替换，skill无需重新携带一整套项目。

## 测试提示词

不提供素材也可以直接提出“制作一段水墨流场视频”或“制作一段三维室内运镜视频”，模型按自己的能力规划和实现，不以缺素材包为由中断。默认声音/字幕要求仍按视频用途执行。

- 使用当前skill和我提供的独立素材包，选择 `mojing-v2`，沿用默认原稿和12秒时间表，完成配乐合成并交付MP4。
- 使用当前skill和我提供的独立素材包，选择 `qiju-v1`，沿用原住宅、默认镜头和配乐，交付12秒MP4。
