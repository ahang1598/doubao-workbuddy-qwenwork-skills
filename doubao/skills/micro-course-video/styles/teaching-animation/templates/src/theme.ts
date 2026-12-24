// 全局视觉常量与确定性工具
// 改这里就能统一换色、换字体、换节奏基调

export const FPS = 30;

export const COLORS = {
  bg: "#04050d",
  surface: "#0c1024",
  text: "#eef2ff",
  textDim: "#9fb0d8",
  accent: "#ffd166", // 主强调：结论、关键数字
  accent2: "#4ea3ff", // 次强调：结构、标签
  cool: "#7b6cff", // 冷态：起点、斥力
  hot: "#ff7847", // 热态：过程、能量
  good: "#4ade80",
  line: "rgba(159,176,216,0.35)",
} as const;

// 系统 CJK 字体栈：离线渲染不拉取网络字体，避免字体失败导致方块字
export const FONT_STACK =
  '"Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", "Source Han Sans SC", sans-serif';

// 确定性伪随机：保证同一帧多次渲染完全一致
export const mulberry32 = (seed: number) => {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

// 常用标题样式
export const TITLE_STYLE: React.CSSProperties = {
  fontFamily: FONT_STACK,
  fontSize: 76,
  fontWeight: 700,
  color: COLORS.text,
  letterSpacing: 2,
  lineHeight: 1.25,
};

export const SUBTITLE_STYLE: React.CSSProperties = {
  fontFamily: FONT_STACK,
  fontSize: 32,
  color: COLORS.textDim,
  letterSpacing: 1,
  lineHeight: 1.6,
};

export const LABEL_STYLE: React.CSSProperties = {
  fontFamily: FONT_STACK,
  fontSize: 28,
  color: COLORS.text,
  padding: "6px 14px",
  borderRadius: 8,
  background: "rgba(12,16,36,0.72)",
  border: `1px solid ${COLORS.line}`,
  whiteSpace: "nowrap",
};
