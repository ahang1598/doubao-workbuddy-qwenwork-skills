# 可选美术示范

按本次主效果选择一个示范，只读对应主画面和实现，不同时加载三套、探测六路线或安装全部依赖。这里是可复用资源，不是固定片型，也不是 `init_backend.py` 的 capability 参数；不要传入 `--capability art-direction`。选择路线仍依据原入口，支持六路线，不含 Blender。

以下路径相对本目录：

| 需要观察的效果 | 主画面 | 按需实现 |
| --- | --- | --- |
| 纸层厚度、视差与主体占比 | `frames/paper-canyon.png`；矢量版 `frames/paper-canyon.svg` | `svg/effects.mjs`：`paperCanyonSvg(t)` 或 `drawPaperCanyon(...)` |
| 中文轮廓、金属箔填充与扫光 | `frames/foil-type.png`；矢量版 `frames/foil-type.svg` | `svg/effects.mjs`：`foilTypeSvg(t)` 或 `drawFoilType(...)` |
| 三维折页、环境反射与真实遮挡 | `frames/pleat.png` | 先读 `three/USAGE.md`；需要时取 `three/studio.mjs`、`three/example.js` |

Three 的浏览器入口为 `three/example.html`，局部导出逻辑为 `three/preview-export.js`。只在选中 Three 示例时使用；`studio.mjs` 提供可调相机、柔光、地面和环境反射，具体接口、依赖与透明材质限制见 `three/USAGE.md`。换对象时重新构图和调光，不照搬折叠灯尺寸。

SVG 示例使用本地 Noto Sans SC。可取 `../remotion-template/public/fonts/NotoSansSC-Regular.otf` 与同目录 `OFL.txt`，不需要加载或安装 Remotion。浏览器应等待字体就绪；Canvas 渲染器须先注册字体。`effects.mjs` 的 Canvas counterparts 可直接绘制文字和纸层阴影：`drawPaperCanyon` 注入 `Path2D`，`drawFoilType` 注入 `createCanvas`，细节按函数签名读取。

某些原生 SVG 解码器不支持 `<text>` 或 filter，即使文件成功解码也可能缺中文或阴影。优先用实际浏览器渲染 SVG，或使用已注册本地字体的 Canvas counterparts；两者都要查看输出。不要把缺字结果当成完成，也不要为了避开缺字擅自删除标题。

这些示范为 **4 秒视觉样片**，图片只是代表帧，不能充当用户要求的 30 秒成片，也不证明其配音或配乐已完成。讲解沿用原包固定豆包参考音色，展示自主选择 BGM；静音检查不改变最终声音要求。

制作30秒作品时，需要按题材安排新的动作阶段、近景/全景与结果停留；本示范的4秒循环只提供局部动效，不直接重复凑足时长。
