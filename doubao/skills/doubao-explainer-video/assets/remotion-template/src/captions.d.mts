export interface Caption {text: string; startSec: number; endSec: number; timingSource: 'listening' | 'timestamps' | 'track' | 'sentence-audio' | 'authored'}
export interface CaptionLayout {text: string; lines: string[]; fontSize: number; lineHeight: number; marginX: number; marginBottom: number; maxLines: number}
export interface FrameCaption extends Caption {startFrame: number; endFrame: number; layout?: CaptionLayout}
export function presentationText(text: string): string;
export function prepareCaptions(text: string, duration: number, captions?: Caption[], options?: {independent?: boolean}): Caption[];
export function layoutCaption(text: string, video: {width: number; height: number}): CaptionLayout;
export function frameBoundary(seconds: number, fps: number): number;
export function captionAt(captions: FrameCaption[] | undefined, frame: number): FrameCaption | null;
