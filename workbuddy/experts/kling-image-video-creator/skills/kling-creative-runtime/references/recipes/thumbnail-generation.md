# 配方：缩略图 / 封面生成（thumbnail-generation）

> 本配方为「生图生视频专家」的专项制作方法之一，面向视频封面、频道封面、商品缩略图、活动 KV 等"第一眼点击"类图面。
> 通用提示词骨架、画幅×用途矩阵、负向词与跨镜一致性基础见[提示词工程与跨镜一致性](../prompt-engineering-and-consistency.md)。本配方在其之上**只补缩略图特有的方法**，不重复通用部分。
> 能力边界、工具清单、文字合成限制以 `kling-creative-runtime` 的连接器契约与边界为准。

---

## 1. 适用场景

- 视频平台封面（YouTube / B站 / 抖音 / 小红书 / 视频号 / 快手）
- 频道头图、播放列表封面、商品缩略图、活动 KV / 海报主视觉
- 一切"用户在信息流里先看到图、再决定是否点击"的图面

凡是需要**标题文字、价格、卖点文字**落到画面上的，一律按本配方的"文字后期叠加"硬约束执行。

---

## 2. 高点击率四元素公式（业界共识，带数据）

高 CTR 缩略图由四个元素构成，命中越多点击越高：

| 元素 | 作用 | 数据依据 |
|---|---|---|
| ① 情绪人脸 | 锚定注意力，眼睛朝向标题 | 含人脸比无人脸高 **30–40%** 点击；89% 头部缩略图 = 人脸 + 高对比文字 |
| ② 高对比背景 | 把主体和文字"托"出来 | 纯色背景比照片背景平均高 **34%** |
| ③ 3–5 词大字 | 制造好奇缺口，不重复标题 | 字体字重 ≥700；移动端约 120–320px 宽仍要可读 |
| ④ 视觉证据 | 截图/产品/前后对比，回答"可信吗" | 四元素齐全 vs 缺两项：CTR **3.1% → 9.4%** |

补充：清晰焦点带来 **2.4×** CTR 提升；元素超过 3 个开始互相抢注意力。**三分法**构图（人脸放左/右三分之一，文字放对侧）制造视觉流向。

---

## 3. 结构化提示词配方（核心）

### 3.1 八段式骨架（出底图用）

```
[主体 + 表情] + [动作/上下文] + [构图] + [光影] +
[风格] + [色板] + [给文字的留白指令] + [技术规格/画幅]
```

**示例（科技测评封面底图）：**
> Close-up of a surprised young man in a grey hoodie, mouth open, looking at a glowing laptop, subject on the left third, clean negative space on the right, dramatic teal and orange rim lighting, high-contrast editorial photo style, dark background, leave empty space for bold title text, 16:9.

### 3.2 Kling 适配骨架（来自 Kling 官方 IMAGE 3.0 Omni 指南）

- 电影感：`[风格] + [主体] + [场景] + [光] + [构图] + [角度] + [焦点] + [色调] + [氛围]`
- 人脸参考（锁定长相）：`保持[图1中人物]的长相，[发型]，[服装]，[动作]，背景是[...]，[光影]，[氛围]`
- 规则：**一次只改一个变量**（改光影就别同时改构图），否则不知道哪次变化起效；风格放最后给它"染色"场景，而不是替换场景。

### 3.3 必须追加的"缩略图专用"后缀（否则只是好看的图，不是缩略图）

1. `extreme contrast between subject and background`（主体与背景极端对比）
2. `negative space on the [left/right] for big bold title text`（一侧留白给大标题）
3. `designed to read clearly at 300px display size`（为小尺寸可读而设计）

### 3.4 按赛道模板（改括号即可复用）

| 赛道 | 英文骨架（主体/场景/对比保留，替换括号） |
|---|---|
| 科技/AI | hero close-up of a glowing [device], a hand reaching toward it, electric blue and warm orange contrast, dark background, dramatic side-light with rim glow, negative space right for title |
| 财经/商业 | a single hand placing a stack of bills on clean wood, deep green and warm cream palette, strong overhead studio light, off-center, negative space left for title |
| 知识/效率 | a single open notebook with a clean pen, soft morning light, warm minimal cream and amber palette, calm but striking, negative space top for title |
| 美食 | clean overhead arrangement of a vivid food bowl, fresh and bright, hard window light, very high saturation, negative space right for title |
| 教程/录屏 | large clean software UI screenshot occupying two-thirds, single arrow highlighting one element, bold flat color background filling remaining third for title |
| 游戏/二次元 | dynamic character mid-action, motion blur, neon purple and cyan lighting, high-energy composition, cinematic game key art |

---

## 4. 硬约束：文字后期叠加，Kling 不出字

多家 2026 图像模型横评一致结论：Flux / Ideogram 文字渲染可靠，**Kling / Midjourney 短词偶有幸存、长串必拼错**。Kling 官方亦明确：`Short words often survive, longer strings pick up typos. Skip it for typography-led designs.`

**因此本配方规定：**

- 出图提示词一律 `no text, leave negative space for title`（无文字、预留标题区）。
- 标题、价格、卖点等**关键文字必须在出图后用编辑器叠加**（Photoshop / Canva / 美图秀秀 / 剪映），并按验收清单逐项核对准确。
- 若交付要求文字必须 baked-in（烧录进图），改用文字专精度更高的模型（Ideogram / Flux）生成底图，Kling 只负责视觉底图与一致性，**不得声称 Kling 直出带准确文字的成品**。
- 这同时呼应专家包整体验收规则：生成画面中的关键文字、Logo、数字需后期准确合成或逐项人工核对。

---

## 5. 平台画幅与尺寸矩阵（做错比例会被裁切变形）

| 平台 | 封面尺寸 | 比例 | 关键避坑 |
|---|---|---|---|
| YouTube | 1280×720（最低） | 16:9 | 现支持最大 50MB（电视端）；文字占比 <20%；避**右下角**时长角标 |
| B站 | 1146×717（或 1920×1200） | **16:10** | 与视频 16:9 不同，**必须单独做**；避**左下角**播放时长标签；JPG 质量≥85%、≥300KB |
| 抖音 | 1080×1920 | 9:16 | 避**左下角**时长标签；竖版文字居中，避底部按钮区 |
| 小红书 | 1080×1440（优先） | 3:4 | 信息流显示面积最大；文字≤画面 20% 否则被降推荐；也可 1080×1080 |
| 视频号 | 1080×1260 | ≈6:7 | 朋友圈分享裁成 1:1，**核心元素放画面中央** |
| 快手 | 1080×1920 | 9:16 | 同抖音；支持 GIF 动态封面 |
| IG Reels | 1080×1920 | 9:16 | 主页显示裁成 1:1，四角留白 |

通用铁律：先按最大平台要求做最大尺寸，再裁出各比例；JPG 质量 80–85%，文件 500KB–2MB；四周留 100–150px 安全边距。完整画幅×用途矩阵见[提示词工程与跨镜一致性](../prompt-engineering-and-consistency.md)。

---

## 6. 系列一致性五法（Kling 强项，必须写进流程）

1. **元素库（Element Library）**：recurring 角色/产品存进去，后续直接调用，跨项目保持一致。
2. **参考图（Reference）**：上传一张已定稿风格图作基准，后续生成以它为参照；人脸用第 3.2 节公式锁定长相。
3. **Series Mode**：一次会话生成一组关联图，保持主体/色调/氛围对齐（支持单图→系列、多图→系列，最少 2 张）。
4. **图生图（Image-to-Image）**：用锁定风格基准图做 i2i，只改弱点区域（"保持其他不变，把[ ]改成[ ]"），避免每次重抽。
5. **漂移必查**：小细节最先漂——首饰、Logo 位置、缝线、发缝、背景道具，定稿前逐一定检。

> 一致性是"强但不保证"，且每次生成失败也计费，预算要预留迭代量。

---

## 7. 负面提示词与质量增强

出图必加排除词（比任何后期都省时间）：
```
cluttered background, extra fingers, distorted face, small unreadable text,
watermark, busy patterns, low contrast, blurry, deformed hands
```
质量增强（按需，避免形容词打架）：`8K, sharp focus, cinematic, high saturation, volumetric lighting, film grain`。

---

## 8. A/B 测试与移动端检查工作流

1. **移动端小图检查**：成图缩到 ~300px 宽（或设手机壁纸）。表情不清、文字难读、对比不足 → 直接废。
2. **变体生产节奏**：锁定风格块出 8–12 张 → 选 2 个决赛（1 张"人脸"向 + 1 张"物体/概念"向，命中不同心理）→ 进编辑器加字、提对比 → 导出 <2MB 的 JPG/PNG。
3. **YouTube Test & Compare**：单视频最多 3 个缩略图变体，YouTube 按观看时长份额自动选优（非纯 CTR）。一次只测一个变量（背景色最易测、方差最大）；跑满 ≥72 小时；到 95% 置信度再换，避免回退。

---

## 9. 与专家包其他文档的关系

- 本配方 = 缩略图/封面**专项**方法，**不重复**通用提示词工程内容。
- 通用画幅矩阵、负向词基础、跨镜一致性通用做法 → 见[提示词工程与跨镜一致性](../prompt-engineering-and-consistency.md)。
- 效果优先级、封面信息层级、配方接入约定 → 见[效果优先执行与配方接入](../outcome-first-execution.md)。
- 实时工具、画幅枚举、文字/合成能力边界 → 以 `kling-creative-runtime` 连接器契约与《边界》为准，缺失能力标记 `unsupported`。
