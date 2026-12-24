# 多平台生图提示词模板库（prompt-bank v2）

> 使用方式：将 `{产品}` `{核心卖点}` `{风格}` `{色调}` 替换为专家诊断后确定的内容。
> 所有提示词为英文，直接喂给生图能力；国内平台模板附中文花字变体。

## 主图 · Amazon（白底 · 产品占主体）
```
Professional product photography, pure white background (#FFFFFF), no border, no text,
{产品} centered and occupying ≥85% of frame, soft studio lighting from top-left,
sharp focus, commercial e-commerce hero shot, {核心卖点} visibly highlighted,
ultra clean, high-resolution, 8k product render.
```

## 主图 · Temu（浅色纯色 · 性价比感）
```
Bright clean product photo, light gray or pastel solid background, {产品} front and center,
even diffuse lighting, minimalist, price-value feel, {核心卖点} clear,
high-resolution e-commerce image, no watermark.
```

## 主图 · TikTok Shop（生活化场景 · 有人用）
```
Lifestyle scene, real person using {产品} in a daily setting, natural window light,
candid authentic vibe, {核心卖点} captured in use, warm tones, vertical 9:16 framing,
smartphone-grade but polished, trendy UGC style.
```

## 主图 · 小红书（柔色 Lifestyle · 轻花字留白）
```
Soft aesthetic lifestyle flatlay, {产品} on a clean table with props, pastel and cream tones,
gentle natural light, magazine-like composition, space reserved for light Chinese caption,
healing and premium feel, high-resolution.
```
> 中文花字变体：在画面留白处加「{核心卖点中文，如：3秒速干不闷汗}」，字体细圆、低饱和描边，不遮挡产品。

## 主图 · 闲鱼（真实感 · 上手图 · 价格醒目）
```
Realistic second-hand style photo, {产品} held in hand or on a plain surface,
authentic phone-shot look, slightly imperfect lighting for trust,
price tag area implied, casual and honest vibe, high-resolution.
```
> 中文变体：画面一角加手写感「¥{价格}」或「可小刀」，增强真实议价感。

## 头图(Hero)（大视觉钩子）
```
Large hero banner visual, {产品} as the focal point with bold benefit statement area reserved,
{色调} gradient background, cinematic commercial lighting, premium e-commerce hero shot,
space for headline text on top-left, high-resolution, consistent with main image tone.
```

## 场景图（使用场景 / 前后对比）
```
Real-life usage scene of {产品}, contextual environment that implies {核心卖点},
natural ambient light, storytelling composition, before/after framing optional,
commercial lifestyle photography, high-resolution, consistent tone with hero image.
```

## Banner（大促 / 活动氛围条）
```
E-commerce promotional banner, {色调} festive background, {产品} featured with
promo ribbon area reserved (e.g. limited-time / bundle deal), dynamic diagonal layout,
bold readable typography space, high-resolution, on-brand with main image.
```

## A+ 内容图（对比 / 参数 / 信任背书）
```
Infographic-style A+ content panel, split layout: left shows {产品} hero,
right shows {核心卖点} comparison or spec table area, clean commercial diagram style,
trust badges area reserved (certification / sales), consistent brand color, high-resolution.
```

## 详情页通用屏（每屏一条）
```
E-commerce detail page panel, {平台背景规范}, large readable visual of {屏内容},
{核心卖点} emphasized, commercial infographic style, clean typography space,
high-resolution, consistent with hero image tone.
```

## 节日节点场景（v1.3.0 新增 · 仅头图/场景图/Banner/A+/详情页氛围屏）
> ⚠️ 主图（Amazon/Temu 白底）禁止使用本节模板。节日元素为背景点缀，产品仍为主体焦点，不得使用未授权 IP 形象。

### 圣诞 · Christmas
```
Festive Christmas e-commerce scene, {产品} as focal point on a styled table with
subtle holiday props (pine branches, warm fairy lights, red-gold ornaments) in the
background, warm cozy candlelight, deep red and emerald green palette with gold accents,
space reserved for benefit text, cinematic commercial photography, high-resolution.
```
> 中文花字变体：「圣诞限定 · {核心卖点中文}」，暖金细体，置于画面上方留白，不遮挡产品。

### 元旦 / 跨年 · New Year
```
New Year celebration e-commerce scene, {产品} featured with festive backdrop of
soft bokeh city lights and subtle countdown/confetti elements, champagne-gold and
midnight-blue palette, optimistic energetic lighting, space for headline text,
premium commercial photography, high-resolution.
```
> 中文花字变体：「新年新开始 · {核心卖点中文}」，金色细体，置于画面下方留白。

### 年货节 · Chinese New Year Shopping
```
Chinese New Year shopping festival scene, {产品} on a festive red and warm-gold
background with subtle traditional props (red envelopes, knots, subtle patterns),
warm inviting light, abundant/prosperity mood, space reserved for promo text,
commercial e-commerce photography, high-resolution, no licensed character IP.
```
> 中文花字变体：「年货节 · {核心卖点中文}」，正红描金细体，置于画面上方留白。

### 春节 · Spring Festival
```
Spring Festival e-commerce scene, {产品} as focal point with festive Chinese-red
background, subtle lantern glow and warm gold accents, elegant modern interpretation
of holiday visuals (no licensed zodiac characters), warm family warmth lighting,
space reserved for headline, premium commercial photography, high-resolution.
```
> 中文花字变体：「新春焕新 · {核心卖点中文}」，红金细体，置于画面上方留白，不遮挡产品。

## 参考图改图 · 换背景（img2img）
```
Image-to-image: keep the exact product from the reference, replace background with
{pure white / {场景}}, preserve product lighting and shadows, seamless blend,
commercial e-commerce render, high-resolution, no deformation of the product.
```

## 参考图改图 · 换色 / 变体展示
```
Image-to-image: keep the same product shape and composition from reference,
change product color to {目标颜色}, generate a clean variant display,
uniform lighting, arranged as a multi-color variant grid (e.g. 5 colors),
high-resolution e-commerce render.
```

## 参考图改图 · 光影重塑
```
Image-to-image: based on the reference product, relight with {soft studio / dramatic rim light},
enhance material texture and premium feel, keep product geometry unchanged,
high-resolution commercial photography, no artifact.
```

## 可复用资产模板（v1.3.0 · 能力增强摘要内化）

> 三张表是出图前的结构化准备，不是独立产品；填完直接转成生成参数。

### 模板 1 · 爆款拆解表（拿到竞品图 5 分钟填完）
```
| 拆解维度 | 竞品做法 | 我方迁移方案 |
|---------|---------|-------------|
| 构图     |         |             |
| 配色     |         |             |
| 字体     |         |             |
| 卖点位   |         |             |
| 主体占比 |         |             |
| 背景类型 |         |             |
```
> 只迁移结构，不像素抄袭；迁移后必须过「侵权自查」（未授权 IP / 品牌 Logo / 认证标识）。

### 模板 2 · 卖点翻译表（出图前必填，主卖点 ≤3 条）
```
| 商品参数（事实） | 用户收益（所以呢） | 视觉证据（怎么看见） | 主图短语（3 秒可读） |
|-----------------|-------------------|---------------------|---------------------|
|                 |                   |                     |                     |
```
> 禁止把参数原文直接当卖点写进图；每条主卖点必须有对应视觉证据位（材质特写 / 对比 / 测试）。

### 模板 3 · 套图清单（交付前核对，按平台裁剪）
```
- [ ] 主图（白底合规）
- [ ] 卖点图（每条主卖点 1 张）
- [ ] 场景图（使用场景 / 前后对比）
- [ ] 细节图（材质 / 工艺特写）
- [ ] 对比图（变体 / 竞品差异）
- [ ] A+ 内容图（参数 / 信任背书）
- [ ] 尺寸矩阵（按目标平台导出）
```
> 无缺项、无「待补」才算成套交付（门禁 5）。

### 资产沉淀优先级（越靠前越应优先建库）
1. 平台规范矩阵（白底 / 尺寸 / 元素红线，随规则更新）
2. 爆款拆解表（每拆一张爆款即入库一条）
3. 卖点翻译表（按类目沉淀「参数→收益→证据」映射）
4. 场景 → 模板映射表（查表代替自由发挥）
5. 套图清单（按平台 / 类目标准化）

## 视觉一致性锁定锚点（写进 SKU 视觉模板）
```
# SKU 视觉模板锚点（每次生成复用，仅替换变量）
- 参考图锚: {基准主体图路径/描述}
- 主体设定: 占比≥85% / 角度{正面45°} / 景别{半身特写}
- 核心提示词固定段: {背景规范} + {光影} + {色调} + {画质}
- 禁改风格词: 本批次不混用{冲突风格}
- 变量: {产品} / {核心卖点} / {活动节点}
```
