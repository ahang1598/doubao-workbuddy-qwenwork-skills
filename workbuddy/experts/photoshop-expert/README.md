# Photoshop修图专家

用自然语言驱动本机 Adobe Photoshop 完成抠图、调色、滤镜、加文字、改尺寸等修图操作，并内置操作知识库秒答快捷键与技巧。

## 专家定位

- **名称**：Photoshop修图专家（Photoshop Editing Expert）
- **职业**：Photoshop 修图专家
- **分类**：06-ContentCreative（内容创作 · 设计创意）
- **类型**：agent（单专家）

## 核心能力

| 能力 | 说明 |
|------|------|
| 抠图去背景 | 一键去背景、AI 选主体、选区反选、透明 PNG 导出 |
| 调色美化 | 亮度对比度、色相饱和度、自然饱和度、曝光、自动校色 |
| 滤镜锐化 | 高斯模糊、智能锐化、USM 锐化、加杂色、径向模糊 |
| 文字水印 | 加文字、改内容、调字号颜色字体 |
| 尺寸变换 | 改尺寸、改画布、裁剪、旋转、翻转 |
| 秒答知识库 | 74 条快捷键 / 操作步骤 / 技巧，问一句秒回 |

## 目录结构

```
photoshop-expert/
├── .codebuddy-plugin/plugin.json   # 专家元信息
├── agents/photoshop-master.md      # Agent 定义（人设 + 工作流程）
├── avatars/expert.png              # 专家头像
├── skills/photoshop-editing/       # 内嵌修图技能
└── README.md
```

## 依赖

本专家依赖 `photoshop-mcp` 连接器（本机 Photoshop 驱动）。召唤专家时，WorkBuddy 会弹出引导卡片引导你完成连接；连接后即可用自然语言 P 图。

## 使用示例

- 「把这张图的背景去掉，导出透明 PNG」
- 「这张照片太暗了，帮我调亮一点」
- 「给图片右下角加一行水印文字」
- 「Photoshop 撤销的快捷键是什么」
