<!-- studio:source {"id": "source-implementation-模板-动效库-index", "title": "index"} -->
# 动效组件

一个目录、一个 catalog、一个适配器与导出入口。`preferred:true` / `优先适配` 标签用于筛选接入起点，按具体内容匹配，其他组件同样可用。Remotion 每镜按直接复用 → 基于源码改造或组合 → 最后原创选型。示例题材与外观不限制机制迁移；一片及单镜可采用多个，按对象、图层与局部窗口组合。只有直接复用和参考改造仍有具体局限时才原创，依据仅记内部 customConstructions.reason，不向用户展示。

```bash
# 同一视频首次选型读取一次，后续共享
python3 scripts/studio.py motion list --overview
python3 scripts/studio.py motion list --compact
python3 scripts/studio.py motion list --preferred
python3 scripts/studio.py motion show panel-to-canvas
python3 scripts/studio.py motion export --out PROJECT/src/motions --keys panel-to-canvas --public-out PROJECT/public
python3 scripts/studio.py motion timing panel-to-canvas --pace compact --fps 30
```

新工程使用 `MotionShot` / `MotionProductionShot`。所有项默认 `pace:"source"` 保留源时序，默认 variant 采用原实现；可显式选 compact/standard/explain 或提供 anchors。没有独立阶段预设的组件保留源时序，按实际内容调整阶段，不自动压缩。

`basic-3d-scene`、`graze-face-tour` 默认保持原例实现；需要清晰接入时显式设 `variant:"preferred"`，不同像素的截图保留不同资源名。`freeze-annotate` 按 variant 选择对应截图。原有两种光学效果和素材均保留。

`selected`、`curated` 命令及 SelectedShot/CuratedShot 导出名仅保留兼容，读取同一个库，不再维护两套资源。SelectedShot 保留源时序和清晰接入；CuratedShot 保留原例与 compact 时序。`inputs` / `adapt` 只修改已登记的字面量输入；空间组件默认读取原例入口；查看清晰版本用 `--variant preferred`，其自动输入仍按登记情况提供，其他版本或未登记的输入按 show 提示直接改工程源码。

制作时按对应动作策略实现主体、阶段、接触与接续，之后直接渲染交付。

新建工程的 `--motions` 只导出选中候选和原有依赖，保留当前分镜，不自动播放完整演示，也不按原例时长之和拒绝多选。实际使用时在本片renderer调用原组件或内容适配函数，安排真实对象、局部窗口和接手状态；示例文案、素材与设计不自动成为本片内容。

`catalog.selection` 返回动作机制族、源码实际引用的 LOOKS 与共享美术文件、以及 restylePaths。它用于相关候选的去重和改编定位；不是新增美术方案。`--style` 写入的主题不会自动替换这些源码中的固定颜色、字体和材质。

模型看概览优先：同一视频首次选型只读一次 `motion list --overview`，已有本片概览时直接沿用。结合各段主体表达和真实素材从完整概览选单项或组合，新增镜头与返工不重复读取全库。采用 ID、用途与改造点保留在原分镜或工程记录；只对拟用项或关键疑点读说明、接口与必要源码，满足条件即停止。直接复用 → 基于源码改造或组合 → 最后原创；改造只作用于本片工程副本，原动效源码、素材与默认效果保留。已知 ID 直接 `motion show ID`；规则查找仅为可选快捷工具，已读概览时用 `find '具体查找内容' --limit 3 --overview-read`，不重复附全表，候选排名不限制选择范围。完整流程见[概览优先选型](../../references/代码驱动画面运动.md#概览优先选型)。

## 目录

| ID | 优先适配 | 源时长 | 采用策略 |
|---|---|---:|---|
| [assemble-then-type-flyin](source/demos/effects/assemble-then-type-flyin/AssembleThenTypeFlyin.tsx) | 是 | 5.60s | [说明](动效策略.md#assemble-then-type-flyin--优先适配) |
| [autolayout-gap-dial](source/demos/interaction/autolayout-gap-dial/AutolayoutGapDial.tsx) | 是 | 5.00s | [说明](动效策略.md#autolayout-gap-dial--优先适配) |
| [basic-3d-scene](source/demos/camera/basic-3d-scene/Basic3DScene.tsx) | 是 | 7.50s | [说明](动效策略.md#basic-3d-scene--优先适配) |
| [beat-step-list-theme-cycle](source/demos/rhythm/beat-step-list-theme-cycle/BeatStepListThemeCycle.tsx) | 是 | 4.67s | [说明](动效策略.md#beat-step-list-theme-cycle--优先适配) |
| [panel-to-canvas](source/demos/interaction/canvas-materialize-moves/PanelToCanvasMaterialize.tsx) | 是 | 5.00s | [说明](动效策略.md#panel-to-canvas--优先适配) |
| [card-flip-reveal](source/demos/transition/card-flip-reveal/CardFlipReveal.tsx) | 是 | 5.00s | [说明](动效策略.md#card-flip-reveal--优先适配) |
| [circle-match-iris](source/demos/transition/circle-match-iris/CircleMatchIris.tsx) | 是 | 5.50s | [说明](动效策略.md#circle-match-iris--优先适配) |
| [cast-ensemble](source/demos/interaction/collab-cursor-moves/CursorCastEnsemble.tsx) | 是 | 5.20s | [说明](动效策略.md#cast-ensemble--优先适配) |
| [doc-park-left-pill-deal](source/demos/ui-entrance/doc-park-left-pill-deal/DocParkLeftPillDeal.tsx) | 是 | 5.80s | [说明](动效策略.md#doc-park-left-pill-deal--优先适配) |
| [graze-face-tour](source/demos/camera/graze-face-tour/GrazeFaceTour.tsx) | 是 | 5.00s | [说明](动效策略.md#graze-face-tour--优先适配) |
| [attention-bounce](source/demos/effects/icon-performance-moves/AttentionBounce.tsx) | 是 | 5.20s | [说明](动效策略.md#attention-bounce--优先适配) |
| [list-stack-press](source/demos/ui-entrance/list-stack-press/ListStackPress.tsx) | 是 | 2.93s | [说明](动效策略.md#list-stack-press--优先适配) |
| [page-waterfall-wall](source/demos/ui-entrance/page-waterfall-wall/PageWaterfallWall.tsx) | 是 | 5.00s | [说明](动效策略.md#page-waterfall-wall--优先适配) |
| [product-card-progressive-assemble](source/demos/ui-entrance/product-card-progressive-assemble/ProductCardProgressiveAssemble.tsx) | 是 | 5.73s | [说明](动效策略.md#product-card-progressive-assemble--优先适配) |
| [scanline-annotate-focus](source/demos/effects/scanline-annotate-focus/ScanlineAnnotateFocus.tsx) | 是 | 5.00s | [说明](动效策略.md#scanline-annotate-focus--优先适配) |
| [freeze-annotate](source/demos/rhythm/speed-ramp-freeze/FreezeAnnotateReal.tsx) | 是 | 5.27s | [说明](动效策略.md#freeze-annotate--优先适配) |
| [spotlight-hero-card](source/demos/opening/spotlight-hero-card/SpotlightHeroCard.tsx) | 是 | 5.73s | [说明](动效策略.md#spotlight-hero-card--优先适配) |
| [theme-sweep-toggle](source/demos/interaction/theme-switch-moves/ThemeSweepToggle.tsx) | 是 | 4.67s | [说明](动效策略.md#theme-sweep-toggle--优先适配) |
| [letterform-zoom](source/demos/transition/transition-travel/LetterformZoom.tsx) | 是 | 5.00s | [说明](动效策略.md#letterform-zoom--优先适配) |
| [letter-drop-physics](source/demos/typography/type-entrance-moves/LetterDropPhysics.tsx) | 是 | 5.00s | [说明](动效策略.md#letter-drop-physics--优先适配) |
| [blinds-slice](source/demos/transition/wipe-transitions/BlindsSlice.tsx) | 是 | 4.40s | [说明](动效策略.md#blinds-slice--优先适配) |
| [word-relay-filmstrip](source/demos/typography/word-relay-filmstrip/WordRelayFilmstrip.tsx) | 是 | 6.00s | [说明](动效策略.md#word-relay-filmstrip--优先适配) |
| [brand-ink-open](source/demos/typography/brand-ink-open/BrandInkOpen.tsx) |  | 3.47s | [说明](动效策略.md#brand-ink-open) |
| [crane-rise-reveal](source/demos/opening/crane-rise-reveal/CraneRiseReveal.tsx) |  | 5.50s | [说明](动效策略.md#crane-rise-reveal) |
| [letterspace-materialize](source/demos/opening/letterspace-materialize/LetterspaceMaterialize.tsx) |  | 3.50s | [说明](动效策略.md#letterspace-materialize) |
| [text-as-mask](source/demos/opening/text-as-mask/TextAsMask.tsx) |  | 5.50s | [说明](动效策略.md#text-as-mask) |
| [brace-expand](source/demos/typography/brace-expand/BraceExpand.tsx) |  | 4.00s | [说明](动效策略.md#brace-expand) |
| [lead-word-zoom-assemble](source/demos/typography/lead-word-zoom-assemble/LeadWordZoomAssemble.tsx) |  | 2.80s | [说明](动效策略.md#lead-word-zoom-assemble) |
| [marker-underline-title](source/demos/typography/marker-underline-title/MarkerUnderlineTitle.tsx) |  | 2.50s | [说明](动效策略.md#marker-underline-title) |
| [paper-title-card](source/demos/typography/paper-title-card/PaperTitleCard.tsx) |  | 1.83s | [说明](动效策略.md#paper-title-card) |
| [pill-chip-slot-cycle-handled](source/demos/typography/pill-chip-slot-cycle-handled/PillChipSlotCycleHandled.tsx) |  | 5.00s | [说明](动效策略.md#pill-chip-slot-cycle-handled) |
| [title-demote-to-label](source/demos/typography/title-demote-to-label/TitleDemoteToLabel.tsx) |  | 8.20s | [说明](动效策略.md#title-demote-to-label) |
| [text-on-path](source/demos/typography/type-assembly-moves/TextOnPath.tsx) |  | 5.33s | [说明](动效策略.md#text-on-path) |
| [word-relay-geometry](source/demos/typography/word-relay-geometry/WordRelayGeometry.tsx) |  | 6.00s | [说明](动效策略.md#word-relay-geometry) |
| [contact-shadow-lift](source/demos/ui-entrance/element-body-moves/ContactShadowLift.tsx) |  | 5.00s | [说明](动效策略.md#contact-shadow-lift) |
| [card-stack](source/demos/ui-entrance/card-stack/CardStack.tsx) |  | 5.00s | [说明](动效策略.md#card-stack) |
| [radial-wave](source/demos/ui-entrance/radial-wave/RadialWave.tsx) |  | 3.80s | [说明](动效策略.md#radial-wave) |
| [row-embed](source/demos/ui-entrance/row-embed/RowEmbed.tsx) |  | 2.27s | [说明](动效策略.md#row-embed) |
| [wireframe-draw-on](source/demos/ui-entrance/wall-reveal-moves/WireframeDrawOn.tsx) |  | 5.00s | [说明](动效策略.md#wireframe-draw-on) |
| [diagram-cascade](source/demos/interaction/canvas-materialize-moves/DiagramCascadeBuild.tsx) |  | 6.00s | [说明](动效策略.md#diagram-cascade) |
| [type-and-filter](source/demos/interaction/type-and-filter/TypeAndFilter.tsx) |  | 2.43s | [说明](动效策略.md#type-and-filter) |
| [picker-carousel-feature-cycle](source/demos/interaction/picker-carousel-feature-cycle/PickerCarouselFeatureCycle.tsx) |  | 3.60s | [说明](动效策略.md#picker-carousel-feature-cycle) |
| [hashtag-to-pill-materialize](source/demos/interaction/hashtag-to-pill-materialize/HashtagToPillMaterialize.tsx) |  | 4.00s | [说明](动效策略.md#hashtag-to-pill-materialize) |
| [before-after-slider-scrub](source/demos/data/before-after-slider-scrub/BeforeAfterSliderScrub.tsx) |  | 5.00s | [说明](动效策略.md#before-after-slider-scrub) |
| [unit-dot-swarm-regroup](source/demos/data/chart-live-moves/UnitDotSwarmRegroupV2.tsx) |  | 6.40s | [说明](动效策略.md#unit-dot-swarm-regroup) |
| [axis-rescale-shock](source/demos/data/chart-live-moves/AxisRescaleShockV2.tsx) |  | 5.60s | [说明](动效策略.md#axis-rescale-shock) |
| [timeline-travel](source/demos/data/timeline-travel/TimelineTravel.tsx) |  | 5.33s | [说明](动效策略.md#timeline-travel) |
| [multiplane](source/demos/camera/depth-layer-moves/MultiplaneReal.tsx) |  | 5.50s | [说明](动效策略.md#multiplane) |
| [exploded-view](source/demos/camera/space-camera-moves/ExplodedView.tsx) |  | 5.67s | [说明](动效策略.md#exploded-view) |
| [bullet-time-freeze-orbit](source/demos/camera/tension-camera-moves/BulletTimeFreezeOrbit.tsx) |  | 5.67s | [说明](动效策略.md#bullet-time-freeze-orbit) |
| [overhead-tabletop-drop](source/demos/camera/overhead-camera-moves/OverheadTabletopDrop.tsx) |  | 4.67s | [说明](动效策略.md#overhead-tabletop-drop) |
| [line-carry-transition](source/demos/transition/line-carry-transition/LineCarryTransition.tsx) |  | 6.33s | [说明](动效策略.md#line-carry-transition) |
| [mosaic-reframe](source/demos/transition/mosaic-reframe/MosaicReframe.tsx) |  | 7.13s | [说明](动效策略.md#mosaic-reframe) |
| [ink-bleed-reveal](source/demos/transition/print-texture-transitions/InkBleedReveal.tsx) |  | 4.33s | [说明](动效策略.md#ink-bleed-reveal) |
| [mask-wipe](source/demos/transition/shot-transitions/PortalWipeV2.tsx) |  | 4.67s | [说明](动效策略.md#mask-wipe) |
| [comic-panel-split](source/demos/rhythm/panel-grid-moves/ComicPanelSplit.tsx) |  | 5.20s | [说明](动效策略.md#comic-panel-split) |
| [jump-cut-punch-in](source/demos/rhythm/rhythm-interrupt-moves/JumpCutPunchIn.tsx) |  | 4.50s | [说明](动效策略.md#jump-cut-punch-in) |
| [sakuga-timing-shift](source/demos/rhythm/sakuga-timing-shift/SakugaTimingShift.tsx) |  | 5.00s | [说明](动效策略.md#sakuga-timing-shift) |
| [impact-burst-kit](source/demos/effects/slam-entrance-moves/ImpactBurstKit.tsx) |  | 4.67s | [说明](动效策略.md#impact-burst-kit) |
| [outro-group-photo-launch](source/demos/outro/outro-group-photo-launch/OutroGroupPhotoLaunch.tsx) |  | 4.83s | [说明](动效策略.md#outro-group-photo-launch) |

## 优先适配接入与光学参数

## 接入当前工程

从 skill 根目录运行，导出目录必须尚不存在；已有工程副本保留，后续直接在副本修改：

```bash
python3 scripts/studio.py motion show transition-travel
python3 scripts/studio.py motion export --out PROJECT/src/selected --keys letterform-zoom --public-out PROJECT/public
```


`--keys` 导出所选组件的完整源码依赖，包含优先版和原版；不指定 ID 或使用 `--full-library` 可保留全部动效源码与运行配置。动态纹理完整保留；指定 `--public-out` 时仅复制到工程 public，不在导出目录再存一份。同名不同内容的资源会报错，避免覆盖工程素材。工程使用 React 19 和 Remotion 4.0.534；动效库不再附锁文件；导出项目使用各starter的锁文件，新增依赖由创建器锁定。

在 `src/shots.tsx` 的镜头渲染器中接入真实组件：

```tsx
import {SelectedShot} from './selected/adapter';
export const titleToPage = ({localFrame}: {localFrame:number}) =>
  <SelectedShot template="letterform-zoom" instanceId="title-0" frame={localFrame}/>;
```

当前 Remotion starter 使用 `registry` 导出，可直接这样注册：

```tsx
import {SelectedProductionShot} from './selected/adapter';
export const registry = {main: SelectedProductionShot};
```

在 `production.shots` 对应镜头的 `motion` 绑定 `template:"letterform-zoom"`、真实 `startFrame/endFrame`、`purpose`、`handoff` 和实现文件。也可以直接把 `SelectedProductionShot` 作为渲染器，它读取该镜的 `motion`。绑定 ID 使用表中实现 ID；`show/export` 同时接受用户分组名。

`SelectedShot` 以源 30fps、1920×1080 的时钟执行，默认保留原版时序供对照，适配画幅时保持比例。实际出片先看该项阶段，再缩短空等、减少重复或调整阶段，不能把素材时长当作必须播放的长度。可传 `anchors:[{at:输出帧,source:源帧},…]`；源帧单调不降，输出帧严格递增。连续两个参考点源帧相同即明确阅读阶段停留；不要把整段统一拉伸来凑时长。窗口结束默认隐藏，父镜头须继续结果或接下一镜；需要结束状态保持时显式设 `endBehavior="hold"`。

这些组件以实际源码为基础，**并非全部已改为内容 props**。先改项目副本中的文本/数据表、目标框与阶段常量；公共字体和色板主要在 `source/demos/_fixtures/Polish.tsx`、`Look.tsx`，品牌在 `Brand.tsx`。截图型例子替换 `public/textures/live/` 素材后同步更新 `live-layout.json` 与裁切坐标。库提供布局与时钟适配，不承诺自动修复任意长文案或任意画幅。

## 清晰度参数与原版对照

`SelectedShot` / `SelectedProductionShot` 对 `basic-3d-scene` 和 `graze-face-tour` 默认采用清晰接入：关闭可选景深、装饰光、暗角与颗粒，前者同时关闭时间重采样运动模糊。相机路径、透视、卡片/界面结构、元素落位与接触影保留。这是显式选择清晰版本时的起点，不代替内容、配色、投影尺度和美术适配，也不承诺关闭后任何尺寸的文字都可读。

| `optics` 字段 | 类型与作用 | 支持项 | 裸组件的原例默认值 |
|---|---|---|---|
| `depthBlur` | 非负有限数；1920×1080 源舞台中的 CSS px 模糊半径上限 | 两项 | basic 为 7；graze 为 15 |
| `motionBlur` | 布尔；飞行时是否做时间重采样 | 仅 basic | `true` |
| `decorativeLight` | 0–1；basic 舞台光洗强度比例，graze 霓虹边与背景光框比例 | 两项 | 1 |
| `vignette` | 0–1；暗角强度 | 两项 | basic 为 0.55；graze 为 0.62 |
| `grain` | 0–1；颗粒透明度 | 两项 | basic 为 0.09；graze 为 0.06 |

在 `SelectedShot` 或 `variant:"preferred"` 中不传 `optics` 即采用清晰接入；只启用确有用途的字段，未提供字段保留清晰默认值。例：

```tsx
<SelectedShot template="graze-face-tour" instanceId="surface-tour"
  frame={localFrame} optics={{decorativeLight: 0.15}} />
```

使用 `SelectedProductionShot` 时在对应 `shot.motion` / `shot.motions` 实例里写 `optics`，适配器会传递这些字段。仅这两项支持该对象；未知字段、其他组件传入 `optics`、graze 传入 `motionBlur` 或值无效都会报错，避免配置被静默忽略。字段须在实际加载的新版适配器和源码中同时存在；旧工程须对照合并 `adapter.tsx`、`runtime.ts` 与两项组件源码。

裸组件保留原版外观。需要同帧对照可在 `SelectedShot` 显式传表中原例值；`endBehavior` 和阶段 `anchors` 独立控制，不因光学开关改变。表面软影、卡片高光与其他固定造型不在这些开关内，仍需按本片检查。`variant:"reference"` 的原例不提供这个接口；需调光学参数时显式选 `variant:"preferred"`。

## 改编时直接落实

- 换成本片真实主体、截图、文案和数据，替换演示品牌、价格、百分比及人物。
- 字体取得后按真实字宽排版；字形穿越使用目标笔画，胶囊按词宽计算，坠落文字使用同一基线。
- 保留因果顺序和最后一个对象的完成态；动作数量由内容决定。
- 原组件的 A/B 场景换成本片两场，共用主体坐标、颜色与状态；已有转场不再叠同职责过渡。

源码哈希与 localAdaptations 仅记录来源及本地改动。已保留 Apache-2.0 许可证及来源说明，随源码副本交付。

## 实例与交付范围

正式导出按主入口执行：在全库按真实行动与机制相关性选择，直接复用、源码改造或组合优先于原创；“优先适配”仅作同分接入参考。实际使用由镜头代码实现；不计采用配额、不生成入镜证明或采用报告。转场引用的前镜使用真实绘制与连续状态。

`SelectedProductionShot` 支持 `shot.motion` 或 `shot.motions`，自动传入 `m.id`，未写时按 `${shot.id}-${索引}` 生成，供实际实例绑定使用。直接调用 `SelectedShot` 时显式传 `instanceId`，与绑定 ID 相同。衍生代码将 `data-curated-template` 和 `data-curated-instance` 放在实际动作节点；多个实例不能共用一个标记。

## 内容改编与节奏策略

## 采用规则与入口

制作新片、重做整片或新增镜头时，按对象关系和动作机制在全库选择。先直接复用；整段不适合时先提取、改造或组合相关源码；仍有具体局限时才实现原创部分。不按片长规定采用配额，阅读停留按实际内容保留。不同题材、演示文本、配色或背景不是跳过参考改造的依据。

- **动作由内容决定。** 不按固定秒数分配动效，不把全片等分为模板段，也不要求选用窗口覆盖全片。一个实例可只承担短暂的主体动作、字组编排、相机观察或交接；动作时长由本片内容、作用与可辨结果决定。
- **选用动作之外的时间继续按内容编排。** 用过程展开、局部观察、对照、角色反应、文字编舞或镜头调度接续；这些过程同样先直接复用，再参考改造或组合，最后才补原创。前后共用对象、方向、节奏与风格，必要阅读时间服务当前信息。不能把选中的少数动作拉慢、长停等待，或只添无关循环填满空档；也不能只靠全片倍速或删短来替代缺失的展开。
- 同一模板可在不同内容/时段适配后再次采用；同一动作内的多个字符、卡片、叶片、阴影与声音只计一次。只浏览候选、填名称或叠不相关装饰不算采用。
- **直接用**：内容容量、事实、造型、时间与镜头连接均适配；**修改**：调整真实输入、排版、阶段、材料或轨道；**衍生**：保留可辨认的构造关系，发展适合本片的新动作。三种都有效，不规定改动比例。
- 只做局部修改时，沿用现有整片有效实例，同步更新受变更影响的绑定、内容和接缝，不为凑数重做未受影响段；讨论、诊断和不产生成片的任务不虚构模板采用。
- 外部库用于补足本地统一库的能力或素材缺口；扩展检索见[在线模板](../../references/在线模板检索与下载.md#查找与判断)。本地选型与实际采用要求统一按主入口执行，不额外要求补用其他项。用户明确要求原片原样保留或禁止某种动作时，以该要求优先并说明具体约束，不能暗塞装饰。

通过 `studio.py find/show` 取得风格、动效、阶段时长、输入与接入命令；先按观看任务和主体动作筛选，再按需读取采用项的策略与源码。

### 原版效果与本片要求的边界

`source/` 保留上游原文与演示实现，内含某些“浅景深才有空间感”、固定暗场、模糊强度和最短帧数等原例经验，它们不作为本片通则。空间优先由透视、遮挡、尺度、受光与接触成立；镜头光学以[清晰度策略](../../references/后期与交付.md#清晰度与光学效果)为准。原版无参组件仍保其示例滤镜，`MotionShot` 的 reference 原例不接收 `optics`，显式选择 preferred 版本时对两项空间动效提供光学参数；需要去除时改工程副本内真正绘制的源码，按真实文案占位、动作边界和共用交接事件直接实现。

`MotionShot` 默认保留原例外观；`basic-3d-scene`、`graze-face-tour` 的清晰接入须显式设 `variant:"preferred"`。原始哈希用于核对来源，不等于本片已完成美术、内容与动作适配。主体表演、材质、空间与有效变化按本片需要直接实现；不借优化或“极简”减少必要动作。

## 从观看任务选，而非从效果名字选

先写本段要建立、改变和让观众看清的对象关系，用本页索引或查询找到适配候选；选定后将策略与实际源码按需读取，不设候选数量。不能判断能力时只补相关候选。按这个范围选够实例即可，不要求每片重读 50 个源码、逐个播放样例或重查上游全库。类型是入口，机制可跨题材迁移：UI 卡可变成纸页、人物关系或零件；点阵可变成样本、人群或资源；窗口可变成门、器物或画面局部。涉及真实身份、操作或数据时保留对应事实与关系。

| 观看任务 | 优先候选 | 典型跨场景适配 |
|---|---|---|
| 识别主题、问题或章节 | 01–04、05–12 | 主张、人物台词、课程问题、音乐词义 |
| 让对象形成、聚合、嵌入 | 13–19 | 页面、图解、道具、角色群体、样本 |
| 看清输入导致什么 | 20–25 | 参数、选择、分类、任务与条件 |
| 比较、数量、时序 | 26–29 | 真实数据、示意单位、作品版本、历史记录 |
| 改观察尺度或空间 | 30–35 | 角色、插画、机制、产品、场所 |
| 一段结果接到下一段 | 36–43 | 翻面、圆心匹配、反复出现的主题线、重排、墨渗、门户、字形、叶片 |
| 中间状态解释或节奏强调 | 44–49 | 机制定格、同主体分格、局部逼近、曝光、接触、角色表演 |
| 角色行动、故事与情绪 | 12、13、33、44–49 | 行动中间状态、接触后果、视线提醒、反应与多视点；换成实际角色层与道具 |
| 音乐、歌词与抽象反复出现的主题 | 03、05–12、16、27、38、47–50 | 字义演绎、节律变奏、群体重组、反复出现的主题回收；按实际声轨安排局部动作 |
| 摄影、风景与空间游历 | 02、04、26、30–35、37、40–42 | 主体揭示、照片层次、局部观察与空间交接；改路径与裁切而非只换图 |
| 回收此前成果 | 50 | 角色、物件、样本或前文结果重新形成整体 |

## 改成本片内容并连接镜头

1. **内容与形态**：先绑定真实文案、对象、数据和图像，测中文字框、对象数和目标观看尺寸。源里的品牌、示例统计、暗底、UI 外壳不是通用美术；普通讲解、人物、纸艺或风景按自己的主体重构载体。
2. **时间**：分别保存本片动作窗、必要阅读时间、前后交接窗与源动作时间。默认基准 30fps；换 fps 用真实秒重算。保持已调好的加减速、错峰和落定关系；可缩减重复次数、拆分多态、延长允许停住供阅读的阶段或改局部阶段，不把 5 秒 demo 机械拉到 8 秒。最后一项完成后必须仍有相应观看窗口。
3. **风格与色彩**：沿本片主方案统一字体角色、轮廓、材料、线宽、颜色职责和阴影。保机制、换表现：霓虹框可变为纸边或干净线形，UI 卡可变为场内物件。保住主角和事实信息的对比；原卡的固定色数、全片次数与暗场只描述原示例。
4. **交接**：前段给出跨镜继续出现的对象 ID、位置/尺度、动作阶段和控制方，后段从这个状态开始；共享层不同时画两份主体。旧镜与新镜用互补遮罩保证覆盖，末叶/末字未完成不能卸载。普通换段可用匹配切、直接切、局部替换或对象接力，普通换段删除原示例的闪白、空黑场、扫光和曝光脉冲，保持内容与曝光连续；用户明确要求的特殊段落再按其要求设计。
5. **创新**：选定母配方后可更换对象、改阶段、组合另一机制或发展新动作；在采用记录指明保留的因果/几何关系与改写点。不能只有名字借用，实际画面仍是另一个无关入场。
6. **直接落实**：用本片真实字组与素材重排造型、运动范围和阅读阶段，动作结束后由父镜头保留结果或接下一镜。时间计算从绝对帧求值，随机固定 seed，历史效果使用可恢复缓存；随后沿同一工程完成约定范围。

组合与源码改编方法见[动效接入与改编](../../references/代码驱动画面运动.md#动效接入与改编)。多个完整原例的背景不会由适配器自动移除；在工程副本提取局部动作后统一对象状态、坐标、背景和层序，保留模板/实例来源绑定。内容替换、路径、遮罩、基线与阶段调整针对本片实际内容进行，原库默认外观保持不变。

## 工程接入与内容改编

```bash
python3 scripts/studio.py motion list --query 分组
python3 scripts/studio.py motion show autolayout-gap-dial
python3 scripts/studio.py motion export --out PROJECT/src/curated --keys title-demote-to-label,autolayout-gap-dial,mosaic-reframe
```

`export --keys` 提供采用项及其完整依赖闭包，不删动态资产；不指定 ID 默认导出全部组件。`--full-library` 保留完整库文件。已有目标目录会拒绝覆盖，保留项目已改内容。未指定 `--public-out` 时，将导出目录的 `public/` 合并到工程 `public/`，保持 `textures/live/...` 路径。已登记字面量输入的组件使用对应映射和统一适配器。`show` 已返回文案、字体、资源输入与时序；需要颜色或数字输入时可同次加 `--all-inputs`，也可单独用 `inputs 模板键` 筛选，再用 `adapt` 修改项目副本；布局/阶段时间通过适配器调整。复杂对象结构与新构造仍修改源码。上游来源保留，路径和素材解析已作本地调整，当前源码哈希见 catalog。

组件的源舞台为 1920×1080、30fps，内容画幅改变时重构布局。依赖见 [package.json](package.json)，`@remotion/motion-blur` 与工程 Remotion 使用同一版本；其他引擎可提取机制并改写，仍保来源与实际入口。

普通视频制作直接在工程副本中接入采用项；实际编译随运行或导出完成，不先编译整个库，也不为采用模板额外制作验证视频。

### 内容、布局与时间接入

```bash
python3 scripts/studio.py motion inputs diagram-cascade
python3 scripts/studio.py motion adapt --out PROJECT/src/curated --values PROJECT/content-config.json
```

`inputs` 默认仅返回 30 个文案字段，用 `--query PROMPT` 定位、`--kind color/font/asset/number/all` 选择类型、`--offset` 翻页。无需通读整个输入映射文件。

`content-config.json` 格式为 `{"artKit":"paper-popup","values":{"inputs 返回的字段 id":"本片实际文案"}}`。使用 `inputs` 的精确 id，避免只改一个不被读取的同名字段。artKit 只映射共享 LOOKS 配色；字体用已核验 CDN family 绑定精确 font 字段，后续改文案或 artKit 会保留明确字体，显式传新字体才替换。独立色值按 fields 覆盖。文案等非字体输入每次传完整配置，以原源码重建；检测到人工编辑会停止，保留人工代码。输入容量、实际测排和素材路径按当前工程真实内容处理。

```tsx
import {CuratedProductionShot} from './curated/adapter';
export const registry={main:CuratedProductionShot};
```

镜头实际绑定示例（仅展示一个镜头，整片按主动作分配实例）：

```json
{
  "id":"model","startFrame":0,"endFrame":180,
  "renderer":"main","status":"implemented","purpose":"由输入生长出层级关系",
  "objectIds":["model"],"handoff":{"description":"保留完整结构接到解释镜头"},
  "motions":[{
    "id":"grow-model","template":"diagram-cascade","mode":"modify",
    "startFrame":0,"endFrame":180,
    "layout":{"fit":"contain","scale":1,"x":0,"y":0},
    "pace":"source","variant":"reference","endBehavior":"hold"
  }]
}
```

MotionShot 对所有项默认保留源时序和原实现；显式选择 compact/standard/explain 时使用逐项阶段方案。旧 CuratedShot 仍保持 compact 兼容默认值。standard 用于对照素材的时间顺序，explain 给结果增加观察时间。用 `studio.py motion timing 模板键 --pace compact --fps 30` 取得当前项的阶段参考点。自定义 anchors 优先于 pace。默认到动作窗口结束后隐藏；需要明确阅读阶段才用 endBehavior:"hold" 并限定窗口，父镜头接续结果或下一段内容。anchors 分别控制进入、主变化、落定、阅读阶段、退出，避免用一个速度比例拉伸所有阶段。适配器隔离素材时钟为原生 30fps、1920×1080 和素材时长，输出 fps 只换算阶段参考点。该隔离使用随库锁定的 Remotion 4.0.534 上下文接口；升级依赖时重跑短输出/长源动效回归检查。适配器只适配外层画幅；竖屏/密集文本需要重新排版。

`CuratedProductionShot` 读取 `motion` 或 `motions`，在各实例的本镜局部帧窗口内绘制；短窗口之外由父镜头继续画其他内容。需要自定义层序、共享对象或复杂的跨镜对象连接时用 `CuratedShot` 自行组合，并保留对应采用绑定。

### 镜头内直接绑定

将当前镜头真正使用的组件绑定到 `production.shots[].motion` 或 `motions`，由对应 renderer 实际绘制。镜头内 startFrame/endFrame 是本镜局部帧，省略时覆盖本镜；跨镜结果由父镜头继续绘制。

采用记录按项目需要使用，不要求独立 motion-plan、采用数量、入镜证明或 motion-adoption 报告，也不单独运行采用检查。

## 动效编号与节奏预设

| 编号 | 配方 | 原演示秒数 | 来源类别 |
|---|---|---:|---|
| 01 | [墨线与字标压印](动效策略.md#brand-ink-open) · `brand-ink-open` | 3.47 | opening |
| 02 | [由细节升起见全貌](动效策略.md#crane-rise-reveal) · `crane-rise-reveal` | 5.50 | opening |
| 03 | [字距结晶显形](动效策略.md#letterspace-materialize) · `letterspace-materialize` | 3.50 | opening |
| 04 | [字形成为观察窗](动效策略.md#text-as-mask) · `text-as-mask` | 5.50 | opening |
| 05 | [括号撑开内容](动效策略.md#brace-expand) · `brace-expand` | 4.00 | typography |
| 06 | [首词放大再组句](动效策略.md#lead-word-zoom-assemble) · `lead-word-zoom-assemble` | 2.80 | typography |
| 07 | [马克笔追出关键词](动效策略.md#marker-underline-title) · `marker-underline-title` | 2.50 | typography |
| 08 | [纸面逐词压印](动效策略.md#paper-title-card) · `paper-title-card` | 1.83 | typography |
| 09 | [句中词槽伸缩轮换](动效策略.md#pill-chip-slot-cycle-handled) · `pill-chip-slot-cycle-handled` | 5.00 | typography |
| 10 | [大标题降为场内标签](动效策略.md#title-demote-to-label) · `title-demote-to-label` | 8.20 | typography |
| 11 | [沿路径组词落座](动效策略.md#text-on-path) · `text-on-path` | 5.33 | typography |
| 12 | [词义与几何接力](动效策略.md#word-relay-geometry) · `word-relay-geometry` | 6.00 | typography |
| 13 | [离面抬起与接触影](动效策略.md#contact-shadow-lift) · `contact-shadow-lift` | 5.00 | ui-entrance |
| 14 | [叠卡后展成扇面](动效策略.md#card-stack) · `card-stack` | 5.00 | ui-entrance |
| 15 | [对象逐字段建成](动效策略.md#product-card-progressive-assemble--优先适配) · `product-card-progressive-assemble` | 5.73 | ui-entrance |
| 16 | [空间波前逐点抵达](动效策略.md#radial-wave) · `radial-wave` | 3.80 | ui-entrance |
| 17 | [内容嵌回原来位置](动效策略.md#row-embed) · `row-embed` | 2.27 | ui-entrance |
| 18 | [线框长成实体](动效策略.md#wireframe-draw-on) · `wireframe-draw-on` | 5.00 | ui-entrance |
| 19 | [原文停靠与旁证发牌](动效策略.md#doc-park-left-pill-deal--优先适配) · `doc-park-left-pill-deal` | 5.80 | ui-entrance |
| 20 | [一个参数驱动整体关系](动效策略.md#autolayout-gap-dial--优先适配) · `autolayout-gap-dial` | 5.00 | interaction |
| 21 | [选择结果变为场内对象](动效策略.md#panel-to-canvas--优先适配) · `panel-to-canvas` | 5.00 | interaction |
| 22 | [父节点引出层级结构](动效策略.md#diagram-cascade) · `diagram-cascade` | 6.00 | interaction |
| 23 | [输入条件使集合收敛](动效策略.md#type-and-filter) · `type-and-filter` | 2.43 | interaction |
| 24 | [固定焦点接住不同选项](动效策略.md#picker-carousel-feature-cycle) · `picker-carousel-feature-cycle` | 3.60 | interaction |
| 25 | [文字实体化成标签](动效策略.md#hashtag-to-pill-materialize) · `hashtag-to-pill-materialize` | 4.00 | interaction |
| 26 | [同一基准下的前后擦比](动效策略.md#before-after-slider-scrub) · `before-after-slider-scrub` | 5.00 | data |
| 27 | [单位点保留用于辨认对象的特征再分组](动效策略.md#unit-dot-swarm-regroup) · `unit-dot-swarm-regroup` | 6.40 | data |
| 28 | [数据超界后重标坐标](动效策略.md#axis-rescale-shock) · `axis-rescale-shock` | 5.60 | data |
| 29 | [沿时间刻度旅行](动效策略.md#timeline-travel) · `timeline-travel` | 5.33 | data |
| 30 | [在概念空间逐站对齐](动效策略.md#basic-3d-scene--优先适配) · `basic-3d-scene` | 7.50 | camera |
| 31 | [前中后景差速揭示](动效策略.md#multiplane) · `multiplane` | 5.50 | camera |
| 32 | [部件展开再合体](动效策略.md#exploded-view) · `exploded-view` | 5.67 | camera |
| 33 | [动作暂停而观察继续](动效策略.md#bullet-time-freeze-orbit) · `bullet-time-freeze-orbit` | 5.67 | camera |
| 34 | [桌面巡游后落到关键物](动效策略.md#overhead-tabletop-drop) · `overhead-tabletop-drop` | 4.67 | camera |
| 35 | [贴面巡游与部件贴合](动效策略.md#graze-face-tour--优先适配) · `graze-face-tour` | 5.00 | camera |
| 36 | [翻到薄面交接正反](动效策略.md#card-flip-reveal--优先适配) · `card-flip-reveal` | 5.00 | transition |
| 37 | [同一个圆成为观察入口](动效策略.md#circle-match-iris--优先适配) · `circle-match-iris` | 5.50 | transition |
| 38 | [线从旧内容长成新框](动效策略.md#line-carry-transition) · `line-carry-transition` | 6.33 | transition |
| 39 | [同一组对象重排构图](动效策略.md#mosaic-reframe) · `mosaic-reframe` | 7.13 | transition |
| 40 | [墨渗边界揭示新内容](动效策略.md#ink-bleed-reveal) · `ink-bleed-reveal` | 4.33 | transition |
| 41 | [场内窗口扩大为全屏](动效策略.md#mask-wipe) · `mask-wipe` | 4.67 | transition |
| 42 | [沿实际笔画穿入下段](动效策略.md#letterform-zoom--优先适配) · `letterform-zoom` | 5.00 | transition |
| 43 | [叶片成波逐条换面](动效策略.md#blinds-slice--优先适配) · `blinds-slice` | 4.40 | transition |
| 44 | [定格中间状态加注后继续](动效策略.md#freeze-annotate--优先适配) · `freeze-annotate` | 5.27 | rhythm |
| 45 | [同一主体切出漫画分格](动效策略.md#comic-panel-split) · `comic-panel-split` | 5.20 | rhythm |
| 46 | [同构图逐级跳切逼近](动效策略.md#jump-cut-punch-in) · `jump-cut-punch-in` | 4.50 | rhythm |
| 47 | [曝光节奏从顿挫到连续](动效策略.md#sakuga-timing-shift) · `sakuga-timing-shift` | 5.00 | rhythm |
| 48 | [冲击波抵达才响应](动效策略.md#impact-burst-kit) · `impact-burst-kit` | 4.67 | effects |
| 49 | [角色主动引起注意](动效策略.md#attention-bounce--优先适配) · `attention-bounce` | 5.20 | effects |
| 50 | [旧元素回场形成合影](动效策略.md#outro-group-photo-launch) · `outro-group-photo-launch` | 4.83 | outro |

## 实例与交付范围

正式导出按主入口执行：在全库按真实行动与机制相关性选择，直接复用、源码改造或组合优先于原创；“优先适配”仅作同分接入参考。实际使用由镜头代码实现；不计采用配额、不生成入镜证明或采用报告。转场引用的前镜使用真实绘制与连续状态。

`CuratedProductionShot` 支持 `shot.motion` 或 `shot.motions`，自动传入 `m.id`，未写时按 `${shot.id}-${索引}` 生成，供实际实例绑定使用。直接调用 `CuratedShot` 时显式传 `instanceId`，与绑定 ID 相同。衍生代码将 `data-curated-template` 和 `data-curated-instance` 放在实际动作节点；多个实例不能共用一个标记。


## 按动效 ID 读取策略

动效使用方法集中在 [动效策略](动效策略.md)，每项有独立 ID。运行 `python3 scripts/studio.py motion show basic-3d-scene` 只读该项；加 `--section "意图"` 等章节名读取其中一段。原始实现、两套光学变体、素材与时序配置均保留。


## 合并后的动效配置

`catalog.json`、`timing-profiles.json`、`editable-inputs.json` 分别保留目录、时序和可编辑参数。使用 `studio.py motion list|show|timing|inputs|adapt` 按 ID 读取，只加载当前操作所需的数据；运行时仅导入时序参数。`runtime.ts` 统一导出素材路径、清晰度和时间映射函数，原函数名与参数不变。源组件按工程接入和示例文案需要维护，可编辑字段保留旧adaptKey兼容，inputs优先显示工程相对路径与字段名，源码哈希与字符位置随导入同步更新；上游原始哈希仍单独保留。

<!-- studio:endsource -->
