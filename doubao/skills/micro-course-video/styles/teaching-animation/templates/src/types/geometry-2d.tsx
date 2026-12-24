import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { COLORS, FONT_STACK, TITLE_STYLE, SUBTITLE_STYLE } from "../theme";

type Props = {
  readonly durationInFrames: number;
  readonly title?: string;
  readonly subtitle?: string;
  readonly data?: Record<string, unknown>;
};

/**
 * 数学几何 2D 场景骨架
 * - 网格与坐标淡入 → 图形逐边出现 → 辅助线 → 结论标注
 * - 扩展点：把 SVGPATH 换成你的图形，把 steps 换成你的推导步骤
 */
export const Geometry2DScene = ({ durationInFrames, title, subtitle, data }: Props) => {
  const frame = useCurrentFrame();
  const t = frame / Math.max(1, durationInFrames);

  const gridOpacity = interpolate(frame, [0, 24], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const figureOpacity = interpolate(frame, [20, 60], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const medianOpacity = interpolate(frame, [70, 110], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const resultOpacity = interpolate(frame, [120, 160], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const steps = Array.isArray(data?.steps) ? (data.steps as { label?: string }[]) : [];
  const activeIndex = Math.min(steps.length - 1, Math.floor(t * steps.length));

  // 三角形顶点（1080p 画面中部）
  const A = { x: 960, y: 300 };
  const B = { x: 640, y: 760 };
  const C = { x: 1280, y: 760 };
  const M = { x: (B.x + C.x) / 2, y: 760 };

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg }}>
      <AbsoluteFill style={{ opacity: gridOpacity }}>
        <svg width={1920} height={1080} viewBox="0 0 1920 1080">
          {/* 网格 */}
          {Array.from({ length: 11 }).map((_, i) => (
            <line
              key={`v${i}`}
              x1={i * 192}
              y1={0}
              x2={i * 192}
              y2={1080}
              stroke={COLORS.line}
              strokeWidth={1}
            />
          ))}
          {Array.from({ length: 7 }).map((_, i) => (
            <line
              key={`h${i}`}
              x1={0}
              y1={i * 180}
              x2={1920}
              y2={i * 180}
              stroke={COLORS.line}
              strokeWidth={1}
            />
          ))}
        </svg>
      </AbsoluteFill>

      <svg width={1920} height={1080} viewBox="0 0 1920 1080" style={{ position: "absolute" }}>
        {/* 主图形 */}
        <g opacity={figureOpacity}>
          <polygon
            points={`${A.x},${A.y} ${B.x},${B.y} ${C.x},${C.y}`}
            fill={COLORS.surface}
            stroke={COLORS.accent2}
            strokeWidth={4}
          />
          {([
            ["A", A],
            ["B", B],
            ["C", C],
          ] as const).map(([name, p]) => (
            <g key={name}>
              <circle cx={p.x} cy={p.y} r={7} fill={COLORS.accent} />
              <text
                x={p.x + 16}
                y={p.y - 14}
                fill={COLORS.text}
                fontFamily={FONT_STACK}
                fontSize={30}
              >
                {name}
              </text>
            </g>
          ))}
        </g>

        {/* 辅助线 */}
        <g opacity={medianOpacity}>
          <line x1={A.x} y1={A.y} x2={M.x} y2={M.y} stroke={COLORS.hot} strokeWidth={3} strokeDasharray="10 8" />
          <circle cx={M.x} cy={M.y} r={6} fill={COLORS.hot} />
          <text x={M.x + 14} y={M.y + 40} fill={COLORS.hot} fontFamily={FONT_STACK} fontSize={26}>
            M
          </text>
        </g>

        {/* 结论 */}
        <g opacity={resultOpacity}>
          <rect x={1330} y={380} width={470} height={190} rx={14} fill={COLORS.surface} stroke={COLORS.accent} strokeWidth={2} />
          <text x={1362} y={440} fill={COLORS.textDim} fontFamily={FONT_STACK} fontSize={26}>
            结论
          </text>
          <text x={1362} y={505} fill={COLORS.accent} fontFamily={FONT_STACK} fontSize={42} fontWeight={700}>
            AM = MB
          </text>
        </g>
      </svg>

      <div style={{ position: "absolute", left: 96, top: 72, maxWidth: 900 }}>
        <div style={TITLE_STYLE}>{title ?? "图形与推导"}</div>
        {subtitle ? <div style={{ ...SUBTITLE_STYLE, marginTop: 12 }}>{subtitle}</div> : null}
      </div>

      {steps[activeIndex]?.label ? (
        <div
          style={{
            position: "absolute",
            left: 96,
            bottom: 96,
            fontFamily: FONT_STACK,
            fontSize: 34,
            color: COLORS.accent,
            letterSpacing: 2,
          }}
        >
          {`${activeIndex + 1}. ${steps[activeIndex].label}`}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};
