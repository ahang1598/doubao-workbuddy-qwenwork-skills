import { useMemo } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { COLORS, FONT_STACK, LABEL_STYLE, TITLE_STYLE, SUBTITLE_STYLE, mulberry32 } from "../theme";

type Props = {
  readonly durationInFrames: number;
  readonly title?: string;
  readonly subtitle?: string;
  readonly data?: Record<string, unknown>;
};

const NUCLEON_COUNT = 12;
const NUCLEON_RADIUS = 0.2;
const CLUSTER_RADIUS = 0.55;

/**
 * 科学原理 3D 场景骨架
 * - 主体：一簇核子（可替换为任意 3D 对象）
 * - 表现：呼吸光晕 + 轨道环 + 缓慢自转
 * - 扩展点：把 positions 换成你的分子/星体坐标，把 label 换成学科术语
 * 注意：所有动画由 useCurrentFrame 驱动，禁止 useFrame。
 */
export const Science3DScene = ({ durationInFrames, title, subtitle, data }: Props) => {
  const frame = useCurrentFrame();

  const positions = useMemo(() => {
    const rand = mulberry32(20261112);
    const pts: [number, number, number][] = [];
    for (let i = 0; i < NUCLEON_COUNT; i++) {
      // 黄金角分布：球面均匀，避免扎堆
      const phi = Math.acos(1 - (2 * (i + 0.5)) / NUCLEON_COUNT);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      const jitter = 0.9 + rand() * 0.2;
      pts.push([
        CLUSTER_RADIUS * Math.sin(phi) * Math.cos(theta) * jitter,
        CLUSTER_RADIUS * Math.cos(phi) * jitter,
        CLUSTER_RADIUS * Math.sin(phi) * Math.sin(theta) * jitter,
      ]);
    }
    return pts;
  }, []);

  const spin = frame * 0.014;
  const grow = interpolate(frame, [0, 50], [0.55, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const pulse = 1 + 0.035 * Math.sin((frame / 40) * Math.PI);

  // 轨道环半径走 args 动画，管半径恒定 —— 避免"环越放大越粗"
  const ringRadius = interpolate(frame, [0, durationInFrames], [1.75, 2.35], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const electronAngle = frame * 0.05;

  const emphasize = typeof data?.subject === "string" ? data.subject : "主体";
  const stages = Array.isArray(data?.stages) ? data.stages : [];
  const stageLabel =
    stages
      .map((s) => s as { label?: string; from?: number; to?: number })
      .find((s) => typeof s.from === "number" && typeof s.to === "number" && frame >= s.from && frame < s.to)
      ?.label ?? "";

  const labelOpacity = interpolate(frame, [30, 60], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill>
      {/* 背景光斑走 HTML 层，不受 3D 光照影响，比半透明球壳干净 */}
      <div
        style={{
          position: "absolute",
          left: "50%",
          top: "50%",
          width: 1000,
          height: 1000,
          transform: "translate(-50%, -50%)",
          background: `radial-gradient(circle, ${COLORS.accent2}26 0%, transparent 60%)`,
        }}
      />

      <ThreeCanvas width={1920} height={1080} camera={{ fov: 45, position: [0, 0, 6] }}>
        <ambientLight intensity={0.55} />
        <pointLight position={[3, 4, 6]} intensity={80} color="#ffffff" />
        <pointLight position={[-4, -2, 3]} intensity={40} color={COLORS.cool} />

        <group rotation={[0.2, spin, 0.12]} scale={grow * pulse}>
          {positions.map((p, i) => (
            <mesh key={i} position={p}>
              <sphereGeometry args={[NUCLEON_RADIUS, 24, 24]} />
              <meshStandardMaterial
                color={i % 3 === 0 ? COLORS.accent : COLORS.accent2}
                emissive={i % 3 === 0 ? COLORS.accent : COLORS.accent2}
                emissiveIntensity={0.55}
                roughness={0.35}
                metalness={0.15}
              />
            </mesh>
          ))}
        </group>

        {/* 轨道环与电子放在同一旋转组内，保证电子贴合轨道 */}
        <group rotation={[Math.PI / 2.4, spin * 0.6, 0]}>
          <mesh>
            <torusGeometry args={[ringRadius, 0.022, 12, 96]} />
            <meshBasicMaterial color="#ffe08a" transparent opacity={0.72} />
          </mesh>
          <mesh position={[Math.cos(electronAngle) * ringRadius, Math.sin(electronAngle) * ringRadius, 0]}>
            <sphereGeometry args={[0.09, 16, 16]} />
            <meshBasicMaterial color={COLORS.hot} />
          </mesh>
        </group>
      </ThreeCanvas>

      {/* 文字层：HTML 叠加，不进 3D，中文渲染更稳 */}
      <AbsoluteFill style={{ pointerEvents: "none" }}>
        <div style={{ position: "absolute", left: 96, top: 72, maxWidth: 1100 }}>
          <div style={TITLE_STYLE}>{title ?? "科学原理"}</div>
          {subtitle ? (
            <div style={{ ...SUBTITLE_STYLE, marginTop: 12 }}>{subtitle}</div>
          ) : null}
        </div>

        <div style={{ position: "absolute", right: 96, top: 88, opacity: labelOpacity }}>
          <span style={LABEL_STYLE}>{emphasize}</span>
        </div>

        {stageLabel ? (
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
            {stageLabel}
          </div>
        ) : null}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
