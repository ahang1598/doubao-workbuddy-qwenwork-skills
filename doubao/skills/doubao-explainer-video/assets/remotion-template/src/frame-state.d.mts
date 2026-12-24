type FrameScene = {durationInFrames: number; leadFrames: number; contentFrames: number; tailFrames: number};
export function sceneOpacity(frame: number, scene: FrameScene): number;
export function contentProgress(frame: number, scene: FrameScene, requestedStart: number, preferredFrames: number): number;
export function contentReveal(frame: number, scene: FrameScene, requestedStart: number, preferredFrames: number): number;
