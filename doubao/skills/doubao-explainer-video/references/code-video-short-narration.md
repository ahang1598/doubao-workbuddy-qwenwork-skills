# 可选：一条旁白中的多个视觉阶段

已按[声音方案](code-video-sound-design.md)选择单条旁白，并需要依据可靠 cue 切换多个视觉阶段时读取。它是可选接口，不是30～60秒视频的默认结构，也不触发额外配音。非讲解类默认音乐，混合片只对讲解旁白段应用本页流程；不为使用阶段辅助器读取 profile、生成旁白或做转写。按服务能力和修改粒度选择旁白分段；没有词句时间戳时，单条旁白可能增加定位与重生成成本，已有工程保持其结构。

## 阶段接口

`src/visual-phases.mjs` 的 `resolveVisualPhase(scene, frame, phases)` 只计算阶段，不设置布局、画风或动画。完整旁白仍由现有场景外层播放一次；阶段定义可放在 `visual.props`，由当前组件的props Schema声明。

```ts
const phases = [
  {id: 'whole'},
  {id: 'detail', fromCue: 'detail-start'},
  {id: 'carry', fromCue: 'carry-start'},
];
const current = resolveVisualPhase(scene, frame, phases);
// current.phase.id：阶段；current.frame：阶段局部帧
// current.durationInFrames / progress：阶段时长和进度
// 外部frame仍可驱动贯穿全片的对象
```

第一阶段从场景0帧开始，后续阶段引用已核对的 `scene.cueFrames`；其中已含leadFrames，不叠加第二次。缺失、重复、乱序和越界会报错；辅助器不识别语音边界。只有用户要求或画面确需精确对应词句时才做相应对齐，不能为使用辅助器额外制造ASR/听写任务。

替换旁白音频后核对受影响的cue并重新登记。不要将旧时点或按字符均分称作新声音的精确同步；不为了凑片长默认变速、截断尾句。

## 局部检查

单音轨若放在单个scene中，`--scene` 会选中整片，无法按内部phase名字选择。只检查某个阶段时使用最新时间线中的 `--frames=起帧-末帧`（全局闭区间），并按需要覆盖相邻转场。保留原本分场的工程可继续按scene检查，不为局部修改迁移成单场景。

## 交付与计时

已选择旁白的完整内容、登记、真实测时、Remotion 导出与最终试听要求继续适用。音乐不走旁白登记或 voice request，按[音乐接入](code-video-audio-delivery.md#音乐与混音)处理。当前骨架有自动耗时记录；旧工程不为日志迁移底座，只有定位具体等待时才按[效率指南](code-video-speed.md)补充标记。
