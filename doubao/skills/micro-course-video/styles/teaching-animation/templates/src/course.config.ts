// 微课配置：所有分镜都写在这里，渲染管线与场景模板不用改
// kind 决定使用哪个场景模板；新增知识点只需加一条 scene

export type SceneKind = "science3d" | "geometry2d" | "explainer2d";

export type SceneSpec = {
  /** 唯一 id，用于命名与调试 */
  readonly id: string;
  /** 场景模板类型 */
  readonly kind: SceneKind;
  /** 该场景帧数（30fps）。1 秒 = 30 帧 */
  readonly durationInFrames: number;
  /** 主标题（可选） */
  readonly title?: string;
  /** 副标题/一句话说明（可选） */
  readonly subtitle?: string;
  /** 该模板的参数载荷，见 references/storyboard-spec.md */
  readonly data?: Record<string, unknown>;
};

export type CourseConfig = {
  readonly id: string;
  readonly fps: number;
  readonly width: number;
  readonly height: number;
  readonly scenes: readonly SceneSpec[];
  /** 署名：建议保留 Remotion 说明，便于下游理解许可义务 */
  readonly credit?: string;
};

// 目录名可能含中文或空格，Composition id 必须是字母数字与连字符
const rawId = "__COURSE_ID__";
const safeId = rawId.replace(/[^A-Za-z0-9-]/g, "-").replace(/-+/g, "-") || "MicroCourse";

export const COURSE: CourseConfig = {
  id: safeId,
  fps: 30,
  width: 1920,
  height: 1080,
  credit: "本微课使用 Remotion 制作（https://remotion.dev）",

  // ==== 改这里：把下面的示例场景换成你的教学内容 ====
  scenes: [
    {
      id: "intro",
      kind: "explainer2d",
      durationInFrames: 120,
      title: "微课标题",
      subtitle: "一句话说明这节课要讲什么",
      data: {
        layout: "title-body",
        bullets: ["学科 · 学段", "核心概念"],
      },
    },
    {
      id: "concept-a",
      kind: "science3d",
      durationInFrames: 210,
      title: "概念结构",
      subtitle: "3D 展示对象的结构与组成",
      data: {
        subject: "atom",
        stages: [
          { label: "整体", from: 0, to: 90 },
          { label: "拆解", from: 90, to: 160 },
          { label: "标注", from: 160, to: 210 },
        ],
      },
    },
    {
      id: "concept-b",
      kind: "geometry2d",
      durationInFrames: 210,
      title: "图形与推导",
      subtitle: "逐步出现辅助线与结论",
      data: {
        figure: "triangle",
        steps: [
          { label: "作图", highlight: ["side-bc"] },
          { label: "作辅助线", highlight: ["median"] },
          { label: "得出结论", highlight: ["result"] },
        ],
      },
    },
    {
      id: "explain",
      kind: "explainer2d",
      durationInFrames: 180,
      title: "要点归纳",
      subtitle: "三条要点依次呈现",
      data: {
        layout: "three-cards",
        bullets: ["要点一：条件", "要点二：过程", "要点三：结论"],
      },
    },
    {
      id: "outro",
      kind: "explainer2d",
      durationInFrames: 90,
      title: "小结",
      subtitle: "一句话收束，留 2 秒以上停留",
      data: { layout: "title-body", bullets: ["回顾：我们今天学到什么"] },
    },
  ],
};

/** 场景起止帧：由时长累加得出，避免手写错位 */
export const sceneTimeline = COURSE.scenes.reduce<{ from: number; to: number; spec: SceneSpec }[]>(
  (acc, spec) => {
    const from = acc.length === 0 ? 0 : acc[acc.length - 1].to;
    acc.push({ from, to: from + spec.durationInFrames, spec });
    return acc;
  },
  []
);

export const TOTAL_DURATION = COURSE.scenes.reduce((sum, s) => sum + s.durationInFrames, 0);
