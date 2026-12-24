# AI 绘画提示词工程（漫剧专用）

> 资源库口径：2026-09。提示词不是文学描写，是**视觉指令**。

## 一、提示词八段公式

```
主体 + 动作 + 场景 + 风格 + 构图 + 光影 + 情绪 + 参数
```
每增加一个具体细节词，生成准确率约提升 10%。

## 二、通用前缀（项目级统一）

```
masterpiece, best quality, 超高画质, {画风锚定词}, {项目色调词},
竖屏构图 9:16, 干净线条, 画面无文字
```
负面前缀：
```
写实, 照片, 3D, 文字水印, 畸形五官, 模糊, 多手多指, 脸部变形, 肢体崩坏
```

## 三、角色固定段（一字不改）+ 三变量

**固定段**（示例：国风女主）
```
Chinese young woman, elegant features, long black hair flowing in wind,
phoenix eyes with slight upward tilt, pale porcelain skin, slender figure,
wearing flowing white hanfu with silver embroidery, white jade hairpin
```
**三个可变量**（每镜只改这三项）

| 变量 | 可选值 |
|---|---|
| 表情 | calm / sad / angry / surprised / gentle smile / tearful / cold |
| 动作 | standing / sitting / walking / kneeling / reaching out / turning back |
| 角度 | front view / side profile / three-quarter view / back view / low angle / high angle |

## 四、画风锚定词速查

| 画风 | 关键词 |
|---|---|
| 国风水墨 | Chinese ink wash painting, brush strokes, ink textures, xuan paper, negative space, minimalist elegance |
| 国风厚涂 | Chinese animation style, thick paint, rich texture, cinematic lighting, detailed costume |
| 日漫赛璐璐 | anime style, cel shading, clean line art, flat colors, large expressive eyes, vibrant palette |
| 韩漫半写实 | Korean webtoon style, semi-realistic, delicate rendering, soft lighting, pastel tones, polished finish |
| 3D 渲染 | 3D render, stylised character, subsurface scattering, volumetric light, cinematic composition |
| 沙雕 Q 版 | chibi, super deformed, bold outlines, exaggerated expressions, flat colors |
| 绘本水彩 | watercolor illustration, soft edges, paper texture, muted palette, gentle mood |

## 五、构图与光影词库

**构图**：close-up / medium shot / full body / three-quarter view / over-the-shoulder / low angle / high angle / dutch angle / rule of thirds / negative space / framed composition / symmetrical

**光影**：golden hour / rim light / backlight / soft diffused light / moonlight / candlelight / neon glow / dramatic chiaroscuro / rainy window light / volumetric rays

**情绪**：melancholic / tense / serene / sorrowful / defiant / tender / ominous

## 六、参数规范

| 项 | 建议 |
|---|---|
| 比例 | 9:16 竖屏 / 16:9 横屏 |
| 分辨率 | ≥1080P（推荐 2K 出图后压缩） |
| 每镜生成量 | 3–4 版选 1 版 |
| Seed | 每角色锁定 5–8 个可用值轮换 |
| 负面词 | 项目级统一 + 镜头级补充 |

## 七、提示词常见错误

| 错误 | 正确 |
|---|---|
| 「画一个古风女子在花园里」 | 加景别 + 构图 + 光线 + 情绪 + 参数 |
| 角色描述每张不同 | 固定段一字不改 |
| 用抽象词「很美」「很伤心」 | 换成可视觉化的具体特征 |
| 缺负面词 | 必须加统一负面前缀 |
| 忽略画风锚定 | 每个项目锁定唯一画风锚定词 |

## 八、命名与归档

`{剧名}_S{季}E{集}_镜{号}_{角色}_{版本}.png`　示例：`夜雨阁_S01E01_镜03_女主_v2.png`

Prompt 库按「角色模板 / 场景模板 / 逐镜 Prompt」三份归档，便于批量复用。
