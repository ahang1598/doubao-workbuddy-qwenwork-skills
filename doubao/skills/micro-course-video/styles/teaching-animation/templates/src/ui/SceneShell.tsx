import type { ReactNode } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { COLORS } from "../theme";

type Props = {
  readonly durationInFrames: number;
  readonly children: ReactNode;
  /** 入场黑场帧数，0 表示硬切入（如白闪开场） */
  readonly fadeInFrames?: number;
  readonly fadeOutFrames?: number;
};

/**
 * 场景统一包裹：背景色 + 入场/出场淡变
 * 注意：fadeInFrames = 0 时不能用四档 inputRange（会出现 [0,0,...] 非严格递增而报错），
 * 这里用三档分支处理。
 */
export const SceneShell = ({
  durationInFrames,
  children,
  fadeInFrames = 16,
  fadeOutFrames = 16,
}: Props) => {
  const frame = useCurrentFrame();

  const inputRange =
    fadeInFrames === 0
      ? [0, durationInFrames - fadeOutFrames, durationInFrames]
      : [0, fadeInFrames, durationInFrames - fadeOutFrames, durationInFrames];

  const outputRange = fadeInFrames === 0 ? [1, 1, 0] : [0, 1, 1, 0];

  const opacity = interpolate(frame, inputRange, outputRange, {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg, opacity }}>{children}</AbsoluteFill>
  );
};
