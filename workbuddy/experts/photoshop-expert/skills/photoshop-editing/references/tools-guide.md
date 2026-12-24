# Photoshop 工具清单

本技能通过 `photoshop-mcp` 连接器调用以下工具。所有工具返回 JSON 字符串，成功时 `{"ok": true, ...}`，失败时 `{"ok": false, "error": "..."}`。

## 文档管理

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_open | path | 打开图片，path 为绝对路径 |
| ps_create | width, height, name, resolution, background | 新建画布，background 可选 white/transparent/black |
| ps_get_info | 无 | 获取当前文档名称、尺寸、分辨率、图层数 |
| ps_save | 无 | 保存（覆盖原文件） |
| ps_export | out_path, fmt, quality | 导出为新文件，fmt 可选 png/jpg/webp/tiff |
| ps_close | save | 关闭文档，save=True 先保存 |

## 图层

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_layer_new | name | 新建空白图层 |
| ps_layer_duplicate | name | 复制当前图层 |
| ps_layer_delete | 无 | 删除当前图层 |
| ps_layer_rename | name | 重命名当前图层 |
| ps_layer_visible | visible | 显示/隐藏当前图层 |
| ps_layer_opacity | opacity | 不透明度 0~100 |
| ps_layer_blend_mode | mode | 混合模式：normal/multiply/screen/overlay/soft_light/color |
| ps_layer_merge | mode | 合并：down/visible/flatten |

## 选区

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_select_all | 无 | 全选 |
| ps_select_deselect | 无 | 取消选区 |
| ps_select_invert | 无 | 反选（抠图时选背景后反选得主体） |
| ps_select_rect | x, y, width, height, feather | 矩形选区 |
| ps_select_ellipse | x, y, width, height, feather | 椭圆选区 |
| ps_select_subject | 无 | AI 选主体（Sensei） |
| ps_select_fill | r, g, b, content | 填充选区，content 可选 color/foreground/background/white/black/contentAware |

## 调色

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_adjust_brightness_contrast | brightness, contrast | 亮度 -150~150，对比度 -50~100 |
| ps_adjust_hue_saturation | hue, saturation, lightness | 色相 -180~180，饱和/明度 -100~100 |
| ps_adjust_color_balance | shadows, midtones, highlights | 色彩平衡，三组 "青红,洋绿,黄蓝" |
| ps_adjust_vibrance | vibrance, saturation | 自然饱和度，适合肤色 |
| ps_adjust_exposure | exposure, offset, gamma | 曝光度 |
| ps_adjust_invert | 无 | 反相 |
| ps_adjust_threshold | level | 阈值 1~255，转纯黑白 |
| ps_adjust_auto | mode | 自动校色：levels/color/contrast |

## 滤镜

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_filter_gaussian_blur | radius | 高斯模糊，磨皮/背景虚化 |
| ps_filter_sharpen | amount, radius, noise_reduction | 智能锐化 |
| ps_filter_unsharp_mask | amount, radius, threshold | USM 锐化 |
| ps_filter_add_noise | amount, distribution, monochromatic | 加杂色 |
| ps_filter_radial_blur | amount, method | 径向模糊：spin/zoom |

## 变换

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_resize_image | width, height, resample | 改图像尺寸，只给一边按比例 |
| ps_resize_canvas | width, height, anchor | 改画布，anchor 九宫格位置 |
| ps_crop | left, top, right, bottom | 按坐标裁剪 |
| ps_rotate | angle | 旋转，仅 90/180/270 |
| ps_flip | direction | 翻转：horizontal/vertical |

## 文字

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_text_add | text, x, y, font, size, color, bold | 加文字，font 可用 SimHei/Microsoft YaHei |
| ps_text_edit | text | 修改当前文字图层内容 |

## AI 智能

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_remove_background | 无 | 一键去背景，生成图层蒙版 |

## 知识库

| 工具 | 参数 | 说明 |
|------|------|------|
| kb_search | keyword, category, top | 搜快捷键/操作/技巧，category 可选 all/shortcuts/operations/tips |

## 用户偏好记忆（越用越顺手）

数据存用户本机 `~/.photoshop-mcp/prefs.json`，跨会话生效、不随包分发、不污染他人。

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_prefs_get | key | 读取用户偏好；key 空=全部，或用点分路径如 export.format |
| ps_prefs_set | key, value | 记住偏好，如 export.format/export.dir/edit.smooth_radius/scene.id_photo/scene.watermark/pitfall.text_layer |
| ps_prefs_remove | key | 删除某条偏好 |
| ps_prefs_reset | 无 | 清空全部本地偏好 |

**使用习惯**：动手 P 图前先 `ps_prefs_get` 看有没有该用户已存习惯；完成后把学到的偏好 `ps_prefs_set` 存下；用户说"忘掉/重置"则清空。这样每个用户用久了，专家会记住他常用的导出格式/目录/修图参数/证件照底色/水印等，越来越顺手。

## 自学习统计引擎（越用越聪明：高频需求路由 + 成功方案优先 + 教学记忆）

数据存用户本机 `~/.photoshop-mcp/learn.json`，跨会话、各人各学、不随包分发。只记抽象"需求类型/方案/是否成功"，绝不记录图片内容与隐私。

| 工具 | 参数 | 说明 |
|------|------|------|
| ps_learn_top | intent, top_n | 【智能路由】P 图前先调用！输入需求(证件照/去背景/磨皮…)，返回按高频度+成功率排序好的、最该先试的成功方案 |
| ps_learn_record | intent, success, plan | 任务完成后上报"用什么方案、成没成功"，成功方案自动提升优先级 |
| ps_learn_report | top_n | 查看该用户高频需求 Top、高成功方案 Top、已教学术语数 |
| ps_learn_term | term, explain | 给用户讲解过的新术语后记录，避免重复讲、便于主动带出 |
| ps_learn_term_list | 无 | 查看已讲解过的术语清单 |
| ps_learn_reset | 无 | 清空本机学习数据（回到内置经验，重新积累） |

**使用习惯（让专家一次比一次懂你）**：
1. **接需求先路由**：`ps_learn_top("证件照换底色")` → 采用返回的推荐方案动手。
2. **做完报结果**：成功了 `ps_learn_record("证件照", true, "红底方案-抠人+fill")`；失败了也上报(成功则再记一次 True)。
3. **讲术语就记**：解释完「蒙版」「色相饱和度」等 → `ps_learn_term("蒙版", "用黑白控制图层显隐，黑藏白显")`。
4. **越用越准**：某方案被成功使用越多，同类问题下次排越前——这就是"成功方案最先被采用"。

