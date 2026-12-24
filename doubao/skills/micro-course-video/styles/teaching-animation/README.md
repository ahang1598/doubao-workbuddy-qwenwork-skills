# 动画微课制作套件（Remotion 合规版）

用代码渲染制作动画微课，并在开工、出片、分发三个节点内置许可合规自检。
**不包含 Remotion 软件与官方技能文档的副本**，仅提供原创的骨架、模板与检查工具。

## 这是什么

| 你会得到 | 你的义务 |
|---|---|
| 类型可配置的分镜骨架（`course.config.ts` 一处配置） | 遵守 Remotion 许可：主体 ≥4 人的营利组织须购证；教育机构须先书面申请 |
| 三个场景模板：科学原理 3D / 数学几何 2D / 通用图文 2D | 分发时不得复制 Remotion 官方文档，不得改名包装 |
| 合规自检脚本（主体、用途、分发形态、署名四项检查） | 使用本套件的原创部分遵守 MIT（见 LICENSE） |
| 抽帧验收与出片脚本 | — |

## 三步跑起来

```bash
# 1) 建工程
bash scripts/new_course.sh ~/courses/my-course ./templates
cd ~/courses/my-course && npm install

# 2) 编辑分镜：src/course.config.ts 里的 scenes 数组
#    kind = science3d / geometry2d / explainer2d

# 3) 预览与出片
npx remotion studio --no-open        # 预览
bash ../scripts/render_frames.sh Course out/check 0,120,330   # 抽帧验收
bash ../scripts/render_video.sh Course out/course.mp4         # 出片
```

## 合规自检怎么用

```bash
# 开工前：我能不能免费做？
python3 scripts/compliance_check.py --org-type individual --usage creator

# 公司场景：需买哪一档？
python3 scripts/compliance_check.py --org-type for-profit --headcount 6 --usage creator

# 学校场景：是否需书面许可？
python3 scripts/compliance_check.py --org-type education --headcount 20

# 出片后：署名与分发风险扫描
python3 scripts/compliance_check.py --path ~/courses/my-course \
  --org-type for-profit --headcount 6 --usage creator \
  --distribution knowledge-only --check-attribution
```

退出码：`0` 通过 / `1` 需处理 / `2` 需书面许可 / `3` 阻断。

## 三种典型判定结果

- **个人或 ≤3 人团队** → 免费档，可商用，注意署名。
- **≥4 人营利组织** → 先买 Company License：手工做片选 Creators（$25/席/月）；程序化出片选 Automators（$0.01/次、$100/月起）。
- **教育机构** → 先向 Remotion 申请书面许可，未获批前不要进入生产或分发。

详细见 `COMPLIANCE.md` 与 `references/`。

## 目录

```
SKILL.md                 技能路由与铁律
COMPLIANCE.md            三道关卡判定流程
references/              合规矩阵、分发红线、分镜规范、场景配方、实现约定、验收
scripts/                 compliance_check.py、new_course.sh、render_video.sh、render_frames.sh
templates/               可直接安装的微课工程骨架（React + Remotion + three）
```

## 常见问题

**Q：模板里的 Composition id 是什么？**
固定注册了 `Course`，脚本统一用 `Course` 调用；同时按目录名注册了第二个 id 方便在 Studio 里区分。

**Q：能改成竖屏吗？**
改 `course.config.ts` 的 `width/height`（如 1080×1920），场景内文字位置按安全区微调即可。

**Q：中文显示成方块？**
确认 `theme.ts` 的 `FONT_STACK` 首项是你系统里真实存在的字体；离线渲染不拉取网络字体。

**Q：一定要用 Remotion 吗？**
不必。若主体不满足免费档、或要公开发布给他人使用，可改用 MIT 替代栈：three.js + React Three Fiber + 无头浏览器逐帧截图 + ffmpeg，从根本上免除许可义务。

## 免责

本套件提供合规导航，不构成法律意见；许可条款可能更新，以 Remotion 官方书面答复为准。

- 许可正文：https://github.com/remotion-dev/remotion/blob/main/LICENSE.md
- FAQ：https://www.remotion.dev/docs/license/faq
- 条款：https://www.remotion.dev/docs/terms
