---
name: teaching-animation
display_name: "教学动画"
description: 制作科学原理、数学几何和通用图文教学动画，使用代码驱动场景、逐帧渲染和三道合规自检。适用于教师备课、教研组微课和产品科普视频；不用于实拍剪辑、纯图片生成或纯文案撰写。
version: 1.0.0
license: MIT (本 skill 原创内容；不含 Remotion 软件与 Remotion 官方 skill 文档副本)
---

# 教学动画

## 这个 skill 解决两件事

1. **做得出**：一套类型可配置的分镜骨架 + 场景组件库 + 渲染与逐帧验收脚本，可按"科学原理 3D / 数学几何 2D / 通用图文"三类模板快速产出一条微课。
2. **做得合法**：Remotion 不是开源软件，而是 source-available 的专有许可。本 skill 在**开工前、出片前、分发前**各设一道合规检查，避免做完了才发现主体不满足免费档、或分发给他人时触及再许可红线。

## 铁律：先判许可，再动代码

任何一次使用，先回答下面四个问题，再决定是否开工（或直接跑 `scripts/compliance_check.py`）：

| 问题 | 影响 |
|---|---|
| 使用主体是谁？（个人 / 营利组织 / 非营利 / 学校 / 政府） | 决定免费档、公司许可档，还是必须先申请书面许可 |
| 全员人数（含不使用 Remotion 的人）？ | 营利组织 ≥4 人必须持证；仅接收成片的一方不计入 |
| 用途是"手工做片"还是"程序化批量/自动化/SaaS"？ | Creators 档（$25/席/月）还是 Automators 档（$0.01/次渲染、$100/月起） |
| 是否要分发给他人使用？哪种分发形态？ | 知识型分发无额外义务；内置运行时 / 代渲染 / 改名包装另有红线 |

**最容易踩的三个坑**

- **学校/教育机构不自动适用免费档**：条款把 educational institutions、政府与公共部门单列为"需先取得 Remotion 书面许可"的类别，即使是非营利性质。
- **客户/被服务方的人数要合并**：只有"只收成片、不接触代码"的一方不计入；对方拥有或运行 Remotion 代码库时，双方人数合并计算，且由项目所有方持证。
- **免费分发 ≠ 免除终端用户的许可义务**：让使用者产生"有了这个包就不用管许可"的效果，即触犯"不得为他人创造绕过许可的机会"这条。

详细矩阵见 `references/compliance-matrix.md`，分发红线见 `references/distribution-check.md`。

## 快速开始

```bash
# 1. 合规自检（先做，10 秒出结论）
python3 scripts/compliance_check.py --path /path/to/project \
    --org-type for-profit --headcount 6 --usage creator --distribution knowledge-only

# 2. 用模板起一个新微课工程
bash scripts/new_course.sh ~/courses/my-course "${SKILL_DIR}/templates"

# 3. 编辑 src/course.config.ts 定义分镜，再按类型改场景

# 4. 预览
npx remotion studio --no-open

# 5. 逐帧验收 + 出片
bash scripts/render_frames.sh Course out/check 0,150,330,510,690
bash scripts/render_video.sh Course out/course.mp4

# 6. 出片后再跑一次合规自检，确认署名与分发形态无误
python3 scripts/compliance_check.py --path . --org-type ... --check-attribution
```

## 旁白音色

需要旁白时，先调用 `audio_to_audio_plus` 上传包内 `$SKILL_ROOT/assets/voice-reference/doubao-voice-reference.mp3`，再按场景文本生成统一旁白。默认使用豆包温柔桃子音色；优先整段生成；分段时按 ffprobe 真实时长串接，禁止重叠或截尾。生成后以最终拼接音频驱动时间轴，并检查解码、音量、静音和字幕覆盖。

## 工作流（六步）

1. **定类型与时长**：三分镜模板选一（`science3d` / `geometry2d` / `explainer2d`），按"1 个知识点 ≤ 40 秒"控制长度；配置写在 `src/course.config.ts`。
2. **写分镜**：每个场景写清"画面变化、文字出现、停留时长"，遵循 `references/storyboard-spec.md` 的节奏与安全区约定。
3. **搭场景**：从 `references/scene-recipes.md` 选配方（发光粒子、力场、剖面、图形变换、公式展开、信息图卡片）。
4. **帧驱动实现**：一切动画由 `useCurrentFrame()` + `interpolate` 驱动，禁止 `useFrame`；随机数用确定性种子。见 `references/markup-practices.md`。
5. **逐帧验收**：用 `npx remotion still` 抽关键帧目视检查，比浏览器截图更接近最终渲染。见 `references/render-qa.md`。
6. **合规收尾**：确认署名、许可提示、分发形态，跑一次 `compliance_check.py --check-attribution`。

## 目录

```
remotion-microcourse-kit/
├── SKILL.md                     # 本文件：路由 + 铁律 + 工作流
├── COMPLIANCE.md                # 合规判定主流程（三道关卡）
├── references/
│   ├── compliance-matrix.md     # 主体 × 用途 × 义务矩阵（含条款出处）
│   ├── distribution-check.md    # 分发形态三情形与红线
│   ├── storyboard-spec.md       # 通用分镜规范（类型可配置）
│   ├── scene-recipes.md         # 场景配方库
│   ├── markup-practices.md      # 帧驱动实现约定与常见坑
│   └── render-qa.md             # 渲染与逐帧验收
├── scripts/
│   ├── compliance_check.py      # 合规自检（含工程扫描与署名检查）
│   ├── new_course.sh            # 脚手架
│   ├── render_video.sh          # 出片
│   └── render_frames.sh         # 抽帧验收
└── templates/
    ├── package.json  tsconfig.json  remotion.config.ts
    └── src/
        ├── index.ts  Root.tsx  Course.tsx  course.config.ts  theme.ts
        ├── ui/SceneShell.tsx
        └── types/science-3d.tsx  geometry-2d.tsx  explainer-2d.tsx

examples/preview/          三个模板的实渲染验收帧（非示意图）
```

## 边界

- 本 skill 不包含 Remotion 软件的代码副本，也不包含 Remotion 官方 skill 文档的副本；用法指引以链接引用官方文档，避免再分发侵权。
- 本 skill 只做"合规提示与自检"，不构成法律意见；涉及具体合同、公司采购、教育机构申请书面许可，以 Remotion 官方书面答复为准。
- 若主体不满足免费档，正解是采购许可或改用 MIT 替代栈（three.js + React Three Fiber + 逐帧截图 + ffmpeg），而不是绕开条款。


## 根规范优先

执行前读取 [路径约定](../../references/layout.md) 和 [统一旁白](../../references/narration.md)。全局语音规则优先于历史示例：音色由上传的参考文件决定，不以音色 ID 或旧脚本重新生成；根入口已确认风格时，本模块直接连续成片。
