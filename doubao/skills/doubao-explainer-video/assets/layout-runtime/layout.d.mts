export interface Rect { x: number; y: number; width: number; height: number }
export type Padding = number | Partial<{top: number; right: number; bottom: number; left: number}>;
export type Anchor = 'center' | 'top-left' | 'top-center' | 'top-right' | 'left-center' | 'right-center' | 'bottom-left' | 'bottom-center' | 'bottom-right' | 'top' | 'left' | 'right' | 'bottom';
export interface LayoutReport {
  ok: boolean; coverage: 'declared-only'; checkedIds: string[];
  errors: Array<{code: string; message: string; ids?: string[]}>;
}
export class LayoutError extends Error {
  code: string; report: LayoutReport;
  constructor(code: string, message: string, checkedIds?: string[]);
}
export interface TextMetricsLike {
  width: number; actualBoundingBoxLeft: number; actualBoundingBoxRight: number;
  actualBoundingBoxAscent: number; actualBoundingBoxDescent: number;
}
/** Compatible with browser Canvas 2D and native Canvas implementations. */
export interface MeasuringContext {
  font: string; textAlign: string; textBaseline: string;
  save(): void; restore(): void; measureText(text: string): TextMetricsLike;
}
export interface DrawingContext extends MeasuringContext {
  fillStyle: unknown;
  fillRect(x: number, y: number, width: number, height: number): void;
  fillText(text: string, x: number, y: number): void;
}
export interface TextOptions {
  rect: Rect; text: string; fontFamily: string; fontSize: number;
  /** Optional, explicit shrinking floor. Omit to forbid shrinking. */
  minFontSize?: number;
  /** Positive multiplier of fontSize, default 1.25. Actual ink never overlaps. */
  lineHeight?: number; padding?: Padding; align?: 'left' | 'center' | 'right';
}
export interface TextLayout {
  fontSize: number; font: string; baseline: 'alphabetic'; bounds: Rect;
  lines: Array<{text: string; x: number; y: number; bounds: Rect}>;
}
export interface LayoutBox extends Rect {
  id: string; visible?: boolean;
  expectedText?: string; renderedText?: string[];
  /** Allows screen entrance/exit only, not broken containment. Requires reason. */
  allowOutside?: boolean; reason?: string;
}
export function anchorBox(parent: Rect, size: Pick<Rect, 'width' | 'height'>,
  options?: {anchor?: Anchor; offsetX?: number; offsetY?: number}): Rect;
/** Throws LAYOUT_TEXT_OVERFLOW when the measured text cannot fit its rect. */
export function layoutText(ctx: MeasuringContext, options: TextOptions): TextLayout;
export function drawCanvasLabel(ctx: DrawingContext,
  options: TextOptions & {background?: string; color?: string}): TextLayout;
export function assertTextContent(expected: string, rendered: string[]): boolean;
export interface VerticalTextOptions {
  rect: Rect; text: string; fontFamily: string; fontSize: number;
  lineHeight?: number; columnGap?: number; columnOrder?: 'right-to-left' | 'left-to-right'; padding?: Padding;
}
export interface VerticalTextLayout {
  font: string; bounds: Rect;
  columns: Array<{text: string; glyphs: Array<{text: string; x: number; y: number; bounds: Rect}>}>;
}
export function layoutVerticalText(ctx: MeasuringContext, options: VerticalTextOptions): VerticalTextLayout;
export function drawCanvasVerticalText(ctx: DrawingContext, options: VerticalTextOptions & {color?: string}): VerticalTextLayout;
/** Runtime geometry assertions. This never claims whole-image or visual coverage. */
export function assertLayoutFrame(frame: {
  viewport: {width: number; height: number}; boxes: LayoutBox[];
  containments?: Array<{child: string; parent: string; padding?: Padding}>;
  separations?: Array<{a: string; b: string}>;
  anchors?: Array<{child: string; parent: string; anchor?: Anchor; offsetX?: number; offsetY?: number}>;
}): LayoutReport;
