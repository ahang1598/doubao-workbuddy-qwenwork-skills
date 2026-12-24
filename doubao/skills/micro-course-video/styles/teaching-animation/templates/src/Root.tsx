import { Composition } from "remotion";
import { Course, COURSE_ID, TOTAL_DURATION } from "./Course";
import { COURSE } from "./course.config";

export const RemotionRoot = () => {
  return (
    <>
      {/* 同时注册一个稳定的固定 id，便于脚本统一调用 */}
      <Composition
        id="Course"
        component={Course}
        durationInFrames={TOTAL_DURATION}
        fps={COURSE.fps}
        width={COURSE.width}
        height={COURSE.height}
      />
      {/* 课程自身的 id（由目录名生成），Studio 里可选 */}
      {COURSE_ID !== "Course" ? (
        <Composition
          id={COURSE_ID}
          component={Course}
          durationInFrames={TOTAL_DURATION}
          fps={COURSE.fps}
          width={COURSE.width}
          height={COURSE.height}
        />
      ) : null}
    </>
  );
};
