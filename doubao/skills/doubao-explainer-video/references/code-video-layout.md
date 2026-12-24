# 元素定位、文字容器与动态布局

新片包含多行文字牌、动态数值、跟随标签、组合对象，或用户反馈出框/错位/跑偏时读取。普通用户不需要给坐标或补长提示词。先确定对象之间的定位关系，再写动画；通用组件接收对象和关系参数，不写死某个题材的坐标、文字或画风，也不能只把当前截图中的一个数字挪到看似合适的位置。

## 统一坐标与锚点

- 同一镜头采用一套设计坐标，整体变换一次。所有元素跟随相同的缩放/偏移，不能单独缩放底板而仍用旧字号或旧文字坐标。
- 文字、底板、图标、引线属于同一组件。文字位置从父容器的实际矩形、内边距、字号和行高计算，父容器移动时每帧重新求位置；禁止两份互不关联的绝对x/y。
- `anchorBox` 返回与父框同一坐标系的矩形。使用全局父框时直接绘制返回值；若已进入 `translate(parent.x,parent.y)` 的局部组，父框改为从(0,0)开始，不能再叠加一次全局偏移。
- Canvas组件各自 `save()/restore()`，明确font、textAlign、textBaseline；不依赖上一个组件留下的绘制状态。记录边界时，把局部变换换算到统一检查坐标，不能混合逻辑像素、输出像素和世界坐标。
- 动态物体声明接触锚点，例如底面中心、脚底或连接端点；不要把物体左上角或模型原点直接当作接触点。路径、对象和对应标签从同一状态求值，转弯与换镜头后也保持这一关系。

## 文字按真实字形放入容器

字体必须就绪。同时计入字形上升部、下降部、多行总高、行距和内边距；不能只用 `fontSize × 行数` 猜实际字形，也不能把第一行中点当成整段中点。

初始化时，五条JS路线获得 `layout/layout.mjs` 和对应 `.d.mts`；Manim获得 `layout/geometry.py`，无需额外安装。Canvas标签优先使用随包 `drawCanvasLabel`；DOM/SVG或Manim原生布局达到同等约束也可。相同底板与文字必须从同一个容器派生：

```js
import {anchorBox, drawCanvasLabel, assertLayoutFrame} from '../layout/layout.mjs';
// import路径按当前文件位置调整；以下以输出像素为统一坐标。
const panel = anchorBox(sceneRect, {width: 340, height: 132});
const label = drawCanvasLabel(ctx, {
  rect: panel, text: '示例标题\n第二行说明',
  fontFamily: 'CodeVideo', fontSize: 36, padding: 16,
  background: '#263e51', color: '#ffffff',
});
const sample = {
  frame, viewport: {width, height},
  boxes: [{id: 'panel', ...panel}, {id: 'label', ...label.bounds}],
  containments: [{child: 'label', parent: 'panel', padding: 16}],
  anchors: [{child: 'label', parent: 'panel', anchor: 'center'}],
};
assertLayoutFrame(sample);
```

`layoutText` 可只计算排版，供SVG或自定义绘制使用；`lineHeight` 是字号倍数，默认1.25。英文优先整词换行，超宽词才按完整字符簇拆分，中文可自然换行。默认不缩字，超出容器会报 `LAYOUT_TEXT_OVERFLOW`。先增大容器、换行或精简文案；确需缩字时显式指定仍可读的 `minFontSize`。不靠裁切、透明度或无限缩小隐藏溢出。

可变文案优先先测量、后生成容器：在可用宽高内调用`layoutText`，取实际文本总高加上下内边距作为容器高度，再用`anchorBox`定位。长内容超过可用区域时重新分组或分镜，不把示例中的固定宽高套给所有场景。

原文、字幕与必读标签同时核对实际绘制内容。`assertTextContent(expected, rendered)` 比较阅读顺序中的字符串列表，诊断框可记录 `expectedText/renderedText`；Python模块提供同等检查。竖排Canvas用 `drawCanvasVerticalText`，按实际字形计算容量，默认右到左列，或显式指定 `columnOrder:'left-to-right'`。返回的每列glyphs就是绘制列表，不能另行截断末字。其他原生文字组件按同样约束接入。详见[字幕与文字检查](code-video-captions.md)。

已有工程保留自己的入口和坐标体系，只复制本次需要的布局模块到合适位置并接入关键对象，或使用等价的原生布局；不为这个工具强制迁移框架。

## 各路线接入

| 路线 | 正确绑定与边界来源 |
|---|---|
| SVG / Canvas | SVG用同一个`g`或父容器；Canvas底板与文字共用矩形，边界来自实际字体测量及变换后的坐标。 |
| Remotion | 标签与底板同一个React组件；优先Flex/Grid及统一padding。绝对定位时相对父级，不分别相对屏幕；字体加载后取实际DOM边界。 |
| p5 | 使用同一push/pop局部组，文字绘制可通过drawingContext调用随包组件；textAlign和基线不能泄漏到其他对象。 |
| Three | 明确固定HUD或世界标签。世界标签随对象位置每帧投影，再按实际viewport转换到屏幕；不要把世界坐标直接作为像素。需要避让的文字按投影后的边界检查。 |
| Manim | 文字与底板组成VGroup，通过move_to/next_to/arrange或共同父组定位；容器取实际文字组合尺寸。导出检查数据前统一换成屏幕像素，不能混合Manim中心原点与左上角坐标。 |
| 原生Canvas / PyAV | 用drawCanvasLabel测量和绘制同一组件，明确save/restore；先通过边界检查再写PNG。编码器不会修复元素位置。 |

### Three.js 现成接入

三维部件标注、嵌套父组变换与相机移动见[三维锚点与清晰标注](code-video-three-layout.md)。工程自带 `src/three-layout.mjs`，提供 `projectAnchor`、`createScreenLabels` 和 `fitCameraToObject`。先更新本帧对象和相机，再更新标签；引线和文字使用同一个投影结果。诊断会区分相机后方、裁剪、对象隐藏与标签越界，默认不会把错误位置强行夹到画面边缘。

## 检查整段运动

为关键标签、底板、标题/字幕安全区及必须分离的对象声明边界。JS `assertLayoutFrame` 或Python `assert_layout_frame` 应在实际renderFrame/drawFrame求出位置后调用；失败会抛异常。`containments`检查子元素在父框内；`anchors:[{child,parent,anchor,offsetX,offsetY}]`检查相对锚点，因此仍在框内但位置已偏移也能被发现；`separations:[{a,b}]`只检查指定不能重叠的对象，避免误报正常的文字叠在底板上。只声明实际需要的关系，不给所有文字强加同一种对齐方式。

进出场确需越过画布时，给该元素设置 `allowOutside:true` 与具体 `reason`；这只豁免视口检查，不豁免文字与所属底板的包含关系。隐藏元素可用实际可见状态 `visible:false`，不能用该字段掩盖仍在画面上的错误。

采样覆盖首尾、位移/缩放最大值、最长文案、换数字时刻和转场边界，不能只看第0帧。检查数据来自实际渲染测量或完全相同的坐标函数，不手填理想位置。

可以导出 `out/layout-frames.json`，格式为 `{"frames":[sample,...]}`，再运行：

```sh
python3 "$CODE_VIDEO_SKILL/scripts/check_layout.py" PROJECT/out/layout-frames.json
```

`run_backend.py` 自动核对本次新生成的该文件；浏览器路线也可在场景`diagnostics()`返回采样数组`layoutFrames`，随真实后端回执核对。存在报告但内容错误、为空或仍是旧报告时，执行不能报布局通过。旧工程未提供报告会记录`not-reported`，不得宣称布局已程序验收。

程序检查仅覆盖已声明对象与已提供时刻，报告标为 `declared-only`，不自动识别全部像素或证明审美达标。随后仍需实际看代表帧和关键动作，检查引线指向、透视、遮挡、阅读次序等几何矩形检查无法代替的问题。
