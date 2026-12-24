# 部署与执行核验

本发布标识为 code-video-20261111-r16，skill 名为 doubao-explainer-video。核对本次发布清单与实际执行文件，不凭目录名称判断版本。

## 发布包先一致，再分发

入口、源码与清单作为一个完整版本发布。`SKILL.md`显式记录releaseId；名称、描述、换行或平台元数据处理若会改变入口字节，必须在最终文件上重建清单，然后打包，不在制作时忽略摘要或自动接受未知改写。

维护发布时运行 `python3 -B scripts/release_manifest.py --archive /发布目录/新版本.zip`，生成清单并逐文件核验ZIP里的大小和摘要；再执行 `validate_bundle.py`。输出ZIP放在skill目录外，不能覆盖旧包。平台会二次处理文件时，部署方须对最终实体再生成清单并抽检选中路线；包内校验通过不证明后续改写仍一致。普通使用不重新生成清单。

## 先核对实际文件

会话内显示的 SKILL 文案、磁盘文件、任务工程和依赖是四层不同状态。读取正在执行的实体根，确认它包含 release-manifest.json、scripts/audit_install.py，以及选中路线的说明、模板和入口。不能以旧版 validate_bundle.py 自身 PASS 代替本发布检查。

用实际绝对根设置 CODE_VIDEO_SKILL，以选中路线设置 CODE_VIDEO_BACKEND，再执行入口提供的 audit_install 命令。回执记录实际 sourceRoot、releaseId、入口摘要、所选后端与本次核验范围。发布时才做全包校验；制作只校验选中路线，小型文件按摘要，大字体按存在性/大小，不读取未采用的引擎源码或安装它们。

可选能力不是新后端。仅采用 [three-product-motion](capabilities/three-product-motion.md) 时，在 audit/init 中加 `--backend three --capability three-product-motion`；该能力的源码、配置与说明随选中组核验，基础 Three.js 和其他路线不读取或复制它。能力文件缺失仍是部署问题，不代表只能回退基础样例。发布清单会校验全部已发布能力，但普通制作不会因此加载全部能力。

| 状态 | 含义 | 处理 |
| --- | --- | --- |
| RELEASE_MISMATCH | 文案、发布清单或实体版本不一致 | 找到本次完整包；不能把旧模板当新版 |
| SELECTED_FILES_MISSING / BUNDLE_DIGEST_MISMATCH | 所选路线文件缺失或与发布不符 | 完整解压同版资源后重验 |
| BACKEND_PROJECT_MISMATCH | 请求路线与实际工程身份不同 | 指向正确工程，或明确调整真实路线 |
| DEPENDENCY_MISSING | 所选路线依赖不齐 | 仅准备该路线需要的包，记录实际安装结果 |
| RUNTIME_FAILED | 真实命令运行失败 | 保留错误、命令与日志；不能引用旧产物判成功 |
| DELIVERY_REQUIREMENTS_MISSING | 最终出口缺少本次任务的声音/字幕要求 | 按任务补充 delivery-requirements.json，不从静音样例推断要求 |
| DELIVERY_NARRATION_REQUIRED / DELIVERY_MUSIC_REQUIRED / DELIVERY_CAPTIONS_REQUIRED | 缺少本次要求的真实声音或字幕 | 补齐对应素材、登记与字幕区间，再运行最终出口 |
| DELIVERY_AUDIO_STREAM_MISSING / DELIVERY_AUDIO_UNVERIFIED | 编码后音轨不符或声音测量未通过 | 检查混音、编码和响度处理，不能将画面成功当作成片成功 |

平台只更新说明、没有同步子目录时，优先将用户本次完整ZIP解压到任务目录，直接使用这份资源作为执行根。实体管理目录不可写时也可使用任务目录副本，不必改变系统权限。若ZIP在云电脑不可读取，说明资源下发缺口，不假称已安装。能按官方接口自行搭建同一目标后端时可继续执行，来源标记 manual，并保留自己的真实试渲日志和产物；不要把模板缺失当成只能做平面的依据。

## 工程身份与执行

init_backend.py 只复制一个后端，并把实际来源写入 backend-project.json。文件包括后端、发布标识和初始化时的交付要求，不代表已安装依赖或渲染。当前有效要求由项目根 `delivery-requirements.json` 保存，最终出口读取它；不能用后端视频的音轨情况反推应交付什么。任务内正常修改 scene、props 或画面代码是预期行为，不拿修改后的场景摘要与发布模板强行相等。

初始化缺省 `--purpose explanation`，要求旁白和字幕；产品/视觉展示用 `--purpose showcase`，要求配乐。用户明确变更声音或字幕时，使用 `--audio-mode`、`--no-captions` 和 `--delivery-reason` 记录例外，具体格式见[交付要求](code-video-audio-delivery.md#独立的交付要求)。声音要求与 `--profile preview` 等画质选项独立，降低预览分辨率不会取消声音与字幕。

选中能力时先复制基础模板，再应用其覆盖文件，marker 记录 capability；check/run 会据此推断所需能力，并核对后端与项目身份。`three-product-motion` 的 `product-motion.json` 和 assets/motion/effects 模块可正常修改；执行回执记录本次摘要，不强制等于演示版本。指定能力与 marker 不一致、缺少该项目必要模块时明确失败。

check_environment.py 接收 --project 时必须核对后端身份。已有工程可用 --existing-project，报告应明确其来源未由本发布初始化，并按真实依赖及入口检查。已有 Remotion 项目内部加入 Three.js，属于 Remotion 编排与三维绘图组合，不能伪称独立 Three.js 后端已通过测试。

run_backend.py 提供随包模板的统一执行入口，只运行选中的后端。它不安装依赖，记录 requestedBackend、实际执行依据、发布来源、命令、源文件摘要、退出状态和本次产物。原生入口的自有回执仍保留。--dry-run 只展示计划；PNG 成功不等于有声 MP4 完成；新运行失败后旧视频可保留，但不能被标成本次生成。

SVG/Canvas、p5、Three、Manim、原生Canvas的产物只表示画面阶段完成，`deliveryReady:false`；包括原生出口生成的无声MP4。经公共合成或Remotion原生最终出口，按独立要求完成声音/字幕预检、编码后音轨与响度核对，才可能得到 `deliveryChecks.passed:true` 和非preview成片的 `deliveryReady:true`。分辨率、完整帧数或 `status` 均不能单独证明可交付。Remotion内部静音探针使用 `npm run render -- --visual-only`，正常渲染不放行缺声音/字幕的讲解片。

复杂已有工程不适用这些固定模板入口时，沿用其原命令，记录同等事实，不为统一回执改写用户架构。仅凭项目标签、package.json 包名或 npm 源可达，不能证明引擎已经执行。浏览器回执中的 bundle/已加载模块与源码摘要提供执行线索，也不能代替实际画面检查。

## 按需验证

第一次运行某条路线，先使用该路线的短场景确认实际出帧；没有必要同时启动全部路线。Three.js 要看到真实几何、相机和遮挡，清屏颜色只说明 WebGL 上下文可用。基础渲染通过后，再检查实际任务的字体、材质、动作、音轨和参考效果。各阶段据实记录，未完成的阶段保持未验证。

新工程缺省final与高清画布。仅做环境探针时使用独立输出目录并加 `--profile preview`，生成640×360短例及明确预览标记。正式工程不可直接复用其低清帧；按[清晰度约定](code-video-output-quality.md)重渲。用户明确要求特殊低分辨率时，初始化可用 `--profile custom --profile-reason "用户指定的尺寸"`，再将实际配置改为要求的尺寸。
