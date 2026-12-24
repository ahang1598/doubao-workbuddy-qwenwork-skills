import type { ReactNode } from "react";
import { AbsoluteFill, Sequence } from "remotion";
import { COURSE, sceneTimeline, type SceneSpec } from "./course.config";
import { SceneShell } from "./ui/SceneShell";
import { COLORS } from "./theme";
import { Science3DScene } from "./types/science-3d";
import { Geometry2DScene } from "./types/geometry-2d";
import { Explainer2DScene } from "./types/explainer-2d";

const renderScene = (spec: SceneSpec): ReactNode => {
  const common = {
    durationInFrames: spec.durationInFrames,
    title: spec.title,
    subtitle: spec.subtitle,
    data: spec.data,
  };

  switch (spec.kind) {
    case "science3d":
      return <Science3DScene {...common} />;
    case "geometry2d":
      return <Geometry2DScene {...common} />;
    case "explainer2d":
      return <Explainer2DScene {...common} />;
    default:
      return <Explainer2DScene {...common} />;
  }
};

/**
 * 微课总合成：按 course.config.ts 自动排布场景
 * 新增场景无需改这里，只改 config。
 */
export const Course = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg }}>
      {sceneTimeline.map(({ from, spec }) => (
        <Sequence
          key={spec.id}
          from={from}
          durationInFrames={spec.durationInFrames}
          name={spec.id}
          layout="none"
        >
          <SceneShell durationInFrames={spec.durationInFrames}>{renderScene(spec)}</SceneShell>
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

export const COURSE_ID = COURSE.id;
export const TOTAL_DURATION = COURSE.scenes.reduce((s, x) => s + x.durationInFrames, 0);
