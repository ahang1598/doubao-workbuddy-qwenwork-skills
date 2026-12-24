export interface VisualPhase<T = unknown> {id: string; fromCue?: string; data?: T}
export interface ResolvedVisualPhase<T = unknown> {
  phase: VisualPhase<T>; index: number; from: number; frame: number;
  durationInFrames: number; progress: number;
}
export function resolveVisualPhase<T>(
  scene: {durationInFrames: number; cueFrames: Record<string, number>},
  frame: number, phases: VisualPhase<T>[]
): ResolvedVisualPhase<T>;
