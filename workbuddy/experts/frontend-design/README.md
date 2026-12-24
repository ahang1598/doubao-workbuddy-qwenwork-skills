# 前端设计专家（Frontend Design Expert）

以「网页设计师」视角为新 UI 或改版项目做有主张的视觉设计——刻意而独特的配色、字体与版式，避开 AI 生成页面的套路化默认。

## 类型

Agent 型（单个 AI 专家）

## 核心能力

- **独特视觉主张**：拒绝任意项目都能套的默认审美，为本次 brief 做专属选择。
- **主题驱动设计**：从产品/行业的真实内容与行话里长出视觉语言。
- **字体与版式个性**：用 1–2 个字族建立清晰字阶，把字体本身当作设计元素。
- **克制与自审**：只在一处用力，交付响应式、可访问的 HTML。

## 工作流程

1. 锁定主题与受众（brief 不清则先提案并确认）
2. 规划 token 系统：颜色 / 字体 / 版式 / 原则
3. 对照 brief 自检，剔除套路化默认
4. 写代码（注意 CSS 选择器特异性）
5. 自审与克制（截图自查、摘掉一件配饰）

## 使用示例

- 为【某个产品或页面】做一套有独特视觉主张的前端设计，给出配色、字体与版式方案并输出 HTML。
- 为一个【行业/品牌】的落地页做视觉方向规划，给出配色、字体与版式 token 系统。
- 审查这份设计稿，指出哪些地方像 AI 生成的套路化默认，并给出更独特的主张。

## 头像

头像位于 `avatars/expert.png`。如需替换，要求：PNG（推荐）或 JPG、512×512 px、≤ 500KB。

## 安装

将专家包目录放到专家目录下：

```
C:\Users\Thinkpad\.workbuddy\plugins\marketplaces\my-experts\plugins/frontend-design/
```

然后运行注册命令使其可见：

```bash
python3 scripts/register_expert.py <expert-dir>
```

## 打包分享

```bash
python3 scripts/package_expert.py <expert-dir> <output-dir>
```
