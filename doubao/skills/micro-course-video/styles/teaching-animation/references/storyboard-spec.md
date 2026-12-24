# 通用分镜规范（类型可配置）

本骨架不预设学科，所有微课共用同一套"分镜数据结构"，通过 `kind` 选择场景模板。这样同一套渲染管线可以服务科学、数学、语文等不同学科。

## 一、结构

```
微课
├── meta（标题、学科、学段、时长、署名）
└── scenes[]（有序场景列表）
    ├── id           唯一标识
    ├── kind         science3d | geometry2d | explainer2d
    ├── durationInFrames  该场景帧数（30fps）
    ├── title / subtitle  屏幕文字（可选）
    └── data         该类型的参数载荷（见下）
```

总时长 = 各 scene 帧数之和 + 转场重叠。建议单片 60–180 秒，单个知识点不超过 40 秒。

## 二、节奏约定（30fps）

| 段落 | 建议帧数 | 作用 |
|---|---|---|
| 片头 | 90–150 | 主题标题 + 氛围画面，建立注意力 |
| 讲授 A | 150–210 | 概念/条件/结构，信息密度最高 |
| 讲授 B | 150–210 | 过程/机制/推导 |
| 结论 | 120–180 | 关键结论、公式、意义 |
| 收束 | 60–120 | 一句话总结或留白 |

转场统一用 16 帧黑场淡变（`SceneShell` 默认），需要硬切（如爆炸、白闪）时把 `fadeInFrames` 设为 0。

## 三、文字规范

- 标题：字号 ≥ 64px（1080p），最多两行
- 正文/标签：≥ 28px，正文行宽不超过画面 70%
- 公式：用 `<Formula>` 文本卡片，字号 ≥ 40px，符号与单位使用统一字体
- 安全区：左右各留 8%，上下各留 6%，重要文字不进入安全区外
- 一屏最多 3 个信息块；新信息出现时旧信息应降低亮度或位移退出

## 四、三类模板的数据载荷

### science3d（科学原理）
```ts
data: {
  subject: 'atom' | 'molecule' | 'orbit' | 'custom',
  stages: Array<{ label: string; from: number; to: number }>,
  emphasis?: string,   // 高亮对象名
}
```
要点：主体 3D 居中偏上，标签用 HTML 叠加并与 3D 物体位置对应；力场/能量用半透明环或粒子表达。

### geometry2d（数学几何）
```ts
data: {
  figure: 'triangle' | 'circle' | 'function' | 'custom',
  steps: Array<{ label: string; highlight?: string[] }>,
  annotations?: Array<{ text: string; x: number; y: number }>,
}
```
要点：坐标系与网格淡入；辅助线逐条出现；标注避免压在图形交点上；公式在角落同步展开。

### explainer2d（通用图文）
```ts
data: {
  layout: 'title-body' | 'three-cards' | 'timeline' | 'compare',
  bullets: string[],
  icon?: string,
}
```
要点：一条信息一个动效节拍；卡片依次上浮；关键数字用强调色放大。

## 五、验收标准（分镜层）

- [ ] 每个场景有明确的"信息增量"，无空转镜头
- [ ] 文字不越安全区、不与主体重叠
- [ ] 场景间无突兀跳变，硬切处有视觉理由
- [ ] 全部时长可被 30 整除，成片总时长为整数秒
- [ ] 片尾留有 2 秒以上收束，不戛然而止
