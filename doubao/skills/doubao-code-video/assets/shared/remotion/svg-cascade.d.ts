import type {ReactNode, SVGProps} from 'react';
export interface CascadeNode {id: string; parent?: string; x: number; y: number; start: number; width?: number; height?: number; from?: [number,number]; to?: [number,number]; [key: string]: unknown}
export interface CascadeOptions {fps?: number; lead?: number; edgeFrames?: number}
export function cascadeState(frame: number, node: CascadeNode, options?: CascadeOptions): {edge: number; reveal: number};
export function SvgCascade(props: SVGProps<SVGGElement> & CascadeOptions & {frame: number; nodes: CascadeNode[]; color?: string; lineWidth?: number; edgeColor?: (node: CascadeNode) => string; renderNode: (node: CascadeNode, state: {edge: number; reveal: number}) => ReactNode}): ReactNode;
export function SvgCamera(props: {cx?: number; cy?: number; scale?: number; width?: number; height?: number; children?: ReactNode}): ReactNode;
