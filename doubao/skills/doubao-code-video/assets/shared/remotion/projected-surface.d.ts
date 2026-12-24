import type {ReactNode, SVGProps} from 'react';
export type Point = [number, number];
export function sourceFlipAngle(frame: number, start?: number, fps?: number): number;
export function projectHinge(point: Point, hinge: [Point, Point], angle: number, focal?: number): [number, number, number];
export function ProjectedFace(props: SVGProps<SVGGElement> & {
  points: Point[]; hinge: [Point, Point]; angle?: number; front?: string; back?: string;
  focal?: number; renderSurface?: (state: {project: (p: Point) => [number, number, number]; facingFront: boolean; shade: number}) => ReactNode;
}): ReactNode;
