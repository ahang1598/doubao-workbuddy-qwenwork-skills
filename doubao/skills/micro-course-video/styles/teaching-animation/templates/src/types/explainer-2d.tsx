import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { COLORS, FONT_STACK, SUBTITLE_STYLE, TITLE_STYLE } from "../theme";

type Props = {
  readonly durationInFrames: number;
  readonly title?: string;
  readonly subtitle?: string;
  readonly data?: Record<string, unknown>;
};

const getBullets = (data?: Record<string, unknown>): string[] => {
  const b = data?.bullets;
  return Array.isArray(b) ? b.filter((x): x is string => typeof x === "string") : [];
};

/**
 * 通用图文讲解 2D 场景骨架
 * layout: title-body（标题+条目）| three-cards（三卡并排）
 * 扩展点：换文案即可；需要图表时把 svg 区域替换为你的数据可视化
 */
export const Explainer2DScene = ({ title, subtitle, data }: Props) => {
  const frame = useCurrentFrame();
  const bullets = getBullets(data);
  const layout = typeof data?.layout === "string" ? data.layout : "title-body";

  const titleOpacity = interpolate(frame, [0, 24], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const titleShift = interpolate(frame, [0, 30], [24, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const cardEnter = (index: number) => {
    const start = 30 + index * 14;
    const opacity = interpolate(frame, [start, start + 22], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    const shift = interpolate(frame, [start, start + 26], [40, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });
    return { opacity, shift };
  };

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg }}>
      {/* 背景光斑 */}
      <div
        style={{
          position: "absolute",
          width: 900,
          height: 900,
          left: -220,
          top: -320,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${COLORS.accent2}22 0%, transparent 62%)`,
        }}
      />

      <div
        style={{
          position: "absolute",
          left: 120,
          top: 140,
          right: 120,
          opacity: titleOpacity,
          transform: `translateY(${titleShift}px)`,
        }}
      >
        <div style={TITLE_STYLE}>{title ?? "要点讲解"}</div>
        {subtitle ? <div style={{ ...SUBTITLE_STYLE, marginTop: 14 }}>{subtitle}</div> : null}
        <div
          style={{
            width: 92,
            height: 4,
            marginTop: 28,
            background: COLORS.accent,
            borderRadius: 2,
          }}
        />
      </div>

      {layout === "three-cards" ? (
        <div
          style={{
            position: "absolute",
            left: 120,
            right: 120,
            top: 470,
            display: "flex",
            gap: 40,
          }}
        >
          {bullets.slice(0, 3).map((text, i) => {
            const { opacity, shift } = cardEnter(i);
            return (
              <div
                key={i}
                style={{
                  flex: 1,
                  minHeight: 280,
                  opacity,
                  transform: `translateY(${shift}px)`,
                  background: COLORS.surface,
                  border: `1px solid ${COLORS.line}`,
                  borderRadius: 18,
                  padding: "36px 32px",
                  fontFamily: FONT_STACK,
                }}
              >
                <div style={{ fontSize: 46, fontWeight: 700, color: COLORS.accent, marginBottom: 20 }}>
                  {`0${i + 1}`}
                </div>
                <div style={{ fontSize: 32, lineHeight: 1.6, color: COLORS.text }}>{text}</div>
              </div>
            );
          })}
        </div>
      ) : (
        <div style={{ position: "absolute", left: 120, right: 640, top: 470 }}>
          {bullets.slice(0, 4).map((text, i) => {
            const { opacity, shift } = cardEnter(i);
            return (
              <div
                key={i}
                style={{
                  display: "flex",
                  alignItems: "baseline",
                  gap: 20,
                  marginBottom: 26,
                  opacity,
                  transform: `translateY(${shift}px)`,
                  fontFamily: FONT_STACK,
                }}
              >
                <span
                  style={{
                    width: 12,
                    height: 12,
                    borderRadius: "50%",
                    background: COLORS.accent,
                    flex: "none",
                    alignSelf: "center",
                  }}
                />
                <span style={{ fontSize: 36, lineHeight: 1.55, color: COLORS.text }}>{text}</span>
              </div>
            );
          })}
        </div>
      )}
    </AbsoluteFill>
  );
};
