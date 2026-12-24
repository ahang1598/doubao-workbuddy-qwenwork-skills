---
name: promo-page-design
description: "Design and build a creative promo page for a merchant (single HTML, mobile or desktop first, as the user chooses) that showcases the brand image or what makes a product special and guides viewers to the shop or the owner's WeChat; the page does not take orders. Goes through discover, direction, build, independent critique and subtraction, then convergence, screenshot self-check, and publishing as an online link or exporting a WeChat Moments long image. 为商家构思、制作并评审突出品牌形象或商品特点的创意宣传页，宣传导流，不做下单。"
version: 1.5.1
---

# 宣传页设计与制作

宣传页的任务是宣传和导流：让人记住这家店或这件商品特别在哪，看完知道去哪找它。页面不能下单支付，价格不当主角。

三段：创意（发现、定方向、放开做）→ 打磨（独立评审、减法）→ 收敛（补齐、自检、交付）。每一步只读下表里这一步的资料，后面步骤的资料不提前读。

## 按需资料

| 步骤 | 读 |
|---|---|
| 2 发现 | [discover.md](references/discover.md) |
| 3 定方向 | [direction.md](references/direction.md)、[menus.md](references/menus.md)、[browser.md](references/browser.md) |
| 4 放开做 | [build.md](references/build.md) |
| 5–6 评审与减法 | [critique.md](references/critique.md) |
| 7 收敛 | [finish.md](references/finish.md)、[compliance.md](references/compliance.md) |
| 9–10 自检与交付 | [deliver.md](references/deliver.md) |

页尾导流与长图组件 `templates/daoliu.js`；检查脚本在 `scripts/`，用法见 browser.md。menus.md 和脚本是不依赖模型判断的底线：创意可以超出菜单，但不能低于这条线。

## 第一段：创意

### 1. 收素材

按专家的提问原则一个个问，用户已经说过或能推出的跳过：

1. 宣传什么：哪家店、哪件商品或哪个系列。
2. 想让人记住什么：这家店本身（店主、来历、脾气），还是这件商品特别在哪（材料、做法、用起来的感觉）。
3. 图：请用户提供真实的商品、店铺或店主照片，说明页面会优先用它们，也可以基于这些图为页面效果做二次创作（换背景、统一色调、构图延展，商品本身的形状、颜色、包装不改）。用户给不出时明确说"会使用 AI 生图占位，后续需要替换为真实图片"，并说明 AI 图不能用于真实商业宣传。
4. 给谁看。
5. 店主是谁、东西怎么来的。
6. 主要端：页面主要在手机还是电脑上看。主要端做到最好，另一端保证排版不崩、可读；用户说"都要"按手机为主、电脑同样完整。

商家类型不问，默认微信小店。价格不问。二维码、进店链接、微信号没提供就保留占位，交付时列入待替换。

### 2. 发现

读 discover.md：看同行、挖至少 5 条只属于它的事实、先宽后深列 10 个以上点子、给氛围找一个真实的地方。这一步的产物写在自己的笔记里，不必全给用户看。

### 3. 定方向

读 direction.md、menus.md、browser.md：挑 3 个点子各写一份设计方案，每个方向的首屏先做成草图 HTML，用 layout.js + griddiff.mjs 比较，必须 PASS，再给用户看草图和简要版并推荐一个。问用户：直接选一个（只为它生成主视觉），还是每个先出一张概念图再选（每张约 5–10 积分）。请用户说出对各方向的直觉，并进去。用户说"你定"时自己选，交付说明写理由并一句话列出没选的方向。

### 4. 放开做

读 build.md，按选中的方向做出完整页面，做完先过 lint.js 机器关（`must` 清零）：图片、随滚动的变化、用尽力气的那一处、手感都做到设计方案写的样子。主要端重点打磨，另一端同步适配。

## 第二段：打磨

### 5. 独立评审

读 critique.md，主要端和另一端的截图都交给只看画面的评论家子代理，按核对清单和封顶规则打分，按意见修改，最多 3 轮。

### 6. 减法

按 critique.md 末节逐个元素删一遍，再截图确认评论家点名要留的那一处还在。

## 第三段：收敛

### 7. 对照限制补齐

读 finish.md、compliance.md：页尾导流、合规、字号、动效写法。补齐时保住创意主体和评论家点名要留的那一处；冲突时改表现方式，不退回普通排版。

### 8. 示例数据

商家没给的信息用示例值补齐，交付说明逐项列为待替换。AI 生图占位的图片、二维码、进店链接、微信号也列入待替换。

### 9. 自检

读 deliver.md，手机和电脑两种视口都按其中的通过条件跑完，两样都过才交付。

### 10. 交付与长图

按 deliver.md 交付：给出路径和待替换清单，问用户要不要用「发布为应用」在线部署网页，还是先再优化调整。用户要长图时按 deliver.md 导出。
